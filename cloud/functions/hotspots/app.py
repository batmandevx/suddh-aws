"""Cloud Outbreak Watch for food adulteration.

- Scheduled (EventBridge, every 15 min): find unsafe clusters per district x pincode x product,
  write them to the hotspots table, and send one SNS alert when a cluster turns to ALERT.
- GET /v1/hotspots?district=<name>: read the hotspots for a district.

Same idea as the phone's OutbreakWatch (core/Health.kt): a recent window compared with the area's
own 14-day baseline. Rule-based and transparent, not a model.
"""
import json
import math
import os
import time
from collections import defaultdict

DAY_MS = 86_400_000
WINDOW_DAYS = 3
BASELINE_DAYS = 14
MIN_UNSAFE = 3   # never flag an area from one or two reports (protects honest vendors)
MIN_SOURCES = 2  # unsafe reports must come from at least 2 different vendors or reports
Z_ALERT = 2.0


def assess(reports, now_ms):
    """reports: dicts with district, pincode, product, verdict, ts, id, vendorHash?.
    Returns a list of hotspot dicts. Pure, so it is unit-tested without AWS."""
    groups = defaultdict(list)
    for r in reports:
        groups[(r["district"], r.get("pincode", "unknown"), r["product"])].append(r)

    out = []
    for (district, pincode, product), rs in groups.items():
        recent = [r for r in rs if 0 <= now_ms - int(r["ts"]) <= WINDOW_DAYS * DAY_MS]
        before = [r for r in rs if WINDOW_DAYS * DAY_MS < now_ms - int(r["ts"]) <= (WINDOW_DAYS + BASELINE_DAYS) * DAY_MS]
        unsafe = [r for r in recent if r["verdict"] == "UNSAFE"]
        if not recent:
            continue
        expected = sum(1 for r in before if r["verdict"] == "UNSAFE") * WINDOW_DAYS / BASELINE_DAYS
        # Poisson z-score; the floor of 0.5 stops a quiet area from turning 1 report into a huge z.
        z = (len(unsafe) - expected) / math.sqrt(max(expected, 0.5))
        sources = {r.get("vendorHash") or r["id"] for r in unsafe}
        if len(unsafe) >= MIN_UNSAFE and len(sources) >= MIN_SOURCES and z >= Z_ALERT:
            status = "ALERT"
        elif len(unsafe) >= 2 or (unsafe and z >= Z_ALERT):
            status = "WATCH"
        else:
            status = "CLEAR"
        out.append({
            "district": district,
            "pincode": pincode,
            "product": product,
            "unsafe": len(unsafe),
            "total": len(recent),
            "z": round(z, 2),
            "status": status,
            "since": min(int(r["ts"]) for r in (unsafe or recent)),
            # Map pin: centre of the (already ~1 km rounded) report locations.
            **centroid(unsafe or recent),
        })
    return out


def centroid(rs):
    pts = [(float(r["lat"]), float(r["lon"])) for r in rs if r.get("lat") is not None and r.get("lon") is not None]
    if not pts:
        return {}
    return {"lat": round(sum(p[0] for p in pts) / len(pts), 2), "lon": round(sum(p[1] for p in pts) / len(pts), 2)}


def public_view(items):
    """DynamoDB items -> public JSON rows (WATCH/ALERT only, highest z first). Pure, unit-tested."""
    rows = []
    for i in items:
        if i.get("status") == "CLEAR":
            continue
        row = {"district": i["district"], "pincode": i["pincode"], "product": i["product"], "unsafe": int(i["unsafe"]),
               "total": int(i["total"]), "z": float(i["z"]), "status": i["status"], "since": int(i["since"])}
        if i.get("lat") is not None:
            row["lat"], row["lon"] = float(i["lat"]), float(i["lon"])
        if i.get("inspectedAt") is not None:
            row["inspectedAt"] = int(i["inspectedAt"])
            if i.get("inspectedNote"):
                row["inspectedNote"] = str(i["inspectedNote"])
        rows.append(row)
    return sorted(rows, key=lambda h: -h["z"])


def validate_inspect(body):
    """Pure validator for POST /v1/hotspots/inspect {district, pincode, product, note?}."""
    if not isinstance(body, dict):
        return None, "invalid JSON object"
    district = str(body.get("district", "")).strip().lower()
    pincode = str(body.get("pincode", "")).strip()
    product = str(body.get("product", "")).strip().lower()
    note = str(body.get("note", "Official sample drawn by food safety officer")).strip()[:240]
    if not district or not pincode or product not in {"milk", "honey", "juice", "oil", "water", "other"}:
        return None, "district, pincode, and valid product are required"
    return {"district": district, "pincode": pincode, "product": product, "note": note}, None


def alert_text(h):
    return (f"Shuddh alert: {h['unsafe']} of {h['total']} {h['product']} tests in pincode {h['pincode']}, "
            f"{h['district'].title()} were UNSAFE in the last {WINDOW_DAYS} days "
            f"({h['z']} sigma above this area's usual). Screening results from phones, not lab results: "
            f"please inspect.")


def _scan_recent(table, since_ms):
    # shortcut: full table scan, fine for hackathon volume; switch to a per-district GSI query past ~100k reports.
    from boto3.dynamodb.conditions import Attr
    items, kwargs = [], {"FilterExpression": Attr("ts").gte(since_ms)}
    while True:
        page = table.scan(**kwargs)
        items += page["Items"]
        if "LastEvaluatedKey" not in page:
            return items
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def run_job(now_ms=None):
    import boto3
    ddb = boto3.resource("dynamodb")
    reports = ddb.Table(os.environ["REPORTS_TABLE"])
    hotspots = ddb.Table(os.environ["HOTSPOTS_TABLE"])
    sns = boto3.client("sns")
    now_ms = now_ms or int(time.time() * 1000)

    found = assess(_scan_recent(reports, now_ms - (WINDOW_DAYS + BASELINE_DAYS) * DAY_MS), now_ms)
    alerts = 0
    for h in found:
        key = {"district": h["district"], "sk": f"{h['pincode']}#{h['product']}"}
        prev = hotspots.get_item(Key=key).get("Item", {})
        item = {**key, **{k: (str(v) if isinstance(v, float) else v) for k, v in h.items() if k != "district"},
                "updated": now_ms, "expires": now_ms // 1000 + 7 * 86_400}
        if prev.get("inspectedAt") is not None:
            item["inspectedAt"] = prev["inspectedAt"]
            if prev.get("inspectedNote"):
                item["inspectedNote"] = prev["inspectedNote"]
        hotspots.put_item(Item=item)
        if h["status"] == "ALERT" and prev.get("status") != "ALERT":
            sns.publish(TopicArn=os.environ["ALERT_TOPIC"], Subject="Shuddh adulteration alert", Message=alert_text(h))
            alerts += 1
    return {"hotspots": len(found), "alertsSent": alerts}


def handler(event, _ctx):
    # EventBridge schedule, or a DynamoDB Streams batch of new reports.
    if event.get("source") == "aws.events" or "detail-type" in event or "Records" in event:
        return run_job()

    import boto3
    from boto3.dynamodb.conditions import Key
    table = boto3.resource("dynamodb").Table(os.environ["HOTSPOTS_TABLE"])

    if event.get("httpMethod") == "POST":
        try:
            body = json.loads(event.get("body") or "{}")
        except json.JSONDecodeError:
            return {"statusCode": 400, "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
                    "body": json.dumps({"error": "invalid JSON"})}
        req, err = validate_inspect(body)
        if err:
            return {"statusCode": 400, "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
                    "body": json.dumps({"error": err})}
        now_ms = int(time.time() * 1000)
        key = {"district": req["district"], "sk": f"{req['pincode']}#{req['product']}"}
        existing = table.get_item(Key=key).get("Item")
        if not existing:
            return {"statusCode": 404, "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
                    "body": json.dumps({"error": "hotspot not found"})}
        existing["inspectedAt"] = now_ms
        existing["inspectedNote"] = req["note"]
        table.put_item(Item=existing)
        return {"statusCode": 200,
                "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
                "body": json.dumps({"ok": True, "inspectedAt": now_ms, "inspectedNote": req["note"]})}

    district = ((event.get("queryStringParameters") or {}).get("district") or "").strip().lower()
    if district:
        items = table.query(KeyConditionExpression=Key("district").eq(district))["Items"]
    else:
        # shortcut: whole-table scan for the all-India map; hotspots expire after 7 days so it stays small.
        items, kwargs = [], {}
        while True:
            page = table.scan(**kwargs)
            items += page["Items"]
            if "LastEvaluatedKey" not in page:
                break
            kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]
    return {"statusCode": 200,
            "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*",
                        "Cache-Control": "public, max-age=60"},
            "body": json.dumps(public_view(items))}
