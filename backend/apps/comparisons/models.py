import uuid

from django.conf import settings
from django.db import models

from apps.catalog.models import ProductVariant


class ComparisonSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE, related_name="cartcompare_sessions")
    name = models.CharField(max_length=120, default="我的比价清单")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    calculated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name


class ComparisonItem(models.Model):
    class FreeShippingBasis(models.TextChoices):
        BEFORE_DISCOUNT = "before_discount", "优惠前商品金额"
        AFTER_DISCOUNT = "after_discount", "优惠后商品金额"

    class PriceSource(models.TextChoices):
        USER_INPUT = "user_input", "用户手动确认"
        CHECKOUT_PAGE = "checkout_page", "平台结算页"
        OFFICIAL_API = "official_api", "官方授权接口"
        ESTIMATED = "estimated", "估算值"

    class PromotionType(models.TextChoices):
        NONE = "none", "无优惠"
        FIXED = "fixed", "直接减金额"
        THRESHOLD = "threshold", "满额减"
        PERCENT = "percent", "百分比折扣"

    class PackageUnit(models.TextChoices):
        GRAM = "g", "克（g）"
        KILOGRAM = "kg", "千克（kg）"
        MILLILITER = "ml", "毫升（ml）"
        LITER = "L", "升（L）"
        PIECE = "piece", "件"

    session = models.ForeignKey(ComparisonSession, related_name="items", on_delete=models.CASCADE)
    # Snapshot fields below keep the comparison meaningful even after the source
    # product/variant is deleted, so the link must be nullable and SET_NULL.
    product_variant = models.ForeignKey(
        ProductVariant, related_name="comparison_items", on_delete=models.SET_NULL, null=True, blank=True
    )

    # Snapshots preserve the compared information if the source product is later edited.
    product_title_snapshot = models.CharField(max_length=250)
    platform_snapshot = models.CharField(max_length=16)
    product_external_id_snapshot = models.CharField(max_length=100, blank=True)
    sku_id_snapshot = models.CharField(max_length=120, blank=True)
    spec_snapshot = models.CharField(max_length=250, blank=True)
    package_amount_snapshot = models.DecimalField(max_digits=12, decimal_places=3)
    package_unit_snapshot = models.CharField(max_length=8, choices=PackageUnit.choices)
    units_per_package_snapshot = models.DecimalField(max_digits=10, decimal_places=3, default=1)

    # unit_price is the price of one sellable SKU/package, not the inner pack.
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    purchase_quantity = models.PositiveIntegerField(default=1)
    shipping_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    # Shipping threshold is checked against merchandise subtotal before coupons in MVP.
    free_shipping_threshold = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    free_shipping_basis = models.CharField(
        max_length=20, choices=FreeShippingBasis.choices, default=FreeShippingBasis.BEFORE_DISCOUNT
    )
    other_fees = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    promotion_type = models.CharField(max_length=16, choices=PromotionType.choices, default=PromotionType.NONE)
    promotion_threshold = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    # For percent, 10 means 10% off (not a 10% final price).
    promotion_value = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    promotion_max_discount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    promotion_note = models.CharField(max_length=250, blank=True)
    promotion_eligible = models.BooleanField(default=False)
    price_source = models.CharField(max_length=20, choices=PriceSource.choices, default=PriceSource.USER_INPUT)
    price_confirmed = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(unit_price__gte=0), name="comparison_price_nonnegative"),
            models.CheckConstraint(condition=models.Q(purchase_quantity__gte=1), name="comparison_qty_positive"),
            models.CheckConstraint(condition=models.Q(package_amount_snapshot__gt=0), name="comparison_amount_positive"),
            models.CheckConstraint(condition=models.Q(units_per_package_snapshot__gt=0), name="comparison_units_positive"),
        ]

    def save(self, *args, **kwargs):
        if self.product_variant_id:
            variant = self.product_variant
            if not self.product_title_snapshot:
                self.product_title_snapshot = variant.product.title
            if not self.platform_snapshot:
                self.platform_snapshot = variant.product.platform
            if not self.product_external_id_snapshot:
                self.product_external_id_snapshot = variant.product.external_product_id
            if not self.sku_id_snapshot:
                self.sku_id_snapshot = variant.sku_id
            if not self.spec_snapshot:
                self.spec_snapshot = variant.spec_text
            if not self.package_amount_snapshot:
                self.package_amount_snapshot = variant.package_amount
            if not self.package_unit_snapshot:
                self.package_unit_snapshot = variant.package_unit
            if not self.units_per_package_snapshot:
                self.units_per_package_snapshot = variant.units_per_package
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.product_title_snapshot} · {self.unit_price}"


class ComparisonPromotion(models.Model):
    """A coupon/promotion rule attached to one store offer.

    CartCompare only calculates combinations the user explicitly marks as eligible.
    A non-stackable promotion can be used alone; multiple promotions may be combined
    only when every selected promotion is marked stackable.
    """

    class PromotionType(models.TextChoices):
        FIXED = "fixed", "直接减金额"
        THRESHOLD = "threshold", "满额减"
        PERCENT = "percent", "百分比折扣"

    class ThresholdBasis(models.TextChoices):
        ORIGINAL_SUBTOTAL = "original_subtotal", "优惠前商品金额"
        REMAINING_SUBTOTAL = "remaining_subtotal", "前序优惠后金额"

    item = models.ForeignKey(ComparisonItem, related_name="promotions", on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    promotion_type = models.CharField(max_length=16, choices=PromotionType.choices)
    threshold = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    value = models.DecimalField(max_digits=12, decimal_places=2)
    max_discount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    eligible = models.BooleanField(default=False)
    stackable = models.BooleanField(default=False)
    exclusive_group = models.CharField(max_length=64, blank=True)
    threshold_basis = models.CharField(
        max_length=24, choices=ThresholdBasis.choices, default=ThresholdBasis.ORIGINAL_SUBTOTAL
    )
    priority = models.PositiveSmallIntegerField(default=100)
    note = models.CharField(max_length=250, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["priority", "id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(threshold__gte=0), name="promotion_threshold_nonnegative"),
            models.CheckConstraint(condition=models.Q(value__gte=0), name="promotion_value_nonnegative"),
        ]

    def __str__(self):
        return f"{self.name} · {self.item_id}"
