from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any
import warnings


@dataclass(frozen=True)
class TradeEvaluation:
    resource: str
    partner: str
    landed_unit_cost: float
    domestic_unit_cost: float
    effective_import_cost: float
    delta_per_unit: float
    verdict: str  # "buy" | "caution" | "produce_domestically"
    reasons: list[str]


def evaluate_trade_flow(
    flow: dict[str, Any],
    *,
    risk_weight: float = 0.15,
    max_acceptable_risk: float = 0.75,
) -> TradeEvaluation:
    """Evaluate whether importing a resource beats domestic production."""
    resource = str(flow["resource"])
    partner = str(flow["partner"])

    unit_price = float(flow["unit_price_foreign"])
    fx_rate = float(flow.get("fx_rate_to_local", 1.0))
    tariff_rate = float(flow.get("tariff_rate", 0.0))
    shipping_per_unit = float(flow.get("shipping_per_unit", 0.0))
    domestic_cost = float(flow["domestic_unit_cost"])
    risk_score = float(flow.get("supply_risk_score", 0.0))  # 0.0 (low) .. 1.0 (high)

    landed_cost = (unit_price * fx_rate) * (1.0 + tariff_rate) + shipping_per_unit
    effective_import_cost = landed_cost * (1.0 + risk_weight * risk_score)
    delta = domestic_cost - effective_import_cost

    reasons: list[str] = []
    if risk_score > max_acceptable_risk:
        reasons.append(f"supply risk {risk_score:.2f} exceeds threshold {max_acceptable_risk:.2f}")
        verdict = "caution" if delta > 0 else "produce_domestically"
    elif delta > 0:
        reasons.append(f"effective import saves {delta:.2f}/unit vs domestic")
        verdict = "buy"
    else:
        reasons.append(f"domestic is cheaper by {abs(delta):.2f}/unit after tariffs/risk")
        verdict = "produce_domestically"

    return TradeEvaluation(
        resource=resource,
        partner=partner,
        landed_unit_cost=round(landed_cost, 4),
        domestic_unit_cost=round(domestic_cost, 4),
        effective_import_cost=round(effective_import_cost, 4),
        delta_per_unit=round(delta, 4),
        verdict=verdict,
        reasons=reasons,
    )


def effective_flow_with_stability(
    flow: dict[str, Any],
    *,
    as_of_date: date | str | None = None,
    max_age_days: int = 30,
    warn_on_stale: bool = True,
    strict_cutoff: bool = False,
) -> dict[str, Any]:
    """Return a shallow copy of flow with clamped stability risk and freshness checks."""
    updated = dict(flow)
    context = dict(flow.get("stability_context") or {})
    base_risk = float(updated.get("supply_risk_score", 0.0))
    penalty = float(context.get("disruption_risk_penalty", 0.0))
    updated["supply_risk_score"] = min(1.0, max(0.0, base_risk + penalty))

    last_verified_raw = context.get("last_verified")
    if last_verified_raw:
        verified_date = (
            last_verified_raw
            if isinstance(last_verified_raw, date)
            else date.fromisoformat(str(last_verified_raw))
        )
        reference_date = (
            date.today()
            if as_of_date is None
            else (as_of_date if isinstance(as_of_date, date) else date.fromisoformat(str(as_of_date)))
        )
        age_days = (reference_date - verified_date).days
        if age_days > max_age_days:
            message = (
                f"stability_context.last_verified ({verified_date.isoformat()}) is "
                f"{age_days} days old as of {reference_date.isoformat()} (max {max_age_days} days)"
            )
            context["stale_warning"] = message
            if strict_cutoff:
                raise ValueError(message)
            if warn_on_stale:
                warnings.warn(message, UserWarning, stacklevel=2)

    if context:
        updated["stability_context"] = context
    return updated
