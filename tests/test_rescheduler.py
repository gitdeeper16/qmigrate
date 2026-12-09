import pytest
from src.qmigrate.constraints import DependencyGraph
from src.qmigrate.scheduler import schedule_with_reservations
from src.qmigrate.state_model import MigrationTask, SimulationState, TaskStatus


def _st(tasks, capacity, t=0.0, Z=100.0):
    return SimulationState(t=t, Z_forecast=Z, tasks=tasks,
                           resources_capacity=capacity)


def test_single_reservation_releases_at_end():
    """One reservation [0,5) with 1 unit. A 1-unit task can start at 5."""
    a = MigrationTask(task_id="A", Y_data=50, X_initial=3)
    st = _st([a], capacity=2)
    g = DependencyGraph.from_edges(["A"], [])
    sched = schedule_with_reservations(
        st, g, required_units={"A": 1},
        reservations={"R1": (0.0, 5.0, 1)},
    )
    assert sched.tasks["A"].start_time == 0.0  # capacity 2, R1 uses 1, A fits now


def test_task_waits_for_capacity():
    """Reservation fills capacity; task waits until release."""
    a = MigrationTask(task_id="A", Y_data=50, X_initial=2)
    st = _st([a], capacity=1)
    g = DependencyGraph.from_edges(["A"], [])
    sched = schedule_with_reservations(
        st, g, required_units={"A": 1},
        reservations={"R1": (0.0, 5.0, 1)},
    )
    assert sched.tasks["A"].start_time == 5.0


def test_two_reservations_staggered():
    """Two reservations end at different times; task starts after enough free."""
    a = MigrationTask(task_id="A", Y_data=50, X_initial=2)
    st = _st([a], capacity=2)
    g = DependencyGraph.from_edges(["A"], [])
    sched = schedule_with_reservations(
        st, g, required_units={"A": 1},
        reservations={"R1": (0.0, 3.0, 1), "R2": (0.0, 6.0, 1)},
    )
    # capacity 2, both reservations use 1 each -> 0 available until t=3.
    # At t=3, R1 ends -> 1 unit free -> A starts at 3.
    assert sched.tasks["A"].start_time == 3.0


def test_two_unit_task_waits_for_both_slots():
    """A task needing 2 units cannot start until 2 units are free."""
    a = MigrationTask(task_id="A", Y_data=50, X_initial=2)
    st = _st([a], capacity=2)
    g = DependencyGraph.from_edges(["A"], [])
    sched = schedule_with_reservations(
        st, g, required_units={"A": 2},
        reservations={"R1": (0.0, 4.0, 1)},
    )
    # capacity 2, R1 uses 1 -> 1 free; A needs 2 -> cannot start until t=4.
    assert sched.tasks["A"].start_time == 4.0


def test_capacity_never_exceeded_at_release_moments():
    """Check used capacity <= C at every event boundary."""
    a = MigrationTask(task_id="A", Y_data=50, X_initial=2)
    b = MigrationTask(task_id="B", Y_data=60, X_initial=2)
    st = _st([a, b], capacity=2)
    g = DependencyGraph.from_edges(["A", "B"], [])
    sched = schedule_with_reservations(
        st, g, required_units={"A": 1, "B": 1},
        reservations={"R1": (0.0, 3.0, 1)},
    )

    events = sorted({e.start_time for e in sched.tasks.values()} |
                    {e.end_time for e in sched.tasks.values()} |
                    {0.0, 3.0})
    for i in range(len(events) - 1):
        mid = (events[i] + events[i + 1]) / 2
        used = 0
        for e in sched.tasks.values():
            if e.start_time <= mid < e.end_time:
                used += e.resources
        for _, (s, en, u) in {"R1": (0.0, 3.0, 1)}.items():
            if s <= mid < en:
                used += u
        assert used <= 2, f"Capacity exceeded at t={mid}: {used}"


def test_reservation_overlap_with_task_rejected():
    a = MigrationTask(task_id="A", Y_data=50, X_initial=2)
    st = _st([a], capacity=2)
    g = DependencyGraph.from_edges(["A"], [])
    with pytest.raises(ValueError):
        schedule_with_reservations(
            st, g, required_units={"A": 1},
            reservations={"A": (0.0, 3.0, 1)},  # same id as task
        )


def test_starts_at_state_t_not_zero():
    a = MigrationTask(task_id="A", Y_data=50, X_initial=2)
    st = _st([a], capacity=2, t=5.0)
    g = DependencyGraph.from_edges(["A"], [])
    sched = schedule_with_reservations(
        st, g, required_units={"A": 1}, reservations={},
    )
    assert sched.tasks["A"].start_time == 5.0
