# Security Policy — Q-Migrate

## Supported Versions

| Version | Supported |
|---------|-----------|
| 0.1.x   | ✅        |
| < 0.1   | ❌        |

## Reporting a Vulnerability

If you find a security vulnerability in Q-Migrate, please report it privately.

Do not open a public GitHub issue.

Contact: gitdeeper@gmail.com

Please include:

- A clear description
- Steps to reproduce
- Affected version(s)
- Any suggested fix

We aim to respond within 7 days.

## Scope

Q-Migrate is an analytical research framework. It models migration
scheduling under joint temporal and operational uncertainty, computes two
risk indicators (pressure, violation), and evaluates dynamic rescheduling
on a fixed 20-task DAG.

It does not:

- Make network connections
- Collect or store personal data
- Execute untrusted code
- Persist any external state

## Known Limitations

- The 20-task DAG is a reference scenario, not real migration workload.
- All experiments use fixed events and deterministic scheduling.
- The package is a research framework for studying decision stability
  under uncertainty, not a production scheduler.
- Results (neutrality at C=3, tradeoff at C=2) are properties of the
  tested formulation on the tested DAG; they are not universal empirical
  claims about real-world migration.

---

© 2026 Samir Baladi · Ronin Institute / Rite of Renaissance
