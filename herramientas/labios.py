"""Los labios: qué forma toma la boca al decir cada palabra, en cualquier idioma.

    python herramientas/labios.py <vídeo> --plan                 antes de montar: a quien habla, ¿se le verá la boca en su plano?
    python herramientas/labios.py <vídeo>                        la escena montada: ¿va cada boca con su voz? Sale con 1 si algo falla
    python herramientas/labios.py <vídeo> --hoja <mp4>           las bocas de cerca, fotograma a fotograma, para mirarlas (labios.jpg, junto al mp4)
    python herramientas/labios.py formas <idioma> <palabra>…     las formas que hace la boca con esas palabras

**La comprobación** no necesita pintar nada: le pregunta al motor del vídeo qué hace cada boca en cada fotograma y lo contrasta con las
palabras de cada uno (`voz/palabras.json`, `voz/turnos.json`) y con el sonido (`voz/voz.wav`). Falla si alguien mueve la boca con la frase de
otro, si habla y no la mueve, si la escena lleva los tiempos de otra voz, o si los labios van a más de 2 fotogramas de la voz, siguen
abiertos en los silencios o cerrados en las vocales. Avisa si quien habla está de espaldas, de perfil o lejos. Deja lo medido en
`<vídeo>/labios.json`; el control de calidad (`hoja.py qa`) lo repite y mira, además, que la voz no se haya corrido dentro del máster.

La tabla (qué forma lleva cada letra de cada alfabeto) es una sola para toda la fábrica y está en `motor/src/boca.js`: aquí se lee de
ese mismo fichero. Lo que está escrito dos veces es el cálculo, en JavaScript para el motor y aquí para el «3D realista» de Blender
(`motor/taller/estudio/actuacion.py`) y para comprobar los vídeos; `panel/pruebas/prueba_labios.py` vigila que den lo mismo.
"""
from __future__ import annotations

import json
import math
import re
import subprocess
import sys
import tempfile
import unicodedata
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import formatos  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
BOCA_JS = RAIZ / "motor" / "src" / "boca.js"


# ------------------------------------------------------------------------------------------------ la tabla

def _mapa(bloque: dict | None) -> dict[str, list[str]]:
    return {unicodedata.normalize("NFC", x): f.split() for f, letras in (bloque or {}).items() for x in letras.split(" ")}


TABLA = json.loads(BOCA_JS.read_text(encoding="utf-8").split("/* tabla */", 1)[1].split("/* fin de la tabla */", 1)[0])
FORMAS = TABLA["formas"]
VOCALES, LARGO = {"aa", "E", "I", "O", "U"}, 4                   # LARGO: las letras que se miran juntas («tion»)
LETRAS = {k: v for bloque in TABLA["letras"].values() for k, v in _mapa(bloque).items()}
FONEMAS = _mapa(TABLA["fonemas"])


@lru_cache(maxsize=None)
def _de_idioma(base: str) -> dict[str, list[str]]:
    return _mapa(TABLA["idiomas"].get(base))


# ------------------------------------------------------------------------------------------------ de la palabra a sus formas

def _clase(c: str) -> str:
    return unicodedata.category(c)[0]


def _ideograma(n: int) -> bool:
    return 0x3400 <= n <= 0x9fff or 0xf900 <= n <= 0xfaff or 0x20000 <= n <= 0x3ffff or n == 0x3005


def _abyad(n: int) -> bool:
    """Árabe, urdu y hebreo: las vocales cortas no se escriben."""
    return 0x5d0 <= n <= 0x5ea or 0x620 <= n <= 0x6ff


def _llano(s: str, suyas: dict) -> str:
    """Las letras como las conoce la tabla: el coreano por sus letras, los katakana en hiragana, la India en devanagari y sin
    las tildes que no cambian el sonido."""
    C, r = TABLA["coreano"], ""
    for c in unicodedata.normalize("NFC", s):
        n = ord(c)
        if 0xac00 <= n <= 0xd7a3:
            n -= 0xac00
            r += C["delante"][n // 588] + C["vocal"][n % 588 // 28] + C["detras"][n % 28].strip()
            continue
        d = chr(n - 0x60) if 0x30a1 <= n <= 0x30f6 else chr(0x900 + n % 0x80) if 0x980 <= n <= 0xd7f else c
        r += d if d in suyas or d in LETRAS else "".join(x for x in unicodedata.normalize("NFD", d) if not 0x300 <= ord(x) <= 0x36f)
    return r


def _consonante(f: list[str]) -> bool:
    return not any(x in VOCALES for x in f)


def _genericas(n: int, desde: int) -> list[str]:
    G = TABLA["generica"]
    return [f for i in range(n) for f in G[(desde + i) % len(G)].split()]


def _deletreada(s: str, sueltas: list[list[str]]) -> bool:
    """Una sigla que no se puede leer de corrido (FBI, GPS, HTML) se dice letra a letra."""
    if len(s) < 2 or unicodedata.category(s[0]) != "Lu" or not all(c == "." or unicodedata.category(c) == "Lu" for c in s):
        return False
    c = [_consonante(f) for f in sueltas]
    return all(c) or (len(c) == 3 and c[1] and (c[0] or c[2]))


@lru_cache(maxsize=4096)
def formas(texto: str, dur: float = 0.0, idioma: str = "") -> tuple[tuple[str, float], ...]:
    """Las formas de la boca al decir `texto`, en orden: ((forma, su parte del tiempo)…). `dur`: lo que dura la palabra, para saber
    cuántas sílabas caben en lo que no se puede leer (cifras, ideogramas). Vacía si no se pronuncia nada."""
    suyas = _de_idioma((idioma or "")[:2].lower())
    limpio = unicodedata.normalize("NFC", str(texto))
    vale = lambda c: _clase(c) in "LMNS" or c in "%&@#"      # noqa: E731
    while limpio and not vale(limpio[0]):
        limpio = limpio[1:]
    while limpio and not vale(limpio[-1]):
        limpio = limpio[:-1]
    if not limpio:
        return ()
    silabas = lambda tope: max(1, min(tope, math.floor((dur or 0.2 * tope) * 5.5 + 0.5)))      # noqa: E731
    if any(_clase(c) == "N" for c in limpio) or not any(_clase(c) == "L" for c in limpio):      # cifras y símbolos: se leen, y no se sabe cómo
        v = _genericas(silabas(12), len(limpio))
    else:
        s = _llano(limpio.lower(), suyas)
        sur = 0xb00 <= ord(limpio[0]) <= 0xd7f                   # Oriya, tamil, telugu, canarés y malayalam dicen la «a» del final
        sueltas: list[tuple[list[str], bool]] = []
        raras = i = 0
        while i < len(s):
            f, k = None, min(LARGO, len(s) - i) + 1
            while f is None and k > 1:
                k -= 1
                t, ini, fin = s[i:i + k], i == 0, i + k == len(s)
                for m in (suyas, LETRAS):
                    for clave in ((f"^{t}$",) if ini and fin else ()) + ((f"^{t}",) if ini else ()) + ((f"{t}$",) if fin else ()) + (t,):
                        if f is None:
                            f = m.get(clave)
            n = ord(s[i])
            if f is None:                                        # un alfabeto que no está: una sílaba cada dos letras; los ideogramas, una cada uno
                k = 1
                if _clase(s[i]) == "L":
                    if _ideograma(n):
                        f = _genericas(1, n)
                    else:
                        f = _genericas(1, n) if raras % 2 == 0 else None
                        raras += 1
            if f is not None:
                j, antes = i + k, sueltas[-1] if sueltas else None
                if _abyad(n) and f and _consonante(f) and antes and antes[1] and _consonante(antes[0]):
                    sueltas.append((["E"], True))                # la vocal que no se escribe
                sueltas.append((f, _abyad(n) and (bool(f) or bool(antes and antes[1] and n != 0x652))))
                if 0x915 <= n <= 0x939 or 0x958 <= n <= 0x95e:   # las consonantes de la India llevan dentro una «a», si no se les quita
                    q = j + 1 if s[j:j + 1] == "\u093c" else j
                    m = ord(s[q]) if q < len(s) else 0
                    if not (0x93e <= m <= 0x94d or 0x955 <= m <= 0x957) and (q < len(s) or sur):
                        sueltas.append((["aa"], False))
            i += k
        solas = [f for f, _ in sueltas if f]
        v = [x for f in solas for x in ([*f, "E"] if _consonante(f) else f)] if _deletreada(limpio, solas) else [x for f in solas for x in f]
    r: list[tuple[str, float]] = []
    for f in v:
        if not r or r[-1][0] != f:
            r.append((f, FORMAS[f]["dura"]))
    if r and not any(f in VOCALES for f, _ in r):                # sin vocal a la vista («km», «the»), algo se abre
        r.append(("E", FORMAS["E"]["dura"]))
    return tuple(r)


def _limites(w: dict) -> tuple[float, float]:
    """De cuándo a cuándo suena una palabra: `suena`, si se ha medido en la voz (voz.py); si no, de su `ini` a su `fin`."""
    a, b = w.get("suena") or (w["ini"], w["fin"])
    return float(a), max(float(b), float(a) + 0.06)


def _tramos(w: dict, idioma: str) -> list[list]:
    """Las formas de una palabra con su tramo: [[forma, desde, hasta]…]. Con sus fonemas, a su tiempo; si no, las letras se reparten la palabra."""
    a, b = _limites(w)
    r: list[list] = []
    for s, x, y in w.get("fonemas") or []:
        q = "".join(c for c in unicodedata.normalize("NFD", str(s)) if _clase(c) == "L" and unicodedata.category(c) != "Lm")
        f = FONEMAS.get(q)
        if f is None:
            f = [z for c in q for z in FONEMAS.get(c, [])]
        for i, v in enumerate(f):
            p = (y - x) / len(f)
            if r and r[-1][0] == v and x + i * p - r[-1][2] < 0.02:
                r[-1][2] = x + (i + 1) * p
            else:
                r.append([v, x + i * p, x + (i + 1) * p])
    if not r:
        lista = formas(w["texto"], b - a, idioma)
        total, x = sum(d for _, d in lista), a
        for f, d in lista:
            y = x + d / total * (b - a)
            r.append([f, x, y])
            x = y
    return r


# ------------------------------------------------------------------------------------------------ la boca en cada instante

def _suave(a: float, b: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


ADELANTA, ANTES, DESPUES = 0.02, 0.09, 0.09                  # segundos; las mismas de boca.js


def boca(palabras: list[dict], t, idioma: str = "") -> dict:
    """La boca en los instantes `t` (segundos) de quien dice `palabras` ([{texto, ini, fin}]): {pesos: {forma: 0..1}, habla: 0..1,
    abre: 0..1, ancho}. Es `bocaEn` de boca.js, de una vez para muchos instantes."""
    t = np.asarray(t, float)
    pesos: dict[str, np.ndarray] = {}
    habla, puerta = np.zeros(t.shape), np.zeros(t.shape)
    for w in palabras:
        a, b = _limites(w)
        tramos = _tramos(w, idioma)
        if not tramos:
            continue
        ve = (t >= a - 0.25) & (t <= b + 0.25)
        q = t[ve]
        habla[ve] = np.maximum(habla[ve], _suave(a - 0.1, a, q) * _suave(b + 0.14, b + 0.02, q))
        puerta[ve] += _suave(a - ANTES, a + 0.02, q) * _suave(b + DESPUES, b - 0.02, q)
        fuerza = 0.92 + 0.16 * (len(str(w["texto"])) * 7 % 5) / 4             # unas palabras se dicen con más ganas que otras
        for f, x, y in tramos:
            e = np.exp(-0.5 * np.abs((q - (x + y) / 2 + ADELANTA) / max(0.035, (y - x) * 0.62)) ** 2.4) * FORMAS[f]["pesa"] * (1 if f == "PP" else fuerza)
            p = pesos.setdefault(f, np.zeros(t.shape))
            p[ve] = np.maximum(p[ve], np.where(e > 1e-4, e, 0))
    puerta = np.minimum(1, puerta)
    cierre, total = np.minimum(1, pesos.get("PP", np.zeros(t.shape))), sum(pesos.values(), np.zeros(t.shape))
    abre, ancho, suma = np.zeros(t.shape), np.zeros(t.shape), np.zeros(t.shape)
    for f in pesos:                                              # al cerrar los labios, lo demás casi desaparece
        pesos[f] = pesos[f] * (1 if f == "PP" else (1 - 0.92 * cierre) / np.maximum(1, total)) * puerta
        abre, ancho, suma = abre + pesos[f] * FORMAS[f]["abre"], ancho + pesos[f] * FORMAS[f]["ancho"], suma + pesos[f]
    return {"pesos": pesos, "habla": habla, "abre": np.minimum(1, abre), "ancho": np.where(suma > 1e-3, ancho / np.maximum(suma, 1e-9), 1.0)}


# ------------------------------------------------------------------------------------------------ medir una boca contra su voz

FPS = 30
PASO = 0.01                                                  # segundos entre dos medidas del sonido
ABIERTA, CERRADA = 0.15, 0.1                                 # desde cuánto se ve abierta una boca, y hasta cuánto se ve cerrada
BORDE = 0.15                                                 # los segundos que una boca se adelanta a su palabra, o tarda en cerrarse, sin que sea hablar con la de otro
MINIMO = 4                                                   # segundos de voz para sacar el desfase del sonido: con menos, no es de fiar
# lo que da una boca que va bien, en fotogramas, respecto a sus palabras y respecto al sonido: el 2D y el 3D cambian de boca cada dos
# fotogramas; el realista hace la media de cada uno. Medido el 28-12-2026 con voces de espeak-ng en 42 idiomas
SESGO = {"2d": (0.0, -0.75), "3d": (0.0, -0.75), "realista": (0.0, -0.5)}      # un vídeo de antes puede ser de un estilo que ya no está: se mide como el 3D


def de_hablar(abre: np.ndarray, habla: np.ndarray, palabras: list[dict]) -> np.ndarray:
    """De lo que abre una boca en cada fotograma, lo que es de hablar: todo en sus palabras y, fuera de ellas, solo lo que mueven las letras (`habla`).
    Una sorpresa, un grito o una risa también la abren antes y después, y eso no es decir la frase de otro."""
    suyo = np.zeros(len(abre), bool)
    for w in palabras:
        suyo[max(0, int((w["ini"] - BORDE + 0.05) * FPS)):int((w["fin"] + BORDE - 0.05) * FPS) + 1] = True
    return abre * np.maximum(suyo, np.clip(2 * habla, 0, 1))


def _suaviza(x: np.ndarray, s: float) -> np.ndarray:
    k = int(4 * s) + 1
    g = np.exp(-0.5 * (np.arange(-k, k + 1) / s) ** 2)
    return np.convolve(np.pad(x, k, mode="edge"), g / g.sum(), "valid")


def _ramos(si: np.ndarray) -> list[tuple[int, int]]:
    """Los tramos seguidos en que se cumple: [(desde, hasta)…]."""
    c = np.flatnonzero(np.diff(np.r_[0, si.astype(np.int8), 0]))
    return list(zip(c[::2].tolist(), c[1::2].tolist()))


def sonido(wav: Path) -> dict:
    """La voz, cada 10 ms: `vocales` (0..1), lo que suena en la banda de las vocales, que es cuando la boca está abierta (con todo el
    sonido, las «s» y las «ch» despistan: suenan fuerte con la boca casi cerrada); y `callado`, los silencios de verdad."""
    with wave.open(str(wav), "rb") as w:
        hz, canales = w.getframerate(), w.getnchannels()
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32).reshape(-1, canales).mean(1)
    n, v = int(hz * PASO), int(hz * 0.025)
    m = max(1, len(x) // n)
    x = np.pad(x, (0, max(0, m * n - len(x))))
    energia = np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(1))
    ventanas = np.lib.stride_tricks.sliding_window_view(np.pad(x, v), v)[v - (v - n) // 2::n][:m]
    hz_de = np.fft.rfftfreq(v, 1 / hz)
    banda = (hz_de > 350) & (hz_de < 1100)
    # de diez en diez segundos: un vídeo largo entero no cabría en la memoria de una VPS
    vocales = np.concatenate([np.sqrt((np.abs(np.fft.rfft(ventanas[k:k + 1000] * np.hanning(v), axis=1)[:, banda]) ** 2).sum(1)) for k in range(0, m, 1000)])
    callado = np.zeros(m, bool)
    for a, b in _ramos(energia < 0.03 * np.percentile(energia, 98)):
        if b - a >= 15:                                      # 0,15 s: menos es el cierre de una «p»; y sin sus bordes, que la boca tarda en cerrarse
            callado[a + 8:b - 8] = True
    return {"vocales": _suaviza(np.sqrt(np.clip(vocales / max(1e-6, np.percentile(vocales, 98)), 0, 1)), 2.5), "callado": callado}


def _corr(a: np.ndarray, b: np.ndarray) -> float:
    a, b = a - a.mean(), b - b.mean()
    d = math.sqrt(float((a * a).sum() * (b * b).sum()))
    return float((a * b).sum() / d) if d > 0 else 0.0


def _busca(trozos: list[tuple[np.ndarray, np.ndarray, np.ndarray]], paso: float, tope: int = 10) -> tuple[float, float]:
    """(desfase en fotogramas, parecido): cuánto hay que mover la señal (`y`, una medida cada `paso` segundos) para que case mejor con la
    boca. `trozos`: [(instantes, apertura, y)]. Positivo: la boca va tarde."""
    m = np.concatenate([a for _, a, _ in trozos])
    ds = np.arange(-tope, tope + 0.01, 0.25)
    c = [_corr(m, np.concatenate([np.interp(t + 0.5 / FPS - d / FPS, (np.arange(len(y)) + 0.5) * paso, y) for t, _, y in trozos])) for d in ds]
    k = int(np.argmax(c))
    return float(ds[k]), c[k]


def mide(casos: list[tuple], suena: dict | None = None, idioma: str = "", estilo: str = "2d") -> dict:
    """Cómo casan unas bocas con lo que dicen. `casos`: [(instantes en segundos, cuánto se abre la boca en cada uno, las palabras de quien
    habla, las de los demás)…]; las de los demás, si las hay, para no tomar su voz por la suya. Devuelve lo que se haya podido medir:

        segundos       de voz, con quien la dice a la vista
        desfase        fotogramas que va tarde la boca (negativo: pronto) respecto a cuándo tendría que hacer cada forma, por sus palabras
        desfase_voz    lo mismo, respecto al propio sonido (`suena`, de `sonido`), y `parecido`: lo que se puede fiar uno de ello (0..1)
        silencio       % del tiempo que la voz calla en que la boca está abierta
        cerrada        % de las vocales más fuertes que pillan la boca cerrada
        cierres        % de las «p», «b» y «m» en que los labios se juntan"""
    r: dict = {}
    voz, letra, n = [], [], 0
    calla = abierta = fuertes = cerradas = juntas = cierres = 0
    for t, abre, palabras, *ajenas in casos:
        t, abre = np.asarray(t, float), np.asarray(abre, float)
        if not len(t):
            continue
        centro = t + 0.5 / FPS
        cerca, dentro = np.zeros(len(t), bool), np.zeros(len(t), bool)
        suyo = np.zeros(len(suena["vocales"]) if suena else 0)
        for w in palabras:
            a, b = _limites(w)
            cerca |= (t > a - 0.4) & (t < b + 0.4)
            dentro |= (centro > a) & (centro < b)
            suyo[max(0, int((a - 0.4) / PASO)):max(0, int((b + 0.4) / PASO))] = 1
            for f, x, y in _tramos(w, idioma):
                q = np.abs(centro - (x + y) / 2 + ADELANTA) < 0.051
                if f == "PP" and q.any():
                    cierres += 1
                    juntas += bool(abre[q].min() < CERRADA)
        for w in ajenas[0] if ajenas else ():
            suyo[max(0, int(w["ini"] / PASO)):max(0, int(w["fin"] / PASO))] = 0
        n += int(dentro.sum())
        if cerca.any() and np.ptp(abre[cerca]) > 0.05:       # una boca quieta no va ni pronto ni tarde
            fino = np.arange(0, max(centro[-1], 0) + 1, PASO)
            letra.append((t[cerca], abre[cerca], boca(palabras, fino + PASO / 2, idioma)["abre"]))
            if suena:
                voz.append((t[cerca], abre[cerca], suena["vocales"] * suyo))
        if suena:
            i = np.clip((centro / PASO).astype(int), 0, len(suyo) - 1)
            c = suena["callado"][i]
            calla, abierta = calla + int(c.sum()), abierta + int((abre[c] >= ABIERTA).sum())
            q = dentro & (suena["vocales"][i] > 0.6)
            fuertes, cerradas = fuertes + int(q.sum()), cerradas + int((abre[q] < CERRADA).sum())
    r["segundos"] = round(n / FPS, 1)
    if n >= 15 and letra:
        r["desfase"] = round(_busca(letra, PASO)[0] - SESGO.get(estilo, SESGO["3d"])[0], 2)
        if suena and n >= MINIMO * FPS:
            d, c = _busca(voz, PASO)
            r["desfase_voz"], r["parecido"] = round(d - SESGO.get(estilo, SESGO["3d"])[1], 2), round(c, 2)
    if calla >= 15:                                          # con menos muestras, un tanto por ciento no dice nada
        r["silencio"] = round(100 * abierta / calla)
    if fuertes >= 40:
        r["cerrada"] = round(100 * cerradas / fuertes)
    if cierres >= 4:
        r["cierres"] = round(100 * juntas / cierres)
    return r


def parecido(palabras: list[dict], idioma: str) -> float:
    """Lo que se parece la boca que sale de las letras a la que sale de los fonemas de esas mismas palabras (0..1)."""
    con = [p for p in palabras if p.get("fonemas")]
    if not con:
        return 0.0
    t = np.arange(con[0]["ini"] - 0.1, con[-1]["fin"] + 0.1, PASO)
    return max(0.0, _corr(boca(con, t, idioma)["abre"], boca([{**p, "fonemas": None} for p in con], t, idioma)["abre"]))


# ------------------------------------------------------------------------------------------------ comprobar un vídeo

# Los límites, de lo medido con esas mismas voces (28-12-2026). Una boca que va bien da un desfase de menos de 0,8, no sigue abierta más del 5 %
# de los silencios, no va cerrada en más del 16 % de las vocales fuertes y junta siempre los labios. Con 3 fotogramas de
# desfase metidos a propósito saltan los 42 idiomas; con 0 o con 1, ninguno
DESFASE = 2.0                                                # fotogramas
SILENCIO, SIN_CERRAR = 15, 70                                # %
CALLADA = 30                                                 # % de vocales fuertes con la boca cerrada
PERFIL, ESPALDAS = 75, 100                                   # grados entre la cara y la cámara: desde cuándo no se le ve bien la boca, y nada
LEJOS = 0.055                                                # lo alto de la cabeza, en partes del cuadro: con menos, la boca no se distingue en un móvil


def _json(f: Path):
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None


def _que_hace(video: Path) -> dict | str:
    """Lo que hace cada boca en cada fotograma, según el motor del propio vídeo (motor/herramientas/labios.mjs) o, en «3D realista», lo que dejó
    apuntado Blender al montar cada acto (realista.py); o por qué no se sabe."""
    escena = video / "escena"
    if (escena / "historia.json").is_file():
        import realista
        return realista.bocas(video)
    with tempfile.TemporaryDirectory() as tmp:
        sale = Path(tmp) / "bocas.json"
        try:
            r = subprocess.run(["node", str(RAIZ / "motor" / "herramientas" / "labios.mjs"), str(escena), str(sale)], capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=300)
        except FileNotFoundError:
            return "no hay Node en esta máquina: no se puede comprobar"
        except subprocess.TimeoutExpired:
            return "la escena no se ha montado en cinco minutos"
        if r.returncode == 0:
            return json.loads(sale.read_text(encoding="utf-8"))
        return "viejo" if r.returncode == 3 else ([x for x in r.stderr.splitlines() if x.strip()] or ["la escena no se monta"])[-1][:400]


def _suyas(bocas: dict, actor: str) -> set[str]:
    return {formatos.clave_personaje(x).lower() for x in [*bocas["reparto"].get(actor, []), actor]}


def _frases(palabras: list[dict]) -> list[tuple[str, int, int]]:
    """Lo que dice cada uno de un tirón: [(quién, primera palabra, última)…]."""
    r: list[tuple[str, int, int]] = []
    for i, w in enumerate(palabras):
        if r and r[-1][0] == w["quien"] and not re.search(r"[.!?…。！？؟।]$", str(palabras[i - 1]["texto"])):
            r[-1] = (w["quien"], r[-1][1], i)
        else:
            r.append((w["quien"], i, i))
    return r


def con_quien(video: Path) -> list[dict]:
    """Las palabras de la voz, cada una con quién la dice («», si no se sabe: un solo narrador)."""
    palabras, turnos = _json(video / "voz" / "palabras.json") or [], (_json(video / "voz" / "turnos.json") or {}).get("turnos") or []
    for w in palabras:
        w["quien"] = formatos.clave_personaje(str(w.get("quien") or "")).lower()
    for t in turnos:                                         # un vídeo de antes: solo lo dice turnos.json
        for w in palabras[t["desde"]:t["hasta"] + 1]:
            w["quien"] = w["quien"] or t["personaje"]
    return palabras


def _dice(palabras: list[dict], a: int, b: int) -> str:
    s = " ".join(str(w["texto"]) for w in palabras[a:b + 1])
    return f"«{s if len(s) <= 44 else s[:42].rstrip() + '…'}» (p{a}, {palabras[a]['ini']:.1f} s)"


def _quien_es(b: dict, quien: str) -> str:
    """Cómo se dice en el reparto de cada estilo que un personaje es el que habla con ese nombre."""
    return f'`"quien": "{quien}"` en reparto.json' if b.get("estilo") == "realista" else f"`quien: '{quien}'` en reparto.js"


def comprueba(video: Path, mp4: Path | None = None) -> dict:
    """¿Va cada boca de la escena con su voz? {"fallos": […], "avisos": […], "medidas": {…}, "personajes": {quién: medidas}}. Con el vídeo ya
    hecho (`mp4`), también si la voz suena en su sitio dentro de él."""
    video = Path(video)
    fallos: list[str] = []
    avisos: list[str] = []
    r = {"fallos": fallos, "avisos": avisos, "medidas": {}, "personajes": {}}
    palabras, escena, wav = con_quien(video), video / "escena", video / "voz" / "voz.wav"
    if not palabras or not any((escena / f).is_file() for f in ("historia.js", "historia.json")):
        avisos.append("sin voz o sin escena montada no hay labios que comprobar")
        return r
    if mp4 and wav.is_file() and (corrida := en_el_master(mp4, wav)):
        r["voz_en_el_video"] = corrida
        if (d := max(corrida, key=abs)) and abs(d) > DESFASE:
            fallos.append(f"dentro del vídeo, la voz suena {_tarde(d)} (tope: {DESFASE:g}): vuelve a mezclar (mezcla.py)")
    # 1. la escena usa los tiempos de la voz final
    puestas = _json(escena / "palabras.json")
    if puestas is not None and (escena / "historia.js").is_file():
        mal = next((i for i, (a, b) in enumerate(zip(puestas, palabras)) if abs(float(a["ini"]) - b["ini"]) > 0.5 / FPS or abs(float(a["fin"]) - b["fin"]) > 0.5 / FPS), None)
        if len(puestas) != len(palabras) or mal is not None:
            que = (f"tiene {len(puestas)} palabras y la voz, {len(palabras)}" if len(puestas) != len(palabras) else
                   f"«{palabras[mal]['texto']}» (p{mal}) entra en {float(puestas[mal]['ini']):.2f} s, y en la voz en {palabras[mal]['ini']:.2f} s")
            fallos.append(f"escena/palabras.json no es la de la voz final: {que}. Copia voz/palabras.json en escena/ y vuelve a mirar los planos")
    b = _que_hace(video)
    if isinstance(b, str):
        (avisos if b == "viejo" else fallos).append("el motor de este vídeo es de antes y no sabe decir qué hace cada boca" if b == "viejo" else f"no se puede saber qué hace cada boca: {b}")
        return r
    idioma, estilo, letras = b["idioma"], b["estilo"], b["labios"] == "letras"
    r.update(estilo=estilo, idioma=idioma, labios=b["labios"])
    duenos = {w["quien"] for w in palabras} - {""}
    reparto = {a: _suyas(b, a) for a in b["reparto"]}
    # cada actor, sus fotogramas: [fotograma, apertura, giro, alto, ¿se le ve?]
    sale: dict[str, list] = {}
    for f, bocas in enumerate(b["fotogramas"]):
        for x in bocas:
            if x["actor"] in b["animales"] and not reparto[x["actor"]] & duenos:
                continue                                     # un animal sin voz ladra cuando quiere
            sale.setdefault(x["actor"], []).append((f, x["abre"], x["giro"], x["alto"] / b["alto"], x["dentro"] and not x["oculto"], x["plano"]))
    S = {a: np.array(v, float) for a, v in sale.items()}
    # 2. nadie mueve la boca con la frase de otro
    frases = _frases(palabras)
    for a, x in S.items():
        t, voz_propia = x[:, 0] / FPS + 0.5 / FPS, bool(reparto[a] & duenos)
        suyo = np.zeros(len(t), bool)
        for w in palabras:
            if w["quien"] in reparto[a]:
                suyo |= (t > w["ini"] - BORDE) & (t < w["fin"] + BORDE)
        for quien, i, j in frases:
            if not quien or quien in reparto[a] or (quien == "narrador" and not voz_propia):
                continue                                     # sin voz propia sí vale imitar al narrador: es él quien pone las voces
            q = (t > palabras[i]["ini"]) & (t < palabras[j]["fin"]) & ~suyo & (x[:, 1] >= ABIERTA) & (x[:, 4] > 0) & (x[:, 2] < ESPALDAS)
            if q.sum() >= 3:
                fallos.append(f"plano {int(x[q][0, 5])}: «{a}» mueve la boca con lo que dice «{quien}»: {_dice(palabras, i, j)}. "
                              + ("Quítale ese `habla`" + ("" if voz_propia else f"; o, si es el mismo personaje, {_quien_es(b, quien)}")))
    # 3. quien habla y sale, mueve la boca; y se le ve
    seguidas: dict[str, set[int]] = {}                       # con un solo narrador, las palabras que imita cada actor
    for plano in b["dichas"]:
        for a, l in plano.items():
            seguidas.setdefault(a, set()).update(l or [])
        juntos = [a for a, l in plano.items() if l and a in S]
        for k, a in enumerate(juntos):
            for o in juntos[k + 1:]:
                if (n := set(plano[a]) & set(plano[o])) and not duenos:
                    avisos.append(f"«{a}» y «{o}» mueven la boca a la vez con {_dice(palabras, min(n), max(n))}: ¿quién lo dice?")
    callado = {(p + 1, a) for p, plano in enumerate(b["dichas"]) for a, l in plano.items() if l is None}
    casos: dict[str, list] = {}
    for quien in sorted(duenos - {"narrador"}):
        if not any(quien in s for s in reparto.values()):
            avisos.append(f"habla «{quien}» y nadie del reparto se llama así: si sale en algún plano, di quién es con {_quien_es(b, quien)}")
    for a, x in S.items():
        t = x[:, 0] / FPS + 0.5 / FPS
        mias = [i for i, w in enumerate(palabras) if (w["quien"] in reparto[a] if duenos & reparto[a] else i in seguidas.get(a, ()) and w["quien"] in ("", "narrador"))]
        if not mias:
            continue
        # donde calla a propósito no se mide nada
        x_ = x[[(int(p), a) not in callado for p in x[:, 5]]]
        casos[a] = [(x_[:, 0] / FPS, x_[:, 1], [palabras[i] for i in mias], [w for i, w in enumerate(palabras) if i not in mias])]
        for quien, i, j in frases:
            de = [k for k in range(i, j + 1) if k in set(mias)]
            ve = (t > palabras[de[0]]["ini"]) & (t < palabras[de[-1]]["fin"]) & (x[:, 4] > 0) if de else np.zeros(len(t), bool)
            if ve.sum() < 5 or any((int(p), a) in callado for p in set(x[ve][:, 5])):
                continue
            plano, giro, alto = int(np.median(x[ve][:, 5])), float(np.median(x[ve][:, 2])), float(np.median(x[ve][:, 3]))
            if giro > PERFIL:
                avisos.append(f"plano {plano}: «{a}» habla {'de espaldas' if giro > ESPALDAS else 'casi de perfil'} y no se le ve la boca: {_dice(palabras, de[0], de[-1])}")
            elif alto < LEJOS:
                avisos.append(f"plano {plano}: «{a}» habla demasiado lejos para verle la boca: {_dice(palabras, de[0], de[-1])}")
            abre = [bool((x[q][:, 1] >= ABIERTA).any()) for k in de if formas(palabras[k]["texto"], 0.3, idioma)
                    and (q := (t > palabras[k]["ini"] - 0.05) & (t < palabras[k]["fin"] + 0.05) & (x[:, 4] > 0)).sum() >= 3]
            if abre and sum(abre) < len(abre) / 2:
                fallos.append(f"plano {plano}: «{a}» dice {_dice(palabras, de[0], de[-1])} y no mueve la boca. Si no tiene que moverla, `habla: false`")
    # 4. y va a la vez que la voz
    if casos and not letras:
        avisos.append("la escena lleva `labios: 'antes'`: la boca va a golpes, sin seguir las letras, y no se mide si va a la vez que la voz")
    if casos and letras:
        suena = sonido(wav) if wav.is_file() else None
        r["medidas"] = m = mide([c for l in casos.values() for c in l], suena, idioma, estilo)
        r["personajes"] = {a: mide(l, suena, idioma, estilo) for a, l in casos.items()} if len(casos) > 1 else {}
        juzga(m, estilo, "", fallos, avisos)
        if not fallos:
            for a, x in r["personajes"].items():
                juzga(x, estilo, f"«{a}»: ", fallos, avisos)
    return r


def _tarde(d: float) -> str:
    return f"{abs(d):.1f} fotogramas {'tarde' if d > 0 else 'antes de tiempo'}"


def juzga(m: dict, estilo: str, de: str, fallos: list, avisos: list) -> None:
    """Lo medido, contra los límites."""
    if abs(m.get("desfase", 0)) > DESFASE:
        fallos.append(f"{de}la boca va {_tarde(m['desfase'])} respecto a sus palabras (tope: {DESFASE:g})")
    elif abs(m.get("desfase_voz", 0)) > DESFASE:             # con poca voz y poco parecido, la medida se puede equivocar
        (fallos if m["segundos"] >= 10 or m["parecido"] >= 0.5 else avisos).append(f"{de}la boca va {_tarde(m['desfase_voz'])} respecto al sonido (tope: {DESFASE:g})")
    if m.get("silencio", 0) > SILENCIO:
        fallos.append(f"{de}con la voz callada, la boca sigue abierta el {m['silencio']} % del tiempo (tope: {SILENCIO})")
    if m.get("cerrada", 0) > CALLADA:
        fallos.append(f"{de}la boca va cerrada en el {m['cerrada']} % de las vocales fuertes (tope: {CALLADA})")
    if m.get("cierres", 100) < SIN_CERRAR:
        fallos.append(f"{de}los labios solo se juntan en el {m['cierres']} % de las «p», «b» y «m» (mínimo: {SIN_CERRAR})")


def en_el_master(mp4: Path, wav: Path) -> list[float]:
    """Cuántos fotogramas tarde suena la voz dentro del vídeo respecto a voz.wav, al principio, en medio y al final: con la música y los
    efectos encima, se sigue reconociendo por la banda de las vocales."""
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "suena.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-vn", "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", str(f)], check=False)
        if not f.is_file():
            return []
        a, b = sonido(wav)["vocales"], sonido(f)["vocales"]
    n, tope, r = min(len(a), len(b)), int(0.5 / PASO), []
    for k in range(3):
        i, j = n * k // 3, n * (k + 1) // 3
        x = a[i:j]
        c = [_corr(x[max(0, -(i + d)):], b[max(0, i + d):i + d + len(x)][:len(x)]) if i + d + len(x) <= len(b) and i + d >= 0 else -1.0 for d in range(-tope, tope + 1)]
        if len(x) > 200 and max(c) > 0.5:
            r.append(round((int(np.argmax(c)) - tope) * PASO * FPS, 1))
    return r


# ------------------------------------------------------------------------------------------------ antes de montar: el plan de planos

LEJANOS = ("general", "aereo", "cenital", "a vista de pajaro", "muy lejos", "de lejos", "a lo lejos")
DETRAS = ("de espaldas", "por detras", "desde atras", "por la espalda")


def plan(video: Path) -> dict:
    """¿Se le verá la boca a quien habla? Lee la tabla de planos.md y turnos.json: {"avisos": […], "frases": cuántas se han mirado}."""
    video, avisos, n = Path(video), [], 0
    llano = lambda s: unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode()      # noqa: E731
    palabras = con_quien(video)
    md = video / "planos.md"
    if not md.is_file() or not palabras:
        return {"avisos": ["falta planos.md o la voz"], "frases": 0}
    filas, cabeza = [], None
    for linea in md.read_text(encoding="utf-8").splitlines():
        if not linea.strip().startswith("|"):
            cabeza = None if not linea.strip() else cabeza
            continue
        c = [x.strip() for x in linea.strip().strip("|").split("|")]
        if cabeza is None:
            cabeza = [llano(x) for x in c]
        elif not set("".join(c)) <= set("-: "):
            f = {k: v for k, v in zip(cabeza, c)}
            col = lambda *q: next((v for k, v in f.items() if k.startswith(q)), "")      # noqa: E731
            m = re.findall(r"\d+", col("palabras"))
            if m:
                filas.append({"n": col("plano") or str(len(filas) + 1), "de": int(m[0]), "a": int(m[-1]), "quien": llano(col("personajes") + " " + col("lo que se ve")),
                              "camara": llano(col("camara")), "todo": llano(" ".join(c))})
    if not filas:
        return {"avisos": ["planos.md no tiene la tabla de planos con su columna «Palabras»"], "frases": 0}
    lejanos = LEJANOS + (("conjunto",) if (_json(video / "encargo.json") or {}).get("estilo") == "realista" else ())      # con cabezas de verdad, más pequeñas
    for quien, i, j in _frases(palabras):
        if quien in ("", "narrador"):
            continue
        suyos = [f for f in filas if f["de"] <= j and f["a"] >= i]
        n += 1
        nombre = quien.replace("_", " ")
        ve = [f for f in suyos if nombre in f["todo"] or quien in f["todo"]]
        if suyos and not ve:
            avisos.append(f"plano {suyos[0]['n']}: habla «{quien}» y el plan no dice que salga: {_dice(palabras, i, j)}. Si es a propósito (se ve a quien escucha), bien")
        for f in ve:
            if any(x in f["camara"] for x in DETRAS) or re.search(rf"{re.escape(nombre)}[^.;,|]{{0,30}}(?:{'|'.join(DETRAS)})", f["quien"]):
                avisos.append(f"plano {f['n']}: «{quien}» habla de espaldas a la cámara: {_dice(palabras, i, j)}. Que se le vea la cara, o que el plano sea de quien escucha")
            elif any(x in f["camara"] for x in lejanos) and not re.search(r"\b(primer|medio|detalle|americano|cerca|acerca)", f["camara"]):
                avisos.append(f"plano {f['n']}: «{quien}» habla y la cámara está demasiado lejos para verle la boca: {_dice(palabras, i, j)}. Acércala (de `entero` para acá)")
    return {"avisos": avisos, "frases": n}


# ------------------------------------------------------------------------------------------------ mirarlos: la hoja de las bocas

def hoja(video: Path, mp4: Path, cuantas: int = 6) -> int:
    """Una fila por cierre de labios, repartidos por el vídeo: ocho fotogramas seguidos de la cara de quien habla. En la quinta foto, los
    labios juntos; a los lados, abriéndose y cerrándose."""
    video = Path(video)
    palabras, b = con_quien(video), _que_hace(video)
    if isinstance(b, str):
        print(f"✗ {'el motor de este vídeo es de antes' if b == 'viejo' else b}")
        return 1
    duenos, sitios = {w["quien"] for w in palabras} - {""}, []
    for p, plano in enumerate(b["dichas"]):
        for a, l in plano.items():
            for i in l or []:
                w = palabras[i] if i < len(palabras) else None
                if not w or (duenos & _suyas(b, a) and w["quien"] not in _suyas(b, a)):
                    continue
                for k, (f, x, y) in enumerate(_tramos(w, b["idioma"])):
                    c = round(((x + y) / 2 - ADELANTA) * FPS - 0.5)
                    if f == "PP" and k and 4 <= c < len(b["fotogramas"]) - 4:       # en medio de la palabra: con una vocal a cada lado
                        z = [next((q for q in b["fotogramas"][g] if q["actor"] == a and q["plano"] == p + 1), None) for g in range(c - 4, c + 4)]
                        if all(q and q["dentro"] and not q["oculto"] and q["giro"] <= PERFIL for q in z):
                            sitios.append((z[4]["alto"], c, a, i, z))
    if not sitios:
        print("no hay ningún cierre de labios («p», «b», «m») con la cara a la vista: mira tú el plano donde mejor se vea hablar a alguien")
        return 0
    # uno por tramo del vídeo, el que más de cerca se ve
    sitios.sort(key=lambda s: s[1])
    trozo = max(1, math.ceil(len(sitios) / cuantas))
    sitios = [max(sitios[k:k + trozo], key=lambda s: s[0]) for k in range(0, len(sitios), trozo)]
    with tempfile.TemporaryDirectory() as tmp:
        T, n = Path(tmp), 0
        for _, c, a, _, z in sitios:
            for g, q in enumerate(z):
                lado = max(48, int(q["alto"] * 0.85)) // 2 * 2
                x, y = (min(max(0, q["en"][e] - lado // 2), max(0, b[k] - lado)) for e, k in ((0, "ancho"), (1, "alto")))
                # el recorte, en partes del cuadro: la previa puede ir a menos tamaño
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{(c - 4 + g + 0.5) / FPS:.4f}", "-i", str(mp4), "-frames:v", "1", "-vf",
                                f"crop=iw*{lado / b['ancho']:.5f}:ih*{lado / b['alto']:.5f}:iw*{x / b['ancho']:.5f}:ih*{y / b['alto']:.5f},scale=220:220", str(T / f"{n:03d}.png")], check=False)
                n += 1
        sale = mp4.parent / "labios.jpg"
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(T / "%03d.png"), "-vf", f"tile=8x{len(sitios)}:padding=3:color=white", "-frames:v", "1", "-q:v", "3", str(sale)],
                           capture_output=True, text=True)
    if r.returncode:
        print(f"✗ la hoja no salió: {r.stderr[-300:]}")
        return 1
    print(f"hoja: {sale}  (8 fotogramas seguidos por fila; en la 5.ª foto, los labios juntos)")
    for k, (_, c, a, i, _) in enumerate(sitios):
        print(f"  fila {k + 1}: «{a}» en «{palabras[i]['texto']}» (p{i}), la 5.ª foto es el segundo {c / FPS:.2f}")
    return 0


def guarda(video: Path, r: dict) -> None:
    (Path(video) / "labios.json").write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _ensena(r: dict) -> None:
    """Lo que ha salido, en pantalla."""
    for quien, m in [("la voz entera", r["medidas"]), *r["personajes"].items()]:
        if m:
            print(f"  {quien}: {m['segundos']} s hablando a la vista" + (f" · desfase {m['desfase']:+.1f} fotogramas con sus palabras" if "desfase" in m else "")
                  + (f", {m['desfase_voz']:+.1f} con el sonido (parecido {m['parecido']})" if "desfase_voz" in m else "")
                  + "".join(f" · {t} {m[k]} %" for k, t in (("silencio", "abierta en silencio"), ("cerrada", "cerrada en vocal fuerte"), ("cierres", "cierra en p/b/m")) if k in m))
    for a in r["avisos"]:
        print("  ⚠", a)
    for f in r["fallos"]:
        print("  ✗", f)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) > 3 and sys.argv[1] == "formas":
        for p in sys.argv[3:]:
            print(f"{p}: {' '.join(f for f, _ in formas(p, 0.35, sys.argv[2])) or '(no se pronuncia)'}")
        return 0
    if len(sys.argv) < 2 or sys.argv[1].startswith("-") or not Path(sys.argv[1]).is_dir():
        print(__doc__)
        return 2
    video = Path(sys.argv[1]).resolve()
    if "--plan" in sys.argv:
        r = plan(video)
        for a in r["avisos"]:
            print("  ⚠", a)
        print(f"{r['frases']} frases de personajes miradas" + ("" if r["avisos"] else ": a quien habla se le ve la boca"))
        return 0
    if "--hoja" in sys.argv:
        mp4 = next((Path(x).resolve() for x in sys.argv[2:] if x.endswith(".mp4")), None)
        if not mp4:
            print("dime el vídeo: python herramientas/labios.py <vídeo> --hoja <vídeo>/renders/previa.mp4")
            return 2
        return hoja(video, mp4)
    r = comprueba(video)
    guarda(video, r)
    _ensena(r)
    if not r["fallos"]:
        print("  ✓ los labios van con la voz" + (" (con avisos)" if r["avisos"] else ""))
    return 1 if r["fallos"] else 0


if __name__ == "__main__":
    sys.exit(main())
