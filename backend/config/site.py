"""The React build, when this same process serves it (`settings.FRONTEND_DIR`)."""

from pathlib import Path

from django.conf import settings
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect
from django.views.decorators.http import require_safe
from django.views.defaults import page_not_found

# A client route has no dot, so neither a missing file nor /.env gets the page with a 200.
CLIENT_ROUTE = r"^(?!(?:api|admin|static|estado|assets|media)(?:/|$))[^.]+$"


@require_safe
def react_page(request):
    """The page React starts from; its router decides what to show."""
    if not settings.FRONTEND_DIR:
        raise Http404
    page = (Path(settings.FRONTEND_DIR) / "index.html").read_bytes()
    # It names the current files of the build, so the browser asks again each time.
    return HttpResponse(page, headers={"Cache-Control": "no-cache"})


def home(request):
    return react_page(request) if settings.FRONTEND_DIR else redirect("health")


def not_found(request, exception):
    """The API always answers JSON, also on a path that does not exist."""
    if request.path.startswith("/api/"):
        return JsonResponse({"detail": "No encontrado.", "code": "not_found"}, status=404)
    return page_not_found(request, exception)
