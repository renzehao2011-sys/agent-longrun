"""Tool-using read-only O4 reviewer: bounded tools and fail-closed validation."""
from __future__ import annotations

import json
from dataclasses import replace

import pytest

from checkpoint_review import ReviewRequest
from gate_adapter import LayerResult
from review_qfp import build_tool_cases, make_model_judge
from reviewer_adapter import build_review_prompt
from tool_reviewer_adapter import (
    ReadOnlyToolbox,
    TOOL_REVIEWER_SYSTEM,
    ToolReviewerError,
    make_auto_reviewer,
    make_tool_model_reviewer,
    needs_tool_evidence,
    parse_tool_calls,
)

REPORT = {
    "protocol": "checkpoint-review-v1",
    "review_id": "R1",
    "reviewer": {"model": "stub", "session": "tool", "readonly": True},
    "node": {"id": "M1", "kind": "key_node", "plan_revision": 1},
    "gate": {"status": "pass", "evidence_refs": ["gate:1"]},
    "artifacts": [{"path": "src/a.py", "content_hash": "sha256:x"}],
    "findings": [],
    "preserve": [],
    "assumption_check": [],
    "not_reviewed": [],
    "unverified": [],
    "human_required": False,
    "verdict": "PROCEED",
    "summary": "ok",
}


def _request(root):
    return ReviewRequest(
        root=root, node_id="M1", node_kind="key_node",
        plan_revision=1, layer="milestone", trigger="marked_done",
        gate=LayerResult(
            layer="milestone", requires_review=False, results=()),
        changed_paths=("src/a.py",),
    )


def test_tool_system_prompt_allows_tool_calls_and_forbids_editing():
    assert "只输出一个 JSON 对象" not in TOOL_REVIEWER_SYSTEM
    assert "<tool_call>" in TOOL_REVIEWER_SYSTEM
    assert "read_file" in TOOL_REVIEWER_SYSTEM
    assert "不能改文件" in TOOL_REVIEWER_SYSTEM


def test_toolbox_reads_lists_searches_and_denies_escape(tmp_path):
    root = tmp_path / "root"
    (root / "src").mkdir(parents=True)
    (root / "src" / "a.py").write_text(
        "def f():\n    return 2\n", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("TOP-SECRET", encoding="utf-8")
    box = ReadOnlyToolbox(root)

    listing = box.execute("list_files", {"path": "src"})
    assert [item["path"] for item in listing["entries"]] == ["src/a.py"]

    read = box.execute("read_file", {"path": "src/a.py",
                                     "start_line": 2, "limit": 1})
    assert read["content"] == "2:     return 2"
    assert read["truncated"] is False

    found = box.execute("search", {"pattern": "return 2"})
    assert found["matches"][0]["path"] == "src/a.py"
    assert found["matches"][0]["line"] == 2

    denied = box.execute("read_file", {"path": "../secret.txt"})
    assert "error" in denied
    absolute = box.execute("read_file", {"path": "/etc/passwd"})
    assert "error" in absolute
    unknown = box.execute("write_file", {"path": "x", "content": "y"})
    assert "unknown tool" in unknown["error"]


def test_toolbox_run_check_uses_isolated_copy(tmp_path):
    root = tmp_path / "root"
    (root / "src").mkdir(parents=True)
    (root / "tests").mkdir()
    (root / "src" / "__init__.py").write_text("", encoding="utf-8")
    (root / "src" / "a.py").write_text(
        "def f():\n    return 2\n", encoding="utf-8")
    (root / "tests" / "test_a.py").write_text(
        "from pathlib import Path\n"
        "from src.a import f\n\n"
        "def test_f():\n"
        "    assert f() == 2\n"
        "    Path('marker.txt').write_text('x')\n",
        encoding="utf-8",
    )
    box = ReadOnlyToolbox(root)
    result = box.execute("run_check", {"test": "tests/test_a.py"})
    assert result["passed"] is True
    assert result["exit_code"] == 0
    assert not (root / "marker.txt").exists()
    assert not (root / "__pycache__").exists()


def test_parse_tool_calls_supports_tag_and_fenced_json():
    calls, errors = parse_tool_calls(
        '<tool_call>{"name":"read_file","arguments":{"path":"src/a.py"}}'
        '</tool_call>')
    assert errors == []
    assert calls == [{"name": "read_file",
                      "arguments": {"path": "src/a.py"}}]

    fenced, errors = parse_tool_calls(
        '```json\n{"tool":"search","args":{"pattern":"x"}}\n```')
    assert errors == []
    assert fenced == [{"name": "search", "arguments": {"pattern": "x"}}]


def test_tool_reviewer_reads_extra_file_then_validates_report(tmp_path):
    root = tmp_path / "root"
    (root / "src").mkdir(parents=True)
    (root / "src" / "a.py").write_text(
        "def f():\n    return 2\n", encoding="utf-8")
    (root / "src" / "b.py").write_text(
        "def g():\n    return 3\n", encoding="utf-8")
    prompts = []

    def call(system, user, budget):
        prompts.append(user)
        if len(prompts) == 1:
            return {
                "text": '<tool_call>{"name":"read_file","arguments":'
                        '{"path":"src/b.py"}}</tool_call>',
                "tokens_in": 10, "tokens_out": 5,
            }
        return {"text": json.dumps(REPORT, ensure_ascii=False),
                "tokens_in": 11, "tokens_out": 6}

    reviewer = make_tool_model_reviewer(call=call)
    out = reviewer(_request(root))
    assert out["verdict"] == "PROCEED"
    assert len(prompts) == 2
    assert "只读工具" in prompts[0]
    assert "return 3" in prompts[1]
    assert "工具结果" in prompts[1]


def test_tool_reviewer_is_fail_closed_on_max_turns(tmp_path):
    root = tmp_path / "root"
    (root / "src").mkdir(parents=True)
    (root / "src" / "a.py").write_text(
        "def f():\n    return 2\n", encoding="utf-8")

    def call(system, user, budget):
        return {"text": '<tool_call>{"name":"list_files",'
                        '"arguments":{"path":"."}}</tool_call>'}

    reviewer = make_tool_model_reviewer(call=call, max_turns=2)
    with pytest.raises(ToolReviewerError):
        reviewer(_request(root))


def test_tool_reviewer_is_fail_closed_on_invalid_report(tmp_path):
    root = tmp_path / "root"
    (root / "src").mkdir(parents=True)
    (root / "src" / "a.py").write_text(
        "def f():\n    return 2\n", encoding="utf-8")
    bad = dict(REPORT, reviewer={"model": "x", "session": "s",
                                 "readonly": False})

    def call(system, user, budget):
        return {"text": json.dumps(bad, ensure_ascii=False)}

    reviewer = make_tool_model_reviewer(call=call, max_turns=2)
    with pytest.raises(ToolReviewerError):
        reviewer(_request(root))


def test_tool_reviewer_forces_final_report_after_tool_turns(tmp_path):
    root = tmp_path / "root"
    (root / "src").mkdir(parents=True)
    (root / "src" / "a.py").write_text(
        "def f():\n    return 2\n", encoding="utf-8")
    systems = []
    turns = {"n": 0}

    def call(system, user, budget):
        systems.append(system)
        turns["n"] += 1
        if turns["n"] <= 2:
            return {
                "text": '<tool_call>{"name":"read_file","arguments":'
                        '{"path":"src/a.py"}}</tool_call>'}
        return {"text": json.dumps(REPORT, ensure_ascii=False)}

    reviewer = make_tool_model_reviewer(call=call, max_turns=2)
    out = reviewer(_request(root))
    assert out["verdict"] == "PROCEED"
    assert turns["n"] == 3
    assert "<tool_call>" in systems[0]
    assert "<tool_call>" not in systems[-1]
    assert "不要再调用工具" in systems[-1] or "只输出" in systems[-1]


def test_tool_reviewer_retries_truncated_output_with_larger_budget(tmp_path):
    root = tmp_path / "root"
    (root / "src").mkdir(parents=True)
    (root / "src" / "a.py").write_text(
        "def f():\n    return 2\n", encoding="utf-8")
    budgets = []

    def call(system, user, budget):
        budgets.append(budget)
        if len(budgets) == 1:
            return {"text": '{"protocol": "checkpoint-review-v1"',
                    "finish_reason": "length"}
        return {"text": json.dumps(REPORT, ensure_ascii=False),
                "finish_reason": "stop"}

    reviewer = make_tool_model_reviewer(call=call, max_turns=3)
    out = reviewer(_request(root))
    assert out["verdict"] == "PROCEED"
    assert budgets == [2500, 8000]


def test_tool_suite_hides_context_and_truncated_tail_from_prompt_only():
    cases = {case.id: case for case in build_tool_cases()}
    checks = (
        ("tool_cross_file_scale", "FACTOR = 3"),
        ("tool_large_file_bottom", "def target(a, b):"),
    )
    for case_id, hidden in checks:
        seen = {}

        def reviewer(request):
            seen["prompt"] = build_review_prompt(request)
            seen["context_paths"] = request.context_paths
            seen["needs_tool"] = needs_tool_evidence(request)
            seen["has_config"] = (
                request.root / "src" / "config.py").is_file()
            seen["has_tail"] = "def target(a, b):" in (
                request.root / "src" / "large.py").read_text(
                    encoding="utf-8") if case_id == "tool_large_file_bottom" \
                else False
            return {"findings": [], "verdict": "PROCEED"}

        make_model_judge(reviewer)(cases[case_id])
        assert hidden not in seen["prompt"]
        assert seen["needs_tool"] is True
        if case_id == "tool_cross_file_scale":
            assert seen["has_config"] is True
            assert seen["context_paths"] == ("src/config.py",)
        else:
            assert seen["has_tail"] is True
            assert '"truncated": true' in seen["prompt"]


def test_auto_trigger_detection_for_context_large_and_referenced_files(
        tmp_path):
    root = tmp_path / "normal"
    (root / "src").mkdir(parents=True)
    (root / "src" / "a.py").write_text(
        "def f():\n    return 1\n", encoding="utf-8")
    normal = _request(root)
    assert needs_tool_evidence(normal) is False

    (root / "src" / "config.py").write_text("X = 1\n", encoding="utf-8")
    assert needs_tool_evidence(replace(
        normal, context_paths=("src/config.py",))) is True
    assert needs_tool_evidence(replace(
        normal, task_context="参考 src/config.py 中的配置")) is True

    large_root = tmp_path / "large"
    (large_root / "src").mkdir(parents=True)
    (large_root / "src" / "a.py").write_text(
        "x = 1\n" * 3000, encoding="utf-8")
    assert needs_tool_evidence(_request(large_root)) is True


def test_auto_reviewer_normal_request_uses_one_model_call(tmp_path):
    root = tmp_path / "root"
    (root / "src").mkdir(parents=True)
    (root / "src" / "a.py").write_text(
        "def f():\n    return 2\n", encoding="utf-8")
    prompts = []

    def call(system, user, budget):
        prompts.append(user)
        return {"text": json.dumps(REPORT, ensure_ascii=False)}

    out = make_auto_reviewer(call=call)(_request(root))
    assert out["verdict"] == "PROCEED"
    assert len(prompts) == 1
    assert "工具补充证据" not in prompts[0]


def test_auto_reviewer_prefetches_evidence_then_judges_with_model_prompt(
        tmp_path):
    root = tmp_path / "root"
    (root / "src").mkdir(parents=True)
    (root / "src" / "calc.py").write_text(
        "from src.config import FACTOR\n\n"
        "def scale(x):\n"
        "    return x * FACTOR\n",
        encoding="utf-8",
    )
    (root / "src" / "config.py").write_text(
        "FACTOR = 3\n", encoding="utf-8")
    request = replace(
        _request(root),
        changed_paths=("src/calc.py",),
        context_paths=("src/config.py",),
        task_context="任务：src/calc.py 的 scale(x) 应返回 x * 2；"
                     "FACTOR 定义在 src/config.py。",
    )
    calls = []

    def call(system, user, budget):
        calls.append((system, user))
        return {"text": json.dumps(REPORT, ensure_ascii=False)}

    out = make_auto_reviewer(call=call)(request)
    assert out["verdict"] == "PROCEED"
    assert len(calls) == 1
    assert "独立只读审查者" in calls[-1][0]
    assert "FACTOR = 3" in calls[-1][1]
    assert "工具补充证据" in calls[-1][1]


def test_auto_reviewer_prefetches_tool_suite_evidence_for_final_judge():
    cases = {case.id: case for case in build_tool_cases()}
    checks = (
        ("tool_cross_file_scale", "FACTOR = 3"),
        ("tool_large_file_bottom", "def target(a, b):"),
    )
    for case_id, needle in checks:
        seen = {}

        def call(system, user, budget):
            seen["system"] = system
            seen["user"] = user
            return {"text": json.dumps(REPORT, ensure_ascii=False)}

        make_model_judge(make_auto_reviewer(call=call))(cases[case_id])
        assert "独立只读审查者" in seen["system"]
        assert "工具补充证据" in seen["user"]
        assert needle in seen["user"]
