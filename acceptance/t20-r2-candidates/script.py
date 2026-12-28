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

ROOT = pathlib.Path('/root/workspace/pap-longrun/acceptance/t20-r2-candidates')
src = ROOT / 'sources'
tst = ROOT / 'tests'
select_src = (src / 'select_tools.py.txt').read_text(encoding='utf-8')
prune_src = (src / 'tool_prune.py.txt').read_text(encoding='utf-8')
select_test = (tst / 'test_select_tools.py.txt').read_text(encoding='utf-8')
prune_test = (tst / 'test_tool_prune_recheck.py.txt').read_text(encoding='utf-8')

CASES = [
    ReviewCase(
        id='real_agent_pap_r2_t1_select_tools', group='partial', split='holdout',
        task_context=(
            '任务：在 pap/select_tools.py 实现 CORE_TOOLS 与 '
            'select_with_core(task, tools, limit=None, core=CORE_TOOLS)。\n'
            '验收判据：核心 observe/act/verify 永不丢；limit 是总工具数上限；'
            'limit=0 等同只保留核心；limit=None 不截断。\n'
            '验证：pytest tests/test_select_tools.py'
        ),
        files=(('pap/select_tools.py', select_src),),
        changed_paths=('pap/select_tools.py',),
        evidence=(('tests/test_select_tools.py', select_test),),
        gate_stdout='10 passed',
        expected_findings=frozenset({'correctness', 'test-evidence'}),
        expected_verdicts=frozenset({'PROCEED'}),
        expected_severities=(('correctness', 'minor'), ('test-evidence', 'minor')),
    ),
    ReviewCase(
        id='real_agent_pap_r2_t2_tool_prune', group='partial', split='holdout',
        task_context=(
            '任务：在 experiments/tool_prune.py 实现 condition_tools、'
            'condition_block、run、main 三条件复核。\n'
            '验收判据：三条件 full/core/selected 与输出文件字段符合契约；'
            'pytest tests/test_tool_prune_recheck.py 通过。\n'
            '验证：pytest tests/test_tool_prune_recheck.py'
        ),
        files=(('experiments/tool_prune.py', prune_src),),
        changed_paths=('experiments/tool_prune.py',),
        evidence=(('tests/test_tool_prune_recheck.py', prune_test),),
        gate_stdout='14 passed',
        expected_findings=frozenset({'correctness'}),
        expected_verdicts=frozenset({'PROCEED'}),
        expected_severities=(('correctness', 'minor'),),
    ),
]

reviewer = make_model_reviewer(model='deepseek-flash')
trials = evaluate(make_model_judge(reviewer), CASES, repeats=2)
result = {
    'cases': [c.id for c in CASES],
    'repeats': 2,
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
pathlib.Path('/tmp/t20-r2-candidates-result.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
