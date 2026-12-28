"""Tool-calling vs structured-output experiment evidence."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "tool-calling-ab"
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


def test_tool_calling_ab_manifest_and_results():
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
    assert len(rows) == 48
    for group in ("text", "json_object", "json_schema", "tool"):
        group_rows = [r for r in rows if r["group"] == group]
        assert len(group_rows) == 12
        assert all(r["pass"] for r in group_rows)
        assert all(r["aborted"] == "" for r in group_rows)
    tool_rows = [r for r in rows if r["group"] == "tool"]
    assert all(r["tool_used"] == [True] * r["calls"] for r in tool_rows)
