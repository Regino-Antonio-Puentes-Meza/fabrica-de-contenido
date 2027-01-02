"""Cómo suena una voz, en números: su tono medio (Hz), cuánto entona y cuántas sílabas dice por segundo. Se mide en la muestra gratuita que da Cartesia, ya
con el tono y la velocidad del muñeco (herramientas/munecos.py, `muestra`), para las fichas de diseño y para ver de un vistazo que no hay dos iguales. Son
medidas de oído corto: valen para comparar unas con otras, no como cifra exacta."""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

SR = 16000


def mide(fichero: Path) -> dict | None:
    """{hz, entona (semitonos), silabas (por segundo de habla)}; None si no hay bastante voz para medirla."""
    crudo = subprocess.run(["ffmpeg", "-v", "error", "-i", str(fichero), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True, stdin=subprocess.DEVNULL).stdout
    x, n, paso = np.frombuffer(crudo, np.int16).astype(float) / 32768, int(0.04 * SR), int(0.01 * SR)
    m = (len(x) - n) // paso
    if m < 50:
        return None
    ventanas = x[np.arange(n)[None, :] + paso * np.arange(m)[:, None]] * np.hanning(n)
    fuerza = np.sqrt((ventanas ** 2).mean(1))
    umbral = np.percentile(fuerza, 95) * 0.08
    # el tono: cada cuánto se repite la onda (autocorrelación)
    eco = np.fft.irfft(np.abs(np.fft.rfft(ventanas, 2 * n)) ** 2)[:, :n]
    eco /= eco[:, :1] + 1e-12
    tope = 400.0                                         # se busca de 65 a 400 Hz, y otra vez hasta donde llega esa voz: con un tope fijo, a un cachorro que grita
    for _ in range(2):                                   # se le cortaban los agudos, y a un abuelo ronco se le tomaba por voz un armónico (31-12-2026)
        corto, largo = int(SR / tope), SR // 65
        k = eco[:, corto:largo].argmax(1) + corto
        claro = eco[np.arange(m), k]
        mitad = np.round(k / 2).astype(int)              # si a la mitad casi se repite igual, esa es la buena: lo otro es una octava por debajo
        k = np.where((mitad >= corto) & (eco[np.arange(m), np.clip(mitad, 0, n - 1)] > 0.87 * claro), mitad, k)
        voz = (fuerza > umbral) & (claro > 0.45)
        if voz.sum() < 30:
            return None
        hz = SR / k[voz]
        medio = float(np.median(hz))
        tope = min(600.0, max(200.0, 2.1 * medio))
    sube = 12 * np.log2(hz / medio)
    # las sílabas: los picos de volumen que sobresalen de los valles de al lado
    suave = np.convolve(fuerza, np.hanning(9) / np.hanning(9).sum(), "same")
    db = 20 * np.log10(suave + 1e-6)
    picos, antes = 0, None
    for i in (i for i in range(1, m - 1) if db[i - 1] <= db[i] > db[i + 1] and db[i] > db.max() - 26):
        if antes is None:
            picos, antes = 1, i
            continue
        valle = db[antes:i + 1].min()
        if min(db[i], db[antes]) - valle > 2:
            picos, antes = picos + 1, i
        elif db[i] > db[antes]:
            antes = i
    return {"hz": round(medio), "entona": round(float(sube[np.abs(sube) < 11].std()), 1), "silabas": round(float(picos / max((fuerza > umbral).sum() * 0.01, 0.5)), 2)}
