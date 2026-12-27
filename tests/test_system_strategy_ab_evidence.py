"""System strategy experiment evidence: role / v_lean / no-system."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "system-strategy-ab"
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


def test_system_strategy_ab_manifest_and_results():
    listed = {}
    for line in (EVIDENCE / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(EVIDENCE)
    for rel, digest in listed.items():
        assert hashlib.sha256((EVIDENCE / rel).read_bytes()).hexdigest() == digest
    result = json.loads((EVIDENCE / "result.json").read_text(encoding="utf-8"))
    assert len(result["rows"]) == 48
    for group in ("role", "v_lean", "no_system_hint", "no_system_only_hint"):
        rows = [r for r in result["rows"] if r["group"] == group]
        assert len(rows) == 12
        assert all(r["pass"] for r in rows)
        assert all(r["aborted"] == "" for r in rows)
    assert all(
        r["system_lengths"] == [112] for r in result["rows"]
        if r["group"] == "role"
    )
    assert all(
        r["system_lengths"] == [290] for r in result["rows"]
        if r["group"] == "v_lean"
    )
    assert all(
        r["system_lengths"] == [0] for r in result["rows"]
        if r["group"].startswith("no_system")
    )
