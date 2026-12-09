
---

## D-005: Cognitive Event (Z shift) does not reorder EDF

**Date:** v0.1
**Status:** Accepted

### Context
First dynamic experiment: `Z_forecast: 96 -> 86` at t=10.

### Analytical result
For any two tasks i, j:
  D_i' - D_j' = (Z' - Y_i) - (Z' - Y_j) = Z' - Z' - Y_i + Y_j = Y_j - Y_i = D_i - D_j

A uniform shift of Z_forecast shifts ALL deadlines by the same constant.
Therefore EDF ordering is invariant: S_order = 1.0, D_start = 0.0.

### Empirical result (confirmed by run_event_z_change.py)
- EDF order unchanged.
- Start times unchanged.
- Final margin of J2 dropped from -6 to -16.
- 1 task still misses its deadline (J2).
- S_order = 1.000, D_start = 0.000.

### Conclusion
A uniform cognitive update (Z shift) affects FEASIBILITY without
changing EDF ORDERING. This is a correct, expected result — not a
failure of rescheduler.py.

It does NOT test whether dynamic rescheduling can rescue the schedule.
To test that, an OPERATIONAL event (task-specific delay) is required.

### Decision
- Keep D_i = Z_forecast - Y_data_i. No artificial dependence on Z.
- Document this as a valid null result.
- Proceed to operational-event experiment (C1 delayed by 4 months).

---

## D-007: Neutrality test — B1 delay (off critical path)

**Date:** v0.1
**Status:** Accepted
**Scenario:** B1 delayed by +4 months at t=10 (B1 NOT on critical path to J2).

### Results
| Metric      | A (no resched) | B (resched) | Delta |
|-------------|----------------|-------------|-------|
| Makespan    | 42.0           | 42.0        | 0     |
| Pressure    | 271.0          | 271.0       | 0     |
| Violation   | 56.0           | 56.0        | 0     |
| J2 M_final  | -6.0           | -6.0        | 0     |

### Stability (B vs A)
- S_order = 1.000 (0/11 reordered)
- S_absolute = 1.000 (0/11 changed start)
- D_start = 0.000 months

### Interpretation
When the delay affects a NON-critical task, dynamic rescheduling
produces an IDENTICAL schedule to the no-reschedule path. This confirms
that Q-Migrate does not perturb the plan unnecessarily.

Combined with D-006 (C1 delay on critical path => B dominates A),
this demonstrates that the rescheduling policy is:
- Effective when it matters (critical path).
- Conservative when it doesn't (off critical path).

### Methodology note
Scenario A was corrected (D-007-fix): the previous
apply_delay_no_reschedule pushed every task whose original start
>= target.end, which incorrectly displaced independent tasks (H2).
The corrected version:
- Respects DAG (only descendants shift).
- Respects capacity (pushes only on real conflict).
- Uses no fallback; raises on infeasibility.
- Verifies DAG + capacity before returning feasible=True.

---

## D-006-R: Re-run of D-006 after apply_delay_no_reschedule fix

**Date:** v0.1
**Status:** Accepted
**Supersedes:** D-006
**Reason:** D-006 used a flawed A construction (`apply_c1_delay_no_reschedule`)
that pushed every task starting at/after target.end, including
independent tasks (H2). The corrected `apply_delay_no_reschedule`
respects DAG and capacity, and only shifts tasks that depend on the
target or conflict on resources.

### Results (D-006-R)
| Metric      | A (corrected) | B (resched) | Delta |
|-------------|---------------|-------------|-------|
| Makespan    | 43.0          | 43.0        | 0     |
| Pressure    | 299.0         | 299.0       | 0     |
| Violation   | 74.0          | 74.0        | 0     |
| J2 M_final  | -7.0          | -7.0        | 0     |

### Stability (B vs A)
- S_order = 1.000 (0/11 reordered)
- S_absolute = 1.000 (0/11 changed start)
- D_start = 0.000 months

### Conclusion
The earlier claim "B dominates A in C1 delay" (D-006) was an ARTIFACT
of the flawed A construction. After correction, dynamic rescheduling is
NEUTRAL in this scenario: A (corrected) = B (rescheduled).

### Combined view of 3 experiments
| Experiment | Event              | B vs A  |
|------------|--------------------| --------|
| D-006-R    | C1 +4, Z=96        | B = A   |
| D-007      | B1 +4, Z=96        | B = A   |
| D-008      | C1 +4, Z-10        | B = A   |

### Interpretation
In the reference scenario (20 tasks, 3 resources), EDF + physical
feasibility repair yields the optimal schedule. Dynamic rescheduling
finds no improvement to make. Q-Migrate is CONSERVATIVE — it does not
perturb the schedule when there is nothing to gain.

### Next steps
- Stress Scenario (compressed Y, multiple events) to test rescheduling
  under real pressure where EDF may no longer be optimal.
- Interrupt threshold (allow preempting RUNNING tasks).
- Larger scenarios (100+ tasks, fewer resources).

---

## D-006-R: C1 Delay (+4 months), Z unchanged — corrected re-run

**Date:** v0.1
**Status:** Accepted
**Supersedes:** D-006 (`Superseded — flawed A construction`)

### Event configuration
- Event time: t = 10
- C1 delayed by +4 months (X_remaining: 2 -> 6)
- Z_forecast unchanged at 96

### Corrected comparison path
Scenario A uses `apply_delay_no_reschedule` (D-007-fix), which:
- Respects DAG: only descendants of C1 shift.
- Respects capacity: pushes only on real resource conflict.
- Uses no fallback; raises on infeasibility.
- Verifies DAG + capacity before returning.

### Results
| Metric        | A (corrected) | B (resched) | Delta |
|---------------|---------------|-------------|-------|
| Makespan      | 43            | 43          | 0     |
| J2 M_final    | -7            | -7          | 0     |
| Missed tasks  | 1             | 1           | 0     |
| Pressure      | 299           | 299         | 0     |
| Violation     | 74            | 74          | 0     |

### Stability (B vs A)
- S_order = 1.000 (0/11 reordered)
- S_absolute = 1.000 (0/11 changed start)
- D_start = 0.000 months

### Interpretation
After correcting the no-rescheduling reference path, A and B produce
IDENTICAL schedules and outcomes. Under this event configuration,
rescheduling provides no measurable improvement over preserving the
corrected baseline schedule.

The earlier result in D-006 ("B dominates A") was an ARTIFACT of the
flawed A construction, not a genuine advantage of rescheduling.

### Note on B vs BASELINE
B changes 4 ordering relations and 6 start times out of 11 comparable
tasks relative to the ORIGINAL baseline (pre-event). But these changes
match what the corrected A path already does; they are not gains
attributable to rescheduling.

### Combined view (3 experiments)
| Experiment | Event              | B vs A  |
|------------|--------------------|---------|
| D-006-R    | C1 +4, Z=96        | B = A   |
| D-007      | B1 +4, Z=96        | B = A   |
| D-008      | C1 +4, Z=96->86    | B = A   |

### Next
- Verify per-task indicator distribution (J2 carries all pressure and
  violation in D-006-R). This is arithmetically consistent with the
  aggregate but warrants a dedicated check.
- Proceed to Stress Scenario only after this check, without blocking
  the experimental progression on it.

---

## D-009: Source of J2 transition 34 -> 35 in D-006-R

**Date:** v0.1
**Status:** Accepted

### Finding
`schedule()` produces J2 = [34, 42] on the baseline (Z=96, t=0).
`apply_delay_no_reschedule()` produces J2 = [35, 43] after C1 +4.

The shift is caused by:
  C1 [12,18] (delayed) -> E1 [18,23] -> G1 [23,31] -> H2 [31,35] -> J2 [35,43]

H2 originally scheduled at [30,34]; after C1 delay, H2 must wait for
G1 to finish at 31, so it starts at 31 (not 30). This propagates
to J2.

### Implication for check_indicator_distribution.py
The diagnostic script previously used `schedule()` (J2=34), which is
the BASELINE, not the post-event path. To compare against D-006-R
correctly, the diagnostic must use `apply_delay_no_reschedule()`.

### Not yet resolved
The aggregate/per-task gap (299 vs 297, 74 vs 63) is a separate
question: it may be due to (a) different schedule path (now identified),
and/or (b) integration step size in advance_time(). The diagnostic must
first be re-run on the SAME path (J2=35) before concluding about (b).

---

## D-009 Final: Stress Scenario (Y x2) — B = A after correction

**Date:** v0.1
**Status:** Accepted (supersedes earlier D-009 intermediate results)

### Critical correction
Earlier D-009 reported A≠B (pressure 3558 vs 3478, violation 2574 vs 2518,
all improvement in I2). This was traced to a bug in `_prepare_schedule_state`:
it set `X_remaining = e.end_time - e.start_time` (full duration) instead of
`e.end_time - max(exec_state.t, e.start_time)` (remaining from current time).

Consequence: in A, I2 [8,14] got X_remaining=6 (at t=10); in B, I2 [10,14]
got X_remaining=4. This produced a spurious 80/56 difference attributed to I2.

### Fix applied
All 4 scripts (operational, b1, combined, stress) now use:
    effective_start = max(e.start_time, exec_state.t)
    task.X_remaining = max(0.0, e.end_time - effective_start)

### Final results (D-009, after fix)
| Metric      | A    | B    | Delta |
|-------------|------|------|-------|
| Makespan    | 43   | 43   | 0     |
| Tasks missed| 6/20 | 6/20 | 0     |
| Pressure    | 3478 | 3478 | 0     |
| Violation   | 2518 | 2518 | 0     |

### Combined view of all 4 experiments (after all corrections)
| Experiment | Event              | Resources | B vs A |
|------------|--------------------|-----------|--------|
| D-006-R    | C1 +4, Z=96        | 3         | B = A  |
| D-007      | B1 +4, Z=96        | 3         | B = A  |
| D-008      | C1 +4, Z-10        | 3         | B = A  |
| D-009      | C1 +4, Z=96, Yx2   | 3         | B = A  |

### Conclusion
After correcting all measurement bugs, dynamic rescheduling provides
NO measurable improvement over the corrected baseline (EDF + physical
repair) in any of the 4 scenarios tested.

The baseline schedule is already optimal or near-optimal for this
20-task, 3-resource, fixed-DAG problem. Structural constraints
(critical path, resource requirements, pre-event completions) cannot
be overcome by reordering.

### Next options
- resources=2 to test resource scarcity.
- Larger benchmark (100+ tasks, fewer resources).
- Different DAG structure (parallel paths to relieve critical path).
- Accept and publish negative result: EDF is sufficient at this scale.

---

## D-010 Final Statement (approved wording)

**Date:** v0.1
**Status:** Accepted
**Scenario:** Y x2, CAPACITY=2, event C1 +4 at t=10.

Under resource scarcity (CAPACITY=2), rescheduling delayed F2 by 25
months relative to the non-rescheduled schedule. F2 remained pending
for 27 months in the observed window, primarily because its two-unit
resource requirement could not be satisfied by the available capacity.
The delay coincided with resource allocation to other tasks,
particularly G1 and J2. This redistribution reduced aggregate pressure
and violation but increased the number of missed tasks from six to
seven, while makespan remained unchanged at 61 months.

### Key quantitative facts
| Metric      | A    | B    | Delta |
|-------------|------|------|-------|
| Makespan    | 61   | 61   | 0     |
| Tasks missed| 6/20 | 7/20 | +1    |
| Pressure    | 4752 | 4582 | -170  |
| Violation   | 3345 | 3023 | -322  |

### F2 trajectory
- A: [20, 24]  (M_final +8, OK)
- B: [45, 49]  (M_final -17, MISSED)

### Resource occupancy during F2's wait in B [18, 45]
- used=2/2: 19 months (70.4%)
- used=1/2:  8 months (29.6%)
- used=0/2:  0 months

F2 requires 2 units simultaneously. No such window was available
before t=45.

### Top resource occupants during F2's wait
G1 (8), J2 (8), E1 (5), A2 (4), A1 (4), C2 (4), H2 (4), B1 (3), C1 (2).

### Interpretive caution
The trace establishes a *sufficient operational explanation* for F2's
delay (resource scarcity). It does NOT establish that EDF alone caused
the delay; dependency constraints and readiness also contributed.
Isolating EDF's contribution would require inspecting the scheduler's
internal decisions, which is deferred.

### Scientific conclusion
Rescheduling under resource scarcity does not improve all tasks; it
redistributes harm. In D-010, cumulative pressure and violation fell,
but at the cost of F2 and one additional missed task.

---

## D-011: Closure of Q-Migrate v0.1

**Date:** v0.1
**Status:** Accepted
**Supersedes:** none

### Decision
Q-Migrate v0.1 is declared EXPERIMENTALLY COMPLETE.

- Total experiments: 5 (D-006-R, D-007, D-008, D-009, D-010).
- Results: FROZEN.
- Further modifications to `reschedule()` or `advance_time()`: NOT
  AUTHORIZED within v0.1.
- Additional experiments (100-task scale, alternative priority orders,
  threshold-based triggers): DEFERRED to a subsequent version or study.
- Next phase: Manuscript preparation.

### Justification (three reasons)
1. **Coherent empirical result**: four experiments at CAPACITY=3 show
   neutrality; one at CAPACITY=2 reveals a clear tradeoff. The
   empirical picture is internally consistent.
2. **Interpretability**: results are not just metric comparisons.
   F2's delay was traced to resource scarcity, with an explicit
   caveat that EDF's independent contribution remains unisolated.
3. **Declared boundaries**: DAG size, alternative priority orders, and
   reschedule threshold remain open questions, stated as such, not
   presented as results.

### Frozen artifacts
- docs/decisions/log.md (all decision entries, this one last)
- docs/decisions/summary_v0.1.md (five-experiment summary)
- scripts/run_event_operational.py (D-006-R)
- scripts/run_event_b1_delay.py (D-007)
- scripts/run_event_combined.py (D-008)
- scripts/run_event_stress.py (D-009)
- scripts/run_d010_resource_scarcity.py (D-010)
- tests/ (40 tests, all passing)

### Do not modify
Any change to scheduler.py, rescheduler.py, state_model.py,
stability.py, or the run_event_*.py scripts invalidates the frozen
results. Bug fixes that change outcomes require a new version number
and a documented D-xxx entry.

### Next
Manuscript preparation. No experimental runs in v0.1.
