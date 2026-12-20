from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from engines.friction import FrictionReading


@dataclass(frozen=True)
class MitigationPlan:
    action: str
    residual_risk_score: float
    estimated_cost_delta_per_unit: float
    blocks_trade: bool
    notes: list[str]


def summarize_incidents(incidents: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize open vs. resolved civil commotion events and total lost work-days."""
    open_events = [e for e in incidents if e.get("status") != "resolved"]
    total_hindrance_days = sum(int(e.get("work_hindrance_days", 0)) for e in incidents)
    max_severity = max((float(e.get("severity", 0.0)) for e in open_events), default=0.0)
    return {
        "total_events": len(incidents),
        "open_events": len(open_events),
        "total_work_hindrance_days": total_hindrance_days,
        "max_open_severity": round(max_severity, 4),
    }


def _weighted_friction_signal(readings: list[FrictionReading] | None) -> tuple[float, float]:
    """Return (weighted_friction_index, weighted_stoppage_signal) using effective_weight."""
    if not readings:
        return 0.0, 0.0
    total_w = sum(max(0.0, r.effective_weight) for r in readings)
    if total_w <= 0.0:
        return 0.0, 0.0
    weighted_idx = sum(max(0.0, r.effective_weight) * r.friction_index for r in readings) / total_w
    weighted_stop = sum(max(0.0, r.effective_weight) * r.work_stoppage_signal for r in readings) / total_w
    return round(weighted_idx, 4), round(weighted_stop, 4)


def recommend_mitigation(
    flow: dict[str, Any],
    incidents: list[dict[str, Any]],
    *,
    friction_readings: list[FrictionReading] | None = None,
    reroute_surcharge_per_unit: float = 0.25,
    reserve_draw_cost_per_unit: float = 0.15,
    max_open_severity_for_reroute: float = 0.85,
) -> MitigationPlan:
    """Choose a deterministic fix using open incidents and decay-weighted friction readings."""
    summary = summarize_incidents(incidents)
    base_risk = float(flow.get("supply_risk_score", 0.0))
    context = flow.get("stability_context") or {}
    penalty = float(context.get("disruption_risk_penalty", 0.0))

    weighted_friction, weighted_stoppage = _weighted_friction_signal(friction_readings)
    effective_severity = max(summary["max_open_severity"], weighted_stoppage)
    current_risk = min(
        1.0,
        max(0.0, base_risk + penalty + 0.2 * summary["max_open_severity"] + 0.25 * weighted_friction),
    )

    if summary["open_events"] == 0 and weighted_stoppage < 0.35:
        return MitigationPlan(
            action="maintain_flow",
            residual_risk_score=round(current_risk, 4),
            estimated_cost_delta_per_unit=0.0,
            blocks_trade=False,
            notes=[
                "no open civil commotion incidents",
                f"decay-weighted friction={weighted_friction:.4f}, stoppage={weighted_stoppage:.4f}",
            ],
        )

    if effective_severity > max_open_severity_for_reroute:
        residual = min(1.0, current_risk * 0.7)
        return MitigationPlan(
            action="draw_strategic_reserve_and_pause",
            residual_risk_score=round(residual, 4),
            estimated_cost_delta_per_unit=round(reserve_draw_cost_per_unit, 4),
            blocks_trade=True,
            notes=[
                f"effective severity ({effective_severity:.4f}) exceeds reroute threshold; draw buffer",
                f"decay-weighted friction={weighted_friction:.4f}",
            ],
        )

    residual = max(0.0, current_risk - 0.35)
    return MitigationPlan(
        action="reroute_and_dual_source",
        residual_risk_score=round(residual, 4),
        estimated_cost_delta_per_unit=round(reroute_surcharge_per_unit, 4),
        blocks_trade=False,
        notes=[
            f"mitigating {summary['open_events']} open event(s) with decay-weighted friction={weighted_friction:.4f}",
        ],
    )
