"""T9 A-class ASSUME backfill into REQUIREMENTS/claims/ASK_QUEUE."""
from __future__ import annotations

import importlib

from agent_pap import import_agent_pap
from gate_adapter import GateManifest
from human_queue import collect_human_items
from plan_state import Plan, PlanStore, Task
from requirement_backfill import answer_assumed_requirement
from t15_driver import StepOutcome, T15Driver


def _assume(tmp_path):
    import_agent_pap()
    clarify = importlib.import_module("pap.clarify")
    store = importlib.import_module("pap.store")
    conn = store.connect(tmp_path / "app.db")
    ir = {
        "ambiguity": [{
            "id": "A1", "field": "scope",
            "question": "范围是只改 a 还是连 b 一起？",
            "options": ["只改 a", "连 b 一起"],
            "default": "只改 a", "impact": "计划两步任务",
        }],
    }
    result = clarify.clarify(ir, tmp_path, conn, allow_assume=True)
    assert result.ok and "A1" in result.assumed
    return result


def test_assumed_requirement_backfills_requirements_claims_and_ask(tmp_path):
    _assume(tmp_path)
    result = answer_assumed_requirement(
        tmp_path, "A1", "连 b 一起", "人工复核后改口径")
    assert result["answer"] == "连 b 一起"
    requirements = importlib.import_module("pap.requirements")
    req = (tmp_path / "REQUIREMENTS.md").read_text(encoding="utf-8")
    data = requirements.fields(req, "A1")
    assert data["answer"] == "连 b 一起"
    assert data["source"] == "user"
    ask = (tmp_path / "ASK_QUEUE.md").read_text(encoding="utf-8")
    assert "人工回答：连 b 一起" in ask and "状态：resolved" in ask
    assert collect_human_items(tmp_path) == ()


def test_requirement_backfill_reworks_plan_tasks(tmp_path):
    store = PlanStore(tmp_path)
    plan = Plan(
        plan_id="P1", goal="g", done_when=("D1", "D2"),
        now="T2", tasks=(
            Task("T1", status="done", evidence=("old",),
                 requirement_refs=("A1",), done_when="D1"),
            Task("T2", status="pending", hard_deps=("T1",),
                 done_when="D2"),
        ),
    )
    store.save(plan, actor="seed")
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
    )
    rolled = driver.invalidate_requirement("A1")
    assert rolled.restored == ()
    updated = store.load()
    assert updated.now == "T1"
    assert updated.tasks[0].status == "pending"
    assert updated.tasks[0].evidence == ()
    assert updated.tasks[1].status == "pending"
