import json
from pathlib import Path
import subprocess
import sys

import pytest

from engines.commotion import recommend_mitigation
from engines.friction import FrictionReading, compute_effective_weight, score_friction_record


def test_corridor_and_ut_separation_and_peaceful_demo_flag():
    payload = json.loads(Path("packs/IND/friction_telemetry.json").read_text(encoding="utf-8"))
    by_id = {
        r["scope_id"]: score_friction_record(r, as_of_date="2026-12-20")
        for r in payload["records"]
    }

    assert by_id["CORR-HALDIA-KOLKATA"].scope_type == "corridor"
    assert by_id["CORR-HALDIA-KOLKATA"].friction_index > by_id["IND-WB"].friction_index
    assert by_id["IND-DL"].peaceful_demo_only is True
    assert by_id["CORR-NCR-NOIDA-GURUGRAM"].peaceful_demo_only is True


def test_time_decay_and_confidence_weighting():
    fresh = compute_effective_weight("2026-12-20", "2026-12-20", source_type="official_labor_bulletin")
    stale = compute_effective_weight("2026-11-06", "2026-12-20", source_type="official_labor_bulletin")
    low_conf = compute_effective_weight("2026-12-20", "2026-12-20", source_type="media_report")

    assert fresh == 1.0
    assert low_conf == 0.55
    assert stale < 0.2


def test_future_date_leak_guard_blocks_age_lt_zero():
    with pytest.raises(ValueError, match="Temporal cutoff violation"):
        compute_effective_weight("2026-12-25", "2026-12-20", source_type="official_labor_bulletin")


def test_missing_and_malformed_provenance_keys():
    base_record = {
        "scope_id": "IND-WB",
        "scope_type": "state",
        "metrics": {"transit_delay_norm": 0.2},
    }
    with pytest.raises(ValueError, match="provenance.observed_date"):
        score_friction_record(base_record, as_of_date="2026-12-20")

    malformed = {
        **base_record,
        "provenance": "not-a-dict",
    }
    with pytest.raises(ValueError, match="provenance.observed_date"):
        score_friction_record(malformed, as_of_date="2026-12-20")

    fallback_conf = {
        **base_record,
        "provenance": {"observed_date": "2026-12-20", "confidence": "invalid-number"},
    }
    reading = score_friction_record(fallback_conf, as_of_date="2026-12-20")
    assert reading.effective_weight == 0.55


def test_commotion_uses_decay_weighted_friction_readings():
    high_weight_reading = FrictionReading(
        scope_id="CORR-HALDIA-KOLKATA",
        scope_type="corridor",
        friction_index=0.90,
        effective_weight=0.95,
        work_stoppage_signal=0.92,
        peaceful_demo_only=False,
    )
    low_weight_reading = FrictionReading(
        scope_id="IND-DL",
        scope_type="ut",
        friction_index=0.10,
        effective_weight=0.05,
        work_stoppage_signal=0.0,
        peaceful_demo_only=True,
    )
    plan = recommend_mitigation(
        {"supply_risk_score": 0.4},
        [],
        friction_readings=[high_weight_reading, low_weight_reading],
    )
    assert plan.blocks_trade is True
    assert plan.action == "draw_strategic_reserve_and_pause"


def test_verify_locks_passes_with_friction_telemetry():
    res = subprocess.run(
        [sys.executable, "scripts/verify_locks.py", "--packs-dir", "packs"],
        env={**dict(__import__("os").environ), "PYTHONPATH": "."},
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, f"verify_locks failed:\n{res.stdout}\n{res.stderr}"
