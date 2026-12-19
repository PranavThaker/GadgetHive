from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from orders.models import Order, OrderItem
from store.models import Category, Product


class DashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = User.objects.create_user("boss", password="pw12345!x", is_staff=True)
        cls.root = User.objects.create_superuser("root", "r@example.com", "pw12345!x")
        cls.customer = User.objects.create_user("cust", "c@example.com", "pw12345!x")
        cls.other = User.objects.create_user("other", password="pw12345!x")
        cat = Category.objects.create(name="Phones", slug="phones")
        cls.product = Product.objects.create(category=cat, name="Phone X", slug="phone-x", price=Decimal("500"), stock=10)
        cls.order = Order.objects.create(user=cls.customer, status="processing", total=Decimal("1000"))
        OrderItem.objects.create(order=cls.order, product=cls.product, quantity=2, price=Decimal("500"))

    def setUp(self):
        from django.core.cache import cache
        cache.clear()

    def login(self, user):
        self.client.login(username=user.username, password="pw12345!x")

    def test_dashboard_is_staff_only(self):
        for name in ("home", "orders", "products", "users"):
            self.assertEqual(self.client.get(reverse(f"dashboard:{name}")).status_code, 302)
        self.login(self.customer)
        for name in ("home", "orders", "products", "users"):
            resp = self.client.get(reverse(f"dashboard:{name}"))
            self.assertRedirects(resp, reverse("store:home"), fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse("dashboard:order_detail", args=[self.order.reference])).status_code, 302)

    def test_overview_shows_sales_stats(self):
        self.login(self.staff)
        for period in ("7", "30", "90", "365", "all", "bogus"):
            resp = self.client.get(reverse("dashboard:home"), {"period": period})
            self.assertEqual(resp.status_code, 200)
        resp = self.client.get(reverse("dashboard:home"), {"period": "all"})
        self.assertEqual(resp.context["stats"]["revenue"], Decimal("1000"))
        self.assertEqual(resp.context["stats"]["units"], 2)
        self.assertContains(resp, "Phone X")

    def test_overview_is_cached_and_query_light(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        self.login(self.staff)
        with CaptureQueriesContext(connection) as cold:
            self.assertEqual(self.client.get(reverse("dashboard:home"), {"period": "365"}).status_code, 200)
        with CaptureQueriesContext(connection) as warm:
            self.client.get(reverse("dashboard:home"), {"period": "365"})
        self.assertLessEqual(len(cold), 30)
        self.assertLessEqual(len(warm), 6)  # session, user and the cached low-stock badge only
        # new data appears after an explicit refresh
        Order.objects.create(user=self.customer, status="completed", total=Decimal("700"))
        stale = self.client.get(reverse("dashboard:home"), {"period": "365"})
        self.assertEqual(stale.context["stats"]["orders"], 1)
        fresh = self.client.get(reverse("dashboard:home"), {"period": "365", "refresh": "1"})
        self.assertEqual(fresh.context["stats"]["orders"], 2)
        self.assertEqual(fresh.context["stats"]["revenue"], Decimal("1700"))

    def test_weekday_and_value_buckets(self):
        self.login(self.staff)
        ctx = self.client.get(reverse("dashboard:home"), {"period": "all"}).context
        self.assertEqual(sum(d["count"] for d in ctx["weekdays"]), 1)
        self.assertEqual(ctx["weekdays"][self.order.created_at.weekday()]["count"], 1)
        self.assertEqual({r["label"]: r["count"] for r in ctx["value_rows"]}["₹2,000 – ₹10,000"], 0)
        self.assertEqual({r["label"]: r["count"] for r in ctx["value_rows"]}["Under ₹2,000"], 1)

    def test_staff_sees_all_orders_and_can_search(self):
        Order.objects.create(user=self.other, status="pending", total=Decimal("10"))
        self.login(self.staff)
        resp = self.client.get(reverse("dashboard:orders"))
        self.assertEqual(resp.context["page"].paginator.count, 2)
        self.assertEqual(self.client.get(reverse("dashboard:orders"), {"q": "cust"}).context["page"].paginator.count, 1)
        self.assertEqual(self.client.get(reverse("dashboard:orders"), {"status": "pending"}).context["page"].paginator.count, 1)

    def test_status_update_and_cancel_restores_stock(self):
        self.login(self.staff)
        url = reverse("dashboard:order_detail", args=[self.order.reference])
        self.client.post(url, {"status": "completed"})
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "completed")
        self.client.post(url, {"status": "cancelled"})
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 12)
        # cancelled orders can't be reopened (stock would be wrong)
        self.client.post(url, {"status": "processing"})
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "cancelled")
        self.client.post(url, {"status": "nonsense"})
        self.assertEqual(Order.objects.get(pk=self.order.pk).status, "cancelled")

    def test_product_create_toggle_delete(self):
        self.login(self.staff)
        resp = self.client.post(reverse("dashboard:product_create"), {
            "category": self.product.category_id, "name": "Brand New", "slug": "", "price": "99", "stock": "5",
            "specifications": '{"RAM": "8 GB"}', "is_active": "on",
        })
        self.assertRedirects(resp, reverse("dashboard:products"))
        new = Product.objects.get(name="Brand New")
        self.assertEqual(new.slug, "brand-new")
        self.assertEqual(new.specifications, {"RAM": "8 GB"})
        bad = self.client.post(reverse("dashboard:product_create"), {
            "category": self.product.category_id, "name": "Bad", "price": "1", "stock": "1", "specifications": "[1,2]",
        })
        self.assertEqual(bad.status_code, 200)
        self.client.post(reverse("dashboard:product_toggle", args=[new.pk]))
        new.refresh_from_db()
        self.assertFalse(new.is_active)
        self.client.post(reverse("dashboard:product_delete", args=[new.pk]))
        self.assertFalse(Product.objects.filter(pk=new.pk).exists())
        # product used in an order is protected
        self.client.post(reverse("dashboard:product_delete", args=[self.product.pk]))
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())
        # actions are POST-only
        self.assertEqual(self.client.get(reverse("dashboard:product_delete", args=[self.product.pk])).status_code, 405)

    def test_product_list_filters(self):
        self.login(self.staff)
        self.assertEqual(self.client.get(reverse("dashboard:products"), {"state": "out"}).context["page"].paginator.count, 0)
        self.assertEqual(self.client.get(reverse("dashboard:products"), {"q": "phone"}).context["page"].paginator.count, 1)

    def test_user_management_rules(self):
        self.login(self.staff)
        self.client.post(reverse("dashboard:user_toggle_active", args=[self.other.pk]))
        self.other.refresh_from_db()
        self.assertFalse(self.other.is_active)
        # can't touch yourself or superusers
        self.client.post(reverse("dashboard:user_toggle_active", args=[self.staff.pk]))
        self.client.post(reverse("dashboard:user_toggle_active", args=[self.root.pk]))
        self.assertTrue(User.objects.get(pk=self.staff.pk).is_active)
        self.assertTrue(User.objects.get(pk=self.root.pk).is_active)
        # only superusers change staff access
        self.client.post(reverse("dashboard:user_toggle_staff", args=[self.customer.pk]))
        self.assertFalse(User.objects.get(pk=self.customer.pk).is_staff)
        # users with orders can't be deleted; others can
        self.client.post(reverse("dashboard:user_delete", args=[self.customer.pk]))
        self.assertTrue(User.objects.filter(pk=self.customer.pk).exists())
        self.client.post(reverse("dashboard:user_delete", args=[self.other.pk]))
        self.assertFalse(User.objects.filter(pk=self.other.pk).exists())
        self.client.logout()
        self.login(self.root)
        self.client.post(reverse("dashboard:user_toggle_staff", args=[self.customer.pk]))
        self.assertTrue(User.objects.get(pk=self.customer.pk).is_staff)
        self.assertEqual(self.client.get(reverse("dashboard:users"), {"role": "staff"}).status_code, 200)
        self.assertEqual(self.client.get(reverse("dashboard:user_detail", args=[self.customer.pk])).status_code, 200)

    def test_period_detail_fragment_and_date_filter(self):
        self.login(self.staff)
        day = self.order.created_at.date()
        for unit, start in (("day", day), ("week", day), ("month", day.replace(day=1))):
            resp = self.client.get(reverse("dashboard:period"), {"unit": unit, "start": start.isoformat()})
            self.assertEqual(resp.status_code, 200)
            self.assertContains(resp, self.order.reference)
            self.assertContains(resp, "Phone X")
        empty = self.client.get(reverse("dashboard:period"), {"unit": "day", "start": "2001-01-01"})
        self.assertContains(empty, "No orders were placed")
        self.assertEqual(self.client.get(reverse("dashboard:period"), {"unit": "day", "start": "nope"}).status_code, 400)
        self.assertEqual(self.client.get(reverse("dashboard:period"), {"unit": "year", "start": day.isoformat()}).status_code, 400)
        listing = self.client.get(reverse("dashboard:orders"), {"from": day.isoformat(), "to": day.isoformat()})
        self.assertEqual(listing.context["page"].paginator.count, 1)
        self.assertEqual(self.client.get(reverse("dashboard:orders"), {"from": "2001-01-01", "to": "2001-01-02"}).context["page"].paginator.count, 0)
        self.assertEqual(self.client.get(reverse("dashboard:orders"), {"from": "garbage"}).status_code, 200)

    def test_period_detail_is_staff_only(self):
        self.login(self.customer)
        self.assertEqual(self.client.get(reverse("dashboard:period"), {"unit": "day", "start": "2026-01-01"}).status_code, 302)

    def test_staff_cannot_shop(self):
        self.login(self.staff)
        for url in (reverse("cart:detail"), reverse("orders:checkout"), reverse("store:wishlist"), reverse("orders:list")):
            self.assertRedirects(self.client.get(url), reverse("dashboard:home"), fetch_redirect_response=False)
        resp = self.client.post(reverse("cart:add", args=[self.product.pk]), {"quantity": 1})
        self.assertRedirects(resp, reverse("dashboard:home"), fetch_redirect_response=False)
        page = self.client.get(reverse("store:product_detail", args=[self.product.slug]))
        self.assertNotContains(page, "Add to Cart")
        self.assertNotContains(page, "Wishlist")
        self.assertNotContains(self.client.get(reverse("store:home")), ">Cart")


class PrivacyTests(TestCase):
    def test_order_reference_is_public_id(self):
        user = User.objects.create_user("cust", password="pw12345!x")
        cat = Category.objects.create(name="Phones", slug="phones")
        product = Product.objects.create(category=cat, name="Phone X", slug="phone-x", price=Decimal("5"), stock=3)
        order = Order.objects.create(user=user, status="processing", total=Decimal("5"))
        OrderItem.objects.create(order=order, product=product, quantity=1, price=Decimal("5"))
        self.assertRegex(order.reference, r"^GH-[A-Z2-9]{8}$")
        self.client.login(username="cust", password="pw12345!x")
        detail = self.client.get(reverse("orders:detail", args=[order.reference]))
        self.assertContains(detail, order.reference)
        self.assertNotContains(detail, f"#{order.pk}")
        # the numeric id no longer resolves
        self.assertEqual(self.client.get(f"/orders/{order.pk}/").status_code, 404)
        self.assertNotContains(self.client.get(reverse("orders:list")), f"#{order.pk}")
        self.assertNotContains(self.client.get(reverse("store:product_detail", args=[product.slug])), "Product ID")
