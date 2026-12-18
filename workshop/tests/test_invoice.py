from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from workshop.access import Role, set_role
from workshop.models import Order, OrderLine


class InvoiceTests(TestCase):
    def test_pdf_is_inline_and_follows_business_scope(self):
        users = get_user_model()
        owner = users.objects.create_user("owner", is_staff=True)
        sales = users.objects.create_user("sales")
        designer = users.objects.create_user("designer")
        set_role(sales, Role.SALES)
        set_role(designer, Role.PRODUCTION)
        order = Order.objects.create(
            title="Nhẫn Ánh Trăng", material="Vàng hồng", kind=Order.Kind.RING,
            customer_name="Nguyễn Mai", phone="0900000000", quantity=2, unit_price=100_000,
            due_date=timezone.localdate() + timedelta(days=5), created_by=owner, craftsperson=designer,
            quote_amount=200_000,
        )
        OrderLine.objects.create(order=order, title="Vòng tay", material="Bạc 925", quantity=1)
        url = reverse("order-invoice", args=[order.pk])
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(designer)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertNotContains(self.client.get(reverse("order-detail", args=[order.pk])), url)
        self.client.force_login(sales)
        self.assertEqual(self.client.get(url).status_code, 404)
        order.assignee = sales
        order.save(update_fields=["assignee"])
        for user in (sales, owner):
            self.client.force_login(user)
            response = self.client.get(url, secure=True)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response["Content-Type"], "application/pdf")
            self.assertIn(f'inline; filename="Hoa-don-{order.code}.pdf"', response["Content-Disposition"])
            self.assertEqual(response["Cache-Control"], "private, no-store")
            pdf = b"".join(response.streaming_content)
            self.assertTrue(pdf.startswith(b"%PDF-"))
            self.assertIn(b"/URI (https://testserver/tra-cuu/)", pdf)
