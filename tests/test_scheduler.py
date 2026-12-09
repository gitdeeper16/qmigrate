import pytest
from src.qmigrate.constraints import DependencyGraph, InvalidDependencyGraph
from src.qmigrate.scheduler import schedule
from src.qmigrate.state_model import MigrationTask, SimulationState, TaskStatus


def _make_state(tasks, capacity, Z=100.0):
    st = SimulationState(t=0, Z_forecast=Z, tasks=tasks, resources_capacity=capacity)
    for t in tasks:
        t.status = TaskStatus.PENDING  # scheduler decides starts
    return st


def test_single_task_starts_at_zero():
    t = MigrationTask(task_id="A", Y_data=50, X_initial=4)
    st = _make_state([t], capacity=1)
    g = DependencyGraph.from_edges(["A"], [])
    sched = schedule(st, g, required_units={"A": 1})

    assert sched.tasks["A"].start_time == 0
    assert sched.tasks["A"].end_time == 4
    assert sched.makespan == 4


def test_hard_precedence_respected():
    a = MigrationTask(task_id="A", Y_data=50, X_initial=3)
    b = MigrationTask(task_id="B", Y_data=50, X_initial=2)
    st = _make_state([a, b], capacity=1)
    g = DependencyGraph.from_edges(["A", "B"], [("A", "B")])
    sched = schedule(st, g, required_units={"A": 1, "B": 1})

    assert sched.tasks["B"].start_time >= sched.tasks["A"].end_time


def test_no_precedence_parallel_when_capacity_allows():
    a = MigrationTask(task_id="A", Y_data=50, X_initial=4)
    b = MigrationTask(task_id="B", Y_data=60, X_initial=4)
    st = _make_state([a, b], capacity=2)
    g = DependencyGraph.from_edges(["A", "B"], [])
    sched = schedule(st, g, required_units={"A": 1, "B": 1})

    # Both should start at 0 (capacity 2 allows both)
    assert sched.tasks["A"].start_time == 0
    assert sched.tasks["B"].start_time == 0


def test_edf_orders_ready_tasks_by_deadline():
    """EDF on D_i = Z - Y_data. Smaller D = more urgent (larger Y)."""
    # Z=100
    #   A: Y=10 -> D=90 (least urgent)
    #   B: Y=20 -> D=80 (most urgent)
    #   C: Y=15 -> D=85
    # Capacity 1 -> EDF order: B, C, A.
    a = MigrationTask(task_id="A", Y_data=10, X_initial=1)
    b = MigrationTask(task_id="B", Y_data=20, X_initial=1)
    c = MigrationTask(task_id="C", Y_data=15, X_initial=1)
    st = _make_state([a, b, c], capacity=1)
    g = DependencyGraph.from_edges(["A", "B", "C"], [])
    sched = schedule(st, g, required_units={"A": 1, "B": 1, "C": 1})

    order = sorted(sched.tasks.values(), key=lambda e: e.start_time)
    assert [e.task_id for e in order] == ["B", "C", "A"]


def test_edf_orders_only_ready_tasks_not_all():
    """EDF must respect precedence: order READY tasks only.

    With D_i = Z - Y_data (Z=100):
      A: Y=80 -> D=20   (most urgent among ready at t=0)
      B: Y=90 -> D=10   (most urgent overall, but depends on A)
      C: Y=40 -> D=60   (least urgent among ready at t=0)

    Expected:
      t=0: {A, C} ready -> A (D=20) before C (D=60)
      t=2: {B, C} ready -> B (D=10) before C (D=60)
    If EDF ignored precedence, B would start at t=0.
    """
    a = MigrationTask(task_id="A", Y_data=80, X_initial=2)  # D=20
    b = MigrationTask(task_id="B", Y_data=90, X_initial=2)  # D=10 (blocked)
    c = MigrationTask(task_id="C", Y_data=40, X_initial=2)  # D=60
    st = _make_state([a, b, c], capacity=1)
    g = DependencyGraph.from_edges(["A", "B", "C"], [("A", "B")])
    sched = schedule(st, g, required_units={"A": 1, "B": 1, "C": 1})

    assert sched.tasks["A"].start_time == 0.0
    assert sched.tasks["B"].start_time >= sched.tasks["A"].end_time
    assert sched.tasks["B"].start_time < sched.tasks["C"].start_time


def test_cycle_raises():
    a = MigrationTask(task_id="A", Y_data=10, X_initial=1)
    b = MigrationTask(task_id="B", Y_data=10, X_initial=1)
    st = _make_state([a, b], capacity=1)
    with pytest.raises(InvalidDependencyGraph):
        DependencyGraph.from_edges(["A", "B"], [("A", "B"), ("B", "A")])


def test_determinism():
    def build_and_run():
        a = MigrationTask(task_id="A", Y_data=10, X_initial=1)
        b = MigrationTask(task_id="B", Y_data=10, X_initial=1)
        c = MigrationTask(task_id="C", Y_data=10, X_initial=1)
        st = _make_state([a, b, c], capacity=1)
        g = DependencyGraph.from_edges(["A", "B", "C"], [])
        return schedule(st, g, required_units={"A": 1, "B": 1, "C": 1})

    s1 = build_and_run()
    s2 = build_and_run()
    for tid in s1.tasks:
        assert s1.tasks[tid] == s2.tasks[tid]
    assert s1.makespan == s2.makespan


def test_no_resource_overlap():
    # capacity 1, three independent tasks -> must be sequential
    tasks = [
        MigrationTask(task_id="A", Y_data=10, X_initial=2),
        MigrationTask(task_id="B", Y_data=10, X_initial=3),
        MigrationTask(task_id="C", Y_data=10, X_initial=1),
    ]
    st = _make_state(tasks, capacity=1)
    g = DependencyGraph.from_edges(["A", "B", "C"], [])
    sched = schedule(st, g, required_units={"A": 1, "B": 1, "C": 1})

    intervals = sorted(
        (e.start_time, e.end_time) for e in sched.tasks.values()
    )
    for (s1, e1), (s2, e2) in zip(intervals, intervals[1:]):
        assert e1 <= s2, "resource overlap detected"


def test_infeasible_capacity_raises():
    a = MigrationTask(task_id="A", Y_data=10, X_initial=1)
    st = _make_state([a], capacity=1)
    g = DependencyGraph.from_edges(["A"], [])
    with pytest.raises(ValueError):
        schedule(st, g, required_units={"A": 2})  # needs 2 but capacity=1


def test_reference_scenario_uses_correct_absolute_deadlines():
    """EDF ordering on capacity=1: verify D = Z - Y is applied.

    With Z=96:
      J1: D = 41  (most urgent)
      I1: D = 46
      G2: D = 58  (least urgent)

    Capacity=1 -> sequential start: J1 at 0, I1 at 3, G2 at 5.
    (Lengths: J1.X=3, I1.X=2, G2.X=3.)
    """
    tasks = [
        MigrationTask(task_id="G2", Y_data=38, X_initial=3),
        MigrationTask(task_id="I1", Y_data=50, X_initial=2),
        MigrationTask(task_id="J1", Y_data=55, X_initial=3),
    ]
    st = _make_state(tasks, capacity=1, Z=96.0)
    g = DependencyGraph.from_edges(["G2", "I1", "J1"], [])
    sched = schedule(st, g, required_units={"G2": 1, "I1": 1, "J1": 1})

    assert sched.tasks["J1"].start_time == 0.0
    assert sched.tasks["I1"].start_time == 3.0
    assert sched.tasks["G2"].start_time == 5.0
