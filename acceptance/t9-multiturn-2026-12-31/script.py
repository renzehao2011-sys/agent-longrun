import json
import pathlib
import re
import shutil
import sys

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import build_t15_runtime, load_env_file
load_env_file()

from gate_adapter import GateManifest
from plan_state import PlanStore, Task
from planning_loop import PlanDraft
from t15_driver import ShortPlan

EVIDENCE = pathlib.Path('/root/workspace/pap-longrun/acceptance/t9-multiturn-2026-12-31')
BASE = pathlib.Path('/tmp/t9-multiturn-2026-12-31')
if BASE.exists():
    shutil.rmtree(BASE)
BASE.mkdir(parents=True)


def make_repo(root):
    (root / 'src').mkdir(parents=True)
    (root / 'tests').mkdir()
    (root / 'src' / '__init__.py').write_text('', encoding='utf-8')
    (root / 'src' / 'a.py').write_text(
        'class Counter:\n'
        '    def __init__(self):\n'
        '        self.n = 0\n\n'
        '    def reset(self):\n'
        '        self.n = 0\n'
        '        # 返回值语义尚未定义\n',
        encoding='utf-8',
    )
    (root / 'tests' / 'test_a.py').write_text(
        'from src.a import Counter\n\n'
        'def test_reset_returns_none():\n'
        '    c = Counter(); c.n = 3\n'
        '    assert c.reset() is None\n'
        '    assert c.n == 0\n',
        encoding='utf-8',
    )
    (root / 'tests' / 'test_snapshot.py').write_text(
        'from src.a import Counter\n\n'
        'def test_snapshot_returns_dict():\n'
        '    c = Counter(); c.n = 2\n'
        '    assert c.snapshot() == {"n": 2}\n',
        encoding='utf-8',
    )


def q_wrap(runtime, log):
    def ask(task, root, *, plan="", gaps=None):
        questions = runtime.questioner(
            task, root, plan=plan, gaps=gaps)
        log.append({
            "plan": plan[:500],
            "gaps": list(gaps or ()),
            "question_count": len(questions),
            "questions": questions,
        })
        return questions
    return ask


def run_until_done(runtime, max_steps=6):
    steps = []
    for _ in range(max_steps):
        plan = runtime.driver.store.load()
        if all(task.status == 'done' for task in plan.tasks):
            break
        record = runtime.driver.run_step()
        steps.append({
            "status": record.status,
            "task_id": record.task_id,
            "reason": record.reason,
        })
        if record.status != 'ok':
            break
    return steps


# ── Scenario A: real questioner/planner/executor, one clarification ──
root_a = BASE / 'single'
make_repo(root_a)
runtime_a = build_t15_runtime(
    root_a, test_path='tests/test_a.py', manifest=GateManifest(gates=()),
    use_reviewer=False, paths=('src/a.py',), max_turns=12,
)
q_log_a = []
prepared_a = runtime_a.driver.prepare(
    '在 src/a.py 完善 Counter.reset()：清空计数。reset() 的返回值语义尚未约定，'
    '必须先向用户确认再实现；只修改 src/a.py。',
    questioner=q_wrap(runtime_a, q_log_a),
    clarifier=runtime_a.clarify,
    planner=runtime_a.initial_planner,
    confirm=lambda draft: True,
    conn=runtime_a.conn,
    allow_assume=True,
)
steps_a = run_until_done(runtime_a)
plan_a = runtime_a.driver.store.load()
req_a = (root_a / 'REQUIREMENTS.md').read_text(encoding='utf-8') if (root_a / 'REQUIREMENTS.md').exists() else ''
ask_a = (root_a / 'ASK_QUEUE.md').read_text(encoding='utf-8') if (root_a / 'ASK_QUEUE.md').exists() else ''
source_a = (root_a / 'src' / 'a.py').read_text(encoding='utf-8')
test_a = (root_a / 'tests' / 'test_a.py').read_text(encoding='utf-8')
single = {
    "prepare_status": prepared_a.status,
    "prepare_reason": prepared_a.reason,
    "planning_rounds": [
        {"round_no": r.round_no, "questions": len(r.questions),
         "asked": list(r.asked), "assumed": list(r.assumed),
         "reused": list(r.reused), "clarify_ok": r.clarify_ok}
        for r in prepared_a.planning.rounds
    ] if prepared_a.planning is not None else [],
    "questioner_calls": q_log_a,
    "plan_tasks": [{"id": t.id, "status": t.status,
                    "done_when": t.done_when,
                    "requirement_refs": list(t.requirement_refs)}
                   for t in plan_a.tasks],
    "steps": steps_a,
    "requirements_present": bool(req_a),
    "requirements_text": req_a,
    "ask_queue_present": bool(ask_a),
    "ask_queue_text": ask_a,
    "final_source": source_a,
    "final_test": test_a,
    "final_all_done": all(t.status == 'done' for t in plan_a.tasks),
    "cost_components": runtime_a.cost_ledger.summary()['by_component'],
    "tokens": runtime_a.cost_ledger.summary()['total'],
}

# ── Scenario B: second clarification during short replan ──
root_b = BASE / 'multi'
make_repo(root_b)
runtime_b = build_t15_runtime(
    root_b, manifest=GateManifest(gates=()),
    use_reviewer=False, paths=('src/a.py',), max_turns=12,
)
q_log_b = []
q_b = q_wrap(runtime_b, q_log_b)

def initial_planner(task, root, *, plan, gaps, round_no, clarification):
    req = pathlib.Path(root) / 'REQUIREMENTS.md'
    text = req.read_text(encoding='utf-8') if req.is_file() else ''
    ids = re.findall(r'^## (A\d+)', text, re.M)
    refs = (ids[-1],) if ids else ()
    return PlanDraft(
        plan="P1", goal="完善 Counter.reset()，并为后续 snapshot() 保留验收标准",
        plan_id="P1", done_when=("D1", "D2"), framework="F1",
        key_nodes=("M1",), budget={"rounds": 4}, big_step="S1",
        now="T1",
        tasks=(Task("T1", title="在 src/a.py 按已确认需求实现 Counter.reset()",
                    status="pending", done_when="D1",
                    verify="pytest tests/test_a.py",
                    requirement_refs=refs),))

prepared_b = runtime_b.driver.prepare(
    '在 src/a.py 完善 Counter.reset()：清空计数。reset() 的返回值语义尚未约定，'
    '必须先向用户确认再实现；只修改 src/a.py。',
    questioner=q_b, clarifier=runtime_b.clarify,
    planner=initial_planner, confirm=lambda draft: True,
    conn=runtime_b.conn, allow_assume=True,
)
steps_b1 = run_until_done(runtime_b)
source_b1 = (root_b / 'src' / 'a.py').read_text(encoding='utf-8')
req_b1 = (root_b / 'REQUIREMENTS.md').read_text(encoding='utf-8') if (root_b / 'REQUIREMENTS.md').exists() else ''

short_calls = []

def short_planner(request):
    short_calls.append({
        "reason": request.reason,
        "requirements_text": request.requirements_text[-1500:],
    })
    if len(short_calls) == 1:
        return ShortPlan(
            tasks=(),
            gaps=("下一步需要实现 Counter.snapshot()；snapshot() 的返回格式"
                  "（dict 还是 list）尚未约定，请先确认。",),
        )
    ids = re.findall(r'^## (A\d+)', request.requirements_text, re.M)
    latest = ids[-1] if ids else ''
    return ShortPlan(
        tasks=(Task("T2", title="在 src/a.py 的 Counter 类中实现 snapshot()",
                    status="pending", done_when="D2",
                    verify="pytest tests/test_snapshot.py",
                    requirement_refs=(latest,) if latest else ()),),
        now="T2",
        big_step="S2",
    )

runtime_b.driver.short_planner = short_planner
replan = runtime_b.driver.replan(reason="window_exhausted")
steps_b2 = run_until_done(runtime_b)
plan_b = runtime_b.driver.store.load()
req_b2 = (root_b / 'REQUIREMENTS.md').read_text(encoding='utf-8') if (root_b / 'REQUIREMENTS.md').exists() else ''
ask_b2 = (root_b / 'ASK_QUEUE.md').read_text(encoding='utf-8') if (root_b / 'ASK_QUEUE.md').exists() else ''
source_b2 = (root_b / 'src' / 'a.py').read_text(encoding='utf-8')
multi = {
    "prepare_status": prepared_b.status,
    "prepare_reason": prepared_b.reason,
    "planning_rounds": [
        {"round_no": r.round_no, "questions": len(r.questions),
         "asked": list(r.asked), "assumed": list(r.assumed),
         "reused": list(r.reused), "clarify_ok": r.clarify_ok}
        for r in prepared_b.planning.rounds
    ] if prepared_b.planning is not None else [],
    "questioner_calls": q_log_b,
    "steps_after_prepare": steps_b1,
    "source_after_first_task": source_b1,
    "requirements_after_first_task": req_b1,
    "short_planner_calls": short_calls,
    "replan_status": replan.status,
    "replan_reason": replan.reason,
    "steps_after_replan": steps_b2,
    "final_tasks": [{"id": t.id, "status": t.status,
                     "done_when": t.done_when,
                     "requirement_refs": list(t.requirement_refs)}
                    for t in plan_b.tasks],
    "final_all_done": all(t.status == 'done' for t in plan_b.tasks),
    "requirements_present": bool(req_b2),
    "requirements_text": req_b2,
    "ask_queue_present": bool(ask_b2),
    "ask_queue_text": ask_b2,
    "final_source": source_b2,
    "cost_components": runtime_b.cost_ledger.summary()['by_component'],
    "tokens": runtime_b.cost_ledger.summary()['total'],
}

result = {"single_clarification": single, "multi_round_execution": multi}
(EVIDENCE / 'result.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(result, ensure_ascii=False, indent=2))
