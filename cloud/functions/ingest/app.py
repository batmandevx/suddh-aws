"""POST /v1/reports: store one anonymous, opt-in verdict (COLLAB.md section 7)."""
import json
import os
import re
import time
import uuid

PRODUCTS = {"milk", "honey", "juice", "oil", "water", "other"}
VERDICTS = {"SAFE", "CAUTION", "UNSAFE", "UNSURE"}
HEX64 = re.compile(r"^[0-9a-f]{64}$")
TTL_DAYS = 30


def validate(body):
    """Return (item, None) or (None, error). Pure, so it is unit-tested without AWS."""
    if not isinstance(body, dict):
        return None, "body must be a JSON object"
    try:
        rid = str(uuid.UUID(str(body.get("id", ""))))  # strict parse, canonical lowercase form
    except ValueError:
        return None, "id must be a uuid"
    product = body.get("product")
    if product not in PRODUCTS:
        return None, "product must be one of " + ",".join(sorted(PRODUCTS))
    verdict = body.get("verdict")
    if verdict not in VERDICTS:
        return None, "verdict must be one of " + ",".join(sorted(VERDICTS))
    try:
        conf = float(body.get("confidence"))
        lat = float(body.get("lat"))
        lon = float(body.get("lon"))
        ts = int(body.get("ts"))
    except (TypeError, ValueError):
        return None, "confidence, lat, lon and ts must be numbers"
    if not 0 <= conf <= 1:
        return None, "confidence must be 0..1"
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None, "lat/lon out of range"
    now_ms = int(time.time() * 1000)
    if ts > now_ms + 3_600_000 or ts < now_ms - 30 * 86_400_000:
        return None, "ts must be within the last 30 days"
    district = str(body.get("district", "")).strip()
    if not 1 <= len(district) <= 60:
        return None, "district is required"
    source = body.get("source", "app")
    if source not in ("app", "mesh"):
        return None, "source must be app or mesh"
    vendor_hash = body.get("vendorHash")
    if vendor_hash is not None and not HEX64.match(str(vendor_hash)):
        # Privacy: vendor names must arrive hashed, never in plain text.
        return None, "vendorHash must be a sha256 hex string"
    chain_head = body.get("chainHead")
    if chain_head is not None and not HEX64.match(str(chain_head)):
        return None, "chainHead must be a sha256 hex string"
    pincode = str(body.get("pincode", "")).strip()
    if pincode and not re.match(r"^\d{6}$", pincode):
        return None, "pincode must be 6 digits"

    item = {
        "district": district.lower(),
        "sk": f"{ts:013d}#{rid}",
        "id": rid,
        "product": product,
        "verdict": verdict,
        "confidence": str(round(conf, 3)),
        # Privacy: never store more than ~1 km precision, whatever the client sent.
        "lat": str(round(lat, 2)),
        "lon": str(round(lon, 2)),
        "ts": ts,
        "pincode": pincode or "unknown",
        "source": source,
        "expires": ts // 1000 + TTL_DAYS * 86_400,
    }
    if body.get("waterPct") is not None:
        try:
            item["waterPct"] = str(max(0.0, min(100.0, round(float(body["waterPct"]), 1))))
        except (TypeError, ValueError):
            return None, "waterPct must be a number"
    if vendor_hash:
        item["vendorHash"] = vendor_hash
    if chain_head:
        item["chainHead"] = chain_head
    return item, None


def _resp(code, obj):
    return {"statusCode": code, "headers": {"Content-Type": "application/json"}, "body": json.dumps(obj)}


def handler(event, _ctx):
    import boto3
    from botocore.exceptions import ClientError

    try:
        body = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        return _resp(400, {"error": "invalid JSON"})
    item, err = validate(body)
    if err:
        return _resp(400, {"error": err})
    table = boto3.resource("dynamodb").Table(os.environ["REPORTS_TABLE"])
    try:
        # Mesh phones may re-upload the same alert: same id + ts = same key, stored once.
        table.put_item(Item=item, ConditionExpression="attribute_not_exists(sk)")
    except ClientError as e:
        if e.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise
        return _resp(200, {"ok": True, "duplicate": True})
    return _resp(200, {"ok": True})
