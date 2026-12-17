# Q-Migrate v0.1 — Experimental Summary

Date: v0.1
Status: Frozen for manuscript preparation

## Scope
Five experiments were run on the same 20-task reference DAG with
3 or 2 resources and a single event (C1 +4 at t=10). Two corrections
were applied during the campaign and are documented in D-006-fix,
D-007-fix, and D-010-fix. All results below use the corrected paths.

## Experiments

### D-006-R — C1 delay, Y original, CAPACITY=3
| Metric      | A    | B    | Delta |
|-------------|------|------|-------|
| Makespan    | 43   | 43   | 0     |
| Tasks missed| 1/20 | 1/20 | 0     |
| Pressure    | 323  | 323  | 0     |
| Violation   | 77   | 77   | 0     |
- Result: B = A. Neutrality.

### D-007 — B1 delay, Y original, CAPACITY=3
| Metric      | A    | B    | Delta |
|-------------|------|------|-------|
| Makespan    | 42   | 42   | 0     |
| Tasks missed| 1/20 | 1/20 | 0     |
| Pressure    | 297  | 297  | 0     |
| Violation   | 63   | 63   | 0     |
- Result: B = A. Neutrality on non-critical event.

### D-008 — C1 delay + Z-10, Y original, CAPACITY=3
| Metric      | A    | B    | Delta |
|-------------|------|------|-------|
| Makespan    | 43   | 43   | 0     |
| Tasks missed| 1/20 | 1/20 | 0     |
| Pressure    | 630  | 630  | 0     |
| Violation   | 249  | 249  | 0     |
- Result: B = A. Neutrality under combined cognitive+operational event.

### D-009 — C1 delay, Y x2, CAPACITY=3
| Metric      | A    | B    | Delta |
|-------------|------|------|-------|
| Makespan    | 43   | 43   | 0     |
| Tasks missed| 6/20 | 6/20 | 0     |
| Pressure    | 3478 | 3478 | 0     |
| Violation   | 2518 | 2518 | 0     |
- Result: B = A. Neutrality under tight deadlines.

### D-010 — C1 delay, Y x2, CAPACITY=2
| Metric      | A    | B    | Delta |
|-------------|------|------|-------|
| Makespan    | 61   | 61   | 0     |
| Tasks missed| 6/20 | 7/20 | +1    |
| Pressure    | 4752 | 4582 | -170  |
| Violation   | 3345 | 3023 | -322  |
- Result: B ≠ A. Tradeoff: lower cumulative harm, but one extra
  missed task (F2). Delay operationally explained by the absence of
  a two-unit resource window; EDF's independent contribution remains
  unisolated.

## Cross-cutting observations

1. **With CAPACITY=3**, dynamic rescheduling is neutral across four
   event configurations (critical, non-critical, combined, stress).
   The baseline schedule (EDF + physical repair) is already
   near-optimal for this 20-task benchmark.

2. **With CAPACITY=2**, dynamic rescheduling becomes active, but
   produces a tradeoff rather than an improvement.

3. **Measurement corrections** (documented separately) revealed that
   earlier apparent improvements (D-006, D-009 intermediate) were
   artifacts of A-path construction or integration step size.

## What this supports

- EDF + physical repair is a strong baseline for this scale.
- Dynamic rescheduling is not a universal improvement; it can
  redistribute harm rather than eliminate it.
- Resource scarcity is the key driver that activates rescheduling
  in this benchmark.

## What remains open

- Whether a different ordering (e.g., deferring B1 + C1 to open a
  2-unit window for F2) would reduce missed tasks. Not tested;
  modifying EDF is deferred.
- Behaviour at larger scales (100+ tasks, more varied DAGs).
- Whether a threshold-based reschedule trigger (rather than full
  re-solve) would produce different tradeoffs.

## Status
Results frozen for manuscript preparation. All experiments
reproducible from scripts/run_event_*.py and
scripts/run_d010_resource_scarcity.py.
