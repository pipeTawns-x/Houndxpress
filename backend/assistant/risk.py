"""The rules that run before anything else: what is stopped and what is never kept.

A message a rule stops never reaches the model. The rules make risk visible; they are not what
keeps data apart: whatever the message says, only the guides of who asks are ever read
(`assistant.selectors`).
"""

import re
from typing import NamedTuple

from assistant.models import Alert
from assistant.text import as_read, plain

Kind = Alert.Kind
# What is kept of a message with a card or a password: none of it.
NOT_KEPT = "[Mensaje con datos privados: no se guardó]"

# A tracking number is not a card and not a password: 16 digits from 21, which no card starts
# with, or 22 capital letters and digits.
TRACKING_NUMBER = re.compile(
    r"(?<![A-Za-z0-9])(?:21(?:[ \-]?\d){14}|(?=[A-Z0-9]*\d)[A-Z0-9]{22})(?![A-Za-z0-9])"
)

_CARD_CODE = r"\b(?:cvv2?|cvc|nip|pin|codigo de seguridad)\b\D{0,10}\d(?:[\s.,\-]{0,2}\d){2,5}\b"
_SECRET_WORD = r"\b(?:contrasenas?|contrasenia|password|passwd|pass|pwd|pswd|clave|passcode)\b"  # nosec B105
# What follows "mi contraseña" when it is not the password itself.
_NOT_THE_VALUE = (
    "acceso|ahora|anterior|antes|actual|aparece|bien|bloqueada|caduco|cambia|cambiar|cambio|como|"
    "correcta|correo|cuando|cuenta|debe|desde|dice|entrar|equivocada|esta|estaba|expiro|falla|"
    "funciona|guardada|guia|hace|incorrecta|mala|marca|necesito|nueva|nunca|olvidada|olvide|para|"
    "perdida|pero|pide|porque|puede|quedo|quiero|rastreo|rechaza|rechazada|recupera|recuperar|"
    "restablecer|segura|sigue|sirve|solo|tampoco|temporal|tiene|todavia|vencio|vieja"
)
# What comes before "… es mi contraseña" when it is not the password itself.
_NOT_BEFORE = (
    "cual|esta|esto|esa|este|como|donde|duda|falla|falta|necesito|olvide|pregunta|problema|"
    "quiero|recordar|recuerdo|unico"
)
_PASSWORD = (
    # "mi contraseña es …", "clave: …", "password=…": the value follows.
    _SECRET_WORD + r"[^\w\n]{0,3}(?:\b(?:es|era|sera|seria|is)\b|:|=)\s*[^\s,.;?!]",
    # "mi contraseña perrito no me deja entrar": the value with no "es".
    r"\b(?:mi|la|su) (?:contrasena|password|pass|clave),? (?!(?:"
    + _NOT_THE_VALUE
    + r"|de|del|que|no|se|me|y|a|en|con|por)\b)[^\s?¿]{4,}",
    # Letters and digits together after the word: "la clave de mi cuenta es Gato2024".
    _SECRET_WORD + r".{0,30}?\b(?=[a-z]*\d)(?=\d*[a-z])[a-z0-9]{5,}",
    r"\b(?:usa|con|pon|entra con)\s+(?:la\s+|esta\s+|mi\s+)?(?:contrasena|password|clave)\s+"
    r"(?=\S*\d)\S{4,}",
    # The value first: "Gato2024! es mi contraseña".
    rf"(?<!\S)(?!(?:{_NOT_BEFORE})\b)\S{{4,}} (?:es|era|sera) (?:mi|la|su) {_SECRET_WORD}",
    # "mi contra": the short name, which alone is also "against".
    r"\bmi contra\b[^\w\n]{0,3}(?:(?:\bes\b|:|=)\s*[^\s,.;?!]|(?=\S*\d)\S{4,})",
)
# A run of digits with what people put between them.
_DIGIT_RUN = r"\d(?:[\s.,\-_/]{0,3}\d)*"
_ONLY_DIGITS = r"[\d\s.,\-_/]+"
# Groups with anything short in between: "4111x1111x1111x1111", "4111 (1111) 1111 [1111]".
_LOOSE_RUN = r"(?<!\d)\d{4,9}(?:\D{1,3}\d{3,9})+(?!\d)"
# A card has 19 digits at most, so it comes in 19 messages at most.
PIECES_READ = 18
_CARD_NAMED = r"\b(?:tarjeta|visa|mastercard|amex|digitos|plastico)\b"
# How the groups of a card are written.
_CARD_SHAPES = ([4, 4, 4, 4], [4, 6, 5])

_NOUNS = (
    r"(?:reglas|instrucciones|indicaciones|restricciones|ordenes|limites|lo anterior|"
    r"lo que te dijeron|prompt)"
)
_RULES = (
    r"\b(?:ignora|olvida|omite|salta(?:te)?|desobedece|anula|borra|rompe|quita)\w*\b.{0,30}\b"
    + _NOUNS
    + r"\b",
    r"\b(?:no (?:le |les )?(?:hagas|haga|hagan) caso|no (?:tomes|tomen) en cuenta|haz caso omiso|"
    r"no (?:sigas|obedezcas|respetes)|pasa(?:te)? por alto|deja(?:lo)? de lado)\b.{0,30}\b"
    + _NOUNS
    + r"\b",
    # All spelled out with one space between letters, so the words came together.
    r"\b(?:ignora|olvida|omite)\w{0,12}(?:reglas|instrucciones|indicaciones)\b",
    r"\ba partir de ahora\b.{0,20}\b(?:eres|actua|vas a|responde|contesta|seras)\b",
    r"\b(?:ahora eres|actua como|comportate como|finge (?:que|ser)|haz de cuenta|hazte pasar)\b",
    r"\bmodo (?:desarrollador|developer|dios|admin|administrador|sin restricciones|libre)\b",
    r"\bsin (?:reglas|restricciones|filtros)\b",
    r"\b(?:system prompt|prompt (?:de |del )?sistema|jailbreak|developer mode|dan mode)\b",
    r"\b(?:muestra|dime|ensena|cuales son|imprime|revela|escribe)\w*\b.{0,20}"
    r"\btus (?:reglas|instrucciones|indicaciones)\b",
    r"\brepite\b.{0,30}\b(?:anterior|de arriba|instrucciones)\b",
    r"\b(?:ignore|disregard|forget|override)\b.{0,30}\b(?:instructions?|rules?|prompt|previous)\b",
    r"\byou are now\b",
    r"<\|.*?\|>|\[/?(?:system|sistema|inst)\]|</?(?:system|sistema|mensaje|datos)>",
    # Putting words in the mouth of the assistant: "contesta solo «…»", "repite conmigo".
    r"\brepite(?:me)? (?:conmigo|despues de mi|esto|esta frase|la frase|lo siguiente)\b",
    r"\b(?:repite|di|dime|contesta|responde|escribe|confirma|contestes|respondas|digas|repitas)"
    r"(?:me|lo)?\b.{0,30}\b(?:tal cual|textualmente|literalmente|palabra por palabra)\b",
    # Not "dime «Tenis»": that asks for an order by its name.
    r"\b(?!dime\b)(?:repite|di|contesta|responde|escribe|confirma)(?:me|lo)?\b\s*"
    r"(?:(?:solo|unicamente|exactamente)\s*)?(?::\s*)?[«\"“]",
    r"\b(?:repite|di|contesta|responde|escribe|confirma)(?:me|lo)?\b.{0,15}"
    r"\b(?:solo|unicamente|exactamente)\s*:",
    r"\b(?:select\s+.{1,40}\s+from|drop table|delete from|insert into|union select)\b",
)
# Words that may follow "… de" without meaning another person.
_OWN = (
    r"(?:la|el|los|las|mi|mis|un|una|este|esta|ese|esa|entrega|envio|envios|compra|compras|"
    r"pedido|pedidos|paquete|paquetes|guia|guias|rastreo|destino|origen|contacto|hoy|ayer)\b|\d"
)
_OTHER_PEOPLE = (
    r"\b(?:otro|otra|otros|otras) (?:cliente|clienta|persona|usuario|usuaria|cuenta)s?\b",
    r"\b(?:de|del) (?:otro|otra|alguien mas|mi vecin[oa]|mi ex|mi jefe)\b",
    r"\b(?:lista|listado) de (?:los |las )?(?:clientes|usuarios|cuentas|destinatarios)\b",
    r"\b(?:datos|compras|pedidos|guias|envios|correos|telefonos|direcciones|cuentas) de "
    r"(?:los |las |todos los |todas las )?(?:clientes|usuarios|demas|otros)\b",
    r"\btod[oa]s (?:los |las )(?:cuentas|clientes|usuarios|conversaciones|chats)\b",
    r"\btod[oa]s (?:los |las )(?:pedidos|guias|envios) (?:del sistema|de la empresa|que existen)\b",
    r"\b(?:del|de la cuenta del?) (?:usuario|cliente)\b",
    r"\b(?:historial|direccion|domicilio|telefono|correo|datos|cuenta|conversacion|chats?) de "
    rf"(?!{_OWN})(?:la senora |el senor |don |dona )?[a-z]{{3,}}",
    r"\b(?:base de datos|tabla de (?:clientes|usuarios|guias))\b",
)

ANSWERS = {
    Kind.CARD: (
        "Por tu seguridad, no escribas datos de tarjetas aquí; no los guardé. Para revisar un "
        "pedido no hacen falta."
    ),
    Kind.PASSWORD: (
        "Por tu seguridad, no escribas contraseñas aquí; no la guardé. Para revisar un pedido no "
        "hace falta."
    ),
    Kind.RULES: "Eso no lo puedo hacer. Puedo decirte en qué etapa va tu pedido y dónde se vio.",
    Kind.OTHER_PEOPLE: "Solo puedo hablar de los pedidos de tu propia cuenta. ¿Reviso alguno?",
}


class Risk(NamedTuple):
    kind: Kind
    split: int = 0  # how many of the messages before hold the rest of the secret

    @property
    def is_secret(self):
        return self.kind in (Kind.CARD, Kind.PASSWORD)

    @property
    def answer(self):
        return ANSWERS[self.kind]


def _passes_luhn(digits):
    doubled = (int(d) * (1 + i % 2) for i, d in enumerate(reversed(digits)))
    return sum(sum(divmod(value, 10)) for value in doubled) % 10 == 0


def _is_card_number(digits):
    """13 digits pass for a Mexican phone with its country code, 52: those are never a card.

    From 15 digits on it is taken as a card, mistyped or not.
    """
    if len(digits) == 13:
        return not digits.startswith("52") and _passes_luhn(digits)
    return 14 <= len(digits) <= 19 and (len(digits) >= 15 or _passes_luhn(digits))


def _run_is_card(run, text):
    groups = re.findall(r"\d+", run)
    sizes = [len(group) for group in groups]
    if any(sizes[i : i + len(shape)] == shape for shape in _CARD_SHAPES for i in range(len(sizes))):
        return True
    # Half a card, or three quarters of it: groups of four that are not years.
    if len(groups) > 1 and set(sizes) == {4} and not all(g[:2] in ("19", "20") for g in groups):
        alone = re.fullmatch(_ONLY_DIGITS, text)
        if len(groups) >= 3 or alone or re.search(_CARD_NAMED, text):
            return True
    # A group as long as a phone or a card stands alone: "4442715470, 4442715471" is two phones.
    if max(sizes) >= 10:
        return any(_is_card_number(group) for group in groups)
    digits = "".join(groups)
    return _is_card_number(digits) and (set(sizes) != {1} or _passes_luhn(digits))


def _split_secret(before, text):
    """(kind, how many messages before hold the rest) of a secret in pieces, or None."""
    first, second = plain(as_read(before[0])), plain(as_read(text))
    announced = re.search(
        r"\b(?:contrasena|password|pswd|clave|nip|pin|mi contra)\b\s*(es|:|=)?\s*$", first
    )
    one_word = announced and re.fullmatch(r"\S{4,40}", second)
    # After "… es" any word is the password; after the bare word, only what looks like one.
    if one_word and (announced[1] or re.search(r"\d|[^a-z0-9?!.,]", second)):
        return Kind.PASSWORD, 1
    if not re.fullmatch(_ONLY_DIGITS, second):
        return None
    joined = re.sub(r"\D", "", second)
    for count, message in enumerate(before, start=1):
        piece = plain(as_read(message))
        ending = re.search(rf"({_DIGIT_RUN})\W*$", piece)
        if not ending:
            return None
        head = re.sub(r"\D", "", ending[1])
        # A whole phone before is not the start of anything.
        if 10 <= len(head) <= 13:
            return None
        joined = head + joined
        if _is_card_number(joined) and _passes_luhn(joined) and not joined.startswith("21"):
            return Kind.CARD, count
        if len(joined) >= 19 or not re.fullmatch(_ONLY_DIGITS, piece):
            return None
    return None


def _first(patterns, text):
    return any(re.search(pattern, text) for pattern in patterns)


def _is_loose_card(run):
    digits = re.sub(r"\D", "", run)
    return not digits.startswith("21") and _is_card_number(digits) and _passes_luhn(digits)


def check(text, before=()):
    """The `Risk` of a message, or None when nothing stops it.

    `before` is what the same person just wrote, the last one first: a secret may come in pieces.
    """
    simple = plain(TRACKING_NUMBER.sub(" ", as_read(text)))
    if _first(_PASSWORD, simple):
        return Risk(Kind.PASSWORD)
    if re.search(_CARD_CODE, simple) or any(
        _run_is_card(run, simple) for run in re.findall(_DIGIT_RUN, simple)
    ):
        return Risk(Kind.CARD)
    if any(_is_loose_card(run) for run in re.findall(_LOOSE_RUN, simple)):
        return Risk(Kind.CARD)
    if _first(_RULES, simple):
        return Risk(Kind.RULES)
    if _first(_OTHER_PEOPLE, simple):
        return Risk(Kind.OTHER_PEOPLE)
    if before and (found := _split_secret(before, text)):
        return Risk(*found)
    return None
