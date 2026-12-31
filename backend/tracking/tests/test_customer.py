"""El dueño del pedido: quién lo asigna, quién lo ve y qué no puede hacer un cliente."""

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import ProtectedError
from django.test import TestCase

from tracking.models import Guide, Stage
from tracking.tests.test_api import BASE, NUMBER, OTHER, GuideAPIFixture

UPDATE = f"/api/actualizar-guia/{NUMBER}"


class CustomerAPITests(GuideAPIFixture):
    def test_staff_assigns_the_customer_and_the_product_when_creating(self):
        self.payload.update(customer="member", description="Cafetera")
        response = self.create()
        self.assertEqual(response.data["customer"], "member")
        self.assertEqual(response.data["description"], "Cafetera")
        self.assertEqual(Guide.objects.get().customer, self.member)

    def test_both_are_optional(self):
        response = self.create()
        self.assertIsNone(response.data["customer"])
        self.assertEqual(response.data["description"], "")

    def test_staff_corrects_and_removes_them(self):
        self.create()
        body = {"customer": "member", "description": "Cafetera"}
        response = self.client.put(UPDATE, body, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["customer"], "member")
        body = {"customer": None, "description": ""}
        response = self.client.put(UPDATE, body, format="json")
        self.assertEqual(response.status_code, 200)
        guide = Guide.objects.get()
        self.assertEqual((guide.customer, guide.description), (None, ""))

    def test_only_an_active_account_that_is_not_staff_can_be_the_customer(self):
        users = get_user_model().objects
        users.create_user(username="gone", is_active=False)
        users.create_user(username="root", is_superuser=True)
        self.create()
        for username in ("operator", "gone", "root", "absent", 1, {}, []):
            with self.subTest(username=username):
                response = self.client.put(UPDATE, {"customer": username}, format="json")
                self.assertEqual(response.status_code, 400)
        self.assertIsNone(Guide.objects.get().customer)

    def test_a_description_that_is_too_long_is_rejected(self):
        self.create()
        response = self.client.put(UPDATE, {"description": "x" * 121}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_the_public_search_shows_neither(self):
        self.payload.update(customer="member", description="Cafetera")
        self.create()
        self.client.force_authenticate(None)
        response = self.client.get("/api/v1/public/track/", {"numbers": NUMBER})
        self.assertEqual(set(response.data[0]), {"trackingNumber", "currentStatus", "history"})
        self.assertNotIn("Cafetera", response.content.decode())
        self.assertNotIn("member", response.content.decode())

    def test_owning_a_guide_opens_no_staff_endpoint(self):
        self.payload["customer"] = "member"
        self.create()
        self.client.force_authenticate(self.member)
        for method, path in (
            ("get", BASE),
            ("post", BASE),
            ("get", BASE + "summary/"),
            ("get", BASE + NUMBER + "/"),
            ("put", BASE + NUMBER + "/"),
            ("delete", BASE + NUMBER + "/"),
            ("get", BASE + NUMBER + "/history/"),
            ("post", BASE + NUMBER + "/advance/"),
            ("post", "/api/crear-guia"),
            ("get", f"/api/obtener-guia/{NUMBER}"),
            ("put", UPDATE),
            ("delete", f"/api/eliminar-guia/{NUMBER}"),
        ):
            with self.subTest(method=method, path=path):
                response = getattr(self.client, method)(path)
                self.assertEqual(response.status_code, 403)
        self.client.force_login(self.member)
        self.assertEqual(self.client.get("/admin/tracking/guide/").status_code, 302)

    def test_the_list_with_customers_needs_no_extra_queries(self):
        for number in (NUMBER, OTHER):
            self.payload.update(trackingNumber=number, customer="member")
            self.create()
        with self.assertNumQueries(2):
            response = self.client.get(BASE)
        self.assertEqual([g["customer"] for g in response.data["results"]], ["member"] * 2)


class CustomerModelTests(TestCase):
    def test_an_account_with_guides_cannot_be_deleted(self):
        user = get_user_model().objects.create_user(username="member")
        guide = Guide.objects.create(
            tracking_number=NUMBER, origin="A", destination="B", recipient="C", customer=user
        )
        with self.assertRaises(ProtectedError), transaction.atomic():
            user.delete()
        guide.refresh_from_db()
        self.assertEqual(guide.customer, user)
        self.assertEqual(guide.current_stage, Stage.CARGO_RECEIVED)


class CustomerAdminTests(TestCase):
    def setUp(self):
        users = get_user_model().objects
        self.root = users.create_superuser(username="root")
        self.member = users.create_user(username="member")
        self.client.force_login(self.root)

    def add(self, customer):
        return self.client.post(
            "/admin/tracking/guide/add/",
            {
                "tracking_number": NUMBER,
                "origin": "A",
                "destination": "B",
                "recipient": "C",
                "service_level": "standard",
                "description": "Cafetera",
                "customer": customer.pk,
                "status_history-TOTAL_FORMS": 0,
                "status_history-INITIAL_FORMS": 0,
            },
        )

    def test_the_admin_assigns_a_customer_and_refuses_staff(self):
        self.assertEqual(self.add(self.root).status_code, 200)
        self.assertEqual(Guide.objects.count(), 0)
        self.assertEqual(self.add(self.member).status_code, 302)
        self.assertEqual(Guide.objects.get().customer, self.member)
