import json
import pathlib
import shutil
import sys

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import build_t15_runtime, load_env_file
load_env_file()

from gate_adapter import load_manifest
from plan_state import Task
from planning_loop import PlanDraft

N = 8
root = pathlib.Path('/tmp/t15-long-ac2')
if root.exists():
    shutil.rmtree(root)
(root / 'src').mkdir(parents=True)
(root / 'tests').mkdir()
(root / 'src' / '__init__.py').write_text('', encoding='utf-8')
criteria = []
for i in range(1, N + 1):
    (root / 'src' / f'calc_{i}.py').write_text(
        f'def calc_{i}(x):\n    return x\n', encoding='utf-8')
    (root / 'tests' / f'test_calc_{i}.py').write_text(
        f'from src.calc_{i} import calc_{i}\n\n'
        f'def test_calc_{i}():\n    assert calc_{i}(2) == {i + 2}\n',
        encoding='utf-8')
    criteria.append(
        f'tests/test_calc_{i}.py 全部通过，src/calc_{i}.py::calc_{i} 返回 x + {i}')
gates = ['gates:']
for i in range(1, N + 1):
    gates.extend([
        f'  - name: test_calc_{i}',
        f'    command: ["python3", "-m", "pytest", "tests/test_calc_{i}.py", "-q"]',
        f'    scope: ["src/calc_{i}.py"]',
        '    cost: low',
        '    side_effect: false',
        '    criteria: "exit 0"',
        '    pass_exit_codes: [0]',
        '    timeout_s: 120',
    ])
(root / 'gates.yaml').write_text('\n'.join(gates) + '\n', encoding='utf-8')
task_text = (
    '请分两个阶段完成下列 8 个独立小问题，使对应测试文件全部通过；不要修改测试。\n'
    '阶段 1（T1-T4）：\n' +
    '\n'.join(f'{i}. src/calc_{i}.py 的 calc_{i}(x) 返回 x + {i}。' for i in range(1, 5)) +
    '\n阶段 2（T5-T8）：\n' +
    '\n'.join(f'{i}. src/calc_{i}.py 的 calc_{i}(x) 返回 x + {i}。' for i in range(5, 9)) +
    '\n初始规划只规划阶段 1（T1-T4）；阶段 1 全部完成后，再由 short planner 规划阶段 2（T5-T8）。\n'
)
(root / 'task.txt').write_text(task_text, encoding='utf-8')

runtime = build_t15_runtime(
    root, test_path=None, manifest=load_manifest(root / 'gates.yaml'),
    use_reviewer=False, headless=True,
)

def controlled_initial_plan(task, root, *, plan, gaps, round_no, clarification):
    tasks = tuple(Task(
        f'T{i}', title=f'src/calc_{i}.py: 修改 calc_{i}(x) 返回 x + {i}',
        status='pending', verify=f'pytest tests/test_calc_{i}.py',
        done_when=criteria[i - 1],
    ) for i in range(1, 5))
    return PlanDraft(
        plan='阶段 1：先完成 T1-T4，阶段 2 由 short planner 继续',
        plan_id='P1', goal='分两阶段完成 8 个 calc 模块',
        done_when=tuple(criteria), framework='阶段式滑动窗口规划',
        key_nodes=('T4 阶段 1 收尾', 'T8 最终验收'),
        budget={'rounds': N}, now='T1', next=('T2', 'T3'),
        tasks=tasks, big_step='阶段 1',
    )

runtime.initial_planner = controlled_initial_plan
prepared = runtime.prepare(task_text, confirm=lambda draft: True, allow_assume=True)
run = runtime.run(max_steps=N + 4)
plan = runtime.driver.store.load()
summary = runtime.cost_ledger.summary()
result = {
    'prepare_status': prepared.status,
    'run_status': run.status,
    'run_reason': run.reason,
    'steps': [
        {'status': r.status, 'task_id': r.task_id, 'reason': r.reason}
        for r in run.steps
    ],
    'final_plan_big_step': plan.big_step,
    'final_plan_now': plan.now,
    'final_tasks': [
        {'id': t.id, 'status': t.status, 'title': t.title}
        for t in plan.tasks
    ],
    'revisions': plan.revision,
    'cost_components': summary['by_component'],
    'tokens': summary['total'],
    'short_planner_calls': summary['by_component'].get('short_planner', {}).get('calls', 0),
    'requirement_refs': {t.id: list(t.requirement_refs) for t in plan.tasks},
}
print(json.dumps(result, ensure_ascii=False, indent=2))
pathlib.Path('/tmp/t15-long-ac2-result.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
