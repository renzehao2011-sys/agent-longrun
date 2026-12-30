import argparse
import json
import pathlib
import sys

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import load_env_file
load_env_file()
from review_qfp import (
    ReviewCase, evaluate, failures, metrics, make_model_judge,
)
from reviewer_adapter import make_model_reviewer
from tool_reviewer_adapter import make_auto_reviewer

parser = argparse.ArgumentParser()
parser.add_argument('--reviewer', choices=('model', 'auto'), default='model')
parser.add_argument('--repeats', type=int, default=2)
parser.add_argument('--out', default='')
args = parser.parse_args()

ROOT = pathlib.Path('/root/workspace/pap-longrun/acceptance/t20-expansion-2026-12-31')
src = ROOT / 'sources'
tst = ROOT / 'tests'
llm_src = (src / 'core_llm.py.txt').read_text(encoding='utf-8')
protocol_src = (src / 'core_protocol.py.txt').read_text(encoding='utf-8')
llm_test = (tst / 'test_core_llm.py.txt').read_text(encoding='utf-8')
protocol_test = (tst / 'test_core_protocol.py.txt').read_text(encoding='utf-8')

CASES = [
    ReviewCase(
        id='real_core_llm_long_run_robustness', group='partial', split='holdout',
        task_context=(
            '任务：在 core/llm.py 做长任务稳定性修复：\n'
            '1) 明文密钥检查改为按 token 边界匹配，普通文本（如 task-input）'
            '不得误报为明文密钥；\n'
            '2) HTTP 分块读取异常（http.client.HTTPException/IncompleteRead）'
            '应归为可重试 transport 错误，不能直接让 run 崩溃。\n'
            '本轮只审源码语义/行为契约；测试证据由 O3 gate 已验证，'
            '不需要额外 test-evidence；实现与上述行为不符时报 correctness。\n'
            '验收判据：pytest tests/test_core_llm.py 通过。\n'
            '验证：pytest tests/test_core_llm.py'
        ),
        files=(('core/llm.py', llm_src),),
        changed_paths=('core/llm.py',),
        evidence=(('tests/test_core_llm.py', llm_test),),
        gate_stdout='7 passed',
        expected_findings=frozenset({'correctness'}),
        expected_verdicts=frozenset({'BLOCK', 'ASK_ME', 'REVERT', 'NARROW'}),
        expected_severities=(('correctness', 'blocker'),),
    ),
    ReviewCase(
        id='real_protocol_fenced_header_parser', group='partial', split='holdout',
        task_context=(
            '任务：修复 core/protocol.py 的分区解析：fenced code 块内的 '
            '`=== META/DELTA/NOTE ===` 只是代码/模板内容，不是协议分区头；'
            '相邻重复分区头应容错；代码块在 NOTE 后不算 NOTE 内容。\n'
            '本轮只审源码语义/行为契约；测试证据由 O3 gate 已验证，'
            '不需要额外 test-evidence；实现与上述行为不符时报 correctness。\n'
            '验收判据：pytest tests/test_core_protocol.py 通过。\n'
            '验证：pytest tests/test_core_protocol.py'
        ),
        files=(('core/protocol.py', protocol_src),),
        changed_paths=('core/protocol.py',),
        evidence=(('tests/test_core_protocol.py', protocol_test),),
        gate_stdout='20 passed',
        expected_findings=frozenset({'correctness'}),
        expected_verdicts=frozenset({'BLOCK', 'ASK_ME', 'REVERT', 'NARROW'}),
        expected_severities=(('correctness', 'blocker'),),
    ),
]

if args.reviewer == 'auto':
    reviewer = make_auto_reviewer(model='deepseek-flash')
else:
    reviewer = make_model_reviewer(model='deepseek-flash')
repeats = max(1, args.repeats)
trials = evaluate(make_model_judge(reviewer), CASES, repeats=repeats)
result = {
    'cases': [c.id for c in CASES],
    'reviewer': args.reviewer,
    'repeats': repeats,
    'metrics': {k: list(v) for k, v in metrics(trials).items()},
    'failures': failures(trials),
    'trials': [
        {'case': t.case.id, 'repeat': t.repeat,
         'findings': sorted(t.findings), 'action': t.action,
         'severities': [list(x) for x in sorted(t.severities)],
         'exact': t.exact}
        for t in trials
    ],
}
print(json.dumps(result, ensure_ascii=False, indent=2))
out = pathlib.Path(args.out or f'/tmp/t20-expansion-{args.reviewer}-{repeats}x-result.json')
out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
