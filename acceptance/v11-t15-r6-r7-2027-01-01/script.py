"""Controlled T15Driver evidence for V11-T15-R6/R7 (no real model calls)."""
from __future__ import annotations

import json
import pathlib
import shutil
import sys
from dataclasses import dataclass, field, replace

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from checkpoint_review import ReviewTriggerInput, review_triggers
from decision_gate import DecisionRecord, Option
from gate_adapter import GateManifest
from plan_state import PlanStore, Task
from planning_loop import PlanDraft
from t15_driver import StepOutcome, T15Driver

EVIDENCE = pathlib.Path(__file__).resolve().parent
BASE = pathlib.Path("/tmp/v11-t15-r6-r7-2027-01-01")
if BASE.exists():
    shutil.rmtree(BASE)
BASE.mkdir(parents=True)


@dataclass
class FakeClarify:
    ok: bool = True
    ir: dict = field(default_factory=lambda: {
        "ambiguity": [], "requirements": {}})
    reason: str = ""
    asked: tuple[str, ...] = ()
    reused: tuple[str, ...] = ()
    assumed: tuple[str, ...] = ()
    missing: tuple[str, ...] = ()


def draft(*, budget=None):
    return PlanDraft(
        plan="P1", goal="把 add 改对", plan_id="P1",
        done_when=("D1", "D2"), framework="F1", key_nodes=("M1",),
        budget={"rounds": 3} if budget is None else budget,
        now="T1", next=("T2",),
        tasks=(
            Task("T1", status="pending", done_when="D1",
                 verify="pytest -q"),
            Task("T2", status="pending", hard_deps=("T1",), done_when="D2",
                 verify="pytest -q"),
        ),
    )


def prepare(driver, plan_draft=None):
    return driver.prepare(
        "把 add 改对",
        questioner=lambda task, root, *, plan="", gaps=None: [],
        clarifier=lambda *args, **kwargs: FakeClarify(),
        planner=lambda task, root, *, plan, gaps, round_no, clarification: (
            plan_draft or draft()),
        confirm=lambda draft: True,
    )


def decision(decision_id="D1"):
    return DecisionRecord(
        id=decision_id,
        title=f"决策 {decision_id}",
        question="选 A 还是 B？",
        options=(Option("A", "A 路径"), Option("B", "B 路径")),
        recommendation="A",
        impact="medium",
        assumption="按 A 继续",
    )


def review_report(request):
    return {
        "protocol": "checkpoint-review-v1",
        "review_id": request.review_id,
        "reviewer": {
            "model": "stub", "session": "controlled", "readonly": True},
        "node": {
            "id": request.node_id,
            "kind": request.node_kind,
            "plan_revision": request.plan_revision,
        },
        "gate": {"status": "pass", "evidence_refs": ["gate:1"]},
        "artifacts": [{
            "path": "src/a.py", "content_hash": "sha256:controlled"}],
        "findings": [],
        "preserve": [],
        "assumption_check": [],
        "not_reviewed": [],
        "unverified": [],
        "human_required": False,
        "verdict": "PROCEED",
        "summary": "controlled review",
    }


def request_summary(request):
    return {
        "node_id": request.node_id,
        "node_kind": request.node_kind,
        "layer": request.layer,
        "trigger": request.trigger,
        "gate_passed": request.gate.passed,
    }


def package_summary(package):
    return {
        "kind": package.trigger.kind,
        "reason": package.trigger.reason,
        "decision_ids": list(package.trigger.decision_ids),
        "pending_not_due": list(package.trigger.pending_not_due),
        "decisions": [item.id for item in package.decisions],
    }


def decision_events(driver):
    return [
        {"kind": event.kind, "data": event.data}
        for event in driver.store.events()
        if event.kind.startswith("decision.")
    ]


def executor_for(root, *, with_decision=False):
    calls = []

    def execute(request):
        calls.append(request.task.id)
        with (root / "executed.txt").open("a", encoding="utf-8") as handle:
            handle.write(request.task.id + "\n")
        decisions = (
            (decision(),)
            if with_decision and request.task.id == "T1" else ()
        )
        return StepOutcome(
            ok=True, evidence=("verify:PASS(1.000)",),
            changed_paths=("executed.txt",), decisions=decisions,
        )

    return execute, calls


scope = {
    "review_trigger_fields": sorted(ReviewTriggerInput.__dataclass_fields__),
    "marked_done": list(review_triggers(
        ReviewTriggerInput(marked_done=True))),
    "milestone_done": list(review_triggers(
        ReviewTriggerInput(milestone_done=True))),
    "empty": list(review_triggers(ReviewTriggerInput())),
}

# ── R6: every_step review triggers at marked_done ──
root_every = BASE / "r6-every-step"
root_every.mkdir()
requests_every = []
execute_every, calls_every = executor_for(root_every)
driver_every = T15Driver(
    root_every, PlanStore(root_every), GateManifest(gates=()), execute_every,
    reviewer=lambda request: requests_every.append(
        request_summary(request)) or review_report(request),
)
prepared_every = prepare(driver_every)
steps_every = [driver_every.run_step().status for _ in range(2)]
r6_every = {
    "prepare_status": prepared_every.status,
    "steps": steps_every,
    "executor_calls": calls_every,
    "review_requests": requests_every,
    "review_files": len(list((root_every / "reviews").glob("*.json"))),
    "executed_file": (root_every / "executed.txt").read_text(
        encoding="utf-8"),
}

# ── R6: milestone mode waits for the whole window ──
root_milestone = BASE / "r6-milestone"
root_milestone.mkdir()
requests_milestone = []
execute_milestone, calls_milestone = executor_for(root_milestone)
driver_milestone = T15Driver(
    root_milestone, PlanStore(root_milestone), GateManifest(gates=()),
    execute_milestone,
    reviewer=lambda request: requests_milestone.append(
        request_summary(request)) or review_report(request),
    review_mode="milestone",
)
prepared_milestone = prepare(driver_milestone)
first_milestone = driver_milestone.run_step()
requests_after_first = list(requests_milestone)
second_milestone = driver_milestone.run_step()
r6_milestone = {
    "prepare_status": prepared_milestone.status,
    "first_step": first_milestone.status,
    "review_requests_after_first_step": requests_after_first,
    "second_step": second_milestone.status,
    "executor_calls": calls_milestone,
    "review_requests_after_second_step": requests_milestone,
    "review_files": len(
        list((root_milestone / "reviews").glob("*.json"))),
}

# ── R6: no reviewer configured -> no O4 review ──
root_none = BASE / "r6-no-reviewer"
root_none.mkdir()
execute_none, calls_none = executor_for(root_none)
driver_none = T15Driver(
    root_none, PlanStore(root_none), GateManifest(gates=()), execute_none,
)
prepared_none = prepare(driver_none)
steps_none = [driver_none.run_step().status for _ in range(2)]
r6_none = {
    "prepare_status": prepared_none.status,
    "steps": steps_none,
    "executor_calls": calls_none,
    "reviews_dir_exists": (root_none / "reviews").exists(),
}

# ── R7: milestone_done reaches progress without packing open decisions ──
root_milestone_progress = BASE / "r7-milestone"
root_milestone_progress.mkdir()
packages_milestone = []
execute_milestone_progress, calls_milestone_progress = executor_for(
    root_milestone_progress, with_decision=True)
driver_milestone_progress = T15Driver(
    root_milestone_progress, PlanStore(root_milestone_progress),
    GateManifest(gates=()), execute_milestone_progress,
    decision_reviewer=lambda package: packages_milestone.append(
        package_summary(package)) or {},
)
prepared_mp = prepare(driver_milestone_progress)
step_mp_1 = driver_milestone_progress.run_step()
packages_after_mp_1 = list(packages_milestone)
step_mp_2 = driver_milestone_progress.run_step()
step_mp_3 = driver_milestone_progress.run_step()
r7_milestone = {
    "prepare_status": prepared_mp.status,
    "first_step": step_mp_1.status,
    "packages_after_first_step": packages_after_mp_1,
    "second_step": step_mp_2.status,
    "packages": packages_milestone,
    "third_step": step_mp_3.status,
    "packages_after_third_step": packages_milestone,
    "executor_calls": calls_milestone_progress,
    "open_decision_status": [
        {"id": item.id, "status": item.status}
        for item in driver_milestone_progress.decision_queue.records
    ],
    "decision_events": decision_events(driver_milestone_progress),
}

# ── R7: budget_exhausted triggers progress once, then stops ──
root_budget = BASE / "r7-budget"
root_budget.mkdir()
packages_budget = []
execute_budget, calls_budget = executor_for(
    root_budget, with_decision=True)
driver_budget = T15Driver(
    root_budget, PlanStore(root_budget), GateManifest(gates=()),
    execute_budget,
    decision_reviewer=lambda package: packages_budget.append(
        package_summary(package)) or {},
)
prepared_budget = prepare(
    driver_budget, draft(budget={"rounds": 1}))
step_budget_1 = driver_budget.run_step()
packages_after_budget_1 = list(packages_budget)
step_budget_2 = driver_budget.run_step()
r7_budget = {
    "prepare_status": prepared_budget.status,
    "first_step": step_budget_1.status,
    "packages_after_first_step": packages_after_budget_1,
    "second_step": step_budget_2.status,
    "second_step_reason": step_budget_2.reason,
    "packages": packages_budget,
    "executor_calls": calls_budget,
    "open_decision_status": [
        {"id": item.id, "status": item.status}
        for item in driver_budget.decision_queue.records
    ],
    "decision_events": decision_events(driver_budget),
}

result = {
    "mode": "controlled T15Driver stubs; no real model calls",
    "r6_api_scope": scope,
    "r6_every_step": r6_every,
    "r6_milestone": r6_milestone,
    "r6_no_reviewer": r6_none,
    "r7_milestone_done_progress": r7_milestone,
    "r7_budget_exhausted_progress": r7_budget,
}
(EVIDENCE / "result.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
print(json.dumps(result, ensure_ascii=False, indent=2))
