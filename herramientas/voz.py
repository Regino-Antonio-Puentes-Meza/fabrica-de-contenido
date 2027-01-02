"""La voz de un short: del guion a `voz.wav` y `palabras.json`, con Cartesia.

    python voz.py <carpeta del vídeo> --idioma <acento> [--voz nombre|id] [--pps 3.7] [--pausa-max 0.18] [--rehacer]
                                     (los acentos: python idiomas.py; los de fuera de la casa usan su `locale` de Cartesia)
                                      [--duracion-max 59.5]   el tope del vídeo; por defecto, el de su encargo.json (0: sin tope)
    python voz.py <carpeta del vídeo> --pps 3.8              solo volver a apretar (no gasta crédito)
    python voz.py <carpeta del vídeo> --idioma es-MX --voces rey=laura,reina=ramon     un guion con varios personajes (abajo)
    python voz.py <carpeta del vídeo> --idioma es-MX --voz laura,ramon,alonso          lo mismo sin nombrar personajes: una voz por
                                                            cada uno, por orden de aparición (con un guion de un solo narrador, vale la 1.ª)
    python voz.py <carpeta del vídeo> --idioma es-MX --solo-reparto                    quién llevará qué voz y por qué, y cuánto durará, sin
                                                            grabar ni gastar
    … --guion-a-mano                                        el guion lo ha escrito una persona: si un diálogo suena narrado, avisa y graba
    python voz.py voces [--idioma es-ES]                    las voces de la casa para cada idioma
    python voz.py catalogo es-MX [palabra] [--genero f|m|n] [--cuantas 15] [--actualizar]
                                                            todas las voces de Cartesia de un idioma o acento (es, es-MX, en-GB...),
                                                            las mejores para dialogar primero; el catálogo se guarda una semana
    python voz.py emocion es-CO [--voz catalina] [--frase "..."]
                                                            la misma frase neutra y con cada emoción, para oír si Cartesia hace
                                                            caso en ese idioma (pruebas/emocion-<acento>/; unos 1.000 caracteres)
    python voz.py fonemas es-MX [--voz laura] [--frase "..."]
                                                            una frase con el tiempo de cada sonido, para ver si Cartesia los da en ese
                                                            idioma y cuánto mejoran los labios (pruebas/fonemas-<acento>/; unos 70 caracteres)

**Expresiones** (sorpresa, risa, duda…). Una por intervención, en su etiqueta: `[LUCÍA · sorpresa] ¡¿En serio?!`; la risa,
también dentro de la frase: `No me lo puedo creer [risa]`. Las de la casa están en EMOCIONES (con la cara y el efecto que
pone el motor). En inglés van a Cartesia como su emoción; en los demás idiomas Cartesia no las atiende (su documentación),
así que la expresión se escribe en el texto y aquí solo cambia el volumen (susurro, grito). turnos.json lleva `emociones`:
quién, cuál, desde qué palabra y la cara y el efecto, listos para las `acciones` del plano. Avisa (sin parar) de una que la
casa no conoce y de dos fuertes a menos de 8 s.

**Varios personajes** (diálogo). Si el guion lleva etiquetas al principio de línea, cada personaje habla con su voz:

    [NARRADOR] Aquel día el rey perdió la corona.
    [REY] ¿Quién la ha cogido?
    [REINA] Tú mismo, anoche.
    Y no se acordaba.            <- sin etiqueta: sigue hablando el último (aquí, la reina)

Cada intervención es una llamada a Cartesia con la voz de su personaje (se guarda en voz/turnos/ y solo se vuelve a pedir la
que cambie). **Qué voz lleva cada uno** lo decide `herramientas/voces.py`, con lo que dice de él `personajes.json` (sexo, edad,
papel y carácter; lo escribe el director con el guion) o su ficha, si es un personaje principal: la pedida para este vídeo, la
suya, la que ya tuvo aquí o, si no hay ninguna, una automática del catálogo de Cartesia. `--voces personaje=voz,...` pide una:
un nombre de las de la casa (`voz.py voces`), el de una voz del catálogo (`voz.py catalogo`) o un id. Quedan en voz.json, con
el porqué. `--solo-reparto` lo enseña sin grabar. Una mujer habla con voz de mujer y un hombre, con voz de hombre: si algo no
cuadra (una voz de otro género, o un personaje sin sexo declarado), **no graba ni gasta**, sale con 5 y dice qué cambiar.
Se juntan con un hueco corto (las pausas se recortan igual que siempre) y se escribe voz/turnos.json con quién habla en qué
palabras: su `habla` es lo que va en `actores: { rey: { habla: [...] } }` del plano (motor/API.md). Sin etiquetas, todo va
como siempre, con una sola voz. Las etiquetas se leen sin tildes ni mayúsculas: `[LUCÍA]` y `[Lucia]` son `lucia`.

**El ruido de un animal** lo hace un animal, no la voz: cuando un muñeco que trae el suyo en su ficha (`ruidos`: Catalejo, Yavoy, Ocurrencio, Farándula y el bip de Guisandra) lo dice
solo en su frase («¡Miau!», «¡Guau, guau!»), ahí suena uno grabado, sin su tono ni su velocidad y al volumen de su voz, con su palabra y su boca a tiempo. A Cartesia no se le pide ni se le paga.

**El reparto del encargo** (`"voces"` en encargo.json, lo que se eligió en el panel: narrador, diálogo o diálogo con
narrador). En un diálogo, las voces salen de ahí solas (`--voces` y `--voz` mandan sobre él) y, antes de llamar a Cartesia,
se comprueba que **cada personaje y cada voz del reparto habla**: si no, no se graba ni se gasta nada y sale con 4 diciendo
quién falta (se arregla el guion). También avisa, sin parar, de un personaje que habla una sola vez y de un narrador que dice más de 6
de cada 10 palabras.

Lee `<carpeta>/guion.txt` (lo que se dice, tal cual; las cifras, mejor en letra) y escribe en `<carpeta>/voz/`:
  voz-cartesia.wav, palabras-cartesia.json   lo que devolvió Cartesia, sin tocar (apretar otra vez no la vuelve a llamar)
  voz.wav, palabras.json                     la voz final (44,1 kHz mono) y la marca de cada palabra: [{i, texto, ini, fin}]; en un
                                             diálogo, además `quien` la dice (su boca la sigue sola); y `suena: [ini, fin]`, cuándo
                                             suena de verdad, si no es lo mismo (Cartesia alarga la última de cada frase)
  voz.json                                   qué voz (y en un diálogo, `reparto`: la de cada uno y por qué, y sus `avisos`), qué ritmo, cuánto dura
y, si el vídeo ya tiene su `escena/`, una copia de palabras.json dentro (el motor la lee de ahí).

El ritmo se aprieta con `atempo` de ffmpeg (conserva el tono), nunca con el `speed` de Cartesia, que sonic-3.6 casi ignora
(medido en la fábrica de Reels el 22-09-2026). Y las pausas largas se recortan por el centro hasta `--pausa-max`: en un short
cada pausa es un hueco por el que se va el pulgar. Las pausas se miden en el propio audio (no entre las marcas de las
palabras, que Cartesia alarga). El formato de referencia va a 3,7 palabras por segundo, sin pausas de más de un cuarto de
segundo, y ese es el objetivo en los tres idiomas: las voces de la casa dan de 3,1 a 3,5 al natural en un guion entero, y
con las pausas recortadas y un atempo de menos de x1,1 llegan.

**El tope de duración** (el dueño, 19-11-2026: un vídeo nunca llega a 60 s, para poder publicarse en todas partes). Si el
vídeo tiene tope (`duracion_max` en su encargo.json, o `--duracion-max`) y la voz, al ritmo de la casa, se pasa por poco, se
acelera lo justo para caber, hasta un 12 % más (de 3,7 a 4,1 palabras por segundo, lo más rápido de la referencia), con
el mismo `atempo`: estira el tiempo sin tocar el tono, y en una sola pasada desde la voz de Cartesia, no sobre la ya
apretada. Si ni así cabe, **no escribe voz.wav ni palabras.json** y sale con 3 diciendo cuántas palabras sobran: se recorta
el guion y se vuelve a lanzar. La duración del vídeo es la de la voz más 0,35 s de cola (lo mismo que cuenta mezcla.py).

**Quien tiene su manera de hablar** (los muñecos de la casa: Catalejo, Yavoy… `herramientas/munecos.py`) no va al ritmo de la casa: va a su
velocidad, en su tono y con la pausa que hace antes de contestar, que son los mismos en todos sus vídeos. Todo eso se hace aquí, con ffmpeg, sobre lo
que devolvió Cartesia: cambiarlo no vuelve a gastar. Al ritmo de la casa van los demás, y si el vídeo se pasa del tope, se aceleran todos lo mismo.

**Y antes de grabar.** Cada voz corre lo suyo (en la primera prueba de verdad, 28-12-2026, dos voces de diálogo iban a 2,2 palabras
por segundo, y las de la casa pasan de 3), y saberlo después de grabar es pagar dos veces. Lo que ha corrido cada voz se apunta al
grabar (`ritmos.json`, con el catálogo de voces), y antes de llamar a Cartesia se echa la cuenta: si con esas voces el guion no cabe
ni acelerado, **no se graba ni se gasta**, sale con 3 y dice cuántas palabras quitar. De una voz que aún no ha grabado bastante solo se
avisa. `--graba-igual` graba de todas formas.
"""
from __future__ import annotations

import array
import base64
import hashlib
import json
import math
import re
import subprocess
import sys
import urllib.error
import urllib.request
import wave
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from claves import clave  # noqa: E402

MODELO = "sonic-3.6"
ATEMPO_MAX = 1.3        # hasta dónde se aprieta para llegar al ritmo de la casa
ACELERA_MAX = 1.12      # y cuánto más, encima, para que un vídeo que se pasa por poco quepa en su tope (un vídeo de 66 s)
ATEMPO_TOPE = 1.46      # ATEMPO_MAX x ACELERA_MAX: de ahí no pasa nunca
COLA = 0.35             # lo que dura el vídeo después de la última palabra (el mismo de mezcla.py)
NATURAL = 3.1           # palabras por segundo de una voz que no se ha grabado nunca: la más lenta de las de la casa en un guion entero
FIABLE_S = 20           # segundos grabados con una voz para fiarse de su ritmo y no dejar grabar; con menos, solo se avisa
# Cartesia puede decir también cuándo suena cada fonema (`add_phoneme_timestamps`, documentado el 28-12-2026): con ellos la boca sigue el
# sonido, no las letras, y vale igual para cualquier idioma. Su documentación no dice en qué idiomas los da ni si cuestan aparte: apagado
# hasta que el dueño lo pruebe (`voz.py fonemas <acento>`) y lo diga. Sin ellos, los labios salen de las letras (motor/src/boca.js).
FONEMAS = False
import idiomas  # noqa: E402
import formatos  # noqa: E402
import voces as elige  # noqa: E402
from voces import VOCES  # noqa: E402   (las voces de la casa)
API, VERSION = idiomas.API, idiomas.VERSION
# el ritmo de la casa, en los tres idiomas medidos; en los demás la voz va a su ritmo natural (con las pausas recortadas) y solo
# se acelera para caber en el tope
PPS = {k: i["pps"] for k, i in idiomas.IDIOMAS.items()}


# Las expresiones de la casa (plan de trabajo, F2): una por intervención, en la etiqueta del guion (`[LUCÍA · sorpresa]`).
# Cada una dice cómo la pide la voz y qué cara y qué efecto pone el motor a quien habla (sus nombres, los de motor/API.md
# § 14). clave: (emoción de Cartesia, volumen, cara, efecto, fuerte). «Fuerte»: de las que gritan; si todo grita, nada
# sorprende (no más de una cada 8 s).
EMOCIONES = {
    "sorpresa": ("surprised", None, "sorpresa", "exclamacion", True),
    "risa": ("happy", None, "risa", None, True),
    "miedo": ("scared", None, "miedo", "sudor", True),
    "enfado": ("angry", None, "enfado", "enfado", True),
    "grito": ("outraged", 1.4, "grito", "exclamacion", True),
    "triste": ("sad", None, "triste", None, False),
    "duda": ("confused", None, "pensativo", "interrogacion", False),
    "contento": ("happy", None, "contento", None, False),
    "orgullo": ("proud", None, "orgulloso", None, False),
    "nervios": ("anxious", None, "nervioso", "sudor", False),
    "asco": ("disgusted", None, "asco", None, False),
    "susurro": ("calm", 0.65, "sospecha", None, False),
    "calma": ("calm", None, "neutro", None, False),
}
FUERTE_CADA = 8.0          # segundos entre dos expresiones fuertes, como poco
RUIDOS_MAX = 2             # las veces que un muñeco hace su ruido en un vídeo sin que parezca una muletilla
# Lo que no se dice con palabras, dentro de una frase: `¡No me digas! [risa]`. En los idiomas de EMOCION_IDIOMAS va a
# Cartesia como su `[laughter]`; en los demás se quita (no se sabe si la lee en voz alta) y queda la cara.
NO_VERBALES = {"risa": "[laughter]"}
# Dónde hace caso Cartesia a la emoción pedida. Su documentación (27-12-2026): «Emotion tags are supported only for
# English», y la emoción está en beta. En los demás idiomas sonic-3.6 entona según el texto: la expresión se escribe
# («¡¿Qué?!», «Ay…») y aquí solo se cambia el volumen (susurro, grito). `python voz.py emocion <acento>` lo prueba.
EMOCION_IDIOMAS = ("en",)
SEP_EMOCION = re.compile(r"\s*[·|:,]\s*")


def config_de(idioma: str, emocion: str | None) -> dict:
    """El `generation_config` de una intervención con esa emoción en ese idioma ({} si no hay nada que pedir)."""
    e = EMOCIONES.get(emocion or "")
    if not e:
        return {}
    cfg = {}
    if idioma.split("-")[0] in EMOCION_IDIOMAS:
        cfg["emotion"] = e[0]
    if e[1]:
        cfg["volume"] = e[1]
    return cfg


def texto_cartesia(texto: str, idioma: str) -> str:
    """El texto tal como va a Cartesia: los no verbales de la casa, en su forma o fuera."""
    para = idioma.split("-")[0] in EMOCION_IDIOMAS
    for k, v in NO_VERBALES.items():
        texto = re.sub(rf"\s*\[{k}\]\s*", f" {v} " if para else " ", texto, flags=re.I)
    return re.sub(r"\s{2,}", " ", texto).strip()


def _cabeceras() -> dict:
    return {"X-Api-Key": clave("CARTESIA_API_KEY"), "Cartesia-Version": VERSION, "Content-Type": "application/json",
            "User-Agent": "fabrica-shorts/0.1"}


def _pon_fonemas(palabras: list[dict], fonemas: list[list]) -> None:
    """Cada fonema ([símbolo, ini, fin]), en la palabra en la que suena."""
    for f in fonemas:
        k = sum(1 for p in palabras[1:] if p["ini"] <= (f[1] + f[2]) / 2)
        palabras[k].setdefault("fonemas", []).append(f)


def locuta(texto: str, voz_id: str, idioma: str, emocion: str | None = None, config: dict | None = None,
           crudo: bool = False, fonemas: bool | None = None, modelo: str = "") -> tuple[bytes, list[dict]]:
    """El audio (PCM de 16 bits, 44,1 kHz, mono) y las palabras con su tiempo, de una sola llamada. Con `emocion` (una de
    EMOCIONES), lo que Cartesia admite de ella en ese idioma; `config` y `crudo` (el texto tal cual, con sus etiquetas) son
    para la prueba de `voz.py emocion`. `modelo`: el de una voz fija, si no es el de la casa."""
    # los tres idiomas de la casa, como siempre (el idioma y el acento de su voz); los demás, con su `locale` si Cartesia lo
    # admite (si no, el idioma base, y el acento lo pone la voz, que es nativa de él)
    loc = (idiomas.IDIOMAS.get(idioma) or {}).get("locale") if idioma not in VOCES else None
    cfg = config if config is not None else config_de(idioma, emocion)
    cuerpo = {"model_id": modelo or MODELO, "transcript": texto if crudo else texto_cartesia(texto, idioma), "voice": {"mode": "id", "id": voz_id},
              **({"locale": loc} if loc else {"language": idioma.split("-")[0]}), "add_timestamps": True,
              **({"generation_config": cfg} if cfg else {}), **({"add_phoneme_timestamps": True} if (FONEMAS if fonemas is None else fonemas) else {}),
              "output_format": {"container": "raw", "encoding": "pcm_s16le", "sample_rate": 44100}}
    req = urllib.request.Request(API + "/tts/sse", data=json.dumps(cuerpo).encode(), headers=_cabeceras())
    trozos, palabras, sonidos = [], [], []
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            for cruda in r:
                linea = cruda.decode("utf-8", "replace").strip()
                if not linea.startswith("data:"):
                    continue
                dato = linea[5:].strip()
                if not dato or dato == "[DONE]":
                    continue
                try:
                    ev = json.loads(dato)
                except ValueError:
                    continue
                if ev.get("type") == "chunk" and ev.get("data"):
                    trozos.append(base64.b64decode(ev["data"]))
                elif ev.get("type") == "timestamps" and ev.get("word_timestamps"):
                    wt = ev["word_timestamps"]
                    palabras += [{"texto": w, "ini": a, "fin": b} for w, a, b in zip(wt["words"], wt["start"], wt["end"])]
                elif ev.get("type") == "phoneme_timestamps" and ev.get("phoneme_timestamps"):
                    ft = ev["phoneme_timestamps"]
                    sonidos += [[s, a, b] for s, a, b in zip(ft["phonemes"], ft["start"], ft["end"])]
                elif ev.get("type") == "error":
                    sys.exit(f"Cartesia: {ev.get('message') or ev.get('error') or dato[:300]}")
    except urllib.error.HTTPError as e:
        sys.exit(f"Cartesia {e.code}: {e.read()[:300].decode('utf-8', 'replace')}")
    if not trozos or not palabras:
        sys.exit("Cartesia no devolvió audio o no devolvió las marcas de las palabras")
    # una risa ([laughter]) no es una palabra: no lleva subtítulo
    palabras = [p for p in palabras if not re.fullmatch(r"\[[^\]]*\]", str(p["texto"]).strip())] or palabras
    _pon_fonemas(palabras, sonidos)
    return b"".join(trozos), palabras


def _wav(ruta: Path, pcm: bytes, sr: int = 44100) -> None:
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm)


def _ffmpeg(*args: object) -> None:
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *[str(a) for a in args]], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"ffmpeg: {r.stderr[-600:]}")


_hechos: dict[tuple, bytes] = {}         # los trozos ya pasados a su velocidad: para buscar la que cabe en el tope se repite varias veces


def _trozo(pcm: bytes, velocidad: float, tono: float) -> bytes:
    """Un trozo de voz (PCM, 44,1 kHz, mono) a esa velocidad y en ese tono, con la duración exacta: las palabras se colocan con esa cuenta."""
    largo = round(len(pcm) / 2 / velocidad) * 2
    if not any(pcm) or not largo:
        return bytes(largo)
    k = (hashlib.sha1(pcm).digest(), round(velocidad, 4), tono)
    if k not in _hechos:
        r = subprocess.run(["ffmpeg", "-v", "error", "-f", "s16le", "-ar", "44100", "-ac", "1", "-i", "pipe:0", "-af", elige.filtro(velocidad, tono), "-f", "s16le", "-ar", "44100",
                            "-ac", "1", "pipe:1"], input=pcm, capture_output=True)
        if r.returncode:
            sys.exit(f"ffmpeg: {r.stderr.decode('utf-8', 'replace')[-600:]}")
        _hechos[k] = r.stdout[:largo] + bytes(max(0, largo - len(r.stdout)))
    return _hechos[k]


def _cada_uno_a_lo_suyo(cruda: Path, salida: Path, factor: float, suyos: list[tuple[float, float, dict]], mas: float):
    """La voz cruda, con cada trozo a su ritmo: los `suyos` [(ini, fin, su manera de hablar)], a su velocidad (por `mas`, si hay que correr para caber), en
    su tono y tras su pausa; lo demás, a `factor`. Deja el resultado en `salida` y devuelve cómo pasa un instante de la cruda a él, y las pausas que son
    de alguien: [(cuándo empieza a hablar, cuántos segundos de más calla antes)]."""
    with wave.open(str(cruda), "rb") as w:
        sr, pcm = w.getframerate(), w.readframes(w.getnframes())
    n, trozos, previo = len(pcm) // 2, [], 0
    for ini, fin, m in sorted(suyos, key=lambda x: x[0]):
        a, b = max(previo, round(ini * sr)), min(n, round(fin * sr))
        trozos += [(previo, a, factor, 0.0, 0.0), (a, b, m.get("velocidad", 1.0) * mas, m.get("tono", 0.0), m.get("espera", 0.0))]
        previo = max(previo, b)
    trozos = [t for t in [*trozos, (previo, n, factor, 0.0, 0.0)] if t[1] > t[0]]
    with ThreadPoolExecutor(6) as varios:
        hechos = list(varios.map(lambda t: _trozo(pcm[t[0] * 2:t[1] * 2], t[2], t[3]), trozos))
    fuera, mapa, pausas = bytearray(), [], []
    for (a, _, velocidad, _, espera), h in zip(trozos, hechos):
        if espera and fuera:                             # no al principio: el vídeo empieza en su primera palabra
            fuera += bytes(round(espera * sr) * 2)
            pausas.append((len(fuera) / 2 / sr, espera))
        mapa.append((a / sr, len(fuera) / 2 / sr, velocidad))
        fuera += h
    _wav(salida, bytes(fuera), sr)

    def en(x: float) -> float:
        ini, sale, velocidad = next((m for m in reversed(mapa) if x >= m[0] - 1e-6), mapa[0])
        return sale + (x - ini) / velocidad
    return en, pausas


def aprieta(cruda: Path, palabras: list[dict], salida: Path, factor: float, pausa_max: float | None,
            suyos: list[tuple[float, float, dict]] | None = None, mas: float = 1.0) -> list[dict]:
    """La voz a `factor` de velocidad y con las pausas recortadas; devuelve las palabras con sus tiempos nuevos. `suyos`: los trozos de quien habla a su
    manera (`_cada_uno_a_lo_suyo`), que solo corren `mas` de lo suyo."""
    en, propias = (lambda x: x / factor), []
    if suyos:
        en, propias = _cada_uno_a_lo_suyo(cruda, salida, factor, suyos, mas)
    else:
        _ffmpeg("-i", cruda, "-af", f"atempo={factor:.4f}", "-ar", 44100, "-ac", 1, "-c:a", "pcm_s16le", salida)
    pal = [{**p, "ini": en(p["ini"]), "fin": en(p["fin"]), "fonemas": [[s, en(a), en(b)] for s, a, b in p.get("fonemas") or []]} for p in palabras]
    if pausa_max is not None:
        with wave.open(str(salida), "rb") as w:
            sr = w.getframerate()
            muestras = array.array("h", w.readframes(w.getnframes()))
        # Los silencios se miden EN EL AUDIO, no entre las marcas de las palabras: el «fin» que da Cartesia se alarga más allá
        # del sonido, y con las marcas las pausas reales quedaban más largas que lo pedido (lo midió con silencedetect el
        # agente del primer vídeo en español, 19-11-2026). Silencio: por debajo de -34 dB del pico, en tramos de 10 ms.
        paso = max(1, sr // 100)
        niveles = []
        for k in range(0, len(muestras), paso):
            tramo = muestras[k:k + paso]
            niveles.append(max(max(tramo), -min(tramo)) if len(tramo) else 0)
        umbral = (max(niveles) or 1) * 0.025            # -32 dB bajo el pico: silencio y respiración floja
        cortes = []                                     # (desde_s, cuanto_s), en el tiempo de antes del recorte
        k, n = 0, len(niveles)
        while k < n:
            if niveles[k] >= umbral:
                k += 1
                continue
            j = k
            while j < n and niveles[j] < umbral:
                j += 1
            a, b = k * paso / sr, j * paso / sr
            deja = pausa_max + sum(e for t, e in propias if a - 0.02 <= t <= b + 0.02)      # y la que alguien hace siempre antes de contestar
            if k == 0:                                  # antes de la primera palabra: la voz empieza en el fotograma 1
                if b > 0.05:
                    cortes.append((0.0, b - 0.03))
            elif j >= n:                                # después de la última: el vídeo acaba en su última palabra
                if b - a > 0.2:
                    cortes.append((a + 0.15, b - a - 0.15))
            elif b - a > deja + 0.02:                   # del centro: la respiración de los dos lados se queda
                cortes.append((a + deja / 2, b - a - deja))
            k = j
        fuera, previo = array.array("h"), 0
        rampa = int(sr * 0.004)                         # 4 ms de fundido a cada lado de un corte: sin chasquido
        for desde, quita in cortes:
            i0, i1 = int(desde * sr), int((desde + quita) * sr)
            trozo = muestras[previo:i0]
            for r in range(min(rampa, len(trozo))):
                trozo[-1 - r] = int(trozo[-1 - r] * r / rampa)
            fuera.extend(trozo)
            for r in range(min(rampa, len(muestras) - i1)):
                muestras[i1 + r] = int(muestras[i1 + r] * r / rampa)
            previo = i1
        fuera.extend(muestras[previo:])
        _wav(salida, fuera.tobytes(), sr)

        def nuevo(x: float) -> float:                   # un instante, sin lo cortado antes de él (y al borde, si cae dentro)
            t = x
            for d, q in cortes:
                if x >= d + q:
                    t -= q
                elif x > d:
                    t -= x - d
            return max(0.0, t)
        for p in pal:
            p["ini"], p["fin"] = nuevo(p["ini"]), nuevo(p["fin"])
            p["fin"] = max(p["fin"], p["ini"])
            p["fonemas"] = [[s, nuevo(a), nuevo(b)] for s, a, b in p["fonemas"]]
    _reparte(pal)
    return [{"i": i, "texto": p["texto"], "ini": round(p["ini"], 3), "fin": round(p["fin"], 3),
             **({"fonemas": [[s, round(a, 3), round(b, 3)] for s, a, b in p["fonemas"]]} if p["fonemas"] else {})} for i, p in enumerate(pal)]


def pon_suena(wav: Path, palabras: list[dict]) -> None:
    """`suena`: de cuándo a cuándo suena de verdad cada palabra, medido en la voz, cuando no es de su `ini` a su `fin`. Cartesia alarga la
    última de una frase hasta que empieza la siguiente, y con sus marcas la boca seguiría hablando en silencio."""
    with wave.open(str(wav), "rb") as w:
        sr, muestras = w.getframerate(), array.array("h", w.readframes(w.getnframes()))
    paso = max(1, sr // 100)
    niveles = [max(max(t), -min(t)) for t in (muestras[k:k + paso] for k in range(0, len(muestras), paso))]
    umbral = (max(niveles, default=0) or 1) * 0.025                       # el mismo silencio que al recortar las pausas
    for p in palabras:
        ini, fin = a, b = p["ini"], p["fin"]
        k, n = round(ini * 100), min(len(niveles), round(fin * 100))
        while k < n:
            j = k
            while j < n and niveles[j] < umbral:
                j += 1
            x, y = k / 100, j / 100
            if x - ini < 0.02 and y - x >= 0.12:                          # callada al empezar: más de lo que se cierran los labios en una «p»
                a = y - 0.04
            elif y - x >= 0.2 or (y - x >= 0.06 and fin - y <= 0.05):     # y al acabar: lo que quede (el arranque de la siguiente) ya no es suyo
                b = x
                break
            k = j + 1
        if (a, b) != (ini, fin) and b - a > 0.05:
            p["suena"] = [round(a, 3), round(b, 3)]


def _reparte(pal: list[dict]) -> None:
    """Cartesia devuelve muchas palabras cortas («the», «a», «en») con duración cero, pegadas al arranque de la siguiente
    («the» 2,454-2,454; «whole» 2,454-2,680). Aquí cada grupo así se reparte su tramo según las letras de cada palabra, para
    que todas tengan su hueco: un subtítulo de duración cero no se vería nunca."""
    i = 0
    while i < len(pal):
        j = i
        while j + 1 < len(pal) and pal[j]["fin"] - pal[j]["ini"] < 0.005 and abs(pal[j + 1]["ini"] - pal[j]["ini"]) < 0.005:
            j += 1
        if j > i:
            ini, fin = pal[i]["ini"], pal[j]["fin"]
            pesos = [len(re.sub(r"\W", "", p["texto"])) + 1.5 for p in pal[i:j + 1]]
            t = ini
            for p, w in zip(pal[i:j + 1], pesos):
                p["ini"] = t
                t += (fin - ini) * w / sum(pesos)
                p["fin"] = t
        i = j + 1


def _pps(palabras: list[dict]) -> float:
    return len(palabras) / max(0.1, palabras[-1]["fin"] - palabras[0]["ini"])


def _letras(texto: str) -> int:
    """Lo que hay que decir, en letras y cifras: vale igual para los idiomas que no separan las palabras."""
    return sum(c.isalnum() for c in re.sub(r"\[[^\]]*\]", "", texto))


def _ritmos() -> dict[str, list[float]]:
    """Lo que ha corrido cada voz en lo ya grabado: {"<id> <idioma>": [letras, segundos]}, sin apretar y con las pausas recortadas."""
    try:
        return json.loads((idiomas.CACHE / "ritmos.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def aprende_ritmo(idioma: str, dichos: list[tuple[str, str, float]]) -> None:
    """Apunta lo que se acaba de grabar: [(id de la voz, texto, segundos)]."""
    r = _ritmos()
    for voz_id, texto, s in dichos:
        if s > 0.5:
            k = f"{voz_id} {idioma.split('-')[0]}"
            a, b = r.get(k) or (0, 0)
            r[k] = [a + _letras(texto), round(b + s, 2)]
    idiomas.CACHE.mkdir(parents=True, exist_ok=True)
    tmp = idiomas.CACHE / "ritmos.json.tmp"
    tmp.write_text(json.dumps(r), encoding="utf-8")
    tmp.replace(idiomas.CACHE / "ritmos.json")


def calcula(idioma: str, dichos: list[tuple[str, str]], objetivo: float, maneras: list[dict | None] | None = None, ruidos: float = 0.0) -> dict | None:
    """Lo que durará la voz de un guion, [(id de la voz, texto)], antes de grabarla: `casa`, los segundos al ritmo de la casa, y
    `minimo`, acelerada hasta donde se deja; `sabido`, si sale de lo medido con esas voces. None: no se sabe (una voz nueva en un
    idioma sin ritmo de la casa). `maneras`: la de cada uno, si va a su velocidad y no a la de la casa. `ruidos`: los segundos de los que no dice la voz."""
    r, segundos, sabido, palabras, propios, calla, de_casa = _ritmos(), 0.0, True, 0, 0.0, 0.0, 0
    for (voz_id, texto), m in zip(dichos, maneras or [None] * len(dichos)):
        letras, n = _letras(texto), len(texto_cartesia(texto, idioma).split())
        a, b = r.get(f"{voz_id} {idioma.split('-')[0]}") or (0, 0)
        if not b and not PPS.get(idioma):
            return None
        s = letras * b / a if a and b else n / NATURAL
        if m:
            propios, calla = propios + s / m.get("velocidad", 1.0), calla + m.get("espera", 0.0)
        else:
            segundos, de_casa = segundos + s, de_casa + n
        sabido, palabras = sabido and b >= FIABLE_S, palabras + n
    natural = palabras / max(0.1, segundos + propios)
    casa = min(ATEMPO_MAX, max(1.0, objetivo / (de_casa / max(0.1, segundos)))) if de_casa else 1.0
    huecos = (len(dichos) - 1) * HUECO_TURNO + calla + ruidos
    return {"palabras": palabras, "natural": natural, "sabido": sabido, "casa": segundos / casa + propios + huecos,
            "minimo": segundos / min(ATEMPO_TOPE, casa * ACELERA_MAX) + propios / ACELERA_MAX + huecos}


def _arg(nombre: str, defecto: str | None = None) -> str | None:
    return sys.argv[sys.argv.index(nombre) + 1] if nombre in sys.argv else defecto


def _tope(video: Path) -> float | None:
    """El tope de duración del vídeo, en segundos: --duracion-max o el `duracion_max` de su encargo.json. Sin él (o con 0),
    no hay tope: los vídeos anteriores a la regla siguen saliendo como salían."""
    dado = _arg("--duracion-max")
    if dado is None and (video / "encargo.json").is_file():
        dado = json.loads((video / "encargo.json").read_text(encoding="utf-8")).get("duracion_max")
    return float(dado) if dado and float(dado) > 0 else None


def _voz_de(idioma: str, pedida: str | None) -> tuple[str, str]:
    """(nombre, id) de la voz pedida (una de la casa, una del catálogo o un id); sin pedir ninguna, el narrador de la casa."""
    if pedida:
        x = elige.busca(idioma, pedida)
        return x["nombre"], x["id"]
    return next(iter((VOCES.get(idioma) or idiomas.voces_de(idioma) or VOCES["en"]).items()))


# ------------------------------------------------------------------------------------------------ varios personajes

ETIQUETA = re.compile(r"^\s*\[([^\[\]]{1,40})\]\s*(.*)$")
HUECO_TURNO = 0.15          # segundos de silencio entre dos intervenciones (las pausas largas se recortan después, como siempre)
HUECO_RUIDO = 0.07          # y entre el ruido que hace alguien y lo que dice: es la misma intervención


def _etiqueta(linea: str) -> tuple[str, str | None, str] | None:
    """(personaje, emoción o None, texto) de una línea que empieza por `[PERSONAJE]` o `[PERSONAJE · emoción]`; None si no
    empieza por una etiqueta de personaje (sin etiqueta, o con un no verbal como `[risa]`, que va dentro de la frase)."""
    m = ETIQUETA.match(linea)
    if not m:
        return None
    partes = [x for x in SEP_EMOCION.split(m.group(1).strip()) if x]
    if not partes or (len(partes) == 1 and partes[0].lower() in NO_VERBALES):
        return None
    quien = elige.clave(partes[0])                    # «LUCÍA» y «Lucia» son `lucia`
    emocion = formatos.clave_personaje(partes[1]).lower() if len(partes) > 1 else None
    return quien, emocion or None, m.group(2).strip()


def turnos_de(guion: str) -> list[dict]:
    """Las intervenciones de un guion con `[PERSONAJE] texto` o `[PERSONAJE · emoción] texto`: [{personaje, emocion, texto}].
    Sin ninguna etiqueta, [] (una sola voz). Una línea sin etiqueta sigue con el último que habló, con su misma emoción (o con
    `narrador`, si va antes de todas). Dos líneas seguidas del mismo personaje se juntan si llevan la misma emoción: cada
    emoción se pide aparte, como recomienda Cartesia."""
    lineas = [x.strip() for x in guion.splitlines() if x.strip()]
    if not any(_etiqueta(x) for x in lineas):
        return []
    turnos, quien, emocion = [], "narrador", None
    for x in lineas:
        e = _etiqueta(x)
        if e:
            quien, emocion, x = e
        if not x:
            continue
        if turnos and turnos[-1]["personaje"] == quien and turnos[-1]["emocion"] == emocion:
            turnos[-1]["texto"] += " " + x
        else:
            turnos.append({"personaje": quien, "emocion": emocion, "texto": x})
    return turnos


def avisos_emociones(turnos: list[dict], final: list[dict]) -> list[str]:
    """Lo que no cuadra en las expresiones del guion: una que la casa no conoce y dos fuertes demasiado juntas."""
    avisos = [f"«{t['emocion']}» no es una expresión de la casa ({', '.join(EMOCIONES)}): se graba sin ella"
              for t in turnos if t.get("emocion") and t["emocion"] not in EMOCIONES]
    fuertes = [final[t["desde"]]["ini"] for t in turnos if EMOCIONES.get(t.get("emocion") or "", (0, 0, 0, 0, False))[4]
               and t.get("desde") is not None and t["desde"] < len(final)]
    for a, b in zip(fuertes, fuertes[1:]):
        if b - a < FUERTE_CADA:
            avisos.append(f"dos expresiones fuertes a {b - a:.1f} s (en {a:.1f} y {b:.1f} s): lo bueno es una cada {FUERTE_CADA:g} s o más")
    return avisos


def _pares(valor: str | None) -> dict[str, str]:
    """`rey=laura,reina=ramon` -> {'rey': 'laura', 'reina': 'ramon'}"""
    salida = {}
    for par in (valor or "").split(","):
        if "=" in par:
            k, v = par.split("=", 1)
            if k.strip() and v.strip():
                salida[elige.clave(k)] = v.strip()
    return salida


def _encargo(video: Path) -> dict:
    f = video / "encargo.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


def reparto_del_encargo(video: Path) -> dict:
    """Lo que el encargo dice de quién habla (formatos.voces_de): {modo, pedidas {personaje: voz}, grupo [voces sin nombre, en
    orden], esperadas [(quién, su voz o «», su etiqueta o «»)]: lo que tiene que sonar}. Un encargo de narrador (o de antes): modo
    «narrador»."""
    v = formatos.voces_de(_encargo(video))
    salida = {"modo": v["modo"], "pedidas": {}, "grupo": [], "esperadas": []}
    # con narrador, un guion con etiquetas (para marcar sus expresiones, `[NARRADOR · duda]`) lleva su voz, la del encargo
    if v.get("narrador"):
        salida["pedidas"]["narrador"] = v["narrador"]
    if v["modo"] == "dialogo_narrador":
        salida["esperadas"].append(("el narrador", v.get("narrador") or "", "narrador"))
    for x in v.get("reparto") or []:
        p, voz = elige.clave(x.get("personaje")), x.get("voz") or ""
        if p and voz:
            salida["pedidas"][p] = voz
        elif voz:
            salida["grupo"].append(voz)
        if v["modo"] != "narrador" and (p or voz):
            salida["esperadas"].append((x["personaje"] if p else f"un personaje con la voz {voz}", voz, p))
    return salida


# Un diálogo se actúa, no se narra (el dueño, 30-12-2026: salía la historia contada, repartida entre dos voces). Lo que se puede contar sin entender el
# texto, en cualquier idioma: cuánto habla cada uno sin que nadie le conteste. En una escena de 200 palabras hay de 14 a 25 intervenciones.
TIRADA_MAX, MEDIA_MAX, ESCENA_MIN = 40, 22, 80      # palabras seguidas de uno; de media por intervención; y desde cuántas se mira


def narrado(turnos: list[dict]) -> list[str]:
    """Por qué este diálogo no es una escena, sino una narración repartida; [] si no lo parece."""
    tiradas: list[list] = []
    for t in turnos:                                  # dos líneas seguidas del mismo, aunque cambie de expresión, son una tirada
        n = len(t["texto"].split())
        if tiradas and tiradas[-1][0] == t["personaje"]:
            tiradas[-1][1] += n
        else:
            tiradas.append([t["personaje"], n])
    total = sum(n for _, n in tiradas)
    if total < ESCENA_MIN:
        return []
    que = [f"{p} suelta {n} palabras seguidas sin que nadie le conteste (como mucho, {TIRADA_MAX})" for p, n in tiradas if n > TIRADA_MAX]
    if total / len(tiradas) > MEDIA_MAX:
        que.append(f"son {len(tiradas)} intervenciones para {total} palabras, y eso es narrar por turnos: hacen falta {math.ceil(total / MEDIA_MAX)} o más, cortas")
    return que


def comprueba_reparto(modo: str, esperadas: list[tuple[str, str, str]], turnos: list[dict], voces: dict[str, tuple[str, str]],
                      idioma: str, sobran=(), a_mano: bool = False) -> tuple[list[str], list[str]]:
    """(lo que falta, avisos). Falta: alguien del reparto que no habla, una voz que nadie dice (menos las `sobran`, que no pueden
    sonar: voces.reparte), un diálogo de uno solo o uno narrado (`narrado`; si lo ha escrito una persona, `a_mano`, solo se avisa). Avisos: un personaje que habla una sola vez y un narrador que se come el
    diálogo (más de 6 de cada 10 palabras). Antes de llamar a Cartesia: no se gasta en un guion que no vale."""
    if modo == "narrador":
        return [], []
    if not turnos:
        return ["el guion no lleva etiquetas [PERSONAJE] al principio de las líneas"], []
    suenan = {i for p, (_, i) in voces.items()}
    falta = [f"no habla {quien}" + (f" (voz «{voz}»)" if voz else "") for quien, voz, p in esperadas
             if (p and p not in voces) or (voz and voz not in sobran and _voz_de(idioma, voz)[1] not in suenan)]
    if not falta and len([p for p in voces if p != "narrador"]) < (2 if modo == "dialogo" else 1):
        falta = ["un diálogo necesita al menos dos personajes que hablen" if modo == "dialogo" else "solo habla el narrador, y el encargo pide personajes que hablen"]
    avisos = []
    if modo == "dialogo" and not falta:
        (avisos if a_mano else falta).extend(narrado(turnos))
    veces: dict[str, int] = {}
    palabras: dict[str, int] = {}
    for t in turnos:
        veces[t["personaje"]] = veces.get(t["personaje"], 0) + 1
        palabras[t["personaje"]] = palabras.get(t["personaje"], 0) + len(t["texto"].split())
    avisos += [f"{p} habla una sola vez (lo bueno es dos o más)" for p, n in veces.items() if n < 2 and p != "narrador"]
    total = sum(palabras.values()) or 1
    if modo == "dialogo_narrador" and palabras.get("narrador", 0) / total > 0.6:
        avisos.append(f"el narrador dice el {palabras['narrador'] / total:.0%} de las palabras (lo bueno es 6 de cada 10 o menos)")
    if modo == "dialogo" and "narrador" in veces:
        avisos.append("hay líneas de [NARRADOR] y el encargo pide un diálogo sin narrador")
    return falta, avisos


def asigna_voces(idioma: str, personajes: list[str], pedidas: dict[str, str], previas: dict[str, str],
                 grupo: list[str] | None = None, quien: dict[str, dict] | None = None) -> dict[str, tuple[str, str]]:
    """{personaje: (nombre, id)}, como lo decide voces.reparte: manda lo que se pide (`--voces personaje=voz` y la lista de `--voz
    a,b,c`), luego la suya, la de la vez anterior y una automática. Sin saber quién es cada uno (`quien`), a quien no tiene voz le toca
    una provisional de la casa: main() no graba con ella."""
    return {p: (x["voz"], x["id"]) for p, x in elige.reparte(idioma, personajes, quien, pedidas, previas, grupo)["voces"].items()}


def _hecho(turno: dict, n: int, voz_id: str, idioma: str, carpeta: Path, modelo: str = "") -> tuple[str, dict | None]:
    """La clave de una intervención (lo que se le pide a Cartesia) y su ficha, si ya está grabada así."""
    # la emoción cuenta solo si cambia lo que se pide (así, una intervención de antes sin emoción no se vuelve a pedir)
    cfg = {**config_de(idioma, turno.get("emocion")), **({"modelo": modelo} if modelo and modelo != MODELO else {})}
    clave = hashlib.sha1(f"{idioma}|{voz_id}|{texto_cartesia(turno['texto'], idioma)}{'|' + json.dumps(cfg, sort_keys=True) if cfg else ''}"
                         .encode("utf-8")).hexdigest()
    wav, ficha = carpeta / f"{n:02d}.wav", carpeta / f"{n:02d}.json"
    hecho = json.loads(ficha.read_text(encoding="utf-8")) if ficha.is_file() and wav.is_file() else {}
    return clave, hecho if hecho.get("clave") == clave else None


def parte(turnos: list[dict], ruidos: dict[str, list[dict]]) -> list[dict]:
    """Las intervenciones, partidas donde un muñeco hace su ruido ({personaje: los de su ficha}): cada trozo se graba, o suena, aparte. Las demás, tal cual."""
    partes = []
    for t in turnos:
        trozos = elige.por_ruidos(t["texto"], ruidos.get(t["personaje"]))
        partes += [t] if len(trozos) == 1 and not trozos[0][1] else [{**t, "texto": x, "sigue": k > 0, **({"ruido": r} if r else {})} for k, (x, r) in enumerate(trozos)]
    return partes


def junta(turnos: list[dict], partes: list[dict]) -> None:
    """A cada intervención partida, de qué palabra a qué palabra va: para lo demás sigue siendo una."""
    quedan = iter(turnos)
    for p in partes:
        if not p.get("sigue"):
            t = next(quedan)
            t["desde"] = p["desde"]
        t["hasta"] = p["hasta"]


def avisos_ruidos(partes: list[dict]) -> list[str]:
    """Quién hace su ruido a cada paso: es para cuando la escena lo pide (el dueño, 31-12-2026). Avisa, y graba."""
    veces = Counter(t["personaje"] for antes, t in zip([{}, *partes], partes) if t.get("ruido") and not (antes.get("ruido") and t.get("sigue")))      # «¡Guau, guau!» es una
    return [f"{p} hace su ruido {n} veces: no es una muletilla, va solo donde la escena lo pide" for p, n in veces.items() if n > RUIDOS_MAX]


def _fuerza(pcm: bytes) -> float:
    """Lo fuerte que suena un trozo mientras suena (las pausas no cuentan)."""
    x = array.array("h", pcm)
    e = [sum(v * v for v in x[k:k + 882:4]) / 221 for k in range(0, len(x) - 881, 882)]
    alto = [v for v in e if v > max(e) * 0.01]
    return math.sqrt(sum(alto) / len(alto)) if alto else 0.0


def _suena(ruido: dict, palabra: str, fuerza: float) -> tuple[bytes, list[dict]]:
    """Un ruido, como si lo hubiera dicho la voz: su audio, `db` por debajo de la `fuerza` de quien lo hace, y su palabra con la boca a tiempo."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(elige.RUIDOS / ruido["suena"]), "-ac", "1", "-ar", "44100", "-f", "s16le", "pipe:1"], capture_output=True, stdin=subprocess.DEVNULL)
    if r.returncode or not r.stdout:
        sys.exit(f"ffmpeg no pudo con {ruido['suena']}: {r.stderr.decode('utf-8', 'replace')[-300:]}")
    x = array.array("h", r.stdout)
    sube = fuerza * 10 ** (ruido.get("db", 0) / 20) / (_fuerza(r.stdout) or 1) if fuerza else 1.0
    sube = min(sube, 31000 / max(1, max(x), -min(x)))
    dura = len(x) / 44100
    return array.array("h", (round(v * sube) for v in x)).tobytes(), [{"texto": palabra, "ini": 0.0, "fin": dura, "fonemas": [[s, a, min(b, dura)] for s, a, b in ruido.get("boca") or []]}]


def ensambla(turnos: list[dict], voces: dict[str, tuple[str, str]], idioma: str, dvoz: Path, rehacer: bool,
             acentos: dict[str, str] | None = None, modelos: dict[str, str] | None = None) -> tuple[bytes, list[dict], int]:
    """Una llamada a Cartesia por intervención (la que no cambió sale de voz/turnos/), todas unidas; lo que es un ruido (`parte`) no se pide. `acentos`: el de quien no habla con el del vídeo;
    `modelos`: el de quien tiene su voz fija. Devuelve el audio, las palabras con su tiempo (y en `turnos`, de qué palabra a qué palabra va cada una,
    `desde` y `hasta`, y su trozo del audio, `crudo`) y cuántas llamadas hizo."""
    carpeta = dvoz / "turnos"
    carpeta.mkdir(exist_ok=True)
    hueco = bytes(int(44100 * HUECO_TURNO) * 2)
    pcm_total, palabras, t0, llamadas, grabado = b"", [], 0.0, 0, []
    for n, t in enumerate(turnos):
        if t.get("ruido"):
            grabado.append((b"", []))
            continue
        _, voz_id = voces[t["personaje"]]
        wav, ficha = carpeta / f"{n:02d}.wav", carpeta / f"{n:02d}.json"
        suyo, modelo = (acentos or {}).get(t["personaje"], idioma), (modelos or {}).get(t["personaje"], "")
        clave, hecho = _hecho(t, n, voz_id, suyo, carpeta, modelo)
        if rehacer or not hecho:
            pcm, pal = locuta(t["texto"], voz_id, suyo, t.get("emocion"), **({"modelo": modelo} if modelo and modelo != MODELO else {}))
            _wav(wav, pcm)
            ficha.write_text(json.dumps({"clave": clave, "palabras": pal}, ensure_ascii=False), encoding="utf-8")
            llamadas += 1
        else:
            pal = hecho["palabras"]
        with wave.open(str(wav), "rb") as w:
            pcm = w.readframes(w.getnframes())
        grabado.append((pcm, pal))
    for n, (t, (pcm, pal)) in enumerate(zip(turnos, grabado)):
        if t.get("ruido"):                            # tan fuerte como habla quien lo hace; si no dice nada más, como los demás
            suyo = b"".join(x for y, (x, _) in zip(turnos, grabado) if y["personaje"] == t["personaje"])
            pcm, pal = _suena(t["ruido"], t["texto"], _fuerza(suyo or b"".join(x for x, _ in grabado)))
        if n:
            pcm_total += bytes(int(44100 * HUECO_RUIDO) * 2) if t.get("sigue") else hueco
            t0 += HUECO_RUIDO if t.get("sigue") else HUECO_TURNO
        t["desde"] = len(palabras)
        palabras += [{**p, "ini": p["ini"] + t0, "fin": p["fin"] + t0, **({"fonemas": [[s, a + t0, b + t0] for s, a, b in p["fonemas"]]} if p.get("fonemas") else {})}
                     for p in pal]
        t["hasta"] = len(palabras) - 1
        pcm_total += pcm
        t["crudo"] = [t0, t0 + len(pcm) / 2 / 44100]
        t0 += len(pcm) / 2 / 44100
    for viejo in carpeta.glob("*"):                 # intervenciones de un guion anterior que ya no existen
        if viejo.stem.isdigit() and int(viejo.stem) >= len(turnos):
            viejo.unlink()
    return pcm_total, palabras, llamadas


def escribe_turnos(dvoz: Path, turnos: list[dict], voces: dict[str, tuple[str, str]], final: list[dict],
                   reparto: dict[str, dict] | None = None) -> dict[str, list]:
    """voz/turnos.json: quién dice qué y en qué palabras (`habla`, listo para pegar en `actores` del plano). Con `reparto`
    (voces.reparte), también por qué lleva cada uno su voz."""
    porque = lambda p: {k: v for k, v in ((reparto or {}).get(p) or {}).items() if k in ("genero", "por", "motivo") and v}      # noqa: E731
    habla: dict[str, list] = {}
    for t in turnos:
        t.pop("crudo", None)                          # de trabajo: dónde estaba en lo que devolvió Cartesia
        t["ini"], t["fin"] = final[t["desde"]]["ini"], final[t["hasta"]]["fin"]
        t["habla"] = [f"p{t['desde']}", f"p{t['hasta']}f"]
        habla.setdefault(t["personaje"], []).append(t["habla"])
    # las expresiones, listas para el plano: en `t`, la cara (y el efecto) de quien habla, desde su primera palabra
    emociones = [{"personaje": t["personaje"], "emocion": t["emocion"], "t": f"p{t['desde']}", "hasta": f"p{t['hasta']}f",
                  "cara": EMOCIONES[t["emocion"]][2], "efecto": EMOCIONES[t["emocion"]][3]}
                 for t in turnos if t.get("emocion") in EMOCIONES]
    datos = {"personajes": {p: {"voz": voces[p][0], "voz_id": voces[p][1], **porque(p), "habla": h} for p, h in habla.items()},
             "turnos": turnos, **({"emociones": emociones} if emociones else {})}
    (dvoz / "turnos.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return habla


def catalogo(idioma: str, palabra: str = "", genero: str = "", cuantas: int = 15, actualizar: bool = False) -> None:
    """Las voces del catálogo de Cartesia de un idioma o acento, las que mejor sirven para dialogar primero."""
    voces = idiomas.buscar(idioma, genero, palabra, actualizar)
    if not voces:
        print(f"Ninguna voz de {idioma}" + (" con esos filtros" if genero or palabra else "") +
              " (sin clave o sin red solo hay el catálogo guardado: --actualizar lo vuelve a pedir).")
        return
    for v in voces[:cuantas]:
        nativa = "nativa" if idiomas._del_acento(v, idioma) == 2 else "admite el acento"
        sexo = {"feminine": "F", "masculine": "M", "gender_neutral": "N"}.get(v.get("gender"), "?")
        ficha = (v.get("tagline") or v.get("description") or "")[:110]
        print(f"{v['id']}  {sexo}  {v.get('name')} ({nativa}, {idiomas.puntua(v, idioma):+d}): {ficha}")
    if len(voces) > cuantas:
        print(f"... y {len(voces) - cuantas} más (--cuantas {len(voces)} para verlas todas)")


FRASES_PRUEBA = {"es": "¿En serio has vendido la casa para comprar un barco? No me lo puedo creer.",
                  "en": "You really sold the house to buy a boat? I can't believe it."}


def prueba_emocion(idioma: str, voz: str | None, frase: str | None) -> None:
    """La misma frase sin emoción y con cada una de las principales, pedidas a Cartesia de dos formas (generation_config y
    la etiqueta <emotion/>), y con su risa: para oír en qué idiomas hace caso. Deja los .wav y lo que costó en
    pruebas/emocion-<acento>/ (fuera del repositorio). Gasta unos 1.000 caracteres."""
    nombre, voz_id = _voz_de(idioma, voz)
    frase = frase or FRASES_PRUEBA.get(idioma.split("-")[0]) or FRASES_PRUEBA["en"]
    carpeta = Path(__file__).resolve().parents[1] / "pruebas" / f"emocion-{idioma}"
    carpeta.mkdir(parents=True, exist_ok=True)
    tomas = [("0-neutra", frase, {})]
    for e in ("surprised", "angry", "sad", "scared", "happy"):
        tomas.append((f"1-config-{e}", frase, {"emotion": e}))
        tomas.append((f"2-etiqueta-{e}", f'<emotion value="{e}"/>{frase}', {}))
    tomas += [("3-risa", f"{frase} [laughter]", {}), ("4-susurro", frase, {"volume": 0.65}), ("4-grito", frase, {"volume": 1.4})]
    informe, caracteres = [], 0
    for clave_t, texto, cfg in tomas:
        pcm, pal = locuta(texto, voz_id, idioma, config=cfg, crudo=True)
        _wav(carpeta / f"{clave_t}.wav", pcm)
        caracteres += len(texto)
        informe.append({"toma": clave_t, "texto": texto, "config": cfg, "dura": round(len(pcm) / 2 / 44100, 2),
                        "palabras": [p["texto"] for p in pal]})
        print(f"  {clave_t:24} {len(pcm) / 2 / 44100:5.2f} s")
    (carpeta / "informe.json").write_text(json.dumps({"idioma": idioma, "voz": nombre, "modelo": MODELO, "caracteres": caracteres,
                                                      "tomas": informe}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(tomas)} tomas con la voz {nombre} en {carpeta} · {caracteres} caracteres de Cartesia.\n"
          "Escúchalas comparando cada una con 0-neutra: si las de 1-config suenan distintas en este idioma, añádelo a "
          "EMOCION_IDIOMAS en herramientas/voz.py. Si 3-risa lee «laughter» en voz alta, la risa no vale en este idioma.")


def prueba_fonemas(idioma: str, voz: str | None, frase: str | None) -> None:
    """Una frase, pedida con el tiempo de cada fonema: si Cartesia los da en ese idioma, y cuánto se parece la boca que sale de ellos a la que
    sale de las letras. Deja el audio y los fonemas en pruebas/fonemas-<acento>/ (fuera del repositorio)."""
    import labios
    nombre, voz_id = _voz_de(idioma, voz)
    frase = frase or FRASES_PRUEBA.get(idioma.split("-")[0]) or FRASES_PRUEBA["en"]
    pcm, pal = locuta(frase, voz_id, idioma, fonemas=True)
    carpeta = Path(__file__).resolve().parents[1] / "pruebas" / f"fonemas-{idioma}"
    carpeta.mkdir(parents=True, exist_ok=True)
    _wav(carpeta / "frase.wav", pcm)
    (carpeta / "palabras.json").write_text(json.dumps(pal, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    con = [p for p in pal if p.get("fonemas")]
    print(f"voz {nombre} · {len(frase)} caracteres de Cartesia · {carpeta}")
    if not con:
        print("Cartesia no ha devuelto fonemas en este idioma: los labios seguirán las letras, como hasta ahora.")
        return
    for p in pal:
        print(f"  {p['texto']:16} {p['ini']:6.2f} s   {' '.join(f[0] for f in p.get('fonemas') or [])}")
    print(f"fonemas en {len(con)} de {len(pal)} palabras; la boca de las letras se parece a la suya un {labios.parecido(pal, idioma) * 100:.0f} %.\n"
          "Si los da en los idiomas de tus vídeos, pon FONEMAS = True en herramientas/voz.py. Mira en la cuenta de Cartesia si han costado aparte.")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    if "--help" in sys.argv or "-h" in sys.argv:      # pedir ayuda no graba (ni gasta) una voz
        print(__doc__)
        return
    if sys.argv[1] == "voces":
        for idi, casa in VOCES.items():
            if _arg("--idioma") in (None, idi):
                print(f"{idi}: " + ", ".join(f"{n}{' (por defecto)' if i == 0 else ''}" for i, n in enumerate(casa)))
        return
    if sys.argv[1] == "catalogo":
        pos = [x for x in sys.argv[2:] if not x.startswith("--") and x not in (_arg("--genero"), _arg("--cuantas"))]
        if not pos:
            sys.exit("python voz.py catalogo <acento> [palabra] [--genero f|m|n] [--cuantas 15] [--actualizar]")
        try:
            catalogo(pos[0], pos[1] if len(pos) > 1 else "", _arg("--genero") or "", int(_arg("--cuantas") or 15),
                     "--actualizar" in sys.argv)
        except ValueError as e:
            sys.exit(str(e))
        return
    if sys.argv[1] == "emocion":
        pos = [x for x in sys.argv[2:] if not x.startswith("--") and x not in (_arg("--voz"), _arg("--frase"))]
        if not pos or pos[0] not in idiomas.IDIOMAS:
            sys.exit("python voz.py emocion <acento> [--voz nombre] [--frase \"...\"]")
        prueba_emocion(pos[0], _arg("--voz"), _arg("--frase"))
        return
    if sys.argv[1] == "fonemas":
        pos = [x for x in sys.argv[2:] if not x.startswith("--") and x not in (_arg("--voz"), _arg("--frase"))]
        if not pos or pos[0] not in idiomas.IDIOMAS:
            sys.exit("python voz.py fonemas <acento> [--voz nombre] [--frase \"...\"]")
        prueba_fonemas(pos[0], _arg("--voz"), _arg("--frase"))
        return
    video = Path(sys.argv[1]).resolve()
    guion = video / "guion.txt"
    if not guion.is_file():
        sys.exit(f"no hay {guion}")
    dvoz = video / "voz"
    ficha_ruta = dvoz / "voz.json"
    ficha = json.loads(ficha_ruta.read_text(encoding="utf-8")) if ficha_ruta.exists() else {}
    encargo = _encargo(video)
    idioma = _arg("--idioma", ficha.get("idioma") or encargo.get("idioma"))
    if idioma not in idiomas.IDIOMAS:
        sys.exit("falta --idioma: uno de los de `python herramientas/idiomas.py`")
    crudo = guion.read_text(encoding="utf-8")
    turnos = turnos_de(crudo)
    cruda, crudas = dvoz / "voz-cartesia.wav", dvoz / "palabras-cartesia.json"
    voces: dict[str, tuple[str, str]] = {}
    rep = reparto_del_encargo(video)
    if rep["modo"] == "narrador" and _arg("--voz"):
        rep["pedidas"].pop("narrador", None)          # con narrador, la voz que se pida aquí manda sobre la del encargo
    reparto, avisos_voces = {}, []
    if turnos or rep["modo"] != "narrador":
        # lo que se pida aquí manda sobre el reparto del encargo; el encargo, sobre lo que se pidió la vez anterior
        grupo = [x.strip() for x in (_arg("--voz") or "").split(",") if x.strip()] or rep["grupo"]
        a_mano, (quien, dudas) = _pares(_arg("--voces")), elige.quienes(video, encargo, idioma)
        de_antes = {p: x["id"] for p, x in (ficha.get("reparto") or {}).items() if x.get("por") == "pedida"
                    and {x.get("genero"), (quien.get(p) or {}).get("sexo")} != {"hombre", "mujer"}}
        r = elige.reparte(idioma, list(dict.fromkeys(t["personaje"] for t in turnos)), quien, {**de_antes, **rep["pedidas"], **a_mano},
                          ficha.get("voces") or {}, grupo, set(rep["pedidas"]) - set(a_mano))
        reparto, voces, avisos_voces = r["voces"], {p: (x["voz"], x["id"]) for p, x in r["voces"].items()}, dudas + r["avisos"]
        falta, avisos = comprueba_reparto(rep["modo"], rep["esperadas"], turnos, voces, idioma, r["sobran"], "--guion-a-mano" in sys.argv)
        for a in avisos_voces + avisos:
            print(f"  ⚠ {a}")
        if falta:
            print(f"✗ {video.name}: el encargo pide un diálogo y este guion no lo cumple: " + "; ".join(falta) + ". No se ha "
                  "grabado nada (ni gastado): cada personaje del reparto tiene que tener líneas con su etiqueta en guion.txt "
                  "(formato/CONTENIDOS.md § Varios personajes), y la escena se actúa, no se narra (§ Un diálogo se actúa). Arregla el guion y vuelve a lanzar.")
        if r["problemas"]:
            print(f"✗ {video.name}: las voces no cuadran con quien habla, y no se ha grabado nada (ni gastado):\n"
                  + "\n".join(f"  · {x}" for x in r["problemas"])
                  + "\n  Se arregla en personajes.json o pidiendo otra voz, `--voces personaje=voz` (herramientas/voces.py).")
        if falta or r["problemas"]:
            sys.exit(4 if falta else 5)
    objetivo = float(_arg("--pps", str(ficha.get("pps_objetivo") or PPS.get(idioma) or 0)))
    tope, rehacer = _tope(video), "--rehacer" in sys.argv
    acentos, modelos = [{p: x[k] for p, x in reparto.items() if x.get(k)} for k in ("acento", "modelo")]
    maneras = {p: {k: x[k] for k in ("velocidad", "tono", "espera") if k in x} for p, x in reparto.items() if x.get("velocidad")}      # quien habla a su manera
    partes = parte(turnos, {p: x["ruidos"] for p, x in reparto.items() if x.get("ruidos")})      # las intervenciones y, aparte, los ruidos de verdad
    dicen = [(n, t) for n, t in enumerate(partes) if not t.get("ruido")]
    if turnos:
        nombre, voz_id = " + ".join(f"{p}: {n}" for p, (n, _) in voces.items()), "dialogo"
        texto, dichos = " ".join(t["texto"] for _, t in dicen), [(voces[t["personaje"]][1], t["texto"]) for _, t in dicen]
        pedidas = [k for k, (n, t) in enumerate(dicen) if rehacer or not _hecho(t, n, voces[t["personaje"]][1], acentos.get(t["personaje"], idioma), dvoz / "turnos", modelos.get(t["personaje"], ""))[1]]
        pedir = bool(pedidas)
    else:
        nombre, voz_id = _voz_de(idioma, (_arg("--voz") or "").split(",")[0].strip() or ficha.get("voz_id"))   # con varias, la primera
        texto = " ".join(linea.strip() for linea in crudo.splitlines() if linea.strip())
        dichos, pedidas = [(voz_id, texto)], []
        pedir = rehacer or not cruda.exists() or not crudas.exists() or ficha.get("voz_id") != voz_id or ficha.get("texto") != texto
    cuenta = calcula(idioma, dichos, objetivo, [maneras.get(t["personaje"]) for _, t in dicen] if maneras else None,
                     sum(max((b for _, _, b in t["ruido"].get("boca") or []), default=1.0) + HUECO_TURNO for t in partes if t.get("ruido")))
    if "--solo-reparto" in sys.argv:
        for p, x in reparto.items():
            print(f"{p}: «{x['voz']}» · {x['motivo']}")
        if not reparto:
            print(f"narrador: «{nombre}»")
        if cuenta:
            print(f"el vídeo durará unos {cuenta['casa'] + COLA:.0f} s{f' (tope, {tope:g})' if tope else ''}, "
                  + ("por lo que han corrido estas voces" if cuenta["sabido"] else "a ojo: estas voces aún no se han oído bastante"))
        return
    if pedir and cuenta and tope and cuenta["minimo"] + COLA > tope * (1.02 if cuenta["sabido"] else 1):
        sobran = math.ceil(cuenta["palabras"] * (1 - (tope - COLA - 0.5) / cuenta["casa"]))
        dice = (f"con {'estas voces' if len(voces) > 1 else 'esta voz'}, que {'van' if len(voces) > 1 else 'va'} a {cuenta['natural']:.1f} palabras por segundo, las "
                f"{cuenta['palabras']} del guion dan un vídeo de unos {cuenta['casa'] + COLA:.0f} s ({cuenta['minimo'] + COLA:.0f} acelerando la voz hasta donde se deja) y su "
                f"tope es {tope:g}: quita unas {sobran} palabras (que quede en unas {cuenta['palabras'] - sobran})")
        if cuenta["sabido"] and "--graba-igual" not in sys.argv:
            print(f"✗ {video.name}: {dice} y vuelve a lanzar. No se ha grabado nada (ni gastado). Para grabarlo así, `--graba-igual`.")
            sys.exit(3)
        print(f"  ⚠ {dice}. Es una cuenta aproximada: se graba.")
    dvoz.mkdir(exist_ok=True)
    if turnos:
        pcm, palabras, _ = ensambla(partes, voces, idioma, dvoz, rehacer, acentos, modelos)
        junta(turnos, partes)
        _wav(cruda, pcm)
        crudas.write_text(json.dumps(palabras, ensure_ascii=False, indent=1), encoding="utf-8")
    elif pedir:
        pcm, palabras = locuta(texto, voz_id, idioma)
        _wav(cruda, pcm)
        crudas.write_text(json.dumps(palabras, ensure_ascii=False, indent=1), encoding="utf-8")
    palabras = json.loads(crudas.read_text(encoding="utf-8"))
    natural = _pps(palabras)
    pausa = float(_arg("--pausa-max", str(ficha.get("pausa_max") if ficha.get("pausa_max") is not None else 0.18)))
    # primero las pausas (suben solas el ritmo) y después el atempo que falte, hasta ATEMPO_MAX
    salida = dvoz / "voz.wav"
    # cada uno a su manera; un ruido, tal como se grabó, y lo que calla alguien antes de contestar, una vez por intervención
    suyos = [(*t["crudo"], {**(m if not t.get("ruido") else {"velocidad": 1.0, "tono": 0.0}), "espera": 0.0 if t.get("sigue") else m.get("espera", 0.0)})
             for t in partes if (m := maneras.get(t["personaje"], {})) or t.get("ruido")]
    sin_pausas = aprieta(cruda, palabras, salida, 1.0, pausa, suyos)
    dura = lambda t: sin_pausas[t["hasta"]]["fin"] - sin_pausas[t["desde"]]["ini"]      # noqa: E731
    if pedidas:                             # el ritmo que se aprende es el de la voz, no el de quien la lleva a su manera
        aprende_ritmo(idioma, [(*dichos[k], dura(t) * maneras.get(t["personaje"], {}).get("velocidad", 1.0)) for k, (_, t) in enumerate(dicen) if k in pedidas])
    elif pedir:
        aprende_ritmo(idioma, [(voz_id, texto, sin_pausas[-1]["fin"] - sin_pausas[0]["ini"])])
    de_casa = [t for _, t in dicen if t["personaje"] not in maneras]
    ritmo = _pps(sin_pausas) if not suyos else sum(t["hasta"] - t["desde"] + 1 for t in de_casa) / max(0.1, sum(dura(t) for t in de_casa)) if de_casa else 0
    factor = round(min(ATEMPO_MAX, max(1.0, objetivo / ritmo)), 3) if ritmo else 1.0
    final = aprieta(cruda, palabras, salida, factor, pausa, suyos)
    # El tope del vídeo. Las pausas ya recortadas no encogen con el atempo, así que la cuenta no es exacta a la primera: se
    # prueba, se mide y se corrige, apuntando 0,1 s por debajo.
    casa, dura_casa, cabe = factor, final[-1]["fin"], True
    if tope and dura_casa + COLA > tope:
        for _ in range(6):
            factor = round(factor * final[-1]["fin"] / (tope - COLA - 0.1) + 0.0005, 3)
            if factor > casa * ACELERA_MAX + 0.0005 or factor > ATEMPO_TOPE:
                cabe = False
                break
            final = aprieta(cruda, palabras, salida, factor, pausa, suyos, factor / casa)
            if final[-1]["fin"] + COLA <= tope:
                break
        else:
            cabe = False
    ficha = {"idioma": idioma, "voz": nombre, "voz_id": voz_id, "modelo": MODELO, "texto": texto, "palabras": len(final),
             "pps_natural": round(natural, 2), "pps_objetivo": objetivo, "atempo": factor, "pausa_max": pausa,
             "pps": round(_pps(final), 2), "duracion": final[-1]["fin"], "caracteres": len(texto)}
    if turnos:
        ficha |= {"voces": {p: i for p, (_, i) in voces.items()}, "reparto": reparto, "avisos": avisos_voces, "intervenciones": len(turnos)}
    if tope:
        ficha |= {"tope": tope, "atempo_casa": casa, "acelerada": round(factor / casa, 3), "cabe": cabe}
    if not cabe:
        # No cabe ni acelerada: la voz larga se queda para oírla, pero sin voz.wav ni palabras.json no se pasa la puerta 3.
        larga = aprieta(cruda, palabras, dvoz / "voz-larga.wav", casa, pausa, suyos)
        (dvoz / "palabras-larga.json").write_text(json.dumps(larga, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        salida.unlink(missing_ok=True)
        (dvoz / "palabras.json").unlink(missing_ok=True)
        ficha |= {"atempo": casa, "acelerada": 1.0, "pps": round(_pps(larga), 2), "duracion": larga[-1]["fin"]}
        ficha_ruta.write_text(json.dumps(ficha, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        quedan = int(len(larga) * (tope - COLA - 0.5) / dura_casa)
        print(f"✗ {video.name}: con {len(larga)} palabras el vídeo dura {dura_casa + COLA:.1f} s al ritmo de la casa y su tope es "
              f"{tope:g} s. Acelerar la voz más de un {round((ACELERA_MAX - 1) * 100)} % se nota, así que no se hace: quita unas "
              f"{len(larga) - quedan} palabras del guion (que quede en unas {quedan}) y vuelve a lanzar. No se han escrito "
              f"voz.wav ni palabras.json; la voz larga está en voz/voz-larga.wav.")
        sys.exit(3)
    for t in turnos:                        # de quién es cada palabra: en la escena, cada boca sigue sola las suyas
        for p in final[t["desde"]:t["hasta"] + 1]:
            p["quien"] = t["personaje"]
    pon_suena(salida, final)
    (dvoz / "palabras.json").write_text(json.dumps(final, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    habla = escribe_turnos(dvoz, turnos, voces, final, reparto) if turnos else {}
    for a in avisos_emociones(turnos, final) + avisos_ruidos(partes) if turnos else []:
        print(f"  ⚠ {a}")
    if not turnos:
        (dvoz / "turnos.json").unlink(missing_ok=True)
    if (video / "escena").is_dir():         # la escena lleva su copia: el motor la lee de su propia carpeta
        (video / "escena" / "palabras.json").write_text(json.dumps(final, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    ficha_ruta.write_text(json.dumps(ficha, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for resto in ("voz-larga.wav", "palabras-larga.json"):
        (dvoz / resto).unlink(missing_ok=True)
    aviso = "" if (ritmo * factor if suyos else ficha["pps"]) >= objetivo - 0.15 or not ritmo else f"  ⚠ no llega a {objetivo} ni a x{ATEMPO_MAX}: acorta frases o cambia de voz"
    if factor > casa:
        aviso += (f"\n  la voz se pasaba ({dura_casa + COLA:.1f} s de vídeo, tope {tope:g}): acelerada un "
                  f"{(factor / casa - 1) * 100:.1f} % más, sin cambiar el tono. Con unas "
                  f"{len(final) - int(len(final) * (tope - COLA - 0.5) / dura_casa)} palabras menos no haría falta.")
    en_video = f" (el vídeo, {ficha['duracion'] + COLA:.2f} s)" if tope else ""
    print(f"{video.name}: voz {nombre}{' (pedida a Cartesia)' if pedir else ''} · {len(final)} palabras · "
          f"{natural:.2f} pal/s natural → x{factor} → {ficha['pps']} pal/s · dura {ficha['duracion']:.2f} s{en_video}{aviso}")
    for p, tramos in habla.items():
        m = maneras.get(p)
        a_su = f"; a su velocidad (×{m['velocidad']:g}) y en su tono ({m.get('tono', 0):+g} semitonos)" if m else ""
        print(f"  {p} («{voces[p][0]}», {reparto[p]['motivo']}{a_su}): habla: {json.dumps(tramos)}")


if __name__ == "__main__":
    main()
