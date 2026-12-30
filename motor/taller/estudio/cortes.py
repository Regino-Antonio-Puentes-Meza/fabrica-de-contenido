"""La ropa que se corta sobre el cuerpo: cualquier prenda que vaya pegada o casi (un bañador, unas mallas, una camiseta de tirantes, un neopreno, unas bermudas…), hecha con medidas y no con un patrón para cada una.

    blender -b --python motor/taller/estudio/cortes.py -- <percha.blend> <prendas.blend> <clave> <clave>…

Una prenda es un trozo de la piel, partido por donde van sus bordes y separado de ella lo que dé su holgura. Los bordes son curvas sobre el cuerpo (el escote, la sisa, la pernera, el bajo), y las dicen unas medidas que se
cuentan en partes de él (`variacion.MEDIDAS`), así que la misma prenda le vale a cualquiera. Cómo se llama cada una, con qué se pone y de qué colores sale está en `variacion.CORTES`: añadir una es añadir una línea allí.

Se tensa como la tela elástica: salva los huecos en vez de meterse en ellos, y donde el cuerpo sobresale se apoya en él. Si va suelta, cae desde donde se apoya. Los pesos son los de la piel de debajo, así que se dobla con ella; y la
piel que no se ve se quita al pintar, como con las demás prendas. Sale en el mismo fichero de piezas sueltas que `persona.py --vestir`, y `armario.py` la pone en el cuerpo igual que a las otras."""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import materiales as MT      # noqa: E402
import prendas      # noqa: E402
import variacion as V      # noqa: E402
from comun import arbol, coords, malla, nodos, suave      # noqa: E402

# cada tela: lo que se separa de la piel y lo gruesa que es (mm), lo que brilla, su pelusa y su grano
TELAS = {"lycra": dict(hueco=3.0, grueso=1.6, rugosa=0.50, pelusa=0.04, grano=0.05, fino=900.0), "neopreno": dict(hueco=3.6, grueso=3.6, rugosa=0.70, pelusa=0.03, grano=0.10, fino=520.0), "punto": dict(hueco=3.6, grueso=1.8, rugosa=0.90, pelusa=0.25, grano=0.22, fino=640.0), "loneta": dict(hueco=3.6, grueso=2.0, rugosa=0.80, pelusa=0.12, grano=0.16, fino=760.0)}
TRONCO, PIERNA = {"pelvis", "spine_01", "spine_02", "spine_03", "clavicle", "neck_01"}, {"thigh", "calf", "foot", "ball"}


class Cuerpo:
    """El cuerpo donde se corta: sus puntos, de qué parte es cada uno, y a qué altura le cae cada cosa. `z(2.0)` es la cintura, en la escala de MEDIDAS."""
    def __init__(s, rig, piel):
        s.B = B = {b.name: (np.array(b.head_local), np.array(b.tail_local)) for b in rig.data.bones}; p = coords(piel.data.vertices); s.n = len(p); q = np.empty(s.n * 3); piel.data.vertices.foreach_get("normal", q); s.caras = [tuple(f.vertices) for f in piel.data.polygons]; s.T = arbol(piel); a = np.empty(len(s.caras)); piel.data.polygons.foreach_get("area", a)
        s.fs, parte = _en_cuatro(s.caras, s.n); W = prendas.pesos_de(piel); s.F = parte(_forro(p, q.reshape(-1, 3), s.caras, a, W)); s.TF = BVHTree.FromPolygons([tuple(x) for x in s.F[:s.n]], s.caras); p = s.p = parte(p); s.N = parte(q.reshape(-1, 3)); s.W = {h: parte(w) for h, w in W.items()}; n = len(p)      # los puntos de la piel van los primeros, en su orden
        base = lambda h: h[:-2] if h[-2:] in ("_l", "_r") else h; de = lambda vale: sum((w for h, w in s.W.items() if vale(base(h))), np.zeros(n)); s.tronco, s.pierna, s.cabeza = de(lambda h: h in TRONCO), de(lambda h: h in PIERNA), de(lambda h: h == "head"); s.brazo = de(lambda h: h not in TRONCO | PIERNA | {"head", "Root"})
        k = s.k = p[:, 2].max() / 1.7; x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; s.hom, s.cue = B["upperarm_l"][0], B["neck_01"][0]; rod, cad = B["calf_l"][0][2], B["thigh_l"][0][2]; cin = B["spine_02"][0][2] + 0.035 * k; ent = float(z[(x < 0.009 * k) & (z > rod + 0.12 * k) & (z < cad + 0.02 * k)].min()); axi = float(z[(s.brazo > 0.35) & (s.brazo < 0.65)].min())
        c = np.linspace(cin + 0.07 * k, axi + 0.01 * k, 24); fr = np.array([y[(s.tronco > 0.5) & (x > 0.03 * k) & (x < 0.12 * k) & (np.abs(z - v) < 0.012 * k)].min(initial=9.0) for v in c]); pe = float(np.clip(c[fr.argmin()] - 0.072 * k, cin + 0.07 * k, axi - 0.045 * k)); s.alturas = np.array([ent, cad, cin, pe, axi, s.cue[2]]); s.ent = ent
        zs = np.linspace(ent - 0.02 * k, s.cue[2] + 0.02 * k, 40); no = s.brazo < 0.3; s._zs = zs; s._medio = np.array([(lambda q: (q.min() + q.max()) / 2)(y[no & (s.pierna + s.tronco > 0.5) & (x < 0.10 * k) & (np.abs(z - v) < 0.014 * k)]) for v in zs]); s._ancho = np.array([x[no & (np.abs(z - v) < 0.014 * k)].max(initial=0.0) for v in zs])
        g = np.linspace(-np.pi, np.pi, 145); r = []
        for v in np.linspace(cad + 0.02 * k, pe + 0.02 * k, 9): m = no & (s.pierna + s.tronco > 0.5) & (np.abs(z - v) < 0.012 * k); c = np.array([0.0, float(s.medio(v))]); h = prendas._contorno(p[m][:, :2], g - np.pi / 2, c); w = np.stack([h * np.sin(g), h * np.cos(g)], 1); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(w, axis=0), axis=1))]); r.append(l - l[72])
        s._arco = (g, np.mean(r, axis=0))
        s.cuello = float(np.percentile(x[(np.abs(z - s.cue[2] - 0.040 * k) < 0.012 * k) & (s.brazo < 0.1)], 96)); s.lado = np.where(p[:, 0] >= 0, 0, 1)
        def tramo(a, b):                                       # cuánto lleva recorrido por un miembro de dos huesos: 1, el codo o la rodilla
            r = np.zeros((n, 2)); e = [(B[a + l], B[b + l]) for l in ("_l", "_r")]
            for i, ((a0, a1), (b0, b1)) in enumerate(e): u, v = a1 - a0, b1 - b0; t = (p - a0) @ u / (u @ u); r[:, i] = np.where(t > 1, 1 + np.maximum(0, (p - b0) @ v / (v @ v)), t)
            return r[np.arange(n), s.lado]
        s.va_brazo, s.va_pierna = tramo("upperarm", "lowerarm"), tramo("thigh", "calf"); s.muslo = np.linalg.norm(B["thigh_l"][1] - B["thigh_l"][0]); a, b = B["thigh_l"]; s.corta0 = float((ent - a[2]) / (b[2] - a[2]))

    def z(s, h): return float(np.interp(h, range(6), s.alturas))
    def medio(s, z): return np.interp(z, s._zs, s._medio)      # la mitad entre el pecho y la espalda, a esa altura
    def ancho(s, z): return float(np.interp(z, s._zs, s._ancho))

    def arco(s, an):
        """Los metros de tela que van del centro del pecho hasta ese ángulo, dando la vuelta al tronco."""
        g, l = s._arco; v = np.round(an / (2 * np.pi)); return np.interp(an - v * 2 * np.pi, g, l) + v * (l[-1] - l[0])

    def eje(s, p, de_brazo, de_pierna):
        """El centro de lo que tiene cada punto alrededor, a su altura: del tronco, de su brazo o de su pierna."""
        c = np.stack([np.zeros(len(p)), s.medio(p[:, 2]), p[:, 2]], 1); i = np.where(p[:, 0] >= 0, 0, 1)
        for quien, hs in ((de_pierna, ("thigh", "calf")), (de_brazo, ("upperarm", "lowerarm"))):
            for l, t in enumerate(("_l", "_r")):
                a, m, b = s.B[hs[0] + t][0], s.B[hs[1] + t][0], s.B[hs[1] + t][1]; q = quien & (i == l)
                if not q.any(): continue
                if hs[0] == "thigh": c[q] = np.stack([np.interp(-p[q, 2], [-a[2], -m[2], -b[2]], [a[e], m[e], b[e]]) for e in range(3)], 1)
                else: u = np.clip((p[q] - a) @ (m - a) / ((m - a) @ (m - a)), 0, 1)[:, None]; v = np.clip((p[q] - m) @ (b - m) / ((b - m) @ (b - m)), 0, 1)[:, None]; c[q] = a + (m - a) * u + (b - m) * v
        return c


def _forro(p, N, fs, area, W, r=0.028, copa=0.055):
    """El tronco como lo deja una prenda forrada: su forma, sin nada que mida menos de cuatro o cinco centímetros. En cada punto, la superficie de segundo grado que mejor pasa por lo que tiene a `r` metros a la redonda; y donde algo
    pequeño sobresalía de ella, se levanta entera alrededor (`copa` metros), en redondo, como con relleno: ni se marca ni asoma."""
    k = p[:, 2].max() / 1.7; r *= k; z = p[:, 2]; to = sum((w for h, w in W.items() if h in ("pelvis", "spine_01", "spine_02", "spine_03")), np.zeros(len(p))); mu = sum((w for h, w in W.items() if h.startswith("thigh")), np.zeros(len(p))); de = suave(0.25, 0.75, to + mu * suave(0.30, 0.42, z / z.max())); v = np.nonzero(de > 0)[0]
    A = np.zeros(len(p))
    for f, a in zip(fs, area): A[list(f)] += a / len(f)
    q = p.copy(); P, M, a = p[v], N[v], A[v]; sale, dir_ = np.zeros(len(v)), np.zeros((len(v), 3))
    for i in range(0, len(v), 200):
        d = P[None] - P[i:i + 200, None]; n = M[i:i + 200]; g = (d * d).sum(2); w = a * np.exp(-g / (2 * r * r)) * (n @ M.T > 0.1); n = np.einsum("ij,jk->ik", w, M); n /= np.linalg.norm(n, axis=1, keepdims=True); u = np.cross(n, [0.0, 0.0, 1.0]); u[np.abs(n[:, 2]) > 0.98] = (1.0, 0, 0); u -= n * (u * n).sum(1, keepdims=True); u /= np.linalg.norm(u, axis=1, keepdims=True); t = np.cross(n, u)
        x, y, h = ((d @ e[:, :, None])[..., 0] / r for e in (u, t, n)); B = np.stack([np.ones_like(x), x, y, x * x, x * y, y * y], 2); Bw = B * w[..., None]; c = np.linalg.solve(np.einsum("ijk,ijl->ikl", Bw, B) + 1e-9 * np.eye(6), np.einsum("ijk,ij->ik", Bw, h)[..., None])[:, 0, 0]; q[v[i:i + 200]] += n * (c * r * de[v[i:i + 200]])[:, None]; sale[i:i + 200], dir_[i:i + 200] = np.maximum(0, -c * r), n
    for i in range(0, len(v), 200): d = ((P[None] - P[i:i + 200, None]) ** 2).sum(2) / (copa * k) ** 2; q[v[i:i + 200]] += dir_[i:i + 200] * ((sale * np.maximum(0, 1 - d) ** 2 * (M[i:i + 200] @ M.T > 0)).max(1) * de[v[i:i + 200]])[:, None]
    return q


def _en_cuatro(fs, n):
    """Cada cara, partida en cuatro: con las de la piel, de centímetro y medio, un borde fino sale a escalones. Devuelve las caras nuevas y cómo se reparte entre los puntos nuevos cualquier cosa que se sepa de los de antes."""
    ar = {}; r = []; en = lambda i, j: ar.setdefault((i, j) if i < j else (j, i), len(ar))
    for c, q in enumerate(fs):
        e = [en(q[i], q[(i + 1) % len(q)]) for i in range(len(q))]; r += [(q[i], ("e", e[i]), ("c", c), ("e", e[i - 1])) for i in range(len(q))]
    d = {"e": n, "c": n + len(ar)}; A = np.array(list(ar)); k = np.array([len(q) for q in fs]); ini = np.concatenate([[0], np.cumsum(k)[:-1]]); T = np.concatenate([np.array(q) for q in fs])
    return [tuple(x if not isinstance(x, tuple) else d[x[0]] + x[1] for x in q) for q in r], lambda v: np.concatenate([v, (v[A[:, 0]] + v[A[:, 1]]) / 2, (np.add.reduceat(v[T], ini, axis=0).T / k).T])


def _ovalo(dx, dz, rx, rz, e=2.0):
    """Cuántos metros se está dentro de un óvalo; en negativo, fuera. `e`: 2, redondo; 1, un rombo; más de 2, casi cuadrado."""
    u, v = np.abs(dx) / rx, np.abs(dz) / rz; g = (u ** e + v ** e) ** (1 / e) + 1e-9; return (1 - g) / np.maximum(1e-3, np.hypot((u / g) ** (e - 1) / rx, (v / g) ** (e - 1) / rz))


def _por_arriba(C, m, atras):
    """Lo que sobra por el escote y las sisas de lo que llega a los hombros. Delante y detrás son dos patrones, y por los costados se pasa de uno a otro."""
    p, k = C.p, C.k; x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; xh, zh = C.hom[0], C.hom[2]; cue = C.cue[2]; man = m["manga"]; mez = lambda de, tras: de * (1 - atras) + tras * atras; brazo = (C.brazo - 0.5) * 0.12
    if man < 0 and m["tirante"] <= 0: return np.maximum(np.where(C.brazo > 0.3, 0.05 * k, z - C.z(4.12) + 0.010 * k * np.exp(-(x / (0.035 * k)) ** 2) * (1 - atras)), brazo)      # sin tirantes, recto sobre el pecho
    t = 0.01 * m["tirante"] * k; c = np.clip(m["separa"] * xh, C.cuello + 0.5 * t, 0.94 * xh - 0.5 * t); dentro, fuera = (c - 0.5 * t, c + 0.5 * t) if man < 0 else (C.cuello + 0.014 * k, 0.97 * xh); co = m["costado"] if man < 0 else 0.0; na = m["nadador"] * atras; zs = zh; zc = cue + 0.010 * k
    tira = C.z(m["baja"]) + 0.024 * k if m["baja"] > 0.05 else C.z(2.0); alto = cue - 0.050 * k; de, tras = max(alto - m["escote"] * (alto - C.z(3)), tira - 0.008 * k), max(cue - 0.012 * k - m["espalda"] * (cue - C.z(2)), tira)
    if m["halter"] and man < 0: mez = lambda de, tras: de; zs = zc = cue + 0.034 * k; dentro, fuera = 0.94 * C.cuello - 0.5 * t, 0.94 * C.cuello + 0.5 * t; tras = tira
    if m["hombro"] and man < 0:                                # de un solo tirante: una diagonal, del hombro a la otra axila
        s = p[:, 0] * np.sign(m["hombro"]); u = np.clip((s + 0.80 * xh) / (0.80 * xh + dentro), 0, 1); a = z - (C.z(4.10) + (zh + 0.075 * k - C.z(4.10)) * u ** 1.5); solo = s > 0
    else: a = _ovalo(x, np.where(z > zc, (z - zc) * mez(zc - de, zc - tras) / (0.30 * k), z - zc), dentro * (1 - 0.30 * na), mez(zc - de, zc - tras), mez(2.3 - 1.25 * m["pico"], 2.3 + 5 * co)); solo = np.ones(len(p), bool)
    if man >= 0.2: return a
    pie = C.z(4) - ((0.022 if man < 0 else 0.004) + 0.050 * na) * k; pie = tira if m["halter"] and man < 0 else pie - co * (pie - tira); zs = zs - 0.060 * k * na; medio = 0.042 * k; xf = fuera * (1 - na) + na * (medio + (fuera - medio) * np.clip((z - zs) / (zh + 0.045 * k - zs), 0, 1) ** 1.25); xl = xh + co * (min(xh, C.ancho(float(np.min(pie))) if co else xh) - xh) + 0.02 * k * na; r = np.maximum(0.02 * k, xl - xf)      # con el costado bajo, la sisa acaba donde acaba el cuerpo
    a = np.maximum(a, np.maximum(np.where(solo, _ovalo(np.minimum(0, x - xl), np.minimum(0, z - zs), r, zs - pie, mez(2.0 - 0.92 * co, 2.0 + 5 * co)), -1.0), brazo))
    if m["halter"] and man < 0: ym = float(C.medio(zc)); a = np.where(y > C.medio(z), np.maximum(a, z - tira), a); a = np.minimum(a, np.maximum(np.abs(z - zc - 0.32 * (y - ym)) - max(0.5 * t, 0.006 * k), np.maximum(ym - 0.036 * k - y, x - C.cuello - 0.03 * k)))      # y una vuelta por la nuca
    return a


def forma(C, m):
    """Lo que le sobra a cada punto de la piel para ser de la prenda, en metros: negativo, dentro. Y lo mismo, contando solo los bordes que aprietan (escote, sisa y cintura) y no los que cuelgan (bajo, mangas y perneras)."""
    p, k = C.p, C.k; x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; n = len(p); atras = suave(-0.030 * k, 0.030 * k, y - C.medio(z)); br = C.brazo > 0.5; arriba = np.maximum((C.cabeza - 0.4) * 0.1, -1.0); abajo = np.full(n, -1.0); no = ~br
    if m["sube"] >= 4.5:
        arriba = np.maximum(arriba, _por_arriba(C, m, atras))
        if m["manga"] >= 0.2: L = np.linalg.norm(C.B["upperarm_l"][1] - C.B["upperarm_l"][0]); abajo = np.maximum(abajo, np.where(br, (C.va_brazo - m["manga"]) * L, -1.0))
    else: arriba = np.maximum(arriba, np.where(C.brazo > 0.3, 0.05 * k, z - (C.z(m["sube"]) - 0.014 * k * (1 - atras))))
    if m["baja"] > 0.05: abajo = np.maximum(abajo, np.where(no, C.z(m["baja"]) - z, -1.0))
    elif m["pierna"] >= 0: t = m["pierna"]; co = C.corta0 + t * (1 - C.corta0) if t <= 1 else t; abajo = np.maximum(abajo, np.where(no & (z < C.ent + 0.05 * k), (C.va_pierna - co) * C.muslo, -1.0))
    else:                                                      # sin pernera: por delante sigue la ingle; por detrás tapa, y solo sube al llegar al costado
        z0 = C.ent - 0.012 * k; zl = C.ent - m["pierna"] * (C.z(1.75) - C.ent); xc = 0.026 * k; u = np.clip((x - xc) / max(0.05, C.ancho(zl) - xc), 0, 1.2); de = suave(-0.045 * k, 0.045 * k, y - C.B["thigh_l"][0][1]); li = z0 + (zl - z0) * (u ** 1.05 * (1 - de) + u ** 2.8 * de); abajo = np.maximum(abajo, np.where(no & (z < C.z(2.4)), (li - z) * 0.80, -1.0))
    return np.maximum(arriba, abajo), arriba


def recorta(fs, f):
    """Las caras de dentro (f < 0), y las del borde partidas justo por donde vale 0. Devuelve las caras y, de cada punto nuevo, entre qué dos está y a cuánto del primero. El punto que cae muy cerca del corte se lleva hasta él: si no,
    quedan esquirlas, y la tela sale mellada."""
    ya, caras, de = {}, [], []; f = f.copy(); a = np.array([(q[i - 1], q[i]) for q in fs for i in range(len(q))]); a = np.concatenate([a, a[:, ::-1]]); c = a[f[a[:, 0]] * f[a[:, 1]] < 0]; t = f[c[:, 0]] / (f[c[:, 0]] - f[c[:, 1]]); al = {}
    for (i, j), v in zip(c[np.argsort(-t)].tolist(), np.sort(t)[::-1].tolist()):
        if v < 0.34: al[i] = (j, v)
    f[list(al)] = 0.0
    def en(i, j, t):
        if (i, j) not in ya: ya[i, j] = len(de); de.append((i, *al[i]) if i == j and i in al else (i, j, t))
        return ya[i, j]
    for q in fs:
        d = [f[i] for i in q]
        if min(d) >= 0: continue
        r = []
        for e, i in enumerate(q):
            j = q[(e + 1) % len(q)]; a, b = f[i], f[j]
            if a <= 0: r.append(en(i, i, 0.0))
            if a < 0 < b or b < 0 < a: u, v = (i, j) if i < j else (j, i); r.append(en(u, v, float(f[u] / (f[u] - f[v]))))
        if len(r) > 2: caras.append(r)
    return caras, np.array([x[0] for x in de]), np.array([x[1] for x in de]), np.array([x[2] for x in de])[:, None]


def _tensa(C, q, N, vecinos, fijo, hueco, vueltas, hasta, aprieta):
    """La tela, tirante entre sus bordes: se alisa, y donde se metería en el cuerpo forrado se separa de él hasta `hueco` metros, con lo de alrededor y no cada punto por su cuenta. Los bordes que aprietan se quedan pegados a la piel."""
    ar, cu = vecinos; lib = ~fijo; q = q.copy(); media = lambda v: (np.bincount(ar[:, 0], v[ar[:, 1]], len(q)) + np.bincount(ar[:, 1], v[ar[:, 0]], len(q))) / cu; N = N.copy()
    for _ in range(12): N = N + np.stack([media(N[:, e]) for e in range(3)], 1); N /= np.linalg.norm(N, axis=1, keepdims=True)
    def falta(T, cuales=None):                                 # lo que a cada punto le falta (o, en negativo, le sobra) para estar a su distancia, y hacia dónde
        r, d = np.zeros(len(q)), N.copy()
        for i in range(len(q)) if cuales is None else cuales: c, nn, _, _ = T.find_nearest(Vector(q[i])); r[i] = hueco[i] - (Vector(q[i]) - c).dot(nn); d[i] = nn
        return r, d
    for v in range(vueltas):
        q[lib] += 0.5 * (np.stack([media(q[:, e]) for e in range(3)], 1) - q)[lib]
        if v % 6 == 5 or v == vueltas - 1:
            for _ in range(3 if v == vueltas - 1 else 1):
                d = np.maximum(0, falta(C.TF)[0])
                for _ in range(10): d = 0.5 * d + 0.5 * media(d)
                q += N * (d * lib)[:, None]
    cerca = np.nonzero(hasta < 0.016 * C.k)[0]; no, si = suave(0.015 * C.k, 0.006 * C.k, hasta), suave(0.013 * C.k, 0.003 * C.k, hasta) * aprieta
    for _ in range(3): r, d = falta(C.T, cerca); q += d * (np.maximum(r, 0) * no + np.minimum(r, 0) * si)[:, None]
    return q


def _cae(C, q, sube, cuanto, br, pi):
    """Una tela suelta cuelga de donde se apoya: por debajo del pecho o de la cadera no vuelve a pegarse. Se mira por gajos, de arriba abajo."""
    v = ~br & ~pi & (q[:, 2] > C.ent - 0.02 * C.k)
    if not v.any(): return q
    cy = C.medio(q[:, 2]); dx, dy = q[:, 0], q[:, 1] - cy; r, th = np.hypot(dx, dy), np.arctan2(dy, dx); G, H = 48, 60; zs = np.linspace(q[v, 2].max(), q[v, 2].min(), H); R = np.zeros((H, G)); i = np.clip(np.searchsorted(-zs, -q[:, 2]), 0, H - 1); j = ((th + np.pi) / (2 * np.pi) * G).astype(int) % G; np.maximum.at(R, (i[v], j[v]), r[v]); d = abs(zs[1] - zs[0])
    for a in range(1, H): R[a] = np.maximum(R[a], np.max([np.roll(R[a - 1], b) for b in (-1, 0, 1)], axis=0) - 0.30 * d)
    for _ in range(3): R = (np.roll(R, 1, 1) + 2 * R + np.roll(R, -1, 1)) / 4
    e = 1 + np.where(v, np.clip((R[i, j] - r) / np.maximum(r, 0.02), 0, 0.6) * cuanto * suave(0.05, 0.22, sube / C.k), 0); q = q.copy(); q[:, 0], q[:, 1] = dx * e, cy + dy * e; return q


def _hasta(q, seg):
    """De cada punto, lo que hay hasta el más cercano de unos tramos rectos."""
    a, d = seg[:, 0], seg[:, 1] - seg[:, 0]; dd = np.maximum(1e-12, (d * d).sum(1)); r = np.empty(len(q))
    for i in range(0, len(q), 512): v = q[i:i + 512, None] - a[None]; u = np.clip((v * d).sum(2) / dd, 0, 1); r[i:i + 512] = np.sqrt((((v - u[..., None] * d) ** 2).sum(2)).min(1))
    return r


def _falda(C, zc, zf, vuelo, hueco):
    """La faldita: cada corte es la envolvente de las caderas, y hacia abajo se abre y hace pliegues. Devuelve puntos, caras y pesos."""
    k, p = C.k, C.p; M, F = 132, int(np.clip(round((zc - zf) / (0.011 * k)), 8, 64)); an = np.linspace(0, 2 * np.pi, M, endpoint=False); zs = np.linspace(zc, zf, F); cen = np.array([0.0, float(C.medio(zc))]); r = np.stack([prendas._contorno(p[(C.brazo < 0.3) & (np.abs(p[:, 2] - z) < 0.013 * k)][:, :2], an, cen) for z in zs]) + hueco
    for i in range(1, F): r[i] = np.maximum(r[i], r[i - 1])
    for _ in range(3): r[1:-1] = (r[:-2] + 2 * r[1:-1] + r[2:]) / 4
    v = np.linspace(0, 1, F)[:, None]; az = np.random.default_rng(4); fase = np.cumsum(az.uniform(0.6, 1.4, M)); fase = fase / fase[-1] * 2 * np.pi * 13; largo = (zc - zf) / 0.30; r = r + k * vuelo * largo * (0.030 * v ** 1.3 + 0.011 * v ** 1.1 * np.sin(fase)); q = np.stack([cen[0] + r * np.cos(an), cen[1] + r * np.sin(an), np.repeat(zs[:, None], M, 1)], -1).reshape(-1, 3)
    fs = [(i * M + (j + 1) % M, i * M + j, (i + 1) * M + j, (i + 1) * M + (j + 1) % M) for i in range(F - 1) for j in range(M)]; cad = C.B["thigh_l"][0][2]; lad = suave(-0.09 * k, 0.09 * k, q[:, 0]); mus = suave(cad + 0.03 * k, cad - 0.16 * k, q[:, 2]) * 0.85
    return q, fs, {"pelvis": 1 - mus, "thigh_l": mus * lad, "thigh_r": mus * (1 - lad)}, np.repeat(v[:, 0], M)


def _tira(c, d, ancho, grueso=0.0011):
    """Una cinta a lo largo de los puntos `c`, ancha hacia `d`: puntos y caras."""
    t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); d = np.broadcast_to(np.asarray(d, float), c.shape); d = d - t * (t * d).sum(1, keepdims=True); d = d / np.linalg.norm(d, axis=1, keepdims=True); g = np.cross(t, d)
    return np.concatenate([np.stack([c[i] + d[i] * a * ancho + g[i] * h * grueso for a, h in ((-1, 0), (0, 1), (1, 0), (0, -1))]) for i in range(len(c))]), [(4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j) for i in range(len(c) - 1) for j in range(4)]


def _lazo(c, fuera, tam, cola, ancho, semilla=0):
    """Un lazo atado en `c`, con la cara hacia `fuera`: dos lazadas, dos cabos que cuelgan y el nudo."""
    u = np.array([0, 0, 1.0]); fuera = fuera - u * (fuera @ u); fuera /= np.linalg.norm(fuera); l = np.cross(u, fuera); t = np.linspace(0, 1, 15)[:, None]; o = np.sin(np.pi * t); az = np.random.default_rng(semilla); r = []; c = c + fuera * 0.004
    for s in (-1, 1): r += [_tira(c + l * s * tam * o ** 0.9 + u * tam * (0.42 * np.sin(2 * np.pi * t) - 0.22 * o) + fuera * 0.20 * tam * o, u + fuera * 0.35, ancho), _tira(c + l * s * tam * (0.16 + az.uniform(0.15, 0.35)) * t ** 0.6 - u * cola * az.uniform(0.82, 1.05) * t + fuera * (0.004 + 0.05 * tam * np.sin(5 * t + s)), l, ancho)]
    r.append(_tira(c + u * tam * 0.16 * np.linspace(-1, 1, 7)[:, None] + fuera * 0.16 * tam * np.cos(np.linspace(-1.4, 1.4, 7))[:, None], l, ancho * 1.25)); q, fs = [], []
    for a, b in r: n = sum(map(len, q)); q.append(a); fs += [tuple(n + i for i in f) for f in b]
    return np.concatenate(q), fs


def prenda(C, clave, col):
    """La pieza de una clave del armario («arriba|corte|top_bano|baja=2.62|…»), cortada, tensada y con su tela."""
    parte, _, resto = clave.partition("|"); nombre, m = V.de_corte(resto); k = C.k; te = TELAS.get(m["tela"], TELAS["punto"]); f, sube = forma(C, m); f = np.where(np.abs(f) < 0.0016 * k, 0.0, f); caras, a, b, t = recorta(C.fs, f)
    if not caras: raise SystemExit(f"«{nombre}» no tapa nada: revisa sus medidas ({m})")
    une = lambda q: q[a] * (1 - t) + q[b] * t if q.ndim > 1 else q[a] * (1 - t[:, 0]) + q[b] * t[:, 0]; p, N, f, sube, br, pi = une(C.F), une(C.N), -np.minimum(0, une(f)), -np.minimum(0, une(sube)), une(C.brazo) > 0.5, une(C.p)[:, 2] < C.ent; N /= np.linalg.norm(N, axis=1, keepdims=True); W = {h: une(w) for h, w in C.W.items()}
    cu = {}
    for q in caras:
        for i in range(len(q)): e = (q[i], q[i - 1]) if q[i] < q[i - 1] else (q[i - 1], q[i]); cu[e] = cu.get(e, 0) + 1
    ar = np.array(list(cu)); borde = np.zeros(len(p), bool); borde[[v for e, c in cu.items() if c == 1 for v in e]] = True; vec = np.maximum(1, np.bincount(ar.ravel(), minlength=len(p))); br_ = np.array([e for e, c in cu.items() if c == 1]); nb = np.maximum(1, np.bincount(br_.ravel(), minlength=len(p)))
    suelta = m["holgura"] > 0.05; pega = suave(0.026 * k, 0.0, sube if suelta else f); hueco = 0.001 * te["hueco"] * (1 - 0.66 * pega) * k; q = p + N * hueco[:, None]
    def alisa_borde(q, veces):
        for _ in range(veces): x = np.stack([np.bincount(br_[:, 0], q[br_[:, 1], e], len(q)) + np.bincount(br_[:, 1], q[br_[:, 0], e], len(q)) for e in range(3)], 1) / nb[:, None]; q[borde] += 0.5 * (x - q)[borde]
        return q
    q = _tensa(C, alisa_borde(q, 9), N, (ar, vec), borde, hueco, 48, f, 0.0 if suelta else 1.0)
    if suelta:
        h = 0.01 * m["holgura"] * k; ej = C.eje(q, br, pi); d = q - ej; d[~br, 2] = 0; L = np.maximum(1e-4, np.linalg.norm(d, axis=1)); d /= L[:, None]; g = suave(0.01 * k, 0.15 * k, sube) * (1 + 0.55 * pi * suave(0.18 * k, 0.42 * k, sube));      # y una pernera se abre hacia el bajo
        an = np.arctan2(d[:, 1], d[:, 0]); g = g * (1 + 0.22 * np.sin(5 * an + 1.7 + 9 * q[:, 2] / k) * suave(0.10 * k, 0.30 * k, sube)); q = q + d * (h * g)[:, None]
        q = _cae(C, q, sube, min(1.0, m["holgura"] / 1.6), br, pi); en = pi & ~br; si = np.where(p[:, 0] >= 0, 1.0, -1.0); q[en, 0] = si[en] * np.maximum(np.abs(q[en, 0]), 0.004 * k); q = _tensa(C, alisa_borde(q, 6), N, (ar, vec), borde & (sube < 0.02 * k), hueco, 18, f, suave(0.022 * k, 0.010 * k, sube))
        if parte == "arriba" and m["baja"] < 1.95: nh = N * [1, 1, 0]; q = q + nh / np.maximum(1e-3, np.linalg.norm(nh, axis=1))[:, None] * (0.0085 * k * ~br * suave(C.z(2.15), C.z(1.80), p[:, 2]))[:, None]      # cae por encima de lo de abajo: ahí no se pega a la piel, que entre las dos hay otra prenda
    f = _hasta(q, q[br_]); fa = None; n0 = len(q)
    if m["falda"] >= 0:                                        # nace en la cintura de lo de abajo; en una entera, justo encima de la cadera
        zc = C.z(m["sube"]) - 0.012 * k if parte == "abajo" else C.z(1.55); fa = _falda(C, zc, C.ent - m["falda"] * (C.ent - C.B["calf_l"][0][2]), m["vuelo"], hueco.max() + 0.003 * k); q = np.concatenate([q, fa[0]]); caras += [tuple(n0 + i for i in x) for x in fa[1]]; W = {h: np.concatenate([W.get(h, np.zeros(n0)), fa[2].get(h, np.zeros(len(fa[0])))]) for h in {*W, *fa[2]}}
        baja = (1 - fa[3]) * (zc - fa[0][:, 2].min()); f, sube = np.concatenate([f, np.minimum(baja, 0.05)]), np.concatenate([sube, zc - fa[0][:, 2]]); br, pi = np.concatenate([br, np.zeros(len(fa[0]), bool)]), np.concatenate([pi, np.zeros(len(fa[0]), bool)])
    ata = []; z = q[:n0, 2]; cerca = lambda v: int(np.argmin(v))
    if m["cordon"]: zc = C.z(m["sube"]) - 0.030 * k; ata.append((cerca(np.where(np.abs(z - zc) < 0.012 * k, q[:n0, 1] + 3 * np.abs(q[:n0, 0]), 9.0)), 0.024, 0.085, 0.0022, 0.0))
    if m["lazos"]:
        if parte == "abajo": zc = 0.5 * (C.z(m["sube"]) + (C.ent - m["pierna"] * (C.z(1.75) - C.ent))) if m["falda"] < 0 else C.z(m["sube"]) - 0.02 * k; ata += [(cerca(np.where(np.abs(z - zc) < 0.012 * k, -s * q[:n0, 0], 9.0)), 0.034, 0.085 if m["falda"] < 0 else 0.15, 0.0045, 0.02) for s in ((-1, 1) if m["falda"] < 0 else (1,))]
        else: zc = C.z(m["baja"]) + 0.012 * k if m["baja"] > 0.05 else C.z(3); ata.append((cerca(np.where(np.abs(z - zc) < 0.012 * k, -q[:n0, 1] + 3 * np.abs(q[:n0, 0]), 9.0)), 0.036, 0.09, 0.0045, 0.02))
    for v, tam, cola, an, su in ata:                           # cada uno se mueve con el punto donde está atado
        a, b = _lazo(q[v], N[v] if v < len(N) else np.array([0, -1.0, 0]), tam * k, cola * k, an * k, v); n1 = len(q); q = np.concatenate([q, a]); caras += [tuple(n1 + i for i in x) for x in b]; W = {h: np.concatenate([w, np.full(len(a), w[v])]) for h, w in W.items()}; mas = lambda x, y: np.concatenate([x, np.full(len(a), y)]); f, sube, br, pi = mas(f, 0.03), mas(sube, su), mas(br, False), mas(pi, False)
    o = malla(f"{parte} corte", q, caras, col, mats=[tela(parte, nombre, m, te)]); me = o.data; su = sum(W.values()); prendas.cose(o, {h: w / np.maximum(1e-6, su) for h, w in W.items() if w.max() > 0.004}, None)
    g = o.modifiers.new("Tela", "SOLIDIFY"); g.thickness = 0.001 * te["grueso"] * k; g.offset = 1
    for n, v in (("borde", f), ("sube", sube), ("bloque", _bloque(C, m, parte, q, br, pi))): me.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", np.asarray(v, np.float32))
    me.color_attributes.new(name="Color", type="FLOAT_COLOR", domain="POINT").data.foreach_set("color", np.tile([1.0, 0, 0, 1], len(q))); _plano(C, me, q, br, pi, parte == "abajo" and m["pierna"] >= 0, np.arange(len(q)) >= n0)
    # la piel que no se ve: la que tiene tela por los cuatro costados y lejos de un borde por donde se pueda mirar
    f0, _ = forma(C, m); dentro = f0[:C.n] < -(0.006 + (0.07 if suelta else 0.0)) * k; ta = dentro.copy()
    for x in C.caras:
        if not all(dentro[i] for i in x): ta[list(x)] = False
    o["pieza"] = clave; o["tapa"] = [int(i) for i in np.nonzero(ta)[0]] or [-1]; o.name = f"{parte} corte {nombre}"; print("PRENDA", nombre, len(q), "puntos; tapa", int(ta.sum())); return o


def _bloque(C, m, parte, q, br, pi):
    """Para una prenda de dos colores: cuánto se está dentro del segundo, en metros. Los hombros y las mangas, y unas tiras por los costados."""
    k = C.k; pie = C.eje(q, np.zeros(len(q), bool), np.ones(len(q), bool)); de = suave(C.z(1.3), C.ent - 0.02 * k, q[:, 2]); ly = C.medio(np.maximum(q[:, 2], C.ent)) * (1 - de) + pie[:, 1] * de; an = np.abs(q[:, 1] - ly) + 9.0 * ((q[:, 0] - pie[:, 0]) * np.sign(q[:, 0]) < 0) * (q[:, 2] < C.z(1.3))
    return np.where(br, 0.05, np.maximum(q[:, 2] - C.z(3.75) - 0.35 * np.abs(q[:, 0]), 0.020 * k - an)) if parte != "abajo" else 0.022 * k - an


def _plano(C, me, q, br, pi, por_piernas, falda):
    """La tela, extendida: de cada punto, dónde cae en el rollo, en metros. Se enrolla alrededor del tronco, de cada brazo y de cada pierna, con sus costuras donde las tendría."""
    k = C.k; i = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", i); ini = np.empty(len(me.polygons), int); cu = np.empty(len(me.polygons), int); me.polygons.foreach_get("loop_start", ini); me.polygons.foreach_get("loop_total", cu); cara = np.repeat(np.arange(len(cu)), cu); prim = i[ini][cara]
    media = lambda v: np.bincount(cara, v[i], len(cu)) / cu; bf = media(br.astype(float)) > 0.5; pf = (media(q[:, 2]) < C.ent) | por_piernas; pf &= ~bf & (media(falda.astype(float)) < 0.5); lado = np.where(media(q[:, 0]) >= 0, 1.0, -1.0); u = np.zeros(len(i)); v = q[i, 2].copy()
    P, P0 = q[i], q[prim]; f = lambda X, B_, F_: C.eje(X, B_, F_); tr = ~(bf | pf)[cara]; an = lambda X, c: np.arctan2(X[:, 0] - c[:, 0], -(X[:, 1] - c[:, 1])); Z = np.zeros(len(i), bool)
    for quien, R in ((tr, 0.150), (pf[cara], 0.085), (bf[cara], 0.050)):
        if not quien.any(): continue
        X, X0 = P.copy(), P0.copy()
        if R == 0.085: X[:, 0] = lado[cara] * np.abs(X[:, 0]); X0[:, 0] = lado[cara] * np.abs(X0[:, 0])
        F_ = quien if R == 0.085 else Z; B_ = quien if R == 0.050 else Z; a, a0 = an(X, f(X, B_, F_)), an(X0, f(X0, B_, F_)); w = a0 + (a - a0 + np.pi) % (2 * np.pi) - np.pi; u[quien] = (C.arco(w) if R == 0.150 else w * R * k + lado[cara] * 0.4)[quien]
    uv = me.uv_layers.new(name="tela"); uv.data.foreach_set("uv", np.stack([u, v], 1).astype(np.float32).ravel())


# ---- la tela
def tela(parte, nombre, m, te):
    """El material: su color y el segundo son los de la capa, como en las demás prendas; el dibujo se pinta sobre la tela extendida."""
    mt = MT.liso(f"{parte} {nombre}", "#2f6fb5", te["rugosa"]); t = mt.node_tree; n = nodos(t); b = t.nodes["Principled BSDF"]; L = t.links.new; mat = lambda op, x, y=0.0, z=None: n("ShaderNodeMath", operation=op, _ent={0: x, 1: y, **({2: z} if z is not None else {})}).outputs[0]; mez = lambda f, x, y: n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": f, 6: x, 7: y}).outputs[2]; at = lambda x: n("ShaderNodeAttribute", attribute_name=x).outputs["Fac"]
    c1, c2 = MT.parametro(n, "color_tela", "#2f6fb5"), MT.parametro(n, "color_segundo", "#e9e6df"); uv = n("ShaderNodeSeparateXYZ", _ent={"Vector": n("ShaderNodeUVMap", uv_map="tela").outputs[0]}).outputs; c = _dibuja(n, m["dibujo"], uv[0], uv[1], c1, c2, mat, mez, at)
    for cual, cm in (("borde", m["ribete"]), ("sube", m["cinturilla"])):
        if cm > 0: c = mez(mat("LESS_THAN", at(cual), 0.01 * cm), c, c2)
    alto = n("ShaderNodeTexNoise", _ent={"Vector": n("ShaderNodeAttribute", attribute_name="reposo").outputs["Vector"], "Scale": te["fino"], "Detail": 1.0}).outputs[0]; no = n("ShaderNodeBump", _ent={"Strength": te["grano"], "Distance": 0.0012, "Height": alto}).outputs[0]
    if m["holgura"] > 0.05: ar = n("ShaderNodeTexNoise", _ent={"Vector": n("ShaderNodeMapping", _ent={"Vector": n("ShaderNodeAttribute", attribute_name="reposo").outputs["Vector"], "Scale": (1.0, 1.0, 0.36)}).outputs[0], "Scale": 15.0, "Detail": 3.0, "Distortion": 0.7}).outputs[0]; no = n("ShaderNodeBump", _ent={"Strength": min(0.6, 0.24 * m["holgura"]), "Distance": 0.018, "Height": ar, "Normal": no}).outputs[0]      # lo suelto se arruga
    cose = mat("MINIMUM", mat("ABSOLUTE", mat("SUBTRACT", at("borde"), 0.0075)), mat("ABSOLUTE", at("bloque")) if m["dibujo"] == "bloques" else 1.0); hilo = n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": cose, "From Min": 0.0004, "From Max": 0.0016, "To Min": 0.0, "To Max": 1.0}).outputs[0]      # el pespunte de los bordes
    no = n("ShaderNodeBump", _ent={"Strength": 0.35, "Distance": 0.0009, "Height": hilo, "Normal": no}).outputs[0]; c = n("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", _ent={"Factor": 1.0, 6: c, 7: n("ShaderNodeMapRange", _ent={"Value": hilo, "To Min": 0.80, "To Max": 1.0}).outputs[0]}).outputs[2]
    L(c, b.inputs["Base Color"]); L(no, b.inputs["Normal"]); b.inputs["Specular IOR Level"].default_value = 0.35
    for q, v in (("Roughness", te["rugosa"]), ("Sheen Weight", te["pelusa"])): x = n("ShaderNodeValue"); x.outputs[0].default_value = v; x.label = q; L(x.outputs[0], b.inputs[q])      # enchufados: materiales.ropa pone los de una tela de algodón a las que no lo dicen
    return mt


def _dibuja(n, que, u, v, c1, c2, mat, mez, at):
    """El dibujo de la tela, con el color de la prenda y el segundo. `u`, `v`: metros sobre la tela extendida."""
    fr = lambda x: mat("FRACT", mat("ADD", x, 50.0)); hyp = lambda x, y: mat("SQRT", mat("ADD", mat("MULTIPLY", x, x), mat("MULTIPLY", y, y))); entre = lambda x, a, b: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": x, "From Min": a, "From Max": b}).outputs[0]
    if que in ("rayas", "rayas_finas"): return mez(mat("LESS_THAN", fr(mat("DIVIDE", v, 0.054 if que == "rayas" else 0.022)), 0.5 if que == "rayas" else 0.42), c1, c2)
    if que == "cuadros": a = 0.052; return mez(mat("MULTIPLY", mat("ADD", mat("LESS_THAN", fr(mat("DIVIDE", u, a)), 0.5), mat("LESS_THAN", fr(mat("DIVIDE", v, a)), 0.5)), 0.5), c1, c2)
    if que == "lunares": a = 0.036; y = mat("DIVIDE", v, a); x = mat("ADD", mat("DIVIDE", u, a), mat("MULTIPLY", mat("FLOORED_MODULO", mat("FLOOR", y), 2.0), 0.5)); return mez(mat("LESS_THAN", hyp(mat("SUBTRACT", fr(x), 0.5), mat("SUBTRACT", fr(y), 0.5)), 0.22), c1, c2)
    if que == "bloques": return mez(mat("GREATER_THAN", at("bloque"), 0.0), c1, c2)
    if que == "degradado": return mez(entre(at("sube"), 0.02, 0.42), c1, c2)
    if que in ("flores", "hojas"):
        c = c1
        for capa, (paso, giro) in enumerate(((0.082, 0.0), (0.061, 0.37)) if que == "flores" else ((0.120, 0.0), (0.105, 0.43))):      # dos capas, la segunda más menuda, para que no se note la rejilla
            P = n("ShaderNodeCombineXYZ", _ent={"X": mat("ADD", u, giro), "Y": mat("ADD", v, giro * 0.7)}).outputs[0]; vo = n("ShaderNodeTexVoronoi", voronoi_dimensions="2D", feature="F1", _ent={"Vector": P, "Scale": 1 / paso, "Randomness": 0.62}); d = n("ShaderNodeSeparateXYZ", _ent={"Vector": n("ShaderNodeVectorMath", operation="SUBTRACT", _ent={0: P, 1: vo.outputs["Position"]}).outputs[0]}).outputs; az = n("ShaderNodeSeparateColor", _ent={"Color": vo.outputs["Color"]}).outputs; r = mat("DIVIDE", hyp(d[0], d[1]), paso); an = mat("ADD", mat("ARCTAN2", d[1], d[0]), mat("MULTIPLY", az[0], 6.283)); hay = mat("GREATER_THAN", az[1], 0.12 if capa == 0 else 0.45)
            if que == "flores": pet = mat("LESS_THAN", r, mat("MULTIPLY_ADD", mat("COSINE", mat("MULTIPLY", an, 5.0)), 0.085, 0.250 if capa == 0 else 0.215)); c = mez(mat("MULTIPLY", pet, hay), c, c2 if capa == 0 else mez(0.45, c2, c1)); c = mez(mat("MULTIPLY", mat("LESS_THAN", r, 0.075), hay), c, mez(0.55, c1, (0.75, 0.42, 0.05, 1.0)))
            else: x, y = mat("MULTIPLY", r, mat("COSINE", an)), mat("ABSOLUTE", mat("MULTIPLY", r, mat("SINE", an))); hoja = mat("LESS_THAN", y, mat("MULTIPLY", mat("SUBTRACT", 1.0, mat("MULTIPLY", mat("MULTIPLY", x, x), 5.2)), 0.150)); nervio = mat("LESS_THAN", mat("MINIMUM", y, mat("ABSOLUTE", mat("SUBTRACT", fr(mat("MULTIPLY_ADD", x, 7.0, mat("MULTIPLY", y, 6.0))), 0.5))), 0.016); c = mez(mat("MULTIPLY", mat("MULTIPLY", hoja, hay), mat("SUBTRACT", 1.0, nervio)), c, c2 if capa == 0 else mez(0.5, c2, c1))
        return c
    return c1


if __name__ == "__main__":
    percha, sal, *claves = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.open_mainfile(filepath=str(Path(percha).resolve())); bpy.context.preferences.filepaths.save_version = 0; viejos = list(bpy.data.objects); rig = next(o for o in viejos if o.type == "ARMATURE"); piel = next(o for o in viejos if o.name.startswith("piel")); C = Cuerpo(rig, piel); hechas = [prenda(C, c, bpy.context.scene.collection) for c in claves]
    for o in viejos: bpy.data.objects.remove(o)
    bpy.data.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=str(Path(sal).resolve()), compress=True); print("CORTADAS", len(hechas))
