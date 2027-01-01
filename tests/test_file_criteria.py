"""V11-ACCEPT-FILE-CRITERIA: deterministic file criteria and gate wiring."""
from __future__ import annotations

import importlib.util
import json
import pathlib

from file_criteria import (
    DOES_NOT_HOLD,
    HOLDS,
    UNVERIFIED,
    combine_verdicts,
    evaluate_all,
    evaluate_criterion,
)
from gate_adapter import Gate, GateManifest, load_manifest, run_gate

ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_json_and_markdown_verdicts(tmp_path):
    (tmp_path / "ok.json").write_text(
        json.dumps({"name": "demo", "version": 1}), encoding="utf-8")
    (tmp_path / "bad.json").write_text("{", encoding="utf-8")
    (tmp_path / "array.json").write_text("[]", encoding="utf-8")
    (tmp_path / "README.md").write_text(
        "# Install\n\n## Usage\n", encoding="utf-8")
    assert evaluate_criterion(
        tmp_path, "file:ok.json json-valid")["verdict"] == HOLDS
    assert evaluate_criterion(
        tmp_path, "file:bad.json json-valid")["verdict"] == DOES_NOT_HOLD
    assert evaluate_criterion(
        tmp_path, 'file:ok.json json-keys:["name","version"]')["verdict"] == HOLDS
    assert evaluate_criterion(
        tmp_path, 'file:ok.json json-keys:["missing"]')["verdict"] == DOES_NOT_HOLD
    assert evaluate_criterion(
        tmp_path, 'file:array.json json-keys:["name"]')["verdict"] == DOES_NOT_HOLD
    assert evaluate_criterion(
        tmp_path, 'file:README.md markdown-headings:["Install","# Usage"]'
    )["verdict"] == HOLDS
    assert evaluate_criterion(
        tmp_path, 'file:README.md markdown-headings:["Missing"]'
    )["verdict"] == DOES_NOT_HOLD


def test_insufficient_evidence_is_unverified(tmp_path):
    (tmp_path / "utf8.bin").write_bytes(b"\xff\xfe")
    (tmp_path / "big.json").write_bytes(b"x" * 1_000_001)
    outside = tmp_path.parent / "outside-for-file-criteria.json"
    outside.write_text("{}", encoding="utf-8")
    link = tmp_path / "link.json"
    try:
        link.symlink_to(outside)
    except OSError:
        link = None
    assert evaluate_criterion(
        tmp_path, "file:missing.json json-valid")["verdict"] == UNVERIFIED
    assert evaluate_criterion(
        tmp_path, "file:utf8.bin json-valid")["verdict"] == UNVERIFIED
    assert evaluate_criterion(
        tmp_path, "file:big.json json-valid")["verdict"] == UNVERIFIED
    assert evaluate_criterion(
        tmp_path, "file:../outside-for-file-criteria.json json-valid"
    )["verdict"] == UNVERIFIED
    if link is not None:
        assert evaluate_criterion(
            tmp_path, "file:link.json json-valid")["verdict"] == UNVERIFIED
    assert evaluate_criterion(
        tmp_path, "file:ok.json nope")["verdict"] == UNVERIFIED


def test_combine_precedence_and_cli(tmp_path, capsys):
    assert combine_verdicts([]) == UNVERIFIED
    assert combine_verdicts([
        {"verdict": HOLDS}, {"verdict": UNVERIFIED}]) == UNVERIFIED
    assert combine_verdicts([
        {"verdict": UNVERIFIED}, {"verdict": DOES_NOT_HOLD}]) == DOES_NOT_HOLD
    (tmp_path / "ok.json").write_text("{}", encoding="utf-8")
    (tmp_path / "criteria.yaml").write_text(
        "file_criteria:\n  - 'file:ok.json json-valid'\n", encoding="utf-8")
    spec = importlib.util.spec_from_file_location(
        "check_file_criteria", ROOT / "tools" / "check_file_criteria.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    assert module.main([
        "--root", str(tmp_path), "--criteria-file",
        str(tmp_path / "criteria.yaml"),
    ]) == 0
    assert "verdict: holds" in capsys.readouterr().out
    assert module.main([
        "--root", str(tmp_path), "--criteria", "file:missing.json json-valid",
    ]) == 2


def test_gate_file_criteria_pass_fail_and_unverified(tmp_path):
    (tmp_path / "config.json").write_text(
        json.dumps({"name": "demo"}), encoding="utf-8")
    command = ("python3", "-c", "print('ok')")
    pass_gate = Gate(
        "config-ok", command,
        file_criteria=(
            "file:config.json json-valid",
            'file:config.json json-keys:["name"]',
        ),
    )
    result = run_gate(pass_gate, tmp_path)
    assert result.passed and result.status == "pass"
    assert [item["verdict"] for item in result.file_criteria] == [HOLDS, HOLDS]
    (tmp_path / "config.json").write_text("{}", encoding="utf-8")
    fail_gate = Gate(
        "config-fail", command,
        file_criteria=("file:config.json json-keys:[\"name\"]",))
    failed = run_gate(fail_gate, tmp_path)
    assert not failed.passed and failed.status == "fail"
    assert failed.file_criteria[0]["verdict"] == DOES_NOT_HOLD
    missing_gate = Gate(
        "config-missing", command,
        file_criteria=("file:missing.json json-valid",))
    unverified = run_gate(missing_gate, tmp_path)
    assert not unverified.passed and unverified.status == "unverified"
    assert unverified.file_criteria[0]["verdict"] == UNVERIFIED


def test_manifest_parses_file_criteria(tmp_path):
    manifest_path = tmp_path / "gates.yaml"
    manifest_path.write_text(
        "gates:\n"
        "  - name: config\n"
        "    command: [\"python3\", \"-c\", \"print('ok')\"]\n"
        "    file_criteria:\n"
        "      - 'file:config.json json-valid'\n",
        encoding="utf-8")
    manifest = load_manifest(manifest_path)
    assert manifest.gates[0].file_criteria == (
        "file:config.json json-valid",)
