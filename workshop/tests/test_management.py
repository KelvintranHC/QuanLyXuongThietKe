from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from workshop.access import Role, set_role

User = get_user_model()


class ManagementTests(TestCase):
    def setUp(self):
        self.manager = User.objects.create_user("quanly", is_staff=True)
        self.employee = User.objects.create_user("nhanvien", first_name="Minh", password="Net-workshop-2026!")
        set_role(self.employee, Role.SALES)

    def test_management_requires_manager_at_each_endpoint(self):
        list_url = reverse("management-list")
        self.assertEqual(self.client.get(list_url).status_code, 302)
        self.client.force_login(self.employee)
        for url in (
            list_url, reverse("management-create"),
            reverse("management-edit", args=[self.employee.pk]),
            reverse("management-password", args=[self.employee.pk]),
        ):
            self.assertEqual(self.client.get(url).status_code, 403)
            if url != list_url:
                self.assertEqual(self.client.post(url).status_code, 403)

    def test_manager_finds_employees_and_can_create_only_staffless_accounts(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse("management-list"), {"q": "Minh"})
        self.assertContains(response, "nhanvien")
        self.assertNotContains(response, 'data-account="quanly"')
        url = reverse("management-create")
        form = self.client.get(url)
        self.assertContains(form, 'type="tel"')
        self.assertNotContains(form, 'name="first_name"')
        result = self.client.post(url, {
            "username": "ketoan", "role": Role.SALES, "full_name": "Nguyễn Linh", "phone": "0900000041",
            "password1": "Studio-quanly-2099!", "password2": "Studio-quanly-2099!",
            "is_staff": "on", "is_superuser": "on",
        })
        employee = User.objects.get(username="ketoan")
        self.assertRedirects(result, reverse("management-list"))
        self.assertFalse(employee.is_staff)
        self.assertFalse(employee.is_superuser)
        self.assertEqual(employee.get_full_name(), "Nguyễn Linh")
        self.assertEqual(employee.staff_contact.phone, "0900000041")
        self.assertTrue(employee.check_password("Studio-quanly-2099!"))
        invalid = self.client.post(url, {"username": "nhanvien", "password1": "123", "password2": "456"})
        self.assertTrue(invalid.context["form"].errors)

        wrong_phone = self.client.post(url, {
            "username": "sai-so", "role": Role.SALES, "phone": "12 - 34 56",
            "password1": "Studio-quanly-2099!", "password2": "Studio-quanly-2099!",
        })
        self.assertIn("phone", wrong_phone.context["form"].errors)
        self.assertFalse(User.objects.filter(username="sai-so").exists())

    def test_profile_can_disable_and_reenable_employee(self):
        employee_client = Client()
        employee_client.force_login(self.employee)
        self.client.force_login(self.manager)
        url = reverse("management-edit", args=[self.employee.pk])
        initial = self.client.get(url).context["form"]
        self.assertEqual(initial["full_name"].value(), "Minh")
        self.assertEqual(initial["phone"].value(), "")
        response = self.client.post(url, {"full_name": "Trần Minh Anh", "phone": "+84 900 000 042", "role": Role.SALES})
        self.assertRedirects(response, reverse("management-list"))
        self.assertEqual(employee_client.get(reverse("order-list")).status_code, 302)
        inactive = self.client.get(reverse("management-list"), {"state": "inactive"})
        self.assertContains(inactive, "Trần Minh Anh")
        edit_form = self.client.get(url).context["form"]
        self.assertEqual(edit_form["phone"].value(), "+84 900 000 042")
        self.client.post(url, {"full_name": "Trần Minh Anh", "phone": "0900000043", "role": Role.SALES, "is_active": "on"})
        self.employee.refresh_from_db()
        self.assertEqual(self.employee.staff_contact.phone, "0900000043")
        self.assertTrue(employee_client.login(username="nhanvien", password="Net-workshop-2026!"))

    def test_password_reset_and_manager_accounts_are_protected(self):
        self.client.force_login(self.manager)
        payload = {"new_password1": "Workshop-Change-2070!", "new_password2": "Workshop-Change-2070!"}
        self.assertEqual(self.client.post(reverse("management-password", args=[self.manager.pk]), payload).status_code, 404)
        self.assertEqual(self.client.post(reverse("management-edit", args=[self.manager.pk]), {}).status_code, 404)
        self.assertRedirects(
            self.client.post(reverse("management-password", args=[self.employee.pk]), payload),
            reverse("management-list"),
        )
        self.employee.refresh_from_db()
        self.assertTrue(self.employee.check_password(payload["new_password1"]))
        self.assertFalse(self.employee.check_password("Net-workshop-2026!"))
