from pathlib import Path
import pytest

from engines.loader import load_pack
from engines.memo_exporter import export_memo
from engines.reconcile import LedgerItem, reconcile_pack_ledger
from evals.narrative_guard import check_narrative_guard
from evals.nli_judge_adapter import build_judge_metadata, verify_judge_metadata
from evals.semantic_guard import check_semantic_guard

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.postmortem
def test_memo_guards_and_cross_pack_isolation():
    sgp = load_pack(REPO_ROOT / "packs" / "SGP", requested_engine="budget_sim", verify_locks=True)
    ind = load_pack(REPO_ROOT / "packs" / "IND", requested_engine="budget_sim", verify_locks=True)

    memo = export_memo(
        pack=sgp,
        summary="SGD 100.0 GST baseline as of 2025-02-01.",
        figures={"reported_total": 100.0, "GST": 100.0},
        citations=["SGP_ledger:FY25-BE"],
    )
    assert check_narrative_guard(memo).ok
    assert check_semantic_guard(memo, sgp).ok
    assert not check_semantic_guard(memo, ind).ok


@pytest.mark.postmortem
def test_vintage_drift_and_judge_digest():
    ind = load_pack(REPO_ROOT / "packs" / "IND", requested_engine="budget_sim", verify_locks=True)
    prior_vintages = {"U_OWN_REV": 55.0, "U_TRF_OUT": 40.0, "S_GRT": 40.0}

    report = reconcile_pack_ledger(
        [LedgerItem(**row) for row in ind.ledger],
        reported_total=ind.reported_total,
        as_of_date=ind.as_of_date,
        previous_vintages=prior_vintages,
        strict_transfers=True,
        strict_vintage_drift=False,
    )
    assert report.ok
    assert report.vintage_deltas == {"U_OWN_REV": 5.0}

    rubric = {"rules": ["no_lookahead", "cite_sources"]}
    meta = build_judge_metadata("nli-local", "v1.0.0", rubric)
    assert verify_judge_metadata(meta, meta.spec_digest)
    assert not verify_judge_metadata(meta, "0" * 64)
