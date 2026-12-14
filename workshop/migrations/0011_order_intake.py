import django.core.validators
import django.db.models.deletion
import django.utils.timezone
import workshop.models
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('workshop', '0010_seed_product_types'),
    ]

    operations = [
        migrations.AddField(
            model_name='order',
            name='catalog_image',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='workshop.productimage', verbose_name='Hình có sẵn'),
        ),
        migrations.AddField(
            model_name='order',
            name='channel',
            field=models.CharField(blank=True, choices=[('store', 'Tại cửa hàng'), ('online', 'Online')], max_length=8, verbose_name='Kênh bán'),
        ),
        migrations.AddField(
            model_name='order',
            name='color',
            field=models.CharField(blank=True, max_length=160, verbose_name='Màu sắc'),
        ),
        migrations.AddField(
            model_name='order',
            name='customer_address',
            field=models.TextField(blank=True, max_length=500, verbose_name='Địa chỉ'),
        ),
        migrations.AddField(
            model_name='order',
            name='description_image',
            field=models.ImageField(blank=True, upload_to=workshop.models.reference_path, verbose_name='Ảnh mô tả'),
        ),
        migrations.AddField(
            model_name='order',
            name='engraving',
            field=models.CharField(blank=True, max_length=500, verbose_name='Khắc tên / nội dung cá nhân hóa'),
        ),
        migrations.AddField(
            model_name='order',
            name='needs_attention',
            field=models.BooleanField(default=False, verbose_name='Cần chú ý'),
        ),
        migrations.AddField(
            model_name='order',
            name='product_type',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='workshop.producttype', verbose_name='Loại sản phẩm'),
        ),
        migrations.AddField(
            model_name='order',
            name='quantity',
            field=models.PositiveIntegerField(default=1, validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(9999)], verbose_name='Số lượng'),
        ),
        migrations.AddField(
            model_name='order',
            name='received_date',
            field=models.DateField(default=django.utils.timezone.localdate, verbose_name='Ngày nhận'),
        ),
        migrations.AddField(
            model_name='order',
            name='remaining_payment_method',
            field=models.CharField(blank=True, choices=[('cash', 'Tiền mặt'), ('transfer', 'Chuyển khoản'), ('cod', 'Thu hộ khi giao')], max_length=10, verbose_name='Hình thức thanh toán phần còn lại'),
        ),
        migrations.AddField(
            model_name='order',
            name='shipping_code',
            field=models.CharField(blank=True, max_length=120, verbose_name='Mã vận đơn'),
        ),
        migrations.AddField(
            model_name='order',
            name='unit_price',
            field=models.PositiveBigIntegerField(blank=True, null=True, validators=[django.core.validators.MaxValueValidator(999999999999)], verbose_name='Đơn giá sản phẩm (₫)'),
        ),
        migrations.AddField(
            model_name='payment',
            name='method',
            field=models.CharField(blank=True, choices=[('cash', 'Tiền mặt'), ('transfer', 'Chuyển khoản'), ('cod', 'Thu hộ khi giao')], max_length=10),
        ),
        migrations.AlterField(
            model_name='order',
            name='material',
            field=models.CharField(max_length=500, verbose_name='Chất liệu'),
        ),
        migrations.CreateModel(
            name='OrderLine',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=120, verbose_name='Tên sản phẩm')),
                ('quantity', models.PositiveIntegerField(default=1, validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(9999)], verbose_name='Số lượng')),
                ('unit_price', models.PositiveBigIntegerField(blank=True, null=True, validators=[django.core.validators.MaxValueValidator(999999999999)], verbose_name='Đơn giá sản phẩm (₫)')),
                ('material', models.CharField(max_length=500, verbose_name='Chất liệu')),
                ('color', models.CharField(blank=True, max_length=160, verbose_name='Màu sắc')),
                ('engraving', models.CharField(blank=True, max_length=500, verbose_name='Khắc tên / nội dung cá nhân hóa')),
                ('specifications', models.TextField(blank=True, max_length=2000, verbose_name='Thông số và yêu cầu')),
                ('reference', models.ImageField(blank=True, upload_to=workshop.models.reference_path, verbose_name='Ảnh tham khảo')),
                ('description_image', models.ImageField(blank=True, upload_to=workshop.models.reference_path, verbose_name='Ảnh mô tả')),
                ('catalog_image', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='workshop.productimage', verbose_name='Hình có sẵn')),
                ('order', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='extra_products', to='workshop.order')),
                ('product_type', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='workshop.producttype', verbose_name='Loại sản phẩm')),
            ],
            options={
                'ordering': ['pk'],
            },
        ),
    ]
