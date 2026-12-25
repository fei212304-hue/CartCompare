from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("comparisons", "0002_phase4_security_and_rules")]

    operations = [
        migrations.CreateModel(
            name="ComparisonPromotion",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=100)),
                ("promotion_type", models.CharField(choices=[("fixed", "直接减金额"), ("threshold", "满额减"), ("percent", "百分比折扣")], max_length=16)),
                ("threshold", models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ("value", models.DecimalField(decimal_places=2, max_digits=12)),
                ("max_discount", models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True)),
                ("eligible", models.BooleanField(default=False)),
                ("stackable", models.BooleanField(default=False)),
                ("exclusive_group", models.CharField(blank=True, max_length=64)),
                ("threshold_basis", models.CharField(choices=[("original_subtotal", "优惠前商品金额"), ("remaining_subtotal", "前序优惠后金额")], default="original_subtotal", max_length=24)),
                ("priority", models.PositiveSmallIntegerField(default=100)),
                ("note", models.CharField(blank=True, max_length=250)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("item", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="promotions", to="comparisons.comparisonitem")),
            ],
            options={"ordering": ["priority", "id"]},
        ),
        migrations.AddConstraint(
            model_name="comparisonpromotion",
            constraint=models.CheckConstraint(condition=models.Q(("threshold__gte", 0)), name="promotion_threshold_nonnegative"),
        ),
        migrations.AddConstraint(
            model_name="comparisonpromotion",
            constraint=models.CheckConstraint(condition=models.Q(("value__gte", 0)), name="promotion_value_nonnegative"),
        ),
    ]
