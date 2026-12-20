from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from engines.lockfile import verify_sources_lock


@dataclass(frozen=True)
class CountryPack:
    iso3: str
    name: str
    fidelity_tier: str
    supported_engines: tuple[str, ...]
    currency: str
    as_of_date: str
    reported_total: float
    tax_brackets: list[dict]
    transfers: list[dict]
    ledger: list[dict]
    out_of_scope_boundaries: list[str]
    lock_digest_count: int


def load_pack(
    pack_dir: Path,
    requested_engine: str,
    allow_synthetic_equity: bool = False,
    verify_locks: bool = True,
) -> CountryPack:
    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    as_of_date = manifest["as_of_date"]

    lock_count = 0
    if verify_locks:
        res = verify_sources_lock(pack_dir=pack_dir, as_of_date=as_of_date)
        if not res.ok:
            raise ValueError(f"Lockfile failed for {manifest['iso3']}: " + "; ".join(res.errors))
        lock_count = res.verified_entries

    if requested_engine not in manifest["supported_engines"]:
        if not (requested_engine == "equity_audit" and allow_synthetic_equity):
            raise PermissionError(
                f"Pack {manifest['iso3']} does not support '{requested_engine}'."
            )

    ledger = json.loads((pack_dir / "ledger.json").read_text(encoding="utf-8"))
    tax_schema = json.loads((pack_dir / "tax_schema.json").read_text(encoding="utf-8"))
    transfers = json.loads((pack_dir / "transfers.json").read_text(encoding="utf-8"))

    return CountryPack(
        iso3=manifest["iso3"],
        name=manifest["name"],
        fidelity_tier=manifest["fidelity_tier"],
        supported_engines=tuple(manifest["supported_engines"]),
        currency=manifest["currency"],
        as_of_date=as_of_date,
        reported_total=float(manifest["reported_total"]),
        tax_brackets=tax_schema.get("brackets", []),
        transfers=transfers.get("flows", []),
        ledger=ledger,
        out_of_scope_boundaries=list(manifest["out_of_scope_boundaries"]),
        lock_digest_count=lock_count,
    )
