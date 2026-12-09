# Q-Migrate v0.2.0 — Decision Log

## Direction v0.2.0 — EDF contribution isolation

**Status:** Direction
**Date:** 2026-12-09

Priority: isolate EDF's contribution to the D-010 tradeoff.
Scope: five core experiments, two stages.
Stage 1: D-012 (F2-first), D-013 (multi-capacity), D-014 (C=1).
Stage 2: D-015 (threshold), D-016 (100 tasks).
Deferred: interrupt, multiple events, diverse DAGs, additional metrics.
v0.1.0: frozen.
First experiment: D-012 (F2-first).

### Constraint
`priority_override` is a priority layer, separate from EDF. It does not
modify `deadlines`, `Y_data`, `margin`, `pressure`, or `violation`.

### Interface
`schedule_with_reservations(..., priority_override=None)` and
`reschedule(..., priority_override=None)`.

### Scheduling key
```python
def _scheduling_key(tid):
    if priority_override and tid in priority_override:
        return (0, priority_override[tid], deadlines[tid], tid)
    return (1, deadlines[tid], tid)
```

Experimental value

priority_override = {"F2": 0}.

F2-first definition

F2 receives scheduling priority whenever it is READY and its two
resource units are available. Running tasks are never interrupted.
If resources are unavailable, F2 waits until a feasible scheduling
opportunity arises. No implicit reservation.

---

## D-012: F2-first vs EDF vs No-reschedule

**Status:** Executed
**Date:** 2026-12-09
**Scenario:** 20 tasks, CAPACITY=2, Y x2, C1 +4 at t=10.

### Paths
- A: no rescheduling (corrected).
- B: EDF rescheduling (priority_override=None).
- C: F2-first rescheduling (priority_override={"F2": 0}).

### Results
| Metric      | A    | B    | C    |
|-------------|------|------|------|
| Makespan    | 61   | 61   | 61   |
| Missed      | 6    | 5    | 5    |
| Pressure    | 4752 | 4582 | 4820 |
| Violation   | 3345 | 3023 | 3309 |
| F2 start    | 20   | 45   | 33   |
| F2 M_final  | +8   | -17  | -5   |

### Key observations
- F2-first moves F2 from [45,49] to [33,37] (12 months earlier).
- F2 improves from -17 to -5, but remains MISSED.
- H2 moves from [33,37] to [37,41] (4 months later), M_final -31 -> -35.
- J2 moves from [37,45] to [41,49] (4 months later), M_final -69 -> -73.
- Missed count: same (5) in B and C.
- Pressure/violation: C is worse than B (4820 vs 4582, 3309 vs 3023).

### Interpretation
EDF is NOT the primary cause of the D-010 tradeoff. F2-first
redistributes harm (F2 improves, H2/J2 worsen) without reducing
missed count. The tradeoff is driven by resource scarcity
(2 units, F2 and H2 both need 2), not by EDF ordering alone.

### Conclusion
EDF's contribution to D-010 is partial: changing priority alters
which task bears the harm, but does not eliminate the harm.
The structural constraint (2-unit tasks cannot run simultaneously)
dominates.

---

## D-012 — Result (frozen)

**Status:** Executed and interpreted
**Date:** 2026-12-09
**Scenario:** 20 tasks, CAPACITY=2, Y x2, C1 +4 at t=10.

### The isolated EDF ordering effect

At t=33, both F2 and H2 were READY, and two resource units became
available (after G1 and C2 completed). EDF selected H2, delaying
F2 until t=45. F2-first selected F2 immediately at t=33.

Thus, priority ordering contributed **12 time units** to F2's delay
in this scenario.

### What the experiment did NOT show

F2-first did not reduce the number of missed tasks (5 in both B
and C). It increased cumulative pressure by 238 and cumulative
violation by 286 relative to EDF.

### Per-task indicator shift (C - B)

| Task | ΔP   | ΔV   |
|------|------|------|
| F2   | -318 | -174 |
| H2   | +194 | +146 |
| J2   | +362 | +314 |
| Sum  | +238 | +286 |

### Why C is worse on pressure/violation

H2 and J2 have larger negative D than F2 (more urgent). Delaying
them raises their pressure/violation more than improving F2 lowers
its own.

### Interpretation

The D-010 tradeoff is not caused by EDF alone; it is caused by
resource scarcity (F2 and H2 both need 2 units, cannot run
simultaneously). EDF resolves this by prioritizing H2 (more urgent);
F2-first resolves it by prioritizing F2 (override). Neither ordering
eliminates the tradeoff; they redistribute it.

### Stability interpretation (independent of pressure/violation)

| Comparison | S_order | S_absolute | D_start |
|------------|---------|------------|---------|
| B vs A     | 0.462   | 0.308      | 5.923   |
| C vs A     | 0.462   | 0.462      | 4.385   |
| C vs B     | 0.769   | 0.769      | 1.538   |

C is closer to A than B is on S_absolute and D_start, but S_order
is the same. Only 3 tasks moved in C vs B (F2, H2, J2).

### Conclusion

Priority order affects execution distribution and pressure, even
when operational constraints are unchanged. But it does not reduce
missed count, and it can worsen cumulative pressure/violation.
This is a scheduling-priority tradeoff, not an overall improvement.

### Supporting trace

`scripts/trace_f2_d012.py` produces the resource occupancy record
(t=20..45 for B, t=20..37 for C) that identifies t=33 as the
decision point.
