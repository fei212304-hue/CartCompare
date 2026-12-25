import unittest
from decimal import Decimal

from apps.comparisons.services.cart_optimizer import (
    CartOptimizationError,
    optimize_threshold_addons,
)


class CartOptimizerTests(unittest.TestCase):
    def test_finds_minimum_spend_to_reach_threshold(self):
        result = optimize_threshold_addons(
            base_subtotal="85.00", threshold="100.00", threshold_discount="20.00",
            max_additional_spend="30.00", candidates=[
                {"name": "纸巾", "unit_price": "7.50", "max_quantity": 2, "utility_score": 4},
                {"name": "笔记本", "unit_price": "16.00", "max_quantity": 1, "utility_score": 5},
                {"name": "饮料", "unit_price": "8.90", "max_quantity": 2, "utility_score": 3},
            ],
        )
        self.assertEqual(result["status"], "plans_found")
        self.assertEqual(result["recommended_plan"]["additional_spend"], "15.00")
        self.assertEqual(result["recommended_plan"]["incremental_net_cost"], "-5.00")

    def test_current_cart_already_qualifies(self):
        result = optimize_threshold_addons(
            base_subtotal="120", threshold="100", threshold_discount="20", candidates=[]
        )
        self.assertEqual(result["status"], "already_qualified")

    def test_no_plan_within_budget(self):
        result = optimize_threshold_addons(
            base_subtotal="85", threshold="100", threshold_discount="20",
            max_additional_spend="10", candidates=[{"name": "商品A", "unit_price": "12", "max_quantity": 1}],
        )
        self.assertEqual(result["status"], "no_feasible_plan")

    def test_rejects_invalid_candidate_quantity(self):
        with self.assertRaises(CartOptimizationError):
            optimize_threshold_addons(
                base_subtotal="85", threshold="100", threshold_discount="20",
                candidates=[{"name": "商品A", "unit_price": "5", "max_quantity": 11}],
            )

    def test_utility_breaks_tie_at_same_spend(self):
        result = optimize_threshold_addons(
            base_subtotal="90", threshold="100", threshold_discount="10",
            candidates=[
                {"name": "A", "unit_price": "10", "max_quantity": 1, "utility_score": 1},
                {"name": "B", "unit_price": "10", "max_quantity": 1, "utility_score": 5},
            ],
        )
        self.assertEqual(result["recommended_plan"]["items"][0]["name"], "B")

    def test_discount_is_capped_at_order_amount(self):
        result = optimize_threshold_addons(
            base_subtotal="5", threshold="10", threshold_discount="50",
            candidates=[{"name": "商品A", "unit_price": "5", "max_quantity": 1}],
        )
        self.assertEqual(result["recommended_plan"]["discount_unlocked"], "10.00")
        self.assertEqual(result["recommended_plan"]["estimated_order_total"], "0.00")

    def test_requires_confirmed_coupon_eligibility(self):
        with self.assertRaises(CartOptimizationError):
            optimize_threshold_addons(
                base_subtotal="85", threshold="100", threshold_discount="20",
                candidates=[{"name": "商品A", "unit_price": "15", "max_quantity": 1}],
                promotion_eligible=False,
            )


if __name__ == "__main__":
    unittest.main()
