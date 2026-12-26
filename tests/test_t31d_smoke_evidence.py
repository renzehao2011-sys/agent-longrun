"""Integrity of the archived T31-d own-core real-model smoke evidence."""
from __future__ import annotations

import hashlib
import pathlib

SMOKE = pathlib.Path(__file__).resolve().parent.parent / "acceptance" / "t31d_smoke"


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


def test_smoke_evidence_manifest_matches_files():
    lines = (SMOKE / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines()
    listed = {}
    for line in lines:
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    actual = _evidence_files(SMOKE)
    assert set(listed) == actual
    for rel, digest in listed.items():
        assert hashlib.sha256((SMOKE / rel).read_bytes()).hexdigest() == digest, rel


def test_smoke_evidence_has_all_three_tasks():
    for kind in ("a", "b", "c"):
        ws = SMOKE / kind / "ws"
        assert (SMOKE / kind / "cli.log").is_file()
        assert (ws / "plan.md").is_file()
        assert (ws / "cost.jsonl").is_file()
        assert list((ws / "reviews").glob("*.json"))
