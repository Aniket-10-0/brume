import json
import sys
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import kohra

FIX = Path(__file__).parent / "fixtures"


@pytest.fixture
def sources():
    w = json.loads((FIX / "delhi_weather.json").read_text())
    a = json.loads((FIX / "delhi_air.json").read_text())
    return w, a


def test_penalties():
    assert kohra.air_penalty(40) == 0
    assert kohra.air_penalty(350) == 70
    assert kohra.cold_penalty(20) == 0
    assert kohra.cold_penalty(12) == 6
    assert kohra.cold_penalty(2) == 34
    assert kohra.fog_penalty(100, 45) == 40
    assert kohra.fog_penalty(8000, 45) == 25
    assert kohra.fog_penalty(8000, 1) == 0


def test_score_never_negative():
    h = kohra.score_hour({"aqi": 500, "feels": -5, "visibility": 50, "code": 48})
    assert h["score"] == 0
    assert h["label"] == "avoid"


def test_report_shape(sources):
    w, a = sources
    r = kohra.build_report("delhi", w, a, datetime(2026, 12, 19, 7, 15))
    assert len(r["hours"]) == 24
    assert r["hours"][0]["time"] == "2026-12-19T07:00"
    assert r["city"]["name"] == "Delhi"
    assert {x["activity"] for x in r["windows"]} == {"exercise", "morning", "evening"}
    assert all(0 <= h["score"] <= 100 for h in r["hours"])


def test_best_window_avoids_fog_and_night(sources):
    w, a = sources
    r = kohra.build_report("delhi", w, a, datetime(2026, 12, 19, 0, 0))
    ex = next(x for x in r["windows"] if x["activity"] == "exercise")
    assert 11 <= ex["start_hour"] <= 16
    night = [h for h in r["hours"] if kohra.hour_of(h["time"]) in (3, 4)]
    assert all(h["score"] < ex["score"] for h in night)


def test_advice_flags_fog_air_cold(sources):
    w, a = sources
    r = kohra.build_report("delhi", w, a, datetime(2026, 12, 19, 0, 0))
    types = {t["type"] for t in r["advice"]}
    assert {"air", "fog", "cold"} <= types
    assert all(t["hi"] and t["en"] for t in r["advice"])


def test_clear_day_advice():
    hours = [kohra.score_hour({"time": f"2026-03-01T{h:02d}:00", "temp": 24, "feels": 24, "visibility": 20000,
                               "code": 0, "aqi": 40}) for h in range(24)]
    tips = kohra.advice(hours)
    assert tips[0]["type"] == "clear"


def test_missing_air_data(sources):
    w, _ = sources
    r = kohra.build_report("delhi", w, None, datetime(2026, 12, 19, 12, 0))
    assert r["now"]["aqi"] is None
    assert r["now"]["aqi_band"] == "unknown"


def test_unknown_city(sources):
    w, a = sources
    with pytest.raises(ValueError):
        kohra.build_report("mumbai", w, a)


def test_email_summary(sources):
    w, a = sources
    r = kohra.build_report("delhi", w, a, datetime(2026, 12, 19, 5, 0))
    text = kohra.email_summary(r)
    assert "Kohra daily brief for Delhi" in text
    assert "दिल्ली" in text


def test_profiles_are_stricter(sources):
    w, a = sources
    now = datetime(2026, 12, 19, 7, 0)
    base = kohra.build_report("delhi", w, a, now)
    for p in ("asthma", "kids", "elders"):
        r = kohra.build_report("delhi", w, a, now, p)
        assert all(x["score"] <= y["score"] for x, y in zip(r["hours"], base["hours"]))
        assert r["profile"]["id"] == p
        assert any(t["type"] == "profile" for t in r["advice"])


def test_asthma_moderate_air_is_worse():
    h = {"aqi": 120, "feels": 20, "visibility": 20000, "code": 0}
    assert kohra.score_hour(h, "asthma")["score"] < kohra.score_hour(h)["score"]


def test_unknown_profile(sources):
    w, a = sources
    with pytest.raises(ValueError):
        kohra.build_report("delhi", w, a, profile="pets")
