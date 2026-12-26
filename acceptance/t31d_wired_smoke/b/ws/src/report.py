"""报表汇总。

所有金额单位为分（int），避免浮点误差。
"""
from __future__ import annotations


def parse_rows(raw: list[str]) -> list[dict]:
    """把 "name,amount,count" 形式的行解析成 dict。"""
    out = []
    for line in raw:
        parts = line.split(",")
        if len(parts) != 3:
            continue
        out.append({
            "name": parts[0].strip(),
            "amount": int(parts[1]),
            "count": int(parts[2]),
        })
    return out


def total_amount(rows: list[dict]) -> int:
    """金额合计。"""
    return sum(r["amount"] for r in rows)


def total_count(rows: list[dict]) -> int:
    """件数合计。"""
    return sum(r["count"] for r in rows)


def total_discount(rows: list[dict]) -> int:
    """优惠合计：每件满 1000 减 100。"""
    d = 0
    for r in rows:
        if r["amount"] >= 1000:
            d += 100 * r["count"]
    return d


def total_tax(rows: list[dict]) -> int:
    """税额：按金额合计的 8%。"""
    return total_amount(rows) * 8 // 100


def avg_amount(rows: list[dict]) -> int:
    """单件均价，空列表返回 0。"""
    c = total_count(rows)
    return total_amount(rows) // c if c else 0


def per_row_share(rows: list[dict]) -> list[dict]:
    """每行占总金额的比例（千分比，避免浮点）。"""
    tot = total_amount(rows)
    if not tot:
        return [dict(r, share=0) for r in rows]
    return [dict(r, share=r["amount"] * 1000 // tot) for r in rows]


def group_by_prefix(rows: list[dict]) -> dict[str, int]:
    """按 name 的首字符分组汇总金额。"""
    out: dict[str, int] = {}
    for r in rows:
        k = r["name"][:1] or "-"
        out[k] = out.get(k, 0) + r["amount"]
    return out


def top_rows(rows: list[dict], k: int = 3) -> list[dict]:
    """金额最大的 k 行，按金额降序。"""
    return sorted(rows, key=lambda r: -r["amount"])[:k]


def finalize(rows: list[dict]) -> dict:
    """出报表。

    净额 = 金额合计 - 优惠合计，再加税。
    """
    gross = total_amount(rows)
    disc = total_discount(rows)
    tax = total_tax(rows)
    net = gross - disc + tax
    return {
        "gross": gross,
        "discount": disc,
        "tax": tax,
        "net": net,
        "count": total_count(rows),
    }


def render_text(rows: list[dict]) -> str:
    """把报表渲染成多行文本。"""
    f = finalize(rows)
    lines = [
        f"gross={f['gross']}",
        f"discount={f['discount']}",
        f"tax={f['tax']}",
        f"net={f['net']}",
        f"count={f['count']}",
    ]
    return "\n".join(lines)


def csv_export(rows: list[dict]) -> str:
    """导出 CSV。"""
    out = ["name,amount,count"]
    for r in rows:
        out.append(f"{r['name']},{r['amount']},{r['count']}")
    return "\n".join(out)


def validate(rows: list[dict]) -> list[str]:
    """校验：金额和件数不能为负。"""
    errs = []
    for i, r in enumerate(rows):
        if r["amount"] < 0:
            errs.append(f"row {i}: amount<0")
        if r["count"] < 0:
            errs.append(f"row {i}: count<0")
    return errs


def summary_line(rows: list[dict]) -> str:
    """一行摘要。"""
    f = finalize(rows)
    return f"{f['count']} 件 / 净额 {f['net']}"


def compare(a: list[dict], b: list[dict]) -> dict:
    """两份报表的差异。"""
    return {
        "gross_delta": total_amount(b) - total_amount(a),
        "count_delta": total_count(b) - total_count(a),
    }


def merge(*sets: list[dict]) -> list[dict]:
    """合并多份报表。"""
    out: list[dict] = []
    for s in sets:
        out.extend(s)
    return out


def largest_name(rows: list[dict]) -> str:
    """金额最大的那一行的名字。"""
    if not rows:
        return ""
    return max(rows, key=lambda r: r["amount"])["name"]


def names(rows: list[dict]) -> list[str]:
    """所有行的名字。"""
    return [r["name"] for r in rows]


def count_rows(rows: list[dict]) -> int:
    """行数。"""
    return len(rows)
