#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Trace D-015 at t=0: why are I1 and J1 classified RUNNING?

Prints:
  1) The probe baseline schedule (start/end/res) for all 20 tasks.
  2) At t=0 (BEFORE any advance_time):
       - task statuses
       - X_remaining
       - M_i(0) = Z - 0 - Y - X_remaining
  3) The exact classification logic of _step_execution at t=0,
     applied to I1 and J1, with the raw inputs.
  4) Which tasks are RUNNING & below M_safe at t=0 (the D2 trigger set).
  5) The same after one advance_time(1.0) — to see if I1/J1 stay RUNNING.
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from src.qmigrate.constraints import DependencyGraph
from src.qmigrate.scheduler import schedule
from src.qmigrate.state_model import (
    MigrationTask,
    SimulationState,
    TaskStatus,
)

# ---------------------------------------------------------------------------
# Same scenario as D-015
# ---------------------------------------------------------------------------
SCENARIO = [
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
M_SAFE = 12.0


def build_state_and_graph():
    tasks, edges, req = [], [], {}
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


def main():
    print("=" * 80)
    print("TRACE D-015 @ t=0")
    print("=" * 80)

    # 1) Baseline schedule
    state, graph, req = build_state_and_graph()
    base = schedule(state, graph, required_units=req)

    print("\n[1] Baseline schedule (EDF, capacity=2):")
    print(f"{'ID':<4}{'start':>8}{'end':>8}{'res':>5}")
    for tid in sorted(base.tasks):
        e = base.tasks[tid]
        print(f"{e.task_id:<4}{e.start_time:>8.1f}{e.end_time:>8.1f}{e.resources:>5}")
    print(f"makespan = {base.makespan:.1f}")

    # 2) State at t=0 (fresh, no baseline applied)
    state0, _, _ = build_state_and_graph()
    print("\n[2] SimulationState at t=0 (fresh, BEFORE any baseline / step):")
    print(f"{'ID':<4}{'status':<12}{'X_rem':>8}{'Y':>6}{'M(0)':>8}")
    for tid in sorted(state0.tasks):
        task = state0.tasks[tid]
        M0 = state0.Z_rem - task.Y_data - task.X_remaining
        print(f"{tid:<4}{task.status.value:<12}{task.X_remaining:>8.1f}"
              f"{task.Y_data:>6.1f}{M0:>8.1f}")

    # 3) The exact _step_execution logic applied at t=0
    starts = {tid: e.start_time for tid, e in base.tasks.items()}
    ends = {tid: e.end_time for tid, e in base.tasks.items()}

    print("\n[3] _step_execution classification at t=0 "
          "(same logic as D-015 _step_execution):")
    print(f"{'ID':<4}{'start':>8}{'end':>8}{'cond':<30}{'-> status':<14}{'X_rem':>8}{'M(0)':>8}")
    state_step, _, _ = build_state_and_graph()
    t = 0.0
    for tid in sorted(state_step.tasks):
        task = state_step.tasks[tid]
        if tid not in starts:
            print(f"{tid:<4}{'-':>8}{'-':>8}{'not in schedule':<30}"
                  f"{task.status.value:<14}{task.X_remaining:>8.1f}{'-':>8}")
            continue
        s, e = starts[tid], ends[tid]
        if t >= e:
            task.status = TaskStatus.COMPLETED
            task.X_remaining = 0.0
            cond = f"t({t}) >= end({e})"
        elif s <= t < e:
            task.status = TaskStatus.RUNNING
            task.X_remaining = e - t
            cond = f"{s} <= {t} < {e}"
        else:
            task.status = TaskStatus.PENDING
            task.X_remaining = task.X_initial
            cond = f"{t} < start({s})"
        M = state_step.Z_rem - task.Y_data - task.X_remaining
        print(f"{tid:<4}{s:>8.1f}{e:>8.1f}{cond:<30}"
              f"{task.status.value:<14}{task.X_remaining:>8.1f}{M:>8.1f}")

    # 4) D2 trigger set at t=0
    print("\n[4] D2 trigger set at t=0 (RUNNING & M_i < M_safe):")
    triggers = []
    for tid, task in state_step.tasks.items():
        if task.status != TaskStatus.RUNNING:
            continue
        M = state_step.Z_rem - task.Y_data - task.X_remaining
        if M < M_SAFE:
            triggers.append((tid, M))
    if triggers:
        for tid, M in sorted(triggers):
            print(f"   {tid}: status=RUNNING, M(0)={M:.1f} < {M_SAFE}")
    else:
        print("   (none)")

    # 5) After one advance_time(1.0)
    print("\n[5] After advance_time(1.0), then _step_execution at t=1.0:")
    state1, _, _ = build_state_and_graph()
    state1.advance_time(1.0)
    print(f"{'ID':<4}{'status':<12}{'X_rem':>8}{'Y':>6}{'M(1)':>8}")
    for tid in sorted(state1.tasks):
        task = state1.tasks[tid]
        if tid not in starts:
            continue
        s, e = starts[tid], ends[tid]
        if state1.t >= e:
            task.status = TaskStatus.COMPLETED
            task.X_remaining = 0.0
        elif s <= state1.t < e:
            task.status = TaskStatus.RUNNING
            task.X_remaining = e - state1.t
        else:
            task.status = TaskStatus.PENDING
            task.X_remaining = task.X_initial
        M = state1.Z_rem - task.Y_data - task.X_remaining
        print(f"{tid:<4}{task.status.value:<12}{task.X_remaining:>8.1f}"
              f"{task.Y_data:>6.1f}{M:>8.1f}")

    print("\n" + "=" * 80)
    print("DIAGNOSIS SUMMARY")
    print("=" * 80)
    i1 = base.tasks["I1"]
    j1 = base.tasks["J1"]
    print(f"I1 in baseline: start={i1.start_time}, end={i1.end_time}")
    print(f"J1 in baseline: start={j1.start_time}, end={j1.end_time}")
    print(f"At t=0, {len(triggers)} task(s) trigger D2: "
          f"{[tid for tid, _ in triggers]}")
    print(
        "\nInterpretation: the baseline EDF schedule places I1 and J1 at t=0 "
        "because they are independent (preds=[]) and have no earlier deadline "
        "competition. Their Y is large (100, 110) relative to Z=96, so their "
        "margin M(0) is already negative at the moment they start. This is a "
        "STRUCTURAL feature of the scenario, not a dynamic pressure effect."
    )


if __name__ == "__main__":
    main()
