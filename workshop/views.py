import re
from uuid import uuid4

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Prefetch, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .access import Role, image_response, manager_required, role_for, scoped_orders
from .forms import (
    MAX_ORDER_AMOUNT, AssignmentForm, ExtraProductForms, ManagerOrderForm, NoteForm, OrderForm, PaymentForm,
)
from .models import Order, OrderEvent, OrderLine, ProductType
from .overview import orders_with_outstanding
from .reporting_period import QUICK_PERIODS, read_period
from .workflow import ACTIONS, change_state, deposit_room, log_event, record_deposit, set_quote


@login_required
def order_list(request):
    if not request.user.is_staff:
        url = reverse("my-work")
        query = request.GET.urlencode()
        return redirect(f"{url}?{query}" if query else url)
    return order_index(request, my_queue=False)


@login_required
def my_work(request):
    if request.user.is_staff:
        return redirect("order-list")
    return order_index(request, my_queue=True)


def order_index(request, *, my_queue):
    role = role_for(request.user)
    if not request.user.is_staff and not role:
        raise PermissionDenied
    orders = scoped_orders(Order.objects.select_related("assignee", "product_type"), request.user, role)
    show_customer = request.user.is_staff or role == Role.SALES
    if show_customer:
        orders = orders.prefetch_related(Prefetch("extra_products", queryset=OrderLine.objects.select_related("product_type")))
    today = timezone.localdate()
    period, date_range = read_period(request.GET if request.user.is_staff else {}, today)
    orders = orders.none() if date_range.errors else period.orders(orders)
    stats = orders.aggregate(
        total=Count("pk"),
        active=Count("pk", filter=~Q(status__in=Order.closed_statuses())),
        late=Count("pk", filter=Order.overdue_query(today)),
        delivered=Count("pk", filter=Q(status=Order.Status.DELIVERED)),
    )
    search = request.GET.get("q", "").strip()[:120]
    default_status = "active" if my_queue else ""
    status = request.GET.get("status", default_status)
    product_types = ProductType.objects.all() if show_customer else ProductType.objects.none()
    type_id = request.GET.get("product_type", "")
    if show_customer and re.fullmatch(r"[0-9]{1,12}", type_id):
        selected_type = product_types.filter(pk=int(type_id)).first()
    else:
        selected_type = None
    if selected_type:
        filters = Q(product_type=selected_type) | Q(extra_products__product_type=selected_type)
        if selected_type.legacy_kind:
            filters |= Q(product_type__isnull=True, kind=selected_type.legacy_kind)
        orders = orders.filter(filters).distinct()
    code_only = request.GET.get("code_only") == "1"
    if search:
        match = re.fullmatch(r"(?:XN-)?([0-9]{1,15})", search, re.IGNORECASE)
        if code_only:
            orders = orders.filter(pk=int(match.group(1))) if match else orders.none()
        else:
            conditions = Q(title__icontains=search) | Q(extra_products__title__icontains=search)
            if show_customer:
                conditions |= Q(customer_name__icontains=search) | Q(phone__icontains=search)
            if match:
                conditions |= Q(pk=int(match.group(1)))
            orders = orders.filter(conditions).distinct()
    if my_queue and status not in {"active", "all", "overdue", *Order.Status.values}:
        status = default_status
    if my_queue and status == "active":
        orders = orders.exclude(status__in=Order.closed_statuses())
    elif status == "overdue":
        orders = orders.filter(Order.overdue_query(today)).order_by("due_date", "pk")
    elif status == "outstanding" and request.user.is_staff:
        orders = orders_with_outstanding(orders).order_by("-outstanding_amount", "due_date", "pk")
    elif status in Order.Status.values:
        orders = orders.filter(status=status)
    elif status != "all":
        status = ""
    sort = request.GET.get("sort", "")
    direction = "asc" if request.GET.get("direction") == "asc" else "desc"
    sort_fields = {"code": "pk", "received": "received_date", "due": "due_date"}
    if sort in sort_fields:
        prefix = "" if direction == "asc" else "-"
        orders = orders.order_by(prefix + sort_fields[sort], prefix + "pk")
    elif my_queue:
        orders = orders.order_by("due_date", "pk")
    period_filters = request.GET.copy()
    for key in period_filters.keys() - {"q", "status", "product_type", "code_only", "sort", "direction"}:
        del period_filters[key]
    return render(request, "workshop/order_list.html", {
        "orders": Paginator(orders, 10).get_page(request.GET.get("page")),
        "stats": stats, "status": status, "search": search, "states": Order.Status.choices,
        "show_customer": show_customer, "can_create": show_customer, "my_queue": my_queue,
        "work_role": role, "has_filters": bool(search or selected_type or code_only or period.start or date_range.errors) or status != default_status,
        "period": period, "date_range": date_range, "quick_periods": QUICK_PERIODS, "period_filters": period_filters,
        "product_types": product_types, "selected_type": selected_type, "code_only": code_only,
        "sort": sort, "direction": direction,
        "list_url": reverse("my-work" if my_queue else "order-list"),
    })


def intake_total(form, products):
    lines = [form.cleaned_data, *(item.cleaned_data for item in products)]
    if any(line["unit_price"] is None for line in lines):
        total = None
    else:
        total = sum(line["unit_price"] * line["quantity"] for line in lines)
    if total is not None and total > MAX_ORDER_AMOUNT:
        form.add_error(None, "Tổng giá sản phẩm vượt giới hạn số tiền của một đơn.")
    received = form.cleaned_data.get("initial_payment") or 0
    if received:
        if not form.cleaned_data.get("initial_method"):
            form.add_error("initial_method", "Chọn cách nhận khoản tiền này.")
        if total is not None and received > total:
            form.add_error("initial_payment", "Tiền cọc không được vượt tổng giá sản phẩm.")
    return total


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def order_create(request):
    if not request.user.is_staff and role_for(request.user) != Role.SALES:
        raise PermissionDenied
    form_class = ManagerOrderForm if request.user.is_staff else OrderForm
    form = form_class(request.POST or None, request.FILES or None)
    has_products = request.method == "POST" and any(key.startswith("products-") for key in (*request.POST, *request.FILES))
    products = ExtraProductForms(
        request.POST if has_products else None, request.FILES if has_products else None, prefix="products",
    )
    if request.method == "POST":
        main_valid = form.is_valid()
        extras_valid = not has_products or products.is_valid()
        if main_valid and extras_valid:
            extras = [item for item in products if item.cleaned_data and not item.cleaned_data.get("DELETE")]
            total = intake_total(form, extras)
            if not form.errors:
                order = form.save(commit=False)
                order.created_by = request.user
                if not request.user.is_staff:
                    order.assignee = request.user
                order.save()
                for item in extras:
                    product = item.save(commit=False)
                    product.order = order
                    product.save()
                log_event(order, request.user, "Đã tiếp nhận đơn")
                if total:
                    set_quote(order, request.user, total)
                if received := form.cleaned_data.get("initial_payment"):
                    record_deposit(order, request.user, received, uuid4(), form.cleaned_data["initial_method"])
                messages.success(request, f"Đã tạo đơn {order.code}.")
                return redirect("order-detail", pk=order.pk)
    return render(request, "workshop/order_form.html", {"form": form, "products": products, "title": "Tạo đơn hàng"})


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def order_edit(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied
    order = get_object_or_404(Order.objects.select_for_update(), pk=pk)
    if order.status != Order.Status.WAITING:
        messages.error(request, "Thông tin đơn chỉ được sửa khi đơn đang chờ.")
        return redirect("order-detail", pk=pk)
    form = OrderForm(request.POST or None, request.FILES or None, instance=order)
    if request.method == "POST" and form.is_valid():
        form.save()
        log_event(order, request.user, "Đã cập nhật hồ sơ")
        messages.success(request, "Đã cập nhật hồ sơ đơn.")
        return redirect("order-detail", pk=pk)
    return render(request, "workshop/order_form.html", {"form": form, "title": "Chỉnh sửa hồ sơ", "order": order})


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def order_assignment(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied
    orders = Order.objects.select_for_update() if request.method == "POST" else Order.objects
    order = get_object_or_404(orders, pk=pk)
    if order.closed:
        messages.error(request, "Đơn đã đóng chỉ dùng để tra cứu.")
        return redirect("order-detail", pk=pk)

    previous = (order.assignee_id, order.craftsperson_id)
    form = AssignmentForm(request.POST if request.method == "POST" else None, instance=order)
    if request.method == "POST" and form.is_valid():
        form.save()
        if previous != (order.assignee_id, order.craftsperson_id):
            labels = [
                f"{label}: {user.get_full_name() or user.username}" if user else f"{label}: Chưa phân công"
                for label, user in (
                    ("Kinh doanh", order.assignee), ("Thiết kế và chế tác", order.craftsperson),
                )
            ]
            log_event(order, request.user, "Đã cập nhật phân công", " · ".join(labels))
        messages.success(request, "Đã lưu phân công.")
        return redirect("order-detail", pk=pk)
    return render(request, "workshop/action_form.html", {"form": form, "order": order, "title": "Phân công đơn"})


@login_required
@never_cache
def order_detail(request, pk):
    role = role_for(request.user)
    queryset = Order.objects.select_related(
        "assignee", "craftsperson", "created_by", "production_design", "product_type",
    ).prefetch_related(Prefetch("extra_products", queryset=OrderLine.objects.select_related("product_type")))
    show_business = request.user.is_staff or role == Role.SALES
    if show_business:
        queryset = queryset.prefetch_related("payments")
    order = get_object_or_404(scoped_orders(queryset, request.user, role), pk=pk)
    versions = order.designs.select_related("reviewed_by")
    events = order.events.select_related("actor")
    if role == Role.PRODUCTION:
        events = events.exclude(audience=OrderEvent.Audience.BUSINESS)
    allowed_actions = {
        name for name, config in ACTIONS.items()
        if order.status in config.states and config.allowed_for(request.user, role)
    }
    finance_actions = []
    if show_business:
        candidates = (
            ("quote", "Lập báo giá" if order.quote_amount is None else "Sửa báo giá",
             order.quote_amount is None or not order.total_paid),
            ("deposit", "Ghi nhận cọc", deposit_room(order) > 0),
            ("final-total", "Chốt tổng tiền", not order.final_paid),
            ("final-payment", "Ghi nhận thanh toán", (order.balance or 0) > 0),
        )
        finance_actions = [(action, label) for action, label, enabled in candidates if enabled and action in allowed_actions]
    preview = request.GET.get("preview") == "1"
    template = "workshop/order_detail_content.html" if preview else "workshop/order_detail.html"
    return render(request, template, {
        "order": order, "versions": versions, "events": events, "steps": Order.Status.choices,
        "show_business": show_business, "preview": preview,
        "can_cancel": request.user.is_staff and order.status == Order.Status.WAITING and not order.total_paid,
        "allowed_actions": allowed_actions, "finance_actions": finance_actions,
    })


@login_required
def reference_image(request, pk):
    role = role_for(request.user)
    order = get_object_or_404(scoped_orders(Order.objects.all(), request.user, role), pk=pk)
    return image_response(order.reference)


@login_required
def order_product_image(request, pk, purpose, line=None):
    role = role_for(request.user)
    order = get_object_or_404(scoped_orders(Order.objects.all(), request.user, role), pk=pk)
    item = get_object_or_404(order.extra_products, pk=line) if line is not None else order
    if purpose == "anh":
        return image_response(item.reference)
    if purpose == "mo-ta":
        return image_response(item.description_image)
    raise Http404


@manager_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def order_cancel(request, pk):
    orders = Order.objects.select_for_update() if request.method == "POST" else Order.objects
    order = get_object_or_404(orders, pk=pk)
    if order.status != Order.Status.WAITING or order.payments.exists():
        messages.error(request, "Chỉ hủy được đơn đang chờ và chưa thu tiền.")
        return redirect("order-detail", pk=pk)
    form = NoteForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        change_state(order, Order.Status.CANCELLED, request.user, "Đã hủy đơn", form.cleaned_data["note"],
                     audience=OrderEvent.Audience.BUSINESS)
        messages.success(request, "Đã hủy đơn và lưu lịch sử.")
        return redirect("order-detail", pk=pk)
    return render(request, "workshop/action_form.html", {"form": form, "order": order, "title": "Hủy đơn"})


@login_required
def design_image(request, pk, version):
    role = role_for(request.user)
    order = get_object_or_404(scoped_orders(Order.objects.all(), request.user, role), pk=pk)
    return image_response(get_object_or_404(order.designs, pk=version).image)


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def order_action(request, pk, action):
    config = ACTIONS.get(action)
    if config is None:
        raise Http404
    role = role_for(request.user)
    orders = Order.objects.select_for_update() if request.method == "POST" else Order.objects.all()
    order = get_object_or_404(scoped_orders(orders, request.user, role), pk=pk)
    if not config.allowed_for(request.user, role):
        raise PermissionDenied
    if order.status not in config.states:
        messages.error(request, "Thao tác này không phù hợp với trạng thái hiện tại của đơn.")
        return redirect("order-detail", pk=pk)
    initial = {}
    if action == "quote":
        initial["amount"] = order.quote_amount
    elif action == "final-total":
        initial["amount"] = order.final_amount or order.quote_amount
    elif action == "final-payment":
        initial["amount"] = order.balance
    elif action == "status":
        initial["status"] = order.status
    if config.form_class is PaymentForm:
        initial["token"] = uuid4()
    if action == "design-review" and order.current_design:
        initial["version"] = order.current_design.pk
    form = config.form_class(
        request.POST if request.method == "POST" else None,
        request.FILES if request.method == "POST" else None,
        initial=initial,
    )
    if request.method == "POST" and form.is_valid():
        try:
            config.handler(order, request.user, **form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "Đã lưu thay đổi.")
            return redirect("order-detail", pk=pk)
    return render(request, "workshop/action_form.html", {
        "form": form, "order": order, "title": config.label, "action": action,
    })
