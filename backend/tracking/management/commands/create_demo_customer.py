"""Dos clientes locales con guías propias, para probar «Mis envíos» y el asistente."""

import getpass
import os
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone

from tracking.models import Guide, Stage, StatusHistory

PASSWORD_VARIABLE = "HOUND_DEMO_PASSWORD"  # nosec B105
MIAMI, LAREDO, NUEVO_LAREDO = "Miami, Florida", "Laredo, Texas", "Nuevo Laredo, Tamaulipas"
MONTERREY, MEXICO = "Monterrey, Nuevo León", "Ciudad de México"

# Los envíos son simulados, pero siguen la operación publicada de Hound Express: los tipos de
# carga que transporta y sus hubs (frontend/src/content/services.ts y coverage.ts).
# Usuario → (número, carga, origen, destino, ubicaciones por etapa, días del último movimiento).
CUSTOMERS = {
    "cliente.demo": [
        (
            "2190000000000011",
            "Carga perecedera",
            MIAMI,
            MONTERREY,
            [MIAMI, MIAMI, LAREDO, NUEVO_LAREDO, MONTERREY],
            12,
        ),
        (
            "2190000000000012",
            "Carga general",
            LAREDO,
            MEXICO,
            [LAREDO, LAREDO, LAREDO, NUEVO_LAREDO, MEXICO],
            8,
        ),
        (
            "2190000000000013",
            "Paquete de ecommerce",
            LAREDO,
            MONTERREY,
            [LAREDO, LAREDO, LAREDO, NUEVO_LAREDO],
            1,
        ),
    ],
    "cliente.demo2": [
        ("2190000000000021", "Carga general", MIAMI, MEXICO, [MIAMI, MIAMI, LAREDO], 6),
    ],
}


def create_guide(customer, number, product, origin, destination, locations, moved_days_ago):
    """Crea la guía con su historial; si ya existe y es de ``customer``, la deja como está."""
    guide, created = Guide.objects.get_or_create(
        tracking_number=number,
        defaults={
            "origin": origin,
            "destination": destination,
            "recipient": "Destinatario de demostración",
            "description": product,
            "customer": customer,
        },
    )
    if not created:
        if guide.customer_id != customer.pk:
            raise CommandError(f"La guía {number} ya existe y no es de {customer.username}.")
        return
    last_move = timezone.now() - timedelta(days=moved_days_ago)
    # El servidor siempre fecha el historial con la hora actual. Estos datos necesitan días
    # pasados, así que usan la ruta de confianza que describe tracking/models.py.
    history = QuerySet(StatusHistory)
    for step, (stage, location) in enumerate(zip(Stage.values, locations, strict=False)):
        row = StatusHistory.objects.create(guide=guide, stage=stage, location=location)
        moved_at = last_move - timedelta(days=len(locations) - 1 - step)
        history.filter(pk=row.pk).update(timestamp=moved_at)
        if step == 0:
            Guide.objects.filter(pk=guide.pk).update(created_at=moved_at)


class Command(BaseCommand):
    help = (
        "Crea dos clientes de demostración con guías propias. La contraseña se toma de "
        f"{PASSWORD_VARIABLE} o se pide; no se imprime."
    )

    def handle(self, *args, **options):
        # Las cuentas con contraseña compartida solo son aceptables en desarrollo.
        if not settings.DEBUG:
            raise CommandError("create_demo_customer solo corre en desarrollo (DJANGO_DEBUG=true).")
        password = self._password()
        with transaction.atomic():
            for username, orders in CUSTOMERS.items():
                customer = self._customer(username, password)
                for order in orders:
                    create_guide(customer, *order)
        for username, orders in CUSTOMERS.items():
            self.stdout.write(f"Cliente listo: {username}. Guías: {len(orders)}")

    def _password(self):
        password = os.environ.get(PASSWORD_VARIABLE, "")
        if not password:
            password = getpass.getpass("Contraseña para los clientes de demostración: ")
            if getpass.getpass("Repite la contraseña: ") != password:
                raise CommandError("Las contraseñas no coinciden.")
        try:
            validate_password(password)
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages)) from None
        return password

    def _customer(self, username, password):
        user, _ = get_user_model().objects.get_or_create(username=username)
        if user.is_staff or user.is_superuser:
            raise CommandError(f"{username} es una cuenta del personal; no se modificó.")
        user.is_active = True
        user.set_password(password)
        user.save()
        return user
