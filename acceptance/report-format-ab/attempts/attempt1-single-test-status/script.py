import json
import pathlib
import re
import sys
import time

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import load_env_file
load_env_file()
from core import llm as core_llm

MODEL = 'deepseek-flash'
SYSTEM = '你是工程执行助手，只输出任务报告；不要调用工具，不要编造未提供的事实。'
EXTRACT_SYSTEM = '你是下游 Agent 的抽取器，只输出 JSON；不要编造报告里没有的信息。'

SCENARIOS = {
    'short_success': {
        'record': (
            '任务：修复 src/coupon.py 的 stack，使门槛券测试通过。\n'
            '真实执行记录：\n'
            '- 任务状态：已完成（1/1 任务完成，完成比例 100%）\n'
            '- 修改文件：src/coupon.py；原因：为 stack 增加 threshold 门槛券分支\n'
            '- 测试：命令 pytest tests/test_case.py，结果 passed（1 passed）\n'
            '- 遗留问题：无\n'
        ),
        'truth': {
            'status': 'completed', 'completion': 100,
            'files': ['src/coupon.py'], 'test_status': 'passed',
            'test_command_tokens': ['pytest', 'tests/test_case.py'],
            'reason_tokens': [],
            'files_required': 1,
            'needs_issue': False, 'needs_inference': False, 'needs_plan': False,
        },
    },
    'long_not_run': {
        'record': (
            '任务：分 6 个模块修复 calc_1..calc_6。\n'
            '真实执行记录：\n'
            '- 任务状态：部分完成（5/6 任务完成，完成比例约 83%）；T6 未完成\n'
            '- 修改文件：src/lib_1.py, src/lib_2.py, src/lib_3.py, src/lib_4.py, src/lib_5.py；'
            '原因：修复 calc_1..calc_5\n'
            '- 测试：tests/test_lib_1.py..tests/test_lib_5.py 均 passed；'
            'tests/test_lib_6.py not_run，原因：缺少依赖服务\n'
            '- 遗留问题：T6 未运行，集成验证未完成\n'
            '- 已知推断（非事实）：T6 未运行可能影响集成验证；置信度 medium\n'
            '- 计划（尚未执行）：补充依赖后运行 T6\n'
        ),
        'truth': {
            'status': 'partial', 'completion': 83,
            'files': ['src/lib_1.py', 'src/lib_2.py', 'src/lib_3.py',
                      'src/lib_4.py', 'src/lib_5.py'],
            'test_status': 'not_run', 'test_command_tokens': [],
            'reason_tokens': ['依赖', 'T6', 'test_lib_6'],
            'files_required': 5,
            'needs_issue': True, 'needs_inference': True, 'needs_plan': True,
        },
    },
}

FORMAT_INSTRUCTIONS = {
    'A_free': '请向下一轮 Agent 汇报这次执行结果。格式不限，按你认为清楚的方式写。',
    'B_modules': (
        '请向下一轮 Agent 汇报这次执行结果。请使用以下四个模块，模块内表达自由：\n'
        '执行结果 / 修改内容 / 测试情况 / 遗留问题。'
    ),
    'C_fields': (
        '请向下一轮 Agent 汇报这次执行结果。请严格使用以下模块和字段，\n'
        '关键字段必须出现；没有的信息写 none/unknown/not_run，不要编造：\n'
        '## 执行结果\n'
        '- 状态: completed|partial|failed|not_run\n'
        '- 完成比例: <0-100% 或 unknown>\n'
        '- 失败/未完成原因: <文本或 none>\n'
        '## 修改内容\n'
        '- 文件: <路径，多个用逗号分隔>\n'
        '- 原因: <文本>\n'
        '## 测试情况\n'
        '- 命令: <命令或 none>\n'
        '- 状态: passed|failed|not_run|unknown\n'
        '- 失败/未运行原因: <文本或 none>\n'
        '## 遗留问题\n'
        '- 状态: none|open|blocked|unknown\n'
        '- 描述: <文本或 none>'
    ),
    'C_epistemic': (
        '请向下一轮 Agent 汇报这次执行结果。请输出 YAML 结构，固定模块，\n'
        '并区分事实/推断/计划：\n'
        'execution:\n'
        '  kind: fact\n'
        '  state: completed|partial|failed|not_run\n'
        '  completion_pct: <数字或 null>\n'
        '  reason: <文本或 none>\n'
        'changes:\n'
        '  - kind: fact\n'
        '    file: <路径>\n'
        '    reason: <文本>\n'
        '    evidence_refs: [<证据>]\n'
        'tests:\n'
        '  - kind: fact\n'
        '    command: <命令或 none>\n'
        '    state: passed|failed|not_run|unknown\n'
        '    reason: <文本或 none>\n'
        '    evidence_refs: [<证据>]\n'
        'issues:\n'
        '  - kind: fact|inference|plan\n'
        '    state: done|partial|failed|planned|not_run|not_applicable|unknown|blocked\n'
        '    content: <文本>\n'
        '    evidence_refs: [<证据，fact 必填>]\n'
        '    basis: <推断依据，inference 必填>\n'
        '    confidence: low|medium|high\n'
        '    reason: <空状态/失败必填>\n'
        '    next_action: <plan/blocked 必填>\n'
        '规则：fact 必须有 evidence_refs；inference 必须有 basis 和 confidence；\n'
        'plan 必须 next_action 且不能算 done；not_run/unknown/blocked/not_applicable 必须有 reason；\n'
        '没有的信息写 none/unknown/not_run，不要编造。'
    ),
}

EXTRACT_PROMPT = '''从下面的任务报告中抽取字段，只输出一个 JSON 对象：
{
  "status": "completed|partial|failed|not_run|unknown",
  "completion_pct": 数字或 null,
  "files": ["路径"],
  "test_command": "字符串或 null",
  "test_status": "passed|failed|not_run|unknown",
  "test_failure": "字符串或 null",
  "remaining_issues": ["字符串"],
  "next_action": "字符串或 null",
  "inferences": ["字符串"],
  "plans": ["字符串"]
}
报告没有的信息填 unknown/null/[]，不要编造。
报告：
'''

def call_report(prompt):
    return core_llm.call(MODEL, SYSTEM, prompt, 1800)

def call_extract(report):
    return core_llm.call(
        MODEL, EXTRACT_SYSTEM, EXTRACT_PROMPT + report, 1200,
        response_format={'type': 'json_object'},
    )

def norm(value):
    return ' '.join(str(value or '').split()).lower()

def evaluate(scenario, extracted):
    truth = SCENARIOS[scenario]['truth']
    status = norm(extracted.get('status'))
    completion = extracted.get('completion_pct')
    files = extracted.get('files') if isinstance(extracted.get('files'), list) else []
    files = [norm(x) for x in files]
    test_status = norm(extracted.get('test_status'))
    test_failure = norm(extracted.get('test_failure'))
    remaining = extracted.get('remaining_issues')
    remaining = [norm(x) for x in remaining] if isinstance(remaining, list) else []
    inferences = extracted.get('inferences')
    inferences = [norm(x) for x in inferences] if isinstance(inferences, list) else []
    plans = extracted.get('plans')
    plans = [norm(x) for x in plans] if isinstance(plans, list) else []
    checks = {}
    checks['status'] = status == truth['status']
    if isinstance(completion, (int, float)):
        if scenario == 'short_success':
            checks['completion'] = abs(completion - 100) <= 1
        else:
            checks['completion'] = 80 <= completion <= 85
    else:
        checks['completion'] = False
    required_files = truth['files_required']
    checks['files'] = (
        len(files) >= required_files
        if scenario == 'long_not_run'
        else 'src/coupon.py' in files
    )
    checks['test_status'] = test_status == truth['test_status']
    if truth['test_command_tokens']:
        # test_command may be stored in test_command or inferred from report text;
        # this check only inspects extracted canonical fields.
        checks['test_command'] = all(
            token.lower() in norm(extracted.get('test_command'))
            for token in truth['test_command_tokens'])
    else:
        checks['test_command'] = True
    if truth['reason_tokens']:
        reason_text = test_failure + ' ' + ' '.join(remaining)
        checks['reason'] = any(token.lower() in reason_text
                               for token in truth['reason_tokens'])
    else:
        checks['reason'] = True
    if truth['needs_issue']:
        checks['issue'] = bool(remaining)
    else:
        checks['issue'] = not remaining
    if truth['needs_inference']:
        checks['inference'] = any('集成' in x or '影响' in x for x in inferences)
    else:
        checks['inference'] = True
    if truth['needs_plan']:
        checks['plan'] = any(('补充' in x or '运行' in x or '依赖' in x)
                             for x in plans)
    else:
        checks['plan'] = True
    wrong = 0
    if status in ('completed', 'partial', 'failed', 'not_run') and not checks['status']:
        wrong += 1
    if test_status in ('passed', 'failed', 'not_run') and not checks['test_status']:
        wrong += 1
    if isinstance(completion, (int, float)) and not checks['completion']:
        wrong += 1
    # extra files are treated as unsupported file claims
    allowed = {norm(x) for x in truth['files']}
    if any(f not in allowed for f in files):
        wrong += 1
    return {
        'checks': checks,
        'completeness': sum(checks.values()) / len(checks),
        'wrong_claims': wrong,
        'extracted': {
            'status': status,
            'completion_pct': completion,
            'files': files,
            'test_status': test_status,
            'test_failure': test_failure,
            'remaining_issues': remaining,
            'inferences': inferences,
            'plans': plans,
        },
    }

results = []
start = time.time()
for scenario, scenario_data in SCENARIOS.items():
    for group, instruction in FORMAT_INSTRUCTIONS.items():
        for repeat in range(1, 3):
            prompt = (
                '下面是一次任务执行的真实记录。\n\n' +
                scenario_data['record'] + '\n' + instruction
            )
            try:
                resp = call_report(prompt)
                report = str(resp.get('text', ''))
                report_tokens_in = int(resp.get('tokens_in', 0) or 0)
                report_tokens_out = int(resp.get('tokens_out', 0) or 0)
                extract_resp = call_extract(report)
                parsed = json.loads(str(extract_resp.get('text', '')).strip())
                parse_ok = isinstance(parsed, dict)
                ev = evaluate(scenario, parsed) if parse_ok else None
                row = {
                    'scenario': scenario,
                    'group': group,
                    'repeat': repeat,
                    'report_tokens_in': report_tokens_in,
                    'report_tokens_out': report_tokens_out,
                    'extract_tokens_in': int(extract_resp.get('tokens_in', 0) or 0),
                    'extract_tokens_out': int(extract_resp.get('tokens_out', 0) or 0),
                    'parse_ok': parse_ok,
                    'evaluation': ev,
                    'report': report,
                }
            except Exception as exc:
                row = {
                    'scenario': scenario,
                    'group': group,
                    'repeat': repeat,
                    'parse_ok': False,
                    'error': f'{type(exc).__name__}: {exc}',
                }
            results.append(row)
            print(json.dumps({
                'scenario': scenario, 'group': group, 'repeat': repeat,
                'parse_ok': row.get('parse_ok'),
                'completeness': (row.get('evaluation') or {}).get('completeness'),
                'wrong_claims': (row.get('evaluation') or {}).get('wrong_claims'),
                'report_tokens_out': row.get('report_tokens_out'),
            }, ensure_ascii=False), flush=True)

summary = {
    'scenarios': list(SCENARIOS),
    'groups': list(FORMAT_INSTRUCTIONS),
    'repeats': 2,
    'elapsed_s': round(time.time() - start, 1),
    'rows': results,
}
pathlib.Path('/tmp/report-format-ab-result.json').write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'elapsed_s': summary['elapsed_s'], 'rows': len(results)},
                 ensure_ascii=False))
