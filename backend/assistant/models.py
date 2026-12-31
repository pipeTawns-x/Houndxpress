"""What the assistant keeps: the readings of our status pages."""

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
