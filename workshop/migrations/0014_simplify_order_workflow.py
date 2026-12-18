from django.conf import settings
from django.db import migrations, models


def simplify_workflow(apps, schema_editor):
    Order = apps.get_model("workshop", "Order")
    Group = apps.get_model("auth", "Group")
    User = apps.get_model("auth", "User")
    database = schema_editor.connection.alias
    groups = Group.objects.using(database)
    production, _ = groups.get_or_create(name="production")
    members = User.groups.through.objects.using(database)
    design = groups.filter(name="design").first()
    if design:
        designers = members.filter(group_id=design.pk).values_list("user_id", flat=True)
        for user_id in list(designers):
            members.get_or_create(user_id=user_id, group_id=production.pk)
        members.filter(group_id=design.pk).delete()

    workers = User.objects.using(database).filter(is_active=True, is_staff=False, groups=production)
    workers = workers.exclude(groups__name="sales").values("pk")
    orders = Order.objects.using(database)
    orders.filter(status="review").update(status="making")
    orders.filter(designer_id__in=workers).exclude(craftsperson_id__in=workers).update(
        craftsperson_id=models.F("designer_id"),
    )
    orders.filter(craftsperson__isnull=True, designer__isnull=False).update(craftsperson_id=models.F("designer_id"))


class Migration(migrations.Migration):
    dependencies = [("workshop", "0013_order_cancelled_status")]

    operations = [
        migrations.RunPython(simplify_workflow),
        migrations.AlterField(
            model_name="order", name="status",
            field=models.CharField(choices=[
                ("design", "Đang chờ"), ("making", "Đã nhận đơn"), ("ready", "Chờ giao hàng"),
                ("delivered", "Đã giao"), ("cancelled", "Đã hủy"),
            ], default="design", max_length=12),
        ),
        migrations.AlterField(
            model_name="order", name="craftsperson",
            field=models.ForeignKey(
                blank=True, null=True, on_delete=models.PROTECT, related_name="production_assignments",
                to=settings.AUTH_USER_MODEL, verbose_name="Người phụ trách thiết kế và chế tác",
            ),
        ),
    ]
