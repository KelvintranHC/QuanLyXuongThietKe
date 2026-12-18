import re
from datetime import date, datetime, time

from django import forms
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import SetPasswordForm, UserCreationForm
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe

from .access import ASSIGNMENT_FIELDS, Role, manager_required, role_for, set_role
from .audit import record
from .forms import PHONE_PATTERN
from .models import AuditEntry, Order, StaffContact

User = get_user_model()


class AuditFilterForm(forms.Form):
    q = forms.CharField(label="Người thực hiện hoặc đối tượng", max_length=120, required=False,
                        widget=forms.TextInput(attrs={"type": "search", "placeholder": "Tên đăng nhập hoặc mã đơn"}))
    action = forms.ChoiceField(label="Thao tác", required=False,
                               choices=[("", "Tất cả thao tác"), *AuditEntry.Action.choices])
    start = forms.DateField(label="Từ ngày", required=False, input_formats=["%Y-%m-%d"],
                            widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    end = forms.DateField(label="Đến ngày", required=False, input_formats=["%Y-%m-%d"],
                          widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))

    def clean(self):
        values = super().clean()
        start, end = values.get("start"), values.get("end")
        if start and end and start > end:
            self.add_error("end", "Ngày kết thúc phải từ ngày bắt đầu trở đi.")
        return values


@manager_required
@never_cache
@require_safe
def audit_list(request):
    form = AuditFilterForm(request.GET)
    entries = AuditEntry.objects.all()
    if form.is_valid():
        q, action = form.cleaned_data["q"], form.cleaned_data["action"]
        if q:
            entries = entries.filter(Q(actor__icontains=q) | Q(target_label__icontains=q))
        if action:
            entries = entries.filter(action=action)
        start, end = form.cleaned_data["start"], form.cleaned_data["end"]
        if start and start > date.min:
            entries = entries.filter(created_at__gte=timezone.make_aware(datetime.combine(start, time.min)))
        if end and end < date.max:
            entries = entries.filter(created_at__lte=timezone.make_aware(datetime.combine(end, time.max)))
    else:
        entries = entries.none()
    return render(request, "workshop/audit_list.html", {
        "form": form, "entries": Paginator(entries, 20).get_page(request.GET.get("page")),
    })


class StaffDetailsFields(forms.Form):
    full_name = forms.CharField(label="Họ và tên", max_length=150, required=False,
                                widget=forms.TextInput(attrs={"autocomplete": "name"}))
    phone = forms.RegexField(
        regex=rf"\A{PHONE_PATTERN}\Z", label="Số điện thoại", max_length=20, required=False,
        widget=forms.TextInput(attrs={"type": "tel", "inputmode": "tel", "autocomplete": "tel"}),
        error_messages={"invalid": "Nhập số điện thoại hợp lệ, có thể kèm mã quốc gia."},
    )

    def clean_phone(self):
        phone = self.cleaned_data["phone"]
        if phone and not 8 <= len(re.sub(r"[^0-9]", "", phone)) <= 15:
            raise forms.ValidationError(self.fields["phone"].error_messages["invalid"])
        return phone

    def save_staff(self):
        account = self.save(commit=False)
        if "full_name" in self.data and "full_name" in self.changed_data:
            account.first_name = ""
            account.last_name = self.cleaned_data["full_name"]
        account.save()
        if "phone" in self.data and "phone" in self.changed_data:
            StaffContact.objects.update_or_create(user=account, defaults={"phone": self.cleaned_data["phone"]})
        return account


class StaffCreationForm(StaffDetailsFields, UserCreationForm):
    role = forms.ChoiceField(label="Vai trò", choices=Role.choices)

    def clean(self):
        values = super().clean()
        self.instance.last_name = values.get("full_name", "")
        return values

    class Meta(UserCreationForm.Meta):
        fields = ("username", "full_name", "phone", "role")
        labels = {"username": "Tên đăng nhập"}


class StaffProfileForm(StaffDetailsFields, forms.ModelForm):
    role = forms.ChoiceField(label="Vai trò", choices=Role.choices)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial["role"] = role_for(self.instance)
        self.initial["full_name"] = self.instance.get_full_name()
        self.initial["phone"] = getattr(getattr(self.instance, "staff_contact", None), "phone", "")

    def clean_role(self):
        role = self.cleaned_data["role"]
        previous = self.initial["role"]
        if previous and previous != role:
            pending = Order.objects.exclude(status__in=Order.closed_statuses())
            if pending.filter(**{ASSIGNMENT_FIELDS[previous]: self.instance}).exists():
                raise forms.ValidationError("Hãy chuyển giao các đơn đang phụ trách trước khi đổi vai trò.")
        return role

    class Meta:
        model = User
        fields = ("full_name", "phone", "role", "is_active")
        labels = {"is_active": "Cho phép đăng nhập"}
        help_texts = {"is_active": "Tắt để khóa đăng nhập và giữ nguyên lịch sử đơn hàng."}


def editable_employee(request, pk):
    users = User.objects.filter(is_staff=False, is_superuser=False)
    if request.method == "POST":
        users = users.select_for_update()
    return get_object_or_404(users, pk=pk)


@manager_required
@require_safe
def account_list(request):
    accounts = User.objects.prefetch_related("groups").order_by("-is_staff", "username")
    counts = accounts.aggregate(
        total=Count("pk"),
        allowed=Count("pk", filter=Q(is_active=True)),
        disabled=Count("pk", filter=Q(is_active=False)),
    )
    search = request.GET.get("q", "").strip()[:120]
    state = request.GET.get("state", "")
    if search:
        for word in search.split():
            accounts = accounts.filter(
                Q(username__icontains=word) | Q(first_name__icontains=word) | Q(last_name__icontains=word),
            )
    if state in {"active", "inactive"}:
        accounts = accounts.filter(is_active=state == "active")
    page = Paginator(accounts, 12).get_page(request.GET.get("page"))
    for account in page:
        role = role_for(account)
        account.role_label = "Quản lý" if account.is_staff else role.label if role else "Chưa có vai trò"
    return render(request, "workshop/management_list.html", {
        "accounts": page,
        "counts": counts, "search": search, "state": state,
    })


@manager_required
@require_http_methods(["GET", "POST"])
def create_account(request):
    form = StaffCreationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                account = form.save_staff()
                set_role(account, form.cleaned_data["role"])
        except IntegrityError:
            if not User.objects.filter(username__iexact=form.cleaned_data["username"]).exists():
                raise
            form.add_error("username", "Tên đăng nhập đã được sử dụng.")
        else:
            messages.success(request, f"Đã tạo tài khoản {account.username}.")
            return redirect("management-list")
    return render(request, "workshop/management_form.html", {"form": form, "title": "Tạo tài khoản nhân viên"})


@manager_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def edit_account(request, pk):
    account = editable_employee(request, pk)
    form = StaffProfileForm(request.POST if request.method == "POST" else None, instance=account)
    if request.method == "POST" and form.is_valid():
        account = form.save_staff()
        set_role(account, form.cleaned_data["role"])
        messages.success(request, f"Đã cập nhật tài khoản {account.username}.")
        return redirect("management-list")
    return render(request, "workshop/management_form.html", {
        "form": form, "title": "Sửa tài khoản", "account": account, "can_reset": True,
    })


@manager_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def reset_password(request, pk):
    account = editable_employee(request, pk)
    form = SetPasswordForm(account, request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        form.save()
        record(AuditEntry.Action.PASSWORD, "Tài khoản", account.get_username())
        messages.success(request, f"Đã đặt lại mật khẩu cho {account.username}.")
        return redirect("management-list")
    return render(request, "workshop/management_form.html", {
        "form": form, "title": "Đặt lại mật khẩu", "account": account,
    })
