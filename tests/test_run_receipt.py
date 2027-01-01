"""V11-OBS-RECEIPT offline tests."""
from __future__ import annotations

import importlib.util
import json
import pathlib

from gate_adapter import GateManifest
from plan_state import Plan, PlanStore, Task, render_plan
from t15_driver import StepOutcome, T15Driver

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _module():
    path = ROOT / "run_receipt.py"
    spec = importlib.util.spec_from_file_location("run_receipt_test", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _plan(*, done: bool = True) -> Plan:
    status = "done" if done else "pending"
    evidence = ("verify:PASS(1.000)",) if done else ()
    return Plan(
        plan_id="P1", goal="g", done_when=("D1",), revision=3, now="",
        budget={"rounds": 2},
        tasks=(Task("T1", status=status, verify="pytest tests/test_a.py",
                    evidence=evidence, done_when="D1"),),
    )


def test_receipt_contains_trace_gates_reviews_changes_and_cost(tmp_path):
    module = _module()
    (tmp_path / "plan.md").write_text(
        render_plan(_plan()), encoding="utf-8")
    (tmp_path / "plan.events.jsonl").write_text(
        json.dumps({"kind": "plan.updated", "revision": 2,
                    "data": {"note": "events=2 [mutate,verify]"}}) + "\n",
        encoding="utf-8",
    )
    (tmp_path / "cost.run").write_text("trace-abc\n", encoding="utf-8")
    (tmp_path / "cost.jsonl").write_text(
        json.dumps({"run_id": "trace-abc", "component": "executor",
                    "tokens_in": 100, "tokens_out": 10, "ok": True,
                    "elapsed_ms": 5.0}) + "\n",
        encoding="utf-8",
    )
    (tmp_path / "reviews").mkdir()
    (tmp_path / "reviews" / "R1.json").write_text(json.dumps({
        "report": {"review_id": "R1", "verdict": "PROCEED",
                   "findings": []},
    }), encoding="utf-8")
    source_dir = tmp_path / "source.history"
    source_dir.mkdir()
    (source_dir / "T1.json").write_text(json.dumps({
        "task_id": "T1",
        "pre": {"src/a.py": "YQ==", "src/unrelated.py": "eA=="},
        "post": {"src/a.py": "Yg==", "src/new.py": "eQ=="},
    }), encoding="utf-8")

    receipt = module.write_receipt(tmp_path, status="completed")
    assert receipt["receipt_version"] == "run-receipt-v1"
    assert receipt["trace_id"] == "trace-abc"
    assert receipt["status"] == "completed"
    assert [task["id"] for task in receipt["done_tasks"]] == ["T1"]
    assert receipt["reviews"]["latest_verdict"] == "PROCEED"
    assert receipt["workspace_changes"]["source"] == "source.history"
    assert receipt["workspace_changes"]["files"] == [
        "src/a.py", "src/new.py", "src/unrelated.py"]
    assert receipt["cost"]["calls"] == 1
    assert receipt["cost"]["weighted_tokens"] == 600
    assert receipt["missing_usage"] == []
    assert (tmp_path / "run.receipt.json").is_file()


def test_ensure_receipt_is_idempotent_and_backfills_unknowns(tmp_path):
    module = _module()
    first = module.ensure_receipt(tmp_path)
    content = (tmp_path / "run.receipt.json").read_text(encoding="utf-8")
    second = module.ensure_receipt(tmp_path)
    assert first == second
    assert (tmp_path / "run.receipt.json").read_text(
        encoding="utf-8") == content
    assert first["status"] == "unknown"
    assert first["trace_id"] == "unknown"
    assert first["workspace_changes"]["status"] == "unknown"
    assert first["missing_usage"] == [
        "calls", "tokens_in", "tokens_out", "weighted_tokens"]
    assert "context.budget_ratio" in first["unknowns"]


def test_driver_run_persists_receipt_before_returning(tmp_path):
    store = PlanStore(tmp_path)
    store.save(_plan(done=False), actor="seed")
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=True, evidence=("verify:PASS(1.000)",),
            changed_paths=("src/a.py",)),
    )
    result = driver.run(max_steps=1)
    assert result.status == "completed"
    data = json.loads((tmp_path / "run.receipt.json").read_text(
        encoding="utf-8"))
    assert data["status"] == "completed"
    assert data["done_tasks"][0]["id"] == "T1"
