"""
First dynamic experiment:
  Z_forecast: 96 -> 86 at t=10 (single cognitive event, no operational event).

Reports:
- System state at t=10 (which tasks are RUNNING / COMPLETED / PENDING).
- The baseline EDF schedule (reference).
- Emergency snapshot (RUNNING tasks: X_remaining, margin before/after).
- The rescheduled plan for PENDING/READY tasks.
- Stability metrics: S_order, D_start.
- Feasibility after reschedule (does J2 still miss its deadline?).
"""
from __future__ import annotations

from src.qmigrate.constraints import DependencyGraph
from src.qmigrate.rescheduler import reschedule
from src.qmigrate.scheduler import schedule
from src.qmigrate.stability import compare_schedules
from src.qmigrate.state_model import (
    MigrationTask, SimulationState, TaskStatus,
)


# Same scenario as reference v0.1
SCENARIO = [
    ("A1",  8,   4, 1, []),
    ("A2", 10,   6, 1, []),
    ("B1", 12,   3, 1, ["A1"]),
    ("B2", 14,   5, 2, ["A1"]),
    ("C1", 16,   2, 1, []),
    ("C2", 18,   4, 1, ["B1"]),
    ("D1", 20,   7, 2, ["A2"]),
    ("D2", 22,   3, 1, []),
    ("E1", 25,   5, 1, ["C1"]),
    ("E2", 28,   6, 1, []),
    ("F1", 30,   2, 1, ["D2"]),
    ("F2", 32,   4, 2, []),
    ("G1", 35,   8, 1, ["E1", "F1"]),
    ("G2", 38,   3, 1, []),
    ("H1", 40,   5, 1, ["G2"]),
    ("H2", 45,   4, 2, ["G1"]),
    ("I1", 50,   2, 1, []),
    ("I2", 52,   6, 1, ["H1"]),
    ("J1", 55,   3, 1, []),
    ("J2", 60,   8, 1, ["H2", "I2"]),
]
CAPACITY = 3
Z0 = 96.0
Z1 = 86.0
EVENT_T = 10.0
M_SAFE = 12.0


def build():
    tasks, edges, req = [], [], {}
    for tid, Y, X, res, preds in SCENARIO:
        tasks.append(MigrationTask(task_id=tid, Y_data=float(Y), X_initial=float(X)))
        req[tid] = res
        for p in preds:
            edges.append((p, tid))
    ids = [t.task_id for t in tasks]
    graph = DependencyGraph.from_edges(ids, edges)
    state = SimulationState(t=0.0, Z_forecast=Z0, tasks=tasks,
                            resources_capacity=CAPACITY, M_safe=M_SAFE)
    return state, graph, req


def apply_baseline_and_advance_to(state, graph, req, target_t):
    """Run baseline schedule and advance system state to target_t."""
    base_sched = schedule(state, graph, required_units=req)

    # Determine task statuses at target_t from baseline schedule.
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
    return base_sched


def print_state_at_event(state, t):
    print(f"\n=== SYSTEM STATE AT t={t} ===")
    print(f"{'ID':<4}{'status':<12}{'X_rem':>7}{'Y':>5}{'D=Z0-Y':>9}")
    for tid in sorted(state.tasks):
        task = state.tasks[tid]
        D = Z0 - task.Y_data
        print(f"{tid:<4}{task.status.value:<12}"
              f"{task.X_remaining:>7.1f}{task.Y_data:>5.0f}{D:>9.0f}")


def print_emergency(emergency):
    print("\n=== EMERGENCY SNAPSHOT (RUNNING tasks at event) ===")
    if not emergency.running:
        print("  (no RUNNING tasks at event time)")
        return
    print(f"{'ID':<4}{'X_rem':>7}{'margin_after':>15}{'infeasible?':>13}")
    for s in emergency.running:
        flag = "YES" if s.becomes_infeasible else "no"
        print(f"{s.task_id:<4}{s.x_remaining:>7.1f}"
              f"{s.margin_after:>15.1f}{flag:>13}")


def print_schedule_dict(name, tasks_dict):
    print(f"\n=== {name} ===")
    print(f"{'ID':<4}{'start':>8}{'end':>8}{'res':>5}")
    for tid in sorted(tasks_dict):
        e = tasks_dict[tid]
        print(f"{e.task_id:<4}{e.start_time:>8.1f}{e.end_time:>8.1f}{e.resources:>5}")


def check_all_deadlines(state, schedule_dict):
    missed = []
    for tid, e in schedule_dict.items():
        task = state.tasks[tid]
        M_final = state.Z_forecast - e.end_time - task.Y_data
        if M_final < 0:
            missed.append((tid, M_final))
    return missed


def main():
    # --- Baseline (Z=96) ---
    state, graph, req = build()
    base_sched = apply_baseline_and_advance_to(state, graph, req, EVENT_T)

    print("=" * 70)
    print("BASELINE (Z=96), state at t=10 BEFORE event")
    print("=" * 70)
    print_state_at_event(state, EVENT_T)

    # --- Record pre-event margins for RUNNING tasks ---
    pre_margins = {
        tid: state.margin(state.tasks[tid])
        for tid in state.tasks
        if state.tasks[tid].status == TaskStatus.RUNNING
    }

    # --- Apply event: Z: 96 -> 86 ---
    state.Z_forecast = Z1

    print("\n" + "=" * 70)
    print(f"EVENT: Z_forecast {Z0} -> {Z1} at t={EVENT_T}")
    print("=" * 70)
    print("\nMargins of RUNNING tasks BEFORE vs AFTER event:")
    print(f"{'ID':<4}{'margin_before':>15}{'margin_after':>14}{'delta':>8}")
    for tid, M_before in pre_margins.items():
        M_after = state.margin(state.tasks[tid])
        print(f"{tid:<4}{M_before:>15.1f}{M_after:>14.1f}"
              f"{M_after - M_before:>+8.1f}")

    # --- Reschedule ---
    result = reschedule(state, graph, req)

    # Patch emergency snapshot with pre/post margins from driver
    for snap in result.emergency.running:
        pre = pre_margins.get(snap.task_id, snap.margin_after)
        object.__setattr__(snap, "margin_before", pre)
        object.__setattr__(snap, "margin_after", state.margin(state.tasks[snap.task_id]))
        object.__setattr__(snap, "becomes_infeasible",
                           snap.margin_after < 0)

    print_emergency(result.emergency)

    print_schedule_dict("FROZEN (RUNNING tasks, unchanged)",
                        result.frozen_tasks)
    print_schedule_dict("RESCHEDULED (PENDING/READY)",
                        result.rescheduled_tasks)

    # --- Stability vs baseline ---
    # To compare, use the baseline's projection of PENDING/READY tasks only.
    baseline_projection = {
        tid: e for tid, e in base_sched.tasks.items()
        if state.tasks[tid].status in (TaskStatus.PENDING, TaskStatus.READY)
    }
    from src.qmigrate.scheduler import Schedule as Sched
    old_pending = Sched(tasks=baseline_projection,
                        makespan=max((e.end_time for e in baseline_projection.values()),
                                     default=EVENT_T),
                        feasible=True)
    new_pending = Sched(tasks=result.rescheduled_tasks,
                        makespan=max((e.end_time for e in result.rescheduled_tasks.values()),
                                     default=EVENT_T),
                        feasible=True)

    report = compare_schedules(old_pending, new_pending)
    print("\n=== STABILITY (PENDING/READY only) ===")
    print(f"  S_order  = {report.s_order:.3f}   "
          f"({report.n_reordered}/{report.n_comparable} reordered)")
    print(f"  D_start  = {report.d_start:.3f} months")

    # --- Feasibility ---
    all_missed = check_all_deadlines(state, result.schedule.tasks)
    print("\n=== FEASIBILITY AFTER RESCHEDULE (Z=86) ===")
    if not all_missed:
        print("  All tasks meet their deadlines.")
    else:
        print(f"  {len(all_missed)} task(s) miss deadline:")
        for tid, M in all_missed:
            print(f"    {tid}: M_final = {M:+.1f}")


if __name__ == "__main__":
    main()
