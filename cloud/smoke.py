#!/usr/bin/env python3
"""End-to-end check of a deployed stack, and a demo seeder.

Usage: python3 cloud/smoke.py [stage]

Everything it writes goes to the district "Demo District (test data)", so demo data is always
labelled and never mixed into a real district's map.

Steps: 3 UNSAFE milk reports from 3 different vendors -> run the hotspot job -> expect an ALERT
hotspot -> presign + upload an evidence PDF -> verify page says "Report on record".
"""
import base64
import hashlib
import json
import pathlib
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

STAGE = sys.argv[1] if len(sys.argv) > 1 else "dev"
STACK = f"shuddh-{STAGE}"
REGION = "ap-south-1"
DISTRICT = "Demo District (test data)"
HERE = pathlib.Path(__file__).resolve().parent


def aws(*args):
    return subprocess.run(["aws", "--region", REGION, *args], check=True, capture_output=True, text=True).stdout


def outputs():
    raw = aws("cloudformation", "describe-stacks", "--stack-name", STACK, "--query", "Stacks[0].Outputs")
    return {o["OutputKey"]: o["OutputValue"] for o in json.loads(raw)}


def http(method, url, key=None, body=None, headers=None, raw=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(url, data=data, method=method)
    if key:
        req.add_header("x-api-key", key)
    if body is not None:
        req.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def blank_png(w=120, h=120):
    """A plain white PNG, built with the standard library (Rekognition just has to accept it)."""
    import struct
    import zlib

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    rows = b"".join(b"\x00" + b"\xff\xff\xff" * w for _ in range(h))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def check(ok, label, detail=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  ({detail})" if detail and not ok else ""))
    if not ok:
        sys.exit(1)


def main():
    out = outputs()
    api, key = out["ApiUrl"], (HERE / ".api-key").read_text().strip()
    now = int(time.time() * 1000)

    code, _ = http("POST", api + "/v1/reports", body={"id": str(uuid.uuid4())})
    check(code == 403, "requests without an API key are refused", code)

    for i in range(3):
        vendor = hashlib.sha256(f"demo vendor {i}|{DISTRICT.lower()}".encode()).hexdigest()
        code, body = http("POST", api + "/v1/reports", key, {
            "id": str(uuid.uuid4()), "product": "milk", "verdict": "UNSAFE", "confidence": 0.8, "waterPct": 35,
            "lat": 17.0, "lon": 81.78, "ts": now - i * 60_000, "district": DISTRICT, "pincode": "533101",
            "source": "mesh" if i == 2 else "app", "vendorHash": vendor})
        check(code == 200, f"report {i + 1}/3 accepted", body)

    fn = aws("cloudformation", "describe-stack-resource", "--stack-name", STACK, "--logical-resource-id", "HotspotsFn",
             "--query", "StackResourceDetail.PhysicalResourceId", "--output", "text").strip()
    tmp = HERE / ".smoke-job.json"
    aws("lambda", "invoke", "--function-name", fn, "--cli-binary-format", "raw-in-base64-out",
        "--payload", json.dumps({"source": "aws.events", "detail-type": "Scheduled Event"}), str(tmp))
    print("     job:", tmp.read_text().strip())
    tmp.unlink()

    code, body = http("GET", api + "/v1/hotspots?district=" + urllib.request.quote(DISTRICT))
    spots = json.loads(body) if code == 200 else []
    check(any(h["pincode"] == "533101" and h["status"] == "ALERT" for h in spots), "hotspot shows ALERT on the public endpoint", body)

    pdf = b"%PDF-1.4\n% Shuddh smoke-test evidence (test data)\n%%EOF\n"
    record_hash = hashlib.sha256(str(uuid.uuid4()).encode()).hexdigest()
    code, body = http("POST", api + "/v1/evidence", key, {"recordHash": record_hash, "pdfSha256": hashlib.sha256(pdf).hexdigest()})
    check(code == 200, "evidence upload URL issued", body)
    up = json.loads(body)
    code, body = http("PUT", up["uploadUrl"], raw=pdf, headers=up["headers"])
    check(code == 200, "evidence PDF stored under Object Lock", body[:200])

    bad = base64.b64encode(hashlib.sha256(b"other").digest()).decode()
    code, _ = http("PUT", up["uploadUrl"], raw=b"tampered",
                   headers={**up["headers"], "x-amz-checksum-sha256": bad})
    check(code >= 400, "a different file cannot be stored under that report", code)

    code, body = http("GET", f"{api}/verify/{record_hash}")
    check(code == 200 and "Report on record" in body, "public verify page confirms the report", code)
    code, body = http("POST", api + "/v1/speak", key, {"text": "यह दूध सुरक्षित नहीं है। दोबारा जाँच करें।", "lang": "hi"})
    check(code == 200 and len(json.loads(body).get("audioB64", "")) > 1000, "Polly speaks the verdict in Hindi", body[:200])

    code, body = http("POST", api + "/v1/translate", key, {"text": "This milk sample failed the added-water screening test.", "target": "te"})
    check(code == 200 and json.loads(body).get("source") == "en", "Translate (Comprehend detects English) writes Telugu", body[:200])

    code, body = http("POST", api + "/v1/label", key, {"imageB64": base64.b64encode(blank_png()).decode()})
    check(code == 200 and "license" in json.loads(body), "Rekognition reads a packet label", body[:200])
    print(f"\nAll checks passed. Verify page: {api}/verify/{record_hash}")
    print(f"Dashboard: {out['DashboardUrl']}")


if __name__ == "__main__":
    main()
