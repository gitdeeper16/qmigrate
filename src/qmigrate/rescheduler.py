"""
Q-Migrate Rescheduler v0.1

Policy (approved decision):
- COMPLETED tasks: NOT rescheduled.
- PENDING / READY tasks: rescheduled from scratch (X_initial / X_remaining).
- RUNNING tasks: FROZEN by default. Keep X_remaining as-is.
- RUNNING tasks: may be interrupted ONLY if emergency logic explicitly
  decides so. In v0.1, NO threshold is enabled. We RECORD emergency
  state but do NOT interrupt.

Output: a new Schedule for PENDING/READY tasks, keeping RUNNING tasks
at their current positions. Completed tasks are dropped from the output.

Also produces an EmergencyReport snapshot capturing the state of every
RUNNING task at the event time (for later threshold design).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .constraints import DependencyGraph
from .scheduler import (
    Schedule, ScheduledTask, schedule_with_reservations,
)
from .state_model import MigrationTask, SimulationState, TaskStatus


# ============================================================
# Emergency state snapshot (recorded, not acted upon in v0.1)
# ============================================================

@dataclass(frozen=True)
class RunningTaskSnapshot:
    task_id: str
    x_remaining: float
    margin_before: float       # M_i(t) before the event
    margin_after: float        # M_i(t) after the event (new Z_forecast)
    becomes_infeasible: bool   # margin_after < 0


@dataclass
class EmergencyReport:
    event_time: float
    running: List[RunningTaskSnapshot] = field(default_factory=list)
    would_benefit_from_interrupt: Optional[bool] = None  # left None in v0.1


# ============================================================
# Result bundle
# ============================================================

@dataclass
class RescheduleResult:
    schedule: Schedule
    emergency: EmergencyReport
    frozen_tasks: Dict[str, ScheduledTask]  # RUNNING tasks, fixed positions
    rescheduled_tasks: Dict[str, ScheduledTask]  # PENDING/READY, freshly scheduled


# ============================================================
# Rescheduler
# ============================================================

def reschedule(
    state: SimulationState,
    graph: DependencyGraph,
    required_units: Dict[str, int],
    priority_override: Optional[Dict[str, int]] = None,
) -> RescheduleResult:
    """Reschedule under the approved v0.1 policy.

    The caller must have already applied the event (e.g.,
    state.apply_new_information) so that state.Z_forecast is current.

    Reservations are built from RUNNING tasks: each holds its units
    over [t_now, t_now + X_remaining).
    """
    t_now = state.t

    # --- 1) Snapshot RUNNING tasks and build reservations ---
    running_snapshots: List[RunningTaskSnapshot] = []
    frozen: Dict[str, ScheduledTask] = {}
    reservations: Dict[str, Tuple[float, float, int]] = {}

    for tid, task in state.tasks.items():
        if task.status != TaskStatus.RUNNING:
            continue
        units = required_units.get(tid, 1)
        M_now = state.margin(task)
        snapshot = RunningTaskSnapshot(
            task_id=tid,
            x_remaining=task.X_remaining,
            margin_before=M_now,
            margin_after=M_now,
            becomes_infeasible=M_now < 0,
        )
        running_snapshots.append(snapshot)
        end = t_now + task.X_remaining
        frozen[tid] = ScheduledTask(
            task_id=tid, start_time=t_now, end_time=end, resources=units,
        )
        reservations[tid] = (t_now, end, units)

    emergency = EmergencyReport(event_time=t_now, running=running_snapshots)

    # --- 2) Identify reschedulable tasks ---
    reschedulable_ids = {
        tid for tid, t in state.tasks.items()
        if t.status in (TaskStatus.PENDING, TaskStatus.READY)
    }

    if not reschedulable_ids:
        merged = dict(frozen)
        return RescheduleResult(
            schedule=Schedule(
                tasks=merged,
                makespan=max((e.end_time for e in merged.values()),
                             default=t_now),
                feasible=True,
            ),
            emergency=emergency,
            frozen_tasks=frozen,
            rescheduled_tasks={},
        )

    # --- 3) Build sub-problem (PENDING/READY only) ---
    pruned_preds: Dict[str, set] = {}
    for tid in reschedulable_ids:
        preds = graph.predecessors.get(tid, set())
        pruned_preds[tid] = preds & reschedulable_ids

    sub_graph = DependencyGraph.from_edges(
        task_ids=reschedulable_ids,
        edges=[(p, s) for s in reschedulable_ids
               for p in pruned_preds[s]],
    )

    sub_tasks: List[MigrationTask] = []
    for tid in reschedulable_ids:
        orig = state.tasks[tid]
        # Use X_remaining (post-event actual duration), NOT X_initial.
        # Rationale: X_initial is the ORIGINAL estimate. If an operational
        # event (delay) has increased X_remaining, rescheduling MUST respect
        # that new duration. Otherwise we silently erase the event.
        new_task = MigrationTask(
            task_id=tid,
            Y_data=orig.Y_data,
            X_initial=orig.X_remaining,  # effective duration for reschedule
        )
        new_task.status = TaskStatus.PENDING
        sub_tasks.append(new_task)

    sub_state = SimulationState(
        t=t_now, Z_forecast=state.Z_forecast, tasks=sub_tasks,
        resources_capacity=state.resources_capacity, M_safe=state.M_safe,
    )
    sub_required = {tid: required_units[tid] for tid in reschedulable_ids}

    # --- 4) Schedule with reservations from frozen RUNNING tasks ---
    sub_schedule = schedule_with_reservations(
        sub_state, sub_graph, required_units=sub_required,
        reservations=reservations,
        priority_override=priority_override,
    )

    # schedule_with_reservations already returns absolute times (it starts
    # at state.t), so no offset needed.
    rescheduled = dict(sub_schedule.tasks)

    merged = dict(frozen)
    merged.update(rescheduled)
    makespan = max((e.end_time for e in merged.values()), default=t_now)

    return RescheduleResult(
        schedule=Schedule(tasks=merged, makespan=makespan, feasible=True),
        emergency=emergency,
        frozen_tasks=frozen,
        rescheduled_tasks=rescheduled,
    )
