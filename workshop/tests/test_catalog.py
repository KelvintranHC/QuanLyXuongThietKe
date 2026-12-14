from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from workshop.access import Role, set_role
from workshop.models import ProductType, ProductImage
from .helpers import sample_image


class CatalogTests(TestCase):
    def setUp(self):
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        self.enterContext(self.settings(MEDIA_ROOT=media.name))
        users = get_user_model()
        self.owner = users.objects.create_user("owner", is_staff=True)
        self.sales = users.objects.create_user("sales")
        set_role(self.sales, Role.SALES)

    def test_catalog_has_seeded_types_and_manager_manages_both_lists(self):
        self.assertTrue(ProductType.objects.filter(legacy_kind="ring").exists())
        self.client.force_login(self.owner)
        page = self.client.post(reverse("type-create"), {"name": "Trâm cài", "description": "Bạc", "active": "on"})
        self.assertRedirects(page, reverse("type-list"))
        item = ProductType.objects.get(name="Trâm cài")
        self.assertContains(self.client.get(reverse("type-list"), {"q": "Trâm"}), "Trâm cài")
        self.assertRedirects(self.client.post(reverse("catalog-image-create"), {
            "name": "Trâm Ngọc", "product_type": item.pk, "image": sample_image(), "active": "on",
        }), reverse("catalog-image-list"))
        photo = ProductImage.objects.get(name="Trâm Ngọc")
        self.assertContains(self.client.get(reverse("catalog-image-list")), "Trâm Ngọc")
        photo_response = self.client.get(reverse("catalog-image-content", args=[photo.pk]))
        self.assertEqual(photo_response["Content-Type"], "image/png")
        self.assertTrue(b"".join(photo_response.streaming_content))
        self.client.force_login(self.sales)
        self.assertEqual(self.client.get(reverse("catalog-image-create")).status_code, 403)
        self.assertEqual(self.client.get(reverse("catalog-image-list")).status_code, 200)
        self.client.logout()
        self.assertEqual(self.client.get(reverse("catalog-image-content", args=[photo.pk])).status_code, 302)

    def test_image_gallery_displays_and_filters_types(self):
        ring = ProductType.objects.get(legacy_kind="ring")
        necklace = ProductType.objects.get(legacy_kind="necklace")
        ProductImage.objects.create(name="Nhẫn thử", product_type=ring, image=sample_image())
        ProductImage.objects.create(name="Dây thử", product_type=necklace, image=sample_image())
        self.client.force_login(self.sales)
        response = self.client.get(reverse("catalog-image-list"), {"product_type": ring.pk})
        self.assertContains(response, '<th scope="col">Loại sản phẩm</th><th scope="col">Tên sản phẩm</th>')
        self.assertContains(response, "Nhẫn thử")
        self.assertNotContains(response, "Dây thử")
