"""Integrity of the post-T31-a/b-wiring real-model smoke evidence."""
from __future__ import annotations

import hashlib
import json
import pathlib

WIRED = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t31d_wired_smoke"
)


def _evidence_files(root: pathlib.Path):
    return {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file()
        and path.name != "MANIFEST.sha256"
        and "__pycache__" not in path.parts
        and ".pytest_cache" not in path.parts
        and path.suffix != ".pyc"
    }


def test_wired_smoke_manifest_matches_files():
    lines = (WIRED / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines()
    listed = {}
    for line in lines:
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    actual = _evidence_files(WIRED)
    assert set(listed) == actual
    for rel, digest in listed.items():
        assert hashlib.sha256((WIRED / rel).read_bytes()).hexdigest() == digest, rel


def test_wired_smoke_has_three_tasks_and_targeted_result():
    for kind in ("a", "b", "c"):
        root = WIRED / kind / "ws"
        assert (WIRED / kind / "cli.log").is_file()
        assert (root / "plan.md").is_file()
        assert (root / "cost.jsonl").is_file()
        assert list((root / "reviews").glob("*.json"))
    result = json.loads(
        (WIRED / "targeted" / "result.json").read_text(encoding="utf-8")
    )
    assert result["prepare_status"] == "ready"
    assert result["step_status"] == "ok"
    assert result["requirements_answer"]["answer"] == "2"
    assert result["historian_calls"] == 1
    assert result["archive_compartments"] == 1
