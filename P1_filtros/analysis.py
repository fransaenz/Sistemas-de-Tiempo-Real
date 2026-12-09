
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import spectrogram


def potencia(audio):
    """
    Calcula la potencia media de una señal.
    """
    audio = np.asarray(audio, dtype=np.float64)

    if len(audio) == 0:
        raise ValueError("La señal está vacía")

    return np.mean(audio ** 2)


def calcular_snr(audio_senal, audio_ruido):
    """
    Calcula el SNR a partir de la potencia de la señal
    y la potencia del ruido.
    """
    potencia_senal = potencia(audio_senal)
    potencia_ruido = potencia(audio_ruido)

    if potencia_ruido == 0:
        return float("inf")

    if potencia_senal == 0:
        return float("-inf")

    return 10 * np.log10(potencia_senal / potencia_ruido)


def calcular_snr_estimado(audio_voz_ruido, audio_ruido):
    """
    Estima el SNR cuando se dispone de una señal con voz y ruido
    y de un segmento utilizado como referencia de ruido.

    Se estima la potencia de voz restando la potencia de ruido
    a la potencia total.
    """
    audio_voz_ruido = np.asarray(audio_voz_ruido, dtype=np.float64)
    audio_ruido = np.asarray(audio_ruido, dtype=np.float64)

    if len(audio_voz_ruido) == 0 or len(audio_ruido) == 0:
        raise ValueError("Las señales no pueden estar vacías")

    longitud = min(len(audio_voz_ruido), len(audio_ruido))
    audio_voz_ruido = audio_voz_ruido[:longitud]
    audio_ruido = audio_ruido[:longitud]

    potencia_total = potencia(audio_voz_ruido)
    potencia_ruido = potencia(audio_ruido)
    potencia_voz = potencia_total - potencia_ruido

    if potencia_voz <= 0 or potencia_ruido <= 0:
        raise ValueError(
            "No se puede estimar el SNR. "
            "Revisá los segmentos de voz y ruido."
        )

    snr = 10 * np.log10(potencia_voz / potencia_ruido)

    return snr, potencia_voz, potencia_ruido


def mostrar_espectrograma(audio, frecuencia_muestreo, titulo):
    frecuencias, tiempos, potencia_espectral = spectrogram(
        audio,
        fs=frecuencia_muestreo
    )

    plt.figure(figsize=(10, 4))
    plt.pcolormesh(
        tiempos,
        frecuencias,
        10 * np.log10(potencia_espectral + 1e-12),
        shading="auto"
    )
    plt.title(titulo)
    plt.ylabel("Frecuencia (Hz)")
    plt.xlabel("Tiempo (s)")
    plt.ylim(0, 4000)
    plt.colorbar(label="Potencia (dB)")
    plt.tight_layout()
    plt.show()


def evaluar_snr(ref_entrada, audio_entrada,
                ref_salida, audio_salida, frecuencia_muestreo):
    """
    Evalúa el SNR de entrada y salida utilizando señales de referencia.
    Las referencias deben estar alineadas temporalmente con los audios.
    """
    inicio = int(0.8 * frecuencia_muestreo)
    fin = int(2.2 * frecuencia_muestreo)

    voz_entrada = ref_entrada[inicio:fin]
    ruido_entrada = audio_entrada[inicio:fin] - voz_entrada

    voz_salida = ref_salida[inicio:fin]
    ruido_salida = audio_salida[inicio:fin] - voz_salida

    snr_entrada = calcular_snr(voz_entrada, ruido_entrada)
    snr_salida = calcular_snr(voz_salida, ruido_salida)

    print("\n--- Evaluación SNR ---")
    print("SNR de entrada:", round(snr_entrada, 2), "dB")
    print("SNR de salida:", round(snr_salida, 2), "dB")
    print("Mejora:", round(snr_salida - snr_entrada, 2), "dB")
