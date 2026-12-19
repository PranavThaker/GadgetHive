from django.conf import settings

from .models import Product


def low_stock(request):
    """Number of active products at or below the low-stock threshold (staff only)."""
    user = getattr(request, "user", None)
    if not (user and user.is_staff):
        return {}
    count = Product.objects.filter(is_active=True, stock__lte=settings.LOW_STOCK_THRESHOLD).count()
    return {"low_stock_count": count}
