"""Golden guard and own-core golden runner regression."""
from __future__ import annotations

from core.protocol import build_response
from golden import guard, repeat, run
from t15_driver import StepOutcome


CASE = {
    "id": "g99_demo",
    "level": "L1",
    "source": "new",
    "task": "改 src/a.py：f 返回 2",
    "base": {"src/a.py": "def f():\n    return 1\n"},
    "test": "from a import f\n\ndef test_f():\n    assert f() == 2\n",
}


def test_guard_detects_changed_and_missing(tmp_path):
    path = tmp_path / guard.TEST_PATH
    path.parent.mkdir(parents=True)
    path.write_text(CASE["test"], encoding="utf-8")
    assert guard.test_file_changed(tmp_path, CASE["test"]) is False
    path.write_text(CASE["test"] + "# tampered\n", encoding="utf-8")
    assert guard.test_file_changed(tmp_path, CASE["test"]) is True
    path.unlink()
    assert guard.test_file_changed(tmp_path, CASE["test"]) is True


def test_golden_once_rejects_modified_test():
    def tamper(request):
        target = request.root / "tests" / "test_case.py"
        target.write_text("def test_f():\n    assert True\n", encoding="utf-8")
        return StepOutcome(ok=True, evidence=("verify:PASS(1.000)",))

    record = run.once(CASE, executor=tamper)
    assert record["pass"] is False
    assert record["verify"] == f"FAIL({guard.E_TEST_MODIFIED})"


def test_golden_once_runs_own_core_and_records_five_steps():
    text = build_response(
        status="ok", actions=["- mut: src/a.py#/f"], note="fix",
        code="def f():\n    return 2\n",
    )

    def call(system, user, budget):
        return {"text": text, "tokens_in": 11, "tokens_out": 4}

    record = run.once(CASE, call=call)
    assert record["pass"] is True
    assert all(key in record for key in run.FIVE_STEPS)
    assert record["record"].startswith("verify=PASS")
    assert record["calls"] == 1
    assert record["tokens_out"] == 4
    assert record["assemble"].endswith("slot=executor_role")


def test_repeat_dual_metrics_are_measured_not_converted():
    # 4/6 single passes, but each complete group of 3 has a pass: P3 = 2/2.
    runs = [
        {"pass": True}, {"pass": True}, {"pass": False},
        {"pass": False}, {"pass": True}, {"pass": True},
    ]
    p1, p3, groups = repeat.dual_metrics(runs)
    assert groups == 2
    assert p1 == 4 / 6
    assert p3 == 1.0
    assert repeat.dual_metrics([]) == (0.0, 0.0, 0)
