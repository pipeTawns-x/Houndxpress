"""The production server: WhiteNoise with the React build, and gunicorn's access log.

Both packages are only used in production; without them installed these tests are skipped.
"""

import os
import runpy
import tempfile
from datetime import timedelta
from importlib.util import find_spec
from pathlib import Path
from types import SimpleNamespace
from unittest import skipUnless

from django.conf import settings
from django.test import SimpleTestCase

from core.tests.test_settings import PRODUCTION_ENV, boot

SITE_PROBE = """
import django; django.setup()
from django.core.management import call_command
from django.test import Client
call_command("collectstatic", interactive=False, verbosity=0)
client = Client(headers={"host": "hound.example"})
for path in ("/", "/rastreo", "/assets/index-abc123.js", "/assets/viejo.js", "/.env"):
    r = client.get(path, secure=True)
    body = b"".join(r.streaming_content) if r.streaming else r.content
    print(path, r.status_code, b"PAGE" in body, "immutable" in r.get("Cache-Control", ""),
          "script-src 'self'" in r["Content-Security-Policy"], r["X-Frame-Options"])
"""


class ProductionServerTests(SimpleTestCase):
    @skipUnless(find_spec("whitenoise"), "whitenoise is not installed")
    def test_the_build_is_served_with_the_headers_of_the_site(self):
        with tempfile.TemporaryDirectory() as folder:
            build = Path(folder, "site")
            (build / "assets").mkdir(parents=True)
            (build / "index.html").write_text("PAGE")
            (build / "assets" / "index-abc123.js").write_text("1")
            probe = f"import config.settings as s; s.STATIC_ROOT = {folder + '/static'!r}\n"
            result = boot("-c", probe + SITE_PROBE, **PRODUCTION_ENV, HOUND_FRONTEND_DIR=str(build))
        self.assertEqual(
            result.stdout.splitlines(),
            [
                "/ 200 True False True DENY",
                "/rastreo 200 True False True DENY",
                "/assets/index-abc123.js 200 False True True DENY",
                "/assets/viejo.js 404 False False True DENY",
                "/.env 404 False False True DENY",
            ],
            result.stderr,
        )

    @skipUnless(find_spec("gunicorn") and os.name == "posix", "gunicorn is not installed")
    def test_the_access_log_has_no_tracking_number(self):
        from gunicorn.config import Config

        server = runpy.run_path(str(settings.BASE_DIR / "gunicorn.conf.py"))
        logger = server["logger_class"](Config())
        number = "2190000000000013"
        environ = {
            "REQUEST_METHOD": "GET",
            "RAW_URI": f"/estado/{number}/?n={number}",
            "PATH_INFO": f"/estado/{number}/",
            "QUERY_STRING": f"n={number}",
            "HTTP_REFERER": f"https://hound.example/estado/{number}/",
            "SERVER_PROTOCOL": "HTTP/1.1",
            "REMOTE_ADDR": "192.0.2.1",
        }
        answer = SimpleNamespace(status="200 OK", sent=5, response_length=5, headers=[])
        said = logger.atoms(answer, SimpleNamespace(headers=[]), environ, timedelta(seconds=1))
        line = server["access_log_format"] % logger.atoms_wrapper_class(said)
        self.assertIn("/estado/-/", line)
        self.assertNotIn(number, line)
