"""O3: manifest gates, layered selection, isolated execution and records."""
from __future__ import annotations

import pathlib
import sys

import pytest

from gate_adapter import (
    Gate,
    GateManifest,
    GateManifestError,
    load_manifest,
    run_gate,
    run_layer,
    select_gates,
)


def _manifest(*gates: Gate) -> GateManifest:
    return GateManifest(gates=tuple(gates))


def test_load_manifest_and_layered_selection(tmp_path):
    path = tmp_path / "gates.yaml"
    path.write_text("""
gates:
  - name: unit
    command: ["python3", "-c", "print(1)"]
    scope: ["src/**"]
    cost: low
    side_effect: false
    criteria: "exit 0"
    pass_exit_codes: [0]
    timeout_s: 30
  - name: docs
    command: ["python3", "-c", "print(2)"]
    scope: ["docs/**"]
    cost: low
    side_effect: false
    criteria: "exit 0"
    timeout_s: 30
""", encoding="utf-8")
    manifest = load_manifest(path)
    assert [gate.name for gate in manifest.gates] == ["unit", "docs"]
    assert [gate.name for gate in select_gates(
        manifest, "step", changed_paths=["src/a.py"])] == ["unit"]
    assert [gate.name for gate in select_gates(
        manifest, "milestone")] == ["unit", "docs"]
    assert len(select_gates(manifest, "irreversible")) == 2

    layer = run_layer(manifest, "irreversible", tmp_path)
    assert layer.requires_review is True and layer.passed
    assert len(layer.results) == 2
    milestone = run_layer(manifest, "milestone", tmp_path)
    assert milestone.requires_review is False


def test_run_gate_isolates_side_effects_and_records(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    (root / "a.txt").write_text("original", encoding="utf-8")
    gate = Gate(
        name="mutate",
        command=(sys.executable, "-c",
                 "from pathlib import Path; Path('MUTATED').write_text('x')"),
    )
    result = run_gate(gate, root)
    assert result.passed and result.status == "pass"
    assert not (root / "MUTATED").exists()
    assert isinstance(result.exit_code, int)
    assert result.elapsed_ms >= 0
    assert result.env["python"]
    assert result.commit == ""
    assert result.side_effect is False


def test_missing_command_is_failure(tmp_path):
    gate = Gate("missing", ("definitely-no-such-command-xyz",))
    result = run_gate(gate, tmp_path)
    assert not result.passed and result.status == "missing"
    assert result.exit_code is None


def test_nonzero_exit_and_timeout_are_failures(tmp_path):
    failed = run_gate(
        Gate("exit", (sys.executable, "-c", "import sys; sys.exit(3)")),
        tmp_path,
    )
    assert not failed.passed and failed.status == "fail"
    assert failed.exit_code == 3

    timed_out = run_gate(
        Gate("slow", (sys.executable, "-c", "import time; time.sleep(5)"),
             timeout_s=0.05),
        tmp_path,
    )
    assert not timed_out.passed and timed_out.status == "timeout"
    assert "timeout" in timed_out.error


def test_criteria_pass_codes_and_validation(tmp_path):
    manifest = _manifest(Gate(
        "custom", (sys.executable, "-c", "import sys; sys.exit(7)"),
        pass_exit_codes=(7,), criteria="exit 7"))
    result = run_layer(manifest, "milestone", tmp_path)
    assert result.passed and result.results[0].exit_code == 7

    bad = tmp_path / "bad-gates.yaml"
    bad.write_text("gates: []\n", encoding="utf-8")
    assert load_manifest(bad).gates == ()
    bad.write_text("gates: [{name: x}]\n", encoding="utf-8")
    with pytest.raises(GateManifestError):
        load_manifest(bad)


def test_sample_manifest_has_no_fixed_count_assumption():
    sample = pathlib.Path(__file__).resolve().parents[1] / "gates.example.yaml"
    manifest = load_manifest(sample)
    assert len(manifest.gates) == 2
    assert {gate.name for gate in manifest.gates} == {"pytest", "lint"}


def test_step_flag_and_required_step_gate(tmp_path):
    manifest = GateManifest(gates=(
        Gate("light", (sys.executable, "-c", "print('ok')"),
             scope=("src/**",), step=True),
        Gate("full", (sys.executable, "-c", "print('ok')"),
             scope=("**",), step=False),
    ))
    assert [gate.name for gate in select_gates(
        manifest, "step", changed_paths=["src/a.py"])] == ["light"]
    assert [gate.name for gate in select_gates(
        manifest, "milestone")] == ["light", "full"]
    step = run_layer(manifest, "step", tmp_path,
                     changed_paths=["src/a.py"])
    assert step.passed and len(step.results) == 1
    milestone = run_layer(manifest, "milestone", tmp_path)
    assert milestone.passed and len(milestone.results) == 2

    strict = GateManifest(
        gates=(Gate("full", (sys.executable, "-c", "print('ok')"),
                    step=False),),
        step_requires_gate=True,
    )
    missing = run_layer(strict, "step", tmp_path,
                        changed_paths=["src/a.py"])
    assert missing.empty and missing.required_missing
    assert missing.passed is False
    relaxed = run_layer(
        GateManifest(gates=strict.gates), "step", tmp_path,
        changed_paths=["src/a.py"])
    assert relaxed.empty and not relaxed.required_missing
    assert relaxed.passed is True


def test_manifest_loads_step_flag_and_required_policy(tmp_path):
    path = tmp_path / "gates.yaml"
    path.write_text("""
step_requires_gate: true
gates:
  - name: full
    command: ["python3", "-c", "print(1)"]
    scope: ["**"]
    step: false
""", encoding="utf-8")
    manifest = load_manifest(path)
    assert manifest.step_requires_gate is True
    assert manifest.gates[0].step is False
