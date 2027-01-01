"""T24 agent-longrun new threshold evidence (8/4, 32/4; 2027-01-01)."""
from __future__ import annotations

import hashlib
import json
import pathlib

PACKET = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t24-real-thresholds-2027-01-01"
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


def test_t24_real_new_threshold_results():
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
            "calls": 12, "tokens_in": 169411, "tokens_out": 45954,
            "weighted": 2467111, "compartments": 1, "historian": 1,
        },
        "32-4": {
            "calls": 14, "tokens_in": 219698, "tokens_out": 71799,
            "weighted": 3809648, "compartments": 0, "historian": 0,
        },
    }
    for label, values in expected.items():
        data = json.loads(
            (PACKET / "results" / f"result-{label}.json").read_text(
                encoding="utf-8"))
        assert data["snapshot_commit"].startswith("d70e62a")
        assert data["run_status"] == "completed"
        assert [task["status"] for task in data["final_tasks"]] == ["done"] * 4
        assert data["final_pytest_exit"] == 0
        assert data["archive_entry_count"] == 8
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
