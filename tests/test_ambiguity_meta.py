import pytest

from ambiguity import (
    AMBIGUITY_KINDS,
    AmbiguityCandidate,
    AmbiguityRecord,
    condition_class,
    gate_view,
    human_view,
    route_ambiguity,
    subagent_view,
)


def _record(**overrides):
    data = dict(
        id="A1",
        kind="path",
        decision_point="实现方案选择",
        question="走 A 还是 B？",
        candidates=(
            AmbiguityCandidate(
                "A", "走 A", consequence="快但改动大",
                rationale="现有证据支持", evidence_refs=("code:src/a.py",)),
            AmbiguityCandidate(
                "B", "走 B", consequence="慢但风险低",
                rationale="更保守", evidence_refs=("code:src/b.py",)),
        ),
        impact="low",
        reversibility="local",
        required_authority="auto",
        safe_default="A",
        evidence_refs=("task:T1",),
    )
    data.update(overrides)
    return AmbiguityRecord(**data)


def test_ambiguity_record_has_human_subagent_and_gate_views():
    record = _record()
    human = human_view(record)
    assert "需要决定" in human and "A: 走 A" in human and "结果：快但改动大" in human
    sub = subagent_view(record)
    assert sub["protocol"] == "ambiguity-subagent-v1"
    assert sub["allowed_actions"] == [
        "choose_existing", "request_evidence", "escalate"]
    assert "resolve_irreversible" in sub["cannot"]
    gate = gate_view(record)
    assert gate["protocol"] == "ambiguity/gate-v1"
    assert gate["condition"] == "ambiguity"
    assert gate["stop_status"] == "decision_review_needed"
    assert gate["reason_type"] == "decision_review_needed"
    assert gate["route"] == "assume"


def test_ambiguity_condition_and_routes_split_unknown_authorization_human():
    assert set(AMBIGUITY_KINDS) == {
        "goal", "path", "state_observation", "state_recovery",
        "boundary", "acceptance", "priority",
    }
    assert condition_class("state_observation") == "unknown"
    assert route_ambiguity(_record(
        kind="state_observation", safe_default="",
        required_authority="auto",
    )) == "observe"
    assert condition_class("boundary") == "authorization"
    assert route_ambiguity(_record(
        kind="boundary", safe_default="",
        required_authority="human",
    )) == "authorization"
    assert route_ambiguity(_record(
        reversibility="irreversible", safe_default="",
    )) == "human"
    assert route_ambiguity(_record(
        kind="state_recovery", safe_default="",
    )) == "review"
    assert route_ambiguity(_record(
        impact="high", safe_default="",
    )) == "review"


def test_ambiguity_record_rejects_unsafe_or_invalid_shape():
    with pytest.raises(ValueError, match="至少需要两个"):
        _record(candidates=(
            AmbiguityCandidate("A", "a", rationale="r"),
        ))
    with pytest.raises(ValueError, match="safe_default"):
        _record(safe_default="Z")
    with pytest.raises(ValueError, match="不能设置 safe_default"):
        _record(kind="boundary", required_authority="human")
    with pytest.raises(ValueError, match="不能设置 safe_default"):
        _record(reversibility="irreversible")
    with pytest.raises(ValueError, match="rationale 或 evidence_refs"):
        AmbiguityCandidate("A", "a")
