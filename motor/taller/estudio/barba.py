"""La barba y el bigote con volumen, en Hair Curves nativos: el pelo del cabello (pelo.py) y sus mismas utilidades, naciendo en la cara. Cada forma es un puñado de
números: hasta dónde llega por cada sitio y cuánto mide. Van pegados a la piel por sus UV, así que siguen a la mandíbula y a los labios al hablar. Con qué
palabras se pide cada una y qué largo lleva si no se dice está en variacion.py (`BARBA`, `BIGOTE`), que se lee sin Blender.

La barba nunca lleva el bigote dentro: es otra pieza, y se combinan. La sombra de no haberse afeitado no es esto: la pinta la piel (`capa["barba"]`)."""
import numpy as np
from mathutils import Vector

from cara import mascara
from comun import arbol, coords, suave
from pelo import _corta, _fuera, _matas, _une, curvas, hornea, modificador, raices
from variacion import BIGOTE, MIDE

# hasta dónde sube la barba según el ángulo desde el frente (la oreja cae hacia los 98 grados): 0, la altura de la boca; 1, la de los ojos
ALTA = [(0, 0.33), (26, 0.19), (45, 0.09), (64, 0.17), (76, 0.51), (84, 0.94), (98, 1.0)]
# `fuera` y `dentro`, por delante: de la boca (0) al canto del mentón (1) y por debajo de él, qué ancho coge, en medias bocas
BARBAS = {
    "completa": dict(alta=ALTA, que="mejillas, mandíbula, mentón y algo de cuello"),
    "collar": dict(alta=[(0, -0.36), (26, -0.36), (45, -0.28), (64, -0.08), (76, 0.34), (84, 0.84), (98, 1.0)], que="por el borde de la mandíbula, sin bigote"),
    "candado": dict(fuera=[(-0.35, 1.42), (0, 1.44), (0.5, 1.36), (0.8, 1.12), (1, 0.95), (1.4, 0.80)], dentro=[(-0.35, 1.02), (0, 1.04), (0.28, 0.98), (0.42, 0.62), (0.52, 0)], que="alrededor de la boca y en el mentón"),
    "perilla": dict(fuera=[(0.2, 0.22), (0.42, 0.30), (0.62, 0.70), (1, 0.78), (1.4, 0.62)], que="solo en el mentón"),
    "patillas": dict(alta=ALTA, desde=56, que="patillas anchas, hasta la mandíbula"),
}
# el bigote, a lo largo de la boca (0, el centro; 1, la comisura): de dónde a dónde del hueco entre el labio y la nariz, hacia dónde cae (grados, en el centro y en la comisura) y cuánto se levanta
A_LO_ANCHO = [0, 0.15, 0.5, 0.8, 1, 1.22]
BIGOTES = {
    "corriente": dict(arriba=[0.62, 0.86, 0.90, 0.72, 0.50, 0.12], abajo=[0.06, 0.04, 0.04, 0.04, -0.02, -0.22], cae=(66, 38), alza=0.0030, que="el de siempre, hasta la comisura"),
    "fino": dict(arriba=[0.10, 0.34, 0.36, 0.32, 0.22, 0.0], abajo=[0.08, 0.08, 0.08, 0.06, 0.02, -0.05], cae=(60, 35), alza=0.0012, que="una línea sobre el labio"),
    "poblado": dict(arriba=[0.78, 0.96, 1.0, 0.86, 0.66, 0.30], abajo=[0, 0, 0, -0.02, -0.16, -0.55], cae=(80, 62), alza=0.0062, que="ancho y caído, tapa medio labio"),
    "manillar": dict(arriba=[0.62, 0.88, 0.92, 0.74, 0.52, 0.20], abajo=[0.06, 0.05, 0.05, 0.03, 0, -0.04], cae=(40, 12), alza=0.0042, punta=[(0.10, 0.45), (0.55, 0.40), (1.0, 0.18), (1.35, 0.10), (1.62, 0.42), (1.72, 0.85)], que="con las puntas hacia arriba"),
}


def mide(que, t):
    """Cuántos metros de pelo es un largo de 0 a 1: la barba, de 3,5 mm a 9,5 cm; el bigote, de 3 mm a 3,5 cm."""
    a, b = MIDE[que]; return a * b ** t


class _Sitio:
    """Las marcas de esta cara que necesita una barba. Metros."""
    def __init__(s, piel, cara):
        s.cara, s.k = cara, cara.k; k = s.k; s.B, s.M, s.e = cara.boca, cara.media, cara.ojos[0]; s.A = arbol(piel); p = coords(piel.data.vertices); s.rojo = mascara(piel)[:, 0]
        q = p[(s.rojo > 0.3) & (p[:, 1] < s.B[1] + 0.03 * k)]; u = np.abs(q[:, 0]) / s.M[0]; s.us = np.linspace(0, 0.96, 9); cerca = [np.abs(u - x) < 0.09 for x in s.us]      # el borde del labio, por columnas
        s.labio_alto = np.array([q[c, 2].max() for c in cerca]); s.labio_bajo = np.array([q[c, 2].min() for c in cerca])
        zs = np.arange(s.labio_bajo[0] - 0.004 * k, s.B[2] - 0.075 * k, -0.001 * k); ys = np.array([s.delante(0.0, z) for z in zs]); salta = np.nonzero(np.diff(ys) > 0.006 * k)[0]; i = salta[0] if len(salta) else np.argmin(np.abs(zs - (s.B[2] - 0.045 * k))); s.canto, s.y_canto = zs[i], ys[:i + 1].min()      # el canto del mentón: donde, al bajar, la cara se va hacia el cuello
        zs = np.arange(s.labio_alto[0] + 0.001 * k, cara.nariz[2], 0.0005 * k); ys = np.array([s.delante(0.0, z) for z in zs]); sale = np.nonzero(ys < np.fmax.accumulate(ys) - 0.0035 * k)[0]; s.nariz = max(s.labio_alto[0] + 0.0055 * k, zs[sale[0]] if len(sale) else zs[-1])      # la base de la nariz: donde, al subir desde el labio, la cara empieza a salir
        o = cara.orejas; s.lobulo = o[o[:, 2] < np.percentile(o[:, 2], 6)].mean(axis=0) if len(o) else np.array([0, s.e[1] + 0.10 * k, s.B[2] + 0.01 * k]); z0 = s.B[2] - 0.060 * k; y0 = s.delante(0.0, z0); s.cuello = (z0, y0, (s.lobulo[2] - 0.028 * k - z0) / max(0.03 * k, s.lobulo[1] - y0))

    def delante(s, x, z):
        """A qué fondo está la cara ahí, mirándola de frente."""
        h = s.A.ray_cast(Vector((x, s.e[1] - 0.3 * s.k, z)), Vector((0, 1, 0)))[0]; return np.nan if h is None else h.y

    def mira(s, r):
        """De cada punto: el ángulo desde el frente, a qué altura (0, la boca; 1, los ojos), a qué ancho (en medias bocas) y cuánto ha bajado (0, la boca; 1, el canto del mentón; más, por debajo)."""
        H = s.B[2] - s.canto; return s.cara.alrededor(r), (r[:, 2] - s.B[2]) / (s.e[2] - s.B[2]), np.abs(r[:, 0]) / s.M[0], (s.B[2] - r[:, 2]) / H + np.maximum(0, r[:, 1] - s.y_canto - 0.014 * s.k) / H

    def sobre_el_cuello(s, r): z0, y0, sube = s.cuello; return r[:, 2] - (z0 + sube * (r[:, 1] - y0))


def _zona(s, F, r, az):
    """Cuánta barba le toca a cada raíz, de 0 a 1, según la forma `F`. El borde, con un poco de desorden: recortado a regla parece pintado."""
    k = s.k; q = r + az.normal(0, 0.0011 * k, r.shape); an, alto, u, v = s.mira(q); bajo = np.interp(u, s.us, s.labio_bajo) - q[:, 2]; mosca = (u < 0.27) & (bajo > 0.0012 * k)
    if "alta" in F:
        w = suave(0.004 * k, -0.004 * k, q[:, 2] - (s.B[2] + (s.e[2] - s.B[2]) * np.interp(an, *zip(*F["alta"])))) * suave(-0.002 * k, 0.006 * k, s.sobre_el_cuello(q)) * suave(101, 95, an) * suave(F.get("desde", -9) - 4, F.get("desde", -9) + 4, an)
        boca = (u < 1.12) & (v < 0.9) & (an < 40); w[boca & (bajo < 0.0035 * k)] = 0; w[(u < 1.12) & (q[:, 2] > s.B[2])] = 0      # los labios, y lo de encima, que es del bigote
        if "desde" in F: return w
        if F["alta"] is ALTA: calva = boca & (u > 0.27) & (bajo > 0) & (v < 0.62); w[calva] *= suave(0.36, 0.60, v[calva]) * 0.9 + 0.1 * (u[calva] > 0.7); w[mosca & (v < 0.62)] = 1.0      # a los lados de la mosca casi no sale
        else: w[boca & (v < 0.55)] = 0
        return w
    w = suave(0.05, -0.05, u - np.interp(v, *zip(*F["fuera"]), left=0, right=0)) * (v < F["fuera"][-1][0]) * (v > F["fuera"][0][0])
    if "dentro" in F: w *= suave(-0.05, 0.05, u - np.interp(v, *zip(*F["dentro"]))); w[mosca & (v < 0.6)] = 1.0
    w[(u < 1.0) & (bajo < 0.0015 * k) & (q[:, 2] < s.B[2])] = 0; return w


def _crece(s, r, N, D, largo, sube, cae, junta, alza, az, K, A=None):
    """Cada pelo, de la raíz a la punta: sale hacia `D` levantado `sube` grados, la gravedad lo dobla (`cae`), se va hacia el centro (`junta`) y la piel lo para, cada uno a su altura (`alza`)."""
    A = A or s.A; k = s.k; n = len(r); D = _une(D - N * (D * N).sum(axis=1, keepdims=True)); a = np.radians(sube)[:, None]; d = D * np.cos(a) + N * np.sin(a); P = np.empty((n, K, 3)); P[:, 0] = r - N * 0.0006 * k; paso = (largo / (K - 1))[:, None]; hondo = az.random(n) ** 0.7
    for i in range(1, K):
        t = i / (K - 1); f = np.stack([-junta * np.clip(P[:, i - 1, 0] / (0.03 * k), -1, 1), np.zeros(n), -cae], 1); d = _une(d + f * (1.6 * t / (K - 1) * 4)); q = P[:, i - 1] + d * paso; P[:, i] = _fuera(A, q, (0.0005 + alza * hondo * suave(0, 0.6, t)) * k); d = _une(P[:, i] - P[:, i - 1])
    return P


def _mata(P, r, az, k, matas, cuanto, onda, vuelta):
    """Los pelos se juntan en mechones hacia la punta, y cada mechón se ondula a su manera."""
    n, K = P.shape[:2]; t = np.linspace(0, 1, K)[None]; j = _matas(r, matas, az); P = P + ((P[j] + (r - r[j])[:, None] * 0.35) - P) * (cuanto * suave(0.15, 1.0, t))[..., None]; l = np.r_["1", np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), axis=1)]
    f = 2 * np.pi * l / (vuelta * k) + az.uniform(0, 6.28, n)[j][:, None] + az.normal(0, 0.5, n)[:, None]; a = onda * k * suave(0.1, 0.6, t) * az.uniform(0.5, 1.3, n)[j][:, None]; T = _une(np.gradient(P, axis=1)); U = _une(np.cross(T, [0.0, -1.0, 0.15])); return P + U * (np.sin(f) * a)[..., None] + np.cross(T, U) * (np.cos(f * 0.83 + 1) * a * 0.6)[..., None]


def barba(piel, cara, forma="completa", largo=0.5, col=None, mat=None, ropa=(), semilla=11):
    """Una barba de las de arriba. `largo`, de 0 (3,5 mm) a 1 (9,5 cm)."""
    s = _Sitio(piel, cara); k = s.k; F = BARBAS[forma]; az = np.random.default_rng(semilla); L = mide("barba", largo) * k; A = arbol(piel, *ropa) if ropa else s.A; p = coords(piel.data.vertices); an, alto, *_ = s.mira(p)
    ancha = suave(1.25, 1.10, alto) * suave(-0.016 * k, -0.004 * k, s.sobre_el_cuello(p)) * (an < 112) * (p[:, 1] < s.lobulo[1] + 0.02 * k); fina = {"completa": 1.0, "collar": 0.72, "patillas": 0.6, "candado": 0.34, "perilla": 0.22}[forma]; n = int(np.interp(largo, [0, 0.3, 0.5, 1], [26000, 22000, 15000, 13500]) * (1.0 if fina > 0.5 else 1.35))
    r, N, uv, rojo = raices(piel, ancha, n, az, s.rojo); w = _zona(s, F, r, az); w[rojo > 0.25] = 0; bien = az.random(n) < w; r, N, uv = r[bien], N[bien], uv[bien]; n = len(r)
    an, alto, u, v = s.mira(r); sg = np.sign(r[:, 0]) * suave(0, 0.25, u); lado = suave(38, 74, an); bajo = suave(0.95, 1.25, v) * suave(75, 50, an); pat = suave(74, 88, an)
    D = np.stack([-0.22 * sg * (1 - lado), -0.36 + 0.10 * lado - 0.75 * bajo + 0.14 * pat, -1.0 + 0.62 * bajo], 1) + az.normal(0, 0.13, (n, 3)); m = suave(0.0, 0.45, largo)      # peinada hacia abajo y algo hacia delante; bajo el mentón, hacia delante
    f = np.interp(an, [0, 34, 60, 76, 92], [1.0, 0.94, 0.74, 0.50, 0.32]) * (1 - 0.22 * bajo) * (1 - 0.45 * suave(0.10, -0.02, np.interp(an, *zip(*F["alta"])) - alto) if "alta" in F else 1); l = np.maximum(0.0028 * k, L * (1 - (1 - f) * m)) * az.uniform(0.78, 1.08, n) * (1 - 0.35 * (v < 0.55) * (u < 0.3) * m)
    K = int(np.interp(largo, [0, 0.25, 0.5, 1], [5, 7, 11, 20])); P = _crece(s, r, N, D, l, 24 + 14 * m + az.normal(0, 7, n), 0.20 + 0.75 * m * np.ones(n), (0.10 + 0.55 * suave(0.45, 1.0, largo)) * np.ones(n), np.interp(largo, [0, 0.25, 0.5, 0.75, 1], [0.0012, 0.0030, 0.0075, 0.0120, 0.0150]), az, K, A)
    P = _mata(P, r, az, k, int(n / np.interp(largo, [0, 0.5, 1], [5, 13, 22])), np.interp(largo, [0, 0.25, 0.5, 1], [0.10, 0.20, 0.42, 0.52]), np.interp(largo, [0, 0.25, 0.5, 1], [0.0001, 0.0005, 0.0011, 0.0026]), np.interp(largo, [0, 0.5, 1], [0.010, 0.018, 0.034]))
    if largo > 0.3:                                            # recortada por abajo en redondo, no a la suerte de cada pelo
        fin = s.canto - L * (0.86 - 0.42 * np.clip(np.abs(P[:, -1, 0]) / (0.052 * k), 0, 1) ** 2) + az.normal(0, 0.045, n) * L; P = _corta(P, np.where(an < 66, fin, -9))
    q = P.reshape(-1, 3); q[:] = _fuera(A, q, 0.0004 * k); P = q.reshape(P.shape); P[:, 0] = r - N * 0.0006 * k
    if largo > 0.3: m2 = n // 2; j = az.choice(n, m2, replace=False); C = _crece(s, r[j], N[j], D[j], np.full(m2, 0.0030 * k) * az.uniform(0.7, 1.2, m2), np.full(m2, 26.0), np.full(m2, 0.3), np.zeros(m2), 0.0010, az, 4); P, uv = [P, C], np.concatenate([uv, uv[j]])      # y debajo, pelo corto: entre los largos no se ve la piel
    o = curvas("Barba", P, uv, 0.0002 * k, piel, col, mat); return _acaba(o, piel, k, forma, largo)


def _acaba(o, piel, k, forma, largo):
    f = 0.3 if forma == "manillar" else 1.0                    # con cera: ni un pelo suelto, o la punta queda de plumero
    modificador(o, "Hair Curves Noise", Distance=0.0010 * k * (0.3 + largo) * f, Scale=16.0 / k, Shape=0.6, Preserve_Length=False); modificador(o, "Frizz Hair Curves", Distance=0.0007 * k * (0.4 + largo) * f, Shape=0.7, Factor=0.8)
    modificador(o, "Duplicate Hair Curves", Amount=4, Viewport_Amount=0.25, Radius=0.0013 * k * (0.5 if f < 1 else 1), Distribution_Shape=0.3, Tip_Roundness=0.2); modificador(o, "Set Hair Curve Profile", Radius=0.00017 * k, Shape=0.4, Factor_Min=0.25); hornea(o, piel); print("BARBA", o.name, forma, largo, len(o.data.curves), "pelos,", len(o.data.points), "puntos"); return o


def bigote(piel, cara, forma="corriente", largo=None, col=None, mat=None, ropa=(), semilla=12):
    """Un bigote de los de arriba. `largo`, de 0 (3 mm) a 1 (3,5 cm); sin decirlo, el de su forma."""
    s = _Sitio(piel, cara); k = s.k; F = BIGOTES[forma]; largo = BIGOTE[forma] if largo is None else largo; az = np.random.default_rng(semilla); L = mide("bigote", largo) * k; p = coords(piel.data.vertices); u = np.abs(p[:, 0]) / s.M[0]
    ancha = (u < 1.6) * (p[:, 1] < s.B[1] + 0.03 * k) * suave(s.B[2] - 0.020 * k, s.B[2] - 0.010 * k, p[:, 2]) * suave(s.nariz + 0.008 * k, s.nariz + 0.002 * k, p[:, 2]); n = int(np.interp(largo, [0.1, 0.45], [20000, 9000])); r, N, uv, rojo = raices(piel, ancha, n, az, s.rojo)
    q = r + az.normal(0, 0.0007 * k, r.shape); u = np.abs(q[:, 0]) / s.M[0]; labio = np.interp(u, s.us, s.labio_alto) + (np.maximum(0, u - 0.96) * -0.25 * s.M[0]); H = s.nariz - s.labio_alto[0]; h = (q[:, 2] - labio) / H; w = suave(-0.03, 0.05, h - np.interp(u, A_LO_ANCHO, F["abajo"])) * suave(0.05, -0.05, h - np.interp(u, A_LO_ANCHO, F["arriba"])) * (u < 1.24)
    w *= 1 - 0.45 * np.exp(-(u / 0.07) ** 2); w[rojo > 0.3] = 0; bien = az.random(n) < w; r, N, uv, u, h = r[bien], N[bien], uv[bien], u[bien], h[bien]; n = len(r); sg = np.where(r[:, 0] >= 0, 1.0, -1.0); a = np.radians(np.interp(u, [0, 1.1], F["cae"]) + az.normal(0, 7, n)); D = np.stack([sg * np.cos(a), np.full(n, -0.18), -np.sin(a)], 1)
    if "punta" in F: P = _manillar(s, F, r, N, D, u, sg, L, az, H)
    else:
        l = L * az.uniform(0.75, 1.08, n) * (0.72 + 0.28 * suave(0.0, 0.5, u)); P = _crece(s, r, N, D, l, 20 + az.normal(0, 6, n) + 10 * suave(0.2, 0.7, largo), np.full(n, 0.35), np.zeros(n) - 0.05, F["alza"], az, 9); P = _mata(P, r, az, k, max(60, n // 11), np.interp(largo, [0.1, 0.45], [0.08, 0.38]), 0.0004 * min(1, largo / 0.45), 0.014)
        x = np.abs(P[:, -1, 0]) / s.M[0]; tope = np.interp(x, s.us, s.labio_alto) - (0.0045 if forma == "poblado" else 0.0012) * k + az.normal(0, 0.0006 * k, n); P = _corta(P, np.where(x < 1.02, tope, -9))      # recortado sobre el labio: no se come el pelo al hablar
    q = P.reshape(-1, 3); q[:] = _fuera(s.A, q, 0.0005 * k); P = q.reshape(P.shape); P[:, 0] = r - N * 0.0006 * k; o = curvas("Bigote", P, uv, 0.0002 * k, piel, col, mat); return _acaba(o, piel, k, forma, largo)


def _manillar(s, F, r, N, D, u, sg, L, az, H, K=22):
    """Las guías largas, retorcidas en una punta: cada pelo se une al cabo de su lado y lo sigue hasta donde le da, en el aire a partir de la comisura."""
    k = s.k; n = len(r); us, hs = map(np.array, zip(*F["punta"])); fin = us[-1]; g = np.linspace(0.05, fin, 40); X = g * s.M[0]; Z = np.interp(np.minimum(g, 0.96), s.us, s.labio_alto) + np.interp(g, us, hs) * H; z_ = np.convolve(np.pad(Z, 3, "edge"), np.ones(7) / 7, "valid"); Y = np.array([s.delante(min(x, 1.12 * s.M[0]), z) for x, z in zip(X, z_)]) - (0.0030 + 0.0030 * suave(0.3, 1.2, g)) * k
    hasta = np.minimum(fin, u + (0.55 + 1.15 * az.random(n) ** 0.6)); t = np.linspace(0, 1, K)[None]; c = u[:, None] + (hasta - u)[:, None] * t; eje = np.stack([np.interp(c, g, X) * sg[:, None], np.interp(c, g, Y), np.interp(c, g, z_)], -1); gordo = np.interp(c, [0, 0.6, 1.0, 1.35, fin], [0.0030, 0.0028, 0.0017, 0.0009, 0.0002]) * k; b = az.normal(0, 0.55, (n, 1, 3)) * gordo[..., None]
    q = suave(0.0, 0.42, t)[..., None]; recto = (r - N * 0.0006 * k)[:, None] + (D * L * 0.35)[:, None] * t[..., None]; return recto * (1 - q) + (eje + b) * q
