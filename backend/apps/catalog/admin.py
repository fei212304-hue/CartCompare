from django.contrib import admin

from .models import Product, ProductVariant


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 0


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("title", "platform", "external_product_id", "confirmed", "updated_at")
    list_filter = ("platform", "confirmed", "parse_status")
    search_fields = ("title", "external_product_id")
    inlines = [ProductVariantInline]
