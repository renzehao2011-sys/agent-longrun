"""Dynamic system-slot selection experiment evidence."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "dynamic-slot-ab"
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


def test_dynamic_slot_ab_manifest_and_results():
    listed = {}
    for line in (EVIDENCE / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(EVIDENCE)
    for rel, digest in listed.items():
        assert hashlib.sha256((EVIDENCE / rel).read_bytes()).hexdigest() == digest
    result = json.loads((EVIDENCE / "result.json").read_text(encoding="utf-8"))
    rows = result["rows"]
    assert len(rows) == 78
    for group, expected in (("role", 26), ("none", 26), ("dynamic", 25)):
        group_rows = [r for r in rows if r["group"] == group]
        assert len(group_rows) == 26
        assert sum(1 for r in group_rows if r["pass"]) == expected
    assert all(r["slot"] == "none" for r in rows
               if r["group"] == "dynamic" and r["level"] == "L1")
    assert all(r["slot"] == "executor_role" for r in rows
               if r["group"] == "dynamic" and r["level"] in ("L2", "L3"))
