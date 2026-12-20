from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any

from engines.loader import CountryPack


@dataclass(frozen=True)
class PolicyMemo:
    run_id: str
    iso3: str
    pack_fidelity: str
    as_of_date: str
    out_of_scope_boundaries: tuple[str, ...]
    citations: tuple[str, ...]
    summary: str
    figures: dict[str, float]
    metadata: dict[str, Any]


def export_memo(
    pack: CountryPack,
    summary: str,
    figures: dict[str, float],
    citations: list[str] | tuple[str, ...],
    run_id: str | None = None,
) -> PolicyMemo:
    cleaned_citations = tuple(c.strip() for c in citations if c and c.strip())
    payload = {
        "iso3": pack.iso3,
        "fidelity": pack.fidelity_tier,
        "as_of_date": pack.as_of_date,
        "summary": summary,
        "figures": figures,
        "citations": cleaned_citations,
    }
    computed_run_id = run_id or hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()[:12]

    return PolicyMemo(
        run_id=computed_run_id,
        iso3=pack.iso3,
        pack_fidelity=pack.fidelity_tier,
        as_of_date=pack.as_of_date,
        out_of_scope_boundaries=tuple(pack.out_of_scope_boundaries),
        citations=cleaned_citations,
        summary=summary,
        figures=dict(figures),
        metadata={
            "currency": pack.currency,
            "reported_total": pack.reported_total,
            "lock_digest_count": pack.lock_digest_count,
        },
    )
