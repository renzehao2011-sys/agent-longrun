"""Integrity of archived T31-d multi-round real-model validation evidence."""
from __future__ import annotations

import hashlib
import json
import pathlib

VALIDATION = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t31d_validation"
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


def test_validation_evidence_manifest_matches_files():
    lines = (VALIDATION / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines()
    listed = {}
    for line in lines:
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    actual = _evidence_files(VALIDATION)
    assert set(listed) == actual
    for rel, digest in listed.items():
        assert hashlib.sha256((VALIDATION / rel).read_bytes()).hexdigest() == digest, rel


def test_validation_evidence_has_two_repeats_and_golden_result():
    for repeat in ("repeat-2", "repeat-3"):
        for kind in ("a", "b", "c"):
            ws = VALIDATION / repeat / kind / "ws"
            assert (ws / "plan.md").is_file()
            assert (ws / "cost.jsonl").is_file()
            assert list((ws / "reviews").glob("*.json"))
        assert (VALIDATION / repeat / "summary.json").is_file()
    golden = json.loads(
        (VALIDATION / "golden-g01" / "results.json").read_text(encoding="utf-8")
    )
    assert golden["case"] == "g01_threshold"
    assert len(golden["records"]) == 3
    assert golden["p1"] == 1.0 and golden["p3"] == 1.0
