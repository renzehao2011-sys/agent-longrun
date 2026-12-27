"""Frozen default system bytes for the own core."""
from __future__ import annotations

import hashlib

import pytest

from core import system as S


def test_default_v_lean_system_is_frozen():
    assert S.DEFAULT_SLOT == "v_lean"
    data = S.build_system()
    assert len(data) == 686
    assert hashlib.sha256(data).hexdigest() == (
        "c506a12a9da68f62737303034a31351c5b1937230a2a41b9f61ce0230ed403ae"
    )
    text = data.decode("utf-8")
    assert text.startswith("# CONTROL LAW\n")
    assert "# SYSTEM SLOT: v_lean" in text
    assert "# ENVELOPE" not in text and "# TOOLS" not in text


def test_unknown_slot_is_rejected():
    with pytest.raises(ValueError, match="unknown slot"):
        S.build_system("v_missing")


def test_executor_role_system_is_frozen():
    assert S.DEFAULT_EXECUTOR_SLOT == "executor_role"
    data = S.build_executor_system()
    assert len(data) == 276
    assert hashlib.sha256(data).hexdigest() == (
        "a2cc1f72afc2cd00537f27364c2d7300cddc3d378030c9372bce7e56262ec87c"
    )
    text = data.decode("utf-8")
    assert text.startswith("# T15 EXECUTOR\n")
    assert "CONTROL LAW" not in text
    assert "ENVELOPE" not in text
