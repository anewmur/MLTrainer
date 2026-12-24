"""Offline contracts for OpenRouter balance display. No network or Windows vault access."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from fastapi import HTTPException

from app import main, extras, llm, assistant_api
from test_step4 import route


class FakeResponse:
    def __init__(self, status=200, body=b"{}"):
        self.status = status
        self._body = body

    def read(self, n=None):
        return self._body


class BalanceMock:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, host, timeout=None):
        conn = MagicMock()
        conn.host = host
        conn.timeout = timeout

        def request(method, path, body=None, headers=None):
            self.calls.append((method, path, body, headers))

        conn.request.side_effect = request
        conn.getresponse.side_effect = lambda: self.responses.pop(0)
        return conn


class BalanceTests(unittest.TestCase):
    def setUp(self):
        llm._balance_cache.clear()
        self.addCleanup(llm._balance_cache.clear)

    def call(self, endpoint="https://openrouter.ai/api/v1/chat/completions", fresh=False, responses=None, env=None):
        mock = BalanceMock(responses or [])
        with patch.object(llm.http.client, "HTTPSConnection", mock), \
             patch.dict(llm.os.environ, env if env is not None else {"MLTRAINER_API_KEY": "test-key"}):
            value = llm.balance(endpoint, fresh=fresh)
        return value, mock

    def test_credits(self):
        body = json.dumps({"data": {"total_credits": 10, "total_usage": 2.5}}).encode()
        value, mock = self.call(responses=[FakeResponse(200, body)])
        self.assertEqual(value, 7.5)
        self.assertEqual(len(mock.calls), 1)
        method, path, _, headers = mock.calls[0]
        self.assertEqual((method, path), ("GET", "/api/v1/credits"))
        self.assertEqual(headers["Authorization"], "Bearer test-key")

    def test_fallback_to_key(self):
        key_body = json.dumps({"data": {"limit_remaining": 3.25}}).encode()
        value, mock = self.call(responses=[FakeResponse(402, b""), FakeResponse(200, key_body)])
        self.assertEqual(value, 3.25)
        self.assertEqual([c[1] for c in mock.calls], ["/api/v1/credits", "/api/v1/key"])

    def test_key_unlimited(self):
        key_body = json.dumps({"data": {"limit_remaining": None}}).encode()
        value, mock = self.call(responses=[FakeResponse(200, b"{}"), FakeResponse(200, key_body)])
        self.assertIsNone(value)

    def test_no_key_no_network(self):
        mock = BalanceMock([])
        with patch.object(llm.http.client, "HTTPSConnection", mock), \
             patch.dict(llm.os.environ, {"MLTRAINER_API_KEY": ""}, clear=False), \
             patch.object(llm, "vault", side_effect=HTTPException(503, "no vault")):
            self.assertIsNone(llm.balance("https://openrouter.ai/api/v1/chat/completions"))
        self.assertEqual(mock.calls, [])

    def test_non_openrouter_no_network(self):
        for endpoint in ("https://example.org/v1/chat/completions", "", None):
            mock = BalanceMock([])
            with patch.object(llm.http.client, "HTTPSConnection", mock), \
                 patch.dict(llm.os.environ, {"MLTRAINER_API_KEY": "test-key"}):
                self.assertIsNone(llm.balance(endpoint))
            self.assertEqual(mock.calls, [])

    def test_connection_error(self):
        with patch.object(llm.http.client, "HTTPSConnection", side_effect=OSError("boom")), \
             patch.dict(llm.os.environ, {"MLTRAINER_API_KEY": "test-key"}):
            self.assertIsNone(llm.balance("https://openrouter.ai/api/v1/chat/completions"))

    def test_timeout_error(self):
        conn = MagicMock()
        conn.getresponse.side_effect = TimeoutError()
        with patch.object(llm.http.client, "HTTPSConnection", return_value=conn), \
             patch.dict(llm.os.environ, {"MLTRAINER_API_KEY": "test-key"}):
            self.assertIsNone(llm.balance("https://openrouter.ai/api/v1/chat/completions"))

    def test_cache_and_fresh(self):
        body = json.dumps({"data": {"total_credits": 10, "total_usage": 2.5}}).encode()
        mock = BalanceMock([FakeResponse(200, body), FakeResponse(200, body)])
        with patch.object(llm.http.client, "HTTPSConnection", mock), \
             patch.dict(llm.os.environ, {"MLTRAINER_API_KEY": "test-key"}):
            self.assertEqual(llm.balance("https://openrouter.ai/api/v1/chat/completions"), 7.5)
            self.assertEqual(llm.balance("https://openrouter.ai/api/v1/chat/completions"), 7.5)
            self.assertEqual(len(mock.calls), 1)
            self.assertEqual(llm.balance("https://openrouter.ai/api/v1/chat/completions", fresh=True), 7.5)
            self.assertEqual(len(mock.calls), 2)


class BalanceRoutes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        p = patch.object(main, "DB", Path(tmp.name) / "progress.sqlite")
        p.start()
        self.addCleanup(p.stop)
        main.open_day()
        route("/api/ai/settings")(
            assistant_api.Config(
                enabled=True,
                model="example",
                endpoint="https://openrouter.ai/api/v1/chat/completions",
            )
        )
        self.get = route("/api/ai")
        self.send = route("/api/ai/send")
        tasks = main.snapshot()["tasks"]
        self.tid = next(
            tid
            for tid, t in tasks.items()
            if t.get("pool") == "practice" and t["type"] in ("single", "predict", "code")
        )

    def test_get_and_send_balance(self):
        with patch.object(llm, "balance", return_value=4.2) as bal:
            cfg = self.get()
            self.assertEqual(cfg["balance"], 4.2)
            bal.assert_called_with("https://openrouter.ai/api/v1/chat/completions")
            with patch.object(assistant_api, "send", return_value=("Ответ", {})):
                result = self.send(
                    extras.Question(kind="chat", item=self.tid, question="Вопрос?")
                )
            self.assertEqual(result["balance"], 4.2)
            bal.assert_any_call("https://openrouter.ai/api/v1/chat/completions", fresh=True)

    def test_routes_balance_none(self):
        with patch.object(llm, "balance", return_value=None):
            cfg = self.get()
            self.assertIsNone(cfg["balance"])
            with patch.object(assistant_api, "send", return_value=("Ответ", {})):
                result = self.send(
                    extras.Question(kind="chat", item=self.tid, question="Вопрос?")
                )
            self.assertIsNone(result["balance"])


class BalanceStatic(unittest.TestCase):
    def test_static(self):
        root = Path(__file__).parent / "app" / "static"
        assistant = (root / "assistant.js").read_text(encoding="utf-8")
        self.assertIn("Баланс OpenRouter", assistant)
        self.assertIn("ai-receipt", assistant)
        css = (root / "app.css").read_text(encoding="utf-8")
        self.assertIn(".ai-receipt", css)


if __name__ == "__main__":
    unittest.main()
