import json
import pathlib
import shutil
import subprocess
import sys

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import build_t15_runtime, load_env_file
load_env_file()

from gate_adapter import load_manifest

EVIDENCE = pathlib.Path('/root/workspace/pap-longrun/acceptance/t15-fullruntime-2026-12-31/agent-pap-six-attempt2')
ROOT = pathlib.Path('/tmp/t15-full-agent-pap-six-attempt2')
PAP = pathlib.Path('/root/workspace/agent-pap')
SNAP = 'eb61947e9e5f8f43e463c2df494f91ddb077eac0'
if ROOT.exists():
    shutil.rmtree(ROOT)
ROOT.mkdir(parents=True)
subprocess.run(f"git -C {PAP} archive {SNAP} | tar -x -C {ROOT}", shell=True, check=True)
for name in (
    'test_select_tools.py', 'test_tool_prune_recheck.py',
    'test_allowlist_scope.py', 'test_compiler_risk_false_positive.py',
    'test_envelope.py', 'test_envelope_report.py', 'test_run_task.py',
):
    shutil.copy2(PAP / 'tests' / name, ROOT / 'tests' / name)

TASK = '''在旧版本 agent-pap 快照中完成 6 个真实任务。只允许修改 pap/select_tools.py、experiments/tool_prune.py、pap/executor.py、pap/compiler.py、pap/envelope.py、pap/run_task.py；禁止修改 tests/、system/、protocol/。

1) pap/select_tools.py：修改前先 need: observe pap/select_tools.py 与 tests/test_select_tools.py 各一次，再实现 CORE_TOOLS 与 select_with_core(task, tools, limit=None, core=CORE_TOOLS)（核心 observe/act/verify 永不丢，limit 是总上限，limit=0 只保留核心）。验证：pytest tests/test_select_tools.py -q。
2) experiments/tool_prune.py：修改前先 need: observe experiments/tool_prune.py 与 tests/test_tool_prune_recheck.py 各一次，再实现 condition_tools/condition_block/run/main 三条件并写 experiments/results/tool_prune_recheck.json。验证：pytest tests/test_tool_prune_recheck.py -q。
3) pap/executor.py 的 Worker：修改前先 need: observe tests/test_allowlist_scope.py 一次，支持 mandate allowlist（allowlist 加入可写范围，denylist 仍优先），使 tests/test_allowlist_scope.py 通过。验证：pytest tests/test_allowlist_scope.py -q。
4) pap/compiler.py：修改前先 need: observe pap/compiler.py 与 tests/test_compiler_risk_false_positive.py 各一次，再修复 compile_intent：代码标识（引号/反引号里的 verify、L2 词，以及 verify=True/verify=False 等关键字参数）不得误判为 verify/删除；否定句保护必须同时覆盖 verify 和删除两侧（不用验证/不要跑测试不得判 verify；否定词后若出现新的动作词、“而是/但/然后/再”或句点，旧否定失效，不能把“不要删 A 而是删除 src/b.py”漏判成 L1）；_risk_safe 也先剔除引号/反引号代码；旧 _intent/_risk 与 compile_intent 使用同一口径（或删除未使用的旧函数）。保持 tests/test_compiler_risk_false_positive.py 全部通过。验证：pytest tests/test_compiler_risk_false_positive.py -q。
5) pap/envelope.py：修改前先 need: observe pap/envelope.py、tests/test_envelope.py 与 tests/test_envelope_report.py 各一次，再修复 envelope 校验：分区顺序必须 META/DELTA/NOTE；报告四字段必须成组完整且 parse 回读保留；代码块在 NOTE 后不算 NOTE 内容；NOTE 超 120 字拒绝。验证：pytest tests/test_envelope.py tests/test_envelope_report.py -q。
6) pap/run_task.py：修改前先 need: observe pap/run_task.py 与 tests/test_run_task.py 各一次，再修复 HINT：给 v_lean 输出补上七行 META 字段模板（s/conf/next/intent/tokens_used/verify/artifacts）与三区模板。验证：pytest tests/test_run_task.py -q。

验收：以上测试全部通过，测试文件保持未修改。'''
(ROOT / 'task.txt').write_text(TASK, encoding='utf-8')
(EVIDENCE / 'task.txt').write_text(TASK, encoding='utf-8')
GATES = '''gates:
  - name: r2_select_tools
    command: ["python3", "-m", "pytest", "tests/test_select_tools.py", "-q"]
    scope: ["pap/select_tools.py"]
    cost: low
    side_effect: false
    criteria: "exit 0"
    pass_exit_codes: [0]
    timeout_s: 180
  - name: r2_tool_prune
    command: ["python3", "-m", "pytest", "tests/test_tool_prune_recheck.py", "-q"]
    scope: ["experiments/tool_prune.py"]
    cost: low
    side_effect: false
    criteria: "exit 0"
    pass_exit_codes: [0]
    timeout_s: 180
  - name: allowlist_scope
    command: ["python3", "-m", "pytest", "tests/test_allowlist_scope.py", "-q"]
    scope: ["pap/executor.py"]
    cost: low
    side_effect: false
    criteria: "exit 0"
    pass_exit_codes: [0]
    timeout_s: 180
  - name: compiler_risk
    command: ["python3", "-m", "pytest", "tests/test_compiler_risk_false_positive.py", "-q"]
    scope: ["pap/compiler.py"]
    cost: low
    side_effect: false
    criteria: "exit 0"
    pass_exit_codes: [0]
    timeout_s: 180
  - name: envelope_contract
    command: ["python3", "-m", "pytest", "tests/test_envelope.py", "tests/test_envelope_report.py", "-q"]
    scope: ["pap/envelope.py"]
    cost: low
    side_effect: false
    criteria: "exit 0"
    pass_exit_codes: [0]
    timeout_s: 180
  - name: run_task_hint
    command: ["python3", "-m", "pytest", "tests/test_run_task.py", "-q"]
    scope: ["pap/run_task.py"]
    cost: low
    side_effect: false
    criteria: "exit 0"
    pass_exit_codes: [0]
    timeout_s: 180
'''
(ROOT / 'gates.yaml').write_text(GATES, encoding='utf-8')
(EVIDENCE / 'gates.yaml').write_text(GATES, encoding='utf-8')

paths = ('pap/select_tools.py', 'experiments/tool_prune.py', 'pap/executor.py',
         'pap/compiler.py', 'pap/envelope.py', 'pap/run_task.py')
runtime = build_t15_runtime(
    ROOT, test_path=None, manifest=load_manifest(ROOT / 'gates.yaml'),
    headless=True, use_reviewer=True, reviewer_kind='auto',
    review_mode='every_step', paths=paths, allow_signature_change=True,
)
prepared = runtime.prepare(TASK, confirm=lambda draft: True, allow_assume=True)
if prepared.status != 'ready':
    result = {'snapshot_commit': SNAP, 'prepare_status': prepared.status,
              'prepare_reason': prepared.reason}
    (EVIDENCE / 'result.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(2)
run = runtime.run(max_steps=12)
plan = runtime.driver.store.load()
summary = runtime.cost_ledger.summary()
reviews = []
for p in sorted((ROOT / 'reviews').glob('*.json')):
    d = json.loads(p.read_text(encoding='utf-8'))
    report = d.get('report') or d
    reviews.append({
        'file': p.name, 'review_id': report.get('review_id'),
        'node': (report.get('node') or {}).get('id'),
        'verdict': report.get('verdict'),
        'findings': len(report.get('findings') or []),
        'summary': report.get('summary'),
    })
proc = subprocess.run(
    [sys.executable, '-m', 'pytest',
     'tests/test_select_tools.py', 'tests/test_tool_prune_recheck.py',
     'tests/test_allowlist_scope.py',
     'tests/test_compiler_risk_false_positive.py',
     'tests/test_envelope.py', 'tests/test_envelope_report.py',
     'tests/test_run_task.py', '-q'],
    cwd=ROOT, capture_output=True, text=True, timeout=300,
)
result = {
    'snapshot_commit': SNAP, 'prepare_status': prepared.status,
    'run_status': run.status, 'run_reason': getattr(run, 'reason', ''),
    'steps': [{'status': r.status, 'task_id': r.task_id, 'reason': r.reason}
              for r in run.steps],
    'final_tasks': [
        {'id': t.id, 'status': t.status, 'title': t.title,
         'verify': getattr(t, 'verify', ''),
         'done_when': getattr(t, 'done_when', '')}
        for t in plan.tasks
    ],
    'plan_revision': plan.revision, 'plan_budget': dict(plan.budget),
    'reviews': reviews, 'cost_components': summary['by_component'],
    'tokens': summary['total'], 'final_pytest_exit': proc.returncode,
    'final_pytest_tail': (proc.stdout + proc.stderr)[-2000:],
    'files_changed': [
        rel for rel in paths
        if (ROOT / rel).read_bytes() != subprocess.check_output(
            ['git', '-C', str(PAP), 'show', f'{SNAP}:{rel}'])
    ],
    'requirements_exists': (ROOT / 'REQUIREMENTS.md').exists(),
    'asks_exists': (ROOT / 'ASK_QUEUE.md').exists(),
}
(EVIDENCE / 'result.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(result, ensure_ascii=False, indent=2))
