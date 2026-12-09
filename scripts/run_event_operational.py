"""
Second dynamic experiment: OPERATIONAL event (task-specific delay).

Event: C1.X_remaining += 4 at t=10 (C1 is PENDING at t=10).

Two scenarios compared:
  (A) BASELINE-NO-RESCHEDULE: keep original EDF order, apply the delay
      to C1 in place. Tasks later in the original order shift accordingly.
  (B) RESCHEDULED: run reschedule() with reservations from RUNNING tasks.

Metrics:
  - Delta start times per task.
  - S_order, D_start (PENDING/READY only).
  - Final margin of J2.
  - Number of deadline violations.
  - Cumulative pressure and violation (via advance_time simulation).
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
C1_DELAY_MONTHS = 4.0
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
    state = SimulationState(t=0.0, Z_forecast=Z, tasks=tasks,
                            resources_capacity=CAPACITY, M_safe=M_SAFE)
    return state, graph, req


def advance_baseline_to(state, base_sched, target_t):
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


def _build_execution_state(state):
    """Create a clean post-event execution state preserving task state."""
    exec_state = SimulationState(
        t=state.t,
        Z_forecast=state.Z_forecast,
        tasks=[
            MigrationTask(
                task_id=t.task_id,
                Y_data=t.Y_data,
                X_initial=t.X_remaining,
            )
            for t in state.tasks.values()
        ],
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
    """Apply schedule times without reviving completed tasks."""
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


def _advance_subdivided(exec_state, dt, step=1.0):
    """Advance exec_state in small steps for accurate integration.

    advance_time() uses rectangle-rule integration over the full dt,
    which is inaccurate when pressure/violation change during the interval.
    Subdividing into monthly steps aligns with the independent check.
    """
    remaining = dt
    eps = 1e-9
    while remaining > eps:
        s = min(step, remaining)
        exec_state.advance_time(s)
        remaining -= s


def simulate_execution(state, sched, total_time):
    """Advance a fresh execution state and return aggregate indicators."""
    exec_state = _build_execution_state(state)
    _prepare_schedule_state(exec_state, sched)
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
    return (
        sum(t.pressure_cum for t in exec_state.tasks.values()),
        sum(t.violation_cum for t in exec_state.tasks.values()),
    )


def simulate_per_task(state, sched, total_time):
    """Return per-task cumulative indicators over the same execution."""
    exec_state = _build_execution_state(state)
    _prepare_schedule_state(exec_state, sched)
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
    return {
        tid: {
            "pressure": task.pressure_cum,
            "violation": task.violation_cum,
        }
        for tid, task in exec_state.tasks.items()
    }


def apply_delay_no_reschedule(state, base_sched, graph, target_id):
    """Scenario A: continue original plan, repair only physical violations.

    Corrected (D-007-fix). Replaces the flawed version that pushed every
    task starting at/after target.end regardless of dependency.
    """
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
        used = sum(e.resources for e in placed.values()
                   if e.start_time <= mid < e.end_time)
        if used > cap + 1e-9:
            raise RuntimeError(
                f"Capacity violation at t={mid:.2f}: {used}>{cap}"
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
    # ---- Build baseline (Z=96) ----
    state, graph, req = build()
    base_sched = schedule(state, graph, required_units=req)
    advance_baseline_to(state, base_sched, EVENT_T)

    print("=" * 72)
    print(f"BASELINE reference (Z=96), state at t={EVENT_T} BEFORE event")
    print("=" * 72)
    print_state_at_event(state, EVENT_T)

    # ---- Apply operational event: C1 delay ----
    print("\n" + "=" * 72)
    print(f"EVENT: C1 delayed by {C1_DELAY_MONTHS} months at t={EVENT_T}")
    print("=" * 72)
    state.apply_operational_event(
        OperationalEvent(task_id="C1", extra_X_months=C1_DELAY_MONTHS)
    )
    print(f"  C1.X_remaining: {state.tasks['C1'].X_remaining:.1f} months")
    print(f"  C1.status: {state.tasks['C1'].status.value}")

    print(f"C1.X_remaining after event: {state.tasks['C1'].X_remaining:.1f}")

    # ---- Scenario A: no rescheduling ----
    sched_A = apply_delay_no_reschedule(state, base_sched, graph, 'C1')

    print("\n=== J2 TRANSITION AFTER sched_A ===")
    print(f"sched_A J2: {sched_A.tasks['J2']}")
    print(f"sched_A H2: {sched_A.tasks['H2']}")
    print(f"sched_A I2: {sched_A.tasks['I2']}")

    print_schedule("SCENARIO A — NO RESCHEDULING (C1 pushed, order preserved)", sched_A)
    print_deadlines(state, sched_A, "A (no reschedule)")

    # ---- Scenario B: reschedule with reservations ----
    result = reschedule(state, graph, req)
    print_schedule("SCENARIO B — RESCHEDULED (with reservations F2, I2)",
                   result.schedule)
    print_deadlines(state, result.schedule, "B (rescheduled)")

    # ---- Correctness check: C1 must respect the delayed duration ----
    print("\n=== CORRECTNESS CHECK ===")
    c1_entry = result.schedule.tasks["C1"]
    c1_duration = c1_entry.end_time - c1_entry.start_time
    expected_duration = state.tasks["C1"].X_remaining  # 6.0 after event
    print(f"  C1 duration in B      : {c1_duration:.1f} months")
    print(f"  C1 X_remaining at event: {expected_duration:.1f} months")
    if abs(c1_duration - expected_duration) > 1e-6:
        print("  ERROR: C1 does not respect delayed duration!")
    else:
        print("  OK: C1 respects delayed duration")

    # E1 must start at or after C1 finishes
    e1_start = result.schedule.tasks["E1"].start_time
    print(f"  E1 start={e1_start:.1f}, C1 end={c1_entry.end_time:.1f}")
    if e1_start + 1e-6 < c1_entry.end_time:
        print("  ERROR: E1 starts before C1 finishes!")
    else:
        print("  OK: E1 respects its dependency on C1")

    # G1 must start at/after E1 finishes (and F1, but F1 already completed)
    g1_start = result.schedule.tasks["G1"].start_time
    e1_end = result.schedule.tasks["E1"].end_time
    print(f"  G1 start={g1_start:.1f}, E1 end={e1_end:.1f}")
    if g1_start + 1e-6 < e1_end:
        print("  ERROR: G1 starts before E1 finishes!")
    else:
        print("  OK: G1 respects its dependency on E1")

    # ---- Stability comparisons (two distinct measurements) ----
    # Comparable task set: PENDING/READY at t=EVENT_T, excluding frozen
    # RUNNING tasks (F2, I2), which are held in both paths.
    comparable_ids = {
        tid for tid, t in state.tasks.items()
        if t.status in (TaskStatus.PENDING, TaskStatus.READY)
    }

    # --- (1) stability_vs_baseline: original plan vs rescheduled plan ---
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
    rep_vs_baseline = compare_schedules(baseline_pending, rescheduled_pending)

    # --- (2) stability_vs_A: no-reschedule path vs rescheduled path ---
    A_pending = Schedule(
        tasks={tid: sched_A.tasks[tid]
               for tid in comparable_ids if tid in sched_A.tasks},
        makespan=max((sched_A.tasks[tid].end_time
                      for tid in comparable_ids if tid in sched_A.tasks),
                     default=EVENT_T),
        feasible=True,
    )
    rep_vs_A = compare_schedules(A_pending, rescheduled_pending)

    def _print_stability(label, rep):
        print(f"\n  {label}:")
        print(f"      n_comparable        = {rep.n_comparable}")
        print(f"      n_reordered         = {rep.n_reordered}")
        print(f"      n_changed_start     = {rep.n_changed_start}")
        print(f"      changed_start_ratio = {rep.changed_start_ratio:.3f}")
        print(f"      S_order             = {rep.s_order:.3f}   "
              f"(1=order preserved)")
        print(f"      S_absolute          = {rep.s_absolute:.3f}   "
              f"(1=all start times preserved)")
        print(f"      D_start             = {rep.d_start:.3f} months")

    print("\n=== STABILITY (comparable PENDING/READY tasks, n="
          f"{rep_vs_baseline.n_comparable}) ===")
    _print_stability("(1) vs BASELINE (original plan)", rep_vs_baseline)
    _print_stability("(2) vs A (no-reschedule path)", rep_vs_A)

    # ---- Cumulative indicators for both scenarios ----
    # For A, simulate from t=EVENT_T to makespan_A using exec model.
    # For B, same with sched_B.
    print("\n=== CUMULATIVE INDICATORS (post-event window) ===")
    # We compare only post-event window [t=10, makespan], since pre-event
    # is identical for both.
    # Use a COMMON horizon for both paths so aggregate metrics are
    # comparable. Otherwise A is simulated up to its longer makespan
    # (46) while B stops at 43, inflating A's cumulative indicators.
    common_horizon = min(
        sched_A.makespan,
        result.schedule.makespan,
    )

    pA, vA = simulate_execution(state, sched_A, common_horizon)
    pB, vB = simulate_execution(state, result.schedule, common_horizon)
    print(f"  Scenario A (no reschedule): pressure={pA:.1f}, violation={vA:.1f}")
    print(f"  Scenario B (rescheduled)  : pressure={pB:.1f}, violation={vB:.1f}")
    print(f"  Delta (A - B)             : pressure={pA - pB:+.1f}, "
          f"violation={vA - vB:+.1f}")

    # ---- Per-task breakdown ----
    # Compare A and B over a COMMON post-event horizon so both are
    # accumulated over the same duration. The common horizon is the
    # makespan of B (the shorter one); beyond that, A extends further,
    # but for a fair comparison we truncate at max_t = makespan_B.
    # Same common horizon used for per-task breakdown
    max_t = common_horizon
    per_A = simulate_per_task(state, sched_A, max_t)
    per_B = simulate_per_task(state, result.schedule, max_t)

    print("\n=== PER-TASK BREAKDOWN (common horizon = "
          f"{max_t:.1f} months) ===")
    header = (f"{'Task':<5}{'P_A':>8}{'P_B':>8}{'ΔP':>9}"
              f"{'V_A':>8}{'V_B':>8}{'ΔV':>9}")
    print(header)
    print("-" * len(header))
    total_dp = 0.0
    total_dv = 0.0
    rows = []
    for tid in sorted(per_A.keys()):
        pa = per_A[tid]["pressure"]
        pb = per_B[tid]["pressure"]
        va = per_A[tid]["violation"]
        vb = per_B[tid]["violation"]
        dp = pb - pa
        dv = vb - va
        total_dp += dp
        total_dv += dv
        rows.append((tid, pa, pb, dp, va, vb, dv))

    # Sort by |ΔP| descending, so the biggest contributors appear first.
    rows.sort(key=lambda r: -abs(r[3]))

    for tid, pa, pb, dp, va, vb, dv in rows:
        print(f"{tid:<5}{pa:>8.1f}{pb:>8.1f}{dp:>+9.1f}"
              f"{va:>8.1f}{vb:>8.1f}{dv:>+9.1f}")
    print("-" * len(header))
    print(f"{'TOT':<5}{sum(r[1] for r in rows):>8.1f}"
          f"{sum(r[2] for r in rows):>8.1f}{total_dp:>+9.1f}"
          f"{sum(r[4] for r in rows):>8.1f}"
          f"{sum(r[5] for r in rows):>8.1f}{total_dv:>+9.1f}")

    # ---- Where did the +50 pressure come from? ----
    print("\n=== ΔP CONTRIBUTORS (largest increases in B) ===")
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
