import json
import pathlib
import shutil
import subprocess
import sys
import time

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
ROOT = pathlib.Path(f'/tmp/t24-real-newtasks-{LABEL}')
REPO = pathlib.Path('/root/workspace/pap-longrun')
SNAP = 'd70e62a316be8ca0edcb8817403f7882d2d5ea48'
LOG = pathlib.Path(f'/tmp/t24-real-newtasks-{LABEL}-calls.jsonl')
if ROOT.exists():
    shutil.rmtree(ROOT)
ROOT.mkdir(parents=True)
subprocess.run(f"git -C {REPO} archive {SNAP} | tar -x -C {ROOT}", shell=True, check=True)
for name in (
    'test_core_executor.py', 'test_goal_drift.py',
    'test_reviewer_adapter.py', 'test_tool_reviewer_adapter.py',
    'test_checkpoint_review.py', 'test_t15_driver.py',
):
    shutil.copy2(pathlib.Path(__file__).resolve().parent / 'frozen-tests' / name, ROOT / 'tests' / name)
if LOG.exists():
    LOG.unlink()

tasks = (
    Task('T1',
         title=('core/runner.py 与 core/executor.py：修改前先 need: observe '
                'core/runner.py、core/executor.py、tests/test_core_executor.py 与 '
                'core/llm.py 各一次；修复 T15 长任务执行稳定性并让 StepOutcome 的 '
                'pre_images/post_images 只包含实际改动路径：finish_reason=length 时'
                '识别截断、不执行半截响应、预算 8000→16000→24000 重试、'
                'E_OUTPUT_TRUNCATED 兜底；observe 内容在 prompt 中标注 observed=，'
                '拒绝时列出全部观察目标，大文件标 no_replace；使 '
                'tests/test_core_executor.py 全部通过。'),
         verify='pytest tests/test_core_executor.py',
         done_when='tests/test_core_executor.py 通过'),
    Task('T2',
         title=('goal_drift.py：修改前先 need: observe goal_drift.py、'
                'tests/test_goal_drift.py 与 t15_driver.py 各一次；当 plan.now '
                '为空但只有一个 '
                'active task 时，使用该任务作为当前任务，使 '
                'tests/test_goal_drift.py 通过。'),
         verify='pytest tests/test_goal_drift.py',
         done_when='tests/test_goal_drift.py 通过'),
    Task('T3',
         title=('reviewer_adapter.py：修改前先 need: observe reviewer_adapter.py、'
                'tests/test_reviewer_adapter.py 与 core/llm.py 各一次；当模型 '
                'reviewer 输出 finish_reason=length 时'
                '提高输出预算（第二轮 >=8000）重试，使 '
                'tests/test_reviewer_adapter.py 通过。'),
         verify='pytest tests/test_reviewer_adapter.py',
         done_when='tests/test_reviewer_adapter.py 通过'),
    Task('T4',
         title=('tool_reviewer_adapter.py：修改前先 need: observe '
                'tool_reviewer_adapter.py、tests/test_tool_reviewer_adapter.py、'
                'reviewer_adapter.py 各一次；工具轮遇到 finish_reason=length 时'
                '提高预算后重试，并在'
                '工具轮次用尽后给一次无工具最终报告，使 '
                'tests/test_tool_reviewer_adapter.py 通过。'),
         verify='pytest tests/test_tool_reviewer_adapter.py',
         done_when='tests/test_tool_reviewer_adapter.py 通过'),
    Task('T5',
         title=('checkpoint_review.py：修改前先 need: observe checkpoint_review.py、'
                'tests/test_checkpoint_review.py 与 t15_driver.py 各一次；把 '
                'ReviewTriggerInput/review_triggers '
                '收窄为只支持 marked_done 与 milestone_done，使 '
                'tests/test_checkpoint_review.py 通过。'),
         verify='pytest tests/test_checkpoint_review.py',
         done_when='tests/test_checkpoint_review.py 通过'),
    Task('T6',
         title=('t15_driver.py：修改前先 need: observe t15_driver.py、'
                'tests/test_t15_driver.py 与 goal_drift.py 各一次；修复 milestone '
                '审查等待和 '
                'milestone_done/budget_exhausted 进度触发、now 为空时使用单个 '
                'active task、rollback 忽略无关 source 历史，使 '
                'tests/test_t15_driver.py 通过。'),
         verify='pytest tests/test_t15_driver.py',
         done_when='tests/test_t15_driver.py 通过'),
)

ledger = CostLedger(ROOT)
context = CostContext(phase='step')
call_rows = []


def real_call(component):
    base = tracked_call(
        lambda s, u, b: core_llm.call('deepseek-flash', s, u, b),
        ledger, component, 'deepseek-flash', context)

    def logged(system, user, budget):
        for attempt in range(4):
            try:
                out = base(system, user, budget)
                break
            except core_llm.LLMTransportError:
                if attempt == 3:
                    raise
                time.sleep(5 * (attempt + 1))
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
    paths=('core/runner.py', 'core/executor.py', 'goal_drift.py',
           'reviewer_adapter.py', 'tool_reviewer_adapter.py',
           'checkpoint_review.py', 't15_driver.py'),
    call=real_call('executor'),
    historian_call=real_call('historian'),
    historian_min_entries=MIN_ENTRIES,
    historian_keep_entries=KEEP_ENTRIES,
    max_turns=16,
)
conn = store.connect(ROOT / 'app.db')
driver = T15Driver(
    ROOT, PlanStore(ROOT), GateManifest(gates=()), executor,
    short_planner=None, reviewer=None,
    cost_ledger=ledger, cost_context=context,
)
draft = PlanDraft(
    plan='T15 agent-longrun new real task set', plan_id='P1',
    goal='在 agent-longrun d70e62a 快照完成 6 个新的真实任务',
    done_when=tuple(t.done_when for t in tasks),
    framework='F1', key_nodes=('M1',), budget={'rounds': 6}, now='T1',
    tasks=tasks,
)
prepared = driver.prepare(
    'T15 agent-longrun new real task set',
    questioner=lambda task, root, *, plan='', gaps=None: [],
    clarifier=clarify.clarify,
    planner=lambda task, root, *, plan, gaps, round_no, clarification: draft,
    confirm=lambda draft: True, conn=conn, allow_assume=True,
)
run = driver.run(max_steps=12)
archive = ContextArchive.load(ROOT / 'context.archive.json') if (ROOT / 'context.archive.json').exists() else None
entries = list(archive.entries()) if archive else []
compartments = list(archive.compartments()) if archive else []
summary = ledger.summary()
proc = subprocess.run(
    [sys.executable, '-m', 'pytest', 'tests/test_core_executor.py',
     'tests/test_goal_drift.py', 'tests/test_reviewer_adapter.py',
     'tests/test_tool_reviewer_adapter.py', 'tests/test_checkpoint_review.py',
     'tests/test_t15_driver.py', '-q'],
    cwd=ROOT, capture_output=True, text=True, timeout=300,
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
pathlib.Path(f'/tmp/t24-real-newtasks-{LABEL}-result.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
