import dataclasses
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import build_t15_runtime, load_env_file
load_env_file()
from gate_adapter import load_manifest

EVIDENCE = pathlib.Path('/root/workspace/pap-longrun/acceptance/t15-fullruntime-2026-12-31/agent-pap-six-attempt2-rework-t3')
ROOT = pathlib.Path('/tmp/t15-full-agent-pap-six-attempt2')
paths = ('pap/select_tools.py', 'experiments/tool_prune.py', 'pap/executor.py',
         'pap/compiler.py', 'pap/envelope.py', 'pap/run_task.py')
runtime = build_t15_runtime(
    ROOT, test_path=None, manifest=load_manifest(ROOT / 'gates.yaml'),
    headless=True, use_reviewer=True, reviewer_kind='auto',
    review_mode='every_step', paths=paths, allow_signature_change=True,
)
rolled = runtime.driver.rollback_tasks(('T3',))
plan = runtime.driver.store.load()
title = (
    'pap/executor.py 的 Worker：修改前先 need: observe pap/executor.py 与 '
    'tests/test_allowlist_scope.py 各一次，支持 mandate allowlist（allowlist 加入'
    '可写范围，denylist 仍优先）；所有写路径（act/replace_function/set_docstring）'
    '都必须先经过 _allowed，allowlist 不含目标或 denylist 命中时抛 PermissionError '
    '且文件不变。'
)
tasks = tuple(
    dataclasses.replace(t, status='active', title=title,
                        evidence=(('review_rework:T3-security',),))
    if t.id == 'T3' else t for t in plan.tasks
)
# evidence must be tuple[str], not tuple[tuple]; fix with simple tuple
tasks = tuple(
    dataclasses.replace(t, status='active', title=title, evidence=())
    if t.id == 'T3' else t for t in plan.tasks
)
saved = runtime.driver.store.save(
    dataclasses.replace(plan, tasks=tasks), actor='human',
    note='T3 rework: enforce _allowed in set_docstring (security finding)')
run = runtime.run(max_steps=2)
plan = runtime.driver.store.load()
reviews = []
for p in sorted((ROOT / 'reviews').glob('*.json')):
    d = json.loads(p.read_text(encoding='utf-8'))
    report = d.get('report') or d
    reviews.append({'file': p.name, 'review_id': report.get('review_id'),
                    'node': (report.get('node') or {}).get('id'),
                    'verdict': report.get('verdict'),
                    'findings': len(report.get('findings') or []),
                    'summary': report.get('summary')})
proc = subprocess.run(
    [sys.executable, '-m', 'pytest',
     'tests/test_select_tools.py', 'tests/test_tool_prune_recheck.py',
     'tests/test_allowlist_scope.py',
     'tests/test_compiler_risk_false_positive.py',
     'tests/test_envelope.py', 'tests/test_envelope_report.py',
     'tests/test_run_task.py', '-q'],
    cwd=ROOT, capture_output=True, text=True, timeout=300)
result = {
    'plan_revision_after_rework': saved.revision,
    'rollback_restored': list(rolled.restored),
    'rollback_conflicts': list(rolled.conflicts),
    'run_status': run.status, 'run_reason': getattr(run, 'reason', ''),
    'steps': [{'status': r.status, 'task_id': r.task_id, 'reason': r.reason}
              for r in run.steps],
    'final_tasks': [{'id': t.id, 'status': t.status, 'title': t.title,
                     'verify': getattr(t, 'verify', ''),
                     'done_when': getattr(t, 'done_when', '')}
                    for t in plan.tasks],
    'plan_revision': plan.revision, 'plan_budget': dict(plan.budget),
    'reviews': reviews, 'final_pytest_exit': proc.returncode,
    'final_pytest_tail': (proc.stdout + proc.stderr)[-2000:],
}
(EVIDENCE / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(result, ensure_ascii=False, indent=2))
