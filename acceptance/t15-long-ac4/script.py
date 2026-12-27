import json
import pathlib
import shutil
import sys

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import build_t15_runtime, load_env_file
load_env_file()

from gate_adapter import load_manifest

N = 10
root = pathlib.Path('/tmp/t15-long-ac4')
if root.exists():
    shutil.rmtree(root)
(root / 'src').mkdir(parents=True)
(root / 'tests').mkdir()
(root / 'src' / '__init__.py').write_text('', encoding='utf-8')
criteria = []
for i in range(1, N + 1):
    (root / 'src' / f'ops_{i}.py').write_text(
        f'def apply_{i}(x):\n    return x\n', encoding='utf-8')
    (root / 'tests' / f'test_ops_{i}.py').write_text(
        f'from src.ops_{i} import apply_{i}\n\n'
        f'def test_apply_{i}():\n    assert apply_{i}(2) == {i + 2}\n',
        encoding='utf-8')
    criteria.append(f'tests/test_ops_{i}.py 通过，apply_{i}(x) 返回 x + {i}')
gates = ['gates:']
for i in range(1, N + 1):
    gates.extend([
        f'  - name: test_ops_{i}',
        f'    command: ["python3", "-m", "pytest", "tests/test_ops_{i}.py", "-q"]',
        f'    scope: ["src/ops_{i}.py"]',
        '    cost: low',
        '    side_effect: false',
        '    criteria: "exit 0"',
        '    pass_exit_codes: [0]',
        '    timeout_s: 120',
    ])
(root / 'gates.yaml').write_text('\n'.join(gates) + '\n', encoding='utf-8')
task_text = (
    '请完成以下 10 个独立修复，使对应测试全部通过；不要修改测试。\n' +
    '\n'.join(f'{i}. src/ops_{i}.py 的 apply_{i}(x) 返回 x + {i}。'
              for i in range(1, N + 1)) + '\n'
)
(root / 'task.txt').write_text(task_text, encoding='utf-8')

runtime = build_t15_runtime(
    root, test_path=None, manifest=load_manifest(root / 'gates.yaml'),
    headless=True, use_reviewer=True, reviewer_kind='auto',
    review_mode='milestone',
)
prepared = runtime.prepare(task_text, confirm=lambda draft: True, allow_assume=True)
run = runtime.run(max_steps=24)
plan = runtime.driver.store.load()
summary = runtime.cost_ledger.summary()
reviews = []
for p in sorted((root / 'reviews').glob('*.json')):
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
result = {
    'prepare_status': prepared.status,
    'run_status': run.status,
    'run_reason': run.reason,
    'steps': [
        {'status': r.status, 'task_id': r.task_id, 'reason': r.reason}
        for r in run.steps
    ],
    'final_tasks': [
        {'id': t.id, 'status': t.status, 'title': t.title,
         'requirement_refs': list(t.requirement_refs)}
        for t in plan.tasks
    ],
    'plan_revision': plan.revision,
    'plan_budget': dict(plan.budget),
    'reviews': reviews,
    'cost_components': summary['by_component'],
    'tokens': summary['total'],
    'requirements_exists': (root / 'REQUIREMENTS.md').exists(),
    'asks_exists': (root / 'ASK_QUEUE.md').exists(),
}
print(json.dumps(result, ensure_ascii=False, indent=2))
pathlib.Path('/tmp/t15-long-ac4-result.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
