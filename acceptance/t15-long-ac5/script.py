import json
import pathlib
import shutil
import subprocess
import sys

root = pathlib.Path('/tmp/t15-long-ac5')
if root.exists():
    shutil.rmtree(root)
(root / 'src').mkdir(parents=True)
(root / 'tests').mkdir()
(root / 'src' / '__init__.py').write_text('', encoding='utf-8')
N = 4
for i in range(1, N + 1):
    (root / 'src' / f'lib_{i}.py').write_text(
        f'def calc_{i}(x):\n    return x\n', encoding='utf-8')
    (root / 'tests' / f'test_lib_{i}.py').write_text(
        f'from src.lib_{i} import calc_{i}\n\n'
        f'def test_calc_{i}():\n    assert calc_{i}(2) == {i + 2}\n',
        encoding='utf-8')
gates = ['gates:']
for i in range(1, N + 1):
    gates.extend([
        f'  - name: test_lib_{i}',
        f'    command: ["python3", "-m", "pytest", "tests/test_lib_{i}.py", "-q"]',
        f'    scope: ["src/lib_{i}.py"]',
        '    cost: low',
        '    side_effect: false',
        '    criteria: "exit 0"',
        '    pass_exit_codes: [0]',
        '    timeout_s: 120',
    ])
(root / 'gates.yaml').write_text('\n'.join(gates) + '\n', encoding='utf-8')
task_text = (
    '请完成以下 4 个独立修复，使对应测试全部通过；不要修改测试。\n' +
    '\n'.join(f'{i}. src/lib_{i}.py 的 calc_{i}(x) 返回 x + {i}。'
              for i in range(1, N + 1)) + '\n'
)
(root / 'task.txt').write_text(task_text, encoding='utf-8')
killed = subprocess.run(
    [sys.executable, '/tmp/t15_long_ac5_runner.py', '--phase', 'kill', '--root', str(root)],
    capture_output=True, text=True, timeout=300,
)
(root / 'kill-stdout.log').write_text(killed.stdout, encoding='utf-8')
(root / 'kill-stderr.log').write_text(killed.stderr, encoding='utf-8')
print('kill_returncode=', killed.returncode)
print('kill_stdout=', killed.stdout[:500])
print('kill_stderr=', killed.stderr[:500])

sys.path.insert(0, '/root/workspace/pap-longrun')
from plan_state import PlanStore

plan_after_kill = PlanStore(root).load()
after_kill = {
    'returncode': killed.returncode,
    'marker_exists': (root / 'ac5-killed.marker').exists(),
    'review_pending_exists': (root / 'review.pending.json').exists(),
    'plan_tasks': [{'id': t.id, 'status': t.status} for t in plan_after_kill.tasks],
    'executor_calls': [
        json.loads(line) for line in (root / 'executor.calls.jsonl').read_text().splitlines()
        if line.strip()
    ] if (root / 'executor.calls.jsonl').exists() else [],
    'review_attempts': [
        json.loads(line) for line in (root / 'review.attempts.jsonl').read_text().splitlines()
        if line.strip()
    ] if (root / 'review.attempts.jsonl').exists() else [],
}
resume = subprocess.run(
    [sys.executable, '/tmp/t15_long_ac5_runner.py', '--phase', 'resume', '--root', str(root)],
    capture_output=True, text=True, timeout=600,
)
(root / 'resume-stdout.log').write_text(resume.stdout, encoding='utf-8')
(root / 'resume-stderr.log').write_text(resume.stderr, encoding='utf-8')
print('resume_returncode=', resume.returncode)
print('resume_stdout=', resume.stdout[-1000:])
print('resume_stderr=', resume.stderr[:500])
resume_result = json.loads((root / 'resume-result.json').read_text(encoding='utf-8')) if (root / 'resume-result.json').exists() else None
plan_final = PlanStore(root).load()
review_files = []
for p in sorted((root / 'reviews').glob('*.json')):
    d = json.loads(p.read_text(encoding='utf-8'))
    r = d.get('report') or d
    review_files.append({
        'file': p.name,
        'node': (r.get('node') or {}).get('id'),
        'verdict': r.get('verdict'),
        'findings': len(r.get('findings') or []),
    })
all_executor_calls = [
    json.loads(line) for line in (root / 'executor.calls.jsonl').read_text().splitlines()
    if line.strip()
] if (root / 'executor.calls.jsonl').exists() else []
all_review_attempts = [
    json.loads(line) for line in (root / 'review.attempts.jsonl').read_text().splitlines()
    if line.strip()
] if (root / 'review.attempts.jsonl').exists() else []
result = {
    'killed_run': after_kill,
    'resume_returncode': resume.returncode,
    'resume_result': resume_result,
    'final_tasks': [{'id': t.id, 'status': t.status} for t in plan_final.tasks],
    'review_files': review_files,
    'executor_calls': all_executor_calls,
    'review_attempts': all_review_attempts,
    'review_pending_exists_final': (root / 'review.pending.json').exists(),
}
print(json.dumps(result, ensure_ascii=False, indent=2))
pathlib.Path('/tmp/t15-long-ac5-result.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
