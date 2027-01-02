"""Model-backed initial/short planner adapters (stub model calls)."""
from __future__ import annotations

import json
import pathlib
from types import SimpleNamespace

import pytest

from planner_adapter import (
    PlannerOutputError,
    build_initial_prompt,
    build_short_prompt,
    make_initial_planner,
    make_short_planner,
    parse_initial_plan,
    parse_short_plan,
)
from plan_state import Plan, Task, project_window
from t15_driver import ShortPlanRequest


PLAN = {
    "plan_id": "P1", "goal": "把 add 改对",
    "done_when": ["D1"], "constraints": ["system 不改"],
    "budget": {"rounds": 3}, "big_step": "S1", "now": "T1",
    "next": [], "blocked": [], "parked": [],
    "tasks": [{
        "id": "T1", "title": "改 src/a.py 的 add", "status": "pending",
        "hard_deps": [], "soft_deps": [], "verify": "tests/test_a.py",
        "evidence": [], "requirement_refs": ["A1"], "done_when": "D1",
    }],
    "framework": "先改入口再补测试", "key_nodes": ["M1"],
    "gaps": [], "plan": "用户确认的计划",
}

SHORT = {
    "tasks": [{
        "id": "T2", "title": "补负数测试", "status": "pending",
        "hard_deps": ["T1"], "soft_deps": [], "done_when": "D2",
    }],
    "big_step": "S2", "now": "T2", "next": [], "blocked": [],
    "parked": [], "gaps": [],
}


def test_initial_planner_parses_and_sends_requirements(tmp_path):
    seen = {}

    def call(system, user, budget):
        seen.update(system=system, user=user, budget=budget)
        return {"text": json.dumps({"framework": PLAN["framework"], **PLAN},
                                   ensure_ascii=False)}

    planner = make_initial_planner(call=call)
    draft = planner(
        "把 add 改对", tmp_path, plan="", gaps=("缺验收",), round_no=2,
        clarification=SimpleNamespace(requirements_text="## A1\n先校验"),
    )
    assert draft.plan_id == "P1" and draft.goal == "把 add 改对"
    assert draft.tasks[0].id == "T1"
    assert draft.tasks[0].requirement_refs == ("A1",)
    assert "先校验" in seen["user"] and "缺验收" in seen["user"]
    assert "JSON" in seen["system"] or "json" in seen["system"]


def test_initial_planner_rejects_bad_output():
    with pytest.raises(PlannerOutputError):
        parse_initial_plan("not json")
    with pytest.raises(PlannerOutputError, match="missing id"):
        parse_initial_plan(json.dumps({
            "goal": "g", "done_when": ["D1"],
            "tasks": [{"title": "缺 id"}],
        }))
    with pytest.raises(PlannerOutputError):
        make_initial_planner(
            call=lambda *a: {"text": "no json"})( 
                "x", ".", plan="", gaps=(), round_no=1,
                clarification=SimpleNamespace(requirements_text=""))


def test_short_planner_returns_new_tasks_and_gaps():
    request = ShortPlanRequest(
        root=pathlib.Path("."),
        plan=Plan(plan_id="P1", goal="g", done_when=("D1", "D2"),
                  tasks=(Task("T1", done_when="D1"),)),
        window={"now": "", "goal": "g"},
        reason="window_exhausted",
    )
    short = make_short_planner(
        call=lambda *a: {"text": json.dumps(SHORT, ensure_ascii=False)})(request)
    assert [task.id for task in short.tasks] == ["T2"]
    assert short.gaps == ()
    empty = parse_short_plan('{"tasks":[],"gaps":["缺信息"]}')
    assert empty.tasks == () and empty.gaps == ("缺信息",)


def test_planner_filters_non_anchor_requirement_refs():
    text = json.dumps({
        "plan": "P",
        "tasks": [{
            "id": "T1", "title": "t", "done_when": "D1",
            "requirement_refs": ["A1", "问题1：改 src/a.py", "1", "A1"],
        }],
    })
    draft = parse_initial_plan(text)
    assert draft.tasks[0].requirement_refs == ("A1",)


def test_short_planner_prompt_shows_completed_tasks_and_exact_done_when_rule():
    seen = {}
    request = ShortPlanRequest(
        root=pathlib.Path("."),
        plan=Plan(
            plan_id="P1", goal="g", done_when=("D1", "D2"),
            tasks=(Task("T1", status="done", done_when="D1",
                        evidence=("ev",)),),
        ),
        window={"now": "", "done_when": ["D1", "D2"]},
        reason="window_exhausted",
    )

    def call(system, user, budget):
        seen["user"] = user
        return {"text": json.dumps({"tasks": []})}

    make_short_planner(call=call)(request)
    assert "全部任务状态与证据" in seen["user"]
    assert "T1 [done]" in seen["user"]
    assert "逐字复制" in seen["user"]
    assert "tasks=[]" in seen["user"]


def test_short_prompt_uses_window_summary_and_caps_history(tmp_path):
    tasks = [
        Task("T1", status="done", done_when="D1", evidence=("OLD-EVIDENCE",)),
        Task("T2", status="done", done_when="D1", evidence=("OLD-EVIDENCE",)),
        Task("T3", status="pending", done_when="D1",
             evidence=("RECENT-EVIDENCE",)),
    ]
    tasks.extend(
        Task(f"T{i}", status="pending", done_when="D1")
        for i in range(4, 46)
    )
    plan = Plan(
        plan_id="P1", goal="g", done_when=("D1",),
        now="T3", tasks=tuple(tasks),
    )
    prompt = build_short_prompt(ShortPlanRequest(
        root=tmp_path, plan=plan, window=project_window(plan),
        reason="window_exhausted",
    ))
    assert "RECENT-EVIDENCE" in prompt
    assert "OLD-EVIDENCE" not in prompt
    assert "窗口外任务摘要" in prompt
    assert "T1 [done]" in prompt
    assert "其余" in prompt and "任务省略" in prompt


def test_initial_planner_retries_one_bad_json(tmp_path):
    calls = []

    def call(system, user, budget):
        calls.append(1)
        if len(calls) == 1:
            return {"text": "not json"}
        return {"text": json.dumps(PLAN, ensure_ascii=False)}

    draft = make_initial_planner(call=call)(
        "x", tmp_path, plan="", gaps=(), round_no=1,
        clarification=SimpleNamespace(requirements_text=""))
    assert draft.plan_id == "P1"
    assert len(calls) == 2


def test_initial_plan_requires_budget_rounds_cover_tasks():
    raw = json.loads(json.dumps(PLAN))
    raw["tasks"].append({
        "id": "T2", "title": "改 src/b.py 的 mul", "status": "pending",
        "done_when": "D1",
    })
    raw["budget"]["rounds"] = 1
    with pytest.raises(PlannerOutputError, match="budget.rounds"):
        parse_initial_plan(json.dumps(raw, ensure_ascii=False))
    raw["budget"]["rounds"] = 2
    draft = parse_initial_plan(json.dumps(raw, ensure_ascii=False))
    assert draft.budget["rounds"] == 2


def test_initial_planner_retries_budget_mismatch_with_feedback(tmp_path):
    bad = json.loads(json.dumps(PLAN))
    bad["tasks"].append({
        "id": "T2", "title": "改 src/b.py 的 mul", "status": "pending",
        "done_when": "D1",
    })
    bad["budget"]["rounds"] = 1
    users = []

    def call(system, user, budget):
        users.append(user)
        payload = bad if len(users) == 1 else PLAN
        return {"text": json.dumps(payload, ensure_ascii=False)}

    draft = make_initial_planner(call=call)(
        "x", tmp_path, plan="", gaps=(), round_no=1,
        clarification=SimpleNamespace(requirements_text=""))
    assert draft.plan_id == "P1"
    assert len(users) == 2
    assert "budget.rounds" in users[0]
    assert "上次输出问题" in users[1]
    assert "budget.rounds=1" in users[1]


def test_planner_rejects_next_over_two():
    raw = json.loads(json.dumps(PLAN))
    raw["next"] = ["T2", "T3", "T4"]
    with pytest.raises(PlannerOutputError, match="next 最多 2 个"):
        parse_initial_plan(json.dumps(raw, ensure_ascii=False))
    raw["next"] = ["T2", "T3"]
    draft = parse_initial_plan(json.dumps(raw, ensure_ascii=False))
    assert draft.next == ("T2", "T3")
    short = {
        "tasks": [], "big_step": "S2", "now": "T2",
        "next": ["T2", "T3", "T4"], "blocked": [], "parked": [],
        "gaps": [],
    }
    with pytest.raises(PlannerOutputError, match="next 最多 2 个"):
        parse_short_plan(json.dumps(short, ensure_ascii=False))


def test_planner_prompts_avoid_validation_only_done_when(tmp_path):
    initial = build_initial_prompt(
        "x", tmp_path, plan="", gaps=(), round_no=1,
        requirements_text="")
    assert "next 最多 2 个" in initial
    assert "不要另列成 done_when" in initial
    request = ShortPlanRequest(
        root=tmp_path,
        plan=Plan(plan_id="P1", goal="g", done_when=("D1",),
                  tasks=(Task("T1", done_when="D1"),)),
        window={"now": "", "goal": "g"},
        reason="window_exhausted",
    )
    short = build_short_prompt(request)
    assert "next 最多 2 个" in short
    assert "纯验证项" in short


def test_initial_prompt_includes_structured_context(tmp_path):
    prompt = build_initial_prompt(
        "x", tmp_path, plan="P1", gaps=("g1",), round_no=2,
        requirements_text="",
        context={
            "framework": "F1",
            "key_nodes": [{"id": "K1"}],
            "tasks": [{"id": "T1"}],
            "gaps": ["g1"],
        },
    )
    assert "结构化规划上下文" in prompt
    assert '"framework": "F1"' in prompt
    assert '"id": "T1"' in prompt


def test_planner_parses_structured_gap_details():
    payload = {
        "plan": "P", "plan_id": "P1", "goal": "g",
        "done_when": ["D1"], "framework": "F",
        "tasks": [{
            "id": "T1", "title": "t", "done_when": "D1",
        }],
        "gap_details": [{
            "text": "验收是否要求负数？",
            "category": "acceptance",
            "key_node_ref": "K1",
            "acceptance": "D1",
            "task_id": "T1",
        }],
    }
    draft = parse_initial_plan(json.dumps(payload))
    assert draft.gaps == ("验收是否要求负数？",)
    gap = draft.gap_details[0]
    assert gap.category == "acceptance"
    assert gap.key_node_ref == "K1"
    assert gap.acceptance == "D1"
    short = parse_short_plan(json.dumps({
        "tasks": [], "gaps": [],
        "gap_details": [{"text": "缺验收", "category": "acceptance"}],
    }))
    assert short.gaps == ("缺验收",)
    assert short.gap_details[0].category == "acceptance"


def test_short_planner_retries_one_bad_json(tmp_path):
    calls = []
    request = ShortPlanRequest(
        root=tmp_path,
        plan=Plan(plan_id="P1", goal="g", done_when=("D1",),
                  tasks=(Task("T1", done_when="D1"),)),
        window={"now": "", "goal": "g"}, reason="window_exhausted",
    )

    def call(system, user, budget):
        calls.append(1)
        if len(calls) == 1:
            return {"text": "bad"}
        return {"text": json.dumps({"tasks": []})}

    short = make_short_planner(call=call)(request)
    assert short.tasks == ()
    assert len(calls) == 2
