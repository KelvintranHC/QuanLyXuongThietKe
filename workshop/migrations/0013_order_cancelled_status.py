from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('workshop', '0012_backfill_order_intake'),
    ]

    operations = [
        migrations.AlterField(
            model_name='order',
            name='status',
            field=models.CharField(choices=[('design', 'Thiết kế'), ('making', 'Chế tác'), ('review', 'Kiểm tra'), ('ready', 'Chờ bàn giao'), ('delivered', 'Đã giao'), ('cancelled', 'Đã hủy')], default='design', max_length=12),
        ),
    ]
