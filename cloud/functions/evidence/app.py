"""Tamper-evident evidence for Shuddh reports.

The QR printed in a report cannot hold the PDF's own hash (the QR is inside the PDF), so evidence
is keyed by the scan record's hash from the phone's hash chain (Store.kt), and the stored PDF is
locked with S3 Object Lock. Anyone scanning the QR gets the locked original to compare against.

- POST /v1/evidence {recordHash, pdfSha256}: presigned PUT to evidence/<recordHash>.pdf. S3 rejects
  the upload unless the bytes hash to pdfSha256, so the stored copy is exactly what the phone made.
- GET /verify/{recordHash}: public HTML page with upload time, lock date, PDF hash and a download link.
"""
import base64
import html
import json
import os
import re

HEX64 = re.compile(r"^[0-9a-f]{64}$")


def page(record_hash, found, uploaded=None, locked_until=None, pdf_sha=None, download_url=None):
    """Pure HTML builder, unit-tested without AWS."""
    rh = html.escape(record_hash)
    if found:
        colour, title = "#2FBF71", "Report on record"
        detail = (f"<p>The original report was stored on <b>{html.escape(uploaded)}</b> and is locked against "
                  f"change or deletion until <b>{html.escape(locked_until or 'n/a')}</b> (Amazon S3 Object Lock).</p>"
                  f"<p>Original PDF SHA-256: <code>{html.escape(pdf_sha or 'n/a')}</code></p>"
                  f"<p><a href=\"{html.escape(download_url or '#')}\">Download the original report</a> and compare it "
                  "with the copy you were given.</p>")
    else:
        colour, title = "#E5484D", "No report on record"
        detail = ("<p>No report with this ID was stored. It was never uploaded, or the QR code does not "
                  "belong to a genuine Shuddh report.</p>")
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Shuddh · {title}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:560px;margin:40px auto;padding:0 20px;color:#1a1a1a}}
.badge{{display:inline-block;padding:6px 14px;border-radius:999px;color:#fff;background:{colour};font-weight:700}}
code{{word-break:break-all;background:#f3f3f3;padding:2px 6px;border-radius:4px}}</style></head>
<body><span class="badge">{title}</span><h1>Shuddh report check</h1>
<p>Report ID: <code>{rh}</code></p>{detail}
<p style="color:#666;font-size:14px">Shuddh results are phone screening estimates, not lab certificates.</p>
</body></html>"""


def _json(code, obj):
    return {"statusCode": code,
            "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
            "body": json.dumps(obj)}


def verify_payload(record_hash, found, uploaded=None, locked_until=None, pdf_sha=None, download_url=None):
    """Pure JSON payload for web-console report verification, unit-tested without AWS."""
    if not found:
        return {"found": False, "recordHash": record_hash}
    return {"found": True, "recordHash": record_hash, "uploaded": uploaded,
            "lockedUntil": locked_until, "pdfSha256": pdf_sha, "downloadUrl": download_url}


def handler(event, _ctx):
    import boto3
    from botocore.exceptions import ClientError
    from botocore.config import Config
    region = os.environ["AWS_REGION"]
    # Presigned URLs must name the regional endpoint: a new bucket outside us-east-1 redirects from the global one.
    s3 = boto3.client("s3", region_name=region, endpoint_url=f"https://s3.{region}.amazonaws.com",
                      config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}))
    bucket = os.environ["EVIDENCE_BUCKET"]

    if event.get("httpMethod") == "POST":
        try:
            body = json.loads(event.get("body") or "{}")
        except json.JSONDecodeError:
            return _json(400, {"error": "invalid JSON"})
        record_hash = str(body.get("recordHash", "")).lower()
        pdf_sha = str(body.get("pdfSha256", "")).lower()
        if not (HEX64.match(record_hash) and HEX64.match(pdf_sha)):
            return _json(400, {"error": "recordHash and pdfSha256 must be 64-char hex strings"})
        key = f"evidence/{record_hash}.pdf"
        checksum = base64.b64encode(bytes.fromhex(pdf_sha)).decode()
        url = s3.generate_presigned_url("put_object", ExpiresIn=600, Params={
            "Bucket": bucket, "Key": key, "ContentType": "application/pdf", "ChecksumSHA256": checksum})
        return _json(200, {"uploadUrl": url, "key": key,
                           "headers": {"Content-Type": "application/pdf", "x-amz-checksum-sha256": checksum}})

    record_hash = str((event.get("pathParameters") or {}).get("sha", "")).lower()
    want_json = ((event.get("queryStringParameters") or {}).get("format") or "").lower() == "json"
    html_headers = {"Content-Type": "text/html; charset=utf-8", "Access-Control-Allow-Origin": "*"}
    if not HEX64.match(record_hash):
        if want_json:
            return _json(400, {"found": False, "error": "recordHash must be a 64-char hex string"})
        return {"statusCode": 400, "headers": html_headers, "body": page("invalid", False)}
    key = f"evidence/{record_hash}.pdf"
    try:
        head = s3.head_object(Bucket=bucket, Key=key, ChecksumMode="ENABLED")
    except ClientError as e:
        if e.response["Error"]["Code"] not in ("404", "NoSuchKey", "NotFound", "403"):
            raise
        if want_json:
            return _json(404, verify_payload(record_hash, False))
        return {"statusCode": 404, "headers": html_headers, "body": page(record_hash, False)}
    pdf_sha = head.get("ChecksumSHA256") and base64.b64decode(head["ChecksumSHA256"]).hex()
    lock = head.get("ObjectLockRetainUntilDate")
    url = s3.generate_presigned_url("get_object", ExpiresIn=3600, Params={"Bucket": bucket, "Key": key})
    uploaded_str = head["LastModified"].strftime("%d %b %Y, %H:%M UTC")
    lock_str = lock and lock.strftime("%d %b %Y")
    if want_json:
        return _json(200, verify_payload(record_hash, True, uploaded_str, lock_str, pdf_sha, url))
    body = page(record_hash, True, uploaded_str, lock_str, pdf_sha, url)
    return {"statusCode": 200, "headers": html_headers, "body": body}
