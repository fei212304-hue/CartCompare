from django.db import transaction
from rest_framework import serializers

from .models import Product, ProductVariant


class ProductVariantSerializer(serializers.ModelSerializer):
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
        fields = [
            "id", "sku_id", "spec_text", "package_amount", "package_unit",
            "units_per_package", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class ProductSerializer(serializers.ModelSerializer):
    data_source = serializers.ChoiceField(choices=[("url_parser", "链接解析"), ("share_text", "分享文案"), ("manual", "手动录入")])
    variants = ProductVariantSerializer(many=True, required=False)

    class Meta:
        model = Product
        fields = [
            "id", "platform", "external_product_id", "title", "source_url",
            "parse_status", "data_source", "confirmed", "source_updated_at",
            "variants", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    @transaction.atomic
    def create(self, validated_data):
        variants_data = validated_data.pop("variants", [])
        product = Product.objects.create(owner=self.context["request"].user, **validated_data)
        ProductVariant.objects.bulk_create([
            ProductVariant(product=product, **variant_data)
            for variant_data in variants_data
        ])
        return product

    @transaction.atomic
    def update(self, instance, validated_data):
        variants_data = validated_data.pop("variants", None)
        for key, value in validated_data.items():
            setattr(instance, key, value)
        instance.save()
        if variants_data is not None:
            # Replacing variants is explicit: PATCH with "variants" replaces the list.
            instance.variants.all().delete()
            ProductVariant.objects.bulk_create([
                ProductVariant(product=instance, **variant_data)
                for variant_data in variants_data
            ])
        return instance
