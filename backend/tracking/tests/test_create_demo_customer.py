"""Clientes de demostración: repetibles, con guías propias y sin contraseña en la salida."""

import os
from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings

from tracking.models import Guide, Stage, StatusHistory

VARIABLE = "HOUND_DEMO_PASSWORD"
SECRET = "una-frase-solo-de-prueba"


def run(password=SECRET):
    out = StringIO()
    with mock.patch.dict(os.environ, {VARIABLE: password}):
        call_command("create_demo_customer", stdout=out, stderr=out)
    return out.getvalue()


@override_settings(DEBUG=True)
class CreateDemoCustomerTests(TestCase):
    def test_creates_two_customers_with_guides_of_their_own(self):
        output = run()
        self.assertNotIn(SECRET, output)
        first, second = get_user_model().objects.order_by("username")
        for user in (first, second):
            self.assertIn(user.username, output)
            self.assertFalse(user.is_staff or user.is_superuser)
            self.assertTrue(self.client.login(username=user.username, password=SECRET))
        stages = sorted(first.guides.values_list("current_stage", flat=True))
        self.assertEqual(
            stages, [Stage.CARGO_DELIVERED, Stage.CARGO_DELIVERED, Stage.VEHICLE_IN_TRANSIT]
        )
        self.assertGreaterEqual(second.guides.count(), 1)
        self.assertFalse(Guide.objects.filter(description="").exists())

    def test_running_it_again_changes_nothing_but_the_password(self):
        run()
        before = list(StatusHistory.objects.order_by("pk").values())
        guides = list(Guide.objects.order_by("pk").values())
        run("otra-frase-solo-de-prueba")
        self.assertEqual(list(StatusHistory.objects.order_by("pk").values()), before)
        self.assertEqual(list(Guide.objects.order_by("pk").values()), guides)
        self.assertEqual(get_user_model().objects.count(), 2)
        username = get_user_model().objects.first().username
        self.assertTrue(self.client.login(username=username, password="otra-frase-solo-de-prueba"))

    def test_asks_for_the_password_when_the_variable_is_missing(self):
        with mock.patch("getpass.getpass", side_effect=[SECRET, SECRET]) as asked:
            run("")
        self.assertEqual(asked.call_count, 2)
        self.assertEqual(get_user_model().objects.count(), 2)

    def test_a_weak_or_mistyped_password_creates_nothing(self):
        with self.assertRaises(CommandError) as failure:
            run("zq7xk")
        self.assertNotIn("zq7xk", str(failure.exception))
        with (
            mock.patch("getpass.getpass", side_effect=[SECRET, "distinta"]),
            self.assertRaises(CommandError),
        ):
            run("")
        self.assertEqual(get_user_model().objects.count(), 0)

    def test_never_takes_over_a_staff_account(self):
        run()
        user = get_user_model().objects.first()
        user.is_staff = True
        user.save()
        with self.assertRaises(CommandError):
            run("otra-frase-solo-de-prueba")
        user.refresh_from_db()
        self.assertTrue(user.check_password(SECRET))

    def test_only_runs_in_development(self):
        with override_settings(DEBUG=False), self.assertRaises(CommandError):
            run()
        self.assertEqual(get_user_model().objects.count(), 0)
