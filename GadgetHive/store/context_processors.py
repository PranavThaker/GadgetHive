from django.conf import settings
from django.core.cache import cache

from .models import Product

CACHE_KEY = "low_stock_count"


def low_stock(request):
    """Number of active products at or below the low-stock threshold (staff only).

    Cached briefly so it doesn't cost a query on every staff page view.
    """
    user = getattr(request, "user", None)
    if not (user and user.is_staff):
        return {}
    count = cache.get(CACHE_KEY)
    if count is None:
        count = Product.objects.filter(is_active=True, stock__lte=settings.LOW_STOCK_THRESHOLD).count()
        cache.set(CACHE_KEY, count, 60)
    return {"low_stock_count": count}
