"""
Q-Migrate Static Scheduler v0.1

Baseline policy: Topological + EDF (Earliest Deadline First).

Rules:
- Hard precedence: a task cannot start until all predecessors complete.
- EDF among READY tasks, using absolute deadline
      D_i = Z_forecast - Y_data_i
  (lower D = higher priority).
- Tie-break by task_id (ascending, deterministic).
- Exclusive resources: one unit can be held by one task at a time.
- Determinism: identical inputs -> identical schedule.

What this scheduler does NOT do (kept for later policies):
- No use of safety_margin_pressure in ordering.
- No dynamic rescheduling.
- No partial resource sharing.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set

from .constraints import (
    DependencyGraph,
    InvalidDependencyGraph,
    ResourceAllocator,
)
from .state_model import MigrationTask, SimulationState, TaskStatus


# ============================================================
# Schedule data structures
# ============================================================

@dataclass(frozen=True)
class ScheduledTask:
    task_id: str
    start_time: float
    end_time: float
    resources: int


@dataclass
class Schedule:
    """Result of a scheduling pass (static, deterministic)."""
    tasks: Dict[str, ScheduledTask] = field(default_factory=dict)
    makespan: float = 0.0
    feasible: bool = True


# ============================================================
# Scheduler
# ============================================================

def _deadline(task: MigrationTask, Z_forecast: float) -> float:
    """Absolute migration deadline for task i: D_i = Z_forecast - Y_data_i.

    Y_data_i is the required confidentiality duration (how long the data
    must remain secret). Given the absolute quantum-arrival forecast
    Z_forecast, migration must complete before Z_forecast - Y_data_i.

    EDF priority = smaller D_i (earlier absolute deadline) first.

    Consistency:
      M_i(t) = Z_rem(t) - Y_data_i - X_remaining  (state_model.py)
      where Z_rem(t) = Z_forecast - t.
      At completion (X_remaining = 0):
      M_i,final = Z_forecast - finish - Y_data_i.
    """
    return Z_forecast - task.Y_data


def schedule(
    state: SimulationState,
    graph: DependencyGraph,
    required_units: Dict[str, int],
) -> Schedule:
    """Compute a static schedule using Topological + EDF.

    Parameters
    ----------
    state : SimulationState
        Provides tasks, Z_forecast, and resources_capacity.
    graph : DependencyGraph
        Hard precedence constraints (must be acyclic).
    required_units : Dict[str, int]
        Resources each task needs while RUNNING (exclusive).

    Returns
    -------
    Schedule
        Absolute start/end times per task, and total makespan.

    Raises
    ------
    InvalidDependencyGraph
        If the graph contains a cycle.
    KeyError
        If a task_id in graph/required_units is not in state.tasks.
    """
    # Validate inputs
    graph.validate()  # raises InvalidDependencyGraph on cycle

    task_ids = set(state.tasks.keys())
    if set(graph.predecessors.keys()) != task_ids:
        missing = task_ids ^ set(graph.predecessors.keys())
        raise KeyError(f"Graph tasks mismatch: {missing}")
    for tid, units in required_units.items():
        if tid not in task_ids:
            raise KeyError(f"required_units references unknown task: {tid}")
        if units < 0:
            raise ValueError(f"required_units[{tid}] must be non-negative")
        if units > state.resources_capacity:
            raise ValueError(
                f"task {tid} requires {units} > capacity "
                f"{state.resources_capacity}; schedule infeasible"
            )

    # Priorities: lower deadline first, then task_id ascending (deterministic)
    deadlines = {tid: _deadline(t, state.Z_forecast) for tid, t in state.tasks.items()}

    completed: Set[str] = set()
    running: Dict[str, ScheduledTask] = {}  # task_id -> scheduled entry
    schedule_out: Dict[str, ScheduledTask] = {}
    allocator = ResourceAllocator(capacity=state.resources_capacity)

    current_time = 0.0
    pending = set(task_ids)

    # Guard against infinite loops on malformed input (shouldn't occur after validate)
    safety_counter = 0
    max_iterations = 100_000

    while pending:
        safety_counter += 1
        if safety_counter > max_iterations:
            raise RuntimeError("scheduler exceeded iteration limit; check inputs")

        # 1) Start READY tasks that fit (EDF order, deterministic)
        ready = graph.ready_tasks(completed) & pending
        ready_sorted = sorted(ready, key=lambda tid: (deadlines[tid], tid))

        for tid in ready_sorted:
            units = required_units[tid]
            if allocator.can_allocate(units):
                allocator.allocate(tid, units)
                task = state.tasks[tid]
                entry = ScheduledTask(
                    task_id=tid,
                    start_time=current_time,
                    end_time=current_time + task.X_remaining,
                    resources=units,
                )
                running[tid] = entry
                schedule_out[tid] = entry
                pending.discard(tid)

        # If nothing can start now, jump to the earliest finish (or fail)
        if not running:
            # No task started; this means capacity < required for the
            # smallest ready task AND no running task to free capacity.
            if ready_sorted:
                tid = ready_sorted[0]
                raise ValueError(
                    f"Schedule infeasible: task {tid} needs "
                    f"{required_units[tid]} units > capacity "
                    f"{state.resources_capacity}"
                )
            # No ready task but pending remains -> deadlock (invalid graph)
            raise InvalidDependencyGraph(
                "No ready tasks but pending remain; graph is inconsistent."
            )

        # 2) Advance time to the earliest end among running tasks
        next_end = min(entry.end_time for entry in running.values())
        # Collect all running tasks that end at next_end simultaneously
        finished = [tid for tid, e in running.items() if e.end_time == next_end]
        for tid in finished:
            allocator.release(tid)
            completed.add(tid)
            del running[tid]

        current_time = next_end

        # 3) Mark completed tasks in a COPY of state for graph bookkeeping only.
        #    We do NOT mutate the caller's state.

    makespan = max((e.end_time for e in schedule_out.values()), default=0.0)
    return Schedule(tasks=schedule_out, makespan=makespan, feasible=True)


# ============================================================
# Schedule with pre-existing reservations
# ============================================================

from typing import Tuple


def schedule_with_reservations(
    state: SimulationState,
    graph: DependencyGraph,
    required_units: Dict[str, int],
    reservations: Dict[str, Tuple[float, float, int]],
    priority_override: Optional[Dict[str, int]] = None,
) -> Schedule:
    """Schedule tasks in `state` while honoring pre-existing reservations.

    Reservations represent resources held by tasks OUTSIDE this scheduling
    sub-problem (e.g., frozen RUNNING tasks during reschedule). They are
    immovable blocks and MUST NOT appear in state.tasks.

    Parameters
    ----------
    reservations : Dict[task_id, (start, end, units)]
        Each reservation occupies `units` capacity over [start, end).
        Resources are released at `end` exactly (half-open interval).

    Semantics
    ---------
    - The scheduler starts at `state.t` (not 0). Any task may start at any
      time >= state.t where its units fit alongside active reservations.
    - New tasks may start EARLY (before some reservations end) if enough
      capacity is available at that moment.
    - The scheduler advances time event-driven: to the earliest of
      (a) a new task's end, or (b) a reservation's end.
    - Reservations are NOT counted twice: they are excluded from
      state.tasks by contract; the caller must not duplicate them.

    Raises
    ------
    InvalidDependencyGraph, KeyError, ValueError
        Same as schedule(), plus reservations validation.
    """
    graph.validate()

    task_ids = set(state.tasks.keys())
    if set(graph.predecessors.keys()) != task_ids:
        missing = task_ids ^ set(graph.predecessors.keys())
        raise KeyError(f"Graph tasks mismatch: {missing}")

    # Reservations must not collide with schedulable tasks (avoid double-count)
    overlap_ids = task_ids & set(reservations.keys())
    if overlap_ids:
        raise ValueError(
            f"Reservations overlap schedulable tasks: {overlap_ids}. "
            "Reservations must be EXTERNAL tasks only."
        )

    # Validate reservation intervals
    for rid, (s, e, u) in reservations.items():
        if s >= e:
            raise ValueError(f"Reservation {rid}: start {s} >= end {e}")
        if u < 0:
            raise ValueError(f"Reservation {rid}: units {u} < 0")
        if u > state.resources_capacity:
            raise ValueError(
                f"Reservation {rid}: units {u} > capacity "
                f"{state.resources_capacity}"
            )

    for tid, units in required_units.items():
        if tid not in task_ids:
            raise KeyError(f"required_units references unknown task: {tid}")
        if units < 0:
            raise ValueError(f"required_units[{tid}] must be non-negative")
        if units > state.resources_capacity:
            raise ValueError(
                f"task {tid} requires {units} > capacity "
                f"{state.resources_capacity}"
            )

    deadlines = {tid: _deadline(t, state.Z_forecast)
                 for tid, t in state.tasks.items()}

    completed: Set[str] = set()
    running: Dict[str, ScheduledTask] = {}
    schedule_out: Dict[str, ScheduledTask] = {}
    # active reservations: rid -> (start, end, units)
    active_res: Dict[str, Tuple[float, float, int]] = {}

    current_time = state.t
    pending = set(task_ids)

    def used_capacity_at(t: float) -> int:
        used = 0
        for rid, (s, e, u) in reservations.items():
            if s <= t < e:
                used += u
        for e in running.values():
            if e.start_time <= t < e.end_time:
                used += e.resources
        return used

    def can_fit_at(t: float, units: int) -> bool:
        """Can a task with `units` start at t and run for at least 0 time?

        It can start at t iff, at t, the used capacity + units <= C.
        We do NOT require it to fit for its whole duration; the scheduler
        will re-check capacity at future events.
        """
        return used_capacity_at(t) + units <= state.resources_capacity

    # Precompute events: every reservation end is an event.
    res_end_events = sorted({e for (_, e, _) in reservations.values()})

    safety_counter = 0
    max_iterations = 100_000

    while pending:
        safety_counter += 1
        if safety_counter > max_iterations:
            raise RuntimeError("scheduler exceeded iteration limit")

        # 1) Try to start READY tasks (EDF order) at current_time
        ready = graph.ready_tasks(completed) & pending
        def _scheduling_key(tid: str):
            if priority_override and tid in priority_override:
                return (0, priority_override[tid], deadlines[tid], tid)
            return (1, deadlines[tid], tid)

        ready_sorted = sorted(ready, key=_scheduling_key)

        started_any = False
        for tid in ready_sorted:
            units = required_units[tid]
            if can_fit_at(current_time, units):
                task = state.tasks[tid]
                entry = ScheduledTask(
                    task_id=tid,
                    start_time=current_time,
                    end_time=current_time + task.X_remaining,
                    resources=units,
                )
                running[tid] = entry
                schedule_out[tid] = entry
                pending.discard(tid)
                started_any = True

        # 2) Determine the next event time:
        #    earliest of (a) any running task end, (b) any future reservation end
        candidate_times = []
        if running:
            candidate_times.append(min(e.end_time for e in running.values()))
        for e in res_end_events:
            if e > current_time:
                candidate_times.append(e)

        if not candidate_times:
            # No running task, no future reservation -> must be a deadlock
            if pending:
                raise InvalidDependencyGraph(
                    "No events available but pending tasks remain; "
                    "graph or resource configuration is inconsistent."
                )
            break

        next_time = min(candidate_times)

        # 3) Complete running tasks whose end_time == next_time
        finished = [tid for tid, e in running.items()
                    if e.end_time == next_time]
        for tid in finished:
            completed.add(tid)
            del running[tid]

        # 4) If nothing started and next_time == current_time (no progress),
        #    we still advance to next_time (which must be > current_time
        #    in normal cases; guard against infinite loop).
        if not started_any and next_time == current_time:
            # No progress at this time step; there are no future events
            # to advance to, but pending remain -> infeasible.
            if pending:
                # Find the smallest task that could theoretically fit
                # to give a useful error message.
                smallest = min(
                    (required_units[tid] for tid in ready_sorted),
                    default=None,
                )
                raise ValueError(
                    f"Infeasible: no task can fit at t={current_time} "
                    f"(used={used_capacity_at(current_time)}/"
                    f"{state.resources_capacity}); "
                    f"smallest ready task needs {smallest} units."
                )

        current_time = next_time

    makespan = max((e.end_time for e in schedule_out.values()),
                   default=current_time)
    return Schedule(tasks=schedule_out, makespan=makespan, feasible=True)
