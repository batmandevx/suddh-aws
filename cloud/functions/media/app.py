"""Language and label helpers for people who can't read the result screen easily.

POST /v1/speak      {text, lang}   -> Amazon Polly neural voice (Kajal, Hindi or Indian English), MP3 as base64
POST /v1/translate  {text, target} -> Amazon Translate (source auto-detected by Amazon Comprehend)
POST /v1/label      {imageB64}     -> Amazon Rekognition DetectText: reads the FSSAI licence number off a packet

Nothing is stored. Inputs are validated by pure functions (unit-tested without AWS).
"""
import base64
import json
import re

SPEAK_LANGS = {"hi": "hi-IN", "en": "en-IN"}           # Kajal (neural) speaks both
TRANSLATE_TARGETS = {"en", "hi", "te", "ta", "kn", "mr", "bn", "gu", "ml", "pa"}
MAX_SPEAK = 600
MAX_TRANSLATE = 2000
MAX_IMAGE = 4_000_000                                   # bytes, under Rekognition's 5 MB inline limit
FSSAI = re.compile(r"(?<!\d)(\d{14})(?!\d)")           # FSSAI licence/registration numbers are 14 digits


def _text(body, limit):
    t = body.get("text") if isinstance(body, dict) else None
    if not isinstance(t, str) or not t.strip():
        return None, "text is required"
    if len(t) > limit:
        return None, f"text must be at most {limit} characters"
    return t.strip(), None


def validate_speak(body):
    t, err = _text(body, MAX_SPEAK)
    if err:
        return None, err
    lang = body.get("lang", "hi")
    if lang not in SPEAK_LANGS:
        return None, "lang must be hi or en"
    return {"text": t, "languageCode": SPEAK_LANGS[lang]}, None


def validate_translate(body):
    t, err = _text(body, MAX_TRANSLATE)
    if err:
        return None, err
    target = body.get("target")
    if target not in TRANSLATE_TARGETS:
        return None, "target must be one of " + ",".join(sorted(TRANSLATE_TARGETS))
    return {"text": t, "target": target}, None


def validate_label(body):
    raw = body.get("imageB64") if isinstance(body, dict) else None
    if not isinstance(raw, str):
        return None, "imageB64 is required"
    try:
        img = base64.b64decode(raw, validate=True)
    except ValueError:
        return None, "imageB64 must be base64"
    if not (img.startswith(b"\xff\xd8\xff") or img.startswith(b"\x89PNG")):
        return None, "image must be JPEG or PNG"
    if len(img) > MAX_IMAGE:
        return None, "image must be under 4 MB"
    return img, None


def read_label(detections):
    """Rekognition TextDetections -> {license, lines}. Pure: picks the first 14-digit number on a LINE."""
    lines = [d["DetectedText"] for d in detections if d.get("Type") == "LINE" and d.get("Confidence", 0) >= 80]
    lic = next((m.group(1) for line in lines for m in [FSSAI.search(line.replace(" ", ""))] if m), None)
    return {"license": lic, "lines": lines[:20]}


def _resp(code, obj):
    return {"statusCode": code, "headers": {"Content-Type": "application/json"}, "body": json.dumps(obj)}


def handler(event, _ctx):
    import boto3

    try:
        body = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        return _resp(400, {"error": "invalid JSON"})
    path = event.get("resource") or event.get("path", "")

    if path.endswith("/speak"):
        req, err = validate_speak(body)
        if err:
            return _resp(400, {"error": err})
        audio = boto3.client("polly").synthesize_speech(
            Text=req["text"], VoiceId="Kajal", Engine="neural", LanguageCode=req["languageCode"], OutputFormat="mp3")
        return _resp(200, {"audioB64": base64.b64encode(audio["AudioStream"].read()).decode(), "format": "mp3"})

    if path.endswith("/translate"):
        req, err = validate_translate(body)
        if err:
            return _resp(400, {"error": err})
        out = boto3.client("translate").translate_text(
            Text=req["text"], SourceLanguageCode="auto", TargetLanguageCode=req["target"])
        return _resp(200, {"text": out["TranslatedText"], "source": out["SourceLanguageCode"], "target": req["target"]})

    if path.endswith("/label"):
        img, err = validate_label(body)
        if err:
            return _resp(400, {"error": err})
        found = boto3.client("rekognition").detect_text(Image={"Bytes": img})
        return _resp(200, read_label(found.get("TextDetections", [])))

    return _resp(404, {"error": "unknown route"})
