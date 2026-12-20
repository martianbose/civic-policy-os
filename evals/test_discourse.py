import json
from pathlib import Path
import pytest
from engines.commotion import recommend_mitigation
from engines.discourse import build_review_digest, group_dialogues, parse_discourse_record

def test_ind_and_sgp_discourse_parity_and_provenance():
    for pack in ("IND", "SGP"):
        rows = [json.loads(l) for l in Path(f"packs/{pack}/discourse_log.jsonl").read_text().splitlines() if l.strip()]
        recs = [parse_discourse_record(r, as_of_date="2026-12-20") for r in rows]
        digest = build_review_digest(recs)
        assert digest["blocks_trade"] is False and digest["affects_friction_weights"] is False
        assert len(digest["provenance_audit"]) == len(recs)
    ind_recs = [parse_discourse_record(json.loads(l), as_of_date="2026-12-20") for l in Path("packs/IND/discourse_log.jsonl").read_text().splitlines() if l.strip()]
    assert list(group_dialogues(ind_recs).keys()) == ["DLG-NCR-01"]
    assert recommend_mitigation({"supply_risk_score": 0.2}, []).blocks_trade is False

def test_negation_vs_unverified_hit_and_guards():
    denied = parse_discourse_record({"utterance_id": "D1", "kind": "speech", "scope_id": "SGP-SG", "scope_type": "state", "observed_date": "2026-12-19", "source_type": "bulletin", "source_url": "https://example.org/d1", "language": "en", "text": "No strike planned and blockade ruled out."}, as_of_date="2026-12-20")
    assert denied.review_flags == () and set(denied.negated_mentions) == {"negated_keyword_mention:strike", "negated_keyword_mention:blockade"}
    hit = parse_discourse_record({"utterance_id": "D2", "kind": "monologue", "scope_id": "IND-WB", "scope_type": "state", "observed_date": "2026-12-19", "text": "Walkout announced."}, as_of_date="2026-12-20")
    assert hit.review_flags == ("keyword_hit_unverified:walkout",) and hit.source_url is None
    with pytest.raises(ValueError, match="cutoff"):
        parse_discourse_record({"utterance_id": "F1", "kind": "speech", "scope_id": "IND-WB", "scope_type": "state", "observed_date": "2026-12-25", "text": "x"}, as_of_date="2026-12-20")
    with pytest.raises(ValueError, match="hash mismatch"):
        parse_discourse_record({"utterance_id": "H1", "kind": "speech", "scope_id": "IND-WB", "scope_type": "state", "observed_date": "2026-12-19", "text": "x", "text_sha256": "0" * 64}, as_of_date="2026-12-20")
