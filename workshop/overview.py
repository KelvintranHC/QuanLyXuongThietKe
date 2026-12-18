from collections import defaultdict
from datetime import timedelta

from django.db.models import Count, DecimalField, F, OuterRef, Subquery, Sum, Value
from django.db.models.functions import Cast, Coalesce
from django.http import QueryDict
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_safe

from .access import manager_required
from .models import Order, Payment
from .reporting_period import QUICK_PERIODS, read_period


def orders_with_outstanding(orders):
    amount = DecimalField(max_digits=32, decimal_places=0)
    payments = (
        Payment.objects.filter(order_id=OuterRef("pk")).order_by().values("order_id")
        .annotate(total=Sum("amount")).values("total")
    )
    received = Coalesce(Subquery(payments, output_field=amount), Value(0), output_field=amount)
    # Tính bằng số có dấu để xử lý cả giao dịch cũ có khoản thu vượt tổng tiền.
    balance = Cast(F("final_amount"), amount) - received
    return orders.filter(final_amount__isnull=False).annotate(outstanding_amount=balance).filter(
        outstanding_amount__gt=0,
    )


def receipts(payments):
    totals_by_kind = defaultdict(int)
    totals_by_day = defaultdict(int)
    for timestamp, kind, amount in payments.order_by().values_list("created_at", "kind", "amount").iterator():
        totals_by_kind[kind] += amount
        totals_by_day[timezone.localdate(timestamp)] += amount
    return {
        "total": sum(totals_by_day.values()),
        "deposits": totals_by_kind[Payment.Kind.DEPOSIT],
        "settlements": totals_by_kind[Payment.Kind.FINAL],
    }, totals_by_day


@manager_required
@require_safe
def owner_overview(request):
    today = timezone.localdate()
    period, date_range = read_period(request.GET, today)
    context = {
        "today": today, "period": period, "date_range": date_range,
        "quick_periods": QUICK_PERIODS, "period_filters": QueryDict(),
    }
    if date_range.errors:
        return render(request, "workshop/overview.html", context)

    orders = period.orders(Order.objects.all())
    counts = {
        row["status"]: row["count"]
        for row in orders.values("status").annotate(count=Count("pk")).order_by()
    }
    status_rows = [
        {"code": code, "label": label, "count": counts.get(code, 0)}
        for code, label in Order.Status.choices
    ]
    late = orders.filter(Order.overdue_query(today)).order_by("due_date", "pk")
    overdue_orders = list(late[:5])
    for order in overdue_orders:
        order.days_late = (today - order.due_date).days

    received, received_by_day = receipts(period.payments(Payment.objects.all()))
    day_count = (period.end - period.start).days + 1 if period.start else 0
    full_calendar = 0 < day_count <= 31
    chart_dates = sorted(received_by_day)
    if chart_dates and full_calendar:
        chart_dates = [period.start + timedelta(days=offset) for offset in range(day_count)]

    return render(request, "workshop/overview.html", {
        **context,
        "status_rows": status_rows,
        "total_orders": sum(counts.values()),
        "overdue_count": late.count(),
        "overdue_orders": overdue_orders,
        "received": received,
        "receipt_days": [{"day": day, "total": received_by_day.get(day, 0)} for day in chart_dates],
        "receipt_peak": max(received_by_day.values(), default=0),
        "receipt_full_calendar": full_calendar,
        "outstanding": orders_with_outstanding(orders).aggregate(
            total=Sum("outstanding_amount", default=0), count=Count("pk"),
        ),
    })
