from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_POST
from store.models import Product
from dashboard.decorators import customers_only
from .models import CartItem
from .utils import refreshes_cart_count


def _get_owner(request):
    if request.user.is_authenticated:
        return {"user": request.user, "session_key": None}
    if not request.session.session_key:
        request.session.create()
    return {"user": None, "session_key": request.session.session_key}


@require_POST
@customers_only
@refreshes_cart_count
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    if product.stock < 1:
        messages.error(request, f'"{product.name}" is out of stock.')
        return redirect("store:product_detail", slug=product.slug)
    try:
        wanted = max(int(request.POST.get("quantity", 1)), 1)
    except ValueError:
        wanted = 1
    owner = _get_owner(request)
    item, created = CartItem.objects.get_or_create(product=product, defaults={"quantity": 0}, **owner)
    new_quantity = min(item.quantity + wanted, product.stock)
    if new_quantity == item.quantity:
        messages.warning(request, f'Only {product.stock} unit(s) of "{product.name}" available.')
    else:
        capped = item.quantity + wanted > product.stock
        item.quantity = new_quantity
        item.save()
        if capped:
            messages.warning(request, f'Only {product.stock} unit(s) of "{product.name}" available; cart updated to the maximum.')
        elif created:
            messages.success(request, f'"{product.name}" added to cart successfully!')
        else:
            messages.info(request, f'"{product.name}" quantity updated in cart!')
    return redirect("cart:detail")


@require_POST
@customers_only
@refreshes_cart_count
def update_cart(request, item_id):
    item = get_object_or_404(CartItem, id=item_id, **_get_owner(request))
    try:
        quantity = int(request.POST.get("quantity", ""))
    except ValueError:
        messages.error(request, "Please enter a valid quantity.")
        return redirect("cart:detail")
    if quantity < 1:
        item.delete()
        messages.warning(request, f'"{item.product.name}" removed from cart!')
    elif quantity > item.product.stock:
        messages.error(request, f'Only {item.product.stock} unit(s) of "{item.product.name}" available.')
    else:
        item.quantity = quantity
        item.save()
        messages.success(request, "Cart updated.")
    return redirect("cart:detail")


@require_POST
@customers_only
@refreshes_cart_count
def remove_from_cart(request, item_id):
    item = get_object_or_404(CartItem, id=item_id, **_get_owner(request))
    product_name = item.product.name
    item.delete()
    messages.warning(request, f'"{product_name}" removed from cart!')
    return redirect("cart:detail")


@require_POST
@customers_only
@refreshes_cart_count
def clear_cart(request):
    items_count, _ = CartItem.objects.filter(**_get_owner(request)).delete()
    if items_count:
        messages.info(request, f'Cart cleared! {items_count} item(s) removed.')
    else:
        messages.warning(request, 'Cart is already empty!')
    return redirect("cart:detail")


@customers_only
def cart_detail(request):
    owner = _get_owner(request)
    items = CartItem.objects.filter(**owner).select_related("product", "product__category")
    total = sum(i.subtotal() for i in items)
    return render(request, "cart/detail.html", {"items": items, "total": total})
