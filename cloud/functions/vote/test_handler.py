import base64
import copy
import json
import os
import unittest
from unittest.mock import MagicMock, patch

import handler


JPEG = base64.b64encode(b"\xff\xd8\xff\xe0test-jpeg").decode("ascii")
FEATURES = {
    "torchR": 0.8,
    "torchG": 0.79,
    "torchB": 0.78,
    "roomR": 0.4,
    "roomG": 0.39,
    "roomB": 0.38,
    "echo": [0.1] * 16,
    "microTesla": 42.0,
}


class FakeRuntime:
    def __init__(self, text="{\"fam\":\"pure_milk\",\"confidence\":0.8,\"waterPct\":5,\"reason\":\"Opaque white with matching sensor values\"}"):
        self.text = text
        self.calls = []

    def converse(self, **kwargs):
        self.calls.append(kwargs)
        return {"output": {"message": {"content": [{"text": self.text}]}}}


class VoteHandlerTest(unittest.TestCase):
    def setUp(self):
        self.environment = patch.dict(os.environ, {"API_KEY": "test-key", "NOVA_MODEL_ID": "test-nova"}, clear=False)
        self.environment.start()
        self.event = {
            "headers": {"x-api-key": "test-key"},
            "body": json.dumps({"imageB64": JPEG, "features": FEATURES, "product": "milk"}),
        }

    def tearDown(self):
        self.environment.stop()

    def invoke(self, event=None, runtime=None):
        return handler.handler(event or self.event, runtime=runtime or FakeRuntime())

    def body(self, result):
        return json.loads(result["body"])

    def test_returns_bounded_nova_vote(self):
        runtime = FakeRuntime()
        result = self.invoke(runtime=runtime)
        self.assertEqual(200, result["statusCode"])
        self.assertEqual({
            "fam": "pure_milk",
            "weight": 0.36,
            "waterPct": 5.0,
            "reason": "Opaque white with matching sensor values",
        }, self.body(result))
        request = runtime.calls[0]
        self.assertEqual("test-nova", request["modelId"])
        self.assertEqual("jpeg", request["messages"][0]["content"][0]["image"]["format"])
        self.assertIn("torchR", request["messages"][0]["content"][1]["text"])

    def test_photo_is_sent_only_as_inline_bedrock_content(self):
        runtime = FakeRuntime()
        result = self.invoke(runtime=runtime)
        self.assertEqual(200, result["statusCode"])
        content = runtime.calls[0]["messages"][0]["content"]
        self.assertEqual(base64.b64decode(JPEG), content[0]["image"]["source"]["bytes"])
        self.assertNotIn(JPEG, content[1]["text"])

    def test_unknown_model_answer_has_zero_weight(self):
        runtime = FakeRuntime('{"fam":"unknown","confidence":0.9,"waterPct":50,"reason":"Insufficient evidence"}')
        result = self.invoke(runtime=runtime)
        self.assertEqual(200, result["statusCode"])
        self.assertEqual(0.0, self.body(result)["weight"])
        self.assertNotIn("waterPct", self.body(result))

    def test_accepts_json_inside_code_fence(self):
        runtime = FakeRuntime('```json\n{"fam":"mix","confidence":0.5,"waterPct":40,"reason":"Thin appearance and lower reflectance"}\n```')
        result = self.invoke(runtime=runtime)
        self.assertEqual(200, result["statusCode"])
        self.assertEqual("mix", self.body(result)["fam"])
        self.assertEqual(0.225, self.body(result)["weight"])

    def test_rejects_missing_or_wrong_api_key_without_calling_model(self):
        runtime = FakeRuntime()
        event = copy.deepcopy(self.event)
        event["headers"] = {}
        result = self.invoke(event, runtime)
        self.assertEqual(401, result["statusCode"])
        self.assertEqual("UNAUTHORIZED", self.body(result)["error"]["code"])
        self.assertFalse(runtime.calls)

    def test_rejects_non_jpeg_and_invalid_base64(self):
        for image in ("not-base64!", base64.b64encode(b"plain text").decode("ascii")):
            event = copy.deepcopy(self.event)
            body = json.loads(event["body"])
            body["imageB64"] = image
            event["body"] = json.dumps(body)
            result = self.invoke(event)
            self.assertEqual(400, result["statusCode"])
            self.assertEqual("INVALID_IMAGE", self.body(result)["error"]["code"])

    def test_rejects_oversized_image_before_model_call(self):
        runtime = FakeRuntime()
        event = copy.deepcopy(self.event)
        body = json.loads(event["body"])
        body["imageB64"] = "A" * (handler.MAX_IMAGE_B64_CHARS + 1)
        event["body"] = json.dumps(body)
        result = self.invoke(event, runtime)
        self.assertEqual(413, result["statusCode"])
        self.assertFalse(runtime.calls)

    def test_rejects_missing_non_finite_and_out_of_range_features(self):
        for key, value in (("torchR", None), ("roomB", 6.0), ("torchG", "0.8"), ("microTesla", True)):
            event = copy.deepcopy(self.event)
            body = json.loads(event["body"])
            body["features"] = copy.deepcopy(FEATURES)
            if value is None:
                del body["features"][key]
            else:
                body["features"][key] = value
            event["body"] = json.dumps(body)
            result = self.invoke(event)
            self.assertEqual(400, result["statusCode"], key)
            self.assertEqual("INVALID_FEATURES", self.body(result)["error"]["code"])

    def test_requires_exactly_sixteen_echo_bands(self):
        event = copy.deepcopy(self.event)
        body = json.loads(event["body"])
        body["features"]["echo"] = [0.1] * 15
        event["body"] = json.dumps(body)
        result = self.invoke(event)
        self.assertEqual(400, result["statusCode"])

    def test_malformed_model_response_becomes_retryable_fallback(self):
        result = self.invoke(runtime=FakeRuntime("not json"))
        self.assertEqual(502, result["statusCode"])
        self.assertEqual("AI_UNAVAILABLE", self.body(result)["error"]["code"])
        self.assertTrue(self.body(result)["error"]["retryable"])

    def test_invalid_model_values_become_fallback(self):
        result = self.invoke(runtime=FakeRuntime('{"fam":"pure_milk","confidence":4,"reason":"invalid"}'))
        self.assertEqual(502, result["statusCode"])

    def test_bedrock_throttling_is_retryable(self):
        class ThrottledError(Exception):
            response = {"Error": {"Code": "ThrottlingException"}}

        class ThrottledRuntime(FakeRuntime):
            def converse(self, **_kwargs):
                raise ThrottledError("throttled")

        result = self.invoke(runtime=ThrottledRuntime())
        self.assertEqual(429, result["statusCode"])
        self.assertEqual("AI_THROTTLED", self.body(result)["error"]["code"])
        self.assertTrue(self.body(result)["error"]["retryable"])

    def test_unexpected_bedrock_failure_uses_fallback(self):
        class FailedRuntime(FakeRuntime):
            def converse(self, **_kwargs):
                raise RuntimeError("failed")

        result = self.invoke(runtime=FailedRuntime())
        self.assertEqual(502, result["statusCode"])
        self.assertTrue(self.body(result)["error"]["retryable"])

    def test_missing_model_configuration_fails_closed(self):
        with patch.dict(os.environ, {"NOVA_MODEL_ID": ""}):
            result = self.invoke()
        self.assertEqual(500, result["statusCode"])
        self.assertEqual("SERVER_MISCONFIGURED", self.body(result)["error"]["code"])

    def test_api_gateway_base64_body_is_supported(self):
        event = copy.deepcopy(self.event)
        event["body"] = base64.b64encode(event["body"].encode("utf-8")).decode("ascii")
        event["isBase64Encoded"] = True
        self.assertEqual(200, self.invoke(event)["statusCode"])

    def test_leaf_opinion_route_returns_validated_agronomist_json(self):
        event = {
            "resource": "/v1/leaf/opinion",
            "headers": {"x-api-key": "test-key"},
            "body": json.dumps({
                "imageB64": base64.b64encode(b"\xff\xd8\xff\xe0\x00\x10JFIF").decode("ascii"),
                "topGuesses": ["Tomato: Early blight (62%)"],
                "damagePct": 28,
            }),
        }
        runtime = MagicMock()
        runtime.converse.return_value = {
            "output": {"message": {"content": [{"text": json.dumps({
                "disease": "Tomato Early Blight",
                "confidence": 0.84,
                "agreeWithPhone": True,
                "urgency": "HIGH",
                "advice": "Remove infected lower leaves and confirm fungicide dose with KVK.",
            })}]}}
        }
        with patch.dict(os.environ, {"API_KEY": "test-key", "NOVA_MODEL_ID": "apac.amazon.nova-lite-v1:0"}):
            result = handler.handler(event, runtime=runtime)
        self.assertEqual(200, result["statusCode"])
        body = self.body(result)
        self.assertEqual("Tomato Early Blight", body["disease"])
        self.assertTrue(body["agreeWithPhone"])
        self.assertEqual("HIGH", body["urgency"])

    def test_leaf_opinion_rejects_bad_damage_pct(self):
        event = {
            "resource": "/v1/leaf/opinion",
            "headers": {"x-api-key": "test-key"},
            "body": json.dumps({
                "imageB64": base64.b64encode(b"\xff\xd8\xff\xe0\x00\x10JFIF").decode("ascii"),
                "topGuesses": [],
                "damagePct": 140,
            }),
        }
        with patch.dict(os.environ, {"API_KEY": "test-key", "NOVA_MODEL_ID": "apac.amazon.nova-lite-v1:0"}):
            result = handler.handler(event, runtime=MagicMock())
        self.assertEqual(400, result["statusCode"])


if __name__ == "__main__":
    unittest.main()
