"""T15 driver: prepared plan -> evidence/gate -> completion and next NOW."""
from __future__ import annotations

from dataclasses import dataclass, field

from gate_adapter import Gate, GateManifest
from plan_state import PlanStore, Task
from planning_loop import PlanDraft
from t15_driver import StepOutcome, T15Driver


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


def _draft() -> PlanDraft:
    return PlanDraft(
        plan="P1", goal="把 add 改对", plan_id="P1",
        done_when=("D1", "D2"), framework="F1", key_nodes=("M1",),
        budget={"rounds": 3}, now="T1", next=("T2",),
        tasks=(
            Task("T1", status="pending", done_when="D1",
                 verify="pytest -q"),
            Task("T2", status="pending", hard_deps=("T1",), done_when="D2",
                 verify="pytest -q"),
        ),
    )


def _prepare(driver, *, confirm=True):
    return driver.prepare(
        "把 add 改对",
        questioner=lambda task, root, *, plan="", gaps=None: [],
        clarifier=lambda *args, **kwargs: FakeClarify(),
        planner=lambda task, root, *, plan, gaps, round_no, clarification: _draft(),
        confirm=lambda draft: confirm,
    )


def test_prepare_then_two_steps_complete(tmp_path):
    store = PlanStore(tmp_path)
    seen = []

    def executor(request):
        seen.append((request.task.id, request.plan.revision,
                     request.window["now"]))
        return StepOutcome(
            ok=True, evidence=(f"test:{request.task.id}",),
            changed_paths=("src/a.py",),
        )

    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()), executor)
    prepared = _prepare(driver)
    assert prepared.status == "ready"
    assert prepared.plan.revision == 1
    assert store.exists()
    assert store.load().now == "T1"

    result = driver.run(max_steps=2)
    assert result.status == "completed"
    assert [record.status for record in result.steps] == ["ok", "ok"]
    assert [request[0] for request in seen] == ["T1", "T2"]
    final = store.load()
    assert all(task.status == "done" for task in final.tasks)
    assert final.now == ""
    assert final.tasks[0].evidence == ("test:T1",)


def test_gate_failure_leaves_task_active(tmp_path):
    store = PlanStore(tmp_path)
    manifest = GateManifest(gates=(
        Gate("fail", ("python3", "-c", "import sys; sys.exit(2)"),
             scope=("src/**",)),
    ))
    driver = T15Driver(
        tmp_path, store, manifest,
        lambda request: StepOutcome(
            ok=True, evidence=("ev",), changed_paths=("src/a.py",)),
    )
    assert _prepare(driver).status == "ready"
    record = driver.run_step()
    assert record.status == "gate_failed"
    plan = store.load()
    assert plan.now == "T1"
    assert plan.tasks[0].status == "active"
    assert not plan.tasks[0].evidence


def test_executor_without_evidence_is_not_done(tmp_path):
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True),
    )
    assert _prepare(driver).status == "ready"
    record = driver.run_step()
    assert record.status == "failed"
    assert "evidence" in record.reason
    assert store.load().tasks[0].status == "active"


def test_rejected_plan_is_not_saved(tmp_path):
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
    )
    outcome = _prepare(driver, confirm=False)
    assert outcome.status == "rejected"
    assert not store.exists()
