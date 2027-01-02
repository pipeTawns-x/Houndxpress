"""The reader of our own status pages (`/estado/<number>/`), and nothing else.

It asks the page of every active guide that has an owner and reads its stage, its last location
and its last movement with the selectors below. The address is `settings.TRACKING_ORIGIN` and only
that. What the page says is data: a stage outside the list stops the reading, and a location
outside our catalogue is not kept.
"""

import datetime
import logging
import time

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from assistant import selectors, web
from assistant.html import parse
from assistant.models import PackageReading, ReadPackage
from assistant.web import ReadingFailed
from tracking.models import Stage
from tracking.values import ALLOWED_LOCATIONS

logger = logging.getLogger(__name__)

# The page, in tracking/templates/tracking/status.html.
PACKAGE = "article[data-package]"
STAGE = "article[data-package] p[data-stage]"
LOCATION = "article[data-package] span[data-last-location]"
MOVEMENT = "article[data-package] time[data-last-movement]"

MAX_PAGES = 300
# The page shares the limit of the public search, 60 per minute.
PAUSE_SECONDS = 1.1
# A reading older than this and still "running" died without saying so (a killed process).
STALE_AFTER = datetime.timedelta(hours=1)

Status = PackageReading.Status


def _start():
    """The row of this reading; refused while another one runs."""
    PackageReading.objects.filter(
        status=Status.RUNNING, started_at__lt=timezone.now() - STALE_AFTER
    ).update(status=Status.FAILED, error="Se quedó a medias.", finished_at=timezone.now())
    try:
        with transaction.atomic():
            return PackageReading.objects.create()
    except IntegrityError:
        raise ReadingFailed("Ya hay una lectura en curso; espere a que termine.") from None


def _package(html, guide):
    page = parse(html.decode("utf-8", errors="replace"))
    package, stage = page.first(PACKAGE), page.first(STAGE)
    location, movement = page.first(LOCATION), page.first(MOVEMENT)
    if package is None or package.attrs["data-package"] != guide.tracking_number:
        raise ReadingFailed("Una página no es la de la guía pedida.")
    if stage is None or stage.attrs["data-stage"] not in Stage.values:
        raise ReadingFailed("Una página dice una etapa que no existe.")
    now = timezone.now()
    try:
        moved_at = parse_datetime(movement.attrs.get("datetime", "")) if movement else None
    except ValueError:
        moved_at = None
    if moved_at is None or timezone.is_naive(moved_at) or moved_at > now:
        raise ReadingFailed("Una página dice una fecha que no se entiende.")
    said = location.text() if location is not None else ""
    return ReadPackage(
        guide=guide,
        stage=stage.attrs["data-stage"],
        location=said if said in ALLOWED_LOCATIONS else "",
        moved_at=moved_at,
        read_at=now,
    )


def _read(guides):
    for position, guide in enumerate(guides):
        if position:
            time.sleep(PAUSE_SECONDS)
        try:
            url = f"{settings.TRACKING_ORIGIN}/estado/{guide.tracking_number}/"
            yield _package(web.get(url, accept="text/html"), guide)
        except ReadingFailed as failure:
            # Archived after the list was made: its page is rightly gone.
            if failure.status != 404 or selectors.is_active(guide):
                raise


def read_packages():
    """Read the pages and keep them. Return the good reading and how many guides were left out."""
    if not settings.TRACKING_ORIGIN:
        raise ReadingFailed("Falta HOUND_TRACKING_ORIGIN, la dirección de nuestro sitio.")
    reading = _start()
    packages = []
    try:
        guides = selectors.guides_to_read()
        packages.extend(_read(guides[:MAX_PAGES]))
        with transaction.atomic():
            for package in packages:
                package.reading = reading
            ReadPackage.objects.bulk_create(packages)
            reading.status = Status.GOOD
            reading.pages = len(packages)
            reading.finished_at = timezone.now()
            reading.save()
            # Only the last good one is ever shown.
            PackageReading.objects.filter(status=Status.GOOD, pk__lt=reading.pk).delete()
    except BaseException as error:
        reason = str(error) if isinstance(error, ReadingFailed) else type(error).__name__
        logger.warning("The reading of the status pages failed: %s", reason)
        PackageReading.objects.filter(pk=reading.pk).update(
            status=Status.FAILED, error=reason[:200], finished_at=timezone.now()
        )
        raise
    return reading, max(len(guides) - MAX_PAGES, 0)
