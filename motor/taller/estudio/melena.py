"""Cómo se mueve una melena, una coleta o unas trenzas: con su peso, su inercia y lo que se encuentran por el camino, que es la cabeza, el cuello, el tronco, los hombros y los brazos de quien las lleva.

Se calcula una sola vez, al montar la escena, y solo para unas pocas mechas de las miles de pelos que hay; cada pelo va con las que tiene más cerca. Lo que sale se guarda en la escena (retoques.peina), así que cada fotograma se
pinta por separado, en cualquier máquina y en cualquier orden, y sale igual. La forma de reposo es la del peinado: con la cabeza derecha y quieta no se mueve ni un pelo.

    m = mechas(p, de, k, s, c)               de cada pelo, sus tres mechas y cuánto le toca de cada una; y las mechas, en unos pocos puntos desde donde dejan de apoyarse en la cabeza
    d = cae(m, cabeza, pecho, brazos, med)   (momentos, mechas, puntos, 3): lo que se aparta cada punto de colgar a plomo (`a_plomo`), en los ejes de la cabeza

`cabeza` y `pecho` llevan del cuerpo como se modeló al sitio donde está en cada momento (N, 4, 4), y `brazos`, el hombro, el codo y la muñeca de los dos (N, 2, 3, 3). Un momento cada `PASO` fotogramas; entre uno y otro, lo de en medio.
Sin Blender. Metros, segundos y grados; la persona mira a -y."""
from types import SimpleNamespace

import numpy as np

from movimiento import FPS, suave

MECHAS, PUNTOS, PASO = 170, 9, 2      # cuántas, en cuántos puntos cada una, y cada cuántos fotogramas se guardan
CUELGA = 0.10                      # metros desde donde un pelo deja de apoyarse en la cabeza hasta donde ya solo manda su peso
VUELVE = 3.4, 1.25                 # con qué prisa vuelve a colgar cada punto, en vueltas por segundo: junto a la cabeza y en la punta
FRENA, ROZA = 0.42, 0.62           # cuánto se para sola (1, sin pasarse nunca), y lo que le queda de su paso cuando toca el cuerpo
PEGADO = 0.007                     # metros que se queda fuera de lo que toca
ESTIRA = 1.08                      # lo que se le deja estirar a un trozo de mecha
TIRA = 22.0                        # y con cuánta fuerza, como mucho, vuelve a colgar: algo más de dos veces su peso


def repasa(p, de, s, m=PUNTOS):
    """Cada pelo en `m` puntos repartidos por igual desde donde deja de apoyarse (a `s` metros de su raíz) hasta la punta (N, m, 3), y lo que mide entero. `p`: los puntos de todos, seguidos; `de`: dónde empieza cada uno, y el final."""
    p, de = np.asarray(p, float), np.asarray(de, int); a, n = de[:-1], np.diff(de); paso = np.r_[0.0, np.linalg.norm(np.diff(p, axis=0), axis=1)]; paso[a] = 0; S = np.cumsum(paso); S -= np.repeat(S[a], n); L = S[de[1:] - 1]
    salto = L.max() + 1.0; i = np.arange(len(a))[:, None] * salto; t = np.minimum(s, L)[:, None] + (L - np.minimum(s, L))[:, None] * np.linspace(0, 1, m); j = np.clip(np.searchsorted(S + np.repeat(i[:, 0], n), (t + i).ravel()).reshape(t.shape), a[:, None] + 1, de[1:, None] - 1); f = np.clip((t - S[j - 1]) / np.maximum(1e-9, S[j] - S[j - 1]), 0, 1)
    return p[j - 1] + (p[j] - p[j - 1]) * f[..., None], L


def mechas(p, de, k, s, c, n=MECHAS, semilla=5):
    """Las mechas de un peinado: las que mejor se lo reparten, cada una con la forma media de los pelos que van con ella. `k`, `s`, `c`: lo que da `retoques.suelto`."""
    az = np.random.default_rng(semilla); Q, L = repasa(p, de, s); van = np.flatnonzero(c > 0.05); r = np.concatenate([Q[:, 0], 0.7 * Q[:, PUNTOS // 2], 0.7 * Q[:, -1]], 1); u = r[van[az.permutation(len(van))[:4000]]]; e = [0]; d = ((u - u[0]) ** 2).sum(1)
    while len(e) < min(n, len(u)) and d.max() > 1e-6: e.append(int(d.argmax())); d = np.minimum(d, ((u - u[e[-1]]) ** 2).sum(1))      # la siguiente, la que más lejos queda de todas las que ya hay
    y = u[e]; g, w = np.zeros((len(r), 3), int), np.zeros((len(r), 3)); y2 = (y ** 2).sum(1)
    for i in range(0, len(r), 8000): q = r[i:i + 8000]; D = np.maximum(0, (q ** 2).sum(1)[:, None] + y2 - 2 * q @ y.T); o = np.argpartition(D, min(2, len(y) - 1), 1)[:, :3]; D = np.take_along_axis(D, o, 1); j = np.argsort(D, 1); o, D = np.take_along_axis(o, j, 1), np.take_along_axis(D, j, 1); o = np.pad(o, ((0, 0), (0, 3 - o.shape[1])), "edge"); D = np.pad(D, ((0, 0), (0, 3 - D.shape[1])), constant_values=1e9); g[i:i + 8000], w[i:i + 8000] = o, 1 / (D + 1e-4)
    w /= w.sum(1)[:, None]; pesa = np.bincount(g[van, 0], c[van], len(y)); hay = pesa > 0; R = np.stack([np.bincount(g[van, 0], c[van] * Q[van, i, x], len(y)) for i in range(PUNTOS) for x in range(3)], 1).reshape(len(y), PUNTOS, 3); R[hay] /= pesa[hay, None, None]; R[~hay] = 0.0
    if not hay.all(): solo = np.flatnonzero(~hay); R[solo] = Q[van][[int(((r[van] - y[i]) ** 2).sum(1).argmin()) for i in solo]]
    v = np.linspace(0, 1, PUNTOS); W = suave(0.0, CUELGA, (L - np.minimum(s, L))[:, None] * v) * c[:, None]; w_ = np.stack([np.bincount(g[van, 0], c[van] * W[van, i], len(y)) for i in range(PUNTOS)], 1); w_[hay] /= pesa[hay, None]; w_[~hay] = suave(0.0, CUELGA, 0.3 * v)      # lo que le puede el peso a cada mecha, el de sus pelos: el rizado mide más de lo que baja
    return SimpleNamespace(R=R, w=w_, de=g, pesa=w, largo=L)


def a_plomo(m, M):
    """Dónde estarían las mechas si no tropezaran con nada: cada una, girada en el punto donde deja de apoyarse. Lo mismo que hacen los nodos de la escena con cada pelo (retoques._cae)."""
    S = M[:3, :3]; e = float(np.cbrt(np.linalg.det(S))); A = m.R[:, :1]; d = S @ [0, 0, -1.0] / e; x = np.cross(d, [0, 0, -1.0]); l = np.linalg.norm(x); x = x / l if l > 1e-4 else S @ [1.0, 0, 0] / e; return A @ S.T + M[:3, 3] + _gira((m.R - A) @ S.T, x, np.arctan2(l, -d[2]) * m.w)


def _gira(v, e, a):
    """`v` girado `a` radianes (uno por punto) alrededor de `e`."""
    c, s = np.cos(a)[..., None], np.sin(a)[..., None]; return v * c + np.cross(e, v) * s + e * (v @ e)[..., None] * (1 - c)


def _capsula(X, a, b, r):
    """Lo lejos que está cada punto de esa pieza, y hacia dónde se sale."""
    ab = b - a; t = np.clip((X - a) @ ab / max(1e-9, float(ab @ ab)), 0, 1); d = X - a - t[..., None] * ab; l = np.maximum(1e-9, np.linalg.norm(d, axis=-1)); return l - r, d / l[..., None]


def _ovalo(q, c, ra): e = (q - c) / ra; r = np.maximum(1e-6, np.linalg.norm(e, axis=-1)); g = e / ra / r[..., None]; l = np.linalg.norm(g, axis=-1); return (r - 1) / l, g / l[..., None]


def _tronco(q, med):
    """El tronco, del cuello para abajo: a cada altura, un óvalo que se ensancha hasta los hombros y hasta el pecho. En los ejes del cuerpo como se modeló."""
    k = med["talla"]; W1, F1, y0 = med["tronco"]; h = (med["nuca"][2] - q[..., 2]) / k
    def baja(a, b, u, v): t = np.clip((h - u) / (v - u), 0, 1); return a + (b - a) * t * t * (3 - 2 * t), (b - a) * 6 * t * (1 - t) / (v - u)
    (W, dW), (F, dF) = baja(0.060 * k, W1, -0.02, 0.085), baja(0.045 * k, F1, -0.03, 0.13); x, y = q[..., 0], q[..., 1] - y0; r = np.maximum(1e-6, np.sqrt((x / W) ** 2 + (y / F) ** 2)); g = np.stack([x / W ** 2 / r, y / F ** 2 / r, (x ** 2 * dW / W ** 3 + y ** 2 * dF / F ** 3) / r / k], -1); l = np.maximum(1e-6, np.linalg.norm(g, axis=-1)); d = (r - 1) / l; g = g / l[..., None]; tapa = (-0.03 - h) * k; arriba = tapa > d      # y acaba en el cuello, con su tapa: cortado en seco, un mechón entraba y salía de él sin parar
    return np.where(arriba, tapa, d), np.where(arriba[..., None], [0, 0, 1.0], g)


def _al_reves(M): R = np.linalg.inv(M[:3, :3]); return R, -R @ M[:3, 3]


def _derecho(H, C, B, med):
    """El mismo, de pie y mirando adonde mira: desde ahí se le ve caer el pelo hasta como está cuando empieza el plano."""
    e = float(np.cbrt(np.linalg.det(C[:3, :3]))); f = C[:3, :3] @ [0, -1.0, 0]; f = f if np.hypot(f[0], f[1]) > 0.2 * e else -np.sign(f[2]) * C[:3, :3] @ [0, 0, 1.0]; a = np.arctan2(f[0], -f[1]); R = e * np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1.0]]); n = C[:3, :3] @ med["nuca"] + C[:3, 3]; M = np.eye(4); M[:3, :3], M[:3, 3] = R, n - R @ med["nuca"]
    q = np.linalg.solve(C[:3, :3], (B[:, 0] - C[:3, 3]).T).T @ R.T + M[:3, 3]; l = np.linalg.norm(np.diff(B, axis=1), axis=-1); return M, M.copy(), np.stack([q, q - [0, 0, 1] * l[:, :1], q - [0, 0, 1] * l.sum(1)[:, None]], 1)


def _entre(M, N, t):
    """De un sitio a otro, girando."""
    e = np.cbrt(np.linalg.det(M[:3, :3])); Q = N[:3, :3] @ np.linalg.inv(M[:3, :3]); an = np.arccos(np.clip((np.trace(Q) - 1) / 2, -1, 1)); v = np.array([Q[2, 1] - Q[1, 2], Q[0, 2] - Q[2, 0], Q[1, 0] - Q[0, 1]]); l = np.linalg.norm(v); R = M.copy(); R[:3, :3] = (_gira(M[:3, :3].T, v / l, np.full(3, an * t)).T if l > 1e-6 else M[:3, :3]); R[:3, 3] = M[:3, 3] + (N[:3, 3] - M[:3, 3]) * t; return R


def saltos(pecho, nuca):
    """En qué momentos el cuerpo no ha llegado andando desde el anterior: hay un corte, y todo cambia de sitio."""
    C = np.asarray(pecho, float); e2 = float(np.cbrt(np.linalg.det(C[0][:3, :3]))) ** 2; c = C[:, :3, :3] @ np.asarray(nuca, float) + C[:, :3, 3]; giro = lambda i: np.degrees(np.arccos(np.clip((np.trace(C[i][:3, :3] @ C[i - 1][:3, :3].T) / e2 - 1) / 2, -1, 1)))
    return [i for i in range(1, len(C)) if giro(i) > 42 or np.linalg.norm(c[i] - 2 * c[i - 1] + c[max(0, i - 2)]) > 0.36 and np.linalg.norm(c[i] - c[i - 1]) > 0.30]


def entre(total, corta=()):
    """De cada fotograma (el primero es el 1), entre qué dos momentos guardados cae y cuánto le toca del segundo: (total, 3). `corta`: {momento donde salta: si el fotograma de en medio ya está al otro lado}: ese es del uno o del otro, no de los dos."""
    f = np.arange(total); a = f // PASO; w = (f % PASO) / PASO; b = a + (w > 0)
    for i, ya in dict(corta).items(): q = (a == i - 1) & (w > 0); a[q] = b[q] = i if ya else i - 1; w[q] = 0
    return np.stack([a, b, w], 1).astype(float)


def cae(m, cabeza, pecho, brazos, med, suelo=None, dt=PASO / FPS, vueltas=4, antes=22, repasos=3):
    """Lo que se aparta cada punto de cada mecha de colgar a plomo. `med`: nuca, craneo y radios (el óvalo de la cabeza), cuello (lo que mide de radio), tronco (medio ancho, medio fondo y por dónde va su centro) y talla. `suelo`: a qué altura
    está el de debajo de su cabeza en cada momento; a quien se tumba, el pelo se le queda encima. Si entre un momento y el siguiente el cuerpo salta (un corte), vuelve a caer desde que estaba de pie."""
    H, C, B = (np.asarray(x, float) for x in (cabeza, pecho, brazos)); n, k = len(H), med["talla"]; R = m.R; G, P_ = R.shape[:2]; e = float(np.cbrt(np.linalg.det(H[0][:3, :3]))); tr = np.linalg.norm(np.diff(R, axis=1), axis=-1) * e; v = np.linspace(0, 1, P_); om = 2 * np.pi * (VUELVE[0] + (VUELVE[1] - VUELVE[0]) * v ** 0.6)[None, :, None]; h = dt / vueltas; nu = np.asarray(med["nuca"], float); cr, ra = np.asarray(med["craneo"], float), np.asarray(med["radios"], float)
    marg = PEGADO * k; d_c, d_n = (np.clip(d, -0.014 * k, marg) for d in (_ovalo(R, cr, ra)[0], _capsula(R, nu, cr, med["cuello"])[0])); d_t = np.minimum(_tronco(R, med)[0], marg)      # lo que el propio peinado ya tiene metido no se saca
    def fuera(X, M, N, b, z):
        toca = np.zeros(X.shape[:2], bool)
        def saca(d, g, deja): nonlocal X, toca; f = np.maximum(0.0, deja - d); f[:, 0] = 0; X = X + g * f[..., None]; toca |= f > 0
        Ri, ti = _al_reves(N); q = X @ Ri.T + ti; d, g = _tronco(q, med); saca(d * e, g @ N[:3, :3].T / e, e * (marg + (d_t - marg) * suave(0.09 * k, 0.02 * k, np.linalg.norm(q - R, axis=-1))))      # …mientras sigue donde lo peinaron: si se va a otro sitio, por fuera
        lo, hi = X.min((0, 1)) - 0.06 * k * e, X.max((0, 1)) + 0.06 * k * e
        for x in b: [saca(*_capsula(X, x[j], x[j + 1], r * k * e), 0.3 * marg * e) for j, r in ((0, 0.052), (1, 0.038)) if (np.maximum(x[j], x[j + 1]) > lo).all() and (np.minimum(x[j], x[j + 1]) < hi).all()]      # el brazo que ni se acerca, ni se mira
        saca(*_capsula(X, N[:3, :3] @ nu + N[:3, 3], M[:3, :3] @ cr + M[:3, 3], med["cuello"] * e), d_n * e); Ri, ti = _al_reves(M); d, g = _ovalo(X @ Ri.T + ti, cr, ra); saca(d * e, g @ M[:3, :3].T / e, d_c * e)
        if z is not None: saca(X[..., 2] - z, np.array([0, 0, 1.0]), 0.5 * marg)
        return X, toca
    D = np.zeros((n, G, P_, 3)); X = V = None; ahora = None; salta = saltos(C, nu)
    for i in range(n):
        hay = None if suelo is None else float(suelo[i]); van = [(H[i], C[i], B[i], hay)]
        if i == 0 or i in salta: M0, N0, B0 = _derecho(H[i], C[i], B[i], med); ahora = (M0, N0, B0); X = a_plomo(m, M0); V = np.zeros_like(X); van = [(_entre(M0, H[i], (q := float(suave(0, 0.7, t)))), _entre(N0, C[i], q), B0 + (B[i] - B0) * q, None if hay is None else hay - 1.2 * (1 - t)) for t in np.linspace(1 / antes, 1, antes)]
        for M1, N1, B1, z in van:
            M0, N0, B0 = ahora
            for u in range(1, vueltas + 1):
                t = u / vueltas; M, N, b = M0 + (M1 - M0) * t, N0 + (N1 - N0) * t, B0 + (B1 - B0) * t; Y = a_plomo(m, M); va = (Y[:, :1] - X[:, :1]) / h; tira = om ** 2 * (Y - X); tira *= np.minimum(1, TIRA / np.maximum(1e-9, np.linalg.norm(tira, axis=-1)))[..., None]; U = V + (tira - 2 * FRENA * om * (V - va)) * h; Z = X + U * h; Z[:, 0] = Y[:, 0]; libre = Z
                for _ in range(repasos):
                    for j in range(1, P_): d = Z[:, j] - Z[:, j - 1]; l = np.maximum(1e-9, np.linalg.norm(d, axis=1)); Z[:, j] = Z[:, j - 1] + d * (np.clip(l, 0.72 * tr[:, j - 1], tr[:, j - 1]) / l)[:, None]
                    Z, toca = fuera(Z, M, N, b, z)
                    if not toca.any() or (np.linalg.norm(np.diff(Z, axis=1), axis=-1) <= ESTIRA * tr).all(): break      # al sacarlos del cuerpo se han podido separar: otra vez, solo si hace falta
                n_ = Z - libre; n_ /= np.maximum(1e-9, np.linalg.norm(n_, axis=-1))[..., None]; U = U - n_ * np.minimum(0, (U * n_).sum(-1))[..., None]; V = np.where(toca[..., None], va + (U - va) * ROZA, (Z - X) / h); X = Z      # lo que toca se para contra el cuerpo y resbala por él, pero no rebota
            ahora = (M1, N1, B1)
        D[i] = (X - a_plomo(m, H[i])) @ np.linalg.inv(H[i][:3, :3]).T
    return D
