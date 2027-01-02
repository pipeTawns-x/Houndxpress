"""HTTP adapters of the customer; every read starts from `request.user`."""

from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from assistant import selectors, services
from assistant.api.serializers import (
    BorderWaitSerializer,
    MessageSerializer,
    MyGuideSerializer,
    QuestionSerializer,
    as_cards,
)
from core.parsers import BoundedJSONParser
from tracking.api.errors import ContractResponseMixin
from tracking.api.views import GuidePagination


class MyGuidesView(ContractResponseMixin, APIView):
    """The active guides of who signed in."""

    def get(self, request):
        paginator = GuidePagination()
        guides = paginator.paginate_queryset(selectors.guides_of(request.user), request)
        context = {"readings": selectors.readings_of(request.user)}
        data = MyGuideSerializer(guides, many=True, context=context).data
        return paginator.get_paginated_response(data)


class AssistantThrottle(UserRateThrottle):
    scope = "assistant"


class MessagesView(ContractResponseMixin, APIView):
    """The conversation of who signed in: read it, add a message or delete it."""

    parser_classes = [BoundedJSONParser]

    def get_throttles(self):
        extra = [AssistantThrottle()] if self.request.method == "POST" else []
        return [*super().get_throttles(), *extra]

    def get(self, request):
        messages = services.conversation(request.user)
        return Response({"messages": MessageSerializer(messages, many=True).data})

    def post(self, request):
        serializer = QuestionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        answer = services.answer(request.user, serializer.validated_data["message"], as_cards)
        return Response(
            {
                # As it was kept: a card or a password comes back covered.
                "message": answer.message,
                "reply": answer.reply,
                "guides": as_cards(answer.orders),
                "borderWait": BorderWaitSerializer(answer.wait).data if answer.wait else None,
                "notice": answer.notice,
                "mode": answer.mode,
            }
        )

    def delete(self, request):
        services.forget(request.user)
        return Response(status=204)
