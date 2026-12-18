from datetime import timedelta

from django.test import Client
from django.urls import reverse
from django.utils import timezone

from workshop.customer_lookup import INVALID_LOOKUP, LOOKUP_SESSION
from workshop.models import CustomerLookupAttempt, Order, OrderLine

from .test_customer_access import CustomerFixture


class CustomerLookupTests(CustomerFixture):
    def setUp(self):
        super().setUp()
        self.lookup = reverse("order-lookup")
        self.result = reverse("order-lookup-result")

    def submit(self, code, phone, client=None):
        return (client or self.client).post(self.lookup, {"code": code, "phone": phone})

    def test_customer_sees_own_order_and_latest_status_without_private_fields(self):
        OrderLine.objects.create(order=self.order, title="Vòng bạc đặt kèm", material="Bạc", quantity=2)
        self.assertRedirects(self.client.get(self.result), self.lookup)
        self.assertRedirects(self.submit(self.order.code.lower(), "+84 900 000 088"), self.result)
        page = self.client.get(self.result, {"pk": self.other.pk})
        self.assertContains(page, self.order.code)
        self.assertContains(page, self.order.title)
        self.assertContains(page, "Vòng bạc đặt kèm")
        self.assertContains(page, "SL 2")
        for hidden in (self.other.title, self.order.customer_name, self.order.phone, self.order.specifications, "Thanh toán"):
            self.assertNotContains(page, hidden)
        self.assertIn("no-store", page["Cache-Control"])
        self.assertEqual(self.client.get(reverse("customer-detail", args=[self.order.pk])).status_code, 404)
        Order.objects.filter(pk=self.order.pk).update(status=Order.Status.READY)
        self.assertContains(self.client.get(self.result), '<span class="badge ready">Chờ giao hàng</span>', html=True)

    def test_wrong_pair_and_unknown_order_have_same_message_and_clears_old_result(self):
        self.assertRedirects(self.submit(str(self.order.pk), self.order.phone), self.result)
        for code in (self.other.code, "XN-999999"):
            self.assertContains(self.submit(code, self.order.phone), INVALID_LOOKUP)
            self.assertRedirects(self.client.get(self.result), self.lookup)
        self.assertContains(self.submit("9999999999999999999", self.order.phone), "Nhập mã đơn hàng")

    def test_expiry_phone_change_and_exit_clear_lookup_without_get_side_effects(self):
        self.assertRedirects(self.submit(self.order.code, self.order.phone), self.result)
        exit_url = reverse("order-lookup-exit")
        self.assertEqual(self.client.get(exit_url).status_code, 405)
        self.assertRedirects(self.client.post(exit_url), self.lookup)
        self.assertRedirects(self.client.get(self.result), self.lookup)
        self.assertRedirects(self.submit(self.order.code, self.order.phone), self.result)
        session = self.client.session
        session[LOOKUP_SESSION] = {**session[LOOKUP_SESSION], "expires": 0}
        session.save()
        self.assertRedirects(self.client.get(self.result), self.lookup)
        self.assertRedirects(self.submit(self.order.code, self.order.phone), self.result)
        Order.objects.filter(pk=self.order.pk).update(phone="0980000011")
        self.assertRedirects(self.client.get(self.result), self.lookup)

    def test_attempt_limit_is_shared_across_sessions_and_expires(self):
        for _ in range(12):
            self.assertContains(self.submit(self.order.code, self.other.phone, client=Client()), INVALID_LOOKUP)
        self.assertContains(self.submit(self.order.code, self.order.phone, client=Client()), "Bạn đã thử nhiều lần")
        CustomerLookupAttempt.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertRedirects(self.submit(self.order.code, self.order.phone), self.result)

    def test_lookup_requires_csrf_and_sales_can_copy_public_link(self):
        protected = Client(enforce_csrf_checks=True)
        self.assertEqual(self.submit(self.order.code, self.order.phone, client=protected).status_code, 403)
        self.client.force_login(self.sales)
        share = self.client.get(reverse("customer-share", args=[self.order.pk]))
        self.assertContains(share, f'value="http://testserver{self.lookup}"')
        self.assertContains(share, self.order.code)

    def test_employee_menu_opens_share_page_with_copyable_customer_link(self):
        share = reverse("order-lookup-share")
        self.assertEqual(self.client.get(share).status_code, 302)
        for user in (self.owner, self.sales, self.designer):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                page = self.client.get(share, secure=True)
                self.assertContains(page, f'href="{share}" aria-current="page"')
                self.assertContains(page, f'value="https://testserver{self.lookup}"')
                self.assertContains(page, 'data-copy-input="order-lookup-link"')
