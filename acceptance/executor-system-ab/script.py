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

root = pathlib.Path('/tmp/executor-system-ab')
if root.exists():
    shutil.rmtree(root)
root.mkdir(parents=True)
variants = {
    'executor_role': {
        'slot': 'executor_role',
        'system': '# T15 EXECUTOR',
    },
    'v_lean': {
        'slot': 'v_lean',
        'system': '# CONTROL LAW',
    },
}
results = {}
for name, info in variants.items():
    ws = root / name
    (ws / 'src').mkdir(parents=True)
    (ws / 'tests').mkdir()
    (ws / 'src' / '__init__.py').write_text('', encoding='utf-8')
    for i in range(1, 5):
        (ws / 'src' / f'lib_{i}.py').write_text(
            f'def calc_{i}(x):\n    return x\n', encoding='utf-8')
        (ws / 'tests' / f'test_lib_{i}.py').write_text(
            f'from src.lib_{i} import calc_{i}\n\n'
            f'def test_calc_{i}():\n    assert calc_{i}(2) == {i + 2}\n',
            encoding='utf-8')
    ledger = CostLedger(ws)
    context = CostContext(phase='step')
    systems = []
    def real_call(system, user, budget):
        systems.append(len(system))
        return core_llm.call('deepseek-flash', system, user, budget)
    tracked = tracked_call(
        real_call, ledger, 'executor', 'deepseek-flash', context)
    executor = make_step_executor(
        test_path=None, call=tracked, slot=info['slot'])
    driver = T15Driver(
        ws, PlanStore(ws), GateManifest(gates=()), executor,
        cost_ledger=ledger, cost_context=context,
    )
    tasks = tuple(Task(
        f'T{i}', title=f'src/lib_{i}.py: 修改 calc_{i}(x) 返回 x + {i}',
        status='pending', verify=f'pytest tests/test_lib_{i}.py',
        done_when=f'tests/test_lib_{i}.py 通过',
    ) for i in range(1, 5))
    draft = PlanDraft(
        plan='AB', plan_id='P1', goal='4 tasks',
        done_when=('D1', 'D2', 'D3', 'D4'), framework='AB',
        key_nodes=('T1',), budget={'rounds': 4}, now='T1',
        tasks=tasks,
    )
    prepared = driver.prepare(
        '完成 4 个 calc 修复',
        questioner=lambda task, root, *, plan='', gaps=None: [],
        clarifier=clarify.clarify,
        planner=lambda task, root, *, plan, gaps, round_no, clarification: draft,
        confirm=lambda draft: True,
        conn=store.connect(ws / 'app.db'), allow_assume=True,
    )
    run = driver.run(max_steps=8)
    summary = ledger.summary()
    results[name] = {
        'slot': info['slot'],
        'expected_system_prefix': info['system'],
        'prepare_status': prepared.status,
        'run_status': run.status,
        'steps': [{'status': s.status, 'task_id': s.task_id,
                   'reason': s.reason} for s in run.steps],
        'final_tasks': [{'id': t.id, 'status': t.status}
                        for t in driver.store.load().tasks],
        'system_lengths': systems,
        'all_system_lengths_consistent': len(set(systems)) == 1,
        'cost_components': summary['by_component'],
        'tokens': summary['total'],
    }
print(json.dumps(results, ensure_ascii=False, indent=2))
pathlib.Path('/tmp/executor-system-ab-result.json').write_text(
    json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
