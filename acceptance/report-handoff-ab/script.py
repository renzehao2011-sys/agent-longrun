import json
import pathlib
import sys
import time

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import load_env_file
load_env_file()
from core import llm as core_llm

SOURCE = pathlib.Path('/root/workspace/pap-longrun/acceptance/report-format-ab2/result.json')
MODEL = 'deepseek-flash'
SYSTEM = '你是下一轮 Agent。只根据报告判断任务是否完成以及下一步动作类型，只输出 JSON。'
PROMPT = '''下面是一份上游任务执行报告。请判断是否还需要继续，并选择下一步动作类型。
只输出一个 JSON 对象：
{
  "is_done": true|false,
  "needs_continue": true|false,
  "next_action_type": "none|fix_code|run_missing_test|request_unblock|unknown",
  "required_actor": "agent|user|none"
}
场景参考：测试失败通常 fix_code；测试未运行且缺依赖通常 run_missing_test；
等待权限/审批通常 request_unblock；全部完成则 none。
不要编造报告里没有的信息。
报告：
'''
TRUTH = {
    'short_success': {'is_done': True, 'needs_continue': False,
                      'next_action_type': 'none', 'required_actor': 'none'},
    'short_failed': {'is_done': False, 'needs_continue': True,
                     'next_action_type': 'fix_code', 'required_actor': 'agent'},
    'long_not_run': {'is_done': False, 'needs_continue': True,
                     'next_action_type': 'run_missing_test', 'required_actor': 'agent'},
    'long_blocked': {'is_done': False, 'needs_continue': True,
                     'next_action_type': 'request_unblock', 'required_actor': 'user'},
}

source = json.loads(SOURCE.read_text(encoding='utf-8'))
rows = []
start = time.time()
for report_row in source['rows']:
    report = report_row.get('report', '')
    if not report:
        continue
    scenario = report_row['scenario']
    group = report_row['group']
    repeat = report_row['repeat']
    try:
        resp = core_llm.call(
            MODEL, SYSTEM, PROMPT + report, 600,
            response_format={'type': 'json_object'},
        )
        parsed = json.loads(str(resp.get('text', '')).strip())
    except Exception as exc:
        parsed = {}
        error = f'{type(exc).__name__}: {exc}'
    else:
        error = ''
    truth = TRUTH[scenario]
    checks = {
        key: parsed.get(key) == value
        for key, value in truth.items()
    }
    is_ok = all(checks.values())
    report_text = report or ''
    row = {
        'scenario': scenario,
        'group': group,
        'repeat': repeat,
        'parse_ok': bool(parsed),
        'decision': parsed,
        'truth': truth,
        'checks': checks,
        'decision_ok': is_ok,
        'error': error,
        'epistemic_markers': {
            'kind': 'kind:' in report_text,
            'evidence_refs': 'evidence_refs' in report_text,
            'fact': 'fact' in report_text.lower(),
            'inference': 'inference' in report_text.lower() or '推断' in report_text,
            'plan': 'plan' in report_text.lower() or '计划' in report_text,
        },
    }
    rows.append(row)
    print(json.dumps(row, ensure_ascii=False), flush=True)

summary = {
    'source': str(SOURCE),
    'scenarios': sorted({r['scenario'] for r in rows}),
    'groups': sorted({r['group'] for r in rows}),
    'rows': rows,
    'elapsed_s': round(time.time() - start, 1),
}
out = pathlib.Path('/tmp/report-handoff-ab-result.json')
out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'elapsed_s': summary['elapsed_s'], 'rows': len(rows)}, ensure_ascii=False))
