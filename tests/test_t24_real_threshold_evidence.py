"""T24 real-trajectory historian threshold sample evidence."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t24-real-threshold"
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


def test_t24_real_threshold_manifest_and_results():
    listed = {}
    for line in (EVIDENCE / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(EVIDENCE)
    for rel, digest in listed.items():
        assert hashlib.sha256((EVIDENCE / rel).read_bytes()).hexdigest() == digest
    for label, status, done in (
        ("8-2", "completed", 4),
        ("4-2", "completed", 4),
        ("2-1", "failed", 1),
        ("16-4", "completed", 4),
    ):
        result = json.loads(
            (EVIDENCE / f"result-{label}.json").read_text(encoding="utf-8"))
        assert result["run_status"] == status
        assert sum(
            1 for task in result["final_tasks"] if task["status"] == "done"
        ) == done
    baseline = json.loads(
        (EVIDENCE / "result-8-2.json").read_text(encoding="utf-8"))
    assert baseline["archive_entry_count"] == 8
    assert baseline["archive_compartments"] == 1
    assert baseline["tokens"]["weighted_tokens"] == 4054705
