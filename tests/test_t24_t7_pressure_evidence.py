"""T24-T7-PRESSURE: small-window pressure, compaction and reclaim evidence."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t24-t7-pressure"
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


def test_t24_t7_pressure_manifest_and_results():
    listed = {}
    for line in (EVIDENCE / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(EVIDENCE)
    for rel, digest in listed.items():
        assert hashlib.sha256((EVIDENCE / rel).read_bytes()).hexdigest() == digest

    on = json.loads(
        (EVIDENCE / "historian-on" / "result.json").read_text(
            encoding="utf-8"))
    assert on["run_status"] == "completed"
    assert on["cost_components"]["historian"]["calls"] == 6
    assert on["archive_compartments"] == 6
    assert on["pending_reclaim"] == []
    assert any("pressure=defer/execute/force" in item["evidence"][-1]
               for item in on["executor_records"])

    off = json.loads(
        (EVIDENCE / "no-historian" / "result.json").read_text(
            encoding="utf-8"))
    assert off["run_status"] == "completed"
    assert off["archive_compartments"] == 0
    assert sum(1 for e in off["archive_entries"]
               if e["state"] == "dropped") >= 1
    assert off["pending_reclaim"]
    assert any("pressure=defer/force" in item["evidence"][-1]
               for item in off["executor_records"])
