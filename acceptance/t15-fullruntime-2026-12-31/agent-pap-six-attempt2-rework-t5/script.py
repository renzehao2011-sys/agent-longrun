import dataclasses
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import build_t15_runtime, load_env_file
load_env_file()
from gate_adapter import load_manifest
from review_queue import ReviewQueue

EVIDENCE = pathlib.Path('/root/workspace/pap-longrun/acceptance/t15-fullruntime-2026-12-31/agent-pap-six-attempt2-rework-t5')
ROOT = pathlib.Path('/tmp/t15-full-agent-pap-six-attempt2')
paths = ('pap/select_tools.py', 'experiments/tool_prune.py', 'pap/executor.py',
         'pap/compiler.py', 'pap/envelope.py', 'pap/run_task.py')
runtime = build_t15_runtime(
    ROOT, test_path=None, manifest=load_manifest(ROOT / 'gates.yaml'),
    headless=True, use_reviewer=True, reviewer_kind='auto',
    review_mode='every_step', paths=paths, allow_signature_change=True,
)
queue = ReviewQueue(ROOT)
item = next((x for x in queue.open_items() if x.task_id == 'T5'), None)
if item is None:
    raise SystemExit('no open T5 review item')
rolled = runtime.driver.reject_review(
    item.id,
    '按审查意见返工 T5：把报告四字段回读/成组校验、分区顺序、NOTE 限制'
    '放回模块级 parse/check，禁止 emit 时 monkey-patch；保留原 check 的 '
    'META 行数/顺序与 E_EMPTY_OK 校验；统一 NOTE 代码块截断口径。')
plan = runtime.driver.store.load()
new_title = (
    'pap/envelope.py：先 need: observe pap/envelope.py、tests/test_envelope.py 与 '
    'tests/test_envelope_report.py 各一次，再修复 envelope 校验（分区顺序、报告'
    '四字段、NOTE 代码块与 120 字上限）。要求：不要用 emit 首次调用时的 monkey-patch '
    '替换 parse/check；报告四字段回读与成组校验、分区顺序、NOTE≤120、代码块在 NOTE '
    '后不算 NOTE 必须直接落在模块级 parse/check；保留原 check 的 META 行数 7..11/'
    '字段顺序校验和 E_EMPTY_OK 检查；split_zones/check 共用同一 NOTE 截断口径。'
)
new_done = (
    'pap/envelope.py 修复后：分区顺序必须 META/DELTA/NOTE；报告四字段必须成组完整'
    '且模块级 parse 回读保留；代码块在 NOTE 后不算 NOTE 内容；NOTE 超 120 字拒绝；'
    '不得通过 emit 运行时 monkey-patch 替换 parse/check；保留原 check 的 META 行数/'
    '字段顺序校验与 E_EMPTY_OK 检查；pytest tests/test_envelope.py '
    'tests/test_envelope_report.py -q 全部通过。'
)
tasks = tuple(
    dataclasses.replace(t, title=new_title, done_when=new_done)
    if t.id == 'T5' else t for t in plan.tasks
)
saved = runtime.driver.store.save(
    dataclasses.replace(plan, tasks=tasks), actor='human',
    note='T5 rework: apply review findings to task description')
run = runtime.run(max_steps=3)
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
    'rejected_review': item.id, 'rollback_restored': list(rolled.restored),
    'rollback_conflicts': list(rolled.conflicts),
    'plan_revision_after_rework': saved.revision,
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
