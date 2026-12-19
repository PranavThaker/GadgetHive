from functools import wraps

from django.db.models import Sum

from .models import CartItem

SESSION_KEY = "cart_count"


def cart_queryset(request):
    user = request.user
    if user.is_authenticated:
        return CartItem.objects.filter(user=user)
    key = request.session.session_key
    return CartItem.objects.filter(session_key=key, user__isnull=True) if key else CartItem.objects.none()


def sync_cart_count(request):
    """Recompute the nav badge number and keep it in the session (no per-page query)."""
    count = cart_queryset(request).aggregate(n=Sum("quantity"))["n"] or 0
    request.session[SESSION_KEY] = count
    return count


def refreshes_cart_count(view):
    """Decorator for views that change the cart: refresh the cached badge afterwards."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        response = view(request, *args, **kwargs)
        sync_cart_count(request)
        return response
    return wrapper


def merge_guest_cart(user, session_key):
    """Move guest cart items (stored under a session key) into the user's cart."""
    if not session_key:
        return
    guest_items = CartItem.objects.filter(session_key=session_key, user__isnull=True).select_related("product")
    for guest in guest_items:
        item, created = CartItem.objects.get_or_create(
            user=user, product=guest.product, defaults={"quantity": guest.quantity}
        )
        if not created:
            item.quantity = min(item.quantity + guest.quantity, max(guest.product.stock, 1))
            item.save()
        guest.delete()
