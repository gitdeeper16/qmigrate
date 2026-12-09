"""Tests for apply_delay_no_reschedule (Scenario A)."""
import pytest

from src.qmigrate.constraints import DependencyGraph
from src.qmigrate.scheduler import Schedule, ScheduledTask
from src.qmigrate.state_model import MigrationTask, SimulationState

# Direct import from the script (no /tmp, no importlib tricks)
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from run_event_b1_delay import apply_delay_no_reschedule, _verify_placement


def _mk_state(tasks_spec, cap):
    tasks, edges, req = [], [], {}
    for tid, Y, X, res, preds in tasks_spec:
        tasks.append(MigrationTask(task_id=tid, Y_data=Y, X_initial=X))
        req[tid] = res
        for p in preds:
            edges.append((p, tid))
    g = DependencyGraph.from_edges([t.task_id for t in tasks], edges)
    st = SimulationState(t=0, Z_forecast=100, tasks=tasks,
                         resources_capacity=cap)
    return st, g, req


def _mk_sched(tasks_spec):
    d = {}
    for tid, s, e, r in tasks_spec:
        d[tid] = ScheduledTask(task_id=tid, start_time=s, end_time=e, resources=r)
    return Schedule(tasks=d,
                    makespan=max((e for _, _, e, _ in tasks_spec), default=0),
                    feasible=True)


def test_independent_task_stays_in_place():
    """B1 delayed; H2 independent with capacity -> H2 unchanged."""
    st, g, req = _mk_state(
        [("B1", 12, 3, 1, []),
         ("H2", 45, 4, 2, [])],
        cap=3,
    )
    base = _mk_sched([("B1", 5, 8, 1), ("H2", 8, 12, 2)])
    st.tasks["B1"].X_remaining = 7.0  # delayed

    res = apply_delay_no_reschedule(st, base, g, "B1")

    assert res.tasks["B1"].start_time == 5
    assert res.tasks["B1"].end_time == 12
    assert res.tasks["H2"].start_time == 8
    assert res.tasks["H2"].end_time == 12


def test_descendant_waits_for_target():
    """C2 depends on B1 -> starts at/after B1 end."""
    st, g, req = _mk_state(
        [("B1", 12, 3, 1, []),
         ("C2", 18, 4, 1, ["B1"])],
        cap=3,
    )
    base = _mk_sched([("B1", 5, 8, 1), ("C2", 8, 12, 1)])
    st.tasks["B1"].X_remaining = 7.0

    res = apply_delay_no_reschedule(st, base, g, "B1")

    assert res.tasks["B1"].end_time == 12
    assert res.tasks["C2"].start_time >= 12


def test_capacity_conflict_pushes_later_task():
    """Delayed target creates real conflict -> later task pushed."""
    # cap=2. T [5,7] needs 1 -> delayed to [5,12].
    # X [8,10] needs 2. At t=8, T(1)+X(2)=3 > cap=2 -> X must wait.
    # Earliest after T ends (12): X at [12,14].
    st, g, req = _mk_state(
        [("T", 10, 2, 1, []),
         ("X", 10, 2, 2, [])],
        cap=2,
    )
    base = _mk_sched([("T", 5, 7, 1), ("X", 8, 10, 2)])
    st.tasks["T"].X_remaining = 7.0  # extended: 5 -> 12

    res = apply_delay_no_reschedule(st, base, g, "T")

    assert res.tasks["T"].end_time == 12
    # X pushed: cannot start before 12 (T end) due to capacity
    assert res.tasks["X"].start_time >= 12


def test_no_delay_preserves_schedule():
    """If X_remaining == X_initial, no changes."""
    st, g, req = _mk_state(
        [("A", 10, 3, 1, []),
         ("B", 10, 2, 1, [])],
        cap=3,
    )
    base = _mk_sched([("A", 5, 8, 1), ("B", 2, 4, 1)])
    # no delay

    res = apply_delay_no_reschedule(st, base, g, "A")

    assert res.tasks["A"].start_time == 5
    assert res.tasks["A"].end_time == 8
    assert res.tasks["B"].start_time == 2
    assert res.tasks["B"].end_time == 4


def test_impossible_capacity_raises():
    """If no placement is possible -> raise, not silent fake feasible."""
    # cap=1. T uses 1. Z uses 1. After T extends, Z must wait until T ends.
    # That's feasible. To make it impossible, we need a task that can
    # NEVER fit. But required_units > cap is rejected earlier.
    # Instead, test that verification catches capacity violation
    # by injecting a bad schedule.
    st, g, req = _mk_state(
        [("A", 10, 2, 1, []), ("B", 10, 2, 1, [])],
        cap=1,
    )
    bad_placed = {
        "A": ScheduledTask("A", 0, 5, 1),
        "B": ScheduledTask("B", 0, 5, 1),  # overlaps A, cap=1 violated
    }
    with pytest.raises(RuntimeError, match="Capacity violation"):
        _verify_placement(bad_placed, g, cap=1)
