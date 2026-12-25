import unittest
from decimal import Decimal

from apps.comparisons.services.price_engine import PriceCalculationError, calculate_price


class PriceEngineTests(unittest.TestCase):
    def test_fixed_coupon_and_shipping(self):
        result = calculate_price(
            unit_price="40.00", purchase_quantity=1, package_amount="1", package_unit="kg",
            shipping_fee="6.00", promotion_type="fixed", promotion_value="5.00",
        )
        self.assertEqual(result["subtotal"], Decimal("40.00"))
        self.assertEqual(result["discount"], Decimal("5.00"))
        self.assertEqual(result["total"], Decimal("41.00"))

    def test_threshold_coupon_only_when_qualified(self):
        result = calculate_price(
            unit_price="39.90", package_amount="500", package_unit="g",
            promotion_type="threshold", promotion_threshold="100", promotion_value="20",
        )
        self.assertEqual(result["discount"], Decimal("0.00"))

    def test_percent_coupon_with_cap(self):
        result = calculate_price(
            unit_price="200", package_amount="1", package_unit="piece",
            promotion_type="percent", promotion_value="20", promotion_max_discount="15",
        )
        self.assertEqual(result["discount"], Decimal("15.00"))
        self.assertEqual(result["total"], Decimal("185.00"))

    def test_free_shipping_threshold_uses_pre_discount_subtotal(self):
        result = calculate_price(
            unit_price="100", package_amount="1", package_unit="piece",
            shipping_fee="8", free_shipping_threshold="99",
            promotion_type="fixed", promotion_value="30",
        )
        self.assertEqual(result["shipping"], Decimal("0.00"))
        self.assertEqual(result["total"], Decimal("70.00"))

    def test_package_and_purchase_quantity_normalization(self):
        result = calculate_price(
            unit_price="40", purchase_quantity=2, package_amount="500", package_unit="g",
            units_per_package=2,
        )
        self.assertEqual(result["quantity_total"], Decimal("2000"))
        self.assertEqual(result["unit_cost"], Decimal("4.0000"))
        self.assertEqual(result["unit_label"], "每100g")

    def test_liter_normalizes_to_100ml(self):
        result = calculate_price(
            unit_price="20", package_amount="1", package_unit="L",
        )
        self.assertEqual(result["quantity_total"], Decimal("1000"))
        self.assertEqual(result["unit_cost"], Decimal("2.0000"))
        self.assertEqual(result["unit_label"], "每100ml")

    def test_piece_unit_cost(self):
        result = calculate_price(
            unit_price="12", purchase_quantity=2, package_amount="6", package_unit="piece",
        )
        self.assertEqual(result["unit_cost"], Decimal("2.0000"))
        self.assertEqual(result["unit_label"], "每件")

    def test_negative_price_rejected(self):
        with self.assertRaises(PriceCalculationError):
            calculate_price(unit_price="-1", package_amount="1", package_unit="piece")

    def test_invalid_unit_rejected(self):
        with self.assertRaises(PriceCalculationError):
            calculate_price(unit_price="1", package_amount="1", package_unit="box")

    def test_ineligible_coupon_is_not_counted(self):
        result = calculate_price(
            unit_price="100", package_amount="1", package_unit="piece",
            promotion_type="fixed", promotion_value="20", promotion_eligible=False,
        )
        self.assertEqual(result["discount"], Decimal("0.00"))
        self.assertEqual(result["total"], Decimal("100.00"))
        self.assertEqual(result["promotion_status"], "not_eligible")

    def test_free_shipping_can_use_after_discount_subtotal(self):
        before_discount = calculate_price(
            unit_price="100", package_amount="1", package_unit="piece",
            shipping_fee="8", free_shipping_threshold="90",
            free_shipping_basis="before_discount", promotion_type="fixed",
            promotion_value="20", promotion_eligible=True,
        )
        after_discount = calculate_price(
            unit_price="100", package_amount="1", package_unit="piece",
            shipping_fee="8", free_shipping_threshold="90",
            free_shipping_basis="after_discount", promotion_type="fixed",
            promotion_value="20", promotion_eligible=True,
        )
        self.assertEqual(before_discount["shipping"], Decimal("0.00"))
        self.assertEqual(after_discount["shipping"], Decimal("8.00"))

    def test_percent_discount_cannot_exceed_one_hundred(self):
        with self.assertRaises(PriceCalculationError):
            calculate_price(
                unit_price="10", package_amount="1", package_unit="piece",
                promotion_type="percent", promotion_value="101", promotion_eligible=False,
            )

    def test_negative_shipping_threshold_rejected(self):
        with self.assertRaises(PriceCalculationError):
            calculate_price(
                unit_price="10", package_amount="1", package_unit="piece",
                free_shipping_threshold="-1",
            )

    def test_multi_coupon_combination_is_returned_in_breakdown(self):
        result = calculate_price(
            unit_price="120", package_amount="1", package_unit="piece",
            promotions=[
                {"name": "满100减20", "promotion_type": "threshold", "threshold": "100", "value": "20", "eligible": True, "stackable": True, "priority": 1},
                {"name": "9折", "promotion_type": "percent", "threshold": "0", "value": "10", "eligible": True, "stackable": True, "priority": 2},
            ],
        )
        self.assertEqual(result["discount"], Decimal("30.00"))
        self.assertEqual(len(result["applied_promotions"]), 2)

    def test_legacy_fixed_promotion_respects_threshold(self):
        not_met = calculate_price(
            unit_price="10", package_amount="1", package_unit="piece",
            promotion_type="fixed", promotion_threshold="100", promotion_value="20",
            promotion_eligible=True,
        )
        met = calculate_price(
            unit_price="100", package_amount="1", package_unit="piece",
            promotion_type="fixed", promotion_threshold="100", promotion_value="20",
            promotion_eligible=True,
        )
        self.assertEqual(not_met["discount"], Decimal("0.00"))
        self.assertEqual(not_met["total"], Decimal("10.00"))
        self.assertEqual(met["discount"], Decimal("20.00"))

    def test_zero_free_shipping_threshold_means_unconditional_free_shipping(self):
        result = calculate_price(
            unit_price="10", package_amount="1", package_unit="piece",
            shipping_fee="8", free_shipping_threshold="0",
        )
        self.assertEqual(result["shipping"], Decimal("0.00"))
        self.assertEqual(result["total"], Decimal("10.00"))

    def test_legacy_single_promotion_remains_supported(self):
        result = calculate_price(
            unit_price="100", package_amount="1", package_unit="piece",
            promotion_type="fixed", promotion_value="8", promotion_eligible=True,
        )
        self.assertEqual(result["discount"], Decimal("8.00"))


if __name__ == "__main__":
    unittest.main()
