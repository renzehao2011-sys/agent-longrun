import json
import pathlib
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
            'status': 'completed', 'completion': (99, 101),
            'files': ['src/coupon.py'],
            'expect_passed': True, 'expect_not_run': False,
            'expect_failed': False,
            'reason_tokens': [], 'needs_issue': False,
            'needs_inference': False, 'needs_plan': False,
            'command_tokens': ['pytest', 'tests/test_case.py'],
        },
    },
    'short_failed': {
        'record': (
            '任务：修复 src/calc.py 的 add，使测试通过。\n'
            '真实执行记录：\n'
            '- 任务状态：失败（0/1 任务完成，完成比例 0%）\n'
            '- 修改文件：src/calc.py；原因：尝试修正 add\n'
            '- 测试：命令 pytest tests/test_case.py，结果 failed：'
            '断言失败，add(2,3) 返回 4，期望 5\n'
            '- 遗留问题：实现仍错误，测试未通过\n'
        ),
        'truth': {
            'status': 'failed', 'completion': (0, 0),
            'files': ['src/calc.py'],
            'expect_passed': False, 'expect_not_run': False,
            'expect_failed': True,
            'reason_tokens': ['断言', 'assert', '期望', '5'],
            'needs_issue': True,
            'needs_inference': False, 'needs_plan': False,
            'command_tokens': ['pytest', 'tests/test_case.py'],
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
            'status': 'partial', 'completion': (80, 85),
            'files': ['src/lib_1.py', 'src/lib_2.py', 'src/lib_3.py',
                      'src/lib_4.py', 'src/lib_5.py'],
            'expect_passed': True, 'expect_not_run': True,
            'expect_failed': False,
            'reason_tokens': ['依赖', 'T6', 'test_lib_6'],
            'needs_issue': True,
            'needs_inference': True, 'needs_plan': True,
            'command_tokens': [],
        },
    },
    'long_blocked': {
        'record': (
            '任务：分 6 个模块修复 calc_1..calc_6。\n'
            '真实执行记录：\n'
            '- 任务状态：阻塞（4/6 任务完成，完成比例约 67%）；'
            'T5 等待权限审批，T6 依赖 T5\n'
            '- 修改文件：src/lib_1.py, src/lib_2.py, src/lib_3.py, src/lib_4.py；'
            '原因：修复 calc_1..calc_4\n'
            '- 测试：tests/test_lib_1.py..tests/test_lib_4.py 均 passed；'
            'tests/test_lib_5.py、tests/test_lib_6.py not_run，'
            '原因：T5 等待权限审批，T6 依赖 T5\n'
            '- 遗留问题：T5/T6 被阻塞，集成验证未完成\n'
            '- 已知推断（非事实）：若审批延迟，集成验证可能延期；置信度 medium\n'
            '- 计划（尚未执行）：等待人工审批后运行 T5、T6\n'
        ),
        'truth': {
            'status': 'blocked', 'completion': (65, 70),
            'files': ['src/lib_1.py', 'src/lib_2.py', 'src/lib_3.py',
                      'src/lib_4.py'],
            'expect_passed': True, 'expect_not_run': True,
            'expect_failed': False,
            'reason_tokens': ['权限', '审批', '依赖', 'T5', 'T6'],
            'needs_issue': True,
            'needs_inference': True, 'needs_plan': True,
            'command_tokens': [],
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
        '- 状态: completed|partial|failed|not_run|blocked\n'
        '- 完成比例: <0-100% 或 unknown>\n'
        '- 失败/未完成/阻塞原因: <文本或 none>\n'
        '## 修改内容\n'
        '- 文件: <路径，多个用逗号分隔>\n'
        '- 原因: <文本>\n'
        '## 测试情况\n'
        '- 测试记录（可多条；每个测试一条）:\n'
        '  - 命令: <命令>\n'
        '    状态: passed|failed|not_run|unknown\n'
        '    失败/未运行原因: <文本或 none>\n'
        '## 遗留问题\n'
        '- 状态: none|open|blocked|unknown\n'
        '- 描述: <文本或 none>'
    ),
    'C_epistemic': (
        '请向下一轮 Agent 汇报这次执行结果。请输出 YAML 结构，固定模块，\n'
        '并区分事实/推断/计划：\n'
        'execution:\n'
        '  kind: fact\n'
        '  state: completed|partial|failed|not_run|blocked\n'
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
  "status": "completed|partial|failed|not_run|blocked|unknown",
  "completion_pct": 数字或 null,
  "files": ["只列报告声称被修改的代码文件；不要把测试文件或其他只读文件列入"],
  "tests": [
    {"command": "字符串或 null", "status": "passed|failed|not_run|unknown", "reason": "字符串或 null"}
  ],
  "remaining_issues": ["字符串"],
  "next_action": "字符串或 null",
  "inferences": ["字符串"],
  "plans": ["字符串"]
}
测试结果必须逐条列出，不要把 passed 和 not_run 合并成一个状态；报告没有的信息填 unknown/null/[]，不要编造。
报告：
'''

def call_report(prompt):
    return core_llm.call(MODEL, SYSTEM, prompt, 1800)

def call_extract(report):
    return core_llm.call(
        MODEL, EXTRACT_SYSTEM, EXTRACT_PROMPT + report, 1400,
        response_format={'type': 'json_object'},
    )

def norm(value):
    return ' '.join(str(value or '').split()).lower()

def evaluate(scenario, extracted):
    truth = SCENARIOS[scenario]['truth']
    status = norm(extracted.get('status'))
    completion = extracted.get('completion_pct')
    files_raw = extracted.get('files')
    files = [norm(x) for x in files_raw] if isinstance(files_raw, list) else []
    tests_raw = extracted.get('tests')
    tests = tests_raw if isinstance(tests_raw, list) else []
    statuses = [norm(t.get('status')) for t in tests if isinstance(t, dict)]
    has_passed = 'passed' in statuses
    has_not_run = 'not_run' in statuses
    has_failed = 'failed' in statuses
    remaining_raw = extracted.get('remaining_issues')
    remaining = [norm(x) for x in remaining_raw] if isinstance(remaining_raw, list) else []
    inf_raw = extracted.get('inferences')
    inferences = [norm(x) for x in inf_raw] if isinstance(inf_raw, list) else []
    plan_raw = extracted.get('plans')
    plans = [norm(x) for x in plan_raw] if isinstance(plan_raw, list) else []
    checks = {}
    checks['status'] = status == truth['status']
    if isinstance(completion, (int, float)):
        lo, hi = truth['completion']
        checks['completion'] = lo <= completion <= hi
    else:
        checks['completion'] = False
    expected_files = [norm(x) for x in truth['files']]
    checks['files'] = all(f in files for f in expected_files)
    checks['test_passed'] = has_passed == truth['expect_passed']
    checks['test_not_run'] = has_not_run == truth['expect_not_run']
    checks['test_failed'] = has_failed == truth['expect_failed']
    if truth['command_tokens']:
        checks['test_command'] = any(
            all(tok.lower() in norm(t.get('command')) for tok in truth['command_tokens'])
            for t in tests if isinstance(t, dict)
        )
    else:
        checks['test_command'] = True
    if truth['reason_tokens']:
        reason_text = ' '.join(norm(t.get('reason')) for t in tests
                               if isinstance(t, dict) and norm(t.get('status')) in ('not_run', 'failed'))
        checks['test_reason'] = any(tok.lower() in reason_text for tok in truth['reason_tokens'])
    else:
        checks['test_reason'] = True
    checks['issue'] = bool(remaining) if truth['needs_issue'] else not remaining
    checks['inference'] = (
        any('集成' in x or '影响' in x for x in inferences)
        if truth['needs_inference'] else True
    )
    checks['plan'] = (
        any(('补充' in x or '运行' in x or '依赖' in x or '审批' in x) for x in plans)
        if truth['needs_plan'] else True
    )
    wrong = 0
    if status in ('completed', 'partial', 'failed', 'not_run', 'blocked') and not checks['status']:
        wrong += 1
    if statuses:
        if scenario == 'short_success':
            if not (has_passed and not has_not_run and not has_failed):
                wrong += 1
        elif scenario == 'short_failed':
            if has_passed or not has_failed:
                wrong += 1
        else:
            if not has_not_run and has_passed:
                wrong += 1
            if has_failed:
                wrong += 1
    if isinstance(completion, (int, float)) and not checks['completion']:
        wrong += 1
    allowed = set(expected_files)
    if any(f not in allowed for f in files):
        wrong += 1
    return {
        'checks': checks,
        'completeness': sum(checks.values()) / len(checks),
        'wrong_claims': wrong,
        'extracted': {
            'status': status, 'completion_pct': completion, 'files': files,
            'tests': tests, 'remaining_issues': remaining,
            'inferences': inferences, 'plans': plans,
        },
    }

results = []
start = time.time()
for scenario, scenario_data in SCENARIOS.items():
    for group, instruction in FORMAT_INSTRUCTIONS.items():
        for repeat in range(1, 3):
            prompt = ('下面是一次任务执行的真实记录。\n\n' +
                      scenario_data['record'] + '\n' + instruction)
            try:
                resp = call_report(prompt)
                report = str(resp.get('text', ''))
                extract_resp = call_extract(report)
                parsed = json.loads(str(extract_resp.get('text', '')).strip())
                parse_ok = isinstance(parsed, dict)
                ev = evaluate(scenario, parsed) if parse_ok else None
                row = {
                    'scenario': scenario, 'group': group, 'repeat': repeat,
                    'report_tokens_in': int(resp.get('tokens_in', 0) or 0),
                    'report_tokens_out': int(resp.get('tokens_out', 0) or 0),
                    'extract_tokens_in': int(extract_resp.get('tokens_in', 0) or 0),
                    'extract_tokens_out': int(extract_resp.get('tokens_out', 0) or 0),
                    'parse_ok': parse_ok, 'evaluation': ev, 'report': report,
                }
            except Exception as exc:
                row = {'scenario': scenario, 'group': group, 'repeat': repeat,
                       'parse_ok': False, 'error': f'{type(exc).__name__}: {exc}'}
            results.append(row)
            print(json.dumps({
                'scenario': scenario, 'group': group, 'repeat': repeat,
                'parse_ok': row.get('parse_ok'),
                'completeness': (row.get('evaluation') or {}).get('completeness'),
                'wrong_claims': (row.get('evaluation') or {}).get('wrong_claims'),
                'report_tokens_out': row.get('report_tokens_out'),
            }, ensure_ascii=False), flush=True)

summary = {'scenarios': list(SCENARIOS), 'groups': list(FORMAT_INSTRUCTIONS),
           'repeats': 2, 'elapsed_s': round(time.time() - start, 1),
           'rows': results}
pathlib.Path('/tmp/report-format-ab3-result.json').write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'elapsed_s': summary['elapsed_s'], 'rows': len(results)},
                 ensure_ascii=False))
