"""``GET /api/v1/me/guides/``: cada quien ve sus guías activas y nada más."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db.models import QuerySet
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from tracking.models import Guide, Stage, StatusHistory

URL = "/api/v1/me/guides/"
CARD = {
    "trackingNumber",
    "description",
    "destination",
    "currentStatus",
    "lastLocation",
    "lastMovementAt",
    "daysWithoutMovement",
    "stalled",
    "readAt",
}


def make_guide(customer, number, stage=Stage.CARGO_RECEIVED, *, ago=timedelta(0), **data):
    """Una guía de ``customer`` llevada hasta ``stage``, con su último movimiento hace ``ago``."""
    location = data.pop("location", "Laredo, Texas")
    fields = {"origin": "Miami, Florida", "destination": "Monterrey", "recipient": "PRIVADO-R"}
    guide = Guide.objects.create(tracking_number=number, customer=customer, **{**fields, **data})
    for step in Stage.values[: Stage.values.index(stage) + 1]:
        StatusHistory.objects.create(guide=guide, stage=step, location=location, note="PRIVADO-N")
    # El historial es de solo inserción; las pruebas usan la ruta de confianza para fecharlo.
    QuerySet(StatusHistory).filter(guide=guide).update(timestamp=timezone.now() - ago)
    return guide


class MyGuidesTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.ana = users.create_user(username="ana")
        cls.beto = users.create_user(username="beto")
        cls.staff = users.create_user(username="PRIVADO-S", is_staff=True, is_superuser=True)

    def setUp(self):
        cache.clear()
        self.mine = make_guide(self.ana, "21" + "1" * 14, description="Cafetera")
        make_guide(self.beto, "21" + "2" * 14, description="De Beto")
        make_guide(None, "21" + "3" * 14, description="De nadie")

    def get(self, user, **params):
        self.client.force_authenticate(user)
        return self.client.get(URL, params)

    def test_each_person_gets_only_their_active_guides(self):
        numbers = [g["trackingNumber"] for g in self.get(self.ana).data["results"]]
        self.assertEqual(numbers, [self.mine.tracking_number])
        self.assertEqual(self.get(self.staff).data["results"], [])
        Guide.objects.filter(pk=self.mine.pk).update(is_archived=True)
        self.assertEqual(self.get(self.ana).data["results"], [])

    def test_a_session_is_required_and_nothing_can_be_written(self):
        response = self.get(None)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.data["code"], "not_authenticated")
        self.client.force_authenticate(self.ana)
        self.assertEqual(self.client.post(URL).status_code, 405)

    def test_the_answer_has_the_agreed_fields_and_no_internal_ones(self):
        response = self.get(self.ana)
        self.assertEqual(set(response.data), {"next", "previous", "results"})
        (guide,) = response.data["results"]
        self.assertEqual(set(guide), CARD | {"origin", "serviceLevel", "createdAt", "history"})
        self.assertEqual(set(guide["history"][0]), {"stage", "timestamp", "location"})
        self.assertEqual(guide["lastLocation"], "Laredo, Texas")
        self.assertNotIn("PRIVADO", response.content.decode())
        self.assertEqual(response["Cache-Control"], "no-store")

    def test_a_location_outside_the_catalogue_stays_private(self):
        make_guide(self.ana, "21" + "4" * 14, location="Bodega 7, PRIVADO-L")
        guide = self.get(self.ana).data["results"][0]
        self.assertEqual(guide["lastLocation"], "")

    def test_the_last_location_is_the_last_one_known(self):
        StatusHistory.objects.create(guide=self.mine, stage=Stage.VEHICLE_LOADED)
        self.assertEqual(self.get(self.ana).data["results"][0]["lastLocation"], "Laredo, Texas")

    def test_stalled_means_more_days_than_the_setting_and_not_delivered(self):
        for number, stage, ago, days, stalled in (
            ("4", Stage.VEHICLE_IN_TRANSIT, timedelta(days=2, hours=23), 2, False),
            ("5", Stage.VEHICLE_IN_TRANSIT, timedelta(days=4), 4, True),
            ("6", Stage.CARGO_DELIVERED, timedelta(days=9), 0, False),
        ):
            guide = make_guide(self.ana, "21" + number * 14, stage, ago=ago)
            found = self.get(self.ana).data["results"][0]
            with self.subTest(stage=stage, ago=ago):
                self.assertEqual(found["trackingNumber"], guide.tracking_number)
                self.assertEqual((found["daysWithoutMovement"], found["stalled"]), (days, stalled))
        with override_settings(ASSISTANT_STALLED_AFTER_DAYS=2):
            results = {g["trackingNumber"]: g for g in self.get(self.ana).data["results"]}
            self.assertTrue(results["21" + "4" * 14]["stalled"])

    def test_pages_without_a_query_per_guide(self):
        for number in "456789":
            make_guide(self.ana, "21" + number * 14)
        self.client.force_authenticate(self.ana)
        with self.assertNumQueries(3):
            response = self.client.get(URL, {"page_size": 4})
        self.assertEqual(len(response.data["results"]), 4)
        self.assertEqual(len(self.client.get(response.data["next"]).data["results"]), 3)
