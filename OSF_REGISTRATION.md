# Q-Migrate: Dynamic Rescheduling for Quantum-Safe Data Migration under Joint Temporal and Operational Uncertainty

---

**Registration DOI:** [10.17605/OSF.IO/65TJU](https://doi.org/10.17605/OSF.IO/65TJU)
**Registration Type:** OSF Preregistration (retrospective)
**Registry:** OSF Registries
**Date Created:** Dec 8, 2026, 12:08 PM
**Date Registered:** Dec 8, 2026, 12:08 PM
**License:** CC-By Attribution 4.0 International
**Contributor:** Samir Baladi

---

## Data / Analytic Code / Materials / Papers / Supplements

The following files were attached to this registration:

- `Q-Migrate_Research_Paper_v0.1.0.pdf`
- `README.md`
- `log.md` (decision log, D-001..D-011)
- `summary_v0.1.md` (five-experiment summary)

---

## Overview

### Research questions or hypotheses

**RQ1** — Under joint temporal and operational uncertainty, when does dynamic rescheduling improve scheduling outcomes relative to a corrected no-reschedule baseline, and when is it neutral?

**RQ2** — Does resource scarcity (CAPACITY=2 vs CAPACITY=3) activate dynamic rescheduling where it was otherwise neutral?

**RQ3** — When rescheduling is active, does it produce a Pareto improvement, a tradeoff, or a regression across makespan, missed tasks, cumulative pressure, and cumulative violation?

**RQ4** — How do the three stability metrics (S_order, S_absolute, D_start) behave across event configurations?

**Hypothesis H1** — At CAPACITY=3, dynamic rescheduling is neutral (identical schedule to corrected A) across all four event configurations.

**Hypothesis H2** — At CAPACITY=2, dynamic rescheduling becomes active (different schedule than A) but does not strictly dominate A on all four outcome metrics simultaneously.

**Hypothesis H3** — The observed tradeoff at CAPACITY=2 is attributable to resource scarcity (no 2-unit window for F2 before t=45), with EDF's independent contribution left unisolated in v0.1.0.

### Foreknowledge of data or evidence

**Authors have observed the data, but have not performed the proposed analyses.** At least some of the data that will be used for this analysis plan has been accessed and observed by the authors. The authors have sufficiently observed relevant evidence to influence their analysis decisions or conclusions. However, the authors have not yet performed any of the proposed analyses in this plan and will not do so until after this plan is registered.

### Explanation of foreknowledge and managing unintended influences

This is a retrospective registration. All five experiments (D-006-R through D-010) were executed before this registration, and the results were already known to the author at the time of submission.

Transparency measures taken:

1. The full decision log (D-001 through D-011) is publicly available in `docs/decisions/log.md`, including:
   - the initial flawed version of the no-reschedule path (D-006-fix),
   - the rescheduler bug (D-007-fix),
   - the simulation integration bug (D-010-fix).

2. Intermediate results that were later superseded (D-006, D-009 intermediate) are documented explicitly so that the correction path is auditable.

3. Results are frozen in v0.1.0 (D-011). Any change to the scheduler, rescheduler, state model, or scripts requires a new version number.

4. The paper, figures, and code are archived on Zenodo (10.5281/zenodo.24949611) and Figshare (10.6084/m9.figshare.35249959).

5. The author is a single author; the hypothesis and protocol were written by the same person who executed the experiments. This is a known limitation (documented as T5 in the paper's Threats to Validity section).

Because this is a retrospective registration, it does not provide the same pre-data protection against analysis flexibility that a true preregistration would. It should be cited as a transparent record of the executed analyses, not as evidence of pre-registered predictions.

---

## Research Design

### Study type

**Simulation study:** Using existing or synthetic data to assess performance of a model, mimic operation of an existing or proposed system, or predict possible outcomes in a controlled context. This may include demonstration of methods, many varieties of modeling, prediction of policy impacts, simulating behavior or outcomes in a population, and other designs.

### Intention for causal interpretation

**No causal relationship inferred:** This study is not intended to inform a causal relationship.

### Blinding of experimental treatments

**No blinding is involved.**

### Additional blinding during research or analysis

No blinding is involved. The framework is deterministic: given the inputs (DAG, Y, X, Z, event), the outputs (schedule, makespan, pressure, violation) are computed exactly. There are no subjects, no treatments, and no coders who could be influenced by knowledge of the design.

### Study design

Q-Migrate v0.1.0 is a simulation study comparing two execution paths after a single operational event on a fixed 20-task reference DAG.

**Design type:** within-study comparison of two deterministic scheduling paths (A and B) on the same input.

**Reference DAG:** 20 tasks with hard precedence constraints, per-task data shelf-life Y (8-60, or 16-120 when doubled), migration duration X (2-8), resource demand in {1, 2}. Quantum-arrival forecast Z = 96. Event: C1 delayed by +4 at t = 10.

**Paths:**

- **A (no rescheduling):** `apply_delay_no_reschedule` preserves the original plan and shifts only descendants of the target and resource-conflicting tasks. Verifies DAG + capacity.
- **B (rescheduling):** freeze RUNNING tasks as reservations and re-solve the PENDING/READY sub-problem with `schedule_with_reservations()`.

**Five experiments (D-006-R through D-010):**

| Experiment | Event | Y | Z | Capacity |
|------------|-------|------|----|----------|
| D-006-R | C1 +4 | orig | 96 | 3 |
| D-007 | B1 +4 | orig | 96 | 3 |
| D-008 | C1 +4, Z-10 | orig | 86 | 3 |
| D-009 | C1 +4 | x2 | 96 | 3 |
| D-010 | C1 +4 | x2 | 96 | 2 |

**Outcome measures (per experiment):**

- Makespan (months).
- Number of missed tasks (out of 20).
- Cumulative safety-margin pressure (P_i(t) integrated over time).
- Cumulative feasibility violation (V_i(t) integrated over time).
- Per-task pressure and violation breakdown.
- Three stability metrics: S_order, S_absolute, D_start.

**Comparisons:**

- A vs B (primary): same input, two paths.
- B vs BASELINE (secondary): how far B departs from the original pre-event plan.

**Determinism:** all experiments are deterministic (fixed DAG, fixed event, fixed seed where applicable). No randomization is used.

**Repeated measures:** the same 20 tasks are measured under both A and B, making this a within-task (paired) design at the metric level.

**Attached files:** README.md, log.md, Q-Migrate_Research_Paper_v0.1.0.pdf.

### Randomization

No randomization is used. All experiments are deterministic and reproducible from the code in `src/qmigrate/` and the scripts in `scripts/`. The 20-task DAG, the event time (t=10), and the event magnitude (C1 +4) are fixed across experiments.

---

## Sampling

### Data collection procedures

This is a simulation study. No new empirical data are collected from human participants, physical instruments, or live systems. All data are generated deterministically from a fixed 20-task reference DAG and a fixed event configuration.

**Reference population (synthetic):** 20 migration tasks with hard precedence constraints, per-task data shelf-life Y, migration duration X, resource demand in {1, 2}. Quantum-arrival forecast Z = 96. Event: C1 delayed by +4 at t = 10.

**Sampling frame:** the full 20-task DAG defined in `run_event_operational.SCENARIO`. No sampling is performed: all 20 tasks are included in every experiment.

**Inclusion criteria:** task must be part of the 20-task DAG.
**Exclusion criteria:** none (all tasks are retained in all experiments).

**Source of data:** synthetic, generated by the code in `src/qmigrate/`. No external dataset is used.

**Expected duration of data collection:** instantaneous (deterministic computation). The five experiment scripts each complete in under one second on the reference hardware.

**Uploaded artifacts:**
- `Q-Migrate_Research_Paper_v0.1.0.pdf` (paper, 1.3 MB)
- `log.md` (decision log, 14.2 kB)
- `summary_v0.1.md` (five-experiment summary, 13.9 kB)

### Sample size

**Unit of analysis:** individual migration task.

**Sample size:** 20 tasks per experiment, identical across all five experiments (D-006-R, D-007, D-008, D-009, D-010).

No clustering, no multi-level design. All 20 tasks are observed in both path A (no rescheduling) and path B (rescheduling), making this a within-task (paired) design at the metric level.

Grid-based measurements (D-010 resource trace, per-task breakdown) cover 20 tasks × 2 paths = 40 task-path observations per experiment.

### Sample size rationale

The sample size of 20 tasks is chosen to provide a reference DAG that:

- is large enough to contain a nontrivial critical path (C1 -> E1 -> G1 -> H2 -> J2, length 5 nodes),
- contains four multi-unit tasks (B2, D1, F2, H2) that stress resource allocation under scarcity,
- is small enough to allow exact, deterministic analysis of every task's trajectory.

No power analysis is performed. This is a reference scenario, not a population sample. Generalization beyond 20 tasks is explicitly listed as a limitation (T1 in the paper's Threats to Validity).

### Starting and stopping rules

**Starting rule:** each experiment begins by generating the fixed 20-task DAG (no pilot testing). The event is applied at t = 10.

**Stopping rule:** each experiment terminates when all 20 tasks reach a terminal state (COMPLETED or MISSED) under both path A and path B. The observation horizon is the makespan of path B (the shorter of the two), so that A and B are compared over a common window.

No adaptive sampling or responsive design is used. All rules are pre-specified and deterministic.

---

## Variables

### Manipulated variables

This is a simulation study. Two scheduling paths are compared under identical input conditions; the comparison is within-task (paired).

**Manipulated variables:**

1. **Scheduling path (two levels):**
   - A: no rescheduling (`apply_delay_no_reschedule`).
   - B: rescheduling with reservations (`schedule_with_reservations` + `reschedule`).

2. **Event configuration (five experiments):**
   - D-006-R: C1 +4, Y original, CAPACITY=3.
   - D-007: B1 +4, Y original, CAPACITY=3.
   - D-008: C1 +4 + Z-10, Y original, CAPACITY=3.
   - D-009: C1 +4, Y doubled, CAPACITY=3.
   - D-010: C1 +4, Y doubled, CAPACITY=2.

3. **Fixed parameters (not manipulated, held constant):**
   - DAG: 20 tasks, fixed topology.
   - Event time: t = 10.
   - Event magnitude: +4 months.
   - Reference forecast: Z = 96 (or 86 for D-008).
   - Seed (where applicable): fixed.

No randomization is used. All paths are deterministic.

### Measured variables

**Outcome measures (per experiment, per path):**

**Primary outcomes:**
- **Makespan (months):** max end_time across all tasks.
- **Number of missed tasks (0 to 20):** tasks with M_final < 0, where M_final = Z_forecast - t_finish - Y_data.

**Secondary outcomes:**
- **Cumulative safety-margin pressure:** sum over tasks and time of P_i(t) = max(0, M_safe - M_i(t)), where M_i(t) = Z_rem(t) - Y_data_i - X_remaining_i(t). M_safe = 12.
- **Cumulative feasibility violation:** sum over tasks and time of V_i(t) = max(0, -M_i(t)).
- **Per-task pressure and violation (breakdown).**

**Stability metrics:**
- S_order = 1 - (N_reordered / N_comparable).
- S_absolute = 1 - (N_changed_start / N_comparable).
- D_start = mean(|start_new - start_old|).

**Comparators:**
- A vs B (primary).
- B vs BASELINE (secondary).

**Covariates / subsetting:**
- None applied in the frozen analysis. Per-task breakdown is reported for all 20 tasks (including tasks completed before the event).

### Indices

All indices are computed from the state model in `src/qmigrate/state_model.py`.

**1. Feasibility margin (per task, per time):**
`M_i(t) = Z_rem(t) - Y_data_i - X_remaining_i(t)`
where `Z_rem(t) = Z_forecast - t`.

**2. Final margin (per task, at completion):**
`M_final_i = Z_forecast - t_finish_i - Y_data_i`.

**3. Safety-margin pressure (per task, per time):**
`P_i(t) = max(0, M_safe - M_i(t))`, with M_safe = 12 months.
Cumulative pressure = integral of P_i(t) over the observation window, computed with monthly sub-steps.

**4. Feasibility violation (per task, per time):**
`V_i(t) = max(0, -M_i(t))`.
Cumulative violation = integral of V_i(t) over the observation window, computed with monthly sub-steps.

**5. Order stability:**
`S_order = 1 - (N_reordered / N_comparable)`.

**6. Absolute stability:**
`S_absolute = 1 - (N_changed_start / N_comparable)`, with tolerance 1e-6 months.

**7. Start-time perturbation:**
`D_start = mean(|start_new - start_old|)` over comparable tasks.

Comparable tasks are those present in both schedules and not COMPLETED at the event time.

All integrals use monthly sub-steps (step = 1.0) for accuracy; the rectangle-rule on a single large dt would introduce a systematic bias (documented as D-010-fix).

---

## Analysis Plan

### Statistical models

This is a deterministic simulation study. No inferential statistical models (ANOVA, regression, SEM, etc.) are used. The comparison is between two deterministic paths (A and B) on the same 20-task DAG, making all quantities exactly computable.

**Analytical approach (per experiment):**

1. Compute the full schedule for path A and path B.
2. Verify both schedules satisfy DAG and capacity constraints.
3. Compute the following quantities for each path:
   - makespan,
   - number of missed tasks,
   - cumulative pressure (integral over the observation window),
   - cumulative violation (integral over the observation window),
   - per-task pressure and violation breakdown,
   - S_order, S_absolute, D_start.
4. Compare A vs B on each quantity (exact values, no sampling error).
5. Compare B vs BASELINE (the pre-event plan) for stability metrics.

No positive/negative controls, no convergence criteria, no model assumption tests are applicable. Determinism replaces statistical inference.

### Transformations

No transformations are applied to the primary variables. All quantities are computed in their natural units:

- makespan in months,
- pressure and violation in month^2 (cumulative over time),
- S_order, S_absolute dimensionless (in [0, 1]),
- D_start in months.

No centering, no recoding, no normalisation. All reported values are exact (deterministic computation with monthly sub-steps of 1.0).

### Inference criteria

No p-values, Bayes factors, or model fit indices are used. Inference is by exact equality or exact inequality of computed quantities:

- Paths are "identical" if S_order = 1.0, S_absolute = 1.0, and D_start = 0.0 (within tolerance 1e-6 months).
- Paths are "different" otherwise.

Direction of difference (e.g., B has lower pressure than A) is reported as-is, without statistical significance claims.

No one-tailed or two-tailed testing is used because there is no sampling distribution. Comparisons are exact.

No correction for multiple comparisons is applied because no statistical tests are performed.

### Data inclusion and exclusion

All 20 tasks are included in every analysis. No task is excluded.

Tasks completed before the event (e.g., I1, J1 in D-010) are included in the per-task breakdown using their actual completion times from the baseline schedule, so that A and B are compared over the same 20 tasks.

Outliers: no outlier handling. All data are deterministic and every task is accounted for.

### Missing data

There is no missing data. Every task reaches a terminal state (COMPLETED or MISSED) under both path A and path B in every experiment. No imputation or deletion is performed.

### Other planned analysis

Secondary analyses reported alongside the primary comparison:

1. Per-task pressure and violation breakdown for all five experiments, to identify which tasks contribute most to the aggregate indicators.

2. Resource occupancy trace for D-010 (t=18 to t=49) showing which tasks held resources while F2 was PENDING, to explain operationally why F2 could not start before t=45.

3. Measurement corrections during the campaign (D-006-fix, D-007-fix, D-010-fix) are documented with intermediate and final values, so the correction path is auditable.

4. Critical path identification (C1 -> E1 -> G1 -> H2 -> J2) and a check that the alternative branch (G2 -> H1 -> I2 -> J2) does not bind makespan.

---

## Other

### Context and additional information

This is a retrospective registration. All five experiments (D-006-R through D-010) were executed before this registration, and the results were already known to the author at the time of submission. The registration documents the executed analyses and their correction path, not a preregistered prediction.

**Transparency measures:**

1. The full decision log (D-001 through D-011) is publicly available in `docs/decisions/log.md`. It documents:
   - the initial flawed no-reschedule path (D-006-fix),
   - the rescheduler bug that erased operational delays (D-007-fix),
   - the simulation integration bug that produced a spurious 80/56 difference in D-009 (D-010-fix).

2. Intermediate results that were later superseded (D-006 original, D-009 intermediate) are documented explicitly, so the correction path is auditable.

3. Results are frozen in v0.1.0 (D-011). Any change to the scheduler, rescheduler, state model, or experiment scripts requires a new version number.

4. The code, paper, and figures are archived on:
   - Zenodo (10.5281/zenodo.24949611)
   - Figshare (10.6084/m9.figshare.35249959)

5. The repository is `github.com/gitdeeper16/qmigrate`.

**Known limitations (documented in the paper's Threats to Validity):**

- T1: Single DAG (20 tasks, fixed topology).
- T2: Single event per experiment.
- T3: Resource requirements restricted to {1, 2}.
- T4: EDF's independent contribution to the D-010 tradeoff not isolated.
- T5: No threshold-based reschedule trigger; full re-solve only.
- T6: No interruption of RUNNING tasks.
- T7: Y, X, Z restricted to tested ranges.

**Open questions (explicitly deferred to a later version or study):**

- Whether a different priority order (e.g., deferring B1 + C1 to open a 2-unit window for F2) would reduce missed tasks.
- Behaviour at larger scales (100+ tasks, more varied DAGs).
- Threshold-based reschedule triggers.
- Isolating EDF's contribution to the D-010 tradeoff.

**The central empirical finding of v0.1.0:**

- At CAPACITY=3, dynamic rescheduling is NEUTRAL across four event configurations (critical, non-critical, combined, tight-deadline).
- At CAPACITY=2, it becomes ACTIVE but produces a TRADEOFF: lower cumulative pressure and violation, but one extra missed task, with makespan unchanged.

This finding should not be read as evidence that dynamic rescheduling improves performance in general, nor as evidence that EDF is suboptimal in this benchmark. The result is a property of the tested scenario (20 tasks, fixed DAG, single event).

---

## Metadata

### Contributors

Samir Baladi

### Resource type

No resource type

### Description

Q-Migrate is a research framework for evaluating dynamic rescheduling in quantum-safe data migration under joint temporal and operational uncertainty. It provides:

- A state model S_t = (Z_t, X_t, R_t, G_t, Q_t, E_t) that keeps Z_forecast as an absolute date, separate from the passage of time.
- Two separate risk indicators: safety-margin pressure (early warning) and feasibility violation (actual missed deadline).
- A static Topological + EDF baseline with correct physical repair.
- A reservation-aware dynamic rescheduler that freezes RUNNING tasks as reservations and re-solves the PENDING/READY sub-problem.
- Three stability metrics: S_order, S_absolute, D_start.

Empirical results (5 experiments on a 20-task reference DAG):

- At CAPACITY=3, dynamic rescheduling is NEUTRAL across four event configurations (critical, non-critical, combined, tight-deadline).
- At CAPACITY=2, it becomes ACTIVE but produces a TRADEOFF: lower cumulative pressure and violation, but one extra missed task, with makespan unchanged.
- EDF's independent contribution to the D-010 tradeoff remains unisolated.

This is v0.1.0, with 40 automated tests passing. Results are frozen for manuscript preparation (D-011). The paper, figures, and decision log are included.

### Registration Type

OSF Preregistration

### Registry

OSF Registries

### Date Created

Dec 8, 2026, 12:08 PM

### Date registered

Dec 8, 2026, 12:08 PM

### Subjects

Engineering, Artificial Intelligence and Robotics, Electrical and Computer Engineering, Software Engineering, Computer Sciences, Theory and Algorithms, Physical Sciences and Mathematics, Systems and Communications

### Tags

Critical path analysis, Cryptographic migration, Cumulative exposure risk, Directed acyclic graph (DAG), Discrete-event simulation, Dynamic rescheduling, Makespan optimization, Mosca margin, Post-quantum cryptography, Precedence-constrained scheduling, Public Key Infrastructure (PKI), Resource-constrained scheduling

### Affiliated Institutions

No affiliated institutions

### Funder Names

No information

### Language

No language

### License

CC-By Attribution 4.0 International

### Registration DOI

10.17605/OSF.IO/65TJU

---

## Citations

### APA

Baladi, S. (2026, December 8). Q-Migrate: Dynamic Rescheduling for Quantum-Safe Data Migration under Joint Temporal and Operational Uncertainty. OSF. https://doi.org/10.17605/OSF.IO/65TJU

### MLA

Baladi, Samir. "Q-Migrate: Dynamic Rescheduling for Quantum-Safe Data Migration under Joint Temporal and Operational Uncertainty." OSF, 8 Dec. 2026. Web.

### Chicago

Baladi, Samir. 2026. "Q-Migrate: Dynamic Rescheduling for Quantum-Safe Data Migration under Joint Temporal and Operational Uncertainty." OSF. December 8. doi:10.17605/OSF.IO/65TJU.

### BibTeX

```bibtex
@misc{baladi2026qmigrate_osf,
  author       = {Baladi, Samir},
  title        = {{Q-Migrate: Dynamic Rescheduling for Quantum-Safe Data Migration under Joint Temporal and Operational Uncertainty}},
  year         = {2026},
  month        = dec,
  day          = {8},
  publisher    = {OSF},
  doi          = {10.17605/OSF.IO/65TJU},
  url          = {https://doi.org/10.17605/OSF.IO/65TJU},
  note         = {OSF Preregistration (retrospective)}
}
```

---

Source: Center for Open Science · OSF Registries
Retrieved: 2026-12-08
