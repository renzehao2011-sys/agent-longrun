"""Additional long trajectories: T15-LONG-AC4 and T24-T7-LONG2."""
from __future__ import annotations

import hashlib
import json
import pathlib

ROOT = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance"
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


def _check_manifest(root: pathlib.Path) -> None:
    listed = {}
    for line in (root / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(root)
    for rel, digest in listed.items():
        assert hashlib.sha256((root / rel).read_bytes()).hexdigest() == digest


def test_ac4_and_t24_long2_evidence():
    ac4 = ROOT / "t15-long-ac4"
    _check_manifest(ac4)
    result = json.loads((ac4 / "result.json").read_text(encoding="utf-8"))
    assert result["prepare_status"] == "ready"
    assert result["run_status"] == "completed"
    assert len(result["final_tasks"]) == 10
    assert all(t["status"] == "done" for t in result["final_tasks"])
    assert result["reviews"][0]["verdict"] == "PROCEED"
    assert result["reviews"][0]["findings"] == 0
    assert result["tokens"]["calls"] == 14
    assert result["tokens"]["errors"] == 0

    long2 = ROOT / "t24-t7-long2"
    _check_manifest(long2)
    result = json.loads((long2 / "result.json").read_text(encoding="utf-8"))
    assert result["prepare_status"] == "ready"
    assert result["run_status"] == "completed"
    assert len(result["steps"]) == 13
    assert result["archive_entry_count"] == 23
    assert result["compacted_entries"] == 18
    assert result["live_entries"] == 5
    assert result["archive_compartments"] == 3
    assert result["cost_components"]["historian"]["calls"] == 3
    assert result["tokens"]["calls"] == 46
    assert result["tokens"]["errors"] == 0
