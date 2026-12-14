from dataclasses import dataclass

from django import forms
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from .access import Role, role_for
from .forms import (
    AmountForm, DeliveryForm, DesignForm, DesignReviewForm, InspectionForm, NoteForm, PaymentForm, ProgressForm,
)
from .models import DesignVersion, Order, OrderEvent, Payment

Status = Order.Status
Decision = DesignVersion.Decision


def log_event(order, actor, label, notes="", *, audience=OrderEvent.Audience.SHARED):
    OrderEvent.objects.create(order=order, actor=actor, label=label, notes=notes, audience=audience)


def change_state(order, status, actor, label, notes="", *, audience=OrderEvent.Audience.SHARED):
    order.status = status
    order.save(update_fields=["status"])
    log_event(order, actor, label, notes, audience=audience)


def set_quote(order, actor, amount):
    if order.payments.exists():
        raise ValidationError("Báo giá đã khóa sau khi ghi nhận tiền cọc.")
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


def record_deposit(order, actor, amount, token, method=""):
    if order.quote_amount is None:
        raise ValidationError("Cần lưu báo giá trước khi ghi nhận cọc.")
    record_payment(order, actor, amount, token, Payment.Kind.DEPOSIT, order.quote_amount - order.deposit_paid, method=method)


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


def begin_production(order, actor):
    if order.required_deposit is None:
        raise ValidationError("Cần lưu báo giá trước khi chế tác.")
    if order.deposit_paid < order.required_deposit:
        raise ValidationError("Chưa nhận đủ tiền cọc để bắt đầu chế tác.")
    latest = order.current_design
    if not latest or latest.decision != Decision.APPROVED or latest.pk == order.production_design_id:
        raise ValidationError("Mẫu mới nhất chưa được duyệt cho lượt chế tác này.")
    if (
        not order.craftsperson_id
        or not order.craftsperson.is_active
        or role_for(order.craftsperson) != Role.PRODUCTION
    ):
        raise ValidationError("Phải phân công người chế tác còn hoạt động.")
    order.production_design = latest
    order.save(update_fields=["production_design"])
    change_state(order, Status.MAKING, actor, f"Bắt đầu chế tác theo mẫu V{latest.number}")


def log_progress(order, actor, stage, note):
    label = dict(ProgressForm.base_fields["stage"].choices)[stage]
    log_event(order, actor, f"Công đoạn · {label}", note)


def submit_for_inspection(order, actor):
    change_state(order, Status.REVIEW, actor, "Đã chuyển kiểm tra chất lượng")


def inspect_order(order, actor, result, note):
    order.inspection = result
    order.save(update_fields=["inspection"])
    if result == Order.Inspection.REPAIR:
        change_state(order, Status.MAKING, actor, "Kiểm tra · Cần sửa", note)
    else:
        change_state(order, Status.READY, actor, "Kiểm tra · Đạt", note)


def return_to_design(order, actor, note):
    order.inspection = ""
    order.save(update_fields=["inspection"])
    change_state(order, Status.DESIGN, actor, "Đã chuyển về thiết kế", note)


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
    if order.inspection != Order.Inspection.PASS:
        raise ValidationError("Thành phẩm phải đạt kiểm tra trước khi bàn giao.")
    if order.final_amount is None:
        raise ValidationError("Cần chốt tổng tiền trước khi bàn giao.")
    if order.balance != 0:
        raise ValidationError("Còn số tiền chưa thanh toán. Hãy thu đủ trước khi bàn giao.")
    order.delivery_method = method
    order.delivered_at = timezone.now()
    order.save(update_fields=["delivery_method", "delivered_at"])
    label = f"Đã bàn giao · {order.get_delivery_method_display()}"
    change_state(order, Status.DELIVERED, actor, label, note, audience=OrderEvent.Audience.BUSINESS)


@dataclass(frozen=True)
class Action:
    label: str
    form_class: type
    handler: object
    states: tuple
    role: Role


ACTIONS = {
    "quote": Action("Lưu báo giá", AmountForm, set_quote, (Status.DESIGN,), Role.SALES),
    "deposit": Action("Ghi nhận tiền cọc", PaymentForm, record_deposit, (Status.DESIGN,), Role.SALES),
    "design": Action("Tải phiên bản mẫu", DesignForm, add_design, (Status.DESIGN,), Role.DESIGN),
    "design-review": Action("Ghi nhận duyệt mẫu", DesignReviewForm, review_design, (Status.DESIGN,), Role.SALES),
    "start": Action("Bắt đầu chế tác", forms.Form, begin_production, (Status.DESIGN,), Role.PRODUCTION),
    "progress": Action("Ghi tiến độ", ProgressForm, log_progress, (Status.MAKING,), Role.PRODUCTION),
    "send-qc": Action("Chuyển kiểm tra", forms.Form, submit_for_inspection, (Status.MAKING,), Role.PRODUCTION),
    "qc": Action("Ghi kết quả kiểm tra", InspectionForm, inspect_order, (Status.REVIEW,), Role.PRODUCTION),
    "redesign": Action("Yêu cầu thiết kế lại", NoteForm, return_to_design, (Status.MAKING, Status.REVIEW), Role.PRODUCTION),
    "final-total": Action("Chốt tổng tiền", AmountForm, set_final_amount, (Status.READY,), Role.SALES),
    "final-payment": Action("Ghi nhận thanh toán", PaymentForm, record_final_payment, (Status.READY,), Role.SALES),
    "deliver": Action("Xác nhận bàn giao", DeliveryForm, deliver_order, (Status.READY,), Role.SALES),
}
