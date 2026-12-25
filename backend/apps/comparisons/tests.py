from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.catalog.models import Product, ProductVariant
from .models import ComparisonItem, ComparisonSession


class ComparisonCalculateAPITests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="compare-test", password="CartCompare!2026")
        self.client.force_authenticate(self.user)
        self.session = ComparisonSession.objects.create(owner=self.user, name="测试比价")
        self._add_item("淘宝", "taobao", "100", "500", "g", "39.90", "3.00")
        self._add_item("京东", "jd", "200", "1000", "g", "35.90", "0.00")

    def _add_item(self, title, platform, product_id, amount, unit, price, discount):
        product = Product.objects.create(
            owner=self.user,
            platform=platform,
            external_product_id=product_id,
            title=title,
            confirmed=True,
        )
        variant = ProductVariant.objects.create(
            product=product,
            spec_text=f"{amount}{unit}",
            package_amount=amount,
            package_unit=unit,
            units_per_package=1,
        )
        ComparisonItem.objects.create(
            session=self.session,
            product_variant=variant,
            unit_price=price,
            purchase_quantity=1,
            promotion_type="fixed",
            promotion_value=discount,
        )

    def test_calculate_returns_payment_and_unit_cost_ranks(self):
        response = self.client.post(
            f"/api/comparisons/{self.session.id}/calculate/", {}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 2)
        self.assertIn("lowest_payment_item_id", response.data)
        self.assertIn("lowest_unit_cost_item_id", response.data)
        for row in response.data["results"]:
            for field in ("subtotal", "discount", "shipping", "other_fees", "total"):
                self.assertIsInstance(row[field], str)
                self.assertRegex(row[field], r"^\d+\.\d{2}$")
            self.assertRegex(row["unit_cost"], r"^\d+\.\d{4}$")
            self.assertIsInstance(row["quantity_total"], str)
            for promotion in row["applied_promotions"]:
                self.assertRegex(promotion["discount"], r"^\d+\.\d{2}$")

    def test_deleting_product_keeps_item_snapshot_and_calculation(self):
        item = self.session.items.order_by("id").first()
        expected_product_id = item.product_variant.product.external_product_id
        product = item.product_variant.product
        response = self.client.delete(f"/api/products/{product.id}/")
        self.assertEqual(response.status_code, 204)
        item.refresh_from_db()
        self.assertIsNone(item.product_variant)
        self.assertEqual(item.product_external_id_snapshot, expected_product_id)
        calc = self.client.post(f"/api/comparisons/{self.session.id}/calculate/", {}, format="json")
        self.assertEqual(calc.status_code, 200)
        row = next(result for result in calc.data["results"] if result["item_id"] == item.id)
        self.assertEqual(row["product_id"], expected_product_id)

    def test_deleting_user_cascades_without_protect_error(self):
        self.user.delete()
        self.assertFalse(ComparisonItem.objects.filter(session=self.session).exists())

    def test_session_can_be_renamed_and_deleted(self):
        response = self.client.patch(
            f"/api/comparisons/{self.session.id}/", {"name": "新名字"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["name"], "新名字")
        deleted = self.client.delete(f"/api/comparisons/{self.session.id}/")
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(ComparisonSession.objects.filter(id=self.session.id).exists())
