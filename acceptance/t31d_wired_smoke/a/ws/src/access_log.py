"""访问日志聚合：把 nginx 风格的访问日志压成运营报表。

这是真实业务里典型的大文件——单文件承载解析、聚合、分位数、报表四层，
彼此通过 dict 传递，改一处要照顾下游三处。
"""
from __future__ import annotations

import re
from collections import defaultdict

# 常见的一行：
# 10.0.0.7 - - [06/Dec/2026:03:11:42 +0800] "GET /api/orders?page=2 HTTP/1.1" 200 1532 0.042
LINE_RE = re.compile(
    r'(?P<ip>\S+) \S+ \S+ \[(?P<ts>[^\]]+)\] '
    r'"(?P<method>[A-Z]+) (?P<path>\S+) [^"]*" '
    r'(?P<status>\d{3}) (?P<bytes>\d+) (?P<rt>[\d.]+)'
)

MONTHS = {
    "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
    "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12,
}

# 5xx 里哪些算「服务端错误」。502/503/504 是网关层，通常由上游超时引起，
# 运营报表要和 500（业务代码崩）分开统计。
GATEWAY_STATUS = (502, 503, 504)


def parse_ts(ts: str) -> dict:
    """'06/Dec/2026:03:11:42 +0800' -> 结构化时间。"""
    day, mon, rest = ts.split("/", 2)
    year, rest = rest.split(":", 1)
    hh, mm, ss_zone = rest.split(":")
    ss, zone = ss_zone.split(" ", 1)
    return {
        "d": int(day),
        "mon": MONTHS[mon],
        "y": int(year),
        "h": int(hh),
        "mi": int(mm),
        "s": int(ss),
        "zone": zone,
    }


def parse_line(line: str) -> dict | None:
    """解析一行。格式不对返回 None，不抛异常——日志里总有脏行。"""
    m = LINE_RE.match(line.strip())
    if not m:
        return None
    g = m.groupdict()
    try:
        t = parse_ts(g["ts"])
    except (ValueError, KeyError):
        return None
    return {
        "ip": g["ip"],
        "path": g["path"].split("?")[0],
        "query": g["path"].split("?")[1] if "?" in g["path"] else "",
        "method": g["method"],
        "status": int(g["status"]),
        "bytes": int(g["bytes"]),
        "rt": float(g["rt"]),
        "hour": t["h"],
        "day": f'{t["y"]:04d}-{t["mon"]:02d}-{t["d"]:02d}',
    }


def load(lines: list[str]) -> list[dict]:
    """批量解析，丢掉脏行。"""
    out = []
    for ln in lines:
        r = parse_line(ln)
        if r is not None:
            out.append(r)
    return out


def by_path(records: list[dict]) -> dict:
    """按接口聚合：请求数、总耗时、错误数。

    这里的 err 是「异常响应数」，4xx 和 5xx 都算——运营看的是「用户有没有吃瘪」。
    与 error_rate() 的口径不同，那个只算 5xx（系统侧错误）。
    """
    agg = defaultdict(lambda: {"n": 0, "rt": 0.0, "err": 0})
    for r in records:
        k = r["path"]
        agg[k]["n"] += 1
        agg[k]["rt"] += r["rt"]
        if r["status"] >= 400:
            agg[k]["err"] += 1
    return dict(agg)


def by_hour(records: list[dict]) -> dict:
    """按小时聚合请求量。返回 24 个键，没数据的小时给 0。"""
    out = {h: 0 for h in range(24)}
    for r in records:
        out[r["hour"]] += 1
    return out


def by_status_bucket(records: list[dict]) -> dict:
    """状态码分桶：2xx / 3xx / 4xx / 5xx。"""
    out = {"2xx": 0, "3xx": 0, "4xx": 0, "5xx": 0}
    for r in records:
        b = f"{r['status'] // 100}xx"
        if b in out:
            out[b] += 1
    return out


def count_gateway_errors(records: list[dict]) -> int:
    """网关层错误数（502/503/504）。"""
    return sum(1 for r in records if r["status"] in GATEWAY_STATUS)


def count_biz_errors(records: list[dict]) -> int:
    """业务层错误数（500，不含网关层）。"""
    return sum(1 for r in records if r["status"] == 500)


def p95(records: list[dict]) -> float:
    """响应时间 P95。样本不足 20 条时直接给最大值，分位数在小样本上没意义。"""
    if not records:
        return 0.0
    vals = sorted(r["rt"] for r in records)
    if len(vals) < 20:
        return vals[-1]
    idx = int(len(vals) * 0.95) - 1
    return vals[max(0, min(idx, len(vals) - 1))]


def error_rate(records: list[dict]) -> float:
    """错误率，百分比，保留两位。

    口径：4xx 是客户端问题（参数错、没权限），不算系统错误；
    只有 5xx 计入错误率。这是运营和研发吵过很多次才定下来的口径。
    """
    if not records:
        return 0.0
    errs = sum(1 for r in records if 500 <= r["status"] < 600)
    return round(errs * 100.0 / len(records), 2)


def gateway_share(records: list[dict]) -> float:
    """网关错误占 5xx 的比例，百分比。

    用于判断「这次告警是上游挂了还是我们代码挂了」。
    """
    total_5xx = sum(1 for r in records if r["status"] >= 500)
    if not total_5xx:
        return 0.0
    return round(count_gateway_errors(records) * 100.0 / total_5xx, 2)


def slowest_path(records: list[dict], top: int = 3) -> list[tuple]:
    """按平均耗时排序，取前 top 个。返回 (path, 平均ms, 次数)。"""
    agg = by_path(records)
    rows = []
    for path, a in agg.items():
        avg = a["rt"] / a["n"] * 1000 if a["n"] else 0.0
        rows.append((path, round(avg, 1), a["n"]))
    rows.sort(key=lambda x: (-x[1], x[0]))
    return rows[:top]


def busiest_hour(records: list[dict]) -> int:
    """请求量最大的小时。平手取小的小时号。"""
    h = by_hour(records)
    best = 0
    for k in range(24):
        if h[k] > h[best]:
            best = k
    return best


def summarize(records: list[dict]) -> dict:
    """一次给全报表字段。下游报表页、告警、日报都读这个。"""
    b = by_status_bucket(records)
    return {
        "n": len(records),
        "hours": by_hour(records),
        "status": b,
        "p95_ms": round(p95(records) * 1000, 1),
        "error_rate": error_rate(records),
        "gateway_share": gateway_share(records),
        "biz_errors": count_biz_errors(records),
        "gateway_errors": count_gateway_errors(records),
        "busiest_hour": busiest_hour(records),
        "slowest": slowest_path(records),
    }
