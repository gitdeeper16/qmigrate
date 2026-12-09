
## [v0.1.0] — 2026-12-07

### Added
- Q-Migrate state model (state_model.py): Z_forecast as absolute date,
  safety_margin_pressure vs feasibility_violation as separate indicators.
- Static scheduler (scheduler.py): Topological + EDF with hard
  precedence, exclusive resources, deterministic tie-break.
- schedule_with_reservations(): EDF over a sub-problem with fixed
  reservations from frozen RUNNING tasks.
- Rescheduler (rescheduler.py): freezes RUNNING tasks as reservations,
  reschedules PENDING/READY from X_remaining.
- Stability metrics (stability.py): S_order, S_absolute, D_start as
  three independent indicators.
- Five event experiments: D-006-R, D-007, D-008, D-009, D-010.
- Full documentation in docs/decisions/.

### Fixed during campaign
- D-006-fix: apply_delay_no_reschedule respects DAG and capacity, no
  longer pushes independent tasks.
- D-007-fix: rescheduler uses X_remaining (not X_initial) so delays
  are not silently erased.
- D-010-fix: _prepare_schedule_state uses max(t, start_time) so
  remaining duration is computed from current time, not start_time.

### Frozen
Results are frozen for manuscript preparation. No further
experimental runs in v0.1. See D-011 in docs/decisions/log.md.

### Status
EXPERIMENTALLY COMPLETE.
