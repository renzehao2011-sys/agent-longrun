"""T24 historian threshold pilot evidence."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t24-threshold-pilot"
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


def test_t24_threshold_pilot_manifest_and_results():
    listed = {}
    for line in (EVIDENCE / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(EVIDENCE)
    for rel, digest in listed.items():
        assert hashlib.sha256((EVIDENCE / rel).read_bytes()).hexdigest() == digest
    result = json.loads((EVIDENCE / "result.json").read_text(encoding="utf-8"))
    assert len(result) == 2
    for row in result:
        assert row["run_status"] == "completed"
        assert row["done_tasks"] == 12
        assert row["tokens"]["errors"] == 0
