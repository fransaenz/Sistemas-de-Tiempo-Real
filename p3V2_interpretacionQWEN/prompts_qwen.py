"""Instrucciones y formato de las respuestas del modelo."""

from copy import deepcopy

if __package__:
    from .logica_pedido import ALIAS, NOMBRES_COMPLETOS
else:
    from logica_pedido import ALIAS, NOMBRES_COMPLETOS

from utilitiesP3 import ACCIONES, FUERA_DE_CARTA


BEBIDAS_TEXTO = ", ".join(sorted(ALIAS))
TRAGOS_TEXTO = ", ".join(sorted(NOMBRES_COMPLETOS))


# Nombres permitidos en el campo trago.
NOMBRES_VALIDOS = sorted(
    (set(ALIAS) | set(NOMBRES_COMPLETOS))
    - {"trago", "bebida", "[unk]"}
)


# Permitir combinaciones, alternativas y exclusiones.
NOMBRE_VALIDO = "(" + "|".join(NOMBRES_VALIDOS) + ")"

PATRON_TRAGO = (
    f"^{NOMBRE_VALIDO}"
    f"(( con | y | o | sin ){NOMBRE_VALIDO})*$"
)


# Interpretacion general.
PROMPT = f"""
Sos un interprete de pedidos de un bartender argentino.
Recibes texto previamente procesado.

ACCIONES:
PEDIDO: solicita una bebida identificable.
ACLARAR: solicita una bebida pero existe incertidumbre.
CANCELAR: cancela el pedido.
RECHAZO: no quiere una bebida.
REPETIR: pide repetir el pedido anterior.
CORTESIA: solamente agradece, sin solicitar ni cambiar una bebida.
NO_ENTENDIDO: pregunta, comentario o intencion desconocida.

REGLAS:
- Identifica la intencion final del cliente.
- Reconoce modismos, diminutivos, plurales y negaciones.
- Una bebida identificable puede ser PEDIDO aunque falten ingredientes.
- Python comprueba las recetas y la disponibilidad.
- Extrae solamente bebidas conocidas.
- No incluyas cantidades, articulos ni hielo.
- No inventes ingredientes ni copies frases completas.
- [unk] representa una palabra desconocida.
- Si no identificas la bebida, utiliza null.
- Solo PEDIDO y ACLARAR pueden contener un trago.
- Expresar una preferencia por una bebida no es CORTESIA.
- Si agradece pero tambien solicita una bebida, interpreta la solicitud de bebida.

CAMBIOS DE PEDIDO:
- Si el cliente se arrepiente, descarta la bebida anterior.
- Extrae solamente la nueva bebida solicitada.
- No combines bebidas rechazadas con bebidas solicitadas.
- Una correccion no es una combinacion.
- Conserva combinaciones solo si el cliente las solicita.
- Si existen alternativas, conserva la palabra "o".
- Conserva las exclusiones de ingredientes con "sin".

Bebidas: {BEBIDAS_TEXTO}
Tragos: {TRAGOS_TEXTO}

EJEMPLOS:

"una birrita" -> {{"accion":"PEDIDO","trago":"birra"}}
"un vodka" -> {{"accion":"PEDIDO","trago":"vodka"}}
"dos fernecitos" -> {{"accion":"PEDIDO","trago":"fernet"}}
"quiero un trago" -> {{"accion":"ACLARAR","trago":null}}
"quiero un [unk]" -> {{"accion":"ACLARAR","trago":null}}
"cancelar" -> {{"accion":"CANCELAR","trago":null}}
"lo mismo" -> {{"accion":"REPETIR","trago":null}}
"gracias" -> {{"accion":"CORTESIA","trago":null}}
"el vino es rico" -> {{"accion":"NO_ENTENDIDO","trago":null}}
"muchas gracias" -> {{"accion":"CORTESIA","trago":null}}
"prefiero vino" -> {{"accion":"PEDIDO","trago":"vino"}}
"gracias pero prefiero cerveza" -> {{"accion":"PEDIDO","trago":"cerveza"}}
"quiero un gin no no prefiero vino" -> {{"accion":"PEDIDO","trago":"vino"}}
"[unk]" -> {{"accion":"NO_ENTENDIDO","trago":null}}

COMBINACIONES Y CORRECCIONES:

"vodka con naranja" -> {{"accion":"PEDIDO","trago":"vodka con naranja"}}
"fernet sin coca" -> {{"accion":"PEDIDO","trago":"fernet sin coca"}}
"vodka o cerveza" -> {{"accion":"ACLARAR","trago":"vodka o cerveza"}}
"no quiero vodka" -> {{"accion":"RECHAZO","trago":null}}
"quiero un vodka no mejor una cerveza" -> {{"accion":"PEDIDO","trago":"cerveza"}}
"dame un fernet me arrepenti prefiero vino" -> {{"accion":"PEDIDO","trago":"vino"}}
"cerveza no no mejor gin" -> {{"accion":"PEDIDO","trago":"gin"}}

Responde exclusivamente con JSON.
"""


# Formato de interpretacion de pedidos y aclaraciones.
FORMATO = {
    "type": "object",
    "properties": {
        "accion": {
            "type": "string",
            "enum": sorted(ACCIONES - {FUERA_DE_CARTA})
        },
        "trago": {
            "type": ["string", "null"],
            "anyOf": [
                {
                    "type": "string",
                    "pattern": PATRON_TRAGO
                },
                {
                    "type": "null"
                }
            ]
        }
    },
    "required": ["accion", "trago"],
    "additionalProperties": False
}


# Interpretacion especializada de cambios de pedido.
PROMPT_PEDIDO_COMPLEJO = f"""
Detecta si el cliente cambia de opinion sobre una bebida.

Tu objetivo es identificar la ultima bebida que realmente quiere.

Cuando el cliente se arrepiente:
- Descarta el pedido anterior.
- Conserva solamente el nuevo pedido.
- Interpreta expresiones como "no mejor", "prefiero",
  "me arrepenti", "perdon" y "me equivoque".
- No combines la bebida anterior con la nueva.

ACCIONES:
PEDIDO: identificaste la nueva bebida solicitada.
ACLARAR: existe duda sobre cual bebida desea finalmente.
NO_ENTENDIDO: no existe un cambio de pedido.

Si no puedes decidir entre dos bebidas, utiliza ACLARAR
y conserva las alternativas con "o".

Bebidas: {BEBIDAS_TEXTO}
Tragos: {TRAGOS_TEXTO}

EJEMPLOS:

"quiero un vodka no mejor una cerveza"
{{"accion":"PEDIDO","trago":"cerveza"}}

"dame un mojito pero mejor un fernet"
{{"accion":"PEDIDO","trago":"fernet"}}

"quiero un gin no no prefiero vino"
{{"accion":"PEDIDO","trago":"vino"}}

"un ron perdon mejor un campari"
{{"accion":"PEDIDO","trago":"campari"}}

"quiero cerveza me arrepenti dame un mojito"
{{"accion":"PEDIDO","trago":"mojito"}}

"quiero vodka no se mejor cerveza o vodka"
{{"accion":"ACLARAR","trago":"cerveza o vodka"}}

"vodka con naranja"
{{"accion":"NO_ENTENDIDO","trago":null}}

"gracias"
{{"accion":"NO_ENTENDIDO","trago":null}}

Responde exclusivamente con JSON.
"""


# Restringir las acciones del prompt especializado.
# No modificar el formato original.
FORMATO_PEDIDO_COMPLEJO = deepcopy(FORMATO)

FORMATO_PEDIDO_COMPLEJO["properties"]["accion"]["enum"] = [
    "PEDIDO",
    "ACLARAR",
    "NO_ENTENDIDO"
]


# Interpretacion de aclaraciones de un pedido pendiente.
PROMPT_ACLARACION = f"""
Interpreta la respuesta del cliente sobre una bebida pendiente.
El pedido aun no fue confirmado ni preparado.

Recibes la bebida pendiente, las opciones y la respuesta del cliente.

ACCIONES:
PEDIDO: completa, selecciona o cambia la bebida.
ACLARAR: sigue teniendo dudas.
CANCELAR: cancela el pedido.
RECHAZO: no quiere una bebida.
REPETIR: solicita repetir un pedido anterior ya realizado.
CORTESIA: agradece.
NO_ENTENDIDO: respuesta sin intencion reconocible.

REGLAS:
- Interpreta la respuesta del cliente usando la bebida pendiente.
- Si agrega un ingrediente, combina ambos.
- Si selecciona una opcion, devuelve su nombre completo.
- Si cambia de bebida, descarta la anterior.
- Si resuelve la duda, utiliza PEDIDO.
- Completar un pedido pendiente nunca significa REPETIR.
- Si todavia duda, utiliza ACLARAR.
- No inventes ingredientes.
- No incluyas cantidades ni hielo.
- Solo PEDIDO y ACLARAR pueden contener un trago.

Bebidas: {BEBIDAS_TEXTO}
Tragos: {TRAGOS_TEXTO}

EJEMPLOS:

Pendiente: vodka
Respuesta: con naranja
{{"accion":"PEDIDO","trago":"vodka con naranja"}}

Pendiente: gin
Respuesta: con tonica
{{"accion":"PEDIDO","trago":"gin con tonica"}}

Pendiente: cerveza o vino
Respuesta: vino
{{"accion":"PEDIDO","trago":"vino"}}

Pendiente: vodka
Respuesta: mejor una cerveza
{{"accion":"PEDIDO","trago":"cerveza"}}

Pendiente: vodka
Respuesta: no se todavia
{{"accion":"ACLARAR","trago":"vodka"}}

Pendiente: vodka
Respuesta: no quiero nada
{{"accion":"RECHAZO","trago":null}}

Pendiente: vodka
Respuesta: cancelalo
{{"accion":"CANCELAR","trago":null}}

Pendiente: vodka
Respuesta: [unk]
{{"accion":"NO_ENTENDIDO","trago":null}}

Responde exclusivamente con JSON.
"""


# Prompt de confirmacion de pedidos.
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