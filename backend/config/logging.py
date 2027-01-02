"""Keeps tracking numbers out of the access logs."""

import logging
import re

PUBLIC_TRACK_PATH = "/api/v1/public/track"
STATUS_PAGE_PREFIX = "/estado/"


def _as_sent(path):
    """A pattern of `path` where any character may come encoded: Django routes both the same."""
    return "".join(f"(?:{re.escape(char)}|%{ord(char):02x})" for char in path)


class PublicTrackQueryFilter(logging.Filter):
    # Both start at a fixed text and never go back, so a long path costs its length and no more.
    pattern = re.compile(rf"({_as_sent(PUBLIC_TRACK_PATH)}(?:/|%2f)?)\?[^\s\"']*", re.IGNORECASE)
    # The status page carries the number in the path: `/estado/<number>/`. A path that comes
    # decoded may have spaces in it, so it ends at the protocol, a quote, the query or the text.
    status_page = re.compile(
        rf"({_as_sent(STATUS_PAGE_PREFIX)})[^\"'?]*?(?= HTTP/|[\"'?]|\Z)", re.IGNORECASE
    )

    def redact(self, text):
        return self.pattern.sub(r"\1", self.status_page.sub(r"\1-/", text))

    def filter(self, record):
        if isinstance(record.msg, str):
            record.msg = self.redact(record.msg)
        if isinstance(record.args, tuple):
            record.args = tuple(
                self.redact(item) if isinstance(item, str) else item for item in record.args
            )
        return True
