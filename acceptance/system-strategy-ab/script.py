import json
import pathlib
import sys
import time

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import load_env_file
load_env_file()

from core import llm as core_llm
from core.executor import make_step_executor
from core.system import build_executor_system, build_system
from golden import run as golden_run

CASES = ['g01_threshold', 'g03_floor_guard', 'g12_round_half_up',
         'g21_bigfile_tax', 'g23_task_queue', 'g26_order_matter']
ROLE = build_executor_system().decode('utf-8')
V_LEAN = build_system('v_lean').decode('utf-8')
GROUPS = {
    'role': {'system': ROLE, 'extra_user': ''},
    'v_lean': {'system': V_LEAN, 'extra_user': ''},
    'no_system_hint': {'system': '', 'extra_user': ROLE},
    'no_system_only_hint': {'system': '', 'extra_user': ''},
}
REPEATS = 2
results = []
start = time.time()
for repeat in range(1, REPEATS + 1):
    for case_name in CASES:
        case_path = pathlib.Path('/root/workspace/pap-longrun/golden/cases') / f'{case_name}.json'
        case = json.loads(case_path.read_text(encoding='utf-8'))
        for group, cfg in GROUPS.items():
            metrics = {'calls': 0, 'tokens_in': 0, 'tokens_out': 0,
                       'system_lengths': [], 'raw_last': ''}
            def call(system, user, budget):
                metrics['calls'] += 1
                metrics['system_lengths'].append(len(system))
                resp = core_llm.call('deepseek-flash', system, user, budget)
                metrics['tokens_in'] += int(resp.get('tokens_in', 0) or 0)
                metrics['tokens_out'] += int(resp.get('tokens_out', 0) or 0)
                metrics['raw_last'] = str(resp.get('text', ''))[:300]
                return resp
            executor = make_step_executor(
                test_path='tests/test_case.py',
                paths=tuple(case['base'].keys()),
                call=call,
                system=cfg['system'],
                extra_user=cfg['extra_user'],
            )
            record = golden_run.once(case, executor=executor)
            row = {
                'repeat': repeat,
                'case': case_name,
                'group': group,
                'pass': record['pass'],
                'verify': record['verify'],
                'calls': record['calls'],
                'tokens_in': metrics['tokens_in'],
                'tokens_out': metrics['tokens_out'],
                'system_lengths': sorted(set(metrics['system_lengths'])),
                'turns': record['turns'],
                'aborted': record['aborted'],
                'raw_last': metrics['raw_last'],
            }
            results.append(row)
            print(json.dumps(row, ensure_ascii=False), flush=True)
summary = {'cases': CASES, 'groups': list(GROUPS), 'repeats': REPEATS,
           'elapsed_s': round(time.time() - start, 1), 'rows': results}
pathlib.Path('/tmp/system-strategy-ab-result.json').write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'elapsed_s': summary['elapsed_s'], 'rows': len(results)},
                 ensure_ascii=False))
