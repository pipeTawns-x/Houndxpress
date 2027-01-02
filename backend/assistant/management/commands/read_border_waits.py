"""`manage.py read_border_waits`: read the public cargo waits of Laredo, for the assistant."""

from django.core.management.base import BaseCommand, CommandError

from assistant.border import read_waits
from assistant.web import ReadingFailed


class Command(BaseCommand):
    help = (
        "Lee los tiempos de espera de carga en Laredo que publica la CBP de Estados Unidos y "
        "guarda solo números, estados conocidos y la hora. Si falla, queda lo anterior."
    )

    def handle(self, *args, **options):
        try:
            lanes = read_waits()
        except ReadingFailed as failure:
            raise CommandError(str(failure)) from None
        self.stdout.write(f"Lectura completa: {lanes} carriles de carga de Laredo.")
