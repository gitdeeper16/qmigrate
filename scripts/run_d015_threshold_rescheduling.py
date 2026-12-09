#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
D-015 v2: Threshold Rescheduling (RUNNING_ONLY_EVENT_GATED) with T' = max(t_cross, EVENT_T).

Policies
--------
A  : No-reschedule (C1 delayed at start, order preserved).
B  : Reschedule at EVENT_T after the operational event (D-012 B).
T  : Reschedule when the threshold triggers.
     - Threshold (D2, RUNNING_ONLY_EVENT_GATED):
         any(task.status == RUNNING and M_i(t) < M_safe)
     - If no crossing by horizon: NO reschedule (recorded explicitly).
     - If crossing at t_cross <  EVENT_T: wait for event, reschedule at EVENT_T.
     - If crossing at t_cross >= EVENT_T: apply event at EVENT_T, advance
       to t_cross, reschedule at t_cross.
     - If crossing at t_cross == EVENT_T: apply event first, then reschedule
       at EVENT_T (same operational state as B).

All policies see the SAME event (C1 +4 at t=10) and use the same
measurement (simulate_execution step=1.0 + M_final<0 over sched.tasks).

Frozen: scheduler.py, rescheduler.py.
"""

from __future__ import annotations

import json
import os
import sys
import traceback
from typing import Any, Dict, List, Optional, Tuple

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from src.qmigrate.constraints import DependencyGraph
from src.qmigrate.rescheduler import reschedule
from src.qmigrate.scheduler import Schedule, ScheduledTask, schedule
from src.qmigrate.state_model import (
    MigrationTask,
    OperationalEvent,
    SimulationState,
    TaskStatus,
)

# ---------------------------------------------------------------------------
# Scenario (identical to D-012 / D-013)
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

CAPACITY = 2
Z = 96.0
EVENT_T = 10.0
C1_DELAY = 4.0
M_SAFE = 12.0
TIME_STEP = 1.0
HORIZON = 200.0


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------
def build_state_and_graph() -> Tuple[SimulationState, DependencyGraph, Dict[str, int]]:
    tasks: List[MigrationTask] = []
    edges: List[Tuple[str, str]] = []
    req: Dict[str, int] = {}
    for tid, Y, X, res, preds in SCENARIO:
        tasks.append(MigrationTask(task_id=tid, Y_data=float(Y), X_initial=float(X)))
        req[tid] = int(res)
        for p in preds:
            edges.append((p, tid))
    ids = [t.task_id for t in tasks]
    graph = DependencyGraph.from_edges(ids, edges)
    state = SimulationState(
        t=0.0, Z_forecast=Z, tasks=tasks,
        resources_capacity=CAPACITY, M_safe=M_SAFE,
    )
    return state, graph, req


def apply_baseline_to(state: SimulationState, base_sched: Schedule, target_t: float) -> None:
    """Freeze state at target_t using baseline schedule (same as D-012)."""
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
# Measurement (identical to D-012 / D-013)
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


def simulate_execution(state: SimulationState, sched: Schedule, total_time: float) -> Tuple[float, float]:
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


def count_scheduled_missed(state: SimulationState, sched: Schedule) -> Tuple[int, List[str]]:
    missed: List[str] = []
    for tid in sorted(sched.tasks):
        e = sched.tasks[tid]
        Y = state.tasks[tid].Y_data
        if Z - e.end_time - Y < 0:
            missed.append(tid)
    return len(missed), missed


# ---------------------------------------------------------------------------
# Threshold detector — D2 (RUNNING_ONLY_EVENT_GATED)
# ---------------------------------------------------------------------------
def _running_below_m_safe(state: SimulationState, m_safe: float) -> List[str]:
    """Return task_ids that are RUNNING and have M_i(t) < m_safe."""
    hits: List[str] = []
    for tid, task in state.tasks.items():
        if task.status != TaskStatus.RUNNING:
            continue
        M = state.Z_rem - task.Y_data - task.X_remaining
        if M < m_safe:
            hits.append(tid)
    return hits


def _step_execution(
    state: SimulationState,
    starts: Dict[str, float],
    ends: Dict[str, float],
) -> None:
    """Update task statuses from a *fixed* (pinned) schedule at state.t."""
    t = state.t
    for tid, task in state.tasks.items():
        if tid not in starts:
            continue
        s, e = starts[tid], ends[tid]
        if t >= e:
            task.status = TaskStatus.COMPLETED
            task.X_remaining = 0.0
        elif s <= t < e:
            task.status = TaskStatus.RUNNING
            task.X_remaining = e - t
        else:
            task.status = TaskStatus.PENDING


def first_threshold_crossing(
    base_sched: Schedule,
    event_t: float,
    c1_delay: float,
    m_safe: float,
    time_step: float = TIME_STEP,
    horizon: float = HORIZON,
) -> Tuple[Optional[float], Dict[str, Any]]:
    """
    Simulate execution of the baseline schedule on a local state, apply the
    operational event at event_t, and return the first t (multiple of
    time_step) at which any RUNNING task satisfies M_i(t) < m_safe.

    Detection is D2 (RUNNING_ONLY_EVENT_GATED).
    """
    state, _, _ = build_state_and_graph()
    starts = {tid: e.start_time for tid, e in base_sched.tasks.items()}
    ends = {tid: e.end_time for tid, e in base_sched.tasks.items()}

    log: Dict[str, Any] = {
        "threshold_definition": "RUNNING_ONLY_EVENT_GATED",
        "event_t": event_t,
        "c1_delay": c1_delay,
        "m_safe": m_safe,
        "step": time_step,
        "horizon": horizon,
        "crossing_time": None,
        "triggering_tasks": [],
        "event_applied": False,
        "event_applied_at": None,
        "checked_steps": 0,
    }

    event_applied = False
    t = 0.0
    while t <= horizon:
        # Apply event just before status update at the crossing time.
        if not event_applied and t >= event_t:
            state.apply_operational_event(
                OperationalEvent(task_id="C1", extra_X_months=c1_delay)
            )
            event_applied = True
            log["event_applied"] = True
            log["event_applied_at"] = t
        # Pin statuses from baseline schedule (execution contract).
        _step_execution(state, starts, ends)
        log["checked_steps"] += 1
        # D2 threshold is only ACTIVE after the event has been applied
        # AND t has reached EVENT_T. Before that, RUNNING tasks may have
        # structural negative margins (I1/J1 at t=0); those are NOT
        # operational triggers.
        threshold_active = event_applied and t >= event_t
        if threshold_active:
            hits = _running_below_m_safe(state, m_safe)
            if hits:
                log["crossing_time"] = t
                log["triggering_tasks"] = hits
                return t, log
        if t >= horizon:
            break
        state.advance_time(time_step)
        t += time_step

    return None, log


# ---------------------------------------------------------------------------
# A baseline (identical to D-012 A)
# ---------------------------------------------------------------------------
def apply_delay_no_reschedule(
    state: SimulationState,
    base_sched: Schedule,
    graph: DependencyGraph,
    target_id: str,
) -> Schedule:
    """Same corrected baseline-delay implementation as D-012."""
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

    def _descendants(node: str) -> set:
        seen, stack = set(), list(graph.successors.get(node, set()))
        while stack:
            n = stack.pop()
            if n in seen:
                continue
            seen.add(n)
            stack.extend(graph.successors.get(n, set()))
        return seen

    descendants = _descendants(target_id)
    others = [
        e for e in base_sched.tasks.values()
        if e.task_id != target_id
    ]
    others.sort(key=lambda e: (e.start_time, e.task_id))

    def _used_at(t: float) -> int:
        return sum(
            e.resources for e in placed.values()
            if e.start_time <= t < e.end_time
        )

    def _fits(start: float, end: float, units: int) -> bool:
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
            mid = (ev[i] + ev[i + 1]) / 2
            if _used_at(mid) + units > cap:
                return False
        return True

    def _next_release_time(start: float, end: float):
        cands = [
            e.end_time for e in placed.values()
            if e.start_time < end
            and e.end_time > start
            and e.end_time > start
        ]
        return min(cands) if cands else None

    def _earliest_feasible(
        start_floor: float, duration: float, units: int
    ) -> float:
        t = start_floor
        visited = set()
        while True:
            if (t, duration) in visited:
                raise RuntimeError(
                    f"Cannot place {duration:.1f}mo / {units}u after "
                    f"{start_floor:.1f}"
                )
            visited.add((t, duration))
            end = t + duration
            if _fits(t, end, units):
                return t
            nt = _next_release_time(t, end)
            if nt is None or nt <= t:
                raise RuntimeError(
                    f"Cannot place {duration:.1f}mo / {units}u after "
                    f"{start_floor:.1f}"
                )
            t = nt

    for e in others:
        tid = e.task_id
        orig = e.start_time
        dur = e.end_time - e.start_time
        units = e.resources

        earliest = orig
        if tid in descendants:
            earliest = max(earliest, target_new_end)

        for pred_id in graph.predecessors.get(tid, set()):
            if pred_id in placed:
                earliest = max(earliest, placed[pred_id].end_time)
            elif pred_id == target_id:
                earliest = max(earliest, target_new_end)

        start = _earliest_feasible(earliest, dur, units)
        placed[tid] = ScheduledTask(
            task_id=tid,
            start_time=start,
            end_time=start + dur,
            resources=units,
        )

    _verify_placement(placed, graph, cap)
    makespan = max(e.end_time for e in placed.values())
    return Schedule(tasks=placed, makespan=makespan, feasible=True)


def _verify_placement(placed, graph, cap):
    for succ, preds in graph.predecessors.items():
        if succ not in placed:
            continue
        for p in preds:
            if p not in placed:
                continue
            if placed[succ].start_time + 1e-9 < placed[p].end_time:
                raise RuntimeError(
                    f"DAG violation: {succ} before {p} ends"
                )

    events = set()
    for e in placed.values():
        events.add(e.start_time)
        events.add(e.end_time)

    ev = sorted(events)
    for i in range(len(ev) - 1):
        mid = (ev[i] + ev[i + 1]) / 2
        used = sum(
            e.resources for e in placed.values()
            if e.start_time <= mid < e.end_time
        )
        if used > cap + 1e-9:
            raise RuntimeError(
                f"Capacity violation at t={mid:.2f}: {used}>{cap}"
            )


def _measure(state: SimulationState, sched: Schedule) -> Dict[str, Any]:
    total_time = max(sched.makespan, state.t)
    p, v = simulate_execution(state, sched, total_time)
    m, mids = count_scheduled_missed(state, sched)
    return {
        "makespan": sched.makespan,
        "scheduled_missed": m,
        "scheduled_missed_ids": mids,
        "pressure": p,
        "violation": v,
        "start_times": {tid: e.start_time for tid, e in sched.tasks.items()},
    }


# ---------------------------------------------------------------------------
# Policies
# ---------------------------------------------------------------------------
def run_A() -> Dict[str, Any]:
    state, graph, req = build_state_and_graph()
    base = schedule(state, graph, required_units=req)
    apply_baseline_to(state, base, EVENT_T)
    state.apply_operational_event(
        OperationalEvent(task_id="C1", extra_X_months=C1_DELAY)
    )
    sched = apply_delay_no_reschedule(state, base, graph, "C1")
    return {
        "policy": "A_no_reschedule",
        "event_applied": True,
        "event_applied_at": EVENT_T,
        **_measure(state, sched),
    }


def run_B() -> Dict[str, Any]:
    state, graph, req = build_state_and_graph()
    base = schedule(state, graph, required_units=req)
    apply_baseline_to(state, base, EVENT_T)
    state.apply_operational_event(
        OperationalEvent(task_id="C1", extra_X_months=C1_DELAY)
    )
    result = reschedule(state, graph, req, priority_override=None)
    sched = result.schedule
    return {
        "policy": "B_reschedule_at_event",
        "event_applied": True,
        "event_applied_at": EVENT_T,
        "reschedule_time": EVENT_T,
        "reschedule_performed": True,
        "threshold_triggered": False,
        **_measure(state, sched),
    }


def run_T() -> Dict[str, Any]:
    """T' = max(t_cross, EVENT_T), threshold-gated, event always visible."""
    # 1) Detect threshold crossing using a baseline-execution walk.
    probe_state, graph0, req0 = build_state_and_graph()
    probe_base = schedule(probe_state, graph0, required_units=req0)
    t_cross, log = first_threshold_crossing(
        base_sched=probe_base,
        event_t=EVENT_T,
        c1_delay=C1_DELAY,
        m_safe=M_SAFE,
        time_step=TIME_STEP,
    )

    result: Dict[str, Any] = {
        "policy": "T_threshold_reschedule",
        "threshold_definition": "RUNNING_ONLY_EVENT_GATED",
        "threshold_log": log,
        "crossing_time": t_cross,
        "threshold_triggered": t_cross is not None,
        "triggering_tasks": log.get("triggering_tasks", []),
        "reschedule_time": None,
        "reschedule_performed": False,
        "event_applied": False,
        "event_applied_at": None,
        "state_at_reschedule": None,
    }

    if t_cross is None:
        # No threshold trigger: fall back to A semantics (no reschedule).
        state, graph, req = build_state_and_graph()
        base = schedule(state, graph, required_units=req)
        apply_baseline_to(state, base, EVENT_T)
        state.apply_operational_event(
            OperationalEvent(task_id="C1", extra_X_months=C1_DELAY)
        )
        sched = apply_delay_no_reschedule(state, base, graph, "C1")
        result.update({
            "event_applied": True,
            "event_applied_at": EVENT_T,
            "state_at_reschedule": "N/A (no reschedule; threshold never triggered)",
            "no_crossing_fallback": "A",
            **_measure(state, sched),
        })
        return result

    # T' = max(t_cross, EVENT_T)
    t_resched = max(t_cross, EVENT_T)

    state, graph, req = build_state_and_graph()
    base = schedule(state, graph, required_units=req)
    apply_baseline_to(state, base, EVENT_T)
    state.apply_operational_event(
        OperationalEvent(task_id="C1", extra_X_months=C1_DELAY)
    )
    result["event_applied"] = True
    result["event_applied_at"] = EVENT_T

    if t_resched > state.t:
        # Advance the operational state from EVENT_T to t_resched using the
        # BASELINE schedule as the execution contract.
        starts = {tid: e.start_time for tid, e in base.tasks.items()}
        ends = {tid: e.end_time for tid, e in base.tasks.items()}
        # Step forward in 1.0 units to keep statuses aligned with simulation.
        remaining = t_resched - state.t
        while remaining > 1e-9:
            step = min(TIME_STEP, remaining)
            state.advance_time(step)
            _step_execution(state, starts, ends)
            remaining -= step

    result["reschedule_time"] = t_resched
    result["state_at_reschedule"] = {
        "t": t_resched,
        "t_cross": t_cross,
        "t_resched": t_resched,
        "note": (
            "t_cross < EVENT_T -> waiting for event; reschedule at EVENT_T "
            "(equivalent to B in timing)."
            if t_cross < EVENT_T
            else "reschedule at t_cross (after event applied)."
        ),
    }

    res = reschedule(state, graph, req, priority_override=None)
    sched = res.schedule
    result["reschedule_performed"] = True
    result.update(_measure(state, sched))
    return result


# ---------------------------------------------------------------------------
# Comparison
# ---------------------------------------------------------------------------
def compare(res: Dict[str, Any]) -> Dict[str, Any]:
    a, b, t = res["A"], res["B"], res["T"]
    return {
        "T_minus_A": {
            "delta_pressure": t["pressure"] - a["pressure"],
            "delta_violation": t["violation"] - a["violation"],
            "delta_scheduled_missed": t["scheduled_missed"] - a["scheduled_missed"],
        },
        "T_minus_B": {
            "delta_pressure": t["pressure"] - b["pressure"],
            "delta_violation": t["violation"] - b["violation"],
            "delta_scheduled_missed": t["scheduled_missed"] - b["scheduled_missed"],
        },
        "falsification": {
            "both_below_A": (
                t["pressure"] < a["pressure"] and t["violation"] < a["violation"]
            ),
            "T_equals_B": (
                abs(t["pressure"] - b["pressure"]) < 1e-9
                and abs(t["violation"] - b["violation"]) < 1e-9
                and t["scheduled_missed"] == b["scheduled_missed"]
                and t.get("reschedule_time") == b.get("reschedule_time")
            ),
            "meaningful_result": (
                # Must beat A on both, AND differ from B on at least one
                # of pressure/violation/missed to claim a timing effect.
                (t["pressure"] < a["pressure"])
                and (t["violation"] < a["violation"])
                and (
                    abs(t["pressure"] - b["pressure"]) > 1e-9
                    or abs(t["violation"] - b["violation"]) > 1e-9
                    or t["scheduled_missed"] != b["scheduled_missed"]
                )
            ),
            "interpretation": (
                "meaningful_result=True iff T beats A on BOTH indicators "
                "AND differs from B on at least one metric — i.e., timing "
                "of the reschedule actually mattered. If T_equals_B=True, "
                "the threshold provided no extra delay over responding at "
                "the event; this is a valid scientific outcome, not a bug."
            ),
        },
        "same_operational_state_as_B": (
            t.get("reschedule_time") == b.get("reschedule_time")
            and t.get("event_applied_at") == b.get("event_applied_at")
        ),
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> int:
    report: Dict[str, Any] = {
        "test": "D-015 v2",
        "scenario": "D-010/D-012 (20 tasks, Y x2, C1 +4 at t=10)",
        "capacity": CAPACITY,
        "M_safe": M_SAFE,
        "time_step": TIME_STEP,
        "threshold_definition": "RUNNING_ONLY_EVENT_GATED",
        "threshold_rule": "event_applied and t >= EVENT_T and any(status==RUNNING and M_i(t) < M_safe)",
        "reschedule_rule": "T' = max(t_cross, EVENT_T); if no crossing: no reschedule",
        "falsification_criterion": (
            "T must reduce BOTH pressure and violation vs A; otherwise "
            "no improvement is claimed."
        ),
        "results": {},
        "errors": [],
    }

    try:
        report["results"]["A"] = run_A()
        report["results"]["B"] = run_B()
        report["results"]["T"] = run_T()
        report["comparison"] = compare(report["results"])
    except Exception:
        report["errors"].append(traceback.format_exc())

    # Console
    print("=" * 78)
    print("D-015 v2: Threshold Rescheduling (RUNNING_ONLY_EVENT_GATED) with T'=max(t_cross, EVENT_T)")
    print(f"Scenario: 20 tasks, CAPACITY={CAPACITY}, Y x2, C1 +{C1_DELAY} at t={EVENT_T}")
    print("=" * 78)
    if report["errors"]:
        for e in report["errors"]:
            for line in str(e).splitlines():
                print(f"  {line}")
    else:
        r = report["results"]
        for k in ("A", "B", "T"):
            v = r[k]
            print(f"\n--- {v['policy']} ---")
            print(f"  event_applied_at: {v.get('event_applied_at')}")
            print(f"  reschedule_time: {v.get('reschedule_time')}")
            print(f"  reschedule_performed: {v.get('reschedule_performed')}")
            print(f"  threshold_triggered: {v.get('threshold_triggered')}")
            print(f"  crossing_time: {v.get('crossing_time')}")
            print(f"  triggering_tasks: {v.get('triggering_tasks')}")
            print(f"  makespan: {v['makespan']:.2f}")
            print(f"  scheduled_missed: {v['scheduled_missed']}  {v['scheduled_missed_ids']}")
            print(f"  pressure: {v['pressure']:.4f}")
            print(f"  violation: {v['violation']:.4f}")
        c = report["comparison"]
        print("\n--- comparison ---")
        print(f"  T-A pressure: {c['T_minus_A']['delta_pressure']:+.4f}")
        print(f"  T-A violation: {c['T_minus_A']['delta_violation']:+.4f}")
        print(f"  T-B pressure: {c['T_minus_B']['delta_pressure']:+.4f}")
        print(f"  T-B violation: {c['T_minus_B']['delta_violation']:+.4f}")
        print(f"  falsification.both_below_A: {c['falsification']['both_below_A']}")
        print(f"  falsification.T_equals_B: {c['falsification']['T_equals_B']}")
        print(f"  falsification.meaningful_result: {c['falsification']['meaningful_result']}")
        print(f"  same_operational_state_as_B: {c['same_operational_state_as_B']}")
        sat = r["T"].get("state_at_reschedule")
        if isinstance(sat, dict):
            print("\n--- state_at_reschedule ---")
            for kk, vv in sat.items():
                print(f"  {kk}: {vv}")

    out_dir = os.path.join(ROOT, "reports")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "d015_threshold_rescheduling.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    print(f"\nReport written to: {out_path}")
    return 0 if not report["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
