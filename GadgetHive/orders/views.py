import re
from decimal import Decimal

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.db.models import F
from django.views.decorators.http import require_POST

from django.conf import settings

from store.models import Product
from store.notifications import notify_low_stock
from cart.models import CartItem
from cart.utils import SESSION_KEY
from users.models import UserProfile
from dashboard.decorators import customers_only
from .models import Order, OrderItem

COD_LIMIT = Decimal("10000")
VALID_PAYMENT_METHODS = {code for code, _ in Order.PAYMENT_METHOD_CHOICES}


def _render_checkout(request, items, total, profile, missing_address):
    return render(request, "orders/checkout.html", {
        "items": items,
        "total": total,
        "profile": profile,
        "missing_address": missing_address,
        "cod_allowed": total < COD_LIMIT,
    })


@login_required
@customers_only
def checkout(request):
    items = list(CartItem.objects.filter(user=request.user).select_related("product", "product__category"))
    if not items:
        messages.warning(request, 'Your cart is empty! Please add some products before checkout.')
        return redirect("cart:detail")

    total = sum((i.product.price * i.quantity for i in items), Decimal("0.00"))
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    missing_address = not (profile.address and profile.city and profile.state and profile.pincode)

    if request.method != "POST":
        return _render_checkout(request, items, total, profile, missing_address)

    payment_method = request.POST.get("payment_method", "cod")
    if payment_method not in VALID_PAYMENT_METHODS:
        messages.error(request, 'Please select a valid payment method.')
        return _render_checkout(request, items, total, profile, missing_address)

    if payment_method == "cod" and total >= COD_LIMIT:
        messages.error(request, 'Cash on Delivery is not available for orders ₹10,000 or above. Please select another payment method.')
        return _render_checkout(request, items, total, profile, missing_address)

    if missing_address:
        address = request.POST.get("address", "").strip()
        city = request.POST.get("city", "").strip()
        state = request.POST.get("state", "").strip()
        pincode = request.POST.get("pincode", "").strip()
        if not (address and city and state and pincode):
            messages.error(request, 'Please provide your full address to proceed with checkout.')
            return _render_checkout(request, items, total, profile, True)
        if not re.fullmatch(r"\d{6}", pincode):
            messages.error(request, 'Please enter a valid 6-digit pincode.')
            return _render_checkout(request, items, total, profile, True)
        profile.address, profile.city, profile.state, profile.pincode = address, city, state, pincode
        profile.save()

    try:
        with transaction.atomic():
            # Lock the products so concurrent checkouts cannot oversell.
            products = {
                p.id: p for p in Product.objects.select_for_update().filter(id__in=[i.product_id for i in items])
            }
            order = Order.objects.create(user=request.user, status="processing", total=0, payment_method=payment_method)
            order_total = Decimal("0.00")
            for item in items:
                product = products[item.product_id]
                if not product.is_active or product.stock < item.quantity:
                    raise ValueError(f'"{product.name}" does not have enough stock (available: {product.stock if product.is_active else 0}).')
                product.stock -= item.quantity
                product.save(update_fields=["stock"])
                OrderItem.objects.create(order=order, product=product, quantity=item.quantity, price=product.price)
                order_total += product.price * item.quantity
            order.total = order_total
            order.save(update_fields=["total"])
            CartItem.objects.filter(user=request.user).delete()
            request.session[SESSION_KEY] = 0
            low = [p for p in products.values() if p.stock <= settings.LOW_STOCK_THRESHOLD]
            if low:
                transaction.on_commit(lambda: notify_low_stock(low))
    except ValueError as exc:
        messages.error(request, f'{exc} Please update your cart.')
        return redirect("cart:detail")

    messages.success(request, f'Order {order.reference} placed successfully! Total: ₹{order_total:,.2f}')
    return redirect("orders:success", ref=order.reference)


@login_required
@customers_only
def order_list(request):
    orders = Order.objects.filter(user=request.user).order_by("-created_at")
    return render(request, "orders/list.html", {"orders": orders})


@login_required
@customers_only
def order_detail(request, ref):
    order = get_object_or_404(Order.objects.prefetch_related("items__product"), reference=ref, user=request.user)
    return render(request, "orders/detail.html", {"order": order})


@login_required
@customers_only
def order_success(request, ref):
    order = get_object_or_404(Order, reference=ref, user=request.user)
    return render(request, "orders/success.html", {"order": order})


@login_required
@require_POST
def order_cancel(request, ref):
    with transaction.atomic():
        order = get_object_or_404(Order.objects.select_for_update(), reference=ref, user=request.user)
        if order.status not in Order.CANCELLABLE_STATUSES:
            messages.error(request, f'Order {order.reference} can no longer be cancelled.')
            return redirect("orders:detail", ref=order.reference)
        for item in order.items.select_related("product"):
            Product.objects.filter(pk=item.product_id).update(stock=F("stock") + item.quantity)
        order.status = "cancelled"
        order.save(update_fields=["status"])
    messages.success(request, f'Order {order.reference} has been cancelled.')
    return redirect("orders:detail", ref=order.reference)
