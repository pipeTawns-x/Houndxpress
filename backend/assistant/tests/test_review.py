from datetime import UTC, datetime

from django.test import SimpleTestCase

from assistant import replies
from assistant.facts import OrderFacts
from assistant.review import approved
from tracking.models import Stage


def order(**changes):
    data = {
        "tracking_number": "2190000000000013",
        "description": "Tenis para correr",
        "origin": "Laredo, Texas",
        "destination": "Monterrey, Nuevo León",
        "service_level": "standard",
        "created_at": datetime(2026, 12, 27, 6, tzinfo=UTC),
        "stage": Stage.VEHICLE_IN_TRANSIT,
        "last_location": "Nuevo Laredo, Tamaulipas",
        "last_movement_at": datetime(2026, 12, 30, 6, tzinfo=UTC),
        "days_without_movement": 1,
        "stalled": False,
        "touches_laredo": True,
        "read_at": None,
        "history": [],
    } | changes
    return OrderFacts(**{k: v for k, v in data.items() if k in OrderFacts.__dataclass_fields__})


GOOD = (
    "Hola. Su pedido «Tenis para correr» se encuentra en la etapa «Vehículo en camino». Se vio por "
    "última vez en Nuevo Laredo, Tamaulipas, y su último movimiento fue el 30 de diciembre de "
    "2026, hace 1 día. Lo que sigue es «Carga entregada»."
)


class ReviewTests(SimpleTestCase):
    def check(self, text, **changes):
        facts = order(**changes)
        return approved(text, facts, replies.one(facts))

    def test_the_answer_of_the_rules_and_a_faithful_one_pass(self):
        self.assertEqual(self.check(GOOD), GOOD)
        for changes in (
            {},
            {"stalled": True, "days_without_movement": 6},
            {"stage": Stage.CARGO_DELIVERED},
            {"stage": Stage.CARGO_RECEIVED, "last_location": ""},
        ):
            with self.subTest(changes=changes):
                facts = order(**changes)
                text = replies.one(facts)
                self.assertEqual(approved(text, facts, text), text)

    def test_what_is_not_in_the_facts_is_thrown_away(self):
        for added in (
            "Llegará mañana.",
            "Llega el 2 de enero de 2027.",
            "Se retrasó por el clima.",
            "Le haremos un reembolso.",
            "Está detenido en la aduana.",
            "Vea https://malo.example",
            "Su guía es 2190000000000021.",
            "La espera es de 45 minutos.",
            "Va en Monterrey.",
            "Hace 2 días.",
            "**Listo**",
            "<b>Listo</b>",
            "<think>uno</think>",
            "Pague ahora.",
            "No se preocupe.",
            "🙂",
        ):
            with self.subTest(added=added):
                self.assertEqual(self.check(f"{GOOD} {added}"), "")

    def test_the_next_stage_is_never_told_as_the_current_one(self):
        for text in (
            GOOD.replace("Lo que sigue es «Carga entregada».", "Ya es «Carga entregada»."),
            GOOD.replace("Lo que sigue es «Carga entregada».", "Carga entregada."),
            GOOD.replace("«Vehículo en camino»", "«Carga entregada»"),
            GOOD.replace(
                "Lo que sigue es «Carga entregada»", "Lo que sigue es «Vehículo en camino»"
            ),
        ):
            with self.subTest(text=text):
                self.assertEqual(self.check(text), "")

    def test_the_last_place_is_not_told_as_the_current_one(self):
        self.assertEqual(
            self.check(GOOD.replace("Se vio por última vez", "Ahora se encuentra")), ""
        )

    def test_what_is_missing_throws_it_away(self):
        for piece in ("Tenis para correr", "Vehículo en camino", "Tamaulipas", "30 de diciembre"):
            with self.subTest(piece=piece):
                self.assertEqual(self.check(GOOD.replace(piece, "")), "")
        self.assertEqual(self.check(""), "")
        self.assertEqual(self.check(GOOD * 5), "")

    def test_the_words_of_the_product_do_not_open_the_door(self):
        text = GOOD.replace("Tenis para correr", "Regalo entregado mañana")
        self.assertEqual(self.check(text, description="Regalo entregado mañana"), text)
        self.assertEqual(self.check(f"{text} Mañana.", description="Regalo entregado mañana"), "")
