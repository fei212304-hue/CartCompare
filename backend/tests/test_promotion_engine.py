import unittest
from decimal import Decimal

from apps.comparisons.services.promotion_engine import (
    PromotionCalculationError,
    best_promotion_combination,
)


class PromotionCombinationTests(unittest.TestCase):
    def test_combines_only_explicitly_stackable_promotions(self):
        result = best_promotion_combination("120", [
            {"name": "店铺满100减20", "promotion_type": "threshold", "threshold": "100", "value": "20", "eligible": True, "stackable": True, "priority": 1},
            {"name": "平台9折", "promotion_type": "percent", "threshold": "0", "value": "10", "eligible": True, "stackable": True, "priority": 2},
            {"name": "会员专享减25", "promotion_type": "fixed", "value": "25", "eligible": True, "stackable": False, "priority": 3},
        ])
        self.assertEqual(result["discount"], Decimal("30.00"))
        self.assertEqual([p["name"] for p in result["applied_promotions"]], ["店铺满100减20", "平台9折"])

    def test_non_stackable_promotions_are_not_combined(self):
        result = best_promotion_combination("100", [
            {"name": "券A", "promotion_type": "fixed", "value": "8", "eligible": True, "stackable": True},
            {"name": "券B", "promotion_type": "fixed", "value": "9", "eligible": True, "stackable": False},
        ])
        self.assertEqual(result["discount"], Decimal("9.00"))
        self.assertEqual(len(result["applied_promotions"]), 1)

    def test_exclusive_group_prevents_same_group_combination(self):
        result = best_promotion_combination("100", [
            {"name": "店铺券", "promotion_type": "fixed", "value": "10", "eligible": True, "stackable": True, "exclusive_group": "store"},
            {"name": "店铺折扣", "promotion_type": "fixed", "value": "8", "eligible": True, "stackable": True, "exclusive_group": "store"},
            {"name": "平台券", "promotion_type": "fixed", "value": "5", "eligible": True, "stackable": True, "exclusive_group": "platform"},
        ])
        self.assertEqual(result["discount"], Decimal("15.00"))
        self.assertEqual(len(result["applied_promotions"]), 2)

    def test_ineligible_coupon_is_never_applied(self):
        result = best_promotion_combination("100", [
            {"name": "会员券", "promotion_type": "fixed", "value": "30", "eligible": False},
        ])
        self.assertEqual(result["discount"], Decimal("0.00"))
        self.assertEqual(result["ineligible_promotions"], ["会员券"])

    def test_remaining_subtotal_threshold_basis(self):
        result = best_promotion_combination("100", [
            {"name": "先减20", "promotion_type": "fixed", "value": "20", "eligible": True, "stackable": True, "priority": 1},
            {"name": "剩余满90减10", "promotion_type": "threshold", "threshold": "90", "value": "10", "eligible": True, "stackable": True, "priority": 2, "threshold_basis": "remaining_subtotal"},
        ])
        self.assertEqual(result["discount"], Decimal("20.00"))

    def test_fixed_coupon_respects_threshold(self):
        not_met = best_promotion_combination("10", [
            {"name": "满100减20", "promotion_type": "fixed", "threshold": "100", "value": "20", "eligible": True},
        ])
        met = best_promotion_combination("100", [
            {"name": "满100减20", "promotion_type": "fixed", "threshold": "100", "value": "20", "eligible": True},
        ])
        self.assertEqual(not_met["discount"], Decimal("0.00"))
        self.assertEqual(not_met["applied_promotions"], [])
        self.assertEqual(met["discount"], Decimal("20.00"))

    def test_rejects_more_than_twelve_promotions(self):
        promos = [{"name": f"券{i}", "promotion_type": "fixed", "value": "1", "eligible": True} for i in range(13)]
        with self.assertRaises(PromotionCalculationError):
            best_promotion_combination("100", promos)


if __name__ == "__main__":
    unittest.main()
