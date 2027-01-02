"""T15 CLI loop modes: step-by-step and driver.run short-replan continuation."""
from __future__ import annotations

from types import SimpleNamespace

import t15_cli


class FakeRuntime:
    def __init__(self, *, run_status="completed",
                 records=None, run_step_status="ok"):
        self.calls = []
        self.run_status = run_status
        self.records = records or (
            SimpleNamespace(task_id="T1", status="ok", reason=""),
        )
        self.run_step_status = run_step_status

    def prepare(self, task, **kwargs):
        self.calls.append(("prepare", task))
        return SimpleNamespace(
            status="ready", reason="", plan=SimpleNamespace(revision=1))

    def run(self, *, max_steps):
        self.calls.append(("run", max_steps))
        return SimpleNamespace(status=self.run_status, steps=self.records)

    def run_step(self):
        self.calls.append(("run_step",))
        return SimpleNamespace(
            task_id="T1", status=self.run_step_status, reason="")


def _run_cli(monkeypatch, tmp_path, runtime, argv):
    monkeypatch.setattr(
        t15_cli, "build_t15_runtime", lambda *args, **kwargs: runtime)
    monkeypatch.setattr(t15_cli, "load_manifest", lambda path: None)
    monkeypatch.setattr(t15_cli, "load_env_file", lambda path=None: None)
    return t15_cli.main(argv + [
        "fix task", "--root", str(tmp_path), "--manifest", "m.yaml", "--yes",
    ])


def test_cli_run_uses_driver_run_loop(monkeypatch, tmp_path):
    runtime = FakeRuntime()
    code = _run_cli(
        monkeypatch, tmp_path, runtime, ["--run", "--steps", "4"])
    assert code == 0
    assert ("run", 4) in runtime.calls
    assert not any(call[0] == "run_step" for call in runtime.calls)


def test_cli_max_steps_implies_run_loop(monkeypatch, tmp_path):
    runtime = FakeRuntime()
    code = _run_cli(
        monkeypatch, tmp_path, runtime, ["--max-steps", "3"])
    assert code == 0
    assert ("run", 3) in runtime.calls


def test_cli_run_non_completed_returns_3(monkeypatch, tmp_path):
    runtime = FakeRuntime(run_status="needs_replan")
    code = _run_cli(
        monkeypatch, tmp_path, runtime, ["--run", "--steps", "2"])
    assert code == 3
    assert ("run", 2) in runtime.calls


def test_cli_default_step_loop_keeps_run_step(monkeypatch, tmp_path):
    runtime = FakeRuntime()
    code = _run_cli(
        monkeypatch, tmp_path, runtime, ["--steps", "2"])
    assert code == 0
    assert runtime.calls.count(("run_step",)) == 2
    assert not any(call[0] == "run" for call in runtime.calls)


def test_cli_forwards_explicit_run_id(monkeypatch, tmp_path):
    runtime = FakeRuntime()
    captured = {}

    def fake_build(*args, **kwargs):
        captured.update(kwargs)
        return runtime

    monkeypatch.setattr(t15_cli, "build_t15_runtime", fake_build)
    monkeypatch.setattr(t15_cli, "load_manifest", lambda path: None)
    monkeypatch.setattr(t15_cli, "load_env_file", lambda path=None: None)
    code = t15_cli.main([
        "fix task", "--root", str(tmp_path), "--manifest", "m.yaml",
        "--yes", "--run-id", "run-custom",
    ])
    assert code == 0
    assert captured["run_id"] == "run-custom"


def test_cli_forwards_independent_reviewer(monkeypatch, tmp_path):
    runtime = FakeRuntime()
    captured = {}

    def fake_build(*args, **kwargs):
        captured.update(kwargs)
        return runtime

    monkeypatch.setattr(t15_cli, "build_t15_runtime", fake_build)
    monkeypatch.setattr(t15_cli, "load_manifest", lambda path: None)
    monkeypatch.setattr(t15_cli, "load_env_file", lambda path=None: None)
    code = t15_cli.main([
        "fix task", "--root", str(tmp_path), "--manifest", "m.yaml",
        "--yes", "--reviewer", "independent",
    ])
    assert code == 0
    assert captured["reviewer_kind"] == "independent"


def test_cli_forwards_explicit_allow_paths(monkeypatch, tmp_path):
    runtime = FakeRuntime()
    captured = {}

    def fake_build(*args, **kwargs):
        captured.update(kwargs)
        return runtime

    monkeypatch.setattr(t15_cli, "build_t15_runtime", fake_build)
    monkeypatch.setattr(t15_cli, "load_manifest", lambda path: None)
    monkeypatch.setattr(t15_cli, "load_env_file", lambda path=None: None)
    code = t15_cli.main([
        "fix task", "--root", str(tmp_path), "--manifest", "m.yaml",
        "--yes", "--allow-path", "experiments/*.py",
        "--allow-path", "pap/*.py",
    ])
    assert code == 0
    assert captured["allow_paths"] == ("experiments/*.py", "pap/*.py")


def test_cli_rejects_global_test_conflicting_with_task_verify(
    monkeypatch, tmp_path, capsys
):
    class ConflictRuntime(FakeRuntime):
        def prepare(self, task, **kwargs):
            return SimpleNamespace(status="ready", reason="", plan=SimpleNamespace(
                revision=1,
                tasks=(SimpleNamespace(
                    id="T1", verify="pytest tests/test_a.py",
                    done_when="", title=""),
                    SimpleNamespace(
                    id="T2", verify="pytest tests/test_b.py",
                    done_when="", title=""),
                ),
            ))

    runtime = ConflictRuntime()
    monkeypatch.setattr(
        t15_cli, "build_t15_runtime", lambda *args, **kwargs: runtime)
    monkeypatch.setattr(t15_cli, "load_manifest", lambda path: None)
    monkeypatch.setattr(t15_cli, "load_env_file", lambda path=None: None)
    code = t15_cli.main([
        "fix task", "--root", str(tmp_path), "--manifest", "m.yaml",
        "--yes", "--test", "tests/test_a.py",
    ])
    assert code == 2
    assert "冲突" in capsys.readouterr().out


def test_cli_forwards_decision_config(monkeypatch, tmp_path):
    runtime = FakeRuntime()
    captured = {}

    def fake_build(*args, **kwargs):
        captured.update(kwargs)
        return runtime

    monkeypatch.setattr(t15_cli, "build_t15_runtime", fake_build)
    monkeypatch.setattr(t15_cli, "load_manifest", lambda path: None)
    monkeypatch.setattr(t15_cli, "load_env_file", lambda path=None: None)
    code = t15_cli.main([
        "fix task", "--root", str(tmp_path), "--manifest", "m.yaml",
        "--yes", "--decision-reviewer", "model",
        "--decision-reviewer-model", "decision-stub",
        "--decision-batch-size", "2",
        "--decision-step-limit", "4",
        "--decision-artifact-limit", "5",
    ])
    assert code == 0
    assert captured["decision_reviewer_model"] == "decision-stub"
    assert captured["decision_batch_size"] == 2
    assert captured["decision_step_limit"] == 4
    assert captured["decision_artifact_limit"] == 5


def test_cli_forwards_replan_limits(monkeypatch, tmp_path):
    runtime = FakeRuntime()
    captured = {}

    def fake_build(*args, **kwargs):
        captured.update(kwargs)
        return runtime

    monkeypatch.setattr(t15_cli, "build_t15_runtime", fake_build)
    monkeypatch.setattr(t15_cli, "load_manifest", lambda path: None)
    monkeypatch.setattr(t15_cli, "load_env_file", lambda path=None: None)
    code = t15_cli.main([
        "fix task", "--root", str(tmp_path), "--manifest", "m.yaml",
        "--yes", "--max-replans", "2", "--max-replan-streak", "3",
        "--replan-reviewer", "model",
        "--replan-reviewer-model", "replan-stub",
    ])
    assert code == 0
    assert captured["max_replans"] == 2
    assert captured["max_replan_streak"] == 3
    assert captured["replan_reviewer_model"] == "replan-stub"


def test_cli_forwards_hitl_mode_and_resume(monkeypatch, tmp_path):
    runtime = FakeRuntime()
    captured = {}

    def fake_build(*args, **kwargs):
        captured.update(kwargs)
        return runtime

    monkeypatch.setattr(t15_cli, "build_t15_runtime", fake_build)
    monkeypatch.setattr(t15_cli, "load_manifest", lambda path: None)
    monkeypatch.setattr(t15_cli, "load_env_file", lambda path=None: None)
    code = t15_cli.main([
        "fix task", "--root", str(tmp_path), "--manifest", "m.yaml",
        "--yes", "--hitl-mode", "ask", "--hitl-resume",
        "--hitl-risk-reviewer-model", "risk-stub",
        "--hitl-interactive",
    ])
    assert code == 0
    assert captured["hitl_mode"] == "ask"
    assert captured["hitl_resume"] is True
    assert captured["hitl_risk_reviewer_model"] == "risk-stub"
    assert callable(captured["hitl_approver"])
