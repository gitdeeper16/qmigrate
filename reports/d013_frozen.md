# D-013 — FROZEN EXPERIMENTAL RECORD

Status: frozen (measurement verified against D-012 at CAPACITY=2).
Date: (to be filled at commit)
Scenario: D-010/D-012 (20 tasks, Y x2, C1 +4 at t=10, single event).
Measurement: D-012's simulate_execution (advance_time with step=1.0)
             + print_deadlines semantics (M_final = Z - end - Y < 0)
               restricted to sched.tasks.
Scheduler & rescheduler: unchanged (v0.1.0 frozen).

## Structural partition at CAPACITY=1
- STRUCTURALLY INFEASIBLE (res>1): B2, D1, F2, H2
- DEPENDENCY BLOCKED (unsatisfiable preds after exclusion): J2
- SCHEDULABLE SET: 15 tasks
- SCHEDULED_MISSED inside the 15: C2, G1, I2  (count = 3)
  NOTE: count=3 is NOT the total affected in the original 20-task
  scenario. Total affected = 4 structurally infeasible + 1 dependency
  blocked + 3 scheduled missed = 8.

## Results

### CAPACITY = 1
| Metric             | B (EDF) | C (F2-first) | C-B |
|--------------------|---------|--------------|-----|
| scheduled_missed   | 3       | 3            |  0  |
| pressure           | 1556    | 1556         |  0  |
| violation          | 713     | 713          |  0  |
- F2/H2: structurally infeasible; no priority effect measurable.
- B and C are equal on the 15-task reduced scenario.

### CAPACITY = 2  (reproduces D-012)
| Metric             | B (EDF) | C (F2-first) | C-B  |
|--------------------|---------|--------------|------|
| scheduled_missed   | 5       | 5            |  0   |
| pressure           | 4582    | 4820         | +238 |
| violation          | 3023    | 3309         | +286 |

Start times (F2/H2/J2):
| Task | B (EDF) | C (F2-first) |
|------|---------|--------------|
| F2   | 45      | 33           |
| H2   | 33      | 37           |
| J2   | 37      | 41           |

### CAPACITY = 3
| Metric             | B (EDF) | C (F2-first) | C-B |
|--------------------|---------|--------------|-----|
| scheduled_missed   | 4       | 4            |  0  |
| pressure           | 3478    | 3478         |  0  |
| violation          | 2518    | 2518         |  0  |
- Start times identical in B and C: F2=10, H2=31, J2=35.
- No measurable priority effect in this scenario at CAPACITY=3.

## Scientific conclusion (scoped)
The effect of the priority override is CAPACITY-DEPENDENT in this
scenario:
- CAPACITY=1: no priority effect observable (F2/H2 structurally
  infeasible; reduced-scenario B == C).
- CAPACITY=2: clear priority effect. F2 is pulled 12 time units
  earlier (45 -> 33) at the cost of +238 pressure and +286 violation,
  and H2/J2 slip accordingly.
- CAPACITY=3: no measurable priority effect on the metrics or on
  F2/H2/J2 start times.

## Explicit limits
- Single scenario (D-010/D-012 DAG, 20 tasks, Y x2).
- Single event (C1 delayed by 4 at t=10).
- CAPACITY=3 null result is scenario-specific, NOT a general claim
  that priority override never matters under concurrency.
- No CAPACITY=4 tested; out of scope for this question.
- first_window is NOT reported (needs resource-occupancy timeline;
  not derivable from capacity alone).

## Measurement guarantees
- CAPACITY=2 reproduces D-012 exactly (delta pressure C-B=+238,
  delta violation C-B=+286, F2 start B=45/C=33, H2 B=33/C=37,
  J2 B=37/C=41).
- scheduled_missed is restricted to tasks that entered the scheduler.
- Structurally infeasible and dependency-blocked tasks are reported
  in separate categories, never as scheduled_missed.

## Provenance of reports/d012_reference.json
`reports/d012_reference.json` is DERIVED from D-013 (capacity_2), NOT an
independent D-012 run. The D-012 match at CAPACITY=2 is an empirical
finding of D-013 recorded above; the JSON file must not be cited as
standalone evidence of D-012 reproduction. Authoritative records:
  - this file (reports/d013_frozen.md) for the scientific claim;
  - reports/d013_multi_capacity.json for detailed numeric results;
  - the D-012 run log (external) for D-012 provenance.
