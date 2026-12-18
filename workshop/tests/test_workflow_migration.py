from datetime import timedelta
from importlib import import_module
from types import SimpleNamespace
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase
from django.utils import timezone

from workshop.access import Role, role_for, set_role
from workshop.models import Order, Payment


class WorkflowMigrationTests(TestCase):
    def test_legacy_assignments_and_inspection_orders_move_without_losing_payments(self):
        users = get_user_model()
        manager = users.objects.create_user("manager", is_staff=True)
        designer = users.objects.create_user("designer")
        designer.groups.add(Group.objects.get_or_create(name="design")[0])
        maker = users.objects.create_user("maker")
        set_role(maker, Role.PRODUCTION)
        inactive = users.objects.create_user("inactive", is_active=False)
        set_role(inactive, Role.PRODUCTION)
        defaults = {
            "customer_name": "Khách mẫu", "phone": "0900000000", "material": "Bạc",
            "due_date": timezone.localdate() + timedelta(days=1), "created_by": manager, "designer": designer,
        }
        inspection = Order.objects.create(title="Đang kiểm tra", status="review", craftsperson=maker, **defaults)
        waiting = Order.objects.create(title="Mới tiếp nhận", craftsperson=inactive, **defaults)
        unassigned = Order.objects.create(title="Chỉ có thiết kế", **defaults)
        Payment.objects.create(order=inspection, kind=Payment.Kind.DEPOSIT, amount=100_000,
                               token=uuid4(), received_by=manager)

        historical_apps = MigrationExecutor(connection).loader.project_state([
            ("workshop", "0013_order_cancelled_status"),
        ]).apps
        migration = import_module("workshop.migrations.0014_simplify_order_workflow")
        migration.simplify_workflow(historical_apps, SimpleNamespace(connection=connection))

        inspection.refresh_from_db()
        waiting.refresh_from_db()
        unassigned.refresh_from_db()
        self.assertEqual(inspection.status, Order.Status.ACCEPTED)
        self.assertEqual(inspection.craftsperson, maker)
        self.assertEqual(inspection.designer, designer)
        self.assertEqual(inspection.deposit_paid, 100_000)
        self.assertEqual(waiting.craftsperson, designer)
        self.assertEqual(unassigned.craftsperson, designer)
        self.assertEqual(role_for(designer), Role.PRODUCTION)
