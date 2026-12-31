"""Mallas que se pueden medir: a cuánto queda un punto de una cosa, cuánto se mete en ella y qué hay debajo. Es la regla de medir de `revisor.py`.

Dentro de Blender usa su árbol (BVH), que es rápido; fuera, las mismas cuentas con numpy, para poder probarlo sin abrirlo (panel/pruebas/prueba_revisor.py)."""
import numpy as np

try:
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    RAYOS = [Vector(v).normalized() for v in ((0.31, 0.22, 0.93), (-0.87, 0.41, 0.27), (0.15, -0.94, 0.30))]      # torcidos, para no ir por el canto de una caja
except (ImportError, TypeError): BVHTree = None      # fuera de Blender, o con el `bpy` de mentira de las pruebas

SUELDA = 1e-5              # metros: dos vértices más juntos que esto son el mismo (al importar una malla, cada cara trae los suyos)
TROZO = 1_500_000          # punto por triángulo que se calculan de una vez, para no llenar la memoria


def triangulos(C):
    """Las caras, de los lados que sean, en triángulos."""
    if isinstance(C, np.ndarray) and C.ndim == 2 and C.shape[1] == 3: return C.astype(int)
    r = [(c[0], c[i], c[i + 1]) for c in C for i in range(1, len(c) - 1)]; return np.array(r, int).reshape(-1, 3)


def caja(tam, sitio=(0, 0, 0)):
    """Una caja, con su centro en `sitio`: (vértices, caras)."""
    h = np.array(tam, float) / 2; V = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * h + np.array(sitio, float); return V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def torno(perfil, lados=32, sitio=(0, 0, 0)):
    """Un cuerpo de revolución alrededor de z, de su perfil [(radio, z)…]: (vértices, caras)."""
    a = np.linspace(0, 2 * np.pi, lados, endpoint=False); V = np.array([(max(r, 1e-6) * np.cos(b), max(r, 1e-6) * np.sin(b), z) for r, z in perfil for b in a]) + np.array(sitio, float); n = len(perfil)
    C = [(i * lados + j, i * lados + (j + 1) % lados, (i + 1) * lados + (j + 1) % lados, (i + 1) * lados + j) for i in range(n - 1) for j in range(lados)]; return V, C + [tuple(range(lados))[::-1], tuple((n - 1) * lados + j for j in range(lados))]


def _al_triangulo(P, A, B, C):
    """El punto más cercano de cada triángulo (m) a cada punto (k): (k, m, 3)."""
    ab, ac = B - A, C - A; ap = P[:, None] - A[None]; d1, d2 = (ap * ab).sum(-1), (ap * ac).sum(-1); bp = P[:, None] - B[None]; d3, d4 = (bp * ab).sum(-1), (bp * ac).sum(-1); cp = P[:, None] - C[None]; d5, d6 = (cp * ab).sum(-1), (cp * ac).sum(-1)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2; e = 1e-18; s = np.where(np.abs(va + vb + vc) < e, e, va + vb + vc); v, w = vb / s, vc / s
    R = A + v[..., None] * ab + w[..., None] * ac; pon = lambda q, x: np.where(q[..., None], x, R)
    t = np.clip((d4 - d3) / np.where(np.abs((d4 - d3) + (d5 - d6)) < e, e, (d4 - d3) + (d5 - d6)), 0, 1); R = pon((va <= 0) & (d4 - d3 >= 0) & (d5 - d6 >= 0), B + t[..., None] * (C - B))
    t = np.clip(d2 / np.where(np.abs(d2 - d6) < e, e, d2 - d6), 0, 1); R = pon((vb <= 0) & (d2 >= 0) & (d6 <= 0), A + t[..., None] * ac)
    t = np.clip(d1 / np.where(np.abs(d1 - d3) < e, e, d1 - d3), 0, 1); R = pon((vc <= 0) & (d1 >= 0) & (d3 <= 0), A + t[..., None] * ab)
    R = pon((d6 >= 0) & (d5 <= d6), C); R = pon((d3 >= 0) & (d4 <= d3), B); return pon((d1 <= 0) & (d2 <= 0), A)


def vueltas(P, A, B, C):
    """Cuántas veces rodea la malla a cada punto: 1, dentro; 0, fuera. Aguanta agujeros pequeños y piezas que se montan unas en otras, que con rayos no salen."""
    r = np.zeros(len(P)); paso = max(1, TROZO // max(1, len(A)))
    for i in range(0, len(P), paso):
        q = P[i:i + paso, None]; a, b, c = A - q, B - q, C - q; la, lb, lc = (np.linalg.norm(x, axis=-1) for x in (a, b, c)); r[i:i + paso] = np.arctan2((a * np.cross(b, c)).sum(-1), la * lb * lc + (a * b).sum(-1) * lc + (b * c).sum(-1) * la + (c * a).sum(-1) * lb).sum(1) / (2 * np.pi)
    return np.abs(r)


def _cerradas(V, T):
    """De cada triángulo, si es de una pieza cerrada (una caja) o abierta (una etiqueta, un mantel): solo lo cerrado tiene dentro."""
    if not len(T): return np.zeros(0, bool)
    _, u = np.unique(np.round(V / SUELDA).astype(np.int64), axis=0, return_inverse=True); u = u.reshape(-1); Q = u[T]; E = np.sort(np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 0]]]), axis=1); de = np.tile(np.arange(len(T)), 3); vale = E[:, 0] != E[:, 1]; E, de = E[vale], de[vale]
    z = np.arange(u.max() + 1)
    while True:                                                # las piezas sueltas: cada vértice se queda con el menor número de su pieza
        m = np.minimum(z[E[:, 0]], z[E[:, 1]]); y = z.copy(); np.minimum.at(y, E[:, 0], m); np.minimum.at(y, E[:, 1], m); y = y[y]
        if (y == z).all(): break
        z = y
    _, i, n = np.unique(E, axis=0, return_inverse=True, return_counts=True); suelta = n[i.reshape(-1)] % 2 == 1; p = z[E[:, 0]]; mal, hay = np.bincount(p, suelta, len(z)), np.bincount(p, minlength=len(z)); X = np.zeros((len(z), 3)); X[u] = V; lo, hi = np.full((len(z), 3), 1e9), np.full((len(z), 3), -1e9); np.minimum.at(lo, z, X); np.maximum.at(hi, z, X); corta = np.linalg.norm(hi - lo, axis=1); borde = np.bincount(p, suelta * np.linalg.norm(X[E[:, 0]] - X[E[:, 1]], axis=1), len(z))
    return ((borde <= 0.15 * corta) | (mal <= 0.02 * hay) & (borde <= corta))[z[Q[:, 0]]]      # un agujero de un pelo (los polos de un torno) no la abre; una caja sin tapa, por muchas caras que tenga, está abierta


def tapa(V, T):
    """La misma malla con los agujeros tapados, cada uno desde su centro: una mano cortada por la muñeca, una blusa por el cuello. Con el agujero abierto, lo que asoma por él parece estar dentro sin estarlo."""
    V, T = np.asarray(V, float), np.asarray(T, int).reshape(-1, 3)
    if not len(T): return V, T
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); n = len(V); id_, al = E[:, 0] * n + E[:, 1], E[:, 1] * n + E[:, 0]; sig = {}; [sig.setdefault(int(a), []).append(int(b)) for a, b in E[~np.isin(id_, al)]]; v, t = [V], [T]
    while sig:
        a = next(iter(sig)); L = [a]
        while L[-1] in sig:
            q = sig[L[-1]]; b = q.pop(); q or sig.pop(L[-1])
            if b == a: break
            L.append(b)
        if len(L) > 2: v.append(V[L].mean(0)[None]); t.append(np.stack([np.roll(L, -1), L, np.full(len(L), n)], 1)); n += 1
    return np.concatenate(v), np.concatenate(t)


def _islas(Q, T, V):
    """De cada punto, si cae en la caja de alguno de los trozos sueltos de esa malla."""
    e = np.arange(len(V)); r = np.zeros(len(Q), bool)
    while True:
        m = e[T].min(1); x = e.copy(); np.minimum.at(x, T.ravel(), np.repeat(m, 3)); x = x[x]
        if (x == e).all(): break
        e = x
    for k in np.unique(e[T[:, 0]]): v = V[np.unique(T[e[T[:, 0]] == k])]; r |= ((Q >= v.min(0)) & (Q <= v.max(0))).all(1)
    return r


class Forma:
    """Una cosa maciza: sus vértices y sus caras, en sus propios ejes y en metros (la escala ya va dentro), y dónde está ahora (`en`). `maciza`: aunque su malla tenga agujeros, por dentro está llena (un cuerpo, una mano)."""
    def __init__(s, V, C, M=None, maciza=False):
        s.V = np.asarray(V, float).reshape(-1, 3); s.T = triangulos(C); s.maciza = maciza; s.vale = len(s.V) > 0 and len(s.T) > 0; s.lo, s.hi = (s.V.min(0), s.V.max(0)) if s.vale else (np.zeros(3), np.zeros(3)); s.tam = s.hi - s.lo; s._todo = s._macizo = s._cerrada = None; s.en(np.eye(4) if M is None else M)

    def en(s, M): s.M = np.asarray(M, float); s.R, s.p = s.M[:3, :3], s.M[:3, 3]; return s

    def dentro(s, P): return (np.asarray(P, float).reshape(-1, 3) - s.p) @ s.R      # del mundo a sus ejes

    def fuera(s, P): return np.asarray(P, float).reshape(-1, 3) @ s.R.T + s.p

    def caja(s, mas=0.0):
        """Lo que ocupa en el mundo, con ese margen."""
        c = s.fuera(np.array([(x, y, z) for x in (s.lo[0], s.hi[0]) for y in (s.lo[1], s.hi[1]) for z in (s.lo[2], s.hi[2])])); return c.min(0) - mas, c.max(0) + mas

    @property
    def cerrada(s):
        if s._cerrada is None: s._cerrada = np.ones(len(s.T), bool) if s.maciza else _cerradas(s.V, s.T)
        return s._cerrada

    def _arbol(s, macizo=False):
        q = "_macizo" if macizo else "_todo"
        if getattr(s, q) is None:
            T = s.T[s.cerrada] if macizo else s.T; A, B, C = s.V[T[:, 0]], s.V[T[:, 1]], s.V[T[:, 2]]; n = np.cross(B - A, C - A); n = n / np.maximum(1e-18, np.linalg.norm(n, axis=1, keepdims=True)); setattr(s, q, (T, A, B, C, n, BVHTree.FromPolygons(s.V.tolist(), T.tolist()) if BVHTree and len(T) else None))
        return getattr(s, q)

    def _cerca(s, Q, macizo=False, tope=1e9):
        """De cada punto (en sus ejes): a cuánto queda, el más cercano y hacia dónde mira ahí la cara. Lo que esté a más de `tope`, a `tope`."""
        T, A, B, C, n, arbol = s._arbol(macizo); d, c, no = np.full(len(Q), float(tope)), Q.copy(), np.zeros_like(Q)
        if not len(T) or not len(Q): return d, c, no
        if arbol:
            for i, q in enumerate(Q):
                p, m, _, x = arbol.find_nearest(Vector(q), min(tope, 1e6))
                if p is not None: d[i], c[i], no[i] = x, p, m
            return d, c, no
        G = (A + B + C) / 3; r = np.sqrt(np.max([((v - G) ** 2).sum(1) for v in (A, B, C)], axis=0)); z = np.floor(Q / 0.02).astype(int); o = np.lexsort(z.T)
        for i in range(0, len(Q), 48):                         # de cada puñado de puntos vecinos, solo los triángulos que pueden ser el más cercano: los demás ya quedan más lejos que el centro de alguno
            e = o[i:i + 48]; q = Q[e]; m = q.mean(0); R = float(np.linalg.norm(q - m, axis=1).max()); g = np.linalg.norm(G - m, axis=1); u = np.flatnonzero(g - r - R <= min(float(g.min()) + R, tope))
            if not len(u): continue
            X = _al_triangulo(q, A[u], B[u], C[u]); x = np.linalg.norm(X - q[:, None], axis=-1); k = x.argmin(1); j = np.arange(len(q)); ve = x[j, k] < tope; e = e[ve]; d[e], c[e], no[e] = x[j, k][ve], X[j, k][ve], n[u[k]][ve]
        return d, c, no

    def _confirma(s, Q):
        """De cada punto (en sus ejes), si de verdad está dentro. Con el árbol de Blender, tres rayos: por cada uno se sale de la malla una vez más de las que se entra. Si no, dando la vuelta entera."""
        _, A, B, C, _, arbol = s._arbol(True)
        if not arbol: return vueltas(Q, A, B, C) > 0.5
        r = np.zeros(len(Q), int)
        for d in RAYOS:
            for i, q in enumerate(Q):
                o, n = Vector(q), 0
                for _ in range(40):
                    p, m, _, x = arbol.ray_cast(o, d)
                    if p is None: break
                    n += 1 if m.dot(d) > 0 else -1; o = p + d * 2e-5
                r[i] += n > 0
        return r >= 2

    def lejos(s, P, tope=0.5):
        """A cuántos metros le queda cada punto del mundo (de su superficie, por fuera o por dentro)."""
        return s._cerca(s.dentro(P), False, tope)[0] if s.vale else np.full(len(np.atleast_2d(P)), float(tope))

    def arrimo(s, P, tope=0.5):
        """Lo que le queda al punto que más cerca está, y nada más: empieza por los que pueden estarlo y para cuando los demás ya no pueden."""
        if not s.vale or not len(P): return float(tope)
        Q = s.dentro(P); al = np.linalg.norm(np.maximum(np.maximum(s.lo - Q, Q - s.hi), 0), axis=1); o = np.argsort(al, kind="stable"); x = float(tope)
        for i in range(0, len(o), 32):
            j = o[i:i + 32]
            if al[j[0]] >= x: break
            x = min(x, float(s._cerca(Q[j], False, x)[0].min()))
        return x

    def signo(s, P):
        """A cuánto queda cada punto del mundo de su superficie; en negativo, si está dentro. Es con lo que se cierran los dedos (agarres.py): sobre la cosa de verdad y no sobre la caja que la rodea."""
        P = np.asarray(P, float); Q = s.dentro(P); d = s._cerca(Q)[0]; i = np.flatnonzero(((Q > s.lo) & (Q < s.hi)).all(1) & (d > 5e-4))
        if len(i) and s.cerrada.any(): v = s._confirma(Q[i]); d[i[v]] *= -1
        return float(d[0]) if P.ndim == 1 else d

    def hondo(s, P, desde=0.002):
        """Lo más que se mete en ella uno de esos puntos: (metros, qué punto, cuántos hay dentro). (0, None, 0) si no se mete ninguno más de `desde`."""
        P = np.asarray(P, float).reshape(-1, 3)
        if not s.vale or not len(P): return 0.0, None, 0
        Q = s.dentro(P); i = np.flatnonzero(((Q > s.lo + 1e-6) & (Q < s.hi - 1e-6)).all(1))
        if not len(i): return 0.0, None, 0
        T, A, B, C, _, arbol = s._arbol(True)
        if not len(T): return 0.0, None, 0
        if not arbol:                                          # sin el árbol de Blender, primero lo barato: lo que no cae en la caja de ningún trozo suelto (un dedo, el asa) no puede estar dentro
            i = i[_islas(Q[i], T, s.V)]
            if not len(i): return 0.0, None, 0
        d, c, n = s._cerca(Q[i], True); u = np.flatnonzero((d > desde) & (((c - Q[i]) * n).sum(1) > 0)); u = u[np.argsort(-d[u])]
        for k in range(0, min(len(u), 96), 12):                # la normal se equivoca en los cantos: se confirma, de lo más hondo a lo menos
            j = u[k:k + 12]; v = s._confirma(Q[i[j]])
            if v.any(): x = j[np.flatnonzero(v)[0]]; return float(d[x]), P[i[x]], int(len(u) - k)
        return 0.0, None, 0

    @property
    def lamina(s):
        """Si es algo fino y plano (una hoja, una carta, una ficha), hacia dónde mira su cara, en sus ejes; si no, None."""
        if not hasattr(s, "_lamina"):
            s._lamina = None
            if s.vale: X = s.V - s.V.mean(0); E = np.linalg.svd(X, full_matrices=False)[2]; g = np.ptp(X @ E.T, axis=0); s._lamina = E[2] if len(E) > 2 and g[2] < 0.012 and g[1] > 0.02 else None
        return s._lamina

    def puntos(s, paso=0.006, entre=None, tope=6000):
        """Puntos repartidos por su superficie, en el mundo. `entre`: (de, a), solo los que caigan en esa caja: así una mesa entera da los de debajo de la mano, y no miles."""
        if not s.vale: return np.zeros((0, 3))
        A, B, C = (s.fuera(s.V[s.T[:, k]]) for k in range(3)); lo, hi = entre or (np.full(3, -1e9), np.full(3, 1e9)); lo, hi = np.asarray(lo, float), np.asarray(hi, float); r = []
        for _ in range(14):
            q = np.stack([A, B, C]); ve = (q.min(0) <= hi).all(1) & (q.max(0) >= lo).all(1); A, B, C = A[ve], B[ve], C[ve]
            if not len(A): break
            L = np.stack([np.linalg.norm(B - A, axis=1), np.linalg.norm(C - B, axis=1), np.linalg.norm(A - C, axis=1)]).max(0); ya = L <= paso
            if len(A) > 4 * tope: ya[:] = True
            r += [A[ya], B[ya], C[ya], (A[ya] + B[ya] + C[ya]) / 3]; A, B, C = A[~ya], B[~ya], C[~ya]
            if not len(A): break
            ab, bc, ca = (A + B) / 2, (B + C) / 2, (C + A) / 2; A, B, C = np.concatenate([A, ab, ca, ab]), np.concatenate([ab, B, bc, bc]), np.concatenate([ca, bc, C, ca])
        else: r += [(A + B + C) / 3]
        P = np.concatenate(r) if r else np.zeros((0, 3)); P = P[((P >= lo) & (P <= hi)).all(1)]
        if len(P): c = np.round((P - P.min(0)) / (0.5 * paso)).astype(np.int64); P = P[np.unique(c[:, 0] + c[:, 1] * 2097152 + c[:, 2] * 4398046511104, return_index=True)[1]]      # uno por casilla
        return P if len(P) <= tope else P[np.linspace(0, len(P) - 1, tope).astype(int)]

    def rayo(s, o, d, largo=1e3):
        """Lo primero que toca un rayo que sale de `o` (en el mundo): a cuántos metros, o None. Vale cualquier cara, mire hacia donde mire."""
        if not s.vale: return None
        T, A, B, C, _, arbol = s._arbol(); q, u = s.dentro([o])[0], np.asarray(d, float) @ s.R; u = u / np.linalg.norm(u)
        if arbol: x = arbol.ray_cast(Vector(q), Vector(u), largo); return None if x[0] is None else float(x[3])
        e1, e2 = B - A, C - A; h = np.cross(u, e2); a = (e1 * h).sum(1); ok = np.abs(a) > 1e-14; f = 1 / np.where(ok, a, 1); w = q - A; x = f * (w * h).sum(1); g = np.cross(w, e1); y = f * (g @ u); t = f * (e2 * g).sum(1); ve = ok & (x >= -1e-9) & (y >= -1e-9) & (x + y <= 1 + 1e-9) & (t > 1e-9) & (t < largo); return float(t[ve].min()) if ve.any() else None


def _separadas(a, b, margen):
    (l0, h0), (l1, h1) = a.caja(), b.caja(); lo, hi = np.maximum(l0, l1) - margen, np.minimum(h0, h1) + margen; return (lo, hi) if (lo < hi).all() else None


def se_montan(a, b, paso=0.006, margen=0.002):
    """Cuánto se mete una cosa en otra, mirado desde las dos: (metros, dónde). Hacen falta las dos cuentas: de un cuerpo que corta un tablero fino, los puntos del cuerpo solo se hunden medio grueso del tablero,
    pero los del tablero van hasta el fondo del cuerpo."""
    if (en := _separadas(a, b, margen)) is None: return 0.0, None
    lo, hi = en; paso = max(paso, float((hi - lo).max()) / 60); x, p, _ = b.hondo(a.puntos(paso, (lo, hi))); y, q, _ = a.hondo(b.puntos(paso, (lo, hi))); return (x, p) if x >= y else (y, q)
