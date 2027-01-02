"""The only place of the assistant that reads guides, always those of the person who asks.

There is no function here that takes a tracking number: a number is looked for among the guides
already read for that person, so one that belongs to somebody else and one that does not exist
follow the same path.
"""

from django.db.models import Case, Prefetch, Value, When

from assistant.models import PackageReading, ReadPackage
from tracking.models import Guide, Stage, StatusHistory


def guides_of(user):
    """The active guides of `user`, newest first, staff and superusers included."""
    # Without `updated_by`: the names of the staff are never loaded here.
    history = Prefetch("status_history", queryset=StatusHistory.objects.order_by("pk"))
    return (
        Guide.objects.filter(customer=user, is_archived=False)
        .prefetch_related(history)
        .order_by("-created_at")
    )


def readings_of(user):
    """What the last good reading says of the guides of `user`, by guide id."""
    rows = ReadPackage.objects.filter(
        guide__customer=user, reading__status=PackageReading.Status.GOOD
    ).select_related("reading")
    return {row.guide_id: row for row in rows.order_by("reading_id")}


def guides_to_read():
    """For the package reader: active guides with an owner, those still on their way first."""
    return list(
        Guide.objects.filter(is_archived=False, customer__isnull=False)
        .annotate(
            arrived=Case(When(current_stage=Stage.CARGO_DELIVERED, then=Value(1)), default=Value(0))
        )
        .order_by("arrived", "-updated_at")
        .only("pk", "tracking_number")
    )


def is_active(guide):
    return Guide.objects.filter(pk=guide.pk, is_archived=False).exists()
