import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('workshop', '0004_staff_roles'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='order',
            name='craftsperson',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='production_assignments', to=settings.AUTH_USER_MODEL, verbose_name='Người chế tác'),
        ),
        migrations.AddField(
            model_name='order',
            name='designer',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='design_assignments', to=settings.AUTH_USER_MODEL, verbose_name='Người thiết kế'),
        ),
        migrations.AddField(
            model_name='orderevent',
            name='audience',
            field=models.CharField(choices=[('shared', 'Nội bộ'), ('business', 'Kinh doanh'), ('design', 'Thiết kế')], default='shared', max_length=8),
        ),
        migrations.AlterField(
            model_name='order',
            name='assignee',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='assigned_orders', to=settings.AUTH_USER_MODEL, verbose_name='Kinh doanh phụ trách'),
        ),
    ]
