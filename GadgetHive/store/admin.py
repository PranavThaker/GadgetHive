from django.contrib import admin
from django.utils.html import format_html
from .models import Category, Product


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


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "compare_price", "stock", "is_active", "image_preview")
    list_filter = ("category", "is_active", "created_at", "stock")
    search_fields = ("name", "description", "brand", "category__name")
    prepopulated_fields = {"slug": ("name",)}
    list_editable = ("price", "compare_price", "stock", "is_active")
    readonly_fields = ("created_at", "image_preview", "discount_percentage")
    fieldsets = (
        ("Basic Information", {
            "fields": ("name", "slug", "category", "brand", "description")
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
