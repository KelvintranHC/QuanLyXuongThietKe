import re

from django import forms
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.urls import reverse

from .access import ASSIGNMENT_FIELDS, role_for
from .models import Order, OrderLine, PaymentMethod, ProductImage, ProductType

IMAGE_FORMATS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}
PHONE_PATTERN = r"\+?[0-9][0-9 .()-]{6,18}[0-9]"


def validate_image(upload):
    if not upload or not hasattr(upload, "image"):
        return upload
    if upload.size > 5 * 1024 * 1024:
        raise forms.ValidationError("Ảnh phải có dung lượng tối đa 5 MB.")
    extension = IMAGE_FORMATS.get(upload.image.format)
    if extension is None or upload.image.width * upload.image.height > 24_000_000:
        raise forms.ValidationError("Chọn ảnh JPEG, PNG hoặc WebP có độ phân giải tối đa 24 megapixel.")
    upload.name = f"photo{extension}"
    return upload


PRODUCT_FIELDS = (
    "title", "product_type", "quantity", "unit_price", "material", "color",
    "catalog_image", "reference", "engraving", "description_image", "specifications",
)
INTAKE_FIELDS = (
    "needs_attention", "channel", "customer_name", "phone", "customer_address", "received_date", "due_date",
)
SHIPPING_FIELDS = ("shipping_code", "remaining_payment_method")
MAX_ORDER_AMOUNT = 999_999_999_999
IMAGE_INPUT = {"accept": "image/jpeg,image/png,image/webp"}


class CatalogImageSelect(forms.Select):
    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex, attrs)
        product = getattr(value, "instance", None)
        if product is not None:
            option["attrs"]["data-product-type"] = product.product_type_id or ""
            option["attrs"]["data-preview-url"] = reverse("catalog-image-content", args=[product.pk])
        return option


class ProductFieldsForm(forms.ModelForm):
    class Meta:
        widgets = {
            "specifications": forms.Textarea(attrs={"rows": 4}),
            "engraving": forms.Textarea(attrs={"rows": 2}),
            "material": forms.Textarea(attrs={"rows": 2}),
            "reference": forms.FileInput(attrs=IMAGE_INPUT),
            "catalog_image": CatalogImageSelect,
            "description_image": forms.FileInput(attrs=IMAGE_INPUT),
        }
        help_texts = {"reference": "JPEG, PNG hoặc WebP, tối đa 5 MB."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["quantity"].required = False
        self.fields["product_type"].queryset = ProductType.objects.filter(
            Q(active=True) | Q(pk=self.instance.product_type_id),
        )
        self.fields["catalog_image"].queryset = ProductImage.objects.filter(
            Q(active=True) | Q(pk=self.instance.catalog_image_id),
        ).select_related("product_type")
        self.fields["product_type"].empty_label = "Chọn loại sản phẩm"
        self.fields["catalog_image"].empty_label = "Chọn hình có sẵn"

    @property
    def product_fields(self):
        return [self[name] for name in PRODUCT_FIELDS]

    def clean_quantity(self):
        quantity = self.cleaned_data["quantity"]
        return self.instance.quantity if quantity is None else quantity

    def clean_reference(self):
        return validate_image(self.cleaned_data["reference"])

    def clean_description_image(self):
        return validate_image(self.cleaned_data["description_image"])

    def selected_type(self, values):
        return values.get("product_type")

    def clean(self):
        values = super().clean()
        product_type = self.selected_type(values)
        if product_type:
            values["product_type"] = product_type
        elif "product_type" not in self.errors:
            self.add_error("product_type", "Chọn một loại sản phẩm.")
        catalog_image = values.get("catalog_image")
        if catalog_image:
            if catalog_image.product_type_id and catalog_image.product_type_id != getattr(product_type, "pk", None):
                self.add_error("catalog_image", "Hình có sẵn không thuộc loại sản phẩm đã chọn.")
            if self.files.get(self.add_prefix("reference")):
                self.add_error("catalog_image", "Chọn ảnh tải lên hoặc hình có sẵn.")
            else:
                values["reference"] = catalog_image.image.name
        return values


class OrderForm(ProductFieldsForm):
    initial_payment = forms.IntegerField(label="Tiền cọc đã nhận (₫)", required=False, min_value=0,
                                         max_value=MAX_ORDER_AMOUNT, help_text="Có thể để trống.",
                                         widget=forms.NumberInput(attrs={"inputmode": "numeric"}))
    initial_method = forms.ChoiceField(
        label="Hình thức thu cọc", required=False, widget=forms.RadioSelect,
        choices=[*PaymentMethod.choices[:2], ("", "Chưa chọn")],
    )
    remaining_payment_method = forms.ChoiceField(
        label="Thanh toán phần còn lại", required=False, widget=forms.RadioSelect,
        choices=[*PaymentMethod.choices, ("", "Chưa chọn")],
    )

    class Meta(ProductFieldsForm.Meta):
        model = Order
        fields = (*INTAKE_FIELDS, *PRODUCT_FIELDS, "kind", *SHIPPING_FIELDS)
        widgets = {
            **ProductFieldsForm.Meta.widgets,
            "kind": forms.HiddenInput,
            "received_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "due_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "customer_address": forms.Textarea(attrs={"rows": 2}),
            "phone": forms.TextInput(attrs={"type": "tel", "autocomplete": "tel"}),
        }
        error_messages = {"customer_name": {"required": "Trường này là bắt buộc."}}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["kind"].required = False
        self.fields["received_date"].required = False
        if self.instance.pk:
            self.fields.pop("initial_payment")
            self.fields.pop("initial_method")
            if self.instance.quote_amount is not None:
                self.fields["quantity"].disabled = True
                self.fields["unit_price"].disabled = True

    @property
    def intake_fields(self):
        return [self[name] for name in INTAKE_FIELDS]

    @property
    def shipping_fields(self):
        return [self[name] for name in ("shipping_code", "initial_payment", "initial_method", "remaining_payment_method")
                if name in self.fields]

    @property
    def assignment_fields(self):
        return [self[name] for name in ASSIGNMENT_FIELDS.values() if name in self.fields]

    def selected_type(self, values):
        return super().selected_type(values) or ProductType.objects.filter(
            active=True, legacy_kind=values.get("kind", ""), legacy_kind__isnull=False,
        ).first()

    def clean_phone(self):
        phone = self.cleaned_data["phone"]
        if not re.fullmatch(PHONE_PATTERN, phone):
            raise forms.ValidationError("Nhập số điện thoại hợp lệ, có thể kèm mã quốc gia.")
        return phone

    def clean_received_date(self):
        return self.cleaned_data["received_date"] or self.instance.received_date

    def clean(self):
        values = super().clean()
        product_type = values.get("product_type")
        if product_type:
            values["kind"] = product_type.legacy_kind or Order.Kind.OTHER
        received, due = values.get("received_date"), values.get("due_date")
        dates_changed = {"received_date", "due_date"}.intersection(self.changed_data)
        if received and due and due < received and (not self.instance.pk or dates_changed):
            self.add_error("due_date", "Ngày hẹn giao không được trước ngày nhận.")
        return values


class OrderLineForm(ProductFieldsForm):
    class Meta(ProductFieldsForm.Meta):
        model = OrderLine
        fields = PRODUCT_FIELDS


ExtraProductForms = forms.formset_factory(OrderLineForm, extra=0, can_delete=True,
                                          max_num=10, validate_max=True, absolute_max=10)


class AssignmentForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = tuple(ASSIGNMENT_FIELDS.values())

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        users = get_user_model().objects
        for role, field in ASSIGNMENT_FIELDS.items():
            self.fields[field].queryset = users.filter(
                is_active=True, is_staff=False, is_superuser=False, groups__name=role,
            ).order_by("username")

    def clean(self):
        values = super().clean()
        selected = {user.pk for field in ASSIGNMENT_FIELDS.values() if (user := values.get(field))}
        if selected:
            users = get_user_model().objects.select_for_update().filter(pk__in=selected).order_by("pk")
            locked = {user.pk: user for user in users}
            for role, field in ASSIGNMENT_FIELDS.items():
                if user := values.get(field):
                    current = locked.get(user.pk)
                    if not current or not current.is_active or role_for(current) != role:
                        self.add_error(field, "Chọn tài khoản đang hoạt động và đúng vai trò.")
        if (
            self.instance.status == Order.Status.ACCEPTED
            and self.instance.craftsperson_id
            and "craftsperson" in values
            and not values["craftsperson"]
        ):
            self.add_error("craftsperson", "Chọn người thay thế cho đơn đã nhận.")
        return values


class ManagerOrderForm(AssignmentForm, OrderForm):
    class Meta(OrderForm.Meta):
        fields = (*OrderForm.Meta.fields, *AssignmentForm.Meta.fields)


class AmountForm(forms.Form):
    amount = forms.IntegerField(
        label="Số tiền (₫)", min_value=1, max_value=999_999_999_999,
        widget=forms.NumberInput(attrs={"inputmode": "numeric"}),
    )


class PaymentForm(AmountForm):
    token = forms.UUIDField(widget=forms.HiddenInput)


class DesignForm(forms.Form):
    image = forms.ImageField(
        label="Ảnh mẫu", widget=forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
        help_text="JPEG, PNG hoặc WebP, tối đa 5 MB.",
    )
    notes = forms.CharField(label="Ghi chú phiên bản", max_length=500, required=False,
                            widget=forms.Textarea(attrs={"rows": 3}))

    def clean_image(self):
        return validate_image(self.cleaned_data["image"])


class DesignReviewForm(forms.Form):
    version = forms.IntegerField(widget=forms.HiddenInput, min_value=1)
    decision = forms.ChoiceField(label="Kết quả", choices=[
        ("approved", "Khách đã duyệt"), ("rejected", "Khách yêu cầu sửa"),
    ])
    note = forms.CharField(label="Ghi chú", max_length=500, required=False,
                           widget=forms.Textarea(attrs={"rows": 3}))

    def clean(self):
        values = super().clean()
        if values.get("decision") == "rejected" and not values.get("note"):
            self.add_error("note", "Nhập lý do khách yêu cầu sửa.")
        return values


class NoteForm(forms.Form):
    note = forms.CharField(label="Lý do", max_length=500, widget=forms.Textarea(attrs={"rows": 3}))


class ProgressForm(forms.Form):
    stage = forms.ChoiceField(label="Công đoạn", choices=[
        ("casting", "Đúc"), ("shaping", "Làm nguội"), ("setting", "Đính đá"),
        ("polishing", "Đánh bóng"), ("other", "Khác"),
    ])
    note = forms.CharField(label="Ghi chú tiến độ", max_length=500, required=False,
                           widget=forms.Textarea(attrs={"rows": 3}))


class OrderStatusForm(forms.Form):
    status = forms.ChoiceField(label="Trạng thái", choices=[(status.value, status.label) for status in Order.workflow_statuses()])


class DeliveryForm(forms.Form):
    method = forms.ChoiceField(label="Phương thức giao hàng", choices=Order.Delivery.choices)
    note = forms.CharField(label="Ghi chú giao hàng", max_length=500, required=False,
                           widget=forms.Textarea(attrs={"rows": 3}))
