"""
Trace I2's state, margin, and instantaneous indicators from t=10 to t=43
in both A (no reschedule) and B (rescheduled), for D-009.

Goal: explain why I2's cumulative pressure/violation differ (216->136,
144->88) when the schedule shows the same end_time (14.0) in both.

We compare:
  - When does I2 start in A vs B? (8 vs 10?)
  - X_remaining trajectory.
  - P_instant, V_instant per month.
  - Cumulative contribution per month.
"""
from __future__ import annotations

import sys
sys.path.insert(0, "scripts")

from run_event_stress import (
    build, schedule, advance_baseline_to, apply_delay_no_reschedule,
    simulate_execution, simulate_per_task,
    Z, EVENT_T, C1_DELAY, CAPACITY, M_SAFE,
)
from src.qmigrate.state_model import (
    MigrationTask, SimulationState, TaskStatus, OperationalEvent,
)
from src.qmigrate.rescheduler import reschedule


def trace_task(state, sched, task_id, t_start, t_end, step=1.0):
    """Reconstruct per-month state for one task over [t_start, t_end].

    Extends trace backward to t_start. Tasks whose scheduled window
    includes t_start are marked RUNNING with the correct X_remaining
    at t_start (not at state.t).

    NOTE: This is for diagnosis only. Does not modify simulate_execution.
    """
    # Build a FRESH state at t_start (not state.t)
    ex = SimulationState(
        t=t_start, Z_forecast=state.Z_forecast,
        tasks=[MigrationTask(task_id=t.task_id, Y_data=t.Y_data,
                             X_initial=t.X_remaining)
               for t in state.tasks.values()],
        resources_capacity=state.resources_capacity,
        M_safe=state.M_safe,
    )
    # Copy statuses as of t_start based on schedule:
    # A task is RUNNING at t_start if sched.start_time <= t_start < sched.end_time.
    # PENDING if t_start < sched.start_time.
    # COMPLETED if sched.end_time <= t_start.
    for tid, e in sched.tasks.items():
        t = ex.tasks[tid]
        if e.end_time <= t_start:
            t.status = TaskStatus.COMPLETED
            t.X_remaining = 0.0
        elif e.start_time <= t_start < e.end_time:
            t.status = TaskStatus.RUNNING
            t.X_remaining = e.end_time - t_start
        else:
            t.status = TaskStatus.PENDING
            t.X_remaining = e.end_time - e.start_time

    print(f"\n=== TRACE {task_id} ===")
    print(f"Scheduled: start={sched.tasks[task_id].start_time}, "
          f"end={sched.tasks[task_id].end_time}")
    print(f"Trace window: [{t_start}, {t_end}]")
    print(f"{'t':>6}{'status':<10}{'X_rem':>8}{'Z_rem':>8}"
          f"{'margin':>9}{'P':>7}{'V':>7}{'P_cum':>9}{'V_cum':>9}")

    target = ex.tasks[task_id]
    while ex.t <= t_end + 1e-9:
        Z_rem = Z - ex.t
        if target.status == TaskStatus.COMPLETED:
            margin = 0.0
            P_inst = 0.0
            V_inst = 0.0
        else:
            margin = Z_rem - target.Y_data - target.X_remaining
            P_inst = max(0.0, M_SAFE - margin)
            V_inst = max(0.0, -margin)
        print(f"{ex.t:>6.1f}{target.status.value:<10}"
              f"{target.X_remaining:>8.2f}{Z_rem:>8.2f}"
              f"{margin:>9.2f}{P_inst:>7.2f}{V_inst:>7.2f}"
              f"{target.pressure_cum:>9.2f}{target.violation_cum:>9.2f}")

        if ex.t >= t_end - 1e-9:
            break

        ex.advance_time(step)

        # After advance_time, update statuses of all tasks from schedule
        for tid, e in sched.tasks.items():
            tk = ex.tasks[tid]
            if tk.status == TaskStatus.COMPLETED:
                continue
            if e.start_time <= ex.t < e.end_time:
                tk.status = TaskStatus.RUNNING
            elif ex.t >= e.end_time:
                if tk.status != TaskStatus.COMPLETED:
                    tk.status = TaskStatus.COMPLETED
                    tk.X_remaining = 0.0


def main():
    state, graph, req = build()
    base_sched = schedule(state, graph, required_units=req)
    advance_baseline_to(state, base_sched, EVENT_T)
    state.apply_operational_event(
        OperationalEvent(task_id="C1", extra_X_months=C1_DELAY)
    )

    sched_A = apply_delay_no_reschedule(state, base_sched, graph, 'C1')
    result = reschedule(state, graph, req)

    print("=" * 72)
    print("I2 in A (no reschedule) — extended to t=8")
    print("=" * 72)
    trace_task(state, sched_A, "I2", t_start=8.0, t_end=16.0, step=1.0)

    print("\n" + "=" * 72)
    print("I2 in B (rescheduled) — extended to t=8")
    print("=" * 72)
    trace_task(state, result.schedule, "I2", t_start=8.0, t_end=16.0, step=1.0)


if __name__ == "__main__":
    main()
