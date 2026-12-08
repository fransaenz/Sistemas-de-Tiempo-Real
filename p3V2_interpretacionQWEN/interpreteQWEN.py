"""Programa principal: coordina el reconocimiento y la interpretación."""

import json
import sys
from pathlib import Path
from contextlib import redirect_stdout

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


def emitir_json(respuesta):
    """Emite exclusivamente una respuesta JSON."""

    print(json.dumps(respuesta, ensure_ascii=False), flush=True)


def llamar_modulo(funcion, *args):
    """Envia los mensajes de diagnostico a stderr."""

    with redirect_stdout(sys.stderr):
        return funcion(*args)


def main():

    try:
        while True:

            texto = llamar_modulo(escucharVosk)

            if not texto:
                continue

            # Conservar mensajes del cliente para cantidad y hielo.
            historial = [{"role": "user", "content": texto}]

            # Interpretar el pedido inicial.
            resultado = llamar_modulo(
                interpretar,
                historial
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

                emitir_json(respuesta)

                # Escuchar la respuesta del cliente.
                texto = llamar_modulo(escucharVosk)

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

                # Convertir los identificadores a nombres
                # para que Qwen conozca las opciones disponibles.
                opciones_texto = " | ".join(
                    f"{i}. {nombre_trago(id_opcion)}"
                    for i, id_opcion in enumerate(opciones, start=1)
                )

                # Interpretar solamente la aclaracion actual.
                resultado = llamar_modulo(
                    interpretar_aclaracion,
                    trago,
                    texto,
                    opciones_texto
                )

            # Pedido identificado correctamente.
            if resultado["accion"] == PEDIDO and id_trago is not None:

                cantidad, con_hielo = obtener_cantidad_hielo(
                    historial
                )

                pedido = generar_json(
                    PEDIDO,
                    id_trago,
                    cantidad,
                    con_hielo
                )

                emitir_json(pedido)

                # Esperar confirmacion del cliente.
                while True:

                    texto = llamar_modulo(escucharVosk)

                    if not texto:
                        continue

                    resultado_confirmacion = llamar_modulo(
                        confirmar_pedido,
                        texto
                    )

                    emitir_json(resultado_confirmacion)

                    confirmacion = resultado_confirmacion["accion"]

                    if confirmacion == "CONFIRMADO":

                        # ENVIAR PEDIDO POR UART.
                        # Utilizar el diccionario pedido.

                        break

                    elif confirmacion == "CANCELADO":
                        break

            else:

                pedido = generar_json(resultado["accion"])

                emitir_json(pedido)

    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()