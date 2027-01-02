"""El sitio de demostración desplegado: solo si se pide, y sin tocar lo que ya existe."""

import io
import os
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from assistant.orders import Question
from tracking.models import Guide

STAFF, CUSTOMER = "zq7xk-revisor-prueba", "zq7xk-cliente-prueba"
READY = {
    "HOUND_DEMO_SITE": "true",
    "HOUND_REVIEWER_PASSWORD": STAFF,
    "HOUND_DEMO_PASSWORD": CUSTOMER,
}


def everything():
    users = get_user_model().objects.order_by("pk").values()
    return [list(users), list(Guide.objects.order_by("pk").values())]


@override_settings(DEBUG=False)
class PrepareDemoSiteTests(TestCase):
    def run_it(self, **changes):
        out = io.StringIO()
        with patch.dict(os.environ, READY | changes):
            call_command("prepare_demo_site", stdout=out)
        return out.getvalue()

    def test_it_does_nothing_unless_it_is_asked(self):
        for switch in ("", "false", "1"):
            self.run_it(HOUND_DEMO_SITE=switch)
        self.assertEqual(everything(), [[], []])

    def test_it_creates_a_reviewer_a_customer_and_guides(self):
        self.assertNotIn("zq7xk", self.run_it())
        users = get_user_model().objects
        reviewer, customer = users.get(username="revisor"), users.get(username="cliente.demo")
        self.assertTrue(reviewer.is_staff and reviewer.check_password(STAFF))
        self.assertFalse(reviewer.is_superuser)
        self.assertFalse(customer.is_staff or customer.is_superuser)
        self.assertTrue(customer.check_password(CUSTOMER))
        self.assertEqual(customer.guides.count(), 3)
        self.assertGreater(Guide.objects.filter(customer=None).count(), 0)

    def test_the_assistant_tells_each_shipment_apart_by_its_name(self):
        self.run_it()
        guides = list(Guide.objects.filter(customer__username="cliente.demo"))
        for guide in guides:
            with self.subTest(guide=guide.description):
                question = Question(f"¿Dónde está mi {guide.description.lower()}?")
                self.assertEqual(question.named(guides), [guide])
                self.assertFalse(question.asks_a_change)

    def test_the_reviewer_works_in_the_panel_and_only_reads_the_admin(self):
        self.run_it()
        self.client.force_login(get_user_model().objects.get(username="revisor"))
        for path, status in (
            ("/api/v1/guides/", 200),
            ("/admin/tracking/guide/", 200),
            ("/admin/tracking/guide/add/", 403),
            ("/admin/accounts/user/", 403),
        ):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, status)

    def test_running_it_again_changes_nothing(self):
        self.run_it()
        reviewer = get_user_model().objects.get(username="revisor")
        reviewer.is_active = False
        reviewer.save()
        before = everything()
        self.run_it(HOUND_REVIEWER_PASSWORD="zq7xk-otra-distinta")
        self.assertEqual(everything(), before)

    def test_existing_guides_are_not_overwritten(self):
        guide = Guide.objects.create(
            pk=1, tracking_number="2190000000000099", origin="A", destination="B", recipient="C"
        )
        self.run_it()
        guide.refresh_from_db()
        self.assertEqual(guide.recipient, "C")
        self.assertEqual(Guide.objects.count(), 4)

    def test_a_missing_weak_or_shared_password_stops_it(self):
        for change in (
            {"HOUND_REVIEWER_PASSWORD": ""},
            {"HOUND_DEMO_PASSWORD": "corta"},
            {"HOUND_DEMO_PASSWORD": STAFF},
        ):
            with self.subTest(change=change), self.assertRaises(CommandError):
                self.run_it(**change)
        self.assertEqual(everything(), [[], []])
