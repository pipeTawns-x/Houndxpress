"""Servers that behave as each test chooses."""

import http.server
import json
import threading
import time


class _Handler(http.server.BaseHTTPRequestHandler):
    def _answer(self):
        server = self.server
        server.asked.append(self.path)
        length = int(self.headers.get("Content-Length", 0))
        if length:
            # Written again with the accents as letters: an escaped "ñ" would hide a leak.
            sent = json.loads(self.rfile.read(length))
            server.received.append(json.dumps(sent, ensure_ascii=False))
        time.sleep(server.delay)
        self.send_response(server.status)
        for name, value in server.extra_headers.items():
            self.send_header(name, value)
        self.end_headers()
        for piece in server.pieces or [server.body]:
            self.wfile.write(piece)
            self.wfile.flush()
            time.sleep(server.pause)

    do_GET = do_POST = _answer

    def log_message(self, *args):
        pass


def serve(test, body=b"", *, status=200, headers=None, delay=0, pieces=None, pause=0):
    """Start a server on this machine; `server.url` is its address and `server.asked` its paths."""
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    server.asked, server.received = [], []
    server.body, server.status, server.extra_headers = body, status, headers or {}
    server.delay, server.pieces, server.pause = delay, pieces, pause
    server.handle_error = lambda *args: None  # a client that gave up
    server.url = f"http://127.0.0.1:{server.server_address[1]}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    test.addCleanup(server.server_close)
    test.addCleanup(server.shutdown)
    return server
