from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date
import hashlib
from typing import Any

from engines.friction import _parse_iso_date

ALLOWED_KINDS = {"speech", "monologue", "dialogue_turn"}
ESCALATION_KEYWORDS = (
    "strike",
    "walkout",
    "bandh",
    "blockade",
    "curfew",
    "shutdown",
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
    review_flags: tuple[str, ...]


def compute_text_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def parse_discourse_record(
    record: dict[str, Any],
    *,
    as_of_date: date | str,
) -> DiscourseRecord:
    """Validate provenance/cutoff for a speech, monologue, or dialogue turn."""
    kind = str(record.get("kind", "")).strip()
    if kind not in ALLOWED_KINDS:
        raise ValueError(f"Unsupported discourse kind: {kind!r}")

    obs_raw = record.get("observed_date")
    if not obs_raw:
        raise ValueError("Missing required observed_date on discourse record")

    obs = _parse_iso_date(obs_raw, "observed_date")
    ref = _parse_iso_date(as_of_date, "as_of_date")
    if (ref - obs).days < 0:
        raise ValueError(
            f"Temporal cutoff violation: observed_date ({obs.isoformat()}) is after as_of_date ({ref.isoformat()})"
        )

    text = str(record.get("text", ""))
    expected_hash = record.get("text_sha256")
    actual_hash = compute_text_sha256(text)
    if expected_hash and expected_hash != actual_hash:
        raise ValueError(f"Transcript hash mismatch for {record.get('utterance_id')}")

    lowered = text.lower()
    detected = {kw for kw in ESCALATION_KEYWORDS if kw in lowered}
    explicit_tags = {
        str(t) for t in (record.get("review_tags") or []) if isinstance(t, str) and t.strip()
    }
    flags = tuple(sorted(detected | explicit_tags))

    thread_id = record.get("thread_id")
    return DiscourseRecord(
        utterance_id=str(record["utterance_id"]),
        kind=kind,
        thread_id=str(thread_id) if thread_id else None,
        scope_id=str(record["scope_id"]),
        scope_type=str(record["scope_type"]),
        speaker=str(record.get("speaker", "unknown")),
        observed_date=obs.isoformat(),
        text_sha256=actual_hash,
        review_flags=flags,
    )


def group_dialogues(records: list[DiscourseRecord]) -> dict[str, list[DiscourseRecord]]:
    """Group dialogue turns by thread_id in observed order for analyst review."""
    threads: dict[str, list[DiscourseRecord]] = defaultdict(list)
    for rec in records:
        if rec.kind == "dialogue_turn" and rec.thread_id:
            threads[rec.thread_id].append(rec)
    return dict(threads)


def build_review_digest(records: list[DiscourseRecord]) -> dict[str, Any]:
    """Produce non-binding review counts; never mutates friction weights or trade blocks."""
    flagged = [r for r in records if r.review_flags]
    return {
        "total_records": len(records),
        "by_kind": {
            k: sum(1 for r in records if r.kind == k) for k in sorted(ALLOWED_KINDS)
        },
        "flagged_for_human_review": len(flagged),
        "blocks_trade": False,
        "affects_friction_weights": False,
    }
