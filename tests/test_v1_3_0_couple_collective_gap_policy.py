"""Targeted tests for the opt-in collective-care gap policy."""

from pathlib import Path

import pytest

from fumades_solver.indicators import compute_couple_indicators
from fumades_solver.io import load_problem
from fumades_solver.model import (
    _configured_couple_collective_gap_limit,
    solve_cp_sat,
)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "acceptance" / "couple_reference_002"
PARAMS = ROOT / "config" / "parameters"
CONFIG = ROOT / "config" / "solver.json"


def test_collective_gap_policy_is_opt_in_per_couple():
    assert _configured_couple_collective_gap_limit({}, "ANY") is None
    config = {"couple_collective_gap_limits_minutes": {"CPL-ACC-002": 5}}
    assert _configured_couple_collective_gap_limit(config, "CPL-ACC-002") == 5
    assert _configured_couple_collective_gap_limit(config, "ANOTHER-COUPLE") is None


def test_invalid_collective_gap_policy_is_rejected():
    with pytest.raises(ValueError):
        _configured_couple_collective_gap_limit(
            {"couple_collective_gap_limits_minutes": {"CPL-ACC-002": -1}},
            "CPL-ACC-002",
        )
    with pytest.raises(ValueError):
        _configured_couple_collective_gap_limit(
            {"couple_collective_gap_limits_minutes": 5},
            "CPL-ACC-002",
        )


def test_acceptance_case_002_enforces_five_minute_collective_gap():
    pytest.importorskip("ortools.sat.python.cp_model")
    problem = load_problem(DATA, PARAMS, CONFIG)
    limit = _configured_couple_collective_gap_limit(
        problem["config"],
        "CPL-ACC-002",
    )
    assert limit == 5

    rows, diagnostics = solve_cp_sat(problem)

    assert diagnostics["status"] in {"OPTIMAL", "FEASIBLE"}
    indicators = compute_couple_indicators(rows, problem["stays"], 5)
    assert indicators
    assert max(row["max_collective_gap_minutes"] for row in indicators) <= limit
