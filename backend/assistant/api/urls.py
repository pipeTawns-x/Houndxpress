from django.urls import path

from assistant.api.views import MessagesView, MyGuidesView

urlpatterns = [
    path("me/guides/", MyGuidesView.as_view()),
    path("assistant/messages/", MessagesView.as_view()),
]
