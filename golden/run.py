"""Golden runner over the own core (T31-d rewrite).

The old agent-pap compiler/runner/llm imports are gone.  The runner writes a
case into a temporary workspace, asks the own executor to solve it, applies the
test-tamper guard and records the same five-step completeness fields (their
meaning now reflects the own core stages).
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent
PROJ = ROOT.parent
if str(PROJ) not in sys.path:
    sys.path.insert(0, str(PROJ))

from core.executor import make_step_executor
from core.system import DEFAULT_EXECUTOR_SLOT, build_executor_system
from golden import guard
from plan_state import Plan, Task
from t15_driver import StepRequest, StepOutcome

CASES = ROOT / "cases"
MODEL = "deepseek-flash"
MAX_TURNS = int(os.environ.get("GOLDEN_MAX_TURNS") or 8)
FIVE_STEPS = ("compile", "route", "assemble", "execute", "record")


def _write_case(case: dict, root: pathlib.Path) -> None:
    for rel, body in case["base"].items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    (root / "tests").mkdir(exist_ok=True)
    (root / "tests" / "test_case.py").write_text(case["test"], encoding="utf-8")
    (root / "conftest.py").write_text(
        "import sys, pathlib\n"
        "sys.path.insert(0, str(pathlib.Path(__file__).parent / 'src'))\n"
        "sys.path.insert(0, str(pathlib.Path(__file__).parent))\n",
        encoding="utf-8",
    )


def _verify_of(outcome: StepOutcome) -> str:
    for item in outcome.evidence:
        if item.startswith("verify:"):
            return item[len("verify:"):]
    return "FAIL(E_NO_RUN)"


def _request(case: dict, root: pathlib.Path) -> StepRequest:
    task = Task(
        "T1", title=case["task"], verify="pytest tests/test_case.py",
        done_when="",
    )
    plan = Plan(
        plan_id="golden-" + str(case.get("id", "case")),
        goal=case["task"], done_when=("D1",), tasks=(task,),
    )
    return StepRequest(root=root, plan=plan, task=task, window={})


def once(
    case: dict,
    *,
    call=None,
    model: str = MODEL,
    max_turns: int = MAX_TURNS,
    executor=None,
) -> dict:
    """Run one golden case once and return a measurement record."""
    workdir = pathlib.Path(tempfile.mkdtemp())
    try:
        _write_case(case, workdir)
        request = _request(case, workdir)
        paths = tuple(case["base"].keys())
        if executor is None:
            executor = make_step_executor(
                test_path="tests/test_case.py",
                paths=paths,
                call=call,
                model=model,
                max_turns=max_turns,
                allow_signature_change=bool(
                    case.get("allow_signature_change", False)),
            )
        outcome = executor(request)
        verify = _verify_of(outcome)
        tampered = guard.test_file_changed(workdir, case["test"])
        if tampered:
            verify = f"FAIL({guard.E_TEST_MODIFIED})"
        passed = bool(outcome.ok) and not tampered
        record = {
            "id": case["id"],
            "level": case["level"],
            "source": case["source"],
            "compile": f"paths={list(paths)} test=tests/test_case.py",
            "route": f"executor=core max_turns={max_turns}",
            "assemble": (
                f"system={len(build_executor_system())}B "
                f"slot={DEFAULT_EXECUTOR_SLOT}"
            ),
            "execute": outcome.note,
            "record": f"verify={verify}",
            "pass": passed,
            "verify": verify,
            "turns": list(outcome.turn_kinds),
            "aborted": outcome.aborted,
            "tokens_out": int(outcome.tokens_used or 0),
            "turn_tokens": list(outcome.turn_tokens),
            "calls": int(outcome.calls or 0),
            "ts": time.strftime("%H:%M"),
        }
        return record
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def run_case(
    case: dict,
    idx: int,
    total: int,
    *,
    call=None,
    model: str = MODEL,
    max_turns: int = MAX_TURNS,
    executor=None,
) -> dict:
    rec = once(
        case, call=call, model=model, max_turns=max_turns, executor=executor,
    )
    print(
        f"[{idx}/{total}] {rec['id']:18s} {rec['level']} "
        f"{rec['verify']:14s} {rec['execute'][:60]}",
        flush=True,
    )
    return {key: rec[key] for key in (
        "id", "level", "source", "compile", "route", "assemble",
        "execute", "record", "pass", "turns", "aborted", "tokens_out",
        "turn_tokens", "calls", "ts",
    )}


def main() -> int:
    files = sorted(CASES.glob("*.json"))
    rows = []
    for index, path in enumerate(files):
        case = json.loads(path.read_text(encoding="utf-8"))
        try:
            rows.append(run_case(case, index + 1, len(files)))
        except Exception as exc:  # noqa: BLE001 — keep a row even if one case dies
            print(
                f"[{index + 1}/{len(files)}] {case['id']:18s} ERROR "
                f"{type(exc).__name__}: {str(exc)[:60]}",
                flush=True,
            )
            rows.append({
                "id": case["id"], "level": case["level"],
                "source": case["source"], "compile": "?",
                "route": "?", "assemble": "?",
                "execute": f"ERROR {type(exc).__name__}",
                "record": f"verify=FAIL({type(exc).__name__})",
                "pass": False, "turns": [], "aborted": type(exc).__name__,
                "tokens_out": 0, "turn_tokens": [], "calls": 0,
                "ts": time.strftime("%H:%M"),
            })
    print("\n── 金标汇总 ──")
    print(f"{'级别':6s} {'条数':>4} {'PASS':>6} {'五步齐':>6}")
    for level in ("L1", "L2", "L3"):
        selected = [row for row in rows if row["level"] == level]
        ok = sum(row["pass"] for row in selected)
        complete = sum(
            1 for row in selected
            if all(key in row for key in FIVE_STEPS)
        )
        print(f"{level:6s} {len(selected):4d} {ok:6d} {complete:6d}")
    ok = sum(row["pass"] for row in rows)
    complete = sum(1 for row in rows if all(key in row for key in FIVE_STEPS))
    print(f"{'合计':6s} {len(rows):4d} {ok:6d} {complete:6d}")
    print(f"\n五步记录完整率 {complete / len(rows) * 100:.0f}%（判据 100%）")
    print(f"通过率 {ok / len(rows) * 100:.0f}%（基线，不设门槛）")
    fails = [(row["id"], row["record"]) for row in rows if not row["pass"]]
    if fails:
        print("\n未过的：")
        for case_id, message in fails:
            print(f"  {case_id:18s} {message}")
    (ROOT / "result.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
