"""T31-b1/b4: T7 context/pressure/historian wired into execution."""
from __future__ import annotations

import json
import pathlib

from core.context_bridge import ContextBridge
from core.executor import make_step_executor
from core.protocol import build_response
from gate_adapter import GateManifest
from plan_state import Plan, PlanStore, Task
from planning_loop import PlanDraft
from t15_driver import StepOutcome, StepRequest, T15Driver
from t15_runtime import build_t15_runtime
from workflow import store as t9_store
from workflow.context import ContextArchive


GOOD_HISTORIAN = json.dumps({
    "summary": {
        "p1": "full summary",
        "p2": "core summary",
        "p3": "state summary",
        "p4": "gist summary",
    },
    "importance": 60,
    "facts": [{"category": "CONSTRAINTS", "content": "keep tests untouched"}],
    "events": ["observed src/a.py"],
}, ensure_ascii=False)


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


def test_bridge_budget_pressure_and_pointer_expansion():
    archive = ContextArchive(protected_tokens=0)
    bridge = ContextBridge(
        archive, context_budget=20, context_window=1000,
        now_ms=lambda: 1000,
    )
    bridge.observe("src/a.py", "A" * 80)
    bridge.observe("src/b.py", "B" * 80)
    first = bridge.begin_turn()
    assert first["entries"][0]["tag"] == "§E2§"
    assert first["omitted"] == ["§E1§"]
    assert first["pressure"]["band"] == "defer"

    bridge.record_usage(700)
    second = bridge.begin_turn()
    assert second["pressure"]["band"] == "execute"
    assert bridge.pressure_bands == ["defer", "execute"]

    assert bridge.expand_pointer("§E1§") is True
    third = bridge.begin_turn()
    tags = {entry["tag"] for entry in third.get("entries", [])}
    assert "§E1§" in tags


def test_historian_auto_compaction_and_fail_closed():
    calls = []

    def historian_call(system, user, budget):
        calls.append((system, user, budget))
        return {"text": GOOD_HISTORIAN, "tokens_in": 3, "tokens_out": 4}

    archive = ContextArchive(protected_tokens=0)
    bridge = ContextBridge(
        archive, context_budget=1000, historian_call=historian_call,
        historian_min_entries=2, historian_keep_entries=1,
        now_ms=lambda: 1000,
    )
    bridge.observe("src/a.py", "A" * 40)
    bridge.observe("src/b.py", "B" * 40)
    record = bridge.maybe_compact()
    assert record is not None and record["ok"] is True
    assert len(calls) == 1
    assert len(archive.compartments()) == 1
    assert any(entry.state == "compacted" for entry in archive.entries())
    payload = bridge.begin_turn()
    assert "§C1§" in payload.get("compartments", "")

    failed_calls = []

    def bad_historian(*args):
        failed_calls.append(1)
        return {"text": "not json"}

    failed = ContextBridge(
        ContextArchive(protected_tokens=0), historian_call=bad_historian,
        historian_min_entries=2, historian_keep_entries=1,
    )
    failed.observe("src/a.py", "A" * 40)
    failed.observe("src/b.py", "B" * 40)
    result = failed.maybe_compact()
    assert result is not None and result["ok"] is False
    assert len(failed_calls) == 2  # original + one repair attempt
    assert all(entry.state == "live" for entry in failed.archive.entries())
    failed.maybe_compact()
    assert len(failed_calls) == 2  # fail-closed: no repeated spend in one step


def test_executor_persists_context_archive_across_steps(tmp_path):
    _repo(tmp_path)
    calls = []
    responses = [
        build_response(
            status="ok", actions=["- need: observe src/a.py"], note="look"),
        build_response(
            status="ok", actions=["- mut: src/a.py#/f"], note="fix",
            code="def f():\n    return 2\n"),
    ]

    def call(system, user, budget):
        calls.append(user)
        index = len(calls) - 1
        return {"text": responses[min(index, len(responses) - 1)]}

    executor = make_step_executor(
        test_path="tests/test_a.py", call=call,
    )
    task = Task(
        "T1", title="改 src/a.py 的 f", verify="pytest tests/test_a.py",
        done_when="D1",
    )
    plan = Plan(plan_id="P1", goal="g", done_when=("D1",), tasks=(task,))
    first = executor(StepRequest(
        root=tmp_path, plan=plan, task=task, window={}))
    assert first.ok
    archive_path = tmp_path / "context.archive.json"
    assert archive_path.is_file()
    archive = ContextArchive.load(archive_path)
    assert any(entry.key == "src/a.py" for entry in archive.entries())
    assert any(item.startswith("context:entries=") for item in first.evidence)

    (tmp_path / "src" / "b.py").write_text(
        "def g():\n    return 1\n", encoding="utf-8")
    (tmp_path / "tests" / "test_b.py").write_text(
        "from src.b import g\n\ndef test_g():\n    assert g() == 2\n",
        encoding="utf-8",
    )
    seen = []

    def call2(system, user, budget):
        seen.append(user)
        return {"text": build_response(
            status="ok", actions=["- mut: src/b.py#/g"], note="fix",
            code="def g():\n    return 2\n")}

    executor2 = make_step_executor(
        test_path="tests/test_b.py", call=call2,
    )
    task2 = Task(
        "T2", title="改 src/b.py 的 g", verify="pytest tests/test_b.py",
        done_when="D2",
    )
    plan2 = Plan(
        plan_id="P1", goal="g", done_when=("D1", "D2"),
        tasks=(task2,),
    )
    second = executor2(StepRequest(
        root=tmp_path, plan=plan2, task=task2, window={}))
    assert second.ok
    assert "context_entries=" in seen[0]
    assert "src/a.py" in seen[0]


def test_runtime_records_historian_cost_when_compacting(tmp_path):
    _repo(tmp_path)
    plan_json = {
        "plan_id": "P1", "goal": "修 f", "done_when": ["D1"],
        "constraints": [], "budget": {"rounds": 2}, "big_step": "S1",
        "now": "T1", "next": [], "blocked": [], "parked": [],
        "tasks": [{
            "id": "T1", "title": "改 src/a.py 的 f 返回 2",
            "status": "pending", "done_when": "D1",
            "verify": "tests/test_a.py",
        }],
        "framework": "F1", "key_nodes": ["M1"], "gaps": [],
        "plan": "先改 f 再验收",
    }
    executor_responses = [
        build_response(
            status="ok", actions=["- need: observe src/a.py"], note="look"),
        build_response(
            status="ok", actions=["- need: observe tests/test_a.py"],
            note="look tests"),
        build_response(
            status="ok", actions=["- mut: src/a.py#/f"], note="fix",
            code="def f():\n    return 2\n"),
    ]
    executor_calls = []

    def call(system, user, budget):
        if "HISTORIAN" in system:
            return {
                "text": GOOD_HISTORIAN, "tokens_in": 5, "tokens_out": 5,
            }
        if "需求澄清 questioner" in system:
            return {"text": json.dumps({"ambiguity": []})}
        if "长程 T15 的 planner" in system:
            return {"text": json.dumps(plan_json, ensure_ascii=False)}
        index = len(executor_calls)
        executor_calls.append(user)
        response = executor_responses[min(index, len(executor_responses) - 1)]
        return {"text": response, "tokens_in": 10, "tokens_out": 5}

    runtime = build_t15_runtime(
        tmp_path, test_path="tests/test_a.py",
        manifest=GateManifest(gates=()), call=call,
        use_reviewer=False, historian_min_entries=2,
        historian_keep_entries=1,
    )
    prepared = runtime.prepare(
        "修 src/a.py 的 f 返回 2", confirm=lambda draft: True,
    )
    assert prepared.status == "ready"
    record = runtime.run_step()
    assert record.status == "ok"
    summary = runtime.cost_ledger.summary()
    assert summary["by_component"]["historian"]["calls"] >= 1
    archive = ContextArchive.load(tmp_path / "context.archive.json")
    assert archive.compartments()


def test_driver_passes_t7_retention_signals_to_step_request(tmp_path):
    _repo(tmp_path)
    conn = t9_store.connect(tmp_path / "app.db")
    conn.execute(
        "INSERT INTO claims(id,ts,step,kind,claim,evidence,files,hash,"
        "ttl_steps,status,last_verified) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        ("c_001", 1, 0, "behavior", "x", None, '["src/a.py"]', "h",
         None, "STALE", None),
    )
    conn.commit()
    seen = []

    def executor(request):
        seen.append(request)
        return StepOutcome(ok=True, evidence=("ev",))

    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()), executor,
    )
    prepared = driver.prepare(
        "修 src/a.py 的 f 返回 2",
        questioner=lambda task, root, *, plan="", gaps=None: [],
        clarifier=lambda *args, **kwargs: type(
            "R", (), {"ok": True, "requirements_text": ""})(),
        planner=lambda task, root, *, plan, gaps, round_no, clarification: (
            PlanDraft(
                plan="P1", goal="g", plan_id="P1", done_when=("D1",),
                framework="F", key_nodes=("M",), budget={},
                big_step="S", now="T1", next=(), blocked=(), parked=(),
                tasks=(Task(
                    "T1", title="改 src/a.py 的 f",
                    verify="pytest tests/test_a.py", done_when="D1",
                ),),
            )
        ),
        confirm=lambda draft: True,
        conn=conn,
    )
    assert prepared.status == "ready"
    assert driver.run_step().status == "ok"
    assert seen[0].retention_signals is not None
    assert "src/a.py" in seen[0].retention_signals.pin
