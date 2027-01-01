"""V11-OBS-1 offline tests for the one-page run summary."""
from __future__ import annotations

import importlib.util
import json
import pathlib

from cost_ledger import weighted_tokens
from plan_state import Plan, Task, render_plan

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _module():
    path = ROOT / "tools" / "run_summary.py"
    spec = importlib.util.spec_from_file_location("run_summary", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_summary_reads_plan_cost_review_and_unknowns(tmp_path, capsys):
    module = _module()
    plan = Plan(
        plan_id="P1", goal="g", done_when=("D1", "D2"), revision=2, now="T2",
        budget={"rounds": 4},
        tasks=(
            Task("T1", status="done", verify="pytest tests/test_a.py",
                 evidence=("verify:PASS(1.000)",), done_when="D1"),
            Task("T2", status="pending", verify="pytest tests/test_b.py",
                 done_when="D2"),
        ),
    )
    (tmp_path / "plan.md").write_text(render_plan(plan), encoding="utf-8")
    (tmp_path / "plan.events.jsonl").write_text(
        json.dumps({"kind": "plan.updated", "revision": 2,
                    "data": {"note": "events=5 [observe,verify]"}}) + "\n"
        + json.dumps({"kind": "plan.updated", "revision": 3,
                      "data": {"note": "events=2 [mutate,verify]"}}) + "\n",
        encoding="utf-8",
    )
    (tmp_path / "cost.run").write_text("run-x\n", encoding="utf-8")
    (tmp_path / "cost.jsonl").write_text(
        json.dumps({"run_id": "run-x", "component": "executor",
                    "tokens_in": 10, "tokens_out": 2, "ok": True,
                    "elapsed_ms": 1.0}) + "\n"
        + json.dumps({"run_id": "run-x", "component": "historian",
                      "tokens_in": 20, "tokens_out": 3, "ok": False,
                      "elapsed_ms": 2.0}) + "\n",
        encoding="utf-8",
    )
    (tmp_path / "context.archive.json").write_text(json.dumps({
        "entries": [{"id": 1, "state": "live"},
                    {"id": 2, "state": "live"},
                    {"id": 3, "state": "compacted"}],
        "compartments": [{"id": 1}, {"id": 2}],
    }), encoding="utf-8")
    (tmp_path / "reviews").mkdir()
    (tmp_path / "reviews" / "R1.json").write_text(json.dumps({
        "report": {
            "review_id": "R1", "verdict": "ASK_ME",
            "findings": [{"id": "F1", "category": "correctness",
                          "severity": "major", "location": "src/a.py"}],
        },
    }), encoding="utf-8")
    (tmp_path / "review.queue.json").write_text(json.dumps({"items": [
        {"id": "HR-1", "task_id": "T1", "kind": "review_blocked",
         "status": "open", "reason": "need human"},
        {"id": "HR-2", "task_id": "T1", "kind": "review_failed",
         "status": "resolved", "reason": "retried"},
    ]}), encoding="utf-8")

    summary = module.summarize(tmp_path)
    assert summary["plan"]["tasks_done"] == 1
    assert summary["plan"]["tasks_total"] == 2
    assert summary["steps"] == {
        "status": "known", "count": 2, "source": "plan.events.jsonl",
    }
    assert summary["cost"]["calls"] == 2
    assert summary["cost"]["tokens_in"] == 30
    assert summary["cost"]["tokens_out"] == 5
    assert summary["cost"]["weighted_tokens"] == weighted_tokens(30, 5)
    assert summary["cost"]["errors"] == 1
    assert summary["context"]["entries"] == 3
    assert summary["context"]["live_entries"] == 2
    assert summary["context"]["compartments"] == 2
    assert summary["context"]["context_budget_ratio"] == "unknown"
    assert summary["review"]["latest_verdict"] == "ASK_ME"
    assert summary["review"]["queue_open"] == 1
    assert summary["review"]["queue_resolved"] == 1
    assert summary["review"]["latest_findings"][0]["category"] == "correctness"
    assert summary["tests"]["tasks_with_verify_pass"] == 1
    assert summary["failure_count"] == 2
    assert "context.budget_ratio" in summary["unknowns"]
    assert "context.occupancy_tokens" in summary["unknowns"]

    code = module.main([str(tmp_path), "--json"])
    assert code == 0
    parsed = json.loads(capsys.readouterr().out)
    assert parsed["cost"]["calls"] == 2


def test_summary_missing_usage_is_unknown_not_zero(tmp_path, capsys):
    module = _module()
    summary = module.summarize(tmp_path)
    assert summary["plan"]["status"] == "unknown"
    assert summary["steps"]["status"] == "unknown"
    assert summary["cost"]["status"] == "unknown"
    assert summary["cost"]["calls"] is None
    assert summary["cost"]["weighted_tokens"] is None
    assert summary["context"]["entries"] is None
    assert summary["review"]["latest_verdict"] == "unknown"
    text = module.render_text(summary)
    assert "calls=unknown" in text
    assert "entries=unknown" in text
    assert "failures: 0" in text
