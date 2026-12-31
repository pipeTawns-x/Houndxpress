"""La página pública de una guía: HTML sin JavaScript, que se puede compartir."""

import math

from django.core.exceptions import ValidationError
from django.shortcuts import render
from django.views.decorators.http import require_safe

from tracking import services
from tracking.api.serializers import PublicGuideSerializer
from tracking.api.throttles import StatusPageThrottle
from tracking.models import Stage
from tracking.values import TrackingNumber

POLICY = (
    "default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; "
    "frame-ancestors 'none'"
)


def _public_status(number):
    """Los datos públicos de una guía activa, o ``None`` para cualquier otro número."""
    try:
        number = TrackingNumber(number)
    except ValidationError:
        return None
    guide = services.public_guides([number]).get(number)
    if guide is None:
        return None
    # El mismo serializador que la búsqueda: la página nunca puede mostrar más que ella.
    data = PublicGuideSerializer(guide).data
    rows = guide.status_history.all()
    history = [
        {"label": Stage(row.stage).label, "at": row.timestamp, "location": said["location"]}
        for row, said in zip(rows, data["history"], strict=True)
    ]
    return {
        "number": data["trackingNumber"],
        "stage": data["currentStatus"],
        "stage_label": Stage(data["currentStatus"]).label,
        "location": next((step["location"] for step in reversed(history) if step["location"]), ""),
        "moved_at": history[-1]["at"] if history else None,
        "history": history,
    }


@require_safe
def status_page(request, tracking_number):
    throttle = StatusPageThrottle()
    if throttle.allow_request(request, None):
        guide = _public_status(tracking_number)
        template = "tracking/status.html" if guide else "tracking/status_not_found.html"
        response = render(request, template, {"guide": guide}, status=200 if guide else 404)
    else:
        response = render(request, "tracking/status_throttled.html", status=429)
        response["Retry-After"] = str(math.ceil(throttle.wait() or 1))
    response["Content-Security-Policy"] = POLICY
    response["Cache-Control"] = "no-store"
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response
