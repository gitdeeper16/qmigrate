# Q-Migrate — Experiment Reports Index (D-012 .. D-016)

Status: D-012 .. D-016 CLOSED.
Scope: scheduler/rescheduler behavior studies under v0.1.0 frozen
       scheduler.py and rescheduler.py. No reopening of closed
       experiments; open questions are independent research
       opportunities, not commitments.

Each entry below records: the experimental question, the scenario,
the core result, the freeze/result files, and the limits of
generalization.

---

## D-012 — EDF vs F2-first vs No-reschedule
- Question: With a 20-task DAG, CAPACITY=2, and a single event
  (C1 +4 at t=10), does F2-first priority override change the
  operational outcome vs plain EDF vs no-reschedule?
- Scenario: 20 tasks, Y x2, C1 +4 at t=10, CAP=2, M_safe=12.
- Core result: F2-first pulls F2 start from 45 to 33 at the cost of
  +238 cumulative pressure and +286 cumulative violation; EDF and
  No-reschedule differ from each other; the three-way comparison
  is meaningful in this scenario.
- Limits: single DAG, single event, CAP=2 only; no capacity sweep.
- Files: D-012 run log (external to this reports/ directory).

## D-013 — Multi-capacity sweep (CAP ∈ {1, 2, 3})
- Question: Does the priority effect depend on capacity?
- Scenario: same 20-task DAG as D-012, same event, CAP ∈ {1,2,3}.
- Core result:
  * CAP=1: F2/H2 structurally infeasible, J2 dependency-blocked;
    B == C on the reduced set. Priority effect not measurable.
  * CAP=2: reproduces D-012 (ΔPressure +238, ΔViolation +286,
    F2 45→33).
  * CAP=3: no measurable priority effect in this scenario
    (B == C on all metrics and on F2/H2/J2 start times).
- Limits: single DAG, single event; the CAP=3 null result is
  scenario-specific, not a general claim.
- Files: reports/d013_frozen.md, reports/d013_multi_capacity.json.

## D-015 — Threshold Rescheduling (event-gated)
- Question: Is rescheduling at the first threshold crossing
  (RUNNING task with M_i(t) < M_safe, measured after the event)
  better than rescheduling immediately at the event?
- Scenario: same 20-task DAG, CAP=2, M_safe=12, event C1 +4 at t=10.
- Threshold definition: D2 gated on event_applied. Pre-event
  crossings are NOT eligible (excludes structural negative margins
  such as I1/J1 at t=0).
- Core result:
  * A (no reschedule): pressure=4752, violation=3345, missed=6.
  * B (at event):      pressure=4582, violation=3023, missed=5.
  * T (threshold):     pressure=4582, violation=3023, missed=5,
                       crossing_time=10.0, triggering=['I2'].
  * T == B exactly. meaningful_result=False.
  * Interpretation: in this scenario, the first eligible crossing
    coincides with the event, so "wait for threshold" has no window
    in which it could differ from "respond at event". Valid null
    result, not a failure.
- Limits: single DAG, single event, M_safe=12, CAP=2. Does not
  generalize to "threshold rescheduling is never better".
- Files: reports/d015_frozen.md,
         reports/d015_threshold_rescheduling.json,
         reports/d015_v2_D2_static.json (diagnostic only, NOT the
         adopted result).

## D-016 — Scalability to 100 tasks
- Question: Does the scheduler/rescheduler handle a 100-task DAG
  without operational collapse, while keeping metrics computable
  and reproducible?
- Scenario: deterministic generator, seed=20261209, 100 tasks,
  200 edges, avg_in_degree=2, max_in_degree=5, 10 independent,
  22 two-unit / 78 one-unit, X∈[2,8], Y∈[16,120], Z=96, CAP=3,
  M_safe=12, event T050 +4 at t=10 (validity checked explicitly,
  no fallback).
- Core result:
  * Baseline, A, and B schedules: all VALID (no dependency or
    capacity violations).
  * Determinism: A and B identical across 3 repeats.
  * A: makespan=232, missed=87, pressure=708755, violation=608988.
  * B: makespan=232, missed=87, pressure=698501, violation=599742.
  * B−A: ΔPressure=−10254 (−1.45%), ΔViolation=−9246 (−1.52%),
    Δmissed=0, Δmakespan=0.
  * Wall-clock (Termux local): schedule() median 2.51 ms,
    reschedule() median 3.18 ms (~1.27×).
- Limits:
  * Single DAG, single seed, single event, CAP=3.
  * No priority override tested.
  * No claim about scalability to larger sizes (200, 500, ...).
  * The A path uses a SIMPLIFIED apply_delay_no_reschedule that is
    valid in this scenario (verified schedule_validity = True) but
    is NOT the exact D-012 helper and must not be assumed safe for
    other seeds, capacities, or event tasks. Future experiments
    relying on A-path correctness in a denser or tighter scenario
    must use the D-012 helper (with _earliest_feasible /
    _next_release_time / _verify_placement) or re-run
    schedule_validity explicitly and fail loudly.
  * Wall-clock numbers are Termux-local, not a hardware benchmark.
- Files: reports/d016_frozen.md,
         reports/d016_scalability_100.json.

---

## Provenance and derived files

### reports/d012_reference.json
This file is DERIVED from D-013 (capacity_2 case), NOT an independent
D-012 run. Its contents were transcribed verbatim from
reports/d013_multi_capacity.json at the time D-013 was frozen.
Use it only as a numeric snapshot for future comparisons; do NOT
cite it as standalone evidence that D-012 was reproduced. The
authoritative record of the D-012 match lives in
reports/d013_frozen.md and the external D-012 run log.

### reports/d015_v2_D2_static.json
Diagnostic artifact from an earlier D-015 design using threshold
definition "RUNNING_ONLY" without event gating. It produced
crossing_time=0 via I1/J1 at t=0. Kept only to document the design
iteration history. It is NOT the adopted D-015 result. The
authoritative D-015 result is
reports/d015_threshold_rescheduling.json with
threshold_definition="RUNNING_ONLY_EVENT_GATED".

---

## Chain status

| Experiment | Status    | Frozen file                    | Result file                          |
|------------|-----------|--------------------------------|--------------------------------------|
| D-012      | CLOSED    | (external run log)             | (external run log)                   |
| D-013      | CLOSED    | reports/d013_frozen.md         | reports/d013_multi_capacity.json     |
| D-015      | CLOSED    | reports/d015_frozen.md         | reports/d015_threshold_rescheduling.json |
| D-016      | CLOSED    | reports/d016_frozen.md         | reports/d016_scalability_100.json    |

Open questions (NOT commitments):
- D-016b: 50/100/200/500 size sweep for scalability.
- D-017: priority override at 100 tasks.
- Threshold rescheduling on a DAG other than D-012.
- Capacity >= 4 behavior.
- Multi-event rescheduling chains.

Any of the above would be a NEW experiment, not a reopening of
D-012..D-016.
