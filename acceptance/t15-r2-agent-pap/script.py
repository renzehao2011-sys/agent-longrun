import json
import pathlib
import shutil
import subprocess
import sys

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import build_t15_runtime, load_env_file
load_env_file()

from gate_adapter import load_manifest

ROOT = pathlib.Path('/tmp/t15-r2-agent-pap')
SNAP_COMMIT = 'eb61947e9e5f8f43e463c2df494f91ddb077eac0'
REF_TESTS = pathlib.Path('/root/workspace/agent-pap')
if ROOT.exists():
    shutil.rmtree(ROOT)
ROOT.mkdir(parents=True)
subprocess.run(
    f"git -C {REF_TESTS} archive {SNAP_COMMIT} | tar -x -C {ROOT}",
    shell=True, check=True,
)
shutil.copy2(REF_TESTS / 'tests' / 'test_select_tools.py',
             ROOT / 'tests' / 'test_select_tools.py')
shutil.copy2(REF_TESTS / 'tests' / 'test_tool_prune_recheck.py',
             ROOT / 'tests' / 'test_tool_prune_recheck.py')
(ROOT / 'gates.yaml').write_text('''gates:
  - name: r2_select_tools
    command: ["python3", "-m", "pytest", "tests/test_select_tools.py", "-q"]
    scope: ["pap/select_tools.py"]
    cost: low
    side_effect: false
    criteria: "exit 0"
    pass_exit_codes: [0]
    timeout_s: 120
  - name: r2_tool_prune
    command: ["python3", "-m", "pytest", "tests/test_tool_prune_recheck.py", "-q"]
    scope: ["experiments/tool_prune.py"]
    cost: low
    side_effect: false
    criteria: "exit 0"
    pass_exit_codes: [0]
    timeout_s: 120
''', encoding='utf-8')
TASK = '''在旧版本 agent-pap 快照中完成 R2 工具剪枝复核任务。只允许修改 pap/select_tools.py 和 experiments/tool_prune.py，禁止修改 tests/、system/protocol。

1) pap/select_tools.py 增加 CORE_TOOLS=("observe","act","verify") 和 select_with_core(task, tools, limit=None, core=CORE_TOOLS)：
   - 先按 core 顺序保留 tools 中存在的核心工具，再追加按 task 文本 triggers 命中的其他工具；
   - limit 是返回列表总工具数上限，不是核心外额外工具数；
   - 核心工具永不删除；limit 小于核心数时仍返回全部核心工具（总数可超过 limit）；limit=0 等同只保留核心；limit=None 不截断。

2) experiments/tool_prune.py：
   - condition_tools(task, tools) 返回 dict：full（全部工具排序）、core（核心工具）、selected（select_with_core(task, tools) 结果）；
   - condition_block(task, key, tools=TOOLS) 返回该条件下的 "- name: desc" 工具说明文本；
   - run(cond_key, label) 每行返回 cond/task/run/out/pass/n_tools/block_bytes/elapsed_ms；
   - main() 以 full/核心3/选中(含核心) 三个标签调用 run，并写 experiments/results/tool_prune_recheck.json（顶层含 model/repeats/budget/conditions/stat/rows），旧 experiments/results/tool_prune.json 不动。

验收：python3 -m pytest tests/test_select_tools.py tests/test_tool_prune_recheck.py -q 通过。不要修改测试和 system。'''
(ROOT / 'task.txt').write_text(TASK, encoding='utf-8')

runtime = build_t15_runtime(
    ROOT, test_path=None, manifest=load_manifest(ROOT / 'gates.yaml'),
    headless=True, use_reviewer=True, reviewer_kind='auto',
    review_mode='every_step',
    paths=('pap/select_tools.py', 'experiments/tool_prune.py'),
    allow_signature_change=True,
)
prepared = runtime.prepare(TASK, confirm=lambda draft: True, allow_assume=True)
if prepared.status != 'ready':
    result = {'prepare_status': prepared.status, 'prepare_reason': prepared.reason}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    pathlib.Path('/tmp/t15-r2-result.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    raise SystemExit(2)
run = runtime.run(max_steps=12)
plan = runtime.driver.store.load()
summary = runtime.cost_ledger.summary()
reviews = []
for p in sorted((ROOT / 'reviews').glob('*.json')):
    d = json.loads(p.read_text(encoding='utf-8'))
    report = d.get('report') or d
    reviews.append({
        'file': p.name,
        'review_id': report.get('review_id'),
        'node': (report.get('node') or {}).get('id'),
        'verdict': report.get('verdict'),
        'findings': len(report.get('findings') or []),
        'summary': report.get('summary'),
    })
# Final direct gate command.
proc = subprocess.run(
    [sys.executable, '-m', 'pytest', 'tests/test_select_tools.py',
     'tests/test_tool_prune_recheck.py', '-q'],
    cwd=ROOT, capture_output=True, text=True, timeout=120,
)
result = {
    'snapshot_commit': SNAP_COMMIT,
    'prepare_status': prepared.status,
    'run_status': run.status,
    'run_reason': getattr(run, 'reason', ''),
    'steps': [
        {'status': r.status, 'task_id': r.task_id, 'reason': r.reason}
        for r in run.steps
    ],
    'final_tasks': [
        {'id': t.id, 'status': t.status, 'title': t.title,
         'verify': getattr(t, 'verify', ''),
         'requirement_refs': list(getattr(t, 'requirement_refs', ()))}
        for t in plan.tasks
    ],
    'plan_revision': plan.revision,
    'plan_budget': dict(plan.budget),
    'reviews': reviews,
    'cost_components': summary['by_component'],
    'tokens': summary['total'],
    'final_pytest_exit': proc.returncode,
    'final_pytest_tail': (proc.stdout + proc.stderr)[-1000:],
    'files_changed': [
        rel for rel in ('pap/select_tools.py', 'experiments/tool_prune.py')
        if (ROOT / rel).read_bytes() != subprocess.check_output(
            ['git', '-C', str(REF_TESTS), 'show', f'{SNAP_COMMIT}:{rel}'])
    ],
    'reviews_exists': (ROOT / 'reviews').is_dir(),
    'requirements_exists': (ROOT / 'REQUIREMENTS.md').exists(),
    'asks_exists': (ROOT / 'ASK_QUEUE.md').exists(),
}
print(json.dumps(result, ensure_ascii=False, indent=2))
pathlib.Path('/tmp/t15-r2-result.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
