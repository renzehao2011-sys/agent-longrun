"""T24 threshold comparison on the 6-task agent-pap snapshot."""
from __future__ import annotations

import hashlib
import json
import pathlib

PACKET = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t24-agent-pap-threshold-2026-12-31"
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


def test_t24_agent_pap_threshold_results():
    listed = {}
    for line in (PACKET / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(PACKET)
    for rel, digest in listed.items():
        assert hashlib.sha256((PACKET / rel).read_bytes()).hexdigest() == digest
    for label in ("8-2", "4-2"):
        data = json.loads(
            (PACKET / "results" / f"result-{label}.json").read_text(
                encoding="utf-8"))
        assert data["snapshot_commit"].startswith("eb61947")
        assert data["run_status"] == "completed"
        assert [t["status"] for t in data["final_tasks"]] == ["done"] * 6
        assert data["final_pytest_exit"] == 0
        assert data["tokens"]["errors"] == 0
