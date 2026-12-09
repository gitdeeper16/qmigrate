"""
Reference Scenario v0.1 - Execution report for Topological + EDF baseline.

Loads the 20-task scenario, runs the actual scheduler, and reports:
- Per-task start/end/resources.
- Per-task final feasibility margin using ACTUAL finish time.
- Resource utilization over time.
- Count of deadlines missed.
- Total cumulative safety_margin_pressure and feasibility_violation.

NO random values. NO hand-tuned Y. Data as specified.
"""
from __future__ import annotations

from src.qmigrate.constraints import DependencyGraph
from src.qmigrate.scheduler import schedule
from src.qmigrate.state_model import MigrationTask, SimulationState, TaskStatus


# ============================================================
# Reference scenario v0.1 - data as agreed (G1 <- {E1, F1} only)
# ============================================================

SCENARIO = [
    # id,   Y,   X, res, predecessors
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
    ("G1", 35,   8, 1, ["E1", "F1"]),   # per task table; diagram was wrong
    ("G2", 38,   3, 1, []),
    ("H1", 40,   5, 1, ["G2"]),
    ("H2", 45,   4, 2, ["G1"]),
    ("I1", 50,   2, 1, []),
    ("I2", 52,   6, 1, ["H1"]),
    ("J1", 55,   3, 1, []),
    ("J2", 60,   8, 1, ["H2", "I2"]),
]

CAPACITY = 3
Z_FORECAST = 96.0     # system-level forecast (NOT used in EDF priority)
M_SAFE = 12.0


def build_scenario():
    tasks = []
    edges = []
    req = {}
    for tid, Y, X, res, preds in SCENARIO:
        tasks.append(MigrationTask(task_id=tid, Y_data=float(Y), X_initial=float(X)))
        req[tid] = res
        for p in preds:
            edges.append((p, tid))
    ids = [t.task_id for t in tasks]
    graph = DependencyGraph.from_edges(ids, edges)
    state = SimulationState(
        t=0.0, Z_forecast=Z_FORECAST, tasks=tasks,
        resources_capacity=CAPACITY, M_safe=M_SAFE,
    )
    return state, graph, req


def print_task_table(state):
    print("\n=== TASK TABLE (input) ===")
    print(f"{'ID':<4}{'Y':>4}{'X':>4}{'res':>5}  predecessors")
    for tid, Y, X, res, preds in SCENARIO:
        print(f"{tid:<4}{Y:>4}{X:>4}{res:>5}  {preds}")


def print_schedule(sched, state):
    print("\n=== SCHEDULE (Topological + EDF) ===")
    print(f"{'ID':<4}{'start':>8}{'end':>8}{'res':>5}{'Y':>5}{'D=Y':>6}")
    rows = sorted(sched.tasks.values(), key=lambda e: (e.start_time, e.task_id))
    for e in rows:
        Y = state.tasks[e.task_id].Y_data
        print(f"{e.task_id:<4}{e.start_time:>8.1f}{e.end_time:>8.1f}"
              f"{e.resources:>5}{Y:>5.0f}{Y:>6.0f}")
    print(f"makespan = {sched.makespan:.1f}")


def print_resource_timeline(sched):
    """Print, for each time slice where allocations change, resources in use."""
    print("\n=== RESOURCE UTILIZATION (per time slice) ===")
    events = set()
    for e in sched.tasks.values():
        events.add(e.start_time)
        events.add(e.end_time)
    times = sorted(events)
    print(f"{'t':>6}  {'tasks running':<30}  used")
    for i, t in enumerate(times[:-1]):
        t_next = times[i + 1]
        running = [e for e in sched.tasks.values()
                   if e.start_time <= t < e.end_time]
        used = sum(e.resources for e in running)
        ids = ",".join(e.task_id for e in running) or "-"
        flag = "  <== OVER" if used > CAPACITY else ""
        print(f"{t:>6.1f}  {ids:<30}  {used}/{CAPACITY}{flag}")


def check_dependencies(sched, graph):
    print("\n=== DEPENDENCY CHECK ===")
    violations = []
    for succ, preds in graph.predecessors.items():
        for p in preds:
            if sched.tasks[succ].start_time < sched.tasks[p].end_time:
                violations.append((p, succ))
    if violations:
        for p, s in violations:
            print(f"  VIOLATION: {s} starts before {p} finishes")
    else:
        print("  OK: all dependencies respected")


def check_no_overlap(sched):
    """Check capacity is respected at every time slice between events."""
    print("\n=== OVERLAP CHECK ===")
    events = sorted({e.start_time for e in sched.tasks.values()} |
                    {e.end_time for e in sched.tasks.values()})
    bad = False
    for i in range(len(events) - 1):
        t0, t1 = events[i], events[i + 1]
        mid = (t0 + t1) / 2
        running = [e for e in sched.tasks.values()
                   if e.start_time <= mid < e.end_time]
        used = sum(e.resources for e in running)
        if used > CAPACITY:
            ids = ",".join(e.task_id for e in running)
            print(f"  OVERLAP at ({t0},{t1}): {ids} = {used}/{CAPACITY}")
            bad = True
    if not bad:
        print("  OK: no resource overlap")


def final_margins_and_totals(sched, state):
    """Compute final feasibility margin using ACTUAL finish time, and
    accumulated pressure/violation via advance_time simulation."""
    print("\n=== FINAL FEASIBILITY MARGIN (actual finish) ===")
    print(f"{'ID':<4}{'Y':>4}{'finish':>8}{'Z-finish':>10}{'M_final':>10}  status")
    total_pressure = 0.0
    total_violation = 0.0
    missed = 0

    # Simulate execution in discrete slices according to the schedule,
    # advancing time and accumulating indicators via advance_time().
    # We rebuild a fresh state (scheduler didn't mutate the original).
    exec_state = SimulationState(
        t=0.0, Z_forecast=state.Z_forecast,
        tasks=list(state.tasks.values()),
        resources_capacity=state.resources_capacity, M_safe=state.M_safe,
    )
    # Reset statuses (scheduler doesn't mutate, but be explicit)
    for t in exec_state.tasks.values():
        t.status = TaskStatus.PENDING

    # Event-driven execution: for each scheduled start, mark RUNNING.
    events = sorted({e.start_time for e in sched.tasks.values()})
    # Start all tasks scheduled at t=0
    for e in sched.tasks.values():
        if e.start_time == 0.0:
            exec_state.tasks[e.task_id].status = TaskStatus.RUNNING

    prev_t = 0.0
    for e in sorted(sched.tasks.values(), key=lambda x: x.start_time):
        t_start = e.start_time
        if t_start > prev_t:
            exec_state.advance_time(t_start - prev_t)
            prev_t = t_start
        # Mark task RUNNING if not already
        if exec_state.tasks[e.task_id].status == TaskStatus.PENDING:
            exec_state.tasks[e.task_id].status = TaskStatus.RUNNING

    # Advance to the last finish
    if exec_state.t < sched.makespan:
        exec_state.advance_time(sched.makespan - exec_state.t)

    for tid in sorted(state.tasks.keys()):
        t = state.tasks[tid]
        finish = sched.tasks[tid].end_time
        M_final = (state.Z_forecast - finish) - t.Y_data
        status = "OK" if M_final >= 0 else "MISSED"
        if M_final < 0:
            missed += 1
        print(f"{tid:<4}{t.Y_data:>4.0f}{finish:>8.1f}"
              f"{state.Z_forecast - finish:>10.1f}{M_final:>10.1f}  {status}")

    for t in exec_state.tasks.values():
        total_pressure += t.pressure_cum
        total_violation += t.violation_cum

    print(f"\n=== SUMMARY ===")
    print(f"Total cumulative safety_margin_pressure : {total_pressure:.1f}")
    print(f"Total cumulative feasibility_violation  : {total_violation:.1f}")
    print(f"Tasks that missed their deadline        : {missed} / 20")
    print(f"Makespan                                : {sched.makespan:.1f}")


def main():
    state, graph, req = build_scenario()
    print_task_table(state)
    sched = schedule(state, graph, required_units=req)
    print_schedule(sched, state)
    print_resource_timeline(sched)
    check_dependencies(sched, graph)
    check_no_overlap(sched)
    final_margins_and_totals(sched, state)


if __name__ == "__main__":
    main()
