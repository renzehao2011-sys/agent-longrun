"""T19 goal-drift WARN/REVISE/HUMAN acceptance evidence (2026-12-31)."""
from __future__ import annotations

import hashlib
import json
import pathlib

PACKET = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t19-goal-drift-2026-12-31"
)


def _files(root: pathlib.Path) -> set[str]:
    return {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file()
        and path.name != "MANIFEST.sha256"
        and "__pycache__" not in path.parts
        and ".pytest_cache" not in path.parts
        and path.suffix != ".pyc"
    }


def test_t19_goal_drift_three_levels():
    listed = {}
    for line in (PACKET / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(PACKET)
    for rel, digest in listed.items():
        assert hashlib.sha256((PACKET / rel).read_bytes()).hexdigest() == digest
    data = json.loads((PACKET / "result.json").read_text(encoding="utf-8"))
    warn = data["warn_then_continue"]
    assert warn["steps"] == ["ok", "ok"]
    assert warn["executor_calls"] == ["T1", "T2"]
    assert any(e["kind"] == "drift.warn" for e in warn["drift_events"])
    revise = data["revise_then_recover"]
    assert revise["before_recovery"]["steps"] == [
        "failed", "failed", "revise_required"]
    assert revise["before_recovery"]["executor_calls"] == ["T1", "T1"]
    assert revise["before_recovery"]["drift_state"]["status"] == "revise_required"
    assert revise["recovery_steps"] == ["ok", "ok"]
    assert revise["drift_state_after_recovery"]["status"] == "active"
    assert any(e["kind"] == "drift.revise"
               for e in revise["drift_events_after_recovery"])
    human = data["human_then_reproject"]
    assert human["human_block_step"] == "human_reproject_required"
    assert human["executor_calls_before_reproject"] == []
    assert human["submit_revise_blocked_in_human"] is True
    assert human["drift_state_before_reproject"]["status"] == "human_reproject_required"
    assert human["step_after_reproject"] == "ok"
    assert human["executor_calls_after_reproject"] == ["T1"]
    assert human["drift_state_after_reproject"]["status"] == "active"
    assert all(item["drift_events"] == 0
               for item in data["real_fullruntime_drift_baseline"])
