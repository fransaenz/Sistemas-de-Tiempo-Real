
import numpy as np


FRECUENCIA_MUESTREO = 16000


def convertir_a_pcm(audio):
    """
    Convierte audio float32 normalizado a bytes PCM int16.
    """
    audio = np.asarray(audio, dtype=np.float32)

    audio = np.clip(audio, -1.0, 1.0)

    audio_int16 = (audio * 32767).astype(np.int16)

    return audio_int16.tobytes()
