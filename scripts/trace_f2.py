"""
Trace F2's state, margin, and instantaneous indicators from t=10 to t=61
in both A (no reschedule) and B (rescheduled), for D-010 (resources=2).

Goal: explain why F2 moves from [20,24] in A to [45,49] in B, and what
occupies the 2 resources during its wait.

Also report which tasks are RUNNING at each month, so we can see what
blocks F2 in B.
"""
from __future__ import annotations

import sys
sys.path.insert(0, "scripts")

from run_d010_resource_scarcity import (
    build, schedule, advance_baseline_to, apply_delay_no_reschedule,
    Z, EVENT_T, C1_DELAY, CAPACITY, M_SAFE,
)
from src.qmigrate.state_model import (
    MigrationTask, SimulationState, TaskStatus, OperationalEvent,
)
from src.qmigrate.rescheduler import reschedule


def trace_task_and_occupancy(state, sched, task_id, t_start, t_end,
                             step=1.0):
    """Reconstruct per-month state for one task AND list which tasks are
    RUNNING at each month, to see what blocks the target task."""
    ex = SimulationState(
        t=t_start, Z_forecast=state.Z_forecast,
        tasks=[MigrationTask(task_id=t.task_id, Y_data=t.Y_data,
                             X_initial=t.X_remaining)
               for t in state.tasks.values()],
        resources_capacity=state.resources_capacity,
        M_safe=state.M_safe,
    )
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
    print(f"{'t':>5}{'status':<10}{'X_rem':>7}{'Z_rem':>7}"
          f"{'margin':>8}{'P':>6}{'V':>6}{'P_cum':>8}{'V_cum':>8}"
          f"   {'running tasks':<30}")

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

        # Tasks occupying resources at current time (RUNNING in schedule)
        running = [tid for tid, e in sched.tasks.items()
                   if e.start_time <= ex.t < e.end_time
                   and tid != task_id]
        used = sum(sched.tasks[t].resources for t in running)
        running_str = ",".join(running) if running else "-"
        running_str = f"{running_str} (used={used}/{CAPACITY})"

        print(f"{ex.t:>5.1f}{target.status.value:<10}"
              f"{target.X_remaining:>7.2f}{Z_rem:>7.2f}"
              f"{margin:>8.2f}{P_inst:>6.2f}{V_inst:>6.2f}"
              f"{target.pressure_cum:>8.2f}{target.violation_cum:>8.2f}"
              f"   {running_str:<30}")

        if ex.t >= t_end - 1e-9:
            break

        ex.advance_time(step)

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

    # Focus on F2's planned window in each scenario
    print("=" * 78)
    print(f"F2 in A — scheduled [{sched_A.tasks['F2'].start_time}, "
          f"{sched_A.tasks['F2'].end_time}]")
    print("=" * 78)
    trace_task_and_occupancy(state, sched_A, "F2",
                             t_start=18.0, t_end=28.0, step=1.0)

    print("\n" + "=" * 78)
    print(f"F2 in B — scheduled [{result.schedule.tasks['F2'].start_time}, "
          f"{result.schedule.tasks['F2'].end_time}]")
    print("=" * 78)
    trace_task_and_occupancy(state, result.schedule, "F2",
                             t_start=18.0, t_end=51.0, step=1.0)


if __name__ == "__main__":
    main()
