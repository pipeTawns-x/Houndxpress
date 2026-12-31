"""The words of the assistant, written by rules from the facts and from nothing else."""

from datetime import timezone

from django.utils import timezone as clock
from django.utils.formats import date_format

from assistant.text import clean

NOT_FOUND = (
    "No encuentro ese número entre los pedidos de su cuenta. "
    "Revíselo, o dígame qué producto espera."
)
NO_ORDERS = "No encuentro pedidos activos en su cuenta."
GREETING = (
    "Hola. Puedo decirle en qué etapa va su pedido, dónde se vio por última vez y desde cuándo no "
    "se mueve. ¿Cuál reviso?"
)
THANKS = "Con gusto. Si quiere revisar otro pedido, dígame cuál."
ONLY_ORDERS = "Solo puedo ayudarle con sus pedidos. Dígame cuál quiere revisar."
NO_DATE = "No tengo una fecha de entrega registrada."
NO_CAUSE = "No tengo ningún motivo registrado."
ONLY_READS = "Desde aquí no puedo cancelar, cambiar ni reembolsar un pedido; solo consultarlo."


def product_of(order):
    """The product as it is quoted: no line breaks, quotes or marks of ours inside."""
    said = clean(order.description).translate(str.maketrans("", "", '«»<>"“”'))
    return " ".join(said.split())


def name_of(order):
    product = product_of(order)
    return f"«{product}»" if product else order.tracking_number


def day(moment):
    return date_format(moment.astimezone(timezone.utc), r"j \d\e F \d\e Y").lower()


def ago(order):
    days = order.days_without_movement
    if days == 0:
        return "hace menos de un día"
    return "hace 1 día" if days == 1 else f"hace {days} días"


def one(order):
    """What is happening with one order. The model may only say this same thing in other words."""
    name = name_of(order)
    if order.is_delivered:
        place = f" Se vio por última vez en {order.last_location}." if order.last_location else ""
        return (
            f"Su pedido {name} está en la etapa «{order.stage.label}» desde el "
            f"{day(order.last_movement_at)}.{place}"
        )
    said = [f"Su pedido {name} está en la etapa «{order.stage.label}»."]
    if order.last_location:
        said.append(f"Se vio por última vez en {order.last_location}.")
    else:
        said.append("Todavía no tiene una ubicación registrada.")
    since = f"{day(order.last_movement_at)}, {ago(order)}"
    if order.stalled:
        said.append(f"Sigue sin movimiento desde el {since}.")
    else:
        said.append(f"Su último movimiento fue el {since}.")
    said.append(f"Lo que sigue es «{order.next_stage.label}».")
    return " ".join(said)


def several(orders):
    lines = []
    for order in orders:
        place = f", visto por última vez en {order.last_location}" if order.last_location else ""
        if order.is_delivered:
            since = f"desde el {day(order.last_movement_at)}"
        elif order.stalled:
            since = f"sin movimiento desde el {day(order.last_movement_at)}, {ago(order)}"
        else:
            since = f"último movimiento el {day(order.last_movement_at)}, {ago(order)}"
        lines.append(f"• {name_of(order)}: «{order.stage.label}»{place}; {since}.")
    return "\n".join(lines)


def count(orders):
    """How many are still missing, when nobody named one."""
    pending = sum(not order.is_delivered for order in orders)
    delivered = len(orders) - pending
    if not pending:
        return "Su pedido ya se entregó." if len(orders) == 1 else "Sus pedidos ya se entregaron."
    if len(orders) == 1:
        return ""
    if pending == 1:
        done = "uno ya se entregó" if delivered == 1 else f"{delivered} ya se entregaron"
        return f"De sus {len(orders)} pedidos, {done} y falta uno."
    return f"Le faltan {pending} de sus {len(orders)} pedidos:"


def more(left):
    return f"Y {left} más en «Mis envíos»." if left else ""


def page_read(order):
    minutes = int((clock.now() - order.read_at).total_seconds() // 60)
    when = {0: "hace menos de un minuto", 1: "hace 1 minuto"}.get(
        minutes, f"hace {minutes} minutos"
    )
    return f"Su página de estado dice lo mismo; fue leída {when}."


def border(wait):
    lane = "FAST" if wait.lane == "fast" else "normal"
    minutes = "1 minuto" if wait.minutes == 1 else f"{wait.minutes} minutos"
    how_long = f"era de {minutes}" if wait.minutes else "no tenía demora"
    hour = wait.read_at.astimezone(timezone.utc)
    return (
        f"Dato general de la CBP de Estados Unidos ({hour:%H:%M} UTC): la espera de carga para "
        f"entrar a ese país por el {wait.crossing}, carril {lane}, {how_long}. "
        "No es información de su pedido."
    )
