from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name="Product",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("platform", models.CharField(choices=[("taobao", "淘宝"), ("tmall", "天猫"), ("jd", "京东"), ("pdd", "拼多多"), ("manual", "手动录入")], db_index=True, max_length=16)),
                ("external_product_id", models.CharField(blank=True, db_index=True, max_length=100)),
                ("title", models.CharField(max_length=250)),
                ("source_url", models.URLField(blank=True, max_length=1500)),
                ("parse_status", models.CharField(choices=[("parsed", "已解析链接"), ("needs_confirmation", "待用户确认"), ("manual", "手动录入")], default="needs_confirmation", max_length=24)),
                ("data_source", models.CharField(choices=[("url_parser", "链接解析"), ("share_text", "分享文案"), ("official_api", "官方授权接口"), ("manual", "手动录入")], default="manual", max_length=20)),
                ("confirmed", models.BooleanField(default=False)),
                ("source_updated_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"ordering": ["-updated_at"]},
        ),
        migrations.CreateModel(
            name="ProductVariant",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("sku_id", models.CharField(blank=True, db_index=True, max_length=120)),
                ("spec_text", models.CharField(blank=True, max_length=250)),
                ("package_amount", models.DecimalField(decimal_places=3, max_digits=12)),
                ("package_unit", models.CharField(choices=[("g", "克（g）"), ("kg", "千克（kg）"), ("ml", "毫升（ml）"), ("L", "升（L）"), ("piece", "件")], max_length=8)),
                ("units_per_package", models.DecimalField(decimal_places=3, default=1, max_digits=10)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("product", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="variants", to="catalog.product")),
            ],
            options={"ordering": ["id"]},
        ),
        migrations.AddIndex(
            model_name="product",
            index=models.Index(fields=["platform", "external_product_id"], name="catalog_pro_platfor_9fc9b8_idx"),
        ),
        migrations.AddConstraint(
            model_name="productvariant",
            constraint=models.CheckConstraint(condition=models.Q(("package_amount__gt", 0)), name="variant_amount_gt_zero"),
        ),
        migrations.AddConstraint(
            model_name="productvariant",
            constraint=models.CheckConstraint(condition=models.Q(("units_per_package__gt", 0)), name="variant_units_gt_zero"),
        ),
    ]
