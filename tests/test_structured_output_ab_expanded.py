"""Expanded structured-output experiments: all goldens and multi-task long."""
from __future__ import annotations

import hashlib
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent / "acceptance"


def _check_manifest(root: pathlib.Path) -> None:
    listed = {}
    for line in (root / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    files = {
        p.relative_to(root).as_posix()
        for p in root.rglob("*")
        if p.is_file() and p.name != "MANIFEST.sha256"
    }
    assert set(listed) == files
    for rel, digest in listed.items():
        assert hashlib.sha256((root / rel).read_bytes()).hexdigest() == digest


def test_expanded_structured_output_evidence():
    all_root = ROOT / "structured-output-ab-all"
    _check_manifest(all_root)
    initial = json.loads(
        (all_root / "result-initial.json").read_text(encoding="utf-8"))
    assert len(initial["rows"]) == 104
    assert sum(1 for r in initial["rows"] if not r["pass"]) == 7
    fixed = json.loads(
        (all_root / "fixed" / "result.json").read_text(encoding="utf-8"))
    assert len(fixed["rows"]) == 8
    assert all(r["pass"] for r in fixed["rows"])
    long_root = ROOT / "structured-output-ab-long"
    _check_manifest(long_root)
    long_result = json.loads(
        (long_root / "result.json").read_text(encoding="utf-8"))
    assert len(long_result["rows"]) == 4
    assert all(r["run_status"] == "completed" for r in long_result["rows"])
    assert all(
        all(t["status"] == "done" for t in r["final_tasks"])
        for r in long_result["rows"]
    )
