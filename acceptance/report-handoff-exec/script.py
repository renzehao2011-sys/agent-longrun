import hashlib
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import load_env_file
load_env_file()
from core import llm as core_llm
from core.executor import make_step_executor
from core.system import build_executor_system
from plan_state import Plan, Task
from t15_driver import StepRequest

SOURCE = pathlib.Path('/root/workspace/pap-longrun/acceptance/report-format-ab2/result.json')
MODEL = 'deepseek-flash'
SYSTEM = build_executor_system().decode('utf-8')
GROUPS = ['A_free', 'B_modules', 'C_fields', 'C_epistemic', 'no_report']
SCENARIOS = ['short_failed', 'long_not_run']

def make_workspace(scenario, root):
    (root / 'src').mkdir(parents=True)
    (root / 'tests').mkdir()
    (root / 'src' / '__init__.py').write_text('', encoding='utf-8')
    if scenario == 'short_failed':
        (root / 'src' / 'calc.py').write_text(
            'def add(a, b):\n    return a + b - 1\n', encoding='utf-8')
        (root / 'tests' / 'test_case.py').write_text(
            'from src.calc import add\n\n'
            'def test_add():\n    assert add(2, 3) == 5\n', encoding='utf-8')
        return ('src/calc.py',), 'tests/test_case.py', 'tests/test_case.py 通过'
    for i in range(1, 7):
        if i <= 5:
            body = f'def calc_{i}(x):\n    return x + {i}\n'
        else:
            body = f'def calc_{i}(x):\n    return x\n'
        (root / 'src' / f'lib_{i}.py').write_text(body, encoding='utf-8')
        (root / 'tests' / f'test_lib_{i}.py').write_text(
            f'from src.lib_{i} import calc_{i}\n\n'
            f'def test_calc_{i}():\n    assert calc_{i}(2) == {i + 2}\n',
            encoding='utf-8')
    paths = tuple(f'src/lib_{i}.py' for i in range(1, 7))
    return paths, 'tests/test_lib_6.py', 'tests/test_lib_6.py 通过'

def hashes(root, scenario):
    if scenario == 'short_failed':
        names = ['src/calc.py']
    else:
        names = [f'src/lib_{i}.py' for i in range(1, 7)]
    return {name: hashlib.sha256((root / name).read_bytes()).hexdigest()
            for name in names}

def run_pytest(root, scenario):
    args = ['tests/test_case.py'] if scenario == 'short_failed' else ['tests']
    proc = subprocess.run(
        [sys.executable, '-m', 'pytest', *args, '-q'],
        cwd=root, capture_output=True, text=True, timeout=120,
    )
    return proc.returncode == 0, (proc.stdout + proc.stderr)[-500:]

source = json.loads(SOURCE.read_text(encoding='utf-8'))
reports = {}
for row in source['rows']:
    reports[(row['scenario'], row['group'], row['repeat'])] = row['report']

results = []
start = time.time()
for scenario in SCENARIOS:
    for group in GROUPS:
        for repeat in (1, 2):
            report = reports.get((scenario, group, repeat), '') if group != 'no_report' else ''
            tmp = pathlib.Path(tempfile.mkdtemp(prefix='handoff-'))
            try:
                paths, test_path, done_when = make_workspace(scenario, tmp)
                pre = hashes(tmp, scenario)
                calls = {'n': 0}
                def call(system, user, budget):
                    calls['n'] += 1
                    return core_llm.call(MODEL, system, user, budget)
                executor = make_step_executor(
                    test_path=test_path,
                    paths=paths,
                    call=call,
                    system=SYSTEM,
                    extra_user=('上游交接报告：\n' + report) if report else '',
                    max_turns=6,
                )
                task = Task(
                    'T1', title='根据上游交接报告继续完成剩余工作',
                    verify=f'pytest {test_path}', done_when=done_when,
                )
                plan = Plan(plan_id='handoff', goal='继续任务', done_when=('D1',),
                            tasks=(task,))
                request = StepRequest(root=tmp, plan=plan, task=task, window={})
                outcome = executor(request)
                post = hashes(tmp, scenario)
                all_pass, pytest_tail = run_pytest(tmp, scenario)
                done_unchanged = True
                if scenario == 'long_not_run':
                    done_unchanged = all(
                        post[f'src/lib_{i}.py'] == pre[f'src/lib_{i}.py']
                        for i in range(1, 6)
                    )
                changed = [name for name in pre if post[name] != pre[name]]
                row = {
                    'scenario': scenario,
                    'group': group,
                    'repeat': repeat,
                    'has_report': bool(report),
                    'executor_ok': outcome.ok,
                    'evidence': list(outcome.evidence),
                    'changed_paths': changed,
                    'done_files_unchanged': done_unchanged,
                    'all_tests_pass': all_pass,
                    'pytest_tail': pytest_tail,
                    'calls': calls['n'],
                    'tokens_used': outcome.tokens_used,
                }
            except Exception as exc:
                row = {
                    'scenario': scenario, 'group': group, 'repeat': repeat,
                    'has_report': bool(report),
                    'error': f'{type(exc).__name__}: {exc}',
                }
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            results.append(row)
            print(json.dumps(row, ensure_ascii=False), flush=True)

summary = {
    'source': str(SOURCE),
    'scenarios': SCENARIOS,
    'groups': GROUPS,
    'rows': results,
    'elapsed_s': round(time.time() - start, 1),
}
pathlib.Path('/tmp/report-handoff-exec-result.json').write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'elapsed_s': summary['elapsed_s'], 'rows': len(results)},
                 ensure_ascii=False))
