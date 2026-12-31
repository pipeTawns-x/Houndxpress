"""HTTP adapters of the customer; every read starts from `request.user`."""

from rest_framework.views import APIView

from assistant import selectors
from assistant.api.serializers import MyGuideSerializer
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
