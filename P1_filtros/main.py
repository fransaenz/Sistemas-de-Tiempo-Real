
import numpy as np

from audio_capture import CapturaMicrofono
from voice_manager import GestorVoz
from filters import (
    crear_filtro_pasabanda,
    aplicar_filtro,
    aplicar_preenfasis
)
from audio_output import convertir_a_pcm

FRECUENCIA_MUESTREO = 16000


def main():

    captura = CapturaMicrofono(
        frecuencia_muestreo=FRECUENCIA_MUESTREO,
        duracion_bloque=0.020
    )

    gestor = GestorVoz()

    # Crear filtro pasabanda de 300 a 3400 Hz
    filtro = crear_filtro_pasabanda(FRECUENCIA_MUESTREO)

    # Estado inicial del filtro para mantener continuidad
    estado_filtro = np.zeros((filtro.shape[0], 2))
    muestra_anterior = 0.0

    print("Iniciando captura del micrófono...")

    try:
        captura.iniciar()

        print("Escuchando. Presioná Ctrl+C para detener.")

        while True:

            # Obtener bloque del micrófono
            bloque = captura.obtener_bloque(timeout=1)

            if bloque is None:
                continue

            # Aplicar filtro pasabanda
            bloque_filtrado, estado_filtro = aplicar_filtro(
                bloque,
                filtro,
                estado_filtro
            )

            bloque_procesado, muestra_anterior = aplicar_preenfasis(
                bloque_filtrado,
                alpha=0.97,
                muestra_anterior=muestra_anterior
            )

            # Detectar y reconstruir frases
            frase = gestor.procesar_bloque(bloque_procesado)

            if frase is not None:

                duracion = len(frase) / FRECUENCIA_MUESTREO

                # Convertir la frase al formato compatible con Vosk
                audio_bytes = convertir_a_pcm(frase)

                print(
                    f"Frase detectada: {duracion:.2f} segundos "
                    f"({len(frase)} muestras)"
                )

                print(f"Audio preparado para P2: {len(audio_bytes)} bytes")

                print(f"Bloques perdidos: {captura.bloques_perdidos}")

                if captura.estado is not None:
                    print(f"Advertencia de audio: {captura.estado}")

    except KeyboardInterrupt:
        print("\nDeteniendo captura...")

    finally:
        captura.detener()
        print("Captura finalizada.")


if __name__ == "__main__":
    main()
