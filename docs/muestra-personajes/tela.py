"""Dirección 1, «Hechos en la fábrica»: los cuatro personajes de la muestra, en piezas de fieltro (volumen.py). Cada uno mira a +z y lo
torcido de arriba (la coleta, la boina, la oreja, la antena) cae siempre a la derecha de quien mira."""
import numpy as np
from muneco import Muneco, mano
from volumen import A, F, Vol, bola, corta, curva, engorda, espejo, giro, huevo, linea, malla, menos, pendiente, pon, surco, tubo, une

suave = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
pico = lambda x: 2 * np.abs(x - np.floor(x + 0.5))          # tijera dentada
def lados(f): return une(f(-1), f(1))


def a_ras(v, d, fuera):
    """El punto de la superficie de `v` (a `fuera` metros) en cada dirección `d` desde su centro."""
    d = d / np.linalg.norm(d, axis=1, keepdims=True); r = np.full(len(d), 0.6, F)
    for _ in range(60): r = r - np.clip(v(d * r[:, None]) - fuera, -0.02, 0.05) * 0.8
    return d * r[:, None]


def peina(a, b, fuera, n=26, alza=0.0):
    """Una hebra pegada a la cabeza, de la dirección `a` a la `b`; `alza`, lo que se ahueca en medio. La pega `pega`, todas de una vez."""
    a, b = [A(x) / np.linalg.norm(x) for x in (a, b)]; w = np.arccos(np.clip(a @ b, -1, 1)); s = np.linspace(0, 1, n, dtype=F)[:, None]
    return (np.sin((1 - s) * w) * a + np.sin(s * w) * b) / max(np.sin(w), 1e-4), fuera + alza * np.sin(np.pi * s)


def peina_por(ds, fuera, n=30, alza=0.0):
    """Lo mismo, pasando por varias direcciones."""
    return curva([A(x) / np.linalg.norm(x) for x in ds], n), fuera + alza * np.sin(np.pi * np.linspace(0, 1, n, dtype=F)[:, None])


def pega(v, hs):
    p = a_ras(v, np.vstack([d for d, _ in hs]), 0.0); p = p + p / np.linalg.norm(p, axis=1, keepdims=True) * np.vstack([f for _, f in hs]); return np.split(p, np.cumsum([len(d) for d, _ in hs])[:-1])


def trenza(eje, ancho, hondo, cruces, hilos=3, r=0.0125, n=110):
    """Tres mechones que se cruzan alrededor de una curva; cada uno, de varias hebras de lana."""
    c = curva(eje, n); T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); X = np.cross(T, [0, 0, 1.0]); X /= np.linalg.norm(X, axis=1, keepdims=True); Z = np.cross(X, T); s = np.linspace(0, 1, n)
    k = np.minimum(1, 0.35 + 3 * s) * (1 - 0.30 * s ** 2); sale = []
    for j in range(3):
        f = 2 * np.pi * (cruces * s + j / 3); m = c + X * (ancho * k * np.sin(f))[:, None] + Z * (hondo * k * np.sin(2 * f))[:, None]
        for i in range(hilos): g = 2 * np.pi * (i / hilos + 1.4 * s); sale.append((m + (X * np.cos(g)[:, None] + Z * np.sin(g)[:, None]) * (r * 1.02 * k)[:, None]).astype(F))
    return sale, c[-1], T[-1]


def nina():
    m = Muneco("nina", alto=1.24, cabeza_en=(0, 0.965, 0.01), cabeza_gira=(0, 0, 4)); rng = np.random.default_rng(7)
    # ---- la cabeza: una semilla de mofletes anchos
    cab = une(huevo((0, 0, 0), (0.262, 0.24, 0.24), ancho=((-1, .9), (-.5, 1.06), (0, 1.0), (.5, .88), (1, .74))), lados(lambda s: bola((s * 0.13, -0.085, 0.12), (0.115, 0.1, 0.1))), k=0.09)
    m.cara(cab, 0.27); m.pieza("cabeza", cab, "piel", 0.0105, "cabeza"); m.pieza("orejas", lados(lambda s: bola((s * 0.262, -0.035, -0.005), (0.032, 0.05, 0.04))), "piel", 0.008, "cabeza")
    linea_pelo = lambda P: -(P[:, 1] - (-0.012 + 0.62 * P[:, 2] - 0.10 * P[:, 0])) * 0.85
    base_p = engorda(cab, 0.015); casco = corta(base_p, lambda P: linea_pelo(P) + 0.026, 0.012); m.pieza("casco", casco, "pelo", 0.012, "cabeza")
    G = A([0.60, 0.66, -0.22]); G /= np.linalg.norm(G); borde = max(linea(base_p, malla(base_p, 0.012), lambda P: linea_pelo(P) + 0.005, 0.0185), key=lambda l: len(l[0]))[0]
    h = [peina(p, G + rng.normal(0, 0.05, 3), 0.004 + 0.006 * rng.random(), 24, 0.006) for p in borde[:-1]]
    for i in range(12):                                      # el flequillo, cruzado hacia el otro lado
        u = i / 11; q = lambda a, b: A(a) * (1 - u) + A(b) * u
        h.append(peina_por([q((0.40, 0.62, 0.62), (0.46, 0.92, 0.2)), q((-0.10, 0.55, 0.85), (0.0, 0.84, 0.58)), q((-0.66, 0.30, 0.70), (-0.6, 0.58, 0.58)), q((-0.96, -0.02, 0.34 + 0.05 * (i % 2)), (-0.97, 0.16, 0.2))], 0.010 + 0.012 * u + 0.004 * (i % 2), 30, 0.006))
    for s in (-1, 1):                                        # y unos mechones cortos en las sienes, pegados a la cara: más sueltos parecían garras de lado
        for i in range(3): h.append(peina_por([(s * 0.93, 0.44 - 0.05 * i, 0.44 - 0.13 * i), (s * 0.98, 0.08, 0.40 - 0.15 * i), (s * 0.96, -0.17 - 0.04 * (i % 2), 0.36 - 0.15 * i), (s * 0.98, -0.31 - 0.05 * (i % 2), 0.40 - 0.15 * i)], np.linspace(0.006, 0.010 + 0.002 * i, 22, dtype=F)[:, None], 22, 0.004))
    m.hebras(pega(base_p, h), [(0, .0118), (.82, .0118), (1, .0078)], "pelo", "cabeza"); g0 = a_ras(base_p, G[None], 0.010)[0]
    tr, fin, dir_ = trenza([g0 - G * 0.01, g0 + G * 0.05 + A([0.02, 0.0, 0.01]), (0.345, 0.075, 0.0), (0.372, -0.08, 0.035), (0.375, -0.205, 0.05), (0.418, -0.30, 0.055)], 0.030, 0.017, 2.6); m.hebras(tr, 0.0132, "pelo", "cabeza"); col = []
    for i in range(16):                                      # el cepillo de la punta
        a = i * 2.39996; q = np.sqrt((i + 0.5) / 16); e = np.cross(dir_, [0, 0, 1.0]); e /= np.linalg.norm(e); z = np.cross(e, dir_); o = e * np.cos(a) * q + z * np.sin(a) * q; L = 0.085 + 0.02 * rng.random()
        col.append(curva([fin - dir_ * 0.012 + o * 0.010, fin + dir_ * 0.03 + o * 0.020, fin + dir_ * L * 0.8 + o * 0.036 + A([0.012, 0.004, 0]), fin + dir_ * L + o * 0.036 + A([0.028, 0.016, 0])], 12))
    m.hebras(col, 0.0095, "pelo", "cabeza")

    def anillo(p, d, r, g, n=48):
        d = A(d) / np.linalg.norm(d); e = np.cross(d, [0, 0, 1.0]); e /= np.linalg.norm(e); z = np.cross(e, d); x = np.linspace(0, 2 * np.pi, 25); return tubo(A([p + r * (np.cos(y) * e + np.sin(y) * z) for y in x]), [g + g * 0.16 * np.cos(8 * y) for y in np.linspace(0, 2 * np.pi, 60)], n)
    m.pieza("coletero", une(anillo(g0 + G * 0.022, G, 0.040, 0.019), anillo(fin + dir_ * 0.004, dir_, 0.022, 0.0165)), "acento", 0.0065, "cabeza")
    # ---- el cuerpo
    torso = huevo((0, 0.55, 0), (0.142, 0.20, 0.118), ancho=((-1, 1.1), (-.5, 1.12), (0, 1), (.5, .86), (1, .7)))
    man = [tubo([(-0.105, 0.665, 0), (-0.245, 0.640, 0.030), (-0.335, 0.765, 0.055)], [0.05, 0.047, 0.047]), tubo([(0.105, 0.665, 0), (0.215, 0.545, -0.012), (0.158, 0.455, 0.088)], [0.05, 0.047, 0.046])]
    jersey = une(torso, *man, k=0.03); m.pieza("cuello", tubo(A([(0.066 * np.cos(x), 0.738, 0.058 * np.sin(x)) for x in np.linspace(0, 2 * np.pi, 21)]), 0.021, 28), "acento", 0.0075); sisa = [lambda P, b=b: (b(P) - torso(P)) * 0.7 for b in man]
    m.pieza("jersey", corta(jersey, lambda P: 0.001 - np.minimum(sisa[0](P), sisa[1](P)), 0.010), "segundo", 0.009)
    for i, c in enumerate(("segundo", "segundo2")):          # una manga de cada color: las camisetas a rayas bajo un peto ya son de otros
        mg = corta(jersey, lambda P, i=i: np.maximum(sisa[i](P) + 0.001, -sisa[1 - i](P) - 0.02), 0.010); mm = m.pieza("manga%d" % i, mg, c, 0.009); m.costura(mg, mm, lambda P, i=i: sisa[i](P) + 0.011, 0.019)
    for i, (p, d) in enumerate((((-0.339, 0.773, 0.056), (-0.42, 0.62, 0.1)), ((0.153, 0.45, 0.094), (-0.45, -0.72, 0.62)))):
        d = A(d) / np.linalg.norm(d); a = np.cross(d, [0, 0.3, 1]); a /= np.linalg.norm(a); b = np.cross(d, a)
        m.pieza("puno%d" % i, tubo(A([A(p) + 0.034 * (np.cos(x) * a + np.sin(x) * b) for x in np.linspace(0, 2 * np.pi, 17)]), 0.0155, 28), "acento", 0.0065)
    falda = huevo((0, 0.46, 0), (0.192, 0.15, 0.165), ancho=((-1, 1.18), (-.5, 1.12), (0, 1), (.5, .82), (1, .72)))
    g_peto = lambda P: np.maximum(np.minimum(P[:, 1] - 0.565, np.maximum(np.maximum(np.abs(P[:, 0]) - 0.079, P[:, 1] - 0.672), -P[:, 2])), 0.352 + 0.006 * np.cos(38 * np.arctan2(P[:, 0], P[:, 2]) / 2) - P[:, 1])
    cuerpo = une(engorda(torso, 0.013), falda, k=0.05); peto = corta(cuerpo, g_peto, 0.012); mp = m.pieza("peto", peto, "principal", 0.0085)
    m.costura(peto, mp, lambda P: g_peto(P) + 0.014, 0.021)
    g_bol = lambda P: np.maximum(np.maximum(np.hypot(P[:, 0], P[:, 1] - 0.53) - 0.062, P[:, 1] - 0.535), -P[:, 2]); bol = corta(engorda(cuerpo, 0.007), g_bol, 0.008, ((-0.1, 0.42, 0), (0.1, 0.56, 0.3))); mb = m.pieza("bolsillo", bol, "principal", 0.0065)
    m.costura(bol, mb, lambda P: g_bol(P) + 0.010, 0.017)
    m.pieza("tirantes", lados(lambda s: tubo([(s * 0.062, 0.655, 0.112), (s * 0.082, 0.735, 0.055), (s * 0.082, 0.735, -0.05), (s * 0.05, 0.60, -0.125)], 0.0165)), "principal", 0.007)
    m.pieza("botones", lados(lambda s: bola((s * 0.0585, 0.647, 0.122), (0.0185, 0.0185, 0.011))), "acento", 0.005)
    m.pieza("medias", une(tubo([(-0.066, 0.39, 0), (-0.07, 0.22, 0.008), (-0.076, 0.085, 0)], [0.052, 0.046, 0.043]), tubo([(0.066, 0.39, 0), (0.082, 0.22, 0.02), (0.098, 0.085, 0.022)], [0.052, 0.046, 0.043])), "medias", 0.0085)
    zap = lambda s: une(bola((0, 0.047, 0.05), (0.057, 0.052, 0.078)), bola((0, 0.058, -0.012), (0.05, 0.058, 0.052)), k=0.045)
    sitio = {-1: ((-0.078, 0, 0), giro(0, -16)), 1: ((0.10, 0, 0.022), giro(0, 24))}; Z = {s: corta(zap(s), lambda P: 0.004 - P[:, 1], 0.012) for s in (-1, 1)}
    mz = m.pieza("zapatos", une(*[pon(Z[s], *sitio[s]) for s in (-1, 1)]), "acento", 0.008); m.costura(une(*[pon(Z[s], *sitio[s]) for s in (-1, 1)]), mz, lambda P: P[:, 1] - 0.024, 0.019)
    m.pieza("manos", une(pon(mano(-1), (-0.350, 0.790, 0.059), giro(-4, 12, 20), 1.06), pon(mano(1, cerrada=0.6), (0.147, 0.440, 0.103), giro(68, -52, 180))), "piel", 0.0065)
    m.etiqueta((0.172, 0.475, 0.055), 68)
    return m


def abuelo():
    m = Muneco("abuelo", alto=1.5, cabeza_en=(0, 1.168, 0.015), cabeza_gira=(0, 0, -3)); rng = np.random.default_rng(11)
    # ---- la cabeza: una pera
    cab = une(huevo((0, 0, 0), (0.228, 0.262, 0.226), ancho=((-1, 1.0), (-.55, 1.16), (-.1, 1.05), (.4, .88), (1, .76))), lados(lambda s: bola((s * 0.135, -0.115, 0.10), (0.115, 0.1, 0.1))), k=0.09)
    m.cara(cab, 0.28); m.pieza("cabeza", cab, "piel", 0.0105, "cabeza"); m.pieza("orejas", lados(lambda s: bola((s * 0.248, -0.02, -0.01), (0.036, 0.062, 0.046))), "piel", 0.008, "cabeza")
    m.pieza("nariz", bola((0, -0.036, 0.252), (0.058, 0.052, 0.05)), "nariz", 0.0075, "cabeza")
    g_canas = lambda P: np.maximum(np.maximum(-(P[:, 1] + 0.10 + 0.9 * np.minimum(P[:, 2], 0) * -0.2), P[:, 2] + 0.012 - 0.22 * P[:, 1]), P[:, 1] - 0.17); canas = corta(engorda(cab, 0.013), g_canas, 0.012); mc = m.pieza("canas", canas, "pelo", 0.0115, "cabeza")
    h = []; base_pelo = engorda(cab, 0.013)
    for s in (-1, 1):                                        # las patillas y la nuca, de lana
        for i in range(17):
            a = np.radians(82 + i * 6.2); d = A([s * np.sin(a), 0.42, np.cos(a) - 0.02]); h.append(peina(d, A([s * np.sin(a), -0.40 + 0.04 * (i % 3), np.cos(a) - 0.05]), 0.004 + 0.004 * (i % 2), 12, 0.006))
    m.hebras(pega(base_pelo, h), 0.0118, "pelo", "cabeza"); big = []
    for s in (-1, 1):                                        # el bigote: cae, y una punta (la de la firma) se riza más
        for i in range(8):
            u = i / 7 - 0.5; y = -0.098 + 0.034 * u; sube = 0.055 if s > 0 else 0.02
            c = curva([(s * 0.004, y + 0.014, 0.262), (s * 0.062, y - 0.012 - 0.012 * abs(u), 0.27 - 0.03 * abs(u)), (s * 0.135, y - 0.030 + 0.01 * u, 0.228), (s * (0.192 - 0.012 * u), y - 0.012 + sube * 0.4, 0.172), (s * (0.212 - 0.03 * u), y + 0.012 + sube, 0.158)], 24); d = cab(c); big.append(c + np.maximum(0, 0.011 - d)[:, None] * pendiente(cab, c))      # nunca dentro del moflete
    m.hebras(big, [(0, .009), (.25, .0145), (.7, .0125), (1, .006)], "bigote", "cabeza")
    boina = une(pon(huevo((0, 0, 0), (0.262, 0.085, 0.25), ancho=((-1, .74), (-.2, 1.0), (1, .8))), (0.048, 0.243, -0.030), giro(-8, 0, -11)), corta(engorda(cab, 0.02), lambda P: np.abs(P[:, 1] - 0.190 + 0.10 * P[:, 0] - 0.05 * P[:, 2]) - 0.026, 0.012), k=0.03)
    mb = m.pieza("boina", boina, "acento", 0.0105, "cabeza"); M = giro(-8, 0, -11); m.costura(boina, mb, lambda P: ((P - A([0.048, 0.243, -0.030])) @ M)[:, 1] - 0.018, 0.024, "cabeza")
    m.pieza("rabito", tubo([(0.066, 0.309, -0.033), (0.078, 0.346, -0.033), (0.101, 0.363, -0.028)], [0.013, 0.011, 0.012]), "acento", 0.006, "cabeza")
    # ---- el cuerpo: barriga por delante
    torso = une(huevo((0, 0.655, 0), (0.185, 0.27, 0.16), ancho=((-1, .95), (-.45, 1.12), (0, 1.05), (.5, .88), (1, .66))), bola((0, 0.60, 0.085), (0.15, 0.165, 0.11)), k=0.1)
    man = [tubo([(-0.145, 0.835, 0), (-0.29, 0.71, 0.0), (-0.215, 0.575, 0.12)], [0.064, 0.058, 0.055]), tubo([(0.145, 0.835, 0), (0.345, 0.93, 0.03), (0.312, 1.165, 0.085)], [0.064, 0.058, 0.055])]
    # un guardapolvo de taller hasta las rodillas, que cruza hacia un lado: la camisa mostaza con chaleco y bigote blanco ya es de Geppetto
    falda = huevo((0, 0.49, 0.012), (0.218, 0.25, 0.200), ancho=((-1, 1.16), (-.5, 1.10), (0, 1), (.5, .84), (1, .70))); base = une(engorda(torso, 0.012), falda, k=0.05)
    bajo = lambda P: np.maximum(0.288 + 0.006 * np.cos(9 * np.arctan2(P[:, 0], P[:, 2])) - P[:, 1], P[:, 1] - 0.905); bata = une(corta(base, bajo, 0.014), *man, k=0.035); mt = m.pieza("bata", bata, "principal", 0.0105)
    m.pieza("cuello", tubo(A([(0.082 * np.cos(x), 0.907 + 0.012 * np.sin(x) * -1, 0.074 * np.sin(x)) for x in np.linspace(0, 2 * np.pi, 21)]), 0.034, 28), "segundo", 0.0095)
    canto = lambda P: np.maximum.reduce([P[:, 0] - 0.066 + 0.55 * np.maximum(0, P[:, 1] - 0.74), -P[:, 2], bajo(P) - 0.004, -0.150 - P[:, 0] - 9 * (P[:, 1] < 0.62)]); sol = corta(engorda(base, 0.0095), canto, 0.009); ms = m.pieza("solapa", sol, "principal", 0.0095)
    m.costura(sol, ms, lambda P: canto(P) + 0.014, 0.022, solo=lambda P: (P[:, 0] > -0.02) | (P[:, 1] < 0.32)); m.costura(bata, mt, lambda P: bajo(P) + 0.016, 0.022, solo=lambda P: (P[:, 1] < 0.4) & ((P[:, 2] < 0) | (P[:, 0] > 0.07)))
    for i, y in enumerate((0.475, 0.585, 0.695)): m.pieza("boton%d" % i, bola(pon_en(engorda(base, 0.0095), 0.026, y), (0.0225, 0.0225, 0.0125)), "segundo", 0.005)
    for s, x in ((-1, -0.112), (1, 0.134)):
        g_b = lambda P, x=x: np.maximum(np.maximum(np.hypot(P[:, 0] - x, P[:, 1] - 0.428) - 0.056, P[:, 1] - 0.436), -P[:, 2]); b = corta(engorda(base, 0.0165), g_b, 0.008, ((x - 0.08, 0.34, 0), (x + 0.08, 0.46, 0.32))); mq = m.pieza("bolsillo%d" % (s > 0), b, "principal", 0.0068); m.costura(b, mq, lambda P, g=g_b: g(P) + 0.010, 0.018)
    m.pieza("pantalon", lados(lambda s: tubo([(s * 0.082, 0.42, 0), (s * 0.095, 0.26, 0.010), (s * 0.109, 0.105, 0.007)], [0.082, 0.072, 0.066])), "tercero", 0.0105)
    P0, P1 = A([-0.238, -0.052, -0.040]), A([-0.322, 0.128, 0.070]); u = lambda k: P0 * (1 - k) + P1 * k      # el lápiz, en la oreja
    m.pieza("lapiz", tubo([u(0.10), u(0.86)], 0.0125, 14), "segundo", 0.005, "cabeza"); m.pieza("goma", tubo([u(0.0), u(0.10)], 0.0132, 8), "zapato", 0.005, "cabeza"); m.pieza("punta", tubo([u(0.86), u(1.0)], [(0, 0.0122), (1, 0.0030)], 10), "acento2", 0.004, "cabeza")
    zap = lambda s: une(bola((0, 0.054, 0.062), (0.07, 0.058, 0.098)), bola((0, 0.066, -0.014), (0.06, 0.066, 0.064)), k=0.05)
    Z = une(*[pon(corta(zap(s), lambda P: 0.004 - P[:, 1], 0.012), e, giro(0, a)) for s, e, a in ((-1, (-0.104, 0, 0), -20), (1, (0.124, 0, 0.014), 24))]); mz = m.pieza("zapatos", Z, "zapato", 0.0095); m.costura(Z, mz, lambda P: P[:, 1] - 0.028, 0.021)
    for i, (p, d) in enumerate((((-0.207, 0.565, 0.13), (0.42, -0.72, 0.62)), ((0.311, 1.172, 0.087), (-0.14, 1, 0.22)))):
        d = A(d) / np.linalg.norm(d); a = np.cross(d, [0.2, 0, 1]); a /= np.linalg.norm(a); b = np.cross(d, a); m.pieza("puno%d" % i, tubo(A([A(p) + 0.042 * (np.cos(x) * a + np.sin(x) * b) for x in np.linspace(0, 2 * np.pi, 17)]), 0.0175, 28), "segundo", 0.007)
    m.pieza("manos", une(pon(mano(-1, cerrada=0.45), (-0.196, 0.545, 0.150), giro(62, 34, 180), 1.18), pon(mano(1, cerrada=0.25), (0.308, 1.19, 0.092), giro(-4, -40, 14), 1.18)), "piel", 0.0072)
    m.etiqueta((0.214, 0.500, 0.078), 62)
    return m


def pon_en(v, x, y):
    P = np.array([[x, y, 0.45]], F)
    for _ in range(60): P[0, 2] -= np.clip(v(P)[0], -0.02, 0.05) * 0.8
    return P[0]


def zorro():
    m = Muneco("zorro", alto=0.98, cabeza_en=(0.012, 0.70, 0.045), cabeza_gira=(4, 0, 9)); rng = np.random.default_rng(5)
    craneo = huevo((0, 0, 0), (0.232, 0.202, 0.198), ancho=((-1, .50), (-.55, .86), (-.1, 1.06), (.35, .98), (.7, .84), (1, .68)))
    cab = une(craneo, tubo([(0, -0.062, 0.08), (0, -0.072, 0.20), (0, -0.060, 0.285)], [0.108, 0.076, 0.046]), lados(lambda s: une(tubo([(s * 0.150, -0.030, 0.02), (s * 0.215, -0.046, 0.0), (s * 0.268, -0.030, -0.02)], [0.088, 0.050, 0.013]), tubo([(s * 0.140, -0.070, 0.03), (s * 0.195, -0.105, 0.01), (s * 0.232, -0.112, 0.0)], [0.066, 0.036, 0.012]), k=0.02)), k=0.06)
    m.cara(cab, 0.31); m.pieza("cabeza", cab, "principal", 0.0105, "cabeza")
    # el antifaz: el claro sube por los mofletes y el naranja baja en pico hasta la nariz
    g_mas = lambda P: P[:, 1] - (-0.066 + 0.078 * suave(0.040, 0.150, np.abs(P[:, 0])) - 0.058 * suave(0.20, 0.30, np.abs(P[:, 0])) + 0.0045 * pico(P[:, 0] * 30)) - 0.7 * np.minimum(0, P[:, 2] + 0.03)
    mas = corta(engorda(cab, 0.0065), g_mas, 0.008); mm = m.pieza("mascara", mas, "blanco", 0.008, "cabeza"); m.costura(mas, mm, lambda P: g_mas(P) + 0.012, 0.019, "cabeza", hilo="hilo2")
    m.costura(cab, "cabeza", lambda P: P[:, 0], 0.023, "cabeza", solo=lambda P: (P[:, 1] > 0.028))
    m.pieza("nariz", une(bola((-0.014, -0.026, 0.312), (0.030, 0.0235, 0.022)), bola((0.014, -0.026, 0.312), (0.030, 0.0235, 0.022)), bola((0, -0.040, 0.314), (0.018, 0.018, 0.018)), k=0.02), "oscuro", 0.005, "cabeza")
    tiesa = tubo([(-0.120, 0.105, -0.015), (-0.170, 0.245, -0.02), (-0.196, 0.392, -0.035)], [0.092, 0.076, 0.012], plano=(2, 0.34)); dentro = tubo([(-0.125, 0.135, 0.012), (-0.169, 0.24, 0.006), (-0.19, 0.335, -0.012)], [0.056, 0.047, 0.008], plano=(2, 0.38))
    # la otra se dobla por la mitad y cae hacia fuera: es la firma
    caida = une(tubo([(0.120, 0.105, -0.015), (0.160, 0.20, -0.018), (0.186, 0.262, -0.014)], [0.092, 0.084, 0.060], plano=(2, 0.34)), pon(tubo([(0, 0, 0), (0.050, -0.044, 0), (0.118, -0.150, 0)], [0.062, 0.055, 0.007], plano=(2, 0.26)), (0.190, 0.266, 0.020), giro(-12, 14, 6)), k=0.022)
    m.pieza("oreja_t", tiesa, "principal", 0.008, "cabeza"); m.pieza("oreja_c", caida, "principal", 0.008, "cabeza"); m.pieza("dentro_t", dentro, "blanco", 0.0075, "cabeza")
    m.pieza("dentro_c", tubo([(0.126, 0.130, 0.013), (0.154, 0.185, 0.010), (0.166, 0.215, 0.008)], [0.052, 0.046, 0.026], plano=(2, 0.38)), "blanco", 0.0075, "cabeza")
    # ---- el cuerpo, echado hacia delante
    cue = huevo((0, 0.345, 0.0), (0.118, 0.172, 0.108), ancho=((-1, 1.12), (-.4, 1.16), (.2, .96), (1, .72)))
    bra = [tubo([(-0.085, 0.445, 0.02), (-0.195, 0.375, 0.06), (-0.135, 0.445, 0.172)], [0.044, 0.04, 0.036]), tubo([(0.085, 0.445, 0.01), (0.185, 0.36, -0.02), (0.235, 0.27, 0.035)], [0.044, 0.04, 0.036])]
    pie = [tubo([(-0.058, 0.25, 0), (-0.066, 0.14, 0.006), (-0.07, 0.055, 0)], [0.056, 0.045, 0.04]), tubo([(0.058, 0.25, 0), (0.078, 0.14, 0.03), (0.096, 0.055, 0.03)], [0.056, 0.045, 0.04])]
    todo = une(cue, *bra, *pie, k=0.035); m.pieza("cuerpo", todo, "principal", 0.0095)
    g_bar = lambda P: np.maximum((np.sqrt((P[:, 0] / 0.074) ** 2 + ((P[:, 1] - 0.315) / 0.125) ** 2) - 1) * 0.074 + 0.004 * pico(np.arctan2(P[:, 0], P[:, 1] - 0.315) * 3.5), -P[:, 2]); bar = corta(engorda(cue, 0.009), g_bar, 0.008); mb = m.pieza("barriga", bar, "blanco", 0.0075); m.costura(bar, mb, lambda P: g_bar(P) + 0.012, 0.019, hilo="hilo2")
    g_cal = lambda P: P[:, 1] - 0.145 - 0.006 * pico(np.arctan2(P[:, 2], np.abs(P[:, 0]) - 0.075) * 1.6); cal = corta(une(*[engorda(p, 0.007) for p in pie]), g_cal, 0.008); mk = m.pieza("calcetines", cal, "oscuro", 0.0075); m.costura(cal, mk, lambda P: P[:, 1] - 0.128, 0.018)
    zap = lambda a, e: pon(corta(une(bola((0, 0.036, 0.035), (0.05, 0.042, 0.072)), bola((0, 0.045, -0.008), (0.045, 0.047, 0.048)), k=0.04), lambda P: 0.004 - P[:, 1], 0.012), e, giro(0, a)); m.pieza("pies", une(zap(-16, (-0.072, 0, 0)), zap(22, (0.098, 0, 0.03))), "oscuro", 0.0075)
    m.pieza("guantes", une(tubo([(-0.158, 0.398, 0.13), (-0.135, 0.445, 0.172)], [0.043, 0.042]), pon(mano(-1, cerrada=0.55), (-0.13, 0.455, 0.18), giro(-24, 40, -14), 0.92), tubo([(0.215, 0.305, 0.012), (0.237, 0.265, 0.037)], [0.043, 0.042]), pon(mano(1, cerrada=0.15), (0.241, 0.255, 0.042), giro(18, -30, 196), 0.92), k=0.006), "oscuro", 0.0065)
    ej = curva([(0.0, 0.235, -0.085), (-0.10, 0.15, -0.175), (-0.255, 0.175, -0.19), (-0.345, 0.32, -0.165), (-0.335, 0.47, -0.15), (-0.25, 0.575, -0.145)], 64)
    cola = tubo(ej, [0.032, 0.062, 0.098, 0.105, 0.075, 0.012], 64); m.pieza("cola", cola, "principal", 0.0105)
    g_pun = lambda P: 0.415 + 0.012 * pico(np.arctan2(P[:, 2] + 0.155, P[:, 0] + 0.34) * 2.2) - P[:, 1]; pun = corta(engorda(cola, 0.007), g_pun, 0.008); mq = m.pieza("punta", pun, "blanco", 0.009); m.costura(pun, mq, lambda P: P[:, 1] - 0.444, 0.02, hilo="hilo2")
    # ---- el pañuelo al cuello: un rollo y su pico, que cae hacia el lado de la firma
    t = np.linspace(0, 2 * np.pi, 21); m.pieza("panuelo", tubo(A([(0.092 * np.sin(x), 0.512 - 0.014 * np.cos(x), 0.010 + 0.082 * np.cos(x)) for x in t]), [0.030 + 0.0028 * np.cos(6 * x) for x in np.linspace(0, 6.28, 40)], 40), "acento", 0.008)
    pecho = une(engorda(cue, 0.017), bola((0.012, 0.45, 0.075), (0.085, 0.075, 0.055)), k=0.05); a, b, c = A([-0.112, 0.515]), A([0.128, 0.515]), A([0.040, 0.325]); borde = lambda P, p, q: ((q[1] - p[1]) * (P[:, 0] - p[0]) - (q[0] - p[0]) * (P[:, 1] - p[1])) / np.linalg.norm(q - p)
    g_pan = lambda P: np.maximum.reduce([borde(P, a, c), borde(P, c, b), P[:, 1] - 0.52, -P[:, 2]]); pan = corta(pecho, g_pan, 0.010); mn = m.pieza("pico", pan, "acento", 0.0075); m.costura(pan, mn, lambda P: g_pan(P) + 0.013, 0.0195)
    m.etiqueta((0.142, 0.285, 0.02), 80, 0.85)
    return m


def robot():
    m = Muneco("robot", alto=1.1, cabeza_en=(0, 0.80, 0.01), cabeza_gira=(0, 0, -4)); rng = np.random.default_rng(3)
    cab = huevo((0, 0, 0), (0.238, 0.172, 0.178), ancho=((-1, 1.03), (0, 1.0), (1, .93)), n=3.3); m.cara(cab, 0.27); m.pieza("cabeza", cab, "principal", 0.0105, "cabeza")
    g_pl = lambda P: np.maximum((((np.abs(P[:, 0]) / 0.192) ** 4 + (np.abs(P[:, 1] + 0.004) / 0.126) ** 4) ** 0.25 - 1) * 0.13, -P[:, 2]); pl = corta(engorda(cab, 0.0075), g_pl, 0.009); mp = m.pieza("placa", pl, "blanco", 0.0085, "cabeza"); m.costura(pl, mp, lambda P: g_pl(P) + 0.013, 0.02, "cabeza", hilo="hilo2")
    m.costura(cab, "cabeza", lambda P: P[:, 2] + 0.035, 0.024, "cabeza"); m.costura(cab, "cabeza", lambda P: P[:, 0] - 0.0 + 9 * (P[:, 2] > 0.09) + 9 * (P[:, 1] < 0), 0.024, "cabeza")
    m.pieza("orejeras", lados(lambda s: une(bola((s * 0.252, 0, 0), (0.024, 0.066, 0.066)), bola((s * 0.28, 0, 0), (0.016, 0.03, 0.03)), k=0.012)), "acento", 0.0075, "cabeza")
    an = curva([(0.085, 0.155, 0), (0.092, 0.225, 0), (0.135, 0.285, 0.004), (0.205, 0.292, 0.008)], 20); m.pieza("antena", tubo(an, 0.0125), "oscuro", 0.006, "cabeza"); c = A([0.232, 0.288, 0.01])
    m.pieza("base_antena", bola((0.085, 0.162, 0), (0.032, 0.018, 0.032)), "acento", 0.006, "cabeza"); h = []
    for i in range(150):                                     # el pompón: hebras cortas, repartidas por la bola
        y = 1 - 2 * (i + 0.5) / 150; a = i * 2.39996; r = np.sqrt(1 - y * y); d = A([r * np.cos(a), y, r * np.sin(a)]); q = d + rng.normal(0, 0.22, 3); q /= np.linalg.norm(q); h.append(curva([c + d * 0.012, c + d * 0.034, c + q * (0.054 + 0.006 * rng.random())], 7))
    m.hebras(h, [(0, .0065), (.7, .0072), (1, .0055)], "acento2", "cabeza", sale=0.0)
    cue = huevo((0, 0.40, 0), (0.168, 0.185, 0.142), ancho=((-1, .96), (0, 1.05), (1, .88)), n=2.8); mc = m.pieza("cuerpo", cue, "principal", 0.0105); m.costura(cue, mc, lambda P: P[:, 2] + 0.02, 0.024)
    g_pe = lambda P: np.maximum((((np.abs(P[:, 0]) / 0.112) ** 4 + (np.abs(P[:, 1] - 0.425) / 0.085) ** 4) ** 0.25 - 1) * 0.085, -P[:, 2]); pe = corta(engorda(cue, 0.0075), g_pe, 0.009); mq = m.pieza("pecho", pe, "blanco", 0.0075); m.costura(pe, mq, lambda P: g_pe(P) + 0.012, 0.019, hilo="hilo2")
    b2 = engorda(cue, 0.012); g_es = lambda P: np.maximum(np.maximum(np.hypot(P[:, 0], P[:, 1] - 0.432) - 0.052, 0.432 - P[:, 1]), -P[:, 2]); m.pieza("esfera", corta(b2, g_es, 0.006, ((-0.08, 0.4, 0), (0.08, 0.5, 0.3))), "acento", 0.006)
    for i, x in enumerate((-0.045, 0.0, 0.045)): z = pon_en(b2, x, 0.392); m.pieza("boton%d" % i, bola(z, (0.0155, 0.0155, 0.01)), ("acento2", "oscuro", "acento2")[i], 0.0048)
    z0, z1 = pon_en(b2, 0.0, 0.436), pon_en(b2, 0.026, 0.468); m.pieza("aguja", tubo([z0 + A([0, 0, .004]), z1 + A([0, 0, .004])], 0.0042, 6), "oscuro", 0.004)
    acor = lambda r, n, k=0.007: [r + k * np.cos(2 * np.pi * n * x) for x in np.linspace(0, 1, n * 8 + 1)]      # manguera de tela
    m.pieza("mangueras", une(tubo([(-0.155, 0.485, 0), (-0.275, 0.46, 0.02), (-0.318, 0.595, 0.055)], acor(0.036, 8), 65), tubo([(0.155, 0.485, 0), (0.262, 0.405, 0.0), (0.292, 0.28, 0.045)], acor(0.036, 8), 65),
        tubo([(-0.078, 0.235, 0), (-0.082, 0.07, 0)], acor(0.047, 5), 41), tubo([(0.078, 0.235, 0), (0.092, 0.07, 0.012)], acor(0.047, 5), 41), tubo([(0, 0.565, 0), (0, 0.665, 0.005)], acor(0.062, 3), 25)), "oscuro", 0.0085)
    m.pieza("manos", une(pon(mano(-1), (-0.324, 0.612, 0.06), giro(-8, 14, 12), 1.08), pon(mano(1, cerrada=0.3), (0.297, 0.262, 0.05), giro(14, -30, 186), 1.08)), "acento", 0.0068)
    pies = une(*[corta(bola((x, 0.018, z), (0.082, 0.078, 0.10)), lambda P: 0.004 - P[:, 1], 0.014) for x, z in ((-0.09, 0.022), (0.102, 0.034))]); mf = m.pieza("pies", pies, "acento", 0.0085); m.costura(pies, mf, lambda P: P[:, 1] - 0.026, 0.021)
    m.etiqueta((0.172, 0.33, 0.03), 78, 0.95)
    return m


TODOS = {"nina": nina, "abuelo": abuelo, "zorro": zorro, "robot": robot}
