from contextvars import ContextVar
from datetime import date, datetime
from pathlib import PurePosixPath

from django.contrib.auth import get_user_model
from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.db.models import FileField, ForeignKey
from django.db.models.signals import post_delete, post_save, pre_save
from django.utils import timezone

from .models import (
    AuditEntry, CustomerAccess, DesignVersion, Order, OrderLine, Payment, ProductImage, ProductType, StaffContact,
)

User = get_user_model()
active_request = ContextVar("audit_request", default=None)
PRODUCT_FIELDS = (
    "title", "product_type_id", "quantity", "unit_price", "material", "color", "engraving",
    "specifications", "reference", "catalog_image_id", "description_image",
)
AUDITED_FIELDS = {
    Order: ("Đơn hàng", (*PRODUCT_FIELDS, "customer_name", "phone", "kind", "customer_address",
            "received_date", "due_date", "needs_attention", "channel", "shipping_code",
            "remaining_payment_method", "assignee_id", "craftsperson_id", "status",
            "quote_amount", "final_amount", "delivery_method", "delivered_at")),
    OrderLine: ("Sản phẩm trong đơn", PRODUCT_FIELDS),
    DesignVersion: ("Mẫu thiết kế", ("number", "image", "notes", "shared_at", "decision", "review_note")),
    Payment: ("Thanh toán", ("kind", "amount", "method")),
    ProductType: ("Loại sản phẩm", ("name", "description", "active")),
    ProductImage: ("Hình ảnh sản phẩm", ("name", "product_type_id", "image", "description", "active")),
    CustomerAccess: ("Liên kết riêng của khách", ("expires_at", "revoked_at")),
    User: ("Tài khoản", ("username", "first_name", "last_name", "is_active", "is_staff")),
    StaffContact: ("Liên hệ nhân viên", ("phone",)),
}
FIELD_LABELS = {
    "status": "Trạng thái", "quote_amount": "Báo giá", "final_amount": "Tổng tiền chốt",
    "delivery_method": "Phương thức giao hàng", "delivered_at": "Thời gian giao",
    "number": "Phiên bản", "image": "Ảnh", "notes": "Ghi chú mẫu", "shared_at": "Thời gian gửi mẫu",
    "decision": "Kết quả duyệt", "review_note": "Phản hồi", "amount": "Số tiền", "method": "Hình thức thu",
    "name": "Tên", "description": "Mô tả", "active": "Đang sử dụng", "first_name": "Tên",
    "last_name": "Họ và tên đệm", "is_active": "Cho phép đăng nhập", "is_staff": "Quản trị",
    "expires_at": "Hiệu lực đến", "revoked_at": "Thời gian thu hồi",
}


def audit_request(get_response):
    def middleware(request):
        context = active_request.set(request)
        try:
            return get_response(request)
        finally:
            active_request.reset(context)
    return middleware


def change(label, before=None, after=None):
    return {"field": label, "before": before, "after": after}


def record(action, target_type, target_label, changes=(), *, actor=None, using=None):
    request = active_request.get()
    if request is None:
        return
    if actor is None:
        actor = request.user
        route = request.resolver_match
        if route and route.url_name == "customer-review":
            actor = None
    AuditEntry.objects.using(using).create(
        action=action, target_type=target_type, target_label=target_label[:220],
        actor=actor.get_username() if actor and actor.is_authenticated else "Khách hàng",
        changes=list(changes),
    )


def target_label(instance):
    if isinstance(instance, Order):
        return instance.code
    if isinstance(instance, DesignVersion):
        return f"XN-{instance.order_id:05d} · Mẫu V{instance.number}"
    if isinstance(instance, (OrderLine, Payment, CustomerAccess)):
        return f"XN-{instance.order_id:05d}"
    if isinstance(instance, StaffContact):
        return instance.user.get_username()
    if isinstance(instance, User):
        return instance.get_username()
    return instance.name


def present_value(field, value, using):
    if value is None or value == "":
        return None
    if isinstance(field, FileField):
        return PurePosixPath(str(value)).name if value else None
    if isinstance(field, ForeignKey):
        item = field.related_model._base_manager.using(using).filter(pk=value).first()
        return str(item) if item is not None else str(value)
    if field.choices:
        return str(dict(field.flatchoices).get(value, value))
    if isinstance(value, bool):
        return "Có" if value else "Không"
    if isinstance(value, datetime):
        return timezone.localtime(value).strftime("%d/%m/%Y %H:%M:%S")
    if isinstance(value, date):
        return value.strftime("%d/%m/%Y")
    return value


def differences(model, fields, before, after, using):
    for name in fields:
        field = model._meta.get_field(name)
        old, new = before.get(name), after.get(name)
        if old != new:
            label = FIELD_LABELS.get(field.name, str(field.verbose_name).capitalize())
            if model is Payment and name == "kind":
                label = "Loại giao dịch"
            old_display, new_display = (present_value(field, value, using) for value in (old, new))
            if old_display is None and new_display is None:
                continue
            yield change(label, old_display, new_display)


def before_save(sender, instance, using, raw=False, **kwargs):
    if raw or active_request.get() is None:
        return
    _, fields = AUDITED_FIELDS[sender]
    instance._audit_before = (
        sender._base_manager.using(using).filter(pk=instance.pk).values(*fields).first()
        if instance.pk is not None else None
    )


def after_save(sender, instance, using, created, raw=False, update_fields=None, **kwargs):
    if raw or active_request.get() is None:
        return
    target_type, fields = AUDITED_FIELDS[sender]
    if update_fields is not None:
        fields = tuple(name for name in fields if name in update_fields or sender._meta.get_field(name).name in update_fields)
    before = instance._audit_before or {}
    after = {name: getattr(instance, name) for name in fields}
    changes = list(differences(sender, fields, before, after, using))
    if created or changes:
        record(AuditEntry.Action.CREATE if created else AuditEntry.Action.UPDATE, target_type, target_label(instance),
               changes, using=using)


def after_delete(sender, instance, using, **kwargs):
    if active_request.get() is None:
        return
    target_type, fields = AUDITED_FIELDS[sender]
    before = {name: getattr(instance, name) for name in fields}
    record(AuditEntry.Action.DELETE, target_type, target_label(instance),
           differences(sender, fields, before, {}, using), using=using)


def login_event(sender, request, user, **kwargs):
    if request is not None and request is active_request.get():
        record(AuditEntry.Action.LOGIN, "Tài khoản", user.get_username(), actor=user)


def logout_event(sender, request, user, **kwargs):
    if user is not None and request is not None and request is active_request.get():
        record(AuditEntry.Action.LOGOUT, "Tài khoản", user.get_username(), actor=user)


def connect_signals():
    for model in AUDITED_FIELDS:
        label = model._meta.label_lower
        pre_save.connect(before_save, sender=model, dispatch_uid=f"workshop.audit.before.{label}")
        post_save.connect(after_save, sender=model, dispatch_uid=f"workshop.audit.after.{label}")
        post_delete.connect(after_delete, sender=model, dispatch_uid=f"workshop.audit.delete.{label}")
    user_logged_in.connect(login_event, dispatch_uid="workshop.audit.login")
    user_logged_out.connect(logout_event, dispatch_uid="workshop.audit.logout")
