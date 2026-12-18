from dataclasses import dataclass

from django import forms
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from .access import Role
from .audit import change, record
from .forms import (
    MAX_ORDER_AMOUNT, AmountForm, DeliveryForm, DesignForm, DesignReviewForm, OrderStatusForm, PaymentForm, ProgressForm,
)
from .models import AuditEntry, DesignVersion, Order, OrderEvent, Payment

Status = Order.Status
Decision = DesignVersion.Decision


def log_event(order, actor, label, notes="", *, audience=OrderEvent.Audience.SHARED):
    OrderEvent.objects.create(order=order, actor=actor, label=label, notes=notes, audience=audience)


def change_state(order, status, actor, label, notes="", *, audience=OrderEvent.Audience.SHARED):
    order.status = status
    order.save(update_fields=["status"])
    log_event(order, actor, label, notes, audience=audience)


def set_quote(order, actor, amount):
    if order.quote_amount is not None and order.payments.exists():
        raise ValidationError("Báo giá đã khóa sau khi ghi nhận tiền cọc.")
    if amount < order.total_paid:
        raise ValidationError("Báo giá không được thấp hơn số đã thu.")
    order.quote_amount = amount
    order.save(update_fields=["quote_amount"])
    log_event(order, actor, "Đã lưu báo giá", format_vnd(amount), audience=OrderEvent.Audience.BUSINESS)


def format_vnd(amount):
    return f"{amount:,}".replace(",", ".") + " ₫"


def record_payment(order, actor, amount, token, kind, limit, *, method=""):
    previous = Payment.objects.filter(token=token).first()
    if previous:
        if (previous.order_id, previous.kind, previous.amount) == (order.pk, kind, amount):
            return
        raise ValidationError("Mã ghi nhận đã được sử dụng. Hãy mở lại biểu mẫu.")
    if amount > limit:
        raise ValidationError("Số tiền nhập vượt quá số có thể thu cho đơn.")
    try:
        with transaction.atomic():
            payment = Payment.objects.create(
                order=order, received_by=actor, amount=amount, token=token, kind=kind, method=method,
            )
    except IntegrityError as error:
        if Payment.objects.filter(token=token).exists():
            raise ValidationError("Mã ghi nhận đã được sử dụng. Hãy mở lại biểu mẫu.") from error
        raise
    log_event(order, actor, payment.get_kind_display(), format_vnd(amount), audience=OrderEvent.Audience.BUSINESS)


def deposit_room(order):
    total = order.final_amount if order.final_amount is not None else order.quote_amount
    limit = total if total is not None else MAX_ORDER_AMOUNT
    return limit - order.total_paid


def record_deposit(order, actor, amount, token, method=""):
    record_payment(order, actor, amount, token, Payment.Kind.DEPOSIT, deposit_room(order), method=method)


def add_design(order, actor, image, notes):
    number = order.current_design.number + 1 if order.current_design else 1
    order.designs.create(number=number, uploaded_by=actor, image=image, notes=notes)
    log_event(order, actor, f"Đã tải mẫu V{number}", notes, audience=OrderEvent.Audience.DESIGN)


def review_design(order, actor, version, decision, note):
    latest = order.current_design
    if latest is None or latest.pk != version:
        raise ValidationError("Chỉ được ghi nhận kết quả của phiên bản mới nhất.")
    if latest.decision != Decision.PENDING:
        raise ValidationError("Mẫu này đã có kết quả. Hãy tải phiên bản mới nếu cần điều chỉnh.")
    latest.decision = decision
    latest.review_note = note
    latest.reviewed_by = actor
    latest.reviewed_at = timezone.now()
    latest.save(update_fields=["decision", "review_note", "reviewed_by", "reviewed_at"])
    log_event(order, actor, f"Mẫu V{latest.number} · {latest.get_decision_display()}", note,
              audience=OrderEvent.Audience.DESIGN)


def accept_order(order, actor):
    change_state(order, Status.ACCEPTED, actor, "Đã nhận đơn")


def log_progress(order, actor, stage, note):
    label = dict(ProgressForm.base_fields["stage"].choices)[stage]
    log_event(order, actor, f"Công đoạn · {label}", note)
    changes = [change("Công đoạn", after=label)]
    if note:
        changes.append(change("Ghi chú", after=note))
    record(AuditEntry.Action.PROGRESS, "Đơn hàng", order.code, changes)


def finish_order(order, actor):
    change_state(order, Status.READY, actor, "Đã làm xong · Chờ giao hàng")


def set_final_amount(order, actor, amount):
    if order.final_paid:
        raise ValidationError("Tổng tiền đã khóa sau khi ghi nhận khoản thanh toán cuối.")
    if amount < order.total_paid:
        raise ValidationError("Tổng tiền không được thấp hơn số đã thu.")
    order.final_amount = amount
    order.save(update_fields=["final_amount"])
    log_event(order, actor, "Đã chốt tổng tiền", format_vnd(amount), audience=OrderEvent.Audience.BUSINESS)


def record_final_payment(order, actor, amount, token):
    if order.final_amount is None:
        raise ValidationError("Cần chốt tổng tiền trước khi ghi nhận thanh toán.")
    record_payment(order, actor, amount, token, Payment.Kind.FINAL, order.balance)


def deliver_order(order, actor, method, note):
    order.delivery_method = method
    order.delivered_at = timezone.now()
    order.save(update_fields=["delivery_method", "delivered_at"])
    label = f"Đã giao · {order.get_delivery_method_display()}"
    change_state(order, Status.DELIVERED, actor, label, note, audience=OrderEvent.Audience.BUSINESS)


def correct_order_status(order, actor, status):
    if order.status == status:
        return
    previous = order.get_status_display()
    if status == Status.DELIVERED or order.status == Status.DELIVERED:
        order.delivered_at = timezone.now() if status == Status.DELIVERED else None
        order.delivery_method = ""
        order.save(update_fields=["delivered_at", "delivery_method"])
    change_state(order, status, actor, "Quản trị cập nhật trạng thái", f"{previous} → {Status(status).label}")


@dataclass(frozen=True)
class Action:
    label: str
    form_class: type
    handler: object
    states: tuple
    role: Role | None

    def allowed_for(self, user, role):
        return user.is_staff or (self.role is not None and role == self.role)


ACTIONS = {
    "quote": Action("Lưu báo giá", AmountForm, set_quote, Order.workflow_statuses(), Role.SALES),
    "deposit": Action("Ghi nhận tiền cọc", PaymentForm, record_deposit, (Status.WAITING, Status.ACCEPTED), Role.SALES),
    "design": Action("Tải phiên bản mẫu", DesignForm, add_design, (Status.WAITING, Status.ACCEPTED), Role.PRODUCTION),
    "design-review": Action("Ghi nhận duyệt mẫu", DesignReviewForm, review_design, (Status.WAITING, Status.ACCEPTED), Role.SALES),
    "start": Action("Nhận đơn", forms.Form, accept_order, (Status.WAITING,), Role.PRODUCTION),
    "progress": Action("Ghi tiến độ", ProgressForm, log_progress, (Status.ACCEPTED,), Role.PRODUCTION),
    "finish": Action("Xác nhận đã làm xong", forms.Form, finish_order, (Status.ACCEPTED,), Role.PRODUCTION),
    "final-total": Action("Chốt tổng tiền", AmountForm, set_final_amount, (Status.READY, Status.DELIVERED), Role.SALES),
    "final-payment": Action("Ghi nhận thanh toán", PaymentForm, record_final_payment, (Status.READY, Status.DELIVERED), Role.SALES),
    "deliver": Action("Xác nhận đã giao", DeliveryForm, deliver_order, (Status.READY,), Role.SALES),
    "status": Action("Cập nhật trạng thái", OrderStatusForm, correct_order_status, Order.workflow_statuses(), None),
}
