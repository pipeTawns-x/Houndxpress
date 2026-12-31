"""Explicit fields: what a customer sees of an order."""

from rest_framework import serializers

from assistant.facts import facts_of
from tracking.api.serializers import PublicHistorySerializer


class CardSerializer(serializers.Serializer):
    """An `OrderFacts` as a card."""

    trackingNumber = serializers.CharField(source="tracking_number")
    description = serializers.CharField()
    destination = serializers.CharField()
    currentStatus = serializers.CharField(source="stage")
    lastLocation = serializers.CharField(source="last_location")
    lastMovementAt = serializers.DateTimeField(source="last_movement_at")
    daysWithoutMovement = serializers.IntegerField(source="days_without_movement")
    stalled = serializers.BooleanField()
    readAt = serializers.DateTimeField(source="read_at")


class MyGuideSerializer(serializers.Serializer):
    """The card of a guide plus what its own page shows."""

    origin = serializers.CharField()
    serviceLevel = serializers.CharField(source="service_level")
    createdAt = serializers.DateTimeField(source="created_at")
    history = PublicHistorySerializer(source="status_history", many=True)

    def to_representation(self, guide):
        facts = facts_of(guide, self.context["readings"])
        return {**CardSerializer(facts).data, **super().to_representation(guide)}
