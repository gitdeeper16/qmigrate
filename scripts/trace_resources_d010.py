"""
Resource occupancy trace for D-010 (CAPACITY=2, Y x2).

For each month t in [18, 49], show:
  - Which tasks are RUNNING in A and B (from sched.tasks).
  - Resources used (out of 2).
  - F2's status, X_remaining, margin in each.
  - If F2 is PENDING, list which tasks block it (their resources).

Goal: is F2's wait in B forced by resource scarcity, or is it a
consequence of EDF ordering? We do NOT modify reschedule or EDF.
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


def tasks_running_at(sched, t):
    """Return list of (task_id, resources) for tasks RUNNING at t."""
    return [(e.task_id, e.resources) for e in sched.tasks.values()
            if e.start_time <= t < e.end_time]


def used_at(sched, t):
    return sum(r for _, r in tasks_running_at(sched, t))


def x_rem_at(sched, task_id, t):
    """X_remaining at t based on schedule."""
    e = sched.tasks.get(task_id)
    if e is None:
        return None
    if t < e.start_time:
        return e.end_time - e.start_time  # full duration
    if t >= e.end_time:
        return 0.0
    return e.end_time - t


def status_at(sched, task_id, t):
    e = sched.tasks.get(task_id)
    if e is None:
        return "MISSING"
    if t < e.start_time:
        return "PENDING"
    if t >= e.end_time:
        return "COMPLETED"
    return "RUNNING"


def margin_at(task, x_rem, t):
    if x_rem is None or x_rem == 0:
        return None
    return (Z - t) - task.Y_data - x_rem


def trace_resources(state, sched_A, sched_B, task_id, t_start, t_end,
                    step=1.0):
    f2_task = state.tasks[task_id]

    print(f"\n{'='*100}")
    print(f"RESOURCE OCCUPANCY: t in [{t_start}, {t_end}]")
    print(f"{'='*100}")
    print(f"{'t':>5} | {'A: running (used)':<32} | "
          f"{'B: running (used)':<32} | "
          f"{'F2_A':<10} {'F2_B':<10} {'margin_A':>9} {'margin_B':>9}")
    print("-" * 120)

    t = t_start
    while t <= t_end + 1e-9:
        a_run = tasks_running_at(sched_A, t)
        b_run = tasks_running_at(sched_B, t)
        a_used = sum(r for _, r in a_run)
        b_used = sum(r for _, r in b_run)

        a_str = ",".join(f"{tid}({r})" for tid, r in a_run) or "-"
        b_str = ",".join(f"{tid}({r})" for tid, r in b_run) or "-"
        a_str = f"{a_str} [{a_used}/2]"
        b_str = f"{b_str} [{b_used}/2]"

        st_a = status_at(sched_A, task_id, t)
        st_b = status_at(sched_B, task_id, t)
        xr_a = x_rem_at(sched_A, task_id, t)
        xr_b = x_rem_at(sched_B, task_id, t)
        m_a = margin_at(f2_task, xr_a, t)
        m_b = margin_at(f2_task, xr_b, t)

        m_a_str = f"{m_a:>9.1f}" if m_a is not None else f"{'--':>9}"
        m_b_str = f"{m_b:>9.1f}" if m_b is not None else f"{'--':>9}"

        print(f"{t:>5.1f} | {a_str:<32} | {b_str:<32} | "
              f"{st_a:<10} {st_b:<10} {m_a_str} {m_b_str}")

        t += step


def analyze_blocking(state, sched_B, task_id, t_start, t_end):
    """During F2's PENDING window in B, report:
       - How many months had 2 resources used.
       - How many had 1 used.
       - How many had 0 used.
       - Which task_ids most often blocked.
    """
    from collections import Counter
    f2 = sched_B.tasks[task_id]
    pending_window = [t for t in [t_start + i
                                  for i in range(int(t_end - t_start))]
                      if t < f2.start_time]

    dist = Counter()
    blockers = Counter()
    for t in pending_window:
        run = tasks_running_at(sched_B, t)
        used = sum(r for _, r in run)
        dist[used] += 1
        for tid, _ in run:
            blockers[tid] += 1

    print(f"\n{'='*100}")
    print(f"F2 PENDING WINDOW IN B: [{t_start}, {f2.start_time}) "
          f"= {len(pending_window)} months")
    print(f"{'='*100}")
    print(f"\nResource usage distribution during F2's wait (CAPACITY=2):")
    for u in sorted(dist.keys()):
        print(f"  used={u}: {dist[u]} months")

    print(f"\nTasks that occupied resources while F2 was PENDING "
          f"(count of months):")
    for tid, count in blockers.most_common():
        print(f"  {tid}: {count} months")


def main():
    state, graph, req = build()
    base_sched = schedule(state, graph, required_units=req)
    advance_baseline_to(state, base_sched, EVENT_T)
    state.apply_operational_event(
        OperationalEvent(task_id="C1", extra_X_months=C1_DELAY)
    )

    sched_A = apply_delay_no_reschedule(state, base_sched, graph, 'C1')
    result = reschedule(state, graph, req)
    sched_B = result.schedule

    print(f"A: F2 = {sched_A.tasks['F2']}")
    print(f"B: F2 = {sched_B.tasks['F2']}")

    # Monthly trace (step=1.0 for precision)
    trace_resources(state, sched_A, sched_B, "F2",
                    t_start=18.0, t_end=49.0, step=1.0)

    # Blocking analysis
    analyze_blocking(state, sched_B, "F2", t_start=18.0, t_end=49.0)


if __name__ == "__main__":
    main()
