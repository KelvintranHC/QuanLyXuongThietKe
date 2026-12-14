from datetime import timedelta
from tempfile import TemporaryDirectory
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from workshop.access import Role, set_role
from workshop.models import Order
from .helpers import sample_image


class DesignTests(TestCase):
    def setUp(self):
        files = TemporaryDirectory()
        self.addCleanup(files.cleanup)
        override = self.settings(MEDIA_ROOT=files.name)
        override.enable()
        self.addCleanup(override.disable)
        self.worker = get_user_model().objects.create_user("owner", is_staff=True)
        self.maker = get_user_model().objects.create_user("maker")
        set_role(self.maker, Role.PRODUCTION)
        self.client.force_login(self.worker)
        self.order = Order.objects.create(
            title="Nhẫn Duyên", customer_name="Khách mẫu", phone="0900000002",
            kind=Order.Kind.RING, material="Vàng", assignee=self.worker,
            created_by=self.worker, craftsperson=self.maker, due_date=timezone.localdate() + timedelta(days=4),
        )

    def act(self, action, **data):
        return self.client.post(reverse("order-action", args=[self.order.pk, action]), data, follow=True)

    def add_quote(self, amount=1_000_001):
        return self.act("quote", amount=amount)

    def add_deposit(self, amount, token=None):
        return self.act("deposit", amount=amount, token=token or uuid4())

    def add_design(self):
        self.act("design", image=sample_image(), notes="Điều chỉnh ổ đá")
        return self.order.designs.latest("number")

    def test_deposit_rounds_up_and_retries_do_not_double_count(self):
        self.add_quote()
        self.order.refresh_from_db()
        self.assertEqual(self.order.required_deposit, 300001)
        token = uuid4()
        self.add_deposit(300000, token)
        self.add_deposit(300000, token)
        self.assertEqual(self.order.payments.count(), 1)
        self.assertContains(self.add_quote(1_100_000), "Báo giá đã khóa")
        self.assertContains(self.add_deposit(800000), "vượt quá")

    def test_production_requires_cleared_deposit_assignment_and_latest_approval(self):
        self.add_quote()
        first = self.add_design()
        self.act("design-review", version=first.pk, decision="approved")
        self.assertContains(self.act("start"), "Chưa nhận đủ tiền cọc")
        self.add_deposit(300001)
        second = self.add_design()
        self.assertContains(self.act("design-review", version=first.pk, decision="approved"), "phiên bản mới nhất")
        self.assertContains(self.act("start"), "Mẫu mới nhất chưa được duyệt")
        self.act("design-review", version=second.pk, decision="approved")
        self.order.craftsperson = None
        self.order.save(update_fields=["craftsperson"])
        self.assertContains(self.act("start"), "Phải phân công")
        self.order.craftsperson = self.maker
        self.order.save(update_fields=["craftsperson"])
        self.act("start")
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.MAKING)
        self.assertEqual(self.order.production_design, second)

    def test_images_require_login_and_reason_for_revision(self):
        version = self.add_design()
        self.assertContains(self.act("design-review", version=version.pk, decision="rejected"), "Nhập lý do")
        self.act("design-review", version=version.pk, decision="rejected", note="Đá thấp hơn")
        version.refresh_from_db()
        self.assertEqual(version.review_note, "Đá thấp hơn")
        url = reverse("design-image", args=[self.order.pk, version.pk])
        self.assertEqual(self.client.get(url)["Content-Type"], "image/png")
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)
