import pytest
from src.qmigrate.scheduler import Schedule, ScheduledTask
from src.qmigrate.stability import compare_schedules, START_TIME_TOLERANCE


def _mk(tasks):
    """tasks: list of (id, start, end, res)."""
    d = {}
    for tid, s, e, r in tasks:
        d[tid] = ScheduledTask(task_id=tid, start_time=s, end_time=e, resources=r)
    makespan = max((e for _, _, e, _ in tasks), default=0.0)
    return Schedule(tasks=d, makespan=makespan, feasible=True)


# ---------------------------------------------------------------
# Case 1: identical schedules -> everything stable
# ---------------------------------------------------------------
def test_identical_schedules_all_stable():
    s1 = _mk([("A", 0, 2, 1), ("B", 2, 5, 1), ("C", 5, 7, 1)])
    s2 = _mk([("A", 0, 2, 1), ("B", 2, 5, 1), ("C", 5, 7, 1)])
    r = compare_schedules(s1, s2)
    assert r.n_comparable == 3
    assert r.n_reordered == 0
    assert r.n_changed_start == 0
    assert r.s_order == 1.0
    assert r.s_absolute == 1.0
    assert r.d_start == 0.0


# ---------------------------------------------------------------
# Case 2: order preserved, schedule slid by +4 months
# (the actual A vs B result)
# ---------------------------------------------------------------
def test_order_preserved_schedule_slid():
    s1 = _mk([("A", 12, 18, 1), ("B", 18, 22, 1), ("C", 22, 29, 1)])
    s2 = _mk([("A", 12, 18, 1), ("B", 14, 18, 1), ("C", 18, 25, 1)])
    r = compare_schedules(s1, s2)
    assert r.n_comparable == 3
    assert r.n_reordered == 0          # order: A, B, C in both
    assert r.n_changed_start == 2      # B and C slid; A did not
    assert r.s_order == 1.0
    assert r.s_absolute == pytest.approx(1.0 - 2 / 3)
    assert r.d_start == pytest.approx((0 + 4 + 4) / 3)


# ---------------------------------------------------------------
# Case 3: order changed (tasks swapped positions)
# ---------------------------------------------------------------
def test_order_changed():
    s1 = _mk([("A", 0, 2, 1), ("B", 2, 5, 1)])
    s2 = _mk([("A", 3, 5, 1), ("B", 0, 3, 1)])  # B now first
    r = compare_schedules(s1, s2)
    assert r.n_comparable == 2
    assert r.n_reordered == 2          # both ranks changed
    assert r.s_order == 0.0
    # Both start times changed too
    assert r.n_changed_start == 2
    assert r.s_absolute == 0.0
    assert r.d_start == pytest.approx((3 + 2) / 2)


# ---------------------------------------------------------------
# Case 4: partial reorder (one task moves)
# ---------------------------------------------------------------
def test_partial_reorder():
    s1 = _mk([("A", 0, 2, 1), ("B", 2, 4, 1), ("C", 4, 6, 1)])
    s2 = _mk([("A", 0, 2, 1), ("C", 2, 4, 1), ("B", 4, 6, 1)])
    r = compare_schedules(s1, s2)
    assert r.n_comparable == 3
    assert r.n_reordered == 2          # B and C swapped
    assert r.s_order == pytest.approx(1.0 - 2 / 3)
    assert r.n_changed_start == 2      # B and C changed; A did not
    assert r.d_start == pytest.approx((0 + 2 + 2) / 3)


# ---------------------------------------------------------------
# Case 5: floating-point noise below tolerance -> treated as stable
# ---------------------------------------------------------------
def test_float_noise_below_tolerance_is_stable():
    eps = START_TIME_TOLERANCE / 10.0
    s1 = _mk([("A", 1.0, 3.0, 1)])
    s2 = _mk([("A", 1.0 + eps, 3.0 + eps, 1)])
    r = compare_schedules(s1, s2)
    assert r.n_changed_start == 0
    assert r.s_absolute == 1.0


# ---------------------------------------------------------------
# Case 6: empty comparison
# ---------------------------------------------------------------
def test_empty_schedules():
    s1 = _mk([])
    s2 = _mk([])
    r = compare_schedules(s1, s2)
    assert r.n_comparable == 0
    assert r.s_order == 1.0
    assert r.s_absolute == 1.0
    assert r.d_start == 0.0
