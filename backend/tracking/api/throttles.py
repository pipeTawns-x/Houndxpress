"""Tracking spends one unit per requested number, repeated ones included."""

from rest_framework.throttling import SimpleRateThrottle


class PublicTrackThrottle(SimpleRateThrottle):
    scope = "public_track"
    rate = None

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}

    def weight(self, request):
        """How many numbers the request asks for; ``None`` if it never reads any guide."""
        # Invalid input reads no guide; AnonRateThrottle, also on PublicTrackView, counts it.
        from tracking.api.serializers import TrackQuerySerializer

        serializer = TrackQuerySerializer(data=request.query_params)
        if not serializer.is_valid():
            return None
        return len(serializer.validated_data["numbers"])

    def allow_request(self, request, view):
        weight = self.weight(request)
        if weight is None:
            return True
        self.key = self.get_cache_key(request, view)
        self.history = self.cache.get(self.key, [])
        self.now = self.timer()
        while self.history and self.history[-1] <= self.now - self.duration:
            self.history.pop()
        if len(self.history) + weight > self.num_requests:
            return self.throttle_failure()
        self.history = [self.now] * weight + self.history
        self.cache.set(self.key, self.history, self.duration)
        return True


class StatusPageThrottle(PublicTrackThrottle):
    """A guide page spends one unit of the same limit as the search."""

    def weight(self, request):
        return 1
