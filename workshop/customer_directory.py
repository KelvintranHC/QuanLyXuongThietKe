from re import fullmatch

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Case, CharField, Count, F, Func, Max, Prefetch, Q, Sum, Value, When
from django.db.models.functions import Cast, Concat, Substr
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .access import Role, role_for, scoped_orders
from .customer_views import normalized_phone
from .models import Order, OrderLine, Payment
from .overview import orders_with_outstanding


def customer_orders(user):
    role = role_for(user)
    if not user.is_staff and role != Role.SALES:
        raise PermissionDenied
    orders = scoped_orders(Order.objects.all(), user, role)
    return orders.alias(
        phone_digits=Func("phone", Value("[^0-9]"), Value(""), function="REGEXP_REPLACE"),
    ).annotate(
        customer_key=Case(
            When(phone_digits__regex=r"^0084[0-9]{9}$", then=Concat(Value("0"), Substr("phone_digits", 5))),
            When(phone_digits__regex=r"^84[0-9]{9}$", then=Concat(Value("0"), Substr("phone_digits", 3))),
            When(phone_digits__regex=r"^[0-9]{8,15}$", then=F("phone_digits")),
            default=Concat(Value("order-"), Cast("pk", CharField())),
            output_field=CharField(),
        ),
    )


@login_required
@never_cache
@require_safe
def directory(request):
    orders = customer_orders(request.user)
    customers = orders.order_by().values("customer_key").annotate(
        latest_id=Max("pk"),
        order_count=Count("pk", distinct=True),
        spent=Sum("payments__amount", filter=~Q(status=Order.Status.CANCELLED), default=0),
    ).order_by("-latest_id")
    search = request.GET.get("q", "").strip()[:120]
    if search:
        matching_order = Q(customer_name__icontains=search)
        digits = normalized_phone(search)
        if digits and fullmatch(r"\+?[0-9 .()-]+", search):
            matching_order |= Q(customer_key__contains=digits) & ~Q(customer_key__startswith="order-")
        customers = customers.alias(matching_orders=Count("pk", filter=matching_order)).filter(matching_orders__gt=0)
    page = Paginator(customers, 15).get_page(request.GET.get("page"))
    rows = list(page)
    contacts = orders.only("customer_name", "phone", "received_date").in_bulk(row["latest_id"] for row in rows)
    for row in rows:
        row["contact"] = contacts[row["latest_id"]]
    return render(request, "workshop/customer_directory.html", {"customers": page, "search": search})


@login_required
@never_cache
@require_safe
def profile(request, pk):
    all_orders = customer_orders(request.user)
    entry = get_object_or_404(all_orders.only("pk", "phone"), pk=pk)
    orders = all_orders.filter(customer_key=entry.customer_key)
    contact = orders.order_by("-pk").first()
    billable = orders.exclude(status=Order.Status.CANCELLED)
    spent = Payment.objects.filter(order__in=billable.values("pk")).aggregate(total=Sum("amount", default=0))
    outstanding = orders_with_outstanding(billable).aggregate(total=Sum("outstanding_amount", default=0))
    history = orders.select_related("product_type").prefetch_related(
        "payments", Prefetch("extra_products", queryset=OrderLine.objects.select_related("product_type")),
    ).order_by("-received_date", "-pk")
    page = Paginator(history, 10).get_page(request.GET.get("page"))
    return render(request, "workshop/customer_profile.html", {
        "contact": contact, "orders": page,
        "delivered": orders.filter(status=Order.Status.DELIVERED).count(),
        "spent": spent["total"], "outstanding": outstanding["total"],
    })
