"""Executor source-context marker for truncated file excerpts."""
from __future__ import annotations

import pathlib

from core.executor import make_step_executor
from core.protocol import build_response
from plan_state import Plan, Task
from t15_driver import StepRequest


def test_executor_marks_truncated_source_context(tmp_path: pathlib.Path):
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "src" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "src" / "a.py").write_text(
        "def f():\n    return 1\n" + "# pad\n" * 900, encoding="utf-8")
    (tmp_path / "tests" / "test_a.py").write_text(
        "from src.a import f\n\ndef test_f():\n    assert f() == 2\n",
        encoding="utf-8",
    )
    calls = []

    def call(system, user, budget):
        calls.append(user)
        return {"text": build_response(
            status="fail", actions=(), note="stop"), "tokens_in": 1,
            "tokens_out": 1}

    executor = make_step_executor(
        test_path="tests/test_a.py", call=call,
    )
    task = Task("T1", title="改 src/a.py 的 f", verify="pytest tests/test_a.py",
                done_when="D1")
    plan = Plan(plan_id="P1", goal="g", done_when=("D1",), tasks=(task,))
    executor(StepRequest(root=tmp_path, plan=plan, task=task, window={}))
    assert "节选；完整内容用 need: observe src/a.py" in calls[0]
