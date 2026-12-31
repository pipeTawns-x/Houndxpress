"""What the assistant keeps: readings, the conversation of each customer and the alerts."""

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from tracking.models import Guide, Stage


class PackageReading(models.Model):
    """One run of `manage.py read_package_status`.

    Only a `GOOD` one is shown. A run that stops half way stays as `FAILED` with the reason, and
    the last good one keeps answering. The database refuses a second row `RUNNING`.
    """

    class Status(models.TextChoices):
        RUNNING = "running", "En curso"
        GOOD = "good", "Completa"
        FAILED = "failed", "Falló"

    status = models.CharField(
        "estado", max_length=10, choices=Status.choices, default=Status.RUNNING
    )
    started_at = models.DateTimeField("inicio", default=timezone.now)
    finished_at = models.DateTimeField("fin", null=True, blank=True)
    pages = models.PositiveSmallIntegerField("páginas leídas", default=0)
    error = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-pk"]
        verbose_name = "lectura de estados"
        verbose_name_plural = "lecturas de estados"
        constraints = [
            models.UniqueConstraint(
                fields=["status"],
                condition=Q(status="running"),
                name="assistant_one_reading_at_a_time",
            )
        ]

    def __str__(self):
        return f"{self.get_status_display()} ({self.started_at:%Y-%m-%d %H:%M})"


class ReadPackage(models.Model):
    """What the public page of one guide said."""

    reading = models.ForeignKey(PackageReading, on_delete=models.CASCADE, related_name="packages")
    guide = models.ForeignKey(Guide, on_delete=models.CASCADE, related_name="+")
    stage = models.CharField(max_length=20, choices=Stage.choices)
    location = models.CharField(max_length=100, blank=True)
    moved_at = models.DateTimeField()
    read_at = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["reading", "guide"], name="assistant_guide_once_per_reading"
            ),
            models.CheckConstraint(
                condition=Q(stage__in=Stage.values), name="assistant_read_stage_valid"
            ),
        ]

    def __str__(self):
        return f"{self.guide_id}: {self.stage}"


class BorderWait(models.Model):
    """The last cargo wait of one lane of a Laredo crossing, as the CBP publishes it."""

    class Lane(models.TextChoices):
        STANDARD = "standard", "Normal"
        FAST = "fast", "FAST"

    class Status(models.TextChoices):
        NO_DELAY = "no_delay", "Sin demora"
        DELAY = "delay", "Con demora"
        CLOSED = "closed", "Cerrado"
        UNKNOWN = "unknown", "Sin dato"

    port_number = models.CharField(max_length=6)
    lane = models.CharField(max_length=10, choices=Lane.choices)
    status = models.CharField(max_length=10, choices=Status.choices)
    minutes = models.PositiveSmallIntegerField(null=True, blank=True)
    lanes_open = models.PositiveSmallIntegerField(null=True, blank=True)
    measured_at = models.DateTimeField()
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["port_number", "lane"], name="assistant_one_wait_per_lane"
            )
        ]

    def __str__(self):
        return f"{self.port_number} {self.lane}"


class Message(models.Model):
    """One line of the conversation of a customer, who can delete it."""

    class Role(models.TextChoices):
        CUSTOMER = "customer", "Cliente"
        ASSISTANT = "assistant", "Asistente"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    role = models.CharField(max_length=10, choices=Role.choices)
    text = models.TextField()
    guides = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["pk"]
        indexes = [models.Index(fields=["user", "-id"], name="assistant_message_user")]

    def __str__(self):
        return f"{self.get_role_display()} ({self.created_at:%Y-%m-%d %H:%M})"


class Alert(models.Model):
    """What the risk rules saw: who, what kind, when and how many times that day.

    One row per person, kind and day, so a flood of one kind never hides another. It never keeps
    a word of the message.
    """

    class Kind(models.TextChoices):
        CARD = "card", "Datos de tarjeta"
        PASSWORD = "password", "Contraseña"  # nosec B105
        RULES = "rules", "Intento de cambiar las reglas del asistente"
        OTHER_PEOPLE = "other_people", "Pidió datos de otra persona"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    kind = models.CharField("tipo", max_length=20, choices=Kind.choices)
    day = models.DateField("día")
    times = models.PositiveIntegerField("veces", default=1)
    last_at = models.DateTimeField("última vez", default=timezone.now)

    class Meta:
        ordering = ["-last_at"]
        verbose_name = "alerta del asistente"
        verbose_name_plural = "alertas del asistente"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "kind", "day"], name="assistant_one_alert_per_kind_and_day"
            )
        ]

    def __str__(self):
        return f"{self.get_kind_display()} ({self.day})"
