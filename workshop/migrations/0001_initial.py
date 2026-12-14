import django.db.models.deletion
import workshop.models
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Order',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('customer_name', models.CharField(max_length=120, verbose_name='Tên khách hàng')),
                ('phone', models.CharField(max_length=20, verbose_name='Số điện thoại')),
                ('title', models.CharField(max_length=120, verbose_name='Tên sản phẩm')),
                ('kind', models.CharField(choices=[('ring', 'Nhẫn'), ('earrings', 'Bông tai'), ('necklace', 'Dây chuyền'), ('bracelet', 'Vòng tay'), ('other', 'Khác')], max_length=15, verbose_name='Loại trang sức')),
                ('material', models.CharField(max_length=100, verbose_name='Chất liệu')),
                ('specifications', models.TextField(blank=True, max_length=2000, verbose_name='Thông số và yêu cầu')),
                ('due_date', models.DateField(verbose_name='Ngày hẹn')),
                ('reference', models.ImageField(blank=True, upload_to=workshop.models.reference_path, verbose_name='Ảnh tham khảo')),
                ('status', models.CharField(choices=[('design', 'Thiết kế'), ('making', 'Chế tác'), ('review', 'Kiểm tra'), ('ready', 'Chờ bàn giao'), ('delivered', 'Đã giao')], default='design', max_length=12)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('assignee', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='assigned_orders', to=settings.AUTH_USER_MODEL, verbose_name='Người phụ trách')),
                ('created_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='opened_orders', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-created_at', '-pk'],
            },
        ),
    ]
