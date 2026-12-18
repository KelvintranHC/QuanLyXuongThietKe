from datetime import timedelta
from re import fullmatch
from secrets import compare_digest, randbelow

from django import forms
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .customer_views import normalized_phone, phone_fingerprint
from .models import CustomerLookupAttempt, Order

LOOKUP_SESSION = "customer_status_lookup"
LOOKUP_DURATION = timedelta(minutes=15)
INVALID_LOOKUP = "Mã đơn hoặc số điện thoại không khớp. Vui lòng kiểm tra lại."


@login_required
@require_safe
def share_lookup(request):
    return render(request, "workshop/lookup_share.html", {
        "lookup_url": request.build_absolute_uri(reverse("order-lookup")),
    })


class OrderLookupForm(forms.Form):
    code = forms.CharField(label="Mã đơn hàng", max_length=22, widget=forms.TextInput(attrs={
        "placeholder": "Ví dụ: XN-00018", "autocapitalize": "characters", "spellcheck": "false",
    }))
    phone = forms.CharField(label="Số điện thoại đặt hàng", max_length=30, widget=forms.TextInput(attrs={
        "type": "tel", "inputmode": "tel", "autocomplete": "tel",
    }))

    def clean_code(self):
        match = fullmatch(r"(?:XN-)?([0-9]{1,19})", self.cleaned_data["code"].upper())
        number = int(match[1]) if match else 0
        if not 0 < number <= 2**63 - 1:
            raise forms.ValidationError("Nhập mã đơn hàng, ví dụ XN-00018.")
        return number

    def clean_phone(self):
        phone = self.cleaned_data["phone"]
        normalized = normalized_phone(phone)
        if not fullmatch(r"\+?[0-9 .()-]+", phone) or not 8 <= len(normalized) <= 15:
            raise forms.ValidationError("Nhập số điện thoại đã dùng khi đặt hàng.")
        return normalized


def reserve_lookup_attempt(code, phone, now):
    if randbelow(64) == 0:
        CustomerLookupAttempt.objects.filter(expires_at__lte=now).delete()
    limits = ((f"order:{code}", 12), (f"phone:{phone}", 20))
    with transaction.atomic():
        attempts = []
        for scope, limit in limits:
            key = salted_hmac(LOOKUP_SESSION, scope, algorithm="sha256").hexdigest()
            attempt, _ = CustomerLookupAttempt.objects.select_for_update().get_or_create(
                pk=key, defaults={"expires_at": now + LOOKUP_DURATION},
            )
            if attempt.expires_at <= now:
                attempt.expires_at = now + LOOKUP_DURATION
                attempt.count = 0
            if attempt.count >= limit:
                return False
            attempts.append(attempt)
        for attempt in attempts:
            attempt.count += 1
            attempt.save(update_fields=["count", "expires_at"])
    return True


@never_cache
@require_http_methods(["GET", "POST"])
def lookup(request):
    form = OrderLookupForm(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        request.session.pop(LOOKUP_SESSION, None)
        if form.is_valid():
            code, phone = form.cleaned_data["code"], form.cleaned_data["phone"]
            now = timezone.now()
            if reserve_lookup_attempt(code, phone, now):
                order = Order.objects.only("pk", "phone").filter(pk=code).first()
                if order and compare_digest(phone, normalized_phone(order.phone)):
                    request.session.cycle_key()
                    request.session[LOOKUP_SESSION] = {
                        "order": order.pk, "phone": phone_fingerprint(order.phone),
                        "expires": int((now + LOOKUP_DURATION).timestamp()),
                    }
                    return redirect("order-lookup-result")
                form.add_error(None, INVALID_LOOKUP)
            else:
                form.add_error(None, "Bạn đã thử nhiều lần. Vui lòng thử lại sau 15 phút.")
    return render(request, "customer/lookup.html", {"form": form})


@never_cache
@require_safe
def lookup_result(request):
    access = request.session.get(LOOKUP_SESSION)
    if access and access["expires"] > timezone.now().timestamp():
        order = Order.objects.prefetch_related("extra_products").filter(pk=access["order"]).first()
        if order and compare_digest(access["phone"], phone_fingerprint(order.phone)):
            return render(request, "customer/lookup_result.html", {"order": order, "steps": Order.Status.choices})
    request.session.pop(LOOKUP_SESSION, None)
    return redirect("order-lookup")


@never_cache
@require_POST
def lookup_exit(request):
    request.session.pop(LOOKUP_SESSION, None)
    return redirect("order-lookup")
