import logging

from django.contrib.auth import get_user_model
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def notify_low_stock(products):
    """Email staff users (that have an address) about products running low."""
    recipients = list(
        get_user_model().objects.filter(is_staff=True, is_active=True).exclude(email="").values_list("email", flat=True)
    )
    if not recipients or not products:
        return
    lines = [f"- {p.name}: {p.stock} left" for p in products]
    try:
        send_mail(
            subject="GadgetHive: low stock alert",
            message="These products are running low:\n\n" + "\n".join(lines),
            from_email=None,
            recipient_list=recipients,
        )
    except Exception:  # never let an email problem break checkout
        logger.exception("Could not send low-stock email")
