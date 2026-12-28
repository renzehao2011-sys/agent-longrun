import json
import pathlib
import sys
import time

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import load_env_file
load_env_file()
from core import llm as core_llm
from core.executor import make_step_executor
from core.system import build_executor_system
from golden import run as golden_run

CASE_DIR = pathlib.Path('/root/workspace/pap-longrun/golden/cases')
CASES = sorted(CASE_DIR.glob('*.json'))
ROLE = build_executor_system().decode('utf-8')
GROUPS = ['role', 'none', 'dynamic']
REPEATS = 1
MODEL = 'deepseek-flash'

def retry_call(fn, attempts=3):
    last = None
    for i in range(attempts):
        try:
            return fn()
        except Exception as exc:
            last = exc
            time.sleep(1 + i)
    raise last

results = []
start = time.time()
for repeat in range(1, REPEATS + 1):
    for case_path in CASES:
        case = json.loads(case_path.read_text(encoding='utf-8'))
        level = case.get('level', '')
        for group in GROUPS:
            if group == 'role':
                system = ROLE
                slot = 'executor_role'
            elif group == 'none':
                system = ''
                slot = 'none'
            else:
                # Hypothesis: L1 simple tasks use no system; L2/L3 keep role.
                system = '' if level == 'L1' else ROLE
                slot = 'none' if level == 'L1' else 'executor_role'
            metrics = {'calls': 0, 'tokens_in': 0, 'tokens_out': 0,
                       'system_lengths': []}
            def call(sys_text, user, budget):
                metrics['calls'] += 1
                metrics['system_lengths'].append(len(sys_text))
                resp = retry_call(lambda: core_llm.call(
                    MODEL, sys_text, user, budget))
                metrics['tokens_in'] += int(resp.get('tokens_in', 0) or 0)
                metrics['tokens_out'] += int(resp.get('tokens_out', 0) or 0)
                return resp
            executor = make_step_executor(
                test_path='tests/test_case.py',
                paths=tuple(case['base'].keys()),
                call=call,
                system=system,
            )
            record = golden_run.once(case, executor=executor)
            row = {
                'repeat': repeat, 'case': case['id'], 'level': level,
                'group': group, 'slot': slot,
                'pass': record['pass'], 'verify': record['verify'],
                'calls': record['calls'],
                'tokens_in': metrics['tokens_in'],
                'tokens_out': metrics['tokens_out'],
                'system_lengths': sorted(set(metrics['system_lengths'])),
                'turns': record['turns'], 'aborted': record['aborted'],
            }
            results.append(row)
            print(json.dumps(row, ensure_ascii=False), flush=True)

summary = {
    'cases': [p.stem for p in CASES],
    'groups': GROUPS,
    'rule': 'L1 -> none; L2/L3 -> executor_role',
    'repeats': REPEATS,
    'elapsed_s': round(time.time() - start, 1),
    'rows': results,
}
pathlib.Path('/tmp/dynamic-slot-ab-result.json').write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'elapsed_s': summary['elapsed_s'], 'rows': len(results)},
                 ensure_ascii=False))
