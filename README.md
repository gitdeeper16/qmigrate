<div align="center">

# Q-Migrate

### Dynamic Rescheduling for Quantum-Safe Data Migration under Joint Temporal and Operational Uncertainty

*When does dynamic rescheduling help, when is it neutral, and when does it trade off?*

[![PyPI](https://img.shields.io/badge/PyPI-qmigrate-gold.svg)](https://pypi.org/project/qmigrate/)
[![Version](https://img.shields.io/badge/Version-0.1.0-blue)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://python.org)
[![Zenodo DOI](https://img.shields.io/badge/Zenodo-10.5281%2Fzenodo.24949611-blue)](https://doi.org/10.5281/zenodo.24949611)
[![Figshare DOI](https://img.shields.io/badge/Figshare-10.6084%2Fm9.figshare.35249959-blue)](https://doi.org/10.6084/m9.figshare.35249959)
[![OSF Preregistration](https://img.shields.io/badge/OSF-10.17605%2FOSF.IO%2F65TJU-green)](https://doi.org/10.17605/OSF.IO/65TJU)
[![Tests](https://img.shields.io/badge/tests-40%20passed-brightgreen)](#testing-and-verification)
[![License: CC BY 4.0](https://img.shields.io/badge/Docs-CC%20BY%204.0-lightgrey)](https://creativecommons.org/licenses/by/4.0/)
[![License: MIT](https://img.shields.io/badge/Code-MIT-yellow.svg)](LICENSE)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0003--8903--0029-a6ce39?logo=orcid&logoColor=white)](https://orcid.org/0009-0003-8903-0029)
[![Status](https://img.shields.io/badge/Status-v0.1.0%20%2B%20v0.2.0%20scope%20closed-orange)](CHANGELOG.md)

[Paper (PDF)](docs/manuscript/Q-Migrate_Research_Paper_v0.1.0.pdf) ·
[Paper (Markdown)](docs/manuscript/Q-Migrate_Research_Paper_v0.1.0.md) ·
[PyPI](https://pypi.org/project/qmigrate/) ·
[Zenodo](https://doi.org/10.5281/zenodo.24949611) ·
[Figshare](https://doi.org/10.6084/m9.figshare.35249959) ·
[OSF](https://doi.org/10.17605/OSF.IO/65TJU) ·
[GitHub](https://github.com/gitdeeper16/qmigrate) ·
[GitLab](https://gitlab.com/gitdeeper16/qmigrate) ·
[Gitea](https://gitea.com/gitdeeper16/qmigrate) ·
[Codeberg](https://codeberg.org/gitdeeper16/qmigrate) ·
[Bitbucket](https://bitbucket.org/gitdeeper16/qmigrate)

</div>

---

> [!IMPORTANT]
> **Status (v0.1.0):** the paper, code, figures and decision log are published, with **40 automated tests passing**.
>
> **What exists beyond v0.1.0 (v0.2.0 experimental scope, CLOSED):**
> D-012 (F2-first priority), D-013 (multi-capacity CAP ∈ {1,2,3}),
> D-015 (event-gated threshold rescheduling), D-016 (100-task scalability).
> See [reports/README.md](reports/README.md) for scope, results, and limits.
>
> **What does not exist yet:** multiple simultaneous events per experiment,
> interruption of running tasks, DAG size sweeps beyond 100, and
> priority-override at 100 tasks. These are open research opportunities,
> not commitments.
>
> The v0.1.0 conclusions apply to the 20-task reference DAG. The v0.2.0
> findings are in reports/ and do not generalize beyond their stated
> scenarios.

## Contents

- [Overview](#overview)
- [Central question](#central-question)
- [Five foundational decisions](#five-foundational-decisions)
- [Scope](#scope)
- [What is measured vs. what is claimed](#what-is-measured-vs-what-is-claimed)
- [Key results](#key-results)
- [Figures](#figures)
- [Methodological choices](#methodological-choices)
- [Experimental programme](#experimental-programme)
- [Experiments](#experiments)
- [Installation](#installation)
- [Quickstart](#quickstart)
- [Repository structure](#repository-structure)
- [Testing and verification](#testing-and-verification)
- [What this repository does not claim](#what-this-repository-does-not-claim)
- [Threats to validity](#threats-to-validity)
- [Related work](#related-work)
- [Citation](#citation)
- [Author](#author)
- [License](#license)

---

## Overview

**Q-Migrate** studies how dynamic rescheduling behaves during the **post-quantum migration of PKI-related data**, under joint temporal and operational uncertainty. It provides a research framework for answering one precise question:

> When does rescheduling improve scheduling outcomes, when is it neutral, and when does it trade off?

The framework separates two kinds of uncertainty:

- **Cognitive uncertainty:** new information about the quantum-arrival forecast `Z`.
- **Operational uncertainty:** task delays, resource scarcity and failures.

It provides a state model, a static Topological + EDF (earliest deadline first) baseline, a reservation-aware dynamic rescheduler, and three stability metrics.

## Central question

> Under joint temporal and operational uncertainty, when does dynamic rescheduling improve scheduling outcomes relative to a corrected no-reschedule baseline, and when is it neutral?

**Core contribution:** *Dynamic Rescheduling under Joint Temporal and Operational Uncertainty.*

- A scheduling method asks: *what is the best order?*
- **Q-Migrate** asks: *does rescheduling help under uncertainty, and at what cost?*

## Five foundational decisions

The framework is defined by five decisions, recorded in [`docs/decisions/log.md`](docs/decisions/log.md):

1. **Unified state model:** `S_t = (Z_t, X_t, R_t, G_t, Q_t, E_t)`, with `Z_forecast` as an absolute date, separate from the passage of time.
2. **Two separate risk indicators:** safety-margin pressure (early warning) and feasibility violation (an actually missed deadline), kept independent.
3. **Corrected no-reschedule path:** the reference path (A) respects the DAG and resource capacity, shifting only descendants and resource-conflicting tasks.
4. **Reservation-aware rescheduler:** freezes running tasks as reservations and re-solves the pending/ready sub-problem.
5. **Five experiments:** D-006-R, D-007, D-008, D-009 and D-010, each with a clear pre-registered expectation.

## Scope

**In scope**

- Dynamic rescheduling under joint temporal and operational uncertainty.
- A state model with separate pressure and violation indicators.
- A Topological + EDF static baseline.
- A reservation-aware dynamic rescheduler.
- Three stability metrics (`S_order`, `S_absolute`, `D_start`).
- Five experiments on a 20-task reference DAG.
- Seven publication figures.

**Out of scope**

- Multiple simultaneous events per experiment.
- Interruption of running tasks.
- DAG sizes beyond 100 tasks (only 20 and 100 are tested).
- Priority override at 100-task scale (D-017 is not a v0.2.0 priority).
- Production deployment.
- A new EDF variant.

Note: D-013 (CAP ∈ {1,2,3}) and D-016 (100-task scalability) were
inside v0.2.0 scope and are closed. D-015 tested a threshold trigger;
see reports/README.md.

## What is measured vs. what is claimed

**Measured in v0.1.0**

- Five experiments: D-006-R, D-007, D-008, D-009, D-010.
- 20 tasks, fixed DAG, a single event per experiment.
- `CAPACITY = 3` (four experiments) and `CAPACITY = 2` (one experiment).
- 40 automated tests passing.

**Analytical (computed, not measured)**

- Per-task pressure and violation breakdown.
- The three stability metrics.
- Resource occupancy traces.

**Not claimed**

- Real-world validation.
- General improvement from dynamic rescheduling.
- Sub-optimality of EDF.
- Production deployment.

## Key results

Across five experiments on a 20-task reference DAG, with scenario **A** = no rescheduling and scenario **B** = reservation-aware rescheduling:

| Experiment | Event | Y | Z | Capacity | B vs. A |
|---|---|:-:|:-:|:-:|---|
| D-006-R | C1 +4 | original | 96 | 3 | **B = A** (neutral) |
| D-007 | B1 +4 | original | 96 | 3 | **B = A** (neutral) |
| D-008 | C1 +4, Z −10 | original | 86 | 3 | **B = A** (neutral) |
| D-009 | C1 +4 | ×2 | 96 | 3 | **B = A** (neutral) |
| D-010 | C1 +4 | ×2 | 96 | 2 | **B ≠ A** (trade-off) |

### D-010: the only non-neutral case

| Metric | A | B | Δ |
|---|:-:|:-:|:-:|
| Makespan | 61 | 61 | 0 |
| Missed tasks | 6 / 20 | 7 / 20 | +1 |
| Cumulative pressure | 4752 | 4582 | −170 |
| Cumulative violation | 3345 | 3023 | −322 |

Task **F2** (independent, resource demand 2) runs at `[20, 24]` in A and is delayed to `[45, 49]` in B, so its final margin moves from `+8` to `−17`. The resource trace shows **no 2-unit window before t = 45**: 19 months at `used = 2/2` and 8 months at `used = 1/2`. The delay is therefore operationally explained by resource scarcity. **The independent contribution of EDF is not isolated** in this experiment.

### Summary

In four of the five scenarios, rescheduling produced the same schedule as the corrected no-reschedule baseline. In the single resource-scarce scenario (`CAPACITY = 2`), it lowered cumulative pressure and violation but cost one additional missed task. These results hold for the tested 20-task DAG and single-event setting only.

## Figures

All figures are stored in `figures/`.

### Figure 1: System model

<p align="center">
  <img src="figures/Figure_01_System_Model.png" alt="Figure 1: System model" width="900">
</p>

> **Figure 1.** The Q-Migrate state `S_t = (Z_t, X_t, R_t, G_t, Q_t, E_t)`. Solid arrows: direct dependencies. Dashed arrows: derived quantities. Cognitive updates modify `Z_t` only; operational events modify `X_t`, `R_t` or `Q_t`; the passage of time reduces `Z_rem` without changing `Z_t`.

### Figure 2: Scheduling architecture (A vs. B)

<p align="center">
  <img src="figures/Figure_02_Architecture.png" alt="Figure 2: Architecture, A vs. B" width="900">
</p>

> **Figure 2.** Two execution paths after an event: A (no rescheduling) and B (rescheduling with reservations). Both converge to a common comparison block.

### Figure 3: Reference DAG

<p align="center">
  <img src="figures/Figure_03_Reference_DAG.png" alt="Figure 3: Reference DAG" width="900">
</p>

> **Figure 3.** Reference 20-task DAG. Nodes are tasks; edges are hard precedence constraints (predecessor to successor). The critical path `C1 → E1 → G1 → H2 → J2` is shown separately in Figure 7.

### Figure 4: Gantt chart, D-006-R (A = B)

<p align="center">
  <img src="figures/Figure_04_Gantt_D006R.png" alt="Figure 4: Gantt chart for D-006-R" width="900">
</p>

> **Figure 4.** D-006-R Gantt chart. Scenarios A and B superimpose exactly (`S_order = 1.0`, `S_absolute = 1.0`, `D_start = 0`). Makespan is 43.

### Figure 5: Resource trace, D-010

<p align="center">
  <img src="figures/Figure_05_Resource_Trace_D010.png" alt="Figure 5: Resource trace for D-010" width="900">
</p>

> **Figure 5.** Resource occupancy in B (`CAPACITY = 2`, Y ×2). There is no 2-unit window before t = 45. F2 runs at `[20, 24]` in A and `[45, 49]` in B; `M_final` moves from `+8` to `−17`.

### Figure 6: Cross-experiment comparison

<p align="center">
  <img src="figures/Figure_06_Cross_Experiment.png" alt="Figure 6: Cross-experiment comparison" width="900">
</p>

> **Figure 6.** At `CAPACITY = 3` (D-006-R to D-009), A and B coincide. At `CAPACITY = 2` (D-010), B shows lower pressure and violation but one extra missed task.

### Figure 7: Critical path

<p align="center">
  <img src="figures/Figure_07_Critical_Path.png" alt="Figure 7: Critical path" width="900">
</p>

> **Figure 7.** The critical path `C1 → E1 → G1 → H2 → J2` binds the makespan. The alternative branch `G2 → H1 → I2 → J2` finishes earlier and does not bind.

## Methodological choices

**Reference instance**

| Parameter | Value |
|---|---|
| Tasks | 20 synthetic migration tasks |
| DAG | Fixed 20-task reference topology |
| `Y` range | [8, 60] (or [16, 120] when doubled) |
| `X` range | [2, 8] |
| Resource demand | {1, 2} |
| `Z_forecast` | 96 |
| Event | C1 +4 at t = 10 |
| `M_safe` | 12 |

**Evaluation protocol**

| Step | Method |
|---|---|
| Comparison | Exact (deterministic) |
| Indicators | Pressure and violation (monthly sub-steps) |
| Stability | `S_order`, `S_absolute`, `D_start` |
| Horizon | Minimum of the A and B makespans |

## Experimental programme

| Experiment | Focus | Sample | Status |
|:-:|---|---|:-:|
| **D-006-R** | C1 delay, Y original, C = 3 | 20 tasks | ✅ Executed |
| **D-007** | B1 delay (non-critical), Y original, C = 3 | 20 tasks | ✅ Executed |
| **D-008** | C1 delay + Z −10, Y original, C = 3 | 20 tasks | ✅ Executed |
| **D-009** | C1 delay, Y ×2, C = 3 | 20 tasks | ✅ Executed |
| **D-010** | C1 delay, Y ×2, C = 2 | 20 tasks | ✅ Executed |

### v0.2.0 experimental series (CLOSED)

| Experiment | Focus | Scenario | Status |
|:-:|---|---|:-:|
| **D-012** | EDF vs F2-first priority @ CAP=2 | 20 tasks, Y×2, C1+4@t=10 | ✅ CLOSED |
| **D-013** | Multi-capacity sweep CAP ∈ {1,2,3} | same DAG, same event | ✅ CLOSED |
| **D-015** | Event-gated threshold rescheduling | same DAG, same event, M_safe=12 | ✅ CLOSED (null timing advantage) |
| **D-016** | 100-task scalability | seed=20261209, CAP=3, T050+4@t=10 | ✅ CLOSED |

See [reports/README.md](reports/README.md) for per-experiment
results, frozen files, and generalization limits.


**Reproducibility snapshot**

| Check | Result |
|---|---|
| Test suite | `40 / 40 passed` |
| Figure scripts | Deterministic (fixed DAG, fixed event) |
| Paper PDF | Generated from Markdown |
| DOI | `10.5281/zenodo.24949611` |

---

## Installation

Requires Python 3.10+.

**From PyPI**

```bash
pip install qmigrate
```

**From source (development)**

```bash
git clone https://github.com/gitdeeper16/qmigrate.git
cd qmigrate
pip install -e ".[dev]"
```

## Quickstart

Run from the repository root so that `src.qmigrate` resolves.

```python
from src.qmigrate.constraints import DependencyGraph
from src.qmigrate.scheduler import schedule
from src.qmigrate.state_model import MigrationTask, SimulationState

# Build a small state
tasks = [
    MigrationTask(task_id="A", Y_data=8, X_initial=4),
    MigrationTask(task_id="B", Y_data=12, X_initial=3),
]
graph = DependencyGraph.from_edges(["A", "B"], [("A", "B")])
state = SimulationState(t=0, Z_forecast=96, tasks=tasks,
                        resources_capacity=3)

# Schedule
sched = schedule(state, graph, required_units={"A": 1, "B": 1})
print(sched.tasks["A"], sched.tasks["B"], sched.makespan)
```

**Reproduce all experiments**

```bash
PYTHONPATH=. python3 scripts/run_event_operational.py       # D-006-R
PYTHONPATH=. python3 scripts/run_event_b1_delay.py          # D-007
PYTHONPATH=. python3 scripts/run_event_combined.py          # D-008
PYTHONPATH=. python3 scripts/run_event_stress.py            # D-009
PYTHONPATH=. python3 scripts/run_d010_resource_scarcity.py  # D-010
```

## Repository structure

```text
Q-Migrate/
├── README.md
├── CHANGELOG.md
├── CITATION.cff
├── LICENSE
├── AUTHORS.md
├── CONTRIBUTING.md
├── INSTALL.md
├── SECURITY.md
├── DEPLOY.md
├── INVENTORY.md
├── OSF_REGISTRATION.md
├── pyproject.toml
├── docker-compose.yml
├── .gitlab-ci.yml
├── .readthedocs.yaml
├── .pre-commit-config.yaml
│
├── docs/
│   ├── decisions/
│   │   ├── log.md               # D-001 ... D-011
│   │   └── summary_v0.1.md
│   ├── manuscript/
│   │   ├── Q-Migrate_Research_Paper_v0.1.0.md
│   │   └── Q-Migrate_Research_Paper_v0.1.0.pdf
│   └── v0.2.0_scope_closure.md      # v0.2.0 scope closure record
│
├── figures/
│   ├── Figure_01_System_Model.png
│   ├── Figure_02_Architecture.png
│   ├── Figure_03_Reference_DAG.png
│   ├── Figure_04_Gantt_D006R.png
│   ├── Figure_05_Resource_Trace_D010.png
│   ├── Figure_06_Cross_Experiment.png
│   └── Figure_07_Critical_Path.png
│
├── reports/
│   ├── README.md                    # index D-012..D-016
│   ├── d012_reference.json          # DERIVED from D-013 (see provenance)
│   ├── d013_frozen.md
│   ├── d013_multi_capacity.json
│   ├── d015_frozen.md
│   ├── d015_threshold_rescheduling.json
│   ├── d015_v2_D2_static.json       # diagnostic only
│   ├── d016_frozen.md
│   └── d016_scalability_100.json
│
├── src/qmigrate/
│   ├── __init__.py
│   ├── state_model.py
│   ├── scheduler.py
│   ├── rescheduler.py
│   ├── constraints.py
│   ├── stability.py
│   └── py.typed
│
├── scripts/
│   ├── run_event_operational.py
│   ├── run_event_b1_delay.py
│   ├── run_event_combined.py
│   ├── run_event_stress.py
│   ├── run_d010_resource_scarcity.py
│   ├── trace_i2.py
│   ├── trace_resources_d010.py
│   ├── check_indicator_distribution.py
│   ├── show_schedule_20.py
│   ├── run_d012_f2_first.py
│   ├── run_d013_multi_capacity.py
│   ├── run_d015_threshold_rescheduling.py
│   ├── trace_d015_t0.py
│   └── run_d016_scalability_100.py
│
└── tests/
    ├── test_state_model.py      # 6 tests
    ├── test_constraints.py      # 6 tests
    ├── test_scheduler.py        # 10 tests
    ├── test_rescheduler.py      # 7 tests
    ├── test_stability.py        # 6 tests
    └── test_apply_delay.py      # 5 tests
```

This is a research framework with executed experiments and a paper. It is not a general-purpose migration scheduler.

## Testing and verification

| Element | Status |
|---|:-:|
| State model | ✅ Complete |
| Two risk indicators (pressure, violation) | ✅ Complete |
| Topological + EDF baseline | ✅ Complete |
| `schedule_with_reservations()` | ✅ Complete |
| Reservation-aware rescheduler | ✅ Complete |
| Three stability metrics | ✅ Complete |
| D-006-R | ✅ Executed |
| D-007 | ✅ Executed |
| D-008 | ✅ Executed |
| D-009 | ✅ Executed |
| D-010 | ✅ Executed |
| D-012 | ✅ Executed (CLOSED) |
| D-013 | ✅ Executed (CLOSED) |
| D-015 | ✅ Executed (CLOSED) |
| D-016 | ✅ Executed (CLOSED) |
| Automated tests | ✅ 40 / 40 passed |
| Figures 1 to 7 | ✅ Generated |
| Paper (PDF + Markdown) | ✅ Published |
| DOI | ✅ 10.5281/zenodo.24949611 |

```bash
pytest tests/ -q
# 40 passed
```

## What this repository does not claim

- ✖ That real-world validation has been done.
- ✖ That DAG sizes beyond 100 tasks have been tested (only 20 and 100 are tested).
- ✖ That multi-event chains have been tested.
- ✖ That priority override has been tested at 100-task scale.
- ✖ That a new EDF variant or scheduling algorithm is proposed.
- ✖ A CRQC date forecast (`Z` is a scenario parameter).
- ✖ Production deployment or operational readiness.
- ✖ A general-purpose migration scheduler.

## Threats to validity

| # | Threat | Description |
|:-:|---|---|
| T1 | Single DAG | 20 tasks, fixed topology. |
| T2 | Single event per experiment | One event at t = 10 per run. |
| T3 | Resource requirements | Restricted to {1, 2}. |
| T4 | EDF contribution to the D-010 trade-off | Not isolated. |
| T5 | Threshold trigger tested only once (D-015) | Crossing coincided with the event; no timing advantage observed. Generalization not claimed. |
| T6 | No interruption of running tasks | Running tasks are frozen only. |
| T7 | `Y`, `X`, `Z` ranges | Restricted to the tested ranges. |

## Related work

| Area | References | Role |
|---|---|---|
| Real-time scheduling | Liu & Layland (1973) | EDF foundations |
| Dynamic rescheduling | Vieira et al. (2003) | Rescheduling triggers and stability |
| Post-quantum migration | Mosca (2018); NIST IR 8547 | Threat framing |
| Constraint-aware migration | GridPQC-Graph (Springer, 2026) | Prior work |
| Quantum-safe planning | ETSI TR 104 016 | Standards |
| Scheduling stability | Herroelen & Leus (2005) | Stability metrics |

## Citation

Machine-readable metadata is in [`CITATION.cff`](CITATION.cff).

**APA**

> Baladi, S. (2026). *Q-Migrate: Dynamic Rescheduling for Quantum-Safe Data Migration under Joint Temporal and Operational Uncertainty* (Version 0.1.0). Zenodo. https://doi.org/10.5281/zenodo.24949611

Alternative DOI (Figshare): <https://doi.org/10.6084/m9.figshare.35249959>
OSF preregistration: <https://doi.org/10.17605/OSF.IO/65TJU>

<details>
<summary><b>BibTeX (paper)</b></summary>

```bibtex
@misc{baladi2026qmigrate,
  author    = {Baladi, Samir},
  title     = {Q-Migrate: Dynamic Rescheduling for Quantum-Safe Data Migration under Joint Temporal and Operational Uncertainty},
  year      = {2026},
  version   = {0.1.0},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.24949611},
  url       = {https://doi.org/10.5281/zenodo.24949611},
  note      = {Alternative DOI (Figshare): 10.6084/m9.figshare.35249959. OSF Preregistration: 10.17605/OSF.IO/65TJU}
}
```

</details>

<details>
<summary><b>BibTeX (Python package)</b></summary>

```bibtex
@misc{baladi2026qmigrate_pypi,
  author       = {Baladi, Samir},
  title        = {{qmigrate}: Python Package for Q-Migrate},
  year         = {2026},
  month        = dec,
  howpublished = {Python Package Index (PyPI)},
  url          = {https://pypi.org/project/qmigrate/},
  note         = {Install: pip install qmigrate. Import name: qmigrate. MIT License.}
}
```

</details>

**Related identifiers**

| Resource | Identifier | Type |
|---|---|:-:|
| Zenodo (Q-Migrate) | [10.5281/zenodo.24949611](https://doi.org/10.5281/zenodo.24949611) | DOI |
| Figshare (Q-Migrate) | [10.6084/m9.figshare.35249959](https://doi.org/10.6084/m9.figshare.35249959) | DOI |
| OSF preregistration | [10.17605/OSF.IO/65TJU](https://doi.org/10.17605/OSF.IO/65TJU) | DOI |
| PyPI | [qmigrate](https://pypi.org/project/qmigrate/) | Package |
| ORCID | [0009-0003-8903-0029](https://orcid.org/0009-0003-8903-0029) | ORCID |

## Author

**Samir Baladi**, Ronin Institute / Rite of Renaissance

| | |
|---|---|
| Email | gitdeeper@gmail.com |
| ORCID | [0009-0003-8903-0029](https://orcid.org/0009-0003-8903-0029) |
| Website (primary) | [gitdeeper16.github.io/qmigrate](https://gitdeeper16.github.io/qmigrate/) |
| Website (backup) | [qmigrate.netlify.app](https://qmigrate.netlify.app/) |
| Mirrors | [GitHub](https://github.com/gitdeeper16/qmigrate) · [GitLab](https://gitlab.com/gitdeeper16/qmigrate) · [Gitea](https://gitea.com/gitdeeper16/qmigrate) · [Codeberg](https://codeberg.org/gitdeeper16/qmigrate) · [Bitbucket](https://bitbucket.org/gitdeeper16/qmigrate) |

## Experiments — status snapshot

The experimental series **D-012 .. D-016 is CLOSED**. For per-experiment
scope, results, frozen files, and generalization limits, see
[reports/README.md](reports/README.md).

| Experiment | Status | Detail |
|------------|--------|--------|
| D-012 | CLOSED | [reports/README.md](reports/README.md#d-012) |
| D-013 | CLOSED | [reports/README.md](reports/README.md#d-013) |
| D-015 | CLOSED | [reports/README.md](reports/README.md#d-015) |
| D-016 | CLOSED | [reports/README.md](reports/README.md#d-016) |

No reopening of D-012..D-016. The open questions listed in
[reports/README.md](reports/README.md) are independent research
opportunities, not commitments.

## License

Documentation and papers: **CC BY 4.0**. Code: **MIT** (see [LICENSE](LICENSE)).

---

<div align="center">

**Q-Migrate v0.1.0**: dynamic rescheduling for quantum-safe data migration.

© 2026 Samir Baladi · Ronin Institute / Rite of Renaissance

DOI: 10.5281/zenodo.24949611 · Figshare: 10.6084/m9.figshare.35249959 · OSF: 10.17605/OSF.IO/65TJU · PyPI: qmigrate · ORCID: 0009-0003-8903-0029

</div>
