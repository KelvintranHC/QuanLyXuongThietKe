from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from workshop.access import Role, set_role
from workshop.models import Order


class MyWorkTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.owner = users.objects.create_user("manager", is_staff=True)
        self.team = {}
        for role in Role.values:
            self.team[role] = users.objects.create_user(role)
            set_role(self.team[role], role)
        self.other = users.objects.create_user("other-sales")
        set_role(self.other, Role.SALES)

        for title, status, days, sales in (
            ("Hoàn tất", Order.Status.DELIVERED, -10, self.team[Role.SALES]),
            ("Cần trước", Order.Status.DESIGN, -1, self.team[Role.SALES]),
            ("Cần sau", Order.Status.MAKING, 3, self.team[Role.SALES]),
            ("Đơn không được giao", Order.Status.DESIGN, 5, self.other),
        ):
            own = sales != self.other
            Order.objects.create(
                title=title, status=status, customer_name="Khách riêng", phone="0900000066",
                kind=Order.Kind.RING, material="Vàng", created_by=self.owner, assignee=sales,
                designer=self.team[Role.DESIGN] if own else None,
                craftsperson=self.team[Role.PRODUCTION] if own else None,
                due_date=timezone.localdate() + timedelta(days=days),
            )

    def test_every_employee_lands_on_own_queue_and_can_browse_done_orders(self):
        url = reverse("my-work")
        for role, employee in self.team.items():
            with self.subTest(role=role):
                self.client.force_login(employee)
                self.assertRedirects(self.client.get(reverse("order-list")), url)
                response = self.client.get(url)
                self.assertContains(response, "Việc của tôi")
                titles = [order.title for order in response.context["orders"]]
                self.assertEqual(titles, ["Cần trước", "Cần sau"])
                if role == Role.SALES:
                    self.assertContains(response, "0900000066")
                else:
                    self.assertNotContains(response, "0900000066")
                self.assertContains(self.client.get(url, {"status": "delivered"}), "Hoàn tất")
                self.assertNotContains(self.client.get(url, {"q": "Đơn không được giao"}), "0900000066")
                if role != Role.SALES:
                    self.assertFalse(self.client.get(url, {"q": "0900000066"}).context["orders"].object_list)

    def test_manager_sees_all_and_staff_navigation_hides_other_sections(self):
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(reverse("order-list")), "Đơn không được giao")
        self.assertRedirects(self.client.get(reverse("my-work")), reverse("order-list"))
        self.client.force_login(self.team[Role.PRODUCTION])
        page = self.client.get(reverse("my-work"))
        self.assertNotContains(page, "Tạo đơn hàng")
        self.assertNotContains(page, reverse("management-list"))
