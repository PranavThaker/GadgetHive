"""Create realistic historical orders so the staff dashboard has something to show.

    python manage.py generate_orders              # 1,700 orders over two years
    python manage.py generate_orders --orders 2000 --days 730
    python manage.py generate_orders --reset      # remove previously generated demo data

Demo customers are named ``demo_*`` and cannot log in (unusable password).
Stock is not touched: these represent historical sales.
"""
import random
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from orders.models import Order, OrderItem
from store.models import Product
from users.models import UserProfile

FIRST = ["Aarav", "Vivaan", "Aditya", "Ishaan", "Rohan", "Karan", "Arjun", "Kabir", "Rahul", "Siddharth", "Ananya", "Diya", "Isha", "Meera",
         "Priya", "Riya", "Saanvi", "Neha", "Kavya", "Pooja", "Tanvi", "Sneha", "Nikhil", "Varun", "Aman", "Harsh", "Sanjana", "Aisha", "Zoya", "Dev"]
LAST = ["Sharma", "Patel", "Mehta", "Iyer", "Nair", "Reddy", "Gupta", "Singh", "Kulkarni", "Joshi", "Desai", "Bose", "Khan", "Shah", "Verma"]
CITIES = [("Mumbai", "Maharashtra", "400001"), ("Pune", "Maharashtra", "411001"), ("Bengaluru", "Karnataka", "560001"),
          ("Hyderabad", "Telangana", "500001"), ("Chennai", "Tamil Nadu", "600001"), ("Delhi", "Delhi", "110001"),
          ("Ahmedabad", "Gujarat", "380001"), ("Kolkata", "West Bengal", "700001"), ("Jaipur", "Rajasthan", "302001"), ("Kochi", "Kerala", "682001")]
ONLINE = ["upi", "upi", "upi", "card", "card", "netbanking", "wallet"]


class Command(BaseCommand):
    help = "Generate demo customers and historical orders for the dashboard."

    def add_arguments(self, parser):
        parser.add_argument("--orders", type=int, default=1700)
        parser.add_argument("--days", type=int, default=730)
        parser.add_argument("--customers", type=int, default=90)
        parser.add_argument("--seed", type=int, default=11)
        parser.add_argument("--reset", action="store_true", help="Delete demo customers (and their orders) and exit")

    def handle(self, *args, **opts):
        demo = User.objects.filter(username__startswith="demo_")
        if opts["reset"]:
            n = demo.count()
            demo.delete()
            self.stdout.write(self.style.SUCCESS(f"Removed {n} demo customers and their orders."))
            return

        rng = random.Random(opts["seed"])
        products = list(Product.objects.filter(is_active=True))
        if not products:
            self.stderr.write("No products found. Run generate_catalog first.")
            return
        rng.shuffle(products)
        # A few best-sellers, a long tail (Zipf-like popularity).
        weights = [1 / (rank + 3) ** 0.9 for rank in range(len(products))]

        customers = list(demo)
        while len(customers) < opts["customers"]:
            first, last = rng.choice(FIRST), rng.choice(LAST)
            username = f"demo_{first.lower()}{last.lower()}{rng.randint(1, 99)}"
            if User.objects.filter(username=username).exists():
                continue
            now = timezone.now()
            user = User(username=username, email=f"{username[5:]}@example.com", first_name=first, last_name=last,
                        date_joined=now - timedelta(days=rng.randint(0, opts["days"])))
            user.set_unusable_password()
            user.save()
            city, state, pin = rng.choice(CITIES)
            UserProfile.objects.update_or_create(user=user, defaults={
                "phone": f"9{rng.randint(100000000, 999999999)}", "address": f"{rng.randint(1, 250)}, {rng.choice(['MG Road', 'Park Street', 'Lake View', 'Station Road', 'Green Park'])}",
                "city": city, "state": state, "pincode": pin})
            customers.append(user)
        # Repeat customers: a few buy much more often than the rest.
        cust_weights = [1 / (i + 4) ** 0.6 for i in range(len(customers))]
        rng.shuffle(customers)

        now = timezone.now()
        days = opts["days"]
        # Day weights: gentle growth over time, weekend lift, festive bump in Oct-Nov and Dec.
        day_offsets = list(range(days))
        day_weights = []
        for off in day_offsets:
            d = now - timedelta(days=off)
            w = 0.55 + 0.9 * (1 - off / days)
            w *= 1.25 if d.weekday() >= 5 else 1.0
            w *= 1.6 if d.month in (10, 11) else (1.3 if d.month == 12 else 1.0)
            day_weights.append(w)

        created = 0
        with transaction.atomic():
            for _ in range(opts["orders"]):
                off = rng.choices(day_offsets, day_weights)[0]
                placed = now - timedelta(days=off, hours=rng.randint(0, 23), minutes=rng.randint(0, 59))
                if placed > now:
                    placed = now - timedelta(minutes=rng.randint(1, 600))
                age_days = (now - placed).days

                picked = {}
                for _ in range(rng.choices([1, 2, 3, 4], [58, 27, 11, 4])[0]):
                    p = rng.choices(products, weights)[0]
                    picked[p.pk] = (p, picked.get(p.pk, (p, 0))[1] + rng.choices([1, 2, 3], [86, 11, 3])[0])
                total = sum(p.price * q for p, q in picked.values())

                if age_days <= 2:
                    status = rng.choices(["pending", "processing", "completed", "cancelled"], [45, 40, 5, 10])[0]
                elif age_days <= 10:
                    status = rng.choices(["pending", "processing", "completed", "cancelled"], [12, 30, 45, 13])[0]
                else:
                    status = rng.choices(["completed", "cancelled", "processing", "pending"], [84, 14, 1, 1])[0]

                if total < Decimal("10000"):
                    method = rng.choices(["cod"] + ONLINE, [30] + [10] * len(ONLINE))[0]
                else:
                    method = rng.choice(ONLINE)

                order = Order.objects.create(user=rng.choices(customers, cust_weights)[0], status=status, total=total, payment_method=method)
                Order.objects.filter(pk=order.pk).update(created_at=placed)
                OrderItem.objects.bulk_create([
                    OrderItem(order=order, product=p, quantity=q, price=p.price) for p, q in picked.values()
                ])
                created += 1
        self.stdout.write(self.style.SUCCESS(
            f"Created {created} orders from {len(customers)} demo customers over the last {days} days. "
            f"Remove with: python manage.py generate_orders --reset"))
