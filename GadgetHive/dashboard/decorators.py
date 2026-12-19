from functools import wraps

from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect


def staff_required(view_func):
    """Anonymous visitors go to login; signed-in non-staff users are sent back to the shop."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not request.user.is_staff:
            messages.error(request, "You don't have access to that page.")
            return redirect("store:home")
        return view_func(request, *args, **kwargs)
    return wrapper


def customers_only(view_func):
    """Shopping features (cart, checkout, wishlist) are not for staff accounts."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if request.user.is_authenticated and request.user.is_staff:
            messages.info(request, "Staff accounts manage the store and don't shop. Use the dashboard instead.")
            return redirect("dashboard:home")
        return view_func(request, *args, **kwargs)
    return wrapper
