"""Settings are evaluated at import time, so each case boots Django in a fresh process."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from django.test import SimpleTestCase

BACKEND_DIR = Path(__file__).resolve().parents[2]
STRONG_KEY = "test-only-" + "k" * 50
PROBE = (
    "import django; django.setup(); from django.conf import settings as s; "
    "print(s.DEBUG, s.SESSION_COOKIE_SECURE, s.CSRF_COOKIE_SECURE, s.SECURE_SSL_REDIRECT)"
)
HEADERS_PROBE = (
    "import django; django.setup(); from django.conf import settings as s; "
    "print(s.SECURE_HSTS_SECONDS, s.SECURE_HSTS_INCLUDE_SUBDOMAINS, s.SECURE_HSTS_PRELOAD, "
    "s.SESSION_COOKIE_NAME, s.CSRF_COOKIE_NAME, s.SESSION_COOKIE_DOMAIN, s.CSRF_COOKIE_DOMAIN, "
    "s.SESSION_COOKIE_PATH, s.CSRF_COOKIE_PATH)"
)
PRODUCTION_ENV = {
    "DJANGO_DEBUG": "false",
    "DJANGO_SECRET_KEY": STRONG_KEY,
    "DJANGO_ALLOWED_HOSTS": "hound.example",
}


def boot(*args: str, **env: str) -> subprocess.CompletedProcess[str]:
    """Run Python in a child process with only the given DJANGO_* variables.

    With no positional arguments it imports the settings and prints the PROBE values.
    """
    child_env = {key: value for key, value in os.environ.items() if not key.startswith("DJANGO_")}
    with tempfile.TemporaryDirectory() as tmp:
        empty_env_file = Path(tmp) / ".env"
        empty_env_file.write_text("", encoding="utf-8")
        child_env.update(
            DJANGO_SETTINGS_MODULE="config.settings",
            DJANGO_ENV_FILE=str(empty_env_file),
            **env,
        )
        return subprocess.run(
            [sys.executable, *(args or ("-c", PROBE))],
            cwd=BACKEND_DIR,
            env=child_env,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )


class SettingsBootTests(SimpleTestCase):
    def test_boots_with_no_environment_variables(self):
        result = boot()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.split(), ["True", "False", "False", "False"])

    def test_production_mode_requires_secret_key(self):
        result = boot(DJANGO_DEBUG="false")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_SECRET_KEY is required", result.stderr)

    def test_production_mode_rejects_insecure_secret_key(self):
        result = boot(
            DJANGO_DEBUG="false",
            DJANGO_SECRET_KEY="django-insecure-copied-from-a-tutorial",
            DJANGO_ALLOWED_HOSTS="hound.example",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("insecure development key", result.stderr)

    def test_production_mode_requires_allowed_hosts(self):
        result = boot(DJANGO_DEBUG="false", DJANGO_SECRET_KEY=STRONG_KEY)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_ALLOWED_HOSTS is required", result.stderr)

    def test_production_mode_boots_with_required_variables(self):
        result = boot(
            DJANGO_DEBUG="false",
            DJANGO_SECRET_KEY=STRONG_KEY,
            DJANGO_ALLOWED_HOSTS="hound.example",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.split(), ["False", "True", "True", "True"])

    def test_production_mode_sends_hsts_for_one_year_with_subdomains_and_preload(self):
        result = boot("-c", HEADERS_PROBE, **PRODUCTION_ENV)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.split()[:3], ["31536000", "True", "True"])

    def test_production_mode_uses_host_prefixed_cookies(self):
        # The __Host- prefix is only valid with Secure, no Domain and Path=/.
        result = boot("-c", HEADERS_PROBE, **PRODUCTION_ENV)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.split()[3:],
            ["__Host-sessionid", "__Host-csrftoken", "None", "None", "/", "/"],
        )

    def test_development_mode_keeps_hsts_off_and_default_cookie_names(self):
        result = boot("-c", HEADERS_PROBE)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.split(),
            ["0", "False", "False", "sessionid", "csrftoken", "None", "None", "/", "/"],
        )

    def test_production_mode_passes_the_deploy_check(self):
        result = boot("manage.py", "check", "--deploy", "--fail-level", "WARNING", **PRODUCTION_ENV)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("System check identified no issues", result.stdout)

    def test_the_origin_of_the_status_pages_is_https_or_this_machine(self):
        probe = (
            "import django; django.setup(); from django.conf import settings as s; "
            "print(repr(s.TRACKING_ORIGIN))"
        )
        for value in ("https://hound.example", "http://127.0.0.1:8017"):
            result = boot("-c", probe, HOUND_TRACKING_ORIGIN=value)
            self.assertEqual(result.stdout.strip(), repr(value), result.stderr)
        self.assertEqual(boot("-c", probe, **PRODUCTION_ENV).stdout.strip(), "''")
        for value in (
            "http://hound.example",
            "https://hound.example/x",
            "https://user@hound.example",
            "file:///etc",
            "https://",
            "https://hound.example:port",
            "http://127.0.0.1.evil.example",
        ):
            with self.subTest(value=value):
                result = boot("-c", probe, HOUND_TRACKING_ORIGIN=value)
                self.assertIn("HOUND_TRACKING_ORIGIN", result.stderr)
                self.assertNotEqual(result.returncode, 0)

    def test_the_model_only_runs_on_this_machine(self):
        probe = (
            "import django; django.setup(); from django.conf import settings as s; "
            "print(s.ASSISTANT_MODEL_URL, s.ASSISTANT_MODEL_NAME)"
        )
        result = boot("-c", probe, HOUND_MODEL_URL="http://127.0.0.1:11434")
        self.assertEqual(result.stdout.strip(), "http://127.0.0.1:11434 qwen3:4b", result.stderr)
        # From a container, this same machine has another name.
        docker = "http://host.docker.internal:11434"
        result = boot("-c", probe, HOUND_MODEL_URL=docker)
        self.assertEqual(result.stdout.strip(), f"{docker} qwen3:4b", result.stderr)
        for name, value in (
            ("HOUND_TRACKING_ORIGIN", docker),
            ("HOUND_MODEL_URL", "https://models.example"),
            ("HOUND_MODEL_URL", "http://host.docker.internal.models.example:11434"),
            ("HOUND_MODEL_URL", "http://192.168.1.5:11434"),
            ("HOUND_MODEL_NAME", "qwen3:480b-cloud"),
        ):
            with self.subTest(value=value):
                result = boot("-c", probe, **{name: value})
                self.assertIn(name, result.stderr)
                self.assertNotEqual(result.returncode, 0)

    def test_the_proxy_is_trusted_only_when_it_is_said(self):
        probe = (
            "import django; django.setup(); from django.conf import settings as s; "
            "print(s.SECURE_PROXY_SSL_HEADER, s.REST_FRAMEWORK['NUM_PROXIES'])"
        )
        self.assertEqual(boot("-c", probe, **PRODUCTION_ENV).stdout.strip(), "None 0")
        behind = {"HOUND_TRUST_PROXY_HTTPS": "true", "HOUND_PROXY_COUNT": "1"}
        self.assertEqual(
            boot("-c", probe, **PRODUCTION_ENV, **behind).stdout.strip(),
            "('HTTP_X_FORWARDED_PROTO', 'https') 1",
        )
        self.assertNotEqual(boot("-c", probe, HOUND_PROXY_COUNT="-1").returncode, 0)

    def test_the_database_is_sqlite_unless_a_postgres_address_is_given(self):
        probe = (
            "from config import settings; d = settings.DATABASES['default']; "
            "print(d['ENGINE'].rsplit('.')[-1], d['NAME'], d.get('HOST'), d.get('PASSWORD'))"
        )
        result = boot("-c", probe, HOUND_SQLITE_PATH="/data/x.sqlite3")
        self.assertEqual(result.stdout.strip(), "sqlite3 /data/x.sqlite3 None None", result.stderr)
        result = boot("-c", probe, DATABASE_URL="postgres://ana:a%40b@db.example:5432/hound")
        self.assertEqual(result.stdout.strip(), "postgresql hound db.example a@b", result.stderr)
        probe = "from config import settings; print(settings.DATABASES['default']['OPTIONS'])"
        for query, mode in (("", "require"), ("?sslmode=verify-full", "verify-full")):
            result = boot("-c", probe, DATABASE_URL=f"postgres://ana:x@db.example/hound{query}")
            self.assertEqual(result.stdout.strip(), f"{{'sslmode': '{mode}'}}", result.stderr)
        for url in (
            "mysql://ana:secreto@db.example/hound",
            "postgres://ana:secreto@db.example",
            "postgres://ana:secreto@db.example:port/hound",
        ):
            with self.subTest(url=url):
                result = boot("-c", probe, DATABASE_URL=url)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("DATABASE_URL", result.stderr)
                self.assertNotIn("secreto", result.stderr)
