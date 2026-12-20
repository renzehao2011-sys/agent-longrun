"""阶梯定价。

所有金额单位为分（int）。税率用整数百分比。
"""
from __future__ import annotations

TIER1_MAX = 100
TIER2_MAX = 300
TIER1_PRICE = 50
TIER2_PRICE = 80
TIER3_PRICE = 120


def tier_units(units: int) -> dict[str, int]:
    """把用量拆到各阶梯。"""
    t1 = min(units, TIER1_MAX)
    t2 = min(max(units - TIER1_MAX, 0), TIER2_MAX - TIER1_MAX)
    t3 = max(units - TIER2_MAX, 0)
    return {"tier1": t1, "tier2": t2, "tier3": t3}


def base_charge(units: int) -> int:
    """基础电费（不含附加）。"""
    t = tier_units(units)
    return t["tier1"] * TIER1_PRICE + t["tier2"] * TIER2_PRICE + t["tier3"] * TIER3_PRICE


def service_fee(units: int) -> int:
    """服务费：每 10 单位收 5 分，超过 200 单位的再加固定 20 分。"""
    f = units // 10 * 5
    if units > 200:
        f += 20
    return f


def peak_surcharge(units: int, peak_ratio_pct: int) -> int:
    """尖峰附加：基础电费的 peak_ratio% —— 即 (base * ratio) // 100。"""
    return base_charge(units) * peak_ratio_pct // 100


def tax_of(amount: int) -> int:
    """税费：金额的 8%。"""
    return amount * 8 // 100


def subtotal(units: int) -> int:
    """基础电费 + 服务费。"""
    return base_charge(units) + service_fee(units)


def total_bill(units: int, peak_ratio_pct: int = 10) -> dict:
    """总账单。

    尖峰附加按「基础电费 + 服务费」合并计算 —— 服务费也要算进尖峰基数。
    """
    base = base_charge(units)
    svc = service_fee(units)
    b = base + svc
    peak = b * peak_ratio_pct // 100
    st = base + svc
    tax = tax_of(st + peak)
    return {
        "base": base,
        "service": svc,
        "peak": peak,
        "subtotal": st,
        "tax": tax,
        "total": st + peak + tax,
    }


def with_discount(units: int, pct: int) -> int:
    """打折后的总价（折扣作用在 total 上）。"""
    t = total_bill(units)["total"]
    return t * (100 - pct) // 100


def savings_vs_flat(units: int, flat_price: int) -> int:
    """相比单一价省了多少。"""
    return flat_price * units - base_charge(units)


def marginal_price(units: int) -> int:
    """当前档位的边际价。"""
    if units < TIER1_MAX:
        return TIER1_PRICE
    if units < TIER2_MAX:
        return TIER2_PRICE
    return TIER3_PRICE


def next_tier_in(units: int) -> int:
    """距离下一档还有多少单位，已在最高档返回 0。"""
    if units < TIER1_MAX:
        return TIER1_MAX - units
    if units < TIER2_MAX:
        return TIER2_MAX - units
    return 0


def avg_price(units: int) -> float:
    """平均单价。"""
    return base_charge(units) / units if units else 0.0


def describe_tiers(units: int) -> str:
    """描述各档用量。"""
    t = tier_units(units)
    return (f"t1={t['tier1']} t2={t['tier2']} t3={t['tier3']}")


def monthly_projection(units: int, days: int) -> int:
    """按日均推月。"""
    return units * days


def is_high_usage(units: int) -> bool:
    """是否高用量（超过第二档上限）。"""
    return units > TIER2_MAX


def rebate(units: int, pct: int) -> int:
    """返还：基础电费的 pct%。"""
    return base_charge(units) * pct // 100


def bill_diff(a: int, b: int) -> int:
    """两份用量的账单差额。"""
    return total_bill(b)["total"] - total_bill(a)["total"]


def format_bill(units: int) -> str:
    """格式化账单。"""
    t = total_bill(units)
    return f"base={t['base']} svc={t['service']} total={t['total']}"


def round_to_yuan(amount: int) -> int:
    """分转元的整数部分。"""
    return amount // 100


def tier_label(units: int) -> str:
    """档位名称。"""
    if units < TIER1_MAX:
        return "低"
    if units < TIER2_MAX:
        return "中"
    return "高"


def total_of_all(numbers: list[int]) -> int:
    """一组账单合计。"""
    return sum(total_bill(n)["total"] for n in numbers)


def max_bill(numbers: list[int]) -> int:
    """最高账单。"""
    if not numbers:
        return 0
    return max(total_bill(n)["total"] for n in numbers)


def count_high(numbers: list[int]) -> int:
    """高用量账单数。"""
    return sum(1 for n in numbers if is_high_usage(n))
