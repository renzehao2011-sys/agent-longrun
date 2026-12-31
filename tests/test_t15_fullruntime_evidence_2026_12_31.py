"""T15 full-runtime real project evidence (2026-12-31)."""
from __future__ import annotations

import hashlib
import json
import pathlib

PACKET = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t15-fullruntime-2026-12-31"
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


def test_t15_fullruntime_evidence():
    listed = {}
    for line in (PACKET / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(PACKET)
    for rel, digest in listed.items():
        assert hashlib.sha256((PACKET / rel).read_bytes()).hexdigest() == digest

    longrun = json.loads(
        (PACKET / "agent-longrun-four" / "result.json").read_text(
            encoding="utf-8"))
    assert longrun["run_status"] == "completed"
    assert longrun["final_pytest_exit"] == 0
    assert len(longrun["steps"]) == 4
    assert all(item["status"] == "ok" for item in longrun["steps"])
    assert len(longrun["reviews"]) == 4
    assert all(item["verdict"] == "PROCEED" for item in longrun["reviews"])
    assert "41 passed" in longrun["final_pytest_tail"]

    pap = json.loads(
        (PACKET / "agent-pap-six-final" / "result.json").read_text(
            encoding="utf-8"))
    assert pap["run_status"] == "completed"
    assert all(t["status"] == "done" for t in pap["final_tasks"])
    assert {r["verdict"] for r in pap["latest_reviews"].values()} == {"PROCEED"}
    assert pap["final_pytest_exit"] == 0
    assert "54 passed" in pap["final_pytest_tail"]
    # Keep the first attempt's T4 ASK_ME evidence as the rework trail.
    first = json.loads(
        (PACKET / "agent-pap-six" / "result.json").read_text(
            encoding="utf-8"))
    assert first["run_status"] == "review_blocked"
    assert first["steps"][-1]["task_id"] == "T4"
