from django import forms
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import SetPasswordForm, UserCreationForm
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_safe

from .access import ASSIGNMENT_FIELDS, Role, manager_required, role_for, set_role
from .models import Order

User = get_user_model()


class StaffCreationForm(UserCreationForm):
    role = forms.ChoiceField(label="Vai trò", choices=Role.choices)

    class Meta(UserCreationForm.Meta):
        fields = ("username", "last_name", "first_name", "role")
        labels = {"username": "Tên đăng nhập", "last_name": "Họ và tên đệm", "first_name": "Tên"}


class StaffProfileForm(forms.ModelForm):
    role = forms.ChoiceField(label="Vai trò", choices=Role.choices)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial["role"] = role_for(self.instance)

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
        fields = ("last_name", "first_name", "role", "is_active")
        labels = {"last_name": "Họ và tên đệm", "first_name": "Tên", "is_active": "Cho phép đăng nhập"}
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
                account = form.save()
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
        form.save()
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
        messages.success(request, f"Đã đặt lại mật khẩu cho {account.username}.")
        return redirect("management-list")
    return render(request, "workshop/management_form.html", {
        "form": form, "title": "Đặt lại mật khẩu", "account": account,
    })
