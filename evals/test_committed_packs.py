from pathlib import Path
import pytest

from engines.loader import load_pack
from engines.reconcile import LedgerItem, reconcile_pack_ledger

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.postmortem
@pytest.mark.parametrize(("iso3", "engine", "block_equity"), [("SGP", "equity_audit", False), ("IND", "budget_sim", True)])
def test_committed_packs(iso3: str, engine: str, block_equity: bool):
    pack_dir = REPO_ROOT / "packs" / iso3
    pack = load_pack(pack_dir, requested_engine=engine, verify_locks=True)
    assert pack.lock_digest_count == 4

    report = reconcile_pack_ledger(
        [LedgerItem(**row) for row in pack.ledger],
        reported_total=pack.reported_total,
        as_of_date=pack.as_of_date,
        strict_transfers=True,
        strict_vintage_drift=True,
    )
    assert report.ok, report.errors

    if block_equity:
        with pytest.raises(PermissionError):
            load_pack(pack_dir, requested_engine="equity_audit", verify_locks=True)
