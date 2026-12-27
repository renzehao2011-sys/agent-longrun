import json
import pathlib
import sys
import time

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import load_env_file
load_env_file()

from core import llm as core_llm
from core.executor import make_step_executor
from core.json_protocol import JSON_RESPONSE_SCHEMA
from golden import run as golden_run

CASES = ['g01_threshold', 'g02_t1_pct', 'g03_floor_guard', 'g04_int_return', 'g05_t3_cap', 'g06_coupon_count', 'g07_threshold_40', 'g08_cap_40', 'g09_preview_fix', 'g10_discount_floor', 'g11_strict_order', 'g12_round_half_up', 'g13_validate_more', 'g14_discount_of_fix', 'g15_add_type', 'g16_docstring', 'g17_demo_floor', 'g18_t5_sort', 'g19_t4_limit3', 'g20_t6_tuple', 'g21_bigfile_tax', 'g22_access_log', 'g23_task_queue', 'g24_similar_vars', 'g25_base_override', 'g26_order_matter']
GROUPS = {
    'text': {
        'protocol_mode': 'text',
        'response_format': None,
    },
    'json_prompt': {
        'protocol_mode': 'json',
        'response_format': None,
    },
    'json_object': {
        'protocol_mode': 'json',
        'response_format': {'type': 'json_object'},
    },
    'json_schema': {
        'protocol_mode': 'json',
        'response_format': {
            'type': 'json_schema',
            'json_schema': {
                'name': 't15_response',
                'schema': JSON_RESPONSE_SCHEMA,
            },
        },
    },
}
REPEATS = 1
results = []
start = time.time()
for repeat in range(1, REPEATS + 1):
    for case_name in CASES:
        case_path = pathlib.Path('/root/workspace/pap-longrun/golden/cases') / f'{case_name}.json'
        case = json.loads(case_path.read_text(encoding='utf-8'))
        case_group = 'short' if case.get('level') in ('L1', 'L2') else 'long'
        for group, cfg in GROUPS.items():
            metrics = {
                'calls': 0, 'tokens_in': 0, 'tokens_out': 0,
                'system_lengths': [], 'raw_last': '',
            }
            def call(system, user, budget):
                metrics['calls'] += 1
                metrics['system_lengths'].append(len(system))
                resp = core_llm.call(
                    'deepseek-flash', system, user, budget,
                    response_format=cfg['response_format'],
                )
                metrics['tokens_in'] += int(resp.get('tokens_in', 0) or 0)
                metrics['tokens_out'] += int(resp.get('tokens_out', 0) or 0)
                metrics['raw_last'] = str(resp.get('text', ''))[:300]
                return resp
            paths = tuple(case['base'].keys())
            executor = make_step_executor(
                test_path='tests/test_case.py',
                paths=paths,
                call=call,
                protocol_mode=cfg['protocol_mode'],
            )
            record = golden_run.once(case, executor=executor)
            row = {
                'repeat': repeat,
                'case': case_name,
                'case_group': case_group,
                'group': group,
                'protocol_mode': cfg['protocol_mode'],
                'response_format': (
                    cfg['response_format']['type']
                    if cfg['response_format'] else None
                ),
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
summary = {
    'groups': GROUPS,
    'cases': CASES,
    'repeats': REPEATS,
    'elapsed_s': round(time.time() - start, 1),
    'rows': results,
}
pathlib.Path('/tmp/structured-output-ab-all-result.json').write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'elapsed_s': summary['elapsed_s'], 'rows': len(results)}, ensure_ascii=False))
