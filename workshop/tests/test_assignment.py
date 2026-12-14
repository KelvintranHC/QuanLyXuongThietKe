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

User = get_user_model()


class AssignmentTests(TestCase):
    def setUp(self):
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        self.enterContext(self.settings(MEDIA_ROOT=media.name))
        self.manager = User.objects.create_user("manager", is_staff=True)
        self.sales = self.make_user("salesman", Role.SALES)
        self.designer = self.make_user("designer", Role.DESIGN)
        self.maker = self.make_user("maker", Role.PRODUCTION)
        self.other = self.make_user("other", Role.PRODUCTION)
        self.order = Order.objects.create(
            customer_name="Khách riêng tư", phone="0900000055", title="Nhẫn kiểm quyền",
            kind=Order.Kind.RING, material="Bạc", due_date=timezone.localdate() + timedelta(days=3),
            created_by=self.manager, assignee=self.sales,
        )

    @staticmethod
    def make_user(name, role):
        user = User.objects.create_user(name)
        set_role(user, role)
        return user

    def action(self, user, action, data):
        self.client.force_login(user)
        return self.client.post(reverse("order-action", args=[self.order.pk, action]), data)

    def assign(self, **overrides):
        self.client.force_login(self.manager)
        return self.client.post(reverse("order-assignment", args=[self.order.pk]), {
            "assignee": self.sales.pk, "designer": self.designer.pk, "craftsperson": self.maker.pk, **overrides,
        })

    def test_assignment_requires_manager_active_user_and_correct_roles(self):
        url = reverse("order-assignment", args=[self.order.pk])
        self.client.force_login(self.sales)
        self.assertEqual(self.client.post(url, {"designer": self.designer.pk}).status_code, 403)
        wrong = self.assign(designer=self.sales.pk)
        self.assertIn("designer", wrong.context["form"].errors)
        self.maker.is_active = False
        self.maker.save(update_fields=["is_active"])
        self.assertIn("craftsperson", self.assign().context["form"].errors)
        self.maker.is_active = True
        self.maker.save(update_fields=["is_active"])
        self.assertEqual(self.assign().status_code, 302)
        self.order.refresh_from_db()
        self.assertEqual(self.order.designer_id, self.designer.pk)
        self.assertEqual(self.order.craftsperson_id, self.maker.pk)

    def test_role_and_order_scope_apply_to_actions_and_images(self):
        self.assign()
        self.assertEqual(self.action(self.sales, "quote", {"amount": 9_876_543}).status_code, 302)
        self.assertEqual(self.action(self.designer, "quote", {"amount": 123}).status_code, 403)
        self.assertEqual(self.action(self.sales, "design", {"image": sample_image()}).status_code, 403)
        self.assertEqual(self.action(self.designer, "design", {"image": sample_image()}).status_code, 302)
        version = self.order.designs.latest("number")
        image_url = reverse("design-image", args=[self.order.pk, version.pk])
        detail_url = reverse("order-detail", args=[self.order.pk])
        self.assertEqual(self.client.get(image_url).status_code, 200)
        self.assertNotContains(self.client.get(detail_url), "9.876.543")
        self.assertNotContains(self.client.get(detail_url), "0900000055")
        self.client.force_login(self.maker)
        self.assertEqual(self.client.get(image_url).status_code, 404)
        self.assertEqual(self.client.get(reverse("order-create")).status_code, 403)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(detail_url).status_code, 404)
        self.assertEqual(self.client.get(image_url).status_code, 404)
        self.assertEqual(self.action(self.other, "start", {}).status_code, 404)
        self.action(self.sales, "deposit", {"amount": 3_000_000, "token": uuid4()})
        self.action(self.sales, "design-review", {"version": version.pk, "decision": "approved"})
        self.assertEqual(self.action(self.maker, "start", {}).status_code, 302)
        self.assertEqual(self.client.get(image_url).status_code, 200)
        self.assertEqual(self.action(self.maker, "redesign", {"note": "Đổi ni"}).status_code, 302)
        self.assertEqual(self.client.get(image_url).status_code, 404)

    def test_role_change_requires_handoff_and_reassignment_revokes_access(self):
        self.assign()
        edit = reverse("management-edit", args=[self.maker.pk])
        response = self.client.post(edit, {"role": Role.DESIGN, "is_active": "on"})
        self.assertIn("role", response.context["form"].errors)
        self.assertEqual(self.assign(craftsperson=self.other.pk).status_code, 302)
        self.assertEqual(self.client.post(edit, {"role": Role.DESIGN, "is_active": "on"}).status_code, 302)
        self.client.force_login(self.maker)
        self.assertEqual(self.client.get(reverse("order-detail", args=[self.order.pk])).status_code, 404)

    def test_wrong_roles_are_blocked_for_all_workflow_operations(self):
        self.assign()
        permitted = {
            self.sales.pk: ("quote", "deposit", "design-review", "final-total", "final-payment", "deliver"),
            self.designer.pk: ("design",),
            self.maker.pk: ("start", "progress", "send-qc", "qc", "redesign"),
        }
        for user in (self.sales, self.designer, self.maker):
            self.client.force_login(user)
            for action in (item for actions in permitted.values() for item in actions if item not in permitted[user.pk]):
                with self.subTest(user=user.username, action=action):
                    url = reverse("order-action", args=[self.order.pk, action])
                    self.assertEqual(self.client.get(url).status_code, 403)
                    self.assertEqual(self.client.post(url).status_code, 403)

    def test_manager_can_replace_but_not_clear_running_production_assignment(self):
        self.assertEqual(self.assign().status_code, 302)
        self.order.status = Order.Status.MAKING
        self.order.save(update_fields=["status"])
        self.assertIn("craftsperson", self.assign(craftsperson="").context["form"].errors)
        self.assertEqual(self.assign(craftsperson=self.other.pk).status_code, 302)
        data = {"stage": "setting", "note": "Tiếp tục đính đá"}
        self.assertEqual(self.action(self.maker, "progress", data).status_code, 404)
        self.assertEqual(self.action(self.other, "progress", data).status_code, 302)
        self.assertTrue(self.order.events.filter(actor=self.other, notes=data["note"]).exists())
