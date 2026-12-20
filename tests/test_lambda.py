import json
import os
import sys
from pathlib import Path

import boto3
import pytest

moto = pytest.importorskip("moto")
from moto import mock_aws

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
FIX = Path(__file__).parent / "fixtures"


def http_event(method, path, query=None, body=None):
    return {"requestContext": {"http": {"method": method}}, "rawPath": path,
            "queryStringParameters": query, "body": json.dumps(body) if body else None}


@pytest.fixture
def aws(monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-south-1")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "test")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test")
    with mock_aws():
        ddb = boto3.client("dynamodb")
        ddb.create_table(TableName="brume", BillingMode="PAY_PER_REQUEST",
                         AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"},
                                               {"AttributeName": "sk", "AttributeType": "S"}],
                         KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"},
                                    {"AttributeName": "sk", "KeyType": "RANGE"}])
        topic = boto3.client("sns").create_topic(Name="brume")["TopicArn"]
        monkeypatch.setenv("TABLE_NAME", "brume")
        monkeypatch.setenv("TOPIC_ARN", topic)
        import store
        store._table = None
        import weather
        w = json.loads((FIX / "delhi_weather.json").read_text())
        a = json.loads((FIX / "delhi_air.json").read_text())
        calls = {"n": 0}

        def fake_fetch(lat, lon):
            calls["n"] += 1
            return w, a

        monkeypatch.setattr(weather, "fetch", fake_fetch)
        import app
        from datetime import datetime
        monkeypatch.setattr(app, "now_ist", lambda: datetime(2026, 12, 19, 8, 0))
        yield {"app": app, "calls": calls, "topic": topic}


def test_page(aws):
    r = aws["app"].handler(http_event("GET", "/"), None)
    assert r["statusCode"] == 200
    assert "Brume" in r["body"]


def test_forecast_is_cached(aws):
    app = aws["app"]
    r1 = app.handler(http_event("GET", "/api/forecast", {"city": "delhi"}), None)
    r2 = app.handler(http_event("GET", "/api/forecast", {"city": "delhi"}), None)
    assert r1["statusCode"] == 200 and r2["statusCode"] == 200
    assert json.loads(r1["body"])["city"]["id"] == "delhi"
    assert aws["calls"]["n"] == 1
    assert r1["headers"]["X-Brume-Source"] == "live"
    assert r2["headers"]["X-Brume-Source"] == "cache"
    assert int(r2["headers"]["X-Brume-Ms"]) >= 0


def test_bad_city(aws):
    r = aws["app"].handler(http_event("GET", "/api/forecast", {"city": "mumbai"}), None)
    assert r["statusCode"] == 400


def test_subscribe_and_daily_alert(aws):
    app = aws["app"]
    bad = app.handler(http_event("POST", "/api/subscribe", body={"email": "nope", "city": "delhi"}), None)
    assert bad["statusCode"] == 400
    ok = app.handler(http_event("POST", "/api/subscribe", body={"email": "a@b.com", "city": "delhi"}), None)
    assert ok["statusCode"] == 200
    subs = boto3.client("sns").list_subscriptions_by_topic(TopicArn=aws["topic"])["Subscriptions"]
    assert subs[0]["Endpoint"] == "a@b.com"
    out = app.daily_alert({}, None)
    assert out["sent"] == ["delhi:normal"]
    app.handler(http_event("POST", "/api/subscribe", body={"email": "c@d.com", "city": "delhi", "profile": "asthma"}), None)
    out = app.daily_alert({}, None)
    assert out["sent"] == ["delhi:normal", "delhi:asthma"]


def test_manual_alert_for_one_city(aws):
    out = aws["app"].daily_alert({"city": "jaipur", "profile": "elders"}, None)
    assert out["sent"] == ["jaipur:elders"]


def test_profile_forecast(aws):
    r = aws["app"].handler(http_event("GET", "/api/forecast", {"city": "delhi", "profile": "kids"}), None)
    assert json.loads(r["body"])["profile"]["id"] == "kids"
    bad = aws["app"].handler(http_event("GET", "/api/forecast", {"city": "delhi", "profile": "x"}), None)
    assert bad["statusCode"] == 400
