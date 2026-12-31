"""Rutas de la consigna M64: crear, actualizar, obtener y eliminar una guía."""

from django.test import override_settings
from rest_framework.test import APIClient

from tracking.models import Guide, Stage, StageTransitionAttempt, StatusHistory
from tracking.tests.test_api import BASE, NUMBER, OTHER, GuideAPIFixture

UPDATE = f"/api/actualizar-guia/{NUMBER}"


@override_settings(DEBUG=False)
class LiteralRouteTests(GuideAPIFixture):
    def test_the_four_routes_answer_the_same_with_and_without_the_slash(self):
        for slash in ("", "/"):
            with self.subTest(slash=slash):
                self.payload["trackingNumber"] = OTHER if slash else NUMBER
                number = self.payload["trackingNumber"]
                created = self.client.post(f"/api/crear-guia{slash}", self.payload, format="json")
                self.assertEqual(created.status_code, 201)
                read = self.client.get(f"/api/obtener-guia/{number}{slash}")
                self.assertEqual(read.status_code, 200)
                self.assertEqual(read.data["trackingNumber"], number)
                updated = self.client.put(
                    f"/api/actualizar-guia/{number}{slash}",
                    {"stage": Stage.VEHICLE_LOADED},
                    format="json",
                )
                self.assertEqual(updated.status_code, 200)
                self.assertEqual(updated.data["currentStatus"], Stage.VEHICLE_LOADED)
                deleted = self.client.delete(f"/api/eliminar-guia/{number}{slash}")
                self.assertEqual(deleted.status_code, 204)
                self.assertTrue(Guide.objects.get(tracking_number=number).is_archived)

    def test_each_route_accepts_only_its_method_and_only_staff(self):
        self.create()
        self.assertEqual(self.client.get("/api/crear-guia").status_code, 405)
        self.assertEqual(self.client.get(UPDATE).status_code, 405)
        self.client.force_authenticate(self.member)
        for method, path in (
            ("post", "/api/crear-guia"),
            ("get", f"/api/obtener-guia/{NUMBER}"),
            ("put", UPDATE),
            ("delete", f"/api/eliminar-guia/{NUMBER}"),
        ):
            with self.subTest(path=path):
                response = getattr(self.client, method)(path, {}, format="json")
                self.assertEqual(response.status_code, 403)
        self.assertFalse(Guide.objects.get().is_archived)

    def test_without_the_slash_a_session_still_needs_its_csrf_token(self):
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.staff)
        response = client.post("/api/crear-guia", self.payload, format="json")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Guide.objects.count(), 0)


class UpdateGuideTests(GuideAPIFixture):
    def setUp(self):
        super().setUp()
        self.create()

    def put(self, body):
        return self.client.put(UPDATE, body, format="json")

    def test_corrects_the_data_and_leaves_stage_and_history_alone(self):
        response = self.put(
            {
                "origin": "Laredo",
                "destination": "Bogotá",
                "recipient": "Otra persona",
                "serviceLevel": "priority",
            }
        )
        self.assertEqual(response.status_code, 200)
        guide = Guide.objects.get()
        self.assertEqual(
            (guide.origin, guide.destination, guide.recipient, guide.service_level),
            ("Laredo", "Bogotá", "Otra persona", "priority"),
        )
        self.assertEqual(response.data["destination"], "Bogotá")
        self.assertEqual(guide.current_stage, Stage.CARGO_RECEIVED)
        self.assertEqual(StatusHistory.objects.count(), 1)

    def test_a_single_field_keeps_the_others(self):
        self.assertEqual(self.put({"origin": "Laredo"}).status_code, 200)
        guide = Guide.objects.get()
        self.assertEqual((guide.origin, guide.destination), ("Laredo", "Monterrey"))

    def test_server_fields_are_never_taken_from_the_body(self):
        before = Guide.objects.get()
        forged = {
            "trackingNumber": OTHER,
            "createdAt": "2000-01-01T00:00:00Z",
            "updatedAt": "2000-01-01T00:00:00Z",
            "currentStatus": Stage.CARGO_DELIVERED,
            "isArchived": True,
            "history": [],
        }
        self.assertEqual(self.put(forged).status_code, 400)
        self.assertEqual(self.put({**forged, "origin": "Laredo"}).status_code, 200)
        guide = Guide.objects.get()
        self.assertEqual(
            (guide.tracking_number, guide.created_at, guide.current_stage, guide.is_archived),
            (NUMBER, before.created_at, Stage.CARGO_RECEIVED, False),
        )
        self.assertGreater(guide.updated_at, before.updated_at)

    def test_a_body_with_nothing_useful_or_invalid_is_rejected(self):
        for body in (
            {},
            {"unknown": "x"},
            {"location": "Laredo, Texas"},
            {"location": "Laredo, Texas", "origin": "Laredo"},
            {"origin": " "},
            {"origin": None},
            {"recipient": "x" * 256},
            {"serviceLevel": "vip"},
            {"stage": "unknown", "origin": "Laredo"},
            [],
        ):
            with self.subTest(body=body):
                response = self.put(body)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.data["code"], "validation_error")
        self.assertEqual(Guide.objects.get().origin, "Tijuana")

    def test_stage_and_data_are_applied_together(self):
        response = self.put(
            {"stage": Stage.VEHICLE_LOADED, "location": "Laredo, Texas", "origin": "Laredo"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["currentStatus"], Stage.VEHICLE_LOADED)
        self.assertEqual(response.data["origin"], "Laredo")
        self.assertEqual(response.data["history"][-1]["location"], "Laredo, Texas")

    def test_a_rejected_stage_applies_nothing_and_keeps_its_audit(self):
        response = self.put({"stage": Stage.VEHICLE_RELEASED, "origin": "Laredo"})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.data["code"], "invalid_transition")
        guide = Guide.objects.get()
        self.assertEqual((guide.origin, guide.current_stage), ("Tijuana", Stage.CARGO_RECEIVED))
        self.assertEqual(StageTransitionAttempt.objects.get().reason, "skip")

    def test_the_current_stage_with_data_only_corrects_the_data(self):
        response = self.put({"stage": Stage.CARGO_RECEIVED, "origin": "Laredo"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Guide.objects.get().origin, "Laredo")
        self.assertEqual(StatusHistory.objects.count(), 1)

    def test_an_archived_guide_admits_no_correction(self):
        self.client.delete(BASE + NUMBER + "/")
        response = self.put({"origin": "Laredo"})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.data["code"], "archived")
        self.assertEqual(Guide.objects.get().origin, "Tijuana")

    def test_an_unknown_guide_is_not_found(self):
        response = self.client.put(f"/api/actualizar-guia/{OTHER}", {"origin": "Laredo"})
        self.assertEqual(response.status_code, 404)

    def test_the_v1_route_still_only_advances(self):
        self.assertEqual(self.client.put(BASE + NUMBER + "/", {"origin": "X"}).status_code, 400)
        response = self.client.put(
            BASE + NUMBER + "/", {"stage": Stage.VEHICLE_LOADED, "origin": "X"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Guide.objects.get().origin, "Tijuana")
