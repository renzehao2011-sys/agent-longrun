import json
import pathlib
import shutil
import subprocess
import sys

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import build_t15_runtime, load_env_file
load_env_file()

from gate_adapter import load_manifest

EVIDENCE = pathlib.Path('/root/workspace/pap-longrun/acceptance/t15-fullruntime-2026-12-31/agent-longrun-four')
ROOT = pathlib.Path('/tmp/t15-full-agent-longrun-four')
REPO = pathlib.Path('/root/workspace/pap-longrun')
SNAP = 'd70e62a316be8ca0edcb8817403f7882d2d5ea48'
if ROOT.exists():
    shutil.rmtree(ROOT)
ROOT.mkdir(parents=True)
subprocess.run(f"git -C {REPO} archive {SNAP} | tar -x -C {ROOT}", shell=True, check=True)
for name in (
    'test_core_worker.py', 'test_core_llm.py',
    'test_core_protocol.py', 'test_core_executor_context.py',
):
    shutil.copy2(REPO / 'tests' / name, ROOT / 'tests' / name)

TASK = '''在 agent-longrun 快照中完成 4 个真实任务。只允许修改 core/worker.py、core/llm.py、core/protocol.py、core/executor.py；禁止修改 tests/、system/、协议目录。

1) core/worker.py：修改前先 need: observe core/worker.py 与 tests/test_core_worker.py 各一次，再让函数替换接受模型给出的类内缩进方法源码并支持 Class.method 目标；同时支持替换已存在的模块级/类级常量（如 HINT = ...），并补上对应行为。验证：pytest tests/test_core_worker.py -q。
2) core/llm.py：修改前先 need: observe core/llm.py 与 tests/test_core_llm.py 各一次，再让 provider 响应带回 finish_reason 与 reasoning_tokens（含离线 stub），并把明文密钥检查改为按 token 边界匹配，避免 task-input 等普通词误报；把分块读取中断等 http.client.HTTPException 也归为可重试 transport error。验证：pytest tests/test_core_llm.py -q。
3) core/protocol.py：修改前先 need: observe core/protocol.py 与 tests/test_core_protocol.py 各一次，再更新 PROTOCOL_HINT：补充模块级常量/变量的 mut 写法，并标明超过 150 行的 .py 禁止 replace。验证：pytest tests/test_core_protocol.py -q。
4) core/executor.py：修改前先 need: observe core/executor.py 与 tests/test_core_executor_context.py 各一次，再在源码内容节选被截断时注明该文件完整内容需 need: observe。验证：pytest tests/test_core_executor_context.py -q。

验收：以上测试全部通过，测试文件保持未修改。'''
(ROOT / 'task.txt').write_text(TASK, encoding='utf-8')
(EVIDENCE / 'task.txt').write_text(TASK, encoding='utf-8')
GATES = '''gates:
  - name: core_worker
    command: ["python3", "-m", "pytest", "tests/test_core_worker.py", "-q"]
    scope: ["core/worker.py"]
    cost: low
    side_effect: false
    criteria: "exit 0"
    pass_exit_codes: [0]
    timeout_s: 180
  - name: core_llm
    command: ["python3", "-m", "pytest", "tests/test_core_llm.py", "-q"]
    scope: ["core/llm.py"]
    cost: low
    side_effect: false
    criteria: "exit 0"
    pass_exit_codes: [0]
    timeout_s: 180
  - name: core_protocol
    command: ["python3", "-m", "pytest", "tests/test_core_protocol.py", "-q"]
    scope: ["core/protocol.py"]
    cost: low
    side_effect: false
    criteria: "exit 0"
    pass_exit_codes: [0]
    timeout_s: 180
  - name: core_executor_context
    command: ["python3", "-m", "pytest", "tests/test_core_executor_context.py", "-q"]
    scope: ["core/executor.py"]
    cost: low
    side_effect: false
    criteria: "exit 0"
    pass_exit_codes: [0]
    timeout_s: 180
'''
(ROOT / 'gates.yaml').write_text(GATES, encoding='utf-8')
(EVIDENCE / 'gates.yaml').write_text(GATES, encoding='utf-8')

paths = ('core/worker.py', 'core/llm.py', 'core/protocol.py', 'core/executor.py')
runtime = build_t15_runtime(
    ROOT, test_path=None, manifest=load_manifest(ROOT / 'gates.yaml'),
    headless=True, use_reviewer=True, reviewer_kind='auto',
    review_mode='every_step', paths=paths,
)
prepared = runtime.prepare(TASK, confirm=lambda draft: True, allow_assume=True)
if prepared.status != 'ready':
    result = {'snapshot_commit': SNAP, 'prepare_status': prepared.status,
              'prepare_reason': prepared.reason}
    (EVIDENCE / 'result.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(2)
run = runtime.run(max_steps=8)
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
     'tests/test_core_worker.py', 'tests/test_core_llm.py',
     'tests/test_core_protocol.py', 'tests/test_core_executor_context.py', '-q'],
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
            ['git', '-C', str(REPO), 'show', f'{SNAP}:{rel}'])
    ],
    'requirements_exists': (ROOT / 'REQUIREMENTS.md').exists(),
    'asks_exists': (ROOT / 'ASK_QUEUE.md').exists(),
}
(EVIDENCE / 'result.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(result, ensure_ascii=False, indent=2))
