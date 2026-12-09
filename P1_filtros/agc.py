
import numpy as np


class ControlGanancia:

    def __init__(self, nivel_objetivo=0.05,
                 ganancia_maxima=4.0, suavizado=0.85):

        self.nivel_objetivo = nivel_objetivo
        self.ganancia_maxima = ganancia_maxima
        self.suavizado = suavizado
        self.ganancia = 1.0

    def procesar_bloque(self, audio, hay_voz):

        rms = np.sqrt(np.mean(audio ** 2))

        if hay_voz and rms > 0.001:

            ganancia_deseada = min(
                self.nivel_objetivo / rms,
                self.ganancia_maxima
            )

            self.ganancia = (
                self.suavizado * self.ganancia
                + (1 - self.suavizado) * ganancia_deseada
            )

        audio_salida = audio * self.ganancia

        return np.clip(audio_salida, -1.0, 1.0)
