import base64
import binascii
import hmac
import json
import logging
import math
import os

logger = logging.getLogger()
logger.setLevel(logging.INFO)

MAX_IMAGE_BYTES = 300 * 1024
MAX_IMAGE_B64_CHARS = 4 * ((MAX_IMAGE_BYTES + 2) // 3)
MAX_VOTE_WEIGHT = 0.45
PRODUCTS = {"milk", "honey", "juice", "oil", "water", "other"}
FAMILIES = {"water", "pure_milk", "mix", "spoiled_milk", "not_milk", "adulterant_milk", "unknown"}
COLOUR_FEATURES = ("torchR", "torchG", "torchB", "roomR", "roomG", "roomB")

SYSTEM_PROMPT = """You are one independent screening opinion in a phone-based liquid-testing system.
Use the photograph and sensor readings together. Do not certify safety, identify diseases, accuse a vendor,
or infer a specific chemical adulterant from appearance. If the evidence does not support a category, choose
unknown. Return one JSON object only, with no markdown or extra keys:
{"fam":"water|pure_milk|mix|spoiled_milk|not_milk|adulterant_milk|unknown",
 "confidence":0.0,
 "waterPct":null,
 "reason":"at most 20 words"}
confidence is from 0 to 1. waterPct is a number from 0 to 100 only when supported, otherwise null.
pure_milk means visually consistent with milk without added water; mix means milk diluted with water.
This is a screening signal requiring local calibration and, where needed, laboratory confirmation."""


class RequestError(Exception):
    def __init__(self, status, code, message, retryable=False):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.retryable = retryable


def response(status, payload):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json", "Cache-Control": "no-store"},
        "body": json.dumps(payload, separators=(",", ":")),
    }


def error_response(error, request_id):
    return response(error.status, {
        "error": {
            "code": error.code,
            "message": error.message,
            "retryable": error.retryable,
            "requestId": request_id,
        }
    })


def number(value, name, minimum=None, maximum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise RequestError(400, "INVALID_FEATURES", f"{name} must be a finite number.")
    result = float(value)
    if minimum is not None and result < minimum or maximum is not None and result > maximum:
        raise RequestError(400, "INVALID_FEATURES", f"{name} is outside its supported range.")
    return result


def parse_body(event):
    body = event.get("body")
    if not isinstance(body, str) or not body:
        raise RequestError(400, "INVALID_JSON", "A JSON request body is required.")
    try:
        if event.get("isBase64Encoded"):
            body = base64.b64decode(body, validate=True).decode("utf-8")
        value = json.loads(body)
    except (ValueError, UnicodeDecodeError, binascii.Error):
        raise RequestError(400, "INVALID_JSON", "The request body is not valid JSON.") from None
    if not isinstance(value, dict):
        raise RequestError(400, "INVALID_JSON", "The JSON body must be an object.")
    return value


def validate_features(value):
    if not isinstance(value, dict):
        raise RequestError(400, "INVALID_FEATURES", "features must be an object.")
    result = {name: number(value.get(name), name, 0.0, 5.0) for name in COLOUR_FEATURES}
    if "echo" in value:
        echo = value["echo"]
        if not isinstance(echo, list) or len(echo) != 16:
            raise RequestError(400, "INVALID_FEATURES", "echo must contain exactly 16 numbers.")
        result["echo"] = [number(item, "echo", -1000.0, 1000.0) for item in echo]
    if "microTesla" in value:
        result["microTesla"] = number(value["microTesla"], "microTesla", -10000.0, 10000.0)
    return result


def validate_request(event):
    expected_key = os.environ.get("API_KEY")
    if not expected_key:
        raise RequestError(500, "SERVER_MISCONFIGURED", "The vote service is not configured.")
    headers = {str(key).lower(): str(value) for key, value in (event.get("headers") or {}).items()}
    if not hmac.compare_digest(headers.get("x-api-key", ""), expected_key):
        raise RequestError(401, "UNAUTHORIZED", "A valid API key is required.")

    body = parse_body(event)
    product = body.get("product")
    if product not in PRODUCTS:
        raise RequestError(400, "INVALID_PRODUCT", "product is not supported.")

    image_b64 = body.get("imageB64")
    if not isinstance(image_b64, str) or not image_b64:
        raise RequestError(400, "INVALID_IMAGE", "imageB64 must contain a JPEG image.")
    if len(image_b64) > MAX_IMAGE_B64_CHARS:
        raise RequestError(413, "IMAGE_TOO_LARGE", "The JPEG must be no larger than 300 KB.")
    try:
        image = base64.b64decode(image_b64, validate=True)
    except (ValueError, binascii.Error):
        raise RequestError(400, "INVALID_IMAGE", "imageB64 is not valid base64.") from None
    if len(image) > MAX_IMAGE_BYTES:
        raise RequestError(413, "IMAGE_TOO_LARGE", "The JPEG must be no larger than 300 KB.")
    if len(image) < 4 or not image.startswith(b"\xff\xd8\xff"):
        raise RequestError(400, "INVALID_IMAGE", "imageB64 must contain a JPEG image.")

    return image, validate_features(body.get("features")), product


def build_prompt(features, product):
    return (
        "Assess this screening sample independently. Product context: " + product + ".\n"
        "Phone sensor features (reflectance is relative to a white reference): "
        + json.dumps(features, separators=(",", ":"))
        + "\nUse both the image and all available sensor features. Do not guess beyond the evidence."
    )


def extract_json(text):
    decoder = json.JSONDecoder()
    for index, char in enumerate(text):
        if char != "{":
            continue
        try:
            value, _ = decoder.raw_decode(text[index:])
        except ValueError:
            continue
        if isinstance(value, dict):
            return value
    raise ValueError("The model did not return a JSON object.")


def validate_model_vote(text):
    value = extract_json(text)
    fam = value.get("fam")
    if fam not in FAMILIES:
        raise ValueError("The model returned an unsupported family.")
    try:
        confidence = number(value.get("confidence"), "confidence", 0.0, 1.0)
        water_pct = value.get("waterPct")
        if water_pct is not None:
            water_pct = number(water_pct, "waterPct", 0.0, 100.0)
    except RequestError as error:
        raise ValueError(error.message) from None
    if water_pct is not None:
        water_pct = float(water_pct)
    reason = value.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("The model returned no reason.")
    if fam == "unknown":
        confidence = 0.0
        water_pct = None
    result = {
        "fam": fam,
        "weight": round(MAX_VOTE_WEIGHT * confidence, 4),
        "reason": reason.strip()[:240],
    }
    if water_pct is not None:
        result["waterPct"] = water_pct
    return result


def runtime_client():
    import boto3
    return boto3.client("bedrock-runtime")


def request_vote(image, features, product, runtime):
    model_id = os.environ.get("NOVA_MODEL_ID")
    if not model_id:
        raise RequestError(500, "SERVER_MISCONFIGURED", "The Nova model is not configured.")
    reply = runtime.converse(
        modelId=model_id,
        system=[{"text": SYSTEM_PROMPT}],
        messages=[{
            "role": "user",
            "content": [
                {"image": {"format": "jpeg", "source": {"bytes": image}}},
                {"text": build_prompt(features, product)},
            ],
        }],
        inferenceConfig={"maxTokens": 220, "temperature": 0.0},
    )
    content = reply["output"]["message"]["content"]
    text = "".join(part.get("text", "") for part in content if isinstance(part, dict))
    return validate_model_vote(text)


LEAF_SYSTEM_PROMPT = """You are an Indian agricultural extension second-opinion assistant checking a crop leaf photo.
You receive the on-device Leaf Doctor's top-3 guesses and measured % leaf damage (yellow + brown area).
Inspect the leaf photo independently. Return one JSON object only, with no markdown or extra keys:
{"disease":"short crop + disease name or Healthy",
 "confidence":0.0,
 "agreeWithPhone":true,
 "urgency":"LOW|MODERATE|HIGH",
 "advice":"concise practical organic + safe next step in <= 45 words, advising KVK confirmation before chemical spray"}
confidence is 0 to 1. If the photo is blurry or not a leaf, set disease to "Unclear photo", confidence 0.0, urgency "LOW"."""


def _check_api_key_and_image(event):
    expected_key = os.environ.get("API_KEY")
    if not expected_key:
        raise RequestError(500, "SERVER_MISCONFIGURED", "The vote service is not configured.")
    headers = {str(key).lower(): str(value) for key, value in (event.get("headers") or {}).items()}
    if not hmac.compare_digest(headers.get("x-api-key", ""), expected_key):
        raise RequestError(401, "UNAUTHORIZED", "A valid API key is required.")
    body = parse_body(event)
    image_b64 = body.get("imageB64")
    if not isinstance(image_b64, str) or not image_b64:
        raise RequestError(400, "INVALID_IMAGE", "imageB64 must contain a JPEG image.")
    if len(image_b64) > MAX_IMAGE_B64_CHARS:
        raise RequestError(413, "IMAGE_TOO_LARGE", "The JPEG must be no larger than 300 KB.")
    try:
        image = base64.b64decode(image_b64, validate=True)
    except (ValueError, binascii.Error):
        raise RequestError(400, "INVALID_IMAGE", "imageB64 is not valid base64.") from None
    if len(image) > MAX_IMAGE_BYTES:
        raise RequestError(413, "IMAGE_TOO_LARGE", "The JPEG must be no larger than 300 KB.")
    if len(image) < 4 or not image.startswith(b"\xff\xd8\xff"):
        raise RequestError(400, "INVALID_IMAGE", "imageB64 must contain a JPEG image.")
    return body, image


def validate_leaf_request(event):
    body, image = _check_api_key_and_image(event)
    guesses = body.get("topGuesses") or []
    if not isinstance(guesses, list) or len(guesses) > 5:
        raise RequestError(400, "INVALID_FEATURES", "topGuesses must be a list of up to 5 strings.")
    clean_guesses = [str(g).strip()[:120] for g in guesses if isinstance(g, str) and g.strip()]
    damage_pct = int(number(body.get("damagePct", 0), "damagePct", 0.0, 100.0))
    return image, clean_guesses, damage_pct


def validate_leaf_opinion(text):
    value = extract_json(text)
    disease = value.get("disease")
    if not isinstance(disease, str) or not disease.strip():
        raise ValueError("The model returned no disease name.")
    confidence = number(value.get("confidence", 0.0), "confidence", 0.0, 1.0)
    agree = bool(value.get("agreeWithPhone", True))
    urgency = str(value.get("urgency", "MODERATE")).upper()
    if urgency not in {"LOW", "MODERATE", "HIGH"}:
        urgency = "MODERATE"
    advice = str(value.get("advice") or "").strip()[:400]
    return {
        "disease": disease.strip()[:120],
        "confidence": round(confidence, 3),
        "agreeWithPhone": agree,
        "urgency": urgency,
        "advice": advice,
    }


def request_leaf_opinion(image, top_guesses, damage_pct, runtime):
    model_id = os.environ.get("NOVA_MODEL_ID")
    if not model_id:
        raise RequestError(500, "SERVER_MISCONFIGURED", "The Nova model is not configured.")
    prompt = (
        f"On-device Leaf Doctor top guesses: {', '.join(top_guesses) or 'none'}.\n"
        f"Measured leaf colour damage (yellow + brown): {damage_pct}%.\n"
        "Inspect the leaf photo independently and return the JSON object."
    )
    reply = runtime.converse(
        modelId=model_id,
        system=[{"text": LEAF_SYSTEM_PROMPT}],
        messages=[{
            "role": "user",
            "content": [
                {"image": {"format": "jpeg", "source": {"bytes": image}}},
                {"text": prompt},
            ],
        }],
        inferenceConfig={"maxTokens": 260, "temperature": 0.1},
    )
    content = reply["output"]["message"]["content"]
    text = "".join(part.get("text", "") for part in content if isinstance(part, dict))
    return validate_leaf_opinion(text)


def handler(event, _context=None, runtime=None):
    request_id = getattr(_context, "aws_request_id", "local")
    path = event.get("resource") or event.get("path", "")
    try:
        if path.endswith("/leaf/opinion"):
            image, guesses, damage_pct = validate_leaf_request(event)
            opinion = request_leaf_opinion(image, guesses, damage_pct, runtime or runtime_client())
            return response(200, opinion)
        image, features, product = validate_request(event)
        vote = request_vote(image, features, product, runtime or runtime_client())
        return response(200, vote)
    except RequestError as error:
        return error_response(error, request_id)
    except Exception as error:
        error_code = getattr(error, "response", {}).get("Error", {}).get("Code", "")
        if error_code in {"ThrottlingException", "TooManyRequestsException", "ModelThrottledException"}:
            return error_response(RequestError(429, "AI_THROTTLED", "The cloud vote is busy; use the on-device result.", True), request_id)
        logger.error("Nova vote failed requestId=%s errorType=%s", request_id, type(error).__name__)
        return error_response(RequestError(502, "AI_UNAVAILABLE", "The cloud vote is unavailable; use the on-device result.", True), request_id)
