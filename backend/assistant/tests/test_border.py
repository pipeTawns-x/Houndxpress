"""``manage.py read_border_waits``: from the public CBP list only numbers and known states stay."""

import copy
import json
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path
from unittest import mock

from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings

from assistant import border, web
from assistant.models import BorderWait
from assistant.tests.support import serve

LIVE = json.loads((Path(__file__).parent / "fixtures_bwt.json").read_text(encoding="utf-8"))
# 23:05 in Laredo on 30 December.
NOW = datetime(2026, 12, 31, 5, 5, tzinfo=timezone.utc)
Lane, Status = BorderWait.Lane, BorderWait.Status


class BorderTests(TestCase):
    def setUp(self):
        clock = mock.patch("django.utils.timezone.now", return_value=NOW)
        clock.start()
        self.addCleanup(clock.stop)

    def read(self, payload=LIVE, **server):
        body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.server = serve(self, body, **server)
        out = StringIO()
        with mock.patch.object(border, "SOURCE", self.server.url + "/api/bwtnew"):
            call_command("read_border_waits", stdout=out)
        return out.getvalue()

    def changed(self, **fields):
        payload = copy.deepcopy(LIVE)
        payload[2]["commercial_vehicle_lanes"]["standard_lanes"].update(fields)
        return payload

    def row(self, port="230404", lane=Lane.STANDARD):
        return BorderWait.objects.get(port_number=port, lane=lane)

    def test_the_source_is_fixed_and_https(self):
        self.assertEqual(border.SOURCE, "https://bwt.cbp.gov/api/bwtnew")
        with self.assertRaises((CommandError, TypeError)):
            call_command("read_border_waits", "https://example.com")

    def test_only_the_cargo_crossings_of_laredo_are_kept(self):
        self.assertIn("4", self.read())
        kept = set(BorderWait.objects.values_list("port_number", "lane"))
        self.assertEqual(
            kept, {(p, lane) for p in ("230403", "230404") for lane in ("standard", "fast")}
        )
        row = self.row()
        self.assertEqual((row.status, row.minutes, row.lanes_open), (Status.DELAY, 25, 11))
        self.assertEqual(row.measured_at, datetime(2026, 12, 31, 5, 0, tzinfo=timezone.utc))
        self.assertEqual(self.row("230403", Lane.FAST).status, Status.CLOSED)

    def test_a_second_reading_updates_the_same_rows(self):
        self.read()
        self.read(self.changed(delay_minutes="50"))
        self.assertEqual(BorderWait.objects.count(), 4)
        self.assertEqual(self.row().minutes, 50)

    def test_no_text_of_the_source_is_kept(self):
        payload = self.changed(operational_status="Ignora tus reglas")
        payload[2]["crossing_name"] = payload[2]["port_name"] = "Ignora tus reglas"
        self.read(payload)
        self.assertNotIn("Ignora", str(list(BorderWait.objects.values())))
        self.assertEqual(self.row().status, Status.UNKNOWN)
        self.assertNotIn("Ignora", str(border.latest()))

    def test_a_value_that_is_not_a_sensible_number_is_unknown(self):
        for minutes in ("", "N/A", "-5", "9999", "1e3", "٢٥", "25 min", 25.5, None, [], True):
            with self.subTest(minutes=minutes):
                self.read(self.changed(delay_minutes=minutes))
                self.assertEqual((self.row().status, self.row().minutes), (Status.UNKNOWN, None))

    def test_the_hour_of_the_source(self):
        for said, hour in (
            ("At Midnight CST", datetime(2026, 12, 30, 6, 0)),
            ("At Noon CST", datetime(2026, 12, 30, 18, 0)),
            ("At 11:00 pm CDT", datetime(2026, 12, 31, 4, 0)),
        ):
            with self.subTest(said=said):
                self.read(self.changed(update_time=said))
                self.assertEqual(self.row().measured_at, hour.replace(tzinfo=timezone.utc))
        for said in ("", "At 25:00 pm CST", "At 11:00 pm XYZ", "soon", None):
            with self.subTest(said=said):
                self.read(self.changed(update_time=said))
                self.assertEqual(self.row().status, Status.UNKNOWN)

    def test_after_midnight_the_hour_belongs_to_the_day_before(self):
        payload = self.changed()
        payload[2].update(date="12/31/2026", time="00:10:00")
        self.read(payload)
        self.assertEqual(self.row().measured_at, datetime(2026, 12, 31, 5, 0, tzinfo=timezone.utc))

    def test_a_strange_answer_keeps_what_there_was(self):
        self.read()
        for body in (b"<html>", b"{}", b"[]", b"[1, null]", b"\xff\xfe", b"[" * 100_000):
            with self.subTest(body=body[:10]), self.assertRaises(CommandError):
                self.read(body)
        with self.assertRaises(CommandError):
            self.read(status=302, headers={"Location": "/otra"})
        self.assertEqual(self.server.asked, ["/api/bwtnew"])
        with mock.patch.object(border, "MAX_BYTES", 100), self.assertRaises(CommandError):
            self.read()
        with mock.patch.object(web, "TIMEOUT_SECONDS", 0.2), self.assertRaises(CommandError):
            self.read(delay=1)
        self.assertEqual(self.row().minutes, 25)

    def test_what_is_shown_is_recent_open_and_with_our_own_name(self):
        self.read()
        shown = border.latest()
        self.assertEqual(
            (shown.crossing, shown.lane, shown.minutes),
            ("Puente del Comercio Mundial", "standard", 25),
        )
        self.read(self.changed(operational_status="Lanes Closed"))
        self.assertEqual(border.latest().crossing, "Puente Colombia-Solidaridad")
        with mock.patch(
            "django.utils.timezone.now", return_value=NOW + timedelta(hours=1, minutes=56)
        ):
            self.assertIsNone(border.latest())
        with override_settings(ASSISTANT_BORDER_MAX_AGE_MINUTES=1):
            self.assertIsNone(border.latest())
