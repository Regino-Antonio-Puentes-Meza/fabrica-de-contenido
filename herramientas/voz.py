"""La voz de un short: del guion a `voz.wav` y `palabras.json`, con Cartesia.

    python voz.py <carpeta del vídeo> --idioma <acento> [--voz nombre|id] [--pps 3.7] [--pausa-max 0.18] [--rehacer]
                                     (los acentos: python idiomas.py; los de fuera de la casa usan su `locale` de Cartesia)
                                      [--duracion-max 59.5]   el tope del vídeo; por defecto, el de su encargo.json (0: sin tope)
    python voz.py <carpeta del vídeo> --pps 3.8              solo volver a apretar (no gasta crédito)
    python voz.py <carpeta del vídeo> --idioma es-MX --voces rey=laura,reina=ramon     un guion con varios personajes (abajo)
    python voz.py <carpeta del vídeo> --idioma es-MX --voz laura,ramon,alonso          lo mismo sin nombrar personajes: una voz por
                                                            cada uno, por orden de aparición (con un guion de un solo narrador, vale la 1.ª)
    python voz.py voces [--idioma es-ES]                    las voces de la casa para cada idioma
    python voz.py catalogo es-MX [palabra] [--genero f|m|n] [--cuantas 15] [--actualizar]
                                                            todas las voces de Cartesia de un idioma o acento (es, es-MX, en-GB...),
                                                            las mejores para dialogar primero; el catálogo se guarda una semana

**Varios personajes** (diálogo). Si el guion lleva etiquetas al principio de línea, cada personaje habla con su voz:

    [NARRADOR] Aquel día el rey perdió la corona.
    [REY] ¿Quién la ha cogido?
    [REINA] Tú mismo, anoche.
    Y no se acordaba.            <- sin etiqueta: sigue hablando el último (aquí, la reina)

Cada intervención es una llamada a Cartesia con la voz de su personaje (se guarda en voz/turnos/ y solo se vuelve a pedir la
que cambie). `--voces personaje=voz,...` elige las voces: un nombre de las de la casa (`voz.py voces`), el de una voz del
catálogo (`voz.py catalogo`) o un id; se recuerdan en voz.json. A quien no se le diga, se le da una distinta de las de la casa.
Se juntan con un hueco corto (las pausas se recortan igual que siempre) y se escribe voz/turnos.json con quién habla en qué
palabras: su `habla` es lo que va en `actores: { rey: { habla: [...] } }` del plano (motor/API.md). Sin etiquetas, todo va
como siempre, con una sola voz. Las etiquetas se leen sin tildes ni mayúsculas: `[LUCÍA]` y `[Lucia]` son `lucia`.

**El reparto del encargo** (`"voces"` en encargo.json, lo que se eligió en el panel: narrador, diálogo o diálogo con
narrador). En un diálogo, las voces salen de ahí solas (`--voces` y `--voz` mandan sobre él) y, antes de llamar a Cartesia,
se comprueba que **cada voz del reparto habla**: si una no, no se graba ni se gasta nada y sale con 4 diciendo cuál falta
(se arregla el guion). También avisa, sin parar, de un personaje que habla una sola vez y de un narrador que dice más de 6
de cada 10 palabras.

Lee `<carpeta>/guion.txt` (lo que se dice, tal cual; las cifras, mejor en letra) y escribe en `<carpeta>/voz/`:
  voz-cartesia.wav, palabras-cartesia.json   lo que devolvió Cartesia, sin tocar (apretar otra vez no la vuelve a llamar)
  voz.wav, palabras.json                     la voz final (44,1 kHz mono) y la marca de cada palabra: [{i, texto, ini, fin}]
  voz.json                                   qué voz, qué ritmo, cuánto dura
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
"""
from __future__ import annotations

import array
import base64
import hashlib
import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from claves import clave  # noqa: E402

API = "https://api.cartesia.ai"
VERSION = "2026-08-14"
MODELO = "sonic-3.6"
ATEMPO_MAX = 1.3        # hasta dónde se aprieta para llegar al ritmo de la casa
ACELERA_MAX = 1.12      # y cuánto más, encima, para que un vídeo que se pasa por poco quepa en su tope (un vídeo de 66 s)
ATEMPO_TOPE = 1.46      # ATEMPO_MAX x ACELERA_MAX: de ahí no pasa nunca
COLA = 0.35             # lo que dura el vídeo después de la última palabra (el mismo de mezcla.py)
import idiomas  # noqa: E402
import formatos  # noqa: E402
# el ritmo de la casa, en los tres idiomas medidos; en los demás la voz va a su ritmo natural (con las pausas recortadas) y solo
# se acelera para caber en el tope
PPS = {k: i["pps"] for k, i in idiomas.IDIOMAS.items()}

# Las voces de la casa: narradores masculinos, de las que mejor ritmo dan sin apretar. La primera de cada idioma es la de por
# defecto. Se eligieron por su ficha y por lo medido (python voz.py medir); otra cualquiera vale con --voz <id>.
VOCES = {
    "es-ES": {"diego": "399002e9-7f7d-42d4-a6a8-9b91bd809b9d", "alvaro": "ca526927-b7c8-4a64-95d7-235d30b7771f",
              "octavio": "9aea78cb-ba89-4a82-aa15-31b55a89b75d", "manuel": "948196a7-fe02-417b-9b6d-c45ee0803565"},
    # santiago delante desde el 19-11-2026: en un guion entero matias lee a 2,6 pal/s y pedía un atempo de x1,3; santiago, 2,85
    "es-MX": {"santiago": "bef24f4f-adc9-4cef-acbf-cc1ceb98224b", "mateo": "2fc4f1ec-bfd0-46f1-8e6d-d4279eaaf838",
              "alonso": "4853bafa-52cc-48c8-86a1-1edf8c76e429", "matias": "60756a43-e015-4c84-927b-6a02ed32d0b4"},
    "en": {"daniel": "47c38ca4-5f35-497b-b1a3-415245fb35e1", "ronald": "5ee9feff-1265-424a-9d7f-8e4d431a12c7",
           "kiefer": "228fca29-3a0a-435c-8728-5cb483251068", "finn": "15070120-82ab-48e5-87e5-c4bf28fa4bf9"},
}


def _cabeceras() -> dict:
    return {"X-Api-Key": clave("CARTESIA_API_KEY"), "Cartesia-Version": VERSION, "Content-Type": "application/json",
            "User-Agent": "fabrica-shorts/0.1"}


def locuta(texto: str, voz_id: str, idioma: str) -> tuple[bytes, list[dict]]:
    """El audio (PCM de 16 bits, 44,1 kHz, mono) y las palabras con su tiempo, de una sola llamada."""
    # los tres idiomas de la casa, como siempre (el idioma y el acento de su voz); los demás, con su `locale` si Cartesia lo
    # admite (si no, el idioma base, y el acento lo pone la voz, que es nativa de él)
    loc = (idiomas.IDIOMAS.get(idioma) or {}).get("locale") if idioma not in VOCES else None
    cuerpo = {"model_id": MODELO, "transcript": texto, "voice": {"mode": "id", "id": voz_id},
              **({"locale": loc} if loc else {"language": idioma.split("-")[0]}), "add_timestamps": True,
              "output_format": {"container": "raw", "encoding": "pcm_s16le", "sample_rate": 44100}}
    req = urllib.request.Request(API + "/tts/sse", data=json.dumps(cuerpo).encode(), headers=_cabeceras())
    trozos, palabras = [], []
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
                elif ev.get("type") == "error":
                    sys.exit(f"Cartesia: {ev.get('message') or ev.get('error') or dato[:300]}")
    except urllib.error.HTTPError as e:
        sys.exit(f"Cartesia {e.code}: {e.read()[:300].decode('utf-8', 'replace')}")
    if not trozos or not palabras:
        sys.exit("Cartesia no devolvió audio o no devolvió las marcas de las palabras")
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


def aprieta(cruda: Path, palabras: list[dict], salida: Path, factor: float, pausa_max: float | None) -> list[dict]:
    """La voz a `factor` de velocidad y con las pausas recortadas; devuelve las palabras con sus tiempos nuevos."""
    _ffmpeg("-i", cruda, "-af", f"atempo={factor:.4f}", "-ar", 44100, "-ac", 1, "-c:a", "pcm_s16le", salida)
    pal = [{**p, "ini": p["ini"] / factor, "fin": p["fin"] / factor} for p in palabras]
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
            if k == 0:                                  # antes de la primera palabra: la voz empieza en el fotograma 1
                if b > 0.05:
                    cortes.append((0.0, b - 0.03))
            elif j >= n:                                # después de la última: el vídeo acaba en su última palabra
                if b - a > 0.2:
                    cortes.append((a + 0.15, b - a - 0.15))
            elif b - a > pausa_max + 0.02:              # del centro: la respiración de los dos lados se queda
                cortes.append((a + pausa_max / 2, b - a - pausa_max))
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
    _reparte(pal)
    return [{"i": i, "texto": p["texto"], "ini": round(p["ini"], 3), "fin": round(p["fin"], 3)} for i, p in enumerate(pal)]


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
    casa = VOCES.get(idioma) or idiomas.voces_de(idioma) or VOCES["en"]
    if not pedida:
        nombre = next(iter(casa))
        return nombre, casa[nombre]
    if pedida.lower() in casa:
        return pedida.lower(), casa[pedida.lower()]
    for nombre, voz_id in casa.items():      # el id de una voz de la casa (lo que guarda voz.json): su nombre
        if voz_id == pedida:
            return nombre, voz_id
    if not re.fullmatch(r"[0-9a-fA-F-]{32,40}", pedida):      # no es un id: ¿el nombre de una voz del catálogo (laura, ximena…)?
        for v in idiomas.buscar(idioma.split("-")[0]):      # las del idioma entero: el panel ofrece también las de otros acentos
            if idiomas._nombre(v) == pedida.lower():
                return pedida.lower(), v["id"]
    return pedida, pedida               # un id del catálogo


# ------------------------------------------------------------------------------------------------ varios personajes

ETIQUETA = re.compile(r"^\s*\[([^\[\]]{1,40})\]\s*(.*)$")
HUECO_TURNO = 0.15          # segundos de silencio entre dos intervenciones (las pausas largas se recortan después, como siempre)


def _clave(nombre: str) -> str:
    """La etiqueta de un personaje como la usan el guion, turnos.json y el motor: «Lucía» y «LUCIA» son `lucia`."""
    return formatos.clave_personaje(nombre).lower()


def turnos_de(guion: str) -> list[dict]:
    """Las intervenciones de un guion con `[PERSONAJE] texto`: [{personaje, texto}]. Sin ninguna etiqueta, [] (una sola voz).
    Una línea sin etiqueta sigue con el último que habló (o con `narrador`, si va antes de todas)."""
    lineas = [x.strip() for x in guion.splitlines() if x.strip()]
    if not any(ETIQUETA.match(x) for x in lineas):
        return []
    turnos, quien = [], "narrador"
    for x in lineas:
        m = ETIQUETA.match(x)
        if m:
            quien, x = _clave(m.group(1)) or m.group(1).strip().lower(), m.group(2).strip()
        if not x:
            continue
        if turnos and turnos[-1]["personaje"] == quien:
            turnos[-1]["texto"] += " " + x
        else:
            turnos.append({"personaje": quien, "texto": x})
    return turnos


def _pares(valor: str | None) -> dict[str, str]:
    """`rey=laura,reina=ramon` -> {'rey': 'laura', 'reina': 'ramon'}"""
    salida = {}
    for par in (valor or "").split(","):
        if "=" in par:
            k, v = par.split("=", 1)
            if k.strip() and v.strip():
                salida[_clave(k) or k.strip().lower()] = v.strip()
    return salida


def reparto_del_encargo(video: Path) -> dict:
    """Lo que el encargo dice de quién habla (formatos.voces_de): {modo, pedidas {personaje: voz}, grupo [voces sin nombre, en
    orden], esperadas [(quién, voz)]: cada voz que tiene que sonar}. Un encargo de narrador (o de antes): modo «narrador»."""
    e = json.loads((video / "encargo.json").read_text(encoding="utf-8")) if (video / "encargo.json").is_file() else {}
    v = formatos.voces_de(e)
    salida = {"modo": v["modo"], "pedidas": {}, "grupo": [], "esperadas": []}
    if v["modo"] == "narrador":
        return salida
    if v["modo"] == "dialogo_narrador" and v.get("narrador"):
        salida["pedidas"]["narrador"] = v["narrador"]
        salida["esperadas"].append(("el narrador", v["narrador"]))
    for x in v.get("reparto") or []:
        if x.get("personaje"):
            salida["pedidas"][_clave(x["personaje"])] = x["voz"]
            salida["esperadas"].append((x["personaje"], x["voz"]))
        else:
            salida["grupo"].append(x["voz"])
            salida["esperadas"].append((f"un personaje con la voz {x['voz']}", x["voz"]))
    return salida


def comprueba_reparto(modo: str, esperadas: list[tuple[str, str]], turnos: list[dict], voces: dict[str, tuple[str, str]],
                      idioma: str) -> tuple[list[str], list[str]]:
    """(lo que falta, avisos). Falta: una voz del reparto que nadie dice. Avisos: un personaje que habla una sola vez y un
    narrador que se come el diálogo (más de 6 de cada 10 palabras). Antes de llamar a Cartesia: no se gasta en un guion que no
    vale."""
    if modo == "narrador":
        return [], []
    if not turnos:
        return ["el guion no lleva etiquetas [PERSONAJE] al principio de las líneas, y el encargo pide un diálogo"], []
    suenan = {i for p, (_, i) in voces.items()}
    falta = [f"{quien} (voz «{voz}»)" for quien, voz in esperadas if _voz_de(idioma, voz)[1] not in suenan]
    avisos = []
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
                 grupo: list[str] | None = None) -> dict[str, tuple[str, str]]:
    """{personaje: (nombre, id)}. Manda lo que se pide: `--voces personaje=voz` y, para los que no se nombran, la lista de
    `--voz a,b,c` por orden de aparición; después, la voz de la vez anterior; al resto se le da una voz de la casa que no
    use otro (si hay más personajes que voces, se repiten)."""
    casa = list((VOCES.get(idioma) or idiomas.voces_de(idioma) or VOCES["en"]).items())
    voces: dict[str, tuple[str, str]] = {}
    del_grupo = iter(grupo or [])
    for p in personajes:
        pedida = pedidas.get(p) or (next(del_grupo, None) if grupo else None) or previas.get(p)
        if pedida:
            voces[p] = _voz_de(idioma, pedida)
    usadas = {i for _, i in voces.values()}
    for p in personajes:
        if p not in voces:
            voces[p] = next(((n, i) for n, i in casa if i not in usadas), casa[len(voces) % len(casa)])
            usadas.add(voces[p][1])
    return voces


def ensambla(turnos: list[dict], voces: dict[str, tuple[str, str]], idioma: str, dvoz: Path, rehacer: bool) -> tuple[bytes, list[dict], int]:
    """Una llamada a Cartesia por intervención (la que no cambió sale de voz/turnos/), todas unidas. Devuelve el audio, las
    palabras con su tiempo (y en `turnos`, de qué palabra a qué palabra va cada una: `desde`, `hasta`) y cuántas llamadas hizo."""
    carpeta = dvoz / "turnos"
    carpeta.mkdir(exist_ok=True)
    hueco = bytes(int(44100 * HUECO_TURNO) * 2)
    pcm_total, palabras, t0, llamadas = b"", [], 0.0, 0
    for n, t in enumerate(turnos):
        _, voz_id = voces[t["personaje"]]
        clave = hashlib.sha1(f"{idioma}|{voz_id}|{t['texto']}".encode("utf-8")).hexdigest()
        wav, ficha = carpeta / f"{n:02d}.wav", carpeta / f"{n:02d}.json"
        hecho = json.loads(ficha.read_text(encoding="utf-8")) if ficha.is_file() and wav.is_file() else {}
        if rehacer or hecho.get("clave") != clave:
            pcm, pal = locuta(t["texto"], voz_id, idioma)
            _wav(wav, pcm)
            ficha.write_text(json.dumps({"clave": clave, "palabras": pal}, ensure_ascii=False), encoding="utf-8")
            llamadas += 1
        else:
            pal = hecho["palabras"]
        with wave.open(str(wav), "rb") as w:
            pcm = w.readframes(w.getnframes())
        if n:
            pcm_total += hueco
            t0 += HUECO_TURNO
        t["desde"] = len(palabras)
        palabras += [{**p, "ini": p["ini"] + t0, "fin": p["fin"] + t0} for p in pal]
        t["hasta"] = len(palabras) - 1
        pcm_total += pcm
        t0 += len(pcm) / 2 / 44100
    for viejo in carpeta.glob("*"):                 # intervenciones de un guion anterior que ya no existen
        if viejo.stem.isdigit() and int(viejo.stem) >= len(turnos):
            viejo.unlink()
    return pcm_total, palabras, llamadas


def escribe_turnos(dvoz: Path, turnos: list[dict], voces: dict[str, tuple[str, str]], final: list[dict]) -> dict[str, list]:
    """voz/turnos.json: quién dice qué y en qué palabras (`habla`, listo para pegar en `actores` del plano)."""
    habla: dict[str, list] = {}
    for t in turnos:
        t["ini"], t["fin"] = final[t["desde"]]["ini"], final[t["hasta"]]["fin"]
        t["habla"] = [f"p{t['desde']}", f"p{t['hasta']}f"]
        habla.setdefault(t["personaje"], []).append(t["habla"])
    datos = {"personajes": {p: {"voz": voces[p][0], "voz_id": voces[p][1], "habla": h} for p, h in habla.items()},
             "turnos": turnos}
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
    video = Path(sys.argv[1]).resolve()
    guion = video / "guion.txt"
    if not guion.is_file():
        sys.exit(f"no hay {guion}")
    dvoz = video / "voz"
    dvoz.mkdir(exist_ok=True)
    ficha_ruta = dvoz / "voz.json"
    ficha = json.loads(ficha_ruta.read_text(encoding="utf-8")) if ficha_ruta.exists() else {}
    idioma = _arg("--idioma", ficha.get("idioma"))
    if idioma not in idiomas.IDIOMAS:
        sys.exit("falta --idioma: uno de los de `python herramientas/idiomas.py`")
    crudo = guion.read_text(encoding="utf-8")
    turnos = turnos_de(crudo)
    cruda, crudas = dvoz / "voz-cartesia.wav", dvoz / "palabras-cartesia.json"
    voces: dict[str, tuple[str, str]] = {}
    rep = reparto_del_encargo(video)
    if turnos or rep["modo"] != "narrador":
        # lo que se pida aquí manda sobre el reparto del encargo; el encargo, sobre la vez anterior
        grupo = [x.strip() for x in (_arg("--voz") or "").split(",") if x.strip()] or rep["grupo"]
        voces = asigna_voces(idioma, list(dict.fromkeys(t["personaje"] for t in turnos)), {**rep["pedidas"], **_pares(_arg("--voces"))},
                             ficha.get("voces") or {}, grupo)
        falta, avisos = comprueba_reparto(rep["modo"], rep["esperadas"], turnos, voces, idioma)
        for a in avisos:
            print(f"  ⚠ {a}")
        if falta:
            print(f"✗ {video.name}: el encargo pide un diálogo y en este guion no habla: " + "; ".join(falta) + ". No se ha "
                  "grabado nada (ni gastado): cada personaje del reparto tiene que tener líneas con su etiqueta en guion.txt "
                  "(formato/CONTENIDOS.md § Varios personajes). Arregla el guion y vuelve a lanzar.")
            sys.exit(4)
    if turnos:
        nombre, voz_id = " + ".join(f"{p}: {n}" for p, (n, _) in voces.items()), "dialogo"
        texto = " ".join(t["texto"] for t in turnos)
        pcm, palabras, llamadas = ensambla(turnos, voces, idioma, dvoz, "--rehacer" in sys.argv)
        _wav(cruda, pcm)
        crudas.write_text(json.dumps(palabras, ensure_ascii=False, indent=1), encoding="utf-8")
        pedir = llamadas > 0
    else:
        nombre, voz_id = _voz_de(idioma, (_arg("--voz") or "").split(",")[0].strip() or ficha.get("voz_id"))   # con varias, la primera
        texto = " ".join(linea.strip() for linea in crudo.splitlines() if linea.strip())
        pedir = ("--rehacer" in sys.argv or not cruda.exists() or not crudas.exists() or ficha.get("voz_id") != voz_id
                 or ficha.get("texto") != texto)
        if pedir:
            pcm, palabras = locuta(texto, voz_id, idioma)
            _wav(cruda, pcm)
            crudas.write_text(json.dumps(palabras, ensure_ascii=False, indent=1), encoding="utf-8")
    palabras = json.loads(crudas.read_text(encoding="utf-8"))
    natural = _pps(palabras)
    objetivo = float(_arg("--pps", str(ficha.get("pps_objetivo") or PPS.get(idioma) or 0)))
    pausa = float(_arg("--pausa-max", str(ficha.get("pausa_max") if ficha.get("pausa_max") is not None else 0.18)))
    # primero las pausas (suben solas el ritmo) y después el atempo que falte, hasta ATEMPO_MAX
    salida = dvoz / "voz.wav"
    sin_pausas = aprieta(cruda, palabras, salida, 1.0, pausa)
    factor = round(min(ATEMPO_MAX, max(1.0, objetivo / _pps(sin_pausas))), 3)
    final = aprieta(cruda, palabras, salida, factor, pausa)
    # El tope del vídeo. Las pausas ya recortadas no encogen con el atempo, así que la cuenta no es exacta a la primera: se
    # prueba, se mide y se corrige, apuntando 0,1 s por debajo.
    tope = _tope(video)
    casa, dura_casa, cabe = factor, final[-1]["fin"], True
    if tope and dura_casa + COLA > tope:
        for _ in range(6):
            factor = round(factor * final[-1]["fin"] / (tope - COLA - 0.1) + 0.0005, 3)
            if factor > casa * ACELERA_MAX + 0.0005 or factor > ATEMPO_TOPE:
                cabe = False
                break
            final = aprieta(cruda, palabras, salida, factor, pausa)
            if final[-1]["fin"] + COLA <= tope:
                break
        else:
            cabe = False
    ficha = {"idioma": idioma, "voz": nombre, "voz_id": voz_id, "modelo": MODELO, "texto": texto, "palabras": len(final),
             "pps_natural": round(natural, 2), "pps_objetivo": objetivo, "atempo": factor, "pausa_max": pausa,
             "pps": round(_pps(final), 2), "duracion": final[-1]["fin"], "caracteres": len(texto)}
    if turnos:
        ficha |= {"voces": {p: i for p, (_, i) in voces.items()}, "intervenciones": len(turnos)}
    if tope:
        ficha |= {"tope": tope, "atempo_casa": casa, "acelerada": round(factor / casa, 3), "cabe": cabe}
    if not cabe:
        # No cabe ni acelerada: la voz larga se queda para oírla, pero sin voz.wav ni palabras.json no se pasa la puerta 3.
        larga = aprieta(cruda, palabras, dvoz / "voz-larga.wav", casa, pausa)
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
    (dvoz / "palabras.json").write_text(json.dumps(final, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    habla = escribe_turnos(dvoz, turnos, voces, final) if turnos else {}
    if not turnos:
        (dvoz / "turnos.json").unlink(missing_ok=True)
    if (video / "escena").is_dir():         # la escena lleva su copia: el motor la lee de su propia carpeta
        (video / "escena" / "palabras.json").write_text(json.dumps(final, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    ficha_ruta.write_text(json.dumps(ficha, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for resto in ("voz-larga.wav", "palabras-larga.json"):
        (dvoz / resto).unlink(missing_ok=True)
    aviso = "" if ficha["pps"] >= objetivo - 0.15 else f"  ⚠ no llega a {objetivo} ni a x{ATEMPO_MAX}: acorta frases o cambia de voz"
    if factor > casa:
        aviso += (f"\n  la voz se pasaba ({dura_casa + COLA:.1f} s de vídeo, tope {tope:g}): acelerada un "
                  f"{(factor / casa - 1) * 100:.1f} % más, sin cambiar el tono. Con unas "
                  f"{len(final) - int(len(final) * (tope - COLA - 0.5) / dura_casa)} palabras menos no haría falta.")
    en_video = f" (el vídeo, {ficha['duracion'] + COLA:.2f} s)" if tope else ""
    print(f"{video.name}: voz {nombre}{' (pedida a Cartesia)' if pedir else ''} · {len(final)} palabras · "
          f"{natural:.2f} pal/s natural → x{factor} → {ficha['pps']} pal/s · dura {ficha['duracion']:.2f} s{en_video}{aviso}")
    for p, tramos in habla.items():
        print(f"  {p} ({voces[p][0]}): habla: {json.dumps(tramos)}")


if __name__ == "__main__":
    main()
