#!/usr/bin/env python3
"""Prove the recipe-003 lower bound for the strict no-return sector profile."""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from itertools import permutations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fumades_solver.io import load_problem, minutes

DATA = ROOT / "data" / "acceptance" / "rh_der_reference_003"
PARAMS = ROOT / "config" / "parameters"
CONFIG = ROOT / "config" / "solver.json"
TRUE_VALUES = {"1", "true", "TRUE", "oui", "OUI"}


def ceil_grid(value: int, origin: int, step: int) -> int:
    return origin + ((value - origin + step - 1) // step) * step


def compute_bound(problem: dict, target_stay_id: str, required_start: str, first_sector: str) -> dict:
    cfg = problem["config"]
    origin = minutes(cfg["planning_day_start"])
    step = int(cfg.get("time_step_minutes", 5))
    required = minutes(required_start)
    cares = {row["care_code"]: row for row in problem["care_types"]}
    transitions = {
        (row["from_sector"], row["to_sector"]): int(row["minutes"])
        for row in problem["transitions"]
    }
    compatibility: dict[tuple[str, str], list[str]] = defaultdict(list)
    for row in problem["compatibilities"]:
        if str(row.get("active", "1")) in TRUE_VALUES:
            compatibility[(row["care_code"], row["sector"])].append(row["resource_id"])

    locked: dict[tuple[str, str], list[tuple[int, int]]] = defaultdict(list)
    for request in problem["requests"]:
        if request.get("stay_id") == target_stay_id:
            continue
        if not request.get("locked_start") or not request.get("locked_resource"):
            continue
        start = minutes(request["locked_start"])
        duration = int(cares[request["care_code"]]["occupancy_minutes"])
        locked[(request["service_date"], request["locked_resource"])].append(
            (start, start + duration)
        )

    by_day: dict[str, list[dict]] = defaultdict(list)
    for request in problem["requests"]:
        if request.get("stay_id") == target_stay_id and request.get("mode_plan") == "AVEC_RESSOURCE":
            by_day[request["service_date"]].append(request)

    days = []
    for service_date, requests in sorted(by_day.items()):
        sectors = sorted({request["sector"] for request in requests})
        if first_sector not in sectors or len(sectors) != 2:
            raise ValueError(f"expected exactly two sectors including {first_sector}: {service_date} {sectors}")
        second_sector = next(sector for sector in sectors if sector != first_sector)
        blocks = {
            first_sector: [request for request in requests if request["sector"] == first_sector],
            second_sector: [request for request in requests if request["sector"] == second_sector],
        }
        best = None
        for first_order in permutations(blocks[first_sector]):
            for second_order in permutations(blocks[second_sector]):
                sequence = first_order + second_order
                current_end = None
                used: dict[str, list[tuple[int, int]]] = defaultdict(list)
                schedule = []
                valid = True
                for index, request in enumerate(sequence):
                    duration = int(cares[request["care_code"]]["occupancy_minutes"])
                    if index == 0:
                        earliest = required
                    else:
                        previous = sequence[index - 1]
                        earliest = ceil_grid(
                            current_end + transitions.get((previous["sector"], request["sector"]), 0),
                            origin,
                            step,
                        )
                    candidates = []
                    for resource_id in compatibility[(request["care_code"], request["sector"])]:
                        start = earliest
                        while True:
                            conflicts = [
                                (left, right)
                                for left, right in locked[(service_date, resource_id)] + used[resource_id]
                                if start < right and start + duration > left
                            ]
                            if not conflicts:
                                break
                            start = ceil_grid(max(right for _, right in conflicts), origin, step)
                        candidates.append((start, resource_id))
                    if not candidates:
                        valid = False
                        break
                    start, resource_id = min(candidates)
                    if index == 0 and start != required:
                        valid = False
                        break
                    current_end = start + duration
                    used[resource_id].append((start, current_end))
                    schedule.append({
                        "request_id": request["request_id"], "sector": request["sector"],
                        "resource_id": resource_id, "start_minutes": start, "end_minutes": current_end,
                    })
                if not valid:
                    continue
                care_minutes = sum(item["end_minutes"] - item["start_minutes"] for item in schedule)
                span = current_end - required
                candidate = (span - care_minutes, span, schedule)
                if best is None or candidate[:2] < best[:2]:
                    best = candidate
        if best is None:
            raise ValueError(f"no strict-continuity lower-bound schedule for {service_date}")
        days.append({"service_date": service_date, "wait_minutes": best[0], "path_span_minutes": best[1], "schedule": best[2]})

    total_wait = sum(day["wait_minutes"] for day in days)
    total_span = sum(day["path_span_minutes"] for day in days)
    return {
        "method": "enumerated sector-block orders against locked resources, 5-minute grid and transition table",
        "target_stay_id": target_stay_id,
        "required_start": required_start,
        "first_sector": first_sector,
        "day_count": len(days),
        "minimum_total_wait_minutes": total_wait,
        "minimum_mean_path_span_minutes": round(total_span / len(days), 2),
        "days": days,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    scenario = json.loads((DATA / "scenario.json").read_text(encoding="utf-8"))
    target = scenario["target"]
    result = compute_bound(
        load_problem(DATA, PARAMS, CONFIG), target["stay_id"],
        target["preferred_day_start"], scenario["metrics"]["expected_start_sector"],
    )
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
