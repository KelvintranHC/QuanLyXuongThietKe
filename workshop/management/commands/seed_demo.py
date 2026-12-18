from datetime import timedelta
from uuid import uuid4

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from workshop import workflow
from workshop.access import Role, set_role
from workshop.models import DesignVersion, Order, ProductImage, ProductType


DEMO_PASSWORD = "Net-demo-2026!"
DEMO_CATALOG = (
    (Order.Kind.RING, "Nhẫn vàng đính đá", "Đai vàng mảnh, mặt đá tròn.", "nhan-vang.jpg"),
    (Order.Kind.RING, "Nhẫn bạc xoắn", "Bạc 925, thân xoắn đan nhẹ.", "nhan-bac-xoan.jpg"),
    (Order.Kind.EARRINGS, "Bông tai ngọc trai", "Ngọc trai trắng, dáng giọt.", "bong-tai-ngoc-trai.jpg"),
    (Order.Kind.EARRINGS, "Bông tai vòng vàng", "Vòng trơn, bề mặt đánh bóng.", "bong-tai-vong-vang.jpg"),
    (Order.Kind.NECKLACE, "Dây bạc mặt trăng", "Dây mảnh, mặt trăng lưỡi liềm.", "day-bac-mat-trang.jpg"),
    (Order.Kind.NECKLACE, "Dây vàng mặt đá xanh", "Mặt đá xanh cắt dáng ôvan.", "day-vang-mat-da.jpg"),
    (Order.Kind.BRACELET, "Vòng tay bạc mờ", "Vòng bản mở, bề mặt mờ.", "vong-bac-mo.jpg"),
    (Order.Kind.BRACELET, "Vòng tay vàng mặt lá", "Dây vàng mảnh với mặt lá.", "vong-vang-mat-la.jpg"),
    (Order.Kind.OTHER, "Trâm cài hoa bạc", "Trâm bạc dáng hoa nhiều cánh.", "tram-cai-hoa-bac.jpg"),
    (Order.Kind.OTHER, "Lắc chân ngôi sao", "Dây mảnh đính mặt ngôi sao.", "lac-chan-sao.jpg"),
)


class Command(BaseCommand):
    help = "Tạo dữ liệu mẫu và tài khoản dùng cho môi trường demo cục bộ."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Chỉ chạy seed_demo khi XUONG_DEBUG=1.")
        manager = self.create_account("quanly-demo", "Nguyễn Mai", "Lan", manager=True)
        employee = self.create_account("nhanvien-demo", "Trần Minh", "An", role=Role.SALES)
        self.create_account("thietke-demo", "Phạm Thu", "Hà", role=Role.PRODUCTION)
        maker = self.create_account("chetac-demo", "Lê Hoàng", "Nam", role=Role.PRODUCTION)
        demo_folder = settings.BASE_DIR / "static" / "workshop" / "demo"
        catalog_added = self.seed_catalog(demo_folder)
        order, created = Order.objects.get_or_create(
            created_by=manager, title="Vòng tay Mộc", phone="0900000004",
            defaults={
                "customer_name": "Võ Quỳnh An", "kind": Order.Kind.BRACELET,
                "material": "Bạc 925", "specifications": "Chiều dài 16 cm.",
                "due_date": timezone.localdate() + timedelta(days=7),
                "assignee": employee, "craftsperson": maker,
            },
        )
        if created:
            workflow.log_event(order, manager, "Đã tiếp nhận đơn")
            workflow.set_quote(order, employee, 4_000_000)
            workflow.record_deposit(order, employee, 800_000, uuid4())
            workflow.add_design(order, maker, self.demo_sketch(), "Đã đối chiếu bản vẽ tại xưởng.")
            workflow.review_design(order, employee, order.current_design.pk,
                                   DesignVersion.Decision.APPROVED, "Đã xác nhận mẫu qua điện thoại.")
            workflow.accept_order(order, maker)
            workflow.log_progress(order, maker, "shaping", "Đã kiểm kích thước.")
        self.stdout.write(self.style.SUCCESS(
            f"Đã thêm {int(created)} đơn và {catalog_added} mẫu sản phẩm demo. "
            "Tài khoản: quanly-demo, nhanvien-demo, thietke-demo và chetac-demo."
        ))

    def seed_catalog(self, folder):
        types = {item.legacy_kind: item for item in ProductType.objects.filter(legacy_kind__isnull=False)}
        created = 0
        for kind, name, description, filename in DEMO_CATALOG:
            product_type = types.get(kind)
            if product_type is None or ProductImage.objects.filter(name=name, product_type=product_type).exists():
                continue
            product = ProductImage(name=name, product_type=product_type, description=description)
            with (folder / filename).open("rb") as source:
                product.image.save(filename, File(source))
            created += 1
        return created

    def create_account(self, username, first_name, last_name, manager=False, role=None):
        user, created = get_user_model().objects.get_or_create(username=username, defaults={
            "first_name": first_name, "last_name": last_name,
            "is_staff": manager, "is_superuser": manager,
        })
        if created:
            user.set_password(DEMO_PASSWORD)
            user.save(update_fields=["password"])
            if role:
                set_role(user, role)
        return user

    @staticmethod
    def demo_sketch():
        from io import BytesIO

        from django.core.files.base import ContentFile
        from PIL import Image, ImageDraw

        image = Image.new("RGB", (640, 460), "#f8f4ea")
        draw = ImageDraw.Draw(image)
        metal = "#806e4b"
        draw.ellipse((125, 130, 515, 330), outline="#806e4b", width=10)
        output = BytesIO()
        image.save(output, format="PNG")
        return ContentFile(output.getvalue(), name="phac-thao.png")
