"""Dirección 2, «Semillas»: los mismos cuatro, lisos y mates. Cada uno es una semilla con su cáscara (el pelo, la boina, la capa) y un brote
que le sale a la derecha de quien mira. Con `papel=True` se cortan en hojas de papel: es la dirección 3 (papel.py). Lo que va en `plana`,
`hojas` y `dibujo` solo cuenta ahí: a qué distancia va cada hoja y qué lleva estampado."""
import numpy as np
from muneco import Muneco
from tela import lados, pon_en, suave
from volumen import A, Vol, bola, corta, curva, distancia, engorda, giro, huevo, pon, surco, tubo, une

FRENTE = [-.12, -.06, 0, .06, .12]                           # las hojas de una cabeza: la cara va en la última


def hoja(largo, ancho, dobla=0.0, grueso=0.015, panza=0.42, canal=0.0035, comba=0.5):
    """Una hoja (o un pétalo): dos arcos que acaban en punta, con su nervio. Sale del origen hacia arriba. `dobla`, cuánto se va la punta de
    lado; `panza`, a qué altura es más ancha; `comba`, cuánto se ahueca hacia quien mira."""
    b, w = largo / 2, ancho / 2; r = (b * b + w * w) / (2 * w); d = r - w; g = grueso * 0.42

    def f(P):
        t = P[:, 1] / largo; x = P[:, 0] - dobla * np.clip(t, 0, 1.1) ** 2; y = np.where(t < panza, t / panza * 0.5, 0.5 + (t - panza) / (1 - panza) * 0.5) * largo - b; px, py = np.abs(x), np.abs(y)
        a = np.where((py - b) * d > px * b, np.hypot(px, py - b), np.hypot(px + d, py) - r) + g; z = np.abs(P[:, 2] - comba * x * x) - grueso / 2 + g
        return np.minimum(np.maximum(a, z), 0) + np.hypot(np.maximum(a, 0), np.maximum(z, 0)) - g + canal * np.exp(-(x / 0.0032) ** 2) * (P[:, 2] > 0) * (py < b * 0.84)
    return Vol(distancia(f), [min(0, dobla) - w - 0.01, -0.01, -grueso], [max(0, dobla) + w + 0.01, largo + 0.01, grueso + comba * w * w])


def oreja(largo, ancho, dobla=None, grueso=0.026, suelta=False):
    """Una oreja de zorro con forma de hoja; con `dobla` (a qué altura, de 0 a 1), la punta cae hacia fuera: es la firma."""
    h = hoja(largo, ancho, 0.0, grueso, 0.36, 0.0, 1.2)
    if dobla is None: return h
    p = A([0, largo * dobla, 0]); M = giro(-8, 0, -132); arriba = corta(h, lambda P: p[1] - 0.012 - P[:, 1], 0.012); abajo = corta(h, lambda P: P[:, 1] - p[1] - 0.012, 0.012)
    arriba = pon(arriba, p + A([0.014, 0.004, 0.024]) - M @ p, M); return (abajo, arriba) if suelta else une(abajo, arriba, k=0.026)


def manita(s): return une(bola((0, 0.030, 0), (0.036, 0.042, 0.028)), tubo([(-s * 0.020, 0.018, 0.004), (-s * 0.050, 0.042, 0.010)], [0.016, 0.0135], 6), k=0.014)
def pie(e, a, r=(0.054, 0.050, 0.082)): return pon(corta(huevo((0, 0.030, 0.028), r, ancho=((-1, 1), (1, .8))), lambda P: 0.004 - P[:, 1], 0.012), e, giro(0, a))


def nina(papel=False):
    m = Muneco("nina", alto=1.2, cabeza_en=(0, 0.955, 0.01), cabeza_gira=(0, 0, 4), papel=papel)
    cab = une(huevo((0, 0, 0), (0.250, 0.250, 0.232), ancho=((-1, .84), (-.5, 1.08), (0, 1.03), (.5, .82), (1, .50))), lados(lambda s: bola((s * 0.13, -0.09, 0.115), (0.11, 0.1, 0.1))), k=0.09); m.cara(cab, 0.28); m.pieza("cabeza", cab, "piel", 0.0105, "cabeza", hojas=FRENTE)
    # el pelo es la cáscara: un tulipán puesto del revés, abierto por la cara y con los pétalos vueltos hacia fuera
    base = Vol(lambda P: cab(P) - 0.022 - 0.040 * suave(0.02, -0.21, P[:, 1]) * (1 - 0.5 * suave(0.05, 0.2, P[:, 2])), cab.lo - 0.07, cab.hi + 0.07); fi = lambda P: np.arctan2(P[:, 0], P[:, 2])
    def g_pelo(P):
        x, y = P[:, 0], P[:, 1]; abre = np.minimum(0.146 - 0.040 * np.abs(np.cos(np.pi * (x - 0.03) / 0.165)) ** 0.8 - 0.9 * x * x - y, 0.232 - 0.10 * np.maximum(0, y + 0.02) - np.abs(x))
        return np.maximum(np.where(P[:, 2] > 0, abre, -9), -0.150 - 0.052 * np.abs(np.cos(3.5 * (fi(P) - np.pi))) ** 0.7 - y)
    m.pieza("cascara", surco(corta(base, g_pelo, 0.022), lambda P: np.where((P[:, 1] > 0.10) | (P[:, 2] < 0.02), np.sin(3.5 * (fi(P) - np.pi)) * 0.055, 9), 0.006, 0.010), "pelo", 0.009, "cabeza", hojas=[-.18, -.12, -.06, 0, .06, .12], dibujo=("ondas", "pelo2", 0.034))
    m.pieza("tallo", tubo([(0.045, 0.255, -0.01), (0.058, 0.315, -0.01), (0.092, 0.352, -0.006)], [0.014, 0.0115, 0.0105], 10), "tallo", 0.0055, "cabeza", plana=-.012); m.pieza("hojas", une(pon(hoja(0.215, 0.108, 0.075), (0.088, 0.345, 0), giro(-6, 0, -62)), pon(hoja(0.115, 0.064, -0.015), (0.090, 0.345, 0), giro(-4, 0, 26))), "brote", 0.0055, "cabeza", plana=.004)
    vest = huevo((0, 0.515, 0), (0.158, 0.222, 0.138), ancho=((-1, 1.16), (-.5, 1.18), (0, 1.0), (.55, .72), (1, .52)))
    m.pieza("vestido", corta(surco(vest, lambda P: np.where(P[:, 1] < 0.50, np.sin(3.5 * fi(P)) * 0.05, 9), 0.006, 0.010), lambda P: 0.335 + 0.030 * np.abs(np.sin(3.5 * fi(P))) ** 0.8 - P[:, 1], 0.014), "principal", 0.0085, dibujo=("puntos", "crudo", 0.052))
    m.pieza("cuello", lados(lambda s: pon(hoja(0.135, 0.080, 0, 0.016), (s * 0.006, 0.722, 0.062), giro(58, 0, -s * 112))), "brote", 0.006, plana=.135)
    m.miembros("brazos", [(une(tubo([(-0.088, 0.655, 0), (-0.225, 0.635, 0.030), (-0.315, 0.755, 0.055)], [0.030, 0.029, 0.031]), pon(manita(-1), (-0.330, 0.775, 0.058), giro(0, 10, 22)), k=0.012), -.05), (une(tubo([(0.088, 0.655, 0), (0.205, 0.555, -0.010), (0.160, 0.462, 0.090)], [0.030, 0.029, 0.031]), pon(manita(1), (0.152, 0.450, 0.104), giro(60, -40, 180)), k=0.012), .15)], "piel", 0.0072)
    m.miembros("piernas", [(tubo([(-0.058, 0.37, 0), (-0.068, 0.07, 0)], [0.034, 0.036]), -.02), (tubo([(0.058, 0.37, 0), (0.086, 0.07, 0.015)], [0.034, 0.036]), -.02)], "segundo", 0.0075, dibujo=("rayas", "medias2", 0.018))
    m.miembros("zapatos", [(pie((-0.074, 0, 0), -16), [0, .06]), (pie((0.094, 0, 0.018), 22), [0, .06])], "acento", 0.0078)
    return m


def abuelo(papel=False):
    m = Muneco("abuelo", alto=1.5, cabeza_en=(0, 1.165, 0.015), cabeza_gira=(0, 0, -3), papel=papel)
    cab = une(huevo((0, 0, 0), (0.222, 0.265, 0.222), ancho=((-1, 1.0), (-.55, 1.18), (-.1, 1.05), (.4, .84), (1, .66))), lados(lambda s: bola((s * 0.135, -0.115, 0.10), (0.115, 0.1, 0.1))), k=0.09); m.cara(cab, 0.28); m.pieza("cabeza", cab, "piel", 0.0105, "cabeza", hojas=FRENTE)
    m.pieza("orejas", lados(lambda s: bola((s * 0.246, -0.02, -0.01), (0.034, 0.058, 0.042))), "piel", 0.008, "cabeza", plana=-.03); m.pieza("nariz", huevo((0, -0.040, 0.250), (0.056, 0.056, 0.050), ancho=((-1, 1.1), (1, .75))), "nariz", 0.0075, "cabeza", plana=[.146, .162])
    m.pieza("patillas", corta(engorda(cab, 0.018), lambda P: np.maximum.reduce([-(P[:, 1] + 0.09), P[:, 2] + 0.005 - 0.2 * P[:, 1], P[:, 1] - 0.18]), 0.016), "pelo", 0.009, "cabeza", hojas=[-.12, -.06, -.02])
    # la boina es el sombrero de una bellota: con sus escamas y su rabito
    M = giro(-7, 0, -11); en = A([0.038, 0.230, -0.008]); lis = pon(huevo((0, 0, 0), (0.262, 0.115, 0.248), ancho=((-1, .84), (-.4, 1.0), (1, .74))), en, M)
    def escamas(P): q = (P - en) @ M; f = np.arctan2(q[:, 0], q[:, 2]); r = np.hypot(q[:, 0], q[:, 2]); return 0.0055 * np.cos(11 * f + 60 * r) * np.cos(11 * f - 60 * r) * suave(0.03, 0.10, r)
    m.pieza("boina", lis if papel else Vol(lambda P: lis(P) - escamas(P), lis.lo - 0.006, lis.hi + 0.006), "acento", 0.0085, "cabeza", hojas=[-.18, -.12, -.06, 0, .06, .12, .17], dibujo=("ondas", "acento3", 0.030)); m.pieza("rabito", tubo([(0.058, 0.334, -0.018), (0.074, 0.384, -0.018), (0.121, 0.414, -0.010)], [0.016, 0.012, 0.014], 12), "tallo", 0.006, "cabeza", plana=-.03)
    big = lados(lambda s: tubo([(s * 0.004, -0.085, 0.258), (s * 0.070, -0.108, 0.262), (s * 0.150, -0.118, 0.214), (s * 0.215, -0.082 + 0.03 * (s > 0), 0.150)], [(0, .012), (.35, .034), (.7, .024), (1, .005)], 26, plano=(1, 0.95))); m.pieza("bigote", big if papel else surco(big, lambda P: P[:, 1] + 0.098 + 0.10 * np.abs(P[:, 0]) - 0.9 * np.maximum(0, np.abs(P[:, 0]) - 0.13), 0.004, 0.005), "bigote", 0.0065, "cabeza", plana=[.130, .139])
    cue = une(huevo((0, 0.655, 0), (0.185, 0.285, 0.162), ancho=((-1, .92), (-.45, 1.14), (0, 1.05), (.5, .84), (1, .56))), bola((0, 0.60, 0.085), (0.15, 0.165, 0.11)), k=0.1); m.pieza("cuerpo", cue, "segundo", 0.0105)
    capa = corta(engorda(cue, 0.020), lambda P: np.maximum(0.41 - P[:, 1], np.where(P[:, 2] > 0, 0.030 + 0.55 * np.abs(P[:, 1] - 0.62) ** 1.15 - np.abs(P[:, 0]), -9)), 0.022); m.pieza("capa", surco(capa, lambda P: np.sin(4 * np.arctan2(P[:, 0], P[:, 2] + 0.02)) * 0.06, 0.005, 0.009), "principal", 0.0095, dibujo=("rayas", "principal2", 0.034))
    for i, y in enumerate((0.54, 0.62)): m.pieza("boton%d" % i, bola(pon_en(cue, 0, y), (0.018, 0.021, 0.012)), "acento2", 0.0055, plana=.205)
    m.miembros("mangas", [(tubo([(-0.142, 0.825, 0), (-0.285, 0.705, 0.0), (-0.215, 0.580, 0.12)], [0.046, 0.042, 0.041]), .150), (tubo([(0.142, 0.825, 0), (0.335, 0.92, 0.03), (0.310, 1.155, 0.085)], [0.046, 0.042, 0.041]), -.05)], "principal", 0.0085, dibujo=("rayas", "principal2", 0.034))
    m.miembros("manos", [(pon(manita(-1), (-0.200, 0.555, 0.142), giro(58, 30, 180), 1.2), .160), (pon(manita(1), (0.306, 1.175, 0.090), giro(-4, -30, 12), 1.2), .170)], "piel", 0.0075)
    m.miembros("piernas", [(tubo([(-0.078, 0.44, 0), (-0.098, 0.08, 0)], [0.056, 0.050]), -.02), (tubo([(0.078, 0.44, 0), (0.114, 0.08, 0.012)], [0.056, 0.050]), -.02)], "tercero", 0.0085)
    m.miembros("zapatos", [(pie((-0.102, 0, 0), -20, (0.066, 0.058, 0.100)), [0, .06]), (pie((0.120, 0, 0.012), 24, (0.066, 0.058, 0.100)), [0, .06])], "zapato", 0.0085)
    return m


def zorro(papel=False):
    m = Muneco("zorro", alto=1.0, cabeza_en=(0.012, 0.705, 0.045), cabeza_gira=(4, 0, 9), papel=papel)
    cab = une(huevo((0, 0, 0), (0.238, 0.205, 0.200), ancho=((-1, .46), (-.55, .84), (-.1, 1.06), (.35, .97), (.7, .80), (1, .58))), tubo([(0, -0.062, 0.08), (0, -0.072, 0.20), (0, -0.060, 0.285)], [0.108, 0.076, 0.046]), lados(lambda s: tubo([(s * 0.150, -0.030, 0.02), (s * 0.220, -0.045, 0.0), (s * 0.285, -0.020, -0.02)], [0.090, 0.050, 0.010])), k=0.06); m.cara(cab, 0.31); m.pieza("cabeza", cab, "blanco", 0.0105, "cabeza", hojas=[-.12, -.06, 0, .06, .12, .185, .235, .272])
    g_c = lambda P: -(P[:, 1] - (-0.050 + 0.062 * suave(0.035, 0.150, np.abs(P[:, 0])) - 0.040 * suave(0.20, 0.30, np.abs(P[:, 0])))) + 0.75 * np.minimum(0, P[:, 2] + 0.03); m.pieza("cascara", corta(engorda(cab, 0.012), g_c, 0.016), "principal", 0.0085, "cabeza", hojas=[-.12, -.06, 0, .06, .12, .185, .235])
    m.pieza("nariz", huevo((0, -0.028, 0.322), (0.034, 0.027, 0.024), ancho=((-1, .6), (.3, 1.05), (1, .9))), "oscuro", 0.005, "cabeza", plana=.292)
    m.pieza("oreja_t", pon(oreja(0.33, 0.185), (-0.105, 0.100, -0.02), giro(0, 0, 19)), "principal", 0.0075, "cabeza", plana=-.045); en = ((0.105, 0.100, -0.02), giro(0, 0, -17))
    if papel: a, b = oreja(0.33, 0.185, 0.55, suelta=True); m.pieza("oreja_c", pon(a, *en), "principal", 0.0075, "cabeza", plana=-.045); m.pieza("oreja_d", pon(b, *en), "principal", 0.0075, "cabeza", plana=.0)
    else: m.pieza("oreja_c", pon(oreja(0.33, 0.185, 0.55), *en), "principal", 0.0075, "cabeza")
    m.pieza("dentro_t", pon(hoja(0.215, 0.105, 0, 0.020, 0.36, 0.0035, 1.2), (-0.119, 0.140, -0.002), giro(0, 0, 19)), "blanco", 0.0065, "cabeza", plana=-.025); m.pieza("dentro_c", pon(corta(hoja(0.215, 0.105, 0, 0.020, 0.36, 0.0035, 1.2), lambda P: P[:, 1] - 0.120, 0.008), (0.118, 0.140, -0.002), giro(0, 0, -17)), "blanco", 0.0065, "cabeza", plana=-.025)
    cue = huevo((0, 0.355, 0.0), (0.112, 0.190, 0.104), ancho=((-1, 1.0), (-.45, 1.18), (.2, .92), (1, .56))); m.pieza("cuerpo", cue, "blanco", 0.0095, hojas=[-.06, 0, .06, .105]); m.pieza("capa", corta(engorda(cue, 0.012), lambda P: np.where(P[:, 2] > 0, 0.066 * np.sqrt(np.clip(1 - ((P[:, 1] - 0.31) / 0.15) ** 2, 0, 1)) - 0.012 - np.abs(P[:, 0]), -9), 0.014), "principal", 0.0085, hojas=[-.06, 0, .06])
    m.miembros("brazos", [(une(tubo([(-0.070, 0.455, 0.02), (-0.185, 0.380, 0.06), (-0.135, 0.450, 0.170)], [0.029, 0.029, 0.031]), pon(manita(-1), (-0.132, 0.462, 0.178), giro(-20, 34, -14)), k=0.010), .18), (une(tubo([(0.070, 0.455, 0.01), (0.175, 0.365, -0.015), (0.230, 0.275, 0.032)], [0.029, 0.029, 0.031]), pon(manita(1), (0.237, 0.262, 0.038), giro(16, -26, 196)), k=0.010), -.03)], "oscuro", 0.0072)
    m.miembros("piernas", [(une(tubo([(-0.052, 0.24, 0), (-0.070, 0.05, 0)], [0.036, 0.037]), pie((-0.072, 0, 0), -16, (0.048, 0.046, 0.072)), k=0.010), [-.02, .05]), (une(tubo([(0.052, 0.24, 0), (0.094, 0.05, 0.028)], [0.036, 0.037]), pie((0.096, 0, 0.028), 22, (0.048, 0.046, 0.072)), k=0.010), [-.02, .05])], "oscuro", 0.0072)
    ej = curva([(0.0, 0.235, -0.085), (-0.10, 0.15, -0.175), (-0.255, 0.175, -0.19), (-0.345, 0.32, -0.165), (-0.335, 0.47, -0.15), (-0.245, 0.585, -0.145)], 64); cola = tubo(ej, [0.030, 0.058, 0.098, 0.108, 0.076, 0.008], 64); m.pieza("cola", cola, "principal", 0.0105, plana=[-.20, -.17, -.14], dibujo=("ondas", "principal2", 0.05)); m.pieza("punta", corta(engorda(cola, 0.011), lambda P: 0.425 - 0.35 * (P[:, 0] + 0.33) - P[:, 1], 0.016), "blanco", 0.0095, plana=[-.19, -.16, -.13])
    # el pañuelo son tres hojas, y la grande cae hacia el lado de la firma
    m.pieza("cuello", une(tubo(A([(0.082 * np.sin(x), 0.520 - 0.012 * np.cos(x), 0.008 + 0.076 * np.cos(x)) for x in np.linspace(0, 2 * np.pi, 21)]), 0.024, 36), pon(hoja(0.200, 0.125, 0, 0.016), (0.018, 0.532, 0.098), giro(14, 0, 192)), pon(hoja(0.150, 0.085, 0, 0.016), (0.055, 0.528, 0.092), giro(12, 22, 236)), pon(hoja(0.135, 0.080, 0, 0.016), (-0.040, 0.528, 0.092), giro(12, -18, 132))), "acento", 0.0060, plana=.128, dibujo=("puntos", "hilo", 0.036))
    return m


def robot(papel=False):
    m = Muneco("robot", alto=1.1, cabeza_en=(0, 0.80, 0.01), cabeza_gira=(0, 0, -4), papel=papel)
    cab = huevo((0, 0, 0), (0.232, 0.178, 0.178), ancho=((-1, 1.0), (-.3, 1.05), (1, .84)), n=2.5); m.cara(cab, 0.27); m.pieza("cabeza", cab, "blanco", 0.0105, "cabeza", hojas=[0, .06, .12])
    g_a = lambda P: np.where(P[:, 2] > 0, (1 - ((np.abs(P[:, 0]) / 0.186) ** 3 + (np.abs(P[:, 1] + 0.004) / 0.122) ** 3) ** (1 / 3)) * 0.13, -9); m.pieza("cascara", surco(corta(engorda(cab, 0.018), g_a, 0.020), lambda P: np.where(P[:, 1] > 0.05, P[:, 0], 9), 0.006, 0.008), "principal", 0.0088, "cabeza", hojas=[-.12, -.06, 0, .06, .12, .155])
    m.pieza("orejeras", lados(lambda s: huevo((s * 0.268, 0, 0), (0.030, 0.056, 0.056))), "acento", 0.0075, "cabeza", plana=[-.01, .01]); m.pieza("antena", tubo([(0.070, 0.185, 0), (0.080, 0.245, 0), (0.128, 0.300, 0.004), (0.195, 0.306, 0.008)], [0.012, 0.0105, 0.010, 0.010], 18), "oscuro", 0.006, "cabeza", plana=-.02); m.pieza("bola", huevo((0.228, 0.300, 0.010), (0.043, 0.047, 0.043), ancho=((-1, .8), (1, 1))), "acento2", 0.0065, "cabeza", plana=[0, .016])
    # el cuerpo es una vaina abierta, con sus tres semillas
    cue = huevo((0, 0.40, 0), (0.158, 0.196, 0.138), ancho=((-1, .84), (-.3, 1.06), (.4, 1.0), (1, .74)), n=2.2); m.pieza("cuerpo", cue, "oscuro", 0.0105); g_v = lambda P: np.where(P[:, 2] > 0, 0.052 * np.maximum(0, 1 - (np.abs(P[:, 1] - 0.405) / 0.150) ** 2.2) - np.abs(P[:, 0]), -9); m.pieza("vaina", corta(engorda(cue, 0.018), g_v, 0.020), "principal", 0.0088, dibujo=("rayas", "principal2", 0.040))
    for i, y in enumerate((0.475, 0.405, 0.335)): z = pon_en(cue, 0, y); m.pieza("semilla%d" % i, bola(z + A([0, 0, -0.004]), (0.030, 0.031, 0.030)), "acento2", 0.0062, plana=[.132, .146])
    m.miembros("brazos", [(tubo([(-0.150, 0.480, 0), (-0.270, 0.458, 0.02), (-0.318, 0.585, 0.055)], [0.026, 0.026, 0.028]), -.03), (tubo([(0.150, 0.480, 0), (0.258, 0.405, 0.0), (0.290, 0.290, 0.045)], [0.026, 0.026, 0.028]), -.03), (tubo([(-0.070, 0.24, 0), (-0.084, 0.06, 0)], [0.034, 0.034]), -.03), (tubo([(0.070, 0.24, 0), (0.094, 0.06, 0.012)], [0.034, 0.034]), -.03), (tubo([(0, 0.57, 0), (0, 0.65, 0.005)], 0.040, 8), -.03)], "oscuro", 0.0078)
    m.miembros("manos", [(pon(manita(-1), (-0.324, 0.600, 0.060), giro(-4, 12, 14), 1.12), -.01), (pon(manita(1), (0.295, 0.275, 0.050), giro(12, -28, 186), 1.12), -.01), *[(corta(bola((x, 0.014, z), (0.072, 0.070, 0.090)), lambda P: 0.004 - P[:, 1], 0.014), [0, .06]) for x, z in ((-0.088, 0.018), (0.100, 0.030))]], "acento", 0.0076)
    return m


TODOS = {"nina": nina, "abuelo": abuelo, "zorro": zorro, "robot": robot}
