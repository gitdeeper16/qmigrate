import pytest
from src.qmigrate.state_model import (
    SimulationState, MigrationTask, TaskStatus,
    NewInformationEvent, OperationalEvent,
)


def test_time_passage_does_not_change_Z_forecast():
    """Time passage must not change the absolute Z_forecast."""
    task = MigrationTask(task_id="A", Y_data=60, X_initial=12)
    task.status = TaskStatus.RUNNING
    state = SimulationState(t=0, Z_forecast=96, tasks=[task], resources_capacity=1)

    initial_Z = state.Z_forecast
    state.advance_time(6)

    assert state.Z_forecast == initial_Z
    assert state.Z_rem == 90


def test_new_information_event_changes_pressure():
    """A new-information event shifts Z_forecast and raises pressure."""
    task = MigrationTask(task_id="A", Y_data=60, X_initial=12)
    task.status = TaskStatus.RUNNING
    state = SimulationState(t=0, Z_forecast=96, tasks=[task], resources_capacity=1,
                            M_safe=12)

    # margin = 96 - 60 - 12 = 24 ; pressure = max(0, 12 - 24) = 0
    assert state.safety_margin_pressure(task) == 0.0
    assert state.feasibility_violation(task) == 0.0

    # Shift forecast 24 months earlier: margin = 0
    state.apply_new_information(NewInformationEvent(delta_Z_forecast=-24))

    # margin = 72 - 60 - 12 = 0 ; pressure = 12 ; violation = 0
    assert state.safety_margin_pressure(task) == 12.0
    assert state.feasibility_violation(task) == 0.0


def test_task_completion_stops_indicators():
    """Completed tasks contribute zero to both indicators."""
    task = MigrationTask(task_id="A", Y_data=60, X_initial=6)
    task.status = TaskStatus.RUNNING
    state = SimulationState(t=0, Z_forecast=60, tasks=[task], resources_capacity=1,
                            M_safe=12)

    # margin = 60 - 60 - 6 = -6 ; pressure = 18 ; violation = 6
    assert state.safety_margin_pressure(task) == 18.0
    assert state.feasibility_violation(task) == 6.0

    state.advance_time(6)  # task completes

    assert task.status == TaskStatus.COMPLETED
    assert state.safety_margin_pressure(task) == 0.0
    assert state.feasibility_violation(task) == 0.0


def test_operational_delay_raises_pressure_before_violation():
    """A 6-month delay pushes a +6 margin to 0.

    Expected (per design decision):
    - Initial margin = 6, pressure = 6, violation = 0.
    - After 6-month delay: margin = 0, pressure = 12, violation = 0.
    """
    task = MigrationTask(task_id="A", Y_data=60, X_initial=6)
    task.status = TaskStatus.RUNNING
    state = SimulationState(t=0, Z_forecast=72, tasks=[task], resources_capacity=1,
                            M_safe=12)

    # margin = 72 - 60 - 6 = 6 ; pressure = 6 ; violation = 0
    assert state.margin(task) == 6.0
    assert state.safety_margin_pressure(task) == 6.0
    assert state.feasibility_violation(task) == 0.0

    state.apply_operational_event(OperationalEvent(task_id="A", extra_X_months=6))

    # margin = 72 - 60 - 12 = 0 ; pressure = 12 ; violation = 0
    assert state.margin(task) == 0.0
    assert state.safety_margin_pressure(task) == 12.0
    assert state.feasibility_violation(task) == 0.0


def test_violation_appears_only_when_margin_negative():
    """Violation > 0 only when remaining time is insufficient."""
    task = MigrationTask(task_id="A", Y_data=60, X_initial=6)
    task.status = TaskStatus.RUNNING
    state = SimulationState(t=0, Z_forecast=60, tasks=[task], resources_capacity=1,
                            M_safe=12)

    # margin = 60 - 60 - 6 = -6 ; pressure = 18 ; violation = 6
    assert state.safety_margin_pressure(task) == 18.0
    assert state.feasibility_violation(task) == 6.0


def test_advance_time_accumulates_both_indicators():
    """advance_time integrates both indicators across the interval."""
    task = MigrationTask(task_id="A", Y_data=60, X_initial=6)
    task.status = TaskStatus.RUNNING
    state = SimulationState(t=0, Z_forecast=60, tasks=[task], resources_capacity=1,
                            M_safe=12)

    # At t=0: margin=-6, pressure=18, violation=6.
    # After 3 months of RUNNING: X_remaining=3, Z_rem=57,
    # margin = 57 - 60 - 3 = -6 (unchanged); indicators integrate over 3 months.
    state.advance_time(3)

    assert task.pressure_cum  == pytest.approx(18.0 * 3)  # 54
    assert task.violation_cum == pytest.approx(6.0  * 3)  # 18
