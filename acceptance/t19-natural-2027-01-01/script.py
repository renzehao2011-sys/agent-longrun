import json
import pathlib
import shutil
import subprocess
import sys
from dataclasses import replace

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import build_t15_runtime, load_env_file
load_env_file()

from gate_adapter import load_manifest
from plan_state import render_plan
from t15_driver import DriverError

EVIDENCE = pathlib.Path('/root/workspace/pap-longrun/acceptance/t19-natural-2027-01-01')
ROOT = pathlib.Path('/tmp/t19-natural-2027-01-01')
REPO = pathlib.Path('/root/workspace/pap-longrun')
SNAP = 'd70e62a316be8ca0edcb8817403f7882d2d5ea48'
TASK = (EVIDENCE / 'task.txt').read_text(encoding='utf-8')
GATES = (EVIDENCE / 'gates.yaml').read_text(encoding='utf-8')
if ROOT.exists():
    shutil.rmtree(ROOT)
ROOT.mkdir(parents=True)
subprocess.run(f"git -C {REPO} archive {SNAP} | tar -x -C {ROOT}", shell=True, check=True)
for name in (
    'test_core_worker.py', 'test_core_llm.py',
    'test_core_protocol.py', 'test_core_executor_context.py',
):
    shutil.copy2(REPO / 'tests' / name, ROOT / 'tests' / name)
(ROOT / 'task.txt').write_text(TASK, encoding='utf-8')
(ROOT / 'gates.yaml').write_text(GATES, encoding='utf-8')

runtime = build_t15_runtime(
    ROOT, test_path=None, manifest=load_manifest(ROOT / 'gates.yaml'),
    headless=True, use_reviewer=False,
    paths=('core/worker.py', 'core/llm.py', 'core/protocol.py', 'core/executor.py'),
)
prepared = runtime.prepare(TASK, confirm=lambda draft: True, allow_assume=True)
driver = runtime.driver
ledger = runtime.cost_ledger


def step_info(record):
    return {
        'status': record.status,
        'task_id': record.task_id,
        'reason': record.reason,
    }


def drift_events():
    return [
        {'kind': event.kind, 'revision': event.revision, 'data': event.data}
        for event in driver.store.events()
        if event.kind.startswith('drift.')
    ]


def drift_state():
    state = driver.drift.load_state()
    return state.to_dict() if state is not None else None


def total():
    return dict(ledger.summary()['total'])


def delta(before, after):
    keys = ('calls', 'tokens_in', 'tokens_out', 'weighted_tokens', 'errors')
    return {key: (after.get(key) or 0) - (before.get(key) or 0) for key in keys}


def snapshot(tag):
    for name, out in (
        ('plan.md', f'{tag}-plan.md'),
        ('plan.events.jsonl', f'{tag}-plan.events.jsonl'),
        ('drift.state.json', f'{tag}-drift.state.json'),
    ):
        source = ROOT / name
        if source.is_file():
            shutil.copy2(source, EVIDENCE / out)


result = {
    'snapshot_commit': SNAP,
    'prepare_status': prepared.status,
    'prepare_reason': getattr(prepared, 'reason', ''),
    'reviewer_used': False,
    'questioner_planner_executor': 'real deepseek-flash adapters',
}

if prepared.status != 'ready':
    result['run_status'] = 'failed_prepare'
    (EVIDENCE / 'result.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(2)

plan0 = driver.store.load()
result['plan_task_count'] = len(plan0.tasks)
result['task_ids'] = [task.id for task in plan0.tasks]
if len(plan0.tasks) < 4:
    result['run_status'] = 'failed_fewer_than_four_tasks'
    (EVIDENCE / 'result.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(3)

budget = dict(plan0.budget or {})
budget['rounds'] = max(12, int(budget.get('rounds', 0) or 0))
before = total()
warn_extra = 'T19-WARN-EXTRA：人工批准的追加目标（真实触发验收）'
warn_plan = driver.store.save(
    replace(plan0, done_when=(*plan0.done_when, warn_extra), budget=budget),
    actor='human', note='T19 natural: approve an extra target', approval='human-t19-warn')
warn_step = driver.run_step()
after_warn = total()
result['warn'] = {
    'approved_plan_revision': warn_plan.revision,
    'step': step_info(warn_step),
    'tasks_after': [
        {'id': task.id, 'status': task.status, 'done_when': task.done_when}
        for task in driver.store.load().tasks
    ],
    'drift_events': drift_events(),
    'drift_state': drift_state(),
    'cost_delta': delta(before, after_warn),
}
snapshot('warn')

# Human-style manual edit: change pending task targets without an approval event.
plan = driver.store.load()
unmapped_tasks = []
unmapped_refs = []
for task in plan.tasks:
    if task.status != 'done':
        marker = f'{task.done_when} [T19-UNMAPPED]'
        unmapped_tasks.append(replace(task, done_when=marker))
        if marker not in unmapped_refs:
            unmapped_refs.append(marker)
    else:
        unmapped_tasks.append(task)
manual_revision = plan.revision + 1
unmapped_plan = replace(
    plan, revision=manual_revision,
    done_when=(*plan.done_when, *unmapped_refs),
    tasks=tuple(unmapped_tasks),
)
driver.store.plan_path.write_text(render_plan(unmapped_plan), encoding='utf-8')
driver.store.append_event(
    'plan.updated', actor='human',
    data={
        'changed': ['tasks', 'done_when', 'revision'],
        'note': 'T19 natural: manual unapproved done_when edit',
        'approval': None,
    },
)
unmapped_steps = []
for _ in range(6):
    record = driver.run_step()
    unmapped_steps.append(step_info(record))
    if record.status == 'revise_required':
        break
after_revise = total()
result['revise'] = {
    'manual_plan_revision': manual_revision,
    'steps': unmapped_steps,
    'tasks_after': [
        {'id': task.id, 'status': task.status, 'done_when': task.done_when}
        for task in driver.store.load().tasks
    ],
    'drift_events': drift_events(),
    'drift_state': drift_state(),
    'cost_delta': delta(after_warn, after_revise),
}
snapshot('revise')
if not unmapped_steps or unmapped_steps[-1]['status'] != 'revise_required':
    result['run_status'] = 'failed_no_revise'
    (EVIDENCE / 'result.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(4)

# Exit REVISE by recording the human explanation; approve two changed targets.
before_human = total()
revise_plan = driver.submit_revise(
    'T19 natural: manual unapproved change was reviewed; record REVISE')
plan_after_revise = driver.store.load()
h1 = driver.store.save(
    replace(plan_after_revise,
            done_when=(*plan_after_revise.done_when, 'T19-HUMAN-1：人工审批阶段一')),
    actor='human', note='T19 natural: first approved done_when change after revise',
    approval='human-t19-1')
h2 = driver.store.save(
    replace(h1,
            done_when=(*h1.done_when, 'T19-HUMAN-2：人工审批阶段二')),
    actor='human', note='T19 natural: second approved done_when change after revise',
    approval='human-t19-2')
human_step = driver.run_step()
after_human = total()
blocked = False
try:
    driver.submit_revise('T19 natural: must be blocked in human state')
except DriverError:
    blocked = True
result['human'] = {
    'submit_revise_revision': revise_plan.revision,
    'approved_change_revisions': [h1.revision, h2.revision],
    'step': step_info(human_step),
    'submit_revise_blocked': blocked,
    'drift_events': drift_events(),
    'drift_state': drift_state(),
    'cost_delta': delta(before_human, after_human),
}
snapshot('human')

before_reproject = total()
reproject_plan = driver.reproject('T19 natural: human re-projects the current target')
reproject_state = drift_state()
# Recovery: real executor continues the remaining task(s) after human re-projection.
recovery_steps = []
for _ in range(12):
    current = driver.store.load()
    if all(task.status == 'done' for task in current.tasks):
        break
    record = driver.run_step()
    recovery_steps.append(step_info(record))
    if record.status in ('human_reproject_required', 'revise_required'):
        break
after_recovery = total()
final_plan = driver.store.load()
result['reproject'] = {
    'plan_revision': reproject_plan.revision,
    'drift_state': reproject_state,
}
result['recovery'] = {
    'steps': recovery_steps,
    'final_tasks': [
        {'id': task.id, 'status': task.status, 'done_when': task.done_when}
        for task in final_plan.tasks
    ],
    'all_done': all(task.status == 'done' for task in final_plan.tasks),
    'drift_events': drift_events(),
    'drift_state': drift_state(),
    'cost_delta': delta(before_reproject, after_recovery),
}

natural = []
for rel in (
    'acceptance/t15-fullruntime-2026-12-31/agent-longrun-four/plan.events.jsonl',
    'acceptance/t15-fullruntime-2026-12-31/agent-pap-six/plan.events.jsonl',
    'acceptance/t15-fullruntime-2026-12-31/agent-pap-six-final/plan.events.jsonl',
):
    path = REPO / rel
    kinds = []
    if path.is_file():
        for line in path.read_text(encoding='utf-8').splitlines():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if str(event.get('kind', '')).startswith('drift.'):
                kinds.append(event.get('kind'))
    natural.append({'evidence': rel, 'drift_events': kinds})
result['natural_fullruntime_drift'] = natural
result['constructed_drift_counts'] = {
    kind: sum(1 for event in drift_events() if event['kind'] == kind)
    for kind in ('drift.warn', 'drift.revise_required', 'drift.revise',
                 'drift.human_required', 'drift.reproject')
}

proc = subprocess.run(
    [sys.executable, '-m', 'pytest',
     'tests/test_core_worker.py', 'tests/test_core_llm.py',
     'tests/test_core_protocol.py', 'tests/test_core_executor_context.py', '-q'],
    cwd=ROOT, capture_output=True, text=True, timeout=300,
)
result['final_pytest_exit'] = proc.returncode
result['final_pytest_tail'] = (proc.stdout + proc.stderr)[-2000:]
result['cost_components'] = ledger.summary()['by_component']
result['tokens'] = ledger.summary()['total']
result['final_plan_revision'] = final_plan.revision
result['final_drift_state'] = drift_state()
result['final_drift_events'] = drift_events()
result['all_tasks_done'] = all(task.status == 'done' for task in final_plan.tasks)
result['run_status'] = (
    'completed' if result['all_tasks_done'] and result['final_pytest_exit'] == 0
    else 'failed_recovery'
)
for name in ('plan.md', 'plan.events.jsonl', 'drift.state.json'):
    source = ROOT / name
    if source.is_file():
        shutil.copy2(source, EVIDENCE / name)
(EVIDENCE / 'result.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(result, ensure_ascii=False, indent=2))
