import json
import os
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import brume
import weather

IST = timezone(timedelta(hours=5, minutes=30))
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
STATIC = Path(__file__).parent / "static"


def now_ist():
    return datetime.now(IST).replace(tzinfo=None)


def response(status, body, content_type="application/json", headers=None):
    if content_type == "application/json":
        body = json.dumps(body, ensure_ascii=False)
    return {
        "statusCode": status,
        "headers": {"Content-Type": f"{content_type}; charset=utf-8", "Access-Control-Allow-Origin": "*", **(headers or {})},
        "body": body,
    }


def get_report(city_id, profile="normal", use_cache=True, meta=None):
    import store
    meta = meta if meta is not None else {}
    meta["source"] = "live"
    if use_cache:
        cached = store.get_cached(city_id, profile)
        if cached:
            meta["source"] = "cache"
            return cached
    city = brume.CITIES[city_id]
    w, a = weather.fetch(city["lat"], city["lon"])
    report = brume.build_report(city_id, w, a, now_ist(), profile)
    if use_cache:
        store.put_cached(city_id, report, profile)
    return report


def cities():
    return [{"id": k, "name": v["name"], "name_hi": v["name_hi"], "lat": v["lat"], "lon": v["lon"]} for k, v in brume.CITIES.items()]


def profiles():
    return [{"id": k, "en": v["en"], "hi": v["hi"]} for k, v in brume.PROFILES.items()]


def subscribe(body):
    import boto3
    import store
    email = (body.get("email") or "").strip().lower()
    city_id = (body.get("city") or "").strip().lower()
    profile = (body.get("profile") or "normal").strip().lower()
    if profile not in brume.PROFILES:
        profile = "normal"
    if not EMAIL_RE.match(email):
        return response(400, {"error": "Please enter a valid email address."})
    if city_id not in brume.CITIES:
        return response(400, {"error": "Please choose a city from the list."})
    store.add_subscriber(city_id, email, profile)
    boto3.client("sns").subscribe(
        TopicArn=os.environ["TOPIC_ARN"],
        Protocol="email",
        Endpoint=email,
        Attributes={"FilterPolicy": json.dumps({"city": [city_id], "profile": [profile]})},
    )
    return response(200, {"ok": True, "message": "Almost done! Open the email from AWS Notifications and click Confirm subscription."})


def handler(event, context):
    method = event.get("requestContext", {}).get("http", {}).get("method", "GET")
    path = event.get("rawPath", "/")
    params = event.get("queryStringParameters") or {}
    try:
        if method == "GET" and path == "/":
            return response(200, (STATIC / "index.html").read_text(encoding="utf-8"), "text/html")
        if method == "GET" and path == "/api/cities":
            return response(200, cities())
        if method == "GET" and path == "/api/profiles":
            return response(200, profiles())
        if method == "GET" and path == "/api/forecast":
            city_id = (params.get("city") or "delhi").lower()
            profile = (params.get("profile") or "normal").lower()
            if city_id not in brume.CITIES:
                return response(400, {"error": "Unknown city."})
            if profile not in brume.PROFILES:
                return response(400, {"error": "Unknown profile."})
            started, meta = time.perf_counter(), {}
            report = get_report(city_id, profile, meta=meta)
            return response(200, report, headers={
                "X-Brume-Source": meta["source"],
                "X-Brume-Ms": str(round((time.perf_counter() - started) * 1000)),
                "X-Brume-Region": os.environ.get("AWS_REGION", ""),
                "Access-Control-Expose-Headers": "X-Brume-Source, X-Brume-Ms, X-Brume-Region",
            })
        if method == "POST" and path == "/api/subscribe":
            return subscribe(json.loads(event.get("body") or "{}"))
        return response(404, {"error": "Not found."})
    except Exception as exc:
        print(f"error: {exc!r}")
        return response(502, {"error": "Could not load the forecast right now. Please try again in a minute."})


def daily_alert(event, context):
    import boto3
    import store
    sns = boto3.client("sns")
    event = event or {}
    only = event.get("city")
    cities_to_send = [only] if only else list(brume.CITIES)
    profiles_to_send = [event["profile"]] if event.get("profile") else list(brume.PROFILES)
    sent = []
    for city_id in cities_to_send:
        for profile in profiles_to_send:
            if not only and not store.has_subscribers(city_id, profile):
                continue
            report = get_report(city_id, profile, use_cache=False)
            sns.publish(
                TopicArn=os.environ["TOPIC_ARN"],
                Subject=f"Brume: today's winter brief for {report['city']['name']}",
                Message=brume.email_summary(report),
                MessageAttributes={
                    "city": {"DataType": "String", "StringValue": city_id},
                    "profile": {"DataType": "String", "StringValue": profile},
                },
            )
            sent.append(f"{city_id}:{profile}")
    print(f"sent briefs for: {sent}")
    return {"sent": sent}
