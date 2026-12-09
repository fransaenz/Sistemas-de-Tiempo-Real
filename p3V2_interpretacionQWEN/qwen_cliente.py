import json
import urllib.request
from time import perf_counter

if __package__:
    from .prompts_qwen import (
        PROMPT,
        FORMATO,
        PROMPT_ACLARACION,
        PROMPT_CONFIRMACION,
        FORMATO_CONFIRMACION
    )

    from .logica_pedido import (
        interpretar_pedido_local,
        confirmar_pedido_local
    )

else:
    from prompts_qwen import (
        PROMPT,
        FORMATO,
        PROMPT_ACLARACION,
        PROMPT_CONFIRMACION,
        FORMATO_CONFIRMACION
    )

    from logica_pedido import (
        interpretar_pedido_local,
        confirmar_pedido_local
    )

from utilitiesP3 import PEDIDO, ACLARAR, NO_ENTENDIDO


URL = "http://127.0.0.1:8080/v1/chat/completions"
MODELO = "qwen-bartender"


# Funcion auxiliar para medir una llamada.
def medir_llamada(funcion, etapa, medidas, *args):

    if medidas is None:
        return funcion(*args)

    inicio = perf_counter()

    try:
        return funcion(*args)

    finally:
        medidas[etapa] = (
            medidas.get(etapa, 0.0) + (perf_counter() - inicio)
        )


# Funcion generica para consultar al modelo.
def consultar_qwen(prompt, historial, formato):

    datos = {
        "model": MODELO,
        "messages": [
            {"role": "system", "content": prompt}
        ] + historial,
        "temperature": 0,
        "max_tokens": 64,
        "stream": False,
        "response_format": {
            "type": "json_object",
            "schema": formato
        }
    }

    solicitud = urllib.request.Request(
        URL,
        data=json.dumps(datos).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(solicitud, timeout=120) as respuesta:
            resultado = json.loads(respuesta.read())

        resultado = json.loads(resultado["choices"][0]["message"]["content"])

        # Verificar que sea un diccionario.
        if not isinstance(resultado, dict):
            return None

        # Verificar los campos requeridos.
        if set(resultado) != set(formato["required"]):
            return None

        # Verificar que la accion sea valida.
        if resultado["accion"] not in formato["properties"]["accion"]["enum"]:
            return None

        # Verificar el tipo del campo trago.
        if "trago" in resultado:
            if resultado["trago"] is not None and not isinstance(resultado["trago"], str):
                return None

        return resultado

    except (OSError, ValueError, KeyError, IndexError, TypeError) as error:
        print("Error de comunicacion con Qwen:", error)
        return None


# Validaciones comunes de pedidos y aclaraciones.
def validar_interpretacion(resultado):

    if resultado is None:
        return {
            "accion": NO_ENTENDIDO,
            "trago": None
        }

    if resultado["accion"] not in {PEDIDO, ACLARAR}:
        resultado["trago"] = None

    elif resultado["accion"] == PEDIDO:
        if not resultado["trago"]:
            resultado["accion"] = ACLARAR

    return resultado


# Interpretar un pedido inicial.
def interpretar(historial, medidas=None):

    # Intentar resolver pedidos simples mediante Python.
    if len(historial) == 1:

        resultado = medir_llamada(
            interpretar_pedido_local,
            "python_local",
            medidas,
            historial[0]["content"]
        )

        if resultado is not None:
            return resultado

    # Interpretacion semantica mediante Qwen.
    resultado = medir_llamada(
        consultar_qwen,
        "qwen",
        medidas,
        PROMPT,
        historial,
        FORMATO
    )

    return validar_interpretacion(resultado)


# Interpretar una aclaracion sin enviar todo el historial.
def interpretar_aclaracion(trago, texto, opciones_texto="", medidas=None):

    mensaje = (
        f"Pendiente: {trago or 'sin identificar'}\n"
        f"Opciones: {opciones_texto or 'ninguna'}\n"
        f"Respuesta: {texto}"
    )

    resultado = medir_llamada(
        consultar_qwen,
        "qwen",
        medidas,
        PROMPT_ACLARACION,
        [{"role": "user", "content": mensaje}],
        FORMATO
    )

    return validar_interpretacion(resultado)


# Confirmar un pedido.
def confirmar_pedido(texto, medidas=None):

    resultado = medir_llamada(
        confirmar_pedido_local,
        "python_local",
        medidas,
        texto
    )

    if resultado is not None:
        return resultado

    resultado = medir_llamada(
        consultar_qwen,
        "qwen",
        medidas,
        PROMPT_CONFIRMACION,
        [{"role": "user", "content": texto}],
        FORMATO_CONFIRMACION
    )

    if resultado is None:
        return {"accion": "DUDOSO"}

    return resultado