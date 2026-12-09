# Q-Migrate Installation

**Q-Migrate: Dynamic Rescheduling for Quantum-Safe Data Migration under Joint Temporal and Operational Uncertainty**

Version: 0.1.0
Repository: github.com/gitdeeper16/qmigrate

---

## System Requirements

- Python: 3.10 or newer
- OS: Linux, macOS, or Windows (WSL2)
- RAM: 1 GB
- Storage: 50 MB

---

## Installation

### From source (development)

```bash
git clone https://github.com/gitdeeper16/qmigrate.git
cd qmigrate
pip install -e ".[dev]"
```

Dependencies

· numpy>=1.26.0
· pytest>=8.0.0 (for tests)

---

Verification

```bash
# Verify import
python -c "import src.qmigrate; print('qmigrate OK')"

# Run all tests
pytest tests/ -v
# Expected: 40 passed
```

---

Quick Check

```bash
# Run all five experiments (deterministic)
PYTHONPATH=. python3 scripts/run_event_operational.py
PYTHONPATH=. python3 scripts/run_event_b1_delay.py
PYTHONPATH=. python3 scripts/run_event_combined.py
PYTHONPATH=. python3 scripts/run_event_stress.py
PYTHONPATH=. python3 scripts/run_d010_resource_scarcity.py
```

---

© 2026 Samir Baladi · Ronin Institute / Rite of Renaissance
