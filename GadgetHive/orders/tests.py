from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from cart.models import CartItem
from store.models import Category, Product
from .models import Order

ADDRESS = {"address": "1 Main St", "city": "Pune", "state": "MH", "pincode": "411001"}


class CheckoutTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cat = Category.objects.create(name="Phones", slug="phones")
        cls.product = Product.objects.create(category=cat, name="Pixel", slug="pixel", price=Decimal("500"), stock=3)
        cls.expensive = Product.objects.create(category=cat, name="Pro", slug="pro", price=Decimal("20000"), stock=3)
        cls.user = User.objects.create_user("alice", password="pw12345!x")
        cls.other = User.objects.create_user("bob", password="pw12345!x")

    def setUp(self):
        self.client.login(username="alice", password="pw12345!x")

    def test_login_required(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse("orders:checkout")).status_code, 302)

    def test_empty_cart_redirects(self):
        self.assertRedirects(self.client.get(reverse("orders:checkout")), reverse("cart:detail"))

    def test_successful_order_reduces_stock_and_clears_cart(self):
        CartItem.objects.create(user=self.user, product=self.product, quantity=2)
        resp = self.client.post(reverse("orders:checkout"), {"payment_method": "cod", **ADDRESS})
        order = Order.objects.get(user=self.user)
        self.assertRedirects(resp, reverse("orders:success", args=[order.reference]))
        self.assertEqual(order.total, Decimal("1000"))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 1)
        self.assertFalse(CartItem.objects.filter(user=self.user).exists())

    def test_insufficient_stock_blocks_order(self):
        CartItem.objects.create(user=self.user, product=self.product, quantity=5)
        resp = self.client.post(reverse("orders:checkout"), {"payment_method": "cod", **ADDRESS})
        self.assertRedirects(resp, reverse("cart:detail"))
        self.assertEqual(Order.objects.count(), 0)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)

    def test_invalid_payment_method_and_cod_limit_and_pincode(self):
        CartItem.objects.create(user=self.user, product=self.expensive, quantity=1)
        for data in (
            {"payment_method": "bitcoin", **ADDRESS},
            {"payment_method": "cod", **ADDRESS},
            {"payment_method": "upi", **ADDRESS, "pincode": "12"},
        ):
            self.assertEqual(self.client.post(reverse("orders:checkout"), data).status_code, 200)
        self.assertEqual(Order.objects.count(), 0)

    def test_order_visibility_and_cancel(self):
        CartItem.objects.create(user=self.user, product=self.product, quantity=2)
        self.client.post(reverse("orders:checkout"), {"payment_method": "cod", **ADDRESS})
        order = Order.objects.get(user=self.user)
        # other user cannot see or cancel it
        self.client.logout()
        self.client.login(username="bob", password="pw12345!x")
        self.assertEqual(self.client.get(reverse("orders:detail", args=[order.reference])).status_code, 404)
        self.assertEqual(self.client.post(reverse("orders:cancel", args=[order.reference])).status_code, 404)
        # owner cancels: GET not allowed, POST restores stock, second cancel rejected
        self.client.logout()
        self.client.login(username="alice", password="pw12345!x")
        self.assertEqual(self.client.get(reverse("orders:cancel", args=[order.reference])).status_code, 405)
        self.client.post(reverse("orders:cancel", args=[order.reference]))
        order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual((order.status, self.product.stock), ("cancelled", 3))
        self.client.post(reverse("orders:cancel", args=[order.reference]))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)


class LowStockAlertTests(TestCase):
    def test_checkout_emails_staff_when_stock_runs_low(self):
        from django.core import mail
        cat = Category.objects.create(name="Phones", slug="phones")
        product = Product.objects.create(category=cat, name="Pixel", slug="pixel", price=Decimal("500"), stock=6)
        User.objects.create_user("boss", email="boss@example.com", password="pw12345!x", is_staff=True)
        user = User.objects.create_user("alice", password="pw12345!x")
        self.client.login(username="alice", password="pw12345!x")
        CartItem.objects.create(user=user, product=product, quantity=3)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("orders:checkout"), {"payment_method": "upi", **ADDRESS})
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Pixel: 3 left", mail.outbox[0].body)
        self.assertEqual(mail.outbox[0].to, ["boss@example.com"])
