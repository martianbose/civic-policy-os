from pathlib import Path

Path("engines/discourse.py").write_text('''from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date
import hashlib
import re
from typing import Any

from engines.friction import _parse_iso_date

ALLOWED_KINDS = {"speech", "monologue", "dialogue_turn"}
ESCALATION_KEYWORDS = ("strike", "walkout", "bandh", "blockade", "curfew", "shutdown")
NEGATION_RE = re.compile(
    r"\\b(?:no|not|never|without|ruled\\s+out|called\\s+off|averted|dismissed)\\b"
)


@dataclass(frozen=True)
class DiscourseRecord:
    utterance_id: str
    kind: str
    thread_id: str | None
    scope_id: str
    scope_type: str
    speaker: str
    observed_date: str
    text_sha256: str
    source_type: str
    source_url: str | None
    language: str
    review_flags: tuple[str, ...]
    negated_mentions: tuple[str, ...]


def compute_text_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _detect_keywords(text: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    lowered = text.lower()
    hits, negated = set(), set()
    for kw in ESCALATION_KEYWORDS:
        for m in re.finditer(rf"\\b{re.escape(kw)}\\b", lowered):
            ctx = lowered[max(0, m.start() - 48) : m.start()]
            if NEGATION_RE.search(ctx):
                negated.add(f"negated_keyword_mention:{kw}")
            else:
                hits.add(f"keyword_hit_unverified:{kw}")
    return tuple(sorted(hits)), tuple(sorted(negated))


def parse_discourse_record(record: dict[str, Any], *, as_of_date: date | str) -> DiscourseRecord:
    kind = str(record.get("kind", "")).strip()
    if kind not in ALLOWED_KINDS:
        raise ValueError(f"Unsupported discourse kind: {kind!r}")
    obs = _parse_iso_date(record.get("observed_date"), "observed_date")
    ref = _parse_iso_date(as_of_date, "as_of_date")
    if (ref - obs).days < 0:
        raise ValueError("Temporal cutoff violation")
    text = str(record.get("text", ""))
    digest = compute_text_sha256(text)
    if record.get("text_sha256") and record["text_sha256"] != digest:
        raise ValueError(f"Transcript hash mismatch for {record.get('utterance_id')}")
    hits, negated = _detect_keywords(text)
    explicit = {str(t).strip() for t in (record.get("review_tags") or []) if str(t).strip()}
    url_raw = record.get("source_url")
    return DiscourseRecord(
        utterance_id=str(record["utterance_id"]),
        kind=kind,
        thread_id=str(record["thread_id"]) if record.get("thread_id") else None,
        scope_id=str(record["scope_id"]),
        scope_type=str(record["scope_type"]),
        speaker=str(record.get("speaker", "unknown")),
        observed_date=obs.isoformat(),
        text_sha256=digest,
        source_type=str(record.get("source_type") or "media_report").strip(),
        source_url=url_raw.strip() if isinstance(url_raw, str) and url_raw.strip() else None,
        language=str(record.get("language") or "en").strip(),
        review_flags=tuple(sorted(set(hits) | explicit)),
        negated_mentions=negated,
    )


def group_dialogues(records: list[DiscourseRecord]) -> dict[str, list[DiscourseRecord]]:
    out: dict[str, list[DiscourseRecord]] = defaultdict(list)
    for r in records:
        if r.kind == "dialogue_turn" and r.thread_id:
            out[r.thread_id].append(r)
    return dict(out)


def build_review_digest(records: list[DiscourseRecord]) -> dict[str, Any]:
    return {
        "total_records": len(records),
        "by_kind": {k: sum(1 for r in records if r.kind == k) for k in sorted(ALLOWED_KINDS)},
        "flagged_for_human_review": sum(1 for r in records if r.review_flags),
        "negated_mention_records": sum(1 for r in records if r.negated_mentions),
        "provenance_audit": [
            {
                "utterance_id": r.utterance_id,
                "source_type": r.source_type,
                "source_url": r.source_url,
                "language": r.language,
                "text_sha256": r.text_sha256,
                "negated_mentions": list(r.negated_mentions),
            }
            for r in records
        ],
        "blocks_trade": False,
        "affects_friction_weights": False,
    }
''', encoding="utf-8")

Path("evals/test_discourse.py").write_text('''import json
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
''', encoding="utf-8")
