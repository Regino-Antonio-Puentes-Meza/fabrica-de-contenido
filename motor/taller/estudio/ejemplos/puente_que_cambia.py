"""El arranque del piloto. Texto: «Este puente aguanta cien años. Este otro… solo uno.»

Al anochecer, en la ciudad, ella cruza una pasarela. El suelo se abre, la ciudad se hunde y, sin cortar, está andando por un puente de
hierba trenzada sobre un cañón de los Andes. Todo sale de generadores y cambios: aquí solo se dice qué, dónde y cuándo."""
import numpy as np

import cambios as CA
import generadores as GE
from comun import suave

SEGUNDOS, TAMANO, SEMILLA = 9.0, (1080, 1920), 11
T = 2.9                      # cuándo empieza a cambiar todo
CALLE, FONDO, LARGO = -6.0, -27.0, 28.0


def canon(x, y):
    """El cañón: va de lado a lado, con el puente en medio; ladera detrás y picos al fondo."""
    d = np.abs(y + 3.0 * np.sin(x / 26) * suave(8, 30, np.abs(x))) + 2.2 * GE.fractal(x, y, 14, 4, 3) * suave(3, 12, np.abs(x)); borde = suave(4.0, 14.6, d) ** 0.55; arriba = -0.12 + 0.5 * GE.fractal(x, y, 9, 4, 5) * suave(1.5, 6, np.abs(x)) + 9 * suave(5, 60, np.abs(x)) * (0.6 + GE.fractal(x, y, 40, 3, 9))
    lejos = suave(20, 210, np.abs(y)); arriba = arriba + 26 * suave(16, 75, np.abs(y)) * (0.55 + 0.6 * GE.fractal(x, y, 60, 5, 21)) + 150 * lejos ** 1.4 * (0.35 + 0.75 * GE.fractal(x, y, 170, 7, 33, True)); return FONDO + (arriba - FONDO) * borde + (3.4 * GE.fractal(x, y, 7, 5, 41, True) + 1.2 * GE.fractal(x, y, 2.6, 3, 47)) * borde * (1 - borde) * 4 * suave(0.6, 5, np.abs(x) + np.abs(d - 14) * 0.6)


def haz(ob):
    az, t0 = ob.az, T; ciu, cam, pu = ob.col("Ciudad"), ob.col("Andes"), ob.col("Puentes")
    # el lugar de ahora
    losas, barandas = GE.pasarela(pu, -15, 34)
    pilas = [GE.junta("Pila", ciu, [GE.caja("p", ciu, (0.7, 0.7, 5.6), (0, 0, 2.8), GE.material("Hormigón de la pasarela", "#8f8d88"), canto=0.05), GE.caja("p", ciu, (2.6, 0.8, 0.4), (0, 0, 5.3), GE.material("Hormigón de la pasarela", "#8f8d88"), canto=0.04)]) for _ in range(5)]
    for o, y in zip(pilas, (-10, 0, 10, 20, 30)): o.location = (0, y, CALLE)
    casas = GE.barrio(ciu, [(s * (15 + 11 * i + az.uniform(-1, 1)), y + az.uniform(-2, 2)) for s in (-1, 1) for i in range(3) for y in range(-18, 90, 13)] + [(x, 98 + az.uniform(-4, 4)) for x in range(-40, 41, 12)], CALLE, az, 0.30)
    postes, luces = GE.farolas(ciu, [(s * 1.75, y, 0) for s, y in ((-1, 10), (1, 14), (-1, 21), (1, 28))], 4.2)
    copas = [GE.arbol(ciu, (s * az.uniform(4.5, 7.5), y, CALLE), az.uniform(6.5, 9), az) for s, y in ((-1, 3), (1, 6), (-1, 12), (1, 16), (-1, 22), (1, 27), (1, -6))]
    # el lugar de entonces
    te = GE.malla_terreno("Terreno", cam, 420, 420, {"ciudad": lambda x, y: np.full_like(x, CALLE) - 0.02, "canon": canon}, GE.suelo_de_montana(), 2.3); te["cambio"] = 0.0; te["hierba"] = 0.0
    v = np.array([p.co[:] for p in te.data.shape_keys.key_blocks["canon"].data]); n = int(np.sqrt(len(v))); Z = v[:, 2].reshape(n, n); X, Y = v[:, 0].reshape(n, n), v[:, 1].reshape(n, n); gx, gy = np.gradient(Z, axis=1) / np.gradient(X, axis=1), np.gradient(Z, axis=0) / np.gradient(Y, axis=0); a = te.data.attributes.new("cuanto", "FLOAT", "POINT"); a.data.foreach_set("value", (suave(1.3, 0.6, np.hypot(gx, gy)) * suave(75, 25, np.hypot(X, Y)) * (np.abs(Y) > 13)).ravel().astype(np.float32))
    GE.reparte(te, GE.mata(cam), 9.0, (0.6, 1.5), factor="hierba"); GE.rio(cam, FONDO + 0.9, 420, 9)
    cables, redes, piso, cae = GE.puente_de_cuerda(pu, LARGO, az=az)
    # los cambios
    ella = ob.persona("ref_mujer"); baja = lambda t: float(suave(t0 + 0.50, t0 + 0.84, t)); ella.mueve([("camina", {"seg": SEGUNDOS})], (0, 4.6), 0, lambda t, x, y: baja(t) * float(cae(y)), en_marcha=True, sigue=True); yo = ella.camino(t0 + 0.5)[1]
    CA.teje(cables[4:], [t0 - 0.35, t0 - 0.25], 1.5, (LARGO / 2 + yo) / LARGO); CA.teje(cables[:4], [t0 + 0.25 + 0.05 * i for i in range(4)], 1.1, (LARGO / 2 + yo) / LARGO); CA.arma(piso, CA.ola(piso, t0 - 0.02, 1.2, yo), az, 0.40, (0, 0, -0.7), 0.35)
    r = np.array([(i + 2) * 0.42 - LARGO / 2 for i in range(0, 4 * len(redes), 4)]); CA.teje(redes, t0 + 0.75 + 1.2 * np.abs(r - yo) / 18, 0.6)
    CA.deshace(losas, CA.ola(losas, t0 + 0.42, 1.9, yo), az, 1.2, 14, 3.2, 1.5); CA.deshace(barandas, CA.ola(barandas, t0 + 0.05, 1.9, yo), az, 1.2, 12, 3.5, 1.8); CA.hunde(pilas, CA.ola(pilas, t0 + 0.2, 0.8, yo), 0.9)
    CA.hunde(casas, t0 + 0.05 + 0.8 * az.random(len(casas)), 1.4, 10); CA.hunde(copas, CA.ola(copas, t0 + 0.1, 0.9, yo), 1.0); CA.deshace(postes, CA.ola(postes, t0 + 0.1, 1.2, yo), az, 1.2, 12, 2.5, 1.0); [CA.clave(l.data, "energy", [(t, l.data.energy), (t + 0.5, 0.0)]) for l, t in zip(luces, CA.ola(postes, t0, 1.0, yo))]
    CA.transforma(te, "canon", t0 + 0.1, t0 + 2.8); CA.clave(te, '["hierba"]', [(t0 + 2.0, 0.0), (t0 + 3.4, 1.0)]); ob.cielo((0, "atardecer_rosa"), ((t0 + 0.2, t0 + 2.6), "manana_andina"))
    # ella se da cuenta
    ella.aligera(t0 + 1.3)
    ella.dice(0.35, "Este puente está hecho para durar décadas.")
    ella.mira((0, (12, 0)), (t0 - 0.15, (8, -26)), (t0 + 1.2, (-24, -4)), (t0 + 2.4, (22, 6)), (t0 + 4.2, (10, 2)))
    ella.siente((t0 - 0.1, "sorpresa"), (t0 + 1.9, "contento", 0.8), (t0 + 3.4, "sonrisa")); ella.gesto("equilibrio", t0 + 0.30, 1.7)
    # una luz suave que la acompaña: al anochecer, la farola más cercana; de día, apenas el rebote del suelo
    ob.luz(ella, (1.3, -1.7, 0.45), 1.0, "#ffe8d0", (0, 38.0), (t0 + 0.4, 38.0), (t0 + 2.2, 14.0))
    con = lambda *d: (lambda t: ella.camino(t) + d)
    ob.camara([(0, con(0.50, -1.70, 1.38), con(0.03, 0, 1.45), 50), (2.5, con(0.75, -2.40, 1.45), con(0, 0, 1.30), 46), (4.2, con(1.4, -4.6, 2.3), con(0, 0, 0.95), 38), (6.3, con(4.4, -6.2, 3.0), con(-1.6, 1.4, 0.55), 29), (SEGUNDOS, con(7.0, -6.0, 4.0), con(-4.2, 2.4, 0.2), 25)], ella.foco)
