from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("comparisons", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.AddField(
            model_name="comparisonsession",
            name="owner",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="cartcompare_sessions", to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name="comparisonitem",
            name="free_shipping_basis",
            field=models.CharField(choices=[("before_discount", "优惠前商品金额"), ("after_discount", "优惠后商品金额")], default="before_discount", max_length=20),
        ),
        migrations.AddField(
            model_name="comparisonitem",
            name="promotion_eligible",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="comparisonitem",
            name="price_source",
            field=models.CharField(choices=[("user_input", "用户手动确认"), ("checkout_page", "平台结算页"), ("official_api", "官方授权接口"), ("estimated", "估算值")], default="user_input", max_length=20),
        ),
        migrations.AddField(
            model_name="comparisonitem",
            name="price_confirmed",
            field=models.BooleanField(default=False),
        ),
    ]
