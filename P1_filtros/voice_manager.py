
import numpy as np
from collections import deque

from vad import DetectorVoz
from agc import ControlGanancia
from noise_reduction import ReductorRuido


class GestorVoz:

    def __init__(self):

        self.detector = DetectorVoz(
            umbral_inicio=0.001,
            umbral_fin=0.0007,
            bloques_silencio=10,
            bloques_minimos=3
        )

        self.agc = ControlGanancia()
        self.reductor = ReductorRuido(fs=16000)

        self.pre_buffer = deque(maxlen=5)
        self.frase = []

        self.buffer_silencio = np.array([], dtype=np.float32)

    def actualizar_perfil_ruido(self, bloque):

        self.buffer_silencio = np.concatenate(
            (self.buffer_silencio, bloque)
        )

        while len(self.buffer_silencio) >= 512:

            ventana = self.buffer_silencio[:512]

            self.reductor.actualizar_ruido(ventana)

            self.buffer_silencio = self.buffer_silencio[512:]

    def procesar_bloque(self, bloque):

        bloque = np.asarray(bloque, dtype=np.float32)

        self.pre_buffer.append(bloque.copy())

        rms, inicio, fin = self.detector.procesar_bloque(bloque)

        # Durante la voz no se actualiza el perfil de ruido.
        if self.detector.hablando or inicio:
            self.buffer_silencio = np.array([], dtype=np.float32)
        else:
            self.actualizar_perfil_ruido(bloque)

        if inicio:

            self.frase = list(self.pre_buffer)

        elif self.detector.hablando:

            self.frase.append(bloque.copy())

        elif fin:

            self.frase.append(bloque.copy())

            audio_frase = np.concatenate(self.frase)

            # Reducción de ruido sobre la frase completa.
            audio_limpio = self.reductor.procesar(audio_frase)
            audio_limpio = audio_limpio[:len(audio_frase)]

            if len(audio_limpio) < len(audio_frase):

                audio_limpio = np.pad(
                    audio_limpio,
                    (0, len(audio_frase) - len(audio_limpio))
                )

            # Control automático de ganancia en bloques de 20 ms.
            bloques_procesados = []

            for i in range(0, len(audio_limpio), 320):

                bloque_audio = audio_limpio[i:i + 320]

                if len(bloque_audio) == 0:
                    continue

                rms_bloque = np.sqrt(
                    np.mean(bloque_audio ** 2)
                )

                hay_voz = rms_bloque >= 0.001

                bloque_agc = self.agc.procesar_bloque(
                    bloque_audio,
                    hay_voz
                )

                bloques_procesados.append(bloque_agc)

            audio_final = np.concatenate(bloques_procesados)

            self.frase = []

            return audio_final

        return None
