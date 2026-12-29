import json
import pathlib
import shutil
import subprocess
import sys

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import load_env_file
load_env_file()

from core import llm as core_llm
from core.executor import make_step_executor
from cost_ledger import CostContext, CostLedger, tracked_call
from gate_adapter import GateManifest
from plan_state import PlanStore, Task
from planning_loop import PlanDraft
from t15_driver import T15Driver
from workflow import clarify, store
from workflow.context import ContextArchive

LABEL = sys.argv[1]
MIN_ENTRIES = int(sys.argv[2])
KEEP_ENTRIES = int(sys.argv[3])
ROOT = pathlib.Path(f'/tmp/t24-real-{LABEL}')
REPO = pathlib.Path('/root/workspace/pap-longrun')
SNAP = 'd70e62a316be8ca0edcb8817403f7882d2d5ea48'
LOG = pathlib.Path(f'/tmp/t24-real-{LABEL}-calls.jsonl')
if ROOT.exists():
    shutil.rmtree(ROOT)
ROOT.mkdir(parents=True)
subprocess.run(f"git -C {REPO} archive {SNAP} | tar -x -C {ROOT}", shell=True, check=True)
for name in (
    'test_core_worker.py', 'test_core_llm.py',
    'test_core_protocol.py', 'test_core_executor_context.py',
):
    shutil.copy2(pathlib.Path(__file__).resolve().parent / 'frozen-tests' / name, ROOT / 'tests' / name)
if LOG.exists():
    LOG.unlink()

tasks = (
    Task('T1',
         title=('core/worker.py：修改前先 need: observe core/worker.py 与 '
                'tests/test_core_worker.py 各一次，再让函数替换接受模型给出的'
                '类内缩进方法源码并支持 Class.method 目标；同时支持替换已存在'
                '的模块级/类级常量（如 HINT = ...），并补上对应行为。'),
         verify='pytest tests/test_core_worker.py',
         done_when='tests/test_core_worker.py 通过'),
    Task('T2',
         title=('core/llm.py：修改前先 need: observe core/llm.py 与 '
                'tests/test_core_llm.py 各一次，再让 provider 响应带回 '
                'finish_reason 与 reasoning_tokens（含离线 stub），并把明文密钥'
                '检查改为按 token 边界匹配，避免 task-input 等普通词误报；把分块读取中断'
                '等 http.client.HTTPException 也归为可重试 transport error。'),
         verify='pytest tests/test_core_llm.py',
         done_when='tests/test_core_llm.py 通过'),
    Task('T3',
         title=('core/protocol.py：修改前先 need: observe core/protocol.py 与 '
                'tests/test_core_protocol.py 各一次，再更新 PROTOCOL_HINT：'
                '补充模块级常量/变量的 mut 写法，并标明超过 150 行的 .py 禁止 replace。'),
         verify='pytest tests/test_core_protocol.py',
         done_when='tests/test_core_protocol.py 通过'),
    Task('T4',
         title=('core/executor.py：修改前先 need: observe core/executor.py 与 '
                'tests/test_core_executor_context.py 各一次，再在源码内容节选被'
                '截断时注明该文件完整内容需 need: observe。'),
         verify='pytest tests/test_core_executor_context.py',
         done_when='tests/test_core_executor_context.py 通过'),
)

ledger = CostLedger(ROOT)
context = CostContext(phase='step')
call_rows = []


def real_call(component):
    base = tracked_call(
        lambda s, u, b: core_llm.call('deepseek-flash', s, u, b),
        ledger, component, 'deepseek-flash', context)

    def logged(system, user, budget):
        out = base(system, user, budget)
        call_rows.append({
            'component': component,
            'budget': budget,
            'tokens_in': out.get('tokens_in'),
            'tokens_out': out.get('tokens_out'),
            'finish_reason': out.get('finish_reason'),
            'reasoning_tokens': out.get('reasoning_tokens'),
            'text_len': len(out.get('text') or ''),
        })
        with LOG.open('a', encoding='utf-8') as fh:
            fh.write(json.dumps({**call_rows[-1], 'user': user,
                                 'text': out.get('text')}, ensure_ascii=False) + '\n')
        return out

    return logged


executor = make_step_executor(
    test_path=None,
    paths=('core/worker.py', 'core/llm.py', 'core/protocol.py',
           'core/executor.py'),
    call=real_call('executor'),
    historian_call=real_call('historian'),
    historian_min_entries=MIN_ENTRIES,
    historian_keep_entries=KEEP_ENTRIES,
    max_turns=12,
)
conn = store.connect(ROOT / 'app.db')
driver = T15Driver(
    ROOT, PlanStore(ROOT), GateManifest(gates=()), executor,
    short_planner=None, reviewer=None,
    cost_ledger=ledger, cost_context=context,
)
draft = PlanDraft(
    plan='T15 agent-longrun snapshot long baseline', plan_id='P1',
    goal='在 agent-longrun d70e62a 快照完成真实任务集',
    done_when=tuple(t.done_when for t in tasks),
    framework='F1', key_nodes=('M1',), budget={'rounds': 4}, now='T1',
    tasks=tasks,
)
prepared = driver.prepare(
    'T15 agent-longrun snapshot long baseline',
    questioner=lambda task, root, *, plan='', gaps=None: [],
    clarifier=clarify.clarify,
    planner=lambda task, root, *, plan, gaps, round_no, clarification: draft,
    confirm=lambda draft: True, conn=conn, allow_assume=True,
)
run = driver.run(max_steps=8)
archive = ContextArchive.load(ROOT / 'context.archive.json') if (ROOT / 'context.archive.json').exists() else None
entries = list(archive.entries()) if archive else []
compartments = list(archive.compartments()) if archive else []
summary = ledger.summary()
proc = subprocess.run(
    [sys.executable, '-m', 'pytest', 'tests/test_core_worker.py',
     'tests/test_core_llm.py', 'tests/test_core_protocol.py',
     'tests/test_core_executor_context.py', '-q'],
    cwd=ROOT, capture_output=True, text=True, timeout=180,
)
finish_counts = {}
for row in call_rows:
    key = str(row.get('finish_reason'))
    finish_counts[key] = finish_counts.get(key, 0) + 1
result = {
    'snapshot_commit': SNAP,
    'prepare_status': prepared.status,
    'run_status': run.status,
    'run_reason': run.reason,
    'steps': [
        {'status': r.status, 'task_id': r.task_id, 'reason': r.reason}
        for r in run.steps
    ],
    'final_tasks': [
        {'id': t.id, 'status': t.status, 'title': t.title,
         'verify': getattr(t, 'verify', '')}
        for t in driver.store.load().tasks
    ],
    'archive_entry_count': len(entries),
    'archive_compartments': len(compartments),
    'compacted_entries': sum(1 for e in entries if e.state != 'live'),
    'live_entries': sum(1 for e in entries if e.state == 'live'),
    'cost_components': summary['by_component'],
    'tokens': summary['total'],
    'call_outcomes': call_rows,
    'finish_reasons': finish_counts,
    'final_pytest_exit': proc.returncode,
    'final_pytest_tail': (proc.stdout + proc.stderr)[-1200:],
}
print(json.dumps(result, ensure_ascii=False, indent=2))
pathlib.Path(f'/tmp/t24-real-{LABEL}-result.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
