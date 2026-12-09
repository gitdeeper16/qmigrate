"""
Q-Migrate Stability Metrics v0.1

THREE SEPARATE metrics (never merged):

1. S_order = 1 - (N_reordered / N_comparable)
   - Measures whether RELATIVE ORDERING changed.
   - A task is "reordered" if its rank by start_time changed.

2. S_absolute = 1 - (N_changed_start / N_comparable)
   - Measures whether ABSOLUTE start times changed.
   - A task "changed start" if |start_new - start_old| > TOL.
   - TOL avoids floating-point noise.

3. D_start = mean(|start_new - start_old|)
   - Measures MAGNITUDE of the shift.

All three computed over COMPARABLE tasks only:
- Present in both schedules.
- Not COMPLETED (caller excludes them).

Interpretation:
- S_order = 1.0 and S_absolute < 1.0  -> order preserved, schedule slid.
- S_order < 1.0                        -> order changed (implies S_absolute < 1.0).
- All = 1.0 / 0.0                      -> no change at all.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

from .scheduler import Schedule


# Numerical tolerance for "start time changed" (months).
# 1e-6 is far below any meaningful scheduling granularity but safely
# above IEEE-754 float noise from arithmetic like 0.1 + 0.2.
START_TIME_TOLERANCE: float = 1e-6


@dataclass(frozen=True)
class StabilityReport:
    # Raw counts
    n_comparable: int
    n_reordered: int
    n_changed_start: int

    # Ratios (informative; not "stability" per se)
    changed_start_ratio: float   # N_changed_start / N_comparable

    # Stability metrics
    s_order: float               # 1 = order preserved; 0 = all reordered
    s_absolute: float            # 1 = all start times preserved; 0 = none
    d_start: float               # mean absolute start-time shift (months)


def _comparable_ids(old: Schedule, new: Schedule) -> set:
    return set(old.tasks) & set(new.tasks)


def _order_of(schedule: Schedule, ids: set) -> Dict[str, int]:
    """Rank by (start_time, task_id) for determinism."""
    sorted_entries = sorted(
        (schedule.tasks[tid] for tid in ids),
        key=lambda e: (e.start_time, e.task_id),
    )
    return {e.task_id: rank for rank, e in enumerate(sorted_entries)}


def compare_schedules(old: Schedule, new: Schedule) -> StabilityReport:
    """Compute S_order, S_absolute, D_start between two schedules."""
    comparable = _comparable_ids(old, new)
    n = len(comparable)
    if n == 0:
        return StabilityReport(
            n_comparable=0, n_reordered=0, n_changed_start=0,
            changed_start_ratio=0.0,
            s_order=1.0, s_absolute=1.0, d_start=0.0,
        )

    # --- S_order: rank change ---
    old_rank = _order_of(old, comparable)
    new_rank = _order_of(new, comparable)
    n_reordered = sum(
        1 for tid in comparable if old_rank[tid] != new_rank[tid]
    )
    s_order = 1.0 - (n_reordered / n)

    # --- S_absolute: any start-time change beyond tolerance ---
    n_changed_start = 0
    total_shift = 0.0
    for tid in comparable:
        delta = abs(new.tasks[tid].start_time - old.tasks[tid].start_time)
        total_shift += delta
        if delta > START_TIME_TOLERANCE:
            n_changed_start += 1
    s_absolute = 1.0 - (n_changed_start / n)
    changed_start_ratio = n_changed_start / n
    d_start = total_shift / n

    return StabilityReport(
        n_comparable=n,
        n_reordered=n_reordered,
        n_changed_start=n_changed_start,
        changed_start_ratio=changed_start_ratio,
        s_order=s_order,
        s_absolute=s_absolute,
        d_start=d_start,
    )
