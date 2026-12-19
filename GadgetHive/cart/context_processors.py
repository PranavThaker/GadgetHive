from django.db.models import Sum

from .models import CartItem


def cart_count(request):
    """Total quantity in the current visitor's cart, for the nav badge."""
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        qs = CartItem.objects.filter(user=user)
    else:
        key = request.session.session_key if hasattr(request, "session") else None
        if not key:
            return {"cart_count": 0}
        qs = CartItem.objects.filter(session_key=key, user__isnull=True)
    return {"cart_count": qs.aggregate(n=Sum("quantity"))["n"] or 0}
