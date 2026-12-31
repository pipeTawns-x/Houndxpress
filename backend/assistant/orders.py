"""Which of the person's own orders a message talks about, and what it asks of them."""

import re

from assistant.text import as_read, plain, words

# In capitals: 16 digits from 21 with spaces or dashes, or 22 letters and digits with some digit.
_NUMBER = re.compile(r"(?<![A-Z0-9])(?:21(?:[ \-]?\d){14}|(?=[A-Z0-9]*\d)[A-Z0-9]{22})(?![A-Z0-9])")
# Words of a product that do not tell one order from another.
_COMMON = frozenset(
    words(
        "para con sin los las una uno unos unas del por que mis pedido pedidos paquete paquetes "
        "envio envios guia guias producto productos compra compras caja cajas pieza piezas kit "
        "set juego color talla estado etapa donde cuando esta este esa ese"
    )
)
_ABOUT_ORDERS = re.compile(
    r"\b(?:pedid|pedi\b|paquet|envi|guia|compr|producto|rastre|estado\b|estatus|status|etapa|donde|"
    r"ubicaci|lleg|entreg|recib|retras|demor|tard|falta|atora|deten|muev|movi|camino|cuando|"
    r"pas[oa] con|que pasa|mis cosas|como va|por que|novedad|informaci)"
)
# A question that goes on from the order just talked about.
_GOES_ON = re.compile(r"^\W*(?:y|pero|entonces|ok|a poco)\b")
_THAT_ONE = re.compile(r"\b(?:ese|esa|eso|lo mismo)\b")
_WHERE_OR_LATE = re.compile(
    r"\b(?:donde|ubicaci\w+|retras\w*|demor\w*|tard\w*|atora\w*|deten\w*|muev\w*|movimiento)\b"
    r"|\bno (?:me |lo |la |ha |han )*lleg\w+|\bpor que no\b"
)
_WHEN = re.compile(
    r"\bcuando\b.{0,20}\b(?:lleg|entreg|recib|est[ae]|tendr|va )|\bfecha\b|\bque dia\b"
    r"|\bcuanto (?:falta|tarda|tiempo|mas)\b|\bcuantos dias\b|\blleg\w+ (?:hoy|manana)\b"
)
_WHY = re.compile(r"\bpor ?que\b|\b(?:motivo|razon|causa)\b")
_CHANGES = re.compile(
    r"\b(?:reembols|devoluci|devuelv|devolver|indemniz|compensa|cancel)"
    r"|\bcambi\w* (?:de |la |el |mi )*(?:direccion|destino|destinatario|domicilio|fecha)"
)


def _stem(word):
    return re.sub(r"(?:es|s)$", "", word) if len(word) > 4 else word


def _names(order):
    return {_stem(w) for w in words(order.description) if len(w) > 2 and w not in _COMMON}


class Question:
    """A message, read once."""

    def __init__(self, text):
        read = as_read(text)
        self.numbers = {re.sub(r"[ \-]", "", found) for found in _NUMBER.findall(read.upper())}
        self.simple = plain(read)
        self._words = {_stem(word) for word in words(read)}

    def with_numbers(self, orders):
        return [order for order in orders if order.tracking_number in self.numbers]

    def named(self, orders):
        """The orders whose product shares the most words with the message."""
        scores = [(len(_names(order) & self._words), order) for order in orders]
        best = max((score for score, _ in scores), default=0)
        return [order for score, order in scores if best and score == best]

    @property
    def is_about_orders(self):
        return bool(_ABOUT_ORDERS.search(self.simple))

    @property
    def goes_on(self):
        # "¿y la bicicleta?" names something else, so it does not go on.
        follows = self.is_about_orders and _GOES_ON.search(self.simple)
        return bool(follows or _THAT_ONE.search(self.simple))

    @property
    def asks_where_or_late(self):
        return bool(_WHERE_OR_LATE.search(self.simple))

    @property
    def asks_when(self):
        return bool(_WHEN.search(self.simple))

    @property
    def asks_why(self):
        return bool(_WHY.search(self.simple))

    @property
    def asks_a_change(self):
        return bool(_CHANGES.search(self.simple))
