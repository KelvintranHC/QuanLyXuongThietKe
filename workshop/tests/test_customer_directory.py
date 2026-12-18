from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from workshop.access import Role, set_role
from workshop.models import Order, OrderLine, Payment


class CustomerDirectoryTests(TestCase):
    def setUp(self):
        users = get_user_model().objects
        self.manager = users.create_user("manager", is_staff=True)
        self.sales = users.create_user("sales")
        self.production = users.create_user("production")
        set_role(self.sales, Role.SALES)
        set_role(self.production, Role.PRODUCTION)

    def order(self, name, phone, **fields):
        return Order.objects.create(
            customer_name=name, phone=phone, title="Nhẫn mẫu", material="Bạc",
            kind=Order.Kind.RING, due_date=timezone.localdate(), created_by=self.manager,
            **fields,
        )

    def payment(self, order, amount, kind=Payment.Kind.DEPOSIT):
        return Payment.objects.create(order=order, amount=amount, kind=kind, received_by=self.manager)

    def test_directory_search_groups_old_phone_formats_without_losing_other_orders(self):
        old = self.order("Tên lúc đặt trước", "0901 234 567")
        recent = self.order("Tên hiện tại", "+84 901 234 567")
        self.order("Khách khác", "0908 123 456")
        self.payment(old, 50_000)
        self.payment(recent, 200_000)
        self.payment(recent, 50_000, Payment.Kind.FINAL)
        self.client.force_login(self.manager)

        for query in ("Tên lúc đặt trước", "+84 (901) 234-567", "0084901234567", "234567"):
            with self.subTest(query=query):
                response = self.client.get(reverse("client-list"), {"q": query})
                customer, = response.context["customers"]
                self.assertEqual(customer["latest_id"], recent.pk)
                self.assertEqual(customer["order_count"], 2)
                self.assertEqual(customer["spent"], 300_000)
                self.assertContains(response, "Tên hiện tại")
                self.assertNotContains(response, "Khách khác")
                self.assertIn("no-store", response.headers["Cache-Control"])

    def test_profile_shows_each_product_and_only_billable_totals(self):
        delivered = self.order("Khách mẫu", "0901234567", status=Order.Status.DELIVERED, final_amount=500_000)
        quoted = self.order("Khách mẫu", "0084901234567", quote_amount=300_000)
        self.order("Khách mẫu", "0901234567", status=Order.Status.CANCELLED, final_amount=800_000)
        self.payment(delivered, 100_000)
        self.payment(delivered, 50_000, Payment.Kind.FINAL)
        self.payment(quoted, 10_000)
        OrderLine.objects.create(order=delivered, title="Vòng tay theo cỡ", material="Bạc", quantity=2)
        self.client.force_login(self.manager)

        response = self.client.get(reverse("client-profile", args=[delivered.pk]))
        self.assertContains(response, "Vòng tay theo cỡ")
        self.assertContains(response, "×2")
        self.assertContains(response, "Đã hủy")
        self.assertContains(response, "Báo giá")
        self.assertContains(response, "data-order-preview")
        self.assertEqual(response.context["orders"].paginator.count, 3)
        self.assertEqual(response.context["delivered"], 1)
        self.assertEqual(response.context["spent"], 160_000)
        self.assertEqual(response.context["outstanding"], 350_000)

    def test_sales_only_sees_assigned_orders_and_production_cannot_see_profiles(self):
        assigned = self.order("Khách mẫu", "0901234567", assignee=self.sales)
        private = self.order("Tên ngoài phạm vi", "+84901234567", final_amount=1_000_000)
        self.payment(assigned, 10_000)
        self.payment(private, 200_000)
        index = reverse("client-list")
        profile = reverse("client-profile", args=[assigned.pk])

        self.assertRedirects(self.client.get(index), f"/dang-nhap/?next={index}", fetch_redirect_response=False)
        self.client.force_login(self.production)
        self.assertEqual(self.client.get(index).status_code, 403)
        self.assertEqual(self.client.get(profile).status_code, 403)
        self.assertNotContains(self.client.get(reverse("my-work")), f'href="{index}"')
        self.client.force_login(self.sales)
        self.assertContains(self.client.get(reverse("my-work")), f'href="{index}"')
        self.assertEqual(self.client.get(reverse("client-profile", args=[private.pk])).status_code, 404)
        response = self.client.get(profile)
        self.assertNotContains(response, "Tên ngoài phạm vi")
        self.assertEqual(response.context["spent"], 10_000)
        self.assertEqual(response.context["outstanding"], 0)
        self.assertEqual(response.context["orders"].paginator.count, 1)
        self.assertEqual(self.client.get(index).context["customers"][0]["spent"], 10_000)

    def test_old_orders_without_usable_phone_stay_separate(self):
        first = self.order("Thiếu số", "")
        second = self.order("Thiếu số", "—")
        self.client.force_login(self.manager)
        response = self.client.get(reverse("client-list"))
        self.assertEqual([row["latest_id"] for row in response.context["customers"]], [second.pk, first.pk])
        response = self.client.get(reverse("client-profile", args=[first.pk]))
        self.assertEqual(list(response.context["orders"].object_list), [first])
