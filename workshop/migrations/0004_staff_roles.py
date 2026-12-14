from django.conf import settings
from django.db import migrations


def create_staff_roles(apps, schema_editor):
    database = schema_editor.connection.alias
    Group = apps.get_model("auth", "Group")
    User = apps.get_model(settings.AUTH_USER_MODEL)
    groups = Group.objects.using(database)
    sales, _ = groups.get_or_create(name="sales")
    groups.get_or_create(name="design")
    groups.get_or_create(name="production")
    employees = User.objects.using(database).filter(is_staff=False, is_superuser=False)
    employees = employees.exclude(groups__name__in=("sales", "design", "production"))
    for employee in employees.iterator():
        employee.groups.add(sales)


class Migration(migrations.Migration):
    dependencies = [
        ("workshop", "0003_order_delivered_at_order_delivery_method_and_more"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [migrations.RunPython(create_staff_roles, reverse_code=migrations.RunPython.noop)]
