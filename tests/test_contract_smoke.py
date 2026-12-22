"""O0 contract smoke test: remaining agent-pap core entrypoints are importable.

T9 clarification moved to local workflow/ on 2026-12-23; its contract is covered
by tests/test_workflow_t9.py and tests/test_t9_integration.py.
"""
from __future__ import annotations

import sys

import pytest

from agent_pap import PINNED_VERSION, find_agent_pap_root


def test_public_entrypoints_and_signatures():
    root = find_agent_pap_root()
    if root is None:
        pytest.skip("agent-pap read-only checkout not available")
    sys.path.insert(0, str(root))

    import pap
    from pap import compiler, context, llm, run_task, runner

    assert pap.__version__ == PINNED_VERSION
    assert callable(context.ContextArchive)
    assert callable(compiler.compile_intent)
    assert callable(runner.drive)
    assert callable(llm.call)
    assert isinstance(run_task.HINT, str) and run_task.HINT
