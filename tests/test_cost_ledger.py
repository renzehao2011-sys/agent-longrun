"""Append-only cost ledger for all T15 model-call components."""
from __future__ import annotations

from cost_ledger import CostLedger, tracked_call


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
    assert second.summary("run-a")["total"]["tokens_out"] == 5
    assert first.total_tokens_out("run-b") == 0
