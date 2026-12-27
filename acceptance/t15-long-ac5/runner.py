import argparse
import json
import os
import pathlib
import signal
import sys

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import build_t15_runtime, load_env_file
load_env_file()
from gate_adapter import load_manifest

ap = argparse.ArgumentParser()
ap.add_argument('--phase', choices=('kill', 'resume'), required=True)
ap.add_argument('--root', required=True)
args = ap.parse_args()
root = pathlib.Path(args.root)
task_text = (root / 'task.txt').read_text(encoding='utf-8')
runtime = build_t15_runtime(
    root, test_path=None, manifest=load_manifest(root / 'gates.yaml'),
    headless=True, use_reviewer=True, reviewer_kind='auto',
    review_mode='every_step',
)

def log(path, data):
    with (root / path).open('a', encoding='utf-8') as fh:
        fh.write(json.dumps(data, ensure_ascii=False) + '\n')
        fh.flush()
        os.fsync(fh.fileno())

original_executor = runtime.driver.executor
def tracking_executor(request):
    log('executor.calls.jsonl', {
        'phase': args.phase, 'task_id': request.task.id,
        'plan_revision': request.plan.revision,
    })
    return original_executor(request)
runtime.driver.executor = tracking_executor

original_reviewer = runtime.driver.reviewer
if args.phase == 'kill':
    def killing_reviewer(request):
        log('review.attempts.jsonl', {
            'phase': 'kill', 'node_id': request.node_id,
            'action': 'SIGKILL before real O4',
        })
        (root / 'ac5-killed.marker').write_text(
            request.node_id, encoding='utf-8')
        os.kill(os.getpid(), signal.SIGKILL)
    runtime.driver.reviewer = killing_reviewer
else:
    def tracking_reviewer(request):
        log('review.attempts.jsonl', {
            'phase': 'resume', 'node_id': request.node_id,
        })
        return original_reviewer(request)
    runtime.driver.reviewer = tracking_reviewer

if args.phase == 'kill':
    prepared = runtime.prepare(task_text, confirm=lambda draft: True, allow_assume=True)
    print(json.dumps({'prepared': prepared.status}, ensure_ascii=False))
    run = runtime.run(max_steps=10)
    result = {
        'phase': 'kill',
        'run_status': run.status,
        'steps': [{'status': s.status, 'task_id': s.task_id, 'reason': s.reason}
                  for s in run.steps],
    }
else:
    run = runtime.run(max_steps=10)
    plan = runtime.driver.store.load()
    summary = runtime.cost_ledger.summary()
    result = {
        'phase': 'resume',
        'run_status': run.status,
        'run_reason': run.reason,
        'steps': [{'status': s.status, 'task_id': s.task_id, 'reason': s.reason}
                  for s in run.steps],
        'final_tasks': [{'id': t.id, 'status': t.status} for t in plan.tasks],
        'cost_components': summary['by_component'],
        'tokens': summary['total'],
    }
(root / f'{args.phase}-result.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(result, ensure_ascii=False))
