"""The language model on this machine (Ollama): it only writes the words.

Its address is `settings.ASSISTANT_MODEL_URL`, always a service on this same machine. One request
at a time and nobody waits in line: who arrives while it is busy is answered by the rules. After
using it a person rests for longer than they held it, so one person cannot keep it. Any trouble is
`ModelUnavailable`, so the rules answer.

The request asks for no reasoning and for an answer with one shape: qwen3 writes its reasoning into
the answer when it is only told not to think, and the shape leaves it no room. `thinking` is never
read.
"""

import http.client
import json
import secrets
import time
import urllib.request

from django.conf import settings
from django.core.cache import cache

from assistant import web

# Under the 30 seconds gunicorn gives a request.
TIMEOUT_SECONDS = 20
ANSWER_MAX_BYTES = 100_000
# Seconds of rest for each second used, so one person gets at most a quarter of its time.
REST_FACTOR = 3
_SHAPE = {
    "type": "object",
    "properties": {"texto": {"type": "string"}},
    "required": ["texto"],
}
_TURN = "assistant:model-turn"
_REST = "assistant:model-rest:{}"


class ModelUnavailable(Exception):
    """The model did not answer; `reason` is "off", "busy" or "resting"."""

    def __init__(self, reason="off"):
        super().__init__(reason)
        self.reason = reason


def write(messages, user_id):
    """Send `messages` for a person and return the text of the answer."""
    # Ollama also lists models that run on its own servers; their name ends in "cloud".
    if settings.ASSISTANT_MODEL_NAME.lower().endswith("cloud"):
        raise ModelUnavailable
    if cache.get(_REST.format(user_id)):
        raise ModelUnavailable("resting")
    mine = secrets.token_hex(8)
    if not cache.add(_TURN, mine, TIMEOUT_SECONDS + 5):
        raise ModelUnavailable("busy")
    start = time.monotonic()
    try:
        return _ask(messages)
    finally:
        used = time.monotonic() - start
        cache.set(_REST.format(user_id), True, max(used * REST_FACTOR, 1))
        # Only our own turn is given back: a slow request may have lost it to another one.
        if cache.get(_TURN) == mine:
            cache.delete(_TURN)


def _ask(messages):
    body = {
        "model": settings.ASSISTANT_MODEL_NAME,
        "messages": messages,
        "stream": False,
        "think": False,
        "format": _SHAPE,
        "keep_alive": "5m",
        "options": {"temperature": 0.2, "num_predict": 200, "num_ctx": 2048},
    }
    request = urllib.request.Request(
        f"{settings.ASSISTANT_MODEL_URL}/api/chat",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        # No proxy and no redirect: what a customer wrote stays on this machine. The answer comes
        # whole, not in a stream, so the timeout of the wait is the timeout of the answer.
        with web.opener().open(request, timeout=TIMEOUT_SECONDS) as response:
            data = json.loads(response.read(ANSWER_MAX_BYTES))
        text = json.loads(data["message"]["content"])["texto"]
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, RecursionError):
        raise ModelUnavailable from None
    if not isinstance(text, str) or not text.strip():
        raise ModelUnavailable
    return text
