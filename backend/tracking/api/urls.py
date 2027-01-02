"""Rutas por número de guía. El prefijo ``api/`` lo define ``config/urls.py``.

Las rutas en español son las de la consigna y responden igual con y sin la diagonal final: una
redirección cambiaría el método o perdería el cuerpo de un POST.
"""

from django.urls import path, re_path

from tracking.api.views import GuideViewSet, PublicTrackView

NUMBER = r"(?P<tracking_number>[^/]+)"
collection = GuideViewSet.as_view({"get": "list", "post": "create"})
detail = GuideViewSet.as_view({"get": "retrieve", "put": "advance", "delete": "destroy"})
urlpatterns = [
    path("v1/guides/", collection),
    path("v1/guides/summary/", GuideViewSet.as_view({"get": "summary"})),
    path("v1/guides/<str:tracking_number>/", detail),
    path("v1/guides/<str:tracking_number>/history/", GuideViewSet.as_view({"get": "history"})),
    path("v1/guides/<str:tracking_number>/advance/", GuideViewSet.as_view({"post": "advance"})),
    path("v1/public/track/", PublicTrackView.as_view()),
    re_path(r"^crear-guia/?$", GuideViewSet.as_view({"post": "create"})),
    re_path(rf"^actualizar-guia/{NUMBER}/?$", GuideViewSet.as_view({"put": "update"})),
    re_path(rf"^obtener-guia/{NUMBER}/?$", GuideViewSet.as_view({"get": "retrieve"})),
    re_path(rf"^eliminar-guia/{NUMBER}/?$", GuideViewSet.as_view({"delete": "destroy"})),
]
