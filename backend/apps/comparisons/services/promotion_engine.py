"""Deterministic coupon-combination engine for one store offer."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from itertools import combinations

CENT = Decimal("0.01")
MAX_PROMOTIONS = 12


class PromotionCalculationError(ValueError):
    pass


def _d(value, field):
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise PromotionCalculationError(f"{field} 必须是有效数字。")
    if not result.is_finite():
        raise PromotionCalculationError(f"{field} 必须是有限数字。")
    return result


def _money(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _validate_promotion(promo):
    ptype = promo.get("promotion_type", promo.get("type"))
    if ptype not in {"fixed", "threshold", "percent"}:
        raise PromotionCalculationError("优惠类型必须是 fixed、threshold 或 percent。")
    threshold = _d(promo.get("threshold", 0), "优惠门槛")
    value = _d(promo.get("value", 0), "优惠值")
    cap_raw = promo.get("max_discount")
    cap = None if cap_raw in (None, "") else _d(cap_raw, "优惠封顶")
    if threshold < 0 or value < 0 or (cap is not None and cap < 0):
        raise PromotionCalculationError("优惠门槛、优惠值和封顶金额不能为负数。")
    if ptype == "percent" and value > 100:
        raise PromotionCalculationError("百分比优惠不能超过100%。")
    basis = promo.get("threshold_basis", "original_subtotal")
    if basis not in {"original_subtotal", "remaining_subtotal"}:
        raise PromotionCalculationError("不支持的优惠门槛计算口径。")
    return {
        "id": promo.get("id"),
        "name": str(promo.get("name") or "优惠"),
        "promotion_type": ptype,
        "threshold": threshold,
        "value": value,
        "max_discount": cap,
        "eligible": bool(promo.get("eligible", False)),
        "stackable": bool(promo.get("stackable", False)),
        "exclusive_group": str(promo.get("exclusive_group") or "").strip(),
        "threshold_basis": basis,
        "priority": int(promo.get("priority", 100)),
        "note": str(promo.get("note") or ""),
    }


def _valid_subset(selected):
    if len(selected) <= 1:
        return True
    # Conservative rule: every coupon must explicitly allow stacking.
    if not all(p["stackable"] for p in selected):
        return False
    groups = [p["exclusive_group"] for p in selected if p["exclusive_group"]]
    return len(groups) == len(set(groups))


def _evaluate_subset(subtotal, selected):
    remaining = subtotal
    total_discount = Decimal("0.00")
    applied = []
    for promo in sorted(selected, key=lambda p: (p["priority"], str(p["id"] or ""), p["name"])):
        threshold_amount = subtotal if promo["threshold_basis"] == "original_subtotal" else remaining
        ptype = promo["promotion_type"]
        if ptype == "fixed":
            # Fixed-amount coupons also honour their threshold: a "满100减20"
            # style direct discount must not apply before the threshold is met.
            discount = promo["value"] if threshold_amount >= promo["threshold"] else Decimal("0")
        elif ptype == "threshold":
            discount = promo["value"] if threshold_amount >= promo["threshold"] else Decimal("0")
        else:
            discount = remaining * promo["value"] / Decimal("100") if threshold_amount >= promo["threshold"] else Decimal("0")
        if promo["max_discount"] is not None:
            discount = min(discount, promo["max_discount"])
        discount = _money(min(max(discount, Decimal("0")), remaining))
        if discount > 0:
            remaining = _money(remaining - discount)
            total_discount = _money(total_discount + discount)
            applied.append({
                "id": promo["id"],
                "name": promo["name"],
                "type": ptype,
                "discount": discount,
                "note": promo["note"],
            })
    return total_discount, applied


def best_promotion_combination(subtotal, promotions):
    """Find the greatest valid discount among eligible coupon combinations.

    Supports at most 12 rules to keep evaluation bounded (2^12 combinations).
    A single non-stackable promotion may be used alone. A combination is valid
    only when every selected rule explicitly allows stacking and no exclusive
    group is repeated. Tie-break: fewer coupons, then deterministic order.
    """
    subtotal = _money(_d(subtotal, "商品金额"))
    if subtotal < 0:
        raise PromotionCalculationError("商品金额不能为负数。")
    normalized = [_validate_promotion(p) for p in promotions]
    if len(normalized) > MAX_PROMOTIONS:
        raise PromotionCalculationError(f"单个商品方案最多支持 {MAX_PROMOTIONS} 条优惠规则。")
    eligible = [p for p in normalized if p["eligible"]]
    ineligible = [p["name"] for p in normalized if not p["eligible"]]

    best_discount = Decimal("0.00")
    best_applied = []
    best_key = (0, ())
    n = len(eligible)
    for size in range(1, n + 1):
        for subset in combinations(eligible, size):
            if not _valid_subset(subset):
                continue
            discount, applied = _evaluate_subset(subtotal, subset)
            names = tuple(p["name"] for p in subset)
            key = (len(applied), names)
            if discount > best_discount or (discount == best_discount and discount > 0 and (not best_applied or key < best_key)):
                best_discount = discount
                best_applied = applied
                best_key = key

    return {
        "discount": _money(best_discount),
        "applied_promotions": best_applied,
        "ineligible_promotions": ineligible,
        "eligible_promotion_count": len(eligible),
        "combination_policy": "仅计算已确认资格的优惠；多券叠加要求所有被选优惠显式允许叠加；同一互斥组最多使用一条。",
    }
