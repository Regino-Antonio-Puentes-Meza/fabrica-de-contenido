"""El catálogo de objetos: cada función monta uno en la colección que le dan, con el suelo en z = 0, el centro en el origen y el
frente hacia -y. Metros reales. Las palabras sirven para que el orquestador lo encuentre aunque lo llame de otra manera."""
import numpy as np

from formas import bulto, caja, cilindro, espejo, hueco, material, perfil, torno, tubo

CATALOGO = {}


def objeto_de(nombre, categoria, *palabras, agarre=None):
    def pon(f): CATALOGO[nombre] = {"categoria": categoria, "palabras": palabras, "monta": f, "agarre": agarre}; return f
    return pon


am = lambda: material("Amarillo máquina", "#e3a512", 0.42, desgaste=0.55, capa=0.3); ne = lambda: material("Hierro negro", "#2a2b2d", 0.55, 0.6, 0.5); ac = lambda: material("Acero", "#9aa0a5", 0.32, 1.0, 0.35); go = lambda: material("Goma", "#1b1b1c", 0.85, relieve=0.2, escala=30); cr = lambda: material("Cristal oscuro", "#1c2a33", 0.06, capa=1.0); ho = lambda: material("Hormigón", "#9b9890", 0.88, relieve=0.35, escala=5, desgaste=0.35); ma = lambda: material("Madera", "#9a6b40", 0.62, relieve=0.2, escala=9, desgaste=0.3); cro = lambda: material("Cromado", "#d3d7da", 0.12, 1.0)
faro = lambda: material("Faro", "#fff1cf", 0.2, luz=3.0); piloto = lambda: material("Piloto", "#c0201c", 0.25, luz=0.7)


def rueda(col, x, y, r, an, llanta=None):
    s = 1 if x > 0 else -1; torno("Rueda", col, [(r * 0.55, -an / 2), (r * 0.9, -an / 2), (r, -an * 0.36), (r, an * 0.36), (r * 0.9, an / 2), (r * 0.55, an / 2)], (x, y, r), go(), (0, 90, 0), 40); torno("Llanta", col, [(0, 0.05 * an), (r * 0.16, 0.10 * an), (r * 0.2, -0.05 * an), (r * 0.5, 0.10 * an), (r * 0.58, 0.42 * an), (r * 0.58, -0.45 * an)], (x, y, r), llanta or cro(), (0, 90 * s, 0), 40)
    for a in range(5): caja("Radio", col, (0.02, r * 0.1, r * 0.42), (x + s * an * 0.2, y + r * 0.34 * np.sin(a * 1.2566), r + r * 0.34 * np.cos(a * 1.2566)), llanta or cro(), (-72 * a, 0, 0), 0.004)


@objeto_de("excavadora", "construccion", "retroexcavadora", "pala mecanica", "maquina", "miniexcavadora")
def excavadora(c):
    A, N, H = am(), ne(), ac()
    def oruga(s):
        r = 0.27; an = np.linspace(np.pi / 2, 3 * np.pi / 2, 12); per = [(-0.85 + r * np.cos(a), r + r * np.sin(a)) for a in an] + [(0.85 - r * np.cos(a), r - r * np.sin(a)) for a in an]; perfil("Oruga", c, per, 0.34, (s * 0.66, 0, 0), go(), canto=0.02); p = np.array(per + per[:1]); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        for u in np.arange(0, l[-1], 0.115): y, z = np.interp(u, l, p[:, 0]), np.interp(u, l, p[:, 1]); y2, z2 = np.interp((u + 0.02) % l[-1], l, p[:, 0]), np.interp((u + 0.02) % l[-1], l, p[:, 1]); caja("Teja", c, (0.38, 0.07, 0.035), (s * 0.66, y, z), N, (np.degrees(np.arctan2(z2 - z, y2 - y)), 0, 0), 0.006)
        for y in (-0.85, -0.42, 0, 0.42, 0.85): cilindro("Rodillo", c, 0.19 if abs(y) > 0.8 else 0.10, 0.40, (s * 0.66, y, 0.27 if abs(y) > 0.8 else 0.15), H, (0, 90, 0))
        caja("Bastidor", c, (0.22, 1.5, 0.20), (s * 0.60, 0, 0.32), N)
    espejo(oruga); caja("Travesaño", c, (1.1, 0.7, 0.18), (0, 0, 0.42), N); cilindro("Corona", c, 0.46, 0.14, (0, 0, 0.58), H, lados=48)
    perfil("Cuerpo", c, [(-0.75, 0.66), (0.95, 0.66), (1.12, 0.80), (1.12, 1.22), (0.95, 1.38), (0.15, 1.38), (0.10, 0.92), (-0.75, 0.92)], 1.42, (0, 0, 0), A, canto=0.05); caja("Rejilla", c, (0.02, 0.55, 0.30), (0.715, 0.62, 1.08), N)
    for i in range(6): caja("Lama", c, (0.03, 0.52, 0.02), (0.722, 0.62, 0.96 + i * 0.05), A, (0, 25, 0), 0.003)
    caja("Contrapeso", c, (1.44, 0.24, 0.42), (0, 1.10, 0.95), N, canto=0.06); tubo("Escape", c, [(0.45, 0.72, 1.35), (0.45, 0.72, 1.70), (0.45, 0.80, 1.80)], 0.035, H); caja("Franja", c, (1.46, 0.02, 0.10), (0, 1.225, 1.0), material("Reflectante", "#e8432a", 0.3), canto=0.002)
    x0 = -0.36                                              # la cabina, a la izquierda del conductor
    for x in (-0.34, 0.34):
        for y in (-0.42, 0.42): caja("Montante", c, (0.055, 0.055, 1.12), (x0 + x, -0.28 + y, 1.46), A if y > 0 else N, canto=0.012)
    caja("Techo", c, (0.80, 1.0, 0.07), (x0, -0.28, 2.04), A, canto=0.03); caja("Piso", c, (0.74, 0.92, 0.06), (x0, -0.28, 0.92), N)
    for t, s in (((0.60, 0.012, 1.0), (x0, -0.70, 1.48)), ((0.60, 0.012, 0.8), (x0, 0.14, 1.58)), ((0.012, 0.78, 0.98), (x0 - 0.35, -0.28, 1.48)), ((0.012, 0.78, 0.98), (x0 + 0.35, -0.28, 1.48))): caja("Luna", c, t, s, cr(), canto=0.002)
    caja("Asiento", c, (0.42, 0.40, 0.10), (x0, -0.15, 1.20), go(), canto=0.04); caja("Respaldo", c, (0.40, 0.09, 0.52), (x0, 0.06, 1.50), go(), (-8, 0, 0), 0.04); espejo(lambda s: caja("Foco", c, (0.14, 0.06, 0.09), (x0 + s * 0.26, -0.80, 2.02), faro(), canto=0.015)); cilindro("Rotativo", c, 0.06, 0.12, (x0, 0.05, 2.13), material("Ámbar", "#ff8a12", 0.2, luz=5.0))
    x1 = 0.30; P0, P1, P2, P3 = np.array([-0.62, 0.95]), np.array([-1.55, 2.28]), np.array([-2.55, 2.02]), np.array([-2.98, 0.86])      # pluma, codo, balancín y cazo (y, z)
    def viga(n, a, b, g0, g1, an, m):
        d = (b - a) / np.linalg.norm(b - a); q = np.array([-d[1], d[0]]); perfil(n, c, [a - d * 0.08 - q * g0, a + (b - a) * 0.5 - q * max(g0, g1) * 1.1, b + d * 0.08 - q * g1, b + d * 0.08 + q * g1, a + (b - a) * 0.5 + q * max(g0, g1) * 1.1, a - d * 0.08 + q * g0], an, (x1, 0, 0), m, canto=0.02)
    viga("Pluma 1", P0, P1, 0.15, 0.13, 0.22, A); viga("Pluma 2", P1, P2, 0.13, 0.10, 0.22, A); viga("Balancín", P2 + (0.10, 0.28), P3, 0.12, 0.07, 0.17, A)
    for p in (P0, P1, P2, P3): cilindro("Bulón", c, 0.055, 0.34, (x1, *p), H, (0, 90, 0))
    def gato(a, b, r=0.05): a, b = np.array(a), np.array(b); m = a + (b - a) * 0.58; tubo("Cilindro", c, [(x1, *a), (x1, *m)], r, N, 16); tubo("Vástago", c, [(x1, *m), (x1, *b)], r * 0.55, cro(), 16)
    gato((-0.90, 0.80), (-1.42, 1.78), 0.06); gato((-1.50, 2.52), (-2.40, 2.36)); gato((-2.60, 1.85), (-3.10, 1.12), 0.04); tubo("Latiguillo", c, [(x1 + 0.13, -0.7, 1.1), (x1 + 0.14, -1.3, 2.05), (x1 + 0.14, -1.7, 2.45), (x1 + 0.13, -2.4, 2.2)], 0.016, go())
    an = np.linspace(-0.35, 2.55, 14); per = [(-2.98 + 0.36 * np.cos(a) - 0.03, 0.55 - 0.40 * np.sin(a)) for a in an]; f = [(y + (-2.98 - y) * 0.10, z + (0.60 - z) * 0.10) for y, z in per[::-1]]; perfil("Cazo", c, per + f, 0.52, (x1, 0, 0), N, canto=0.006); espejo(lambda s: perfil("Costado del cazo", c, per, 0.025, (x1 + s * 0.26, 0, 0), N, canto=0.005)); caja("Oreja", c, (0.12, 0.10, 0.30), (x1, -2.96, 0.76), N)
    for i in range(5): perfil("Diente", c, [(0, 0.03), (-0.13, 0.0), (0, -0.03)], 0.05, (x1 - 0.21 + i * 0.105, per[-1][0] - 0.01, per[-1][1]), H, (28, 0, 0), 0.004)
    perfil("Hoja", c, [(1.18, 0.10), (1.24, 0.10), (1.30, 0.28), (1.24, 0.48), (1.18, 0.48), (1.23, 0.28)], 1.66, (0, 0, 0), A, canto=0.008); espejo(lambda s: caja("Brazo de la hoja", c, (0.08, 0.60, 0.10), (s * 0.40, 0.95, 0.30), N))


@objeto_de("pala", "herramienta", "shovel", "palin", agarre={"largo": 1.18, "arriba": [0, 0, 1.10], "abajo": [0, 0, 0.66]})
def pala(c):
    # el mango, sobre el eje z: la punta de la hoja en z = 0 y la empuñadura arriba. La cara de la hoja mira a -y
    M, H = ma(), material("Acero de pala", "#6e7377", 0.42, 1.0, 0.6); N = 13; vs, fs = [], []; F = 15
    for i in range(F):
        t = i / (F - 1); z = 0.30 * t; w = 0.115 * (min(1, (t + 0.02) * 2.6) ** 0.55) * (1 - 0.10 * t)
        for j in range(N): s = 2 * j / (N - 1) - 1; vs.append((w * s, -0.030 * s * s * (0.4 + t) + 0.030 * np.sin(np.pi * t * 0.9), z))
    fs = [(i * N + j, i * N + j + 1, (i + 1) * N + j + 1, (i + 1) * N + j) for i in range(F - 1) for j in range(N - 1)]
    from comun import malla
    o = malla("Hoja", vs, fs, c, mats=[H]); o.modifiers.new("Chapa", "SOLIDIFY").thickness = 0.004; espejo(lambda s: caja("Pisadera", c, (0.075, 0.030, 0.008), (s * 0.066, 0.0, 0.302), H, canto=0.003)); tubo("Cubo", c, [(0, 0.022, 0.20), (0, 0.012, 0.32), (0, 0, 0.46)], [0.012, 0.022, 0.0205], H, 18); tubo("Mango", c, [(0, 0, 0.44), (0, 0, 0.75), (0, 0, 1.06)], 0.0175, M, 18)
    tubo("Horquilla", c, [(-0.055, 0, 1.165), (-0.045, 0, 1.11), (0, 0, 1.05), (0.045, 0, 1.11), (0.055, 0, 1.165)], 0.010, H, 12); cilindro("Empuñadura", c, 0.0155, 0.125, (0, 0, 1.165), M, (0, 90, 0), 18)


@objeto_de("pico", "herramienta", "zapapico", agarre={"largo": 0.95, "arriba": [0, 0, 0.85], "abajo": [0, 0, 0.45]})
def pico(c): tubo("Mango", c, [(0, 0, 0), (0, 0, 0.5), (0, 0, 0.95)], [0.02, 0.017, 0.021], ma(), 16); tubo("Cabeza", c, [(0, -0.30, 0.02), (0, -0.16, 0.075), (0, 0, 0.09), (0, 0.16, 0.075), (0, 0.27, 0.03)], [0.004, 0.017, 0.028, 0.018, 0.012], material("Acero de pala", "#6e7377", 0.42, 1.0, 0.6), 10)


@objeto_de("martillo", "herramienta", "maza", agarre={"largo": 0.34, "arriba": [0, 0, 0.08], "abajo": [0, 0, 0.2]})
def martillo(c): tubo("Mango", c, [(0, 0, 0), (0, 0, 0.16), (0, 0, 0.33)], [0.017, 0.013, 0.012], ma(), 14); cilindro("Cabeza", c, 0.019, 0.115, (0, 0, 0.335), ac(), (90, 0, 0), 20)


@objeto_de("carretilla", "construccion", "carreta")
def carretilla(c):
    V, N = material("Verde máquina", "#2f6b46", 0.45, desgaste=0.5, capa=0.2), ne(); per = [(-0.42, 0.62), (-0.24, 0.32), (0.26, 0.32), (0.46, 0.60)]; perfil("Cuba", c, per + [(y * 0.95, z + 0.02) for y, z in per[::-1]], 0.56, (0, 0, 0), V, canto=0.01); espejo(lambda s: (perfil("Costado", c, per, 0.012, (s * 0.28, 0, 0), V, canto=0.003), tubo("Vara", c, [(s * 0.10, -0.62, 0.22), (s * 0.22, 0.0, 0.30), (s * 0.29, 0.85, 0.62)], 0.017, N), tubo("Pata", c, [(s * 0.24, 0.10, 0.31), (s * 0.24, 0.22, 0.02), (s * 0.24, 0.40, 0.02), (s * 0.27, 0.55, 0.50)], 0.014, N), tubo("Puño", c, [(s * 0.285, 0.75, 0.585), (s * 0.29, 0.88, 0.632)], 0.022, go())))
    torno("Rueda", c, [(0.10, -0.04), (0.17, -0.045), (0.20, 0), (0.17, 0.045), (0.10, 0.04)], (0, -0.62, 0.20), go(), (0, 90, 0)); cilindro("Buje", c, 0.10, 0.05, (0, -0.62, 0.20), V, (0, 90, 0)); a = np.random.default_rng(1); bulto("Tierra", c, 0.25, (0, 0.02, 0.54), material("Tierra suelta", "#5d432e", 0.95, relieve=0.6, escala=14), a, 0.10, (0.95, 1.35, 0.55))


@objeto_de("tubo_acero", "construccion", "tuberia", "tubos", "cano", "caneria")
def tubos(c):
    H = material("Acero galvanizado", "#8f989d", 0.38, 0.9, 0.5); r = 0.16; k = 0
    for f, n in enumerate((4, 3, 2)):
        for i in range(n): hueco("Tubo", c, r, 0.012, 3.0 - 0.1 * (k % 3), ((i - (n - 1) / 2) * 2 * r * 1.01, 0.05 * (k % 2), r + f * r * 1.74 + 0.08), H, (90, 0, 0)); k += 1
    for y in (-1, 1): caja("Durmiente", c, (1.5, 0.10, 0.08), (0, y, 0.04), ma()); espejo(lambda s: caja("Cuña", c, (0.09, 0.10, 0.12), (s * (4 * r + 0.05), y, 0.14), ma()))


@objeto_de("andamio", "construccion", "scaffold", "andamiaje")
def andamio(c):
    H = material("Acero galvanizado", "#8f989d", 0.38, 0.9, 0.5); A = am(); L, W, P = 2.0, 0.9, 1.9
    for f in range(2):
        z = f * P
        for x in (-L / 2, L / 2):
            for y in (-W / 2, W / 2): tubo("Pie", c, [(x, y, z + 0.04), (x, y, z + P + 0.02)], 0.024, H)
            for h in (0.45, 0.95, 1.45): tubo("Peldaño", c, [(x, -W / 2, z + h), (x, W / 2, z + h)], 0.017, H)
            tubo("Marco", c, [(x, -W / 2, z + P), (x, W / 2, z + P)], 0.024, H)
        for y in (-W / 2, W / 2): tubo("Diagonal", c, [(-L / 2, y, z + 0.2), (L / 2, y, z + P - 0.2)], 0.016, A); tubo("Diagonal", c, [(L / 2, y, z + 0.2), (-L / 2, y, z + P - 0.2)], 0.016, A)
        for i in range(3): caja("Tablón", c, (L + 0.12, 0.27, 0.045), (0, (i - 1) * 0.29, z + P + 0.05), ma(), canto=0.006)
    for h in (0.5, 1.0):
        for y in (-W / 2, W / 2): tubo("Barandilla", c, [(-L / 2, y, 2 * P + h), (L / 2, y, 2 * P + h)], 0.017, A)
    for x in (-L / 2, L / 2):
        for y in (-W / 2, W / 2): tubo("Poste", c, [(x, y, 2 * P), (x, y, 2 * P + 1.05)], 0.02, A); cilindro("Base", c, 0.07, 0.04, (x, y, 0.02), H)


@objeto_de("casco", "construccion", "casco de obra", "helmet")
def casco(c):
    A = material("Plástico amarillo", "#f0b616", 0.28, capa=0.6); an = np.linspace(0, np.pi / 2, 12); o = torno("Casco", c, [(0.118 * np.cos(a) + 0.002, 0.125 * np.sin(a)) for a in an], (0, 0, 0), A, lados=48); o.scale = (0.94, 1.16, 1); o.modifiers.new("Grueso", "SOLIDIFY").thickness = 0.003; o = torno("Ala", c, [(0.112, 0.004), (0.132, -0.004), (0.133, -0.007), (0.112, 0.0)], (0, -0.006, 0), A, lados=48); o.scale = (0.96, 1.24, 1)
    for x in (-0.03, 0, 0.03): tubo("Nervio", c, [(x, 0.137 * np.cos(a), 0.125 * np.sin(a) * (1 - 6 * x * x) + 0.002) for a in np.linspace(0.45, 2.7, 16)], 0.0045, A, 8)


@objeto_de("cono", "construccion", "cono de trafico")
def cono(c): O, B = material("Plástico naranja", "#f0561a", 0.45, desgaste=0.2), material("Reflectante blanco", "#eeeeea", 0.3); caja("Base", c, (0.36, 0.36, 0.035), (0, 0, 0.018), O, canto=0.01); q = [(0.135, 0.035), (0.095, 0.26), (0.0951, 0.26), (0.0765, 0.36), (0.0766, 0.36), (0.057, 0.47), (0.0571, 0.47), (0.03, 0.62), (0.022, 0.62)]; torno("Cono", c, q, (0, 0, 0), O); torno("Banda", c, [(0.097, 0.26), (0.078, 0.36)], (0, 0, 0), B); torno("Banda", c, [(0.0515, 0.51), (0.042, 0.565)], (0, 0, 0), B)


@objeto_de("valla", "construccion", "barrera", "barricada")
def valla(c):
    O, B = material("Plástico naranja", "#f0561a", 0.45, desgaste=0.2), material("Reflectante blanco", "#eeeeea", 0.3)
    for z in (0.55, 0.85):
        for i in range(8): perfil("Tabla", c, [(0, 0), (0.02, 0), (0.02, 0.18), (0, 0.18)], 0.2, (-0.7 + i * 0.2, 0, z), O if i % 2 else B, canto=0.003)
    espejo(lambda s: (tubo("Pata", c, [(s * 0.62, -0.25, 0), (s * 0.62, 0, 1.06), (s * 0.62, 0.25, 0)], 0.02, ne()), cilindro("Baliza", c, 0.05, 0.08, (s * 0.62, 0, 1.11), material("Ámbar", "#ff8a12", 0.2, luz=5.0))))


@objeto_de("bidon", "industria", "barril", "tambor")
def bidon(c): torno("Bidón", c, [(0, 0.01), (0.27, 0), (0.29, 0.02), (0.29, 0.28), (0.302, 0.295), (0.29, 0.31), (0.29, 0.58), (0.302, 0.595), (0.29, 0.61), (0.29, 0.86), (0.295, 0.88), (0.27, 0.88), (0.265, 0.86), (0, 0.86)], (0, 0, 0), material("Azul bidón", "#2a5a8c", 0.42, desgaste=0.7, capa=0.2), lados=48); cilindro("Tapón", c, 0.03, 0.02, (0.16, 0, 0.87), ac())


@objeto_de("caja_madera", "industria", "cajon", "caja", "palet")
def caja_madera(c):
    M = ma(); caja("Caja", c, (0.86, 0.86, 0.80), (0, 0, 0.45), material("Madera oscura", "#7a5230", 0.7, relieve=0.2, escala=9))
    for s in (-1, 1):
        for i in range(5): caja("Tabla", c, (0.02, 0.88, 0.15), (s * 0.44, 0, 0.13 + i * 0.16), M); caja("Tabla", c, (0.88, 0.02, 0.15), (0, s * 0.44, 0.13 + i * 0.16), M)
        for t in (-1, 1): caja("Listón", c, (0.05, 0.05, 0.84), (s * 0.44, t * 0.44, 0.45), M)
    for i in range(5): caja("Tapa", c, (0.90, 0.17, 0.02), (0, -0.36 + i * 0.18, 0.86), M)


@objeto_de("generador", "industria", "motor", "compresor", "grupo electrogeno")
def generador(c): R = material("Rojo máquina", "#a9281f", 0.4, desgaste=0.5, capa=0.3); caja("Cuerpo", c, (0.75, 1.25, 0.80), (0, 0, 0.58), R, canto=0.05); [caja("Lama", c, (0.02, 0.50, 0.025), (0.38, 0.25, 0.42 + i * 0.07), ne(), (0, 25, 0), 0.003) for i in range(6)]; caja("Panel", c, (0.02, 0.34, 0.30), (0.38, -0.34, 0.70), ne()); [cilindro("Botón", c, 0.02, 0.02, (0.395, -0.42 + i * 0.08, 0.76), piloto() if i else faro(), (0, 90, 0)) for i in range(3)]; tubo("Escape", c, [(-0.2, 0.45, 0.95), (-0.2, 0.45, 1.2), (-0.2, 0.55, 1.28)], 0.03, ac()); espejo(lambda s: (caja("Patín", c, (0.08, 1.35, 0.10), (s * 0.3, 0, 0.12), ne()), tubo("Asa", c, [(s * 0.25, -0.4, 0.97), (s * 0.25, -0.4, 1.06), (s * 0.25, 0.1, 1.06), (s * 0.25, 0.1, 0.97)], 0.016, ne())))


def _coche(c, color, alto=0.0):
    P = material("Pintura " + color, color, 0.28, desgaste=0.12, capa=1.0); N = material("Plástico negro", "#1d1e20", 0.5); L, W = 4.2, 1.74; h = alto
    perfil("Carrocería", c, [(-2.08, 0.34 + h), (-2.10, 0.62 + h), (-1.95, 0.80 + h), (-0.98, 0.95 + h), (1.70, 0.98 + h), (2.05, 0.92 + h), (2.10, 0.60 + h), (2.05, 0.34 + h)], W, (0, 0, 0), P, canto=0.09).modifiers["Canto"].segments = 4
    perfil("Cabina", c, [(-1.00, 0.92 + h), (-0.32, 1.42 + h), (0.95, 1.46 + h), (1.72, 0.94 + h)], W - 0.22, (0, 0, 0), cr(), canto=0.05); perfil("Techo", c, [(-0.40, 1.40 + h), (-0.28, 1.47 + h), (0.92, 1.50 + h), (1.02, 1.43 + h)], W - 0.20, (0, 0, 0), P, canto=0.03)
    for s in (-1, 1):
        for a, b in (((-1.02, 0.93), (-0.33, 1.44)), ((0.30, 0.95), (0.28, 1.46)), ((1.70, 0.95), (0.96, 1.46))): tubo("Pilar", c, [(s * (W / 2 - 0.10), a[0], a[1] + h), (s * (W / 2 - 0.105), b[0], b[1] + h)], 0.035, P)
        for y in (-0.55, 0.60): caja("Tirador", c, (0.03, 0.16, 0.03), (s * (W / 2 + 0.005), y + 0.25, 0.82 + h), cro(), canto=0.01)
        caja("Retrovisor", c, (0.17, 0.09, 0.12), (s * (W / 2 + 0.06), -0.72, 1.0 + h), P, canto=0.03); caja("Faro", c, (0.36, 0.08, 0.14), (s * 0.62, -2.05, 0.68 + h), faro(), canto=0.03); caja("Piloto", c, (0.32, 0.06, 0.13), (s * 0.64, 2.06, 0.76 + h), piloto(), canto=0.03); caja("Junta", c, (0.006, 0.012, 0.50), (s * (W / 2 + 0.001), 0.28, 0.68 + h), N, canto=0.001); caja("Estribo", c, (0.06, 2.0, 0.09), (s * (W / 2 - 0.02), 0, 0.33 + h), N)
        for y in (-1.32, 1.32): torno("Paso de rueda", c, [(0.0, -0.10), (0.39, -0.10), (0.39, 0.012), (0.0, 0.012)], (s * (W / 2 - 0.0), y, 0.33 + h * 0.6), N, (0, 90, 0), 40); rueda(c, s * (W / 2 - 0.06), y, 0.32 + h * 0.35, 0.21)
    for y in (-2.09, 2.09): caja("Parachoques", c, (W - 0.1, 0.12, 0.20), (0, y, 0.42 + h), N, canto=0.05)
    caja("Parrilla", c, (0.80, 0.04, 0.13), (0, -2.09, 0.66 + h), N, canto=0.02); caja("Matrícula", c, (0.44, 0.02, 0.10), (0, 2.16, 0.55 + h), material("Reflectante blanco", "#eeeeea", 0.3))


@objeto_de("carro", "vehiculos", "coche", "auto", "automovil", "sedan", "taxi")
def carro(c): _coche(c, "#a51e22")


@objeto_de("camioneta", "vehiculos", "todoterreno", "suv", "pickup")
def camioneta(c): _coche(c, "#2f4a5e", 0.22)


@objeto_de("camion", "vehiculos", "volqueta", "volquete", "truck", "camion de volteo")
def camion(c):
    B, N, A = material("Pintura camión", "#d8dcdc", 0.32, desgaste=0.25, capa=0.8), ne(), am(); caja("Chasis", c, (0.85, 6.2, 0.25), (0, 0.1, 0.80), N); perfil("Cabina", c, [(-3.15, 0.75), (-3.20, 1.55), (-2.98, 2.65), (-1.62, 2.72), (-1.60, 0.75)], 2.25, (0, 0, 0), B, canto=0.09); perfil("Parabrisas", c, [(-3.215, 1.62), (-3.02, 2.48), (-2.96, 2.48), (-3.15, 1.62)], 1.98, (0, 0, 0), cr(), canto=0.01)
    espejo(lambda s: (caja("Ventanilla", c, (0.02, 0.85, 0.75), (s * 1.13, -2.42, 2.05), cr()), caja("Faro", c, (0.34, 0.07, 0.18), (s * 0.82, -3.19, 1.05), faro(), canto=0.03), caja("Retrovisor", c, (0.10, 0.16, 0.42), (s * 1.32, -3.05, 2.1), N, canto=0.03), tubo("Soporte", c, [(s * 1.1, -3.0, 2.3), (s * 1.3, -3.05, 2.3)], 0.015, N), caja("Peldaño", c, (0.12, 0.55, 0.06), (s * 1.08, -2.4, 0.62), N), caja("Piloto", c, (0.30, 0.05, 0.12), (s * 0.85, 3.22, 0.95), piloto())))
    caja("Parrilla", c, (1.30, 0.05, 0.45), (0, -3.20, 1.15), N, canto=0.03); caja("Parachoques", c, (2.3, 0.16, 0.32), (0, -3.20, 0.70), N, canto=0.05); per = [(-1.35, 1.05), (2.95, 1.05), (3.25, 2.35), (-1.45, 2.35)]; W = 2.30
    espejo(lambda s: perfil("Costado", c, per, 0.06, (s * W / 2, 0, 0), A, canto=0.012)); caja("Fondo", c, (W, 4.3, 0.07), (0, 0.80, 1.06), A); caja("Frente", c, (W, 0.07, 1.45), (0, -1.40, 1.75), A); caja("Portón", c, (W, 0.07, 1.30), (0, 3.09, 1.70), A, (-13, 0, 0)); [caja("Costilla", c, (0.07, 0.09, 1.25), (s * (W / 2 + 0.05), y, 1.70), A) for s in (-1, 1) for y in (-0.9, 0.0, 0.9, 1.8, 2.6)]
    bulto("Carga", c, 1.0, (0, 0.8, 1.95), material("Tierra suelta", "#5d432e", 0.95, relieve=0.6, escala=14), np.random.default_rng(3), 0.10, (1.0, 1.95, 0.75)); [rueda(c, s * 0.98, y, 0.50, 0.30, B) for s in (-1, 1) for y in (-2.35, 1.35, 2.45)]


@objeto_de("moto", "vehiculos", "motocicleta", "scooter")
def moto(c):
    P, N, H = material("Pintura moto", "#1f4f8f", 0.25, capa=1.0), material("Plástico negro", "#1d1e20", 0.5), ac()
    for y in (-0.68, 0.66): torno("Neumático", c, [(0.24, -0.05), (0.29, -0.06), (0.315, 0), (0.29, 0.06), (0.24, 0.05)], (0, y, 0.315), go(), (0, 90, 0), 44); cilindro("Buje", c, 0.05, 0.14, (0, y, 0.315), H, (0, 90, 0)); hueco("Aro", c, 0.25, 0.02, 0.07, (0, y, 0.315), H, (0, 90, 0)); [tubo("Radio", c, [(0, y, 0.315), (0, y + 0.24 * np.cos(a), 0.315 + 0.24 * np.sin(a))], 0.007, H, 6) for a in np.linspace(0, 2 * np.pi, 9)[:-1]]
    espejo(lambda s: (tubo("Horquilla", c, [(s * 0.08, -0.68, 0.315), (s * 0.08, -0.40, 0.98)], 0.022, cro()), tubo("Basculante", c, [(s * 0.09, 0.66, 0.315), (s * 0.08, 0.15, 0.40)], 0.022, N), tubo("Amortiguador", c, [(s * 0.11, 0.55, 0.36), (s * 0.11, 0.42, 0.72)], 0.024, cro()), tubo("Manillar", c, [(0, -0.38, 1.0), (s * 0.16, -0.36, 1.05), (s * 0.36, -0.24, 1.03)], 0.012, H), tubo("Puño", c, [(s * 0.27, -0.29, 1.035), (s * 0.38, -0.23, 1.03)], 0.018, go()), tubo("Espejo", c, [(s * 0.24, -0.31, 1.04), (s * 0.30, -0.33, 1.22)], 0.006, N), cilindro("Luna", c, 0.05, 0.015, (s * 0.31, -0.33, 1.25), cro(), (90, 0, 0)), tubo("Estribo", c, [(s * 0.10, 0.12, 0.32), (s * 0.26, 0.12, 0.32)], 0.014, N)))
    perfil("Depósito", c, [(-0.36, 0.78), (-0.33, 0.95), (-0.10, 0.99), (0.10, 0.84), (0.06, 0.72)], 0.27, (0, 0, 0), P, canto=0.06); perfil("Asiento", c, [(0.04, 0.80), (0.10, 0.86), (0.42, 0.83), (0.78, 0.92), (0.80, 0.86), (0.45, 0.75), (0.08, 0.74)], 0.25, (0, 0, 0), go(), canto=0.03); caja("Motor", c, (0.28, 0.36, 0.30), (0, -0.05, 0.45), N, canto=0.03); [caja("Aleta", c, (0.30, 0.22, 0.012), (0, -0.10, 0.52 + i * 0.03), H, canto=0.002) for i in range(6)]; tubo("Escape", c, [(0.10, -0.22, 0.50), (0.14, -0.28, 0.32), (0.16, 0.10, 0.26), (0.17, 0.75, 0.40)], [0.02, 0.022, 0.03, 0.045], cro(), 16); cilindro("Faro", c, 0.09, 0.10, (0, -0.52, 0.92), faro(), (90, 0, 0)); torno("Guardabarros", c, [(0.33, -0.06), (0.345, 0), (0.33, 0.06)], (0, -0.68, 0.315), P, (0, 90, 0)); caja("Piloto", c, (0.12, 0.04, 0.05), (0, 0.84, 0.84), piloto(), canto=0.01)


@objeto_de("arbol", "naturaleza", "tree", "roble")
def arbol(c):
    a = np.random.default_rng(5); T = material("Corteza", "#5b4331", 0.92, relieve=0.8, escala=12); tubo("Tronco", c, [(0, 0, -0.1), (0.04, 0, 0.8), (-0.03, 0.03, 1.7), (0.04, 0, 2.6)], [0.24, 0.17, 0.14, 0.09], T, 16); H = [material(f"Follaje {i}", q, 0.8, relieve=1.0, escala=16) for i, q in enumerate(("#4f8138", "#5f9442", "#3f6f34"))]
    for i in range(6): g = i * 1.05; p = np.array([np.cos(g), np.sin(g)]) * a.uniform(0.6, 1.0); tubo("Rama", c, [(0, 0, 1.5 + i * 0.16), (*p * 0.55, 2.1 + i * 0.13), (*p, 2.55 + i * 0.1)], [0.07, 0.05, 0.03], T, 8); bulto("Copa", c, a.uniform(0.6, 0.85), (*p, 2.8 + a.uniform(0, 0.5)), H[i % 3], a, 0.16)
    bulto("Copa", c, 0.95, (0, 0, 3.4), H[1], a, 0.16)


@objeto_de("pino", "naturaleza", "abeto", "conifera")
def pino(c): a = np.random.default_rng(6); tubo("Tronco", c, [(0, 0, -0.1), (0, 0, 4.2)], [0.16, 0.03], material("Corteza", "#5b4331", 0.92, relieve=0.8, escala=12)); [bulto("Rama", c, 1.0, (0, 0, 1.2 + i * 0.62), material("Follaje pino", "#2f5a38", 0.85, relieve=1.0, escala=16), a, 0.14, (1.05 - i * 0.18, 1.05 - i * 0.18, 0.42)) for i in range(6)]


@objeto_de("roca", "naturaleza", "piedra", "rock")
def roca(c): a = np.random.default_rng(7); m = material("Roca", "#7d7a73", 0.88, relieve=0.7, escala=5, desgaste=0.3); [bulto("Roca", c, r, p, m, a, 0.10, (1.2, 1, 0.8), 5, 0.9) for r, p in ((0.55, (0, 0, 0.30)), (0.30, (0.65, -0.25, 0.16)), (0.18, (-0.55, -0.45, 0.10)))]


@objeto_de("monton_tierra", "naturaleza", "barro", "tierra", "escombro", "lodo")
def monton(c):
    a = np.random.default_rng(8); m = material("Tierra suelta", "#5d432e", 0.95, relieve=0.6, escala=14); bulto("Montón", c, 1.0, (0, 0, -0.05), m, a, 0.10, (0.85, 0.75, 0.48), 5)
    for _ in range(26): g, d = a.uniform(0, 6.3), a.uniform(0.6, 1.15); bulto("Terrón", c, a.uniform(0.025, 0.075), (d * np.cos(g) * 0.95, d * np.sin(g) * 0.85, 0.02), m, a, 0.15, sub=2)


@objeto_de("poste", "urbano", "farola", "poste de luz", "lampara")
def poste(c): N = material("Hierro farola", "#2b3236", 0.45, 0.7); torno("Base", c, [(0, 0), (0.14, 0), (0.14, 0.05), (0.09, 0.12), (0.075, 0.5), (0.05, 0.56), (0.05, 0.6)], (0, 0, 0), N); tubo("Fuste", c, [(0, 0, 0.5), (0, 0, 4.4), (0, -0.12, 4.75), (0, -0.45, 4.92), (0, -0.85, 4.92)], [0.05, 0.036, 0.034, 0.030, 0.028], N, 16); perfil("Cabezal", c, [(-1.35, 4.86), (-1.30, 4.94), (-0.80, 4.97), (-0.78, 4.86)], 0.22, (0, 0, 0), N, canto=0.02); caja("Lámpara", c, (0.17, 0.44, 0.02), (0, -1.08, 4.855), material("Luz de farola", "#ffdf9e", 0.3, luz=12.0), canto=0.004)


@objeto_de("senal", "urbano", "senal de trafico", "letrero", "cartel", "stop")
def senal(c): tubo("Poste", c, [(0, 0, 0), (0, 0, 2.55)], 0.027, ac()); torno("Placa", c, [(0, -0.008), (0.335, -0.008), (0.335, 0.008), (0, 0.008)], (0, -0.035, 2.25), material("Señal roja", "#b91d1d", 0.35), (90, 22.5, 0), 8); hueco("Orla", c, 0.325, 0.025, 0.004, (0, -0.045, 2.25), material("Reflectante blanco", "#eeeeea", 0.3), (90, 22.5, 0), 8); caja("Barra", c, (0.42, 0.006, 0.10), (0, -0.046, 2.25), material("Reflectante blanco", "#eeeeea", 0.3), canto=0.002)


@objeto_de("semaforo", "urbano", "semaforo de trafico", "luz de trafico", "traffic light")
def semaforo(c):
    """En rojo para los coches, así que en verde para quien cruza."""
    from comun import malla
    N, P, A = material("Hierro farola", "#2b3236", 0.45, 0.7), material("Plástico de semáforo", "#17181a", 0.42), material("Plástico amarillo", "#f0b616", 0.28, capa=0.6); torno("Base", c, [(0, 0), (0.17, 0), (0.17, 0.03), (0.10, 0.06), (0.085, 0.42), (0.062, 0.48), (0.062, 0.52)], (0, 0, 0), N); tubo("Fuste", c, [(0, 0, 0.5), (0, 0, 3.34)], 0.055, N, 20); torno("Remate", c, [(0.062, 0), (0.062, 0.02), (0.03, 0.05), (0, 0.055)], (0, 0, 3.34), N)
    def visera(z, r, y, largo):                            # un túnel abierto por abajo, más largo por arriba
        an = np.radians(np.linspace(-38, 218, 26)); q = [(r * np.cos(a), r * np.sin(a)) for a in an]; o = malla("Visera", [(x, y, z + v) for x, v in q] + [(x, y - largo * (0.45 + 0.55 * (np.sin(a) + 1) / 2), z + v) for (x, v), a in zip(q, an)], [(i, i + 1, i + 27, i + 26) for i in range(25)], c, mats=[P]); o.modifiers.new("Chapa", "SOLIDIFY").thickness = 0.005
    def foco(z, r, y, nombre, color, luz=0.0): torno("Lente", c, [(r, 0), (r * 0.8, 0.012), (r * 0.45, 0.021), (0, 0.025)], (0, y, z), material(nombre, color, 0.14, luz=luz, capa=1.0), (90, 0, 0), 36); hueco("Aro", c, r + 0.012, 0.014, 0.02, (0, y, z), P, (90, 0, 0), 36)
    caja("Cabeza", c, (0.31, 0.20, 0.96), (0, -0.19, 2.80), P, canto=0.03)
    for i, (n, q, l) in enumerate((("Rojo de semáforo", "#f5130a", 2.4), ("Ámbar apagado", "#4a2f08", 0.0), ("Verde apagado", "#0b3a22", 0.0))): foco(3.10 - 0.30 * i, 0.105, -0.292, n, q, l); visera(3.10 - 0.30 * i, 0.128, -0.285, 0.19)
    for z in (2.45, 3.15): caja("Abrazadera", c, (0.07, 0.16, 0.05), (0, -0.07, z), N, canto=0.006)
    caja("Peatones", c, (0.25, 0.15, 0.46), (0, -0.155, 1.98), P, canto=0.02); caja("Abrazadera", c, (0.06, 0.12, 0.05), (0, -0.05, 1.98), N, canto=0.006); G, R = material("Verde de semáforo", "#16c765", 0.25, luz=1.8), material("Rojo apagado", "#4a0f0b", 0.25)
    for z, m, d in ((2.09, R, 0.018), (1.87, G, 0.040)):      # el muñeco: quieto arriba, andando abajo
        cilindro("Muñeco", c, 0.016, 0.006, (0, -0.232, z + 0.066), m, (90, 0, 0), 18); caja("Muñeco", c, (0.036, 0.006, 0.062), (0, -0.232, z + 0.014), m, canto=0.002); [caja("Muñeco", c, (0.014, 0.006, 0.072), (s * d / 2, -0.232, z - 0.048), m, (0, s * -np.degrees(np.arctan(d / 0.12)), 0), 0.002) for s in (-1, 1)]; [caja("Muñeco", c, (0.011, 0.006, 0.054), (s * (0.018 + d / 3), -0.232, z + 0.016), m, (0, s * -(8 + 520 * (d - 0.018)), 0), 0.002) for s in (-1, 1)]; caja("Visera de peatones", c, (0.21, 0.10, 0.006), (0, -0.275, z + 0.10), P, (-12, 0, 0), 0.002)
    caja("Pulsador", c, (0.10, 0.07, 0.17), (0, -0.085, 1.08), A, canto=0.015); cilindro("Botón", c, 0.024, 0.02, (0, -0.125, 1.06), ac(), (90, 0, 0)); caja("Aviso", c, (0.07, 0.004, 0.035), (0, -0.121, 1.13), material("Reflectante blanco", "#eeeeea", 0.3), canto=0.001)


@objeto_de("banca", "urbano", "banco", "asiento", "bench")
def banca(c):
    N = material("Hierro farola", "#2b3236", 0.45, 0.7); [caja("Listón", c, (1.6, 0.085, 0.03), (0, -0.20 + i * 0.10, 0.45), ma(), canto=0.008) for i in range(5)]; [caja("Listón", c, (1.6, 0.03, 0.085), (0, 0.245 + i * 0.035, 0.58 + i * 0.11), ma(), (-17, 0, 0), 0.008) for i in range(3)]
    espejo(lambda s: (tubo("Pata", c, [(s * 0.62, -0.24, 0), (s * 0.62, -0.22, 0.42), (s * 0.62, 0.22, 0.42), (s * 0.62, 0.35, 0.90)], 0.022, N), tubo("Pata", c, [(s * 0.62, 0.20, 0.42), (s * 0.62, 0.30, 0)], 0.022, N), tubo("Brazo", c, [(s * 0.62, -0.23, 0.42), (s * 0.62, -0.20, 0.64), (s * 0.62, 0.27, 0.66)], 0.018, N)))


@objeto_de("mesa", "interior", "escritorio", "table")
def mesa(c): caja("Tablero", c, (1.5, 0.8, 0.04), (0, 0, 0.74), ma()); [caja("Pata", c, (0.06, 0.06, 0.72), (s * 0.68, t * 0.33, 0.36), ma()) for s in (-1, 1) for t in (-1, 1)]; espejo(lambda s: caja("Faldón", c, (1.3, 0.02, 0.09), (0, s * 0.33, 0.67), ma()))


@objeto_de("silla", "interior", "chair")
def silla(c): caja("Asiento", c, (0.44, 0.44, 0.04), (0, 0, 0.46), ma(), canto=0.015); [caja("Pata", c, (0.04, 0.04, 0.45), (s * 0.18, -0.18, 0.225), ma()) for s in (-1, 1)]; [caja("Montante", c, (0.04, 0.04, 0.95), (s * 0.18, 0.20, 0.475), ma()) for s in (-1, 1)]; [caja("Travesaño", c, (0.36, 0.02, 0.07), (0, 0.20, 0.66 + i * 0.12), ma(), canto=0.008) for i in range(3)]
