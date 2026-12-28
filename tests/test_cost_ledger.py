"""Append-only cost ledger for all T15 model-call components."""
from __future__ import annotations

from cost_ledger import (
    OUTPUT_TOKEN_WEIGHT, REFERENCE_OUTPUT_TOKEN_WEIGHT, CostContext,
    CostLedger, tracked_call, weighted_tokens,
)


def test_tracked_call_records_tokens_and_component_summary(tmp_path):
    ledger = CostLedger(tmp_path)
    call = tracked_call(
        lambda system, user, budget: {
            "tokens_in": 12, "tokens_out": 7,
            "hit_rate": 0.5, "cached": True,
        },
        ledger, "planner", "stub-model",
    )
    call("system", "user", 100)
    summary = ledger.summary()
    assert summary["total"]["calls"] == 1
    assert summary["total"]["tokens_out"] == 7
    assert summary["by_component"]["planner"]["tokens_in"] == 12
    assert summary["by_component"]["planner"]["tokens_out"] == 7
    assert OUTPUT_TOKEN_WEIGHT == 50
    assert REFERENCE_OUTPUT_TOKEN_WEIGHT == 4
    assert weighted_tokens(12, 7) == 12 + 50 * 7
    assert weighted_tokens(12, 7, REFERENCE_OUTPUT_TOKEN_WEIGHT) == 40
    assert summary["total"]["weighted_tokens"] == 362
    assert summary["total"]["reference_weighted_tokens"] == 40
    assert summary["by_component"]["planner"][
        "reference_weighted_tokens"] == 40
    assert summary["by_component"]["planner"]["weighted_tokens"] == 362
    assert next(iter(summary["by_stage"].values()))["weighted_tokens"] == 362
    assert (tmp_path / "cost.jsonl").is_file()


def test_tracked_call_records_failure(tmp_path):
    ledger = CostLedger(tmp_path)

    def fail(*args):
        raise RuntimeError("boom")

    call = tracked_call(fail, ledger, "reviewer", "stub-model")
    try:
        call("system", "user", 100)
    except RuntimeError:
        pass
    summary = ledger.summary()
    assert summary["total"]["errors"] == 1
    assert summary["by_component"]["reviewer"]["errors"] == 1


def test_run_id_separates_cost_entries(tmp_path):
    first = CostLedger(tmp_path, run_id="run-a")
    tracked_call(
        lambda system, user, budget: {"tokens_out": 5},
        first, "planner", "stub-model",
    )("system", "user", 100)
    second = CostLedger(tmp_path, run_id="run-b")
    assert second.total_tokens_out() == 0
    assert second.summary()["total"]["calls"] == 0
    assert first.summary()["total"]["calls"] == 1
    assert second.summary("run-a")["total"]["tokens_out"] == 5
    assert first.total_tokens_out("run-b") == 0


def test_default_run_id_is_persistent_per_root(tmp_path):
    first = CostLedger(tmp_path)
    second = CostLedger(tmp_path)
    assert first.run_id == second.run_id
    assert (tmp_path / "cost.run").read_text(
        encoding="utf-8").strip() == first.run_id


def test_tracked_call_records_stage_context(tmp_path):
    ledger = CostLedger(tmp_path)
    context = CostContext(phase="step", task_id="T1", plan_revision=2)
    tracked_call(
        lambda system, user, budget: {"tokens_out": 3},
        ledger, "executor", "stub-model", context,
    )("system", "user", 100)
    stages = list(ledger.summary()["by_stage"].values())
    assert stages[0]["phase"] == "step"
    assert stages[0]["task_id"] == "T1"
    assert stages[0]["plan_revision"] == 2
    assert stages[0]["tokens_out"] == 3
