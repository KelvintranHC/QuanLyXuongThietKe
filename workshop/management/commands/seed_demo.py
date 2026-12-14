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
DEMO_ORDERS = (
    ("Nhẫn Ánh Trăng", "Mai Ngọc Linh", Order.Kind.RING, "Vàng 18K", "Ni 12, ổ đá thấp.", 8, "intake"),
    ("Dây chuyền Giọt Sương", "Đỗ Hà Vy", Order.Kind.NECKLACE, "Bạc 925", "Dây dài 42 cm.", 6, "quoted"),
    ("Nhẫn Hổ Phách", "Phạm Minh Thư", Order.Kind.RING, "Vàng 18K", "Ni 13, nhẫn dáng thanh.", 2, "design"),
    ("Vòng tay Mộc", "Võ Quỳnh An", Order.Kind.BRACELET, "Bạc 925", "Chiều dài 16 cm.", -2, "making"),
    ("Bông tai Cánh Mai", "Lê Bảo Châu", Order.Kind.EARRINGS, "Vàng 14K", "Chốt vặn, bề mặt mờ.", 4, "review"),
    ("Dây chuyền Sao Khuya", "Nguyễn Hải Yến", Order.Kind.NECKLACE, "Vàng 18K", "Dây dài 44 cm.", 1, "ready"),
    ("Nhẫn Cát Mịn", "Trần Gia Hân", Order.Kind.RING, "Vàng 18K", "Ni 11, đánh bóng.", -3, "delivered"),
    ("Vòng tay Tơ Nắng", "Phan Yến Nhi", Order.Kind.BRACELET, "Bạc 925", "Mặt dài 16 mm.", 10, "intake"),
    ("Nhẫn Lam Ngọc", "Đinh Linh Giang", Order.Kind.RING, "Vàng 18K", "Ni 12, mẫu mới chờ duyệt.", 6, "design"),
    ("Vòng tay Lá Non", "Lâm Vân Anh", Order.Kind.BRACELET, "Bạc 925", "Vòng kín 16 cm.", 3, "making"),
    ("Bông tai Trăng Non", "Bùi Nhã Phương", Order.Kind.EARRINGS, "Vàng 14K", "Chốt vặn, mặt trơn.", 4, "ready"),
)


class Command(BaseCommand):
    help = "Tạo dữ liệu mẫu và tài khoản dùng cho môi trường demo cục bộ."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Chỉ chạy seed_demo khi XUONG_DEBUG=1.")
        manager = self.create_account("quanly-demo", "Nguyễn Mai", "Lan", manager=True)
        employee = self.create_account("nhanvien-demo", "Trần Minh", "An", role=Role.SALES)
        designer = self.create_account("thietke-demo", "Phạm Thu", "Hà", role=Role.DESIGN)
        maker = self.create_account("chetac-demo", "Lê Hoàng", "Nam", role=Role.PRODUCTION)
        demo_folder = settings.BASE_DIR / "static" / "workshop" / "demo"
        catalog_added = self.seed_catalog(demo_folder)
        photo = demo_folder / "nhan-vang.jpg"
        created = 0
        for idx, (title, customer, kind, material, specs, days, target) in enumerate(DEMO_ORDERS, start=1):
            order, is_new = Order.objects.get_or_create(
                created_by=manager, title=title, phone=f"09000000{idx:02d}",
                defaults={
                    "customer_name": customer, "kind": kind, "material": material,
                    "specifications": specs, "due_date": timezone.localdate() + timedelta(days=days),
                    "assignee": employee if target != "intake" else None,
                    "designer": designer if target != "intake" else None,
                    "craftsperson": maker if target != "intake" else None,
                },
            )
            if not is_new:
                continue
            created += 1
            workflow.log_event(order, manager, "Đã tiếp nhận đơn")
            if idx == 1:
                with photo.open("rb") as source:
                    order.reference.save("nhan-vang.jpg", File(source))
            if target == "intake":
                continue
            price = 3_000_000 + idx * 250_000
            workflow.set_quote(order, employee, price)
            if target == "quoted":
                continue
            workflow.record_deposit(order, employee, order.required_deposit, uuid4())
            if kind == Order.Kind.RING:
                with photo.open("rb") as source:
                    workflow.add_design(order, designer, File(source, name="nhan-vang.jpg"), "Ảnh mẫu thảo luận")
            else:
                workflow.add_design(order, designer, self.demo_sketch(kind), "Đã đối chiếu bản vẽ tại xưởng.")
            if target == "design":
                continue
            workflow.review_design(order, employee, order.current_design.pk,
                                   DesignVersion.Decision.APPROVED, "Đã xác nhận mẫu qua điện thoại.")
            workflow.begin_production(order, maker)
            workflow.log_progress(order, maker, "shaping", "Đã kiểm kích thước.")
            if target == "making":
                continue
            workflow.submit_for_inspection(order, maker)
            if target == "review":
                continue
            workflow.inspect_order(order, maker, Order.Inspection.PASS, "")
            workflow.set_final_amount(order, employee, price + 100_000)
            if target == "delivered":
                workflow.record_final_payment(order, employee, order.balance, uuid4())
                workflow.deliver_order(order, employee, Order.Delivery.PICKUP, "Đã nhận tại xưởng.")
        self.stdout.write(self.style.SUCCESS(
            f"Đã thêm {created} đơn và {catalog_added} mẫu sản phẩm demo. "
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
    def demo_sketch(kind):
        from io import BytesIO

        from django.core.files.base import ContentFile
        from PIL import Image, ImageDraw

        image = Image.new("RGB", (640, 460), "#f8f4ea")
        draw = ImageDraw.Draw(image)
        metal = "#806e4b"
        if kind == Order.Kind.NECKLACE:
            draw.arc((135, 40, 505, 360), 16, 164, fill=metal, width=8)
            draw.polygon([(320, 340), (341, 378), (320, 402), (299, 378)], outline=metal, width=5)
        elif kind == Order.Kind.BRACELET:
            draw.ellipse((125, 130, 515, 330), outline=metal, width=10)
            draw.rounded_rectangle((290, 296, 350, 330), radius=8, fill="#c09d5d")
        else:
            for x in (250, 390):
                draw.arc((x - 22, 122, x + 22, 188), 180, 355, fill=metal, width=5)
                draw.ellipse((x - 33, 178, x + 33, 278), outline=metal, width=8)
        output = BytesIO()
        image.save(output, format="PNG")
        return ContentFile(output.getvalue(), name="phac-thao.png")
