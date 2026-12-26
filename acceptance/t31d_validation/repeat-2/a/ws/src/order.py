from __future__ import annotations

"""订单结算模块：优惠券、会员折扣、运费、税费的组合计算。

这是真实业务里典型的大文件——单文件承载多个互相调用的环节，
任何一处改动都要考虑对下游的影响。
"""

TAX_RATE = 8          # 税率，百分比整数
FREE_SHIPPING_MIN = 99  # 满 99 免运费
BASE_SHIPPING = 12

MEMBER_LEVELS = {
    "normal": 100,
    "silver": 95,
    "gold": 90,
    "platinum": 85,
}


def validate_coupons(coupons: list[dict]) -> list[str]:
    """检查优惠券列表，返回问题描述，空列表表示合法。"""
    errs = []
    for i, c in enumerate(coupons):
        if not isinstance(c, dict):
            errs.append(f"#{i} 不是 dict")
            continue
        t = c.get("type")
        if t not in ("amount", "pct", "threshold", "shipping"):
            errs.append(f"#{i} 未知类型 {t!r}")
            continue
        v = c.get("value", 0)
        if not isinstance(v, int):
            errs.append(f"#{i} value 必须是 int")
        elif v < 0:
            errs.append(f"#{i} value 不能为负")
        elif t == "pct" and v > 100:
            errs.append(f"#{i} pct 不能超过 100")
        if t == "threshold":
            mn = c.get("min", 0)
            if not isinstance(mn, int) or mn < 0:
                errs.append(f"#{i} threshold 的 min 必须是非负 int")
    return errs


def apply_coupons(subtotal: int, coupons: list[dict]) -> int:
    """按顺序应用优惠券，返回应用后的金额（不小于 0）。"""
    total = subtotal
    for c in coupons:
        t = c["type"]
        v = c.get("value", 0)
        if t == "amount":
            total -= v
        elif t == "pct":
            total = total * (100 - v) // 100
        elif t == "threshold":
            if total >= c.get("min", 0):
                total -= v
        elif t == "shipping":
            pass          # 运费券不影响商品金额，由 shipping_fee 处理
        total = max(0, total)
    return total


def shipping_fee(subtotal: int, coupons: list[dict]) -> int:
    """运费。满额免运费；运费券直接抵。"""
    if subtotal >= FREE_SHIPPING_MIN:
        return 0
    fee = BASE_SHIPPING
    for c in coupons:
        if c.get("type") == "shipping":
            fee -= c.get("value", 0)
    return max(0, fee)


def member_discount(subtotal: int, level: str) -> int:
    """会员折扣。未知等级按 normal 处理。"""
    pct = MEMBER_LEVELS.get(level, MEMBER_LEVELS["normal"])
    return subtotal * pct // 100


def tax(amount: int) -> int:
    """税额，向下取整。"""
    return amount * TAX_RATE // 100


def settle(items: list[dict], coupons: list[dict],
           level: str = "normal") -> dict:
    """结算。返回各项明细。

    items: [{"price": int, "qty": int}]
    """
    problems = validate_coupons(coupons)
    if problems:
        return {"ok": False, "errors": problems}

    subtotal = sum(i["price"] * i["qty"] for i in items)

    after_member = member_discount(subtotal, level)
    after_coupon = apply_coupons(after_member, coupons)
    ship = shipping_fee(after_coupon, coupons)
    t = tax(after_coupon + ship)

    return {
        "ok": True,
        "subtotal": subtotal,
        "member_level": level,
        "after_member": after_member,
        "after_coupon": after_coupon,
        "shipping": ship,
        "tax": t,
        "total": after_coupon + ship + t,
    }


def preview(items: list[dict], coupons: list[dict],
            level: str = "normal") -> str:
    """一行预览文本，给前端列表用。"""
    r = settle(items, coupons, level)
    if not r["ok"]:
        return "参数有误：" + "; ".join(r["errors"])
    return (f"{r['subtotal']} - {r['subtotal'] - r['after_coupon']}"
            f" = {r['after_coupon']} + 运费{r['shipping']} + 税{r['tax']}"
            f" = {r['total']}")


def total_savings(items: list[dict], coupons: list[dict],
                  level: str = "normal") -> int:
    """这次结算一共省了多少（会员折扣 + 优惠券）。"""
    r = settle(items, coupons, level)
    if not r["ok"]:
        return 0
    return r["subtotal"] - r["after_coupon"]


def describe_level(level: str) -> str:
    """会员等级的中文名，给界面用。"""
    names = {
        "normal": "普通会员",
        "silver": "白银会员",
        "gold": "黄金会员",
        "platinum": "铂金会员",
    }
    return names.get(level, names["normal"])


def coupon_hint(items: list[dict], coupons: list[dict],
                level: str = "normal") -> str:
    """提示还差多少能再用一张券，给购物车用。"""
    r = settle(items, coupons, level)
    if not r["ok"]:
        return ""
    gap = FREE_SHIPPING_MIN - r["after_coupon"]
    if gap <= 0:
        return "已免运费"
    return f"再买 {gap} 元免运费"


def best_coupon_combo(items: list[dict], combos: list[list[dict]],
                      level: str = "normal") -> dict:
    """从多组优惠券里挑实付最低的一组。空 combos 返回 None。"""
    best = None
    for c in combos:
        r = settle(items, c, level)
        if not r["ok"]:
            continue
        if best is None or r["total"] < best[1]["total"]:
            best = (c, r)
    if best is None:
        return {"ok": False, "errors": ["没有可用的组合"]}
    return {"ok": True, "coupons": best[0], "result": best[1]}


def split_payment(total: int, parts: int) -> list[int]:
    """把总额拆成 parts 份，前几份多 1 元，保证加起来正好等于 total。"""
    if parts <= 0:
        return []
    base_each, rem = divmod(total, parts)
    return [base_each + (1 if i < rem else 0) for i in range(parts)]
