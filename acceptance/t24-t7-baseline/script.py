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
from workflow.context import ContextArchive

N = 8
root = pathlib.Path('/tmp/t24-t7-baseline-default')
if root.exists():
    shutil.rmtree(root)
(root / 'src').mkdir(parents=True)
(root / 'tests').mkdir()
(root / 'src' / '__init__.py').write_text('', encoding='utf-8')
tasks = []
done_when = []
for i in range(1, N + 1):
    (root / 'src' / f'mod_{i}.py').write_text(
        f'def f_{i}(x):\n    return x\n', encoding='utf-8')
    (root / 'tests' / f'test_mod_{i}.py').write_text(
        f'from src.mod_{i} import f_{i}\n\n'
        f'def test_f_{i}():\n    assert f_{i}(2) == {i + 2}\n',
        encoding='utf-8')
    done = f'mod_{i} 修复'
    done_when.append(done)
    tasks.append(Task(
        f'T{i}',
        title=(f'src/mod_{i}.py: 修改前先 need: observe src/mod_{i}.py 与 '
               f'tests/test_mod_{i}.py 各一次，再修改 src/mod_{i}.py 的 '
               f'f_{i}，使 f_{i}(2) 返回 {i + 2}'),
        status='pending', verify=f'pytest tests/test_mod_{i}.py',
        done_when=done,
    ))

ledger = CostLedger(root)
context = CostContext(phase='step')
def real_call(component):
    def call(system, user, budget):
        return core_llm.call('deepseek-flash', system, user, budget)
    return tracked_call(call, ledger, component, 'deepseek-flash', context)
executor = make_step_executor(
    test_path=None,
    call=real_call('executor'),
    historian_call=real_call('historian'),
)
recorded = []
def recording_executor(request):
    outcome = executor(request)
    recorded.append({
        'task_id': request.task.id,
        'ok': outcome.ok,
        'evidence': list(outcome.evidence),
        'changed_paths': list(outcome.changed_paths),
        'tokens_used': outcome.tokens_used,
    })
    return outcome

conn = store.connect(root / 'app.db')
driver = T15Driver(
    root, PlanStore(root), GateManifest(gates=()), recording_executor,
    short_planner=None, review_mode='milestone',
    cost_ledger=ledger, cost_context=context,
)
draft = PlanDraft(
    plan='T24 T7 baseline', plan_id='P1', goal='完成 8 个独立小修复并观察 T7 行为',
    done_when=tuple(done_when), framework='F1', key_nodes=('M1',),
    budget={'rounds': N}, now='T1', tasks=tuple(tasks),
)
prepared = driver.prepare(
    'T24 T7 baseline: 完成 8 个独立小修复',
    questioner=lambda task, root, *, plan='', gaps=None: [],
    clarifier=clarify.clarify,
    planner=lambda task, root, *, plan, gaps, round_no, clarification: draft,
    confirm=lambda draft: True,
    conn=conn,
    allow_assume=True,
)
run = driver.run(max_steps=N + 4)
archive = ContextArchive.load(root / 'context.archive.json') if (root / 'context.archive.json').exists() else None
entries = list(archive.entries()) if archive else []
compartments = list(archive.compartments()) if archive else []
summary = ledger.summary()
result = {
    'prepare_status': prepared.status,
    'run_status': run.status,
    'run_reason': run.reason,
    'steps': [
        {'status': r.status, 'task_id': r.task_id, 'reason': r.reason}
        for r in run.steps
    ],
    'executor_records': recorded,
    'archive_entries': [
        {'id': e.id, 'kind': e.kind, 'state': e.state, 'key': e.key,
         'tokens': e.tokens}
        for e in entries
    ],
    'archive_compartments': len(compartments),
    'cost_components': summary['by_component'],
    'tokens': summary['total'],
    'plan_budget': dict(driver.store.load().budget),
}
print(json.dumps(result, ensure_ascii=False, indent=2))
pathlib.Path('/tmp/t24-t7-baseline-default-result.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
