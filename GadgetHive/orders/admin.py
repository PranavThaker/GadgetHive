from django.contrib import admin
from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "status", "payment_method", "total", "created_at")
    list_filter = ("status", "payment_method", "created_at")
    search_fields = ("id", "user__username")
    inlines = [OrderItemInline]
    actions = ["mark_completed"]

    @admin.action(description="Mark selected orders as completed")
    def mark_completed(self, request, queryset):
        updated = queryset.exclude(status__in=("completed", "cancelled")).update(status="completed")
        self.message_user(request, f"{updated} order(s) marked as completed.")


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ("order", "product", "quantity", "price")
    list_filter = ("product",)
