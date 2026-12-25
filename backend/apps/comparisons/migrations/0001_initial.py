import uuid
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = [("catalog", "0001_initial")]
    operations = [
        migrations.CreateModel(
            name="ComparisonSession",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(default="我的比价清单", max_length=120)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("calculated_at", models.DateTimeField(blank=True, null=True)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="ComparisonItem",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("product_title_snapshot", models.CharField(max_length=250)),
                ("platform_snapshot", models.CharField(max_length=16)),
                ("spec_snapshot", models.CharField(blank=True, max_length=250)),
                ("package_amount_snapshot", models.DecimalField(decimal_places=3, max_digits=12)),
                ("package_unit_snapshot", models.CharField(choices=[("g", "克（g）"), ("kg", "千克（kg）"), ("ml", "毫升（ml）"), ("L", "升（L）"), ("piece", "件")], max_length=8)),
                ("units_per_package_snapshot", models.DecimalField(decimal_places=3, default=1, max_digits=10)),
                ("unit_price", models.DecimalField(decimal_places=2, max_digits=12)),
                ("purchase_quantity", models.PositiveIntegerField(default=1)),
                ("shipping_fee", models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ("free_shipping_threshold", models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True)),
                ("other_fees", models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ("promotion_type", models.CharField(choices=[("none", "无优惠"), ("fixed", "直接减金额"), ("threshold", "满额减"), ("percent", "百分比折扣")], default="none", max_length=16)),
                ("promotion_threshold", models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ("promotion_value", models.DecimalField(decimal_places=2, default=0, max_digits=7)),
                ("promotion_max_discount", models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True)),
                ("promotion_note", models.CharField(blank=True, max_length=250)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("product_variant", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="comparison_items", to="catalog.productvariant")),
                ("session", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="items", to="comparisons.comparisonsession")),
            ],
            options={"ordering": ["id"]},
        ),
        migrations.AddConstraint(
            model_name="comparisonitem",
            constraint=models.CheckConstraint(condition=models.Q(("unit_price__gte", 0)), name="comparison_price_nonnegative"),
        ),
        migrations.AddConstraint(
            model_name="comparisonitem",
            constraint=models.CheckConstraint(condition=models.Q(("purchase_quantity__gte", 1)), name="comparison_qty_positive"),
        ),
        migrations.AddConstraint(
            model_name="comparisonitem",
            constraint=models.CheckConstraint(condition=models.Q(("package_amount_snapshot__gt", 0)), name="comparison_amount_positive"),
        ),
        migrations.AddConstraint(
            model_name="comparisonitem",
            constraint=models.CheckConstraint(condition=models.Q(("units_per_package_snapshot__gt", 0)), name="comparison_units_positive"),
        ),
    ]
