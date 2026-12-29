"""Las arrugas de la cara y del cuello, con los años. MakeHuman envejece la forma (bolsas, papada, mejillas que caen: `rasgos.ANOS`), pero una arruga mide un
milímetro y en su malla no cabe: aquí se dibujan, y el material de la piel las lleva en su relieve (materiales.py). Antes de los 45 no hay ninguna."""
import numpy as np

DESDE, HONDAS = 45, 78      # a qué edad empiezan, y a cuál están del todo


def suave(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def cuantas(anos): return round(min(1.0, max(0.0, (anos - DESDE) / (HONDAS - DESDE))) ** 0.8, 3)


def _lineas(c, az):
    """Cada arruga: los puntos por donde va (x, z), lo ancha que es, lo honda (de 0 a 1) y hasta qué fondo llega (metros por detrás del ojo). Mirando la cara de frente, porque casi todas van a lo
    ancho o por donde la cara mira adelante."""
    k, B, M, n, t = c.k, c.boca, c.media, c.nariz, c.menton; L = []; m = lambda a: az.normal(0, a * k)
    for l in (0, 1):
        s = np.sign(c.ojos[l][0]); ex, ez = abs(c.ojos[l][0]), c.ojos[l][2]
        def va(ps, ancho, hondo, tiembla=0.0004, fin=0.050): L.append((np.array([(s * (x + m(tiembla)), z + m(tiembla)) for x, z in ps]), ancho * k, hondo * az.uniform(0.8, 1.0), fin * k))
        for a, lar, h in ((34, 0.013, 0.55), (14, 0.017, 0.8), (-8, 0.017, 0.75), (-30, 0.014, 0.6)):      # patas de gallo: del rabillo del ojo, en abanico
            r = np.radians(a + az.normal(0, 3)); x0, z0 = ex + 0.0185 * k, ez - 0.0010 * k; va([(x0 + (0.002 * k + u * lar * k) * np.cos(r), z0 + (0.002 * k + u * lar * k) * np.sin(r) - 0.0022 * k * u * u) for u in (0, 0.33, 0.66, 1)], 0.0007, h, 0.0002, 0.017)
        for q, h, an in ((0.0168, 0.60, 0.0011), (0.0212, 0.75, 0.0014)): va([(ex + q * k * np.cos(r), ez + 0.92 * q * k * np.sin(r)) for r in np.radians(np.linspace(-165, -38, 7))], an, h, 0.0002)      # la bolsa del ojo, y su surco
        va([(0.0175 * k, n[2] + 0.0055 * k), (0.0215 * k, n[2] - 0.0010 * k), (M[0] + 0.0035 * k, B[2] + 0.0105 * k), (M[0] + 0.0070 * k, B[2] + 0.0010 * k), (M[0] + 0.0075 * k, B[2] - 0.0060 * k)], 0.0019, 0.95, 0.0003)      # de la nariz a la boca
        va([(M[0] + 0.0015 * k, B[2] - 0.0030 * k), (M[0] + 0.0030 * k, B[2] - 0.0105 * k), (M[0] + 0.0040 * k, B[2] - 0.0200 * k)], 0.0012, 0.75, 0.0003)      # de la comisura abajo
        va([(0.0068 * k, ez + 0.0125 * k), (0.0060 * k, ez + 0.0210 * k), (0.0072 * k, ez + 0.0290 * k)], 0.0010, 0.60)      # el entrecejo
        for x in np.linspace(0.18, 0.88, 5): va([(x * M[0], B[2] + M[2] + 0.0014 * k), (x * M[0] * 1.04, B[2] + M[2] + 0.0070 * k)], 0.0005, 0.42, 0.0003)      # las del labio de arriba
    ez = c.ojos[0][2]; X = np.linspace(-1, 1, 11)
    for dz, w, h in ((0.0330, 0.034, 0.55), (0.0400, 0.041, 0.85), (0.0475, 0.043, 0.80), (0.0555, 0.038, 0.55)):      # la frente: suben sobre las cejas y bajan en medio
        ola = np.convolve(az.normal(0, 0.0016 * k, 15), [0.25, 0.5, 0.25], "same")[2:13]; L.append((np.stack([X * w * k + m(0.002), ez + dz * k + 0.0028 * k * (1 - np.cos(np.pi * X)) / 2 * (1 - 0.6 * np.abs(X)) + ola], 1), 0.0010 * k, h, 0.020 * k))
    for dz, w, h in ((0.0250, 0.034, 0.55), (0.0390, 0.044, 0.95), (0.0540, 0.048, 0.80)): L.append((np.stack([X * w * k, t - dz * k + 0.010 * k * X * X + az.normal(0, 0.0007 * k, 11)], 1), 0.0014 * k, h, 0.052 * k))      # las del cuello
    return L


def hondura(p, c, semilla=5):
    """Cuánto se hunde la piel en cada punto: de 0, nada, a 1, la arruga más honda. `c`, su cara.Cara."""
    az = np.random.default_rng(semilla); r = np.zeros(len(p)); atras = p[:, 1] - c.ojos[0][1]; q = p[:, [0, 2]]
    for ps, ancho, hondo, fin in _lineas(c, az):
        u = np.linspace(0, len(ps) - 1, 3 * len(ps)); f = np.stack([np.interp(u, np.arange(len(ps)), np.convolve(np.r_[ps[0, i], ps[:, i], ps[-1, i]], [0.2, 0.6, 0.2], "valid")) for i in (0, 1)], 1); en = np.nonzero((atras < fin) & (np.abs(q - (f.min(0) + f.max(0)) / 2) < (f.max(0) - f.min(0)) / 2 + 3 * ancho).all(1))[0]
        if not len(en): continue
        a, d = f[:-1], np.diff(f, axis=0); lejos, t = np.full(len(en), 9.0), np.zeros(len(en))
        for i in range(len(a)):
            v = q[en] - a[i]; w = np.clip(v @ d[i] / max(1e-12, d[i] @ d[i]), 0, 1); e = np.linalg.norm(v - w[:, None] * d[i], axis=1); m = e < lejos; lejos[m], t[m] = e[m], (i + w[m]) / len(a)
        r[en] = np.maximum(r[en], hondo * suave(fin, fin - 0.012 * c.k, atras[en]) * np.exp(-((lejos / ancho) ** 2)) * np.clip(np.sin(np.pi * np.clip(t, 0.02, 0.98)), 0, 1) ** 0.55)
    return r
