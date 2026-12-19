from django.contrib import admin
from django.utils.html import format_html
from django.conf import settings

from .models import Category, Product, ProductImage, Review, WishlistItem


class LowStockFilter(admin.SimpleListFilter):
    title = "stock level"
    parameter_name = "stock_level"

    def lookups(self, request, model_admin):
        return [("low", f"Low (1-{settings.LOW_STOCK_THRESHOLD})"), ("out", "Out of stock")]

    def queryset(self, request, queryset):
        if self.value() == "low":
            return queryset.filter(stock__gt=0, stock__lte=settings.LOW_STOCK_THRESHOLD)
        if self.value() == "out":
            return queryset.filter(stock=0)
        return queryset


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "product_count", "is_active")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}
    list_editable = ("is_active",)
    readonly_fields = ("product_count",)
    
    def product_count(self, obj):
        return obj.products.count()
    product_count.short_description = "Products"


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ("image", "position")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "compare_price", "stock", "is_active", "image_preview")
    list_filter = (LowStockFilter, "category", "is_active", "created_at")
    search_fields = ("name", "description", "brand", "category__name")
    inlines = [ProductImageInline]
    prepopulated_fields = {"slug": ("name",)}
    list_editable = ("price", "compare_price", "stock", "is_active")
    readonly_fields = ("created_at", "image_preview", "discount_percentage")
    fieldsets = (
        ("Basic Information", {
            "fields": ("name", "slug", "category", "brand", "description", "specifications")
        }),
        ("Pricing & Stock", {
            "fields": ("price", "compare_price", "stock")
        }),
        ("Product Features", {
            "fields": ("is_active",)
        }),
        ("Media", {
            "fields": ("image", "image_preview")
        }),
        ("Metadata", {
            "fields": ("created_at", "discount_percentage"),
            "classes": ("collapse",)
        }),
    )
    
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="max-height: 50px; max-width: 50px;" />', obj.image.url)
        return "No Image"
    image_preview.short_description = "Image Preview"


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("product", "user", "rating", "created_at")
    list_filter = ("rating",)
    search_fields = ("product__name", "user__username", "comment")


@admin.register(WishlistItem)
class WishlistItemAdmin(admin.ModelAdmin):
    list_display = ("user", "product", "added_at")
    search_fields = ("product__name", "user__username")
