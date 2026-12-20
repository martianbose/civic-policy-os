# civic-policy-os

civic-policy-os is an open-source, multi-nation policy simulation and decision-support platform for evaluating budgets, drafting policy amendments, and comparing fiscal trade-offs with verifiable provenance. Every run enforces SHA-256 source lockfiles, strict temporal cutoffs, deterministic ledger reconciliation, and explicit out-of-scope boundaries.

## Repository Contents

- LICENSE - MIT License for the software codebase.
- data/LICENSING.md - Dual-licensing policy separating MIT code rights from upstream pack licenses.
- pyproject.toml - Project configuration and pytest marker registration (postmortem).
- .gitignore - Ignores caches, virtual environments, build artifacts, and macOS metadata.
- .github/workflows/verify.yml - GitHub Actions check running lockfile verification and pytest -m postmortem.
- engines/loader.py - Loads country packs, verifies lockfiles, and enforces engine capability gates.
- engines/lockfile.py - Computes SHA-256 digests and validates sources.lock.json entries, licenses, and dates.
- engines/reconcile.py - Reconciles ledgers, checks transfer symmetry, requires off-budget disclosures, and tracks vintage drift.
- evals/test_committed_packs.py - Pytest suite verifying committed SGP and IND packs.
- scripts/generate_lockfile.py - CLI tool to generate sources.lock.json from pack artifacts.
- scripts/verify_locks.py - CLI verifier returning non-zero on lockfile or cutoff failures.
- packs/SGP/ - Singapore (Tier 1) fixture pack (manifest.json, ledger.json, tax_schema.json, transfers.json, sources.lock.json).
- packs/IND/ - India (Tier 2) fixture pack (manifest.json, ledger.json, tax_schema.json, transfers.json, sources.lock.json).

## Quickstart

PYTHONPATH=. python scripts/verify_locks.py --packs-dir packs
PYTHONPATH=. pytest evals -m postmortem -v
