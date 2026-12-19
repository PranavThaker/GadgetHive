from .models import CartItem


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
