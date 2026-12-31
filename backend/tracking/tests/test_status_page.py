"""``/estado/<número>/``: la página pública de una guía, sin JavaScript ni datos privados."""

import logging
import re
import time
from unittest.mock import patch

from django.contrib.staticfiles import finders
from django.core.cache import cache
from django.test import TestCase, override_settings

from assistant.tests.test_my_guides import make_guide
from config.logging import PublicTrackQueryFilter
from tracking.api.throttles import PublicTrackThrottle
from tracking.models import Guide, Stage

NUMBER = "21" + "1" * 14
OTHER = "21" + "2" * 14


def page(number):
    return f"/estado/{number}/"


@override_settings(DEBUG=False)
class StatusPageTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model

        cache.clear()
        self.customer = get_user_model().objects.create_user(username="PRIVADO-C")
        self.guide = make_guide(
            self.customer, NUMBER, Stage.VEHICLE_IN_TRANSIT, description="PRIVADO-D"
        )

    def test_it_shows_the_public_data_and_nothing_private(self):
        response = self.client.get(page(NUMBER))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        for said in (NUMBER, "Vehículo en camino", "Laredo, Texas", 'lang="es"'):
            self.assertIn(said, html)
        # Ni cliente, producto, destinatario, nota, origen o destino: la búsqueda no los muestra.
        for private in ("PRIVADO", "Miami", "Monterrey"):
            self.assertNotIn(private, html)

    def test_a_location_outside_the_catalogue_is_not_shown(self):
        make_guide(self.customer, OTHER, location="PRIVADO-L <b>bodega</b>")
        response = self.client.get(page(OTHER))
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("PRIVADO", response.content.decode())

    def test_missing_archived_and_malformed_numbers_get_the_same_404(self):
        make_guide(self.customer, OTHER)
        Guide.objects.filter(tracking_number=OTHER).update(is_archived=True)
        answers = [
            self.client.get(page(number))
            for number in (OTHER, "21" + "9" * 14, "malo", "<script>alert(1)")
        ]
        for response in answers:
            self.assertEqual(response.status_code, 404)
            self.assertEqual(response.content, answers[0].content)
            self.assertEqual(dict(response.headers), dict(answers[0].headers))

    def test_it_works_under_a_strict_policy(self):
        for number in (NUMBER, OTHER):
            response = self.client.get(page(number))
            policy = response["Content-Security-Policy"]
            self.assertIn("default-src 'none'", policy)
            self.assertNotIn("unsafe", policy)
            html = response.content.decode()
            self.assertIsNone(re.search(r"<script|<style|\sstyle=|\son\w+=|javascript:", html))
            self.assertEqual(response["Cache-Control"], "no-store")
            self.assertIn("noindex", response["X-Robots-Tag"])
            for sheet in re.findall(r'href="/static/([^"]+)"', html):
                self.assertIsNotNone(finders.find(sheet), sheet)

    def test_it_only_reads(self):
        self.assertEqual(self.client.post(page(NUMBER)).status_code, 405)
        self.assertEqual(self.client.head(page(NUMBER)).status_code, 200)

    def test_it_shares_the_limit_of_the_public_search(self):
        with patch.object(PublicTrackThrottle, "rate", "3/min"):
            self.assertEqual(self.client.get(page(NUMBER)).status_code, 200)
            search = self.client.get("/api/v1/public/track/", {"numbers": f"{NUMBER},{OTHER}"})
            self.assertEqual(search.status_code, 200)
            response = self.client.get(page(NUMBER))
        self.assertEqual(response.status_code, 429)
        self.assertGreater(int(response["Retry-After"]), 0)
        self.assertNotIn("Vehículo en camino", response.content.decode())

    def test_a_decoded_path_is_redacted_whole(self):
        spaced = " ".join([NUMBER[:4], NUMBER[4:8], NUMBER[8:]])
        for path in (f"/estado/ {NUMBER}/", f"/estado/{spaced}/", f"//estado/{NUMBER}/"):
            said = PublicTrackQueryFilter().redact(path)
            self.assertNotRegex(said, r"\d{4}", path)

    def test_a_path_of_many_slashes_is_redacted_at_once(self):
        for path in ("/api" + "/" * 60_000, "/a" * 30_000, "/" * 60_000 + "?" + "/" * 60_000):
            start = time.perf_counter()
            PublicTrackQueryFilter().redact(f"GET {path} HTTP/1.1")
            self.assertLess(time.perf_counter() - start, 0.1)

    def test_the_access_log_does_not_keep_the_number(self):
        for path in (page(NUMBER), f"/%65stado/{NUMBER}/", f"/estado/{NUMBER}"):
            record = logging.LogRecord(
                "django.server", 20, "", 0, '"%s" %s', (f"GET {path} HTTP/1.1", "200"), None
            )
            PublicTrackQueryFilter().filter(record)
            self.assertNotIn(NUMBER, record.getMessage(), path)
            self.assertIn("HTTP/1.1", record.getMessage())
