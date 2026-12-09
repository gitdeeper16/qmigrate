"""
Trace resource occupancy for F2 in D-012: B (EDF) vs C (F2-first).

Goal: explain why F2 starts at t=33 in C instead of t=45 in B.

For each month in [20, 37], show:
  - RUNNING tasks and resources used
  - free capacity
  - READY tasks
  - whether F2 can start (2 units available and no unfinished predecessors)
"""
from __future__ import annotations

import sys
sys.path.insert(0, "scripts")

from src.qmigrate.constraints import DependencyGraph
from src.qmigrate.rescheduler import reschedule
from src.qmigrate.scheduler import schedule
from src.qmigrate.state_model import (
    MigrationTask, SimulationState, TaskStatus, OperationalEvent,
)
from run_d012_f2_first import (
    SCENARIO, CAPACITY, Z, EVENT_T, C1_DELAY, M_SAFE,
    build_fresh_state, apply_baseline_to, apply_delay_no_reschedule,
)


def build_path_B():
    state, graph, req = build_fresh_state()
    base = schedule(state, graph, required_units=req)
    apply_baseline_to(state, base, EVENT_T)
    state.apply_operational_event(
        OperationalEvent(task_id="C1", extra_X_months=C1_DELAY)
    )
    result = reschedule(state, graph, req, priority_override=None)
    return state, graph, req, result.schedule


def build_path_C():
    state, graph, req = build_fresh_state()
    base = schedule(state, graph, required_units=req)
    apply_baseline_to(state, base, EVENT_T)
    state.apply_operational_event(
        OperationalEvent(task_id="C1", extra_X_months=C1_DELAY)
    )
    result = reschedule(state, graph, req,
                        priority_override={"F2": 0})
    return state, graph, req, result.schedule


def tasks_running_at(sched, t):
    return [(e.task_id, e.resources) for e in sched.tasks.values()
            if e.start_time <= t < e.end_time]


def tasks_ready_at(state, sched, graph, t):
    """A task is READY at t if:
       - not completed (end_time > t or not in sched)
       - all predecessors completed by t
       - not yet started (start_time > t or not in sched)
    """
    ready = []
    for tid, task in state.tasks.items():
        if tid in sched.tasks:
            e = sched.tasks[tid]
            if e.start_time <= t < e.end_time:
                continue  # RUNNING
            if e.end_time <= t:
                continue  # COMPLETED
            # Not started yet
            preds = graph.predecessors.get(tid, set())
            if all(
                p not in sched.tasks
                or sched.tasks[p].end_time <= t
                for p in preds
            ):
                ready.append(tid)
        # If not in sched (completed before event), skip
    return ready


def can_f2_start(state, sched, graph, t):
    """F2 can start at t if:
       - F2 is READY at t (preds=[] -> always ready if not started)
       - 2 units are free at t
       - F2 is not already RUNNING/COMPLETED
    """
    if "F2" not in sched.tasks:
        return False, "F2 not in schedule"
    e = sched.tasks["F2"]
    if e.start_time <= t < e.end_time:
        return False, "F2 RUNNING"
    if e.end_time <= t:
        return False, "F2 COMPLETED"
    # Check free capacity
    used = sum(r for _, r in tasks_running_at(sched, t))
    free = CAPACITY - used
    if free >= 2:
        return True, f"free={free}/2"
    return False, f"free={free}/2 (need 2)"


def trace_path(name, state, sched, graph, t_start, t_end):
    print(f"\n{'='*90}")
    print(f"PATH {name}: resource occupancy [{t_start}, {t_end}]")
    print(f"{'='*90}")
    print(f"{'t':>5} | {'RUNNING':<35} | {'used':>4} | {'free':>4} | "
          f"{'READY':<25} | {'F2?':<20}")
    print("-" * 110)

    f2 = sched.tasks["F2"]
    print(f"F2 scheduled: [{f2.start_time}, {f2.end_time}], res={f2.resources}")
    print()

    t = t_start
    while t <= t_end + 1e-9:
        running = tasks_running_at(sched, t)
        used = sum(r for _, r in running)
        free = CAPACITY - used
        ready = tasks_ready_at(state, sched, graph, t)
        can_start, why = can_f2_start(state, sched, graph, t)

        run_str = ",".join(f"{tid}({r})" for tid, r in running) or "-"
        if len(run_str) > 33:
            run_str = run_str[:30] + "..."
        ready_str = ",".join(ready) if ready else "-"
        if len(ready_str) > 23:
            ready_str = ready_str[:20] + "..."

        marker = "YES" if can_start else "no"
        print(f"{t:>5.1f} | {run_str:<35} | {used:>4} | {free:>4} | "
              f"{ready_str:<25} | {marker:<4} ({why})")

        # If F2 starts at this t, note it
        if abs(t - f2.start_time) < 1e-9:
            print(f"       ^^^ F2 STARTS at t={t}")

        t += 1.0


def main():
    print("=" * 90)
    print("D-012 RESOURCE TRACE: why F2 starts at t=33 in C but t=45 in B")
    print("=" * 90)

    state_B, graph_B, req_B, sched_B = build_path_B()
    state_C, graph_C, req_C, sched_C = build_path_C()

    trace_path("B (EDF)", state_B, sched_B, graph_B, 20.0, 45.0)
    trace_path("C (F2-first)", state_C, sched_C, graph_C, 20.0, 37.0)

    # Focus on the critical interval [30, 40] in both
    print("\n" + "=" * 90)
    print("CRITICAL INTERVAL [30, 40]: B vs C side by side")
    print("=" * 90)
    print(f"{'t':>5} | {'B RUNNING':<30} | {'B used':>6} | "
          f"{'C RUNNING':<30} | {'C used':>6}")
    print("-" * 95)
    t = 30.0
    while t <= 40.0 + 1e-9:
        b_run = tasks_running_at(sched_B, t)
        c_run = tasks_running_at(sched_C, t)
        b_used = sum(r for _, r in b_run)
        c_used = sum(r for _, r in c_run)
        b_str = ",".join(f"{tid}({r})" for tid, r in b_run) or "-"
        c_str = ",".join(f"{tid}({r})" for tid, r in c_run) or "-"
        if len(b_str) > 28:
            b_str = b_str[:25] + "..."
        if len(c_str) > 28:
            c_str = c_str[:25] + "..."
        print(f"{t:>5.1f} | {b_str:<30} | {b_used:>6} | "
              f"{c_str:<30} | {c_used:>6}")
        t += 1.0


if __name__ == "__main__":
    main()
