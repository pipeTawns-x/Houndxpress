from django.urls import path

from assistant.api.views import MyGuidesView

urlpatterns = [
    path("me/guides/", MyGuidesView.as_view()),
]
