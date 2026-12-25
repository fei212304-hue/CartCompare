from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.catalog.models import Product, ProductVariant
from apps.comparisons.models import ComparisonItem, ComparisonSession

User = get_user_model()


class PhaseFiveApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="phase5-user", password="test-password-12345")
        self.client.force_authenticate(self.user)
        self.session = ComparisonSession.objects.create(owner=self.user, name="Phase 5 API test")
        self.item = self._item("85.00", "85g")

    def _item(self, price, spec):
        product = Product.objects.create(
            owner=self.user, platform="jd", external_product_id="sku-test",
            title="测试商品", source_url="https://item.jd.com/123.html",
            parse_status="parsed", data_source="url_parser", confirmed=True,
        )
        variant = ProductVariant.objects.create(
            product=product, sku_id="sku-test", spec_text=spec,
            package_amount=1, package_unit="piece", units_per_package=1,
        )
        return ComparisonItem.objects.create(
            session=self.session, product_variant=variant,
            product_title_snapshot=product.title, platform_snapshot=product.platform,
            spec_snapshot=variant.spec_text, package_amount_snapshot=variant.package_amount,
            package_unit_snapshot=variant.package_unit, units_per_package_snapshot=variant.units_per_package,
            unit_price=price, purchase_quantity=1,
        )

    def test_replace_promotions_and_calculate_combination(self):
        second = self._item("120.00", "单件")
        response = self.client.put(
            f"/api/comparison-items/{second.id}/promotions/",
            {"promotions": [
                {"name": "满100减20", "promotion_type": "threshold", "threshold": "100", "value": "20", "eligible": True, "stackable": True, "exclusive_group": "", "threshold_basis": "original_subtotal", "priority": 1, "note": ""},
                {"name": "9折", "promotion_type": "percent", "threshold": "0", "value": "10", "eligible": True, "stackable": True, "exclusive_group": "", "threshold_basis": "original_subtotal", "priority": 2, "note": ""},
            ]}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        calc = self.client.post(f"/api/comparisons/{self.session.id}/calculate/", {}, format="json")
        self.assertEqual(calc.status_code, 200)
        row = next(item for item in calc.data["results"] if item["item_id"] == second.id)
        self.assertEqual(row["discount"], "30.00")
        self.assertEqual(len(row["applied_promotions"]), 2)

    def test_negative_promotion_fields_return_400(self):
        negative_value = self.client.put(
            f"/api/comparison-items/{self.item.id}/promotions/",
            {"promotions": [
                {"name": "负优惠", "promotion_type": "fixed", "threshold": "0", "value": "-5", "eligible": True},
            ]}, format="json",
        )
        self.assertEqual(negative_value.status_code, 400)
        negative_cap = self.client.put(
            f"/api/comparison-items/{self.item.id}/promotions/",
            {"promotions": [
                {"name": "负封顶", "promotion_type": "fixed", "threshold": "0", "value": "5", "max_discount": "-1", "eligible": True},
            ]}, format="json",
        )
        self.assertEqual(negative_cap.status_code, 400)
        self.assertEqual(self.item.promotions.count(), 0)

    def test_fixed_promotion_requires_threshold_via_api(self):
        second = self._item("10.00", "单件")
        saved = self.client.put(
            f"/api/comparison-items/{second.id}/promotions/",
            {"promotions": [
                {"name": "满100减20", "promotion_type": "fixed", "threshold": "100", "value": "20", "eligible": True},
            ]}, format="json",
        )
        self.assertEqual(saved.status_code, 200)
        calc = self.client.post(f"/api/comparisons/{self.session.id}/calculate/", {}, format="json")
        row = next(item for item in calc.data["results"] if item["item_id"] == second.id)
        self.assertEqual(row["discount"], "0.00")
        self.assertEqual(row["total"], "10.00")

    def test_cart_optimizer_endpoint_uses_user_supplied_candidates(self):
        response = self.client.post(
            f"/api/comparisons/{self.session.id}/cart-optimization/",
            {
                "item_id": self.item.id,
                "base_subtotal": "85.00",
                "threshold": "100.00",
                "threshold_discount": "20.00",
                "promotion_eligible": True,
                "max_additional_spend": "30.00",
                "candidates": [
                    {"name": "纸巾", "unit_price": "7.50", "max_quantity": 2, "utility_score": 4},
                    {"name": "笔记本", "unit_price": "16.00", "max_quantity": 1, "utility_score": 5},
                ],
            }, format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "plans_found")
        self.assertEqual(response.data["recommended_plan"]["additional_spend"], "15.00")

    def test_other_users_cannot_replace_item_promotions(self):
        other = User.objects.create_user(username="another-user", password="test-password-12345")
        self.client.force_authenticate(other)
        response = self.client.put(
            f"/api/comparison-items/{self.item.id}/promotions/", {"promotions": []}, format="json"
        )
        self.assertEqual(response.status_code, 404)
