import json
import pathlib
import shutil
import sys
import time

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import load_env_file
load_env_file()
from core import llm as core_llm
from core.executor import make_step_executor
from core.json_protocol import JSON_RESPONSE_SCHEMA
from cost_ledger import CostContext, CostLedger, tracked_call
from gate_adapter import GateManifest
from plan_state import PlanStore, Task
from planning_loop import PlanDraft
from t15_driver import T15Driver
from workflow import clarify, store

ROOT = pathlib.Path('/tmp/structured-output-long')
if ROOT.exists():
    shutil.rmtree(ROOT)
ROOT.mkdir(parents=True)
GROUPS = {
    'text': ('text', None),
    'json_prompt': ('json', None),
    'json_object': ('json', {'type': 'json_object'}),
    'json_schema': ('json', {
        'type': 'json_schema',
        'json_schema': {'name': 't15_response', 'schema': JSON_RESPONSE_SCHEMA},
    }),
}
N = 6
REPEATS = 1
results = []
for repeat in range(1, REPEATS + 1):
    for group, (protocol_mode, response_format) in GROUPS.items():
        ws = ROOT / f'{group}-r{repeat}'
        (ws / 'src').mkdir(parents=True)
        (ws / 'tests').mkdir()
        (ws / 'src' / '__init__.py').write_text('', encoding='utf-8')
        for i in range(1, N + 1):
            (ws / 'src' / f'lib_{i}.py').write_text(
                f'def calc_{i}(x):\n    return x\n', encoding='utf-8')
            (ws / 'tests' / f'test_lib_{i}.py').write_text(
                f'from src.lib_{i} import calc_{i}\n\n'
                f'def test_calc_{i}():\n    assert calc_{i}(2) == {i + 2}\n',
                encoding='utf-8')
        ledger = CostLedger(ws)
        context = CostContext(phase='step')
        def call(system, user, budget, fmt=response_format):
            return core_llm.call(
                'deepseek-flash', system, user, budget,
                response_format=fmt,
            )
        tracked = tracked_call(
            call, ledger, 'executor', 'deepseek-flash', context)
        executor = make_step_executor(
            test_path=None, call=tracked, protocol_mode=protocol_mode)
        driver = T15Driver(
            ws, PlanStore(ws), GateManifest(gates=()), executor,
            cost_ledger=ledger, cost_context=context,
        )
        tasks = tuple(Task(
            f'T{i}', title=f'src/lib_{i}.py: 修改 calc_{i}(x) 返回 x + {i}',
            status='pending', verify=f'pytest tests/test_lib_{i}.py',
            done_when=f'tests/test_lib_{i}.py 通过',
        ) for i in range(1, N + 1))
        draft = PlanDraft(
            plan='long', plan_id='P1', goal='6 tasks',
            done_when=tuple(f'D{i}' for i in range(1, N + 1)),
            framework='long', key_nodes=('T1',), budget={'rounds': N},
            now='T1', tasks=tasks,
        )
        prepared = driver.prepare(
            '完成 6 个 calc 修复',
            questioner=lambda task, root, *, plan='', gaps=None: [],
            clarifier=clarify.clarify,
            planner=lambda task, root, *, plan, gaps, round_no, clarification: draft,
            confirm=lambda draft: True,
            conn=store.connect(ws / 'app.db'), allow_assume=True,
        )
        run = driver.run(max_steps=N + 2)
        summary = ledger.summary()
        row = {
            'repeat': repeat,
            'group': group,
            'protocol_mode': protocol_mode,
            'response_format': response_format['type'] if response_format else None,
            'prepare_status': prepared.status,
            'run_status': run.status,
            'steps': [{'status': s.status, 'task_id': s.task_id,
                       'reason': s.reason} for s in run.steps],
            'final_tasks': [{'id': t.id, 'status': t.status}
                            for t in driver.store.load().tasks],
            'cost_components': summary['by_component'],
            'tokens': summary['total'],
        }
        results.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)
pathlib.Path('/tmp/structured-output-long-result.json').write_text(
    json.dumps({'tasks': N, 'repeats': REPEATS, 'rows': results},
               ensure_ascii=False, indent=2), encoding='utf-8')
