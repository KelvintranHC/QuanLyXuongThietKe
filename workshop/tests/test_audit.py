import json
from datetime import timedelta
from urllib.parse import urlsplit
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.db import transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from workshop.access import Role, set_role
from workshop.models import AuditEntry, Order


class AuditTests(TestCase):
    password = "Workshop-Login-2390!"

    def setUp(self):
        users = get_user_model()
        self.admin = users.objects.create_user("quantri", is_staff=True)
        self.sales = users.objects.create_user("kinhdoanh", password=self.password)
        set_role(self.sales, Role.SALES)
        self.worker = users.objects.create_user("thietke")
        set_role(self.worker, Role.PRODUCTION)
        self.order = Order.objects.create(
            title="Áo đặt riêng", customer_name="Khách mẫu", phone="0900000077", material="Vải",
            kind=Order.Kind.OTHER, due_date=timezone.localdate() + timedelta(days=4),
            created_by=self.admin, assignee=self.sales, craftsperson=self.worker, quote_amount=300_000,
        )
        self.audit_url = reverse("management-audit")

    def action(self, name):
        return reverse("order-action", args=[self.order.pk, name])

    def test_sign_in_pdf_and_sign_out_only_for_authorized_requests(self):
        self.assertEqual(self.client.get(self.audit_url).status_code, 302)
        self.assertEqual(self.client.post(reverse("login"), {
            "username": self.sales.username, "password": self.password,
        }).status_code, 302)
        self.assertEqual(self.client.get(self.audit_url).status_code, 403)
        self.assertNotContains(self.client.get(reverse("my-work")), self.audit_url)
        self.assertEqual(self.client.get(reverse("order-detail", args=[self.order.pk])).status_code, 200)
        pdf = reverse("order-invoice", args=[self.order.pk])
        head = self.client.head(pdf)
        self.assertEqual(head.status_code, 200)
        self.assertEqual(b"".join(head.streaming_content), b"")
        response = self.client.get(pdf)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(b"".join(response.streaming_content).startswith(b"%PDF-"))
        self.assertEqual(self.client.post(reverse("logout")).status_code, 302)
        self.assertEqual(list(AuditEntry.objects.order_by("pk").values_list("actor", "action")), [
            (self.sales.username, "login"), (self.sales.username, "pdf"), (self.sales.username, "logout"),
        ])
        self.client.force_login(self.admin)
        page = self.client.get(self.audit_url, {"q": self.sales.username, "action": "pdf"})
        self.assertContains(page, self.order.code)
        self.assertContains(page, "Xuất hóa đơn PDF")
        self.assertNotContains(page, "Đăng xuất</strong>")
        self.assertIn("no-store", page["Cache-Control"])

    def test_status_diff_and_rollback_are_in_the_same_transaction(self):
        self.client.force_login(self.worker)
        self.assertEqual(self.client.post(self.action("start")).status_code, 302)
        entry = AuditEntry.objects.get()
        self.assertEqual(entry.actor, self.worker.username)
        self.assertEqual(entry.target_label, self.order.code)
        self.assertEqual(entry.changes, [{"field": "Trạng thái", "before": "Đang chờ", "after": "Đã nhận đơn"}])
        with self.assertRaisesMessage(RuntimeError, "rollback"):
            with transaction.atomic():
                self.assertEqual(self.client.post(self.action("finish")).status_code, 302)
                raise RuntimeError("rollback")
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.ACCEPTED)
        self.assertEqual(AuditEntry.objects.count(), 1)
        self.client.force_login(self.admin)
        today = timezone.localdate().isoformat()
        page = self.client.get(self.audit_url, {"start": today, "end": today})
        self.assertContains(page, "Đang chờ")
        self.assertContains(page, "Đã nhận đơn")
        invalid = self.client.get(self.audit_url, {"start": "2026-04-02", "end": "2026-04-01"})
        self.assertContains(invalid, "Ngày kết thúc")
        self.assertEqual(len(invalid.context["entries"]), 0)

    def test_creates_payment_and_records_link_revocation_without_tokens(self):
        self.client.force_login(self.sales)
        token = str(uuid4())
        self.assertEqual(self.client.post(self.action("deposit"), {"amount": 100_000, "token": token}).status_code, 302)
        self.assertEqual(self.client.post(self.action("deposit"), {"amount": 100_000, "token": token}).status_code, 302)
        payment = AuditEntry.objects.get(target_type="Thanh toán")
        self.assertIn({"field": "Số tiền", "before": None, "after": 100_000}, payment.changes)
        url = reverse("customer-share", args=[self.order.pk])
        issued = self.client.post(url, {"operation": "issue"})
        secret = urlsplit(issued.context["private_url"]).fragment
        self.assertEqual(self.client.post(url, {"operation": "revoke"}).status_code, 302)
        revoked = AuditEntry.objects.get(target_type="Liên kết riêng của khách", action=AuditEntry.Action.UPDATE)
        self.assertEqual(revoked.changes[0]["field"], "Thời gian thu hồi")
        stored = json.dumps(list(AuditEntry.objects.values()), default=str)
        self.assertNotIn(token, stored)
        self.assertNotIn(secret, stored)
        self.assertNotIn(self.order.customer_access.token_digest, stored)

    def test_catalog_change_and_staff_role_and_password_without_credentials(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(reverse("type-create"), {"name": "Áo khoác", "active": "on"}).status_code, 302)
        self.assertTrue(AuditEntry.objects.filter(action="create", target_label="Áo khoác").exists())
        url = reverse("management-create")
        self.assertEqual(self.client.post(url, {
            "username": "nhanvien-moi", "full_name": "Nguyễn Văn Mẫu", "phone": "0910000011",
            "role": Role.SALES, "password1": self.password, "password2": self.password,
        }).status_code, 302)
        account = get_user_model().objects.get(username="nhanvien-moi")
        self.assertEqual(self.client.post(reverse("management-edit", args=[account.pk]), {
            "full_name": "Nguyễn Văn Mẫu", "phone": "0910000022", "role": Role.PRODUCTION, "is_active": "on",
        }).status_code, 302)
        self.assertEqual(self.client.post(reverse("management-password", args=[account.pk]), {
            "new_password1": "Studio-Reset-6240!", "new_password2": "Studio-Reset-6240!",
        }).status_code, 302)
        self.assertTrue(AuditEntry.objects.filter(target_type="Liên hệ nhân viên", action="update").exists())
        self.assertEqual(AuditEntry.objects.filter(action="role", target_label=account.username).count(), 2)
        self.assertEqual(AuditEntry.objects.get(action="password").changes, [])
        stored = json.dumps(list(AuditEntry.objects.values()), default=str)
        self.assertNotIn(account.password, stored)
        self.assertNotIn(self.password, stored)
        self.assertNotIn("Studio-Reset-6240!", stored)
