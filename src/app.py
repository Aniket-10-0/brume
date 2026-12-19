import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import kohra
import weather

IST = timezone(timedelta(hours=5, minutes=30))
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
STATIC = Path(__file__).parent / "static"


def now_ist():
    return datetime.now(IST).replace(tzinfo=None)


def response(status, body, content_type="application/json"):
    if content_type == "application/json":
        body = json.dumps(body, ensure_ascii=False)
    return {
        "statusCode": status,
        "headers": {"Content-Type": f"{content_type}; charset=utf-8", "Access-Control-Allow-Origin": "*"},
        "body": body,
    }


def get_report(city_id, use_cache=True):
    import store
    if use_cache:
        cached = store.get_cached(city_id)
        if cached:
            return cached
    city = kohra.CITIES[city_id]
    w, a = weather.fetch(city["lat"], city["lon"])
    report = kohra.build_report(city_id, w, a, now_ist())
    if use_cache:
        store.put_cached(city_id, report)
    return report


def cities():
    return [{"id": k, "name": v["name"], "name_hi": v["name_hi"]} for k, v in kohra.CITIES.items()]


def subscribe(body):
    import boto3
    import store
    email = (body.get("email") or "").strip().lower()
    city_id = (body.get("city") or "").strip().lower()
    if not EMAIL_RE.match(email):
        return response(400, {"error": "Please enter a valid email address."})
    if city_id not in kohra.CITIES:
        return response(400, {"error": "Please choose a city from the list."})
    store.add_subscriber(city_id, email)
    boto3.client("sns").subscribe(
        TopicArn=os.environ["TOPIC_ARN"],
        Protocol="email",
        Endpoint=email,
        Attributes={"FilterPolicy": json.dumps({"city": [city_id]})},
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
        if method == "GET" and path == "/api/forecast":
            city_id = (params.get("city") or "delhi").lower()
            if city_id not in kohra.CITIES:
                return response(400, {"error": "Unknown city."})
            return response(200, get_report(city_id))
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
    only = (event or {}).get("city")
    targets = [only] if only else list(kohra.CITIES)
    sent = []
    for city_id in targets:
        if not only and not store.has_subscribers(city_id):
            continue
        report = get_report(city_id, use_cache=False)
        sns.publish(
            TopicArn=os.environ["TOPIC_ARN"],
            Subject=f"Kohra: today's winter brief for {report['city']['name']}",
            Message=kohra.email_summary(report),
            MessageAttributes={"city": {"DataType": "String", "StringValue": city_id}},
        )
        sent.append(city_id)
    print(f"sent briefs for: {sent}")
    return {"sent": sent}
