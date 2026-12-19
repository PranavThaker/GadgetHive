from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Category, Product, Review, WishlistItem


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


class PaginationAndSearchTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.cat = Category.objects.create(name="Audio", slug="audio")
        for i in range(30):
            Product.objects.create(category=cls.cat, name=f"Speaker {i}", slug=f"speaker-{i}", price=Decimal("10"), stock=5, brand="Bose")

    def test_category_and_search_paginate(self):
        resp = self.client.get(reverse("store:category", args=["audio"]))
        self.assertEqual(len(resp.context["products"]), 12)
        self.assertEqual(resp.context["products"].paginator.num_pages, 3)
        resp = self.client.get(reverse("store:search"), {"q": "Speaker", "page": 3})
        self.assertEqual(len(resp.context["products"]), 6)
        self.assertContains(resp, "q=Speaker")  # pagination keeps filters

    def test_search_matches_brand_and_bad_page_ok(self):
        resp = self.client.get(reverse("store:search"), {"q": "bose", "page": "zzz"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context["products"].paginator.count, 30)

    def test_bad_price_filter_is_ignored(self):
        self.assertEqual(self.client.get(reverse("store:products"), {"min_price": "abc"}).status_code, 200)

    def test_404_page(self):
        self.assertEqual(self.client.get("/nope/").status_code, 404)


class ReviewWishlistTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cat = Category.objects.create(name="Audio", slug="audio")
        cls.product = Product.objects.create(category=cat, name="Buds", slug="buds", price=Decimal("99"), stock=4)
        cls.user = User.objects.create_user("alice", password="pw12345!x")

    def test_review_requires_login_and_updates_in_place(self):
        url = reverse("store:add_review", args=["buds"])
        self.assertEqual(self.client.post(url, {"rating": 5}).status_code, 302)
        self.assertEqual(Review.objects.count(), 0)
        self.client.login(username="alice", password="pw12345!x")
        self.client.post(url, {"rating": 4, "comment": "good"})
        self.client.post(url, {"rating": 2, "comment": "meh"})
        self.assertEqual(Review.objects.get().rating, 2)
        self.client.post(url, {"rating": 9})  # invalid
        self.assertEqual(Review.objects.get().rating, 2)
        self.assertContains(self.client.get(reverse("store:product_detail", args=["buds"])), "meh")

    def test_wishlist_toggle(self):
        url = reverse("store:toggle_wishlist", args=[self.product.id])
        self.assertEqual(self.client.post(url).status_code, 302)
        self.assertEqual(WishlistItem.objects.count(), 0)
        self.client.login(username="alice", password="pw12345!x")
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.post(url)
        self.assertEqual(WishlistItem.objects.count(), 1)
        self.assertContains(self.client.get(reverse("store:wishlist")), "Buds")
        self.client.post(url, {"next": "https://evil.example/"})  # unsafe next ignored
        self.assertEqual(WishlistItem.objects.count(), 0)


class LowStockTests(TestCase):
    def test_badge_only_for_staff_and_low_stock_property(self):
        cat = Category.objects.create(name="Audio", slug="audio")
        p = Product.objects.create(category=cat, name="Buds", slug="buds", price=Decimal("9"), stock=2)
        self.assertTrue(p.is_low_stock)
        User.objects.create_user("alice", password="pw12345!x")
        self.client.login(username="alice", password="pw12345!x")
        self.assertNotIn("low_stock_count", self.client.get("/").context)
        User.objects.create_user("boss", password="pw12345!x", is_staff=True)
        self.client.login(username="boss", password="pw12345!x")
        self.assertEqual(self.client.get("/").context["low_stock_count"], 1)
