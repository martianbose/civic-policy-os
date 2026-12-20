import json
from pathlib import Path
import pytest

from engines.commotion import recommend_mitigation
from engines.discourse import build_review_digest, group_dialogues, parse_discourse_record


def test_discourse_kinds_grouping_and_non_blocking_digest():
    lines = [
        json.loads(line)
        for line in Path("packs/IND/discourse_log.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    parsed = [parse_discourse_record(r, as_of_date="2026-12-20") for r in lines]
    digest = build_review_digest(parsed)
    threads = group_dialogues(parsed)

    assert digest["by_kind"]["speech"] == 1
    assert digest["by_kind"]["monologue"] == 1
    assert digest["by_kind"]["dialogue_turn"] == 2
    assert digest["blocks_trade"] is False
    assert digest["affects_friction_weights"] is False
    assert list(threads.keys()) == ["DLG-NCR-01"]
    assert len(threads["DLG-NCR-01"]) == 2

    # Escalation keywords in a speech/monologue must not trigger a trade block on their own
    plan = recommend_mitigation({"supply_risk_score": 0.2}, [])
    assert plan.blocks_trade is False


def test_discourse_future_date_and_hash_mismatch_guards():
    future = {
        "utterance_id": "DISC-FUT",
        "kind": "monologue",
        "scope_id": "IND-WB",
        "scope_type": "state",
        "observed_date": "2026-12-25",
        "text": "Future remark.",
    }
    with pytest.raises(ValueError, match="Temporal cutoff violation"):
        parse_discourse_record(future, as_of_date="2026-12-20")

    tampered = {
        "utterance_id": "DISC-BAD",
        "kind": "speech",
        "scope_id": "IND-WB",
        "scope_type": "state",
        "observed_date": "2026-12-19",
        "text": "Original text.",
        "text_sha256": "0" * 64,
    }
    with pytest.raises(ValueError, match="hash mismatch"):
        parse_discourse_record(tampered, as_of_date="2026-12-20")
