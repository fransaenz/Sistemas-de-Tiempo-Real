import os
import sys
import queue
import json
import sounddevice as sd
from time import perf_counter
from vosk import Model, KaldiRecognizer

from .utilities import corregir_por_similitud


model_path = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "vosk-model-small-es-0.42"
)

if not os.path.exists(model_path):
    print(f"Error: La carpeta '{model_path}' no existe.")
    sys.exit(1)

model = Model(model_path)

SAMPLERATE = 48000

# Seleccion de microfono.
input_device = None
devices = sd.query_devices()

for idx, dev in enumerate(devices):
    if dev['max_input_channels'] > 0:
        if "usb" in dev['name'].lower() or input_device is None:
            input_device = idx

print(f"Usando micrófono ID {input_device}: {devices[input_device]['name']}")
print("Escuchando... Hablá al micrófono (Ctrl+C para salir).")


def escucharVosk(medidas=None):

    q = queue.Queue()

    def callback(indata, frames, time_info, status):

        if status:
            print(status, file=sys.stderr)

        # Funcionamiento normal, sin mediciones.
        if medidas is None:
            q.put(bytes(indata))
            return

        instante_callback = perf_counter()

        # Registrar el tiempo de captura del primer sample.
        if (
            time_info.inputBufferAdcTime > 0
            and time_info.currentTime >= time_info.inputBufferAdcTime
        ):
            inicio_bloque = instante_callback - (
                time_info.currentTime - time_info.inputBufferAdcTime
            )
        else:
            inicio_bloque = instante_callback - frames / SAMPLERATE

        q.put((bytes(indata), inicio_bloque, bool(status)))

    rec = KaldiRecognizer(model, SAMPLERATE)

    # Obtener tiempos por palabra solamente durante las pruebas.
    if medidas is not None:
        rec.SetWords(True)

    ultimo_parcial = ""
    ultimo_final = ""
    origen_audio = None
    tiempo_valido = True

    try:
        with sd.RawInputStream(
            samplerate=SAMPLERATE,
            blocksize=4000,
            device=input_device,
            dtype='int16',
            channels=1,
            callback=callback
        ):

            while True:

                bloque = q.get()

                if medidas is None:
                    data = bloque
                else:
                    data, inicio_bloque, error_audio = bloque

                    if origen_audio is None:
                        origen_audio = inicio_bloque

                    if error_audio:
                        tiempo_valido = False

                if rec.AcceptWaveform(data):

                    # Resultado final de Vosk.
                    res = json.loads(rec.Result())

                    if medidas is not None:
                        fin_vosk = perf_counter()

                    texto_raw = res.get("text", "").strip()

                    # Medir exclusivamente RapidFuzz.
                    if medidas is not None:
                        inicio_fuzzy = perf_counter()

                    texto_final = corregir_por_similitud(texto_raw)

                    if medidas is not None:
                        tiempo_fuzzy = perf_counter() - inicio_fuzzy

                    if not texto_final or all(
                        p == "[unk]" for p in texto_final.split()
                    ):
                        continue

                    # Guardar resultados de la medicion.
                    if medidas is not None:

                        medidas["fin_vosk"] = fin_vosk
                        medidas["rapidfuzz"] = tiempo_fuzzy
                        medidas["fin_habla"] = None

                        palabras = res.get("result", [])

                        if palabras and origen_audio is not None and tiempo_valido:

                            fin_habla = origen_audio + palabras[-1]["end"]

                            if fin_habla <= fin_vosk:
                                medidas["fin_habla"] = fin_habla

                    print("-> Texto reconocido:", texto_final)

                    return texto_final

                else:

                    # Resultado parcial.
                    res_p = json.loads(rec.PartialResult())

                    texto_p_raw = res_p.get("partial", "").strip()

                    texto_parcial = texto_p_raw

                    if texto_parcial and texto_parcial != ultimo_parcial:

                        print(f"   (escuchando: {texto_parcial})", end="\r")

                        ultimo_parcial = texto_parcial

    except KeyboardInterrupt:
        print("\nPrograma detenido.")

    except Exception as e:
        print(f"\nError de audio: {e}")