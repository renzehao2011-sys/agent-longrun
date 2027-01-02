"""Own executor/runner/worker end-to-end with scripted protocol replies."""
from __future__ import annotations

import json
import pathlib

import pytest

from core.executor import make_step_executor
from core.protocol import build_response
from plan_state import Plan, Task
from t15_driver import StepRequest


def _repo(tmp_path: pathlib.Path, *, a: str | None = None,
          test_a: str | None = None) -> pathlib.Path:
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "src" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "src" / "a.py").write_text(
        a if a is not None else "def f():\n    return 1\n",
        encoding="utf-8",
    )
    (tmp_path / "tests" / "test_a.py").write_text(
        test_a if test_a is not None else (
            "from src.a import f\n\ndef test_f():\n    assert f() == 2\n"
        ),
        encoding="utf-8",
    )
    return tmp_path


def _request(root: pathlib.Path, *, title: str, verify: str,
             source_task: str = "") -> StepRequest:
    plan = Plan(
        plan_id="P1", goal="g", done_when=("D1",),
        tasks=(Task("T1", title=title, verify=verify, done_when="D1"),),
    )
    return StepRequest(
        root=root, plan=plan, task=plan.tasks[0], window={},
        source_task=source_task,
    )


def _scripted(responses):
    calls = []

    def call(system, user, budget):
        calls.append({"system": system, "user": user, "budget": budget})
        index = len(calls) - 1
        text = responses[index] if index < len(responses) else responses[-1]
        return {"text": text, "tokens_in": 10, "tokens_out": 4}

    return call, calls


def _mut(text: str) -> str:
    return build_response(
        status="ok", actions=["- mut: src/a.py#/f"], note="fix",
        code=text,
    )


def test_executor_json_protocol_mode(tmp_path):
    _repo(tmp_path)
    text = (
        '{"s":"ok","actions":[{"type":"mut","path":"src/a.py","func":"f",'
        '"kind":"function","code":"def f():\\n    return 2"}],"note":"fix"}'
    )
    call, calls = _scripted([text])
    executor = make_step_executor(
        test_path="tests/test_a.py", call=call, protocol_mode="json",
    )
    outcome = executor(_request(
        tmp_path, title="改 src/a.py 的 f 返回 2",
        verify="pytest tests/test_a.py",
    ))
    assert outcome.ok
    assert "# 输出格式（JSON" in calls[0]["user"]
    assert calls[0]["system"].startswith("# T15 EXECUTOR\n")


def test_executor_custom_protocol_hint(tmp_path):
    _repo(tmp_path)
    text = (
        '{"s":"ok","actions":[{"type":"mut","path":"src/a.py","func":"f",'
        '"kind":"function","code":"def f():\\n    return 2"}],"note":"fix"}'
    )
    call, calls = _scripted([text])
    executor = make_step_executor(
        test_path="tests/test_a.py", call=call, protocol_mode="json",
        protocol_hint="CUSTOM-TOOL-HINT",
    )
    outcome = executor(_request(
        tmp_path, title="改 src/a.py 的 f 返回 2",
        verify="pytest tests/test_a.py",
    ))
    assert outcome.ok
    assert "CUSTOM-TOOL-HINT" in calls[0]["user"]


def test_executor_returns_produced_decisions(tmp_path):
    _repo(tmp_path)
    decision = {
        "id": "D1",
        "title": "选 A/B",
        "question": "走哪条路径？",
        "options": [
            {"id": "A", "summary": "路径 A"},
            {"id": "B", "summary": "路径 B"},
        ],
        "recommendation": "A",
    }
    text = _mut("def f():\n    return 2\n").replace(
        "=== NOTE ===",
        "- decision: " + json.dumps(decision, ensure_ascii=False)
        + "\n=== NOTE ===",
    )
    call, _ = _scripted([text])
    executor = make_step_executor(
        test_path="tests/test_a.py", call=call,
    )
    outcome = executor(_request(
        tmp_path, title="改 src/a.py 的 f 返回 2",
        verify="pytest tests/test_a.py",
    ))
    assert outcome.ok
    assert [record.id for record in outcome.decisions] == ["D1"]
    assert outcome.decisions[0].recommendation == "A"


def test_executor_rejects_invalid_decision_record(tmp_path):
    _repo(tmp_path)
    bad = {"id": "D1"}
    text = _mut("def f():\n    return 2\n").replace(
        "=== NOTE ===",
        "- decision: " + json.dumps(bad)
        + "\n=== NOTE ===",
    )
    call, _ = _scripted([text])
    executor = make_step_executor(
        test_path="tests/test_a.py", call=call,
    )
    outcome = executor(_request(
        tmp_path, title="改 src/a.py 的 f 返回 2",
        verify="pytest tests/test_a.py",
    ))
    assert not outcome.ok
    assert "E_BAD_DECISION" in outcome.note


def test_executor_surfaces_hitl_request_id(tmp_path):
    _repo(tmp_path)

    def authorize(kind, params):
        raise PermissionError(
            "HITL pending R1: human approval required "
            "request_id=H-1")

    text = _mut("def f():\n    return 2\n")
    call, _ = _scripted([text])
    executor = make_step_executor(
        test_path="tests/test_a.py", call=call, authorize=authorize,
    )
    outcome = executor(_request(
        tmp_path, title="改 src/a.py 的 f 返回 2",
        verify="pytest tests/test_a.py",
    ))
    assert not outcome.ok
    assert "E_NOT_ALLOWED" in outcome.note
    assert "H-1" in outcome.note


def test_executor_rejects_malformed_decision_rework(tmp_path):
    _repo(tmp_path)
    bad = {
        "id": "D1", "title": "选 A/B", "question": "哪条？",
        "options": [
            {"id": "A", "summary": "A"},
            {"id": "B", "summary": "B"},
        ],
        "recommendation": "A", "rework": {"A": None},
    }
    text = _mut("def f():\n    return 2\n").replace(
        "=== NOTE ===",
        "- decision: " + json.dumps(bad)
        + "\n=== NOTE ===",
    )
    call, _ = _scripted([text])
    executor = make_step_executor(
        test_path="tests/test_a.py", call=call,
    )
    outcome = executor(_request(
        tmp_path, title="改 src/a.py 的 f 返回 2",
        verify="pytest tests/test_a.py",
    ))
    assert not outcome.ok
    assert "E_BAD_DECISION" in outcome.note


def test_executor_extra_user_is_appended(tmp_path):
    _repo(tmp_path)
    call, calls = _scripted([_mut("def f():\n    return 2\n")])
    executor = make_step_executor(
        test_path="tests/test_a.py", call=call,
        extra_user="ROLE-IN-USER",
    )
    outcome = executor(_request(
        tmp_path, title="改 src/a.py 的 f 返回 2",
        verify="pytest tests/test_a.py",
    ))
    assert outcome.ok
    assert "ROLE-IN-USER" in calls[0]["user"]


def test_executor_edits_function_snapshots_and_evidence(tmp_path):
    _repo(tmp_path)
    call, calls = _scripted([_mut("def f():\n    return 2\n")])
    executor = make_step_executor(
        test_path="tests/test_a.py", call=call,
    )
    outcome = executor(_request(
        tmp_path, title="改 src/a.py 的 f 返回 2",
        verify="pytest tests/test_a.py",
    ))
    assert outcome.ok
    assert outcome.changed_paths == ("src/a.py",)
    assert "verify:PASS" in outcome.evidence[0]
    assert "turns:1" in outcome.evidence
    assert outcome.tokens_used == 4
    pre = dict(outcome.pre_images)
    post = dict(outcome.post_images)
    assert pre["src/a.py"] == b"def f():\n    return 1\n"
    assert post["src/a.py"] == b"def f():\n    return 2\n"
    assert (tmp_path / "src" / "a.py").read_text(encoding="utf-8") == (
        "def f():\n    return 2\n"
    )
    assert calls[0]["system"].startswith("# T15 EXECUTOR\n")
    assert "# 输出格式" in calls[0]["user"]
    assert "tests=" in calls[0]["user"]
    assert "当前目标文件内容" in calls[0]["user"]


def test_executor_prompt_flags_big_files_for_no_replace(tmp_path):
    _repo(tmp_path, a="x = 0\n" * 160)
    call, calls = _scripted([
        build_response(status="fail", actions=(), note="stop"),
    ])
    executor = make_step_executor(
        test_path="tests/test_a.py", call=call,
    )
    executor(_request(
        tmp_path, title="改 src/a.py 的 f", verify="pytest tests/test_a.py",
    ))
    assert "no_replace=" in calls[0]["user"]
    no_replace = [
        line for line in calls[0]["user"].splitlines()
        if line.startswith("no_replace=")
    ][0]
    assert "src/a.py" in no_replace


def test_executor_runs_all_task_tests_not_just_first(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "src" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "src" / "a.py").write_text(
        "def f():\n    return 1\n", encoding="utf-8")
    (tmp_path / "src" / "b.py").write_text(
        "def g():\n    return 8\n", encoding="utf-8")
    (tmp_path / "tests" / "test_a.py").write_text(
        "from src.a import f\n\ndef test_f():\n    assert f() == 2\n",
        encoding="utf-8")
    (tmp_path / "tests" / "test_b.py").write_text(
        "from src.b import g\n\ndef test_g():\n    assert g() == 9\n",
        encoding="utf-8")
    call, _ = _scripted([_mut("def f():\n    return 2\n")])
    executor = make_step_executor(
        test_path="tests/test_a.py", call=call, max_turns=1,
    )
    outcome = executor(_request(
        tmp_path, title="改 src/a.py 的 f 和 src/b.py 的 g",
        verify="pytest tests/test_a.py tests/test_b.py",
    ))
    assert not outcome.ok
    assert "tests:tests/test_a.py,tests/test_b.py" in outcome.evidence
    assert "FAIL" in outcome.evidence[0]


def test_executor_no_diff_is_not_ok_even_if_tests_pass(tmp_path):
    _repo(
        tmp_path,
        test_a="from src.a import f\n\ndef test_f():\n    assert f() == 1\n",
    )
    call, _ = _scripted([_mut("def f():\n    return 1\n")])
    executor = make_step_executor(
        test_path="tests/test_a.py", call=call,
    )
    outcome = executor(_request(
        tmp_path, title="改 src/a.py 的 f", verify="pytest tests/test_a.py",
    ))
    assert not outcome.ok
    assert outcome.changed_paths == ()
    assert "E_NO_DIFF" in outcome.note


def test_executor_retries_format_error_once(tmp_path):
    _repo(tmp_path)
    call, calls = _scripted(["not an envelope", _mut("def f():\n    return 2\n")])
    executor = make_step_executor(
        test_path="tests/test_a.py", call=call,
    )
    outcome = executor(_request(
        tmp_path, title="改 src/a.py 的 f", verify="pytest tests/test_a.py",
    ))
    assert outcome.ok
    assert len(calls) == 2
    assert "E_UNPARSABLE" in calls[1]["user"]


def test_executor_truncated_output_retries_with_higher_budget(tmp_path):
    _repo(tmp_path)
    calls = []
    replies = [
        {"text": "partial", "finish_reason": "length",
         "reasoning_tokens": 7990, "tokens_in": 10, "tokens_out": 8000},
        {"text": _mut("def f():\n    return 2\n"), "finish_reason": "stop",
         "reasoning_tokens": 5, "tokens_in": 10, "tokens_out": 20},
    ]

    def call(system, user, budget):
        calls.append({"user": user, "budget": budget})
        return dict(replies[len(calls) - 1])

    executor = make_step_executor(
        test_path="tests/test_a.py", call=call,
    )
    outcome = executor(_request(
        tmp_path, title="改 src/a.py 的 f", verify="pytest tests/test_a.py",
    ))
    assert outcome.ok
    assert len(calls) == 2
    assert calls[1]["budget"] > calls[0]["budget"]
    assert "finish_reason=length" in calls[1]["user"]
    assert "truncated" in outcome.turn_kinds
    assert "E_UNPARSABLE" not in calls[1]["user"]


def test_executor_truncated_output_aborts_after_limit(tmp_path):
    _repo(tmp_path)
    calls = []

    def call(system, user, budget):
        calls.append(budget)
        return {"text": "", "finish_reason": "length",
                "reasoning_tokens": budget, "tokens_in": 10,
                "tokens_out": budget}

    executor = make_step_executor(
        test_path="tests/test_a.py", call=call, max_turns=8,
    )
    outcome = executor(_request(
        tmp_path, title="改 src/a.py 的 f", verify="pytest tests/test_a.py",
    ))
    assert not outcome.ok
    assert "E_OUTPUT_TRUNCATED" in outcome.note
    assert outcome.aborted == "E_OUTPUT_TRUNCATED"
    assert calls == [8000, 16000, 24000]


def test_executor_truncated_response_not_applied_even_if_parseable(tmp_path):
    _repo(tmp_path)
    calls = []
    truncated = build_response(
        status="ok", actions=["- replace: src/a.py"], note="cut",
    )
    replies = [
        {"text": truncated, "finish_reason": "length",
         "reasoning_tokens": 7990, "tokens_in": 10, "tokens_out": 8000},
        {"text": _mut("def f():\n    return 2\n"), "finish_reason": "stop",
         "reasoning_tokens": 5, "tokens_in": 10, "tokens_out": 20},
    ]

    def call(system, user, budget):
        calls.append(user)
        return dict(replies[len(calls) - 1])

    executor = make_step_executor(
        test_path="tests/test_a.py", call=call,
    )
    outcome = executor(_request(
        tmp_path, title="改 src/a.py 的 f", verify="pytest tests/test_a.py",
    ))
    assert outcome.ok
    assert len(calls) == 2
    assert "no_code" not in outcome.turn_kinds
    assert outcome.turn_kinds[0] == "truncated"
    assert (tmp_path / "src" / "a.py").read_text(encoding="utf-8") == (
        "def f():\n    return 2\n"
    )


def test_executor_observe_replies_with_file_content(tmp_path):
    _repo(tmp_path)
    call, calls = _scripted([
        build_response(
            status="ok", actions=["- need: observe src/a.py"], note="look",
        ),
        _mut("def f():\n    return 2\n"),
    ])
    executor = make_step_executor(
        test_path="tests/test_a.py", call=call,
    )
    outcome = executor(_request(
        tmp_path, title="改 src/a.py 的 f", verify="pytest tests/test_a.py",
    ))
    assert outcome.ok
    assert len(calls) == 2
    assert "obs=" in calls[1]["user"]
    assert "def f()" in calls[1]["user"]
    assert "observed=" in calls[1]["user"]
    assert "# 已观察内容" in calls[1]["user"]


def test_executor_refuse_lists_all_observed_targets(tmp_path):
    _repo(tmp_path)
    (tmp_path / "src" / "b.py").write_text(
        "def g():\n    return 1\n", encoding="utf-8")
    observe = build_response(
        status="need",
        actions=["- need: observe src/a.py", "- need: observe src/b.py"],
        note="look",
    )
    call, calls = _scripted([
        observe, observe, observe,
        build_response(status="fail", actions=(), note="stop"),
    ])
    executor = make_step_executor(
        test_path="tests/test_a.py",
        paths=("src/a.py", "src/b.py"), call=call,
    )
    executor(_request(
        tmp_path, title="改 src/a.py 的 f", verify="pytest tests/test_a.py",
    ))
    assert "refuse=" in calls[3]["user"]
    refuse_line = [
        line for line in calls[3]["user"].splitlines()
        if line.startswith("refuse=")
    ][0]
    assert "src/a.py" in refuse_line
    assert "src/b.py" in refuse_line


def test_executor_observe_loop_has_limit(tmp_path):
    _repo(tmp_path)
    observe = build_response(
        status="ok", actions=["- need: observe src/a.py"], note="again",
    )
    call, calls = _scripted([observe])
    executor = make_step_executor(
        test_path="tests/test_a.py", call=call, max_turns=8,
    )
    outcome = executor(_request(
        tmp_path, title="改 src/a.py 的 f", verify="pytest tests/test_a.py",
    ))
    assert not outcome.ok
    assert "E_OBSERVE_LOOP" in outcome.note
    assert len(calls) == 5


def test_executor_rejects_tool_call_channel(tmp_path):
    _repo(tmp_path)
    channel = '<tool_call>{"name": "act"}</tool_call>'
    call, _ = _scripted([channel])
    executor = make_step_executor(
        test_path="tests/test_a.py", call=call,
    )
    outcome = executor(_request(
        tmp_path, title="改 src/a.py 的 f", verify="pytest tests/test_a.py",
    ))
    assert not outcome.ok
    assert "E_ACTION_CHANNEL" in outcome.note


@pytest.mark.parametrize("target", ["tests/test_a.py", "src/b.py"])
def test_executor_denies_out_of_scope_writes(tmp_path, target):
    _repo(tmp_path)
    (tmp_path / "src" / "b.py").write_text("x = 1\n", encoding="utf-8")
    if target.endswith("test_a.py"):
        action = "- replace: tests/test_a.py"
        code = "def test_f():\n    assert True\n"
    else:
        action = "- mut: src/b.py#/x"
        code = "def x():\n    return 2\n"
    call, _ = _scripted([
        build_response(status="ok", actions=[action], note="x", code=code)
    ])
    executor = make_step_executor(
        test_path="tests/test_a.py", call=call,
    )
    outcome = executor(_request(
        tmp_path, title="改 src/a.py 的 f", verify="pytest tests/test_a.py",
    ))
    assert not outcome.ok
    assert "E_NOT_ALLOWED" in outcome.note
    assert (tmp_path / "tests" / "test_a.py").read_text(
        encoding="utf-8").startswith("from src.a import f")


def test_executor_explicit_allow_paths_extend_writable_scope(tmp_path):
    _repo(
        tmp_path,
        a="def f():\n    return 1\n",
        test_a="from src.a import f\n\ndef test_f():\n    assert f() == 1\n",
    )
    (tmp_path / "experiments").mkdir()
    (tmp_path / "experiments" / "tool.py").write_text(
        "x = 1\n", encoding="utf-8")
    call, _ = _scripted([build_response(
        status="ok", actions=["- replace: experiments/tool.py"], note="x",
        code="x = 2\n",
    )])
    executor = make_step_executor(
        test_path="tests/test_a.py", call=call,
        allow_paths=("experiments/*.py",),
    )
    outcome = executor(_request(
        tmp_path, title="改 src/a.py 的 f", verify="pytest tests/test_a.py",
    ))
    assert outcome.ok
    assert outcome.changed_paths == ("experiments/tool.py",)
    assert (tmp_path / "experiments" / "tool.py").read_text(
        encoding="utf-8") == "x = 2\n"


def test_executor_rejects_explicit_test_conflict(tmp_path):
    _repo(tmp_path)
    call, _ = _scripted([_mut("def f():\n    return 2\n")])
    executor = make_step_executor(
        test_path="tests/test_b.py", paths=("src/a.py",), call=call,
    )
    with pytest.raises(ValueError, match="冲突"):
        executor(_request(
            tmp_path, title="改 src/a.py 的 f", verify="pytest tests/test_a.py",
        ))


def test_executor_feeds_bad_source_back_and_retries(tmp_path):
    _repo(tmp_path)
    call, calls = _scripted([
        _mut("def wrong():\n    return 2\n"),
        _mut("def f():\n    return 2\n"),
    ])
    executor = make_step_executor(
        test_path="tests/test_a.py", call=call,
    )
    outcome = executor(_request(
        tmp_path, title="改 src/a.py 的 f", verify="pytest tests/test_a.py",
    ))
    assert outcome.ok
    assert len(calls) == 2
    assert "没有 def f" in calls[1]["user"]


def test_executor_adds_new_function(tmp_path):
    _repo(
        tmp_path,
        test_a="from src.a import g\n\ndef test_g():\n    assert g() == 3\n",
    )
    call, _ = _scripted([build_response(
        status="ok", actions=["- mut: src/a.py#/g"], note="add g",
        code="def g():\n    return 3\n",
    )])
    executor = make_step_executor(
        test_path="tests/test_a.py", call=call,
    )
    outcome = executor(_request(
        tmp_path, title="增加 src/a.py 的 g",
        verify="pytest tests/test_a.py",
    ))
    assert outcome.ok
    assert outcome.changed_paths == ("src/a.py",)
    assert "def g():\n    return 3" in (
        tmp_path / "src" / "a.py").read_text(encoding="utf-8")


def test_executor_docstring_only_mutation(tmp_path):
    _repo(
        tmp_path,
        test_a=(
            "from src.a import f\n\n"
            "def test_f():\n    assert 'hello' in (f.__doc__ or '')\n"
        ),
    )
    call, _ = _scripted([build_response(
        status="ok", actions=["- mut: src/a.py#/f.__doc__"], note="doc",
        code='"""hello"""',
    )])
    executor = make_step_executor(
        test_path="tests/test_a.py", call=call,
    )
    outcome = executor(_request(
        tmp_path, title="补 src/a.py 的 f docstring",
        verify="pytest tests/test_a.py",
    ))
    assert outcome.ok
    assert "hello" in (tmp_path / "src" / "a.py").read_text(encoding="utf-8")


def test_executor_json_pointer_set(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "config.json").write_text(
        json.dumps({"a": 1}, ensure_ascii=False) + "\n", encoding="utf-8")
    (tmp_path / "tests" / "test_config.py").write_text(
        "import json, pathlib\n\n"
        "def test_a():\n"
        "    data = json.loads(pathlib.Path('config.json').read_text())\n"
        "    assert data['a'] == 2\n",
        encoding="utf-8",
    )
    call, _ = _scripted([build_response(
        status="ok", actions=['- mut: config.json#/a set 2'], note="set a",
    )])
    executor = make_step_executor(
        test_path="tests/test_config.py", call=call,
    )
    outcome = executor(_request(
        tmp_path, title="改 config.json 的 a",
        verify="pytest tests/test_config.py",
    ))
    assert outcome.ok
    assert outcome.changed_paths == ("config.json",)
    assert json.loads((tmp_path / "config.json").read_text())["a"] == 2


def test_executor_can_create_new_file_in_explicit_scope(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_new.py").write_text(
        "from src.new import h\n\ndef test_h():\n    assert h() == 7\n",
        encoding="utf-8",
    )
    call, _ = _scripted([build_response(
        status="ok", actions=["- replace: src/new.py"], note="new",
        code="def h():\n    return 7\n",
    )])
    executor = make_step_executor(
        test_path="tests/test_new.py", paths=("src/new.py",), call=call,
    )
    outcome = executor(_request(
        tmp_path, title="新增 src/new.py", verify="pytest tests/test_new.py",
    ))
    assert outcome.ok
    assert outcome.changed_paths == ("src/new.py",)
    assert dict(outcome.pre_images)["src/new.py"] is None
    assert dict(outcome.post_images)["src/new.py"] == b"def h():\n    return 7\n"


def test_executor_source_images_only_changed_paths(tmp_path):
    _repo(tmp_path)
    (tmp_path / "src" / "b.py").write_text(
        "def g():\n    return 1\n", encoding="utf-8")
    call, _ = _scripted([_mut("def f():\n    return 2\n")])
    executor = make_step_executor(
        test_path="tests/test_a.py",
        paths=("src/a.py", "src/b.py"), call=call,
    )
    outcome = executor(_request(
        tmp_path, title="改 src/a.py 的 f 返回 2",
        verify="pytest tests/test_a.py",
    ))
    assert outcome.ok
    assert outcome.changed_paths == ("src/a.py",)
    assert set(dict(outcome.pre_images)) == {"src/a.py"}
    assert set(dict(outcome.post_images)) == {"src/a.py"}
