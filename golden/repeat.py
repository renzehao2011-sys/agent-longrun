"""Golden repeat measurement over the own core (T31-d rewrite).

Preserves the two user-visible measurements: p1 (single-attempt pass rate) and
P3 (at least one pass in a group of 3, measured, never converted from p1), with
a time window and resumable partial output.  Execution is delegated to the own
core golden runner; no vendor imports remain.
"""
from __future__ import annotations

import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
PROJ = ROOT.parent
if str(PROJ) not in sys.path:
    sys.path.insert(0, str(PROJ))

from golden.run import CASES, once

RUNS = int(os.environ.get("REPEAT_RUNS", "21"))
GROUP = 3


def dual_metrics(runs, group: int = GROUP) -> tuple[float, float, int]:
    """Return measured (p1, P3, completed_groups) for one case's runs."""
    passes = [
        bool(run.get("pass")) if isinstance(run, dict) else bool(run)
        for run in runs
    ]
    if not passes:
        return 0.0, 0.0, 0
    p1 = sum(passes) / len(passes)
    groups = [
        passes[i:i + group] for i in range(0, len(passes), group)
        if len(passes[i:i + group]) == group
    ]
    p3 = (
        sum(1 for items in groups if any(items)) / len(groups)
        if groups else 0.0
    )
    return p1, p3, len(groups)


def main() -> int:
    files = sorted(CASES.glob("*.json"))
    limit = int(os.environ.get("REPEAT_LIMIT", "0"))
    if limit:
        files = files[:limit]
        print(f"REPEAT_LIMIT={limit}：只跑前 {len(files)} 条", flush=True)
    total = len(files) * RUNS
    done = 0
    rows = []

    partial = ROOT / "repeat_partial.json"
    finished: dict[str, dict] = {}
    if partial.exists():
        try:
            finished = {
                row["id"]: row
                for row in json.loads(partial.read_text(encoding="utf-8"))
            }
        except Exception:  # noqa: BLE001 — a broken partial file is ignored
            finished = {}
    if finished:
        print(f"检测到已完成 {len(finished)} 条，跳过它们", flush=True)

    for path in files:
        case = json.loads(path.read_text(encoding="utf-8"))
        if case["id"] in finished:
            rows.append(finished[case["id"]])
            done += RUNS
            continue
        runs = []
        for index in range(RUNS):
            try:
                result = once(case)
            except Exception as exc:  # noqa: BLE001 — one failure must not stop batch
                result = {
                    "pass": False, "verify": f"ERROR({type(exc).__name__})",
                    "turns": [], "aborted": "",
                }
            runs.append(result)
            done += 1
            print(
                f"[{done}/{total}] {case['id']:20s} "
                f"{str(result.get('verify', ''))[:20]:20s} "
                f"p1={sum(bool(x.get('pass')) for x in runs)}/{index + 1}",
                flush=True,
            )
        p1, p3, group_count = dual_metrics(runs)
        row = {
            "id": case["id"], "level": case["level"],
            "source": case["source"], "n": len(runs),
            "groups": group_count, "p1": round(p1, 2), "p3": round(p3, 2),
            "window": f"{runs[0].get('ts', '?')}–{runs[-1].get('ts', '?')}",
            "runs": runs,
        }
        rows.append(row)
        finished[case["id"]] = row
        partial.write_text(
            json.dumps(list(finished.values()), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    print("\n── 双指标 ──")
    print(f"{'级别':6s} {'条数':>4} {'平均 p1':>8} {'平均 P3':>8}")
    for level in ("L1", "L2", "L3", None):
        selected = [
            row for row in rows
            if (row["level"] == level if level else True)
        ]
        if not selected:
            continue
        avg1 = sum(row["p1"] for row in selected) / len(selected)
        avg3 = sum(row["p3"] for row in selected) / len(selected)
        print(f"{level or '合计':6s} {len(selected):4d} {avg1:8.2f} {avg3:8.2f}")

    print(f"\n── 逐条（n={RUNS}，每组 {GROUP} 次）──")
    print(f"{'id':22s} {'p1':>6} {'P3':>6}  时间窗")
    for row in sorted(rows, key=lambda item: item["p1"]):
        print(
            f"{row['id']:22s} {row['p1']:6.2f} {row['p3']:6.2f}  "
            f"{row['window']}"
        )

    print("\n── 首次通过率高但重试没改善（模型偶发一次过，不稳）──")
    for row in rows:
        if row["p1"] >= 0.4 and row["p3"] < 0.6:
            print(
                f"  {row['id']:20s} p1={row['p1']:.2f} P3={row['p3']:.2f}"
            )

    (ROOT / "repeat.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    mean1 = sum(row["p1"] for row in rows) / len(rows)
    mean3 = sum(row["p3"] for row in rows) / len(rows)
    print(
        f"\n平均 p1={mean1:.2f}  P3={mean3:.2f}"
        f"（{len(rows)} 条 × {RUNS} 次 = {total} 次调用）"
    )
    print(f"时间窗：{rows[0]['window']} 起 —— 跨窗口不可比，报数必须带它")
    return 0


if __name__ == "__main__":
    sys.exit(main())
