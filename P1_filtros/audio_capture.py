
import sounddevice as sd
import numpy as np
from queue import Queue, Full, Empty


class CapturaMicrofono:

    def __init__(
        self,
        frecuencia_muestreo=16000,
        duracion_bloque=0.020
    ):
        self.frecuencia_muestreo = frecuencia_muestreo
        self.duracion_bloque = duracion_bloque

        self.muestras_bloque = int(
            frecuencia_muestreo * duracion_bloque
        )

        self.cola = Queue(maxsize=50)
        self.stream = None
        self.bloques_perdidos = 0
        self.estado = None

    def callback(self, indata, frames, time_info, status):

        if status:
            self.estado = str(status)

        bloque = indata[:, 0].copy()

        try:
            self.cola.put_nowait(bloque)
        except Full:
            self.bloques_perdidos += 1

    def iniciar(self):

        sd.check_input_settings(
            channels=1,
            dtype="float32",
            samplerate=self.frecuencia_muestreo
        )

        self.stream = sd.InputStream(
            samplerate=self.frecuencia_muestreo,
            channels=1,
            dtype="float32",
            blocksize=self.muestras_bloque,
            callback=self.callback
        )

        self.stream.start()

    def obtener_bloque(self, timeout=1):

        try:
            return self.cola.get(timeout=timeout)
        except Empty:
            return None

    def detener(self):

        if self.stream is not None:
            self.stream.stop()
            self.stream.close()
            self.stream = None
