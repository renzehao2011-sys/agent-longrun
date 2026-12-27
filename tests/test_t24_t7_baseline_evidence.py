"""T24-T7 baseline evidence: default historian compaction in a real trajectory."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t24-t7-baseline"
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


def test_t24_t7_baseline_manifest_and_result():
    listed = {}
    for line in (EVIDENCE / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(EVIDENCE)
    for rel, digest in listed.items():
        assert hashlib.sha256((EVIDENCE / rel).read_bytes()).hexdigest() == digest
    result = json.loads((EVIDENCE / "result.json").read_text(encoding="utf-8"))
    assert result["prepare_status"] == "ready"
    assert result["run_status"] == "completed"
    assert sum(1 for step in result["steps"] if step["status"] == "ok") == 8
    assert len(result["archive_entries"]) == 16
    assert result["archive_compartments"] == 2
    assert result["cost_components"]["historian"]["calls"] == 2
    records = result["executor_records"]
    assert records and all("pressure=defer" in item["evidence"][-1]
                           for item in records)
