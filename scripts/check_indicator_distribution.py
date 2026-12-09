"""
Diagnostic: verify per-task indicator accumulation in D-006-R.

Goal:
  Confirm that J2 correctly carries all pressure/violation.
  Cross-check with an independent, step-by-step recomputation
  of margin, pressure, and violation for J2.

This is a DIAGNOSTIC, not a change to advance_time() or the model.
"""
from __future__ import annotations

from src.qmigrate.constraints import DependencyGraph
from src.qmigrate.scheduler import schedule
from src.qmigrate.state_model import (
    MigrationTask, SimulationState, TaskStatus,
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
M_SAFE = 12.0
T_LOWER = 10.0
T_UPPER = 43.0     # common horizon of D-006-R


def build_state():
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


def main():
    state, graph, req = build_state()
    base_sched = schedule(state, graph, required_units=req)

    # Reconstruct execution at t=10 from base_sched (D-006-R path)
    for tid, e in base_sched.tasks.items():
        t = state.tasks[tid]
        if e.end_time <= T_LOWER:
            t.status = TaskStatus.COMPLETED
            t.X_remaining = 0.0
        elif e.start_time <= T_LOWER < e.end_time:
            t.status = TaskStatus.RUNNING
            t.X_remaining = e.end_time - T_LOWER
        else:
            t.status = TaskStatus.PENDING
            t.X_remaining = t.X_initial
    state.t = T_LOWER

    # Apply C1 delay (same as D-006-R)
    from src.qmigrate.state_model import OperationalEvent
    state.apply_operational_event(
        OperationalEvent(task_id="C1", extra_X_months=4.0)
    )

    # Use the SAME post-event path as D-006-R
    from run_event_operational import apply_delay_no_reschedule
    sched = apply_delay_no_reschedule(state, base_sched, graph, "C1")

    print("\n=== POST-EVENT SCHEDULE DIAGNOSTIC (J2=35 expected) ===")
    print(f"state.t       = {state.t}")
    print(f"J2 start_time = {sched.tasks['J2'].start_time}")
    print(f"J2 end_time   = {sched.tasks['J2'].end_time}")
    print(f"J2 entry      = {sched.tasks['J2']}")
    print(f"all J2 X_remaining at schedule time = "
          f"{state.tasks['J2'].X_remaining}")
    # ---- Independent stepwise recomputation for J2 in [10, 43] ----
    print("=" * 72)
    print("STEPWISE CHECK: J2 from t=10 to t=43 (D-006-R A/B trajectory)")
    print("=" * 72)
    print(f"J2 config: Y=60, X=8, start_scheduled={sched.tasks['J2'].start_time}, "
          f"end_scheduled={sched.tasks['J2'].end_time}")
    print()

    j2 = state.tasks["J2"]
    print(f"{'t':>6}{'status':<10}{'X_rem':>8}{'margin':>10}"
          f"{'P_instant':>11}{'V_instant':>11}")

    # We sample every 1 month from 10 to 43. Between samples, accumulate
    # manually using the same formulas as state_model.advance_time.
    P_total = 0.0
    V_total = 0.0
    prev_margin = None
    dt = 1.0
    t = T_LOWER
    # At t=10, J2 is PENDING with X_remaining = X_initial = 8
    while t < T_UPPER:
        # J2 starts at 35 per sched (start_time of J2)
        if t < sched.tasks["J2"].start_time:
            status = "PENDING"
            x_rem = sched.tasks["J2"].end_time - sched.tasks["J2"].start_time
        elif t < sched.tasks["J2"].end_time:
            status = "RUNNING"
            x_rem = sched.tasks["J2"].end_time - t
        else:
            status = "COMPLETED"
            x_rem = 0.0

        Z_rem = Z - t
        margin = Z_rem - j2.Y_data - x_rem
        P_inst = max(0.0, M_SAFE - margin) if status != "COMPLETED" else 0.0
        V_inst = max(0.0, -margin) if status != "COMPLETED" else 0.0

        print(f"{t:>6.1f}{status:<10}{x_rem:>8.2f}{margin:>10.2f}"
              f"{P_inst:>11.2f}{V_inst:>11.2f}")

        P_total += P_inst * dt
        V_total += V_inst * dt
        t += dt

    print()
    print(f"Independent P_total (J2, [10,43]) = {P_total:.2f}")
    print(f"Independent V_total (J2, [10,43]) = {V_total:.2f}")

    # ---- Compare with script-reported values ----
    print()
    print("Script-reported (D-006-R):")
    print(f"  J2 pressure = 299.0")
    print(f"  J2 violation = 74.0")
    print()
    print(f"Independent vs script:")
    print(f"  P diff = {P_total - 299.0:+.2f}")
    print(f"  V diff = {V_total - 74.0:+.2f}")

    # ---- Check contribution of H2 ----
    print()
    print("=" * 72)
    print("H2 check (potential contributor)")
    print("=" * 72)
    h2 = state.tasks["H2"]
    h2_start = sched.tasks["H2"].start_time   # 31
    h2_end = sched.tasks["H2"].end_time       # 35
    print(f"H2 start={h2_start}, end={h2_end}, Y={h2.Y_data}, X=4")

    P_h2 = 0.0
    V_h2 = 0.0
    t = T_LOWER
    dt = 1.0
    while t < T_UPPER:
        if t < h2_start:
            x_rem = 4.0
            status = "PENDING"
        elif t < h2_end:
            x_rem = h2_end - t
            status = "RUNNING"
        else:
            x_rem = 0.0
            status = "COMPLETED"
        Z_rem = Z - t
        margin = Z_rem - h2.Y_data - x_rem
        P = max(0.0, M_SAFE - margin) if status != "COMPLETED" else 0.0
        V = max(0.0, -margin) if status != "COMPLETED" else 0.0
        P_h2 += P * dt
        V_h2 += V * dt
        t += dt

    print(f"H2 independent P_total = {P_h2:.2f}")
    print(f"H2 independent V_total = {V_h2:.2f}")
    print(f"  (script reports H2 P=0.0, V=0.0 in D-006-R)")

    print()
    print("=" * 72)
    print("Interpretation")
    print("=" * 72)
    print("If independent J2 P/V match the script, indicator accumulation")
    print("is arithmetically correct. If H2 shows >0 pressure in the")
    print("independent check but 0 in the script, there is a real")
    print("discrepancy to investigate.")


if __name__ == "__main__":
    main()
