"""V11-O4-INDEP controlled independent reviewer evidence (2027-01-01)."""
from __future__ import annotations

import hashlib
import json
import pathlib

PACKET = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "v11-o4-indep-2027-01-01"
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


def test_v11_o4_independent_reviewer_evidence():
    listed = {}
    for line in (PACKET / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(PACKET)
    for rel, digest in listed.items():
        assert hashlib.sha256((PACKET / rel).read_bytes()).hexdigest() == digest
    data = json.loads((PACKET / "result.json").read_text(encoding="utf-8"))

    direct = data["direct_process"]
    assert direct["verdict"] == "PROCEED"
    assert direct["reviewer"]["model"] == "stub-independent"
    assert direct["reviewer"]["session"].startswith("independent-process:")
    assert direct["reviewer"]["readonly"] is True
    assert direct["model_calls"] == 1
    assert direct["workspace_unchanged"] is True
    assert direct["reviews_archive_created_by_adapter"] is False

    tool = data["worker_tool_loop"]
    assert tool["verdict"] == "PROCEED"
    assert tool["model_calls"] == 2
    assert tool["workspace_unchanged"] is True
    assert tool["marker_in_original"] is False
    assert tool["pytest_cache_in_original"] is False
    assert tool["reviews_archive_created_by_adapter"] is False

    escape = data["path_escape"]
    assert escape["verdict"] == "PROCEED"
    assert escape["model_calls"] == 2
    assert escape["secret_in_prompts"] is False
    assert escape["path_escape_error_in_prompts"] is True

    fail = data["fail_closed"]
    assert fail["raised"] is True
    assert "readonly" in fail["error"]
    assert fail["workspace_unchanged"] is True

    runtime = data["runtime_cost"]
    assert runtime["verdict"] == "PROCEED"
    assert runtime["model_calls"] == 1
    assert runtime["reviewer_component_calls"] == 1
    assert runtime["reviewer_tokens_in"] == 40
    assert runtime["reviewer_tokens_out"] == 16
    assert runtime["reviewer_errors"] == 0
