"""Django settings for the Hound Express backend.

Every value comes from environment variables, optionally loaded from backend/.env.
With no variables at all the project runs in local development mode.

https://docs.djangoproject.com/en/5.2/topics/settings/
https://docs.djangoproject.com/en/5.2/ref/settings/
"""

import os
from pathlib import Path
from urllib.parse import urlsplit

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

from config.database import postgres_from

BASE_DIR = Path(__file__).resolve().parent.parent

# Variables already set in the environment win over the file. A missing file is fine.
load_dotenv(os.environ.get("DJANGO_ENV_FILE") or BASE_DIR / ".env")


def env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name, "").strip().lower()
    if not raw:
        return default
    if raw in {"1", "true", "yes", "on"}:
        return True
    if raw in {"0", "false", "no", "off"}:
        return False
    raise ImproperlyConfigured(f"{name} must be true or false, got {raw!r}.")


def env_int(name: str, default: int, minimum: int = 1) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    if not raw.isascii() or not raw.isdecimal() or int(raw) < minimum:
        raise ImproperlyConfigured(f"{name} must be a whole number from {minimum}, got {raw!r}.")
    return int(raw)


def env_origin(name: str, default: str = "", *, local_only: bool = False) -> str:
    """An address without path: HTTPS, or plain HTTP only when it stays on this machine."""
    raw = os.environ.get(name, "").strip().rstrip("/") or default
    if not raw:
        return ""
    try:
        parts = urlsplit(raw)
        is_origin = bool(parts.hostname) and raw == f"{parts.scheme}://{parts.netloc}"
        parts.port  # noqa: B018 - reading it validates the number
    except ValueError:
        is_origin = False
    this_machine = {"localhost", "127.0.0.1", "::1"}
    if local_only:
        this_machine.add("host.docker.internal")  # how a container calls the machine it runs on
    is_local = is_origin and parts.hostname in this_machine
    if (
        not is_origin
        or "@" in parts.netloc
        or parts.scheme not in {"http", "https"}
        or (not is_local and (local_only or parts.scheme == "http"))
    ):
        where = "on this machine" if local_only else "over HTTPS or on this machine"
        raise ImproperlyConfigured(f"{name} must be an address {where}, with no path.")
    return raw


def env_list(name: str, default: list[str]) -> list[str]:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    return [item.strip() for item in raw.split(",") if item.strip()]


# --- Core -------------------------------------------------------------------------------

DEBUG = env_bool("DJANGO_DEBUG", True)

# Local development only. Production mode (DJANGO_DEBUG=false) refuses to start with it, so it
# protects nothing real; that is why bandit's hardcoded-password finding is silenced here.
DEV_ONLY_SECRET_KEY = "django-insecure-dev-only-never-use-this-key-outside-local-development"  # nosec B105

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "").strip()
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("DJANGO_SECRET_KEY is required when DJANGO_DEBUG is false.")
    SECRET_KEY = DEV_ONLY_SECRET_KEY
elif not DEBUG and SECRET_KEY.startswith("django-insecure"):
    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY must not be an insecure development key when DJANGO_DEBUG is false."
    )

ALLOWED_HOSTS = env_list(
    "DJANGO_ALLOWED_HOSTS", ["localhost", "127.0.0.1", "[::1]"] if DEBUG else []
)
if not DEBUG and not ALLOWED_HOSTS:
    raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS is required when DJANGO_DEBUG is false.")

# The React app reaches the API through a proxy (Vite :5173, nginx :8080), so the browser sends
# that origin. Production lists its own HTTPS origin in this variable.
CSRF_TRUSTED_ORIGINS = env_list(
    "DJANGO_CSRF_TRUSTED_ORIGINS",
    [f"http://{host}:{port}" for host in ("localhost", "127.0.0.1") for port in (5173, 8080)]
    if DEBUG
    else [],
)

if not DEBUG:
    # Production only: local development keeps plain HTTP and the default cookie names.
    # With these values `manage.py check --deploy` reports no issues.
    SECURE_SSL_REDIRECT = True
    # HSTS for one year, subdomains included, ready for the preload list (ASVS 3.4.1).
    # Browsers then refuse plain HTTP for the whole domain, so serve every subdomain over
    # HTTPS before the first deployment.
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    # Secure cookies with the __Host- prefix (ASVS 3.3.1): the browser accepts them only over
    # HTTPS, for this exact host and path /, so a subdomain cannot set or overwrite them.
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_NAME = "__Host-sessionid"
    CSRF_COOKIE_NAME = "__Host-csrftoken"
    # A client can send this header too. Turn it on only behind a proxy that always overwrites it;
    # there Django needs it to know the visitor came over HTTPS.
    if env_bool("HOUND_TRUST_PROXY_HTTPS", False):
        SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# The other headers of the site are in config/security_headers.py.
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

# --- Applications -----------------------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "accounts.apps.AccountsConfig",
    "core.apps.CoreConfig",
    "tracking.apps.TrackingConfig",
    "assistant.apps.AssistantConfig",
]

MIDDLEWARE = [
    "config.security_headers.SecurityHeadersMiddleware",
    "django.middleware.security.SecurityMiddleware",
    # In development `runserver` serves the static files and Vite the React app.
    *([] if DEBUG else ["whitenoise.middleware.WhiteNoiseMiddleware"]),
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# --- Database ---------------------------------------------------------------------------

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ.get("HOUND_SQLITE_PATH", "").strip() or BASE_DIR / "db.sqlite3",
        # IMMEDIATE takes the write lock at BEGIN, so a second writer waits instead of failing.
        "OPTIONS": {"transaction_mode": "IMMEDIATE", "timeout": 20},
    }
}
# PostgreSQL also needs its driver, which is not a dependency yet.
if DATABASE_URL := os.environ.get("DATABASE_URL", "").strip():
    DATABASES["default"] = postgres_from(DATABASE_URL)

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Authentication ---------------------------------------------------------------------

# Swappable user model, set before the first migration (see accounts/models.py).
AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    # OWASP ASVS 5.0 6.2.1 requires at least 8 characters and strongly recommends 15.
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 12},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    # NumericPasswordValidator stays out: ASVS 6.2.5 forbids rules on which characters a
    # password may contain, and length plus the common-password list already apply.
]

# --- Internationalization ---------------------------------------------------------------

LANGUAGE_CODE = "es-mx"
# With USE_TZ on, datetimes are always stored in UTC. TIME_ZONE only sets the default
# display zone; UTC is a neutral choice for sites on both sides of the border.
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# --- Static files -----------------------------------------------------------------------

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# The React build, when this process also serves the site. Empty: another server does it.
FRONTEND_DIR = os.environ.get("HOUND_FRONTEND_DIR", "").strip()

if not DEBUG:
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
    }
    WHITENOISE_ROOT = FRONTEND_DIR or None
    # Vite writes a fingerprint in the name of everything under /assets.
    WHITENOISE_IMMUTABLE_FILE_TEST = r"^/assets/"

# --- Django REST Framework --------------------------------------------------------------

REST_FRAMEWORK = {
    # Secure by default: every endpoint requires a session unless it opts out explicitly.
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    # JSON first: curl gets JSON, a browser gets the browsable API. The JSON renderer adds
    # `charset=utf-8` to the Content-Type (ASVS 4.1.1; see config/renderers.py).
    "DEFAULT_RENDERER_CLASSES": [
        "config.renderers.UTF8JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ],
    "DEFAULT_PARSER_CLASSES": [
        "core.parsers.BoundedJSONParser",
        "rest_framework.parsers.FormParser",
        "rest_framework.parsers.MultiPartParser",
    ],
    # Request limits per client (ASVS 6.1.1). UserRateThrottle also counts anonymous clients
    # by IP address, so both rates leave room for a health probe every few seconds. The
    # history lives in the default cache. The admin login is a Django view, not a DRF one, so
    # of these limits it only gets "login", through config/admin_throttle.py.
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "60/minute",
        "user": "120/minute",
        "public_track": "60/minute",
        "login": "5/minute",
        "assistant": "20/minute",
    },
    # How many proxies of ours are in front. With 0, clients are told apart by REMOTE_ADDR:
    # X-Forwarded-For comes from the client, so trusting it would let anyone reset their limit.
    # With N, the address is the one N places from its end, which our own proxies wrote.
    "NUM_PROXIES": env_int("HOUND_PROXY_COUNT", 0, minimum=0),
}

# --- Customer assistant -----------------------------------------------------------------

# An order that has not been delivered and moved longer ago than this is told as "stalled".
ASSISTANT_STALLED_AFTER_DAYS = env_int("HOUND_STALLED_AFTER_DAYS", 3)

# Our own site, where `manage.py read_package_status` reads the public status pages. It never
# comes from a parameter or a request.
TRACKING_ORIGIN = env_origin("HOUND_TRACKING_ORIGIN", "http://127.0.0.1:8000" if DEBUG else "")
# A reading older than this is not shown.
ASSISTANT_PACKAGE_MAX_AGE_MINUTES = env_int("HOUND_PACKAGE_MAX_AGE_MINUTES", 60)
ASSISTANT_BORDER_MAX_AGE_MINUTES = env_int("HOUND_BORDER_MAX_AGE_MINUTES", 120)

# Ollama on this same machine. Empty: the assistant answers with its rules. A name that ends in
# "cloud" runs on somebody else's servers, so it is refused.
ASSISTANT_MODEL_URL = env_origin("HOUND_MODEL_URL", local_only=True)
ASSISTANT_MODEL_NAME = os.environ.get("HOUND_MODEL_NAME", "").strip() or "qwen3:4b"
if ASSISTANT_MODEL_NAME.lower().endswith("cloud"):
    raise ImproperlyConfigured("HOUND_MODEL_NAME must be a model that runs on this machine.")

# Redact public tracking query strings in development access logs too.
# The production proxy/server must apply the same redaction to its own access log.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "public_track_query": {"()": "config.logging.PublicTrackQueryFilter"},
        "production": {"()": "django.utils.log.RequireDebugFalse"},
    },
    "formatters": {
        "django.server": {
            "()": "django.utils.log.ServerFormatter",
            "format": "[{server_time}] {message}",
            "style": "{",
        },
    },
    "loggers": {
        "django.server": {"handlers": ["django.server"], "level": "INFO", "propagate": False},
        # It names the path of every 404 and 429, so it needs the same redaction.
        "django.request": {"handlers": ["errors"], "filters": ["public_track_query"]},
    },
    "handlers": {
        # Without DEBUG Django only mails its errors, and nobody receives that mail.
        "errors": {
            "class": "logging.StreamHandler",
            "level": "ERROR",
            "filters": ["production"],
        },
        "django.server": {
            "class": "logging.StreamHandler",
            "filters": ["public_track_query"],
            "formatter": "django.server",
        },
    },
}
