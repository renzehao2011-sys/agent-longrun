import json
import pathlib
import shutil
import sys
import tempfile
import time
from types import SimpleNamespace

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import load_env_file
load_env_file()
from core import llm as core_llm
from planner_adapter import make_initial_planner
from reviewer_adapter import make_model_reviewer
from checkpoint_review import ReviewRequest
from gate_adapter import LayerResult

MODEL = 'deepseek-flash'
GROUPS = ['text', 'json_object']
PLANNER_CASES = ['g01_threshold', 'g21_bigfile_tax']
REPEATS = 2

def make_case_repo(case_path, root):
    case = json.loads(case_path.read_text(encoding='utf-8'))
    for rel, content in case['base'].items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
    test_path = root / 'tests' / 'test_case.py'
    test_path.parent.mkdir(parents=True, exist_ok=True)
    test_path.write_text(case['test'], encoding='utf-8')
    return case

def call_group(group, system, user, budget):
    rf = {'type': 'json_object'} if group == 'json_object' else None
    return core_llm.call(MODEL, system, user, budget, response_format=rf)

results = []
start = time.time()
for repeat in range(1, REPEATS + 1):
    for case_name in PLANNER_CASES:
        case_path = pathlib.Path('/root/workspace/pap-longrun/golden/cases') / f'{case_name}.json'
        for group in GROUPS:
            tmp = pathlib.Path(tempfile.mkdtemp(prefix='planner-ab-'))
            try:
                case = make_case_repo(case_path, tmp)
                calls = {'n': 0, 'tokens_in': 0, 'tokens_out': 0, 'raw_last': ''}
                def call(system, user, budget):
                    calls['n'] += 1
                    resp = call_group(group, system, user, budget)
                    calls['tokens_in'] += int(resp.get('tokens_in', 0) or 0)
                    calls['tokens_out'] += int(resp.get('tokens_out', 0) or 0)
                    calls['raw_last'] = str(resp.get('text', ''))[:500]
                    return resp
                planner = make_initial_planner(call=call)
                draft = planner(
                    case['task'], tmp, plan='', gaps=(), round_no=1,
                    clarification=SimpleNamespace(requirements_text=''),
                )
                row = {
                    'kind': 'planner', 'repeat': repeat, 'case': case_name,
                    'group': group, 'ok': True, 'calls': calls['n'],
                    'tokens_in': calls['tokens_in'],
                    'tokens_out': calls['tokens_out'],
                    'task_count': len(draft.tasks),
                    'plan_id': draft.plan_id,
                    'done_when_count': len(draft.done_when),
                    'verify_present': all(bool(t.verify) for t in draft.tasks),
                    'raw_last': calls['raw_last'],
                }
            except Exception as exc:
                row = {
                    'kind': 'planner', 'repeat': repeat, 'case': case_name,
                    'group': group, 'ok': False,
                    'error': f'{type(exc).__name__}: {exc}',
                }
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            results.append(row)
            print(json.dumps(row, ensure_ascii=False), flush=True)

# Reviewer cases: one simple clean review request.
for repeat in range(1, REPEATS + 1):
    for group in GROUPS:
        tmp = pathlib.Path(tempfile.mkdtemp(prefix='reviewer-ab-'))
        try:
            (tmp / 'src').mkdir()
            (tmp / 'src' / 'a.py').write_text(
                'def f():\n    return 2\n', encoding='utf-8')
            request = ReviewRequest(
                root=tmp, node_id='M1', node_kind='milestone',
                plan_revision=2, layer='milestone', trigger='marked_done',
                gate=LayerResult(layer='milestone', requires_review=False, results=()),
                changed_paths=('src/a.py',),
                task_context='验收：src/a.py 的 f 返回 2。',
            )
            calls = {'n': 0, 'tokens_in': 0, 'tokens_out': 0, 'raw_last': ''}
            def call(system, user, budget):
                calls['n'] += 1
                resp = call_group(group, system, user, budget)
                calls['tokens_in'] += int(resp.get('tokens_in', 0) or 0)
                calls['tokens_out'] += int(resp.get('tokens_out', 0) or 0)
                calls['raw_last'] = str(resp.get('text', ''))[:500]
                return resp
            reviewer = make_model_reviewer(call=call)
            report = reviewer(request)
            row = {
                'kind': 'reviewer', 'repeat': repeat, 'case': 'clean_review',
                'group': group, 'ok': True, 'calls': calls['n'],
                'tokens_in': calls['tokens_in'],
                'tokens_out': calls['tokens_out'],
                'verdict': report.get('verdict'),
                'findings': len(report.get('findings') or []),
                'raw_last': calls['raw_last'],
            }
        except Exception as exc:
            row = {
                'kind': 'reviewer', 'repeat': repeat, 'case': 'clean_review',
                'group': group, 'ok': False,
                'error': f'{type(exc).__name__}: {exc}',
            }
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        results.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)

summary = {
    'groups': GROUPS, 'repeats': REPEATS,
    'planner_cases': PLANNER_CASES,
    'reviewer_cases': ['clean_review'],
    'rows': results,
    'elapsed_s': round(time.time() - start, 1),
}
pathlib.Path('/tmp/planner-reviewer-ab-result.json').write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'elapsed_s': summary['elapsed_s'], 'rows': len(results)},
                 ensure_ascii=False))
