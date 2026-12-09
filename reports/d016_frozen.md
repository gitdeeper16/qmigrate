# D-016 — FROZEN EXPERIMENTAL RECORD

Status: EXPERIMENTALLY COMPLETE
Date: 2026-12-09
Scenario: generated DAG, 100 tasks, seed=20261209, CAPACITY=3, Z=96,
          M_safe=12, single event at t=10 (T050 +4), no priority override.
Frozen: scheduler.py, rescheduler.py. The core scheduling logic is v0.1.0; `priority_override` is an optional layer added in v0.2.0 that does not alter default EDF behavior (`priority_override=None`).

## Purpose
Scalability experiment: verify that the scheduler and rescheduler
handle a 100-task DAG without operational collapse, produce valid
schedules, preserve determinism, and keep operational metrics
computable. NOT a reopening of the EDF/F2-first study (D-012 / D-013).

## DAG (deterministic)
- Generator: random.Random(20261209), no other entropy source.
- n_tasks         = 100 (T001..T100)
- n_edges         = 200
- avg_in_degree   = 2.00
- max_in_degree   = 5
- n_independent   = 10
- n_two_unit      = 22   (target 25%, realized 22%)
- n_one_unit      = 78
- X range         = [2, 8]
- Y range         = [16, 120]
- Z               = 96
- CAPACITY        = 3
- M_safe          = 12

Note on 22 vs 25%: per-task Bernoulli(p=0.25) over 100 draws. The
realized split is 22/78. This is inherent to the generator as
specified and is recorded here as part of the experiment description;
it is not a defect.

## Event
- Event task      = T050
- Event time      = 10
- Delay           = +4 (X_remaining += 4)
- Validity check  = EXPLICIT, halts on INVALID, no fallback.
- In baseline     : start=91, end=98, resources=1
- At t=10         : PENDING, X_remaining=7
- Result          : VALID

## Validity & determinism
| Check                         | Result       |
|-------------------------------|--------------|
| Baseline schedule validity    | valid=True   |
| A schedule validity (100/100) | valid=True   |
| B schedule validity (100/100) | valid=True   |
| Dependency violations (A,B)   | none         |
| Capacity violations (A,B)     | none         |
| Determinism A (3 repeats)     | identical    |
| Determinism B (3 repeats)     | identical    |
| Full test suite               | 40 passed    |
| Coverage                      | 82%          |

## Operational results
| Metric    | A (no reschedule) | B (EDF at event) | B - A      |
|-----------|-------------------|------------------|------------|
| makespan  | 232               | 232              | 0          |
| missed    | 87                | 87               | 0          |
| pressure  | 708,755           | 698,501          | -10,254    |
| violation | 608,988           | 599,742          | -9,246     |

B reduced cumulative pressure by 1.45% and cumulative violation by
1.52% relative to A, WITHOUT changing scheduled_missed or makespan.

## Wall-clock (isolated from simulation)
| Call          | median    | min       | max       | repeats |
|---------------|-----------|-----------|-----------|---------|
| schedule()    | 2.51 ms   | 2.45 ms   | 2.55 ms   | 5       |
| reschedule()  | 3.18 ms   | 3.05 ms   | 3.30 ms   | 5       |

Ratio reschedule/schedule ≈ 1.27x. These are local Termux timings,
not a general hardware benchmark.

## Scoped scientific conclusions
1. The scheduler and rescheduler produce VALID schedules for a
   100-task DAG at CAPACITY=3, with no dependency or capacity
   violations in either A or B.
2. Both A and B are deterministic across 3 independent repeats.
3. Operational metrics are computable and stable.
4. In this specific scenario, EDF rescheduling at the event
   redistributes cumulative pressure and violation (down ~1.5%)
   without changing scheduled_missed or makespan.

## Explicit limits
- Single DAG (100 tasks), single seed, single event, CAPACITY=3.
- No priority override tested.
- No claim about scalability to larger DAGs (200, 500, ...).
- No claim that the ~1.5% reduction in cumulative indicators
  generalizes to other seeds, DAG shapes, or capacity levels.
- The realized two-unit fraction is 22/100 (not 25/100); this is
  a property of the generator as specified, not a defect.
- Wall-clock timings are Termux-local and not a hardware benchmark.

## Files
- scripts/run_d016_scalability_100.py         (experiment script)
- reports/d016_scalability_100.json           (authoritative results)

The JSON in reports/d016_scalability_100.json is the authoritative
record of D-016. This markdown file records the design, validity
checks, and scoped conclusions. If they ever diverge, the JSON wins;
the markdown will be corrected.
