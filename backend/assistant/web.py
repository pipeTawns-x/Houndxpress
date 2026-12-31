"""One bounded GET for the two readers of the assistant.

The address always comes from a setting or a constant, never from a person. No proxy, no redirect,
and a limit of size and of total time: `urlopen` only limits each wait, so a page that arrives
drop by drop would never end.
"""

import http.client
import time
import urllib.error
import urllib.request

PAGE_MAX_BYTES = 256 * 1024
TIMEOUT_SECONDS = 10
_CHUNK = 16 * 1024


class ReadingFailed(Exception):
    """The reading did not finish; the message says why, in words for the terminal."""

    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def opener():
    """A client that asks the address directly and never goes to another one."""
    return urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())


def read(response, max_bytes, until):
    """The body of an open answer, or `ReadingFailed` past `max_bytes` or the moment `until`."""
    body = bytearray()
    while piece := response.read1(_CHUNK):
        body += piece
        if len(body) > max_bytes:
            raise ReadingFailed("La página pesa más de lo permitido.")
        if time.monotonic() > until:
            raise ReadingFailed("La página tardó demasiado.")
    return bytes(body)


def get(url, *, accept, max_bytes=None):
    """The body of `url`, or `ReadingFailed`. The message never repeats what the server said."""
    limit = PAGE_MAX_BYTES if max_bytes is None else max_bytes
    start = time.monotonic()
    request = urllib.request.Request(
        url, headers={"User-Agent": "houndxpress-reader", "Accept": accept}
    )
    try:
        with opener().open(request, timeout=TIMEOUT_SECONDS) as response:
            return read(response, limit, start + TIMEOUT_SECONDS)
    except urllib.error.HTTPError as error:
        error.close()
        raise ReadingFailed(f"La página contestó {error.code}.", error.code) from None
    except (OSError, http.client.HTTPException) as error:
        raise ReadingFailed(f"No se pudo leer la página: {type(error).__name__}.") from None
