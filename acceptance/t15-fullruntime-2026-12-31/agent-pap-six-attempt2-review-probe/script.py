import json
import pathlib
import sys

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import build_t15_runtime, load_env_file
load_env_file()
from gate_adapter import load_manifest
from core import llm as core_llm
from reviewer_adapter import REVIEWER_SYSTEM

EVIDENCE = pathlib.Path('/root/workspace/pap-longrun/acceptance/t15-fullruntime-2026-12-31/agent-pap-six-attempt2-review-probe')
ROOT = pathlib.Path('/tmp/t15-full-agent-pap-six-attempt2')
LOG = EVIDENCE / 'review-calls.jsonl'
orig_call = core_llm.call

def logged_call(model, system, user, budget, **kwargs):
    out = orig_call(model, system, user, budget, **kwargs)
    is_reviewer = isinstance(system, str) and system.startswith('你是 agent-pap 的独立只读审查者')
    if is_reviewer:
        row = {
            'model': model, 'budget': budget,
            'finish_reason': out.get('finish_reason'),
            'reasoning_tokens': out.get('reasoning_tokens'),
            'tokens_out': out.get('tokens_out'),
            'text': out.get('text', ''),
        }
        with LOG.open('a', encoding='utf-8') as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + '\n')
    return out

core_llm.call = logged_call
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
    reviews.append({'file': p.name, 'review_id': report.get('review_id'),
                    'node': (report.get('node') or {}).get('id'),
                    'verdict': report.get('verdict'),
                    'findings': len(report.get('findings') or []),
                    'summary': report.get('summary')})
result = {
    'run_status': run.status, 'run_reason': getattr(run, 'reason', ''),
    'steps': [{'status': r.status, 'task_id': r.task_id, 'reason': r.reason}
              for r in run.steps],
    'final_tasks': [{'id': t.id, 'status': t.status, 'title': t.title,
                     'verify': getattr(t, 'verify', ''),
                     'done_when': getattr(t, 'done_when', '')}
                    for t in plan.tasks],
    'plan_revision': plan.revision, 'plan_budget': dict(plan.budget),
    'reviews': reviews, 'cost_components': summary['by_component'],
    'tokens': summary['total'],
}
(EVIDENCE / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(result, ensure_ascii=False, indent=2))
