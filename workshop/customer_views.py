from datetime import timedelta
from functools import wraps
from hashlib import sha256
from re import sub
from secrets import compare_digest, token_urlsafe

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .access import Role, image_response, role_for, scoped_orders
from .forms import DesignReviewForm, ProgressForm
from .models import CustomerAccess, DesignVersion, Order, OrderEvent
from .workflow import log_event, review_design

PORTAL_SESSION = "customer_order_access"


def token_digest(token):
    return sha256(token.encode("ascii")).hexdigest()


def normalized_phone(phone):
    digits = sub(r"[^0-9]", "", phone)
    if len(digits) == 13 and digits.startswith("0084"):
        return "0" + digits[4:]
    if len(digits) == 11 and digits.startswith("84"):
        return "0" + digits[2:]
    return digits


def phone_fingerprint(phone):
    return salted_hmac(PORTAL_SESSION, normalized_phone(phone), algorithm="sha256").hexdigest()


class CustomerAccessForm(forms.Form):
    token = forms.RegexField(
        r"\A[A-Za-z0-9_-]{43}\Z", label="Mã truy cập", max_length=43,
        widget=forms.TextInput(attrs={"autocomplete": "off", "spellcheck": "false"}),
    )
    phone = forms.CharField(
        label="Số điện thoại đặt hàng", max_length=40,
        widget=forms.TextInput(attrs={"type": "tel", "autocomplete": "off", "inputmode": "tel"}),
    )


def portal_page(view):
    @never_cache
    @wraps(view)
    def protected_page(request, *args, **kwargs):
        try:
            return view(request, *args, **kwargs)
        except Http404:
            return render(request, "customer/unavailable.html", status=404)

    return protected_page


def active_access():
    return CustomerAccess.objects.filter(revoked_at__isnull=True, expires_at__gt=timezone.now())


def customer_order(request, pk, *, lock=False):
    access = request.session.get(PORTAL_SESSION)
    if not access or access["order"] != pk:
        raise Http404
    orders = Order.objects.select_for_update() if lock else Order.objects.all()
    order = get_object_or_404(orders, pk=pk)
    if not compare_digest(access["phone"], phone_fingerprint(order.phone)):
        raise Http404
    if not active_access().filter(order_id=pk, token_digest=access["digest"]).exists():
        raise Http404
    return order


@never_cache
@require_http_methods(["GET", "POST"])
def customer_access(request):
    form = CustomerAccessForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        digest = token_digest(form.cleaned_data["token"])
        grant = active_access().select_related("order").filter(token_digest=digest).first()
        submitted = normalized_phone(form.cleaned_data["phone"])
        if grant and submitted and compare_digest(submitted, normalized_phone(grant.order.phone)):
            request.session.cycle_key()
            request.session[PORTAL_SESSION] = {
                "order": grant.order_id, "digest": digest,
                "phone": phone_fingerprint(grant.order.phone),
            }
            return redirect("customer-detail", pk=grant.order_id)
        form.add_error(None, "Liên kết hoặc số điện thoại không hợp lệ. Hãy kiểm tra hoặc liên hệ xưởng.")
    return render(request, "customer/access.html", {"form": form})


@never_cache
@require_POST
def customer_exit(request):
    request.session.pop(PORTAL_SESSION, None)
    return redirect("customer-access")


def public_order_page(request, order, form=None):
    latest = order.current_design
    visible = order.designs.filter(shared_at__isnull=False).first()
    waiting_for_update = bool(visible and latest and visible.pk != latest.pk)
    can_review = bool(
        visible and not waiting_for_update and order.status in (Order.Status.WAITING, Order.Status.ACCEPTED)
        and visible.decision == DesignVersion.Decision.PENDING
    )
    if form is None and can_review:
        form = DesignReviewForm(initial={"version": visible.pk})
    stage_labels = [f"Công đoạn · {label}" for _, label in ProgressForm.base_fields["stage"].choices]
    progress_updates = order.events.filter(
        audience=OrderEvent.Audience.SHARED, label__in=stage_labels,
    ).values("label", "created_at")[:8]
    return render(request, "customer/detail.html", {
        "order": order, "steps": Order.Status.choices, "version": visible, "progress_updates": progress_updates,
        "waiting_for_update": waiting_for_update, "can_review": can_review, "form": form,
    })


@portal_page
@require_safe
def customer_detail(request, pk):
    return public_order_page(request, customer_order(request, pk))


@portal_page
@require_safe
def customer_design_image(request, pk, version):
    order = customer_order(request, pk)
    design = get_object_or_404(order.designs.filter(shared_at__isnull=False), pk=version)
    return image_response(design.image)


@portal_page
@require_POST
@transaction.atomic
def customer_review(request, pk):
    order = customer_order(request, pk, lock=True)
    form = DesignReviewForm(request.POST)
    if form.is_valid():
        latest = order.current_design
        if (
            order.status not in (Order.Status.WAITING, Order.Status.ACCEPTED) or latest is None or latest.shared_at is None
            or latest.pk != form.cleaned_data["version"] or latest.decision != DesignVersion.Decision.PENDING
        ):
            form.add_error(None, "Phiên bản này không còn chờ phản hồi. Hãy xem mẫu hiện tại.")
        else:
            try:
                review_design(order, None, **form.cleaned_data)
            except ValidationError as error:
                form.add_error(None, error)
            else:
                messages.success(request, "Xưởng đã ghi nhận phản hồi về mẫu của bạn.", extra_tags="customer-feedback")
                return redirect("customer-detail", pk=pk)
    return public_order_page(request, order, form)


def order_for_sharing(request, pk, *, lock=False):
    role = role_for(request.user)
    if not request.user.is_staff and role != Role.SALES:
        raise PermissionDenied
    orders = Order.objects.select_for_update() if lock else Order.objects.all()
    return get_object_or_404(scoped_orders(orders, request.user, role), pk=pk)


@login_required
@require_POST
@transaction.atomic
def publish_customer_design(request, pk, version):
    order = order_for_sharing(request, pk, lock=True)
    design = get_object_or_404(order.designs, pk=version)
    if design != order.current_design:
        messages.error(request, "Chỉ có thể gửi phiên bản mẫu mới nhất cho khách.")
    elif not design.shared_at:
        design.shared_at = timezone.now()
        design.save(update_fields=["shared_at"])
        log_event(
            order, request.user, f"Mẫu V{design.number} · Đã gửi khách",
            audience=OrderEvent.Audience.DESIGN,
        )
        messages.success(request, f"Mẫu V{design.number} đã hiển thị trên trang tra cứu của khách.")
    return redirect("order-detail", pk=pk)


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def manage_customer_access(request, pk):
    order = order_for_sharing(request, pk, lock=request.method == "POST")
    private_url = None

    if request.method == "POST":
        operation = request.POST.get("operation")
        if operation == "issue":
            token = token_urlsafe(32)
            CustomerAccess.objects.update_or_create(order=order, defaults={
                "token_digest": token_digest(token),
                "expires_at": timezone.now() + timedelta(days=30),
                "revoked_at": None,
            })
            log_event(order, request.user, "Đã cấp liên kết tra cứu", audience=OrderEvent.Audience.BUSINESS)
            private_url = request.build_absolute_uri(reverse("customer-access")) + "#" + token
        elif operation == "revoke":
            grant = active_access().filter(order=order).first()
            if grant:
                grant.revoked_at = timezone.now()
                grant.save(update_fields=["revoked_at"])
                log_event(order, request.user, "Đã thu hồi liên kết tra cứu", audience=OrderEvent.Audience.BUSINESS)
                messages.success(request, "Đã thu hồi liên kết tra cứu.")
            return redirect("customer-share", pk=pk)
        else:
            return HttpResponseBadRequest("Yêu cầu không hợp lệ.")

    return render(request, "workshop/customer_share.html", {
        "order": order, "grant": active_access().filter(order=order).first(), "private_url": private_url,
        "lookup_url": request.build_absolute_uri(reverse("order-lookup")),
    })
