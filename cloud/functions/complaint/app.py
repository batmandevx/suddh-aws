"""POST /v1/complaint: email a complaint to the district food safety officer through Amazon SES.

Safeguards:
- consent must be literally true: the app sends only after the user taps "Yes, send" (COLLAB.md A6).
- the report's evidence PDF must already be in the Object Lock bucket, so every complaint links to
  a locked original that the officer can check.
- one complaint per report (conditional write), so a record can't be used to spam an officer.
- the complaint text itself is not stored; only recordHash, district and time are kept.
"""
import json
import os
import re
import time

HEX64 = re.compile(r"^[0-9a-f]{64}$")
MAX_TEXT = 6000


def officer_for(district, directory, default):
    """directory: {"east godavari": "fso-eg@example.gov.in", ...}. Pure, unit-tested."""
    return directory.get(district.strip().lower()) or default or None


def validate(body):
    if not isinstance(body, dict):
        return None, "body must be a JSON object"
    if body.get("consent") is not True:
        return None, "consent must be true: the user has to approve sending"
    record_hash = str(body.get("recordHash", "")).lower()
    if not HEX64.match(record_hash):
        return None, "recordHash must be a 64-char hex string"
    district = str(body.get("district", "")).strip()
    if not 1 <= len(district) <= 60:
        return None, "district is required"
    text = str(body.get("text", "")).strip()
    if not 50 <= len(text) <= MAX_TEXT:
        return None, f"text must be 50..{MAX_TEXT} characters"
    reply_to = str(body.get("replyTo", "")).strip()
    if reply_to and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", reply_to):
        return None, "replyTo must be an email address"
    subject = str(body.get("subject", "Food adulteration complaint")).strip()[:150] or "Food adulteration complaint"
    return {"recordHash": record_hash, "district": district, "text": text, "replyTo": reply_to, "subject": subject}, None


def base_url(event):
    # From the request itself: referencing the API in the function's env would be a CloudFormation cycle.
    rc = event.get("requestContext") or {}
    return f"https://{rc.get('domainName', '')}/{rc.get('stage', '')}".rstrip("/")


def email_body(c, verify_url):
    return (f"{c['text']}\n\n"
            f"Locked original report (Amazon S3 Object Lock): {verify_url}\n\n"
            "Sent through Shuddh after the citizen confirmed. Shuddh results are phone screening estimates, "
            "not laboratory certificates.")


def _resp(code, obj):
    return {"statusCode": code, "headers": {"Content-Type": "application/json"}, "body": json.dumps(obj)}


def handler(event, _ctx):
    import boto3
    from botocore.exceptions import ClientError

    try:
        body = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        return _resp(400, {"error": "invalid JSON"})
    c, err = validate(body)
    if err:
        return _resp(400, {"error": err})

    sender = os.environ.get("SENDER_EMAIL", "")
    to = officer_for(c["district"], json.loads(os.environ.get("OFFICER_DIRECTORY", "{}")), os.environ.get("OFFICER_DEFAULT", ""))
    if not sender or not to:
        return _resp(503, {"error": "complaint email is not configured for this district; use the share option"})

    s3 = boto3.client("s3")
    try:
        s3.head_object(Bucket=os.environ["EVIDENCE_BUCKET"], Key=f"evidence/{c['recordHash']}.pdf")
    except ClientError:
        return _resp(409, {"error": "upload the report evidence first (POST /v1/evidence)"})

    table = boto3.resource("dynamodb").Table(os.environ["COMPLAINTS_TABLE"])
    now = int(time.time())
    try:
        table.put_item(Item={"recordHash": c["recordHash"], "district": c["district"].lower(), "ts": now,
                             "expires": now + 180 * 86_400},
                       ConditionExpression="attribute_not_exists(recordHash)")
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return _resp(409, {"error": "a complaint for this report was already sent"})
        raise

    verify_url = f"{base_url(event)}/verify/{c['recordHash']}"
    msg = {"Source": sender, "Destination": {"ToAddresses": [to]},
           "Message": {"Subject": {"Data": c["subject"], "Charset": "UTF-8"},
                       "Body": {"Text": {"Data": email_body(c, verify_url), "Charset": "UTF-8"}}}}
    if c["replyTo"]:
        msg["ReplyToAddresses"] = [c["replyTo"]]
    try:
        boto3.client("ses").send_email(**msg)
    except ClientError:
        table.delete_item(Key={"recordHash": c["recordHash"]})  # let the user retry
        return _resp(502, {"error": "email could not be sent; use the share option"})
    return _resp(200, {"sent": True, "district": c["district"], "verifyUrl": verify_url})
