"""What is checked of the words of the model before a person reads them.

The model may only rephrase the answer of the rules about one order. Its text passes when every
word is in that answer or is a plain joining word, when it says the product, the stage, the place
and the date as they are, and when it does not take the next stage for the current one. A link,
a promise, a cause or a number of its own needs a word that is not there, so the text goes whole
and the rules answer.
"""

import re

from assistant.replies import day, product_of
from assistant.text import clean, plain, words
from tracking.models import Stage

MAX_LENGTH = 600
# None of these says when, why, where to or that something will happen.
_JOINING = frozenset(
    words(
        "hola claro mira te le les su sus tu tus el la los las lo un una de del en y que es esta "
        "se ha ya por con fue como cuenta informo comento sobre respecto pedido paquete producto "
        "etapa ubicacion lugar movimiento ultimo ultima vez encuentra actualmente momento ahora "
        "registrada registrado registro conocida siguiente paso vio desde"
    )
)
_TEXT = re.compile(r"[\w\s.,;:¡!¿?«»\"“”()\-]+")
_COMES_NEXT = re.compile(r"\blo que sigue\b|\bsiguiente\b")
_STEMS = {
    Stage.CARGO_RECEIVED: r"\brecepcion",
    Stage.VEHICLE_LOADED: r"\bcargad",
    Stage.VEHICLE_RELEASED: r"\bliberad",
    Stage.VEHICLE_IN_TRANSIT: r"\bcamino\b",
    Stage.CARGO_DELIVERED: r"\bentreg",
}


def _pairs(said):
    listed = words(said)
    return set(zip(["", *listed], listed, strict=False))


def _stages_are_right(sentence, order):
    """The next stage is only told after "lo que sigue", and the current one only before."""
    found = _COMES_NEXT.search(sentence)
    now = sentence[: found.start()] if found else sentence
    later = sentence[found.end() :] if found else ""
    if order.next_stage and re.search(_STEMS[order.next_stage], now):
        return False
    return not re.search(_STEMS[order.stage], later)


def approved(written, order, rules_text):
    """`written` when the facts back all of it, or ""."""
    text = " ".join(written.split())
    if len(text) > MAX_LENGTH or text != clean(text) or not _TEXT.fullmatch(text):
        return ""
    product = plain(product_of(order))
    simple, base = plain(text), plain(rules_text)
    required = [product, plain(order.stage.label), plain(day(order.last_movement_at))]
    if order.last_location:
        required.append(plain(order.last_location))
    if any(said not in simple for said in required):
        return ""
    # The words of the product count only as its whole name.
    simple, base = simple.replace(product, " "), base.replace(product, " ")
    if not set(words(simple)) <= set(words(base)) | _JOINING:
        return ""
    known = _pairs(base)
    if any(pair[1].isdigit() and pair not in known for pair in _pairs(simple)):
        return ""
    place = plain(order.last_location)
    for sentence in re.split(r"[.!?;]", simple):
        if not _stages_are_right(sentence, order):
            return ""
        # The last place known is not where it is now.
        before, found, _ = sentence.partition(place) if place else ("", "", "")
        if found and not re.search(r"\bultima (?:vez|ubicacion)\b", before):
            return ""
    return text
