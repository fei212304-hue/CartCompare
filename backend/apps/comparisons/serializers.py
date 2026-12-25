from decimal import Decimal

from django.db import transaction
from rest_framework import serializers

from apps.catalog.models import Product, ProductVariant
from apps.catalog.serializers import ProductVariantSerializer
from .models import ComparisonItem, ComparisonPromotion, ComparisonSession


class ComparisonSessionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ComparisonSession
        fields = ["id", "name", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]


class ProductInputSerializer(serializers.ModelSerializer):
    data_source = serializers.ChoiceField(choices=[("url_parser", "链接解析"), ("share_text", "分享文案"), ("manual", "手动录入")])

    class Meta:
        model = Product
        fields = [
            "platform", "external_product_id", "title", "source_url",
            "parse_status", "data_source", "confirmed",
        ]


class VariantInputSerializer(serializers.ModelSerializer):
    def validate_package_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("每内包装净含量必须大于0。")
        return value

    def validate_units_per_package(self, value):
        if value <= 0:
            raise serializers.ValidationError("每个 SKU 的内包装数量必须大于0。")
        return value

    class Meta:
        model = ProductVariant
        fields = ["sku_id", "spec_text", "package_amount", "package_unit", "units_per_package"]


class ComparisonPromotionInputSerializer(serializers.ModelSerializer):
    threshold = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"), required=False, default=Decimal("0"))
    value = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"))
    max_discount = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal("0"), required=False, allow_null=True
    )
    priority = serializers.IntegerField(min_value=0, max_value=999, required=False, default=100)

    class Meta:
        model = ComparisonPromotion
        fields = [
            "name", "promotion_type", "threshold", "value", "max_discount",
            "eligible", "stackable", "exclusive_group", "threshold_basis",
            "priority", "note",
        ]

    def validate(self, attrs):
        ptype = attrs.get("promotion_type", getattr(self.instance, "promotion_type", None))
        value = attrs.get("value", getattr(self.instance, "value", 0))
        if ptype == "percent" and value > 100:
            raise serializers.ValidationError({"value": "百分比优惠不能超过100%。"})
        return attrs


class ComparisonPromotionReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = ComparisonPromotion
        fields = [
            "id", "name", "promotion_type", "threshold", "value", "max_discount",
            "eligible", "stackable", "exclusive_group", "threshold_basis",
            "priority", "note",
        ]
        read_only_fields = fields


class ComparisonItemCreateSerializer(serializers.Serializer):
    product = ProductInputSerializer()
    variant = VariantInputSerializer()
    unit_price = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)
    purchase_quantity = serializers.IntegerField(min_value=1, default=1)
    shipping_fee = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0, default=0)
    free_shipping_threshold = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=0, required=False, allow_null=True
    )
    free_shipping_basis = serializers.ChoiceField(choices=ComparisonItem.FreeShippingBasis.choices, default="before_discount")
    other_fees = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0, default=0)
    promotion_type = serializers.ChoiceField(choices=ComparisonItem.PromotionType.choices, default="none")
    promotion_threshold = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0, default=0)
    promotion_value = serializers.DecimalField(max_digits=7, decimal_places=2, min_value=0, default=0)
    promotion_max_discount = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=0, required=False, allow_null=True
    )
    promotion_note = serializers.CharField(max_length=250, required=False, allow_blank=True)
    promotion_eligible = serializers.BooleanField(default=False)
    price_source = serializers.ChoiceField(
        choices=[
            ("user_input", "用户手动确认"), ("checkout_page", "平台结算页"),
            ("estimated", "估算值"),
        ],
        default="user_input",
    )
    price_confirmed = serializers.BooleanField(default=False)
    promotions = ComparisonPromotionInputSerializer(many=True, required=False, max_length=12)

    def validate(self, attrs):
        if attrs.get("promotion_type") == "percent" and attrs.get("promotion_value", 0) > 100:
            raise serializers.ValidationError({"promotion_value": "百分比优惠不能超过100%。"})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        product_data = validated_data.pop("product")
        variant_data = validated_data.pop("variant")
        promotions_data = validated_data.pop("promotions", [])
        session = self.context["session"]
        product = Product.objects.create(owner=self.context["request"].user, **product_data)
        variant = ProductVariant.objects.create(product=product, **variant_data)
        item = ComparisonItem.objects.create(
            session=session,
            product_variant=variant,
            product_title_snapshot=product.title,
            platform_snapshot=product.platform,
            product_external_id_snapshot=product.external_product_id,
            sku_id_snapshot=variant.sku_id,
            spec_snapshot=variant.spec_text,
            package_amount_snapshot=variant.package_amount,
            package_unit_snapshot=variant.package_unit,
            units_per_package_snapshot=variant.units_per_package,
            **validated_data,
        )
        ComparisonPromotion.objects.bulk_create([
            ComparisonPromotion(item=item, **promotion) for promotion in promotions_data
        ])
        return item


class ComparisonItemReadSerializer(serializers.ModelSerializer):
    promotions = ComparisonPromotionReadSerializer(many=True, read_only=True)
    product_title = serializers.CharField(source="product_title_snapshot", read_only=True)
    platform = serializers.CharField(source="platform_snapshot", read_only=True)
    spec_text = serializers.CharField(source="spec_snapshot", read_only=True)
    product_id = serializers.CharField(source="product_external_id_snapshot", read_only=True)
    sku_id = serializers.CharField(source="sku_id_snapshot", read_only=True)

    class Meta:
        model = ComparisonItem
        fields = [
            "id", "product_title", "platform", "product_id", "sku_id", "spec_text",
            "unit_price", "purchase_quantity", "shipping_fee", "free_shipping_threshold",
            "free_shipping_basis", "other_fees", "promotion_type", "promotion_threshold", "promotion_value",
            "promotion_max_discount", "promotion_note", "promotion_eligible", "price_source", "price_confirmed",
            "package_amount_snapshot", "package_unit_snapshot", "units_per_package_snapshot", "promotions", "created_at",
        ]
        read_only_fields = fields


class ComparisonSessionReadSerializer(serializers.ModelSerializer):
    items = ComparisonItemReadSerializer(many=True, read_only=True)

    class Meta:
        model = ComparisonSession
        fields = ["id", "name", "created_at", "updated_at", "calculated_at", "items"]


class ComparisonSessionUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ComparisonSession
        fields = ["name"]


class ComparisonItemUpdateSerializer(serializers.ModelSerializer):
    price_source = serializers.ChoiceField(
        choices=[
            ("user_input", "用户手动确认"), ("checkout_page", "平台结算页"),
            ("estimated", "估算值"),
        ],
        required=False,
    )
    unit_price = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)
    purchase_quantity = serializers.IntegerField(min_value=1)
    shipping_fee = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)
    other_fees = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)
    promotion_threshold = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)
    promotion_value = serializers.DecimalField(max_digits=7, decimal_places=2, min_value=0)
    free_shipping_threshold = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0, required=False, allow_null=True)
    promotion_max_discount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0, required=False, allow_null=True)

    def validate(self, attrs):
        promotion_type = attrs.get("promotion_type", getattr(self.instance, "promotion_type", "none"))
        promotion_value = attrs.get("promotion_value", getattr(self.instance, "promotion_value", 0))
        if promotion_type == "percent" and promotion_value > 100:
            raise serializers.ValidationError({"promotion_value": "百分比优惠不能超过100%。"})
        return attrs

    class Meta:
        model = ComparisonItem
        fields = [
            "unit_price", "purchase_quantity", "shipping_fee", "free_shipping_threshold",
            "other_fees", "promotion_type", "promotion_threshold", "promotion_value",
            "promotion_max_discount", "promotion_note", "promotion_eligible", "free_shipping_basis", "price_source", "price_confirmed",
        ]


class ComparisonPromotionReplaceSerializer(serializers.Serializer):
    promotions = ComparisonPromotionInputSerializer(many=True, max_length=12)


class CartOptimizationCandidateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    unit_price = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"))
    max_quantity = serializers.IntegerField(min_value=1, max_value=10, default=1)
    utility_score = serializers.IntegerField(min_value=0, max_value=5, default=0)


class CartOptimizationRequestSerializer(serializers.Serializer):
    item_id = serializers.IntegerField(min_value=1)
    base_subtotal = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"), required=False)
    threshold = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"))
    threshold_discount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"))
    promotion_eligible = serializers.BooleanField()
    max_additional_spend = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"), max_value=Decimal("500"), default=Decimal("300"))
    candidates = CartOptimizationCandidateSerializer(many=True, max_length=20)
