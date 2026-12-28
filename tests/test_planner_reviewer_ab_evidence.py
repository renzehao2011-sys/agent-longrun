"""Planner/reviewer structured-output experiment evidence."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "planner-reviewer-ab"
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


def test_planner_reviewer_ab_manifest_and_results():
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
    assert all(r.get("ok") for r in rows)
    assert all(r["calls"] == 1 for r in rows)
    reviewers = [r for r in rows if r["kind"] == "reviewer"]
    assert reviewers and all(r["verdict"] == "PROCEED" for r in reviewers)
    expanded = json.loads(
        (EVIDENCE / "result-expanded.json").read_text(encoding="utf-8"))
    assert len(expanded["rows"]) == 24
    assert all(r.get("ok") for r in expanded["rows"])
    assert all(r["calls"] == 1 for r in expanded["rows"])
