import json
import pathlib
import shutil
import subprocess
import sys

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import build_t15_runtime, load_env_file
load_env_file()

from gate_adapter import GateManifest

EVIDENCE = pathlib.Path('/root/workspace/pap-longrun/acceptance/t9-natural-2027-01-01')
ROOT = pathlib.Path('/tmp/t9-natural-2027-01-01')
REPO = pathlib.Path('/root/workspace/pap-longrun')
SNAP = 'd70e62a316be8ca0edcb8817403f7882d2d5ea48'
TASK = (EVIDENCE / 'task.txt').read_text(encoding='utf-8')
if ROOT.exists():
    shutil.rmtree(ROOT)
ROOT.mkdir(parents=True)
subprocess.run(f"git -C {REPO} archive {SNAP} | tar -x -C {ROOT}", shell=True, check=True)
shutil.copy2(EVIDENCE / 'frozen-tests' / 'test_goal_drift.py',
             ROOT / 'tests' / 'test_goal_drift.py')

runtime = build_t15_runtime(
    ROOT, test_path=None, manifest=GateManifest(gates=()),
    use_reviewer=False, paths=('goal_drift.py',), max_turns=12,
)
driver = runtime.driver
ledger = runtime.cost_ledger
questioner_calls = []
planner_calls = []


def q_wrap(task, root, *, plan='', gaps=None):
    questions = runtime.questioner(task, root, plan=plan, gaps=gaps)
    questioner_calls.append({
        'plan_prefix': plan[:300],
        'gaps': list(gaps or ()),
        'question_count': len(questions),
        'questions': questions,
    })
    return questions


def planner_wrap(task, root, *, plan, gaps, round_no, clarification):
    draft = runtime.initial_planner(
        task, root, plan=plan, gaps=gaps, round_no=round_no,
        clarification=clarification,
    )
    planner_calls.append({
        'round_no': round_no,
        'gaps_in': list(gaps or ()),
        'gaps_out': list(draft.gaps or ()),
        'task_count': len(draft.tasks),
    })
    return draft


def answerer(q):
    text = (q.field + ' ' + q.question).lower()
    if ('no_active' in text or '没有任何 active' in q.question) and q.options:
        for option in q.options:
            if 'readiness' in option.lower() or 'ready' in option.lower():
                return option
    return None


prepared = driver.prepare(
    TASK,
    questioner=q_wrap,
    clarifier=runtime.clarify,
    planner=planner_wrap,
    confirm=lambda draft: True,
    conn=runtime.conn,
    allow_assume=True,
    answerer=answerer,
)

result = {
    'snapshot_commit': SNAP,
    'prepare_status': prepared.status,
    'prepare_reason': prepared.reason,
    'planning_rounds': [
        {
            'round_no': r.round_no,
            'question_count': len(r.questions),
            'asked': list(r.asked),
            'assumed': list(r.assumed),
            'reused': list(r.reused),
            'clarify_ok': r.clarify_ok,
            'clarify_reason': r.clarify_reason,
        }
        for r in (prepared.planning.rounds if prepared.planning else [])
    ],
    'questioner_calls': questioner_calls,
    'planner_calls': planner_calls,
    'executor': 'real deepseek-flash',
    'reviewer_used': False,
}

if prepared.status != 'ready':
    (EVIDENCE / 'result.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(2)

plan0 = driver.store.load()
result['initial_tasks'] = [
    {'id': t.id, 'status': t.status, 'done_when': t.done_when,
     'requirement_refs': list(t.requirement_refs), 'verify': t.verify}
    for t in plan0.tasks
]

steps = []
for _ in range(6):
    current = driver.store.load()
    if all(t.status == 'done' for t in current.tasks):
        break
    record = driver.run_step()
    steps.append({'status': record.status, 'task_id': record.task_id,
                  'reason': record.reason})
    if record.status in ('revise_required', 'human_reproject_required', 'blocked'):
        break

final_plan = driver.store.load()
req_path = ROOT / 'REQUIREMENTS.md'
ask_path = ROOT / 'ASK_QUEUE.md'
req_text = req_path.read_text(encoding='utf-8') if req_path.is_file() else ''
ask_text = ask_path.read_text(encoding='utf-8') if ask_path.is_file() else ''
source_path = ROOT / 'goal_drift.py'
source_text = source_path.read_text(encoding='utf-8') if source_path.is_file() else ''
proc = subprocess.run(
    [sys.executable, '-m', 'pytest', 'tests/test_goal_drift.py', '-q'],
    cwd=ROOT, capture_output=True, text=True, timeout=300,
)
check_code = r'''
import json
from goal_drift import GoalDriftMonitor
from plan_state import Plan, Task
multi = Plan(plan_id="P", goal="g", done_when=("D1", "D2", "D3"), now="",
             tasks=(Task("T1", status="pending", done_when="D1"),
                    Task("T2", status="active", done_when="D2"),
                    Task("T3", status="active", done_when="D3")))
none_active = Plan(plan_id="P2", goal="g", done_when=("D1",), now="",
                   tasks=(Task("T1", status="pending", done_when="D1"),))
print(json.dumps({
    "multiple_active": getattr(GoalDriftMonitor._effective_task(multi), "id", None),
    "no_active_readiness": getattr(GoalDriftMonitor._effective_task(none_active), "id", None),
}))
'''
check = subprocess.run(
    [sys.executable, '-c', check_code], cwd=ROOT, capture_output=True, text=True,
    timeout=60,
)
check_stdout = check.stdout.strip()
check_parsed = {}
try:
    check_parsed = json.loads(check_stdout.splitlines()[-1]) if check_stdout else {}
except json.JSONDecodeError:
    pass

result.update({
    'steps': steps,
    'final_tasks': [
        {'id': t.id, 'status': t.status, 'done_when': t.done_when,
         'requirement_refs': list(t.requirement_refs), 'verify': t.verify}
        for t in final_plan.tasks
    ],
    'all_done': all(t.status == 'done' for t in final_plan.tasks),
    'requirements_present': bool(req_text),
    'requirements_text': req_text,
    'requirements_anchors': [line.strip() for line in req_text.splitlines()
                              if line.strip().startswith('## A')],
    'ask_queue_present': bool(ask_text),
    'ask_queue_text': ask_text,
    'source_changed': source_text != subprocess.check_output(
        ['git', '-C', str(REPO), 'show', f'{SNAP}:goal_drift.py'], text=True),
    'source_sha256': __import__('hashlib').sha256(
        source_text.encode('utf-8')).hexdigest(),
    'final_source': source_text,
    'final_pytest_exit': proc.returncode,
    'final_pytest_tail': (proc.stdout + proc.stderr)[-2000:],
    'requirement_behavior_check': {
        'stdout': check_stdout,
        'stderr': check.stderr[-800:],
        'parsed': check_parsed,
        'expected': {'multiple_active': 'T2', 'no_active_readiness': 'T1'},
    },
    'cost_components': ledger.summary()['by_component'],
    'tokens': ledger.summary()['total'],
})
for name, out in (
    ('plan.md', 'plan.md'),
    ('plan.events.jsonl', 'plan.events.jsonl'),
    ('REQUIREMENTS.md', 'REQUIREMENTS.md'),
    ('ASK_QUEUE.md', 'ASK_QUEUE.md'),
    ('goal_drift.py', 'goal_drift.final.py'),
):
    source = ROOT / name
    if source.is_file():
        shutil.copy2(source, EVIDENCE / out)
result['run_status'] = (
    'completed' if result['all_done'] and proc.returncode == 0
    and check_parsed == result['requirement_behavior_check']['expected']
    else 'failed'
)
(EVIDENCE / 'result.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(result, ensure_ascii=False, indent=2))
