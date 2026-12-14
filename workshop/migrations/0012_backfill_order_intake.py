from django.db import migrations
from django.utils import timezone


def backfill_intake(apps, schema_editor):
    database = schema_editor.connection.alias
    Order = apps.get_model("workshop", "Order")
    ProductType = apps.get_model("workshop", "ProductType")
    types = dict(ProductType.objects.using(database).values_list("legacy_kind", "pk"))
    orders = Order.objects.using(database).only("pk", "kind", "created_at")
    batch = []
    for order in orders.iterator(chunk_size=500):
        order.product_type_id = types.get(order.kind)
        order.received_date = timezone.localtime(order.created_at).date()
        batch.append(order)
        if len(batch) == 500:
            orders.bulk_update(batch, ["received_date", "product_type"])
            batch.clear()
    if batch:
        orders.bulk_update(batch, ["received_date", "product_type"])


class Migration(migrations.Migration):
    dependencies = [("workshop", "0011_order_intake")]
    operations = [migrations.RunPython(backfill_intake, reverse_code=migrations.RunPython.noop)]
