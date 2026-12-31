"""T24 repeated threshold sampling (2026-12-31)."""
from __future__ import annotations

import hashlib
import json
import pathlib

PACKET = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t24-real-repeats-2026-12-31"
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


def test_t24_real_repeat_results():
    listed = {}
    for line in (PACKET / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(PACKET)
    for rel, digest in listed.items():
        assert hashlib.sha256((PACKET / rel).read_bytes()).hexdigest() == digest
    expected = {
        "8-2-r2": "completed", "8-2-r3": "completed",
        "4-2-r2": "completed", "4-2-r3": "completed",
        "16-4-r2": "failed", "16-4-r3": "completed",
        "2-1-r2": "completed", "2-1-r3": "completed",
    }
    for name, status in expected.items():
        data = json.loads(
            (PACKET / "results" / f"result-{name}.json").read_text(
                encoding="utf-8"))
        assert data["run_status"] == status, name
        if status == "completed":
            assert [t["status"] for t in data["final_tasks"]] == ["done"] * 4
            assert data["final_pytest_exit"] == 0
            assert " passed in " in data["final_pytest_tail"]
