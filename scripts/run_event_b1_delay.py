"""
Operational experiment #2: delay B1 by 4 months at t=10.

B1 (Y=12, X=3, res=1, predecessor=A1) is NOT on the critical path to J2.
Its descendants: C2 only. J2 depends on H2 and I2, neither of which
depends on B1 or C2. Therefore a B1 delay should NOT affect J2.

Purpose: test NEUTRALITY. Does Q-Migrate refrain from disruptive
rescheduling when the delay is off the critical path?

All methodology identical to run_event_operational.py:
- A: no reschedule, order preserved, delay applied.
- B: reschedule with reservations (F2, I2).
- Common horizon = min(makespan_A, makespan_B).
- Same _build_execution_state, _prepare_schedule_state.

Does NOT modify scheduler.py, rescheduler.py, or state_model.py.
"""
from __future__ import annotations

from src.qmigrate.constraints import DependencyGraph
from src.qmigrate.rescheduler import reschedule
from src.qmigrate.scheduler import Schedule, ScheduledTask, schedule
from src.qmigrate.stability import compare_schedules
from src.qmigrate.state_model import (
    MigrationTask, SimulationState, TaskStatus,
    OperationalEvent,
)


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
Z = 96.0
EVENT_T = 10.0
B1_DELAY_MONTHS = 4.0
M_SAFE = 12.0
TARGET_TASK = "B1"


def build():
    tasks, edges, req = [], [], {}
    for tid, Y, X, res, preds in SCENARIO:
        tasks.append(MigrationTask(task_id=tid, Y_data=float(Y), X_initial=float(X)))
        req[tid] = res
        for p in preds:
            edges.append((p, tid))
    ids = [t.task_id for t in tasks]
    graph = DependencyGraph.from_edges(ids, edges)
    state = SimulationState(t=0.0, Z_forecast=Z, tasks=tasks,
                            resources_capacity=CAPACITY, M_safe=M_SAFE)
    return state, graph, req


def advance_baseline_to(state, base_sched, target_t):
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


def _build_execution_state(state):
    exec_state = SimulationState(
        t=state.t, Z_forecast=state.Z_forecast,
        tasks=[MigrationTask(task_id=t.task_id, Y_data=t.Y_data,
                             X_initial=t.X_remaining)
               for t in state.tasks.values()],
        resources_capacity=state.resources_capacity,
        M_safe=state.M_safe,
    )
    for tid, original in state.tasks.items():
        task = exec_state.tasks[tid]
        task.status = original.status
        task.X_remaining = original.X_remaining
        task.pressure_cum = 0.0
        task.violation_cum = 0.0
    return exec_state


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


def _run_schedule_in_exec(exec_state, sched, total_time):
    starts = sorted(sched.tasks.values(), key=lambda e: e.start_time)
    prev_t = exec_state.t
    for e in starts:
        if e.start_time > prev_t:
            _advance_subdivided(exec_state, e.start_time - prev_t)
            prev_t = e.start_time
        task = exec_state.tasks[e.task_id]
        if task.status != TaskStatus.COMPLETED:
            task.status = TaskStatus.RUNNING
    if exec_state.t < total_time:
        _advance_subdivided(exec_state, total_time - exec_state.t)


def _advance_subdivided(exec_state, dt, step=1.0):
    """Advance exec_state in small steps for accurate integration."""
    remaining = dt
    eps = 1e-9
    while remaining > eps:
        s = min(step, remaining)
        exec_state.advance_time(s)
        remaining -= s


def simulate_execution(state, sched, total_time):
    ex = _build_execution_state(state)
    _prepare_schedule_state(ex, sched)
    _run_schedule_in_exec(ex, sched, total_time)
    return (sum(t.pressure_cum for t in ex.tasks.values()),
            sum(t.violation_cum for t in ex.tasks.values()))


def simulate_per_task(state, sched, total_time):
    ex = _build_execution_state(state)
    _prepare_schedule_state(ex, sched)
    _run_schedule_in_exec(ex, sched, total_time)
    return {tid: {"pressure": t.pressure_cum, "violation": t.violation_cum}
            for tid, t in ex.tasks.items()}


def apply_delay_no_reschedule(state, base_sched, graph, target_id):
    """Scenario A: continue original plan, repair only physical violations.

    Rules:
      1. Target task keeps start_time; extended to start + X_remaining.
      2. Descendants: start >= target.end AND >= max predecessor end.
      3. Non-descendants: keep original start unless resource conflict.
      4. On conflict: task appearing LATER in original (start, id) order
         is pushed forward to the next feasible slot.
      5. No task starts before its original start_time.
      6. No reordering beyond what's forced by 1-5.
      7. No fallback: raise RuntimeError if placement impossible.
      8. feasible=True only after full DAG + capacity verification.
    """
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
        candidates = [e.end_time for e in placed.values()
                      if e.start_time < end and e.end_time > start
                      and e.end_time > start]
        return min(candidates) if candidates else None

    def _earliest_feasible(start_floor, duration, units):
        t = start_floor
        visited = set()
        while True:
            if (t, duration) in visited:
                raise RuntimeError(
                    f"Cannot place task of {duration:.1f} months with "
                    f"{units} units after {start_floor:.1f}: no feasible slot."
                )
            visited.add((t, duration))
            end = t + duration
            if _fits(t, end, units):
                return t
            next_t = _next_release_time(t, end)
            if next_t is None or next_t <= t:
                raise RuntimeError(
                    f"Cannot place task of {duration:.1f} months with "
                    f"{units} units after {start_floor:.1f}: no release event."
                )
            t = next_t

    for e in others:
        tid = e.task_id
        orig_start = e.start_time
        duration = e.end_time - e.start_time
        units = e.resources

        earliest = orig_start
        if tid in descendants:
            earliest = max(earliest, target_new_end)
        for pred_id in graph.predecessors.get(tid, set()):
            if pred_id in placed:
                earliest = max(earliest, placed[pred_id].end_time)
            elif pred_id == target_id:
                earliest = max(earliest, target_new_end)

        start = _earliest_feasible(earliest, duration, units)
        placed[tid] = ScheduledTask(
            task_id=tid,
            start_time=start,
            end_time=start + duration,
            resources=units,
        )

    _verify_placement(placed, graph, cap)
    makespan = max(e.end_time for e in placed.values())
    return Schedule(tasks=placed, makespan=makespan, feasible=True)


def _verify_placement(placed, graph, cap):
    """Raise on DAG or capacity violation."""
    for succ, preds in graph.predecessors.items():
        if succ not in placed:
            continue
        for p in preds:
            if p not in placed:
                continue
            if placed[succ].start_time + 1e-9 < placed[p].end_time:
                raise RuntimeError(
                    f"DAG violation: {succ} starts before {p} ends"
                )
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
            raise RuntimeError(
                f"Capacity violation at t={mid:.2f}: {used} > {cap}"
            )


def print_state_at_event(state, t):
    print(f"\n=== SYSTEM STATE AT t={t} (before event) ===")
    print(f"{'ID':<4}{'status':<12}{'X_rem':>7}{'Y':>5}{'D=Z-Y':>8}")
    for tid in sorted(state.tasks):
        task = state.tasks[tid]
        D = Z - task.Y_data
        print(f"{tid:<4}{task.status.value:<12}"
              f"{task.X_remaining:>7.1f}{task.Y_data:>5.0f}{D:>8.0f}")


def print_schedule(name, sched):
    print(f"\n=== {name} ===")
    print(f"{'ID':<4}{'start':>8}{'end':>8}{'res':>5}")
    for tid in sorted(sched.tasks):
        e = sched.tasks[tid]
        print(f"{e.task_id:<4}{e.start_time:>8.1f}{e.end_time:>8.1f}{e.resources:>5}")
    print(f"makespan = {sched.makespan:.1f}")


def print_deadlines(state, sched, name):
    print(f"\n=== FINAL MARGINS: {name} ===")
    print(f"{'ID':<4}{'Y':>4}{'finish':>8}{'M_final':>10}  status")
    missed = 0
    for tid in sorted(sched.tasks):
        e = sched.tasks[tid]
        Y = state.tasks[tid].Y_data
        M = Z - e.end_time - Y
        flag = "MISSED" if M < 0 else "OK"
        if M < 0:
            missed += 1
        print(f"{tid:<4}{Y:>4.0f}{e.end_time:>8.1f}{M:>10.1f}  {flag}")
    print(f"Total missed: {missed}")


def main():
    state, graph, req = build()
    base_sched = schedule(state, graph, required_units=req)
    advance_baseline_to(state, base_sched, EVENT_T)

    print("=" * 72)
    print(f"BASELINE reference (Z=96), state at t={EVENT_T} BEFORE event")
    print("=" * 72)
    print_state_at_event(state, EVENT_T)

    print("\n" + "=" * 72)
    print(f"EVENT: {TARGET_TASK} delayed by {B1_DELAY_MONTHS} months at t={EVENT_T}")
    print("=" * 72)
    state.apply_operational_event(
        OperationalEvent(task_id=TARGET_TASK, extra_X_months=B1_DELAY_MONTHS)
    )
    print(f"  {TARGET_TASK}.X_remaining: "
          f"{state.tasks[TARGET_TASK].X_remaining:.1f} months")
    print(f"  {TARGET_TASK}.status: {state.tasks[TARGET_TASK].status.value}")

    # ---- Scenario A: no reschedule ----
    sched_A = apply_delay_no_reschedule(state, base_sched,
                                        graph, TARGET_TASK)
    print_schedule("SCENARIO A — NO RESCHEDULING", sched_A)
    print_deadlines(state, sched_A, "A (no reschedule)")

    # ---- Scenario B: reschedule ----
    result = reschedule(state, graph, req)
    print_schedule("SCENARIO B — RESCHEDULED", result.schedule)
    print_deadlines(state, result.schedule, "B (rescheduled)")

    # ---- Correctness check ----
    print("\n=== CORRECTNESS CHECK ===")
    tgt = result.schedule.tasks[TARGET_TASK]
    dur = tgt.end_time - tgt.start_time
    exp = state.tasks[TARGET_TASK].X_remaining
    print(f"  {TARGET_TASK} duration in B      : {dur:.1f} months")
    print(f"  {TARGET_TASK} X_remaining at event: {exp:.1f} months")
    print("  OK" if abs(dur - exp) < 1e-6 else "  ERROR")

    if "C2" in result.schedule.tasks:
        c2_start = result.schedule.tasks["C2"].start_time
        print(f"  C2 start={c2_start:.1f}, "
              f"{TARGET_TASK} end={tgt.end_time:.1f}")
        print("  OK" if c2_start + 1e-6 >= tgt.end_time else "  ERROR")

    # ---- Stability ----
    comparable_ids = {
        tid for tid, t in state.tasks.items()
        if t.status in (TaskStatus.PENDING, TaskStatus.READY)
    }

    baseline_pending = Schedule(
        tasks={tid: base_sched.tasks[tid]
               for tid in comparable_ids if tid in base_sched.tasks},
        makespan=max((base_sched.tasks[tid].end_time
                      for tid in comparable_ids if tid in base_sched.tasks),
                     default=EVENT_T),
        feasible=True,
    )
    rescheduled_pending = Schedule(
        tasks={tid: result.schedule.tasks[tid]
               for tid in comparable_ids if tid in result.schedule.tasks},
        makespan=max((result.schedule.tasks[tid].end_time
                      for tid in comparable_ids if tid in result.schedule.tasks),
                     default=EVENT_T),
        feasible=True,
    )
    A_pending = Schedule(
        tasks={tid: sched_A.tasks[tid]
               for tid in comparable_ids if tid in sched_A.tasks},
        makespan=max((sched_A.tasks[tid].end_time
                      for tid in comparable_ids if tid in sched_A.tasks),
                     default=EVENT_T),
        feasible=True,
    )
    rep_bl = compare_schedules(baseline_pending, rescheduled_pending)
    rep_a = compare_schedules(A_pending, rescheduled_pending)

    def _p(label, rep):
        print(f"\n  {label}:")
        print(f"      n_comparable        = {rep.n_comparable}")
        print(f"      n_reordered         = {rep.n_reordered}")
        print(f"      n_changed_start     = {rep.n_changed_start}")
        print(f"      changed_start_ratio = {rep.changed_start_ratio:.3f}")
        print(f"      S_order             = {rep.s_order:.3f}")
        print(f"      S_absolute          = {rep.s_absolute:.3f}")
        print(f"      D_start             = {rep.d_start:.3f} months")

    print("\n=== STABILITY ===")
    _p("(1) vs BASELINE", rep_bl)
    _p("(2) vs A", rep_a)

    # ---- Cumulative + per-task ----
    common_horizon = min(sched_A.makespan, result.schedule.makespan)
    pA, vA = simulate_execution(state, sched_A, common_horizon)
    pB, vB = simulate_execution(state, result.schedule, common_horizon)
    print("\n=== CUMULATIVE INDICATORS ===")
    print(f"  A: pressure={pA:.1f}, violation={vA:.1f}")
    print(f"  B: pressure={pB:.1f}, violation={vB:.1f}")
    print(f"  Delta (A - B): pressure={pA - pB:+.1f}, "
          f"violation={vA - vB:+.1f}")

    per_A = simulate_per_task(state, sched_A, common_horizon)
    per_B = simulate_per_task(state, result.schedule, common_horizon)

    print(f"\n=== PER-TASK BREAKDOWN (common horizon = {common_horizon:.1f}) ===")
    header = (f"{'Task':<5}{'P_A':>8}{'P_B':>8}{'ΔP':>9}"
              f"{'V_A':>8}{'V_B':>8}{'ΔV':>9}")
    print(header)
    print("-" * len(header))
    rows = []
    for tid in sorted(per_A.keys()):
        pa, pb = per_A[tid]["pressure"], per_B[tid]["pressure"]
        va, vb = per_A[tid]["violation"], per_B[tid]["violation"]
        rows.append((tid, pa, pb, pb - pa, va, vb, vb - va))
    rows.sort(key=lambda r: -abs(r[3]))
    tot_dp = tot_dv = 0.0
    for tid, pa, pb, dp, va, vb, dv in rows:
        tot_dp += dp
        tot_dv += dv
        print(f"{tid:<5}{pa:>8.1f}{pb:>8.1f}{dp:>+9.1f}"
              f"{va:>8.1f}{vb:>8.1f}{dv:>+9.1f}")
    print("-" * len(header))
    print(f"{'TOT':<5}{sum(r[1] for r in rows):>8.1f}"
          f"{sum(r[2] for r in rows):>8.1f}{tot_dp:>+9.1f}"
          f"{sum(r[4] for r in rows):>8.1f}"
          f"{sum(r[5] for r in rows):>8.1f}{tot_dv:>+9.1f}")

    print("\n=== ΔP CONTRIBUTORS ===")
    pos = [r for r in rows if r[3] > 0.01]
    neg = [r for r in rows if r[3] < -0.01]
    print(f"  Tasks with INCREASED pressure in B: {len(pos)}")
    for tid, pa, pb, dp, _, _, _ in sorted(pos, key=lambda r: -r[3]):
        print(f"    {tid}: {pa:.1f} -> {pb:.1f}  (ΔP = {dp:+.1f})")
    print(f"  Tasks with DECREASED pressure in B: {len(neg)}")
    for tid, pa, pb, dp, _, _, _ in sorted(neg, key=lambda r: r[3]):
        print(f"    {tid}: {pa:.1f} -> {pb:.1f}  (ΔP = {dp:+.1f})")


if __name__ == "__main__":
    main()
