"""Por dónde se coge cada cosa, y cómo se cierra la mano sobre ella.

Cada cosa (`COSAS`) dice sus puntos de agarre (dónde, de qué tipo, hacia dónde mira la palma y lo gorda que es ahí), lo que pesa y cómo se lleva. Con eso y la mano de quien la coge, `mano` da dónde va la muñeca y cómo
gira, y cada dedo se cierra nudillo a nudillo hasta que toca: ni hay una postura guardada por objeto ni un cierre igual para los cinco. Lo que no trae sus puntos se mide (`calcula`): de su malla y de qué clase de cosa es
sale por dónde cogerla, y queda avisado para que alguien lo corrija.

Añadir una cosa es añadir una línea a `COSAS` (y su forma, en objetos.py); un modo de coger, una a `TIPOS`. Todo en los ejes de la cosa: de pie en z = 0, el frente hacia -y (hacia donde mira quien la lleva), metros y
kilos. Sin Blender."""
import re
from types import SimpleNamespace

import numpy as np

import faena as FA      # solo dentro de las funciones: faena.py y trabajos.py también miran aquí qué es cada cosa
import movimiento as MV
import tipos as TP
from movimiento import _eje, _une

DEDOS = tuple(MV.DEDOS)
TIPOS = {      # sobre qué se cierra: una barra (rodeándola), un plano (la palma puesta) o entre las yemas. `pulgar`: False, no rodea: se queda al lado. `indice`: cuánto se cierra ese dedo respecto a los demás
    "puno": dict(sobre="barra", dicen=("puño", "un mango", "agarrado")), "dos_manos": dict(sobre="barra", dicen=("las dos manos en el mango",)), "gancho": dict(sobre="barra", pulgar=False, dicen=("por el asa", "del asa", "colgando")),
    "gatillo": dict(sobre="barra", indice=0.35, dicen=("gatillo",)), "volante": dict(sobre="barra", dicen=("volante", "manillar", "timón")), "pinza": dict(sobre="yemas", dicen=("con dos dedos", "con las yemas", "pinza")),
    "canto": dict(sobre="canto", dicen=("por el canto", "por el borde", "por la esquina")),      # algo plano y fino (una ficha, una carta, una foto): el pulgar por una cara y los demás dedos por la otra, sin que la mano la cruce. `dedos`: del borde hacia dentro; `palma`: hacia el pulgar
    "palma": dict(sobre="plano", dicen=("en la palma", "por debajo")), "lados": dict(sobre="plano", dicen=("por los lados", "con las dos manos")), "apoyada": dict(sobre="plano", dicen=("apoyada", "la mano encima"))}
COMO_SE_LLEVA = ("colgando", "costado", "delante", "abrazo", "hombro", "mano", "alto", "palma", "empuja")      # manejo.py: dónde va la cosa respecto al cuerpo


def punto(tipo, p, palma, eje=None, dedos=None, radio=0.0, mano=None, bulto=None): return {**dict(tipo=tipo, p=p, palma=palma, eje=eje, dedos=dedos, radio=radio, mano=mano), **({"bulto": bulto} if bulto else {})}      # `bulto`: (centro, medias medidas) de la parte redonda que toca esa mano, si no es la cosa entera


def _dos(tipo, p, palma, **q):
    """El mismo punto, a los dos lados: la mano izquierda en +x y la derecha en -x."""
    m = lambda v: None if v is None else (-v[0], *v[1:]); return [punto(tipo, p, palma, mano="L", **q), punto(tipo, m(p), m(palma), mano="R", **{k: m(v) if k in ("eje", "dedos") else v for k, v in q.items()})]


_abajo = (0, -0.82, -0.57)      # los dedos de quien lleva una caja: hacia delante y hacia abajo, buscando el canto
COSAS = {      # `objeto`: cómo se llama en la librería · `peso`, vacío, y `lleno`, con lo que `cabe` (litros) dentro · `tam`: lo que mide · `macizo`: hasta qué altura abulta, si por encima solo tiene el asa · `gira`: cuántas maneras de ponerla valen lo mismo (4, una caja; 2, un asa; 0, todas) · `barra`: (de, a, radio), lo largo que se rodea · `asa`: un asa que gira en sus orejas (en objetos.py va aparte), dónde las tiene y cuántos grados cae cuando nadie la coge
    "caja": dict(objeto="caja_carton", dicen=("caja", "caja de carton", "paquete", "paqueton"), peso=6.0, tam=(0.42, 0.32, 0.30), lleva="delante", gira=2, puntos=_dos("lados", (0.21, 0.0, 0.085), (-1, 0, 0), dedos=_abajo)),
    "cofre": dict(objeto="cofre", dicen=("cofre", "baul", "arca", "arcon", "caja fuerte"), peso=16.0, tam=(0.62, 0.38, 0.40), lleva="delante", gira=2, entre_dos="asas", puntos=_dos("puno", (0.345, 0.0, 0.235), (-1, 0, 0), eje=(0, -1, 0), radio=0.011)),
    "cubo": dict(objeto="cubo", dicen=("cubo", "balde", "cubeta", "tobo", "cubo con asa"), peso=0.8, lleno=7.5, cabe=6.7, dentro=(0.118, 0.142, 0.03, 0.262), tam=(0.30, 0.30, 0.415), macizo=0.268, lleva="colgando", gira=2, arco=(0.1535, 0.250, 0.154, 0.72, 0.0032), asa=dict(objeto="cubo_asa", en=(0, 0, 0.250), cae=74), puntos=[punto("gancho", (0, 0, 0.404), (0, 1, 0), eje=(1, 0, 0), radio=0.0115)]),
    "cesta": dict(objeto="cesta", dicen=("cesta", "canasta", "canasto", "cesto"), peso=2.5, tam=(0.44, 0.32, 0.42), macizo=0.235, forma="ovalo", lleva="colgando", gira=2, arco=(0.211, 0.205, 0.203, 0.85, 0.0135), puntos=[punto("gancho", (0, 0, 0.408), (0, 1, 0), eje=(1, 0, 0), radio=0.012)]),
    "maleta": dict(objeto="maleta", dicen=("maleta", "valija", "maletin", "petaca"), peso=11.0, tam=(0.62, 0.20, 0.50), macizo=0.440, lleva="colgando", gira=2, puntos=[punto("gancho", (0, 0, 0.487), (0, 1, 0), eje=(1, 0, 0), radio=0.012)]),
    "saco": dict(forma="bola", objeto="saco", dicen=("saco", "costal", "saco de harina", "saco de cemento", "bulto de cemento"), peso=22.0, tam=(0.62, 0.36, 0.18), lleva="hombro", gira=2, blando=0.012, puntos=_dos("lados", (0.27, -0.02, 0.075), (-0.94, 0, 0.34), dedos=_abajo), en_hombro=punto("apoyada", (0.20, -0.04, 0.175), (0, 0, -1), dedos=(-0.25, 0.2, 0))),
    "tablon": dict(objeto="tablon", dicen=("tablon", "tabla", "viga", "listón", "tronco", "poste"), peso=9.0, tam=(2.40, 0.20, 0.045), lleva="hombro", gira=2, entre_dos="hombro", puntos=_dos("lados", (0.35, 0.10, 0.0225), (0, -1, 0), dedos=(0.1, 0, -1)), en_hombro=punto("apoyada", (0.42, 0.0, 0.045), (0, 0, -1), dedos=(-0.2, 1, 0))),
    "arbolito": dict(objeto="arbolito", dicen=("arbol", "arbolito", "arbusto", "planton", "retoño", "olivo", "limonero", "naranjo", "manzano", "pino pequeño"), peso=7.0, tam=(0.57, 0.50, 1.43), lleva="abrazo", gira=0, cepellon=(0.14, 0.30), puntos=[punto("puno", (0, 0, 0.47), (0, -1, 0), eje=(0, 0, 1), radio=0.0135, mano="L"), punto("lados", (-0.13, 0, 0.085), (0.93, 0, 0.36), dedos=_abajo, mano="R", bulto=((0, 0, 0.15), (0.14, 0.14, 0.15)))]),      # una mano en el tronco y la otra por debajo del cepellón
    "botella": dict(objeto="botella", dicen=("botella", "garrafa", "cantimplora", "refresco"), peso=0.9, tam=(0.076, 0.076, 0.27), lleva="mano", gira=0, boca=(0, 0, 0.27), puntos=[punto("puno", (0, 0, 0.105), (0, -1, 0), eje=(0, 0, 1), radio=0.037)]),
    "vaso": dict(objeto="vaso", dicen=("vaso", "taza", "copa", "cafe"), peso=0.35, tam=(0.076, 0.076, 0.11), lleva="mano", gira=0, boca=(0, 0, 0.11), puntos=[punto("puno", (0, 0, 0.055), (0, -1, 0), eje=(0, 0, 1), radio=0.036)]),
    "bandeja": dict(objeto="bandeja", dicen=("bandeja", "plato", "charola"), peso=1.6, tam=(0.40, 0.30, 0.03), lleva="palma", gira=2, puntos=[punto("palma", (0, 0.0, 0.0), (0, 0, 1), dedos=(0.35, -1, 0))]),
    "pelota": dict(objeto="pelota", dicen=("pelota", "balon", "bola"), peso=0.42, tam=(0.22, 0.22, 0.22), lleva="delante", gira=0, forma="bola", puntos=_dos("lados", (0.11, 0.0, 0.11), (-1, 0, 0), dedos=(0.0, -1, -0.15))),
    "piedra": dict(objeto="pedrusco", dicen=("piedra", "pedrusco", "ladrillo", "roca pequeña"), peso=5.0, tam=(0.26, 0.21, 0.16), lleva="delante", gira=2, forma="bola", puntos=_dos("lados", (0.122, 0.0, 0.055), (-0.93, 0, 0.36), dedos=_abajo)),
    "flor": dict(objeto="flor", dicen=("flor", "rosa", "ramo", "ramillete"), peso=0.05, tam=(0.09, 0.09, 0.42), lleva="mano", gira=0, puntos=[punto("pinza", (0, 0, 0.11), (0, -1, 0), eje=(0, 0, 1), radio=0.004)]),
    "paraguas": dict(objeto="paraguas", dicen=("paraguas", "sombrilla", "parasol"), peso=0.6, tam=(1.05, 1.05, 0.92), lleva="alto", gira=0, puntos=[punto("puno", (0, 0, 0.07), (0, -1, 0), eje=(0, 0, 1), radio=0.013)]),
    "martillo": dict(objeto="martillo", dicen=("martillo", "maza"), peso=0.7, tam=(0.04, 0.12, 0.355), lleva="mano", gira=2, puntos=[punto("puno", (0, 0, 0.085), (0, -1, 0), eje=(0, 0, 1), radio=0.0155)]),
    "pala": dict(objeto="pala", dicen=("pala",), peso=1.9, tam=(0.23, 0.06, 1.18), lleva="hombro", gira=1, barra=((0, 0, 0.46), (0, 0, 1.03), 0.0175), puntos=[punto("puno", (0, 0, 0.72), (0, -1, 0), eje=(0, 0, 1), radio=0.0175)], en_hombro=punto("puno", (0, 0, 0.96), (0, -1, 0), eje=(0, 0, 1), radio=0.0175)),
    "azada": dict(objeto="azada", dicen=("azada", "azadon"), peso=1.8, tam=(0.18, 0.24, 1.32), lleva="hombro", gira=1, barra=((0, 0, 0.30), (0, 0, 1.28), 0.0165), puntos=[punto("puno", (0, 0, 0.78), (0, -1, 0), eje=(0, 0, 1), radio=0.0165)], en_hombro=punto("puno", (0, 0, 1.12), (0, -1, 0), eje=(0, 0, 1), radio=0.0165)),
    "rastrillo": dict(objeto="rastrillo", dicen=("rastrillo", "rastro"), peso=1.3, tam=(0.38, 0.12, 1.55), lleva="hombro", gira=1, barra=((0, 0, 0.30), (0, 0, 1.50), 0.0145), puntos=[punto("puno", (0, 0, 0.88), (0, -1, 0), eje=(0, 0, 1), radio=0.0145)], en_hombro=punto("puno", (0, 0, 1.30), (0, -1, 0), eje=(0, 0, 1), radio=0.0145)),
    "pico": dict(objeto="pico", dicen=("pico", "zapapico"), peso=2.6, tam=(0.06, 0.60, 0.96), lleva="hombro", gira=2, barra=((0, 0, 0.15), (0, 0, 0.92), 0.0185), puntos=[punto("puno", (0, 0, 0.55), (0, -1, 0), eje=(0, 0, 1), radio=0.018)], en_hombro=punto("puno", (0, 0, 0.80), (0, -1, 0), eje=(0, 0, 1), radio=0.0185)),
    "carretilla": dict(objeto="carretilla", dicen=("carretilla", "carreta"), peso=14.0, lleno=45.0, tam=(0.62, 1.55, 0.72), lleva="empuja", gira=1, eje_rueda=(0, -0.62, 0.20), puntos=_dos("puno", (0.2875, 0.815, 0.609), (0, 0, -1), eje=(0.01, -0.93, -0.34), radio=0.022))}
DICEN = {p: n for n, d in COSAS.items() for p in (n, *d["dicen"])}


def _llano(t): from trabajos import llano; return re.sub(" +", " ", llano(t)).strip()


def busca(que):
    """Cómo se llama en `COSAS` lo que se pide con palabras: «un cubo azul con asa», «la caja». None si no está."""
    q = f" {_llano(que).replace('_', ' ')} "; r = [(q.index(f" {_llano(p)}{s} "), -len(p), n) for p, n in DICEN.items() for s in ("", "s", "es") if f" {_llano(p)}{s} " in q]; return min(r)[2] if r and not _es_otra(que, -min(r)[1]) else None


def _es_otra(que, largo):
    """Si lo que se dice es el nombre, más largo, de otra cosa: una «tabla de surf» no es una tabla de obra, ni una «silla de ruedas» una silla."""
    import tipos as TP
    w = TP._llano(que); return any(len(k) > 1 and len(" ".join(k)) > largo and any(all(a in (b, b[:-1], b[:-2]) for a, b in zip(k, w[i:])) and len(w) >= i + len(k) for i in range(len(w))) for k in TP._MIDEN)


def talla(cosa, alto): return 1.0 if cosa["lleva"] == "empuja" or cosa["peso"] > 12 and cosa["lleva"] != "hombro" else float(np.clip(alto / 1.72, 0.58, 1.0))      # a un niño se le da un cubo de niño


def entre_dos(que):
    """Si cuando son dos quienes la llevan, la llevan entre los dos: las que lo dicen en `COSAS` y, de las demás, las que no caben entre los brazos de uno (tipos.MIDEN). Con una mochila o una silla, cada uno lleva la suya."""
    import tipos as TP
    if que in COSAS: return COSAS[que].get("entre_dos")
    m = TP.mide(que); q = sorted(m[:3]) if m else None; return "puntas" if m and (q[0] * q[1] * q[2] > 0.28 or q[2] > 2.4 or q[1] > 0.7) else None


def puntas(d, k=1.0):
    """Lo que llevan entre dos sin asas, uno en cada punta: (el eje a lo largo del que va, y de la punta de + y de la de -: a cuánto del centro, a cuánto a cada lado y a qué altura va la mano). De una malla lo mide `calcula`; de lo demás, su caja."""
    x, y, z = d["tam"]; i = int(y > x); return d.get("puntas") or (i, *[(max(x, y) / 2 - 0.05 * k, min(x, y) / 2, min(z / 2, 0.42))] * 2)


def _puntas(v, tam):
    """Las `puntas` de una malla: donde ya tiene de ancho lo que las manos puedan coger (una canoa se afila), por sus dos lados."""
    i = int(tam[1] > tam[0]); u, w = v[:, i] - v[:, i].mean() * 0 - (v[:, i].min() + v[:, i].max()) / 2, np.abs(v[:, 1 - i] - (v[:, 1 - i].min() + v[:, 1 - i].max()) / 2); L = tam[i] / 2; cu = np.clip(((u + L) / (2 * L) * 40).astype(int), 0, 40); U, W = [], []
    for c in np.unique(cu): q = cu == c; m = np.flatnonzero(q)[np.argmax(w[q])]; U.append(u[m]); W.append(w[m])
    U, W = np.array(U), np.array(W); a, b = np.meshgrid(np.arange(len(U)), np.arange(len(U)), indexing="ij"); a, b = a[a < b], b[a < b]
    def ancho(p): s = (U[a] <= p) & (U[b] >= p) & (U[b] - U[a] > 1e-6); return float((W[a] + (W[b] - W[a]) * (p - U[a]) / np.maximum(1e-9, U[b] - U[a]))[s].max(initial=0.0))
    def alto(sg, d, an):                                       # a la altura del canto que se coge: una mesa, por el tablero y no por las patas
        q = (sg * u > L - d - 0.12) & (w > an - 0.015); z = v[q, 2]; return min(tam[2] / 2, 0.42) if q.sum() < 2 or np.ptp(z) > 0.25 else float((z.min() + z.max()) / 2)
    r = []
    for sg in (1, -1): d = next((d for d in np.arange(0.05, 0.45 * tam[i], 0.05) if ancho(sg * (L - d)) > min(0.12, 0.42 * tam[1 - i])), 0.05); an = ancho(sg * (L - d)); r.append((round(float(L - d), 3), round(an, 3), round(alto(sg, d, an), 3)))
    return (i, *r)


def costado(d):
    """Cómo se lleva bajo el brazo algo plano y largo (una tabla de surf, un cuadro), de la caja que ocupa: {mano: (cómo va girado, de canto contra el costado; por dónde lo coge)}. La palma por fuera y los dedos hacia el canto de abajo; por arriba no pasa de la axila."""
    hi = np.array([d["tam"][0] / 2, d["tam"][1] / 2, d["tam"][2]], float); ce = hi * [0, 0, 0.5]; me = hi - ce; f, an, la = np.argsort(d["tam"]); ce[f], me[f] = (0.5 * (d["grueso"][1] + d["grueso"][0]), 0.5 * (d["grueso"][1] - d["grueso"][0])) if d.get("grueso") else (ce[f], me[f]); E = np.eye(3); r = {}
    for l, s in (("L", 1.0), ("R", -1.0)):
        G = np.zeros((3, 3)); G[0, f], G[1, la], G[2, an] = s, 1.0 if la == 1 else -1.0, 1.0; G[1 if an == 2 else 2, la if an == 2 else an] *= np.sign(np.linalg.det(G))      # la punta (-y), hacia delante; lo que está de pie, sin ponerlo boca abajo
        r[l] = G, punto("lados", tuple(ce + me[f] * E[f] - G[2, an] * max(0.0, min(me[an] - 0.045, 0.60 - me[an])) * E[an]), tuple(-E[f]), dedos=tuple(-G[2, an] * E[an]), mano=l)
    return r


def se_clava(d, e=1.0):
    """Los metros que se mete en la arena o en la nieve lo que se deja clavado de pie en ellas: algo plano, largo y estrecho, como una tabla de surf. 0, si no es de lo que se clava."""
    f, an, la = np.sort(np.array(d["tam"], float)); return min(0.13, 0.07 * la * e) if d["lleva"] == "costado" and la > 1.25 and an < 0.36 * la and f < 0.09 * la else 0.0


def pesa(cosa, lleno=0.0, e=1.0): return (cosa["peso"] + (cosa.get("lleno", cosa["peso"]) - cosa["peso"]) * lleno) * e ** 3


def carga_de(kilos, alto): return float(kilos / (22.5 * alto ** 2))      # respecto a lo que pesa quien la lleva


# ---- la forma, para saber a cuánto queda un dedo
def _barra(a, b, r):
    a, b = np.asarray(a, float), np.asarray(b, float); u = b - a; L2 = max(1e-9, float(u @ u)); return lambda x: np.linalg.norm(x - a - np.clip((x - a) @ u / L2, 0, 1)[..., None] * u, axis=-1) - r


def _caja(c, h, canto=0.004):
    c, h = np.asarray(c, float), np.asarray(h, float) - canto; return lambda x: (lambda q: np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - canto)(np.abs(x - c) - h)


def _bola(c, h):
    """Un elipsoide: a cuánto queda, casi exacto cerca de él."""
    c, h = np.asarray(c, float), np.asarray(h, float); return lambda x: (lambda q, n: n * (n - 1) / np.maximum(1e-9, q))(np.linalg.norm((x - c) / h ** 2, axis=-1), np.linalg.norm((x - c) / h, axis=-1))


def lejos(cosa, q, e=1.0):
    """A cuánto queda un punto de lo que coge esa mano: de la barra, o de la cosa entera."""
    if cosa.get("forma_de_verdad") is not None: return cosa["forma_de_verdad"].signo      # su malla (agarrado.py)
    s = TIPOS[q["tipo"]]["sobre"]
    if s not in ("plano", "canto"): p, u = np.array(q["p"], float) * e, _une(np.array(q["eje"], float)); return _barra(p - 0.30 * u, p + 0.30 * u, q["radio"] * e)
    if q.get("bulto"): return _bola(*(np.array(v, float) * e for v in q["bulto"]))
    h = np.array(cosa["tam"], float) * e / 2; c = np.array([0, 0, h[2]])
    if cosa.get("grueso"): f, (a, b) = int(np.argmin(cosa["tam"])), cosa["grueso"]; c[f], h[f] = (a + b) * e / 2, (b - a) * e / 2      # por donde se coge es más fina que la caja que la rodea: una tabla con la punta levantada
    return (_bola if cosa.get("forma") == "bola" else _caja)(c, h)


# ---- la mano
def tri(F, N): return np.stack([F, N, np.cross(F, N)], -1)


def giro(l, q):
    """Hacia dónde van los dedos y a dónde mira la palma en ese punto; en una barra, con el pulgar hacia donde apunta su eje."""
    N = _une(np.array(q["palma"], float))
    if q.get("eje") is not None and TIPOS[q["tipo"]]["sobre"] not in ("plano", "canto"): e = _une(np.array(q["eje"], float)); N = _une(N - e * (N @ e)); F = (1 if l == "R" else -1) * np.cross(N, e); return (_eje(N, float(q["cruza"])) @ F if q.get("cruza") else F), N      # `cruza`: un mango se coge también en diagonal, y la muñeca va más recta
    F = np.array(q["dedos"], float); return _une(F - N * (F @ N)), N


def en_el_arco(d, q, x):
    """Ese mismo agarre en el asa, a `x` metros del medio: ahí ya baja, y puede ser solo alambre. Sin `arco`, el asa se toma por recta."""
    if not d.get("arco"): return {**q, "p": tuple(np.array(q["p"], float) + _une(np.array(q["eje"], float)) * x)}
    a, z0, al, n, r = d["arco"]; s = 1 if q["eje"][0] >= 0 else -1; x = float(np.clip(s * x, -0.8 * a, 0.8 * a)); z = lambda v: z0 + al * (1 - (v / a) ** 2) ** (n / 2); t = _une(np.array([1.0, 0.0, (z(x + 1e-3) - z(x - 1e-3)) / 2e-3])); return {**q, "p": (x, 0.0, z(x)), "eje": tuple(s * t), "radio": r}


def guia(l, F, N): f, m, _ = FA._palma(l); return np.einsum("...ij,kj->...ik", tri(F, N), tri(f, m))      # el giro del Empty que lleva la mano (agarre.py), para que los dedos vayan hacia F y la palma mire a N


def muneca(t, l, M, r): return FA._sitio(t, l, M, r)[3]      # del centro de lo que se coge a la muñeca, con la cosa hundida en la palma


def del_empty(t, l, M, r):
    """De ese Empty a la muñeca, como la pone de verdad el esqueleto (agarre.py), que no hunde nada: `faena.HUNDE` más atrás. Quien coge una cosa se queda con esta; con la otra, la mano se quedaba 1,3 cm por detrás de lo que cogía (visto el 30-12-2026)."""
    F, _, _, w = FA._sitio(t, l, M, r); return w - F * FA.HUNDE * t.k


def _dedo(m, n): return [np.array(x) for x in m.dedos[n]], [np.array(x) for x in m.ejes[n]]


def _dobla(J, E, j, eje, g): G = _eje(E[j][:, eje], float(g)); return J[:j + 1] + [J[j] + G @ (x - J[j]) for x in J[j + 1:]], E[:j] + [G @ x for x in E[j:]]


TROZO = np.linspace(0.40, 1, 6)[:, None]; YEMA = {"f_index": 0.0088, "f_middle": 0.0088, "f_ring": 0.0088, "f_pinky": 0.0075, "thumb": 0.0100}


def _tope(sd, J, E, j, tope, gordo, todas=False):
    """Dobla ese nudillo hasta que su falange toca (con `todas`, hasta que toca cualquiera de las que le siguen), o hasta donde da de sí."""
    g, J0, E0 = 0.0, J, E; libre = lambda J: min(sd(J[i], J[i + 1]) for i in range(j, 3 if todas else j + 1)) > gordo
    for paso in (8.0, 2.0):
        while g < tope and libre(J): g += paso; J, E = _dobla(J0, E0, j, 0, g)
        if paso == 8.0 and g: g -= 8.0; J, E = _dobla(J0, E0, j, 0, g) if g else (J0, E0)
    return J, E, g


def cierra(t, l, W, A, dist, pulgar=True, indice=1.0, blando=0.0, plana=False):
    """Cuánto se dobla cada nudillo, uno a uno y de la base a la yema, hasta tocar: {dedo: [(grados en x, grados en z)…]}, en los ejes de cada hueso. `W`, `A`: dónde queda la muñeca y cómo gira la mano desde el reposo, en los ejes de la cosa.
    El pulgar se opone y cierra por el otro lado; con `pulgar` False, se queda tendido a lo largo. `blando`: lo que cede la cosa al apretarla. `plana`: la mano se estira del todo si hace falta, para quedar puesta sobre algo liso."""
    m, k, s, o = t.mano[l], t.k, 1 if l == "L" else -1, t.muneca[l]; sd = lambda p, q: float(dist(W + (p + (q - p) * TROZO - o) @ A.T).min()) + blando; r = {}
    for n in DEDOS[:4]:
        J, E = _dedo(m, n); an = []
        for j, tope in ((0, 88), (1, 104), (2, 72)):
            a0 = 0.0
            while a0 > ((-20, -22, -16) if plana else (-14, 0, 0))[j] and sd(J[j], J[j + 1]) < YEMA[n] * k: J, E = _dobla(J, E, j, 0, -2.0); a0 -= 2.0      # tan gordo que el dedo se abre; o liso, y se estira
            J, E, g = _tope(sd, J, E, j, tope, YEMA[n] * k, plana); an.append(((a0 + g) * (indice if n == "f_index" else 1.0), 0.0))
        r[n] = an
    if not pulgar: r["thumb"] = [(6.0, s * 4.0), (14.0, 0.0), (16.0, 0.0)]; return r
    mejor, y = None, YEMA["thumb"] * k; ra = lambda J: 1.5 * sum(max(0.0, 0.8 * y - sd(J[j], J[j + 1])) for j in (0, 1))
    for op in range(-10, 61, 10):                              # cuánto se opone y cuánto cruza la base; lo demás, hasta tocar. Sobre algo liso puede abrirse más: se tumba al lado de los otros
        for x1 in range(-45 if plana else -15, 36, 10):
            J, E = _dedo(m, "thumb"); J, E = _dobla(J, E, 0, 2, s * op); J, E = _dobla(J, E, 0, 0, x1); J, E, g2 = _tope(sd, J, E, 1, 58, y); J, E, g3 = _tope(sd, J, E, 2, 68, y); no = abs(sd(J[2], J[3]) - y) + ra(J) + 0.00006 * (abs(op - 25) + abs(x1 - 5))
            if mejor is None or no < mejor[0]: mejor = (no, [(float(x1), float(s * op)), (g2, 0.0), (g3, 0.0)])
    r["thumb"] = mejor[1]; return r


def _pinza(t, l, radio):
    """Algo pequeño entre la yema del índice, con el corazón al lado, y la del pulgar. Devuelve los nudillos y dónde queda su centro, con la mano en reposo."""
    m, k, s = t.mano[l], t.k, 1 if l == "L" else -1; r = {n: [(a, 0.0), (b, 0.0), (c, 0.0)] for n, a, b, c in (("f_index", 44, 42, 16), ("f_middle", 50, 46, 18), ("f_ring", 60, 62, 30), ("f_pinky", 64, 66, 34))}; J, E = _dedo(m, "f_index")
    for j, (a, _) in enumerate(r["f_index"]): J, E = _dobla(J, E, j, 0, a)
    u = _une(J[3] - J[2]); pa = _une(np.cross(E[2][:, 0], u)); pa = pa if pa @ m.n > 0 or pa @ -m.f > 0 else -pa; yema = J[3] - 0.30 * (J[3] - J[2]) + pa * YEMA["f_index"] * k; c = yema + pa * radio; meta = c + pa * (radio + YEMA["thumb"] * k); mejor = None
    for op in range(-20, 71, 10):
        for x1 in range(-20, 51, 10):
            J1, E1 = _dedo(m, "thumb"); J1, E1 = _dobla(J1, E1, 0, 2, s * op); J1, E1 = _dobla(J1, E1, 0, 0, x1)
            for g2 in range(-10, 56, 11):
                J2, E2 = _dobla(J1, E1, 1, 0, g2)
                for g3 in range(-10, 61, 14):
                    J3, _ = _dobla(J2, E2, 2, 0, g3); no = float(np.linalg.norm(J3[3] - 0.30 * (J3[3] - J3[2]) - meta)) + 0.00004 * (abs(op - 25) + abs(x1) + abs(g2 - 15) + abs(g3 - 15))
                    if mejor is None or no < mejor[0]: mejor = (no, [(float(x1), float(s * op)), (float(g2), 0.0), (float(g3), 0.0)])
    r["thumb"] = mejor[1]; return r, c


def _al_canto(t, l, q, e):
    """La mano que pinza algo plano por su borde: (la muñeca, el giro de la mano, los nudillos). La yema del índice, por una cara; la del pulgar, por la otra; y la última falange, del borde hacia dentro."""
    ca = (id(t), l, round(q["radio"] * e, 4)); _PINZAS[ca] = _PINZAS.get(ca) or (*_pinza(t, l, q["radio"] * e), t); nu, c, _ = _PINZAS[ca]; m = t.mano[l]; J, E = _dedo(m, "f_index")
    for j, (a, _) in enumerate(nu["f_index"]): J, E = _dobla(J, E, j, 0, a)
    u = _une(J[3] - J[2]); pa = _yema_hacia(m, J, E, u); F, N = giro(l, q); A = tri(F, N) @ tri(u, pa).T; return np.array(q["p"], float) * e - A @ (c - t.muneca[l]), A, nu


def _detras(t, l, W, A, dist, como, N, p, F):
    """Los otros tres dedos, por detrás de lo que pinzan el índice y el pulgar: como el índice, pero cada uno doblado lo que le haga falta para apoyarse sin cruzarlo. Cerrarlos uno a uno, como en una barra, los mete por el borde. `N`: hacia el pulgar. `F`: del borde hacia dentro, y ninguno entra por ahí más que el índice: se coge por el margen, sin tapar lo que lleva impreso. Y el que pase del borde, por la cara del índice: por la del pulgar taparía lo impreso, y así no coge nadie una hoja."""
    m, o, r = t.mano[l], t.muneca[l], {}; an = [np.arange(max(-14, a - 40), min(c, a + 42), 7.0) for (a, _), c in zip(como, (88, 104, 72))]; u = np.linspace(0.12, 1, 8)[:, None]
    for n in DEDOS[1:4]:
        J0, E0 = _dedo(m, n); y = YEMA[n] * t.k; P, G = [], []
        for a in an[0]:
            J1, E1 = _dobla(J0, E0, 0, 0, a)
            for b in an[1]:
                J2, E2 = _dobla(J1, E1, 1, 0, b)
                for c in an[2]: J3, _ = _dobla(J2, E2, 2, 0, c); P.append(np.concatenate([J3[j] + (J3[j + 1] - J3[j]) * u for j in range(3)])); G.append((a, b, c))
        P, G = W + (np.array(P) - o) @ A.T, np.array(G); d = dist(P.reshape(-1, 3)).reshape(len(P), -1) - y; no = 6 * np.maximum(0, -d.min(1)) + 0.5 * np.maximum(0, (P[:, -8:] - p) @ N + 0.004).max(1) + 5 * np.maximum(0, np.minimum((P - p) @ N + y, (P - p) @ F + 0.016)).max(1) + 4 * np.maximum(0, (P[:, -8:] - p) @ F - 0.006).max(1) + np.abs(d[:, -4:].min(1)) + 0.00005 * np.abs(G - [a for a, _ in como]).sum(1); r[n] = [(float(x), 0.0) for x in G[int(no.argmin())]]
    return r


def _sueltos(t, l, W, A, dist):
    """El anular y el meñique, cuando algo menudo se coge con tres dedos: a medio cerrar, o recogidos lo que haga falta para no tocarlo. Tiesos señalan, y en puño lo tapan."""
    m, o, r = t.mano[l], t.muneca[l], {}; u = np.linspace(0.05, 1, 8)[:, None]
    for n, base in (("f_ring", (42, 46, 24)), ("f_pinky", (36, 42, 22))):
        for mas in (0, 12, 24, 36, 48):
            an = [min(c, a + mas * b) for a, b, c in zip(base, (0.7, 1.0, 0.6), (80, 98, 60))]; J, E = _dedo(m, n)
            for j, a in enumerate(an): J, E = _dobla(J, E, j, 0, a)
            r[n] = [(float(a), 0.0) for a in an]
            if float(dist(W + (np.concatenate([J[j] + (J[j + 1] - J[j]) * u for j in range(3)]) - o) @ A.T).min()) - YEMA[n] * t.k > 0.003: break
    return r


def _yema_hacia(m, J, E, u): pa = _une(np.cross(E[2][:, 0], u)); return pa if pa @ m.n > 0 or pa @ -m.f > 0 else -pa      # hacia dónde mira la yema de un dedo ya doblado


def apunta(t, l, cosa, q, e=1.0):
    """Dónde cae la muñeca y cómo gira la mano en ese agarre, sin cerrar los dedos: para comparar muchas maneras de cogerla."""
    if q["tipo"] == "canto": W, A, _ = _al_canto(t, l, q, e); return SimpleNamespace(W=W, A=A, F=A @ t.mano[l].f, N=A @ t.mano[l].n)
    s, (F, N), m = TIPOS[q["tipo"]]["sobre"], giro(l, q), t.mano[l]; r = q["radio"] * e if s == "barra" else 0.0; p = np.array(q["p"], float) * e; A = tri(F, N) @ tri(m.f, m.n).T
    if s != "yemas": return SimpleNamespace(W=p + muneca(t, l, guia(l, F, N), r), A=A, F=F, N=N)
    ca = (id(t), l, round(q["radio"] * e, 4)); _PINZAS[ca] = _PINZAS.get(ca) or (*_pinza(t, l, q["radio"] * e), t); return SimpleNamespace(W=p - A @ (_PINZAS[ca][1] - t.muneca[l]), A=A, F=F, N=N)


_HECHAS, _PINZAS = {}, {}      # lo ya calculado, cada cosa con su cuerpo: si se borrara, otro de otra talla podría estrenar su `id` y llevarse su agarre


def mano(t, l, cosa, q, e=1.0, crudo=False):
    """Cómo coge la mano `l` de ese cuerpo la cosa por ese punto, con la cosa a escala `e`: dónde va la muñeca (`W`) y el Empty que la lleva (`G`, `M`, `r`), hacia dónde van los dedos y la palma (`F`, `N`), y los nudillos cerrados (`nu`). En los ejes de la cosa. `crudo`: sin lo aprendido."""
    ca = (id(t), l, tuple(cosa["tam"]), cosa.get("grueso"), id(cosa.get("forma_de_verdad")), repr(sorted((k, v) for k, v in q.items())), round(e, 3), repr(a := None if crudo else ajuste(cosa.get("nombre") or cosa.get("objeto"), q)))
    if ca not in _HECHAS: _HECHAS[ca] = _retoca(t, _mano(t, l, cosa, q, e), a), t, cosa.get("forma_de_verdad")
    return _HECHAS[ca][0]


AJUSTES = {}      # lo aprendido de los agarres que el revisor encontró mal y ya se corrigieron: {"categorias": {"cilindrico": {"palma_mm": …, "cierre": {dedo: grados}, "mueve": [mm × 3, grados × 3]}}, "objetos": {"botella": {"cilindrico": …}}}. Lo guarda y lo da herramientas/memoria.py
CLASE = {"gancho": "asa", "volante": "asa", "pinza": "pinza", "canto": "pinza", "puno": "cilindrico", "gatillo": "cilindrico", "dos_manos": "cilindrico", "lados": "palma", "palma": "palma", "apoyada": "palma"}      # las tres maneras de coger de las que se aprende (con asa, en pinza, rodeándola) y la de llevar algo en la palma
REPARTE = {False: (0.5, 1.0, 0.8), True: (0.4, 1.0, 1.0)}      # de los grados que se cierra o se abre de más un dedo, los de cada nudillo; y los del pulgar


def nombre_de(x): return re.sub(r"_\d+$", "", re.sub(r"[^a-z0-9]+", "_", _llano(re.sub(r"\.\d+$", "", str(x or "")))).strip("_"))      # «Botella.001» y «botella 2» son la misma cosa


def ajuste(nombre, q):
    """Lo aprendido para coger eso: de esa misma cosa, si ya falló y se corrigió; si no, de su categoría, que así acierta con una que nadie ha cogido aún. Lo de la categoría no toca a lo que la casa ya sabe coger (`COSAS`)."""
    n = nombre_de(nombre); c = q.get("clase") or CLASE.get(q["tipo"]); o = (AJUSTES.get("objetos") or {}).get(n) or {}; return o.get(c) or (None if n in COSAS else (AJUSTES.get("categorias") or {}).get(c))


def _retoca(t, R, a):
    """Ese agarre, con la palma y los dedos corregidos por lo aprendido: `palma_mm`, lo que se separa la palma (en negativo, lo que se arrima); `cierre`, grados de más por dedo."""
    if not a: return R
    if a.get("mueve"): R = mueve(R, np.stack([R.F, R.N, np.cross(R.F, R.N)], 1) @ np.array(a["mueve"][:3], float) / 1000 * t.k, a["mueve"][3:], t)
    v = -R.N * float(a.get("palma_mm") or 0) / 1000 * t.k; R = SimpleNamespace(**{**vars(R), "W": R.W + v, "G": R.G + v, "nu": dict(R.nu)})
    for n, g in (a.get("cierre") or {}).items(): R.nu[n] = cerrado(R.nu[n], n, g)
    return R


def mueve(G, va, gira, t):
    """Ese agarre con la mano corrida `va` metros y girada `gira` grados (en sus ejes: dedos, palma y a lo ancho) alrededor de lo que coge."""
    X = np.stack([G.F, G.N, np.cross(G.F, G.N)], 1); ej = np.eye(3); R = X @ _eje(ej[2], gira[2]) @ _eje(ej[1], gira[1]) @ _eje(ej[0], gira[0]) @ X.T; o = G.W + G.F * 0.09 * t.k + G.N * 0.02 * t.k; pon = lambda p: o + R @ (p - o) + va
    return SimpleNamespace(**{**vars(G), "W": pon(G.W), "G": pon(G.G), "A": R @ G.A, "F": R @ G.F, "N": R @ G.N, "M": R @ G.M, "nu": dict(G.nu)})


def cerrado(nu, n, g): nu = np.array(nu, float); nu[..., 0] += float(g) * np.array(REPARTE[n == "thumb"]); return nu      # los nudillos de ese dedo, `g` grados más cerrados


def _mano(t, l, cosa, q, e):
    T, F, N = TIPOS[q["tipo"]], *giro(l, q)
    if T["sobre"] == "canto":                                  # y los otros tres, por detrás hasta apoyarse: el corazón, el anular y el meñique no la cruzan
        W, A, nu = _al_canto(t, l, q, e); nu = {**nu, **_detras(t, l, W, A, lejos(cosa, q, e), nu["f_index"], N, np.array(q["p"], float) * e, F)}; m = t.mano[l]; F, N = A @ m.f, A @ m.n; M = guia(l, F, N); w = muneca(t, l, M, 0.0); R = SimpleNamespace(W=W, G=W - w, M=M, r=0.0, F=F, N=N, A=A, nu={n: np.array(v, float) for n, v in nu.items()}, tipo=q["tipo"]); return R
    M = guia(l, F, N); r = q["radio"] * e if T["sobre"] == "barra" else 0.0; p = np.array(q["p"], float) * e; m = t.mano[l]; A = tri(F, N) @ tri(m.f, m.n).T; w = muneca(t, l, M, r)
    if T["sobre"] == "yemas":
        nu, c = _pinza(t, l, q["radio"] * e); W = p - A @ (c - t.muneca[l])
        if q.get("sueltos"): nu = {**nu, **_sueltos(t, l, W, A, lejos(cosa, q, e))}
    elif T["sobre"] == "barra":
        W = p + w; d = lejos(cosa, q, e); cerca = lambda: cierra(t, l, W, A, d, T.get("pulgar", True), T.get("indice", 1.0), cosa.get("blando", 0.0) * e); nu = cerca()
        if q["tipo"] == "gancho":                              # un asa es corta: se centran en ella los cuatro dedos y no el corazón, que dejaría el meñique en la curva
            eje = _une(np.array(q["eje"], float))
            for _ in range(2): x = [float(((np.array(P)[1:] - p) @ eje).mean()) for n, P in yemas(t, l, W, A, nu).items() if n != "thumb"]; W = W - eje * (min(x) + max(x)) / 2; nu = cerca()
    else:                                                      # la palma, puesta en la superficie; se separa lo justo para que ningún dedo se meta en ella
        d, b = lejos(cosa, q, e), cosa.get("blando", 0.0) * e
        for _ in range(6): p = p + N * float(d(p))
        hay = []
        for r in np.arange(0.0, 0.034, 0.003) * t.k:
            w = muneca(t, l, M, r); W = p + w; nu = cierra(t, l, W, A, d, blando=b, plana=True); hay.append((max(0.0, -0.0025 * t.k - b - min(_toca(t, l, W, A, nu, d, 1).values())) + 0.25 * r, r, w, W, nu))
            if hay[-1][0] <= 0.25 * r: break
        _, r, w, W, nu = min(hay, key=lambda h: h[0])
    return SimpleNamespace(W=W, G=W - w, M=M, r=r, F=F, N=N, A=A, nu={n: np.array(v, float) for n, v in nu.items()}, tipo=q["tipo"])


ABIERTA = {"f_index": [(2, 0), (10, 0), (5, 0)], "f_middle": [(0, 0), (11, 0), (6, 0)], "f_ring": [(3, 0), (13, 0), (7, 0)], "f_pinky": [(7, 0), (16, 0), (8, 0)], "thumb": [(-8, 6), (6, 0), (4, 0)]}      # la mano que va a coger algo: abierta, pero no tiesa


def abierta(l): s = 1 if l == "L" else -1; return {n: np.array([(a, s * b) for a, b in v], float) for n, v in ABIERTA.items()}


def yemas(t, l, W, A, nu):
    """Las falanges de esa mano con esos nudillos, en los ejes de la cosa: {dedo: los cuatro puntos}. Para medir."""
    r = {}
    for n in DEDOS:
        J, E = _dedo(t.mano[l], n)
        for j, (x, z) in enumerate(nu[n]): J, E = _dobla(*(_dobla(J, E, j, 2, z) if z else (J, E)), j, 0, x)
        r[n] = W + (np.array(J) - t.muneca[l]) @ A.T
    return r


def _toca(t, l, W, A, nu, d, base=0): return {n: float(min(d(P[j] + (P[j + 1] - P[j]) * TROZO).min() for j in range(base if n == "thumb" else 0, 3))) - YEMA[n] * t.k for n, P in yemas(t, l, W, A, nu).items()}      # `base` 1: sin contar la del pulgar, que es carne blanda y se aplasta contra lo liso


def toca(t, l, cosa, q, e=1.0):
    """Lo que hay que saber de un agarre: {dedo: (a cuánto queda de la cosa lo que más se acerca, contando lo que abulta)}, en metros; en negativo, lo que se mete en ella."""
    g = mano(t, l, cosa, q, e); return _toca(t, l, g.W, g.A, g.nu, lejos(cosa, q, e), int(TIPOS[q["tipo"]]["sobre"] == "plano"))


def gira(cosa, vuelta):
    """La misma cosa, cogida desde otro lado: los puntos girados `vuelta` grados alrededor de su eje."""
    if not vuelta: return cosa
    R = np.round(_eje(np.array([0, 0, 1.0]), float(vuelta)), 9); v = lambda x: None if x is None else tuple(float(y) for y in R @ np.array(x, float)); x, y, z = cosa["tam"]; return {**cosa, "puntos": [{**q, **{k: v(q[k]) for k in ("p", "palma", "eje", "dedos")}} for q in cosa["puntos"]]}


# ---- lo que no trae sus puntos
DENSIDAD = {"herramienta": 900, "construccion": 1100, "industria": 600, "naturaleza": 500, "urbano": 400, "interior": 250, "vehiculos": 300}      # kilos por metro cúbico de lo que ocupa, a ojo, contando los huecos


def calcula(v, categoria="", nombre=""):
    """De los puntos de una malla y su categoría, por dónde cogerla: un asa si la tiene arriba, un puño si es un palo, con dos dedos si es menuda, las dos manos a los lados si cabe entre los brazos, y si no, la mano puesta encima. Devuelve lo mismo
    que una línea de `COSAS`, o None si no hay por dónde (un camión)."""
    v = np.asarray(v, float); v = v - [0, 0, v[:, 2].min()]; a, b = v.min(0), v.max(0); tam = b - a; c = (a + b) / 2; orden = np.argsort(tam); fino, medio, largo = tam[orden]; D = DENSIDAD.get(categoria, 400); V = float(np.prod(np.maximum(tam, 0.01))); peso = TP.kilos(nombre) or float(np.clip(V * D * 0.5 / (1 + (2.2 * V if categoria in ("", "interior") else 0)), 0.05, 400)); base = dict(objeto=nombre, dicen=(), peso=round(peso, 2), tam=tuple(round(float(x), 3) for x in tam), gira=2, calculado=True)
    alto = v[v[:, 2] > b[2] - 0.10 * max(0.25, tam[2])]; q = np.ptp(alto, 0)
    if 0.10 < tam[2] < 0.9 and len(alto) > 6 and min(q[:2]) < 0.045 and 0.05 < max(q[:2]) < 0.75 * max(tam[:2]) + 0.02 and min(tam[:2]) > 0.08:      # arriba queda algo estrecho y tumbado: un asa
        cima = alto[alto[:, 2] > b[2] - 0.03]; m = cima.mean(0); e = int(np.argmax(np.ptp(cima, 0)[:2])); r = float(np.clip(np.ptp(cima, 0)[1 - e] / 2, 0.005, 0.02)); eje = (1, 0, 0) if e == 0 else (0, 1, 0); return {**base, "lleva": "colgando", "puntos": [punto("gancho", (round(float(m[0]), 3), round(float(m[1]), 3), round(float(b[2]) - r, 3)), (0, 1, 0) if e == 0 else (1, 0, 0), eje=eje, radio=r)]}
    u = v[:, orden[2]] - a[orden[2]]; en = [v[(u > largo * i / 12) & (u <= largo * (i + 1) / 12)][:, orden[:2]] for i in range(3, 10)]; grueso = float(np.median([max(np.ptp(x, 0)) for x in en if len(x) > 2] or [9.0]))
    if largo > 0.5 and grueso < 0.07 and medio >= 0.09:        # algo con mango: una escoba, un remo
        eje = np.eye(3)[orden[2]]; M = np.concatenate(en); p = np.zeros(3); p[orden[:2]] = np.median(M, 0); p[orden[2]] = a[orden[2]] + 0.60 * largo; de, al = p.copy(), p.copy(); de[orden[2]], al[orden[2]] = a[orden[2]] + 0.3 * largo, b[orden[2]] - 0.05; r = round(grueso / 2, 4); f = lambda q: tuple(round(float(x), 3) for x in q)
        return {**base, "peso": round(min(peso, 1.2 + largo), 2), "gira": 1, "lleva": "hombro" if largo > 0.8 else "mano", **({"barra": (f(de), f(al), r)} if orden[2] == 2 else {}), "puntos": [punto("puno", f(p), (0, -1, 0) if orden[2] == 2 else (0, 0, -1), eje=f(eje), radio=r)]}
    if medio < 0.09 and largo > 2.2 * medio:                   # un palo: por donde pesa
        eje = np.eye(3)[orden[2]]; z = v @ eje; p = c + eje * (np.median(z) - c @ eje); r = float(np.clip((fino + medio) / 4, 0.004, 0.04)); otro = np.array([0, -1.0, 0]) if abs(eje[1]) < 0.5 else np.array([1.0, 0, 0]); return {**base, "gira": 0 if orden[2] == 2 else 2, "lleva": "mano" if largo < 0.8 else "hombro", **({"gira": 1, "barra": (tuple(float(round(x, 3)) for x in p - eje * 0.3 * largo), tuple(float(round(x, 3)) for x in p + eje * 0.4 * largo), round(r, 4))} if orden[2] == 2 and largo >= 0.8 else {}), "puntos": [punto("pinza" if r < 0.007 or largo < 0.16 and fino < 0.014 else "puno", tuple(round(float(x), 3) for x in p), tuple(float(x) for x in otro), eje=tuple(float(x) for x in eje), radio=round(min(r, fino / 2) if largo < 0.16 else r, 4))]}
    if largo < 0.13: return {**base, "gira": 0, "lleva": "mano", "puntos": [punto("puno" if medio > 0.035 else "pinza", tuple(round(float(x), 3) for x in c), (0, -1, 0), eje=(0, 0, 1), radio=round(float(np.clip(medio / 2, 0.003, 0.045)), 4))]}
    if fino < 0.17 and 0.20 < medio < 0.85 and largo > 0.72 and peso < 40:      # plano y largo: bajo el brazo, por donde esté su canto a media altura, que no tiene por qué ser tan grueso como la caja que lo rodea
        f, an, la = orden; M = v[(np.abs(v[:, la] - c[la]) < 0.18 * largo) & (np.abs(v[:, an] - c[an]) > 0.5 * medio - 0.16)][:, f]; M = M - (0 if f == 2 else c[f]); base = {**base, **({"grueso": (round(float(M.min()), 3), round(float(max(M.max(), M.min() + 0.012)), 3))} if len(M) > 5 and np.ptp(M) < 0.92 * fino else {})}
        return {**base, "lleva": "costado", "puntos": [costado(base)[l][1] for l in "LR"]}
    ancho = tam[0] if tam[0] <= tam[1] * 1.05 or tam[0] < 0.75 else tam[1]; vuelta = ancho != tam[0]
    if 0.08 < ancho < 0.80 and tam[2] < 1.1 and peso < 26:
        z = float(np.clip(0.28 * tam[2], 0.03, 0.30)); R = {**base, "lleva": "delante", "puntos": _dos("lados", (round(float(ancho) / 2, 3), 0.0, round(z, 3)), (-1, 0, 0), dedos=_abajo)}
        return gira(R, 90) if vuelta else R
    if tam[2] < 1.6 and peso < 400:                            # se empuja por detrás: con las manos en el canto de arriba si está a mano, y si no en su cara, con los dedos hacia arriba, o hacia abajo si es bajo y hay que doblarse
        z = v[(v[:, 1] > b[1] - 0.12) & (np.abs(v[:, 0] - c[0]) < 0.35), 2]; z = float(z.max()) if len(z) else float(tam[2]); x, y = round(min(0.22, float(tam[0]) / 2 - 0.02), 3), round(float(b[1]), 3)
        por = _dos("apoyada", (x, round(y - 0.045, 3), round(z, 3)), (0, 0, -1), dedos=(0, -1, 0)) if 0.5 < z < 1.3 else _dos("apoyada", (x, y, round(min(0.85 * z, 1.18), 3)), (0, -1, 0), dedos=(0, 0, 1) if z > 1 else (0, 0, -1))
        return {**base, "lleva": "empuja", **({"entre_dos": "puntas", "puntas": _puntas(v, tam)} if peso < 150 else {}), "puntos": por}
    return None


def de(nombre, ficha=None, puntos=None, avisos=None):
    """Lo que se sabe de cómo coger algo: de `COSAS`; de lo que diga su ficha de la librería; o medido de su malla (`puntos`). `None`, no se puede."""
    avisos = [] if avisos is None else avisos; n = nombre if nombre in COSAS else next((k for k, d in COSAS.items() if d["objeto"] == nombre), None) or busca(nombre)
    if n and (not ficha or COSAS[n]["objeto"] == nombre): return {**COSAS[n], "nombre": n}
    if ficha and (c := ficha.get("coge")): return {**dict(gira=2, lleva="delante", dicen=()), **c, "nombre": nombre}
    c = calcula(puntos, (ficha or {}).get("categoria", ""), nombre) if puntos is not None and len(puntos) else None
    if c: avisos.append(f"«{nombre}» no dice por dónde se coge: se ha medido y va {'del asa' if c['puntos'][0]['tipo'] == 'gancho' else 'bajo el brazo' if c['lleva'] == 'costado' else 'por los lados' if c['puntos'][0]['tipo'] == 'lados' else 'empujándolo' if c['lleva'] == 'empuja' else 'en el puño'}, con {c['peso']:g} kg. Si no es así, apúntalo en agarres.py"); return {**c, "nombre": nombre}
    if n: return {**COSAS[n], "nombre": n}
    return None
