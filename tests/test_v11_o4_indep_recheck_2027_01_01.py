"""V11-O4-INDEP real-project O4 recheck evidence (2027-01-01)."""
from __future__ import annotations

import hashlib
import json
import pathlib

PACKET = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "v11-o4-indep-recheck-2027-01-01"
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


def test_v11_o4_independent_recheck_evidence():
    listed = {}
    for line in (PACKET / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(PACKET)
    for rel, digest in listed.items():
        assert hashlib.sha256((PACKET / rel).read_bytes()).hexdigest() == digest
    data = json.loads((PACKET / "result.json").read_text(encoding="utf-8"))
    assert data["mode"] == "real deepseek-flash controlled O4 recheck"
    assert set(data["projects"]) == {"agent-longrun-four", "agent-pap-six"}

    longrun = data["projects"]["agent-longrun-four"]
    assert longrun["node_id"] == "T4"
    assert longrun["gate"]["passed"] is True
    assert longrun["workspace_unchanged"] is True
    assert longrun["auto_recheck"]["ok"] is True
    assert longrun["auto_recheck"]["verdict"] == "PROCEED"
    assert longrun["auto_recheck"]["findings"] == []
    assert longrun["archived_auto_review"]["ok"] is True
    assert longrun["archived_auto_review"]["verdict"] == "PROCEED"
    assert [
        (item["category"], item["severity"])
        for item in longrun["archived_auto_review"]["findings"]
    ] == [("correctness", "minor")]
    assert longrun["independent_recheck"]["ok"] is True
    assert longrun["independent_recheck"]["verdict"] == "PROCEED"
    assert longrun["independent_recheck"]["findings"] == []

    pap = data["projects"]["agent-pap-six"]
    assert pap["node_id"] == "T6"
    assert pap["gate"]["passed"] is True
    assert pap["workspace_unchanged"] is True
    assert pap["auto_recheck"]["ok"] is True
    assert pap["auto_recheck"]["verdict"] == "PROCEED"
    assert pap["auto_recheck"]["findings"] == []
    assert pap["archived_auto_review"]["verdict"] == "PROCEED"
    assert pap["archived_auto_review"]["findings"] == []
    assert pap["independent_recheck"]["ok"] is True
    assert pap["independent_recheck"]["verdict"] == "PROCEED"
    assert pap["independent_recheck"]["findings"] == []

    total = data["cost"]["total"]
    assert total["calls"] == 14
    assert total["tokens_in"] == 138864
    assert total["tokens_out"] == 17971
    assert total["errors"] == 0
    by_component = data["cost"]["by_component"]
    assert by_component["o4_auto_recheck"]["calls"] == 2
    assert by_component["o4_independent_recheck"]["calls"] == 12

    attempt1 = json.loads(
        (PACKET / "attempt1-max-turns" / "result.json").read_text(
            encoding="utf-8"))
    for name in ("agent-longrun-four", "agent-pap-six"):
        assert attempt1["projects"][name]["independent_recheck"]["ok"] is False
        assert "ToolReviewerError" in attempt1["projects"][name][
            "independent_recheck"]["error"]
    assert attempt1["cost"]["total"]["tokens_in"] == 174089
    assert attempt1["cost"]["total"]["tokens_out"] == 14279
