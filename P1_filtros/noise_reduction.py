
import numpy as np
from scipy.signal import stft, istft


class ReductorRuido:

    def __init__(self, fs=16000, nperseg=512,
                 solapamiento=256, factor_reduccion=1.5):

        self.fs = fs
        self.nperseg = nperseg
        self.solapamiento = solapamiento
        self.factor_reduccion = factor_reduccion

        self.perfil_ruido = None
        self.alpha = 0.95

    def actualizar_ruido(self, audio):

        if len(audio) < self.nperseg:
            return

        _, _, espectro = stft(
            audio,
            fs=self.fs,
            nperseg=self.nperseg,
            noverlap=self.solapamiento,
            boundary=None
        )

        magnitud = np.abs(espectro)
        perfil_actual = np.mean(magnitud, axis=1)

        if self.perfil_ruido is None:
            self.perfil_ruido = perfil_actual

        else:
            self.perfil_ruido = (
                self.alpha * self.perfil_ruido
                + (1 - self.alpha) * perfil_actual
            )

    def procesar(self, audio):

        audio = np.asarray(audio, dtype=np.float32)

        if self.perfil_ruido is None:
            return audio.copy()

        if len(audio) < self.nperseg:
            return audio.copy()

        _, _, espectro = stft(
            audio,
            fs=self.fs,
            nperseg=self.nperseg,
            noverlap=self.solapamiento,
            boundary="zeros"
        )

        magnitud = np.abs(espectro)
        fase = np.angle(espectro)

        ruido_estimado = (
            self.factor_reduccion * self.perfil_ruido[:, None]
        )

        magnitud_limpia = np.maximum(
            magnitud - ruido_estimado,
            0
        )

        espectro_limpio = (
            magnitud_limpia * np.exp(1j * fase)
        )

        _, audio_limpio = istft(
            espectro_limpio,
            fs=self.fs,
            nperseg=self.nperseg,
            noverlap=self.solapamiento,
            boundary=True
        )

        # Conservar exactamente la cantidad de muestras
        audio_limpio = audio_limpio[:len(audio)]

        if len(audio_limpio) < len(audio):
            audio_limpio = np.pad(
                audio_limpio,
                (0, len(audio) - len(audio_limpio))
            )

        return audio_limpio.astype(np.float32)
