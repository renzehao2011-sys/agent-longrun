import json
import pathlib
import sys

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import build_t15_runtime, load_env_file
load_env_file()
from gate_adapter import load_manifest

EVIDENCE = pathlib.Path('/root/workspace/pap-longrun/acceptance/t15-fullruntime-2026-12-31/agent-pap-six-attempt2-resume2')
ROOT = pathlib.Path('/tmp/t15-full-agent-pap-six-attempt2')
paths = ('pap/select_tools.py', 'experiments/tool_prune.py', 'pap/executor.py',
         'pap/compiler.py', 'pap/envelope.py', 'pap/run_task.py')
runtime = build_t15_runtime(
    ROOT, test_path=None, manifest=load_manifest(ROOT / 'gates.yaml'),
    headless=True, use_reviewer=True, reviewer_kind='auto',
    review_mode='every_step', paths=paths, allow_signature_change=True,
)
run = runtime.run(max_steps=4)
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
result = {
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
    'tokens': summary['total'],
    'final_pytest_exit': __import__('subprocess').run(
        [sys.executable, '-m', 'pytest',
         'tests/test_select_tools.py', 'tests/test_tool_prune_recheck.py',
         'tests/test_allowlist_scope.py',
         'tests/test_compiler_risk_false_positive.py',
         'tests/test_envelope.py', 'tests/test_envelope_report.py',
         'tests/test_run_task.py', '-q'],
        cwd=ROOT, capture_output=True, text=True, timeout=300).returncode,
    'final_pytest_tail': (__import__('subprocess').run(
        [sys.executable, '-m', 'pytest',
         'tests/test_select_tools.py', 'tests/test_tool_prune_recheck.py',
         'tests/test_allowlist_scope.py',
         'tests/test_compiler_risk_false_positive.py',
         'tests/test_envelope.py', 'tests/test_envelope_report.py',
         'tests/test_run_task.py', '-q'],
        cwd=ROOT, capture_output=True, text=True, timeout=300).stdout)[-2000:],
    'files_changed': [
        rel for rel in paths
        if (ROOT / rel).read_text(encoding='utf-8') !=
        __import__('subprocess').check_output(
            ['git', '-C', '/root/workspace/agent-pap', 'show',
             f'eb61947e9e5f8f43e463c2df494f91ddb077eac0:{rel}'], text=True)
    ],
}
(EVIDENCE / 'result.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(result, ensure_ascii=False, indent=2))
