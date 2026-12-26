import json
import pathlib
import shutil
import sys

sys.path.insert(0, '/root/workspace/pap-longrun')
from t15_runtime import build_t15_runtime, load_env_file
load_env_file()

from gate_adapter import GateManifest

root = pathlib.Path('/tmp/t31-a4-t9-smoke2')
if root.exists():
    shutil.rmtree(root)
(root / 'src').mkdir(parents=True)
(root / 'tests').mkdir()
(root / 'src' / '__init__.py').write_text('', encoding='utf-8')
(root / 'src' / 'a.py').write_text(
    'class Counter:\n    def __init__(self):\n        self.n = 0\n\n'
    '    def reset(self):\n        self.n = 0\n'
    '        # 返回值语义尚未定义\n',
    encoding='utf-8',
)
(root / 'tests' / 'test_a.py').write_text(
    'from src.a import Counter\n\n'
    'def test_counter_reset_importable():\n'
    '    c = Counter(); c.n = 3; c.reset(); assert c.n == 0\n',
    encoding='utf-8',
)
runtime = build_t15_runtime(
    root, test_path='tests/test_a.py',
    manifest=GateManifest(gates=()), use_reviewer=False,
)
prepared = runtime.prepare(
    '在 src/a.py 完善 Counter.reset()：清空计数后应该返回 True 还是 None 目前没有约定，'
    '请先向用户确认返回值语义，再实现；不要修改 tests/test_a.py。',
    confirm=lambda draft: True,
    allow_assume=True,
)
rounds = []
if prepared.planning is not None:
    for r in prepared.planning.rounds:
        rounds.append({
            'round_no': r.round_no,
            'questions': len(r.questions),
            'clarify_ok': r.clarify_ok,
            'clarify_reason': r.clarify_reason,
            'asked': list(r.asked),
            'assumed': list(r.assumed),
            'reused': list(r.reused),
            'missing': list(r.missing),
            'plan_ready': r.plan is not None,
        })
req = (root / 'REQUIREMENTS.md').read_text(encoding='utf-8') if (root / 'REQUIREMENTS.md').exists() else ''
ask = (root / 'ASK_QUEUE.md').read_text(encoding='utf-8') if (root / 'ASK_QUEUE.md').exists() else ''
summary = runtime.cost_ledger.summary()
result = {
    'prepare_status': prepared.status,
    'prepare_reason': prepared.reason,
    'rounds': rounds,
    'plan_id': prepared.plan.plan_id if prepared.plan else None,
    'plan_tasks': [t.id for t in prepared.plan.tasks] if prepared.plan else [],
    'plan_budget': dict(prepared.plan.budget) if prepared.plan else {},
    'requirements_present': bool(req),
    'requirements_text': req,
    'ask_queue_present': bool(ask),
    'ask_queue_text': ask,
    'cost_components': summary['by_component'],
    'tokens': summary['total'],
}
print(json.dumps(result, ensure_ascii=False, indent=2))
pathlib.Path('/tmp/t31-a4-t9-smoke2-result.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
