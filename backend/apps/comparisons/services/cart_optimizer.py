"""Bounded-knapsack helper for transparent, user-provided threshold add-ons."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

CENT = Decimal("0.01")


class CartOptimizationError(ValueError):
    pass


def _d(value, field):
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise CartOptimizationError(f"{field} 必须是有效数字。")
    if not result.is_finite():
        raise CartOptimizationError(f"{field} 必须是有限数字。")
    return result


def _cents(value):
    return int((_d(value, "金额").quantize(CENT, rounding=ROUND_HALF_UP) * 100))


def optimize_threshold_addons(*, base_subtotal, threshold, threshold_discount, candidates, max_additional_spend=300, promotion_eligible=True):
    """Return the smallest-cost candidate set reaching a threshold.

    Candidates are explicitly supplied by the user (not scraped or recommended
    from a marketplace). For each exact spend, DP keeps the combination with
    the highest declared utility score, then fewer units. Returns up to 3 plans.
    """
    base = _d(base_subtotal, "当前商品金额")
    target = _d(threshold, "满减门槛")
    discount = _d(threshold_discount, "满减金额")
    budget = _d(max_additional_spend, "最高加购预算")
    if min(base, target, discount, budget) < 0:
        raise CartOptimizationError("金额不能为负数。")
    if target <= 0 or discount <= 0:
        raise CartOptimizationError("满减门槛和满减金额必须大于0。")
    if not promotion_eligible:
        raise CartOptimizationError("请先确认当前账号具备该满减活动的使用资格。")
    if budget > Decimal("500"):
        raise CartOptimizationError("最高加购预算不能超过500元，以控制优化计算规模。")
    if len(candidates) > 20:
        raise CartOptimizationError("一次最多分析20种候选商品。")

    if base >= target:
        return {
            "status": "already_qualified", "gap": "0.00", "plans": [],
            "message": "当前商品金额已经达到满减门槛，无需为了优惠额外加购。",
        }

    gap_cents = _cents(target - base)
    budget_cents = _cents(budget)
    normalized = []
    for index, candidate in enumerate(candidates):
        name = str(candidate.get("name") or f"候选商品{index + 1}").strip()[:100]
        price_cents = _cents(candidate.get("unit_price", 0))
        max_qty = int(candidate.get("max_quantity", 1))
        utility = int(candidate.get("utility_score", 0))
        if price_cents <= 0 or max_qty < 1 or max_qty > 10:
            raise CartOptimizationError("候选商品单价必须大于0，最大数量必须为1到10。")
        if utility < 0 or utility > 5:
            raise CartOptimizationError("实用程度评分必须在0到5之间。")
        normalized.append({"name": name, "price_cents": price_cents, "max_quantity": max_qty, "utility_score": utility})

    # amount_cents -> (utility_score, total_units, picks tuple[(candidate_index, qty)])
    dp = {0: (0, 0, tuple())}
    for index, candidate in enumerate(normalized):
        previous = list(dp.items())
        for amount, state in previous:
            for qty in range(1, candidate["max_quantity"] + 1):
                new_amount = amount + candidate["price_cents"] * qty
                if new_amount > budget_cents:
                    break
                new_state = (
                    state[0] + candidate["utility_score"] * qty,
                    state[1] + qty,
                    state[2] + ((index, qty),),
                )
                old = dp.get(new_amount)
                if old is None or (new_state[0], -new_state[1]) > (old[0], -old[1]):
                    dp[new_amount] = new_state

    feasible = [(amount, state) for amount, state in dp.items() if amount >= gap_cents and amount > 0]
    feasible.sort(key=lambda pair: (pair[0], -pair[1][0], pair[1][1]))
    if not feasible:
        return {
            "status": "no_feasible_plan", "gap": f"{gap_cents / 100:.2f}", "plans": [],
            "message": "在当前候选商品和加购预算内，无法达到满减门槛。",
        }

    plans = []
    seen_spends = set()
    for spend_cents, state in feasible:
        if spend_cents in seen_spends:
            continue
        seen_spends.add(spend_cents)
        spend = Decimal(spend_cents) / 100
        effective_discount = min(discount, base + spend).quantize(CENT, rounding=ROUND_HALF_UP)
        net = spend - effective_discount
        chosen = [
            {"name": normalized[idx]["name"], "quantity": qty,
             "unit_price": f"{normalized[idx]['price_cents'] / 100:.2f}",
             "line_total": f"{normalized[idx]['price_cents'] * qty / 100:.2f}"}
            for idx, qty in state[2]
        ]
        plans.append({
            "additional_spend": f"{spend:.2f}",
            "discount_unlocked": f"{effective_discount:.2f}",
            "incremental_net_cost": f"{net:.2f}",
            "estimated_order_total": f"{(base + spend - effective_discount):.2f}",
            "amount_over_threshold": f"{(base + spend - target):.2f}",
            "utility_score": state[0],
            "total_units": state[1],
            "items": chosen,
        })
        if len(plans) == 3:
            break

    return {
        "status": "plans_found",
        "gap": f"{gap_cents / 100:.2f}",
        "budget": f"{budget:.2f}",
        "plans": plans,
        "recommended_plan": plans[0],
        "message": "建议仅从你确实需要的候选商品中选择。加购金额不是节省金额；请比较加购支出与新增优惠。",
    }
