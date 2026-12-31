"""T20 21-case corpus after removing ambiguous R2 T2 (2026-12-31)."""
from __future__ import annotations

import hashlib
import json
import pathlib

PACKET = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t20-21case-2026-12-31"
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


def test_t20_21case_results():
    listed = {}
    for line in (PACKET / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(PACKET)
    for rel, digest in listed.items():
        assert hashlib.sha256((PACKET / rel).read_bytes()).hexdigest() == digest
    for name, exact in (("auto", 62), ("model", 61)):
        data = json.loads(
            (PACKET / f"result-21-{name}-3x.json").read_text(
                encoding="utf-8"))
        assert data["trials"] == 63
        assert data["metrics"]["完整匹配"] == [exact, 63]
        assert data["metrics"]["假阳性 (正常/假症状组被报)"] == [0, 36]
        assert data["metrics"]["action 一致"] == [63, 63]
        assert data["cost"]["total"]["errors"] == 0
