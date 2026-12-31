"""Deja listo un sitio de demostración desplegado: personal de revisión, cliente y guías."""

import os

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import Department
from tracking.management.commands.create_demo_customer import (
    CUSTOMERS,
    PASSWORD_VARIABLE,
    create_guide,
)
from tracking.models import Guide

SWITCH = "HOUND_DEMO_SITE"
REVIEWER, REVIEWER_PASSWORD_VARIABLE = "revisor", "HOUND_REVIEWER_PASSWORD"
CUSTOMER = "cliente.demo"


class Command(BaseCommand):
    help = (
        f"Con {SWITCH}=true crea lo que falte: {REVIEWER} (personal, sin ser superusuario), "
        f"{CUSTOMER} y guías de ejemplo. Lo que ya existe no se modifica. Las contraseñas salen "
        f"de {REVIEWER_PASSWORD_VARIABLE} y {PASSWORD_VARIABLE}; no se imprimen."
    )

    def handle(self, *args, **options):
        if os.environ.get(SWITCH, "").strip().lower() != "true":
            self.stdout.write(f"{SWITCH} no está activo: no se creó nada.")
            return
        passwords = [self._password(REVIEWER_PASSWORD_VARIABLE), self._password(PASSWORD_VARIABLE)]
        if passwords[0] == passwords[1]:
            raise CommandError("Las dos contraseñas deben ser distintas.")
        with transaction.atomic():
            # La carga reescribe las filas con el mismo id, así que solo entra en una base vacía.
            if not Guide.objects.exists():
                call_command("loaddata", "demo_guides", verbosity=0)
            self._reviewer(passwords[0])
            self._customer(passwords[1])
        self.stdout.write(f"Sitio de demostración listo: {REVIEWER} y {CUSTOMER}.")

    def _password(self, variable):
        password = os.environ.get(variable, "")
        try:
            validate_password(password)
        except ValidationError as exc:
            raise CommandError(f"{variable}: {' '.join(exc.messages)}") from None
        return password

    def _reviewer(self, password):
        users = get_user_model().objects
        if users.filter(username=REVIEWER).exists():
            return
        user = users.create_user(
            REVIEWER, password=password, is_staff=True, department=Department.OPERATIONS
        )
        # Usa el panel completo; en el admin solo puede leer.
        user.user_permissions.set(
            Permission.objects.filter(
                content_type__app_label__in=["tracking", "assistant"], codename__startswith="view_"
            )
        )

    def _customer(self, password):
        users = get_user_model().objects
        if users.filter(username=CUSTOMER).exists():
            return
        customer = users.create_user(CUSTOMER, password=password)
        for order in CUSTOMERS[CUSTOMER]:
            create_guide(customer, *order)
