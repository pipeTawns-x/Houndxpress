"""What is known of an order, in types: everything the assistant may say comes from here."""

from dataclasses import dataclass
from datetime import datetime, timedelta

from django.conf import settings
from django.utils import timezone

from tracking.models import Stage
from tracking.values import ALLOWED_LOCATIONS


@dataclass(frozen=True)
class OrderFacts:
    tracking_number: str
    description: str
    destination: str
    stage: Stage
    last_location: str
    last_movement_at: datetime
    days_without_movement: int
    stalled: bool
    touches_laredo: bool
    # When our public page was read saying this same thing, if it was a short while ago.
    read_at: datetime | None = None

    @property
    def is_delivered(self):
        return self.stage == Stage.CARGO_DELIVERED

    @property
    def next_stage(self):
        following = list(Stage)[Stage.values.index(self.stage) + 1 :]
        return following[0] if following else None


def _confirmed_at(reading, stage, location, moved_at):
    """The time of `reading`, unless it is old or says something else: then the database wins."""
    if reading is None:
        return None
    oldest = timezone.now() - timedelta(minutes=settings.ASSISTANT_PACKAGE_MAX_AGE_MINUTES)
    said = (reading.stage, reading.location, reading.moved_at)
    return (
        reading.read_at
        if reading.read_at >= oldest and said == (stage, location, moved_at)
        else None
    )


def facts_of(guide, readings):
    """The facts of a guide; both arguments come from `assistant.selectors`."""
    history = list(guide.status_history.all())
    # A location outside the catalogue may hold internal words, so it stays private.
    locations = [step.location for step in history if step.location in ALLOWED_LOCATIONS]
    moved_at = history[-1].timestamp if history else guide.created_at
    stage = Stage(guide.current_stage)
    # A delivered order is not waiting to move.
    still = timedelta(0) if stage == Stage.CARGO_DELIVERED else timezone.now() - moved_at
    location = locations[-1] if locations else ""
    return OrderFacts(
        tracking_number=guide.tracking_number,
        description=guide.description,
        destination=guide.destination,
        stage=stage,
        last_location=location,
        last_movement_at=moved_at,
        days_without_movement=max(still.days, 0),
        stalled=still > timedelta(days=settings.ASSISTANT_STALLED_AFTER_DAYS),
        touches_laredo=any(
            "laredo" in place.lower() for place in (guide.origin, guide.destination, location)
        ),
        read_at=_confirmed_at(readings.get(guide.pk), stage, location, moved_at),
    )
