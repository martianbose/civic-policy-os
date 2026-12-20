from __future__ import annotations

from dataclasses import dataclass

from engines.loader import CountryPack
from engines.memo_exporter import PolicyMemo


@dataclass(frozen=True)
class SemanticGuardResult:
    ok: bool
    errors: list[str]


def check_semantic_guard(memo: PolicyMemo, pack: CountryPack, tolerance: float = 1e-6) -> SemanticGuardResult:
    errors: list[str] = []
    if memo.iso3 != pack.iso3:
        errors.append(f"Cross-pack bleed: memo iso3={memo.iso3} vs pack iso3={pack.iso3}")
    if memo.as_of_date != pack.as_of_date:
        errors.append(f"Cutoff mismatch: memo={memo.as_of_date} vs pack={pack.as_of_date}")
    ledger_codes = {row["code"]: float(row["amount"]) for row in pack.ledger}
    for key, claimed in memo.figures.items():
        if key == "reported_total":
            if abs(claimed - pack.reported_total) > tolerance:
                errors.append(f"reported_total mismatch: {claimed} vs {pack.reported_total}")
        elif key in ledger_codes:
            if abs(claimed - ledger_codes[key]) > tolerance:
                errors.append(f"Ledger figure mismatch on {key}: {claimed} vs {ledger_codes[key]}")
        else:
            errors.append(f"Uncited or unknown memo figure: {key}")
    return SemanticGuardResult(ok=len(errors) == 0, errors=errors)
