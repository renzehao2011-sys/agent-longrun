"""T24 agent-pap threshold second repeat evidence (2027-01-01)."""
from __future__ import annotations

import hashlib
import json
import pathlib

PACKET = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t24-agent-pap-threshold-repeat-2027-01-01"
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


def test_t24_agent_pap_threshold_repeat_results():
    listed = {}
    for line in (PACKET / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(PACKET)
    for rel, digest in listed.items():
        assert hashlib.sha256((PACKET / rel).read_bytes()).hexdigest() == digest
    expected = {
        "8-2-repeat2": {
            "calls": 18, "tokens_in": 214596, "tokens_out": 49796,
            "weighted": 2704396, "compartments": 1, "historian": 1,
        },
        "4-2-repeat2": {
            "calls": 22, "tokens_in": 228823, "tokens_out": 60919,
            "weighted": 3274773, "compartments": 4, "historian": 4,
        },
    }
    for label, values in expected.items():
        data = json.loads(
            (PACKET / "results" / f"result-{label}.json").read_text(
                encoding="utf-8"))
        assert data["snapshot_commit"].startswith("eb61947")
        assert data["run_status"] == "completed"
        assert [task["status"] for task in data["final_tasks"]] == ["done"] * 6
        assert data["final_pytest_exit"] == 0
        assert data["archive_entry_count"] == 13
        assert data["archive_compartments"] == values["compartments"]
        assert data["tokens"]["calls"] == values["calls"]
        assert data["tokens"]["tokens_in"] == values["tokens_in"]
        assert data["tokens"]["tokens_out"] == values["tokens_out"]
        assert data["tokens"]["weighted_tokens"] == values["weighted"]
        assert data["tokens"]["errors"] == 0
        historian = [
            item for item in data["call_outcomes"]
            if item.get("component") == "historian"
        ]
        assert len(historian) == values["historian"]
        assert (PACKET / "logs" / f"exit-{label}.txt").read_text(
            encoding="utf-8").strip() == "0"
