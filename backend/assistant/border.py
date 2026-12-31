"""Cargo waits at the Laredo crossings, from the public list of the U.S. CBP.

A command reads it, never a conversation. From the source stay only whole numbers, states of a
closed list and the time; the names of the crossings are ours. The wait is the one to enter the
United States, so it is a general fact and never the cause of anything.
"""

import json
import re
from datetime import datetime, timedelta, timezone
from typing import NamedTuple

from django.conf import settings
from django.db import transaction
from django.utils import timezone as clock

from assistant import web
from assistant.models import BorderWait
from assistant.web import ReadingFailed

SOURCE = "https://bwt.cbp.gov/api/bwtnew"
# The whole list weighs about 130 KB.
MAX_BYTES = 1024 * 1024
PORT = "Laredo"
# The crossings of Laredo with cargo lanes, in the order they are shown. Bridges I and II have none.
CROSSINGS = {
    "230404": "Puente del Comercio Mundial",
    "230403": "Puente Colombia-Solidaridad",
}
MAX_MINUTES = 24 * 60

Lane, Status = BorderWait.Lane, BorderWait.Status
_LANES = {Lane.STANDARD: "standard_lanes", Lane.FAST: "FAST_lanes"}
_STATUSES = {"no delay": Status.NO_DELAY, "delay": Status.DELAY, "Lanes Closed": Status.CLOSED}
# Laredo is on Central Time.
_ZONES = {"CST": timezone(timedelta(hours=-6)), "CDT": timezone(timedelta(hours=-5))}
_HOUR = re.compile(r"At (?:(Noon|Midnight)|(\d{1,2}:\d{2} [ap]m)) (CST|CDT)", re.ASCII)


def _number(said, most):
    if not isinstance(said, str) or not re.fullmatch(r"\d{1,4}", said, re.ASCII):
        return None
    return int(said) if int(said) <= most else None


def _measured_at(crossing, said):
    """The time of a measure: its hour comes alone, and the day is the one of the list."""
    try:
        named, hour, zone = _HOUR.fullmatch(said).groups()
        hour = {"Noon": "12:00 pm", "Midnight": "12:00 am"}.get(named, hour)
        listed = datetime.strptime(f"{crossing['date']} {crossing['time']}", "%m/%d/%Y %H:%M:%S")
        measured = datetime.combine(listed, datetime.strptime(hour, "%I:%M %p").time())
    except (AttributeError, KeyError, TypeError, ValueError):
        return None
    if measured > listed:
        measured -= timedelta(days=1)
    measured = measured.replace(tzinfo=_ZONES[zone])
    # A measure from the future is not one.
    return measured if measured <= clock.now() + timedelta(minutes=10) else None


def _lane(crossing, lane):
    """The fields of one lane; anything not understood leaves it as unknown."""
    lanes = crossing.get("commercial_vehicle_lanes")
    said = lanes.get(_LANES[lane]) if isinstance(lanes, dict) else None
    unknown = {
        "status": Status.UNKNOWN,
        "minutes": None,
        "lanes_open": None,
        "measured_at": clock.now(),
    }
    if not isinstance(said, dict) or not isinstance(said.get("operational_status"), str):
        return unknown
    status = _STATUSES.get(said["operational_status"])
    if status is None:
        return unknown
    if status == Status.CLOSED:
        return {**unknown, "status": status}
    minutes = _number(said.get("delay_minutes"), MAX_MINUTES)
    measured_at = _measured_at(crossing, said.get("update_time"))
    if minutes is None or measured_at is None:
        return unknown
    return {
        "status": status,
        "minutes": minutes,
        "lanes_open": _number(said.get("lanes_open"), 99),
        "measured_at": measured_at,
    }


def read_waits():
    """Read the list and keep the lanes of our crossings. Return how many were kept."""
    body = web.get(SOURCE, accept="application/json", max_bytes=MAX_BYTES)
    try:
        crossings = json.loads(body)
    except (ValueError, RecursionError):
        raise ReadingFailed("La fuente no contestó una lista que se entienda.") from None
    ours = [
        crossing
        for crossing in (crossings if isinstance(crossings, list) else [])
        if isinstance(crossing, dict)
        and isinstance(crossing.get("port_number"), str)
        and crossing["port_number"] in CROSSINGS
    ]
    if not ours:
        raise ReadingFailed("La lista no trae los cruces de carga de Laredo.")
    with transaction.atomic():
        for crossing in ours:
            for lane in Lane:
                BorderWait.objects.update_or_create(
                    port_number=crossing["port_number"],
                    lane=lane,
                    defaults=_lane(crossing, lane),
                )
    return len(ours) * len(Lane)


class Wait(NamedTuple):
    port: str
    crossing: str
    lane: str
    minutes: int
    read_at: datetime


def latest():
    """The wait to show: recent and with its lane open; the standard lane goes first."""
    oldest = clock.now() - timedelta(minutes=settings.ASSISTANT_BORDER_MAX_AGE_MINUTES)
    rows = {
        (row.lane, row.port_number): row
        for row in BorderWait.objects.filter(
            status__in=[Status.NO_DELAY, Status.DELAY], measured_at__gte=oldest
        )
    }
    order = ((lane, port) for lane in Lane for port in CROSSINGS)
    row = next((rows[key] for key in order if key in rows), None)
    if row is None:
        return None
    return Wait(PORT, CROSSINGS[row.port_number], row.lane, row.minutes, row.measured_at)
