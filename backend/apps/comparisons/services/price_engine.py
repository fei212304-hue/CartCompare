"""Deterministic CartCompare MVP price engine.

Rules documented for this MVP:
- unit_price is the price of one sellable SKU/package.
- fixed: promotion_value is a direct currency discount, still gated by promotion_threshold.
- threshold: apply promotion_value if subtotal >= promotion_threshold.
- percent: promotion_value is the percent OFF (e.g. 10 means 10% off).
- free shipping threshold: 0 means unconditional free shipping; empty/None disables the rule.
- free shipping threshold can use pre- or post-coupon merchandise subtotal.
- discounts are only applied when the user confirms eligibility.
- new records can use multiple promotions; stacking is allowed only when every selected rule explicitly allows it.
- legacy single-promotion fields remain supported for compatibility.
- weight is compared per 100 g, volume per 100 ml, and piece goods per piece.
"""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from .promotion_engine import best_promotion_combination, PromotionCalculationError

CENT = Decimal("0.01")
FOUR_PLACES = Decimal("0.0001")
ONE_HUNDRED = Decimal("100")
THOUSAND = Decimal("1000")


class PriceCalculationError(ValueError):
    """Raised when an item has invalid numeric or unit inputs."""


def _decimal(value, field_name: str) -> Decimal:
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise PriceCalculationError(f"{field_name} 必须是有效数字。")
    if not result.is_finite():
        raise PriceCalculationError(f"{field_name} 必须是有限数字。")
    return result


def _money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def normalize_quantity(package_amount, package_unit: str, units_per_package, purchase_quantity):
    amount = _decimal(package_amount, "package_amount")
    units = _decimal(units_per_package, "units_per_package")
    purchase = _decimal(purchase_quantity, "purchase_quantity")
    if amount <= 0 or units <= 0 or purchase <= 0:
        raise PriceCalculationError("商品规格数量和购买数量必须大于0。")

    total = amount * units * purchase
    if package_unit == "kg":
        return total * THOUSAND, "g", "每100g", ONE_HUNDRED
    if package_unit == "g":
        return total, "g", "每100g", ONE_HUNDRED
    if package_unit == "L":
        return total * THOUSAND, "ml", "每100ml", ONE_HUNDRED
    if package_unit == "ml":
        return total, "ml", "每100ml", ONE_HUNDRED
    if package_unit == "piece":
        return total, "piece", "每件", Decimal("1")
    raise PriceCalculationError("暂不支持该商品计量单位。")


def calculate_price(
    *,
    unit_price,
    purchase_quantity=1,
    package_amount,
    package_unit,
    units_per_package=1,
    shipping_fee=0,
    free_shipping_threshold=None,
    other_fees=0,
    promotion_type="none",
    promotion_threshold=0,
    promotion_value=0,
    promotion_max_discount=None,
    promotion_eligible=True,
    free_shipping_basis="before_discount",
    promotions=None,
):
    """Return a Decimal-based breakdown for one item / store offer."""
    price = _decimal(unit_price, "unit_price")
    quantity = _decimal(purchase_quantity, "purchase_quantity")
    shipping = _decimal(shipping_fee, "shipping_fee")
    extras = _decimal(other_fees, "other_fees")
    threshold = _decimal(promotion_threshold, "promotion_threshold")
    value = _decimal(promotion_value, "promotion_value")

    if price < 0 or quantity < 1 or quantity != quantity.to_integral_value():
        raise PriceCalculationError("单价不能为负数，购买数量必须是大于等于1的整数。")
    if shipping < 0 or extras < 0 or threshold < 0 or value < 0:
        raise PriceCalculationError("运费、其他费用、优惠门槛和优惠值不能为负数。")

    subtotal = _money(price * quantity)
    promotion_breakdown = []
    ineligible_promotions = []
    if promotions is not None:
        try:
            combination = best_promotion_combination(subtotal, promotions)
        except PromotionCalculationError as exc:
            raise PriceCalculationError(str(exc))
        discount = combination["discount"]
        promotion_breakdown = combination["applied_promotions"]
        ineligible_promotions = combination["ineligible_promotions"]
    else:
        # Backward compatibility for records created before multi-coupon support.
        if promotion_type not in {"none", "fixed", "threshold", "percent"}:
            raise PriceCalculationError("不支持的优惠类型。")
        if promotion_type == "percent" and value > 100:
            raise PriceCalculationError("百分比优惠值不能超过100。")
        discount = Decimal("0.00")
        if promotion_eligible and promotion_type == "fixed" and subtotal >= threshold:
            discount = value
        elif promotion_eligible and promotion_type == "threshold" and subtotal >= threshold:
            discount = value
        elif promotion_eligible and promotion_type == "percent" and subtotal >= threshold:
            discount = subtotal * value / ONE_HUNDRED
        if promotion_max_discount not in (None, ""):
            cap = _decimal(promotion_max_discount, "promotion_max_discount")
            if cap < 0:
                raise PriceCalculationError("优惠封顶金额不能为负数。")
            discount = min(discount, cap)
        discount = _money(min(max(discount, Decimal("0")), subtotal))
        if discount > 0:
            promotion_breakdown = [{"id": None, "name": "原有优惠规则", "type": promotion_type, "discount": discount, "note": ""}]
        elif promotion_type != "none" and not promotion_eligible:
            ineligible_promotions = ["原有优惠规则"]

    effective_shipping = shipping
    if free_shipping_threshold not in (None, ""):
        free_threshold = _decimal(free_shipping_threshold, "free_shipping_threshold")
        if free_threshold < 0:
            raise PriceCalculationError("包邮门槛不能为负数。")
        if free_shipping_basis not in {"before_discount", "after_discount"}:
            raise PriceCalculationError("不支持的包邮门槛计算口径。")
        qualifying_amount = subtotal if free_shipping_basis == "before_discount" else subtotal - discount
        # A threshold of 0 means "no minimum": the order ships free directly.
        if qualifying_amount >= free_threshold:
            effective_shipping = Decimal("0.00")

    effective_shipping = _money(effective_shipping)
    extras = _money(extras)
    total = _money(max(Decimal("0"), subtotal - discount + effective_shipping + extras))

    quantity_total, base_unit, unit_label, display_factor = normalize_quantity(
        package_amount, package_unit, units_per_package, quantity
    )
    if quantity_total <= 0:
        raise PriceCalculationError("商品总规格数量必须大于0。")
    unit_cost = (total / quantity_total * display_factor).quantize(
        FOUR_PLACES, rounding=ROUND_HALF_UP
    )

    return {
        "currency": "CNY",
        "subtotal": subtotal,
        "discount": discount,
        "shipping": effective_shipping,
        "other_fees": extras,
        "total": total,
        "quantity_total": quantity_total,
        "quantity_unit": base_unit,
        "unit_cost": unit_cost,
        "unit_label": unit_label,
        "promotion_applied": discount > 0,
        "promotion_eligible": bool(promotion_eligible) or bool(promotion_breakdown),
        "promotion_status": "applied" if discount > 0 else ("not_eligible" if ineligible_promotions else "not_applied"),
        "applied_promotions": promotion_breakdown,
        "ineligible_promotions": ineligible_promotions,
        "free_shipping_basis": free_shipping_basis,
    }
