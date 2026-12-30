"""Árboles, pinos y arbustos que crecen: ramas, corteza y hojas, una a una. Ni un solo bulto pintado de verde.

    planta(col, "roble", 7.0, semilla=3)                 un objeto con el pie en el origen y todo en una malla: se copia por el campo sin volver a hacerlo
    planta(col, "roble", 7.0, semilla=3, lejos=True)     el mismo, con menos hojas y más grandes: para lo que queda lejos de la cámara
    python arboles.py roble 7                            lo que sale, en números

Cada clase es una línea de ESPECIES: cómo es su copa, cómo se ramifica y qué hoja tiene. Añadir una es añadir su línea. Las ramas salen como en uno de verdad: crecen hacia los huecos de la copa donde aún llega luz y se dividen donde hace falta
(colonización del espacio: Runions, Lane y Prusinkiewicz, 2007); cada una es tan gruesa como lo que sostiene, que es la regla de Leonardo; y el follaje va en masas, con cielo entre ellas. Los abetos, por pisos, con sus ramillas y sus agujas.

Todo sale de la semilla. Los números, sin Blender (`crece`); la malla y sus materiales, en `planta`. Metros."""
import numpy as np

ORO = 2.39996      # el ángulo con que una planta reparte sus hojas para que no se tapen


def suave(a, b, x): u = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
def _uno(v): return v / np.maximum(1e-9, np.linalg.norm(v, axis=-1, keepdims=True))


# lo ancha que es la copa a cada altura suya (0, donde empieza; 1, arriba)
COPAS = {
    "redonda": lambda u: np.sqrt(np.clip(1 - ((u - 0.44) / 0.58) ** 2, 0, 1)), "alta": lambda u: np.sin(np.pi * np.clip(u, 0, 1) ** 0.70) ** 0.65, "sombrilla": lambda u: np.sqrt(np.clip(1 - np.abs((u - 0.60) / 0.62) ** 2.6, 0, 1)),
    "columna": lambda u: np.sin(np.pi * np.clip(u, 0, 1) ** 0.55) ** 0.45, "cono": lambda u: np.clip(1.02 - u, 0, 1) ** 0.85 * suave(-0.05, 0.12, u), "mata": lambda u: np.sqrt(np.clip(1 - np.clip(u, 0, 1) ** 2.4, 0, 1)),
}
_A = dict(copa="redonda", ancho=0.95, pie=0.28, guia=0.30, sube=0.10, curva=0.018, tuerce=0.16, sigue=0.55, masas=28, puntas=2300, paso=1 / 52, grueso=0.024, tallos=1, brotes=4, corteza=("#5d5145", "surcos"), hoja="oval", largo=0.095, an=0.60, cuantas=6, cae=0.25, tonos=("#33501f", "#6f8f3a"), cuelga=0.0, flor=None, fruto=None)
ESPECIES = {    # copa: su silueta (COPAS) y lo ancha que es, de lo alto; pie: dónde empieza; guia: hasta dónde sigue el tronco dentro de ella; sube: si las ramas tiran hacia arriba o caen; masas: en cuántas va el follaje; hoja: su forma, su largo y su ancho; cuantas: hojas en cada ramilla; tonos: el de la hoja vieja y el de la nueva
    "roble": dict(_A), "encina": dict(_A, copa="redonda", ancho=1.05, pie=0.24, masas=36, largo=0.070, an=0.55, cuantas=8, tonos=("#2f4424", "#5f7440"), corteza=("#4d4640", "surcos")),
    "alamo": dict(_A, copa="columna", ancho=0.24, pie=0.10, guia=0.95, sube=0.75, masas=34, puntas=2400, grueso=0.017, brotes=5, largo=0.080, an=0.92, cuantas=5, tonos=("#466a2a", "#8aa848"), corteza=("#8d8a7c", "surcos")), "abedul": dict(_A, copa="alta", ancho=0.52, pie=0.24, guia=0.85, sube=0.25, masas=26, puntas=2100, grueso=0.013, largo=0.062, an=0.75, cuantas=5, cae=0.7, cuelga=0.35, tonos=("#50752c", "#9ab650"), corteza=("#dcd8cd", "abedul")),
    "sauce": dict(_A, copa="redonda", ancho=1.0, pie=0.30, guia=0.25, sube=0.22, masas=24, puntas=1300, grueso=0.030, brotes=2, hoja="larga", largo=0.11, an=0.19, cuantas=6, cae=1.1, cuelga=1.0, tonos=("#5b7a34", "#a3b85c")), "olivo": dict(_A, copa="redonda", ancho=1.05, pie=0.22, guia=0.10, sube=0.15, curva=0.05, tuerce=0.30, masas=24, puntas=1700, grueso=0.045, hoja="larga", largo=0.066, an=0.25, cuantas=8, tonos=("#54663f", "#9aa886"), corteza=("#7a7062", "surcos")),
    "acacia": dict(_A, copa="sombrilla", ancho=1.45, pie=0.62, guia=0.0, sube=0.05, curva=0.04, masas=34, puntas=2300, grueso=0.024, largo=0.060, an=0.45, cuantas=9, tonos=("#4c6230", "#8a9a50"), corteza=("#6b5a48", "surcos")), "ceiba": dict(_A, copa="sombrilla", ancho=1.15, pie=0.50, guia=0.25, sube=0.05, masas=36, puntas=2500, grueso=0.045, largo=0.10, an=0.48, tonos=("#36561f", "#74963c"), corteza=("#8f8878", "lisa")),
    "mango": dict(_A, copa="redonda", ancho=1.0, pie=0.20, masas=38, puntas=2300, grueso=0.034, brotes=3, hoja="larga", largo=0.16, an=0.28, cuantas=5, cae=0.7, tonos=("#27431c", "#567a30"), corteza=("#5a4f45", "surcos"), fruto=("#d79a35", 0.055, 60)), "eucalipto": dict(_A, copa="alta", ancho=0.50, pie=0.42, guia=0.80, sube=0.35, masas=24, puntas=1900, grueso=0.018, hoja="larga", largo=0.15, an=0.19, cuantas=4, cae=1.2, tonos=("#5c7358", "#97a98a"), corteza=("#b7a891", "placas")),
    "frutal": dict(_A, copa="redonda", ancho=0.95, pie=0.24, guia=0.15, masas=22, puntas=1700, grueso=0.026, largo=0.072, an=0.55, cuantas=5, tonos=("#2f5420", "#64893a"), corteza=("#6a5c4c", "lisa")), "naranjo": dict(_A, copa="redonda", ancho=0.95, pie=0.22, guia=0.15, masas=24, puntas=1800, grueso=0.026, largo=0.082, an=0.52, cuantas=5, tonos=("#274a1c", "#527d30"), corteza=("#6a5c4c", "lisa"), fruto=("#e8821f", 0.040, 85)), "limonero": dict(_A, copa="redonda", ancho=0.95, pie=0.20, guia=0.15, masas=24, puntas=1800, grueso=0.024, largo=0.078, an=0.50, cuantas=5, tonos=("#33561f", "#6a9138"), corteza=("#6a5c4c", "lisa"), fruto=("#e9cf3a", 0.034, 85)),
    "manzano": dict(_A, copa="redonda", ancho=1.0, pie=0.24, guia=0.15, masas=22, puntas=1700, grueso=0.028, largo=0.076, an=0.62, cuantas=5, tonos=("#3d6226", "#7c9a44"), corteza=("#6a5c4c", "surcos"), fruto=("#b8332a", 0.038, 80)), "cerezo": dict(_A, copa="redonda", ancho=1.1, pie=0.26, guia=0.10, masas=26, puntas=1700, grueso=0.026, brotes=2, largo=0.060, an=0.5, cuantas=1, tonos=("#5b6b34", "#93a052"), corteza=("#4f403b", "lisa"), flor=("#f2c9d6", 0.026, 5)),
    "jacaranda": dict(_A, copa="redonda", ancho=1.15, pie=0.34, guia=0.10, masas=28, puntas=1700, grueso=0.024, brotes=2, largo=0.045, an=0.35, cuantas=2, tonos=("#557a35", "#8fae55"), corteza=("#7d7466", "surcos"), flor=("#a27fd0", 0.030, 5)), "guayacan": dict(_A, copa="redonda", ancho=1.05, pie=0.34, guia=0.10, masas=28, puntas=1700, grueso=0.024, brotes=2, largo=0.05, an=0.4, cuantas=1, tonos=("#5d7a35", "#97ad52"), corteza=("#7d7466", "surcos"), flor=("#f4d822", 0.032, 5)), "arce": dict(_A, copa="alta", ancho=0.80, pie=0.24, guia=0.55, masas=28, puntas=2100, hoja="estrella", largo=0.10, an=1.0, cuantas=3, tonos=("#41672a", "#7d9d3f")),
    "arbusto": dict(_A, copa="mata", ancho=1.25, pie=0.06, guia=0.0, sube=0.20, tallos=7, tuerce=0.25, masas=26, puntas=1300, paso=1 / 26, grueso=0.013, brotes=3, largo=0.056, an=0.55, cuantas=8, tonos=("#3a5224", "#768c42"), corteza=("#6a5b48", "lisa")), "rosal": dict(_A, copa="mata", ancho=1.1, pie=0.08, guia=0.0, sube=0.35, tallos=6, masas=16, puntas=520, paso=1 / 24, grueso=0.011, largo=0.040, an=0.62, cuantas=5, tonos=("#31502a", "#5f7f3c"), corteza=("#5d6b3e", "lisa"), flor=("#c22f45", 0.036, 0.09)),
    "seco": dict(_A, copa="redonda", ancho=0.85, pie=0.30, guia=0.30, tuerce=0.30, masas=13, puntas=230, paso=1 / 34, grueso=0.028, brotes=0, cuantas=0, corteza=("#8d7b66", "surcos")),
    "pino": dict(_A, copa="redonda", ancho=0.58, pie=0.42, guia=0.95, sube=0.18, curva=0.007, masas=22, puntas=1100, grueso=0.016, brotes=3, hoja="aguja", largo=0.105, an=0.065, cuantas=30, cae=0.0, tonos=("#2c4526", "#5f7d45"), corteza=("#7a5138", "placas")), "cipres": dict(_A, copa="columna", ancho=0.17, pie=0.02, pisos=0.105, ramas=8, angulo=(60, 68, 80), vence=0.15, grueso=0.014, hoja="aguja", largo=0.040, an=0.46, cuantas=40, tonos=("#1c2f1a", "#40593a"), corteza=("#6d5c4c", "surcos")),
    "abeto": dict(_A, copa="cono", ancho=0.44, pie=0.05, pisos=0.130, ramas=6, grueso=0.013, hoja="aguja", largo=0.032, an=0.32, cuantas=72, tonos=("#1f3a24", "#4a6b3e"), corteza=("#5a4535", "surcos")), "alerce": dict(_A, copa="cono", ancho=0.40, pie=0.10, pisos=0.150, ramas=5, grueso=0.012, hoja="aguja", largo=0.034, an=0.20, cuantas=70, tonos=("#557034", "#93a850"), corteza=("#6b5140", "surcos")),
}


# ---- las ramas
def _masas(E, alto, az):
    """Los puntos de la copa adonde quieren llegar las ramas: en masas repartidas por su silueta, unas más metidas que otras, y huecos entre ellas."""
    z0 = E["pie"] * alto; H, R, n = alto - z0, 0.5 * E["ancho"] * alto, E["masas"]; pe = COPAS[E["copa"]]; u = (np.arange(n) + az.uniform(0.15, 0.85, n)) / n; a = np.arange(n) * ORO + az.uniform(-0.6, 0.6, n); an = pe(u); r = R * an * np.sqrt(az.uniform(0.22, 1.0, n)) * 0.84; c = np.stack([r * np.cos(a), r * np.sin(a), z0 + H * u], 1)
    s = R * az.uniform(0.23, 0.42, n) * (0.50 + 0.50 * an); k = max(4, E["puntas"] // n); q = _uno(az.normal(size=(n, k, 3))) * az.uniform(0.15, 1.0, (n, k, 1)) ** 0.45 * s[:, None, None] * np.array([1.0, 1.0, min(1.0, 0.45 + 0.5 * H / (2 * R))]); p = (c[:, None] + q).reshape(-1, 3); v = (p[:, 2] - z0) / H
    return p[(v > -0.05) & (v < 1.03) & (np.hypot(p[:, 0], p[:, 1]) < 1.12 * R * pe(np.clip(v, 0, 1)) + 0.06 * R)]


def esqueleto(E, alto, az):
    """Los nudos de las ramas: (dónde está cada uno, de cuál sale, a cuántos está de su punta más lejana, lo gordo que es). Cada uno sale de otro anterior; el primero es el pie."""
    A = _masas(E, alto, az); D = alto * E["paso"]; M = 20000; P, pad, dr, hijos, n = np.zeros((M, 3)), np.full(M, -1), np.zeros((M, 3)), np.zeros(M, int), 1; dr[0] = (0, 0, 1)
    def crece_(q, de): nonlocal n; k = len(q); P[n:n + k] = q; pad[n:n + k] = de; dr[n:n + k] = _uno(q - P[de]); np.add.at(hijos, de, 1); n += k
    z1 = E["pie"] * alto; zt = z1 + E["guia"] * 0.93 * (alto - z1); brota = []
    for i in range(E["tallos"]):                               # el tronco, algo torcido; o los tallos que salen del suelo
        if E["tallos"] == 1: m = max(2, int(round(zt / D))); t = np.arange(1, m + 1) / m; f = az.uniform(0, 6.28, 4); c = E["curva"] * alto * suave(0, 0.45, t); q = np.stack([c * (np.sin(3.0 * t + f[0]) - np.sin(f[0]) + 0.5 * np.sin(7.0 * t + f[1]) - 0.5 * np.sin(f[1])), c * (np.sin(2.6 * t + f[2]) - np.sin(f[2]) + 0.5 * np.sin(6.4 * t + f[3]) - 0.5 * np.sin(f[3])), t * zt], 1)
        else: a = i * ORO + az.uniform(-0.4, 0.4); m = 5; t = np.arange(1, m + 1) / m; b = 0.30 * E["ancho"] * alto * az.uniform(0.5, 1.0); q = np.stack([b * t ** 1.2 * np.cos(a), b * t ** 1.2 * np.sin(a), 0.26 * alto * t * az.uniform(0.7, 1.1)], 1)
        for j, x in enumerate(q): crece_(x[None], np.array([0 if j == 0 else n - 1])); x[2] >= 0.82 * z1 and brota.append(n - 1)
    dist, cual, terco = np.full(len(A), 1e9), np.zeros(len(A), int), np.zeros(len(A), int); alc = 0.55 * alto
    def mira(ix):
        nonlocal dist, cual
        d = np.linalg.norm(A[:, None] - P[ix][None], axis=2); j = d.argmin(1); d = d[np.arange(len(A)), j]; q = d < dist; dist = np.where(q, d, dist); cual = np.where(q, ix[j], cual)
    mira(np.array(brota))
    for _ in range(220):
        v = (dist > 1.30 * D) & (terco < 4); A, dist, cual, terco = A[v], dist[v], cual[v], terco[v]
        if not len(A) or n > M - 2500: break
        q = dist < alc
        if not q.any(): alc *= 1.5; continue
        s = np.zeros((n, 3)); np.add.at(s, cual[q], (A[q] - P[cual[q]]) / dist[q, None]); con = np.unique(cual[q]); con = con[hijos[con] < 4]; terco[~np.isin(cual, con) & q] = 9
        if not len(con): continue
        d = _uno(_uno(s[con]) + E["sigue"] * dr[con] + np.array([0, 0, E["sube"]]) + az.normal(0, E["tuerce"], (len(con), 3))); n0 = n; crece_(P[con] + D * d, con); antes = dist; mira(np.arange(n0, n)); terco[q & (dist > antes - 0.05 * D)] += 1
    P, pad = _poda(P[:n], pad[:n], 6 + 4 * (E["cuelga"] > 0)); n = len(P); w, orden, sigue = np.zeros(n), np.zeros(n, int), np.full(n, -1); punta = np.bincount(pad[1:], minlength=n) == 0; w[punta] = 1.0
    for i in range(n - 1, 0, -1): p = pad[i]; w[p] += w[i]; orden[p] = max(orden[p], orden[i] + 1)
    mejor = np.zeros(n)
    for i in range(1, n):
        p = pad[i]
        if w[i] > mejor[p]: mejor[p], sigue[p] = w[i], i
    for _ in range(3): c = np.nonzero((sigue >= 0) & (pad >= 0))[0]; P[c] = 0.5 * P[c] + 0.25 * (P[pad[c]] + P[sigue[c]])      # las esquinas del crecimiento, redondeadas
    R, r0 = E["grueso"] * alto, 0.0016 + 0.00042 * alto; ex = np.log(max(2.0, w[0] / E["tallos"])) / np.log(max(1.5, R / r0)); r = r0 * w ** (1 / np.clip(ex, 1.55, 3.0)); return P, pad, orden, np.minimum(r, 1.05 * R), sigue


def _poda(P, pad, largo):
    """Sin las ramas que se han ido solas, sin partirse, más de `largo` nudos: parecen lianas."""
    n = len(P); hijos = np.bincount(pad[1:], minlength=n); vive = np.ones(n, bool)
    for i in np.nonzero(hijos == 0)[0]:
        c = [i]
        while pad[c[-1]] > 0 and hijos[pad[c[-1]]] == 1: c.append(pad[c[-1]])
        if len(c) > largo and pad[c[-1]] > 0: vive[c] = False
    pasa = np.cumsum(vive) - 1; q = pad[vive]; return P[vive].copy(), np.where(q < 0, -1, pasa[q])


def _cadenas(pad, sigue):
    """Cada rama entera, de donde nace a su punta: la gorda sigue, y las demás empiezan ahí."""
    n = len(pad); r, hijos = [], [[] for _ in range(n)]; [hijos[pad[i]].append(i) for i in range(1, n)]; pila = [(0, None)]
    while pila:
        i, de = pila.pop(); c = [] if de is None else [de]
        while i >= 0: c.append(i); pila += [(k, i) for k in hijos[i] if k != sigue[i]]; i = sigue[i]
        r.append(np.array(c))
    return r


def _tubos(P, r, cadenas, alto, az, raices=0.0, fino=0.0):
    """La malla de las ramas: (puntos, caras de cuatro, y de cada punto, su sitio en la corteza: la vuelta que da y lo que lleva andado). `raices`: cuánto se abre el pie. `fino`: las más finas que eso no se hacen."""
    V, F, B, b = [], [], [], 0; fa = az.uniform(0, 6.28, 3)
    for c in cadenas:
        p, g = P[c], r[c].copy()
        if len(c) < 2 or g[min(1, len(g) - 1)] < fino: continue
        base = c[0] == 0
        if not base: g[0] = min(g[0] * 0.9, 1.25 * g[1])       # la rama nace dentro de la que la lleva
        if base and raices: p = np.vstack([p[0] - [0, 0, 0.05 * alto + 0.10], p]); g = np.r_[g[0], g]
        L = 16 if g.max() > 0.07 else 10 if g.max() > 0.03 else 6 if g.max() > 0.011 else 4 if g.max() > 0.005 else 3
        if g.max() > 0.018: m = len(p); t = np.linspace(0, m - 1, 2 * m - 1); p = np.stack([np.interp(t, np.arange(m), p[:, k]) for k in range(3)], 1); g = np.interp(t, np.arange(m), g); p[1:-1] = 0.5 * p[1:-1] + 0.25 * (p[:-2] + p[2:])
        T = _uno(np.gradient(p, axis=0)); u = np.cross(T[0], [0.13, 0.98, 0.12] if abs(T[0][1]) < 0.9 else [1, 0, 0]); U = np.empty_like(p)
        for i, t in enumerate(T): u = u - t * (u @ t); u /= max(1e-9, np.linalg.norm(u)); U[i] = u
        W = np.cross(T, U); a = np.linspace(0, 2 * np.pi, L, endpoint=False); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; G = g[:, None] * np.ones(L)
        if base and raices: h = np.exp(-np.maximum(0, p[:, 2] - 0.0) / (0.030 * alto + 0.05))[:, None]; G = G * (1 + raices * h * (1.0 + 0.55 * np.cos(5 * a + fa[0]) + 0.35 * np.cos(3 * a + fa[1]))) * (1 + 0.05 * np.sin(2 * a + 1.7 * l[:, None] / max(0.2, 0.1 * alto) + fa[2]))
        V.append((p[:, None] + U[:, None] * (G * np.cos(a))[..., None] + W[:, None] * (G * np.sin(a))[..., None]).reshape(-1, 3)); B.append(np.stack([G * np.cos(a), G * np.sin(a), np.broadcast_to(l[:, None], G.shape)], -1).reshape(-1, 3) + 7.3 * len(V)); i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(L), indexing="ij"); k = (j + 1) % L; F.append(b + np.stack([i * L + j, i * L + k, (i + 1) * L + k, (i + 1) * L + j], -1).reshape(-1, 4)); b += len(p) * L
    return np.concatenate(V), np.concatenate(F), np.concatenate(B)


def _ramillas(a, b, r0, r1):
    """Palitos rectos de `a` a `b`, muchos de una vez: tres caras cada uno."""
    n = len(a); T = _uno(b - a); U = _uno(np.cross(T, np.where(np.abs(T[:, 2:]) < 0.9, [[0, 0, 1.0]], [[1.0, 0, 0]]))); W = np.cross(T, U); an = np.array([0, 2.094, 4.189]); c = U[:, None] * np.cos(an)[None, :, None] + W[:, None] * np.sin(an)[None, :, None]; V = np.concatenate([a[:, None] + c * np.reshape(r0, (-1, 1, 1)), b[:, None] + c * np.reshape(r1, (-1, 1, 1))], 1).reshape(-1, 3)
    j = np.arange(3); k = (j + 1) % 3; f = np.stack([j, k, 3 + k, 3 + j], 1); return V, (np.arange(n)[:, None, None] * 6 + f[None]).reshape(-1, 4), np.tile(np.array([[0, 0, 0], [0.01, 0, 0], [0, 0.01, 0], [0, 0, 0.2], [0.01, 0, 0.2], [0, 0.01, 0.2]]), (n, 1))


# ---- las hojas: su contorno, de la base a la punta (0 a 1) y a un lado, y lo que se levanta el borde
FORMAS = {"oval": ((0.0, 0.0), (0.30, 0.44), (0.68, 0.38), (1.0, 0.0)), "larga": ((0.0, 0.0), (0.30, 0.46), (0.66, 0.34), (1.0, 0.0)), "estrella": ((0.0, 0.0), (0.10, 0.36), (0.50, 0.52), (0.62, 0.23), (1.0, 0.0))}


def _hojas(p, eje, cara, largo, ancho, forma):
    """Hojas en su sitio: `eje`, hacia dónde salen; `cara`, hacia dónde miran. Dobladas por el nervio. (puntos, caras de cuatro)"""
    u = _uno(np.cross(eje, cara)); w = np.cross(u, eje); c = np.array(FORMAS[forma]); m = len(c); lado = np.vstack([c, c[1:-1][::-1] * [1, -1]]); k = len(lado); al = 0.22 * np.abs(lado[:, 1]) - 0.10 * lado[:, 0] ** 2
    V = p[:, None] + eje[:, None] * (largo[:, None] * lado[:, 0])[..., None] + u[:, None] * (ancho[:, None] * lado[:, 1])[..., None] + w[:, None] * (np.maximum(ancho, 0.3 * largo)[:, None] * al)[..., None]; n = len(p)
    if m == 4: f = np.array([[0, 3, 2, 1], [0, 5, 4, 3]])
    else: f = np.array([[0, m - 1, i + 1, i] for i in range(1, m - 2)] + [[0, k - i, k - i - 1, m - 1] for i in range(1, m - 2)])
    return V.reshape(-1, 3), (np.arange(n)[:, None, None] * k + f[None]).reshape(-1, 4), k


def _agujas(p, eje, largo, ancho, az):
    """Agujas: un triángulo cada una, de la base a la punta."""
    u = _uno(np.cross(eje, az.normal(size=eje.shape))); h = 0.5 * np.reshape(ancho, (-1, 1)); V = np.stack([p - u * h, p + u * h, p + eje * np.reshape(largo, (-1, 1))], 1).reshape(-1, 3); return V, np.arange(len(p) * 3).reshape(-1, 3), 3


def _en_ramillas(a, b, por, az, sesgo=0.0):
    """`por` sitios al azar en cada ramilla: (de cuál es, dónde, su dirección, y hacia fuera de ella)."""
    i = np.repeat(np.arange(len(a)), por); t = az.random(len(i)) ** (1 - sesgo); T = _uno(b - a)[i]; U = _uno(np.cross(T, np.where(np.abs(T[:, 2:]) < 0.9, [[0, 0, 1.0]], [[1.0, 0, 0]]))); W = np.cross(T, U); g = az.uniform(0, 6.283, len(i)); return i, a[i] + (b - a)[i] * t[:, None], T, U * np.cos(g)[:, None] + W * np.sin(g)[:, None]


# ---- una entera
def crece(especie, alto, semilla=0, lejos=False, estacion=None, **cambia):
    """Los números de una: {"rama": (puntos, caras, corteza), "hoja": (puntos, caras, tono), "flor": …, "fruto": …, "E": sus datos}. `lejos`: con la mitad de hojas, algo más grandes para que la copa tape lo mismo. `estacion`: «otono» (las hojas cambian de color) o «invierno» (las que caen, caídas)."""
    E = {**(ESPECIES[especie] if isinstance(especie, str) else especie), **cambia}; az = np.random.default_rng(semilla); alto = float(alto); perenne = E["hoja"] == "aguja" or especie in PERENNES; r = {"E": E}
    if "pisos" in E: return {**r, **_por_pisos(E, alto, az, lejos)}
    P, pad, orden, gr, sigue = esqueleto(E, alto, az); cad = _cadenas(pad, sigue); corto = 0.35 if lejos else 1.0; van = np.nonzero((orden <= 3) & (np.arange(len(P)) > 2))[0]; a, b = P[pad[van]], P[van]; D = alto * E["paso"]; V, F, B = _tubos(P, gr, cad, alto, az, 0.75 if E["tallos"] == 1 else 0.0, 0.010 if lejos else 0.0); S = [(a, b)]
    if E["brotes"]:                                            # de cada ramilla salen otras más cortas, a los lados
        i, p, T, L = _en_ramillas(a, b, E["brotes"], az); d = _uno(0.55 * T + 0.80 * L + [0, 0, 0.15]); S.append((p, p + d * (D * az.uniform(0.55, 1.25, len(i)))[:, None]))
    if E["cuelga"]:                                            # los sauces: ramillas largas que se rinden a su peso
        i = np.nonzero(orden == 0)[0]; i = i[az.random(len(i)) < E["cuelga"]]; q = P[i]; d = _uno(P[i] - P[pad[i]]) * [1, 1, 0.3]
        for j in range(int(2 + 7 * E["cuelga"])): d = _uno(d + [0, 0, -0.55] + az.normal(0, 0.05, d.shape)); n_ = q + d * D * 1.05; k = n_[:, 2] > 0.10 * alto * (1 + az.random(len(n_))); S.append((q[k], n_[k])); q, d = n_[k], d[k]
    if len(S) > 1 and not lejos: q = [np.concatenate([s[k][::2 if E["brotes"] > 2 and i == 0 else 1] for i, s in enumerate(S[1:])]) for k in (0, 1)]; v, f, c = _ramillas(*q, 0.0014 + 0.00016 * alto, 0.0007); F = np.concatenate([F, f + len(V)]); V, B = np.concatenate([V, v]), np.concatenate([B, c])
    r["rama"] = V, F, B; a, b = np.concatenate([s[0] for s in S]), np.concatenate([s[1] for s in S]); ce = np.array([0, 0, alto * (E["pie"] + 0.42 * (1 - E["pie"]))]); med = np.array([0.5 * E["ancho"], 0.5 * E["ancho"], 0.5 * (1 - E["pie"])]) * alto
    if E["cuantas"] and not (estacion == "invierno" and not perenne):
        i, p, T, L = _en_ramillas(a, b, (k := max(1, int(E["cuantas"] / 2 + 0.5)) if lejos else E["cuantas"]), az, 0.25); g = np.sqrt(0.92 * E["cuantas"] / k) if lejos else 1.0; f = _uno((p - ce) / med); luz = np.clip(np.linalg.norm((p - ce) / med, axis=1), 0, 1.15)
        if E["hoja"] == "aguja": la = E["largo"] * az.uniform(0.7, 1.15, len(p)) * (1.25 if lejos else 1.0); d = _uno(T * 0.75 + L + [0, 0, 0.25]); V, F, k = _agujas(p, d, la, la * E["an"] * (2.6 if lejos else 1.0), az)
        else: d = _uno(0.45 * T + 0.85 * L + np.array([0, 0, -1.0]) * (E["cae"] * az.uniform(0.3, 1.0, len(p)))[:, None]); la = E["largo"] * (0.62 + 0.055 * alto if alto < 6.9 else 1.0) * az.uniform(0.65, 1.2, len(p)) * g; V, F, k = _hojas(p + d * 0.12 * la[:, None], d, _uno(0.75 * f + [0, 0, 0.85] + az.normal(0, 0.42, f.shape)), la, la * E["an"], "oval" if lejos and E["hoja"] == "estrella" else E["hoja"])
        r["hoja"] = V, F, np.repeat(np.clip(0.55 * (luz - 0.45) + az.uniform(0.0, 0.62, len(p)), 0, 1), k), np.repeat(az.random(len(p)), k)
    if E["flor"] and estacion in (None, "primavera"):
        v = E["flor"][2] * (0.35 if lejos else 1.0); k = np.arange(len(a)) if v >= 1 else np.nonzero(az.random(len(a)) < v)[0]; i, p, T, L = _en_ramillas(a[k], b[k], max(1, int(round(v))), az, 0.2); s = E["flor"][1] * (1.7 if lejos else 1.0) * az.uniform(0.75, 1.2, len(p)); c = p + L * 0.9 * s[:, None]; n = _uno(L + [0, 0, 0.5] + az.normal(0, 0.3, L.shape)); r["flor"] = _corolas(c, n, s, az)
    if E["fruto"] and estacion in (None, "otono") and not lejos: i = az.permutation(len(b))[:E["fruto"][2]]; r["fruto"] = _bolas(b[i] - [0, 0, 1.6 * E["fruto"][1]], E["fruto"][1] * az.uniform(0.85, 1.12, len(i)))
    return r


PERENNES = {"encina", "olivo", "mango", "eucalipto", "naranjo", "acacia", "ceiba", "arbusto"}      # las que no pierden la hoja (las de aguja, tampoco)


def _por_pisos(E, alto, az, lejos):
    """Un abeto: el tronco derecho, y en cada piso un corro de ramas que caen por su peso, más cortas cuanto más arriba; de cada una, ramillas a los dos lados, y de las largas, otras; y en todas, agujas."""
    escala = max(1.0, (alto / 6.5) ** 1.12)                               # uno alto lleva las ramillas y las agujas más grandes, no más: si no, de 6 a 16 m pasaría de cien mil agujas a casi dos millones
    z0 = E["pie"] * alto; paso = E["pisos"] * alto ** 0.5; R = 0.5 * E["ancho"] * alto; ra = []; sube = lambda u: np.radians(np.interp(u, [0, 0.5, 1], E.get("angulo", (-20, 2, 46)))); lejos_ = (lambda u: (1 - u) ** 0.88 * (0.84 + 0.16 * float(suave(0, 0.10, u))) + 0.018 * alto / R) if E["copa"] == "cono" else (lambda u: float(COPAS[E["copa"]](np.array(0.06 + 0.92 * u))) / max(0.25, np.cos(sube(u))) * 0.8)
    for i in range(int((alto - z0) / paso)):
        z = z0 + (i + az.uniform(-0.12, 0.12)) * paso; u = max(0.0, (z - z0) / (alto - z0)); g0 = az.uniform(0, 6.28)
        for k in range(E["ramas"]): ra.append((z + az.uniform(-0.03, 0.03) * alto ** 0.5, g0 + k * 6.283 / E["ramas"] + az.uniform(-0.25, 0.25), R * lejos_(u) * az.uniform(0.78, 1.10), u))
        for _ in range(E["ramas"] // 2): ra.append((z + paso * az.uniform(0.3, 0.7), az.uniform(0, 6.28), R * lejos_(u) * az.uniform(0.35, 0.65), u))
    z, g, L, u = np.array(ra).T; K = 9; s = np.linspace(0, 1, K); el = sube(u)[:, None] + np.radians(-20 * np.sin(np.pi * s) + 26 * s ** 2)[None] * np.interp(u, [0, 0.8], [1, 0.3])[:, None] * E.get("vence", 1.0); rec = (L / (K - 1))[:, None]; h = np.cumsum(np.c_[np.zeros(len(z)), (np.cos(el) * rec)[:, 1:]], 1); v = np.cumsum(np.c_[np.zeros(len(z)), (np.sin(el) * rec)[:, 1:]], 1); D = np.stack([np.cos(g), np.sin(g)], 1); Q = np.stack([h * D[:, :1], h * D[:, 1:], z[:, None] + v], -1); la = np.stack([-D[:, 1], D[:, 0], np.zeros(len(D))], 1)
    grueso = E["grueso"] * alto; m = 12; t = np.linspace(0, 1, m); c = 0.006 * alto; tr = np.stack([c * np.sin(3 * t + az.uniform(0, 6)) * t, c * np.cos(4 * t + az.uniform(0, 6)) * t, t * alto * 0.995], 1); gt = grueso * (1 - 0.94 * t); P, r, cad, b = [tr], [gt], [np.arange(m)], m
    for i in range(len(z)): P.append(Q[i]); r.append((0.10 * grueso + 0.0085 * L[i]) * (1 - 0.86 * s)); cad.append(np.arange(b, b + K)); b += K
    V, F, B = _tubos(np.concatenate(P), np.concatenate(r), cad, alto, az, 0.45, 0.008 if lejos else 0.0); a1, b1 = [], []; cada = (0.13 if lejos else 0.074) * (0.6 + 0.05 * min(alto, 6.5)) * escala
    for i in range(len(z)):                                    # las ramillas de cada rama, alternas, en el plano de la rama
        n = max(3, int(L[i] * 0.92 / cada)); x = np.linspace(0.08, 0.985, n) + az.uniform(-0.3, 0.3, n) / n; x = np.clip(x, 0.05, 0.99); p = np.stack([np.interp(x, s, Q[i][:, k]) for k in range(3)], 1); T = _uno(np.stack([np.interp(x, s, np.gradient(Q[i][:, k])) for k in range(3)], 1)); l = (0.50 * L[i] * (1 - x) ** 0.80 * np.minimum(1, 0.30 + 2.4 * x) + 0.030 + 0.006 * alto) * az.uniform(0.75, 1.15, n)
        for q in (-1, 1): d = _uno(T * 0.66 + q * la[i] * 0.80 + np.c_[np.zeros((n, 2)), az.uniform(-0.26, 0.04, n)]); a1.append(p); b1.append(p + d * l[:, None])
        a1.append(Q[i][-2:-1]); b1.append(Q[i][-1:] + (Q[i][-1:] - Q[i][-2:-1]) * 0.4)
    a, b = np.concatenate(a1), np.concatenate(b1); l = np.linalg.norm(b - a, axis=1); S = [(a, b)]; q = l > (0.30 if lejos else 0.17) * escala
    if q.any():
        A_, B_, l_ = a[q], b[q], l[q]; T = _uno(B_ - A_); lat = _uno(np.cross(T, [[0, 0, 1.0]])); por = np.maximum(1, (l_ / ((0.16 if lejos else 0.092) * escala)).astype(int)); i = np.repeat(np.arange(len(l_)), 2 * por); k = np.concatenate([np.arange(2 * n) for n in por]); x = 0.20 + 0.74 * (k // 2 + 0.5 + 0.35 * (k % 2)) / por[i]; e = np.where(k % 2, 1.0, -1.0)
        p = A_[i] + (B_ - A_)[i] * x[:, None]; d = _uno(T[i] * 0.72 + lat[i] * (0.72 * e)[:, None] + np.c_[np.zeros((len(i), 2)), az.uniform(-0.22, 0.05, len(i))]); S.append((p, p + d * ((0.40 * l_[i] * (1 - x) + 0.028 * escala) * az.uniform(0.8, 1.2, len(i)))[:, None]))
    a, b = np.concatenate([x[0] for x in S]), np.concatenate([x[1] for x in S]); l = np.linalg.norm(b - a, axis=1)
    if not lejos: v, f, c = _ramillas(a, b, 0.0022 * escala ** 0.5, 0.0009); F = np.concatenate([F, f + len(V)]); V, B = np.concatenate([V, v]), np.concatenate([B, c])
    por = np.maximum(2, (l * E["cuantas"] * (0.30 if lejos else 0.85) / escala + az.random(len(l))).astype(int)); i, p, T, L_ = _en_ramillas(a, b, por, az); L_ = L_ * np.where(L_[:, 2:] < -0.35, -1.0, 1.0); g = (1.6 if lejos else 1.08) * escala ** 0.85; n = E["largo"] * g * az.uniform(0.75, 1.2, len(p)); d = _uno(T * 0.80 + L_ + [0, 0, 0.12]); W, G, k = _agujas(p, d, n, n * E["an"] * (1.7 if lejos else 1.0), az); luz = np.hypot(p[:, 0], p[:, 1]) / np.maximum(0.2, R * np.clip(1.05 - (p[:, 2] - z0) / (alto - z0), 0.05, 1))
    # el haz de cada ramilla: las agujas de verdad van tan juntas que no dejan ver el cielo entre ellas. Contarlas todas serían millones; una hoja estrecha por ramilla, girada al azar, hace el mismo cuerpo
    T = _uno(b - a); U = _uno(np.cross(T, np.where(np.abs(T[:, 2:]) < 0.9, [[0, 0, 1.0]], [[1.0, 0, 0]]))); gi = az.uniform(0, 6.283, len(a))[:, None]; e = (U * np.cos(gi) + np.cross(T, U) * np.sin(gi)) * (0.5 * E.get("haz", 0.034) * (1.9 if lejos else 1.0) * escala ** 0.85 * az.uniform(0.7, 1.3, len(a)))[:, None]; m = a + (b - a) * 0.40; H = np.stack([a, m + e, b + T * 0.5 * E["largo"] * g, m - e], 1).reshape(-1, 3); lz = np.hypot(m[:, 0], m[:, 1]) / np.maximum(0.2, R * np.clip(1.05 - (m[:, 2] - z0) / (alto - z0), 0.05, 1))
    G = np.concatenate([G, (np.arange(len(a))[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3]])[None]).reshape(-1, 3) + len(W)]); tono = np.r_[np.repeat(np.clip(0.60 * (luz - 0.35) + az.uniform(0, 0.55, len(p)), 0, 1), k), np.repeat(np.clip(0.50 * (lz - 0.45) + az.uniform(0, 0.35, len(a)), 0, 1), 4)]
    return {"rama": (V, F, B), "hoja": (np.concatenate([W, H]), G, tono, np.r_[np.repeat(az.random(len(p)), k), np.repeat(az.random(len(a)), 4)])}


def _corolas(c, n, s, az):
    """Flores de cinco pétalos, abiertas hacia `n`: cada pétalo, un rombo."""
    u = _uno(np.cross(n, az.normal(size=n.shape))); v = np.cross(n, u); V = []
    for k in range(5): a = k * 1.2566; d = u * np.cos(a) + v * np.sin(a); e = -u * np.sin(a) + v * np.cos(a); s_ = s[:, None]; V.append(np.stack([c, c + d * 0.62 * s_ + e * 0.42 * s_ + n * 0.18 * s_, c + d * s_ + n * 0.22 * s_, c + d * 0.62 * s_ - e * 0.42 * s_ + n * 0.18 * s_], 1))
    V = np.concatenate(V).reshape(-1, 3); m = len(V); return V, np.arange(m).reshape(-1, 4), np.tile(np.repeat(az.random(len(c)), 4), 5)


def _bolas(c, r):
    """Frutos redondos: una esfera de pocas caras en cada sitio."""
    A, N = 6, 9; t, a = np.linspace(0.12, np.pi - 0.12, A), np.linspace(0, 2 * np.pi, N, endpoint=False); q = np.stack([np.outer(np.sin(t), np.cos(a)), np.outer(np.sin(t), np.sin(a)), np.outer(np.cos(t), np.ones(N))], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(A - 1), np.arange(N), indexing="ij"); f = np.stack([i * N + j, (i + 1) * N + j, (i + 1) * N + (j + 1) % N, i * N + (j + 1) % N], -1).reshape(-1, 4)
    return (c[:, None] + q[None] * r[:, None, None]).reshape(-1, 3), (np.arange(len(c))[:, None, None] * len(q) + f[None]).reshape(-1, 4), np.zeros(len(c) * len(q))


# ---- la malla y sus materiales
OTONO = (("#8a3b16", "#d98a26"), ("#a8641c", "#e6b83c"), ("#7a2a18", "#c4502a"), ("#7d6a24", "#d6b04a"))      # de qué color se pone cada árbol


def _hexa(c): return "#%02x%02x%02x" % tuple(int(np.clip(round(v), 0, 255)) for v in c)
def _de(color): return np.array([int(color[i:i + 2], 16) for i in (1, 3, 5)], float)


def material_hoja(tonos, rugosa=0.45, trasluce=0.38):
    """La hoja: oscura la de dentro y clara la de fuera, cada una de su tono y cada árbol del suyo; y a contraluz se ve encendida, porque la luz la atraviesa."""
    import bpy
    from comun import lineal, nodos
    from formas import material
    nombre = f"Follaje {tonos[0]} {tonos[1]}"; m = bpy.data.materials.get(nombre)
    if m: return m
    m = material(nombre, tonos[1], rugosa); t = m.node_tree; n = nodos(t); b = t.nodes["Principled BSDF"]; at = lambda k: n("ShaderNodeAttribute", attribute_name=k).outputs["Fac"]; ra = lambda x, p, q: n("ShaderNodeMapRange", _ent={"Value": x, "To Min": p, "To Max": q}).outputs[0]; az = n("ShaderNodeObjectInfo").outputs["Random"]
    c = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": at("tono"), 6: lineal(tonos[0]), 7: lineal(tonos[1])}).outputs[2]; c = n("ShaderNodeHueSaturation", _ent={"Hue": ra(at("azar"), 0.482, 0.512), "Saturation": ra(az, 0.86, 1.08), "Value": ra(az, 0.82, 1.16), "Color": c}).outputs[0]; t.links.new(c, b.inputs["Base Color"]); b.inputs["Specular IOR Level"].default_value = 0.35
    tr = n("ShaderNodeBsdfTranslucent", _ent={"Color": n("ShaderNodeHueSaturation", _ent={"Hue": 0.485, "Saturation": 1.12, "Value": 1.45, "Color": c}).outputs[0]}); mx = n("ShaderNodeMixShader", _ent={0: trasluce, 1: b.outputs[0], 2: tr.outputs[0]}); t.links.new(mx.outputs[0], t.nodes["Material Output"].inputs["Surface"]); m["hoja"] = True; return m


def material_corteza(color, clase="surcos"):
    """La corteza, a lo largo de cada rama: con surcos (un roble), lisa, en placas (un pino) o blanca con sus rayas (un abedul). Con algo de musgo y de liquen."""
    import bpy
    from comun import lineal, nodos
    from formas import material
    nombre = f"Corteza {clase} {color}"; m = bpy.data.materials.get(nombre)
    if m: return m
    m = material(nombre, color, 0.92); t = m.node_tree; n = nodos(t); b = t.nodes["Principled BSDF"]; v = n("ShaderNodeAttribute", attribute_name="fibra").outputs["Vector"]; esc = lambda x, y, z: n("ShaderNodeVectorMath", operation="MULTIPLY", _ent={0: v, 1: (x, y, z)}).outputs[0]; ru = lambda q, d=6.0: n("ShaderNodeTexNoise", _ent={"Vector": q, "Scale": 1.0, "Detail": d, "Roughness": 0.62}).outputs[0]; ma = lambda op, x, y, z=0.0: n("ShaderNodeMath", operation=op, _ent={0: x, 1: y, 2: z}).outputs[0]
    ram = lambda x, p, q: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": x, "From Min": p, "From Max": q}).outputs[0]; mez = lambda f, x, y: n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": f, 6: x, 7: y}).outputs[2]; ba = np.array(lineal(color)[:3]); tono = lambda k: (*np.clip(ba * k, 0, 1), 1.0); grano = ru(esc(55, 55, 40))
    if clase in ("surcos", "placas"):
        q = (26, 26, 4.2) if clase == "surcos" else (30, 30, 8.5); w = n("ShaderNodeVectorMath", operation="ADD", _ent={0: esc(*q), 1: n("ShaderNodeVectorMath", operation="SCALE", _ent={0: n("ShaderNodeTexNoise", _ent={"Vector": esc(9, 9, 5), "Scale": 1.0, "Detail": 4.0}).outputs[1], "Scale": 1.4 if clase == "surcos" else 2.6}).outputs[0]}).outputs[0]; vo = n("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", _ent={"Vector": w, "Scale": 1.0}).outputs[0]
        h = ma("ADD", ram(vo, 0.0, 0.34), ma("MULTIPLY", grano, 0.40)); c = mez(ram(h, 0.10, 0.95), tono(0.30 if clase == "surcos" else 0.46), mez(ru(esc(6, 6, 2)), tono(0.82), tono(1.38))); hondo = 0.022 if clase == "surcos" else 0.014
    elif clase == "abedul": r = ma("ADD", ma("MULTIPLY", ru(esc(5, 5, 46), 2.0), 0.75), ma("MULTIPLY", ru(esc(3, 3, 1.6), 3.0), 0.25)); h = ma("MULTIPLY", grano, 0.35); c = mez(ram(r, 0.545, 0.60), mez(grano, tono(0.86), tono(1.04)), lineal("#2c2723")); hondo = 0.004
    else: h = ma("ADD", ma("MULTIPLY", ru(esc(14, 14, 5)), 0.7), ma("MULTIPLY", grano, 0.3)); c = mez(h, tono(0.62), tono(1.25)); hondo = 0.006
    p = n("ShaderNodeNewGeometry").outputs["Position"]; li = n("ShaderNodeTexNoise", _ent={"Vector": p, "Scale": 5.5, "Detail": 6.0}).outputs[0]; c = mez(ma("MULTIPLY", ram(li, 0.58, 0.72), 0.45), c, lineal("#8f9a78" if clase != "abedul" else "#b9b6a4")); t.links.new(c, b.inputs["Base Color"]); b.inputs["Specular IOR Level"].default_value = 0.25; t.links.new(n("ShaderNodeBump", _ent={"Strength": 0.9, "Distance": hondo, "Height": h}).outputs[0], b.inputs["Normal"]); return m


def _a_malla(nombre, partes, col):
    """Una malla de varias partes, cada una con su material y lo que lleve en cada punto: [(puntos, caras, material, {atributo: valores})…]. De golpe: son cientos de miles de caras. Las medidas, redondeadas a menos de un milímetro (en la rama, a un cuarto):
    no se ve, y el fichero se queda en la mitad, que los decimales al azar no se comprimen."""
    import bpy
    from comun import objeto
    me = bpy.data.meshes.new(nombre); justo = lambda x, n: np.round(np.asarray(x, float) * n) / n; partes = [(justo(p[0], 4096 if "fibra" in p[3] else 1024), p[1], p[2], {k: justo(x, 512 if k == "fibra" else 64) for k, x in p[3].items()}) for p in partes]; V = np.concatenate([p[0] for p in partes]); b = np.cumsum([0] + [len(p[0]) for p in partes]); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel()); L = np.concatenate([(p[1] + b[i]).ravel() for i, p in enumerate(partes)]); lados = np.concatenate([np.full(len(p[1]), p[1].shape[1]) for p in partes])
    me.loops.add(len(L)); me.loops.foreach_set("vertex_index", L.astype(np.int32)); me.polygons.add(len(lados)); me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(lados)[:-1]].astype(np.int32)); [me.materials.append(p[2]) for p in partes]; me.polygons.foreach_set("material_index", np.concatenate([np.full(len(p[1]), i) for i, p in enumerate(partes)]).astype(np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(lados), bool))
    for k, tipo, x in (("fibra", "FLOAT_VECTOR", 3), ("tono", "FLOAT", 1), ("azar", "FLOAT", 1)):
        q = np.concatenate([np.asarray(p[3].get(k, np.zeros((len(p[0]), x))), float).reshape(len(p[0]), x) for p in partes]).astype(np.float32); a = me.attributes.new(k, tipo, "POINT"); a.data.foreach_set("vector" if x == 3 else "value", q.ravel())
    me.update(calc_edges=True); return objeto(nombre, me, col)


def planta(col, especie, alto, semilla=0, lejos=False, color=None, estacion=None, nombre=None, **cambia):
    """Una planta hecha, con el pie en el origen. `color`: el que se pida para sus hojas («árboles rojos»); si no, el suyo, o el del otoño."""
    from formas import material
    q = crece(especie, alto, semilla, lejos, estacion, **cambia); E = q["E"]; to = E["tonos"]
    if color: c = _de(color); to = _hexa(0.62 * c), _hexa(np.minimum(255, 1.22 * c + 8))
    elif estacion == "otono" and not (E["hoja"] == "aguja" and especie != "alerce" or especie in PERENNES): to = OTONO[int(semilla) % len(OTONO)] if especie not in ("abedul", "alamo", "alerce") else OTONO[1]
    V, F, B = q["rama"]; partes = [(V, F, material_corteza(*E["corteza"]), {"fibra": B})]
    if "hoja" in q: V, F, t, z = q["hoja"]; partes.append((V, F, material_hoja(to, 0.62 if E["hoja"] == "aguja" else 0.42, 0.20 if E["hoja"] == "aguja" else 0.38), {"tono": t, "azar": z}))
    if "flor" in q: V, F, t = q["flor"]; c = _de(E["flor"][0]); partes.append((V, F, material_hoja((_hexa(0.86 * c), _hexa(np.minimum(255, 1.10 * c))), 0.55, 0.45), {"tono": t, "azar": t}))
    if "fruto" in q: V, F, t = q["fruto"]; partes.append((V, F, material("Fruto " + E["fruto"][0], E["fruto"][0], 0.35, relieve=0.15, escala=60), {}))
    return _a_malla(nombre or (especie if isinstance(especie, str) else "planta").capitalize(), partes, col)


def cuenta(q):
    """Lo que hay en una, para comprobarla: ramas, hojas, lo que mide y lo que pesa."""
    V = np.concatenate([q[k][0] for k in ("rama", "hoja", "flor", "fruto") if k in q]); return {"caras": int(sum(len(q[k][1]) for k in ("rama", "hoja", "flor", "fruto") if k in q)), "hojas": int(len(q["hoja"][1]) // {4: 1, 3: 1}[q["hoja"][1].shape[1]]) if "hoja" in q else 0, "alto": round(float(V[:, 2].max()), 2), "ancho": round(float(np.ptp(V[:, 0])), 2), "bajo": round(float(V[:, 2].min()), 2)}


if __name__ == "__main__":
    import sys
    import time
    t = time.time(); q = crece(sys.argv[1] if len(sys.argv) > 1 else "roble", float(sys.argv[2]) if len(sys.argv) > 2 else 7.0); print(cuenta(q), f"{time.time() - t:.2f} s")
