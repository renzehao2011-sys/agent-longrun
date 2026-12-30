"""T20 QFP auto/model recheck evidence (2026-12-30)."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t20-qfp-recheck-2026-12-30"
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


def test_t20_qfp_recheck_manifest_and_results():
    listed = {}
    for line in (EVIDENCE / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(EVIDENCE)
    for rel, digest in listed.items():
        assert hashlib.sha256((EVIDENCE / rel).read_bytes()).hexdigest() == digest
    for name, reviewer, trials, exact in (
        ("result-main-auto-3x.json", "auto", 54, 53),
        ("result-main-model-3x.json", "model", 54, 53),
        ("result-tool-auto-3x.json", "auto", 6, 5),
        ("result-tool-model-3x.json", "model", 6, 2),
    ):
        result = json.loads((EVIDENCE / name).read_text(encoding="utf-8"))
        assert result["reviewer"] == reviewer
        assert result["trials"] == trials
        assert result["metrics"]["完整匹配"] == [exact, trials]
