# D-015 — FROZEN EXPERIMENTAL RECORD

Status: FROZEN (READY)
Outcome: Threshold Trigger Coincides with Operational Event
          → null timing advantage in this scenario.
Date: 2026-12-09
Scenario: D-010/D-012 (20 tasks, Y x2, C1 +4 at t=10, M_safe=12, CAP=2)
Measurement: simulate_execution (step=1.0) + M_final<0 over sched.tasks,
             using the SAME apply_delay_no_reschedule as D-012.
Frozen: scheduler.py, rescheduler.py. The core scheduling logic is v0.1.0; `priority_override` is an optional layer added in v0.2.0 that does not alter default EDF behavior (`priority_override=None`).

## Reconciliation with D-012 (resolved)
An earlier D-015 draft produced A metrics that differed from D-012
(D-012 A: Pressure=4752, Violation=3345; draft A: Pressure=4784,
Violation=3225). Root cause: the draft used a SIMPLIFIED local
apply_delay_no_reschedule that omitted D-012's _earliest_feasible /
_next_release_time helpers, so some descendant tasks were placed at
slightly different start times. After restoring the exact D-012
implementation, A matches D-012 exactly. B and T already matched.

Verification:
- A: Pressure=4752, Violation=3345, missed=6 (matches D-012 A)
- B: Pressure=4582, Violation=3023, missed=5 (matches D-012 B)
- T: Pressure=4582, Violation=3023, missed=5 (equals B)
- pytest: 40/40 passed (coverage 82%)

## Question
Is rescheduling at the first eligible threshold crossing (a RUNNING
task with M_i(t) < M_safe, measured AFTER the operational event) any
better than rescheduling immediately at the event?

## Threshold definition (final, adopted)
D2 gated on event_applied:
    threshold_crossed(t) := event_applied AND t >= EVENT_T
                            AND any(task.status == RUNNING
                                    AND M_i(t) < M_safe)
Pre-event crossings are NOT eligible. This gate excludes structural
negative margins (I1, J1 at t=0) that are not operational pressure.

## Result
| Metric            | A (no resched) | B (at event) | T (threshold) |
|-------------------|----------------|--------------|---------------|
| makespan          | 57             | 61           | 61            |
| scheduled_missed  | 6              | 5            | 5             |
| pressure          | 4752           | 4582         | 4582          |
| violation         | 3345           | 3023         | 3023          |
| reschedule_time   | —              | 10           | 10            |

Threshold log:
    crossing_time     = 10.0
    triggering_tasks  = ['I2']
    event_applied_at  = 10.0
    reschedule_time   = 10.0

Comparison flags:
    T_equals_B                    = True
    meaningful_result             = False
    same_operational_state_as_B   = True

## Findings (scoped)
1. Rescheduling at the event reduces pressure AND violation relative
   to A, and drops scheduled_missed from 6 to 5. (Reproduces the
   D-012 B-vs-A finding.)
2. The threshold adds NO timing advantage over responding directly at
   the event: the first eligible crossing occurs exactly at EVENT_T.
3. T equals B on all metrics, reschedule time, and the set of missed
   tasks. `meaningful_result = False` records this as a VALID NULL
   RESULT, not a failed experiment.

## Scientific conclusion
In this scenario, the threshold's first eligible crossing coincides
with the operational event. The "wait for threshold" policy therefore
has no window in which it could differ from "respond at the event".
The absence of a timing advantage is a valid negative experimental
result.

## Explicit limits
- Single scenario, single DAG (20 tasks), single event, M_safe=12,
  CAPACITY=2.
- Result does NOT generalize to "threshold rescheduling is never
  better". It only shows that in this DAG and event, the first
  eligible crossing == EVENT_T.
- No priority override tested in D-015 (B and T both use plain EDF).
- first_window metric NOT emitted.

## Files preserved
- reports/d015_threshold_rescheduling.json   (final, event-gated run)
- reports/d015_v2_D2_static.json             (diagnostic: D2 WITHOUT
                                              event gating; produced
                                              crossing_time=0 via I1/J1)
- scripts/run_d015_threshold_rescheduling.py (final script; A path uses
                                              the exact D-012
                                              apply_delay_no_reschedule;
                                              D2 gated on event_applied)
- scripts/trace_d015_t0.py                   (diagnostic trace used to
                                              establish that I1/J1 start
                                              RUNNING at t=0 in the
                                              baseline EDF schedule)

## Distinction between the two JSON records
- d015_v2_D2_static.json: threshold_definition = RUNNING_ONLY
  (no event gating). crossing_time = 0.0. T == B (waiting to EVENT_T
  because T' = max(t_cross, EVENT_T)). Kept for design history only;
  NOT the D-015 result.
- d015_threshold_rescheduling.json: threshold_definition =
  RUNNING_ONLY_EVENT_GATED. crossing_time = 10.0. This is the
  authoritative D-015 result.
