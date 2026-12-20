from __future__ import annotations

from dataclasses import dataclass

from engines.memo_exporter import PolicyMemo

FORBIDDEN_PHRASES = (
    "guaranteed political outcome",
    "automated oracle",
    "no uncertainty remains",
)


@dataclass(frozen=True)
class GuardResult:
    ok: bool
    violations: list[str]


def check_narrative_guard(memo: PolicyMemo) -> GuardResult:
    violations: list[str] = []
    if not memo.citations:
        violations.append("Memo missing provenance citations.")
    if not memo.out_of_scope_boundaries:
        violations.append("Memo missing out-of-scope boundary disclosures.")
    if not memo.as_of_date:
        violations.append("Memo missing as_of_date cutoff.")
    lowered = memo.summary.lower()
    for phrase in FORBIDDEN_PHRASES:
        if phrase in lowered:
            violations.append(f"Forbidden narrative claim detected: '{phrase}'.")
    return GuardResult(ok=len(violations) == 0, violations=violations)
