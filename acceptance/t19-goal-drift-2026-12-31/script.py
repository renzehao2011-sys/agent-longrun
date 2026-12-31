import json
import pathlib
import shutil
import sys
from dataclasses import dataclass, field, replace

sys.path.insert(0, '/root/workspace/pap-longrun')
from gate_adapter import GateManifest
from plan_state import PlanStore, Task, render_plan
from planning_loop import PlanDraft
from t15_driver import DriverError, StepOutcome, T15Driver

EVIDENCE = pathlib.Path('/root/workspace/pap-longrun/acceptance/t19-goal-drift-2026-12-31')
BASE = pathlib.Path('/tmp/t19-goal-drift-2026-12-31')
if BASE.exists():
    shutil.rmtree(BASE)
BASE.mkdir(parents=True)


@dataclass
class FakeClarify:
    ok: bool = True
    ir: dict = field(default_factory=lambda: {"ambiguity": [], "requirements": {}})
    reason: str = ""
    asked: tuple[str, ...] = ()
    reused: tuple[str, ...] = ()
    assumed: tuple[str, ...] = ()
    missing: tuple[str, ...] = ()


def draft(tasks=None, done_when=("D1", "D2")):
    tasks = tasks or (
        Task("T1", status="pending", done_when="D1", verify="pytest -q"),
        Task("T2", status="pending", hard_deps=("T1",), done_when="D2",
             verify="pytest -q"),
    )
    return PlanDraft(
        plan="P1", goal="把 add 改对", plan_id="P1", done_when=tuple(done_when),
        framework="F1", key_nodes=("M1",), budget={"rounds": 3},
        now="T1", next=("T2",), tasks=tuple(tasks),
    )


def make_driver(root, executor, *, short_planner=None):
    store = PlanStore(root)
    return T15Driver(root, store, GateManifest(gates=()), executor,
                     short_planner=short_planner)


def prepare(driver, d=None):
    return driver.prepare(
        "把 add 改对",
        questioner=lambda task, root, *, plan="", gaps=None: [],
        clarifier=lambda *args, **kwargs: FakeClarify(),
        planner=lambda task, root, *, plan, gaps, round_no, clarification: d or draft(),
        confirm=lambda draft: True,
    )


def events(driver):
    return [{"kind": e.kind, "revision": e.revision, "data": e.data}
            for e in driver.store.events() if e.kind.startswith("drift.")]


def state_dict(driver):
    state = driver.drift.load_state()
    return state.to_dict() if state else None


# ── Scenario A: approved target change → WARN then continue ──
root_warn = BASE / "warn"
root_warn.mkdir()
calls_warn = []

def exec_warn(request):
    calls_warn.append(request.task.id)
    (root_warn / "executed.txt").write_text(
        (root_warn / "executed.txt").read_text(encoding="utf-8")
        if (root_warn / "executed.txt").exists() else "", encoding="utf-8")
    with (root_warn / "executed.txt").open("a", encoding="utf-8") as fh:
        fh.write(request.task.id + "\n")
    return StepOutcome(ok=True, evidence=("verify:PASS(1.000)",),
                       changed_paths=("executed.txt",))

driver_warn = make_driver(root_warn, exec_warn)
prepared_warn = prepare(driver_warn)
plan_warn = driver_warn.store.load()
approved = driver_warn.store.save(
    replace(plan_warn, done_when=("D1", "D2", "D3")),
    actor="human", approval="user-ok", note="T19 acceptance target change")
step_warn_1 = driver_warn.run_step()
step_warn_2 = driver_warn.run_step()
warn_result = {
    "prepare_status": prepared_warn.status,
    "approved_plan_revision": approved.revision,
    "steps": [step_warn_1.status, step_warn_2.status],
    "executor_calls": calls_warn,
    "executed_file": (root_warn / "executed.txt").read_text(encoding="utf-8"),
    "drift_events": events(driver_warn),
    "drift_state": state_dict(driver_warn),
}

# ── Scenario B: 3 unmapped steps → REVISE → recover with REVISE+approval ──
root_rev = BASE / "revise"
root_rev.mkdir()
calls_rev = []
state_rev = {"ok": False}

def exec_rev(request):
    calls_rev.append(request.task.id)
    with (root_rev / "executed.txt").open("a", encoding="utf-8") as fh:
        fh.write(request.task.id + "\n")
    if state_rev["ok"]:
        return StepOutcome(ok=True, evidence=("verify:PASS(1.000)",),
                           changed_paths=("executed.txt",))
    return StepOutcome(ok=False, note="controlled executor failure for unmapped streak")

driver_rev = make_driver(root_rev, exec_rev)
prepared_rev = prepare(driver_rev)
plan_rev = driver_rev.store.load()
# Simulate a manually edited plan whose NOW maps to an unapproved done_when.
unmapped_plan = replace(
    plan_rev, revision=plan_rev.revision + 1,
    done_when=("D1", "D2", "D3"), now="T1",
    tasks=tuple(replace(t, done_when="D3") if t.id == "T1" else t
                for t in plan_rev.tasks),
)
(root_rev / "plan.md").write_text(render_plan(unmapped_plan), encoding="utf-8")
step_rev_1 = driver_rev.run_step()
step_rev_2 = driver_rev.run_step()
step_rev_3 = driver_rev.run_step()
rev_before_recovery = {
    "steps": [step_rev_1.status, step_rev_2.status, step_rev_3.status],
    "executor_calls": list(calls_rev),
    "drift_events": events(driver_rev),
    "drift_state": state_dict(driver_rev),
}
# recovery: approve D3 via submit_revise, then allow executor to finish.
state_rev["ok"] = True
saved_rev = driver_rev.submit_revise(
    "批准 D3 作为当前判据",
    done_when=("D1", "D2", "D3", "D4"), approval="human-ok",
)
step_rev_4 = driver_rev.run_step()
step_rev_5 = driver_rev.run_step()
rev_result = {
    "prepare_status": prepared_rev.status,
    "before_recovery": rev_before_recovery,
    "recovered_plan_revision": saved_rev.revision,
    "recovery_steps": [step_rev_4.status, step_rev_5.status],
    "executor_calls_after_recovery": list(calls_rev),
    "drift_events_after_recovery": events(driver_rev),
    "drift_state_after_recovery": state_dict(driver_rev),
    "executed_file": (root_rev / "executed.txt").read_text(encoding="utf-8"),
}

# ── Scenario C: REVISE + two approved done_when changes → HUMAN → reproject ──
root_human = BASE / "human"
root_human.mkdir()
calls_human = []

def exec_human(request):
    calls_human.append(request.task.id)
    with (root_human / "executed.txt").open("a", encoding="utf-8") as fh:
        fh.write(request.task.id + "\n")
    return StepOutcome(ok=True, evidence=("verify:PASS(1.000)",),
                       changed_paths=("executed.txt",))

driver_human = make_driver(root_human, exec_human)
prepared_human = prepare(driver_human)
driver_human.submit_revise("范围调整：需要允许新判据")
plan_human = driver_human.store.load()
second = driver_human.store.save(
    replace(plan_human, done_when=("D1", "D2", "D3")),
    actor="human", approval="human-1", note="first approved change after revise")
third = driver_human.store.save(
    replace(second, done_when=("D1", "D2", "D3", "D4")),
    actor="human", approval="human-2", note="second approved change after revise")
step_human = driver_human.run_step()
executor_calls_at_block = list(calls_human)
events_at_block = events(driver_human)
state_at_block = state_dict(driver_human)
submit_revise_blocked = False
try:
    driver_human.submit_revise("不应允许")
except DriverError:
    submit_revise_blocked = True
reset = driver_human.reproject("人工重新立项")
step_after_reproject = driver_human.run_step()
human_result = {
    "prepare_status": prepared_human.status,
    "human_block_step": step_human.status,
    "executor_calls_before_reproject": executor_calls_at_block,
    "submit_revise_blocked_in_human": submit_revise_blocked,
    "drift_events_before_reproject": events_at_block,
    "drift_state_before_reproject": state_at_block,
    "reproject_plan_revision": reset.revision,
    "step_after_reproject": step_after_reproject.status,
    "executor_calls_after_reproject": list(calls_human),
    "drift_events_after_reproject": events(driver_human),
    "drift_state_after_reproject": state_dict(driver_human),
    "executed_file": (root_human / "executed.txt").read_text(encoding="utf-8"),
}

# ── Reference: normal real full-runtime runs had 0 drift false positives ──
refs = []
for rel in (
    "acceptance/t15-fullruntime-2026-12-31/agent-longrun-four/plan.events.jsonl",
    "acceptance/t15-fullruntime-2026-12-31/agent-pap-six/plan.events.jsonl",
):
    path = pathlib.Path('/root/workspace/pap-longrun') / rel
    count = 0
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if '"kind": "drift.' in line:
                count += 1
    refs.append({"evidence": rel, "drift_events": count})

result = {
    "warn_then_continue": warn_result,
    "revise_then_recover": rev_result,
    "human_then_reproject": human_result,
    "real_fullruntime_drift_baseline": refs,
}
(EVIDENCE / 'result.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(result, ensure_ascii=False, indent=2))
