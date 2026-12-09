"""Programa principal: coordina el reconocimiento y la interpretación."""

import json
import os
import sys
from pathlib import Path
from contextlib import redirect_stdout
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


# Separar mensajes de diagnostico de las respuestas JSON.
with redirect_stdout(sys.stderr):
    from p2_reconocimientop.reconocimiento_vosk import escucharVosk


if __package__:

    from .logica_pedido import (
        resolver_trago,
        nombre_trago,
        obtener_cantidad_hielo,
        generar_json
    )

    from .qwen_cliente import (
        interpretar,
        interpretar_aclaracion,
        confirmar_pedido
    )

else:

    from logica_pedido import (
        resolver_trago,
        nombre_trago,
        obtener_cantidad_hielo,
        generar_json
    )

    from qwen_cliente import (
        interpretar,
        interpretar_aclaracion,
        confirmar_pedido
    )


from utilitiesP3 import PEDIDO, ACLARAR, NO_ENTENDIDO


MAX_ACLARACIONES = 3

# Activar mediciones mediante una variable de entorno.
MEDIR_TIEMPOS = os.environ.get("STR_MEDIR_TIEMPOS") == "1"


def emitir_json(respuesta, medidas=None):
    """Emite exclusivamente el JSON por stdout."""

    print(json.dumps(respuesta, ensure_ascii=False), flush=True)

    if medidas is None:
        return

    fin_respuesta = perf_counter()

    fin_habla = medidas.get("fin_habla")
    fin_vosk = medidas["fin_vosk"]
    fin_reconocimiento = medidas["fin_reconocimiento"]

    rapidfuzz = medidas["rapidfuzz"]
    python_local = medidas.get("python_local", 0.0)
    qwen = medidas.get("qwen", 0.0)

    # Tiempo restante hasta entregar el texto al interprete.
    entrega_texto = fin_reconocimiento - fin_vosk - rapidfuzz

    # Validaciones, resolucion del pedido y emision del JSON.
    resolucion_json = (
        fin_respuesta - fin_reconocimiento - python_local - qwen
    )

    print("\n--- TIEMPOS DE RESPUESTA (ms) ---", file=sys.stderr)

    if fin_habla is not None:
        vosk = fin_vosk - fin_habla
        print(f"Vosk: {vosk * 1000:.3f}", file=sys.stderr)
    else:
        print("Vosk: no disponible", file=sys.stderr)

    print(f"RapidFuzz: {rapidfuzz * 1000:.3f}", file=sys.stderr)
    print(f"Entrega del texto: {entrega_texto * 1000:.3f}", file=sys.stderr)
    print(f"Python local: {python_local * 1000:.3f}", file=sys.stderr)
    print(f"Qwen: {qwen * 1000:.3f}", file=sys.stderr)
    print(f"Resolucion y JSON: {resolucion_json * 1000:.3f}", file=sys.stderr)

    if fin_habla is not None:
        total = fin_respuesta - fin_habla
        print(f"TOTAL: {total * 1000:.3f}", file=sys.stderr)
    else:
        print("TOTAL: no disponible", file=sys.stderr)

    print("---------------------------------\n", file=sys.stderr, flush=True)


def llamar_modulo(funcion, *args):
    """Envia los mensajes de diagnostico a stderr."""

    with redirect_stdout(sys.stderr):
        return funcion(*args)


def escuchar_con_medidas():

    medidas = {} if MEDIR_TIEMPOS else None

    texto = llamar_modulo(escucharVosk, medidas)

    if not texto:
        return texto, None

    if medidas is not None:
        medidas["fin_reconocimiento"] = perf_counter()

    return texto, medidas


def main():

    try:
        while True:

            texto, medidas = escuchar_con_medidas()

            if not texto:
                continue

            # Conservar mensajes del cliente para cantidad y hielo.
            historial = [{"role": "user", "content": texto}]

            # Interpretar el pedido inicial.
            resultado = llamar_modulo(
                interpretar,
                historial,
                medidas
            )

            id_trago = None
            aclaraciones = 0

            # Resolver el pedido y sus posibles aclaraciones.
            while resultado["accion"] in {PEDIDO, ACLARAR}:

                trago = resultado["trago"]

                id_trago, opciones = resolver_trago(trago)

                if resultado["accion"] == PEDIDO and id_trago is not None:
                    break

                # Limitar las aclaraciones consecutivas.
                if aclaraciones >= MAX_ACLARACIONES:

                    resultado = {
                        "accion": NO_ENTENDIDO,
                        "trago": None
                    }

                    id_trago = None
                    break

                aclaraciones += 1

                if id_trago is not None:
                    opciones = [id_trago]

                # Emitir aclaracion para el receptor UART.
                respuesta = {
                    "accion": ACLARAR,
                    "trago": trago,
                    "opciones": opciones
                }

                emitir_json(respuesta, medidas)

                # Escuchar la respuesta del cliente.
                texto, medidas = escuchar_con_medidas()

                if not texto:

                    resultado = {
                        "accion": NO_ENTENDIDO,
                        "trago": None
                    }

                    id_trago = None
                    break

                # Seleccion numerica directa.
                if texto.strip().isdigit():

                    seleccion = int(texto.strip())

                    if 1 <= seleccion <= len(opciones):

                        id_trago = opciones[seleccion - 1]

                        resultado = {
                            "accion": PEDIDO,
                            "trago": nombre_trago(id_trago)
                        }

                        break

                # Conservar la respuesta para cantidad y hielo.
                historial.append({
                    "role": "user",
                    "content": texto
                })

                # Convertir identificadores a nombres.
                opciones_texto = " | ".join(
                    f"{i}. {nombre_trago(id_opcion)}"
                    for i, id_opcion in enumerate(opciones, start=1)
                )

                # Interpretar solamente la aclaracion actual.
                resultado = llamar_modulo(
                    interpretar_aclaracion,
                    trago,
                    texto,
                    opciones_texto,
                    medidas
                )

            # Pedido identificado correctamente.
            if resultado["accion"] == PEDIDO and id_trago is not None:

                cantidad, con_hielo = obtener_cantidad_hielo(historial)

                pedido = generar_json(
                    PEDIDO,
                    id_trago,
                    cantidad,
                    con_hielo
                )

                emitir_json(pedido, medidas)

                # Esperar confirmacion del cliente.
                while True:

                    texto, medidas = escuchar_con_medidas()

                    if not texto:
                        continue

                    resultado_confirmacion = llamar_modulo(
                        confirmar_pedido,
                        texto,
                        medidas
                    )

                    emitir_json(resultado_confirmacion, medidas)

                    confirmacion = resultado_confirmacion["accion"]

                    if confirmacion == "CONFIRMADO":

                        # ENVIAR PEDIDO POR UART.
                        # Utilizar el diccionario pedido.

                        break

                    elif confirmacion == "CANCELADO":
                        break

            else:

                pedido = generar_json(resultado["accion"])

                emitir_json(pedido, medidas)

    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()