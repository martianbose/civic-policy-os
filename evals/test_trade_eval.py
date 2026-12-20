import pytest

from engines.trade import effective_flow_with_stability, evaluate_trade_flow


def test_buy_when_cheaper_and_low_risk():
    res = evaluate_trade_flow(
        {
            "partner": "IND",
            "resource": "lng",
            "unit_price_foreign": 10.0,
            "fx_rate_to_local": 1.0,
            "tariff_rate": 0.0,
            "shipping_per_unit": 1.0,
            "domestic_unit_cost": 15.0,
            "supply_risk_score": 0.1,
        }
    )
    assert res.verdict == "buy"
    assert res.delta_per_unit > 0


def test_high_risk_triggers_caution():
    res = evaluate_trade_flow(
        {
            "partner": "IND",
            "resource": "rare_earths",
            "unit_price_foreign": 10.0,
            "fx_rate_to_local": 1.0,
            "tariff_rate": 0.0,
            "shipping_per_unit": 1.0,
            "domestic_unit_cost": 15.0,
            "supply_risk_score": 0.9,
        }
    )
    assert res.verdict == "caution"


def test_clamping_upper_and_lower_bounds():
    high = effective_flow_with_stability(
        {
            "partner": "IND",
            "resource": "x",
            "domestic_unit_cost": 10.0,
            "unit_price_foreign": 5.0,
            "supply_risk_score": 0.8,
            "stability_context": {"disruption_risk_penalty": 0.6, "last_verified": "2026-12-15"},
        },
        as_of_date="2026-12-20",
    )
    low = effective_flow_with_stability(
        {
            "partner": "SGP",
            "resource": "y",
            "domestic_unit_cost": 10.0,
            "unit_price_foreign": 5.0,
            "supply_risk_score": -0.5,
            "stability_context": {"disruption_risk_penalty": -0.5, "last_verified": "2026-12-15"},
        },
        as_of_date="2026-12-20",
    )
    assert high["supply_risk_score"] == 1.0
    assert low["supply_risk_score"] == 0.0


def test_absent_stability_context():
    flow = {
        "partner": "SGP",
        "resource": "steel",
        "unit_price_foreign": 8.0,
        "domestic_unit_cost": 10.0,
        "supply_risk_score": 0.25,
    }
    updated = effective_flow_with_stability(flow, as_of_date="2026-12-20")
    assert updated["supply_risk_score"] == 0.25
    assert "stability_context" not in updated


def test_stale_last_verified_warns_and_can_raise():
    flow = {
        "partner": "IND",
        "resource": "chemicals",
        "unit_price_foreign": 10.0,
        "domestic_unit_cost": 12.0,
        "supply_risk_score": 0.2,
        "stability_context": {"disruption_risk_penalty": 0.1, "last_verified": "2026-08-01"},
    }
    with pytest.warns(UserWarning, match="days old"):
        updated = effective_flow_with_stability(flow, as_of_date="2026-12-20", max_age_days=30)
    assert "stale_warning" in updated["stability_context"]

    with pytest.raises(ValueError, match="days old"):
        effective_flow_with_stability(
            flow,
            as_of_date="2026-12-20",
            max_age_days=30,
            strict_cutoff=True,
        )
