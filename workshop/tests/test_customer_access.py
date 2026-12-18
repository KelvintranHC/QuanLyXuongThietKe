from datetime import timedelta
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from workshop.access import Role, set_role
from workshop.models import AuditEntry, DesignVersion, Order
from .helpers import sample_image


class CustomerFixture(TestCase):
    def setUp(self):
        users = get_user_model()
        self.owner = users.objects.create_user("owner", is_staff=True)
        self.sales = users.objects.create_user("sales")
        self.designer = users.objects.create_user("designer")
        set_role(self.sales, Role.SALES)
        set_role(self.designer, Role.PRODUCTION)
        self.order = self.make_order("Nhẫn của khách", "0900000088", self.sales)
        self.other = self.make_order("Vòng của người khác", "0910000088")

    def make_order(self, title, phone, assignee=None):
        return Order.objects.create(
            title=title, customer_name="Tên nội bộ", phone=phone, assignee=assignee,
            kind=Order.Kind.RING, material="Vàng", created_by=self.owner, due_date=timezone.localdate(),
            specifications="Điều khoản nội bộ", craftsperson=self.designer,
        )

    def issue(self, order=None):
        self.client.force_login(self.owner)
        order = order or self.order
        response = self.client.post(reverse("customer-share", args=[order.pk]), {"operation": "issue"})
        self.assertEqual(response.status_code, 200)
        return urlsplit(response.context["private_url"]).fragment

    @staticmethod
    def open_link(client, token, phone):
        return client.post(reverse("customer-access"), {"token": token, "phone": phone})


class CustomerAccessTests(CustomerFixture):
    def test_phone_secret_and_order_isolation(self):
        token = self.issue()
        visitor = Client()
        detail = reverse("customer-detail", args=[self.order.pk])
        self.assertEqual(visitor.get(detail).status_code, 404)
        self.assertContains(self.open_link(visitor, token, self.other.phone), "không hợp lệ")
        self.assertEqual(visitor.get(detail).status_code, 404)
        self.assertRedirects(self.open_link(visitor, token, "+84 900 000 088"), detail)
        page = visitor.get(detail)
        self.assertContains(page, "Nhẫn của khách")
        self.assertNotContains(page, "Điều khoản nội bộ")
        self.assertNotContains(page, "0900000088")
        self.assertEqual(visitor.get(reverse("customer-detail", args=[self.other.pk])).status_code, 404)
        self.assertIn("no-store", page["Cache-Control"])
        self.assertFalse(self.order.customer_access.token_digest == token)

    def test_only_manager_or_assigned_sales_can_issue(self):
        share = reverse("customer-share", args=[self.order.pk])
        self.client.force_login(self.designer)
        self.assertEqual(self.client.post(share, {"operation": "issue"}).status_code, 403)
        self.client.force_login(self.sales)
        self.assertEqual(self.client.post(share, {"operation": "issue"}).status_code, 200)
        self.assertEqual(self.client.get(reverse("customer-share", args=[self.other.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("customer-detail", args=[self.order.pk])).status_code, 404)

    def test_rotation_expiry_revocation_and_exit(self):
        token = self.issue()
        portal = Client()
        detail = reverse("customer-detail", args=[self.order.pk])
        self.assertEqual(self.open_link(portal, token, self.order.phone).status_code, 302)
        second = self.issue()
        self.assertNotEqual(token, second)
        self.assertEqual(portal.get(detail).status_code, 404)
        self.assertContains(self.open_link(portal, token, self.order.phone), "không hợp lệ")
        self.assertEqual(self.open_link(portal, second, self.order.phone).status_code, 302)
        self.assertEqual(portal.post(reverse("customer-exit")).status_code, 302)
        self.assertEqual(portal.get(detail).status_code, 404)

        self.assertEqual(self.open_link(portal, second, self.order.phone).status_code, 302)
        grant = self.order.customer_access
        grant.expires_at = timezone.now() - timedelta(seconds=1)
        grant.save(update_fields=["expires_at"])
        self.assertEqual(portal.get(detail).status_code, 404)
        self.assertContains(self.open_link(portal, second, self.order.phone), "không hợp lệ")

        third = self.issue()
        self.assertEqual(self.open_link(portal, third, self.order.phone).status_code, 302)
        url = reverse("customer-share", args=[self.order.pk])
        self.assertRedirects(self.client.post(url, {"operation": "revoke"}), url)
        self.assertEqual(portal.get(detail).status_code, 404)
        self.assertContains(self.open_link(portal, third, self.order.phone), "không hợp lệ")


class CustomerDesignTests(CustomerFixture):
    def setUp(self):
        super().setUp()
        uploads = TemporaryDirectory()
        self.addCleanup(uploads.cleanup)
        self.enterContext(self.settings(MEDIA_ROOT=uploads.name))
        self.portal = Client()
        self.token = self.issue()
        self.assertEqual(self.open_link(self.portal, self.token, self.order.phone).status_code, 302)
        self.detail = reverse("customer-detail", args=[self.order.pk])
        self.review = reverse("customer-review", args=[self.order.pk])

    def add_version(self, number, order=None):
        return (order or self.order).designs.create(number=number, image=sample_image(), uploaded_by=self.designer,
                                                    notes="Ghi chú kỹ thuật nội bộ")

    def publish(self, version, user=None):
        self.client.force_login(user or self.owner)
        return self.client.post(reverse("customer-publish", args=[version.order_id, version.pk]))

    def image_url(self, version):
        return reverse("customer-design-image", args=[version.order_id, version.pk])

    def feedback(self, version, decision="approved", note=""):
        return self.portal.post(self.review, {"version": version.pk, "decision": decision, "note": note})

    def test_only_explicitly_shared_images_of_this_order_are_visible(self):
        draft = self.add_version(1)
        foreign = self.add_version(1, self.other)
        self.assertEqual(self.publish(draft, self.designer).status_code, 403)
        self.assertEqual(self.portal.get(self.image_url(draft)).status_code, 404)
        self.assertNotContains(self.portal.get(self.detail), self.image_url(draft))
        self.assertEqual(self.publish(draft, self.sales).status_code, 302)
        self.assertEqual(self.publish(foreign).status_code, 302)
        response = self.portal.get(self.image_url(draft))
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response["Cache-Control"])
        next_draft = self.add_version(2)
        self.assertEqual(self.portal.get(self.image_url(next_draft)).status_code, 404)
        self.assertEqual(self.portal.get(self.image_url(foreign)).status_code, 404)
        cross_link = reverse("customer-design-image", args=[self.order.pk, foreign.pk])
        self.assertEqual(self.portal.get(cross_link).status_code, 404)
        self.assertNotContains(self.portal.get(self.detail), "Ghi chú kỹ thuật nội bộ")
        self.assertContains(self.portal.get(self.detail), "Xưởng đang cập nhật mẫu")

    def test_feedback_requires_recent_shared_pending_version_and_reason(self):
        first = self.add_version(1)
        self.assertContains(self.feedback(first), "không còn chờ phản hồi")
        self.publish(first)
        self.assertContains(self.feedback(first, "rejected"), "Nhập lý do")
        self.assertRedirects(self.feedback(first, "rejected", "Hạ ổ đá"), self.detail)
        first.refresh_from_db()
        self.assertEqual(first.review_note, "Hạ ổ đá")
        self.assertEqual(first.decision, DesignVersion.Decision.REJECTED)
        self.assertContains(self.feedback(first), "không còn chờ phản hồi")

        second = self.add_version(2)
        self.publish(second)
        self.assertContains(self.feedback(first), "không còn chờ phản hồi")
        self.assertRedirects(self.feedback(second), self.detail)
        self.assertContains(self.feedback(second, "rejected", "Đổi ni"), "không còn chờ phản hồi")
        second.refresh_from_db()
        self.assertEqual(second.decision, DesignVersion.Decision.APPROVED)
        self.assertIsNone(second.reviewed_by)
        self.assertIsNotNone(second.reviewed_at)
        self.assertEqual(self.order.events.filter(actor__isnull=True).count(), 2)
        self.assertEqual(AuditEntry.objects.filter(actor="Khách hàng", target_type="Mẫu thiết kế", action="update").count(), 2)
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(reverse("order-detail", args=[self.order.pk])), "Khách hàng")

    def test_new_draft_and_changes_to_ownership_stop_old_feedback(self):
        first = self.add_version(1)
        self.publish(first)
        self.add_version(2)
        self.assertContains(self.feedback(first), "không còn chờ phản hồi")
        self.order.phone = "0900000077"
        self.order.save(update_fields=["phone"])
        self.assertEqual(self.feedback(first).status_code, 404)
        self.assertEqual(self.portal.get(self.image_url(first)).status_code, 404)
        first.refresh_from_db()
        self.assertEqual(first.decision, DesignVersion.Decision.PENDING)

    def test_feedback_cannot_cross_orders_or_bypass_csrf(self):
        first = self.add_version(1)
        self.publish(first)
        other_version = self.add_version(1, self.other)
        self.publish(other_version)
        data = {"version": other_version.pk, "decision": "approved"}
        other_review = reverse("customer-review", args=[self.other.pk])
        self.assertEqual(self.portal.post(other_review, data).status_code, 404)
        self.assertContains(self.portal.post(self.review, data), "không còn chờ phản hồi")

        protected = Client(enforce_csrf_checks=True)
        protected.cookies = self.portal.cookies.copy()
        valid_data = {"version": first.pk, "decision": "approved"}
        self.assertEqual(protected.post(self.review, valid_data).status_code, 403)
        self.assertEqual(protected.get(self.review).status_code, 405)
        first.refresh_from_db()
        self.assertEqual(first.decision, DesignVersion.Decision.PENDING)

    def test_progress_exposes_stage_and_time_without_internal_notes(self):
        self.order.status = Order.Status.ACCEPTED
        self.order.save(update_fields=["status"])
        self.order.events.create(actor=self.designer, label="Công đoạn · Đính đá", notes="Ghi chú riêng ở công đoạn")
        self.order.events.create(actor=self.owner, label="Đã lưu báo giá", notes="1.200.000 ₫", audience="business")
        self.other.events.create(actor=self.designer, label="Công đoạn · Đánh bóng")
        response = self.portal.get(self.detail)
        self.assertContains(response, "Công đoạn · Đính đá")
        self.assertContains(response, "<time datetime=", html=False)
        self.assertNotContains(response, "Ghi chú riêng ở công đoạn")
        self.assertNotContains(response, "Đánh bóng")
        self.assertNotContains(response, "1.200.000")
