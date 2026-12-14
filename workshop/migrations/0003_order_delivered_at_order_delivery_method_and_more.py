from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('workshop', '0002_order_quote_amount_designversion_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='order',
            name='delivered_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='order',
            name='delivery_method',
            field=models.CharField(blank=True, choices=[('pickup', 'Nhận tại xưởng'), ('shipping', 'Giao tận nơi')], max_length=12),
        ),
        migrations.AddField(
            model_name='order',
            name='final_amount',
            field=models.PositiveBigIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='order',
            name='inspection',
            field=models.CharField(blank=True, choices=[('pass', 'Đạt'), ('repair', 'Cần sửa')], max_length=8),
        ),
    ]
