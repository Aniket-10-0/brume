import json
import os
import time

import boto3
from boto3.dynamodb.conditions import Key

CACHE_SECONDS = 1800

_table = None


def table():
    global _table
    if _table is None:
        _table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
    return _table


def get_cached(city_id, profile="normal"):
    item = table().get_item(Key={"pk": f"CACHE#{city_id}", "sk": f"forecast#{profile}"}).get("Item")
    if not item or int(item["expires"]) < time.time():
        return None
    return json.loads(item["data"])


def put_cached(city_id, payload, profile="normal"):
    now = int(time.time())
    table().put_item(Item={
        "pk": f"CACHE#{city_id}",
        "sk": f"forecast#{profile}",
        "data": json.dumps(payload),
        "expires": now + CACHE_SECONDS,
        "ttl": now + 86400,
    })


def add_subscriber(city_id, email, profile="normal"):
    table().put_item(Item={
        "pk": f"CITY#{city_id}",
        "sk": f"SUB#{profile}#{email}",
        "email": email,
        "profile": profile,
        "created": int(time.time()),
    })


def has_subscribers(city_id, profile="normal"):
    resp = table().query(
        KeyConditionExpression=Key("pk").eq(f"CITY#{city_id}") & Key("sk").begins_with(f"SUB#{profile}#"),
        Limit=1,
    )
    return len(resp.get("Items", [])) > 0
