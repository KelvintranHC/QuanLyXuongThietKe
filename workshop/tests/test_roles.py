from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from workshop.access import Role, role_for

User = get_user_model()


class RoleTests(TestCase):
    def setUp(self):
        self.manager = User.objects.create_user("owner", is_staff=True)
        self.client.force_login(self.manager)

    def test_manager_can_create_each_role_and_change_it(self):
        for role in Role.values:
            with self.subTest(role=role):
                result = self.client.post(reverse("management-create"), {
                    "username": role, "role": role, "password1": "Local-workshop-3028!",
                    "password2": "Local-workshop-3028!", "is_staff": "on",
                })
                self.assertRedirects(result, reverse("management-list"))
                employee = User.objects.get(username=role)
                self.assertEqual(role_for(employee), role)
                self.assertFalse(employee.is_staff)
        designer = User.objects.get(username=Role.DESIGN)
        self.assertRedirects(self.client.post(reverse("management-edit", args=[designer.pk]), {
            "role": Role.PRODUCTION, "is_active": "on",
        }), reverse("management-list"))
        self.assertEqual(role_for(designer), Role.PRODUCTION)

    def test_role_is_required_and_unknown_roles_are_rejected(self):
        for role in ("", "manager"):
            with self.subTest(role=role):
                result = self.client.post(reverse("management-create"), {
                    "username": "other", "role": role, "password1": "Local-workshop-3028!",
                    "password2": "Local-workshop-3028!",
                })
                self.assertTrue(result.context["form"].errors["role"])
        self.assertFalse(User.objects.filter(username="other").exists())
