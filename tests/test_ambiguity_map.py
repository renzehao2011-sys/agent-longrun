from plan_state import Plan
from ambiguity import (
    STEP_REASON_TYPES,
    step_reason_type,
)
from planning_loop import PlanningResult
from t15_driver import (
    PrepareOutcome,
    ReplanOutcome,
    RunResult,
    StepRecord,
)


def _plan():
    return Plan(plan_id="P1", goal="g", done_when=("D1",))


def test_all_t15_stop_statuses_have_stable_reason_type():
    for status, reason_type in STEP_REASON_TYPES.items():
        if status == "ok":
            assert reason_type == ""
        else:
            assert reason_type
    assert step_reason_type("needs_clarification") == "requirements_unclear"
    assert step_reason_type("unknown_stop") == "unknown_stop"
    assert step_reason_type("needs_clarification", "explicit") == "explicit"


def test_stop_records_populate_reason_type_without_breaking_positional_args():
    plan = _plan()
    step = StepRecord("needs_clarification", plan, "T1")
    assert step.reason_type == "requirements_unclear"
    blocked = StepRecord("review_blocked", plan, reason_type="custom_type")
    assert blocked.reason_type == "custom_type"
    replan = ReplanOutcome("needs_clarification", plan)
    assert replan.reason_type == "midplan_clarification"
    assert ReplanOutcome("completed", plan).reason_type == "goal_complete"
    assert StepRecord("ok", plan).reason_type == ""
    assert RunResult("needs_replan", plan).reason_type == "midplan_needed"


def test_planning_and_prepare_outcomes_expose_reason_type():
    assert PlanningResult("blocked").reason_type == "planning_blocked"
    assert PlanningResult(
        "rejected", reason_type="plan_not_confirmed",
    ).reason_type == "plan_not_confirmed"
    assert PrepareOutcome("ready").reason_type == ""
    assert PrepareOutcome("blocked").reason_type == "planning_blocked"
