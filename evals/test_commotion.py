import json
from pathlib import Path

from engines.commotion import recommend_mitigation, summarize_incidents


def test_no_open_incidents_maintains_flow():
    sgp_log = json.loads(Path("packs/SGP/civil_commotion_log.json").read_text(encoding="utf-8"))
    summary = summarize_incidents(sgp_log["incidents"])
    plan = recommend_mitigation({"supply_risk_score": 0.25}, sgp_log["incidents"])
    assert summary["open_events"] == 0
    assert plan.action == "maintain_flow"
    assert not plan.blocks_trade


def test_moderate_strike_triggers_reroute():
    ind_log = json.loads(Path("packs/IND/civil_commotion_log.json").read_text(encoding="utf-8"))
    plan = recommend_mitigation({"supply_risk_score": 0.30}, ind_log["incidents"])
    assert plan.action == "reroute_and_dual_source"
    assert plan.residual_risk_score < 0.65
    assert not plan.blocks_trade


def test_severe_commotion_blocks_and_uses_reserve():
    incidents = [{"event_id": "EVT-1", "status": "open", "severity": 0.95, "work_hindrance_days": 7}]
    plan = recommend_mitigation({"supply_risk_score": 0.50}, incidents)
    assert plan.blocks_trade
    assert plan.action == "draw_strategic_reserve_and_pause"
