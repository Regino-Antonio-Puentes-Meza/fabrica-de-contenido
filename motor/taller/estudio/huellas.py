"""Las huellas. Donde el suelo es blando (nieve, arena, barro), el pie se hunde y deja su marca justo cuando pisa, con la suela o con los dedos; y si llega la ola, se la lleva.

    que_se_pisa(…)         `que(x, y)`: de qué suelo de los de `SUELOS` es ese punto, o None si ahí no se queda la marca
    Blando(alto, que, c)   ese suelo, como lo notan los pies de alguien: a qué altura le quedan y cuánto se han metido (lo usa movimiento.py)
    de(Q, c, …)            cada vez que ese cuerpo pone un pie en el suelo: cuándo, dónde y hacia dónde; con el rastro que traía, si ya venía andando
    de_pies(…)             lo mismo de quien trabaja, que no lleva un camino sino sus pies de cada fotograma
    pinta(H, X, Y)         lo que baja cada punto del suelo, y en qué fotograma
    monta(o, H)            eso, en el suelo de la escena: más puntos solo donde se ha pisado, y unos Geometry Nodes que los bajan a su tiempo

El suelo sigue siendo el mismo objeto: vale lo que ya se hacía con él (el agua que lo moja, el hoyo que se abre). Y todo sale del número de fotograma: no hay simulación ni nada que guardar.
Sin Blender hasta `monta`: lo demás es numpy, y se prueba con un Python cualquiera."""
import numpy as np

from agua import suave
from movimiento import FPS, _hacia, pisadas
from tierra import ruido

# hondo: lo que se hunde el pie de un adulto (m) · borde: lo que se levanta alrededor, en partes de eso · filo: 0, se desmorona y queda un cuenco; 1, queda la suela cortada · dice: cómo se le llama al apuntar lo que suena
SUELOS = {
    "nieve": dict(hondo=0.055, borde=0.16, filo=0.72, dice="nieve"),
    "arena": dict(hondo=0.024, borde=0.42, filo=0.15, dice="arena"),
    "arena_humeda": dict(hondo=0.012, borde=0.20, filo=0.85, dice="arena mojada"),
    "barro": dict(hondo=0.028, borde=0.38, filo=0.65, dice="barro"),
    "tierra_mojada": dict(hondo=0.010, borde=0.25, filo=0.70, dice="tierra mojada"),
}
DURA, NUNCA = 3.0, 1e6                                         # los fotogramas que tarda el suelo en ceder bajo cada parte del pie
CAPAS = 3                                                      # cuántas pisadas, una encima de otra, recuerda cada punto
FINO = ((90, 0.010), (260, 0.014), (1e9, 0.020))               # cada cuánto hay un punto donde se ha pisado (m), según cuántas pisadas haya
SE_LLEVA = 36.0                                                # los fotogramas que tarda la ola en borrar una


# ---- el suelo
def blando(que, mojado=0.0, barro=0.0):
    """El nombre de ese suelo en `SUELOS`, o None si es duro. `mojado`: de 0 a 1, lo que llueve o los charcos que hay, que ablandan la tierra; `barro`: el que hay encima."""
    if que in ("tierra", "barro") and max(barro, que == "barro") > 0.4: return "barro"
    if que in ("tierra", "arena") and mojado > 0.3: return "tierra_mojada" if que == "tierra" else "arena_humeda"
    return que if que in SUELOS else None


def que_se_pisa(suelo, mojado=0.0, barro=0.0, P=None, de_que=None):
    """`que(x, y)`: el suelo blando que hay ahí, o None. `suelo`: el de la escena. `P`: el sitio con agua que trae el suyo (parajes.py), y `de_que(P, x, y)`, cómo se sabe el de cada punto (ribera.py)."""
    if P is None: q = blando(suelo, mojado, barro); return lambda x, y: q
    def f(x, y):
        q = de_que(P, x, y)
        if q is None or float(P.honda(x, y)) > 0.05: return None      # las tablas del muelle, o el fondo, que no se ve
        return blando(q, max(mojado, 0.0 if P.seco(x, y) else 1.0), barro)      # donde llega el agua, la arena está dura: la marca es menos honda y mejor
    return f


def pesa(k): return float(np.clip(0.40 + 0.60 * k, 0.5, 1.15))      # una niña se hunde menos que un adulto


class Blando:
    """El suelo, como lo notan los pies de ese cuerpo: `f(t, x, y)`, a qué altura le queda la planta; `f.hunde(x, y)`, lo que se ha metido. `que`: el de `que_se_pisa`, o None si es duro todo él."""
    def __init__(s, alto, que, c): s.alto, s.que, s.k = alto, que, pesa(c.k)
    def hunde(s, x, y): q = s.que(x, y) if s.que else None; return SUELOS[q]["hondo"] * s.k if q else 0.0
    def __call__(s, t, x, y): return float(s.alto(x, y)) - s.hunde(x, y)


# ---- las pisadas
def _pie(b, a, k):
    """Dónde acaba el pie por detrás y por delante del tobillo, y lo ancho que es (m). `b`, `a`: a cuánto le quedan la bola y el talón."""
    return a - 0.020 * k, b + 0.080 * k, 0.098 * k


def _una(f, p, yaw, lado, pie, k, corre, descalzo): return dict(f=float(f), x=float(p[0]), y=float(p[1]), yaw=float(yaw), lado=lado, atras=pie[0], delante=pie[1], ancho=pie[2], k=float(k), corre=float(corre), descalzo=bool(descalzo))


def de(Q, c, descalzo=False, total=None, antes=14.0, semilla=0):
    """Las pisadas de ese plan. Cada una: `f`, el fotograma en que el talón toca (muy antes de 1, si ya estaba); `x`, `y`, dónde queda el tobillo; `yaw`, hacia dónde apunta; `lado`, 1 la izquierda y -1 la derecha; `corre`, de 0 a 1. `antes`: los metros de rastro que trae quien ya venía andando."""
    fase, corre, pies = pisadas(Q, c); n0, n = Q["n0"], np.arange(len(fase)); az = np.random.default_rng(int(semilla) + 77); pie = _pie(-float(c.bola[1]), -float(c.talon[1]), c.k); total = total or Q["N"]; H = []; sa = Q["salto"][n0:n0 + 1].reshape(-1)[:2] if np.ndim(Q["salto"]) > 1 else np.zeros(2)
    for e, a in enumerate(pies):
        lado = 1 - 2 * e; i0 = max(0, int(np.searchsorted(a["f"], fase[n0] + 1e-9, "right")) - 1); i1 = min(len(a["f"]) - 1, int(np.searchsorted(a["f"], fase[-1] - 1e-9, "left")))
        for i in range(i0, i1):
            t = float(np.interp(a["f"][i], fase + n * 1e-9, n)) - n0 + 1.0 if i > i0 else -NUNCA; j = int(np.clip(t + n0 - 1 if i > i0 else n0, 0, len(corre) - 1))
            if t < total + 2: H.append(_una(t, a["p"][i] + sa, a["yaw"][i], lado, pie, c.k, corre[j], descalzo))
        paso = a["p"][i0 + 1] - a["p"][i0]; L = float(np.hypot(*paso))
        if Q["v"][n0] > 0.35 and L > 0.2:                      # venía andando de fuera: su rastro no puede empezar donde empieza el plano
            H += [_una(1 - m * L / Q["v"][n0] * FPS, a["p"][i0] + sa - paso * m + az.normal(0, 0.012, 2) * c.k, a["yaw"][i0] + az.normal(0, 2.0), lado, pie, c.k, corre[n0], descalzo) for m in range(1, int(antes / L) + 1)]
    return sorted(H, key=lambda h: h["f"])


def de_pies(pies, t, f0=0, primero=True, descalzo=False):
    """Las de quien trabaja, de lo que ya se sabe de sus pies en cada fotograma: `pies[l]` lleva los tobillos `P` y su giro `ya`. Hay una donde el pie se queda quieto. `f0`: el fotograma en que empieza ese trozo; `primero`: si es el del principio, y no lo que viene tras un salto de tiempo."""
    H = []
    for l, lado in (("L", 1), ("R", -1)):
        P, ya = pies[l].P, pies[l].ya; pie = _pie(float(t.tobillo[l][1] - t.bola[l][1]), -0.045 * t.k, t.k); bajo = P[:, 2] < P[:, 2].min() + 0.012; quieto = bajo & (np.r_[0.0, np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1)] < 0.0015); i = 0
        while i < len(P):
            if not quieto[i]: i += 1; continue
            j = i
            while j < len(P) and quieto[j]: j += 1
            m = (i + j) // 2
            if (j - i >= 5 or i == 0) and not any(h["lado"] == lado and np.hypot(h["x"] - P[m, 0], h["y"] - P[m, 1]) < 0.02 for h in H): H.append(_una((-NUNCA if primero else f0 + 1.2) if i == 0 else f0 + i, P[m], ya[m], lado, pie, t.k, 0.0, descalzo))
            i = j
    return sorted(H, key=lambda h: h["f"])


def se_marcan(H, que, agua=None):
    """Las que dejan marca, con lo suyo: en qué suelo cae cada una, cuánto se hunde y cuándo se la lleva el agua. `agua(x, y, f)`: los metros que hay encima en ese fotograma; bajo el agua no se marca."""
    r = []
    for h in H:
        p = np.array([h["x"], h["y"]]) + 0.5 * (h["atras"] + h["delante"]) * np.array(_hacia(h["yaw"])); q = que(*p)
        if not q: continue
        borra = NUNCA
        if agua:
            f0 = max(1.0, h["f"])
            if agua(*p, f0) > 0.012 or q == "arena_humeda" and -NUNCA / 2 < h["f"] < -5 * FPS: continue      # el rastro de hace un rato, donde llega el agua, se lo llevó la ola de antes
            borra = next((float(f) for f in range(int(f0) + 3, int(f0) + 1200, 3) if agua(*p, f) > 0.004), NUNCA) if q == "arena_humeda" else NUNCA
        r.append({**h, "que": q, "hondo": SUELOS[q]["hondo"] * pesa(h["k"]), "borra": borra})
    return r


def suceden(H, quien, total):
    """Lo que suena, para quien pone el sonido: cada pisada dentro del plano."""
    return [{"s": round((h["f"] - 1) / FPS, 2), "que": "pisada en " + SUELOS[h["que"]]["dice"], "quien": quien, "fuerza": round(float(np.clip(0.35 * pesa(h["k"]) + 0.4 * h["corre"], 0.1, 1.0)), 2)} for h in H if 1 < h["f"] <= total]


# ---- la forma
def _en_el_pie(h, X, Y):
    """Los puntos, vistos desde el pie: hacia su lado de fuera, y hacia la punta (m, desde el tobillo)."""
    a = np.radians(h["yaw"]); fx, fy = _hacia(h["yaw"]); dx, dy = X - h["x"], Y - h["y"]; return (dx * np.cos(a) + dy * np.sin(a)) * h["lado"], dx * fx + dy * fy


_S = np.array([0.0, 0.10, 0.28, 0.45, 0.60, 0.74, 0.86, 1.0]); _FINA = np.linspace(0, 1, 81)
def _suave(v): x = np.interp(_FINA, _S, v); x = np.pad(x, 8, "edge"); q = np.hanning(17); return np.convolve(x, q / q.sum(), "valid")
_ANCHO, _EJE, _CARGA = (_suave(v) for v in ((0.72, 0.74, 0.70, 0.60, 0.80, 1.0, 0.94, 0.80), (0.0, 0.0, 0.02, 0.07, 0.05, 0.0, -0.05, -0.11), (1.0, 1.0, 0.86, 0.72, 0.90, 1.0, 0.92, 0.80)))      # de talón a punta: lo ancha que es la suela, hacia dónde se tuerce y cuánto aprieta
_DEDOS = ((-0.30, -0.010, 0.140), (-0.075, -0.002, 0.100), (0.095, -0.012, 0.092), (0.245, -0.026, 0.086), (0.375, -0.046, 0.080))      # de un pie descalzo: hacia fuera, hacia atrás desde la punta y su radio, en anchos de pie y (el del medio) en metros


def marca(h, X, Y):
    """Lo que baja el suelo en esos puntos por esa pisada (m; negativo, el borde que se levanta) y a qué parte del pie le toca (0, el talón; 1, la punta)."""
    S = SUELOS[h["que"]]; u, v = _en_el_pie(h, X, Y); a, d, W = h["atras"], h["delante"], h["ancho"]; fin = d - (0.034 * h["k"] if h["descalzo"] else 0.0); s = np.clip((v - a) / (fin - a), 0, 1); w = 0.5 * W * np.interp(s, _FINA, _ANCHO) * np.sqrt(np.clip(1 - (np.clip(0.10 - s, 0, 1) / 0.10) ** 2, 0.02, 1)) * np.sqrt(np.clip(1 - (np.clip(s - 0.84, 0, 1) / 0.16) ** 2, 0.02, 1)); eje = W * np.interp(s, _FINA, _EJE)
    g = lambda p, q: np.where((p > 0) | (q > 0), np.hypot(np.maximum(p, 0), np.maximum(q, 0)), np.maximum(p, q)); r = g(np.abs(u - eje) - w, np.maximum(a - v, v - fin))
    if h["descalzo"]:                                          # y los dedos, cada uno su hoyito
        for x, y, ra in _DEDOS: r = np.minimum(r, np.hypot(u - x * W, v - (d + y * h["k"] - ra * W)) - ra * W)
    fl = S["filo"]; dentro, fuera = 0.004 + 0.020 * (1 - fl), 0.003 + 0.022 * (1 - fl); D = suave(fuera, -dentro, r) * np.interp(s, _FINA, _CARGA); ru = ruido(X, Y, 0.045, 31, 2); bo = S["borde"] * np.exp(-((r - fuera - 0.009) / (0.010 + 0.006 * (1 - fl))) ** 2) * np.clip(0.62 + 1.3 * ru, 0, 1.5) * (r > 0)
    return h["hondo"] * (1 + 0.35 * h["corre"]) * (D * (1 + 0.22 * (1 - fl) * ru) - bo), s


def alcance(h): return 0.055 + 0.03 * h["k"]                    # más allá del pie, hasta dónde llega su borde


def pinta(H, X, Y):
    """Lo que le pasa a cada punto (en una fila): lo que baja, cuándo empieza a bajar y cuándo se lo lleva el agua; `CAPAS` veces por punto. Una pisada encima de otra manda en lo que pisa, y a su alrededor deja lo que había: el borde que levanta no se suma al que ya estaba, o quien se recoloca muchas veces en el mismo sitio acaba con una corona de picos alrededor del pie."""
    n = len(X); B, C, F = np.zeros((CAPAS, n)), np.full((CAPAS, n), NUNCA), np.full((CAPAS, n), NUNCA)
    if not H or not n: return B, C, F
    orden = np.argsort(X); xs = X[orden]
    for h in sorted(H, key=lambda h: h["f"]):                  # de la más vieja a la más nueva
        r = max(-h["atras"], h["delante"]) + alcance(h); q = orden[slice(*np.searchsorted(xs, (h["x"] - r, h["x"] + r)))]; q = q[np.abs(Y[q] - h["y"]) < r]
        if not len(q): continue
        z, s = marca(h, X[q], Y[q]); m = np.abs(z) > 2e-4; q, z, s = q[m], z[m], s[m]
        if not len(q): continue
        ya = B[:, q].sum(0); pi = np.clip(ya / 0.008, 0, 1); meta = np.where(z > 0.3 * h["hondo"], np.maximum(z, 0.9 * ya), np.where(z > 0, ya + (1 - 0.7 * pi) * z, pi * (ya + 0.3 * z) + (1 - pi) * np.minimum(ya, z))); c = np.minimum((np.abs(B[:, q]) > 1e-6).sum(0), CAPAS - 1); t = h["f"] - DURA + (0 if h["f"] < -NUNCA / 2 else 4.5 * s * (1 - 0.6 * h["corre"]))      # primero cede bajo el talón, que llega antes
        B[c, q] += meta - ya; C[c, q] = np.where(C[c, q] >= NUNCA, t, np.minimum(C[c, q], t)); F[c, q] = np.minimum(F[c, q], h["borra"])
    return B, C, F


def en(B, C, F, f):
    """Lo que ha bajado cada punto en el fotograma `f`: lo mismo que hacen los nudos."""
    e = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1)); return (B * e(C, C + DURA, f) * (1 - 0.93 * e(F, F + SE_LLEVA, f))).sum(0)


# ---- más puntos, solo donde hacen falta
def cuadros(H, xs, ys):
    """Qué cuadros de una malla de columnas `xs` y filas `ys` toca alguna pisada, con su borde."""
    cu = np.zeros((len(ys) - 1, len(xs) - 1), bool); cx, cy, dx, dy = 0.5 * (xs[1:] + xs[:-1]), 0.5 * (ys[1:] + ys[:-1]), np.diff(xs), np.diff(ys)
    for h in H:
        r = max(-h["atras"], h["delante"]) + alcance(h); i0, i1 = np.searchsorted(xs, (h["x"] - r, h["x"] + r)); j0, j1 = np.searchsorted(ys, (h["y"] - r, h["y"] + r))
        if i1 == 0 or j1 == 0 or i0 == len(xs) or j0 == len(ys): continue      # fuera de esta malla
        a, b = slice(max(0, i0 - 1), min(i1, len(cx))), slice(max(0, j0 - 1), min(j1, len(cy))); X, Y = np.meshgrid(cx[a], cy[b]); u, v = _en_el_pie(h, X, Y); m = 0.5 * np.hypot(dx[a][None], dy[b][:, None]) + alcance(h); cu[b, a] |= (np.abs(u) < 0.5 * h["ancho"] + m) & (v > h["atras"] - m) & (v < h["delante"] + m)
    return cu


def refina(cu, kx, ky):
    """Los cuadros `cu`, partidos: cada columna en `kx[i]` trozos y cada fila en `ky[j]`, así que los de al lado casan punto con punto. Devuelve, de cada punto nuevo, los cuatro de los que sale y cuánto de cada uno; las caras (los viejos, con su número de siempre; los nuevos, detrás);
    y cuáles de los nuevos están en el borde de lo partido: esos no se pueden mover, o se abriría una rendija."""
    ny, nx = cu.shape[0] + 1, cu.shape[1] + 1; GX, GY = np.r_[0, np.cumsum(kx)], np.r_[0, np.cumsum(ky)]; W = int(GX[-1]) + 1; K, D, P, C, O = [], [], [], [], []; fu = np.pad(cu, 1)
    for j, i in zip(*np.nonzero(cu)):
        k, q = int(kx[i]), int(ky[j]); v, u = np.mgrid[0:q + 1, 0:k + 1]; c = (GY[j] + v) * W + GX[i] + u; K.append(c.ravel()); C.append(np.stack([c[:-1, :-1], c[:-1, 1:], c[1:, 1:], c[1:, :-1]], -1).reshape(-1, 4)); D.append(np.tile([j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i], (c.size, 1))); U, V = u.ravel() / k, v.ravel() / q; P.append(np.stack([(1 - U) * (1 - V), U * (1 - V), U * V, (1 - U) * V], 1))
        iz, de_, ab, ar = fu[j + 1, i], fu[j + 1, i + 2], fu[j, i + 1], fu[j + 2, i + 1]; O.append(((u == 0) & (not iz) | (u == k) & (not de_) | (v == 0) & (not ab) | (v == q) & (not ar)).ravel())
    K = np.concatenate(K); u, ix, vu = np.unique(K, return_index=True, return_inverse=True); D, P = np.concatenate(D)[ix], np.concatenate(P)[ix]; bo = np.zeros(len(u), bool); np.logical_or.at(bo, vu.ravel(), np.concatenate(O)); m = P.argmax(1); era = P[np.arange(len(u)), m] > 1 - 1e-9; n = np.where(era, D[np.arange(len(u)), m], nx * ny + np.cumsum(~era) - 1); return D[~era], P[~era], n[np.searchsorted(u, np.concatenate(C))], bo[~era]


def _de_grabado(at, mezcla, n):
    """A qué cuatro puntos de lo grabado del agua mira cada punto (superficie._donde), también los nuevos: su número no se puede promediar, pero dónde cae, sí."""
    c = {k: v for k, _, _, v in at}
    if not {"c0", "c1", "c2", "c3", "cx", "cy"} <= c.keys(): return at
    W = int(np.max(c["c2"] - c["c0"])); u, v = c["c0"] % W + c["cx"], c["c0"] // W + c["cy"]; u, v = np.r_[u, mezcla(u)], np.r_[v, mezcla(v)]; ny = int(c["c3"].max()) // W + 1; i, j = np.minimum(u.astype(int), W - 1), np.minimum(v.astype(int), ny - 1); i1, j1 = np.minimum(i + 1, W - 1), np.minimum(j + 1, ny - 1)
    va = dict(c0=j * W + i, c1=j * W + i1, c2=j1 * W + i, c3=j1 * W + i1, cx=u - i, cy=v - j); return [(k, t, q, va.get(k, x)) for k, t, q, x in at]


# ---- en Blender
def monta(o, H, entera=False, cambia=()):
    """Las pisadas, en ese suelo, que es una malla de filas y columnas: se parten los cuadros que tocan y cada punto baja cuando le toca. `entera`: la malla ya es bastante fina, o tiene Shape Keys, y se deja como está. `cambia`: [(cuánto cambia cada punto, desde qué fotograma)…], lo que le pasa
    a ese suelo por su cuenta: donde cambia, la huella se pierde. Devuelve cuántos puntos se mueven."""
    import bpy
    from comun import coloca, nodos
    me = o.data; n = len(me.vertices); co = np.empty(3 * n); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    if not n: return 0
    if entera: V, mueve = co, np.ones(n, bool)
    else:
        nx = int(np.argmax(np.abs(co[:, 1] - co[0, 1]) > 1e-6)); ny = n // max(1, nx)
        if nx < 3 or nx * ny != n or len(me.polygons) != (nx - 1) * (ny - 1) or np.abs(co[:, 0] - np.tile(co[:nx, 0], ny)).max() > 1e-4: return 0      # no es de las de filas y columnas
        xs, ys = co[:nx, 0], co[::nx, 1]; cu = cuadros(H, xs, ys)
        if not cu.any(): return 0
        fino = next(v for n_, v in FINO if len(H) <= n_); parte = lambda d: np.maximum(1, np.ceil(d / fino - 0.15)).astype(int); D, P, C, borde = refina(cu, parte(np.diff(xs)), parte(np.diff(ys))); mezcla = lambda a: (np.asarray(a, float)[D] * (P[..., None] if np.ndim(a) > 1 else P)).sum(1); V = np.r_[co, mezcla(co)]; ix = np.arange(n).reshape(ny, nx); q = ~cu; F = np.r_[np.stack([ix[:-1, :-1][q], ix[:-1, 1:][q], ix[1:, 1:][q], ix[1:, :-1][q]], 1), C]; A = []
        for a in me.attributes:                                # lo que sabía cada punto lo sabe también el nuevo
            if a.domain != "POINT" or a.name == "position" or a.name.startswith(".") or a.data_type not in ("FLOAT", "FLOAT_VECTOR", "INT"): continue
            k, d = ("vector", 3) if a.data_type == "FLOAT_VECTOR" else ("value", 1); x = np.empty(n * d, np.int32 if a.data_type == "INT" else np.float32); a.data.foreach_get(k, x); A.append((a.name, a.data_type, k, x.reshape(n, d) if d > 1 else x))
        nuevas = {k for k in ("c0", "c1", "c2", "c3", "cx", "cy")}; B = _de_grabado(A, mezcla, n); A = [(k, t, q, x if k in nuevas and len(x) > n else np.r_[x, x[D[np.arange(len(D)), P.argmax(1)]] if t == "INT" else mezcla(x)]) for k, t, q, x in B]
        m2 = bpy.data.meshes.new(me.name + " · con huellas"); m2.vertices.add(len(V)); m2.vertices.foreach_set("co", V.astype(np.float32).ravel()); m2.loops.add(F.size); m2.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); m2.polygons.add(len(F)); m2.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32)); m2.update(calc_edges=True); m2.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); [m2.materials.append(x) for x in me.materials]
        for nom, t, k, x in A: m2.attributes.new(nom, t, "POINT").data.foreach_set(k, np.asarray(x, np.int32 if t == "INT" else np.float32).ravel())
        fu = np.pad(cu, 1); mueve = np.r_[(fu[:-1, :-1] & fu[:-1, 1:] & fu[1:, :-1] & fu[1:, 1:]).ravel(), ~borde]; o.data = m2; me.users or bpy.data.meshes.remove(me); me = m2
    i = np.flatnonzero(mueve); B, T, Q = pinta(H, V[i, 0], V[i, 1])
    for dz, a in cambia: m = np.abs(np.asarray(dz).ravel()[i]) > 0.004; Q = np.where(m[None] & (T < a), np.minimum(Q, a - 8.0), Q)
    usa = [k for k in range(CAPAS) if np.abs(B[k]).max(initial=0.0) > 1e-5]; borra = bool((Q[usa] < NUNCA).any()) if usa else False
    if not usa: return 0
    def pon(nom, x, si_no): r = np.full(len(V), si_no, np.float32); r[i] = x; me.attributes.new(nom, "FLOAT", "POINT").data.foreach_set("value", r)
    for k in usa: pon(f"huella_{k}", B[k], 0.0); pon(f"pisa_{k}", T[k], NUNCA); borra and pon(f"borra_{k}", Q[k], NUNCA)
    g = bpy.data.node_groups.new("Huellas", "GeometryNodeTree"); g.is_modifier = True; g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); nd = nodos(g); ma = lambda op, a, b=0.0: nd("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]; at = lambda k: nd("GeometryNodeInputNamedAttribute", data_type="FLOAT", _ent={"Name": k}).outputs[0]; f = nd("GeometryNodeInputSceneTime").outputs["Frame"]
    va = lambda a, d, h=1.0: nd("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": f, "From Min": a, "From Max": ma("ADD", a, d), "To Max": h}).outputs[0]; z = 0.0
    for k in usa: b = ma("MULTIPLY", at(f"huella_{k}"), va(at(f"pisa_{k}"), DURA)); b = ma("MULTIPLY", b, ma("SUBTRACT", 1.0, va(at(f"borra_{k}"), SE_LLEVA, 0.93))) if borra else b; z = ma("SUBTRACT", z, b)
    g.links.new(nd("GeometryNodeSetPosition", _ent={"Geometry": nd("NodeGroupInput").outputs[0], "Offset": nd("ShaderNodeCombineXYZ", _ent={"Z": z}).outputs[0]}).outputs[0], nd("NodeGroupOutput").inputs[0]); coloca(g); o.modifiers.new("Huellas", "NODES").node_group = g; return int((np.abs(B).max(0) > 2e-4).sum())


def en_escena(gente, total, que, agua=None, trabajan=()):
    """Las huellas de todos, en el suelo que haya. `gente`: [(quién, su plan, su cuerpo, si va descalzo)…]; `trabajan`: [(quién, su trabajo (faena.obra), si va descalzo)…]. Devuelve cuántas hay y lo que suenan."""
    import bpy
    H, S, hoyos = [], [], {}; mia = lambda h, M: (lambda p: {**h, "x": float(p[0]), "y": float(p[1]), "yaw": h["yaw"] + float(np.degrees(M.to_euler().z))})(M @ _vector(h["x"], h["y"]))
    for quien, Q, c, des in gente: h = se_marcan(de(Q, c, des, total), que, agua); H += h; S += suceden(h, quien, total)
    for quien, D, des in trabajan:
        h = [x for a, b, S_ in D.partes for x in de_pies(S_.pies, D.t, a, a == 0, des)]; u = [mia(x, D.matriz) for x in h]; v = se_marcan(u, que, agua); H += v; S += suceden(v, quien, total); hoyos.setdefault(id(D.madre), (D.madre, []))[1].extend(v)
    for m, v in hoyos.values(): v and m.hoyo_ and monta(m.hoyo_, [mia(x, m.matriz.inverted()) for x in v], True, [(q[1], q[2]) for q in m.claves])      # en el suelo que se abre, que va aparte
    if H: [monta(o, H) for o in list(bpy.data.objects) if o.type == "MESH" and o.library is None and o.name.split(" · ")[0].split(".")[0] in ("Suelo", "Arena", "Orilla")]
    return len(H), sorted(S, key=lambda x: x["s"])


def _vector(x, y):
    from mathutils import Vector
    return Vector((x, y, 0.0))
