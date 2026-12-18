from datetime import timedelta
from tempfile import TemporaryDirectory
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from workshop.access import Role, set_role
from workshop.models import Order, Payment

from .helpers import sample_image


class ProductionTests(TestCase):
    def setUp(self):
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        self.enterContext(self.settings(MEDIA_ROOT=media.name))
        users = get_user_model()
        self.manager = users.objects.create_user("supervisor", is_staff=True)
        self.sales = users.objects.create_user("sales")
        set_role(self.sales, Role.SALES)
        self.worker = users.objects.create_user("craftsperson")
        set_role(self.worker, Role.PRODUCTION)

    def create_order(self, **overrides):
        self.client.force_login(self.manager)
        response = self.client.post(reverse("order-create"), {
            "title": "Nhẫn Hoàng Hôn", "customer_name": "Khách demo", "phone": "0900000005",
            "kind": Order.Kind.RING, "material": "Vàng 14K", "assignee": self.sales.pk,
            "craftsperson": self.worker.pk, "due_date": timezone.localdate() + timedelta(days=3),
            **overrides,
        }, follow=True)
        order = response.context["order"]
        self.assertEqual(order.status, Order.Status.WAITING)
        self.assertContains(response, "Đang chờ")
        return order

    def act(self, order, actor, action, **data):
        self.client.force_login(actor)
        return self.client.post(reverse("order-action", args=[order.pk, action]), data)

    def test_full_workflow_without_deposit_quote_or_design(self):
        order = self.create_order()
        self.assertEqual(self.act(order, self.sales, "start").status_code, 403)
        self.assertEqual(self.act(order, self.worker, "start").status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.ACCEPTED)
        self.assertFalse(order.designs.exists())
        self.assertFalse(order.payments.exists())
        self.assertIsNone(order.quote_amount)

        self.assertEqual(self.act(order, self.worker, "finish").status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.READY)
        self.assertEqual(self.act(order, self.worker, "deliver", method="shipping").status_code, 403)
        self.assertEqual(self.act(order, self.sales, "deliver", method="shipping").status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.DELIVERED)
        self.assertEqual(order.delivery_method, Order.Delivery.SHIPPING)
        self.assertIsNotNone(order.delivered_at)
        self.assertTrue(order.events.filter(actor=self.sales, label__startswith="Đã giao").exists())

    def test_partial_deposit_is_recorded_at_intake_and_settlement_can_follow_delivery(self):
        order = self.create_order(initial_payment=100_000, initial_method="transfer", unit_price=1_000_000)
        payment = order.payments.get()
        self.assertEqual((payment.amount, payment.method, payment.kind), (100_000, "transfer", Payment.Kind.DEPOSIT))
        self.assertEqual(order.total_paid, 100_000)
        self.assertEqual(self.act(order, self.worker, "design", image=sample_image()).status_code, 302)
        self.assertEqual(self.act(order, self.worker, "start").status_code, 302)
        self.assertEqual(self.act(order, self.worker, "progress", stage="setting").status_code, 302)
        self.assertEqual(self.act(order, self.worker, "finish").status_code, 302)
        self.assertEqual(self.act(order, self.sales, "deliver", method="pickup").status_code, 302)
        self.assertEqual(self.act(order, self.sales, "final-total", amount=1_000_000).status_code, 302)
        token = uuid4()
        for _ in range(2):
            self.assertEqual(self.act(order, self.sales, "final-payment", amount=900_000, token=token).status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.total_paid, 1_000_000)
        self.assertEqual(order.payments.count(), 2)
        self.assertEqual(order.balance, 0)

    def test_deposit_can_be_recorded_before_pricing(self):
        order = self.create_order(initial_payment=100_000, initial_method="cash")
        self.assertIsNone(order.quote_amount)
        self.assertEqual(order.deposit_paid, 100_000)
        self.assertContains(self.act(order, self.sales, "quote", amount=99_000), "thấp hơn số đã thu")
        self.assertEqual(self.act(order, self.sales, "quote", amount=500_000).status_code, 302)
        self.assertEqual(self.act(order, self.worker, "start").status_code, 302)

    def test_only_manager_can_jump_forward_and_backward_between_workflow_states(self):
        order = self.create_order(initial_payment=100_000, initial_method="cash")
        for actor in (self.worker, self.sales):
            self.assertEqual(self.act(order, actor, "status", status=Order.Status.DELIVERED).status_code, 403)
        for status in (Order.Status.DELIVERED, Order.Status.WAITING, Order.Status.READY, Order.Status.ACCEPTED):
            self.assertEqual(self.act(order, self.manager, "status", status=status).status_code, 302)
            order.refresh_from_db()
            self.assertEqual(order.status, status)
            self.assertEqual(order.delivered_at is not None, status == Order.Status.DELIVERED)
        self.assertEqual(order.total_paid, 100_000)
        self.assertEqual(order.events.filter(label="Quản trị cập nhật trạng thái", actor=self.manager).count(), 4)
        invalid = self.act(order, self.manager, "status", status=Order.Status.CANCELLED)
        self.assertTrue(invalid.context["form"].errors["status"])

    def test_stale_state_and_post_without_csrf_are_rejected(self):
        order = self.create_order()
        detail = reverse("order-detail", args=[order.pk])
        self.assertRedirects(self.act(order, self.sales, "deliver", method="pickup"), detail)
        protected = Client(enforce_csrf_checks=True)
        protected.force_login(self.worker)
        self.assertEqual(protected.post(reverse("order-action", args=[order.pk, "start"])).status_code, 403)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.WAITING)
