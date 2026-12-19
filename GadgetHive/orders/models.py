import secrets

from django.db import models
from django.contrib.auth.models import User
from store.models import Product
# Create your models here.
class Order(models.Model):
    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("processing", "Processing"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    )
    CANCELLABLE_STATUSES = ("pending", "processing")
    PAYMENT_METHOD_CHOICES = (
        ("cod", "Cash on Delivery"),
        ("upi", "UPI"),
        ("card", "Credit/Debit Card"),
        ("netbanking", "Net Banking"),
        ("wallet", "Wallet"),
    )
    user = models.ForeignKey(User,on_delete=models.CASCADE)
    # Public, non-sequential identifier shown to customers instead of the database id.
    reference = models.CharField(max_length=12, unique=True, editable=False, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20,choices=STATUS_CHOICES,default="pending")
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default="cod")

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["created_at"], name="order_created_idx"),
            models.Index(fields=["status", "created_at"], name="order_status_created_idx"),
        ]

    REFERENCE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

    @classmethod
    def make_reference(cls):
        while True:
            ref = "GH-" + "".join(secrets.choice(cls.REFERENCE_ALPHABET) for _ in range(8))
            if not cls.objects.filter(reference=ref).exists():
                return ref

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = self.make_reference()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.reference} ({self.user.username})"
    
class OrderItem(models.Model):
    order = models.ForeignKey(Order,related_name="items",on_delete=models.CASCADE)
    product = models.ForeignKey(Product,on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10,decimal_places=2)

    def __str__(self):
        return self.product.name + " (x" + str(self.quantity) + ")"

    @property
    def line_total(self):
        return self.price * self.quantity