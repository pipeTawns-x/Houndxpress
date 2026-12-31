"""Explicit fields: what a customer sees of an order."""

from rest_framework import serializers

from assistant.facts import facts_of
from assistant.text import clean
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


class BorderWaitSerializer(serializers.Serializer):
    port = serializers.CharField()
    crossing = serializers.CharField()
    lane = serializers.CharField()
    minutes = serializers.IntegerField()
    readAt = serializers.DateTimeField(source="read_at")
    source = serializers.ReadOnlyField(default="CBP")


class MessageSerializer(serializers.Serializer):
    role = serializers.CharField()
    text = serializers.CharField()
    guides = serializers.JSONField()
    createdAt = serializers.DateTimeField(source="created_at")


class QuestionSerializer(serializers.Serializer):
    message = serializers.CharField(max_length=500)

    def to_internal_value(self, data):
        # CharField takes a number for a text; the contract asks for a string.
        if isinstance(data, dict) and not isinstance(data.get("message"), str):
            raise serializers.ValidationError({"message": ["El mensaje debe ser un texto."]})
        return super().to_internal_value(data)

    def validate_message(self, value):
        if not clean(value):
            raise serializers.ValidationError("El mensaje está vacío.")
        return value


def as_cards(orders):
    return [dict(card) for card in CardSerializer(orders, many=True).data]
