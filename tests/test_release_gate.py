import json
import pathlib

import pytest

from release_gate import ITEM_IDS, evaluate_release_gate, main


def _manifest(status="done"):
    return {
        "version": "vX.Y",
        "items": [
            {
                "id": item_id,
                "status": status,
                "reason": f"reason for {item_id}",
                "evidence": [f"evidence:{item_id}"],
            }
            for item_id in ITEM_IDS
        ],
    }


def test_release_gate_passes_only_when_all_seven_are_done():
    result = evaluate_release_gate(_manifest())
    assert result.overall == "done"
    assert result.passed is True
    assert result.counts == {"done": 7, "not_run": 0, "blocked": 0}
    data = result.to_dict()
    assert data["protocol"] == "rel-gate-1"
    assert [item["id"] for item in data["items"]] == list(ITEM_IDS)
    assert all(item["reason"] and item["evidence"] for item in data["items"])


def test_not_run_never_counts_as_pass():
    manifest = _manifest()
    manifest["items"][2]["status"] = "not_run"
    manifest["items"][2]["reason"] = "CI 未运行，缺少 clean checkout 证据"
    manifest["items"][2]["evidence"] = []
    result = evaluate_release_gate(manifest)
    assert result.overall == "not_run"
    assert result.passed is False
    assert result.counts["not_run"] == 1


def test_blocked_dominates_not_run():
    manifest = _manifest()
    manifest["items"][1]["status"] = "blocked"
    manifest["items"][1]["reason"] = "等待用户确认发布窗口"
    manifest["items"][1]["evidence"] = []
    result = evaluate_release_gate(manifest)
    assert result.overall == "blocked"
    assert result.passed is False


def test_release_gate_requires_explicit_reason_and_done_evidence():
    manifest = _manifest()
    manifest["items"][0]["evidence"] = []
    with pytest.raises(ValueError, match="done requires"):
        evaluate_release_gate(manifest)
    manifest = _manifest()
    manifest["items"][0]["reason"] = ""
    with pytest.raises(ValueError, match="reason"):
        evaluate_release_gate(manifest)
    manifest = _manifest()
    manifest["items"].pop()
    with pytest.raises(ValueError, match="missing"):
        evaluate_release_gate(manifest)
    manifest = _manifest()
    manifest["items"][0]["status"] = "unknown"
    with pytest.raises(ValueError, match="status"):
        evaluate_release_gate(manifest)


def test_release_gate_cli_exit_codes_and_json(tmp_path, capsys):
    path = tmp_path / "release.json"
    path.write_text(json.dumps(_manifest()), encoding="utf-8")
    assert main(["--manifest", str(path)]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["passed"] is True
    manifest = _manifest()
    manifest["items"][0]["status"] = "not_run"
    manifest["items"][0]["evidence"] = []
    path.write_text(json.dumps(manifest), encoding="utf-8")
    assert main(["--manifest", str(path)]) == 1
    output = json.loads(capsys.readouterr().out)
    assert output["overall"] == "not_run"
    assert output["passed"] is False
    path.write_text("{bad", encoding="utf-8")
    assert main(["--manifest", str(path)]) == 2
    assert "error" in json.loads(capsys.readouterr().err)


def test_release_gate_template_is_explicitly_not_run():
    template_path = (
        pathlib.Path(__file__).resolve().parents[1]
        / "release_gate.template.json")
    template = json.loads(template_path.read_text(encoding="utf-8"))
    result = evaluate_release_gate(template)
    assert result.overall == "not_run"
    assert result.passed is False


def test_release_gate_workflow_checks_tag_manifest():
    path = (
        pathlib.Path(__file__).resolve().parents[1]
        / ".github" / "workflows" / "release-gate.yml")
    text = path.read_text(encoding="utf-8")
    assert "tags:" in text and '"v*"' in text
    assert "python3 release_gate.py --manifest" in text
    assert "release-gate.json" in text
