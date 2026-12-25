from django.contrib import admin

from .models import ComparisonItem, ComparisonPromotion, ComparisonSession


@admin.register(ComparisonSession)
class ComparisonSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "owner", "created_at", "calculated_at")
    list_filter = ("created_at",)
    search_fields = ("name", "owner__username")


@admin.register(ComparisonItem)
class ComparisonItemAdmin(admin.ModelAdmin):
    list_display = ("id", "product_title_snapshot", "platform_snapshot", "unit_price", "purchase_quantity", "price_confirmed")
    list_filter = ("platform_snapshot", "price_confirmed", "price_source")
    search_fields = ("product_title_snapshot", "product_variant__product__external_product_id")


@admin.register(ComparisonPromotion)
class ComparisonPromotionAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "item", "promotion_type", "eligible", "stackable", "priority")
    list_filter = ("promotion_type", "eligible", "stackable")
    search_fields = ("name", "note")
