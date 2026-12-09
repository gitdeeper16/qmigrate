"""
Q-Migrate State Model v0.1

Temporal and Operational State Model for migration scheduling.

Design principles:
1. Z_forecast is an ABSOLUTE DATE (not a remaining time).
   Time passage does NOT change it; only new-information events do.
2. Two independent indicators are tracked separately:
   - safety_margin_pressure: early warning (margin below safe threshold).
   - feasibility_violation:  actual missed deadline (margin negative).
3. advance_time() is a UNIFIED step: advances time, decrements
   X_remaining for RUNNING tasks, completes finished tasks, and
   accumulates both indicators. No separate accumulation call.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Dict, List, Optional


# ============================================================
# Policy constants (subject to sensitivity testing)
# ============================================================

DEFAULT_M_SAFE_MONTHS: float = 12.0
"""Default safety margin threshold (months). Experimental v0.1 value,
not a scientific or universal security claim. To be tested at 6/12/18."""


# ============================================================
# Enums and core entities
# ============================================================

class TaskStatus(enum.Enum):
    PENDING = "PENDING"
    READY = "READY"
    RUNNING = "RUNNING"
    BLOCKED = "BLOCKED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


@dataclass
class MigrationTask:
    """A single migration task.

    Y_data:       Remaining data shelf-life (months).
    X_initial:    Initial migration-duration estimate (months).
    X_remaining:  Remaining duration (months). Decreases while RUNNING,
                  increases on operational delays.
    """
    task_id: str
    Y_data: float
    X_initial: float
    X_remaining: float = field(init=False)

    status: TaskStatus = TaskStatus.PENDING

    # Accumulated indicators (unit: months^2)
    pressure_cum: float = 0.0
    violation_cum: float = 0.0

    def __post_init__(self) -> None:
        self.X_remaining = self.X_initial


@dataclass
class NewInformationEvent:
    """Cognitive event that shifts the absolute CRQC forecast."""
    delta_Z_forecast: float  # months (negative = earlier arrival)


@dataclass
class OperationalEvent:
    """Operational event affecting execution (delay, failure, etc.)."""
    task_id: str
    extra_X_months: float = 0.0
    new_status: Optional[TaskStatus] = None


# ============================================================
# Simulation state
# ============================================================

class SimulationState:
    """State of the migration system at time t."""

    def __init__(
        self,
        t: float,
        Z_forecast: float,
        tasks: List[MigrationTask],
        resources_capacity: int,
        M_safe: float = DEFAULT_M_SAFE_MONTHS,
    ) -> None:
        self.t = t
        self.Z_forecast = Z_forecast
        self.tasks: Dict[str, MigrationTask] = {task.task_id: task for task in tasks}
        self.resources_capacity = resources_capacity
        self.resources_in_use = 0
        self.M_safe = M_safe

    # ---------- Derived properties ----------

    @property
    def Z_rem(self) -> float:
        """Remaining time until Z_forecast. Derived, not independent."""
        return self.Z_forecast - self.t

    # ---------- Instantaneous indicators ----------

    def margin(self, task: MigrationTask) -> float:
        """Feasibility margin M_i(t) = Z_rem - Y_data - X_remaining."""
        return self.Z_rem - task.Y_data - task.X_remaining

    def safety_margin_pressure(self, task: MigrationTask) -> float:
        """P_i(t) = max(0, M_safe - M_i(t)). Early warning."""
        if task.status == TaskStatus.COMPLETED:
            return 0.0
        return max(0.0, self.M_safe - self.margin(task))

    def feasibility_violation(self, task: MigrationTask) -> float:
        """V_i(t) = max(0, -M_i(t)). Actual missed deadline."""
        if task.status == TaskStatus.COMPLETED:
            return 0.0
        return max(0.0, -self.margin(task))

    def all_pressures(self) -> Dict[str, float]:
        return {tid: self.safety_margin_pressure(t) for tid, t in self.tasks.items()}

    def all_violations(self) -> Dict[str, float]:
        return {tid: self.feasibility_violation(t) for tid, t in self.tasks.items()}

    # ---------- Events ----------

    def apply_new_information(self, event: NewInformationEvent) -> None:
        """Apply a new-information event. Time passage alone never does this."""
        self.Z_forecast += event.delta_Z_forecast

    def apply_operational_event(self, event: OperationalEvent) -> None:
        """Apply an operational event to a task."""
        task = self.tasks.get(event.task_id)
        if task is None:
            raise KeyError(f"Unknown task: {event.task_id}")
        if event.extra_X_months:
            task.X_remaining += event.extra_X_months
        if event.new_status is not None:
            task.status = event.new_status

    # ---------- Unified time step ----------

    def advance_time(self, dt: float) -> None:
        """Advance time by dt in a unified manner.

        Steps:
        1. Accumulate both indicators over dt (per active task).
        2. Decrement X_remaining for RUNNING tasks.
        3. Mark tasks with X_remaining <= 0 as COMPLETED.
        4. Advance t.
        """
        if dt < 0:
            raise ValueError("dt must be non-negative")

        # 1) Accumulate indicators
        for task in self.tasks.values():
            if task.status == TaskStatus.COMPLETED:
                continue
            task.pressure_cum  += self.safety_margin_pressure(task) * dt
            task.violation_cum += self.feasibility_violation(task) * dt

        # 2) Decrement and possibly complete RUNNING tasks
        for task in self.tasks.values():
            if task.status == TaskStatus.RUNNING:
                task.X_remaining = max(0.0, task.X_remaining - dt)
                if task.X_remaining <= 0.0:
                    task.status = TaskStatus.COMPLETED

        # 3) Advance time
        self.t += dt
