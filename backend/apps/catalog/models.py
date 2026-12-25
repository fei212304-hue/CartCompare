from django.conf import settings
from django.db import models


class Product(models.Model):
    class Platform(models.TextChoices):
        TAOBAO = "taobao", "淘宝"
        TMALL = "tmall", "天猫"
        JD = "jd", "京东"
        PDD = "pdd", "拼多多"
        MANUAL = "manual", "手动录入"

    class ParseStatus(models.TextChoices):
        PARSED = "parsed", "已解析链接"
        NEEDS_CONFIRMATION = "needs_confirmation", "待用户确认"
        MANUAL = "manual", "手动录入"

    class DataSource(models.TextChoices):
        URL_PARSER = "url_parser", "链接解析"
        SHARE_TEXT = "share_text", "分享文案"
        OFFICIAL_API = "official_api", "官方授权接口"
        MANUAL = "manual", "手动录入"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE, related_name="cartcompare_products")
    platform = models.CharField(max_length=16, choices=Platform.choices, db_index=True)
    external_product_id = models.CharField(max_length=100, blank=True, db_index=True)
    title = models.CharField(max_length=250)
    source_url = models.URLField(max_length=1500, blank=True)
    parse_status = models.CharField(
        max_length=24, choices=ParseStatus.choices, default=ParseStatus.NEEDS_CONFIRMATION
    )
    data_source = models.CharField(
        max_length=20, choices=DataSource.choices, default=DataSource.MANUAL
    )
    confirmed = models.BooleanField(default=False)
    source_updated_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        indexes = [models.Index(fields=["platform", "external_product_id"], name="catalog_pro_platfor_9fc9b8_idx")]

    def __str__(self):
        return f"{self.get_platform_display()} · {self.title}"


class ProductVariant(models.Model):
    class PackageUnit(models.TextChoices):
        GRAM = "g", "克（g）"
        KILOGRAM = "kg", "千克（kg）"
        MILLILITER = "ml", "毫升（ml）"
        LITER = "L", "升（L）"
        PIECE = "piece", "件"

    product = models.ForeignKey(Product, related_name="variants", on_delete=models.CASCADE)
    sku_id = models.CharField(max_length=120, blank=True, db_index=True)
    spec_text = models.CharField(max_length=250, blank=True)
    # Content amount in one inner pack, e.g. 500 g.
    package_amount = models.DecimalField(max_digits=12, decimal_places=3)
    package_unit = models.CharField(max_length=8, choices=PackageUnit.choices)
    # Number of inner packs in one sellable SKU, e.g. 2 for 500 g x 2 bags.
    units_per_package = models.DecimalField(max_digits=10, decimal_places=3, default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(package_amount__gt=0), name="variant_amount_gt_zero"),
            models.CheckConstraint(condition=models.Q(units_per_package__gt=0), name="variant_units_gt_zero"),
        ]

    def __str__(self):
        return self.spec_text or f"{self.package_amount} {self.package_unit}"
