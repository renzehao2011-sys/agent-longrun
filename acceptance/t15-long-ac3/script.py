import json
import pathlib
import shutil
import sys

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import load_env_file
load_env_file()

from core import llm as core_llm
from core.executor import make_step_executor
from cost_ledger import CostContext, CostLedger, tracked_call
from gate_adapter import GateManifest
from plan_state import PlanStore, Task
from planning_loop import PlanDraft
from t15_driver import T15Driver
from workflow import clarify, store

root = pathlib.Path('/tmp/t15-long-ac3')
if root.exists():
    shutil.rmtree(root)
(root / 'src').mkdir(parents=True)
(root / 'tests').mkdir()
(root / 'src' / '__init__.py').write_text('', encoding='utf-8')
specs = [('a', 'f', 1), ('b', 'g', 2), ('c', 'h', 3)]
for name, fn, delta in specs:
    (root / 'src' / f'calc_{name}.py').write_text(
        f'def {fn}(x):\n    return x\n', encoding='utf-8')
    (root / 'tests' / f'test_calc_{name}.py').write_text(
        f'from src.calc_{name} import {fn}\n\n'
        f'def test_{fn}():\n    assert {fn}(2) == {2 + delta}\n',
        encoding='utf-8')
gates = ['gates:']
for name, fn, delta in specs:
    gates.extend([
        f'  - name: test_calc_{name}',
        f'    command: ["python3", "-m", "pytest", "tests/test_calc_{name}.py", "-q"]',
        f'    scope: ["src/calc_{name}.py"]',
        '    cost: low',
        '    side_effect: false',
        '    criteria: "exit 0"',
        '    pass_exit_codes: [0]',
        '    timeout_s: 120',
    ])
(root / 'gates.yaml').write_text('\n'.join(gates) + '\n', encoding='utf-8')
task_text = (
    '修复 src/calc_a.py、src/calc_b.py、src/calc_c.py 三个函数，'
    '使对应测试通过；不要修改测试。'
)
(root / 'task.txt').write_text(task_text, encoding='utf-8')

ledger = CostLedger(root)
context = CostContext(phase='step')
executor_call = tracked_call(
    lambda s, u, b: core_llm.call('deepseek-flash', s, u, b),
    ledger, 'executor', 'deepseek-flash', context)
executor = make_step_executor(test_path=None, call=executor_call)
manifest = GateManifest(gates=())
execution_records = []
def recording_executor(request):
    outcome = executor(request)
    execution_records.append({
        'task_id': request.task.id,
        'ok': outcome.ok,
        'evidence': list(outcome.evidence),
        'changed_paths': list(outcome.changed_paths),
        'tokens_used': outcome.tokens_used,
    })
    return outcome

review_calls = []
def controlled_reviewer(request):
    review_calls.append({'node_id': request.node_id, 'review_id': request.review_id})
    count = sum(1 for c in review_calls if c['node_id'] == request.node_id)
    verdict = 'ASK_ME' if request.node_id in ('T1', 'T2') and count == 1 else 'PROCEED'
    changed = list(request.changed_paths) or ['src/calc_a.py']
    return {
        'protocol': 'checkpoint-review-v1',
        'review_id': request.review_id,
        'reviewer': {'model': 'stub-human-path', 'session': 'acl3', 'readonly': True},
        'node': {'id': request.node_id, 'kind': request.node_kind,
                 'plan_revision': request.plan_revision},
        'gate': {'status': 'pass', 'evidence_refs': ['gate:1']},
        'artifacts': [{'path': path, 'content_hash': 'sha256:stub'} for path in changed],
        'findings': [],
        'preserve': [],
        'assumption_check': [],
        'not_reviewed': [],
        'unverified': [],
        'human_required': verdict == 'ASK_ME',
        'verdict': verdict,
        'summary': f'{verdict} for {request.node_id}',
    }

def make_driver():
    return T15Driver(
        root, PlanStore(root), manifest, recording_executor,
        reviewer=controlled_reviewer, short_planner=None,
        review_mode='every_step', cost_ledger=ledger, cost_context=context,
    )

driver1 = make_driver()
draft = PlanDraft(
    plan='T15-LONG-AC3 human recovery', plan_id='P1',
    goal='完成三个 calc 修复，验证人工审查与恢复',
    done_when=('D1', 'D2', 'D3'), framework='受控 human-path',
    key_nodes=('T1', 'T2', 'T3'), budget={'rounds': 3}, now='T1',
    next=('T2',), tasks=tuple(Task(
        f'T{i}', title=f'src/calc_{name}.py: 修改 {fn}(x) 返回 x + {delta}',
        status='pending', verify=f'pytest tests/test_calc_{name}.py',
        done_when=f'D{i}',
    ) for i, (name, fn, delta) in enumerate(specs, 1)),
)
conn = store.connect(root / 'app.db')
prepared = driver1.prepare(
    task_text,
    questioner=lambda task, root, *, plan='', gaps=None: [],
    clarifier=clarify.clarify,
    planner=lambda task, root, *, plan, gaps, round_no, clarification: draft,
    confirm=lambda draft: True,
    conn=conn,
    allow_assume=True,
)

# T1: execute -> ASK_ME -> review_blocked
step1 = driver1.run_step()
item1 = driver1.review_queue.open_items()[0]
t1_before_accept = (root / 'src' / 'calc_a.py').read_text(encoding='utf-8')
# Simulate process restart: accept from a fresh driver instance.
driver2 = make_driver()
accepted = driver2.accept_review(item1.id, '人工核对：T1 实现满足验收')
after_t1 = {
    'status': accepted.status,
    't1_source': (root / 'src' / 'calc_a.py').read_text(encoding='utf-8'),
    'execution_count_after_accept': len(execution_records),
    'pending_exists': (root / 'review.pending.json').exists(),
    'open_review_items': [i.id for i in driver2.review_queue.open_items()],
}
# T2: execute -> ASK_ME -> human reject -> rollback -> execute again -> PROCEED
step2 = driver2.run_step()
item2 = driver2.review_queue.open_items()[0]
t2_before_reject = (root / 'src' / 'calc_b.py').read_text(encoding='utf-8')
rolled = driver2.reject_review(item2.id, '人工要求重写 T2')
after_reject = {
    'restored': list(rolled.restored),
    't2_source': (root / 'src' / 'calc_b.py').read_text(encoding='utf-8'),
    'task2_status': next(t.status for t in driver2.store.load().tasks if t.id == 'T2'),
    'pending_exists': (root / 'review.pending.json').exists(),
}
retry_t2 = driver2.run_step()
# Restart before T3.
driver3 = make_driver()
run3 = driver3.run(max_steps=3)
final_plan = driver3.store.load()
summary = ledger.summary()
review_files = []
for p in sorted((root / 'reviews').glob('*.json')):
    d = json.loads(p.read_text(encoding='utf-8'))
    r = d.get('report') or {}
    review_files.append({
        'file': p.name, 'node': (r.get('node') or {}).get('id'),
        'verdict': r.get('verdict'), 'human_required': r.get('human_required'),
        'summary': r.get('summary'),
    })
result = {
    'prepare_status': prepared.status,
    'step1_status': step1.status,
    'step1_review_item': {'id': item1.id, 'kind': item1.kind,
                          'task_id': item1.task_id, 'verdict': (item1.report or {}).get('verdict')},
    't1_before_accept_source': t1_before_accept,
    'after_t1_accept': after_t1,
    'step2_status': step2.status,
    'step2_review_item': {'id': item2.id, 'kind': item2.kind,
                          'task_id': item2.task_id, 'verdict': (item2.report or {}).get('verdict')},
    't2_before_reject_source': t2_before_reject,
    'after_t2_reject': after_reject,
    'retry_t2_status': retry_t2.status,
    'driver3_run_status': run3.status,
    'final_tasks': [{'id': t.id, 'status': t.status, 'evidence': list(t.evidence)}
                    for t in final_plan.tasks],
    'review_calls': review_calls,
    'review_files': review_files,
    'final_review_queue': [i.id for i in driver3.review_queue.open_items()],
    'final_pending_exists': (root / 'review.pending.json').exists(),
    'execution_records': execution_records,
    't1_executions': sum(1 for r in execution_records if r['task_id'] == 'T1'),
    't2_executions': sum(1 for r in execution_records if r['task_id'] == 'T2'),
    't3_executions': sum(1 for r in execution_records if r['task_id'] == 'T3'),
    'cost_components': summary['by_component'],
    'tokens': summary['total'],
}
print(json.dumps(result, ensure_ascii=False, indent=2))
pathlib.Path('/tmp/t15-long-ac3-result.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
