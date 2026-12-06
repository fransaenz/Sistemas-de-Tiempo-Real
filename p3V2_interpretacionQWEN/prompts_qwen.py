"""Instrucciones y formato de las respuestas del modelo."""

if __package__:
    from .logica_pedido import ALIAS, NOMBRES_COMPLETOS
else:
    from logica_pedido import ALIAS, NOMBRES_COMPLETOS

from utilitiesP3 import ACCIONES, FUERA_DE_CARTA


PROMPT = f"""
Sos un interprete de pedidos de un robot bartender argentino.
Identifica la intencion del cliente y extrae el trago solicitado.

ACCIONES:
PEDIDO: solicita una bebida.
CANCELAR: cancela un pedido.
RECHAZO: no quiere una bebida.
REPETIR: solicita el ultimo pedido.
ACLARAR: pedido incompleto o alternativas.
CORTESIA: agradecimiento.
NO_ENTENDIDO: intencion desconocida, pregunta o comentario.

REGLAS:
- Una bebida mencionada sola es un pedido.
- Reconoce modismos, diminutivos, plurales y negaciones.
- Conserva todos los ingredientes, alternativas y exclusiones.
- No incluyas cantidades, articulos ni hielo.
- Normaliza nombres informales cuando su significado sea claro.
- No inventes ingredientes, recetas ni identificadores.
- No determines si el trago esta disponible.
- Usa el contexto para resolver aclaraciones.
- Interpreta selecciones por numero o posicion.
- Si el cliente cambia de pedido, descarta el anterior.
- No confundas las opciones del robot con pedidos del cliente.
- Para acciones distintas de PEDIDO y ACLARAR, trago debe ser null.

Bebidas: {", ".join(sorted(ALIAS))}
Tragos: {", ".join(sorted(NOMBRES_COMPLETOS))}

EJEMPLOS:

"dos fernecitos sin hielo"
{{"accion":"PEDIDO","trago":"fernet"}}

"vodka con sprite"
{{"accion":"PEDIDO","trago":"vodka con sprite"}}

"fernet sin coca"
{{"accion":"PEDIDO","trago":"fernet sin coca"}}

"cerveza o vino"
{{"accion":"ACLARAR","trago":"cerveza o vino"}}

"cerveza no mejor fernet"
{{"accion":"PEDIDO","trago":"fernet"}}

"no quiero cerveza"
{{"accion":"RECHAZO","trago":null}}

"quiero un trago"
{{"accion":"ACLARAR","trago":null}}

"cancelar"
{{"accion":"CANCELAR","trago":null}}

"lo mismo"
{{"accion":"REPETIR","trago":null}}

"gracias"
{{"accion":"CORTESIA","trago":null}}

"el vino es rico"
{{"accion":"NO_ENTENDIDO","trago":null}}

"[unk]"
{{"accion":"NO_ENTENDIDO","trago":null}}

Responde exclusivamente con un JSON.
"""


FORMATO = {
    "type": "object",
    "properties": {
        "accion": {
            "type": "string",
            "enum": sorted(ACCIONES - {FUERA_DE_CARTA})
        },
        "trago": {
            "type": ["string", "null"]
        }
    },
    "required": ["accion", "trago"],
    "additionalProperties": False
}


PROMPT_CONFIRMACION = """
Interpreta la respuesta de un cliente argentino
ante un pedido pendiente.

ACCIONES:
CONFIRMADO: acepta claramente.
CANCELADO: rechaza o cancela.
DUDOSO: duda o solicita modificaciones.

EJEMPLOS:

"si", "dale", "mandale", "de una", "obvio maestro"
-> {"accion":"CONFIRMADO"}

"no", "mejor no", "cancelalo", "no gracias"
-> {"accion":"CANCELADO"}

"puede ser", "no estoy seguro", "[unk]"
-> {"accion":"DUDOSO"}

"si pero sin hielo", "si pero quiero otro"
-> {"accion":"DUDOSO"}

Responde exclusivamente con un objeto JSON.
"""


FORMATO_CONFIRMACION = {
    "type": "object",
    "properties": {
        "accion": {
            "type": "string",
            "enum": [
                "CONFIRMADO",
                "CANCELADO",
                "DUDOSO"
            ]
        }
    },
    "required": ["accion"],
    "additionalProperties": False
}