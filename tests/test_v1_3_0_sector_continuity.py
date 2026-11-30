from __future__ import annotations

import pytest

from fumades_solver.indicators import compute_daily_indicators
from fumades_solver.model import solve_cp_sat


def continuity_problem(weights: dict[str, int]) -> dict:
    return {
        "config": {
            "planning_day_start": "07:45",
            "planning_day_end": "09:00",
            "time_step_minutes": 5,
            "max_solve_seconds": 10,
            "num_search_workers": 1,
            "objective_weights": {
                "preferred_start_deviation": 0,
                "preferred_day_start_deviation": 0,
                "patient_path_span": 0,
                "terebenthine_not_last": 0,
                "couple_start_gap": 0,
                "couple_end_gap": 0,
                "couple_collective_sync": 0,
                "couple_preferred_sync": 0,
                **weights,
            },
            "rule_switches": {
                "enforce_resource_capacity": True,
                "enforce_intersector_transitions": True,
                "enforce_vr_irrigation_first": False,
                "enforce_workforce_pools": False,
            },
        },
        "stays": [{
            "stay_id": "S-1",
            "client_ref": "PSEUDO-1",
            "primary_orientation": "RH",
            "secondary_orientation": "DER",
            "earliest_start": "07:45",
            "preferred_day_start": "07:45",
            "latest_start": "09:00",
        }],
        "requests": [
            {"request_id": "RH-1", "stay_id": "S-1", "service_date": "2027-06-07", "care_code": "R1", "sector": "RH", "mode_plan": "AVEC_RESSOURCE"},
            {"request_id": "DER-1", "stay_id": "S-1", "service_date": "2027-06-07", "care_code": "D1", "sector": "DER", "mode_plan": "AVEC_RESSOURCE"},
            {"request_id": "RH-2", "stay_id": "S-1", "service_date": "2027-06-07", "care_code": "R2", "sector": "RH", "mode_plan": "AVEC_RESSOURCE"},
        ],
        "care_types": [
            {"care_code": "R1", "mode_plan": "AVEC_RESSOURCE", "occupancy_minutes": "5", "workforce_pool": "", "vr_entry_first": "0"},
            {"care_code": "D1", "mode_plan": "AVEC_RESSOURCE", "occupancy_minutes": "5", "workforce_pool": "", "vr_entry_first": "0"},
            {"care_code": "R2", "mode_plan": "AVEC_RESSOURCE", "occupancy_minutes": "5", "workforce_pool": "", "vr_entry_first": "0"},
        ],
        "resources": [
            {"resource_id": "RR1", "capacity": "1", "open_start": "07:45", "open_end": "09:00", "active": "1"},
            {"resource_id": "RD1", "capacity": "1", "open_start": "07:45", "open_end": "09:00", "active": "1"},
            {"resource_id": "RR2", "capacity": "1", "open_start": "07:45", "open_end": "09:00", "active": "1"},
        ],
        "compatibilities": [
            {"care_code": "R1", "sector": "RH", "resource_id": "RR1", "active": "1"},
            {"care_code": "D1", "sector": "DER", "resource_id": "RD1", "active": "1"},
            {"care_code": "R2", "sector": "RH", "resource_id": "RR2", "active": "1"},
        ],
        "transitions": [
            {"from_sector": "RH", "to_sector": "DER", "minutes": "0"},
            {"from_sector": "DER", "to_sector": "RH", "minutes": "0"},
        ],
        "workforce": [],
    }


def test_sector_continuity_prefers_primary_start_and_avoids_return():
    pytest.importorskip("ortools.sat.python.cp_model")
    problem = continuity_problem({
        "primary_sector_start_mismatch": 100,
        "intersector_move": 10,
        "sector_return": 50,
    })
    rows, diagnostics = solve_cp_sat(problem)
    assert diagnostics["status"] == "OPTIMAL"
    daily = compute_daily_indicators(rows, problem["stays"])
    assert daily[0]["first_sector"] == "RH"
    assert daily[0]["intersector_moves"] == 1
    assert daily[0]["sector_returns"] == 0
    assert diagnostics["sector_continuity"]["selected"] == {
        "primary_sector_start_mismatch": 0,
        "intersector_move": 1,
        "sector_return": 0,
    }


def test_zero_weights_leave_sector_continuity_objectives_disabled():
    pytest.importorskip("ortools.sat.python.cp_model")
    problem = continuity_problem({
        "primary_sector_start_mismatch": 0,
        "intersector_move": 0,
        "sector_return": 0,
    })
    _, diagnostics = solve_cp_sat(problem)
    assert diagnostics["status"] == "OPTIMAL"
    assert diagnostics["sector_continuity"]["enabled"] is False
    assert not ({
        "primary_sector_start_mismatch", "intersector_move", "sector_return"
    } & diagnostics["objective_term_counts"].keys())


def test_single_sector_day_skips_redundant_continuity_circuit():
    pytest.importorskip("ortools.sat.python.cp_model")
    problem = continuity_problem({
        "primary_sector_start_mismatch": 1000,
        "intersector_move": 100,
        "sector_return": 500,
    })
    for request in problem["requests"]:
        request["sector"] = "RH"
    for compatibility in problem["compatibilities"]:
        compatibility["sector"] = "RH"
    _, diagnostics = solve_cp_sat(problem)
    assert diagnostics["status"] == "OPTIMAL"
    assert diagnostics["sector_continuity"]["day_counts"] == {
        "modeled_multisector": 0,
        "skipped_single_sector": 1,
    }
    assert diagnostics["sector_continuity"]["selected"] == {
        "primary_sector_start_mismatch": 0,
        "intersector_move": 0,
        "sector_return": 0,
    }
