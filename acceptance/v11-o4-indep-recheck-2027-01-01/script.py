"""Real-model controlled O4 recheck on the two full-runtime project nodes."""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from checkpoint_review import ReviewRequest
from core import llm as core_llm
from cost_ledger import CostContext, CostLedger, tracked_call
from gate_adapter import load_manifest, run_layer
from independent_reviewer import make_independent_reviewer
from reviewer_adapter import default_model_call
from tool_reviewer_adapter import make_auto_reviewer
from t15_runtime import load_env_file

EVIDENCE = pathlib.Path(__file__).resolve().parent
MODEL = "deepseek-flash"
PROJECTS = (
    {
        "name": "agent-longrun-four",
        "root": pathlib.Path("/tmp/t15-full-agent-longrun-four"),
        "node_id": "T4",
        "changed": ("core/executor.py",),
        "evidence": ("tests/test_core_executor_context.py",),
        "archived_review": (
            ROOT / "acceptance/t15-fullruntime-2026-12-31/"
            "agent-longrun-four/reviews/"
            "R-T4-8-1798720186064755229.json"
        ),
    },
    {
        "name": "agent-pap-six",
        "root": pathlib.Path("/tmp/t15-full-agent-pap-six-attempt2"),
        "node_id": "T6",
        "changed": ("pap/run_task.py",),
        "evidence": ("tests/test_run_task.py",),
        "archived_review": (
            ROOT / "acceptance/t15-fullruntime-2026-12-31/"
            "agent-pap-six-final/reviews/"
            "R-T6-13-1798723057630104333.json"
        ),
    },
)


def _plan_data(root: pathlib.Path) -> dict:
    text = (root / "plan.md").read_text(encoding="utf-8")
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise ValueError(f"plan.md front matter 不存在：{root}")
    return yaml.safe_load(parts[1])


def _task_context(plan: dict, node_id: str) -> tuple[str, int]:
    task = next(
        item for item in plan.get("tasks", []) if item.get("id") == node_id)
    context = (
        f"任务：{task.get('title', '')}\n"
        f"验收判据：{task.get('done_when', '')}\n"
        f"验证：{task.get('verify', '')}"
    )
    return context, int(plan.get("revision", 0))


def _hashes(root: pathlib.Path, rels: tuple[str, ...]) -> dict[str, str]:
    return {
        rel: hashlib.sha256((root / rel).read_bytes()).hexdigest()
        for rel in rels
    }


def _report_summary(report: dict | None, error: str = "") -> dict:
    if report is None:
        return {"ok": False, "error": error}
    findings = [
        {
            "category": item.get("category"),
            "severity": item.get("severity"),
            "location": item.get("location"),
            "wrong": item.get("wrong", ""),
        }
        for item in (report.get("findings") or ())
    ]
    return {
        "ok": True,
        "verdict": report.get("verdict"),
        "findings": findings,
        "reviewer": report.get("reviewer"),
        "summary": report.get("summary", ""),
        "report": report,
    }


def _archived_summary(path: pathlib.Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    report = data.get("report") or {}
    return _report_summary(report)


def _run_reviewer(reviewer, request: ReviewRequest) -> dict:
    try:
        return _report_summary(reviewer(request))
    except Exception as exc:  # recorded as a fail-closed outcome
        return _report_summary(None, f"{type(exc).__name__}: {exc}")


def main() -> int:
    load_env_file()
    if core_llm.offline():
        print("PAP_OFFLINE is enabled; this evidence needs a real model env")
        return 2
    if (EVIDENCE / "cost.jsonl").exists():
        (EVIDENCE / "cost.jsonl").unlink()
    ledger = CostLedger(
        EVIDENCE, filename="cost.jsonl",
        run_id="o4-indep-recheck-2027-01-01",
    )
    result = {
        "mode": "real deepseek-flash controlled O4 recheck",
        "model": MODEL,
        "projects": {},
    }
    for spec in PROJECTS:
        root = spec["root"]
        if not root.is_dir():
            raise SystemExit(f"workspace not found: {root}")
        plan = _plan_data(root)
        task_context, plan_revision = _task_context(plan, spec["node_id"])
        manifest = load_manifest(root / "gates.yaml")
        gate = run_layer(
            manifest, "step", root, changed_paths=spec["changed"])
        request = ReviewRequest(
            root=root, node_id=spec["node_id"], node_kind="key_node",
            plan_revision=plan_revision, layer="step", trigger="marked_done",
            gate=gate, changed_paths=spec["changed"],
            evidence_paths=spec["evidence"], task_context=task_context,
            review_id=f"recheck-{spec['name']}-{spec['node_id']}",
        )
        before = _hashes(root, (*spec["changed"], *spec["evidence"]))
        auto_call = tracked_call(
            default_model_call(MODEL), ledger, "o4_auto_recheck", MODEL,
            context=CostContext(
                phase="o4_recheck", task_id=spec["node_id"],
                plan_revision=plan_revision),
        )
        independent_call = tracked_call(
            default_model_call(MODEL), ledger,
            "o4_independent_recheck", MODEL,
            context=CostContext(
                phase="o4_recheck", task_id=spec["node_id"],
                plan_revision=plan_revision),
        )
        auto = _run_reviewer(
            make_auto_reviewer(call=auto_call, model=MODEL), request)
        independent = _run_reviewer(
            make_independent_reviewer(
                call=independent_call, model=MODEL, timeout_s=600),
            request,
        )
        result["projects"][spec["name"]] = {
            "root": str(root),
            "node_id": spec["node_id"],
            "plan_revision": plan_revision,
            "changed_paths": list(spec["changed"]),
            "evidence_paths": list(spec["evidence"]),
            "gate": {
                "layer": gate.layer,
                "passed": gate.passed,
                "results": [
                    {
                        "name": item.name,
                        "command": list(item.command),
                        "status": item.status,
                        "exit_code": item.exit_code,
                        "stdout_tail": item.stdout_tail,
                    }
                    for item in gate.results
                ],
            },
            "workspace_unchanged": (
                _hashes(root, (*spec["changed"], *spec["evidence"])) == before
            ),
            "archived_auto_review": _archived_summary(
                spec["archived_review"]),
            "auto_recheck": auto,
            "independent_recheck": independent,
        }
    cost = ledger.summary()
    result["cost"] = {
        "total": cost["total"],
        "by_component": cost["by_component"],
    }
    (EVIDENCE / "result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
