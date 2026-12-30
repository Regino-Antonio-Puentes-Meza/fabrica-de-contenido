"""El catálogo de objetos: cada función monta uno en la colección que le dan, con el suelo en z = 0, el centro en el origen y el
frente hacia -y. Metros reales. Las palabras sirven para que el orquestador lo encuentre aunque lo llame de otra manera."""
import numpy as np

from arboles import planta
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


# por dónde gira cada parte de la excavadora (y, z) tal como está en el catálogo, y las puntas del cazo; los gatos: de qué parte a qué parte van, sus dos extremos y lo gordos que son. El brazo va a `x` del centro
EXCAVA = dict(x=0.30, pluma=(-0.62, 0.95), balancin=(-2.55, 2.02), cazo=(-2.98, 0.86), dientes=(-3.33, 0.33), gatos=(("casa", "pluma", (-0.90, 0.80), (-1.42, 1.78), 0.06), ("pluma", "balancin", (-1.50, 2.52), (-2.40, 2.36), 0.05), ("balancin", "cazo", (-2.60, 1.85), (-3.10, 1.12), 0.04)))


@objeto_de("excavadora", "construccion", "retroexcavadora", "pala mecanica", "maquina", "miniexcavadora")
def excavadora(c): excavadora_por_partes(dict.fromkeys(("base", "casa", "pluma", "balancin", "cazo", "gatos"), c))


def excavadora_por_partes(de):
    """La excavadora, cada parte en su colección: `base`, lo que pisa; `casa`, lo que gira encima; la pluma, el balancín y el cazo; y los `gatos`. En cazo.py se mueven; en el catálogo van todas en la misma."""
    c = de["base"]; A, N, H = am(), ne(), ac()
    def oruga(s):
        r = 0.27; an = np.linspace(np.pi / 2, 3 * np.pi / 2, 12); per = [(-0.85 + r * np.cos(a), r + r * np.sin(a)) for a in an] + [(0.85 - r * np.cos(a), r - r * np.sin(a)) for a in an]; perfil("Oruga", c, per, 0.34, (s * 0.66, 0, 0), go(), canto=0.02); p = np.array(per + per[:1]); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        for u in np.arange(0, l[-1], 0.115): y, z = np.interp(u, l, p[:, 0]), np.interp(u, l, p[:, 1]); y2, z2 = np.interp((u + 0.02) % l[-1], l, p[:, 0]), np.interp((u + 0.02) % l[-1], l, p[:, 1]); caja("Teja", c, (0.38, 0.07, 0.035), (s * 0.66, y, z), N, (np.degrees(np.arctan2(z2 - z, y2 - y)), 0, 0), 0.006)
        for y in (-0.85, -0.42, 0, 0.42, 0.85): cilindro("Rodillo", c, 0.19 if abs(y) > 0.8 else 0.10, 0.40, (s * 0.66, y, 0.27 if abs(y) > 0.8 else 0.15), H, (0, 90, 0))
        caja("Bastidor", c, (0.22, 1.5, 0.20), (s * 0.60, 0, 0.32), N)
    espejo(oruga); caja("Travesaño", c, (1.1, 0.7, 0.18), (0, 0, 0.42), N); cilindro("Corona", c, 0.46, 0.14, (0, 0, 0.58), H, lados=48); perfil("Hoja", c, [(1.18, 0.10), (1.24, 0.10), (1.30, 0.28), (1.24, 0.48), (1.18, 0.48), (1.23, 0.28)], 1.66, (0, 0, 0), A, canto=0.008); espejo(lambda s: caja("Brazo de la hoja", c, (0.08, 0.60, 0.10), (s * 0.40, 0.95, 0.30), N))
    c = de["casa"]; perfil("Cuerpo", c, [(-0.75, 0.66), (0.95, 0.66), (1.12, 0.80), (1.12, 1.22), (0.95, 1.38), (0.15, 1.38), (0.10, 0.92), (-0.75, 0.92)], 1.42, (0, 0, 0), A, canto=0.05); caja("Rejilla", c, (0.02, 0.55, 0.30), (0.715, 0.62, 1.08), N)
    for i in range(6): caja("Lama", c, (0.03, 0.52, 0.02), (0.722, 0.62, 0.96 + i * 0.05), A, (0, 25, 0), 0.003)
    caja("Contrapeso", c, (1.44, 0.24, 0.42), (0, 1.10, 0.95), N, canto=0.06); tubo("Escape", c, [(0.45, 0.72, 1.35), (0.45, 0.72, 1.70), (0.45, 0.80, 1.80)], 0.035, H); caja("Franja", c, (1.46, 0.02, 0.10), (0, 1.225, 1.0), material("Reflectante", "#e8432a", 0.3), canto=0.002)
    x0 = -0.36                                              # la cabina, a la izquierda del conductor
    for x in (-0.34, 0.34):
        for y in (-0.42, 0.42): caja("Montante", c, (0.055, 0.055, 1.12), (x0 + x, -0.28 + y, 1.46), A if y > 0 else N, canto=0.012)
    caja("Techo", c, (0.80, 1.0, 0.07), (x0, -0.28, 2.04), A, canto=0.03); caja("Piso", c, (0.74, 0.92, 0.06), (x0, -0.28, 0.92), N)
    for t, s in (((0.60, 0.012, 1.0), (x0, -0.70, 1.48)), ((0.60, 0.012, 0.8), (x0, 0.14, 1.58)), ((0.012, 0.78, 0.98), (x0 - 0.35, -0.28, 1.48)), ((0.012, 0.78, 0.98), (x0 + 0.35, -0.28, 1.48))): caja("Luna", c, t, s, cr(), canto=0.002)
    caja("Asiento", c, (0.42, 0.40, 0.10), (x0, -0.15, 1.20), go(), canto=0.04); caja("Respaldo", c, (0.40, 0.09, 0.52), (x0, 0.06, 1.50), go(), (-8, 0, 0), 0.04); espejo(lambda s: caja("Foco", c, (0.14, 0.06, 0.09), (x0 + s * 0.26, -0.80, 2.02), faro(), canto=0.015)); cilindro("Rotativo", c, 0.06, 0.12, (x0, 0.05, 2.13), material("Ámbar", "#ff8a12", 0.2, luz=5.0))
    x1 = EXCAVA["x"]; P0, P1, P2, P3 = np.array(EXCAVA["pluma"]), np.array([-1.55, 2.28]), np.array(EXCAVA["balancin"]), np.array(EXCAVA["cazo"])      # pluma, codo, balancín y cazo (y, z)
    def viga(n, c, a, b, g0, g1, an, m):
        d = (b - a) / np.linalg.norm(b - a); q = np.array([-d[1], d[0]]); perfil(n, c, [a - d * 0.08 - q * g0, a + (b - a) * 0.5 - q * max(g0, g1) * 1.1, b + d * 0.08 - q * g1, b + d * 0.08 + q * g1, a + (b - a) * 0.5 + q * max(g0, g1) * 1.1, a - d * 0.08 + q * g0], an, (x1, 0, 0), m, canto=0.02)
    viga("Pluma 1", de["pluma"], P0, P1, 0.15, 0.13, 0.22, A); viga("Pluma 2", de["pluma"], P1, P2, 0.13, 0.10, 0.22, A); viga("Balancín", de["balancin"], P2 + (0.10, 0.28), P3, 0.12, 0.07, 0.17, A)
    for p, q in ((P0, "casa"), (P1, "pluma"), (P2, "pluma"), (P3, "balancin")): cilindro("Bulón", de[q], 0.055, 0.34, (x1, *p), H, (0, 90, 0))
    for i, (_, _, a, b, r) in enumerate(EXCAVA["gatos"]): a, b = np.array(a), np.array(b); m = a + (b - a) * 0.58; tubo(f"Cilindro {i}", de["gatos"], [(x1, *a), (x1, *m)], r, N, 16); tubo(f"Vástago {i}", de["gatos"], [(x1, *(a + (b - a) * (0.58 if de["gatos"] is de["casa"] else 0.12))), (x1, *b)], r * 0.55, cro(), 16)      # suelto, el vástago es más largo: va por dentro del cilindro y sale cuando hace falta
    c = de["pluma"]; tubo("Latiguillo", c, [(x1 + 0.13, -0.7, 1.1), (x1 + 0.14, -1.3, 2.05), (x1 + 0.14, -1.7, 2.45), (x1 + 0.13, -2.4, 2.2)], 0.016, go())
    c = de["cazo"]; an = np.linspace(-0.35, 2.55, 14); per = [(-2.98 + 0.36 * np.cos(a) - 0.03, 0.55 - 0.40 * np.sin(a)) for a in an]; f = [(y + (-2.98 - y) * 0.10, z + (0.60 - z) * 0.10) for y, z in per[::-1]]; perfil("Cazo", c, per + f, 0.52, (x1, 0, 0), N, canto=0.006); espejo(lambda s: perfil("Costado del cazo", c, per, 0.025, (x1 + s * 0.26, 0, 0), N, canto=0.005)); caja("Oreja", c, (0.12, 0.10, 0.30), (x1, -2.96, 0.76), N)
    for i in range(5): perfil("Diente", c, [(0, 0.03), (-0.13, 0.0), (0, -0.03)], 0.05, (x1 - 0.21 + i * 0.105, per[-1][0] - 0.01, per[-1][1]), H, (28, 0, 0), 0.004)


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
def carretilla(c): carretilla_vacia(c); bulto("Tierra", c, 0.25, (0, 0.02, 0.54), material("Tierra suelta", "#5d432e", 0.95, relieve=0.6, escala=14), np.random.default_rng(1), 0.10, (0.95, 1.35, 0.55))


@objeto_de("carretilla_vacia", "construccion", "carretilla sin carga")
def carretilla_vacia(c):
    V, N = material("Verde máquina", "#2f6b46", 0.45, desgaste=0.5, capa=0.2), ne(); per = [(-0.42, 0.62), (-0.24, 0.32), (0.26, 0.32), (0.46, 0.60)]; perfil("Cuba", c, per + [(y * 0.95, z + 0.02) for y, z in per[::-1]], 0.56, (0, 0, 0), V, canto=0.01); espejo(lambda s: (perfil("Costado", c, per, 0.012, (s * 0.28, 0, 0), V, canto=0.003), tubo("Vara", c, [(s * 0.10, -0.62, 0.22), (s * 0.22, 0.0, 0.30), (s * 0.29, 0.85, 0.62)], 0.017, N), tubo("Pata", c, [(s * 0.24, 0.10, 0.31), (s * 0.24, 0.22, 0.02), (s * 0.24, 0.40, 0.02), (s * 0.27, 0.55, 0.50)], 0.014, N), tubo("Puño", c, [(s * 0.285, 0.75, 0.585), (s * 0.29, 0.88, 0.632)], 0.022, go())))
    torno("Rueda", c, [(0.10, -0.04), (0.17, -0.045), (0.20, 0), (0.17, 0.045), (0.10, 0.04)], (0, -0.62, 0.20), go(), (0, 90, 0)); cilindro("Buje", c, 0.10, 0.05, (0, -0.62, 0.20), V, (0, 90, 0))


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
def arbol(c): planta(c, "roble", 5.0, 5)                       # con sus ramas y sus hojas (arboles.py): nada de bolas verdes


@objeto_de("pino", "naturaleza", "abeto", "conifera")
def pino(c): planta(c, "abeto", 5.5, 6)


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


@objeto_de("taburete", "interior", "banqueta", "butaco", "banquillo", "stool")
def taburete(c):
    torno("Asiento", c, [(0, -0.020), (0.160, -0.020), (0.175, -0.008), (0.174, 0.010), (0.130, 0.018), (0, 0.015)], (0, 0, 0.442), ma()); g = np.radians([45, 135, 225, 315]); [tubo("Pata", c, [(0.105 * np.cos(a), 0.105 * np.sin(a), 0.430), (0.165 * np.cos(a), 0.165 * np.sin(a), 0)], 0.017, ma()) for a in g]
    [tubo("Travesaño", c, [(0.142 * np.cos(a), 0.142 * np.sin(a), 0.165), (0.142 * np.cos(b), 0.142 * np.sin(b), 0.165)], 0.010, ma()) for a, b in zip(g, np.roll(g, -1))]


@objeto_de("tronco", "naturaleza", "tronco caido", "log")
def tronco(c):
    a = np.random.default_rng(11); u = np.linspace(-0.92, 0.92, 15); r = 0.192 + 0.008 * np.sin(5.1 * u) - 0.012 * u; y = 0.022 * np.sin(2.3 * u); C, M = material("Corteza de tronco", "#6b5138", 0.95, relieve=1.0, escala=26, desgaste=0.4), material("Madera cortada", "#c39a63", 0.8, relieve=0.25, escala=34)      # tumbado a lo largo de x, para sentarse
    tubo("Tronco", c, [(x, v, q) for x, v, q in zip(u, y, r)], list(r), C, 24); [cilindro("Corte", c, r[i] * 0.93, 0.012, (u[i] + s * 0.004, y[i], r[i]), M, (0, 90, 0)) for i, s in ((0, -1), (-1, 1))]
    for x, g, l in ((0.42, 62, 0.13), (-0.55, 118, 0.09)): k = int(np.abs(u - x).argmin()); d = np.array([0.25, np.cos(np.radians(g)), np.sin(np.radians(g))]); b = np.array([x, y[k], r[k]]); tubo("Muñón", c, [b + d * 0.10, b + d * (r[k] + l * a.uniform(0.35, 0.55))], [0.045, 0.034], C, 10)


# ---- lo que se coge: con las medidas justas de agarres.COSAS, que es donde dice por dónde va cada mano
yute = lambda: material("Yute", "#a98a5c", 0.95, relieve=0.5, escala=60); cue = lambda: material("Cuero", "#6d3f22", 0.5, relieve=0.18, escala=24, desgaste=0.35, capa=0.15); lat = lambda: material("Latón", "#b08a3c", 0.3, 1.0, 0.4)


def _hojas(n, col, sitios, hacia, largo, ancho, mat, az):
    """Muchas hojas en una sola malla: dobladas por el nervio, cada una en su sitio (N, 3) y saliendo hacia donde le toca."""
    from comun import malla
    vs, fs = [], []; q = np.array([(0, 0, 0), (0.5, 0.42, 0.05), (0, 0.45, -0.02), (-0.5, 0.42, 0.05), (0, 1, -0.10)])
    for p, d in zip(np.asarray(sitios, float), np.asarray(hacia, float)):
        d = d / max(1e-6, np.linalg.norm(d)); u = np.cross(d, az.normal(0, 1, 3)); u /= np.linalg.norm(u); w = np.cross(u, d); e = az.uniform(0.75, 1.2); i = len(vs); vs += [p + e * (u * a * ancho + d * b * largo + w * c * largo) for a, b, c in q]; fs += [(i, i + 1, i + 2), (i, i + 2, i + 3), (i + 1, i + 4, i + 2), (i + 2, i + 4, i + 3)]
    return malla(n, vs, fs, col, mats=[mat])


@objeto_de("caja_carton", "interior", "caja de carton", "paquete", "carton")
def caja_carton(c):
    M, T, B = material("Cartón", "#a9824f", 0.88, relieve=0.10, escala=40, desgaste=0.12), material("Cinta de embalar", "#b99a63", 0.25, capa=0.5), material("Papel", "#ece9e0", 0.75); caja("Caja", c, (0.42, 0.32, 0.294), (0, 0, 0.147), M, canto=0.004)
    [caja("Solapa", c, (0.419, 0.158, 0.004), (0, s * 0.0805, 0.2975), M, canto=0.001) for s in (-1, 1)]
    caja("Cinta", c, (0.421, 0.050, 0.0008), (0, 0, 0.3002), T, canto=0.0); espejo(lambda s: caja("Cinta", c, (0.0008, 0.050, 0.075), (s * 0.2107, 0, 0.2625), T, canto=0.0)); caja("Etiqueta", c, (0.105, 0.0006, 0.070), (0.10, -0.1604, 0.19), B, canto=0.0); [caja("Letra", c, (w, 0.0004, 0.005), (0.10 - 0.045 + w / 2, -0.1609, 0.208 - i * 0.013), ne(), canto=0.0) for i, w in enumerate((0.07, 0.05, 0.085))]
    for x in (-0.135, -0.095): caja("Flecha", c, (0.006, 0.0004, 0.034), (x, -0.1604, 0.190), ne(), canto=0.0); [caja("Flecha", c, (0.005, 0.0004, 0.018), (x + s * 0.0055, -0.1604, 0.2015), ne(), (0, s * -42, 0), 0.0) for s in (-1, 1)]


@objeto_de("cofre", "interior", "baul", "arca", "arcon", "tesoro")
def cofre(c):
    M, H = material("Madera de cofre", "#6b4426", 0.6, relieve=0.25, escala=10, desgaste=0.35), material("Hierro forjado", "#3a3835", 0.5, 0.9, 0.7); [caja("Tabla", c, (0.60, 0.37, 0.062), (0, 0, 0.034 + i * 0.064), M, canto=0.005) for i in range(4)]
    an = np.linspace(0, np.pi, 11); per = [(-0.187 * np.cos(a), 0.262 + 0.135 * np.sin(a)) for a in an]; perfil("Tapa", c, per, 0.602, (0, 0, 0), M, canto=0.004)
    for x in (-0.24, 0.0, 0.24): perfil("Fleje", c, [(-0.191 * np.cos(a), 0.262 + 0.139 * np.sin(a)) for a in an] + [(0.187 * np.cos(a), 0.262 + 0.135 * np.sin(a)) for a in an], 0.040, (x, 0, 0), H, canto=0.001); [caja("Fleje", c, (0.040, 0.004, 0.250), (x, s * 0.187, 0.130), H, canto=0.001) for s in (-1, 1)]; [cilindro("Clavo", c, 0.006, 0.005, (x, s * 0.190, z), H, (90, 0, 0), 12) for s in (-1, 1) for z in (0.03, 0.13, 0.23)]
    [caja("Cantonera", c, (0.030, 0.030, 0.256), (s * 0.292, t * 0.177, 0.130), H, canto=0.003) for s in (-1, 1) for t in (-1, 1)]; caja("Cerradura", c, (0.085, 0.010, 0.095), (0, -0.194, 0.245), lat(), canto=0.004); cilindro("Ojo", c, 0.007, 0.012, (0, -0.199, 0.228), ne(), (90, 0, 0), 14)
    espejo(lambda s: (tubo("Asa", c, [(s * 0.303, -0.062, 0.235), (s * 0.330, -0.060, 0.235), (s * 0.345, -0.048, 0.235), (s * 0.345, 0, 0.235), (s * 0.345, 0.048, 0.235), (s * 0.330, 0.060, 0.235), (s * 0.303, 0.062, 0.235)], 0.011, H, 14), [caja("Placa", c, (0.008, 0.045, 0.045), (s * 0.303, t * 0.062, 0.235), H, canto=0.003) for t in (-1, 1)]))


zinc = lambda: material("Zinc", "#9da4a7", 0.36, 0.95, 0.45)


@objeto_de("cubo", "interior", "balde", "cubeta", "tobo")
def cubo(c):
    # sin el asa, que gira en las orejas y va aparte (cubo_asa); por dentro, agarres.COSAS["cubo"]["dentro"]
    Z = zinc(); torno("Cubo", c, [(0, 0.029), (0.116, 0.029), (0.1195, 0.034), (0.1415, 0.256), (0.1425, 0.263), (0.1465, 0.268), (0.1500, 0.264), (0.1490, 0.258), (0.1450, 0.255), (0.1395, 0.205), (0.1410, 0.200), (0.1390, 0.194), (0.1300, 0.100), (0.1315, 0.095), (0.1290, 0.089), (0.1215, 0.012), (0.1220, 0.001), (0.1170, 0.0), (0.1160, 0.012), (0, 0.014)], (0, 0, 0), Z, lados=56)
    espejo(lambda s: (caja("Oreja", c, (0.006, 0.034, 0.046), (s * 0.1475, 0, 0.243), Z, canto=0.004), cilindro("Remache", c, 0.0065, 0.012, (s * 0.1500, 0, 0.250), ac(), (0, 90, 0), 14)))


@objeto_de("cubo_asa", "interior", "asa de cubo")
def cubo_asa(c):
    # el asa, puesta de pie: su sitio, el del cubo; gira alrededor de las orejas (x, a 0.25 de alto)
    an = np.linspace(0, np.pi, 25); q = [(0.1535 * np.cos(a), 0, 0.250 + 0.154 * np.sin(a) ** 0.72) for a in an]; tubo("Alambre", c, q, 0.0032, ac(), 10); espejo(lambda s: tubo("Gancho", c, [(s * 0.1535, 0, 0.250), (s * 0.1535, 0.008, 0.243), (s * 0.1535, 0.002, 0.236)], 0.0032, ac(), 8)); tubo("Empuñadura", c, [(-0.052, 0, 0.4035), (-0.044, 0, 0.404), (0, 0, 0.4045), (0.044, 0, 0.404), (0.052, 0, 0.4035)], [0.0085, 0.0115, 0.0120, 0.0115, 0.0085], ma(), 18)


@objeto_de("cesta", "interior", "canasta", "canasto", "cesto")
def cesta(c):
    M = material("Mimbre", "#a5743f", 0.7, relieve=0.3, escala=50, desgaste=0.25); a = np.linspace(0, 2 * np.pi, 49)[:-1]; an = lambda z: 0.80 + 0.20 * (z / 0.22) ** 0.7; ovalo = lambda z, f, d=0.0: [((0.211 * an(z) + d) * np.cos(b), (0.151 * an(z) + d) * np.sin(b), z + 0.0022 * np.sin(24 * b + f)) for b in a]
    for i in range(17): z = 0.010 + i * 0.0125; tubo("Mimbre", c, [(x + 0.0035 * np.cos(b) * (1 if (j + i) % 2 else -1), y + 0.0035 * np.sin(b) * (1 if (j + i) % 2 else -1), h) for j, (b, (x, y, h)) in enumerate(zip(a, ovalo(z, i * np.pi)))], 0.0066, M, 8, cierra=True)
    for b in a[::2]: tubo("Vara", c, [(0.211 * an(z) * np.cos(b), 0.151 * an(z) * np.sin(b), z) for z in (0.004, 0.08, 0.15, 0.222)], 0.0042, M, 6)
    for f in (0, 1, 2): tubo("Borde", c, [(0.2135 * np.cos(b) + 0.006 * np.cos(b) * np.cos(9 * b + f * 2.09), 0.1535 * np.sin(b) + 0.006 * np.sin(b) * np.cos(9 * b + f * 2.09), 0.223 + 0.006 * np.sin(9 * b + f * 2.09)) for b in np.linspace(0, 2 * np.pi, 109)[:-1]], 0.0058, M, 8, cierra=True)
    torno("Fondo", c, [(0, 0.004), (0.165, 0.004), (0.168, 0.010), (0, 0.010)], (0, 0, 0), M).scale = (1.02, 0.73, 1); g = np.linspace(0.0, np.pi, 41)
    for f in (0, 1, 2): tubo("Asa", c, [((0.211 + 0.0055 * np.cos(10 * b + f * 2.09)) * np.cos(b), 0.0055 * np.sin(10 * b + f * 2.09), 0.205 + (0.203 + 0.0055 * np.cos(10 * b + f * 2.09)) * np.sin(b) ** 0.85) for b in g], 0.0065, M, 8)


@objeto_de("maleta", "interior", "valija", "maletin", "equipaje")
def maleta(c):
    P, S = cue(), material("Cuero oscuro", "#3a2114", 0.45, relieve=0.15, escala=24, desgaste=0.3, capa=0.2); caja("Cuerpo", c, (0.61, 0.185, 0.425), (0, 0, 0.2225), P, canto=0.028).modifiers["Canto"].segments = 4; caja("Junta", c, (0.614, 0.008, 0.429), (0, 0.012, 0.2225), lat(), canto=0.003)
    [caja("Correa", c, (0.038, 0.194, 0.434), (x, 0, 0.2225), S, canto=0.030) for x in (-0.185, 0.185)]; [(caja("Hebilla", c, (0.050, 0.006, 0.036), (x, -0.099, 0.345), lat(), canto=0.003), caja("Hueco", c, (0.030, 0.007, 0.018), (x, -0.0995, 0.345), S, canto=0.002)) for x in (-0.185, 0.185)]
    [bulto("Cantonera", c, 0.040, (s * 0.284, t * 0.072, z), S, np.random.default_rng(2), 0.0, (0.72, 0.66, 0.72), 3) for s in (-1, 1) for t in (-1, 1) for z in (0.033, 0.412)]; [caja("Cierre", c, (0.045, 0.010, 0.030), (x, -0.094, 0.418), lat(), canto=0.004) for x in (-0.09, 0.09)]
    tubo("Asa", c, [(-0.078, 0, 0.436), (-0.076, 0, 0.462), (-0.060, 0, 0.482), (-0.035, 0, 0.487), (0.035, 0, 0.487), (0.060, 0, 0.482), (0.076, 0, 0.462), (0.078, 0, 0.436)], [0.007, 0.008, 0.0105, 0.012, 0.012, 0.0105, 0.008, 0.007], S, 14); espejo(lambda s: caja("Anilla", c, (0.030, 0.030, 0.008), (s * 0.078, 0, 0.438), lat(), canto=0.003)); [cilindro("Pata", c, 0.010, 0.012, (s * 0.24, t * 0.06, 0.006), lat(), lados=14) for s in (-1, 1) for t in (-1, 1)]


@objeto_de("saco", "construccion", "costal", "saco de cemento", "saco de harina", "talego")
def saco(c):
    from comun import malla
    a = np.random.default_rng(12); U, V = 72, 40; u = np.linspace(-1, 1, U); v = np.linspace(0, 2 * np.pi, V, endpoint=False); vs, fs = [], []; oz = a.normal(0, 1, (9, 3)); fa = a.uniform(0, 6.3, 9)
    for x in u:                                               # una almohada: redonda por el medio, plana en las costuras de los extremos
        g = (1 - abs(x) ** 3.2) ** 0.55; an = 0.176 * (0.86 + 0.14 * g) if abs(x) > 0.93 else 0.180 * (0.80 + 0.20 * g)
        for b in v:
            y, z = np.sign(np.cos(b)) * abs(np.cos(b)) ** 0.85, np.sign(np.sin(b)) * abs(np.sin(b)) ** 0.9; ar = sum(np.sin(x * 9 * oz[i, 0] + 3.2 * y * oz[i, 1] + 2.2 * z * oz[i, 2] + fa[i]) for i in range(9)) / 9; radial = np.sin(11 * b + 2 * x) * 0.0035 * abs(x) ** 3; vs.append((0.300 * x + 0.008 * np.sign(x) * (abs(x) > 0.985), y * (an + 0.006 * ar), 0.090 + z * (0.0040 + 0.086 * g + 0.007 * ar * g) + radial * g))
    fs = [(i * V + j, i * V + (j + 1) % V, (i + 1) * V + (j + 1) % V, (i + 1) * V + j) for i in range(U - 1) for j in range(V)] + [tuple(range(V))[::-1], tuple((U - 1) * V + j for j in range(V))]; malla("Saco", vs, fs, c, mats=[yute()])
    for s in (-1, 1): [tubo("Puntada", c, [(s * 0.291, y, 0.0965), (s * 0.296, y + 0.010, 0.0975), (s * 0.291, y + 0.020, 0.0965)], 0.0013, material("Hilo", "#e4dcc6", 0.8), 6) for y in np.arange(-0.145, 0.135, 0.024)]


@objeto_de("tablon", "construccion", "tabla", "viga de madera", "madero")
def tablon(c):
    M = material("Madera de pino", "#b98d57", 0.68, relieve=0.22, escala=9, desgaste=0.25); caja("Tablón", c, (2.40, 0.20, 0.045), (0, 0, 0.0225), M, canto=0.004); a = np.random.default_rng(4)
    for _ in range(9): x, y = a.uniform(-1.1, 1.1), a.uniform(-0.075, 0.075); o = cilindro("Nudo", c, a.uniform(0.006, 0.014), 0.0012, (x, y, 0.0451), material("Nudo", "#6e4522", 0.7), lados=18); o.scale = (a.uniform(1.2, 2.0), 1, 1)


@objeto_de("arbolito", "naturaleza", "planton", "arbol joven", "olivo", "arbusto")
def arbolito(c):
    a = np.random.default_rng(21); T, R = material("Corteza joven", "#75644b", 0.85, relieve=0.5, escala=30), material("Raíz", "#8a6d49", 0.85, relieve=0.3, escala=30); bulto("Cepellón", c, 0.140, (0, 0, 0.150), material("Tierra del cepellón", "#3f2b1c", 0.95, relieve=0.7, escala=22), a, 0.07, (1.0, 1.0, 1.05), 5)
    for i in range(34):                                       # las raíces, que asoman y se enroscan en la tierra
        g, h = a.uniform(0, 6.3), a.uniform(0.02, 0.24); s = a.choice([-1, 1]); q = []
        for t in np.linspace(0, 1, 7): b, z = g + s * t * a.uniform(0.7, 0.9), h - 0.10 * t * (h > 0.10) + 0.012 * np.sin(5 * t + i); r = np.sqrt(max(0.0, 1 - ((z - 0.15) / 0.15) ** 2)) * 0.140 + 0.001 + 0.022 * t ** 3; q.append((r * np.cos(b), r * np.sin(b), z))
        tubo("Raíz", c, q, np.linspace(a.uniform(0.0028, 0.0045), 0.0009, 7), R, 7)
    tr = [(0, 0, 0.26), (0.004, 0.002, 0.45), (-0.004, 0.003, 0.70), (0.006, -0.002, 0.95), (0.0, 0.004, 1.18), (0.004, 0, 1.36)]; tubo("Tronco", c, tr, [0.0165, 0.0135, 0.0125, 0.0105, 0.0075, 0.0035], T, 14); S, D = [], []
    for i in range(34):
        z = 0.74 + 0.60 * (i / 33) ** 0.9; g = i * 2.4 + a.uniform(-0.3, 0.3); L = (0.33 - 0.19 * ((z - 0.74) / 0.60)) * a.uniform(0.75, 1.05); d = np.array([np.cos(g), np.sin(g), 0.55 + 0.6 * (z - 0.74)]); d /= np.linalg.norm(d); p0 = np.array([0.0, 0.0, z]); pts = [p0 + d * L * t + np.array([0, 0, -0.06 * t * t]) + a.normal(0, 0.006, 3) * (t > 0) for t in (0, 0.35, 0.7, 1.0)]; tubo("Rama", c, pts, [0.0050, 0.0036, 0.0024, 0.0010], T, 7)
        for t in np.linspace(0.12, 1.0, 44): k = min(2, int(t * 3)); f = t * 3 - k; p = pts[k] * (1 - f) + pts[k + 1] * f; w = np.cross(d, a.normal(0, 1, 3)); w /= np.linalg.norm(w); S.append(p); D.append(d * 0.6 + w * 0.8 + [0, 0, 0.15])
    n = len(S); m = [material("Hoja de olivo", "#6f8159", 0.55, relieve=0.1), material("Hoja de olivo clara", "#93a080", 0.6)]; q = a.uniform(size=n) < 0.7; S, D = np.array(S), np.array(D); _hojas("Hojas", c, S[q], D[q], 0.058, 0.0125, m[0], a); _hojas("Hojas claras", c, S[~q], D[~q], 0.055, 0.0120, m[1], a)


def vidrio(nombre, color="#ffffff", rugosidad=0.03):
    m = material(nombre, color, rugosidad); e = m.node_tree.nodes["Principled BSDF"].inputs; e["Transmission Weight"].default_value = 1.0; e["IOR"].default_value = 1.45; return m


@objeto_de("botella", "interior", "botella de agua", "garrafa", "cantimplora")
def botella(c):
    torno("Botella", c, [(0, 0.004), (0.030, 0.003), (0.0355, 0.008), (0.037, 0.016), (0.037, 0.160), (0.0345, 0.178), (0.024, 0.204), (0.0150, 0.222), (0.0135, 0.232), (0.0135, 0.262), (0.0155, 0.264), (0.0155, 0.270), (0.0110, 0.270), (0.0105, 0.232), (0.0125, 0.220), (0.0220, 0.202), (0.0320, 0.177), (0.0345, 0.160), (0.0345, 0.016), (0.030, 0.010), (0, 0.010)], (0, 0, 0), vidrio("Vidrio verde claro", "#cfe6d8"), lados=48)
    torno("Agua", c, [(0, 0.0105), (0.030, 0.0105), (0.0343, 0.0165), (0.0343, 0.152), (0, 0.152)], (0, 0, 0), vidrio("Agua embotellada", "#e8f4f6", 0.0), lados=48); torno("Etiqueta", c, [(0.0372, 0.060), (0.0374, 0.061), (0.0374, 0.124), (0.0372, 0.125)], (0, 0, 0), material("Etiqueta azul", "#2f6fa8", 0.55), lados=48)


@objeto_de("vaso", "interior", "taza", "copa", "tazon")
def vaso(c): torno("Vaso", c, [(0, 0.0), (0.0290, 0.0), (0.0310, 0.003), (0.0372, 0.106), (0.0365, 0.110), (0.0350, 0.108), (0.0292, 0.010), (0, 0.008)], (0, 0, 0), material("Loza", "#e9e2d3", 0.25, capa=0.6), lados=48); torno("Café", c, [(0, 0.088), (0.0338, 0.088)], (0, 0, 0), material("Café", "#2b170c", 0.08, capa=0.6), lados=48); torno("Franja", c, [(0.0362, 0.084), (0.0366, 0.084), (0.0371, 0.093), (0.0367, 0.093)], (0, 0, 0), material("Franja azul", "#33567a", 0.3, capa=0.5), lados=48)


@objeto_de("bandeja", "interior", "charola", "fuente de servir")
def bandeja(c):
    M = material("Acero pulido", "#c4c8ca", 0.16, 1.0, 0.15); caja("Fondo", c, (0.375, 0.275, 0.004), (0, 0, 0.002), M, canto=0.001); an = np.linspace(0, 2 * np.pi, 65)[:-1]; r = lambda b, x, y: (x * np.sign(np.cos(b)) * abs(np.cos(b)) ** 0.30, y * np.sign(np.sin(b)) * abs(np.sin(b)) ** 0.30)
    from comun import malla
    pas = [(0.186, 0.136, 0.004), (0.194, 0.144, 0.022), (0.200, 0.150, 0.028), (0.199, 0.149, 0.030), (0.192, 0.142, 0.024), (0.184, 0.134, 0.005)]; malla("Borde", [(*r(b, x, y), z) for x, y, z in pas for b in an], [(i * 64 + j, i * 64 + (j + 1) % 64, (i + 1) * 64 + (j + 1) % 64, (i + 1) * 64 + j) for i in range(5) for j in range(64)], c, mats=[M])


@objeto_de("pelota", "interior", "balon", "balon de futbol")
def pelota(c):
    from comun import malla
    f = (1 + 5 ** 0.5) / 2; I = np.array([(0, a, b * f) for a in (-1, 1) for b in (-1, 1)] + [(a, b * f, 0) for a in (-1, 1) for b in (-1, 1)] + [(b * f, 0, a) for a in (-1, 1) for b in (-1, 1)]) / np.sqrt(1 + f * f); g = [(i, j, k) for i in range(12) for j in range(i) for k in range(j) if min(I[i] @ I[j], I[j] @ I[k], I[i] @ I[k]) > 0.4]; X = np.array([I[list(t)].sum(0) for t in g]); X /= np.linalg.norm(X, axis=1, keepdims=True)
    A, L = 100, 168; h = np.linspace(-np.pi / 2, np.pi / 2, A + 1)[1:-1]; g = np.linspace(0, 2 * np.pi, L, endpoint=False); v = np.array([(0, 0, -1.0)] + [(np.cos(x) * np.cos(y), np.cos(x) * np.sin(y), np.sin(x)) for x in h for y in g] + [(0, 0, 1.0)]); m = lambda i, j: 1 + i * L + j % L; fs = [(m(i, j), m(i, j + 1), m(i + 1, j + 1), m(i + 1, j)) for i in range(A - 2) for j in range(L)] + [(0, m(0, j + 1), m(0, j)) for j in range(L)] + [(len(v) - 1, m(A - 2, j), m(A - 2, j + 1)) for j in range(L)]; t = np.concatenate([v @ I.T / 2.32744, v @ X.T / 2.26728], 1); o = np.sort(t, 1); junta = (o[:, -1] - o[:, -2]) * 2.3      # un icosaedro truncado: cada punto, de la cara que antes toca
    z = np.clip(junta / 0.045, 0, 1); r = 0.110 * (0.972 + 0.028 * z * z * (3 - 2 * z)); ob = malla("Balón", v * r[:, None] + [0, 0, 0.110], fs, c, mats=[material("Cuero blanco", "#ecebe6", 0.42, relieve=0.12, escala=50, capa=0.3), material("Cuero negro", "#1a1a1c", 0.42, relieve=0.12, escala=50, capa=0.3)]); ce = np.array([v[list(q)].mean(0) for q in fs]); m = (np.concatenate([ce @ I.T / 2.32744, ce @ X.T / 2.26728], 1).argmax(1) < 12).astype(int); ob.data.polygons.foreach_set("material_index", m)


@objeto_de("pedrusco", "naturaleza", "piedra suelta", "guijarro", "canto rodado", "ladrillo")
def pedrusco(c): bulto("Piedra", c, 1.0, (0, 0, 0.078), material("Piedra suelta", "#85817a", 0.85, relieve=0.6, escala=14, desgaste=0.25), np.random.default_rng(31), 0.055, (0.128, 0.103, 0.079), 5, 0.55)


@objeto_de("flor", "naturaleza", "rosa", "margarita", "amapola")
def flor(c):
    a = np.random.default_rng(17); V, P = material("Tallo", "#4d7a36", 0.6, relieve=0.1), material("Pétalo rojo", "#b3142a", 0.55, relieve=0.08, escala=30); tubo("Tallo", c, [(0, 0, 0), (0.003, 0.001, 0.12), (-0.002, 0, 0.26), (0, 0, 0.385)], [0.0040, 0.0038, 0.0034, 0.0045], V, 10)
    from comun import malla
    for i in range(19):                                       # de dentro afuera: los pétalos, cada vez más abiertos y más grandes
        g = i * 2.399; q = i / 18; w, h, ab = 0.013 + 0.017 * q, 0.026 + 0.010 * q, 0.10 + 1.05 * q ** 1.4; N = 7; vs = []
        for j in range(N):
            t = j / (N - 1); r = 0.003 + 0.010 * q + h * np.sin(ab) * t + 0.006 * q * t ** 3; z = 0.383 + h * np.cos(ab) * t - 0.004 * q * t ** 4 + 0.006 * (1 - q)
            for k in range(N): s = 2 * k / (N - 1) - 1; an = g + s * w * np.sin(np.pi * min(1, 0.22 + 0.70 * t)) / max(r, 0.008); vs.append(((r - 0.002 * s * s) * np.cos(an), (r - 0.002 * s * s) * np.sin(an), z - 0.004 * s * s * t))
        malla("Pétalo", vs, [(j * N + k, j * N + k + 1, (j + 1) * N + k + 1, (j + 1) * N + k) for j in range(N - 1) for k in range(N - 1)], c, mats=[P]).modifiers.new("Grueso", "SOLIDIFY").thickness = 0.0005
    torno("Cáliz", c, [(0.0035, 0.372), (0.0085, 0.380), (0.0100, 0.388), (0.0040, 0.392)], (0, 0, 0), V, lados=20); _hojas("Hojas", c, [(0, 0, 0.17), (0, 0, 0.23), (0, 0, 0.29)], [(1, 0.2, 0.7), (-0.8, 0.6, 0.8), (0.1, -1, 0.9)], 0.062, 0.036, V, a)


@objeto_de("paraguas", "interior", "sombrilla", "parasol")
def paraguas(c):
    from comun import malla
    T, H = material("Tela de paraguas", "#1f2c4a", 0.6, relieve=0.08, escala=80), ac(); K, U, W = 8, 12, 9; vs = []; Rm = 0.525; z = lambda r: 0.895 - 0.255 * (r / Rm) ** 1.9
    for k in range(K):
        for i in range(U + 1):
            for j in range(W): s = 2 * j / (W - 1) - 1; r = Rm * i / U; b = (k + 0.5 + s / 2) * 2 * np.pi / K; q = r * (1 - 0.075 * (1 - s * s) * (i / U) ** 2) * (np.cos(np.pi / K) / np.cos(s * np.pi / K)) ** 0.8; vs.append((q * np.cos(b), q * np.sin(b), z(r) - 0.018 * (1 - s * s) * np.sin(np.pi * i / U)))
    M = (U + 1) * W; malla("Tela", vs, [(k * M + i * W + j, k * M + i * W + j + 1, k * M + (i + 1) * W + j + 1, k * M + (i + 1) * W + j) for k in range(K) for i in range(U) for j in range(W - 1)], c, mats=[T]).modifiers.new("Grueso", "SOLIDIFY").thickness = 0.0008
    for k in range(K): b = k * 2 * np.pi / K; u = np.array([np.cos(b), np.sin(b)]); tubo("Varilla", c, [(*(u * r), z(r) - 0.004) for r in np.linspace(0.01, Rm + 0.006, 9)], 0.0018, H, 6); tubo("Tirante", c, [(*(u * 0.014), 0.665), (*(u * 0.26), z(0.26) - 0.006)], 0.0016, H, 6)
    tubo("Caña", c, [(0, 0, 0.13), (0, 0, 0.60), (0, 0, 0.90)], 0.0070, H, 14); cilindro("Corredera", c, 0.012, 0.045, (0, 0, 0.660), ne(), lados=18); torno("Contera", c, [(0.0, 0.888), (0.012, 0.892), (0.006, 0.902), (0.004, 0.918), (0, 0.920)], (0, 0, 0), ne(), lados=18); tubo("Puño", c, [(0, 0, 0.0), (0, 0, 0.006), (0, 0, 0.07), (0, 0, 0.134), (0, 0, 0.145)], [0.0095, 0.0125, 0.0130, 0.0120, 0.0080], ma(), 18)


@objeto_de("azada", "herramienta", "azadon", "hoe", agarre={"largo": 1.30, "arriba": [0, 0, 1.20], "abajo": [0, 0, 0.70]})
def azada(c):
    # el mango, sobre el eje z; abajo la hoja, que sale hacia +y: hacia quien la usa, y hacia abajo cuando golpea
    H = material("Acero de pala", "#6e7377", 0.42, 1.0, 0.6); tubo("Mango", c, [(0, 0, 0.0), (0, 0, 0.55), (0, 0, 1.05), (0, 0, 1.30)], [0.0185, 0.0165, 0.0165, 0.0180], ma(), 18); hueco("Ojo", c, 0.026, 0.008, 0.060, (0, 0, 0.040), H, lados=28)
    from comun import malla
    N, U = 9, 10; vs = [((0.055 + 0.035 * min(1, t * 1.6)) * s, 0.018 + 0.215 * t, 0.040 - 0.030 * t * t + 0.006 * s * s * (1 - t)) for t in np.linspace(0, 1, U) for s in np.linspace(-1, 1, N)]; malla("Hoja", vs, [(i * N + j, i * N + j + 1, (i + 1) * N + j + 1, (i + 1) * N + j) for i in range(U - 1) for j in range(N - 1)], c, mats=[H]).modifiers.new("Chapa", "SOLIDIFY").thickness = 0.005


@objeto_de("rastrillo", "herramienta", "rastro", "rake", agarre={"largo": 1.55, "arriba": [0, 0, 1.42], "abajo": [0, 0, 0.80]})
def rastrillo(c):
    # como la azada: las púas salen hacia +y
    H = material("Hierro forjado", "#3a3835", 0.5, 0.9, 0.7); tubo("Mango", c, [(0, 0, 0.0), (0, 0, 0.8), (0, 0, 1.55)], [0.0155, 0.0145, 0.0150], ma(), 16); caja("Travesaño", c, (0.38, 0.014, 0.022), (0, 0.004, 0.022), H, canto=0.004); hueco("Casquillo", c, 0.0215, 0.005, 0.085, (0, 0, 0.060), H, lados=24); [tubo("Púa", c, [(x, 0.006, 0.022), (x, 0.045, 0.019), (x, 0.075, 0.008)], [0.0055, 0.0048, 0.0016], H, 8) for x in np.linspace(-0.182, 0.182, 14)]; espejo(lambda s: tubo("Tirante", c, [(s * 0.016, 0, 0.115), (s * 0.075, 0, 0.060), (s * 0.115, 0, 0.032)], 0.0045, H, 8))
