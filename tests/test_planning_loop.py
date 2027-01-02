"""T15 initial planning loop: ask -> clarify -> plan -> gap check -> confirm."""
from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from planning_loop import PlanDraft, run_initial_planning
from plan_state import Task


@dataclass
class FakeClarify:
    ok: bool = True
    ir: dict = field(default_factory=lambda: {"ambiguity": []})
    reason: str = ""
    asked: tuple[str, ...] = ()
    reused: tuple[str, ...] = ()
    assumed: tuple[str, ...] = ()
    missing: tuple[str, ...] = ()


def _question(field_name: str = "accept") -> dict:
    return {
        "field": field_name,
        "question": "输入校验要先于计算吗？",
        "options": ["先校验", "先计算"],
        "default": "先校验",
        "impact": "入口顺序",
    }


def _run(tmp_path, planner, *, questioner=None, confirm=None, max_rounds=3):
    questioner_calls = []
    clarify_calls = []
    planner_calls = []
    confirmed = []

    def default_questioner(task, root, *, plan="", gaps=None):
        questioner_calls.append((plan, tuple(gaps or ())))
        return [_question("accept" if not gaps else "verify")]

    def clarifier(ir, root, conn, *, answerer=None, allow_assume=False,
                  max_questions=None):
        clarify_calls.append({
            "ambiguity": ir["ambiguity"], "allow_assume": allow_assume,
            "max_questions": max_questions, "answerer": answerer,
        })
        return FakeClarify(asked=("A1",), ir={
            "requirements": {"A1": "先校验"}, "ambiguity": []})

    def wrapped_planner(task, root, *, plan, gaps, round_no, clarification):
        planner_calls.append((plan, tuple(gaps), round_no))
        return planner(task, root, plan=plan, gaps=gaps,
                       round_no=round_no, clarification=clarification)

    def default_confirm(draft):
        confirmed.append(draft)
        return True

    result = run_initial_planning(
        "给 add 加校验", tmp_path, None,
        questioner=questioner or default_questioner,
        clarifier=clarifier,
        planner=wrapped_planner,
        confirm=confirm or default_confirm,
        max_rounds=max_rounds,
        max_questions=4,
        allow_assume=True,
    )
    return result, questioner_calls, clarify_calls, planner_calls, confirmed


def test_plan_gap_check_reasks_and_requires_confirmation(tmp_path):
    def planner(task, root, *, plan, gaps, round_no, clarification):
        if round_no == 1:
            return PlanDraft(
                plan="P1", gaps=("负数输入验收方式未定",),
                framework="F1", key_nodes=("M1",), done_when=("t1",),
            )
        assert gaps == ("负数输入验收方式未定",)
        assert plan == "P1"
        return PlanDraft(
            plan="P2", framework="F2", key_nodes=("M1", "M2"),
            done_when=("t1", "t2"), budget={"rounds": 4},
        )

    result, qcalls, ccalls, pcalls, confirmed = _run(tmp_path, planner)
    assert result.status == "ready" and result.plan.plan == "P2"
    assert len(result.rounds) == 2
    assert qcalls == [("", ()), ("P1", ("负数输入验收方式未定",))]
    assert pcalls == [("", (), 1), ("P1", ("负数输入验收方式未定",), 2)]
    assert len(ccalls) == 2
    assert ccalls[0]["max_questions"] == 4
    assert ccalls[0]["allow_assume"] is True
    assert confirmed[0].key_nodes == ("M1", "M2")
    assert confirmed[0].budget == {"rounds": 4}
    assert result.rounds[0].asked == ("A1",)


def test_gaps_after_max_rounds_blocks_without_confirmation(tmp_path):
    def planner(*args, **kwargs):
        return PlanDraft(plan="P", gaps=("still missing",))

    result, qcalls, _, _, confirmed = _run(
        tmp_path, planner, max_rounds=2)
    assert result.status == "blocked" and result.plan is None
    assert not confirmed and len(qcalls) == 2
    assert "gaps remain" in result.reason


def test_user_rejection_returns_rejected_not_ready(tmp_path):
    def planner(*args, **kwargs):
        return PlanDraft(plan="P", framework="F", key_nodes=("M1",))

    result, _, _, _, confirmed = _run(
        tmp_path, planner, confirm=lambda draft: False)
    assert result.status == "rejected"
    assert result.plan.plan == "P"
    assert len(confirmed) == 0


def test_clarify_failure_blocks_before_planner(tmp_path):
    questioner = lambda task, root, *, plan="", gaps=None: [_question()]
    planner_calls = []

    def clarifier(*args, **kwargs):
        return FakeClarify(ok=False, reason="invalid-ambiguity")

    result = run_initial_planning(
        "x", tmp_path, None,
        questioner=questioner,
        clarifier=clarifier,
        planner=lambda *a, **k: planner_calls.append(1) or PlanDraft(plan="P"),
        confirm=lambda draft: True,
    )
    assert result.status == "blocked"
    assert result.reason == "invalid-ambiguity"
    assert not planner_calls


def test_empty_plan_is_not_confirmable(tmp_path):
    result, _, _, _, confirmed = _run(
        tmp_path, lambda *a, **k: PlanDraft(plan="   "))
    assert result.status == "blocked"
    assert not confirmed


def test_max_rounds_must_be_positive(tmp_path):
    with pytest.raises(ValueError, match="max_rounds"):
        run_initial_planning(
            "x", tmp_path, None,
            questioner=lambda *a, **k: [],
            clarifier=lambda *a, **k: FakeClarify(),
            planner=lambda *a, **k: PlanDraft(plan="P"),
            confirm=lambda draft: True,
            max_rounds=0,
        )


def test_structured_context_is_passed_to_questioner_and_planner(tmp_path):
    seen_questions = []
    seen_plans = []

    def questioner(task, root, *, plan="", gaps=None, context=None):
        seen_questions.append(dict(context or {}))
        return []

    def planner(task, root, *, plan, gaps, round_no, clarification,
                context=None):
        seen_plans.append(dict(context or {}))
        if round_no == 1:
            return PlanDraft(
                plan="P1", framework="F1", key_nodes=("M1",),
                key_node_specs=(),
                gaps=("still missing",),
                tasks=(Task("T1", title="t1", done_when="D1"),),
            )
        return PlanDraft(
            plan="P2", framework="F2", key_nodes=("M1", "M2"),
            done_when=("D1",),
        )

    result = run_initial_planning(
        "x", tmp_path, None,
        questioner=questioner,
        clarifier=lambda *a, **k: FakeClarify(),
        planner=planner,
        confirm=lambda draft: True,
        max_rounds=2,
    )
    assert result.status == "ready"
    assert seen_questions[0]["framework"] == ""
    assert seen_questions[1]["framework"] == "F1"
    assert seen_questions[1]["tasks"][0]["id"] == "T1"
    assert seen_questions[1]["gaps"] == ["still missing"]
    assert seen_plans[1]["framework"] == "F1"
    assert seen_plans[1]["tasks"][0]["id"] == "T1"


def test_total_question_budget_blocks_before_extra_questions(tmp_path):
    clarifier_calls = []
    result = run_initial_planning(
        "x", tmp_path, None,
        questioner=lambda *a, **k: [_question(), _question("verify")],
        clarifier=lambda *a, **k: (
            clarifier_calls.append(1) or FakeClarify()),
        planner=lambda *a, **k: PlanDraft(plan="P"),
        confirm=lambda draft: True,
        max_total_questions=1,
    )
    assert result.status == "blocked"
    assert result.reason_type == "question_budget"
    assert "question budget" in result.reason
    assert not clarifier_calls


def test_total_question_budget_counts_unique_questions_only(tmp_path):
    q = _question()

    def questioner(task, root, *, plan="", gaps=None, context=None):
        return [dict(q), dict(q)]

    result = run_initial_planning(
        "x", tmp_path, None,
        questioner=questioner,
        clarifier=lambda *a, **k: FakeClarify(
            asked=("A1",),
            ir={"requirements": {"A1": "先校验"}, "ambiguity": []},
        ),
        planner=lambda *a, **k: PlanDraft(
            plan="P", done_when=("D1",), framework="F"),
        confirm=lambda draft: True,
        max_rounds=1,
        max_total_questions=1,
    )
    assert result.status == "ready"
