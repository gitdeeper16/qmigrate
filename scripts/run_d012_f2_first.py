"""
D-012: F2-first vs EDF vs No-reschedule.

Compares three paths on the D-010 scenario (20 tasks, CAPACITY=2, Y x2,
C1 +4 at t=10):
  A: no rescheduling (corrected apply_delay_no_reschedule)
  B: EDF rescheduling (priority_override=None)
  C: F2-first rescheduling (priority_override={"F2": 0})

For each path, report:
  - makespan, missed tasks, cumulative pressure, cumulative violation
  - per-task start/end/resources/status
  - F2 readiness time and start/end
  - J2, H2, G1 start/end
  - stability metrics (S_order, S_absolute, D_start) vs A
  - C vs B comparison

Constraint: no modification of v0.1.0 frozen files.
"""
from __future__ import annotations

import sys
sys.path.insert(0, "scripts")

from src.qmigrate.constraints import DependencyGraph
from src.qmigrate.rescheduler import reschedule
from src.qmigrate.scheduler import Schedule, ScheduledTask, schedule
from src.qmigrate.stability import compare_schedules
from src.qmigrate.state_model import (
    MigrationTask, SimulationState, TaskStatus, OperationalEvent,
)


# D-010 scenario: 20 tasks, CAPACITY=2, Y x2, C1 +4 at t=10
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
EVENT_T = 10.0
C1_DELAY = 4.0
M_SAFE = 12.0


def build_fresh_state():
    """Build a fresh state at t=0 with baseline schedule applied to t=10."""
    tasks, edges, req = [], [], {}
    for tid, Y, X, res, preds in SCENARIO:
        tasks.append(MigrationTask(task_id=tid, Y_data=float(Y),
                                   X_initial=float(X)))
        req[tid] = res
        for p in preds:
            edges.append((p, tid))
    ids = [t.task_id for t in tasks]
    graph = DependencyGraph.from_edges(ids, edges)
    state = SimulationState(t=0.0, Z_forecast=Z, tasks=tasks,
                            resources_capacity=CAPACITY, M_safe=M_SAFE)
    return state, graph, req


def apply_baseline_to(state, base_sched, target_t):
    """Set task statuses at target_t based on baseline schedule."""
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


def apply_delay_no_reschedule(state, base_sched, graph, target_id):
    """Same corrected function as in v0.1.0 scripts."""
    cap = state.resources_capacity
    target = base_sched.tasks[target_id]
    target_new_end = target.start_time + state.tasks[target_id].X_remaining
    placed = {target_id: ScheduledTask(
        task_id=target_id,
        start_time=target.start_time,
        end_time=target_new_end,
        resources=target.resources,
    )}

    def _descendants(node):
        seen, stack = set(), list(graph.successors.get(node, set()))
        while stack:
            n = stack.pop()
            if n in seen:
                continue
            seen.add(n)
            stack.extend(graph.successors.get(n, set()))
        return seen

    descendants = _descendants(target_id)
    others = [e for e in base_sched.tasks.values() if e.task_id != target_id]
    others.sort(key=lambda e: (e.start_time, e.task_id))

    def _used_at(t):
        return sum(e.resources for e in placed.values()
                   if e.start_time <= t < e.end_time)

    def _fits(start, end, units):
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

    def _next_release_time(start, end):
        cands = [e.end_time for e in placed.values()
                 if e.start_time < end and e.end_time > start
                 and e.end_time > start]
        return min(cands) if cands else None

    def _earliest_feasible(start_floor, duration, units):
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
            task_id=tid, start_time=start, end_time=start + dur,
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
                raise RuntimeError(f"DAG violation: {succ} before {p} ends")
    events = set()
    for e in placed.values():
        events.add(e.start_time)
        events.add(e.end_time)
    ev = sorted(events)
    for i in range(len(ev) - 1):
        mid = (ev[i] + ev[i + 1]) / 2
        used = sum(e.resources for e in placed.values()
                   if e.start_time <= mid < e.end_time)
        if used > cap + 1e-9:
            raise RuntimeError(f"Capacity violation at t={mid:.2f}: {used}>{cap}")


def _advance_subdivided(exec_state, dt, step=1.0):
    remaining = dt
    eps = 1e-9
    while remaining > eps:
        s = min(step, remaining)
        exec_state.advance_time(s)
        remaining -= s


def _build_execution_state(state):
    ex = SimulationState(
        t=state.t, Z_forecast=state.Z_forecast,
        tasks=[MigrationTask(task_id=t.task_id, Y_data=t.Y_data,
                             X_initial=t.X_remaining)
               for t in state.tasks.values()],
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


def _prepare_schedule_state(exec_state, sched):
    for tid, e in sched.tasks.items():
        task = exec_state.tasks[tid]
        if task.status == TaskStatus.COMPLETED:
            continue
        effective_start = max(e.start_time, exec_state.t)
        task.X_remaining = max(0.0, e.end_time - effective_start)
        if e.start_time <= exec_state.t:
            task.status = TaskStatus.RUNNING
        else:
            task.status = TaskStatus.PENDING


def simulate_execution(state, sched, total_time):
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
    return (sum(t.pressure_cum for t in ex.tasks.values()),
            sum(t.violation_cum for t in ex.tasks.values()))


def simulate_per_task(state, sched, total_time):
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
    return {tid: {"pressure": t.pressure_cum, "violation": t.violation_cum}
            for tid, t in ex.tasks.items()}


def print_schedule(name, sched):
    print(f"\n=== {name} ===")
    print(f"{'ID':<4}{'start':>8}{'end':>8}{'res':>5}")
    for tid in sorted(sched.tasks):
        e = sched.tasks[tid]
        print(f"{e.task_id:<4}{e.start_time:>8.1f}{e.end_time:>8.1f}{e.resources:>5}")
    print(f"makespan = {sched.makespan:.1f}")


def print_deadlines(state, sched, name):
    print(f"\n=== FINAL MARGINS: {name} ===")
    print(f"{'ID':<4}{'Y':>5}{'finish':>8}{'M_final':>10}  status")
    missed = 0
    for tid in sorted(sched.tasks):
        e = sched.tasks[tid]
        Y = state.tasks[tid].Y_data
        M = Z - e.end_time - Y
        flag = "MISSED" if M < 0 else "OK"
        if M < 0:
            missed += 1
        print(f"{tid:<4}{Y:>5.1f}{e.end_time:>8.1f}{M:>10.1f}  {flag}")
    print(f"Total missed: {missed}")
    return missed


def main():
    print("=" * 72)
    print("D-012: F2-first vs EDF vs No-reschedule")
    print(f"Scenario: 20 tasks, CAPACITY={CAPACITY}, Y x2, C1 +{C1_DELAY} at t={EVENT_T}")
    print("=" * 72)

    # ============================================================
    # Path A: no rescheduling (reference)
    # ============================================================
    state_A, graph_A, req_A = build_fresh_state()
    base_sched = schedule(state_A, graph_A, required_units=req_A)
    apply_baseline_to(state_A, base_sched, EVENT_T)
    state_A.apply_operational_event(
        OperationalEvent(task_id="C1", extra_X_months=C1_DELAY)
    )
    sched_A = apply_delay_no_reschedule(state_A, base_sched, graph_A, "C1")
    print_schedule("PATH A — NO RESCHEDULING", sched_A)
    missed_A = print_deadlines(state_A, sched_A, "A")

    # ============================================================
    # Path B: EDF rescheduling (priority_override=None)
    # ============================================================
    state_B, graph_B, req_B = build_fresh_state()
    base_sched_B = schedule(state_B, graph_B, required_units=req_B)
    apply_baseline_to(state_B, base_sched_B, EVENT_T)
    state_B.apply_operational_event(
        OperationalEvent(task_id="C1", extra_X_months=C1_DELAY)
    )
    result_B = reschedule(state_B, graph_B, req_B, priority_override=None)
    print_schedule("PATH B — EDF RESCHEDULING", result_B.schedule)
    missed_B = print_deadlines(state_B, result_B.schedule, "B")

    # ============================================================
    # Path C: F2-first rescheduling
    # ============================================================
    state_C, graph_C, req_C = build_fresh_state()
    base_sched_C = schedule(state_C, graph_C, required_units=req_C)
    apply_baseline_to(state_C, base_sched_C, EVENT_T)
    state_C.apply_operational_event(
        OperationalEvent(task_id="C1", extra_X_months=C1_DELAY)
    )
    result_C = reschedule(state_C, graph_C, req_C,
                          priority_override={"F2": 0})
    print_schedule("PATH C — F2-FIRST RESCHEDULING", result_C.schedule)
    missed_C = print_deadlines(state_C, result_C.schedule, "C")

    # ============================================================
    # F2 readiness
    # ============================================================
    print("\n" + "=" * 72)
    print("F2 READINESS")
    print("=" * 72)
    # F2 is independent (preds=[]), so readiness = 0
    print(f"  initial_readiness_time = 0 (preds=[])")
    # At t=10 (after event): F2 is PENDING, ready at t=10 if resources allow
    # But resources may not allow. Report first feasible time in each path.
    for name, sched in [("A", sched_A), ("B", result_B.schedule),
                        ("C", result_C.schedule)]:
        f2 = sched.tasks["F2"]
        print(f"  {name}: F2 start={f2.start_time}, end={f2.end_time}")

    # ============================================================
    # Comparison
    # ============================================================
    comparable_ids = {
        tid for tid, t in state_A.tasks.items()
        if t.status in (TaskStatus.PENDING, TaskStatus.READY)
    }

    def _sched_subset(sched):
        return Schedule(
            tasks={tid: sched.tasks[tid] for tid in comparable_ids
                   if tid in sched.tasks},
            makespan=max((sched.tasks[tid].end_time for tid in comparable_ids
                          if tid in sched.tasks), default=EVENT_T),
            feasible=True,
        )

    A_sub = _sched_subset(sched_A)
    B_sub = _sched_subset(result_B.schedule)
    C_sub = _sched_subset(result_C.schedule)

    rep_B_vs_A = compare_schedules(A_sub, B_sub)
    rep_C_vs_A = compare_schedules(A_sub, C_sub)
    rep_C_vs_B = compare_schedules(B_sub, C_sub)

    print("\n" + "=" * 72)
    print("STABILITY")
    print("=" * 72)

    def _p(label, rep):
        print(f"\n  {label}:")
        print(f"      S_order             = {rep.s_order:.3f}")
        print(f"      S_absolute          = {rep.s_absolute:.3f}")
        print(f"      D_start             = {rep.d_start:.3f} months")

    _p("B vs A (EDF vs no-reschedule)", rep_B_vs_A)
    _p("C vs A (F2-first vs no-reschedule)", rep_C_vs_A)
    _p("C vs B (F2-first vs EDF)", rep_C_vs_B)

    # ============================================================
    # Cumulative indicators
    # ============================================================
    common_horizon = min(sched_A.makespan,
                         result_B.schedule.makespan,
                         result_C.schedule.makespan)
    pA, vA = simulate_execution(state_A, sched_A, common_horizon)
    pB, vB = simulate_execution(state_B, result_B.schedule, common_horizon)
    pC, vC = simulate_execution(state_C, result_C.schedule, common_horizon)

    print("\n" + "=" * 72)
    print(f"CUMULATIVE INDICATORS (common horizon = {common_horizon:.1f})")
    print("=" * 72)
    print(f"  A (no resched):   pressure={pA:.1f}, violation={vA:.1f}")
    print(f"  B (EDF):          pressure={pB:.1f}, violation={vB:.1f}")
    print(f"  C (F2-first):     pressure={pC:.1f}, violation={vC:.1f}")

    # ============================================================
    # Per-task breakdown
    # ============================================================
    per_A = simulate_per_task(state_A, sched_A, common_horizon)
    per_B = simulate_per_task(state_B, result_B.schedule, common_horizon)
    per_C = simulate_per_task(state_C, result_C.schedule, common_horizon)

    print("\n" + "=" * 72)
    print("PER-TASK BREAKDOWN")
    print("=" * 72)
    header = (f"{'Task':<5}{'P_A':>8}{'P_B':>8}{'P_C':>8}"
              f"{'V_A':>8}{'V_B':>8}{'V_C':>8}")
    print(header)
    print("-" * len(header))
    for tid in sorted(per_A.keys()):
        pa = per_A[tid]["pressure"]
        pb = per_B[tid]["pressure"]
        pc = per_C[tid]["pressure"]
        va = per_A[tid]["violation"]
        vb = per_B[tid]["violation"]
        vc = per_C[tid]["violation"]
        if pa + pb + pc + va + vb + vc > 0:
            print(f"{tid:<5}{pa:>8.1f}{pb:>8.1f}{pc:>8.1f}"
                  f"{va:>8.1f}{vb:>8.1f}{vc:>8.1f}")

    # ============================================================
    # Summary
    # ============================================================
    print("\n" + "=" * 72)
    print("SUMMARY")
    print("=" * 72)
    print(f"{'Metric':<25}{'A':>10}{'B':>10}{'C':>10}")
    print(f"{'Makespan':<25}{sched_A.makespan:>10.1f}"
          f"{result_B.schedule.makespan:>10.1f}"
          f"{result_C.schedule.makespan:>10.1f}")
    print(f"{'Missed tasks':<25}{missed_A:>10}{missed_B:>10}{missed_C:>10}")
    print(f"{'Pressure':<25}{pA:>10.1f}{pB:>10.1f}{pC:>10.1f}")
    print(f"{'Violation':<25}{vA:>10.1f}{vB:>10.1f}{vC:>10.1f}")
    print()
    print(f"F2 start/end: A={sched_A.tasks['F2'].start_time:.1f}/"
          f"{sched_A.tasks['F2'].end_time:.1f}, "
          f"B={result_B.schedule.tasks['F2'].start_time:.1f}/"
          f"{result_B.schedule.tasks['F2'].end_time:.1f}, "
          f"C={result_C.schedule.tasks['F2'].start_time:.1f}/"
          f"{result_C.schedule.tasks['F2'].end_time:.1f}")


if __name__ == "__main__":
    main()
