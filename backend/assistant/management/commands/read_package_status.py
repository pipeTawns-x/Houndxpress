"""`manage.py read_package_status`: read our own public status pages, for the assistant."""

from django.core.management.base import BaseCommand, CommandError

from assistant.package_reader import read_packages
from assistant.web import ReadingFailed


class Command(BaseCommand):
    help = (
        "Lee la página pública de estado de cada guía activa con dueño (HOUND_TRACKING_ORIGIN). "
        "Si algo falla, la última lectura completa se queda como estaba."
    )

    def handle(self, *args, **options):
        try:
            reading, left_out = read_packages()
        except ReadingFailed as failure:
            raise CommandError(str(failure)) from None
        rest = f" ({left_out} sin leer por el límite de páginas)" if left_out else ""
        self.stdout.write(f"Lectura completa: {reading.pages} guías{rest}.")
