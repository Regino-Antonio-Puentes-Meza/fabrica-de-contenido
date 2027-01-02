"""Volúmenes de muñeco hechos con distancias: se funden unos con otros, se cortan y se convierten en malla (solo numpy).

Un volumen es una función que dice a qué distancia está cada punto de su superficie (negativa, dentro) y la caja que lo contiene. Con
eso, una cabeza que no es un círculo son seis números, una prenda es el cuerpo engordado y recortado, y una costura es la línea donde
una segunda función vale cero. Metros; x a la derecha, y arriba, z hacia quien mira.
"""
from __future__ import annotations

import numpy as np

F = np.float32


def A(x): return np.asarray(x, F)
def lados(f): return une(f(-1), f(1))                        # lo mismo a un lado y al otro
def suave(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def pico(x): return 2 * np.abs(x - np.floor(x + 0.5))       # el borde de una tijera dentada


class Vol:
    def __init__(self, f, lo, hi): self.f, self.lo, self.hi = f, A(lo), A(hi)
    def __call__(self, P): return self.f(P)


# ---- piezas sueltas
def bola(c, r):
    c, r = A(c), A(np.broadcast_to(r, 3))

    def f(P):
        q = (P - c) / r; k0 = np.sqrt((q * q).sum(1)); q = q / r; k1 = np.sqrt((q * q).sum(1))
        return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
    return Vol(f, c - r, c + r)


def curva(pts, n=20):
    """Una curva suave que pasa por los puntos (Catmull-Rom centrípeta, a trozos iguales)."""
    p = A(pts)
    if len(p) == 2: t = np.linspace(0, 1, n)[:, None]; return p[0] * (1 - t) + p[1] * t
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); s = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]; a, b, c, d = q[i - 1], q[i], q[i + 1], q[i + 2]
        s.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    s = np.vstack([*s, p[-1:]])
    return remuestrea(s, n)


def remuestrea(s, n):
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s, axis=0), axis=1))]; u = np.linspace(0, l[-1], n)
    return np.stack([np.interp(u, l, s[:, k]) for k in range(s.shape[1])], 1).astype(F)


def interpola(xs, ys, x):
    """Curva suave por unos pocos puntos (Hermite monótona a ojo): los anchos de una cabeza, los radios de una cola."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float); x = np.clip(x, xs[0], xs[-1]); m = np.gradient(ys, xs)
    i = np.clip(np.searchsorted(xs, x, side="right") - 1, 0, len(xs) - 2); h = xs[i + 1] - xs[i]; t = (x - xs[i]) / h
    return ((2 * t ** 3 - 3 * t ** 2 + 1) * ys[i] + (t ** 3 - 2 * t ** 2 + t) * h * m[i] + (3 * t ** 2 - 2 * t ** 3) * ys[i + 1] + (t ** 3 - t ** 2) * h * m[i + 1]).astype(F)


def tubo(pts, r, n=20, plano=None):
    """Un tubo que sigue la curva: `r`, un radio, una lista (repartida a lo largo) o [(t, radio), ...]. `plano`: (eje, k), aplastado en un eje."""
    c = curva(pts, n); t = np.linspace(0, 1, len(c))
    if np.isscalar(r): R = np.full(len(c), r, F)
    elif np.ndim(r[0]): R = interpola([a for a, _ in r], [b for _, b in r], t)
    else: R = interpola(np.linspace(0, 1, len(r)), r, t)
    e = np.ones(3, F)
    if plano: e[plano[0]] = 1 / plano[1]
    q = c * e; k = 1 / e.max()

    def f(P):
        P = P * e; d = np.full(len(P), 9, F)
        for i in range(len(q) - 1):
            ab = q[i + 1] - q[i]; pa = P - q[i]; h = np.clip((pa @ ab) / max(float(ab @ ab), 1e-12), 0, 1)
            v = pa - h[:, None] * ab; d = np.minimum(d, np.sqrt((v * v).sum(1)) - (R[i] + h * (R[i + 1] - R[i])))
        return d * k
    m = R.max(); return cerca(Vol(f, c.min(0) - m, c.max(0) + m))


def cerca(v, margen=0.05):
    """El mismo volumen, sin calcular lo que está lejos: ahí basta con la distancia a su caja."""
    def f(P):
        d = np.sqrt((np.maximum(0, np.maximum(v.lo - P, P - v.hi)) ** 2).sum(1)); m = np.flatnonzero(d < margen)
        if len(m): d[m] = v(P[m])
        return d
    return Vol(f, v.lo, v.hi)


def huevo(c, r, ancho=((-1, 1), (1, 1)), fondo=None, tuerce=None, nuca=1.0, n=2.0):
    """Un elipsoide que no es un elipsoide: `ancho` y `fondo`, cuánto se abre a cada altura t (de -1, abajo, a 1, arriba); `tuerce`, cuánto
    se va de lado (en radios); `nuca`, el fondo de la mitad de atrás; `n`, 2 redondo y más, hacia la caja."""
    c, r = A(c), A(r); fondo = fondo or ancho; ax, ay = zip(*ancho); bx, by = zip(*fondo)
    tx, ty = zip(*(tuerce or ((-1, 0), (1, 0))))

    def g(P):
        q = (P - c) / r; t = np.clip(q[:, 1], -1.15, 1.15); x = (q[:, 0] - interpola(tx, ty, t)) / interpola(ax, ay, t); z = q[:, 2] / interpola(bx, by, t)
        z = np.where(z < 0, z / nuca, z); return (np.abs(x) ** n + np.abs(q[:, 1]) ** n + np.abs(z) ** n) ** (1 / n) - 1
    m = max(max(ay), max(by)) * 1.02; d = abs(A(ty)).max() * r[0]
    return Vol(distancia(g), c - r * A([m, 1.02, m * max(nuca, 1)]) - A([d, 0, 0]), c + r * A([m, 1.02, m]) + A([d, 0, 0]))


def distancia(g, h=1e-3):
    """Cualquier función que valga 0 en la superficie, convertida en (casi) distancia: se divide por lo que cambia."""
    def f(P):
        v = g(P); G = np.stack([g(P + e) - v for e in np.eye(3, dtype=F) * F(h)], 1) / h
        return v / np.maximum(np.sqrt((G * G).sum(1)), 0.4)
    return f


# ---- con ellas
def une(*vs, k=0.0):
    def f(P):
        d = vs[0](P)
        for v in vs[1:]:
            e = v(P)
            if k: h = np.maximum(k - np.abs(d - e), 0) / k; d = np.minimum(d, e) - h * h * k * 0.25
            else: d = np.minimum(d, e)
        return d
    return Vol(f, np.min([v.lo for v in vs], 0) - k * 0.3, np.max([v.hi for v in vs], 0) + k * 0.3)


def corta(v, g, k=0.008, caja=None):
    """El volumen, solo donde `g` es negativa, con el canto redondeado `k`."""
    g = g if callable(g) else g.__call__

    def f(P):
        a, b = v(P), g(P); h = np.maximum(k - np.abs(a - b), 0) / k; return np.maximum(a, b) + h * h * k * 0.25
    lo, hi = caja or (v.lo, v.hi); return Vol(f, np.maximum(v.lo, lo), np.minimum(v.hi, hi))


def junto(vs, lejos=0.2):
    """La unión de muchas piezas para mirar solo de cerca: cada una se calcula nada más que para los puntos que tiene a mano."""
    def f(P):
        d = np.full(len(P), lejos, F)
        for v in vs:
            m = np.flatnonzero(((P > v.lo - lejos) & (P < v.hi + lejos)).all(1))
            if len(m): d[m] = np.minimum(d[m], v(P[m]))
        return d
    return Vol(f, np.min([v.lo for v in vs], 0), np.max([v.hi for v in vs], 0))


def engorda(v, t): return Vol(lambda P: v(P) - t, v.lo - t, v.hi + t)
def menos(g): return lambda P: -g(P)


def surco(v, g, hondo=0.004, ancho=0.007):
    """Un surco (o, con `hondo` negativo, un cordón) por donde `g` vale cero."""
    return Vol(lambda P: v(P) + hondo * np.exp(-(g(P) / ancho) ** 2), v.lo - 0.005, v.hi + 0.005)


def giro(rx=0, ry=0, rz=0):
    a, b, c = np.radians([rx, ry, rz]); X = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    Y = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]]); Z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return (Y @ X @ Z).astype(F)


def pon(v, en=(0, 0, 0), M=None, esc=1.0):
    """El volumen, girado, escalado y llevado a otro sitio."""
    en = A(en); M = np.eye(3, dtype=F) if M is None else M
    e = np.array([[x, y, z] for x in (v.lo[0], v.hi[0]) for y in (v.lo[1], v.hi[1]) for z in (v.lo[2], v.hi[2])], F) * esc @ M.T + en
    return Vol(lambda P: v((P - en) @ M / esc) * esc, e.min(0), e.max(0))


def espejo(v): s = A([-1, 1, 1]); return Vol(lambda P: v(P * s), [-v.hi[0], *v.lo[1:]], [-v.lo[0], *v.hi[1:]])


def a_ras(v, d, fuera=0.0, desde=(0, 0, 0)):
    """El punto de la superficie de `v` (a `fuera` metros) en cada dirección `d` desde un centro, o cada una desde el suyo."""
    d = np.atleast_2d(A(d)); d = d / np.linalg.norm(d, axis=1, keepdims=True); r = np.full(len(d), 0.7, F); o = A(desde)
    for _ in range(70):
        antes, r = r, r - np.clip(v(o + d * r[:, None]) - fuera, -0.02, 0.05) * 0.8
        if (antes == r).all(): break                          # ya no se mueve: las que faltan darían lo mismo
    return o + d * r[:, None]


def al_frente(v, x, y, fuera=0.0):
    """El punto de la superficie de `v` visto de frente en (x, y). Con listas, todos de una vez, que es mucho más rápido que de uno en uno."""
    X, Y = np.atleast_1d(A(x)), np.atleast_1d(A(y)); P = np.stack(np.broadcast_arrays(X, Y, F(0.7)), 1).astype(F)
    for _ in range(80):
        z = P[:, 2].copy(); P[:, 2] -= np.clip(v(P) - fuera, -0.02, 0.05) * 0.8
        if (z == P[:, 2]).all(): break
    return P if np.ndim(x) else P[0]


# ---- la malla
def pendiente(v, P, h=6e-4):
    G = np.stack([v(P + e) - v(P - e) for e in np.eye(3, dtype=F) * F(h)], 1); return G / np.maximum(np.linalg.norm(G, axis=1, keepdims=True), 1e-9)


def malla(v, paso=0.008, alisa=2):
    """Los puntos, las caras (triángulos) y las normales de un volumen: redes de superficie, y cada punto llevado a su sitio exacto."""
    lo, hi = v.lo - 2 * paso, v.hi + 2 * paso; n = np.ceil((hi - lo) / paso).astype(int) + 1; ejes = [lo[i] + paso * np.arange(n[i], dtype=F) for i in range(3)]
    # primero, una rejilla cuatro veces más ancha: donde la superficie queda lejos no hace falta la fina
    ancha = v(np.stack(np.meshgrid(*[lo[i] + 4 * paso * np.arange((n[i] - 1) // 4 + 2, dtype=F) for i in range(3)], indexing="ij"), -1).reshape(-1, 3)).reshape([(n[i] - 1) // 4 + 2 for i in range(3)])
    D = ancha[np.ix_(*[np.rint(np.arange(n[i]) / 4).astype(int) for i in range(3)])].astype(F); q = np.argwhere(np.abs(D) < 7.5 * paso); D[tuple(q.T)] = v((lo + paso * q).astype(F))
    s = D < 0; m = n - 1; suma, cuenta = np.zeros((*m, 3), F), np.zeros(m, F); uno = np.eye(3, dtype=int)
    corte = lambda o: tuple(slice(o[i], o[i] + m[i]) for i in range(3))
    for a in range(3):
        b, c = [x for x in range(3) if x != a]
        for ob in (0, 1):
            for oc in (0, 1):
                o = uno[b] * ob + uno[c] * oc; d0, d1 = D[corte(o)], D[corte(o + uno[a])]; x = (d0 < 0) != (d1 < 0)
                t = np.where(x, d0 / np.where(x, d0 - d1, 1), 0); suma += (x[..., None] * o + (t * x)[..., None] * uno[a]).astype(F); cuenta += x
    viva = cuenta > 0; idx = np.full(m, -1); idx[viva] = np.arange(viva.sum()); ijk = np.argwhere(viva)
    V = (lo + paso * (ijk + suma[viva] / cuenta[viva][:, None])).astype(F); caras = []
    for a in range(3):                                      # una cara por arista de la rejilla que cruza la superficie
        b, c = (a + 1) % 3, (a + 2) % 3; r = [slice(None)] * 3; r[a] = slice(0, n[a] - 1); r[b] = slice(1, n[b] - 1); r[c] = slice(1, n[c] - 1); r2 = list(r); r2[a] = slice(1, n[a])
        d0, d1 = s[tuple(r)], s[tuple(r2)]; e = np.argwhere(d0 != d1)
        if not len(e): continue
        base = e.copy(); base[:, b] += 1; base[:, c] += 1; q = [idx[tuple((base - uno[b] * i - uno[c] * j).T)] for i, j in ((1, 1), (0, 1), (0, 0), (1, 0))]
        q = np.stack(q, 1); vuelta = ~d0[tuple(e.T)]; q[vuelta] = q[vuelta][:, ::-1]; caras.append(q)
    Q = np.vstack(caras)
    ar = np.vstack([Q[:, [i, (i + 1) % 4]] for i in range(4)]); ve = np.bincount(ar.ravel(), minlength=len(V))[:, None]
    for _ in range(alisa):                                  # se reparten los puntos por la superficie, y vuelta a ella
        S = np.zeros_like(V); np.add.at(S, ar[:, 0], V[ar[:, 1]]); np.add.at(S, ar[:, 1], V[ar[:, 0]]); N = pendiente(v, V); mv = S / ve - V
        V = V + 0.6 * (mv - (mv * N).sum(1, keepdims=True) * N); V = V - np.clip(v(V), -paso, paso)[:, None] * N
    N = pendiente(v, V); V = V - np.clip(v(V), -paso, paso)[:, None] * N
    for _ in range(2):                                      # una normal que no se parece a la de sus vecinas es un salto entre dos piezas, no una forma
        S = np.zeros_like(N); np.add.at(S, ar[:, 0], N[ar[:, 1]]); np.add.at(S, ar[:, 1], N[ar[:, 0]]); S /= np.maximum(np.linalg.norm(S, axis=1, keepdims=True), 1e-9); rara = (S * N).sum(1) < 0.94; N[rara] = S[rara]
    d = np.linalg.norm(V[Q[:, 0]] - V[Q[:, 2]], axis=1) <= np.linalg.norm(V[Q[:, 1]] - V[Q[:, 3]], axis=1)
    T = np.vstack([Q[d][:, [0, 1, 2]], Q[d][:, [0, 2, 3]], Q[~d][:, [0, 1, 3]], Q[~d][:, [1, 2, 3]]])
    return V, T, N, Q


def linea(v, m, g, cada=0.02):
    """Las líneas donde `g` vale cero sobre la malla `m`, en orden y a trozos iguales: [(puntos, normales, cerrada)]. Son las costuras."""
    salen = []
    for p, cerrada in cadenas(m[0], m[3], g(m[0])):
        largo = np.linalg.norm(np.diff(p, axis=0), axis=1).sum()
        if largo < 3 * cada: continue
        for _ in range(3): p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
        p = remuestrea(p, int(round(largo / cada)) + 1)
        for _ in range(2): p = p - np.clip(v(p), -0.01, 0.01)[:, None] * pendiente(v, p)
        salen.append((p, pendiente(v, p), cerrada))
    return salen


def cadenas(V, Q, d):
    """Por dónde pasa el cero de `d` (un número por punto) en una malla de cuadriláteros: [(puntos en orden, cerrada)]."""
    pares = {}; sitio = {}
    for q in Q[((d[Q] < 0).sum(1) % 4) != 0]:
        cr = []
        for i in range(4):
            a, b = int(q[i]), int(q[(i + 1) % 4])
            if (d[a] < 0) != (d[b] < 0):
                k = (min(a, b), max(a, b)); cr.append(k)
                if k not in sitio: t = d[a] / (d[a] - d[b]); sitio[k] = V[a] * (1 - t) + V[b] * t
        for i in range(0, len(cr) - 1, 2): pares.setdefault(cr[i], []).append(cr[i + 1]); pares.setdefault(cr[i + 1], []).append(cr[i])
    salen, vistos = [], set()
    for ini in sorted(pares, key=lambda k: len(pares[k])):   # primero, las que tienen punta
        if ini in vistos: continue
        cam, k = [ini], ini; vistos.add(ini)
        while True:
            s = next((x for x in pares[k] if x not in vistos), None)
            if s is None: break
            vistos.add(s); cam.append(s); k = s
        cerrada = len(cam) > 3 and cam[0] in pares[cam[-1]]; salen.append((A([sitio[x] for x in cam + ([cam[0]] if cerrada else [])]), bool(cerrada)))
    return salen


def rebanada(v, z, paso=0.0045, entero=False, mete=0.0):
    """El corte de un volumen a la altura `z`, en contornos cerrados (x, y): una hoja de papel recortada. `entero`: no el corte, sino su silueta
    vista de frente; `mete`, cuánto más pequeña."""
    ex, ey = [np.arange(v.lo[i] - 2 * paso, v.hi[i] + 3 * paso, paso, dtype=F) for i in (0, 1)]; X, Y = np.meshgrid(ex, ey, indexing="ij"); P = np.stack([X.ravel(), Y.ravel(), np.full(X.size, z, F)], 1); d = v(P) if not entero else np.min([v(np.column_stack([P[:, :2], np.full(X.size, q, F)])) for q in np.linspace(v.lo[2], v.hi[2], max(9, int((v.hi[2] - v.lo[2]) / 0.006)), dtype=F)[1:-1]], 0) + mete      # más juntos que lo que mide de grueso una hoja
    if d.min() >= 0: return []
    n, k = X.shape; i, j = [a.ravel() for a in np.meshgrid(np.arange(n - 1), np.arange(k - 1), indexing="ij")]; a = i * k + j; sale = []
    for p, cerrada in cadenas(P, np.stack([a, a + k, a + k + 1, a + 1], 1), d):
        if not cerrada: continue
        q = p[:-1, :2]
        for _ in range(4): q = (np.roll(q, 1, 0) + 2 * q + np.roll(q, -1, 0)) / 4
        l = np.linalg.norm(np.diff(np.vstack([q, q[:1]]), axis=0), axis=1).sum()
        if l > 0.03: sale.append(remuestrea(np.vstack([q, q[:1]]), max(10, int(l / 0.009)))[:-1])
    return sale

def sombra_propia(P, N, total, pasos=(0.012, 0.03, 0.06, 0.11, 0.18), fuerza=1.35, Q=None, alisa=6):
    """Lo que se tapan unas piezas a otras (0, hundido; 1, al aire), mirando hacia fuera a varias distancias."""
    o = np.zeros(len(P), F); peso = 0
    for i, h in enumerate(pasos):
        w = 0.72 ** i; o += w * np.clip((h - total(P + N * F(h))) / h, 0, 1); peso += w
    o = o / peso
    if Q is not None:                                        # repartida entre vecinos: donde se juntan dos volúmenes la normal da un salto y salían motas
        ar = np.vstack([Q[:, [i, (i + 1) % 4]] for i in range(4)]); n = np.maximum(np.bincount(ar.ravel(), minlength=len(P)), 1)
        for _ in range(alisa): o = 0.4 * o + 0.6 * (np.bincount(ar[:, 0], o[ar[:, 1]], len(P)) + np.bincount(ar[:, 1], o[ar[:, 0]], len(P))) / n
    return np.clip(1 - fuerza * o, 0.12, 1).astype(F)


def mapa_frente(v, medio, n=96, z0=0.7):
    """A qué z está la superficie vista de frente, en una rejilla de n x n de lado 2·medio: sobre ella se cose la cara."""
    s = np.linspace(-medio, medio, n, dtype=F); X, Y = np.meshgrid(s, s, indexing="xy"); P = np.stack([X.ravel(), Y.ravel(), np.full(n * n, z0, F)], 1); fin = np.zeros(n * n, bool)
    for _ in range(90):
        d = v(P); fin |= P[:, 2] < -z0; P[:, 2] -= np.where(fin, 0, np.clip(d * 0.8, -0.02, 0.05))
    P[(np.abs(v(P)) > 2e-3) | fin, 2] = -9
    return P[:, 2].reshape(n, n)
