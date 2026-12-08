from rapidfuzz import process, fuzz
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from vocabulario import VOCABULARIO


UMBRAL_SIMILITUD = 75

VOCABULARIO_SET = set(VOCABULARIO)

PALABRAS_CORRECCION = [
    palabra for palabra in VOCABULARIO
    if palabra != "[unk]"
]


def corregir_por_similitud(texto_escuchado):
    palabras = texto_escuchado.lower().split()
    resultado = []
    i = 0

    while i < len(palabras):
        p = palabras[i]

        # Unir palabras incorrectamente separadas.
        if i + 1 < len(palabras):
            siguiente = palabras[i + 1]
            union = p + siguiente

            if (
                p not in VOCABULARIO_SET
                and siguiente not in VOCABULARIO_SET
                and p != "[unk]"
                and siguiente != "[unk]"
                and union in VOCABULARIO_SET
            ):
                resultado.append(union)
                i += 2
                continue

        i += 1

        # Conservar palabras conocidas.
        if p in VOCABULARIO_SET or p == "[unk]":
            resultado.append(p)
            continue

        # Buscar una coincidencia suficientemente similar.
        coincidencia = process.extractOne(
            p,
            PALABRAS_CORRECCION,
            scorer=fuzz.ratio,
            score_cutoff=UMBRAL_SIMILITUD
        )

        if coincidencia:
            resultado.append(coincidencia[0])
        else:
            # No permitir palabras ajenas al vocabulario.
            resultado.append("[unk]")

    return " ".join(resultado)