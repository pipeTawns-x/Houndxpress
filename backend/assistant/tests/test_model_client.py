import json
from unittest.mock import patch

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings

from assistant import model_client
from assistant.model_client import ModelUnavailable
from assistant.tests.support import serve


def says(text, **message):
    content = json.dumps({"texto": text})
    return json.dumps({"message": {"content": content, **message}}).encode()


class ModelClientTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def reason(self, server_url, user=1):
        with (
            override_settings(ASSISTANT_MODEL_URL=server_url),
            self.assertRaises(ModelUnavailable) as caught,
        ):
            model_client.write([], user)
        return caught.exception.reason

    def test_asks_the_local_model_without_reasoning(self):
        server = serve(self, says("Hola", thinking="secreto"))
        with override_settings(ASSISTANT_MODEL_URL=server.url):
            self.assertEqual(model_client.write([{"role": "user", "content": "x"}], 1), "Hola")
        sent = json.loads(server.received[0])
        self.assertEqual(server.asked, ["/api/chat"])
        self.assertIs(sent["think"], False)
        self.assertNotIn("tools", sent)
        self.assertEqual(sent["format"]["required"], ["texto"])

    def test_any_trouble_is_unavailable(self):
        other = serve(self, says("robado"))
        for name, server in {
            "error": serve(self, b"", status=500),
            "not json": serve(self, b"<html>"),
            "empty": serve(self, says("  ")),
            "other shape": serve(self, b'{"message": []}'),
            "thinking aloud": serve(self, b'{"message": {"content": "Okay, the user"}}'),
            "a list": serve(self, b'{"message": {"content": "[1]"}}'),
            "not text": serve(self, b'{"message": {"content": 5}}'),
            "too long": serve(self, says("a" * 200_000)),
            "redirect": serve(self, status=302, headers={"Location": other.url}),
        }.items():
            with self.subTest(name):
                cache.clear()
                self.assertEqual(self.reason(server.url), "off")
        self.assertEqual(other.asked, [])
        cache.clear()
        self.assertEqual(self.reason("http://127.0.0.1:9"), "off")

    def test_slow_is_unavailable_and_gives_the_turn_back(self):
        server = serve(self, says("tarde"), delay=1)
        with patch.object(model_client, "TIMEOUT_SECONDS", 0.2):
            self.assertEqual(self.reason(server.url), "off")
        self.assertIsNone(cache.get(model_client._TURN))

    def test_a_cloud_model_is_never_asked(self):
        server = serve(self, says("Hola"))
        with override_settings(ASSISTANT_MODEL_NAME="qwen3:480b-cloud"):
            self.assertEqual(self.reason(server.url), "off")
        self.assertEqual(server.asked, [])

    def test_one_at_a_time_and_the_same_person_rests(self):
        server = serve(self, says("Hola"))
        cache.set(model_client._TURN, "someone else", 30)
        self.assertEqual(self.reason(server.url, user=1), "busy")
        self.assertEqual(cache.get(model_client._TURN), "someone else")
        cache.clear()
        with override_settings(ASSISTANT_MODEL_URL=server.url):
            model_client.write([], 1)
            self.assertEqual(self.reason(server.url, user=1), "resting")
            self.assertEqual(model_client.write([], 2), "Hola")
