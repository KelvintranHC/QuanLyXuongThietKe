from django.db import migrations


def seed_types(apps, schema_editor):
    types = apps.get_model("workshop", "ProductType").objects.using(schema_editor.connection.alias)
    for key, name in (
        ("ring", "Nhẫn"), ("earrings", "Bông tai"), ("necklace", "Dây chuyền"),
        ("bracelet", "Vòng tay"), ("other", "Khác"),
    ):
        types.get_or_create(legacy_kind=key, defaults={"name": name})


class Migration(migrations.Migration):
    dependencies = [("workshop", "0009_product_catalog")]
    operations = [migrations.RunPython(seed_types, reverse_code=migrations.RunPython.noop)]
