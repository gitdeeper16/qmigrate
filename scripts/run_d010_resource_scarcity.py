"""
D-009: Stress Scenario — compressed Y (half of original).

Same 20 tasks, same DAG, same resources, same event (C1 +4 at t=10).
ONLY Y_data is compressed: Y_new = Y_original / 2.

Purpose: isolate the effect of tight margins on:
  - whether A and B differ (previously they were identical);
  - whether EDF fails (violations appear);
  - whether rescheduling improves anything.

Pre-run expectations to record:
  - Violations?
  - A vs B differences in pressure/violation?
  - Reordering (S_order < 1)?
  - Any metric improvement without another worsening?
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


# Original Y values (from D-006-R)
ORIGINAL_SCENARIO = [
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

# Expand Y to double (tighter deadlines). Keep X, res, deps unchanged.
def expand_y(original):
    return [(tid, Y * 2.0, X, res, preds)
            for tid, Y, X, res, preds in original]


SCENARIO = expand_y(ORIGINAL_SCENARIO)
CAPACITY = 2
Z = 96.0
EVENT_T = 10.0
C1_DELAY = 4.0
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
    """Same corrected function as in D-006-R."""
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


def print_expanded_y_table():
    print("=== Y EXPANSION (original vs new) ===")
    print(f"{'ID':<4}{'Y_orig':>8}{'Y_new':>8}{'ratio':>8}  X res deps")
    for (tid_o, Y_o, X, res, preds), (tid_n, Y_n, _, _, _) in zip(
            ORIGINAL_SCENARIO, SCENARIO):
        ratio = Y_n / Y_o
        print(f"{tid_o:<4}{Y_o:>8.1f}{Y_n:>8.1f}{ratio:>8.2f}  "
              f"{X:>2} {res:>2} {preds}")
    print()


def print_state_at_event(state, t):
    print(f"\n=== SYSTEM STATE AT t={t} (before event) ===")
    print(f"{'ID':<4}{'status':<12}{'X_rem':>7}{'Y':>5}{'D':>7}")
    for tid in sorted(state.tasks):
        task = state.tasks[tid]
        D = Z - task.Y_data
        print(f"{tid:<4}{task.status.value:<12}"
              f"{task.X_remaining:>7.1f}{task.Y_data:>5.1f}{D:>7.1f}")


def print_schedule(name, sched):
    print(f"\n=== {name} ===")
    print(f"{'ID':<4}{'start':>8}{'end':>8}{'res':>5}")
    for tid in sorted(sched.tasks):
        e = sched.tasks[tid]
        print(f"{e.task_id:<4}{e.start_time:>8.1f}{e.end_time:>8.1f}{e.resources:>5}")
    print(f"makespan = {sched.makespan:.1f}")


def print_deadlines(state, sched, name, base_sched=None):
    """Print final margins for ALL 20 tasks, not just those in `sched`.

    - Tasks present in `sched`: use their scheduled end_time.
    - Tasks completed before the event (not in sched): use their
      original end_time from `base_sched`.
    - Ensures A and B are compared over the same set of 20 tasks.
    """
    print(f"\n=== FINAL MARGINS: {name} ===")
    print(f"{'ID':<4}{'Y':>5}{'finish':>8}{'M_final':>10}  status")
    missed = 0
    n = 0
    for tid in sorted(state.tasks):
        Y = state.tasks[tid].Y_data
        if tid in sched.tasks:
            end = sched.tasks[tid].end_time
        elif base_sched is not None and tid in base_sched.tasks:
            end = base_sched.tasks[tid].end_time
        else:
            print(f"{tid:<4}{Y:>5.1f}{'N/A':>8}{'N/A':>10}  MISSING")
            continue
        n += 1
        M = Z - end - Y
        flag = "MISSED" if M < 0 else "OK"
        if M < 0:
            missed += 1
        print(f"{tid:<4}{Y:>5.1f}{end:>8.1f}{M:>10.1f}  {flag}")

    print(f"Total tasks reported: {n} / {len(state.tasks)}")
    print(f"Total missed: {missed}")


def main():
    state, graph, req = build()
    base_sched = schedule(state, graph, required_units=req)
    advance_baseline_to(state, base_sched, EVENT_T)

    print("=" * 72)
    print("D-009 STRESS SCENARIO: Y expanded to double")
    print("=" * 72)
    print_expanded_y_table()

    print("=" * 72)
    print(f"BASELINE (Z={Z}), state at t={EVENT_T} BEFORE event")
    print("=" * 72)
    print_state_at_event(state, EVENT_T)

    print("\n" + "=" * 72)
    print(f"EVENT: C1 delayed by {C1_DELAY} months at t={EVENT_T}")
    print("=" * 72)
    state.apply_operational_event(
        OperationalEvent(task_id="C1", extra_X_months=C1_DELAY)
    )
    print(f"  C1.X_remaining: {state.tasks['C1'].X_remaining:.1f} months")

    sched_A = apply_delay_no_reschedule(state, base_sched, graph, 'C1')
    print_schedule("SCENARIO A — NO RESCHEDULING", sched_A)
    print_deadlines(state, sched_A, "A (no reschedule)",
                    base_sched=base_sched)

    result = reschedule(state, graph, req)
    print_schedule("SCENARIO B — RESCHEDULED", result.schedule)
    print_deadlines(state, result.schedule, "B (rescheduled)",
                    base_sched=base_sched)

    print("\n=== CORRECTNESS CHECK ===")
    c1 = result.schedule.tasks["C1"]
    dur = c1.end_time - c1.start_time
    exp = state.tasks["C1"].X_remaining
    print(f"  C1 duration in B      : {dur:.1f}")
    print(f"  C1 X_remaining        : {exp:.1f}")
    print("  OK" if abs(dur - exp) < 1e-6 else "  ERROR")

    e1_start = result.schedule.tasks["E1"].start_time
    print(f"  E1 start={e1_start:.1f}, C1 end={c1.end_time:.1f}")
    print("  OK" if e1_start + 1e-6 >= c1.end_time else "  ERROR")

    comparable_ids = {
        tid for tid, t in state.tasks.items()
        if t.status in (TaskStatus.PENDING, TaskStatus.READY)
    }
    base_pending = Schedule(
        tasks={tid: base_sched.tasks[tid]
               for tid in comparable_ids if tid in base_sched.tasks},
        makespan=max((base_sched.tasks[tid].end_time
                      for tid in comparable_ids if tid in base_sched.tasks),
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
    B_pending = Schedule(
        tasks={tid: result.schedule.tasks[tid]
               for tid in comparable_ids if tid in result.schedule.tasks},
        makespan=max((result.schedule.tasks[tid].end_time
                      for tid in comparable_ids if tid in result.schedule.tasks),
                     default=EVENT_T),
        feasible=True,
    )
    rep_bl = compare_schedules(base_pending, B_pending)
    rep_a  = compare_schedules(A_pending, B_pending)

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
