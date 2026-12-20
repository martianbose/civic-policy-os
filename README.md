# civic-policy-os

`civic-policy-os` is an open-source, multi-nation policy simulation and decision-support platform. It helps analysts, researchers, and engineers test government budgets, draft policy amendments, compare fiscal trade-offs, evaluate bilateral resource imports, and track civil-commotion or corridor disruptions against verified data.

## Overview

Every run is tied to auditable inputs and strict boundaries so results remain reproducible and easy to verify:

* **Verifiable data provenance:** Each country pack records SHA-256 checksums (`sources.lock.json`), license metadata, and source dates to prevent silent edits or unattributed inputs.
* **Strict time cutoffs and future-date guards:** Temporal cutoffs block future observations from leaking into historical or baseline runs, vintage-drift checks flag revision changes, and freshness checks warn or fail when verification dates go stale.
* **Deterministic ledger reconciliation:** Built-in checks verify balanced budgets, intergovernmental transfer symmetry, and clear disclosure of off-budget items.
* **Explicit scope boundaries:** Capability gates show what each country tier supports and flag out-of-scope policy questions instead of guessing.
* **Bilateral trade & buy-vs-produce evaluation:** Optional per-pack trade fixtures model foreign unit prices, FX rates, tariffs, shipping costs, domestic production costs, and supply-risk scores to produce deterministic `buy`, `caution`, or `produce_domestically` verdicts.
* **Civil commotion tracking & mitigation:** Append-only incident logs track strikes, riots, blockades, and work-hindrance days, while the mitigation engine recommends rerouting, dual sourcing, or strategic reserve draws.
* **Observable friction, corridor & UT telemetry:** Replaces subjective morale labels with weighted sub-indices (transit/port delay hours, dispute pendency, wage-revision lag, and violence share), exponential time-decay, source-confidence weighting, peaceful-demo guards, and separate `state`, `ut`, and `corridor` scopes.
* **Dual licensing:** Software code uses the MIT License, while upstream country-pack data follows its own separate licenses (`data/LICENSING.md`).

The repository includes fixture packs for **Singapore (`SGP`, Tier 1)** and **India (`IND`, Tier 2)**, CLI lockfile verifiers, `pytest` evaluation suites, and a GitHub Actions workflow.

## Repository Contents

| Path | Purpose |
|---|---|
| `LICENSE` | MIT License for the software codebase. |
| `data/LICENSING.md` | Licensing rules and attribution notes for upstream country-pack data. |
| `pyproject.toml` | Project metadata, dependencies, and `pytest` configuration. |
| `engines/loader.py` | Pack loader and capability gates for country tiers and optional modules. |
| `engines/lockfile.py` | SHA-256 lockfile parsing, verification, and temporal cutoff enforcement. |
| `engines/reconcile.py` | Deterministic ledger balancing, transfer symmetry, and vintage-drift checks. |
| `engines/trade.py` | Buy-vs-produce trade evaluator, stability risk adjustments, and staleness warnings. |
| `engines/commotion.py` | Civil-commotion incident summaries and mitigation planning wired to friction readings. |
| `engines/friction.py` | Observable friction scoring, half-life decay, confidence weighting, and future-date guards. |
| `scripts/generate_lockfile.py` | CLI helper to generate or refresh pack `sources.lock.json` checksums. |
| `scripts/verify_locks.py` | CLI verifier confirming pack files match locked hashes and cutoffs. |
| `packs/SGP/` | Singapore fixture pack (`ledger.json`, `tax_schema.json`, `transfers.json`, `trade_flows.json`, `civil_commotion_log.json`, `sources.lock.json`). |
| `packs/IND/` | India fixture pack (`ledger.json`, `tax_schema.json`, `transfers.json`, `trade_flows.json`, `civil_commotion_log.json`, `friction_telemetry.json`, `sources.lock.json`). |
| `evals/test_committed_packs.py` | End-to-end checks for committed country packs and reconciliation rules. |
| `evals/test_trade_eval.py` | Unit tests for trade verdicts, risk clamping, missing context, and staleness cutoffs. |
| `evals/test_commotion.py` | Unit tests for incident summarization and mitigation recommendations. |
| `evals/test_friction.py` | Tests for corridor/UT separation, decay math, future-date guards, and lockfile verification. |
| `.github/workflows/` | Automated CI checks running lockfile verification and `pytest` suites. |

## Quickstart

```bash
# 1. Verify pack lockfiles and checksums
PYTHONPATH=. python scripts/verify_locks.py --packs-dir packs

# 2. Run the evaluation suites
PYTHONPATH=. pytest -v

# 3. Run postmortem-marked checks
PYTHONPATH=. pytest evals -m postmortem -v
```

## Updating Locks After Data Edits

Whenever you edit a pack's `trade_flows.json`, `civil_commotion_log.json`, or `friction_telemetry.json`, refresh its `sources.lock.json` and re-run `scripts/verify_locks.py` before committing so CI stays green.
