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
ROOT = pathlib.Path(f'/tmp/t24-agent-pap-{LABEL}')
PAP = pathlib.Path('/root/workspace/agent-pap')
SNAP = 'eb61947e9e5f8f43e463c2df494f91ddb077eac0'
LOG = pathlib.Path(f'/tmp/t24-agent-pap-{LABEL}-calls.jsonl')
if ROOT.exists():
    shutil.rmtree(ROOT)
ROOT.mkdir(parents=True)
subprocess.run(f"git -C {PAP} archive {SNAP} | tar -x -C {ROOT}", shell=True, check=True)
for name in (
    'test_select_tools.py', 'test_tool_prune_recheck.py',
    'test_allowlist_scope.py', 'test_compiler_risk_false_positive.py',
    'test_envelope.py', 'test_envelope_report.py', 'test_run_task.py',
):
    shutil.copy2(pathlib.Path(__file__).resolve().parent / 'frozen-tests' / (name + '.txt'),
                 ROOT / 'tests' / name)
if LOG.exists():
    LOG.unlink()

tasks = (
    Task('T1',
         title=('pap/select_tools.py：修改前先 need: observe pap/select_tools.py 与 '
                'tests/test_select_tools.py 各一次，再实现 CORE_TOOLS 与 '
                'select_with_core(task, tools, limit=None, core=CORE_TOOLS) '
                '（核心 observe/act/verify 永不丢，limit 是总上限，limit=0 只保留核心）'),
         verify='pytest tests/test_select_tools.py',
         done_when='tests/test_select_tools.py 通过'),
    Task('T2',
         title=('experiments/tool_prune.py：修改前先 need: observe '
                'experiments/tool_prune.py 与 tests/test_tool_prune_recheck.py 各一次，'
                '再实现 condition_tools/condition_block/run/main 三条件并写 '
                'experiments/results/tool_prune_recheck.json'),
         verify='pytest tests/test_tool_prune_recheck.py',
         done_when='tests/test_tool_prune_recheck.py 通过'),
    Task('T3',
         title=('在 pap/executor.py 的 Worker 中支持 mandate allowlist：'
                'Worker(root, {"allowlist": [...]}) 的 allowlist 加入可写范围，'
                'denylist 仍优先；使 tests/test_allowlist_scope.py 通过。'
                '修改前可 observe tests/test_allowlist_scope.py 一次，'
                '不要反复 observe 大源码。'),
         verify='pytest tests/test_allowlist_scope.py',
         done_when='tests/test_allowlist_scope.py 通过'),
    Task('T4',
         title=('在 pap/compiler.py 修复 compile_intent：代码标识/否定句不得误判为 '
                'verify/删除，使 tests/test_compiler_risk_false_positive.py 通过。'
                '修改前可 observe tests/test_compiler_risk_false_positive.py 一次，'
                '不要反复 observe 大源码。'),
         verify='pytest tests/test_compiler_risk_false_positive.py',
         done_when='tests/test_compiler_risk_false_positive.py 通过'),
    Task('T5',
         title=('pap/envelope.py：修改前先 need: observe pap/envelope.py、'
                'tests/test_envelope.py 与 tests/test_envelope_report.py 各一次，'
                '再修复 envelope 校验：分区顺序必须 META/DELTA/NOTE；报告四字段'
                '必须成组完整且 parse 回读保留；代码块在 NOTE 后不算 NOTE 内容；'
                'NOTE 超 120 字拒绝。'),
         verify='pytest tests/test_envelope.py tests/test_envelope_report.py',
         done_when='tests/test_envelope.py 与 tests/test_envelope_report.py 通过'),
    Task('T6',
         title=('pap/run_task.py：修改前先 need: observe pap/run_task.py 与 '
                'tests/test_run_task.py 各一次，再修复 HINT：给 v_lean 输出补上'
                '七行 META 字段模板（s/conf/next/intent/tokens_used/verify/artifacts）'
                '与三区模板。'),
         verify='pytest tests/test_run_task.py',
         done_when='tests/test_run_task.py 通过'),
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
            'component': component, 'budget': budget,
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
    paths=('pap/select_tools.py', 'experiments/tool_prune.py',
           'pap/executor.py', 'pap/compiler.py', 'pap/envelope.py',
           'pap/run_task.py'),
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
    plan='T15 agent-pap snapshot threshold baseline', plan_id='P1',
    goal='在 agent-pap eb61947 快照完成 6 任务阈值对照',
    done_when=tuple(t.done_when for t in tasks),
    framework='F1', key_nodes=('M1',), budget={'rounds': 6}, now='T1',
    tasks=tasks,
)
prepared = driver.prepare(
    'T15 agent-pap snapshot threshold baseline',
    questioner=lambda task, root, *, plan='', gaps=None: [],
    clarifier=clarify.clarify,
    planner=lambda task, root, *, plan, gaps, round_no, clarification: draft,
    confirm=lambda draft: True, conn=conn, allow_assume=True,
)
run = driver.run(max_steps=10)
archive = ContextArchive.load(ROOT / 'context.archive.json') if (ROOT / 'context.archive.json').exists() else None
entries = list(archive.entries()) if archive else []
compartments = list(archive.compartments()) if archive else []
summary = ledger.summary()
proc = subprocess.run(
    [sys.executable, '-m', 'pytest', 'tests/test_select_tools.py',
     'tests/test_tool_prune_recheck.py', 'tests/test_allowlist_scope.py',
     'tests/test_compiler_risk_false_positive.py', 'tests/test_envelope.py',
     'tests/test_envelope_report.py', 'tests/test_run_task.py', '-q'],
    cwd=ROOT, capture_output=True, text=True, timeout=300,
)
finish_counts = {}
for row in call_rows:
    key = str(row.get('finish_reason'))
    finish_counts[key] = finish_counts.get(key, 0) + 1
result = {
    'snapshot_commit': SNAP, 'prepare_status': prepared.status,
    'run_status': run.status, 'run_reason': run.reason,
    'steps': [{'status': r.status, 'task_id': r.task_id, 'reason': r.reason}
              for r in run.steps],
    'final_tasks': [{'id': t.id, 'status': t.status, 'title': t.title,
                     'verify': getattr(t, 'verify', '')}
                    for t in driver.store.load().tasks],
    'archive_entry_count': len(entries),
    'archive_compartments': len(compartments),
    'compacted_entries': sum(1 for e in entries if e.state != 'live'),
    'live_entries': sum(1 for e in entries if e.state == 'live'),
    'cost_components': summary['by_component'],
    'tokens': summary['total'], 'call_outcomes': call_rows,
    'finish_reasons': finish_counts, 'final_pytest_exit': proc.returncode,
    'final_pytest_tail': (proc.stdout + proc.stderr)[-1200:],
}
print(json.dumps(result, ensure_ascii=False, indent=2))
pathlib.Path(f'/tmp/t24-agent-pap-{LABEL}-result.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
