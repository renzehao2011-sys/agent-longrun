import json
import pathlib
import sys
import time

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import load_env_file
load_env_file()
from core import llm as core_llm
from core.llm import _request_json, _env
from core.executor import make_step_executor
from core.json_protocol import JSON_RESPONSE_SCHEMA
from golden import run as golden_run

CASES = ['g01_threshold', 'g03_floor_guard', 'g12_round_half_up',
         'g21_bigfile_tax', 'g23_task_queue', 'g26_order_matter']
GROUPS = {
    'text': {'protocol_mode': 'text', 'response_format': None, 'tool': False},
    'json_object': {'protocol_mode': 'json', 'response_format': {'type': 'json_object'}, 'tool': False},
    'json_schema': {'protocol_mode': 'json', 'response_format': {
        'type': 'json_schema',
        'json_schema': {'name': 't15_response', 'schema': JSON_RESPONSE_SCHEMA},
    }, 'tool': False},
    'tool': {'protocol_mode': 'json', 'response_format': None, 'tool': True},
}
REPEATS = 2
MODEL = 'deepseek-flash'
BASE = (_env('AGENT_LONGRUN_BASE_URL', 'PAP_BASE_URL') or '').rstrip('/')
KEY = _env('AGENT_LONGRUN_API_KEY', 'PAP_API_KEY') or ''
TOOL_NAME = 'emit_response'
TOOLS = [{'type': 'function', 'function': {
    'name': TOOL_NAME,
    'description': '提交 T15 executor 的 JSON 响应（s/actions/note）',
    'parameters': JSON_RESPONSE_SCHEMA,
}}]

def call_tool(system, user, budget):
    payload = {
        'model': MODEL,
        'messages': [
            {'role': 'system', 'content': system},
            {'role': 'user', 'content': user},
        ],
        'max_tokens': int(budget),
        'temperature': 0,
        'tools': TOOLS,
        'tool_choice': {'type': 'function', 'function': {'name': TOOL_NAME}},
    }
    data = _request_json(
        BASE + '/chat/completions',
        {'Content-Type': 'application/json', 'Authorization': f'Bearer {KEY}'},
        payload, 120,
    )
    msg = data.get('choices', [{}])[0].get('message', {})
    calls = msg.get('tool_calls') or []
    text = ''
    if calls and isinstance(calls[0], dict):
        fn = calls[0].get('function') or {}
        text = str(fn.get('arguments') or '')
    usage = data.get('usage') or {}
    return {
        'text': text,
        'tokens_in': int(usage.get('prompt_tokens', usage.get('input_tokens', 0)) or 0),
        'tokens_out': int(usage.get('completion_tokens', usage.get('output_tokens', 0)) or 0),
        'hit_rate': 0.0,
        'cached': False,
    }

results = []
start = time.time()
for repeat in range(1, REPEATS + 1):
    for case_name in CASES:
        case = json.loads((pathlib.Path('/root/workspace/pap-longrun/golden/cases') /
                           f'{case_name}.json').read_text(encoding='utf-8'))
        for group, cfg in GROUPS.items():
            metrics = {'calls': 0, 'tokens_in': 0, 'tokens_out': 0,
                       'system_lengths': [], 'raw_last': ''}
            def call(system, user, budget):
                metrics['calls'] += 1
                metrics['system_lengths'].append(len(system))
                if cfg['tool']:
                    resp = call_tool(system, user, budget)
                else:
                    resp = core_llm.call(
                        MODEL, system, user, budget,
                        response_format=cfg['response_format'],
                    )
                metrics['tokens_in'] += int(resp.get('tokens_in', 0) or 0)
                metrics['tokens_out'] += int(resp.get('tokens_out', 0) or 0)
                metrics['raw_last'] = str(resp.get('text', ''))[:300]
                return resp
            executor = make_step_executor(
                test_path='tests/test_case.py',
                paths=tuple(case['base'].keys()),
                call=call,
                protocol_mode=cfg['protocol_mode'],
            )
            record = golden_run.once(case, executor=executor)
            row = {
                'repeat': repeat,
                'case': case_name,
                'group': group,
                'protocol_mode': cfg['protocol_mode'],
                'pass': record['pass'],
                'verify': record['verify'],
                'calls': record['calls'],
                'tokens_in': metrics['tokens_in'],
                'tokens_out': metrics['tokens_out'],
                'turns': record['turns'],
                'aborted': record['aborted'],
                'raw_last': metrics['raw_last'],
            }
            results.append(row)
            print(json.dumps(row, ensure_ascii=False), flush=True)

summary = {'cases': CASES, 'groups': list(GROUPS), 'repeats': REPEATS,
           'elapsed_s': round(time.time() - start, 1), 'rows': results}
pathlib.Path('/tmp/tool-calling-ab-result.json').write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'elapsed_s': summary['elapsed_s'], 'rows': len(results)},
                 ensure_ascii=False))
