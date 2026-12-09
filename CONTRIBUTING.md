# Contributing to Q-Migrate

**Q-Migrate: Dynamic Rescheduling for Quantum-Safe Data Migration under Joint Temporal and Operational Uncertainty**

---

## Code of Conduct

By participating, you agree to abide by our [Code of Conduct](CODE_OF_CONDUCT.md).

---

## Getting Started

1. Fork the repository:
   ```bash
   git clone https://github.com/gitdeeper16/qmigrate.git
   cd qmigrate
```

2. Install in editable mode:
   ```bash
   pip install -e ".[dev]"
   ```
3. Run the tests:
   ```bash
   pytest tests/ -v
   ```

---

Development Workflow

· Branch from main for every change.
· Tests must pass before opening a PR.
· Commits should be atomic and well-described.
· PRs should reference an issue when possible.

---

Contributing to the Analysis

The five experiments (D-006-R to D-010) are reproducible from the code:

· D-006-R: scripts/run_event_operational.py (C1 delay, Y orig, C=3).
· D-007:   scripts/run_event_b1_delay.py (B1 delay, Y orig, C=3).
· D-008:   scripts/run_event_combined.py (C1 + Z-10, Y orig, C=3).
· D-009:   scripts/run_event_stress.py (C1 delay, Yx2, C=3).
· D-010:   scripts/run_d010_resource_scarcity.py (C1 delay, Yx2, C=2).

All scripts use the fixed 20-task DAG from run_event_operational.SCENARIO
and are deterministic.

---

© 2026 Samir Baladi · Ronin Institute / Rite of Renaissance
