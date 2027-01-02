"""Reads DATABASE_URL, the one variable hosting services give for PostgreSQL."""

from urllib.parse import parse_qsl, unquote, urlsplit

from django.core.exceptions import ImproperlyConfigured


def postgres_from(url):
    """The Django settings of `postgres://user:password@host:port/name?sslmode=require`."""
    # The address holds a password, so no message repeats it.
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        raise ImproperlyConfigured("DATABASE_URL is not a valid address.") from None
    name = unquote(parts.path.removeprefix("/"))
    if parts.scheme not in {"postgres", "postgresql"} or not parts.hostname or not name:
        raise ImproperlyConfigured("DATABASE_URL must look like postgres://user:...@host/name.")
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": name,
        "USER": unquote(parts.username or ""),
        "PASSWORD": unquote(parts.password or ""),
        "HOST": parts.hostname,
        "PORT": port or "",
        "CONN_MAX_AGE": 60,
        "CONN_HEALTH_CHECKS": True,
        # Encrypted unless the address says otherwise.
        "OPTIONS": {"sslmode": "require"} | dict(parse_qsl(parts.query)),
    }
