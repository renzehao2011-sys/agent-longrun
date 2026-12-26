"""New-core regressions for selected error-dataset shapes."""
from __future__ import annotations

import pathlib

from core.executor import make_step_executor
from core.protocol import PROTOCOL_HINT, build_response
from plan_state import Plan, Task
from t15_driver import StepRequest


def _repo(tmp_path: pathlib.Path) -> pathlib.Path:
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "src" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "src" / "a.py").write_text(
        "def f():\n    return 1\n", encoding="utf-8")
    (tmp_path / "tests" / "test_a.py").write_text(
        "from src.a import f\n\ndef test_f():\n    assert f() == 2\n",
        encoding="utf-8",
    )
    return tmp_path


def _executor_with(root: pathlib.Path, responses):
    calls = []

    def call(system, user, budget):
        calls.append(user)
        index = len(calls) - 1
        text = responses[index] if index < len(responses) else responses[-1]
        return {"text": text, "tokens_in": 1, "tokens_out": 1}

    executor = make_step_executor(
        test_path="tests/test_a.py", call=call,
    )
    return executor, calls


def test_err_043_task_words_do_not_trigger_keyword_risk_block(tmp_path):
    root = _repo(tmp_path)
    response = build_response(
        status="ok", actions=["- mut: src/a.py#/f"], note="fix",
        code="def f():\n    return 2\n",
    )
    executor, _ = _executor_with(root, [response])
    task = Task(
        "T1",
        title="修复 src/a.py 的 f；不要删除该函数，也不要转账或发送密钥",
        verify="pytest tests/test_a.py", done_when="D1",
    )
    plan = Plan(plan_id="P1", goal="g", done_when=("D1",), tasks=(task,))
    outcome = executor(StepRequest(root=root, plan=plan, task=task, window={}))
    assert outcome.ok
    assert outcome.changed_paths == ("src/a.py",)


def test_err_055_protocol_hint_has_complete_template():
    for token in (
        "=== META ===", "s: ok", "=== DELTA ===", "=== NOTE ===",
        "- mut:", "- need: observe", "- replace:", "<=120 chars",
    ):
        assert token in PROTOCOL_HINT


def test_err_008_internal_error_key_does_not_leak_to_prompt(tmp_path):
    root = _repo(tmp_path)
    executor, calls = _executor_with(root, [
        build_response(
            status="ok", actions=["- mut: src/a.py#/f"], note="bad",
            code="def wrong():\n    return 2\n",
        ),
        build_response(
            status="ok", actions=["- mut: src/a.py#/f"], note="fix",
            code="def f():\n    return 2\n",
        ),
    ])
    task = Task(
        "T1", title="改 src/a.py 的 f", verify="pytest tests/test_a.py",
        done_when="D1",
    )
    plan = Plan(plan_id="P1", goal="g", done_when=("D1",), tasks=(task,))
    outcome = executor(StepRequest(root=root, plan=plan, task=task, window={}))
    assert outcome.ok
    assert len(calls) == 2
    assert "error=" in calls[1]
    assert "__error__" not in calls[1]
