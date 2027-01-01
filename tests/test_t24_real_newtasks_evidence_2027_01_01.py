"""T24 new real task set from agent-longrun (2027-01-01)."""
from __future__ import annotations

import hashlib
import json
import pathlib

PACKET = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t24-real-newtasks-2027-01-01"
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


def test_t24_new_real_task_set_results():
    listed = {}
    for line in (PACKET / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(PACKET)
    for rel, digest in listed.items():
        assert hashlib.sha256((PACKET / rel).read_bytes()).hexdigest() == digest
    expected = {
        "8-2": {
            "run_status": "completed", "done": 6, "calls": 33,
            "tokens_in": 1113812, "tokens_out": 176534,
            "weighted": 9940512, "archive": 24, "compartments": 3,
            "historian": 3, "pytest": 0,
        },
        "8-4": {
            "run_status": "failed", "done": 4, "calls": 25,
            "tokens_in": 743281, "tokens_out": 168663,
            "weighted": 9176431, "archive": 17, "compartments": 2,
            "historian": 2, "pytest": 1, "abort": "E_EMPTY_DELTA",
        },
        "16-4": {
            "run_status": "failed", "done": 4, "calls": 24,
            "tokens_in": 805720, "tokens_out": 114501,
            "weighted": 6530770, "archive": 17, "compartments": 1,
            "historian": 1, "pytest": 1, "abort": "E_EMPTY_DELTA",
        },
        "32-4": {
            "run_status": "failed", "done": 5, "calls": 36,
            "tokens_in": 1323296, "tokens_out": 200991,
            "weighted": 11372846, "archive": 18, "compartments": 0,
            "historian": 0, "pytest": 1, "abort": "E_OBSERVE_LOOP",
        },
    }
    for label, values in expected.items():
        data = json.loads(
            (PACKET / "results" / f"result-{label}.json").read_text(
                encoding="utf-8"))
        assert data["snapshot_commit"].startswith("d70e62a")
        assert data["run_status"] == values["run_status"]
        done = sum(1 for t in data["final_tasks"] if t["status"] == "done")
        assert done == values["done"]
        assert data["final_pytest_exit"] == values["pytest"]
        assert data["archive_entry_count"] == values["archive"]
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
        if "abort" in values:
            assert values["abort"] in data["run_reason"]
        else:
            assert data["run_status"] == "completed"
        assert (PACKET / "logs" / f"exit-{label}.txt").read_text(
            encoding="utf-8").strip() == "0"
