import json
import pathlib
import shutil
import sys
from types import SimpleNamespace

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import load_env_file
load_env_file()

from core import llm as core_llm
import planner_adapter as PA

root = pathlib.Path('/tmp/t15-f6-retry-smoke')
if root.exists():
    shutil.rmtree(root)
(root / 'src').mkdir(parents=True)
(root / 'tests').mkdir()
(root / 'src' / '__init__.py').write_text('', encoding='utf-8')
(root / 'src' / 'a.py').write_text('def f():\n    return 1\n', encoding='utf-8')
(root / 'tests' / 'test_a.py').write_text(
    'from src.a import f\n\ndef test_f():\n    assert f() == 2\n',
    encoding='utf-8',
)

calls = []

def real_call(system, user, budget):
    out = core_llm.call('deepseek-flash', system, user, budget)
    calls.append({
        'attempt': len(calls) + 1,
        'tokens_in': out.get('tokens_in', 0),
        'tokens_out': out.get('tokens_out', 0),
        'user': user,
        'text': out.get('text', ''),
    })
    return out

def sabotaged_call(system, user, budget):
    out = real_call(system, user, budget)
    if len(calls) == 1:
        payload = PA._json_object(out.get('text', ''))
        tasks = payload.get('tasks') or []
        pending = sum(1 for t in tasks if isinstance(t, dict)
                      and t.get('status', 'pending') != 'done')
        bad_rounds = max(0, pending - 1)
        payload.setdefault('budget', {})['rounds'] = bad_rounds
        calls[-1]['sabotaged_rounds'] = bad_rounds
        calls[-1]['pending_tasks'] = pending
        modified = dict(out)
        modified['text'] = json.dumps(payload, ensure_ascii=False)
        return modified
    return out

planner = PA.make_initial_planner(call=sabotaged_call)
draft = planner(
    '修 src/a.py 的 f 返回 2，使 tests/test_a.py 通；不要修改测试。',
    root, plan='', gaps=(), round_no=1,
    clarification=SimpleNamespace(requirements_text=''),
)
result = {
    'calls': len(calls),
    'first_sabotaged_rounds': calls[0].get('sabotaged_rounds'),
    'first_pending_tasks': calls[0].get('pending_tasks'),
    'first_tokens_in': calls[0].get('tokens_in', 0),
    'first_tokens_out': calls[0].get('tokens_out', 0),
    'second_tokens_in': calls[1].get('tokens_in', 0) if len(calls) > 1 else 0,
    'second_tokens_out': calls[1].get('tokens_out', 0) if len(calls) > 1 else 0,
    'second_saw_feedback': len(calls) > 1 and '上次输出问题' in calls[1]['user'],
    'second_saw_budget_error': len(calls) > 1 and 'budget.rounds=' in calls[1]['user'],
    'final_plan_id': draft.plan_id,
    'final_budget_rounds': draft.budget.get('rounds'),
    'final_tasks': len(draft.tasks),
}
print(json.dumps(result, ensure_ascii=False, indent=2))
pathlib.Path('/tmp/t15-f6-retry-smoke-result.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
# Keep user prompts for evidence (truncate? no; they are small).
pathlib.Path('/tmp/t15-f6-retry-smoke-users.json').write_text(
    json.dumps([{'attempt': c['attempt'], 'user': c['user']} for c in calls],
               ensure_ascii=False, indent=2), encoding='utf-8')
