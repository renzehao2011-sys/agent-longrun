"""Retained old gate 16: golden tests must kill sampled code mutations."""
from __future__ import annotations

import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _module():
    path = ROOT / "tools" / "mutation_check.py"
    spec = importlib.util.spec_from_file_location("mutation_check", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_golden_cases_kill_sampled_mutations():
    module = _module()
    for case_id in ("g01_threshold", "g02_t1_pct", "g12_round_half_up"):
        result = module.check_one(
            ROOT / "golden" / "cases" / f"{case_id}.json", sample=3,
        )
        assert result["total"] > 0, result
        assert result["rate"] >= 0.5, result
