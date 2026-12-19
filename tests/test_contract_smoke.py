"""O0 contract smoke test: pinned agent-pap public entrypoints are importable."""
from __future__ import annotations

import inspect
import sys

import pytest

from agent_pap import PINNED_VERSION, find_agent_pap_root


def test_public_entrypoints_and_signatures():
    root = find_agent_pap_root()
    if root is None:
        pytest.skip("agent-pap read-only checkout not available")
    sys.path.insert(0, str(root))

    import pap
    from pap import clarify, context, questioner, store

    assert pap.__version__ == PINNED_VERSION
    assert callable(questioner.propose_ambiguity)
    assert callable(clarify.clarify)
    assert callable(store.connect)
    assert callable(context.ContextArchive)

    qsig = inspect.signature(questioner.propose_ambiguity)
    csig = inspect.signature(clarify.clarify)
    assert "plan" in qsig.parameters and "gaps" in qsig.parameters
    assert {"answerer", "allow_assume", "max_questions"} <= set(
        csig.parameters)
