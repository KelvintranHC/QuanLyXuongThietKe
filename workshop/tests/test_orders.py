from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from workshop.access import Role, set_role


class OrderTests(TestCase):
    def setUp(self):
        self.manager = get_user_model().objects.create_user("manager", password="Demo-only-01", is_staff=True)
        self.worker = get_user_model().objects.create_user("worker", password="Demo-only-02")
        set_role(self.worker, Role.SALES)
        self.payload = {
            "customer_name": "Nguyễn Minh Anh", "phone": "0900000001",
            "title": "Nhẫn Ánh Trăng", "kind": "ring", "material": "Bạc 925",
            "specifications": "Ni 12", "due_date": timezone.localdate() + timedelta(days=5),
        }

    def test_orders_require_authentication(self):
        self.assertRedirects(self.client.get(reverse("order-list")), "/dang-nhap/?next=/")

    def test_login_with_real_credentials(self):
        response = self.client.post(reverse("login"), {"username": "worker", "password": "Demo-only-02"})
        self.assertRedirects(response, reverse("order-list"), fetch_redirect_response=False)
        self.assertRedirects(self.client.get(reverse("order-list")), reverse("my-work"))

    def test_employee_can_create_and_find_an_order(self):
        self.client.force_login(self.worker)
        response = self.client.post(reverse("order-create"), self.payload, follow=True)
        self.assertContains(response, "Nhẫn Ánh Trăng")
        code = response.context["order"].code
        for query in (code, "Minh Anh", "0900000001"):
            with self.subTest(query=query):
                result = self.client.get(reverse("my-work"), {"q": query})
                self.assertContains(result, "Nhẫn Ánh Trăng")
        result = self.client.get(reverse("my-work"), {"q": "Không tồn tại"})
        self.assertNotContains(result, "Nhẫn Ánh Trăng")

    def test_missing_customer_is_rejected(self):
        self.client.force_login(self.worker)
        response = self.client.post(reverse("order-create"), {**self.payload, "customer_name": ""})
        self.assertFormError(response.context["form"], "customer_name", "Trường này là bắt buộc.")

    def test_order_preview_uses_the_same_details_and_access_rules(self):
        self.client.force_login(self.manager)
        order = self.client.post(reverse("order-create"), self.payload, follow=True).context["order"]
        detail_url = reverse("order-detail", args=[order.pk])
        listing = self.client.get(reverse("order-list"))
        self.assertContains(listing, f'href="{detail_url}" data-order-preview')
        self.assertContains(listing, "data-order-dialog")

        preview = self.client.get(detail_url, {"preview": "1"})
        self.assertTemplateUsed(preview, "workshop/order_detail_content.html")
        self.assertTemplateNotUsed(preview, "base.html")
        self.assertContains(preview, order.title)
        self.assertNotContains(preview, "order-detail-back")
        self.assertIn("no-store", preview.headers["Cache-Control"])
        self.assertContains(self.client.get(detail_url), "order-detail-back")

        unassigned = get_user_model().objects.create_user("unassigned")
        set_role(unassigned, Role.PRODUCTION)
        self.client.force_login(unassigned)
        self.assertEqual(self.client.get(detail_url, {"preview": "1"}).status_code, 404)

    def test_only_manager_can_change_assignment(self):
        self.client.force_login(self.worker)
        order = self.client.post(reverse("order-create"), self.payload, follow=True).context["order"]
        url = reverse("order-assignment", args=[order.pk])
        self.assertEqual(self.client.post(url, {**self.payload, "assignee": self.worker.pk}).status_code, 403)
        self.client.force_login(self.manager)
        self.assertEqual(self.client.post(url, {**self.payload, "assignee": self.worker.pk}).status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.assignee, self.worker)
