
## [Unreleased]

### Added
- `priority_override` optional layer in `scheduler.py` and
  `rescheduler.py` (v0.2.0). It does not modify EDF's default behavior
  (`priority_override=None`), deadlines, Y_data, margin, pressure, or
  violation. See `docs/decisions/log_v0.2.0.md`.
- `scripts/run_d012_f2_first.py`, `scripts/run_d013_multi_capacity.py`,
  `scripts/run_d015_threshold_rescheduling.py`,
  `scripts/trace_d015_t0.py`, `scripts/run_d016_scalability_100.py`,
  `scripts/trace_f2_d012.py`.
- `docs/v0.2.0_scope_closure.md`, `docs/decisions/log_v0.2.0.md`.
- `reports/` index and result files for D-013, D-015, D-016.

### Experimental series D-012 .. D-016 (CLOSED)
- D-012 (EDF vs F2-first @ CAP=2, 20 tasks): frozen baseline.
- D-013 (multi-capacity CAP ∈ {1,2,3}): priority effect is
  capacity-dependent in this DAG; no measurable effect at CAP=3.
- D-015 (event-gated threshold rescheduling): first eligible
  threshold crossing coincides with the event; T == B; null
  timing advantage (valid negative result).
- D-016 (scalability to 100 tasks): valid schedules, deterministic;
  EDF reschedule reduces cumulative pressure/violation by ~1.5%
  without changing missed/makespan.
- See reports/README.md for per-experiment scope, results, and
  generalization limits. No reopening of D-012..D-016.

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
