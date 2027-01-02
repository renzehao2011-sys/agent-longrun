"""T31-a: execution-phase clarify, need refs, and short-plan gap loop."""
from __future__ import annotations

import pathlib

from gate_adapter import GateManifest
from plan_state import PlanStore, Task
from planning_loop import PlanDraft
from t15_driver import ShortPlan, StepOutcome, T15Driver
from workflow import clarify as t9_clarify
from workflow import requirements as t9_requirements
from workflow import store as t9_store


def _repo(tmp_path: pathlib.Path) -> pathlib.Path:
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "src" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "src" / "a.py").write_text(
        "def f():\n    return 1\n", encoding="utf-8")
    (tmp_path / "tests" / "test_a.py").write_text(
        "from src.a import f\n\ndef test_f():\n    assert f() == 2\n",
        encoding="utf-8",
    )
    return tmp_path


def _add_open_a1(root: pathlib.Path) -> None:
    text = t9_requirements.add_question(
        "", "A1", field="accept",
        question="入口校验顺序？",
        options=["先校验", "先计算", t9_clarify.OTHER],
        default="先校验",
        impact="src/a.py",
    )
    (root / "REQUIREMENTS.md").write_text(text, encoding="utf-8")


def _draft(*, requirement_refs=(), title="改 src/a.py 的 f") -> PlanDraft:
    task = Task(
        "T1", title=title, status="pending",
        verify="pytest tests/test_a.py", done_when="D1",
        requirement_refs=tuple(requirement_refs),
    )
    return PlanDraft(
        plan="P1", goal="修 f", plan_id="P1", done_when=("D1",),
        framework="F1", key_nodes=("M1",), budget={"rounds": 2},
        now="T1", tasks=(task,),
    )


def _prepare(
    root: pathlib.Path,
    draft: PlanDraft,
    *,
    questioner=None,
    answerer=None,
    allow_assume: bool = False,
    executor=None,
    short_planner=None,
):
    store = PlanStore(root)
    conn = t9_store.connect(root / "app.db")
    seen = []

    def default_executor(request):
        seen.append(request)
        return StepOutcome(ok=True, evidence=("ev",))

    def default_questioner(task, root, *, plan="", gaps=None):
        return []

    driver = T15Driver(
        root, store, GateManifest(gates=()),
        executor or default_executor,
        short_planner=short_planner,
    )
    prepared = driver.prepare(
        "修 f",
        questioner=questioner or default_questioner,
        clarifier=t9_clarify.clarify,
        planner=lambda task, root, *, plan, gaps, round_no,
            clarification: draft,
        confirm=lambda draft: True,
        conn=conn,
        answerer=answerer,
        allow_assume=allow_assume,
    )
    assert prepared.status == "ready"
    return driver, store, conn, seen


def test_requirement_ref_blocks_until_execution_clarify(tmp_path):
    root = _repo(tmp_path)
    _add_open_a1(root)
    driver, store, conn, seen = _prepare(
        root, _draft(requirement_refs=("A1",)),
        answerer=lambda question: "先校验",
    )
    record = driver.run_step()
    assert record.status == "ok"
    assert len(seen) == 1
    assert seen[0].requirements["A1"]["answer"] == "先校验"
    text = (root / "REQUIREMENTS.md").read_text(encoding="utf-8")
    data = t9_requirements.fields(text, "A1")
    assert data["answer"] == "先校验"
    assert conn.execute(
        "SELECT COUNT(*) AS n FROM claims WHERE kind='answer'"
    ).fetchone()["n"] == 1
    assert any(
        event.kind == "requirements.clarified"
        for event in store.events()
    )


def test_unanswerable_requirement_blocks_execution(tmp_path):
    root = _repo(tmp_path)
    _add_open_a1(root)
    driver, store, conn, seen = _prepare(
        root, _draft(requirement_refs=("A1",)),
        answerer=None, allow_assume=False,
    )
    record = driver.run_step()
    assert record.status == "needs_clarification"
    assert "A1" in record.reason
    assert seen == []
    assert store.load().tasks[0].status == "pending"


def test_missing_requirement_anchor_blocks_execution(tmp_path):
    root = _repo(tmp_path)
    driver, store, conn, seen = _prepare(
        root, _draft(requirement_refs=("A9",)),
        answerer=lambda question: question.default,
    )
    record = driver.run_step()
    assert record.status == "needs_clarification"
    assert "A9" in record.reason
    gap = record.gap_details[0]
    assert gap.category == "requirement"
    assert gap.task_id == "T1"
    assert seen == []


def test_need_text_in_task_is_checked_as_requirement_ref(tmp_path):
    root = _repo(tmp_path)
    _add_open_a1(root)
    driver, store, conn, seen = _prepare(
        root, _draft(title="改 src/a.py 的 f；need: [A1]"),
        answerer=lambda question: "先校验",
    )
    record = driver.run_step()
    assert record.status == "ok"
    assert seen[0].requirements["A1"]["answer"] == "先校验"


def test_non_anchor_requirement_refs_are_ignored(tmp_path):
    root = _repo(tmp_path)
    driver, store, conn, seen = _prepare(
        root, _draft(requirement_refs=("问题1：改 src/a.py", "1")),
    )
    record = driver.run_step()
    assert record.status == "ok"
    assert seen[0].requirements == {}


def test_short_plan_gaps_ask_then_retry_planner(tmp_path):
    root = _repo(tmp_path)
    questioner_calls = []
    short_calls = []

    def questioner(task, root, *, plan="", gaps=None):
        questioner_calls.append((plan, tuple(gaps or ())))
        if gaps:
            return [{
                "field": "verify",
                "question": "验收要新增测试吗？",
                "options": ["新增", "沿用"],
                "default": "沿用",
                "impact": "tests/test_a.py",
            }]
        return []

    def short_planner(request):
        short_calls.append(request)
        if len(short_calls) == 1:
            return ShortPlan(gaps=("验收要新增测试吗？",))
        return ShortPlan(
            tasks=(Task(
                "T2", title="改 src/a.py 的 g",
                verify="pytest tests/test_a.py", done_when="D1",
            ),),
            big_step="S2", now="T2",
        )

    driver, store, conn, _ = _prepare(
        root, _draft(), questioner=questioner,
        answerer=lambda question: "沿用",
        short_planner=short_planner,
    )
    assert driver.run_step().status == "ok"
    outcome = driver.replan(reason="test")
    assert outcome.status == "ready"
    assert len(short_calls) == 2
    assert questioner_calls[-1][1] == ("验收要新增测试吗？",)
    assert "沿用" in short_calls[1].requirements_text
    assert "A1" in (root / "REQUIREMENTS.md").read_text(encoding="utf-8")
    plan = store.load()
    assert [task.id for task in plan.tasks] == ["T1", "T2"]
    assert plan.big_step == "S2" and plan.now == "T2"
    assert any(event.kind == "replan.clarified" for event in store.events())
