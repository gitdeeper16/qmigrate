# Q-Migrate Repository Inventory

**Q-Migrate: Dynamic Rescheduling for Quantum-Safe Data Migration under Joint Temporal and Operational Uncertainty**

Version: 0.1.0
Date: 2026-12-08

---

## Core code (src/qmigrate/)

| File | Purpose |
|------|---------|
| `__init__.py` | Package entry point |
| `state_model.py` | State model `S_t`; pressure and violation indicators |
| `scheduler.py` | Topological + EDF baseline; `schedule_with_reservations` |
| `rescheduler.py` | Reservation-aware dynamic rescheduler |
| `constraints.py` | `DependencyGraph`, `ResourceAllocator` |
| `stability.py` | Three stability metrics: `S_order`, `S_absolute`, `D_start` |
| `py.typed` | PEP 561 type marker |

## Tests (tests/)

| File | Tests |
|------|-------|
| `test_state_model.py` | 6 |
| `test_constraints.py` | 6 |
| `test_scheduler.py` | 10 |
| `test_rescheduler.py` | 7 |
| `test_stability.py` | 6 |
| `test_apply_delay.py` | 5 |
| **Total** | **40** |

## Experiment scripts (scripts/)

| File | Experiment |
|------|------------|
| `run_event_operational.py` | D-006-R |
| `run_event_b1_delay.py` | D-007 |
| `run_event_combined.py` | D-008 |
| `run_event_stress.py` | D-009 |
| `run_d010_resource_scarcity.py` | D-010 |
| `trace_i2.py` | Diagnostic (I2) |
| `trace_resources_d010.py` | Diagnostic (D-010 resource occupancy) |
| `trace_f2.py` | Diagnostic (F2) |
| `check_indicator_distribution.py` | Diagnostic (indicator accumulation) |
| `show_schedule_20.py` | Diagnostic (baseline Gantt) |

## Figures (figures/)

| File | Description |
|------|-------------|
| `Figure_01_System_Model.png` | State model diagram |
| `Figure_02_Architecture.png` | A vs B architecture |
| `Figure_03_Reference_DAG.png` | 20-task DAG |
| `Figure_04_Gantt_D006R.png` | D-006-R Gantt (A = B) |
| `Figure_05_Resource_Trace_D010.png` | D-010 resource occupancy |
| `Figure_06_Cross_Experiment.png` | Cross-experiment comparison |
| `Figure_07_Critical_Path.png` | Critical path C1 -> E1 -> G1 -> H2 -> J2 |

## Documentation (docs/)

| Path | Content |
|------|---------|
| `docs/decisions/log.md` | D-001 .. D-011 |
| `docs/decisions/summary_v0.1.md` | Five-experiment summary |
| `docs/manuscript/Q-Migrate_Research_Paper_v0.1.0.md` | Paper (Markdown) |
| `docs/manuscript/Q-Migrate_Research_Paper_v0.1.0.pdf` | Paper (PDF) |

## Root files

| File | Purpose |
|------|---------|
| `README.md` | Project overview |
| `AUTHORS.md` | Author and contributor info |
| `CHANGELOG.md` | Release notes |
| `CITATION.cff` | Citation metadata |
| `CONTRIBUTING.md` | Contribution guide |
| `DEPLOY.md` | Deployment guide |
| `INSTALL.md` | Installation guide |
| `LICENSE` | Dual license (MIT + CC BY 4.0) |
| `SECURITY.md` | Security policy |
| `pyproject.toml` | Build and package metadata |
| `docker-compose.yml` | Container definition |
| `.gitlab-ci.yml` | CI pipeline |
| `.pre-commit-config.yaml` | Pre-commit hooks |
| `.readthedocs.yaml` | ReadTheDocs configuration |

---

## Frozen state

All results are frozen for manuscript preparation (D-011).
Any change to `scheduler.py`, `rescheduler.py`, `state_model.py`,
`stability.py`, or the experiment scripts requires a new version number.

---

© 2026 Samir Baladi · Ronin Institute / Rite of Renaissance
