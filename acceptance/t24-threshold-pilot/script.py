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

N = 12
CONFIGS = [(4, 2), (2, 1)]

def run_config(min_entries, keep_entries):
    root = pathlib.Path(f'/tmp/t24-cal-{min_entries}-{keep_entries}')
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
        return tracked_call(
            lambda s, u, b: core_llm.call('deepseek-flash', s, u, b),
            ledger, component, 'deepseek-flash', context)
    executor = make_step_executor(
        test_path=None,
        call=real_call('executor'),
        historian_call=real_call('historian'),
        historian_min_entries=min_entries,
        historian_keep_entries=keep_entries,
    )
    conn = store.connect(root / 'app.db')
    driver = T15Driver(
        root, PlanStore(root), GateManifest(gates=()), executor,
        short_planner=None, reviewer=None,
        cost_ledger=ledger, cost_context=context,
    )
    draft = PlanDraft(
        plan='T24 threshold calibration', plan_id='P1',
        goal='12 个独立小修复，校准 historian 阈值',
        done_when=tuple(done_when), framework='F1', key_nodes=('M1',),
        budget={'rounds': N}, now='T1', tasks=tuple(tasks),
    )
    prepared = driver.prepare(
        'T24 threshold calibration: 完成 12 个独立小修复',
        questioner=lambda task, root, *, plan='', gaps=None: [],
        clarifier=clarify.clarify,
        planner=lambda task, root, *, plan, gaps, round_no, clarification: draft,
        confirm=lambda draft: True,
        conn=conn,
        allow_assume=True,
    )
    run = driver.run(max_steps=N + 4)
    archive = (ContextArchive.load(root / 'context.archive.json')
               if (root / 'context.archive.json').exists() else None)
    entries = list(archive.entries()) if archive else []
    compartments = list(archive.compartments()) if archive else []
    summary = ledger.summary()
    result = {
        'config': {'historian_min_entries': min_entries,
                   'historian_keep_entries': keep_entries},
        'prepare_status': prepared.status,
        'run_status': run.status,
        'run_reason': run.reason,
        'steps': [
            {'status': r.status, 'task_id': r.task_id, 'reason': r.reason}
            for r in run.steps
        ],
        'archive_entry_count': len(entries),
        'archive_compartments': len(compartments),
        'compacted_entries': sum(1 for e in entries if e.state == 'compacted'),
        'live_entries': sum(1 for e in entries if e.state == 'live'),
        'cost_components': summary['by_component'],
        'tokens': summary['total'],
        'done_tasks': sum(1 for t in driver.store.load().tasks if t.status == 'done'),
        'total_tasks': N,
    }
    return result

results = []
for min_entries, keep_entries in CONFIGS:
    print(f'=== config {min_entries}/{keep_entries} ===', flush=True)
    result = run_config(min_entries, keep_entries)
    results.append(result)
    print(json.dumps(result, ensure_ascii=False), flush=True)

pathlib.Path('/tmp/t24-threshold-pilot-result.json').write_text(
    json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'rows': len(results)}, ensure_ascii=False))
