# civic-policy-os

civic-policy-os is an open-source, multi-nation policy simulation and decision-support platform for evaluating budgets, drafting policy amendments, and comparing fiscal trade-offs with verifiable provenance. Every run enforces SHA-256 source lockfiles, strict temporal cutoffs, deterministic ledger reconciliation, and explicit out-of-scope boundaries.

## Overview

`civic-policy-os` is an open-source, multi-nation policy simulation and decision-support platform. It helps analysts, researchers, and engineers test government budgets, draft policy amendments, and compare fiscal trade-offs across countries. Every run is tied back to verified data so results stay reproducible and easy to audit:

* **Verifiable data provenance:** Each country pack is locked with SHA-256 checksums (`sources.lock.json`), license details, and source dates. This stops silent edits or unattributed inputs.
* **Strict time cutoffs:** Temporal cutoffs block future data from leaking into historical or baseline runs. Vintage-drift checks also flag when source numbers change between revisions.
* **Deterministic ledger reconciliation:** Built-in checks confirm that budgets balance, intergovernmental transfers match on both sides (transfer symmetry), and off-budget items are clearly disclosed.
* **Explicit scope boundaries:** Engine capability gates show what each country tier supports and flag out-of-scope policy questions instead of guessing.
* **Dual licensing:** The codebase uses the MIT License, while upstream country-pack data follows its own separate licenses (`data/LICENSING.md`).

The repo currently includes fixture packs for **Singapore (`SGP`, Tier 1)** and **India (`IND`, Tier 2)**, along with CLI verifiers, automated `pytest` evaluations, and a GitHub Actions workflow.

## Repository Contents

- LICENSE - MIT License for the software codebase.
- data/LICENSING.md - Dual-licensing policy separating MIT code rights from upstream pack licenses.
- pyproject.toml - Project configuration and pytest marker registration (postmortem).
- .gitignore - Ignores caches, virtual environments, build artifacts, and macOS metadata.
- .github/workflows/verify.yml - GitHub Actions check running lockfile verification and pytest -m postmortem.
- engines/loader.py - Loads country packs, verifies lockfiles, and enforces engine capability gates.
- engines/lockfile.py - Computes SHA-256 digests and validates sources.lock.json entries, licenses, and dates.
- engines/reconcile.py
- `engines/trade.py` — Deterministic buy-vs-produce evaluator and stability risk helper. - Reconciles ledgers, checks transfer symmetry, requires off-budget disclosures, and tracks vintage drift.
- evals/test_committed_packs.py
- `evals/test_trade_eval.py` — Pytest suite for trade evaluation, clamping, and staleness checks. - Pytest suite verifying committed SGP and IND packs.
- scripts/generate_lockfile.py - CLI tool to generate sources.lock.json from pack artifacts.
- scripts/verify_locks.py - CLI verifier returning non-zero on lockfile or cutoff failures.
- packs/SGP/
- `packs/SGP/trade_flows.json` — Singapore bilateral trade flow fixtures and stability context. - Singapore (Tier 1) fixture pack (manifest.json, ledger.json, tax_schema.json, transfers.json, sources.lock.json).
- packs/IND/
- `packs/IND/trade_flows.json` — India bilateral trade flow fixtures and stability context. - India (Tier 2) fixture pack (manifest.json, ledger.json, tax_schema.json, transfers.json, sources.lock.json).

## Quickstart

PYTHONPATH=. python scripts/verify_locks.py --packs-dir packs
PYTHONPATH=. pytest evals -m postmortem -v
