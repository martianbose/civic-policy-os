from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import math
from typing import Any

WEIGHTS: dict[str, float] = {
    "transit_delay": 0.35,
    "dispute_pendency": 0.25,
    "wage_lag": 0.20,
    "violence_share": 0.20,
}

SOURCE_CONFIDENCE: dict[str, float] = {
    "official_labor_bulletin": 1.0,
    "port_authority_advisory": 0.95,
    "event_tracker_verified": 0.80,
    "media_report": 0.55,
}


@dataclass(frozen=True)
class FrictionReading:
    scope_id: str
    scope_type: str  # "state" | "ut" | "corridor"
    friction_index: float
    effective_weight: float
    work_stoppage_signal: float
    peaceful_demo_only: bool


def _clamp01(value: float) -> float:
    return min(1.0, max(0.0, float(value)))


def _parse_iso_date(value: date | str, field_name: str) -> date:
    if isinstance(value, date):
        return value
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Invalid date for {field_name}: {value!r}")
    return date.fromisoformat(value.strip())


def compute_effective_weight(
    observed_date: date | str,
    as_of_date: date | str,
    *,
    source_type: str = "media_report",
    half_life_days: float = 14.0,
    confidence_override: float | None = None,
) -> float:
    """Apply exponential half-life decay and source confidence; block future dates."""
    obs = _parse_iso_date(observed_date, "observed_date")
    ref = _parse_iso_date(as_of_date, "as_of_date")
    age_days = (ref - obs).days
    if age_days < 0:
        raise ValueError(
            f"Temporal cutoff violation: observed_date ({obs.isoformat()}) is after as_of_date ({ref.isoformat()})"
        )

    decay = math.exp(-math.log(2.0) * age_days / max(1e-6, half_life_days))
    if confidence_override is not None:
        try:
            confidence = _clamp01(float(confidence_override))
        except (TypeError, ValueError):
            confidence = SOURCE_CONFIDENCE.get(source_type, 0.5)
    else:
        confidence = SOURCE_CONFIDENCE.get(source_type, 0.5)
    return round(_clamp01(decay * confidence), 4)


def score_friction_record(
    record: dict[str, Any],
    *,
    as_of_date: date | str,
    half_life_days: float = 14.0,
) -> FrictionReading:
    """Compute weighted friction index from observable sub-indices without conflating peaceful demos."""
    metrics = record.get("metrics") if isinstance(record.get("metrics"), dict) else {}
    sub_scores = {
        "transit_delay": _clamp01(metrics.get("transit_delay_norm", 0.0)),
        "dispute_pendency": _clamp01(metrics.get("dispute_pendency_norm", 0.0)),
        "wage_lag": _clamp01(metrics.get("wage_lag_norm", 0.0)),
        "violence_share": _clamp01(metrics.get("violence_share", 0.0)),
    }
    raw_index = sum(WEIGHTS[k] * sub_scores[k] for k in WEIGHTS)

    raw_prov = record.get("provenance")
    provenance = raw_prov if isinstance(raw_prov, dict) else {}
    observed_raw = provenance.get("observed_date")
    if not observed_raw:
        raise ValueError("Missing required provenance.observed_date for temporal cutoff verification")

    source_type = provenance.get("source_type")
    source_key = source_type if isinstance(source_type, str) and source_type else "media_report"

    eff_weight = compute_effective_weight(
        observed_raw,
        as_of_date,
        source_type=source_key,
        half_life_days=half_life_days,
        confidence_override=provenance.get("confidence"),
    )

    demo_count = int(record.get("demonstration_count", 0) or 0)
    stoppage_days = float(record.get("work_stoppage_days", 0.0) or 0.0)
    work_stoppage_signal = _clamp01(
        0.6 * sub_scores["transit_delay"] + 0.4 * min(1.0, stoppage_days / 5.0)
    )
    peaceful_demo_only = (
        demo_count > 0
        and stoppage_days == 0.0
        and sub_scores["violence_share"] < 0.05
    )

    return FrictionReading(
        scope_id=str(record["scope_id"]),
        scope_type=str(record["scope_type"]),
        friction_index=round(_clamp01(raw_index), 4),
        effective_weight=eff_weight,
        work_stoppage_signal=round(work_stoppage_signal, 4),
        peaceful_demo_only=peaceful_demo_only,
    )
