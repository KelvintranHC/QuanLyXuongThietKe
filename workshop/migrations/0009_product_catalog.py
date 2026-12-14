import django.db.models.deletion
import workshop.models
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('workshop', '0008_customer_design_feedback'),
    ]

    operations = [
        migrations.CreateModel(
            name='ProductType',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=120, unique=True, verbose_name='Tên loại')),
                ('description', models.TextField(blank=True, max_length=1500, verbose_name='Thông tin')),
                ('active', models.BooleanField(default=True, verbose_name='Đang sử dụng')),
                ('legacy_kind', models.CharField(blank=True, editable=False, max_length=15, null=True, unique=True)),
            ],
            options={
                'ordering': ['name', 'pk'],
            },
        ),
        migrations.CreateModel(
            name='ProductImage',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=120, verbose_name='Tên sản phẩm')),
                ('image', models.ImageField(upload_to=workshop.models.reference_path, verbose_name='Hình sản phẩm')),
                ('description', models.TextField(blank=True, max_length=1500, verbose_name='Thông tin')),
                ('active', models.BooleanField(default=True, verbose_name='Đang sử dụng')),
                ('product_type', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='images', to='workshop.producttype', verbose_name='Loại sản phẩm')),
            ],
            options={
                'ordering': ['name', 'pk'],
            },
        ),
    ]
