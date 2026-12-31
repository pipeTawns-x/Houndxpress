"""The only words the model may add: it picks one of these, by how the person sounds.

It never writes. Checking a text of its own is not enough: with allowed words alone a hostile
model can say that a stage is done when it is not.
"""

NONE = "ninguno"
OPENINGS = {
    "saludo": "¡Hola! Ya revisé tu pedido.",
    "preocupacion": "Entiendo que te preocupe. Revisé tu pedido y esto es lo que sé.",
    "prisa": "Voy directo a lo que me preguntas.",
    "molestia": "Entiendo tu molestia. Esto es lo que tengo registrado.",
    "duda": "Con gusto te lo aclaro.",
    NONE: "",
}
