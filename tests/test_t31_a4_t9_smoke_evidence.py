"""T31-a4 real T9 questioner -> clarify -> planner smoke evidence."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t31-a4-t9-smoke"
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


def test_t31_a4_manifest_and_real_t9_prepare():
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
    assert result["rounds"][0]["questions"] == 1
    assert result["rounds"][0]["assumed"] == ["A1"]
    assert result["requirements_present"] is True
    assert result["ask_queue_present"] is True
    assert result["plan_id"] == "P1"
    assert result["cost_components"]["questioner"]["calls"] == 1
    assert result["cost_components"]["planner"]["calls"] == 1
