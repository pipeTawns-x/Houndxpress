"""gunicorn in the production image."""

import os

from gunicorn.glogging import Logger

from config.logging import PublicTrackQueryFilter

bind = f"0.0.0.0:{os.environ.get('PORT', '8000')}"
# The request limits and the turn of the model live in the memory of one process.
workers = 1
threads = 8
# Longer than the 20 seconds the assistant may wait for the model.
timeout = 30

accesslog = "-"
# No query and no Referer: both may carry a tracking number.
access_log_format = '%(h)s %(t)s "%(m)s %(U)s" %(s)s %(B)s %(M)sms'


class RedactedLogger(Logger):
    """The path of the status page is the tracking number."""

    def atoms(self, resp, req, environ, request_time):
        said = super().atoms(resp, req, environ, request_time)
        return {**said, "U": PublicTrackQueryFilter().redact(said["U"] or "")}


logger_class = RedactedLogger
