"""Real-project T15 R2 baseline on agent-pap pre-R2 snapshot."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t15-r2-agent-pap"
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


def test_t15_r2_agent_pap_manifest_and_results():
    listed = {}
    for line in (EVIDENCE / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(EVIDENCE)
    for rel, digest in listed.items():
        assert hashlib.sha256((EVIDENCE / rel).read_bytes()).hexdigest() == digest
    result = json.loads((EVIDENCE / "result.json").read_text(encoding="utf-8"))
    assert result["snapshot_commit"] == "eb61947e9e5f8f43e463c2df494f91ddb077eac0"
    assert result["run_status"] == "completed"
    assert result["final_pytest_exit"] == 0
    assert [t["status"] for t in result["final_tasks"]] == ["done", "done"]
    assert all(r["verdict"] == "PROCEED" for r in result["reviews"])
    attempt = json.loads(
        (EVIDENCE / "attempts" / "attempt1-combined-gate" /
         "result.json").read_text(encoding="utf-8"))
    assert attempt["run_status"] == "gate_failed"
