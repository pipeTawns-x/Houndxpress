"""URL configuration for the Hound Express backend."""

from django.contrib import admin
from django.urls import include, path, re_path

from config.admin_throttle import throttled_admin_login
from config.site import CLIENT_ROUTE, home, react_page
from tracking.pages import status_page

urlpatterns = [
    path("", home),
    # Must precede admin.site.urls, which serves this same path with no limit.
    path("admin/login/", throttled_admin_login),
    path("admin/", admin.site.urls),
    path("estado/<str:tracking_number>/", status_page, name="status-page"),
    path("api/", include("tracking.api.urls")),
    path("api/v1/auth/", include("accounts.api.urls")),
    path("api/v1/", include("core.urls")),
    path("api/v1/", include("assistant.api.urls")),
    re_path(CLIENT_ROUTE, react_page),
]

handler404 = "config.site.not_found"
