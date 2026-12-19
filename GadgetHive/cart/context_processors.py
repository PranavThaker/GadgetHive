from .utils import SESSION_KEY, sync_cart_count


def cart_count(request):
    """Total quantity in the visitor's cart for the nav badge.

    The number lives in the session and is refreshed whenever the cart changes, so ordinary
    page views cost no extra database query.
    """
    user = getattr(request, "user", None)
    if user is not None and user.is_staff:
        return {}  # staff accounts don't shop and the badge isn't shown
    session = getattr(request, "session", None)
    if session is None:
        return {"cart_count": 0}
    if SESSION_KEY in session:
        return {"cart_count": session[SESSION_KEY]}
    if user is not None and user.is_authenticated:
        return {"cart_count": sync_cart_count(request)}
    return {"cart_count": 0}  # guest with an empty/new session
