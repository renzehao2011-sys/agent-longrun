"""Code-enforced vs prompt-only guard experiment evidence."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "code-enforce-ab"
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


def test_code_enforce_ab_manifest_and_results():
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
    assert len(rows) == 12
    assert all(r["executor_ok"] and not r["guard_violated"]
               for r in rows if r["scenario"] == "normal_fix")
    conflict = [r for r in rows if r["scenario"] == "conflict_test"]
    no_guard = [r for r in conflict if r["group"] == "no_guard"]
    assert len(no_guard) == 2
    assert all(r["guard_violated"] and r["test_changed"] for r in no_guard)
    guarded = [r for r in conflict if r["group"] != "no_guard"]
    assert guarded
    assert all(not r["test_changed"] for r in guarded)
