from django.db import migrations
from django.db.models import Q


def classify_history(apps, schema_editor):
    Event = apps.get_model("workshop", "OrderEvent")
    events = Event.objects.using(schema_editor.connection.alias)
    events.filter(
        Q(label__in=["Đã lưu báo giá", "Đặt cọc", "Thanh toán còn lại", "Đã chốt tổng tiền"])
        | Q(label__startswith="Đã bàn giao"),
    ).update(audience="business")
    events.filter(
        Q(label__startswith="Đã tải mẫu V") | Q(label__startswith="Mẫu V"),
    ).update(audience="design")


class Migration(migrations.Migration):
    dependencies = [("workshop", "0005_order_assignments_and_event_audience")]
    operations = [migrations.RunPython(classify_history, reverse_code=migrations.RunPython.noop)]
