from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


def reference_path(instance, filename):
    return f"references/{uuid4().hex}{Path(filename).suffix.lower()}"


class PaymentMethod(models.TextChoices):
    CASH = "cash", "Tiền mặt"
    TRANSFER = "transfer", "Chuyển khoản"
    COD = "cod", "Thu hộ khi giao"


class ProductFields(models.Model):
    title = models.CharField("Tên sản phẩm", max_length=120)
    product_type = models.ForeignKey(
        "ProductType", verbose_name="Loại sản phẩm", null=True, blank=True,
        on_delete=models.PROTECT, related_name="+",
    )
    quantity = models.PositiveIntegerField(
        "Số lượng", default=1, validators=[MinValueValidator(1), MaxValueValidator(9999)],
    )
    unit_price = models.PositiveBigIntegerField(
        "Đơn giá sản phẩm (₫)", null=True, blank=True, validators=[MaxValueValidator(999_999_999_999)],
    )
    material = models.CharField("Chất liệu", max_length=500)
    color = models.CharField("Màu sắc", max_length=160, blank=True)
    engraving = models.CharField("Khắc tên / nội dung cá nhân hóa", max_length=500, blank=True)
    specifications = models.TextField("Thông số và yêu cầu", blank=True, max_length=2000)
    reference = models.ImageField("Ảnh tham khảo", upload_to=reference_path, blank=True)
    catalog_image = models.ForeignKey(
        "ProductImage", verbose_name="Hình có sẵn", null=True, blank=True,
        on_delete=models.PROTECT, related_name="+",
    )
    description_image = models.ImageField("Ảnh mô tả", upload_to=reference_path, blank=True)

    @property
    def product_type_label(self):
        return self.product_type.name if self.product_type_id else "—"

    @property
    def line_total(self):
        return self.unit_price * self.quantity if self.unit_price is not None else None

    class Meta:
        abstract = True


class Order(ProductFields):
    class Status(models.TextChoices):
        WAITING = "design", "Đang chờ"
        ACCEPTED = "making", "Đã nhận đơn"
        READY = "ready", "Chờ giao hàng"
        DELIVERED = "delivered", "Đã giao"
        CANCELLED = "cancelled", "Đã hủy"

    class Kind(models.TextChoices):
        RING = "ring", "Nhẫn"
        EARRINGS = "earrings", "Bông tai"
        NECKLACE = "necklace", "Dây chuyền"
        BRACELET = "bracelet", "Vòng tay"
        OTHER = "other", "Khác"

    class Inspection(models.TextChoices):
        PASS = "pass", "Đạt"
        REPAIR = "repair", "Cần sửa"

    class Delivery(models.TextChoices):
        PICKUP = "pickup", "Nhận tại xưởng"
        SHIPPING = "shipping", "Giao tận nơi"

    customer_name = models.CharField("Tên khách hàng", max_length=120)
    phone = models.CharField("Số điện thoại", max_length=20)
    kind = models.CharField("Loại trang sức", max_length=15, choices=Kind.choices)
    customer_address = models.TextField("Địa chỉ", max_length=500, blank=True)
    received_date = models.DateField("Ngày nhận", default=timezone.localdate)
    due_date = models.DateField("Ngày hẹn")
    needs_attention = models.BooleanField("Cần chú ý", default=False)
    channel = models.CharField("Kênh bán", max_length=8, blank=True, choices=[
        ("store", "Tại cửa hàng"), ("online", "Online"),
    ])
    shipping_code = models.CharField("Mã vận đơn", max_length=120, blank=True)
    remaining_payment_method = models.CharField(
        "Hình thức thanh toán phần còn lại", max_length=10, choices=PaymentMethod.choices, blank=True,
    )
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="Kinh doanh phụ trách",
        on_delete=models.PROTECT, related_name="assigned_orders", null=True, blank=True,
    )
    designer = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="Người thiết kế",
        on_delete=models.PROTECT, related_name="design_assignments", null=True, blank=True,
    )
    craftsperson = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="Người phụ trách thiết kế và chế tác",
        on_delete=models.PROTECT, related_name="production_assignments", null=True, blank=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="opened_orders",
    )
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.WAITING)
    created_at = models.DateTimeField(auto_now_add=True)
    quote_amount = models.PositiveBigIntegerField(null=True, blank=True)
    final_amount = models.PositiveBigIntegerField(null=True, blank=True)
    inspection = models.CharField(max_length=8, choices=Inspection.choices, blank=True)
    delivery_method = models.CharField(max_length=12, choices=Delivery.choices, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    production_design = models.ForeignKey(
        "DesignVersion", on_delete=models.PROTECT, null=True, blank=True, related_name="+",
    )

    class Meta:
        ordering = ["-created_at", "-pk"]

    @property
    def code(self):
        return f"XN-{self.pk:05d}"

    @classmethod
    def closed_statuses(cls):
        return (cls.Status.DELIVERED, cls.Status.CANCELLED)

    @classmethod
    def workflow_statuses(cls):
        return (cls.Status.WAITING, cls.Status.ACCEPTED, cls.Status.READY, cls.Status.DELIVERED)

    @classmethod
    def overdue_query(cls, today):
        return models.Q(due_date__lt=today) & ~models.Q(status__in=cls.closed_statuses())

    @property
    def closed(self):
        return self.status in self.closed_statuses()

    @property
    def overdue(self):
        return not self.closed and self.due_date < timezone.localdate()

    @property
    def products(self):
        return (self, *self.extra_products.all())


    @property
    def product_type_label(self):
        return self.product_type.name if self.product_type_id else self.get_kind_display()

    @property
    def deposit_paid(self):
        return sum(payment.amount for payment in self.payments.all() if payment.kind == Payment.Kind.DEPOSIT)

    @property
    def final_paid(self):
        return sum(payment.amount for payment in self.payments.all() if payment.kind == Payment.Kind.FINAL)

    @property
    def total_paid(self):
        return self.deposit_paid + self.final_paid

    @property
    def balance(self):
        return self.final_amount - self.total_paid if self.final_amount is not None else None

    @property
    def current_design(self):
        return self.designs.first()


class OrderLine(ProductFields):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="extra_products")

    class Meta:
        ordering = ["pk"]


class DesignVersion(models.Model):
    class Decision(models.TextChoices):
        PENDING = "pending", "Chờ duyệt"
        APPROVED = "approved", "Đã duyệt"
        REJECTED = "rejected", "Yêu cầu sửa"

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="designs")
    number = models.PositiveIntegerField()
    image = models.ImageField(upload_to=reference_path)
    notes = models.CharField(max_length=500, blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    shared_at = models.DateTimeField(null=True, blank=True)
    decision = models.CharField(max_length=10, choices=Decision.choices, default=Decision.PENDING)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name="+")
    reviewed_at = models.DateTimeField(null=True)
    review_note = models.CharField(max_length=500, blank=True)

    class Meta:
        ordering = ["-number"]
        constraints = [
            models.UniqueConstraint(fields=["order", "number"], name="unique_design_version"),
        ]


class Payment(models.Model):
    class Kind(models.TextChoices):
        DEPOSIT = "deposit", "Đặt cọc"
        FINAL = "final", "Thanh toán còn lại"

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="payments")
    kind = models.CharField(max_length=8, choices=Kind.choices)
    amount = models.PositiveBigIntegerField()
    method = models.CharField(max_length=10, choices=PaymentMethod.choices, blank=True)
    token = models.UUIDField(unique=True, default=uuid4, editable=False)
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="positive_payment_amount"),
        ]


class OrderEvent(models.Model):
    class Audience(models.TextChoices):
        SHARED = "shared", "Nội bộ"
        BUSINESS = "business", "Kinh doanh"
        DESIGN = "design", "Thiết kế"

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+", null=True)
    audience = models.CharField(max_length=8, choices=Audience.choices, default=Audience.SHARED)
    label = models.CharField(max_length=180)
    notes = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]


class AuditEntry(models.Model):
    class Action(models.TextChoices):
        LOGIN = "login", "Đăng nhập"
        LOGOUT = "logout", "Đăng xuất"
        CREATE = "create", "Tạo mới"
        UPDATE = "update", "Cập nhật"
        DELETE = "delete", "Xóa"
        ROLE = "role", "Đổi vai trò"
        PASSWORD = "password", "Đặt lại mật khẩu"
        PROGRESS = "progress", "Ghi tiến độ"
        PDF = "pdf", "Xuất hóa đơn PDF"

    actor = models.CharField("Người thực hiện", max_length=150)
    action = models.CharField("Thao tác", choices=Action.choices, max_length=12)
    target_type = models.CharField("Loại đối tượng", max_length=60)
    target_label = models.CharField("Đối tượng", max_length=220)
    changes = models.JSONField("Thay đổi", default=list)
    created_at = models.DateTimeField("Thời gian", auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-pk"]


class StaffContact(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="staff_contact")
    phone = models.CharField("Số điện thoại", max_length=20, blank=True)


class CustomerAccess(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="customer_access")
    token_digest = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)


class CustomerLookupAttempt(models.Model):
    key = models.CharField(max_length=64, primary_key=True)
    expires_at = models.DateTimeField(db_index=True)
    count = models.PositiveSmallIntegerField(default=0)


class ProductType(models.Model):
    name = models.CharField("Tên loại", max_length=120, unique=True)
    description = models.TextField("Thông tin", blank=True, max_length=1500)
    active = models.BooleanField("Đang sử dụng", default=True)
    legacy_kind = models.CharField(max_length=15, null=True, blank=True, unique=True, editable=False)

    class Meta:
        ordering = ["name", "pk"]

    def __str__(self):
        return self.name


class ProductImage(models.Model):
    name = models.CharField("Tên sản phẩm", max_length=120)
    product_type = models.ForeignKey(
        ProductType, verbose_name="Loại sản phẩm", null=True, blank=True,
        on_delete=models.PROTECT, related_name="images",
    )
    image = models.ImageField("Hình sản phẩm", upload_to=reference_path)
    description = models.TextField("Thông tin", blank=True, max_length=1500)
    active = models.BooleanField("Đang sử dụng", default=True)

    class Meta:
        ordering = ["name", "pk"]

    def __str__(self):
        return self.name
