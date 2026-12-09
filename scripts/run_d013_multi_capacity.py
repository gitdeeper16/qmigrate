#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
D-013: EDF vs F2-first across CAPACITY in {1, 2, 3}.

Frozen:
  * src/qmigrate/scheduler.py   -- unchanged
  * src/qmigrate/rescheduler.py -- unchanged
  * SCENARIO / DAG / resources identical to D-012.

Measurement (matches D-012 exactly):
  * simulate_execution(): pressure/violation via advance_time with
    step=1.0 subdivisions (identical to D-012's _advance_subdivided).
  * count_scheduled_missed(): M_final = Z - end_time - Y < 0, restricted
    to tasks present in sched.tasks (identical to print_deadlines).

CAPACITY=1 structural partition (three separate categories):
  * structurally_infeasible: required_units > capacity.
  * dependency_blocked:      dependency closure unsatisfiable after
                             exclusion (iterative).
  * scheduled_missed:        entered the scheduler and finished with
                             M_final < 0.
  * schedulable_ids:         the tasks actually given to schedule()/
                             reschedule().

first_window is NOT emitted (needs resource-occupancy timeline; not
defined from capacity alone).
"""

from __future__ import annotations

import json
import os
import sys
import traceback
from typing import Any, Dict, List, Set, Tuple

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from src.qmigrate.constraints import DependencyGraph
from src.qmigrate.rescheduler import reschedule
from src.qmigrate.scheduler import (
    Schedule,
    ScheduledTask,
    schedule,
)
from src.qmigrate.state_model import (
    MigrationTask,
    OperationalEvent,
    SimulationState,
    TaskStatus,
)

# ---------------------------------------------------------------------------
# Scenario (identical to D-012)
# ---------------------------------------------------------------------------
SCENARIO: List[Tuple[str, int, int, int, List[str]]] = [
    ("A1", 16, 4, 1, []),
    ("A2", 20, 6, 1, []),
    ("B1", 24, 3, 1, ["A1"]),
    ("B2", 28, 5, 2, ["A1"]),
    ("C1", 32, 2, 1, []),
    ("C2", 36, 4, 1, ["B1"]),
    ("D1", 40, 7, 2, ["A2"]),
    ("D2", 44, 3, 1, []),
    ("E1", 50, 5, 1, ["C1"]),
    ("E2", 56, 6, 1, []),
    ("F1", 60, 2, 1, ["D2"]),
    ("F2", 64, 4, 2, []),
    ("G1", 70, 8, 1, ["E1", "F1"]),
    ("G2", 76, 3, 1, []),
    ("H1", 80, 5, 1, ["G2"]),
    ("H2", 90, 4, 2, ["G1"]),
    ("I1", 100, 2, 1, []),
    ("I2", 104, 6, 1, ["H1"]),
    ("J1", 110, 3, 1, []),
    ("J2", 120, 8, 1, ["H2", "I2"]),
]

Z = 96.0
EVENT_T = 10.0
C1_DELAY = 4.0
M_SAFE = 12.0


# ---------------------------------------------------------------------------
# Partition (CAPACITY=1 only)
# ---------------------------------------------------------------------------
def partition_scenario(
    capacity: int,
) -> Tuple[List[Tuple[str, int, int, int, List[str]]], List[str], Dict[str, str]]:
    by_id = {row[0]: row for row in SCENARIO}
    structurally_infeasible: List[str] = []
    schedulable_ids: Set[str] = set()
    for tid, _Y, _X, res, _preds in SCENARIO:
        if res > capacity:
            structurally_infeasible.append(tid)
        else:
            schedulable_ids.add(tid)
    dep_blocked: Dict[str, str] = {}
    changed = True
    while changed:
        changed = False
        for tid in list(schedulable_ids):
            preds = by_id[tid][4]
            missing = [p for p in preds if p not in schedulable_ids]
            if missing:
                dep_blocked[tid] = f"unsatisfiable predecessors: {missing}"
                schedulable_ids.discard(tid)
                changed = True
    schedulable = [by_id[tid] for tid in schedulable_ids]
    return schedulable, structurally_infeasible, dep_blocked


# ---------------------------------------------------------------------------
# Build state/graph
# ---------------------------------------------------------------------------
def build_state_and_graph(
    rows: List[Tuple[str, int, int, int, List[str]]],
    capacity: int,
) -> Tuple[SimulationState, DependencyGraph, Dict[str, int]]:
    tasks: List[MigrationTask] = []
    edges: List[Tuple[str, str]] = []
    req: Dict[str, int] = {}
    for tid, Y, X, res, preds in rows:
        tasks.append(
            MigrationTask(task_id=tid, Y_data=float(Y), X_initial=float(X))
        )
        req[tid] = int(res)
        for p in preds:
            edges.append((p, tid))
    ids = [t.task_id for t in tasks]
    graph = DependencyGraph.from_edges(ids, edges)
    state = SimulationState(
        t=0.0, Z_forecast=Z, tasks=tasks,
        resources_capacity=capacity, M_safe=M_SAFE,
    )
    return state, graph, req


def apply_baseline_to(
    state: SimulationState, base_sched: Schedule, target_t: float
) -> None:
    """Same as D-012."""
    for tid, e in base_sched.tasks.items():
        task = state.tasks[tid]
        if e.end_time <= target_t:
            task.status = TaskStatus.COMPLETED
            task.X_remaining = 0.0
        elif e.start_time <= target_t < e.end_time:
            task.status = TaskStatus.RUNNING
            task.X_remaining = e.end_time - target_t
        else:
            task.status = TaskStatus.PENDING
            task.X_remaining = task.X_initial
    state.t = target_t


# ---------------------------------------------------------------------------
# A-path: apply_delay_no_reschedule (identical to D-012)
# ---------------------------------------------------------------------------
def _descendants(graph: DependencyGraph, node: str) -> Set[str]:
    seen: Set[str] = set()
    stack = list(graph.successors.get(node, set()))
    while stack:
        n = stack.pop()
        if n in seen:
            continue
        seen.add(n)
        stack.extend(graph.successors.get(n, set()))
    return seen


def apply_delay_no_reschedule(
    state: SimulationState,
    base_sched: Schedule,
    graph: DependencyGraph,
    target_id: str,
) -> Schedule:
    """Identical semantics to D-012's local helper.
    NOTE: caller must have applied the operational event to `state` first,
    so state.tasks[target_id].X_remaining reflects the delay."""
    cap = state.resources_capacity
    target = base_sched.tasks[target_id]
    target_new_end = target.start_time + state.tasks[target_id].X_remaining
    placed: Dict[str, ScheduledTask] = {
        target_id: ScheduledTask(
            task_id=target_id,
            start_time=target.start_time,
            end_time=target_new_end,
            resources=target.resources,
        )
    }
    descendants = _descendants(graph, target_id)
    others = [e for e in base_sched.tasks.values() if e.task_id != target_id]
    others.sort(key=lambda e: (e.start_time, e.task_id))

    def used_at(t: float) -> int:
        return sum(e.resources for e in placed.values()
                   if e.start_time <= t < e.end_time)

    def fits(start: float, end: float, units: int) -> bool:
        if start >= end:
            return True
        events = {start, end}
        for e in placed.values():
            if e.start_time < end and e.end_time > start:
                if start < e.start_time < end:
                    events.add(e.start_time)
                if start < e.end_time < end:
                    events.add(e.end_time)
        ev = sorted(events)
        for i in range(len(ev) - 1):
            mid = (ev[i] + ev[i + 1]) / 2.0
            if used_at(mid) + units > cap:
                return False
        return True

    for e in others:
        if e.task_id in descendants:
            continue
        if fits(e.start_time, e.end_time, e.resources):
            placed[e.task_id] = ScheduledTask(
                task_id=e.task_id, start_time=e.start_time,
                end_time=e.end_time, resources=e.resources,
            )

    remaining = [e for e in others if e.task_id in descendants]
    while remaining:
        progress = False
        for e in list(remaining):
            preds = graph.predecessors.get(e.task_id, set())
            if any(p not in placed for p in preds):
                continue
            start = max((placed[p].end_time for p in preds), default=0.0)
            end = start + state.tasks[e.task_id].X_remaining
            placed[e.task_id] = ScheduledTask(
                task_id=e.task_id, start_time=start,
                end_time=end, resources=e.resources,
            )
            remaining.remove(e)
            progress = True
        if not progress:
            for e in remaining:
                start = max((x.end_time for x in placed.values()), default=0.0)
                end = start + state.tasks[e.task_id].X_remaining
                placed[e.task_id] = ScheduledTask(
                    task_id=e.task_id, start_time=start,
                    end_time=end, resources=e.resources,
                )
            break

    makespan = max((x.end_time for x in placed.values()), default=0.0)
    return Schedule(tasks=dict(placed), makespan=makespan, feasible=True)


# ---------------------------------------------------------------------------
# Measurement — EXACT match with D-012
# ---------------------------------------------------------------------------
def _build_execution_state(state: SimulationState) -> SimulationState:
    ex = SimulationState(
        t=state.t, Z_forecast=state.Z_forecast,
        tasks=[
            MigrationTask(task_id=t.task_id, Y_data=t.Y_data,
                          X_initial=t.X_remaining)
            for t in state.tasks.values()
        ],
        resources_capacity=state.resources_capacity,
        M_safe=state.M_safe,
    )
    for tid, orig in state.tasks.items():
        t = ex.tasks[tid]
        t.status = orig.status
        t.X_remaining = orig.X_remaining
        t.pressure_cum = 0.0
        t.violation_cum = 0.0
    return ex


def _prepare_schedule_state(ex: SimulationState, sched: Schedule) -> None:
    for tid, e in sched.tasks.items():
        if tid not in ex.tasks:
            continue
        task = ex.tasks[tid]
        if task.status == TaskStatus.COMPLETED:
            continue
        effective_start = max(e.start_time, ex.t)
        task.X_remaining = max(0.0, e.end_time - effective_start)
        if e.start_time <= ex.t:
            task.status = TaskStatus.RUNNING
        else:
            task.status = TaskStatus.PENDING


def _advance_subdivided(ex: SimulationState, dt: float, step: float = 1.0) -> None:
    remaining = dt
    eps = 1e-9
    while remaining > eps:
        s = min(step, remaining)
        ex.advance_time(s)
        remaining -= s


def simulate_execution(
    state: SimulationState, sched: Schedule, total_time: float
) -> Tuple[float, float]:
    """EXACT copy of D-012's simulate_execution."""
    ex = _build_execution_state(state)
    _prepare_schedule_state(ex, sched)
    starts = sorted(sched.tasks.values(), key=lambda e: e.start_time)
    prev_t = ex.t
    for e in starts:
        if e.start_time > prev_t:
            _advance_subdivided(ex, e.start_time - prev_t)
            prev_t = e.start_time
        t = ex.tasks[e.task_id]
        if t.status != TaskStatus.COMPLETED:
            t.status = TaskStatus.RUNNING
    if ex.t < total_time:
        _advance_subdivided(ex, total_time - ex.t)
    return (
        sum(t.pressure_cum for t in ex.tasks.values()),
        sum(t.violation_cum for t in ex.tasks.values()),
    )


def count_scheduled_missed(
    state: SimulationState, sched: Schedule
) -> Tuple[int, List[str]]:
    """EXACT copy of D-012's print_deadlines logic, without printing."""
    missed_ids: List[str] = []
    for tid in sorted(sched.tasks):
        e = sched.tasks[tid]
        Y = state.tasks[tid].Y_data
        M = Z - e.end_time - Y
        if M < 0:
            missed_ids.append(tid)
    return len(missed_ids), missed_ids


# ---------------------------------------------------------------------------
# Policy runner
# ---------------------------------------------------------------------------
def run_policy(
    policy: str,
    rows: List[Tuple[str, int, int, int, List[str]]],
    capacity: int,
) -> Dict[str, Any]:
    """
    A: EDF baseline, freeze at EVENT_T, apply C1 delay event, then
       apply_delay_no_reschedule. EXACT order of D-012.
    B: freeze at EVENT_T, apply C1 delay event, reschedule (EDF).
    C: freeze at EVENT_T, apply C1 delay event, reschedule (F2-first).
    Measurement identical for all three: simulate_execution with
    total_time = makespan of the resulting schedule; count_scheduled_missed.
    """
    state, graph, req = build_state_and_graph(rows, capacity)
    base = schedule(state, graph, required_units=req)
    apply_baseline_to(state, base, EVENT_T)
    state.apply_operational_event(
        OperationalEvent(task_id="C1", extra_X_months=C1_DELAY)
    )

    if policy == "A":
        sched = apply_delay_no_reschedule(state, base, graph, "C1")
    elif policy == "B":
        result = reschedule(state, graph, req, priority_override=None)
        sched = result.schedule
    elif policy == "C":
        result = reschedule(state, graph, req, priority_override={"F2": 0})
        sched = result.schedule
    else:
        raise ValueError(f"unknown policy: {policy}")

    total_time = max(sched.makespan, state.t)
    pressure, violation = simulate_execution(state, sched, total_time)
    missed, missed_ids = count_scheduled_missed(state, sched)

    return {
        "makespan": sched.makespan,
        "scheduled_missed": missed,
        "scheduled_missed_ids": missed_ids,
        "pressure": pressure,
        "violation": violation,
        "start_times": {tid: e.start_time for tid, e in sched.tasks.items()},
        "end_times": {tid: e.end_time for tid, e in sched.tasks.items()},
    }


def _compare(cases: Dict[str, Any]) -> Dict[str, Any]:
    b, c = cases["B"], cases["C"]
    return {
        "scheduled_missed_B": b["scheduled_missed"],
        "scheduled_missed_C": c["scheduled_missed"],
        "delta_scheduled_missed_C_minus_B":
            c["scheduled_missed"] - b["scheduled_missed"],
        "pressure_B": b["pressure"],
        "pressure_C": c["pressure"],
        "delta_pressure_C_minus_B": c["pressure"] - b["pressure"],
        "violation_B": b["violation"],
        "violation_C": c["violation"],
        "delta_violation_C_minus_B": c["violation"] - b["violation"],
    }


# ---------------------------------------------------------------------------
# Per-capacity run
# ---------------------------------------------------------------------------
def run_capacity(capacity: int) -> Dict[str, Any]:
    result: Dict[str, Any] = {
        "capacity": capacity,
        "special_case": capacity < 2,
        "scenario_task_count": len(SCENARIO),
        "structurally_infeasible": [],
        "dependency_blocked": {},
        "schedulable_task_count": None,
        "schedulable_ids": [],
        "cases": {},
        "errors": [],
    }

    if capacity < 2:
        rows, infeasible, dep_blocked = partition_scenario(capacity)
        result["structurally_infeasible"] = infeasible
        result["dependency_blocked"] = dep_blocked
        result["schedulable_task_count"] = len(rows)
        result["schedulable_ids"] = [r[0] for r in rows]
        if not rows:
            result["errors"].append("No schedulable tasks at this capacity.")
            return result
        try:
            result["cases"] = {
                "A": {"policy": "no_reschedule",
                      **run_policy("A", rows, capacity)},
                "B": {"policy": "EDF",
                      **run_policy("B", rows, capacity)},
                "C": {"policy": "F2_first",
                      **run_policy("C", rows, capacity)},
            }
        except Exception:
            result["errors"].append(traceback.format_exc())
            return result
    else:
        try:
            result["cases"] = {
                "A": {"policy": "no_reschedule",
                      **run_policy("A", SCENARIO, capacity)},
                "B": {"policy": "EDF",
                      **run_policy("B", SCENARIO, capacity)},
                "C": {"policy": "F2_first",
                      **run_policy("C", SCENARIO, capacity)},
            }
        except Exception:
            result["errors"].append(traceback.format_exc())
            return result
        result["schedulable_task_count"] = len(SCENARIO)
        result["schedulable_ids"] = [r[0] for r in SCENARIO]

    result["comparison"] = _compare(result["cases"])

    # Start times of F2/H2/J2 per policy (only if present in the schedule)
    result["start_times"] = {}
    for pol in ("A", "B", "C"):
        st = result["cases"][pol]["start_times"]
        for n in ("F2", "H2", "J2"):
            if n in st:
                result["start_times"].setdefault(n, {})[pol] = st[n]

    return result


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> int:
    report: Dict[str, Any] = {
        "test": "D-013",
        "capacities": [1, 2, 3],
        "measurement": (
            "simulate_execution with step=1.0 subdivisions (identical to "
            "D-012 _advance_subdivided). scheduled_missed via "
            "M_final = Z - end_time - Y < 0 over sched.tasks only. "
            "first_window NOT emitted."
        ),
        "results": {},
    }

    print("=" * 78)
    print("D-013: EDF vs F2-first across CAPACITY in {1, 2, 3}")
    print(f"Scenario: {len(SCENARIO)} tasks, Y x2, C1 +{C1_DELAY} at t={EVENT_T}")
    print("Measurement: D-012 simulate_execution (step=1.0) + print_deadlines")
    print("=" * 78)

    for cap in (1, 2, 3):
        r = run_capacity(cap)
        report["results"][f"capacity_{cap}"] = r

        print(f"\n--- CAPACITY = {cap}  (special_case={r['special_case']}) ---")
        if r["special_case"]:
            print(f"  structurally_infeasible: {r['structurally_infeasible']}")
            print(f"  dependency_blocked:      {r['dependency_blocked']}")
            print(f"  schedulable tasks ({r['schedulable_task_count']}): "
                  f"{r['schedulable_ids']}")

        if r.get("errors"):
            print("  ERRORS:")
            for e in r["errors"]:
                for line in str(e).splitlines():
                    print(f"    {line}")
            continue

        comp = r["comparison"]
        print(
            f"  scheduled_missed  B={comp['scheduled_missed_B']}  "
            f"C={comp['scheduled_missed_C']}  "
            f"(C-B={comp['delta_scheduled_missed_C_minus_B']})"
        )
        print(
            f"  Pressure B={comp['pressure_B']:.4f} C={comp['pressure_C']:.4f}  "
            f"(C-B={comp['delta_pressure_C_minus_B']:+.4f})"
        )
        print(
            f"  Violation B={comp['violation_B']:.4f} C={comp['violation_C']:.4f}  "
            f"(C-B={comp['delta_violation_C_minus_B']:+.4f})"
        )
        print(f"  misses_B: {r['cases']['B']['scheduled_missed_ids']}")
        print(f"  misses_C: {r['cases']['C']['scheduled_missed_ids']}")
        if r.get("start_times"):
            print(f"  start_times (F2/H2/J2): {r['start_times']}")

    out_dir = os.path.join(ROOT, "reports")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "d013_multi_capacity.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)

    print(f"\nReport written to: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
