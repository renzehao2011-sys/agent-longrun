"""Executor role system vs legacy v_lean A/B evidence."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "executor-system-ab"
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


def test_executor_system_ab_manifest_and_results():
    listed = {}
    for line in (EVIDENCE / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(EVIDENCE)
    for rel, digest in listed.items():
        assert hashlib.sha256((EVIDENCE / rel).read_bytes()).hexdigest() == digest
    result = json.loads((EVIDENCE / "result.json").read_text(encoding="utf-8"))
    for name, lengths in (
        ("executor_role", [112]),
        ("v_lean", [290]),
    ):
        item = result[name]
        assert item["run_status"] == "completed"
        assert [t["status"] for t in item["final_tasks"]] == ["done"] * 4
        assert set(item["system_lengths"]) == set(lengths)
        assert item["tokens"]["errors"] == 0
    assert result["executor_role"]["system_lengths"][0] < (
        result["v_lean"]["system_lengths"][0])
