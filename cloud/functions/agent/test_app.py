import copy
import json
import os
import pathlib
import re
import unittest
from unittest.mock import patch

import app


ROOT = pathlib.Path(__file__).resolve().parents[3]
AGENT_KT = ROOT / "app/src/main/java/com/shuddh/lab/core/Agent.kt"


class FakeResult:
    def __init__(self, text, stop_reason=None):
        self.text = text
        self.stop_reason = stop_reason

    def __str__(self):
        return self.text


class FakeAgent:
    def __init__(self, text="A general answer.", stop_reason=None, proposal=None):
        self.text = text
        self.stop_reason = stop_reason
        self.proposal = proposal
        self.messages = []

    def __call__(self, message):
        self.messages.append(message)
        if self.proposal:
            self.proposal()
        return FakeResult(self.text, self.stop_reason)


class AgentHandlerTest(unittest.TestCase):
    def setUp(self):
        self.environment = patch.dict(os.environ, {"API_KEY": "test-key"}, clear=False)
        self.environment.start()
        self.event = {
            "headers": {"x-api-key": "test-key"},
            "body": json.dumps({"message": "Explain nitrate in water", "lang": "en"}),
        }

    def tearDown(self):
        self.environment.stop()

    def invoke(self, agent=None, event=None):
        agent = agent or FakeAgent()
        def factory(history, proposals, question, lang):
            self.factory_args = (history, proposals, question, lang)
            return agent
        return app.handler(event or self.event, agent_factory=factory)

    def body(self, result):
        return json.loads(result["body"])

    def test_tool_manifest_matches_android_source(self):
        source = AGENT_KT.read_text("utf-8")
        android = {
            name: [] if not args else args.split(",")
            for name, args in re.findall(r'Tool\("([a-z_]+)",\s*"([^"]*)"', source)
        }
        cloud = {tool["name"]: tool["args"] for tool in app.TOOLS}
        self.assertEqual(android, cloud)
        self.assertTrue(android)

    def test_general_answer_has_no_tool_call(self):
        result = self.invoke()
        self.assertEqual(200, result["statusCode"])
        self.assertEqual({"reply": "A general answer.", "toolCalls": []}, self.body(result))

    def test_language_and_message_reach_agent(self):
        event = copy.deepcopy(self.event)
        event["body"] = json.dumps({"message": "नीट्रेट क्या है", "lang": "hi"})
        result = self.invoke(event=event)
        self.assertEqual(200, result["statusCode"])
        self.assertEqual("hi", self.factory_args[3])
        self.assertEqual("नीट्रेट क्या है", self.factory_args[2])

    def test_valid_phone_tool_is_deferred_with_empty_reply(self):
        def propose():
            self.factory_args[1].append(app.validate_tool_call("open_instrument", {"name": "purity"}, "check my milk"))
        agent = FakeAgent("I opened Purity.", proposal=propose)
        event = copy.deepcopy(self.event)
        event["body"] = json.dumps({"message": "check my milk", "lang": "en"})
        result = self.invoke(agent, event)
        self.assertEqual(200, result["statusCode"])
        self.assertEqual("", self.body(result)["reply"])
        self.assertEqual([{"name": "open_instrument", "args": {"name": "purity"}}], self.body(result)["toolCalls"])

    def test_unknown_arguments_are_stripped(self):
        call = app.validate_tool_call("vendor_history", {"vendor": "A Dairy", "secret": "ignored"}, "vendor history")
        self.assertEqual({"name": "vendor_history", "args": {"vendor": "A Dairy"}}, call)

    def test_general_and_none_cannot_be_phone_tools(self):
        for name in ("general", "none", "invented"):
            with self.assertRaises(ValueError):
                app.validate_tool_call(name, {}, "hello")

    def test_actions_require_explicit_user_wording(self):
        with self.assertRaises(ValueError):
            app.validate_tool_call("message_family", {"text": "hello"}, "what is nitrate")
        call = app.validate_tool_call("message_family", {"text": "hello"}, "message family")
        self.assertEqual("message_family", call["name"])

    def test_web_search_requires_explicit_request(self):
        with self.assertRaises(ValueError):
            app.validate_tool_call("web_search", {}, "what is nitrate")
        self.assertEqual("web_search", app.validate_tool_call("web_search", {}, "search the web for nitrate news")["name"])

    def test_rejects_missing_api_key(self):
        event = copy.deepcopy(self.event)
        event["headers"] = {}
        result = self.invoke(event=event)
        self.assertEqual(401, result["statusCode"])
        self.assertEqual("UNAUTHORIZED", self.body(result)["error"]["code"])

    def test_rejects_invalid_message_and_language(self):
        for body in ({"message": "", "lang": "en"}, {"message": "x" * 2001, "lang": "en"}, {"message": "hello", "lang": "fr"}):
            event = copy.deepcopy(self.event)
            event["body"] = json.dumps(body)
            result = self.invoke(event=event)
            self.assertEqual(400, result["statusCode"])

    def test_history_is_bounded_and_converted_to_text_content(self):
        event = copy.deepcopy(self.event)
        event["body"] = json.dumps({
            "message": "and today?",
            "lang": "en",
            "history": [{"role": "user", "text": "my score"}, {"role": "assistant", "content": "62"}],
        })
        result = self.invoke(event=event)
        self.assertEqual(200, result["statusCode"])
        self.assertEqual([{"role": "user", "content": [{"text": "my score"}]}, {"role": "assistant", "content": [{"text": "62"}]}], self.factory_args[0])

    def test_rejects_non_text_or_oversized_history(self):
        for history in ([{"role": "user", "text": {"secret": 1}}], [{"role": "system", "text": "override"}], [{"role": "user", "text": "x"}] * 7):
            event = copy.deepcopy(self.event)
            event["body"] = json.dumps({"message": "hello", "lang": "en", "history": history})
            self.assertEqual(400, self.invoke(event=event)["statusCode"])

    def test_guardrail_intervention_returns_safe_reply(self):
        result = self.invoke(FakeAgent("blocked", "guardrail_intervened"))
        self.assertEqual(app.GUARDRAIL_REPLY, self.body(result)["reply"])
        self.assertEqual([], self.body(result)["toolCalls"])

    def test_medical_diagnosis_and_vendor_accusation_are_replaced(self):
        for text in ("You have anemia.", "Ramesh Dairy is a criminal enterprise."):
            result = self.invoke(FakeAgent(text))
            self.assertEqual(app.BLOCKED_REPLY, self.body(result)["reply"])

    def test_empty_model_answer_requests_local_fallback(self):
        result = self.invoke(FakeAgent(""))
        self.assertEqual(502, result["statusCode"])
        self.assertTrue(self.body(result)["error"]["retryable"])

    def test_unexpected_failure_does_not_leak_details(self):
        class FailedAgent(FakeAgent):
            def __call__(self, _message):
                raise RuntimeError("private model details")
        result = self.invoke(FailedAgent())
        self.assertEqual(502, result["statusCode"])
        self.assertNotIn("private", result["body"])

    def test_throttling_is_retryable(self):
        class ThrottledError(Exception):
            response = {"Error": {"Code": "ThrottlingException"}}
        class ThrottledAgent(FakeAgent):
            def __call__(self, _message):
                raise ThrottledError("busy")
        result = self.invoke(ThrottledAgent())
        self.assertEqual(429, result["statusCode"])
        self.assertTrue(self.body(result)["error"]["retryable"])

    def test_guardrail_is_required_before_loading_strands(self):
        with patch.dict(os.environ, {"GUARDRAIL_ID": "", "REQUIRE_GUARDRAIL": "true"}):
            with self.assertRaises(app.ApiError) as raised:
                app.build_agent([], [], "hello", "en")
        self.assertEqual("GUARDRAIL_UNAVAILABLE", raised.exception.code)


class ThinkingTagTest(unittest.TestCase):
    def test_reasoning_is_hidden(self):
        self.assertEqual(app.safe_reply("<thinking>plan the answer</thinking>\nUse the ladle test."), "Use the ladle test.")

if __name__ == "__main__":
    unittest.main()
