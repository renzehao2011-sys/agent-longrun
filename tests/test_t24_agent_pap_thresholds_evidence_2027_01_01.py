"""T24 agent-pap new threshold evidence (8/4, 16/4, 32/4; 2027-01-01)."""
from __future__ import annotations

import hashlib
import json
import pathlib

PACKET = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t24-agent-pap-thresholds-2027-01-01"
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


def test_t24_agent_pap_new_threshold_results():
    listed = {}
    for line in (PACKET / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(PACKET)
    for rel, digest in listed.items():
        assert hashlib.sha256((PACKET / rel).read_bytes()).hexdigest() == digest
    expected = {
        "8-4": {
            "calls": 23, "tokens_in": 271805, "tokens_out": 68364,
            "weighted": 3690005, "compartments": 2, "historian": 2,
        },
        "16-4": {
            "calls": 15, "tokens_in": 196999, "tokens_out": 50247,
            "weighted": 2709349, "compartments": 0, "historian": 0,
        },
        "32-4": {
            "calls": 22, "tokens_in": 306403, "tokens_out": 79049,
            "weighted": 4258853, "compartments": 0, "historian": 0,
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
        assert data["archive_entry_count"] == 12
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
