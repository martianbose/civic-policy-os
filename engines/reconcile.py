from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class LedgerItem:
    code: str
    tier: str
    amount: float
    published_at: str
    vintage: str
    is_transfer_out: bool = False
    is_transfer_in: bool = False
    explicit_disclosure: bool = True


@dataclass(frozen=True)
class ReconciliationReport:
    ok: bool
    errors: list[str]
    warnings: list[str]
    vintage_deltas: dict[str, float]


def reconcile_pack_ledger(
    items: Iterable[LedgerItem],
    reported_total: float,
    as_of_date: str,
    tolerance: float = 1e-6,
    previous_vintages: dict[str, float] | None = None,
    strict_transfers: bool = False,
    strict_vintage_drift: bool = False,
) -> ReconciliationReport:
    rows = list(items)
    errors: list[str] = []
    warnings: list[str] = []
    vintage_deltas: dict[str, float] = {}

    leaked = [r.code for r in rows if r.published_at > as_of_date]
    if leaked:
        errors.append(f"Temporal leakage detected past {as_of_date}: {sorted(leaked)}")

    unlisted = [r.code for r in rows if r.tier == "off_budget" and not r.explicit_disclosure]
    if unlisted:
        errors.append(f"Off-budget items missing explicit disclosure: {sorted(unlisted)}")

    on_budget = [r for r in rows if r.tier != "off_budget"]
    computed_total = sum(r.amount for r in on_budget)
    if abs(computed_total - reported_total) > tolerance:
        errors.append(f"Ledger mismatch: sum={computed_total:.6f} vs reported={reported_total:.6f}")

    transfers_out = sum(r.amount for r in rows if r.is_transfer_out)
    transfers_in = sum(r.amount for r in rows if r.is_transfer_in)
    if abs(transfers_out - transfers_in) > tolerance:
        msg = f"Transfer asymmetry: out={transfers_out:.6f}, in={transfers_in:.6f}"
        (errors if strict_transfers else warnings).append(msg)

    prev = previous_vintages or {}
    for r in rows:
        if r.code in prev and abs(r.amount - prev[r.code]) > tolerance:
            delta = r.amount - prev[r.code]
            vintage_deltas[r.code] = delta
            msg = f"Vintage drift on {r.code} ({r.vintage}): delta={delta:+.6f}"
            (errors if strict_vintage_drift else warnings).append(msg)

    return ReconciliationReport(len(errors) == 0, errors, warnings, vintage_deltas)
