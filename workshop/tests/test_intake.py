from datetime import timedelta
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from workshop.models import Order, ProductImage, ProductType
from .helpers import sample_image


class IntakeTests(TestCase):
    def setUp(self):
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        self.enterContext(self.settings(MEDIA_ROOT=media.name))
        self.owner = get_user_model().objects.create_user("owner", is_staff=True)
        self.client.force_login(self.owner)
        self.kind = ProductType.objects.get(legacy_kind="ring")
        self.other_type = ProductType.objects.get(legacy_kind="necklace")
        self.image = ProductImage.objects.create(name="Nhẫn mẫu", product_type=self.kind, image=sample_image())
        self.today = timezone.localdate()
        self.data = {
            "customer_name": "Khách thử", "phone": "0900000013", "customer_address": "14 Nguyễn Huệ",
            "title": "Nhẫn Sao", "product_type": self.kind.pk,
            "material": "Vàng", "color": "Vàng hồng", "engraving": "Ngày kỷ niệm",
            "quantity": 2, "unit_price": 100_000, "catalog_image": self.image.pk,
            "specifications": "Làm nhám", "received_date": self.today, "due_date": self.today + timedelta(days=4),
            "channel": "online", "needs_attention": "on", "shipping_code": "D-100",
            "initial_payment": 100_000, "initial_method": "transfer", "remaining_payment_method": "cod",
            "products-TOTAL_FORMS": "1", "products-INITIAL_FORMS": "0",
            "products-0-title": "Dây khắc chữ", "products-0-product_type": self.other_type.pk,
            "products-0-material": "Bạc 925", "products-0-quantity": 3, "products-0-unit_price": 50_000,
            "products-0-description_image": sample_image(),
        }

    def post(self, **values):
        return self.client.post(reverse("order-create"), {**self.data, **values})

    def test_create_exposes_preview_for_primary_and_additional_products(self):
        page = self.client.get(reverse("order-create"))
        url = reverse("catalog-image-content", args=[self.image.pk])
        self.assertContains(page, f'data-product-type="{self.kind.pk}" data-preview-url="{url}"', count=2)
        self.assertContains(page, "data-product-preview hidden", count=2)

    def test_creates_full_order_with_multiple_products_and_one_receipt(self):
        extra_image = ProductImage.objects.create(
            name="Dây chuyền mẫu", product_type=self.other_type, image=sample_image(),
        )
        response = self.post(**{"products-0-catalog_image": extra_image.pk})
        self.assertEqual(response.status_code, 302)
        order = Order.objects.get(title="Nhẫn Sao")
        self.assertEqual(order.quote_amount, 350_000)
        self.assertEqual(order.deposit_paid, 100_000)
        self.assertEqual(order.payments.get().method, "transfer")
        self.assertEqual(order.remaining_payment_method, "cod")
        self.assertEqual(order.customer_address, "14 Nguyễn Huệ")
        self.assertEqual(order.reference.name, self.image.image.name)
        product = order.extra_products.get()
        self.assertEqual(product.title, "Dây khắc chữ")
        self.assertEqual(product.quantity, 3)
        self.assertEqual(product.reference.name, extra_image.image.name)
        self.assertTrue(product.description_image)
        self.assertContains(self.client.get(reverse("order-detail", args=[order.pk])), "Dây khắc chữ")

    def test_invalid_payment_and_mismatched_catalog_image_do_not_save(self):
        for values in (
            {"initial_payment": 350_001}, {"initial_method": ""},
            {"product_type": self.other_type.pk}, {"due_date": self.today - timedelta(days=1)},
        ):
            with self.subTest(values=values):
                self.data["products-0-description_image"] = sample_image()
                response = self.post(**values)
                self.assertEqual(response.status_code, 200)
                self.assertFalse(Order.objects.exists())

    def test_payment_options_render_as_radios_and_keep_selection_after_form_error(self):
        page = self.client.get(reverse("order-create"))
        self.assertContains(page, 'type="radio" name="initial_method"', count=3)
        self.assertContains(page, 'type="radio" name="remaining_payment_method"', count=4)
        response = self.post(customer_name="", initial_method="cash", remaining_payment_method="cod")
        fields = response.context["form"]
        self.assertIn("customer_name", fields.errors)
        self.assertIn('value="cash"', str(fields["initial_method"]))
        self.assertRegex(str(fields["initial_method"]), r'value="cash"[^>]+\bchecked\b')
        self.assertRegex(str(fields["remaining_payment_method"]), r'value="cod"[^>]+\bchecked\b')

    def test_order_list_displays_the_final_total_or_the_quote(self):
        self.assertEqual(self.post().status_code, 302)
        order = Order.objects.get(title="Nhẫn Sao")
        url = reverse("order-list")
        self.assertContains(self.client.get(url), "Tổng giá trị")
        self.assertContains(self.client.get(url), "350.000 ₫")

        Order.objects.filter(pk=order.pk).update(final_amount=310_000)
        page = self.client.get(url, {"status": "outstanding"})
        self.assertContains(page, "310.000 ₫")
        self.assertContains(page, "210.000 ₫")
        self.assertNotContains(page, "350.000 ₫")

        Order.objects.filter(pk=order.pk).update(final_amount=None, quote_amount=None)
        self.assertContains(self.client.get(url), '<strong class="muted">Chưa báo giá</strong>', html=True)

    def test_order_list_searches_secondary_products_and_filters_by_type(self):
        self.assertEqual(self.post().status_code, 302)
        order = Order.objects.get(title="Nhẫn Sao")
        page = self.client.get(reverse("order-list"), {
            "product_type": self.other_type.pk, "q": "Dây khắc", "sort": "received", "direction": "asc",
        })
        self.assertContains(page, "Nhẫn Sao")
        self.assertContains(page, "Dây khắc chữ")
        self.assertContains(page, "Vàng hồng")
        self.assertContains(page, "Ngày kỷ niệm")
        self.assertEqual(len(page.context["orders"]), 1)
        product = order.extra_products.get()
        url = reverse("order-product-image", args=[order.pk, product.pk, "mo-ta"])
        response = self.client.get(url)
        self.assertEqual(response["Content-Type"], "image/png")
        self.assertTrue(b"".join(response.streaming_content))
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)

    def test_cancelled_orders_are_preserved_and_excluded_from_overdue(self):
        self.assertEqual(self.post(initial_payment=0).status_code, 302)
        order = Order.objects.get(title="Nhẫn Sao")
        order.due_date = self.today - timedelta(days=1)
        order.save(update_fields=["due_date"])
        url = reverse("order-cancel", args=[order.pk])
        self.assertEqual(self.client.post(url, {"note": "Khách dời kế hoạch"}).status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.status, "cancelled")
        self.assertEqual(order.extra_products.count(), 1)
        self.assertFalse(order.overdue)
        self.assertContains(self.client.get(reverse("order-list"), {"status": "cancelled"}), "Nhẫn Sao")
        self.assertNotContains(self.client.get(reverse("order-list"), {"status": "overdue"}), "Nhẫn Sao")

    def test_order_with_receipt_cannot_be_cancelled(self):
        self.assertEqual(self.post().status_code, 302)
        order = Order.objects.get(title="Nhẫn Sao")
        result = self.client.post(reverse("order-cancel", args=[order.pk]), {"note": "Khách đổi ý"})
        self.assertEqual(result.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.WAITING)
        self.assertEqual(order.deposit_paid, 100_000)
