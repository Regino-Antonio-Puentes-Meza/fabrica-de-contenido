"""Las piezas de «Semillas»: los muñecos lisos y mates, hechos de brotes, bellotas y vainas (`"acabado": "liso"` en la ficha).

Son personajes como los de fieltro (mismo esqueleto, mismas caras, mismas poses), y además aquí hay gente y robots, y se les puede cambiar de ropa y
de peinado: cada prenda es el propio cuerpo engordado y recortado, así que vale para todos, el flaco y el barrigón, y también para un animal. La ropa
va por sitios (`ROPA`: abajo, arriba, encima, gorro, cuello y cara) y cada sitio lleva su color, con su mismo nombre en `colores`: teñir una prenda no
pide rehacer el modelo. Los pies y las manos salen del cuerpo (`piernas.pie`, `brazos.tipo`), con los colores que diga la ficha.

`piezas.py` apunta todo esto en sus registros. La firma de la casa, lo torcido, también va aquí a la derecha de quien mira: el brote, la oreja, la
boina, la antena.
"""
from __future__ import annotations

import numpy as np
from piezas import _ejes, _en_el_suelo, _hueso_cola, _hueso_copete, _huesos_mano, _oreja, _u, h_ninguno, lado
from volumen import A, Vol, a_ras, al_frente, bola, corta, curva, distancia, engorda, giro, huevo, junto, lados, pon, suave, surco, tubo, une


# ---------------------------------------------------------------- lo que se repite
def hoja(largo, ancho, dobla=0.0, grueso=0.015, panza=0.42, canal=0.0035, comba=0.5):
    """Una hoja o un pétalo: dos arcos que acaban en punta, con su nervio. Sale del origen hacia arriba. `dobla`, cuánto se va la punta de lado;
    `panza`, a qué altura es más ancha; `comba`, cuánto se ahueca hacia quien mira."""
    b, w = largo / 2, ancho / 2; r = (b * b + w * w) / (2 * w); d = r - w; g = grueso * 0.42

    def f(P):
        t = P[:, 1] / largo; x = P[:, 0] - dobla * np.clip(t, 0, 1.1) ** 2; y = np.where(t < panza, t / panza * 0.5, 0.5 + (t - panza) / (1 - panza) * 0.5) * largo - b; px, py = np.abs(x), np.abs(y)
        a = np.where((py - b) * d > px * b, np.hypot(px, py - b), np.hypot(px + d, py) - r) + g; z = np.abs(P[:, 2] - comba * x * x) - grueso / 2 + g
        return np.minimum(np.maximum(a, z), 0) + np.hypot(np.maximum(a, 0), np.maximum(z, 0)) - g + canal * np.exp(-(x / 0.0032) ** 2) * (P[:, 2] > 0) * (py < b * 0.84)
    return Vol(distancia(f), [min(0, dobla) - w - 0.01, -0.01, -grueso], [max(0, dobla) + w + 0.01, largo + 0.01, grueso + comba * w * w])


def _fi(P): return np.arctan2(P[:, 0], P[:, 2])                # el ángulo alrededor del cuerpo: 0, de frente


def _faldon(T, y0, y1, ancho, gordo, olas=7, hondo=0.030, hueco=False):
    """Lo que cae desde `y0` hasta `y1` abriéndose: `ancho`, cuántas veces lo que mide la cadera. Acaba en pétalos (`olas`)."""
    a0, a1 = T.W(y0) + gordo, T.r[0] * ancho; k = float(T.r[2] / T.r[0])
    R = lambda y: a0 + (a1 - a0) * np.sin(np.clip((y0 - y) / (y0 - y1), 0, 1) * np.pi / 2)

    def g(P):
        r = np.hypot(P[:, 0], P[:, 2] / k); d = (r - R(P[:, 1])) * 0.86
        return np.abs(d) - 0.012 if hueco else d
    m = max(a0, a1) + 0.02; v = Vol(g, (-m, y1 - 0.02, -m), (m, y0 + 0.03, m)); surcado = surco(v, lambda P: np.sin(olas / 2 * _fi(P)) * 0.055, 0.005 * (olas > 0), 0.010)
    return corta(surcado, lambda P: np.maximum(P[:, 1] - y0, y1 + hondo * np.abs(np.sin(olas / 2 * _fi(P))) ** 0.8 - P[:, 1]), 0.012)


def _talle(T, gordo, bajo, alto=None):
    """El tronco engordado, desde la altura `bajo` (de -1 a 1, en medios troncos) hasta el cuello."""
    y0, y1 = T.yc + bajo * T.r[1], T.cue_y + 0.02 if alto is None else T.yc + alto * T.r[1]; return corta(engorda(T.torso, gordo), lambda P: np.maximum(y0 - P[:, 1], P[:, 1] - y1), 0.012)


def _abierta(T, ancho=0.030, abre=0.55):
    """El hueco de una chaqueta abierta: estrecho en la cintura, y más hacia arriba y hacia abajo."""
    y = T.yc - 0.10 * T.r[1]; k = T.r[0] / 0.185; return lambda P: np.where(P[:, 2] > 0, ancho * k + abre * k * np.abs(P[:, 1] - y) ** 1.15 - np.abs(P[:, 0]), -9)


def _pon(T, n, v, p, sitio, huesos=None, paso=0.0088, cabeza=False, clave="color"): return T.m.pieza(n, v, p.get(clave, sitio), huesos or T.bajos, paso, cabeza=cabeza)


def _con_mangas(T, n, v, m, gordo, p, sitio, paso=0.0088):
    """El tronco de una prenda y sus mangas, en dos piezas: con los brazos en la misma, al levantar uno se llevaba detrás el costado del vestido."""
    _pon(T, n, v, p, sitio, T.tronco, paso); T.fuera.append(v)
    if m: h = [corta(engorda(T.bra[s > 0], gordo * 0.72), lambda P, s=s: (P - T.hombro[s]) @ T.dir[s] - m * T.La, 0.010) for s in (-1, 1)]; _pon(T, n + "_mangas", une(*h), p, sitio, T.tronco[2:] + [f"{b}_{l}" for b in ("brazo", "ante") for l in "id"], paso)


# ---------------------------------------------------------------- los cuerpos y las cabezas
CUERPOS = {                                                  # como los de piezas.py; `n`: 2 redondo, y más, hacia la caja
    "brote": dict(r=(0.112, 0.190, 0.100), ancho=((-1, 1.05), (-.45, 1.12), (.1, .98), (.6, .80), (1, .60)), sube=0.80, hombro=0.66, pierna=0.370, cadera=0.060, grueso=0.76, brazo=0.74, largo=1.16),
    "tallo": dict(r=(0.130, 0.235, 0.112), ancho=((-1, 1.02), (-.45, 1.04), (.05, .94), (.55, 1.0), (1, .62)), sube=0.80, hombro=0.62, pierna=0.470, cadera=0.066, grueso=0.92, brazo=0.86, largo=1.36),
    "bellota": dict(r=(0.185, 0.285, 0.162), ancho=((-1, .92), (-.45, 1.14), (0, 1.05), (.5, .84), (1, .56)), sube=0.755, hombro=0.48, pierna=0.440, cadera=0.080, grueso=1.12, brazo=1.02, largo=1.34, panza=(0, -.19, .52, .81, .58, .68)),
    "cachorro": dict(r=(0.112, 0.190, 0.104), ancho=((-1, 1.0), (-.45, 1.18), (.2, .92), (1, .56)), sube=0.605, hombro=0.52, pierna=0.240, cadera=0.056, grueso=0.78, brazo=0.72, largo=1.06),
    "vaina": dict(r=(0.150, 0.190, 0.130), ancho=((-1, .84), (-.3, 1.06), (.4, 1.0), (1, .74)), sube=0.82, hombro=0.44, pierna=0.240, cadera=0.072, grueso=0.72, brazo=0.66, largo=1.08, n=2.2),
}


def _zorro(v, e):
    """El hocico y los mofletes en punta, fundidos con la cabeza: vistos de frente hacen un corazón."""
    return une(v, tubo(A([(0, -0.062, 0.08), (0, -0.072, 0.20), (0, -0.060, 0.285)]) * e, A([0.108, 0.076, 0.046]) * e), lados(lambda s: tubo(A([(s * 0.150, -0.030, 0.02), (s * 0.220, -0.045, 0.0), (s * 0.285, -0.020, -0.02)]) * e, A([0.090, 0.050, 0.010]) * e)), k=0.06 * e)


CABEZAS = {                                                  # y además: `frente`, a qué altura nace el pelo · `boca` y `nariz`, dónde van si no las pone un hocico
    "tulipan": dict(r=(0.250, 0.250, 0.232), ancho=((-1, .84), (-.5, 1.08), (0, 1.03), (.5, .82), (1, .50)), moflete=(0.130, -0.090, 0.115, 0.110, 0.100, 0.100), sube=0.93, frente=0.146, boca=(-0.122, 0.060, 0.066), nariz=(-0.070, 0.0185, 0.015, 0.014), cara=dict(ojo=(0.100, -0.012, 0.058, 0.066), rubor=(0.172, -0.088))),
    "almendra": dict(r=(0.206, 0.236, 0.200), ancho=((-1, .74), (-.55, .98), (0, 1.06), (.5, .92), (1, .66)), moflete=(0.100, -0.082, 0.098, 0.086, 0.086, 0.088), sube=0.92, frente=0.142, boca=(-0.120, 0.052, 0.058), nariz=(-0.058, 0.0195, 0.0165, 0.016), cara=dict(ojo=(0.084, 0.010, 0.048, 0.055), rubor=(0.142, -0.066))),
    "bellota": dict(r=(0.222, 0.265, 0.222), ancho=((-1, 1.0), (-.55, 1.18), (-.1, 1.05), (.4, .84), (1, .66)), moflete=(0.135, -0.115, 0.100, 0.115, 0.100, 0.100), sube=0.925, frente=0.180, boca=(-0.158, 0.050, 0.056), nariz=(-0.040, 0.030, 0.026, 0.024), cara=dict(ojo=(0.083, 0.050, 0.041, 0.046), rubor=(0.172, -0.030))),
    "corazon": dict(r=(0.238, 0.205, 0.200), ancho=((-1, .46), (-.55, .84), (-.1, 1.06), (.35, .97), (.7, .80), (1, .58)), moflete=None, mas=_zorro, sube=0.845, frente=0.120, boca=(-0.108, 0.044, 0.050), nariz=None, cara=dict(ojo=(0.096, 0.040, 0.056, 0.053), rubor=(0.178, -0.050))),
    "guisante": dict(r=(0.232, 0.178, 0.178), ancho=((-1, 1.0), (-.3, 1.05), (1, .84)), moflete=None, n=2.5, sube=1.20, frente=0.110, boca=(-0.072, 0.050, 0.046), nariz=None, cara=dict(ojo=(0.083, 0.010, 0.052, 0.056), rubor=(0.146, -0.052))),
}


# ---------------------------------------------------------------- narices, orejas y manos
def _sus(T, que): c = CABEZAS.get(T.f["cabeza"]["forma"]) or {}; return c.get(que)


def _boca(T):
    b = _sus(T, "boca")
    if b: T.boca = dict(zip(("y", "w", "h"), (x * T.e for x in b)))
    else: h_ninguno(T, {}); T.nariz = None


def h_naricilla(T, p):
    """Una bolita: la pone la cara, sin pieza."""
    n = _sus(T, "nariz") or (-0.066, 0.0185, 0.015, 0.014); k = T.e * float(p.get("tamano", 1)); _boca(T); T.nariz = {"y": n[0] * T.e, "w": n[1] * k, "h": n[2] * k, "alto": n[3] * k}


def h_narizota(T, p):
    """Una nariz gorda y redonda, de una pieza."""
    n = _sus(T, "nariz") or (-0.050, 0.030, 0.026, 0.024); k = T.e * float(p.get("tamano", 1)); _boca(T); z = float(al_frente(T.cab, 0, n[0] * T.e)[2]); T.m.pieza("nariz", huevo((0, n[0] * T.e, z + 0.012 * k), A([0.056, 0.056, 0.050]) * k, ancho=((-1, 1.1), (1, .75))), p.get("color", "nariz"), "cabeza", 0.0075, cabeza=True)


def h_boca(T, p): _boca(T)                                   # una boca y nada más: un robot


def h_trufa(T, p):
    """La nariz de un hocico que ya va fundido con la cabeza (`corazon`)."""
    e = T.e; _boca(T); T.m.pieza("nariz", huevo(A([0, -0.028, 0.322]) * e, A([0.034, 0.027, 0.024]) * e, ancho=((-1, .6), (.3, 1.05), (1, .9))), "nariz", "cabeza", 0.005, cabeza=True)


def _de_hoja(largo, ancho, dobla=None, grueso=0.026):
    """Una oreja con forma de hoja; con `dobla` (a qué altura, de 0 a 1), la punta cae hacia fuera."""
    h = hoja(largo, ancho, 0.0, grueso, 0.36, 0.0, 1.2)
    if dobla is None: return h
    p = A([0, largo * dobla, 0]); M = giro(-8, 0, -132); arriba = corta(h, lambda P: p[1] - 0.012 - P[:, 1], 0.012); abajo = corta(h, lambda P: P[:, 1] - p[1] - 0.012, 0.012); return une(abajo, pon(arriba, p + A([0.014, 0.004, 0.024]) - M @ p, M), k=0.026)


def o_hojas(T, p):
    """Dos hojas de punta, y la derecha, doblada."""
    e, k = T.e, float(p.get("largo", 1)); l, w = 0.33 * k * e, 0.185 * e; y0 = 0.100 * T.rc[1] / 0.205
    for s in (-1, 1):
        en, M = A([s * 0.105 * e, y0, -0.02 * e]), giro(0, 0, -s * 18); en_h = lambda t: en + M @ A([0, l * t, 0]); cae = s > 0 and p.get("firma", "doblada") == "doblada"
        v = pon(_de_hoja(l, w, 0.55 if cae else None), en, M); d = hoja(0.65 * l, 0.105 * e, 0, 0.020, 0.36, 0.0035, 1.2); d = pon(corta(d, lambda P: P[:, 1] - 0.36 * l, 0.008) if cae else d, en + M @ A([0, 0.125 * l, 0.018 * e]), M)
        _oreja(T, s, v, d, en, en_h(0.45), en_h(0.60) + A([0.09 * e, -0.02, 0.03]) if cae else en_h(1), 0.07 * e, p.get("color", "principal"), p.get("dentro", "claro"), 0.0075)


def o_humanas(T, p):
    """De persona: no se mueven con la expresión, así que van con la cabeza y sin hueso."""
    e = T.e; T.m.pieza("orejas", lados(lambda s: une(bola(a_ras(T.cab, A([s, -0.08, -0.05]))[0], A([0.032, 0.054, 0.040]) * e))), p.get("color", "piel"), "cabeza", 0.008, cabeza=True)


def o_cascos(T, p):
    """Dos auriculares: las orejas de un robot."""
    e = T.e; x = float(a_ras(T.cab, A([1, 0, 0]))[0][0]); T.m.pieza("orejas", lados(lambda s: huevo((s * (x + 0.022 * e), 0, 0), A([0.030, 0.056, 0.056]) * e)), p.get("color", "acento"), "cabeza", 0.0075, cabeza=True)


def m_manopla(T, s, p):
    """Una manopla: la palma y el pulgar. Los tres dedos van juntos, así que el motor los dobla a la vez (`manopla`, motor/src/muneco3d.js)."""
    k = 1.06 * float(p.get("mano", 1)) * (T.gb / 0.031) ** 0.35; M = _ejes(s, T.dir[s]); en = T.muneca[s] - T.dir[s] * 0.010; col = (p.get("colores") or ["principal", "principal"])[s > 0]
    v = une(bola((0, 0.030, 0), (0.036, 0.042, 0.028)), tubo([(-s * 0.020, 0.018, 0.004), (-s * 0.050, 0.042, 0.010)], [0.016, 0.0135], 6), tubo([(0, -0.030, 0), (0, 0.010, 0)], [T.gb * 0.98 / k, T.gb / k], 6), k=0.014)
    D = [((x, .030, 0), (x, .052, .002), (x, .074, .003)) for x in (s * -.018, 0, s * .018)]; hs = _huesos_mano(T, s, M, en, k, D, ((-s * .018, .016, .004), (-s * .034, .029, .007), (-s * .052, .044, .010)), .017)
    T.m.pieza("mano_" + lado(s), pon(v, en, M, k), col, ["ante_" + lado(s)] + hs, 0.0066); T.bajo["mano"] = 0.074 * k


def p_zapato(T, s, p):
    """Un zapato redondo. `calcetin`: hasta dónde sube, y entonces es una bota."""
    k = float(p.get("pie_tamano", 1)); col = (p.get("colores") or ["pies", "pies"])[s > 0]; g = T.gp / 0.0357
    v = _en_el_suelo(huevo((0, 0.030, 0.028), (0.054, 0.050, 0.082), ancho=((-1, 1), (1, .8)))); T.m.pieza("pie_" + lado(s), pon(v, T.pie[s] * A([1, 0, 1]), giro(0, s * 16), k * max(1.0, g ** 0.5)), col, "pie_" + lado(s), 0.0078)
    if p.get("calcetin"): T.limbo(s, "pierna", float(p["calcetin"]), col, 0.0)


# ---------------------------------------------------------------- lo de arriba y lo de atrás
def _cima(T, x=0.0):
    """El punto más alto de lo que lleve en la cabeza (pelo o gorro) a `x` del centro, para plantar ahí lo que le crece."""
    return a_ras(T.craneo, A([x, 1, -0.02]))[0]


def c_brote(T, p):
    """Un tallo que se vence a la derecha, con dos hojas. Le crece también a través de un gorro."""
    e, k = T.e, float(p.get("largo", 1)) * T.e; b = _cima(T, 0.16); _hueso_copete(T, b - A([0, 0.02, 0]), 0.14); f = b + A([0.047, 0.105, 0.004]) * k; tal = p.get("tallo", "tallo")
    T.m.pieza("tallo", tubo([b - A([0, 0.03, 0]), b + A([0.013, 0.063, 0]) * k, f], A([0.014, 0.0115, 0.0105]) * e, 12), tal, "copete", 0.0055, cabeza=True); o = f - A([0.004, 0.007, -0.004]) * k
    T.m.pieza("hojas", une(pon(hoja(0.215 * k, 0.108 * k, 0.075 * k), o, giro(-6, 0, -62)), pon(hoja(0.115 * k, 0.064 * k, -0.015 * k), o + A([0.002, 0, 0]), giro(-4, 0, 26))), p.get("color", "brote"), "copete", 0.0055, cabeza=True)


def c_antena(T, p):
    e, k = T.e, float(p.get("largo", 1)) * T.e; b = _cima(T, 0.38); _hueso_copete(T, b - A([0, 0.02, 0]), 0.12); P = [b + A(q) * k for q in ((0, -0.03, 0), (0.010, 0.060, 0), (0.058, 0.115, 0.004), (0.125, 0.121, 0.008))]
    T.m.pieza("antena", tubo(P, A([0.012, 0.0105, 0.010, 0.010]) * e, 18), p.get("tallo", "oscuro"), "copete", 0.006, cabeza=True); f = P[-1] + A([0.033, -0.006, 0.002]) * k; que = p.get("punta", "bola")
    v = huevo(f, A([0.043, 0.047, 0.043]) * e, ancho=((-1, .8), (1, 1))) if que == "bola" else une(*[pon(hoja(0.105 * e, 0.062 * e, 0, 0.018), P[-1], giro(-8, 0, a)) for a in (-150, -90, -30)], bola(P[-1] + A([0.006, 0, 0.006]), 0.021 * e), k=0.006)
    T.m.pieza("bola", v, p.get("color", "acento2"), "copete", 0.0062, cabeza=True)


def q_brocha(T, p):
    """De zorro: grande, y recogida a la izquierda, donde no tapa la oreja doblada."""
    k = float(p.get("largo", 1)); y0, z0 = T.L - 0.005, -T.r[2] * 0.82; ej = curva([(0, y0, z0), (-0.10 * k, y0 - 0.085 * k, z0 - 0.090 * k), (-0.255 * k, y0 - 0.060 * k, z0 - 0.105 * k), (-0.345 * k, y0 + 0.085 * k, z0 - 0.080 * k), (-0.335 * k, y0 + 0.235 * k, z0 - 0.065 * k), (-0.245 * k, y0 + 0.350 * k, z0 - 0.060 * k)], 64)
    cola = tubo(ej, A([0.030, 0.058, 0.098, 0.108, 0.076, 0.008]) * (0.35 + 0.65 * k), 64); hs = _hueso_cola(T, ej, 0.09, 4); T.m.pieza("cola", cola, p.get("color", "principal"), ["cadera"] + hs, 0.0105); yp = y0 + 0.190 * k
    if p.get("punta"): T.m.pieza("cola_punta", corta(engorda(cola, 0.011), lambda P: yp - 0.35 * (P[:, 0] + 0.33 * k) - P[:, 1], 0.016), p["punta"], hs, 0.0095)


# ---------------------------------------------------------------- el pelo: la cáscara de cada uno
def _cuero(T, gordo=0.022, vuela=0.0):
    """La cabeza engordada; con `vuela`, además se abre hacia abajo, como una campana."""
    v = T.cab; ky = T.rc[1] / 0.25; return Vol(lambda P: v(P) - gordo - vuela * suave(0.02 * ky, -0.21 * ky, P[:, 1]) * (1 - 0.5 * suave(0.05, 0.2, P[:, 2])), v.lo - gordo - vuela - 0.01, v.hi + gordo + vuela + 0.01)


def _cara_libre(T, picos=0.040, lados_=0.232, sube=0.0):
    """El hueco de la cara: positivo donde no hay pelo. El flequillo acaba en pétalos (`picos`, lo que cuelgan) y se vence a la derecha."""
    kx, h = T.rc[0] / 0.25, ((_sus(T, "frente") or 0.13) + sube) * T.e
    return lambda P: np.where(P[:, 2] > 0, np.minimum(h - picos * np.abs(np.cos(np.pi * (P[:, 0] / kx - 0.03) / 0.165)) ** 0.8 - 0.9 * P[:, 0] ** 2 - P[:, 1], (lados_ - 0.10 * np.maximum(0, P[:, 1] + 0.02)) * kx - np.abs(P[:, 0])), -9)


def _pelo(T, n, v, p, huesos="cabeza", paso=0.009, clave="pelo"): return T.m.pieza(n, v, p.get("color", clave), huesos, paso, cabeza=True)


def g_petalos(T, p):
    """Un tulipán puesto del revés: media melena abierta por la cara, con los pétalos vueltos hacia fuera. `largo`: 1, hasta la barbilla."""
    ky = T.rc[1] / 0.25; l = float(p.get("largo", 1)); base = _cuero(T, 0.022, 0.040); libre = _cara_libre(T); g = lambda P: np.maximum(libre(P), (-0.150 * l - 0.052 * np.abs(np.cos(3.5 * (_fi(P) - np.pi))) ** 0.7) * ky - P[:, 1])
    _pelo(T, "pelo", surco(corta(base, g, 0.022), lambda P: np.where((P[:, 1] > 0.10 * ky) | (P[:, 2] < 0.02), np.sin(3.5 * (_fi(P) - np.pi)) * 0.055, 9), 0.006, 0.010), p); T.craneo = une(T.cab, _cuero(T))


def _casquete(T, p, bajo=-0.06, gordo=0.022, libre=None):
    """El pelo corto: por encima de las orejas y hasta la nuca, con el flequillo en pétalos."""
    ky = T.rc[1] / 0.25; libre = libre or _cara_libre(T, 0.034, 0.200, 0.010); base = _cuero(T, gordo); y = lambda P: (bajo - 0.085 * suave(0.02, -0.12, P[:, 2]) + 0.10 * suave(0.0, 0.10, P[:, 2])) * ky
    v = surco(corta(base, lambda P: np.maximum(libre(P), y(P) - P[:, 1]), 0.018), lambda P: np.where((P[:, 1] > 0.10 * ky) | (P[:, 2] < 0.02), np.sin(3.5 * (_fi(P) - np.pi)) * 0.055, 9), 0.005, 0.010); T.craneo = une(T.cab, base); return v


def g_corto(T, p): _pelo(T, "pelo", _casquete(T, p), p)


def g_hojas(T, p):
    """Corto y de punta: tres hojas que se vencen a la derecha."""
    if _tapado(T): return g_corto(T, p)
    e = T.e; v = _casquete(T, p); b = _cima(T); R = [pon(hoja(l * e, w * e, d * e, 0.040, 0.34, 0.004, 1.4), b + A([x, dy, dz]) * e, giro(rx, 0, a)) for x, dy, dz, l, w, d, rx, a in ((-0.075, -0.035, 0.05, .135, .110, .030, 16, 26), (-0.010, -0.025, 0.06, .165, .125, .040, 18, -6), (0.062, -0.040, 0.05, .150, .115, .045, 16, -40))]
    _pelo(T, "pelo", une(v, *R, k=0.030 * e), p)


def g_largo(T, p):
    """Larga hasta los hombros o más: pétalos que caen por detrás, metidos hacia la espalda."""
    ky, kx = T.rc[1] / 0.25, T.rc[0] / 0.25; l = float(p.get("largo", 1)); base = _cuero(T, 0.022, 0.026); libre = _cara_libre(T, 0.036, 0.222); g = lambda P: np.maximum(libre(P), (-0.105 - 0.075 * suave(0.02, -0.10, P[:, 2])) * ky - P[:, 1]); y0 = -0.10 * ky
    H = [pon(hoja((0.300 - 0.05 * abs(t)) * l * ky, 0.185 * kx, 0.030 * t, 0.046, 0.40, 0.004, 1.0), (0.190 * t * kx, y0 + 0.080, -0.105 * kx - 0.055 * (1 - abs(t))), giro(172 - 4 * abs(t), 26 * t, -9 * t)) for t in (-1, -0.5, 0, 0.5, 1)]
    _pelo(T, "pelo", surco(une(corta(base, g, 0.020), *H, k=0.022), lambda P: np.where((P[:, 1] > 0.10 * ky) | ((P[:, 2] < 0.02) & (P[:, 1] > y0)), np.sin(3.5 * (_fi(P) - np.pi)) * 0.055, 9), 0.005, 0.010), p); T.craneo = une(T.cab, _cuero(T))


def g_rizos(T, p):
    """Una mora: rizos gordos por toda la cabeza. `largo`, lo que abulta."""
    e, ky = T.e, T.rc[1] / 0.25; k = float(p.get("largo", 1)); n = 96; i = np.arange(n) + 0.5; y = 1 - 2 * i / n; a = i * 2.399963; d = np.stack([np.sqrt(1 - y * y) * np.sin(a), y, np.sqrt(1 - y * y) * np.cos(a)], 1); Q = a_ras(T.cab, d); r = 0.052 * e * k; libre = _cara_libre(T, 0.0, 0.215, 0.030); fuera = libre(Q) > -0.012 if not _tapado(T) else (libre(Q) > -0.012) | (Q[:, 1] > ((_sus(T, "frente") or 0.13) * 0.52 + 0.05) * e + 0.36 * Q[:, 2]); baja = Q[:, 1] < (-0.085 - 0.05 * (Q[:, 2] < 0)) * ky
    B = [bola(q + _u(q) * r * 0.45, r * (0.92 + 0.16 * ((j * 7) % 5) / 4)) for j, q in enumerate(Q) if not fuera[j] and not baja[j]]; _pelo(T, "pelo", junto(B, 0.06), p, paso=0.0098); T.craneo = engorda(T.cab, r * (0.5 if _tapado(T) else 1.25))


def g_coletas(T, p):
    """Corto por delante y dos hojas gordas a los lados, cada una con su lazo."""
    e, l = T.e, float(p.get("largo", 1)); v = _casquete(T, p, -0.08); H, G = [], []
    for s in (-1, 1): q = a_ras(T.craneo, A([s, 0.10, -0.30]))[0]; b = q + A([s * 0.018, 0, 0]) * e; H.append(tubo([b, b + A([s * 0.070, -0.040, -0.01]) * e * l, b + A([s * 0.095, -0.150, 0]) * e * l, b + A([s * (0.075 + 0.02 * s), -0.250, 0.01]) * e * l], [(0, .024 * e), (.40, .064 * e), (.72, .050 * e), (1, .006 * e)], 26, plano=(2, .80))); G.append(bola(b, A([0.026, 0.034, 0.034]) * e))
    _pelo(T, "pelo", une(v, *H), p); T.m.pieza("gomas", une(*G), p.get("goma", "acento"), "cabeza", 0.0066, cabeza=True)


def g_rodete(T, p):
    """Recogido en un moño: un capullo en lo alto, vencido a la derecha; con gorro, en la nuca."""
    e, k = T.e, float(p.get("largo", 1)) * T.e; v = _casquete(T, p, -0.06, 0.020); b = _cima(T, 0.10); c = b + A([0.022, 0.052, -0.020]) * k if not _tapado(T) else a_ras(T.craneo, A([0.10, -0.32, -1.0]))[0] + A([0, 0, -0.035]) * k; mo = surco(huevo(c, A([0.088, 0.078, 0.084]) * k, ancho=((-1, 1.05), (1, .72))), lambda P: np.sin(2.5 * np.arctan2(P[:, 0] - c[0], P[:, 2] - c[2]) + 16 * (P[:, 1] - c[1])) * 0.05, 0.006, 0.010)
    _pelo(T, "pelo", une(v, mo, k=0.012), p)


def g_patillas(T, p):
    """Calvo por arriba, con pelo a los lados y por detrás."""
    ky = T.rc[1] / 0.265; _pelo(T, "pelo", corta(engorda(T.cab, 0.018), lambda P: np.maximum.reduce([-(P[:, 1] + 0.09 * ky), P[:, 2] + 0.005 - 0.2 * P[:, 1], P[:, 1] - 0.10 * ky]), 0.016), p)


PEINADOS = {"petalos": g_petalos, "corto": g_corto, "hojas": g_hojas, "largo": g_largo, "rizos": g_rizos, "coletas": g_coletas, "rodete": g_rodete, "patillas": g_patillas}


# ---------------------------------------------------------------- marcas: lo que es suyo y no se quita
def k_bigote(T, p):
    e, k = T.e, float(p.get("tamano", 1)); y = (T.boca["y"] / e + 0.050) * e; z = lambda x, dy: float(al_frente(T.cab, x, y + dy)[2]) + 0.014 * e
    big = lados(lambda s: tubo([(s * 0.004 * e, y + 0.013 * e, z(0.004 * e, 0.013 * e) + 0.012 * e), (s * 0.070 * k * e, y, z(s * 0.070 * k * e, 0) + 0.006 * e), (s * 0.140 * k * e, y - 0.010 * e, z(s * 0.140 * k * e, -0.010 * e)), (s * 0.198 * k * e, y + (0.016 + 0.024 * (s > 0)) * e, z(s * 0.198 * k * e, 0.02 * e) - 0.006 * e)], [(0, .012 * e), (.35, .034 * e), (.7, .024 * e), (1, .005 * e)], 26, plano=(1, .95)))
    T.m.pieza("bigote", surco(big, lambda P: P[:, 1] - y - 0.006 * e + 0.10 * np.abs(P[:, 0]) - 0.9 * np.maximum(0, np.abs(P[:, 0]) - 0.13 * k * e), 0.004, 0.005), p.get("color", "bigote"), "cabeza", 0.0065, cabeza=True)


def k_barba(T, p):
    """De oreja a oreja, abierta por la boca, y acabada en pétalos. `largo`, lo que cuelga; `mejilla`, si deja a la vista los mofletes: en una cara ancha, sin eso, parecía un antifaz."""
    e, B, l = T.e, T.boca, float(p.get("largo", 1)); y1 = B["y"] + 0.040 * e; hueco = lambda P: np.where(P[:, 2] > 0, (1 - np.hypot(P[:, 0] / (B["w"] * 1.42), (P[:, 1] - B["y"] + 0.10 * B["h"]) / (B["h"] * 0.98))) * B["h"], -9); alto = lambda P: P[:, 1] - y1 - (1.5 * np.maximum(0, np.abs(P[:, 0]) - 0.78 * T.rc[0]) - 0.075 * e * suave(0.07 * e, 0.15 * e, np.abs(P[:, 0])) if p.get("mejilla") else 0.85 * np.maximum(0, np.abs(P[:, 0]) - 0.10 * e))
    v = Vol(lambda P: T.cab(P) - (0.018 + 0.034 * l * suave(B["y"] + 0.02 * e, B["y"] - 0.11 * e, P[:, 1]) * suave(-0.02, 0.10, P[:, 2])) * e, T.cab.lo - 0.07, T.cab.hi + 0.07)
    T.m.pieza("barba", surco(corta(v, lambda P: np.maximum.reduce([hueco(P), alto(P), -0.02 * e - P[:, 2]]), 0.014), lambda P: np.where(P[:, 1] < B["y"] - 0.03 * e, np.sin(P[:, 0] * 58 / e) * 0.05, 9), 0.004, 0.009), p.get("color", "bigote"), "cabeza", 0.0085, cabeza=True)


def k_cascara(T, p):
    """La careta de un zorro: el color baja en pico hasta la nariz, y los mofletes y el hocico quedan claros."""
    e = T.e; f = lambda P: np.abs(P[:, 0]) / e; g = lambda P: -(P[:, 1] - (-0.050 + 0.062 * suave(0.035, 0.150, f(P)) - 0.040 * suave(0.20, 0.30, f(P))) * e) + 0.75 * np.minimum(0, P[:, 2] + 0.03); v = corta(engorda(T.cab, 0.012), g, 0.016); T.m.pieza("cascara", v, p.get("color", "principal"), "cabeza", 0.0085, cabeza=True); T.bajo_cara[0] = une(T.cab, v)      # los ojos van encima de ella


def carcasa(T):
    """Con un gorro, la carcasa de un robot cuenta como su cráneo desde antes de ponérselo: si no, la cabeza asomaba por la tela."""
    if any(q["tipo"] == "capucha" for q in T.f.get("marcas") or []): T.craneo = engorda(T.cab, 0.018)


def k_capucha(T, p):
    """La carcasa de un robot: toda la cabeza menos la ventana de la cara."""
    e = T.e; a, b = T.rc[0] * 0.80, T.rc[1] * 0.685; g = lambda P: np.where(P[:, 2] > 0, (1 - ((np.abs(P[:, 0]) / a) ** 3 + (np.abs(P[:, 1] + 0.004 * e) / b) ** 3) ** (1 / 3)) * 0.13 * e, -9); v = engorda(T.cab, 0.018); T.m.pieza("capucha", surco(corta(v, g, 0.020), lambda P: np.where(P[:, 1] > 0.05 * e, P[:, 0], 9), 0.006, 0.008), p.get("color", "principal"), "cabeza", 0.0088, cabeza=True); T.craneo = v


def vaina(T, p):
    """La cáscara del cuerpo, abierta por delante: lo que se ve dentro es de otro color y puede llevar semillas. Va antes que la ropa: es su cuerpo."""
    y, al = T.yc - 0.10 * T.r[1], T.r[1] * float(p.get("alto", 0.78)); an = T.r[0] * float(p.get("ancho", 0.40)); abre = lambda P, m=0.0: np.where(P[:, 2] > 0, (an + m) * np.maximum(0, 1 - (np.abs(P[:, 1] - y) / (al + m)) ** 2.2) - np.abs(P[:, 0]), -9); v = engorda(T.torso, 0.014)
    T.m.pieza("vaina", corta(v, abre, 0.018), p.get("color", "principal"), T.tronco, 0.0088)
    if p.get("dentro"): T.m.pieza("vaina_dentro", corta(engorda(T.torso, 0.005), lambda P: -abre(P, 0.012), 0.004), p["dentro"], T.tronco, 0.0085)
    tapado = bool((T.f.get("ropa") or {}).get("arriba"))        # con un vestido o un jersey, las semillas no se ven, y la ropa se corta a la medida de la cáscara
    for i in range(n := 0 if tapado else int(p.get("semillas", 0))): c = al_frente(T.torso, 0, y + (1 - i) * 0.068 if n == 3 else y + ((n - 1) / 2 - i) * 0.068); T.m.pieza(f"semilla{i}", bola(c + A([0, 0, -0.004]), (0.030, 0.031, 0.030)), p.get("color2", "acento2"), T.tronco, 0.0062)
    T.torso = v; T.fuera = [v]
    if tapado: T.r = T.r + 0.014
    if T.f["cabeza"]["forma"] == "guisante": T.m.pieza("cuello", tubo([(0, T.cue_y - 0.02, 0), (0, T.cue_y + 0.09, 0.005)], 0.040, 8), "oscuro", "pecho", 0.0078)


# ---------------------------------------------------------------- la ropa
def _bajo_pantalon(T, p): return T.L - (T.L - 0.050) * float(p.get("largo", 1))


def desnudo(T, piernas, brazos):
    """Lo que se ve de las piernas y de los brazos por debajo de la ropa: lo tapado no se hace. Al doblar una rodilla asomaba por el pantalón."""
    r = T.f.get("ropa") or {}; ab, ar, en = r.get("abajo") or {}, r.get("arriba") or {}, r.get("encima") or {}; y = 9.0
    if ab.get("tipo") == "medias": y = -1
    for q in (ab, ar):
        if q.get("tipo") in ("pantalon", "peto"): y = min(y, _bajo_pantalon(T, q) + 0.030)
    m = max(float(q.get("manga", {"camiseta": 0.40, "peto": 0.40, "jersey": 0.94, "chaqueta": 0.95, "abrigo": 0.95}.get(q.get("tipo"), 0))) for q in (ar, en, {}))
    piernas = [] if y < 0 else piernas if y > 1 else [corta(v, lambda P: P[:, 1] - y, 0.006) for v in piernas]
    return piernas, [] if m > 0.9 else brazos if m < 0.2 else [corta(v, lambda P, s=s: (m - 0.12) * T.La - (P - T.hombro[s]) @ T.dir[s], 0.006) for s, v in zip((-1, 1), brazos)]


def a_pantalon(T, p):
    """`largo`: 1, hasta el tobillo; 0.5, por la rodilla."""
    l = float(p.get("largo", 1)); y1 = _bajo_pantalon(T, p); g = 0.010 if l > 0.8 else 0.015; cad = corta(engorda(T.torso, 0.008), lambda P: P[:, 1] - T.yc + 0.10 * T.r[1], 0.010)
    _pon(T, "pantalon", une(cad, *[corta(engorda(T.pier[s > 0], g), lambda P: y1 - P[:, 1], 0.008) for s in (-1, 1)], k=0.030), p, "abajo")


def a_medias(T, p): _pon(T, "medias", une(corta(engorda(T.torso, 0.005), lambda P: P[:, 1] - T.yc + 0.30 * T.r[1], 0.010), *[engorda(T.pier[s > 0], 0.0045) for s in (-1, 1)], k=0.030), p, "abajo")


def a_falda(T, p):
    l = float(p.get("largo", 1)); y0, y1 = T.yc - 0.12 * T.r[1], T.L - 0.115 * l; v = _faldon(T, y0, y1, 1.62, 0.014, int(p.get("petalos", 7))); _pon(T, "falda", v, p, "abajo", ["cadera", "lomo"]); T.fuera.append(v)


ABAJO = {"pantalon": a_pantalon, "medias": a_medias, "falda": a_falda}


def r_camiseta(T, p):
    """`manga`: hasta dónde llega (0, sin mangas; 1, la muñeca). `raya`: otro color, en el pecho."""
    v = _talle(T, 0.013, -0.48); _con_mangas(T, "camiseta", v, float(p.get("manga", 0.40)), 0.013, p, "arriba")
    if p.get("color2"): y = T.yc + 0.12 * T.r[1]; T.m.pieza("franja", corta(engorda(v, 0.004), lambda P: np.abs(P[:, 1] - y) - 0.030, 0.004), p["color2"], T.tronco, 0.0085)


def r_jersey(T, p):
    """De punto gordo: canalé en el cuello, en los puños y abajo."""
    v = _talle(T, 0.019, -0.50); y0 = T.yc - 0.50 * T.r[1]; y1 = T.cue_y - 0.010
    _con_mangas(T, "jersey", surco(v, lambda P: np.minimum(np.abs(P[:, 1] - y0 - 0.040), np.abs(P[:, 1] - y1 + 0.022)), 0.005, 0.006), float(p.get("manga", 0.94)), 0.019, p, "arriba"); R = T.W(y1) + 0.016; t = np.linspace(0, 2 * np.pi, 21); _pon(T, "cuello_jersey", tubo(A([(R * np.sin(x), y1 + 0.006, R * 0.92 * np.cos(x)) for x in t]), 0.017, 34), p, "arriba", "pecho", 0.0075)


def r_vestido(T, p):
    """Un capullo: ajustado al pecho y abombado abajo, con el borde en pétalos. `manga`, como en la camiseta. `largo`: 1; con más de 1.2, de campana."""
    k = T.r / A([0.112, 0.190, 0.100]); l = float(p.get("largo", 1)); yh = T.yc - 0.187 * k[1] - 0.09 * (l - 1); n = int(p.get("petalos", 7))
    v = huevo((0, T.yc - 0.007 - 0.045 * (l - 1), 0), A([0.158, 0.222 + 0.05 * (l - 1), 0.138]) * k, ancho=((-1, 1.16), (-.5, 1.18), (0, 1.0), (.55, .72), (1, .52))); ym = T.yc - 0.02
    v = corta(surco(v, lambda P: np.where(P[:, 1] < ym, np.sin(n / 2 * _fi(P)) * 0.05, 9), 0.006, 0.010), lambda P: yh + 0.030 * np.abs(np.sin(n / 2 * _fi(P))) ** 0.8 - P[:, 1], 0.014)
    if l > 1.2: v = une(_talle(T, 0.014, -0.45), _faldon(T, T.yc + 0.02 * T.r[1], max(0.09, T.L - 0.150 * l), 1.50 + 0.25 * l, 0.018, n), k=0.022)
    _con_mangas(T, "vestido", v, float(p.get("manga", 0)), 0.013, p, "arriba", 0.0085)


def r_peto(T, p):
    """Un peto: el pantalón, el delantero y dos tirantes. Debajo va una camiseta, de su segundo color."""
    _con_mangas(T, "camiseta", _talle(T, 0.011, -0.30), float(p.get("manga", 0.40)), 0.013, {"color": p.get("color2", "arriba2")}, "arriba2"); a_pantalon(T, {"color": p.get("color", "arriba"), "largo": p.get("largo", 1)}); T.fuera.append(_talle(T, 0.018, -0.5)); y1 = T.yc + 0.42 * T.r[1]; w = T.r[0] * 0.56
    fr = lambda P: np.maximum.reduce([np.abs(P[:, 0]) - w - 0.10 * (y1 - P[:, 1]), P[:, 1] - y1, T.yc - 0.30 * T.r[1] - P[:, 1], -P[:, 2]]); v = une(corta(engorda(T.torso, 0.020), fr, 0.010), corta(engorda(T.torso, 0.017), lambda P: np.maximum(np.abs(P[:, 1] - T.yc + 0.20 * T.r[1]) - 0.055, -9), 0.010), k=0.010); ti = lambda P: np.maximum(np.abs(np.abs(P[:, 0]) - w * 0.80) - 0.014, y1 - 0.03 - P[:, 1]); _pon(T, "peto", une(v, corta(engorda(T.torso, 0.019), ti, 0.006), k=0.006), p, "arriba", T.tronco)
    for s in (-1, 1): c2 = al_frente(engorda(T.torso, 0.020), s * w * 0.80, y1 - 0.018); T.m.pieza(f"boton_peto{lado(s)}", bola(c2, (0.0125, 0.0125, 0.008)), p.get("boton", "boton"), T.tronco, 0.005)


ARRIBA = {"camiseta": r_camiseta, "jersey": r_jersey, "vestido": r_vestido, "peto": r_peto}


def _botones(T, p, ys, x=0.0, sobre=0.0):
    v = engorda(T.torso, sobre)
    for i, y in enumerate(ys): T.m.pieza(f"boton{i}", bola(al_frente(v, x, T.yc + y * T.r[1]), (0.0175, 0.0200, 0.0120)), p.get("boton", "boton"), T.tronco, 0.0055)


def e_chaqueta(T, p):
    """Abierta por delante: se ve lo de debajo. `manga`: 0 y es un chaleco. `largo`: 1, por la cadera; más, un abrigo o una bata."""
    m, l = float(p.get("manga", 0.95)), float(p.get("largo", 1)); g = 0.024; hueco = _abierta(T, 0.030 if l <= 1.2 else 0.022, 0.55 if l <= 1.2 else 0.20); t = une(_talle(T, g, -0.88), _faldon(T, T.yc - 0.35 * T.r[1], T.L - 0.10 * l, 1.42, g + 0.004, 0, 0.0), k=0.02) if l > 1.2 else _talle(T, g, -0.86); t = corta(t, hueco, 0.022)
    _con_mangas(T, "chaqueta", surco(t, lambda P: np.sin(4 * np.arctan2(P[:, 0], P[:, 2] + 0.02)) * 0.06, 0.004 * (l <= 1.2), 0.009), m, 0.027, p, "encima", 0.0095)
    if p.get("botones", 2): _botones(T, p, (-0.12, -0.40)[: int(p.get("botones", 2))], 0.0, 0.014 if T.f.get("ropa", {}).get("arriba") else 0.0)


def e_abrigo(T, p):
    """Cerrado, con su fila de botones: un impermeable, una chaqueta de bombero. `franja`: una banda de otro color."""
    l = float(p.get("largo", 1.3)); g = 0.026; t = une(_talle(T, g, -0.80), _faldon(T, T.yc - 0.30 * T.r[1], T.L - 0.075 * l, 1.50, g + 0.003, 0, 0.0), k=0.03); _con_mangas(T, "abrigo", surco(t, lambda P: np.where(P[:, 2] > 0, P[:, 0] - 0.030, 9), 0.005, 0.005), 0.95, 0.027, p, "encima", 0.0095)
    if p.get("franja"):
        yf = T.yc - 0.52 * T.r[1]; T.m.pieza("franja_abrigo", corta(engorda(t, 0.005), lambda P: np.abs(P[:, 1] - yf) - 0.017, 0.004), p["franja"], T.tronco, 0.0085); T.m.pieza("franja_mangas", une(*[corta(engorda(T.bra[s > 0], 0.0245), lambda P, s=s: np.abs((P - T.hombro[s]) @ T.dir[s] - 0.70 * T.La) - 0.015, 0.004) for s in (-1, 1)]), p["franja"], [f"{b}_{l}" for b in ("brazo", "ante") for l in "id"], 0.0080)
    for i, y in enumerate((0.42, 0.08, -0.26)): T.m.pieza(f"boton{i}", bola(al_frente(t, 0.004, T.yc + y * T.r[1]), (0.0175, 0.0195, 0.0120)), p.get("boton", "boton"), T.tronco, 0.0055)


def e_delantal(T, p):
    """De cocina o de taller: peto, faldón y su lazada al cuello."""
    y1, w = T.yc + 0.46 * T.r[1], T.r[0] * 0.62; pe = corta(engorda(T.torso, 0.024), lambda P: np.maximum.reduce([np.abs(P[:, 0]) - w, P[:, 1] - y1, T.yc - 0.30 * T.r[1] - P[:, 1], -P[:, 2]]), 0.010); f = _faldon(T, T.yc - 0.14 * T.r[1], T.L - 0.13, 1.30, 0.022, 0, 0.0, hueco=True); fa = corta(f, lambda P: 0.012 + 0.10 * np.abs(P[:, 0]) - P[:, 2], 0.010); ci = une(corta(engorda(T.torso, 0.024), lambda P: np.abs(P[:, 1] - T.yc + 0.18 * T.r[1]) - 0.015, 0.006), corta(engorda(T.torso, 0.027), lambda P: np.maximum(np.abs(P[:, 1] - T.yc + 0.22 * T.r[1]) - 0.12 * T.r[1], np.abs(P[:, 0]) - w * 1.05 + 9 * (P[:, 2] < 0)), 0.008)); ti = corta(engorda(T.torso, 0.020), lambda P: np.maximum(np.abs(np.abs(P[:, 0]) - w * 0.86) - 0.010, y1 - 0.02 - P[:, 1]), 0.005)
    _pon(T, "delantal", une(pe, fa, ci, ti, k=0.008), p, "encima", T.tronco + ["muslo_i", "muslo_d"])


def e_capa(T, p):
    """Una capa: de los hombros a las corvas, abierta por delante, con su broche."""
    y0 = T.cue_y - 0.022; t = _faldon(T, y0, T.L * 0.52, 2.10, 0.040, 9, 0.026, hueco=True); g = lambda P: P[:, 2] - 0.012 - 0.30 * (P[:, 1] - T.yc); aro = tubo(A([((T.W(y0) + 0.026) * np.sin(x), y0 - 0.006, (T.W(y0) + 0.026) * 0.95 * np.cos(x)) for x in np.linspace(0, 2 * np.pi, 21)]), 0.020, 34); v = corta(t, g, 0.010)
    _pon(T, "capa", une(v, aro, k=0.012), p, "encima", T.tronco, 0.0095); T.m.pieza("broche_capa", bola((0.0, y0 - 0.010, (T.W(y0) + 0.026) * 0.95 + 0.016), (0.022, 0.022, 0.012)), p.get("boton", "boton"), "pecho", 0.0055)


ENCIMA = {"chaqueta": e_chaqueta, "abrigo": e_abrigo, "delantal": e_delantal, "capa": e_capa}


# ---- gorros: se hacen a la medida de la cabeza con su pelo, así que a nadie le quedan flotando
def _tapado(T):
    """¿Lleva un gorro que le tapa la coronilla? El moño baja a la nuca, y los rizos y las puntas de ahí no se hacen."""
    return ((T.f.get("ropa") or {}).get("gorro") or {}).get("tipo") in ("gorro", "gorra", "casco", "sombrero", "cocinero", "boina")


def _copa(T, sube=0.0, gordo=0.015):
    """La copa de un gorro: la cabeza engordada y, encima, una media bola, para que a una cabeza en punta no le salga un cucurucho. Devuelve la
    copa, el plano por donde acaba (por encima de las cejas y más bajo por la nuca) y `ala(vuela, grueso, alza)`, que la hace a ese vuelo."""
    y0 = ((_sus(T, "frente") or 0.13) * 0.52 + sube) * T.e; pl = lambda P: P[:, 1] - y0 - 0.36 * P[:, 2]; en = (0, y0, 0); d = lambda *q: a_ras(T.craneo, A(q), 0, desde=en)[0]
    a, de, at, top = float(d(1, 0, 0)[0]), float(d(0, .339, .941)[2]), float(-d(0, -.339, -.941)[2]), float(_cima(T)[1]); zc = (de - at) / 2; M = giro(-19.8, 0, 0)
    v = une(engorda(T.craneo, gordo), huevo((0, y0, zc), (a + gordo, top - y0 + gordo + 0.004, (de + at) / 2 + gordo), n=2.25), k=0.012)

    def ala(vuela, grueso=0.013, alza=0.0, atras=0.0):
        x, z, g = a + vuela, ((de + at) / 2 + atras / 2) / 0.941 + vuela, grueso * 0.9

        def f(P):                                             # un disco de canto redondo
            u = (np.hypot(P[:, 0] / x, P[:, 2] / z) - 1) * min(x, z) + g; w = np.abs(P[:, 1] - alza * P[:, 0] ** 2) * 0.9 - grueso + g
            return np.minimum(np.maximum(u, w), 0) + np.hypot(np.maximum(u, 0), np.maximum(w, 0)) - g
        return pon(Vol(f, (-x - .01, -grueso - .01, -z - .01), (x + .01, grueso + .01 + alza * x * x, z + .01)), (0, y0 + 0.36 * zc, zc - atras / 2), M)
    return v, pl, ala


def _aro(v, plano, ancho, gordo): return corta(engorda(v, gordo), lambda P: np.abs(plano(P)) - ancho, min(ancho, gordo) * 0.7)


def _gorro(T, n, v, p, clave="color", paso=0.0085): return T.m.pieza(n, v, p.get(clave, "gorro"), "cabeza", paso, cabeza=True)


def b_boina(T, p):
    """El sombrero de una bellota: escamas y su rabito, vencida a la derecha."""
    e = T.e; k = T.rc[0] / 0.222; top = float(_cima(T)[1]); M = giro(-7, 0, -11); en = A([0.038 * k, top - 0.035 * e, -0.008]); lis = pon(huevo((0, 0, 0), A([0.262, 0.115, 0.248]) * k, ancho=((-1, .84), (-.4, 1.0), (1, .74))), en, M)
    def escamas(P): q = (P - en) @ M; f = np.arctan2(q[:, 0], q[:, 2]); r = np.hypot(q[:, 0], q[:, 2]) / k; return 0.0055 * np.cos(11 * f + 60 * r) * np.cos(11 * f - 60 * r) * suave(0.03, 0.10, r)
    _gorro(T, "boina", Vol(lambda P: lis(P) - escamas(P), lis.lo - 0.006, lis.hi + 0.006), p); c = en + M @ A([0, 0.105 * k, 0]); T.m.pieza("rabito", tubo([c - A([0, 0.02, 0]), c + A([0.016, 0.050, 0]) * e, c + A([0.063, 0.080, 0.008]) * e], A([0.016, 0.012, 0.014]) * e, 12), p.get("rabito", "tallo"), "cabeza", 0.006, cabeza=True); T.craneo = une(T.craneo, lis)


def b_gorro(T, p):
    """De lana lisa, con su vuelta y, si se quiere, una borla."""
    v, pl, _ = _copa(T); g = corta(v, lambda P: -pl(P), 0.010); _gorro(T, "gorro", surco(g, lambda P: np.sin(4.5 * _fi(P)) * 0.05, 0.004, 0.009), p); _gorro(T, "vuelta", _aro(v, lambda P: pl(P) - 0.018 * T.e, 0.034 * T.e, 0.012), p, "color2" if p.get("color2") else "color"); T.craneo = v
    if p.get("borla", True): c = _cima(T, 0.06); T.m.pieza("borla", bola(c + A([0.006, 0.026, 0]) * T.e, 0.050 * T.e), p.get("color2", "gorro"), "cabeza", 0.0075, cabeza=True)


def b_gorra(T, p):
    """Con visera, algo ladeada."""
    e = T.e; v, pl, ala = _copa(T, 0.018, 0.014); g = corta(v, lambda P: -pl(P), 0.010); vi = corta(ala(0.105 * e, 0.0095, 0.35), lambda P: 0.55 * np.abs(P[:, 0] - 0.02 * e) + 0.035 * e - P[:, 2], 0.012)
    _gorro(T, "gorra", surco(g, lambda P: np.sin(3 * _fi(P)) * 0.05, 0.004, 0.007), p); _gorro(T, "visera", vi, p, "color2" if p.get("color2") else "color"); T.craneo = v; c = _cima(T); T.m.pieza("boton_gorra", bola(c, A([0.020, 0.012, 0.020]) * e), p.get("color2", "gorro"), "cabeza", 0.0055, cabeza=True)


def b_casco(T, p):
    """De bombero o de obra: cúpula, un ala más larga por detrás y una cresta gorda. `color2`: el escudo."""
    e = T.e; v, pl, ala = _copa(T, 0.026, 0.026); c = corta(v, lambda P: -pl(P), 0.012); cr = corta(engorda(v, 0.030), lambda P: np.maximum(np.abs(P[:, 0]) - 0.026 * e, 0.05 * e - pl(P)), 0.016); _gorro(T, "casco", une(c, ala(0.052 * e, 0.0125, 0.0, 0.050 * e), cr, k=0.014), p); T.craneo = engorda(v, 0.030)
    if p.get("color2"): q = al_frente(v, 0, 0.62 * float(_cima(T)[1]) + 0.012 * e); T.m.pieza("escudo", pon(hoja(0.125 * e, 0.104 * e, 0, 0.026, 0.55, 0.0, 0.0), q + A([0, -0.052 * e, 0.052 * e]), giro(-24, 0, 0)), p["color2"], "cabeza", 0.0066, cabeza=True)


def b_sombrero(T, p):
    """De ala ancha, con su cinta: de paja, de campo o de explorador."""
    e = T.e; v, pl, ala = _copa(T, 0.026, 0.016); _gorro(T, "sombrero", une(corta(v, lambda P: -pl(P), 0.012), ala(0.120 * e, 0.0105, 0.42), k=0.014), p); T.m.pieza("cinta_sombrero", _aro(v, lambda P: pl(P) - 0.034 * e, 0.020 * e, 0.006), p.get("color2", "gorro2"), "cabeza", 0.0075, cabeza=True); T.craneo = v


def b_corona(T, p):
    """Una corona de pétalos, encajada en lo alto y ladeada a la derecha."""
    e = T.e; R = 0.125 * e; top = float(_cima(T)[1]); y = next((y for y in np.linspace(top - 0.01, top - 0.16 * e, 24) if a_ras(T.craneo, A([1, 0, 0]), 0, desde=(0, y, 0))[0][0] >= R), top - 0.10 * e); M = giro(-6, 0, -7); en = A([0.012 * e, y, 0])
    co = Vol(lambda P: (np.abs(np.hypot(P[:, 0], P[:, 2]) - R - 0.22 * P[:, 1]) - 0.0105) * 0.95, (-R - .06, -0.05 * e, -R - .06), (R + .06, 0.14 * e, R + .06)); _gorro(T, "corona", pon(corta(co, lambda P: np.maximum(-0.030 * e - P[:, 1], P[:, 1] - (0.050 + 0.058 * np.abs(np.cos(2.5 * _fi(P))) ** 1.3) * e), 0.007), en, M), p, paso=0.0070)
    T.m.pieza("joyas", une(*[bola(en + M @ A([(R + 0.020 * e) * np.sin(a), 0.034 * e, (R + 0.020 * e) * np.cos(a)]), 0.016 * e) for a in np.arange(5) * 2 * np.pi / 5]), p.get("color2", "gorro2"), "cabeza", 0.0055, cabeza=True)


def b_cocinero(T, p):
    """Un gorro de cocina que es una seta."""
    e = T.e; v, pl, _ = _copa(T, 0.036, 0.013); t = float(_cima(T)[1]); k = T.rc[0] / 0.25; se = surco(huevo((0.020 * e, t + 0.058 * e, -0.01), A([0.215, 0.112, 0.205]) * e * k, ancho=((-1, .74), (0, 1.05), (1, .84))), lambda P: np.sin(4 * _fi(P)) * 0.055, 0.007, 0.011)
    _gorro(T, "gorro", une(corta(v, lambda P: -pl(P), 0.010), corta(tubo([(0, t - 0.10 * e, -0.005), (0.012 * e, t + 0.03 * e, -0.008)], T.rc[0] * 0.66, 6), lambda P: -pl(P), 0.01), se, k=0.030), p); T.craneo = une(v, bola((0.020 * e, t + 0.058 * e, 0), 0.105 * e))


def b_flor(T, p):
    """Una flor sujeta a la derecha."""
    e = T.e; c = a_ras(T.craneo, A([0.62, 0.62, 0.52]))[0]; n = _u(c); M = np.stack([_u(np.cross([0, 1.0, 0], n)), _u(np.cross(n, np.cross([0, 1.0, 0], n))), n], 1).astype(np.float32); _gorro(T, "flor", une(*[pon(hoja(0.078 * e, 0.056 * e, 0, 0.018, 0.55, 0.003, 1.5), c + n * 0.008, M @ giro(14, 0, a)) for a in range(0, 360, 60)], k=0.004), p, paso=0.0060); T.m.pieza("flor_centro", bola(c + n * 0.022, 0.0215 * e), p.get("color2", "gorro2"), "cabeza", 0.0055, cabeza=True)


def b_lazo(T, p):
    """Un lazo grande en lo alto, a la derecha, mirando de frente."""
    e = T.e; c = a_ras(T.craneo, A([0.40, 0.86, 0.30]))[0]; lz = une(lados(lambda s: tubo([(s * .010, 0, 0), (s * .062, .014, .004), (s * .104, .018, .0)], [.016, .046, .052], 10, plano=(2, .50))), bola((0, 0, .008), (.025, .030, .026)), k=.010)
    _gorro(T, "lazo", pon(lz, c + A([0.010, 0.030, 0.006]) * e, giro(-8, 10, -20), e), p, paso=0.0066)


GORROS = {"boina": b_boina, "gorro": b_gorro, "gorra": b_gorra, "casco": b_casco, "sombrero": b_sombrero, "corona": b_corona, "cocinero": b_cocinero, "flor": b_flor, "lazo": b_lazo}


# ---- al cuello y en la cara
def _collar(T, r, y): R = T.W(y); return tubo(A([((R + 0.016) * np.sin(x), y - 0.012 * np.cos(x), 0.004 + (R * T.r[2] / T.r[0] + 0.014) * np.cos(x)) for x in np.linspace(0, 2 * np.pi, 21)]), r, 36)


def n_hojas(T, p):
    """Un cuello de dos hojas."""
    y = T.cue_y + 0.002; k = T.r[0] / 0.112; _pon(T, "cuello", lados(lambda s: pon(hoja(0.135 * k, 0.080, 0, 0.016), (s * 0.006, y + 0.012, 0.062 * T.r[2] / 0.100), giro(58, 0, -s * 112))), p, "cuello", "pecho", 0.006)


def n_panuelo(T, p):
    """Tres hojas anudadas: la grande cae hacia la derecha."""
    y = T.cue_y - 0.010; z = float(al_frente(une(*T.fuera), 0, y - 0.05)[2]); _pon(T, "panuelo", une(_collar(T, 0.024, y), *[pon(hoja(l, w, 0, 0.016), (x, y + dy, z + dz), giro(*g)) for x, dy, dz, l, w, g in ((0.018, 0.012, 0.008, .200, .125, (14, 0, 192)), (0.055, 0.008, 0.002, .150, .085, (12, 22, 236)), (-0.040, 0.008, 0.002, .135, .080, (12, -18, 132)))]), p, "cuello", ["pecho", "lomo"], 0.0060)


def n_bufanda(T, p):
    """Dos vueltas y un cabo que cae a la derecha."""
    y = T.cue_y - 0.012; R = T.W(y); pecho = une(*T.fuera); z = lambda x, yy: float(al_frente(pecho, x, yy)[2]) + 0.014; Y = [y - 0.01, y - 0.07, y - 0.14, y - 0.20]; cabo = tubo([(R * 0.55, Y[0], z(R * .55, Y[0]) + 0.010), *[(R * 0.60 + 0.012 * i, q, z(R * .60, q)) for i, q in enumerate(Y[1:])]], [0.034, 0.044, 0.045, 0.041], 20, plano=(2, .42)); _pon(T, "bufanda", surco(une(_collar(T, 0.032, y), _collar(T, 0.028, y + 0.034), cabo, k=0.008), lambda P: np.where(P[:, 1] < y - 0.05, np.sin(P[:, 1] * 95) * 0.03, 9), 0.004, 0.007), p, "cuello", ["pecho", "lomo"], 0.0075)


def n_corbata(T, p):
    """El nudo y una pala que cae pegada al pecho, por encima de lo que lleve."""
    y = T.cue_y - 0.018; pecho = une(*T.fuera); Y = np.linspace(y - 0.022, T.yc - 0.10 * T.r[1], 5); q = al_frente(pecho, np.zeros(5), Y, 0.009)
    _pon(T, "corbata", une(_collar(T, 0.013, y + 0.004), bola(al_frente(pecho, 0, y, 0.013), (0.023, 0.020, 0.016)), tubo(q, [0.011, 0.018, 0.024, 0.029, 0.004], 22, plano=(1, .34)), k=0.005), p, "cuello", ["pecho", "lomo"], 0.0065)


def n_pajarita(T, p):
    """Dos pétalos y su nudo."""
    y = T.cue_y - 0.016; c = al_frente(une(*T.fuera), 0, y, 0.016); _pon(T, "pajarita", une(_collar(T, 0.012, y + 0.004), bola(c, (0.017, 0.017, 0.015)), *[pon(hoja(0.082, 0.062, 0, 0.015), c + A([s * 0.006, 0, 0]), giro(0, 0, -s * 90)) for s in (-1, 1)], k=0.005), p, "cuello", ["pecho", "lomo"], 0.0062)


CUELLO = {"hojas": n_hojas, "panuelo": n_panuelo, "bufanda": n_bufanda, "corbata": n_corbata, "pajarita": n_pajarita}


def s_mochila(T, p):
    """A la espalda, con sus dos tirantes por delante, y un bolsillo con botón. Va encima de todo lo que lleve."""
    v = une(*T.fuera); w, y = T.r[0], T.yc + 0.10 * T.r[1]; zb = -float(a_ras(v, A([0, 0, -1]), 0, desde=(0, y, 0))[0][2]); h = T.r[1] * 0.70
    ti = corta(engorda(v, 0.011), lambda P: np.maximum(np.abs(np.abs(P[:, 0]) - w * 0.66) - 0.017, np.where(P[:, 2] > 0, T.yc - 0.42 * T.r[1] - P[:, 1], -9)), 0.006); cu = huevo((0, y, -zb - 0.030), (w * 0.92, h, 0.066), n=3.4); bo = huevo((0, y - h * 0.40, -zb - 0.086), (w * 0.60, h * 0.42, 0.028), n=3.2)
    _pon(T, "mochila", une(surco(cu, lambda P: P[:, 1] - y - h * 0.34 + 0.9 * P[:, 0] ** 2, 0.006, 0.008), bo, k=0.008), p, "espalda", ["pecho", "lomo"], 0.0085); _pon(T, "tirantes", ti, p, "espalda", T.tronco, 0.0070)
    T.m.pieza("boton_mochila", bola((0, y - h * 0.20, -zb - 0.113), (0.016, 0.018, 0.010)), p.get("boton", "boton"), "lomo", 0.0055)


ESPALDA = {"mochila": s_mochila}


def c_gafas(T, p):
    """Redondas; el puente y las patillas, del mismo color. No pasan por delante del iris."""
    e = T.e; o = (CABEZAS.get(T.f["cabeza"]["forma"]) or _otras(T))["cara"]["ojo"]; ks, kt = float(T.f["ojos"].get("separa", 1)), float(T.f["ojos"].get("tamano", 1)); x, y, w, h = o[0] * ks * e, o[1] * e, o[2] * kt * e, o[3] * kt * e; r = max(w, h) * 1.22; cara = une(*T.bajo_cara); sep = 0.020 * e
    def en(px, py): return al_frente(cara, px, py) + A([0, 0, sep])
    a = np.linspace(0, 2 * np.pi, 25); aros = [tubo(en(s * x + r * np.sin(a), y + r * np.cos(a)), 0.0075 * e, 44) for s in (-1, 1)]; pu = tubo([en(-(x - r) - 0.002, y + 0.012 * e), en(0, y + 0.020 * e) + A([0, 0, 0.006]), en(x - r + 0.002, y + 0.012 * e)], 0.0072 * e, 12); lx = float(a_ras(T.cab, A([1, 0.06, -0.05]))[0][0])
    pa = [tubo([en(s * (x + r), y + 0.010 * e), A([s * (lx + 0.012), y + 0.012 * e, 0.10 * e]), A([s * (lx + 0.014), y + 0.004 * e, -0.03 * e])], 0.0066 * e, 16) for s in (-1, 1)]; T.m.pieza("gafas", une(*aros, pu, *pa, k=0.004), p.get("color", "cara"), "cabeza", 0.0052, cabeza=True)


def _otras(T): import piezas; return piezas.CABEZAS[T.f["cabeza"]["forma"]]


CARA = {"gafas": c_gafas}
ROPA = {"abajo": ABAJO, "arriba": ARRIBA, "encima": ENCIMA, "gorro": GORROS, "cuello": CUELLO, "espalda": ESPALDA, "cara": CARA}
PIEZAS = {"cabeza": CABEZAS, "cuerpo": CUERPOS, "hocico": {"naricilla": h_naricilla, "narizota": h_narizota, "boca": h_boca, "trufa": h_trufa}, "orejas": {"hojas": o_hojas, "humanas": o_humanas, "cascos": o_cascos}, "copete": {"brote": c_brote, "antena": c_antena},
          "cola": {"brocha": q_brocha}, "brazos": {"manopla": m_manopla}, "piernas": {"zapato": p_zapato}, "marcas": {"bigote": k_bigote, "barba": k_barba, "cascara": k_cascara, "capucha": k_capucha}}
