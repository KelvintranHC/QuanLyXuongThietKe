from datetime import date, datetime, timedelta, timezone as utc_zone
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from workshop.access import Role, set_role
from workshop.models import Order, Payment


class OverviewTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user("owner", is_staff=True)

    def create_order(self, title, status, offset, **values):
        return Order.objects.create(
            title=title, status=status, customer_name="Khách mẫu", phone="0900000080",
            kind=Order.Kind.RING, material="Bạc", created_by=self.owner,
            due_date=timezone.localdate() + timedelta(days=offset), **values,
        )

    def test_requires_management_account(self):
        url = reverse("overview")
        self.assertRedirects(self.client.get(url), "/dang-nhap/?next=/tong-quan/")
        for role in Role.values:
            with self.subTest(role=role):
                worker = get_user_model().objects.create_user(role)
                set_role(worker, role)
                self.client.force_login(worker)
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertNotContains(self.client.get(reverse("my-work")), url)

    def test_status_counts_include_empty_states_and_link_to_order_list(self):
        self.create_order("Nhẫn thiết kế", Order.Status.WAITING, 4)
        self.create_order("Đã giao đúng", Order.Status.DELIVERED, 2)
        self.create_order("Vòng đang làm", Order.Status.ACCEPTED, 4)
        self.client.force_login(self.owner)
        response = self.client.get(reverse("overview"))
        self.assertEqual(
            {item["code"]: item["count"] for item in response.context["status_rows"]},
            {"design": 1, "making": 1, "ready": 0, "delivered": 1, "cancelled": 0},
        )
        orders = reverse("order-list")
        self.assertContains(response, f'{orders}?status=ready')
        self.assertContains(response, f'{orders}?status=overdue')

    def test_overdue_is_open_and_before_today_with_oldest_first(self):
        self.create_order("Giao hôm nay", Order.Status.READY, 0)
        self.create_order("Đã giao từ lâu", Order.Status.DELIVERED, -99)
        self.create_order("Giao sau", Order.Status.WAITING, 1)
        for offset in (-2, -9, -1, -7, -3, -4):
            self.create_order(f"Trễ {abs(offset)} ngày", Order.Status.ACCEPTED, offset)
        self.client.force_login(self.owner)
        response = self.client.get(reverse("overview"))
        self.assertEqual(response.context["overdue_count"], 6)
        self.assertEqual(
            [(order.title, order.days_late) for order in response.context["overdue_orders"]],
            [(f"Trễ {days} ngày", days) for days in (9, 7, 4, 3, 2)],
        )
        results = self.client.get(reverse("order-list"), {"status": "overdue"}).context["orders"]
        self.assertEqual(len(results), 6)

    def record_payment(self, order, kind, amount):
        return Payment.objects.create(order=order, kind=kind, amount=amount, received_by=self.owner)

    def test_receipts_and_balance_reconcile_without_using_quotes_or_offsetting_orders(self):
        open_order = self.create_order("Công nợ một phần", Order.Status.READY, 2,
                                       quote_amount=1_200_000, final_amount=1_000_000)
        for kind, amount in ((Payment.Kind.DEPOSIT, 300_000), (Payment.Kind.FINAL, 200_000),
                             (Payment.Kind.FINAL, 100_000)):
            self.record_payment(open_order, kind, amount)
        paid = self.create_order("Đã thu đủ", Order.Status.DELIVERED, 0, final_amount=800_000)
        self.record_payment(paid, Payment.Kind.DEPOSIT, 200_000)
        self.record_payment(paid, Payment.Kind.FINAL, 600_000)
        unfinalized = self.create_order("Chưa chốt", Order.Status.WAITING, 5, quote_amount=9_000_000)
        self.record_payment(unfinalized, Payment.Kind.DEPOSIT, 250_000)
        unpaid = self.create_order("Chưa thu", Order.Status.READY, 1, final_amount=950_000)
        credited = self.create_order("Khoản thu dư cũ", Order.Status.READY, 1, final_amount=10_000)
        self.record_payment(credited, Payment.Kind.FINAL, 20_000)

        self.client.force_login(self.owner)
        response = self.client.get(reverse("overview"))
        self.assertEqual(response.context["received"], {"total": 1_670_000, "deposits": 750_000, "settlements": 920_000})
        self.assertEqual(response.context["outstanding"], {"total": 1_350_000, "count": 2})
        url = reverse("order-list")
        self.assertContains(response, f"{url}?status=outstanding")
        filtered = self.client.get(url, {"status": "outstanding", "q": "Công nợ"})
        self.assertEqual([(order.pk, order.outstanding_amount) for order in filtered.context["orders"]],
                         [(open_order.pk, 400_000)])
        records = self.client.get(url, {"status": "outstanding"}).context["orders"]
        self.assertEqual({order.pk: order.outstanding_amount for order in records},
                         {open_order.pk: 400_000, unpaid.pk: 950_000})
        self.assertContains(self.client.get(url, {"status": "outstanding"}), "950.000 ₫")

    def test_empty_overview_displays_zero_balances(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("overview"))
        self.assertEqual(response.context["received"]["total"], 0)
        self.assertEqual(response.context["outstanding"], {"total": 0, "count": 0})
        self.assertEqual(response.context["total_orders"], 0)
        self.assertContains(response, "Không có khoản thu trong kỳ này.")

    def test_custom_period_uses_intake_for_orders_and_transaction_date_for_receipts(self):
        first = timezone.localdate() - timedelta(days=5)
        last = first + timedelta(days=1)
        inside = self.create_order("Nhận trong kỳ", Order.Status.ACCEPTED, -1,
                                   received_date=last, final_amount=1000)
        outside = self.create_order("Nhận trước kỳ", Order.Status.READY, -2,
                                    received_date=first - timedelta(days=1), final_amount=2000)
        tz = ZoneInfo("Asia/Ho_Chi_Minh")
        for order, amount, day, hour in ((outside, 100, first, 0), (inside, 200, last, 23),
                                         (inside, 300, last + timedelta(days=1), 0)):
            payment = self.record_payment(order, Payment.Kind.FINAL, amount)
            Payment.objects.filter(pk=payment.pk).update(
                created_at=datetime.combine(day, datetime.min.time(), tz).replace(hour=hour),
            )
        self.client.force_login(self.owner)
        params = {"period": "custom", "start": first.isoformat(), "end": last.isoformat()}
        page = self.client.get(reverse("overview"), params)
        self.assertEqual(page.context["total_orders"], 1)
        self.assertEqual(page.context["overdue_count"], 1)
        self.assertEqual(page.context["received"]["total"], 300)
        self.assertEqual(page.context["outstanding"], {"total": 500, "count": 1})
        self.assertContains(page, "Nhận trong kỳ")
        self.assertNotContains(page, "Nhận trước kỳ")
        self.assertContains(page, f"period=custom&amp;start={first}&amp;end={last}")
        filtered = self.client.get(reverse("order-list"), {**params, "status": "overdue"})
        self.assertEqual(list(filtered.context["orders"]), [inside])

    def test_presets_use_local_calendar_boundaries(self):
        self.client.force_login(self.owner)
        periods = {
            "today": (date(2026, 12, 2), date(2026, 12, 2)),
            "week": (date(2026, 11, 30), date(2026, 12, 6)),
            "month": (date(2026, 12, 1), date(2026, 12, 31)),
        }
        with patch("django.utils.timezone.now", return_value=datetime(2026, 12, 1, 19, tzinfo=utc_zone.utc)):
            for period, (start, end) in periods.items():
                with self.subTest(period=period):
                    response = self.client.get(reverse("overview"), {"period": period})
                    self.assertEqual(response.context["period"].start, start)
                    self.assertEqual(response.context["period"].end, end)

    def test_order_period_controls_keep_filters_and_reset_pagination(self):
        self.client.force_login(self.owner)
        url = reverse("order-list")
        response = self.client.get(url, {
            "q": "Nhẫn", "status": "design", "sort": "received", "direction": "asc", "page": 2,
            "period": "custom", "start": "2026-12-01", "end": "2026-12-07",
        })
        params = "q=Nh%E1%BA%ABn&amp;status=design&amp;sort=received&amp;direction=asc"
        self.assertContains(response, f'href="{url}?{params}&amp;period=today"')
        self.assertContains(response, f'href="{url}?{params}"')
        self.assertContains(response, '<details class="period-custom" open>')
        self.assertContains(response, '<input type="hidden" name="direction" value="asc">')
        self.assertNotContains(response, '<input type="hidden" name="page"')

    def test_invalid_custom_range_shows_error_instead_of_unfiltered_totals(self):
        self.client.force_login(self.owner)
        self.create_order("Đơn ngoài kỳ", Order.Status.WAITING, -1)
        for values in ({"start": "2026-12-02", "end": "2026-12-01"},
                       {"start": "2026-12-02"}, {"start": "2026-02-30", "end": "2026-03-01"}):
            with self.subTest(values=values):
                response = self.client.get(reverse("overview"), {"period": "custom", **values})
                self.assertContains(response, 'class="errorlist')
                self.assertNotContains(response, "Tiền đã thu")

    def test_receipt_chart_groups_by_local_date_with_zeros_and_agrees_with_total(self):
        first = date(2026, 12, 1)
        order = self.create_order("Nhẫn mẫu", Order.Status.READY, 1)
        transactions = (
            (Payment.Kind.DEPOSIT, 100, datetime(2026, 11, 30, 17, tzinfo=utc_zone.utc)),
            (Payment.Kind.FINAL, 450, datetime(2026, 12, 1, 15, tzinfo=utc_zone.utc)),
            (Payment.Kind.FINAL, 200, datetime(2026, 12, 3, 12, tzinfo=utc_zone.utc)),
            (Payment.Kind.FINAL, 900, datetime(2026, 12, 3, 17, tzinfo=utc_zone.utc)),
        )
        for kind, amount, timestamp in transactions:
            payment = self.record_payment(order, kind, amount)
            Payment.objects.filter(pk=payment.pk).update(created_at=timestamp)

        self.client.force_login(self.owner)
        url = reverse("overview")
        response = self.client.get(url, {"period": "custom", "start": "2026-12-01", "end": "2026-12-03"})
        rows = response.context["receipt_days"]
        self.assertEqual([(row["day"], row["total"]) for row in rows],
                         [(first, 550), (first + timedelta(days=1), 0), (first + timedelta(days=2), 200)])
        self.assertEqual(response.context["received"], {"total": 750, "deposits": 100, "settlements": 650})
        self.assertContains(response, "Tiền đã thu theo ngày")
        self.assertContains(response, "Xem số liệu theo ngày")

        history = self.client.get(url)
        self.assertEqual([row["total"] for row in history.context["receipt_days"]], [550, 200, 900])
        long_range = self.client.get(url, {"period": "custom", "start": "2026-01-01", "end": "2026-12-03"})
        self.assertEqual([row["total"] for row in long_range.context["receipt_days"]], [550, 200])
