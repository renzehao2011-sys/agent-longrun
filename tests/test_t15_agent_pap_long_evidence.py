"""Extended real-project agent-pap trajectory attempts (all failed)."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t15-agent-pap-long"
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


def test_t15_agent_pap_long_manifest_and_results():
    listed = {}
    for line in (EVIDENCE / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(EVIDENCE)
    for rel, digest in listed.items():
        assert hashlib.sha256((EVIDENCE / rel).read_bytes()).hexdigest() == digest
    for attempt, status in (
        ("attempt1-4task-max-turns", "failed"),
        ("attempt2-observe-loop-t3", "failed"),
        ("attempt3-observe-loop-t2", "failed"),
    ):
        result = json.loads(
            (EVIDENCE / "attempts" / attempt / "result.json").read_text(
                encoding="utf-8"))
        assert result["run_status"] == status
        assert result["final_pytest_exit"] == 1
