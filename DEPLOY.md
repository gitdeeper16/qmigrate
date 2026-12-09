# Q-Migrate Deployment Guide

**Q-Migrate: Dynamic Rescheduling for Quantum-Safe Data Migration under Joint Temporal and Operational Uncertainty**

Version: 0.1.0
Repository: github.com/gitdeeper16/qmigrate
DOI: 10.5281/zenodo.24949611

---

## Overview

Q-Migrate is a **research framework**, not a production service. It does not
run a server, expose an API, or accept user traffic. It is a Python package
that models migration scheduling, computes two risk indicators (pressure,
violation), and evaluates dynamic rescheduling on a fixed 20-task DAG.

The deployment guide describes how to install, run, and verify the
framework, not how to scale it.

---

## Requirements

| Component | Version |
|-----------|---------|
| Python    | 3.10+   |
| OS        | Linux, macOS, Windows (WSL2) |
| RAM       | 1 GB    |
| Storage   | 50 MB   |

Dependencies (from `requirements.txt`):

- numpy >= 1.26.0
- pytest >= 8.0.0 (development)

---

## Local Installation

### From source

```bash
git clone https://github.com/gitdeeper16/qmigrate.git
cd qmigrate
pip install -e ".[dev]"
```

Verification

```bash
python -c "import src.qmigrate; print('qmigrate OK')"
```

Run the test suite

```bash
pytest tests/ -v
```

Expected: 40 passed.

---

Reproducing the Experiments

All five experiments are deterministic.

```bash
PYTHONPATH=. python3 scripts/run_event_operational.py     # D-006-R
PYTHONPATH=. python3 scripts/run_event_b1_delay.py        # D-007
PYTHONPATH=. python3 scripts/run_event_combined.py        # D-008
PYTHONPATH=. python3 scripts/run_event_stress.py          # D-009
PYTHONPATH=. python3 scripts/run_d010_resource_scarcity.py # D-010
```

---

Regenerating the Figures

The seven figures of the paper are in figures/.

```bash
ls figures/Figure_*.png
```

Expected:

· Figure_01_System_Model.png
· Figure_02_Architecture.png
· Figure_03_Reference_DAG.png
· Figure_04_Gantt_D006R.png
· Figure_05_Resource_Trace_D010.png
· Figure_06_Cross_Experiment.png
· Figure_07_Critical_Path.png

---

Repository Layout

```
Q-Migrate/
|-- src/qmigrate/           Python package
|   |-- state_model.py
|   |-- scheduler.py
|   |-- rescheduler.py
|   |-- constraints.py
|   `-- stability.py
|-- tests/                  40 automated tests
|-- scripts/                Experiment + diagnostic scripts
|-- figures/                7 figures (PNG)
|-- docs/
|   |-- decisions/          D-001 .. D-011
|   `-- manuscript/         Paper (MD + PDF)
`-- README.md, CITATION.cff, LICENSE, AUTHORS.md
```

---

Reproducibility Checklist

☑ Python 3.10+
☑ All dependencies pinned in requirements.txt
☑ All experiments deterministic (fixed DAG, fixed event)
☑ All tests passing (40/40)
☑ Figures in figures/ (PNG, 1408x768)
☑ Paper PDF generated (docs/manuscript/)

---

© 2026 Samir Baladi · Ronin Institute / Rite of Renaissance
