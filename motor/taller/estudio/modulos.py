"""Los módulos de escenario: piezas que se suman en la misma escena («túnel + agua estancada + tubos»). Cada función monta el suyo en
su colección. El personaje está en el origen, mira a -y, y el fondo queda en +y; los coches y las máquinas van en x.
`esc` lleva lo que comparten: `az` (azar con semilla), `pon(nombre, sitio, giro, escala)` para poner cosas de la librería, `ocupa`
(círculos que nadie debe pisar) y `alto(x, y)`, la altura del suelo."""
import numpy as np

from comun import lineal, malla, nodos
from escenarios import campo, ciudad
from formas import bulto, caja, cilindro, hueco, material, perfil, torno, tubo

MODULOS, TIPOS = {}, {}


def modulo(nombre, *palabras):
    def pon(f): MODULOS[nombre] = (f, palabras); return f
    return pon


# de cada tipo de escenario, los módulos que lo forman si el JSON no dice otros; y si es bajo techo (la lluvia se queda fuera)
TIPOS.update({"tunel_construccion": (["tunel_base", "terreno_obra"], "tierra"), "obra": (["terreno_obra", "edificio_obra", "andamios"], "tierra"), "via": (["urbano"], "asfalto"), "urbano": (["urbano"], "asfalto"), "interior": (["interior"], "interior"),
              "bosque": (["bosque"], "hierba"), "huerto": (["huerto"], "tierra"), "naturaleza": (["bosque"], "hierba"), "industrial": (["industrial", "tubos_industriales"], "hormigon"), "vacio": ([], "hormigon")})
SINONIMOS = {"huerta": "huerto", "parcela": "huerto", "tunel": "tunel_construccion", "calle": "via", "ciudad": "via", "carretera": "via", "casa": "interior", "habitacion": "interior", "oficina": "interior", "selva": "bosque", "campo": "bosque", "fabrica": "industrial", "nave": "industrial", "zona_industrial": "industrial", "construccion": "obra", "zona_de_construccion": "obra", "zona_construccion": "obra"}


def _hormigon(): return material("Hormigón", "#9b9890", 0.88, relieve=0.35, escala=5, desgaste=0.35)
def _tierra(): return material("Talud", "#7a5a3e", 0.95, relieve=1.0, escala=7.0, desgaste=0.25)


@modulo("tunel_base", "tunel", "boca_de_tunel")
def tunel_base(c, S):
    """La boca del túnel detrás del personaje: portal de hormigón, dovelas hacia dentro, el frente de tierra y luces en la bóveda."""
    R, Y0, L = 3.3, 2.6, 11.0; H = _hormigon(); an = np.linspace(-0.18, np.pi + 0.18, 36); arco = lambda r: np.stack([r * np.cos(an), np.maximum(1.05 + r * np.sin(an), 0)], 1)
    A, B = arco(R), arco(R + 0.55); vs, fs = [], []; n = len(an)
    for y in (Y0 - 0.35, Y0 + 0.6): vs += [(x, y, z) for x, z in A] + [(x, y, z) for x, z in B]
    for i in range(n - 1): fs += [(i, i + 1, n + i + 1, n + i), (2 * n + i, 3 * n + i, 3 * n + i + 1, 2 * n + i + 1), (n + i, n + i + 1, 3 * n + i + 1, 3 * n + i), (i, 2 * n + i, 2 * n + i + 1, i + 1)]
    o = malla("Portal", vs, fs, c, mats=[H]); o.data.polygons.foreach_set("use_smooth", [False] * len(o.data.polygons)); b = o.modifiers.new("Canto", "BEVEL"); b.width = 0.03; b.limit_method = "ANGLE"
    F = 9; ys = np.linspace(Y0 + 0.6, Y0 + L, F * 6 + 1); vs, fs = [], []                                      # las dovelas: anillos con su junta
    for i, y in enumerate(ys): r = R + (0.045 if i % 6 == 0 else 0.0); q = arco(r); vs += [(x, y, z) for x, z in q]
    fs = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(len(ys) - 1) for j in range(n - 1)]; malla("Dovelas", vs, fs, c, mats=[material("Dovelas", "#85837c", 0.82, relieve=0.4, escala=4, desgaste=0.4)])
    for i in range(1, F): q = arco(R - 0.05); tubo("Cercha", c, [(x, ys[i * 6], z) for x, z in q[::2]], 0.05, material("Hierro negro", "#2a2b2d", 0.55, 0.6, 0.5), 8)
    M = 110; X, Z = np.meshgrid(np.linspace(-R - 0.3, R + 0.3, M), np.linspace(-0.2, R + 1.4, M)); az = S.az; f = az.uniform(0, 6, 4); D = -0.9 * np.exp(-Z * 1.1) + sum(w * np.sin((X * np.cos(a) + Z * np.sin(a)) * k + p + 1.4 * np.sin((Z * np.cos(a) - X * np.sin(a)) * k * 0.7 + p)) for w, k, a, p in zip((0.22, 0.15, 0.10, 0.06, 0.04, 0.025), (1.3, 2.3, 4.1, 7.3, 12.0, 19.0), az.uniform(0, 6.3, 6), az.uniform(0, 6.3, 6))); malla("Frente de tierra", np.stack([X, Y0 + L - 0.6 + D, Z], -1).reshape(-1, 3), [(j * M + i, j * M + i + 1, (j + 1) * M + i + 1, (j + 1) * M + i) for j in range(M - 1) for i in range(M - 1)], c, mats=[_tierra()])
    # el talud donde se abre la boca
    N, K = 96, 40; vs, fs = [], []; th = np.linspace(-0.18, np.pi + 0.18, N); rs = np.linspace(R + 0.5, 15.0, K)
    for i, r in enumerate(rs):
        t = i / (K - 1); x = r * np.cos(th) * (1 + 0.7 * t); z = np.maximum(1.05 + r * np.sin(th), -0.3) * (1 - 0.42 * t); y = Y0 + 0.05 + 0.42 * np.maximum(0, z) * (0.25 + t) + 0.9 * t + 0.25 * np.sin(x * 1.1 + f[0]) * np.sin(z * 1.3 + f[1]) * min(1, t * 8); vs += list(np.stack([x, y, z], 1))
    fs = [(i * N + j, (i + 1) * N + j, (i + 1) * N + j + 1, i * N + j + 1) for i in range(K - 1) for j in range(N - 1)]; malla("Talud", vs, fs, c, mats=[_tierra()])
    import bpy
    from comun import objeto
    lam = material("Luz de túnel", "#ffd9a0", 0.3, luz=16.0)
    for i, y in enumerate(np.arange(Y0 + 1.4, Y0 + L - 1, 2.3)):
        for s in (-1, 1): caja("Luminaria", c, (0.10, 0.55, 0.06), (s * 1.9, y, 1.05 + 2.62), lam, (0, s * 36, 0))
        l = bpy.data.lights.new("Luz del túnel", "AREA"); l.energy = 95; l.size = 1.6; l.color = lineal("#ffcf96")[:3]; o = objeto("Luz del túnel", l, c); o.location = (0, y, 3.95)
    tubo("Cable", c, [(-1.9, y, 3.78 - 0.10 * abs(np.sin(y * 1.366))) for y in np.linspace(Y0 + 0.3, Y0 + L - 0.8, 40)], 0.014, material("Goma", "#1b1b1c", 0.85), 8); S.ocupa += [(s * 3.7, Y0, 0.9) for s in (-1, 1)]; S.techo = Y0


@modulo("tubos_industriales", "tubos", "tuberias", "tubos_colgantes")
def tubos_industriales(c, S):
    """Tuberías con bridas y soportes a los dos lados del fondo, una manga de ventilación, y un palé de tubos."""
    y0, y1 = (S.techo + 0.2, S.techo + 9.8) if S.techo else (3.2, 3.2); A = material("Acero galvanizado", "#8f989d", 0.38, 0.9, 0.5); V = material("Tubería verde", "#3d6f62", 0.42, desgaste=0.5, capa=0.3)
    if S.techo:
        for x, z, r, m in ((-2.95, 1.25, 0.13, V), (-3.00, 1.62, 0.09, A), (2.98, 1.35, 0.11, A)):
            tubo("Tubería", c, [(x, y0, z), (x, y1, z)], r, m, 20)
            for y in np.arange(y0 + 0.5, y1, 1.9): cilindro("Brida", c, r * 1.45, 0.06, (x, y, z), m, (90, 0, 0)); caja("Soporte", c, (0.35, 0.05, 0.05), (x + np.sign(x) * 0.18, y + 0.3, z - r), material("Hierro negro", "#2a2b2d", 0.55, 0.6, 0.5))
        n = 90; ys = np.linspace(y0, y1, n); tubo("Manga de ventilación", c, [(1.05, y, 3.35 + 0.03 * np.sin(y * 3)) for y in ys], 0.30 + 0.018 * np.sin(np.arange(n) * 1.5), material("Lona amarilla", "#c99a24", 0.7), 20); cilindro("Boca de la manga", c, 0.265, 0.02, (1.05, y0 - 0.008, 3.35), material("Goma", "#1b1b1c", 0.85), (90, 0, 0))
    else:
        for k, (z, r, m) in enumerate(((0.7, 0.16, V), (1.25, 0.11, A), (2.6, 0.20, A))):
            tubo("Tubería", c, [(-9, y0, z), (9, y0, z)], r, m, 20); [cilindro("Brida", c, r * 1.4, 0.07, (x, y0, z), m, (0, 90, 0)) for x in np.arange(-8, 9, 2.4)]
        for x in (-6, -2, 2, 6): caja("Poste", c, (0.12, 0.12, 2.9), (x, y0 + 0.25, 1.45), material("Hierro negro", "#2a2b2d", 0.55, 0.6, 0.5))
    S.pon("tubo_acero", (-3.6, 0.9), 12)


@modulo("andamios", "andamio")
def andamios(c, S):
    for x, y, g in ((-4.6, 2.0, -8), (4.7, 2.15, 6)): S.pon("andamio", (x, y), g)


@modulo("terreno_obra", "terreno", "movimiento_de_tierras")
def terreno_obra(c, S):
    """Lo que hay alrededor de cualquier obra: montones, piedras, vallas, conos y herramienta."""
    for n, p, g, e in (("monton_tierra", (-2.9, -1.5), 20, 0.8), ("monton_tierra", (4.6, -2.9), 130, 1.25), ("roca", (-5.6, -0.8), 40, 0.9), ("roca", (6.4, 0.4), 200, 1.2), ("carretilla", (-3.5, -0.4), 60, 1), ("cono", (-1.9, -3.2), 0, 1), ("cono", (3.4, -4.4), 25, 1), ("valla", (-5.0, -3.4), 35, 1), ("generador", (-6.4, 1.6), 80, 1), ("caja_madera", (-6.2, -1.9), 15, 0.8)): S.pon(n, p, g, e)


@modulo("edificio_obra", "edificio_en_obra", "estructura")
def edificio_obra(c, S):
    H = _hormigon()
    for p in range(3):
        z = p * 3.0; caja("Forjado", c, (13, 6.5, 0.28), (0, 7.4, z + 3.0), H, canto=0.02)
        for x in np.linspace(-6, 6, 5):
            for y in (4.5, 10.3): caja("Pilar", c, (0.38, 0.38, 2.9), (x, y, z + 1.45), H, canto=0.02)
    for x in np.linspace(-6, 6, 5):
        for i in range(4): cilindro("Espera", c, 0.014, 0.9, (x + (i % 2 - 0.5) * 0.24, 4.5 + (i // 2 - 0.5) * 0.24, 9.55), material("Óxido", "#7a4528", 0.8, 0.5))
    for i in range(5): perfil("Puntal", c, [(0, 0), (0.07, 0), (0.07, 2.86), (0, 2.86)], 0.07, (-4.6 + i * 2.3, 6.0, 0), material("Rojo máquina", "#a9281f", 0.4, desgaste=0.5), canto=0.005)


@modulo("agua_estancada", "agua", "inundacion", "charco")
def agua_estancada(c, S):
    """Una lámina de agua en lo hondo, quieta. Con techo, dentro del túnel; al aire libre, delante."""
    x0, x1, y0, y1 = (-3.0, 3.0, S.techo + 1.2, S.techo + 9.5) if S.techo else (-3.4, 3.4, -6.5, -2.6); N = 60; X, Y = np.meshgrid(np.linspace(x0, x1, N), np.linspace(y0, y1, N)); m = material("Agua estancada", "#2f3326", 0.03); b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Transmission Weight"].default_value = 0.35; b.inputs["IOR"].default_value = 1.33; n = nodos(m.node_tree); m.node_tree.links.new(n("ShaderNodeBump", _ent={"Strength": 0.12, "Distance": 0.02, "Height": n("ShaderNodeTexNoise", _ent={"Vector": n("ShaderNodeTexCoord").outputs["Object"], "Scale": 5.0, "Detail": 2.0}).outputs[0]}).outputs[0], b.inputs["Normal"])
    malla("Agua", np.stack([X, Y, np.full_like(X, 0.035)], -1).reshape(-1, 3), [(j * N + i, j * N + i + 1, (j + 1) * N + i + 1, (j + 1) * N + i) for j in range(N - 1) for i in range(N - 1)], c, mats=[m])


@modulo("urbano", "calle", "via", "ciudad")
def urbano(c, S):
    ciudad(c, S.az); S.suelo_propio = True; S.alto = lambda x, y: -0.15 if y < -1.1 else 0.0
    for n, p, g in (("banca", (-3.2, 2.6), 180), ("senal", (4.4, -0.75), 0), ("poste", (-4.4, -0.6), 0)): S.pon(n, p, g)


@modulo("vehiculos_aparcados", "trafico", "coches", "vehiculos")
def vehiculos_aparcados(c, S):
    for n, p, g in (("carro", (-5.2, -2.6), 90), ("camioneta", (5.8, -2.6), 90), ("moto", (0.6, -2.4), 70)): S.pon(n, p, g)


@modulo("bosque", "naturaleza", "selva", "arboles")
def bosque(c, S): campo(c, S.az); S.suelo_propio = True; [S.pon(n, p, g, e) for n, p, g, e in (("pino", (-4.2, 5.0), 0, 1.1), ("arbol", (4.4, 4.6), 40, 1), ("roca", (2.6, 1.6), 30, 0.7), ("pino", (6.6, 3.0), 80, 0.9))]


@modulo("huerto", "huerta", "parcela")
def huerto(c, S):
    """Un trozo de tierra sin sembrar: una cerca de madera al fondo, con hierba alta al pie, árboles detrás y alguna piedra. El suelo es el que diga `superficie`."""
    import generadores as GE
    M = material("Madera de cerca", "#8a6a48", 0.85, relieve=0.5, escala=14, desgaste=0.3); y = 5.2; x = np.arange(-9.0, 9.1, 1.8); h = S.az.normal(0, 0.03, len(x)); g = S.az.normal(0, 1.6, (len(x), 2))
    for i, a in enumerate(x): cilindro("Poste de cerca", c, 0.055, 1.35, (a, y + 0.25 * np.sin(a * 0.35), 0.50 + h[i]), M, (g[i, 0], g[i, 1], 0), 10)
    for z in (0.42, 0.82): tubo("Larguero", c, [(a, y - 0.06 + 0.25 * np.sin(a * 0.35), z + 1.5 * h[i] + 0.02 * np.sin(3 * a)) for i, a in enumerate(x)], 0.034, M, 8)
    S.llano += [(a, y, 1.0) for a in x]; b = np.linspace(-9.4, 9.4, 60); o = malla("Al pie de la cerca", [(a, y + 0.25 * np.sin(a * 0.35) + s * (0.22 + 0.10 * np.sin(2.3 * a)), -0.012) for s in (-1, 1) for a in b], [(i, i + 1, 61 + i, 60 + i) for i in range(59)], c, mats=[material("Hierba seca", "#7d8a48", 0.9)]); GE.reparte(o, GE.mata(c, "Mata de la cerca", 0.42, 20, ("#7f9a45", "#a39a55"), S.az), 26.0, (0.5, 1.25), junto=False)
    for p, h, k in (((-4.8, 8.4), 5.2, "#5d7f34"), ((3.4, 7.8), 6.0, "#6b8a3a"), ((-9.0, 10.5), 6.6, "#4d7030"), ((8.4, 9.6), 5.6, "#587a35"), ((-0.6, 12.0), 7.0, "#4f7332")): S.sitios.c.append((*p, 1.2)); S.llano.append((*p, 0.8)); GE.arbol(c, (*p, 0.0), h, np.random.default_rng(int(1000 + 10 * p[0])), k)
    for n, p, g, e in (("roca", (-3.6, 3.4), 30, 0.55), ("roca", (4.4, 3.0), 110, 0.7)): S.pon(n, p, g, e)


@modulo("interior", "casa", "habitacion", "oficina")
def interior(c, S):
    """Un cuarto abierto por delante: suelo de tablas, paredes, ventana por la que entra el día, mesa y sillas."""
    P, B = material("Pared", "#d9cdb8", 0.9, relieve=0.05, escala=40), material("Zócalo", "#efe9dc", 0.5); W, D, H = 7.0, 3.0, 2.8; T = [material(f"Tabla {i}", q, 0.45, relieve=0.1, escala=6) for i, q in enumerate(("#8f6440", "#9b6e48", "#84593a"))]
    caja("Bajo el suelo", c, (W, 9.5, 0.1), (0, -1.4, -0.085), T[2])
    for i in range(47):
        for j in range(3): caja("Tabla", c, (0.146, 3.0 - 0.006, 0.03), (-3.5 + 0.075 + i * 0.15, -4.5 + j * 3.0 + (i % 3) * 0.5, -0.016), T[(i * 7 + j) % 3], canto=0.002)
    caja("Pared del fondo", c, (2.4, 0.12, H), (-2.3, D, H / 2), P); caja("Pared del fondo", c, (3.0, 0.12, H), (2.0, D, H / 2), P); caja("Antepecho", c, (1.6, 0.12, 0.95), (-0.3, D, 0.475), P); caja("Dintel", c, (1.6, 0.12, 0.5), (-0.3, D, H - 0.25), P); [caja("Pared", c, (0.12, 7.5, H), (s * W / 2, -0.75, H / 2), P) for s in (-1, 1)]; caja("Techo", c, (W, 7.5, 0.1), (0, -0.75, H + 0.05), P); caja("Zócalo", c, (W, 0.03, 0.12), (0, D - 0.07, 0.06), B)
    for x in (-1.1, -0.3, 0.5): caja("Marco", c, (0.06, 0.09, 1.35), (x, D, 1.62), B)
    for z in (0.95, 2.30): caja("Marco", c, (1.66, 0.09, 0.06), (-0.3, D, z), B)
    import bpy
    from comun import objeto
    l = bpy.data.lights.new("Luz de la habitación", "AREA"); l.energy = 70; l.size = 2.0; l.color = lineal("#ffdcb0")[:3]; o = objeto("Luz de la habitación", l, c); o.location = (0.4, -0.6, H - 0.05); S.pon("mesa", (1.9, 1.7), 0); S.pon("silla", (1.7, 1.0), 180); S.pon("silla", (-2.4, 2.1), 30); S.suelo_propio = True; S.techo = -5.0


def _foco(c, sitio, fuerza, color):
    import bpy
    from comun import objeto
    l = bpy.data.lights.new("Foco de nave", "AREA"); l.energy = fuerza; l.size = 1.4; l.color = lineal(color)[:3]; objeto("Foco de nave", l, c).location = sitio


@modulo("industrial", "fabrica", "nave", "nave_industrial")
def industrial(c, S):
    """Una nave: pórticos de acero, chapa ondulada al fondo, bidones y cajas."""
    A, N = material("Viga", "#4a5a66", 0.5, 0.5, 0.4), material("Chapa", "#8e979b", 0.45, 0.7, 0.45); x = np.linspace(-11, 11, 440); z = [0, 6.5]; vs = [(q, 6.5 + 0.035 * np.sign(np.sin(q * 22)) * abs(np.sin(q * 22)) ** 0.4, h) for h in z for q in x]; n = len(x); malla("Chapa", vs, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], c, mats=[N])
    for X in (-8, -4, 4, 8):
        for y in (5.9, -1.5) if abs(X) > 5 else (5.9,): caja("Columna", c, (0.10, 0.30, 6.5), (X, y, 3.25), A); [caja("Ala", c, (0.30, 0.03, 6.5), (X, y + t * 0.15, 3.25), A) for t in (-1, 1)]
    for y in (5.9, -1.5): caja("Viga", c, (22, 0.12, 0.4), (0, y, 6.3), A)
    for X in (-5, 0, 5): caja("Foco", c, (0.9, 0.35, 0.10), (X, 5.4, 5.6), material("Luz de nave", "#e6f1ff", 0.3, luz=14.0)); _foco(c, (X, 3.4, 5.4), 260, "#dcebff"); _foco(c, (X, -1.8, 5.8), 200, "#ffe6c4"); caja("Puente", c, (0.12, 7.4, 0.30), (X, 2.2, 6.2), A)
    for q, p, g in (("bidon", (-3.0, 2.8), 0), ("bidon", (-3.7, 2.6), 50), ("bidon", (-3.3, 3.4), 90), ("caja_madera", (3.4, 3.0), 10), ("caja_madera", (4.4, 2.8), 30), ("generador", (5.6, 1.5), -90)): S.pon(q, p, g)


def elige(tipo, pedidos, avisos):
    """Los módulos de una escena: los del JSON y, delante, los que dan forma al tipo si el JSON no los nombra."""
    from variacion import limpio
    t = limpio(tipo); t = SINONIMOS.get(t, t)
    if t not in TIPOS: cerca = next((k for k in (*TIPOS, *SINONIMOS) if k in t), None); avisos.append(f"escenario «{tipo}»: no hay uno así; " + (f"uso «{cerca}»" if cerca else "uso un descampado de obra")); t = SINONIMOS.get(cerca, cerca) if cerca else "obra"
    van, faltan = list(TIPOS[t][0]), []
    for p in pedidos or []:
        q = limpio(p); n = q if q in MODULOS else next((k for k, (_, w) in MODULOS.items() if q in w), None)
        if not n: faltan.append(p)
        elif n not in van: van.append(n)
    return van, TIPOS[t][1], faltan
