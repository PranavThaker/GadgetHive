from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Category, Product


class StoreViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.cat = Category.objects.create(name="Phones", slug="phones")
        cls.product = Product.objects.create(
            category=cls.cat, name="Pixel", slug="pixel", price=Decimal("500"), stock=3, brand="Google"
        )
        cls.hidden = Product.objects.create(
            category=cls.cat, name="Hidden", slug="hidden", price=Decimal("10"), stock=1, is_active=False
        )

    def test_public_pages_load(self):
        for url in [
            reverse("store:home"),
            reverse("store:products"),
            reverse("store:category", args=["phones"]),
            reverse("store:search") + "?q=pixel",
            reverse("store:product_detail", args=["pixel"]),
        ]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_search_and_category_hide_inactive(self):
        resp = self.client.get(reverse("store:search"), {"q": "Hidden"})
        self.assertNotContains(resp, "Hidden</h5>")
        self.assertEqual(self.client.get(reverse("store:product_detail", args=["hidden"])).status_code, 404)

    def test_product_edit_requires_staff(self):
        url = reverse("store:product_edit", args=[self.product.pk])
        self.assertEqual(self.client.get(url).status_code, 302)
        User.objects.create_user("u", password="pw12345!x")
        self.client.login(username="u", password="pw12345!x")
        self.assertEqual(self.client.get(url).status_code, 302)

    def test_staff_sees_product_page_and_can_edit(self):
        User.objects.create_user("staff", password="pw12345!x", is_staff=True)
        self.client.login(username="staff", password="pw12345!x")
        self.assertContains(self.client.get(reverse("store:product_detail", args=["pixel"])), "Edit Product")
        resp = self.client.post(reverse("store:product_edit", args=[self.product.pk]), {
            "category": self.cat.pk, "name": "Pixel 2", "slug": "pixel", "price": "450", "stock": 5, "is_active": "on",
        })
        self.assertEqual(resp.status_code, 302)
        self.product.refresh_from_db()
        self.assertEqual(self.product.name, "Pixel 2")


class AdminTests(TestCase):
    def test_product_admin_pages_render(self):
        User.objects.create_superuser("root", "r@example.com", "pw12345!x")
        self.client.login(username="root", password="pw12345!x")
        cat = Category.objects.create(name="Phones", slug="phones")
        p = Product.objects.create(category=cat, name="Pixel", slug="pixel", price=Decimal("5"), stock=1)
        for url in (
            reverse("admin:store_product_changelist") + "?q=pixel",
            reverse("admin:store_product_add"),
            reverse("admin:store_product_change", args=[p.pk]),
        ):
            self.assertEqual(self.client.get(url).status_code, 200, url)
