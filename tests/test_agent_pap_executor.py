"""T15 executor adapter: real agent-pap runner with a scripted model."""
from __future__ import annotations

import importlib

import pytest

from agent_pap import import_agent_pap
from agent_pap_executor import make_agent_pap_executor
from plan_state import Plan, Task
from t15_driver import StepRequest


def test_executor_runs_agent_pap_runner_and_returns_evidence(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "src" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "src" / "a.py").write_text(
        "def f():\n    return 1\n", encoding="utf-8")
    (tmp_path / "tests" / "test_a.py").write_text(
        "from src.a import f\n\ndef test_f():\n    assert f() == 2\n",
        encoding="utf-8")

    import_agent_pap()
    envelope = importlib.import_module("pap.envelope")
    text = envelope.emit(envelope.Envelope(
        s="ok", conf=0.9, next="ME", intent="mutate",
        tokens_used="200 / 1200", verify="PASS",
        delta=["- mut: src/a.py#/f"], note="fix f",
    )) + "```python\ndef f():\n    return 2\n```\n"
    executor = make_agent_pap_executor(
        test_path="tests/test_a.py",
        call=lambda system, user, budget: {"text": text},
    )
    plan = Plan(
        plan_id="P1", goal="修 f", done_when=("D1",),
        tasks=(Task("T1", title="改 src/a.py 的 f 返回 2",
                    verify="tests/test_a.py", done_when="D1"),),
    )
    outcome = executor(StepRequest(
        root=tmp_path, plan=plan, task=plan.tasks[0], window={}))
    assert outcome.ok
    assert "PASS" in outcome.evidence[0]
    assert "src/a.py" in outcome.changed_paths
    assert (tmp_path / "src" / "a.py").read_text(
        encoding="utf-8").endswith("return 2\n")


def test_executor_falls_back_to_scoped_paths_when_runner_targets_empty(
    tmp_path, monkeypatch
):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text("", encoding="utf-8")
    import_agent_pap()
    runner = importlib.import_module("pap.runner")

    class Result:
        ok = True
        mutations = ()
        verify = "PASS(1.000)"
        turns = ()
        tokens_out = 7

        @staticmethod
        def line():
            return "fake runner"

    captured = {}

    def fake_drive(**kwargs):
        captured.update(kwargs)
        return Result()

    monkeypatch.setattr(runner, "drive", fake_drive)
    executor = make_agent_pap_executor(
        test_path="tests/test_a.py",
        call=lambda *args: {"text": "{}"},
    )
    plan = Plan(
        plan_id="P1", goal="g", done_when=("D1",),
        tasks=(Task("T1", title="改 src/a.py 的 f",
                    verify="pytest -q tests/test_a.py", done_when="D1"),),
    )
    outcome = executor(StepRequest(
        root=tmp_path, plan=plan, task=plan.tasks[0], window={}))
    assert outcome.ok
    assert outcome.changed_paths == ("src/a.py",)
    assert outcome.tokens_used == 7
    assert captured["test_path"] == "tests/test_a.py"


def test_executor_explicit_allow_paths_extend_mandate_allowlist(
    tmp_path, monkeypatch
):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text("", encoding="utf-8")
    import_agent_pap()
    runner = importlib.import_module("pap.runner")

    class Result:
        ok = True
        mutations = ()
        verify = "PASS(1.000)"
        turns = ()
        tokens_out = 3

        @staticmethod
        def line():
            return "fake runner"

    captured = {}

    def fake_drive(**kwargs):
        captured.update(kwargs)
        return Result()

    monkeypatch.setattr(runner, "drive", fake_drive)
    executor = make_agent_pap_executor(
        test_path="tests/test_a.py",
        allow_paths=("experiments/*.py",),
        call=lambda *args: {"text": "{}"},
    )
    plan = Plan(
        plan_id="P1", goal="g", done_when=("D1",),
        tasks=(Task("T1", title="改 src/a.py 的 f",
                    verify="pytest -q tests/test_a.py", done_when="D1"),),
    )
    outcome = executor(StepRequest(
        root=tmp_path, plan=plan, task=plan.tasks[0], window={}))
    assert outcome.ok
    allow = captured["mandate"]["allowlist"]
    assert "experiments/*.py" in allow
    assert "src/*.py" in allow


def test_executor_rejects_allow_path_traversal(tmp_path):
    import_agent_pap()
    with pytest.raises(ValueError, match="allow_path"):
        make_agent_pap_executor(
            test_path="tests/test_a.py",
            allow_paths=("../outside.py",),
            call=lambda *args: {"text": "{}"},
        )


def test_executor_rejects_static_test_path_conflicting_with_verify(tmp_path):
    import_agent_pap()
    executor = make_agent_pap_executor(
        test_path="tests/test_b.py",
        paths=("src/a.py",),
        call=lambda *args: {"text": "{}"},
    )
    plan = Plan(
        plan_id="P1", goal="g", done_when=("D1",),
        tasks=(Task("T1", title="改 src/a.py", verify="pytest tests/test_a.py",
                    done_when="D1"),),
    )
    with pytest.raises(ValueError, match="冲突"):
        executor(StepRequest(
            root=tmp_path, plan=plan, task=plan.tasks[0], window={}))


def test_executor_includes_source_task_contract(tmp_path, monkeypatch):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text("", encoding="utf-8")
    import_agent_pap()
    runner = importlib.import_module("pap.runner")

    class Result:
        ok = True
        mutations = ()
        verify = "PASS(1.000)"
        turns = ()
        tokens_out = 1

        @staticmethod
        def line():
            return "fake"

    captured = {}

    def fake_drive(**kwargs):
        captured.update(kwargs)
        return Result()

    monkeypatch.setattr(runner, "drive", fake_drive)
    executor = make_agent_pap_executor(
        test_path="tests/test_a.py", paths=("src/a.py",),
        call=lambda *args: {"text": "{}"},
    )
    plan = Plan(
        plan_id="P1", goal="g", done_when=("D1",),
        tasks=(Task("T1", title="改 src/a.py", verify="pytest tests/test_a.py",
                    done_when="D1"),),
    )
    outcome = executor(StepRequest(
        root=tmp_path, plan=plan, task=plan.tasks[0], window={},
        source_task="原始验收：必须输出字段 LABEL_X=Core3",
    ))
    assert outcome.ok
    assert "原始任务与验收契约" in captured["task"]
    assert "LABEL_X=Core3" in captured["task"]


def test_executor_selects_matching_test_from_multiple_verify_paths(
    tmp_path, monkeypatch
):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_other.py").write_text("", encoding="utf-8")
    (tmp_path / "tests" / "test_tool_prune.py").write_text("", encoding="utf-8")
    import_agent_pap()
    runner = importlib.import_module("pap.runner")

    class Result:
        ok = True
        mutations = ()
        verify = "PASS(1.000)"
        turns = ()
        tokens_out = 1

        @staticmethod
        def line():
            return "fake"

    captured = {}

    def fake_drive(**kwargs):
        captured.update(kwargs)
        return Result()

    monkeypatch.setattr(runner, "drive", fake_drive)
    executor = make_agent_pap_executor(
        paths=("experiments/tool_prune.py",),
        call=lambda *args: {"text": "{}"},
    )
    plan = Plan(
        plan_id="P1", goal="g", done_when=("D1",),
        tasks=(Task("T1", title="改 experiments/tool_prune.py",
                    verify="pytest tests/test_other.py tests/test_tool_prune.py",
                    done_when="D1"),),
    )
    outcome = executor(StepRequest(
        root=tmp_path, plan=plan, task=plan.tasks[0], window={}))
    assert outcome.ok
    assert captured["test_path"] == "tests/test_tool_prune.py"
