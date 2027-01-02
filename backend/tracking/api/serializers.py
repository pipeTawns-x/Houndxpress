"""Campos explícitos: los identificadores internos nunca salen por la API."""

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from tracking.models import ServiceLevel, Stage
from tracking.values import ALLOWED_LOCATIONS, TrackingNumber


class TrackingNumberField(serializers.CharField):
    def to_internal_value(self, data):
        value = super().to_internal_value(data)
        try:
            return TrackingNumber(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc


class GuideDataSerializer(serializers.Serializer):
    """Los datos de la guía que escribe el personal; el alta y la corrección los comparten."""

    origin = serializers.CharField(max_length=100)
    destination = serializers.CharField(max_length=100)
    recipient = serializers.CharField(max_length=255)
    serviceLevel = serializers.ChoiceField(
        source="service_level",
        choices=ServiceLevel.choices,
        required=False,
    )
    description = serializers.CharField(max_length=120, required=False, allow_blank=True)
    # Solo una cuenta activa que no sea del personal puede ser dueña de un pedido.
    customer = serializers.SlugRelatedField(
        slug_field="username",
        queryset=get_user_model().objects.filter(
            is_active=True, is_staff=False, is_superuser=False
        ),
        required=False,
        allow_null=True,
    )


class CreateGuideSerializer(GuideDataSerializer):
    trackingNumber = TrackingNumberField(source="tracking_number", max_length=22)


class AdvanceGuideSerializer(serializers.Serializer):
    stage = serializers.ChoiceField(choices=Stage.choices)
    location = serializers.ChoiceField(choices=ALLOWED_LOCATIONS, required=False, allow_blank=True)


class UpdateGuideSerializer(GuideDataSerializer, AdvanceGuideSerializer):
    """Etapa, datos o ambos; se usa con ``partial=True`` porque ningún campo es obligatorio."""

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("No hay ningún campo que actualizar.")
        if "location" in attrs and "stage" not in attrs:
            raise serializers.ValidationError("La ubicación acompaña a una etapa.")
        return attrs


class PublicHistorySerializer(serializers.Serializer):
    stage = serializers.CharField()
    timestamp = serializers.DateTimeField()
    # Las ubicaciones antiguas fuera del catálogo siguen siendo privadas.
    location = serializers.SerializerMethodField()

    def get_location(self, obj):
        return obj.location if obj.location in ALLOWED_LOCATIONS else ""


class HistorySerializer(PublicHistorySerializer):
    location = serializers.CharField()
    updatedBy = serializers.CharField(source="updated_by.username", default=None)
    department = serializers.CharField()
    note = serializers.CharField()


class GuideSerializer(serializers.Serializer):
    trackingNumber = serializers.CharField(source="tracking_number")
    origin = serializers.CharField()
    destination = serializers.CharField()
    recipient = serializers.CharField()
    customer = serializers.CharField(source="customer.username", default=None)
    description = serializers.CharField()
    serviceLevel = serializers.CharField(source="service_level")
    currentStatus = serializers.CharField(source="current_stage")
    isArchived = serializers.BooleanField(source="is_archived")
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")
    history = HistorySerializer(source="status_history", many=True)


class PublicGuideSerializer(serializers.Serializer):
    trackingNumber = serializers.CharField(source="tracking_number")
    currentStatus = serializers.CharField(source="current_stage")
    history = PublicHistorySerializer(source="status_history", many=True)


class TrackQuerySerializer(serializers.Serializer):
    numbers = serializers.CharField()

    def validate_numbers(self, value):
        numbers = value.split(",")
        if not 1 <= len(numbers) <= 10:
            raise serializers.ValidationError("Se requieren de 1 a 10 números.")
        return [TrackingNumberField().run_validation(number) for number in numbers]
