from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from store.models import Category, Product
from .models import CartItem


class CartTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cat = Category.objects.create(name="Phones", slug="phones")
        cls.product = Product.objects.create(category=cat, name="Pixel", slug="pixel", price=Decimal("500"), stock=2)
        cls.alice = User.objects.create_user("alice", password="pw12345!x")
        cls.bob = User.objects.create_user("bob", password="pw12345!x")

    def test_nav_badge_tracks_cart_without_extra_queries(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        self.client.login(username="alice", password="pw12345!x")
        self.assertEqual(self.client.get(reverse("store:home")).context["cart_count"], 0)
        self.client.post(reverse("cart:add", args=[self.product.id]), {"quantity": 2})
        self.assertEqual(self.client.get(reverse("store:home")).context["cart_count"], 2)
        item = CartItem.objects.get(user=self.alice)
        self.client.post(reverse("cart:update", args=[item.id]), {"quantity": 1})
        self.assertEqual(self.client.get(reverse("store:home")).context["cart_count"], 1)
        # ordinary page views don't query the cart table
        with CaptureQueriesContext(connection) as ctx:
            self.client.get(reverse("store:home"))
        self.assertFalse([q for q in ctx.captured_queries if "cart_cartitem" in q["sql"]])
        self.client.post(reverse("cart:remove", args=[item.id]))
        self.assertEqual(self.client.get(reverse("store:home")).context["cart_count"], 0)

    def test_guest_cart_badge_and_login_merge(self):
        self.client.post(reverse("cart:add", args=[self.product.id]))
        self.assertEqual(self.client.get(reverse("store:home")).context["cart_count"], 1)
        self.client.post(reverse("users:login"), {"username": "alice", "password": "pw12345!x"})
        self.assertEqual(self.client.get(reverse("store:home")).context["cart_count"], 1)

    def test_add_requires_post(self):
        self.assertEqual(self.client.get(reverse("cart:add", args=[self.product.id])).status_code, 405)

    def test_add_caps_at_stock(self):
        self.client.login(username="alice", password="pw12345!x")
        for _ in range(4):
            self.client.post(reverse("cart:add", args=[self.product.id]))
        self.assertEqual(CartItem.objects.get(user=self.alice).quantity, 2)

    def test_cannot_remove_or_update_another_users_item(self):
        item = CartItem.objects.create(user=self.bob, product=self.product, quantity=1)
        self.client.login(username="alice", password="pw12345!x")
        self.assertEqual(self.client.post(reverse("cart:remove", args=[item.id])).status_code, 404)
        self.assertEqual(self.client.post(reverse("cart:update", args=[item.id]), {"quantity": 2}).status_code, 404)
        self.assertTrue(CartItem.objects.filter(pk=item.pk).exists())

    def test_remove_via_get_not_allowed(self):
        item = CartItem.objects.create(user=self.alice, product=self.product)
        self.client.login(username="alice", password="pw12345!x")
        self.assertEqual(self.client.get(reverse("cart:remove", args=[item.id])).status_code, 405)

    def test_update_quantity(self):
        self.client.login(username="alice", password="pw12345!x")
        item = CartItem.objects.create(user=self.alice, product=self.product)
        self.client.post(reverse("cart:update", args=[item.id]), {"quantity": 2})
        item.refresh_from_db()
        self.assertEqual(item.quantity, 2)
        self.client.post(reverse("cart:update", args=[item.id]), {"quantity": 5})  # over stock
        item.refresh_from_db()
        self.assertEqual(item.quantity, 2)
        self.client.post(reverse("cart:update", args=[item.id]), {"quantity": "abc"})
        self.client.post(reverse("cart:update", args=[item.id]), {"quantity": 0})
        self.assertFalse(CartItem.objects.filter(pk=item.pk).exists())

    def test_guest_cart_merges_on_login(self):
        self.client.post(reverse("cart:add", args=[self.product.id]))
        self.assertEqual(CartItem.objects.filter(user=None).count(), 1)
        self.client.post(reverse("users:login"), {"username": "alice", "password": "pw12345!x"})
        self.assertEqual(CartItem.objects.filter(user=self.alice).count(), 1)
        self.assertEqual(CartItem.objects.filter(user=None).count(), 0)


class CartQuantityTests(TestCase):
    def test_add_with_quantity_is_capped(self):
        cat = Category.objects.create(name="Phones", slug="phones")
        product = Product.objects.create(category=cat, name="Pixel", slug="pixel", price=Decimal("5"), stock=3)
        self.client.post(reverse("cart:add", args=[product.id]), {"quantity": 2})
        self.assertEqual(CartItem.objects.get().quantity, 2)
        self.client.post(reverse("cart:add", args=[product.id]), {"quantity": 9})
        self.assertEqual(CartItem.objects.get().quantity, 3)
        self.client.post(reverse("cart:add", args=[product.id]), {"quantity": "x"})
        self.assertEqual(CartItem.objects.get().quantity, 3)
