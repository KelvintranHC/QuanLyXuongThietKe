from datetime import timedelta
from tempfile import TemporaryDirectory
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from workshop.access import Role, set_role
from workshop.models import Order
from .helpers import sample_image


class ProductionTests(TestCase):
    def setUp(self):
        files = TemporaryDirectory()
        self.addCleanup(files.cleanup)
        override = self.settings(MEDIA_ROOT=files.name)
        override.enable()
        self.addCleanup(override.disable)
        users = get_user_model()
        self.manager = users.objects.create_user("supervisor", is_staff=True)
        self.employee = users.objects.create_user("sales")
        set_role(self.employee, Role.SALES)
        self.designer = users.objects.create_user("designer")
        set_role(self.designer, Role.DESIGN)
        self.maker = users.objects.create_user("craftsperson")
        set_role(self.maker, Role.PRODUCTION)
        self.client.force_login(self.manager)
        order_data = {
            "title": "Nhẫn Hoàng Hôn", "customer_name": "Khách demo", "phone": "0900000005",
            "kind": Order.Kind.RING, "material": "Vàng 14K", "assignee": self.employee.pk,
            "designer": self.designer.pk, "craftsperson": self.maker.pk,
            "due_date": timezone.localdate() + timedelta(days=3),
        }
        response = self.client.post(reverse("order-create"), order_data, follow=True)
        self.order = response.context["order"]

    def act(self, slug, **data):
        production_actions = {"start", "progress", "send-qc", "qc", "redesign"}
        user = self.maker if slug in production_actions else self.designer if slug == "design" else self.employee
        self.client.force_login(user)
        url = reverse("order-action", args=[self.order.pk, slug])
        return self.client.post(url, data, follow=True)

    def setup_production(self):
        self.client.force_login(self.employee)
        self.act("quote", amount=4_000_000)
        self.act("deposit", amount=1_200_000, token=uuid4())
        self.act("design", image=sample_image(), notes="Phương án đầu")
        first = self.order.designs.latest("number")
        self.act("design-review", version=first.pk, decision="rejected", note="Hạ ổ đá")
        self.act("design", image=sample_image(), notes="Đã hạ ổ đá")
        second = self.order.designs.latest("number")
        self.act("design-review", version=second.pk, decision="approved")
        self.act("start")
        self.order.refresh_from_db()
        self.assertEqual(self.order.production_design, second)

    def test_rework_and_full_payment_are_required_before_delivery(self):
        self.setup_production()
        self.act("progress", stage="setting", note="Đính đá xong")
        self.act("send-qc")
        self.assertContains(self.act("qc", result="repair"), "Nhập lý do")
        self.act("qc", result="repair", note="Chỉnh chấu đá")
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.MAKING)
        self.act("progress", stage="polishing", note="Đã chỉnh và đánh bóng")
        self.act("send-qc")
        self.act("qc", result="pass")
        self.act("final-total", amount=4_300_000)
        self.assertContains(self.act("deliver", method="pickup"), "Còn số tiền chưa thanh toán")
        self.assertContains(self.act("final-payment", amount=3_100_001, token=uuid4()), "vượt quá")
        token = uuid4()
        self.act("final-payment", amount=3_100_000, token=token)
        self.act("final-payment", amount=3_100_000, token=token)
        self.assertContains(self.act("final-total", amount=4_500_000), "Tổng tiền đã khóa")
        self.act("deliver", method="pickup", note="Đã bàn giao tại xưởng")
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.DELIVERED)
        self.assertEqual(self.order.total_paid, 4_300_000)
        self.assertEqual(self.order.balance, 0)
        self.assertEqual(self.order.payments.count(), 2)
        self.assertEqual(self.order.delivery_method, "pickup")
        self.assertTrue(self.order.events.filter(notes="Chỉnh chấu đá").exists())
        self.assertContains(self.act("progress", stage="other", note="Thử lại"), "không phù hợp")

    def test_redesign_must_use_newly_approved_version(self):
        self.setup_production()
        old = self.order.production_design
        self.act("redesign", note="Khách đổi kích thước")
        self.assertContains(self.act("start"), "chưa được duyệt cho lượt chế tác này")
        self.act("design", image=sample_image(), notes="Tăng một ni")
        new = self.order.designs.latest("number")
        self.act("design-review", version=new.pk, decision="approved")
        self.act("start")
        self.order.refresh_from_db()
        self.assertNotEqual(old, self.order.production_design)
        self.assertEqual(new, self.order.production_design)

    def test_stale_state_and_post_without_csrf_are_rejected(self):
        self.setup_production()
        self.assertContains(self.act("deliver", method="pickup"), "không phù hợp")
        protected = Client(enforce_csrf_checks=True)
        protected.force_login(self.employee)
        self.assertEqual(
            protected.post(reverse("order-action", args=[self.order.pk, "send-qc"])).status_code,
            403,
        )
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.MAKING)
