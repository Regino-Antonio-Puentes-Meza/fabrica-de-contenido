"""Los sitios con agua, en Blender: monta lo que calculó `parajes.py`. El agua y su fondo los hace `superficie.py`; aquí va lo de alrededor (piedras, cantos, hierba, árboles, un muelle, una barca, lo que flota) y la
ropa de quien se ha metido, mojada hasta donde le llegó el agua."""
import bpy
import numpy as np

import agua as A_
import formas as F
import superficie as SU
from agua import FPS, suave
from comun import coloca, coleccion, lineal, malla, nodos, objeto
from movimiento import canal, curva
from parajes import mojado_de
from tierra import ruido


# ---- lo que hay en la orilla
def _emisor(nombre, x, y, z, vale, col):
    """Un trozo de suelo que no se ve y sirve para repartir cosas encima: los cuadros donde `vale` dice que sí."""
    ny, nx = z.shape; q = vale[:-1, :-1] & vale[1:, 1:] & vale[1:, :-1] & vale[:-1, 1:]; j, i = np.nonzero(q)
    if not len(j): return None
    f = np.stack([j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i], 1); usa = np.unique(f); ix = np.full(nx * ny, -1); ix[usa] = np.arange(len(usa)); X, Y = np.meshgrid(x, y); return SU.malla_de(nombre, np.stack([X.ravel()[usa], Y.ravel()[usa], z.ravel()[usa]], 1), ix[f], col)


def _piedras(P, c, az):
    """Las del cauce, donde las puso la cuenta: secas por arriba, y mojadas y verdes por donde les da el agua."""
    m = SU.material_fondo("roca", "Piedra de río"); r = []
    for i, (x, y, ra, h, b) in enumerate(P.piedras):
        o = F.bulto(f"Piedra {i + 1}", c, 1.0, (x, y, b - 0.3 * h), m, az, 0.10, (ra * 1.03, ra * 1.03, 1.27 * h), 4, 0.25); p = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", p); M = np.array(o.matrix_basis); z = p.reshape(-1, 3) @ M[2, :3] + M[2, 3]; ag = float(P.media[int(np.clip(round((y - P.C.y[0]) / P.C.paso), 0, len(P.C.y) - 1)), int(np.clip(round((x - ra * 1.3 - P.C.x[0]) / P.C.paso), 0, len(P.C.x) - 1))]) + float(P.suelo(np.array(x - ra * 1.3), np.array(y))); SU.pon(o, "mojado", suave(ag + 0.11, ag + 0.015, z + 0.02 * np.sin(p[::3] * 9 + p[1::3] * 7))); r.append(o)
    return r


def _ribera(P, c, S, az, calidad, fuera="hierba"):
    """Cantos en el lecho y al borde; y si lo de fuera es hierba, sus matas, y árboles detrás cuando nadie ha dicho qué hay."""
    import generadores as GE
    import paisaje as PJ
    D = P.D; x0, x1, y0, y1 = P.dominio; lago = P.otra is not None; Q = coleccion("Repartir por la ribera", c); hechos = []; k = {"previa": 0.4, "primer_plano": 1.5}.get(calidad, 1.0); paso = 0.16; x, y = (np.arange(-19, 19, paso), np.arange(P.y0 - 4.5, P.y0 + 3.2, paso)) if lago else (np.arange(x0 - 1.5, x1 + 1.5, paso), np.arange(min(y0 - 3.5, -5.0), y1 + 6.0, paso)); X, Y = np.meshgrid(x, y); Z = P.suelo(X, Y)
    if D["lecho"] in ("cantos", "roca") and (e := _emisor("Donde hay cantos", x, y, Z - 0.006, (P.orilla(X, Y) + 0.2 * ruido(X, Y, 0.8, P.semilla + 8, 3)) < 0.55, Q)):
        m = SU.material_fondo("roca", "Canto rodado")
        for i, (r, d) in enumerate(((0.050, 13.0), (0.026, 45.0))):
            q = F.bulto(f"Canto {i + 1}", Q, r, (0, 0, -900), m, az, 0.10, (1.15, 0.9, 0.62), 3, 0.15); g = GE.reparte(e, q, d * k, (0.45, 1.5), cae=0.25, junto=False, semilla=i * 7); hechos.append(g)
        e.name = "Cantos"
    if fuera == "hierba":
        PJ.hierba(Q, az, P.suelo, (-24.0, 24.0, -14.0, P.y0 + 0.5) if lago else (x0 - 8.0, x1 + 8.0, min(y0 - 7.0, -11.0), y1 + 13.0), lambda X, Y: suave(0.48, 0.72, P.orilla(X, Y) + 0.30 * ruido(X, Y, 1.3, P.semilla + 9, 3)) * ~P.en_tablas(X, Y), S, k)
        van = 0; V = PJ.Vivero(c, P.semilla)
        for _ in range(60):                                    # los árboles, detrás y a los lados: nunca delante de quien mira
            if van >= 6 or lago or getattr(S, "descrito", False): break
            p = (float(az.uniform(-12, 12)), float(az.uniform(y1 + 1.2, y1 + 11))); r = 1.3
            if P.orilla(np.array(p[0]), np.array(p[1])) < 0.98 or not S.sitios.libre(*p, r): continue
            S.sitios.c.append((*p, r)); van += 1; V.planta("arbol", *p, float(P.alto(*p)), float(az.uniform(4.8, 8.0)))
    return hechos


# ---- lo que hay en el mar
def _madera(nombre="Tabla de muelle"): return bpy.data.materials.get(nombre) or SU.material_fondo("madera", nombre)


def _tabla(vs, fs, x0, x1, y, z, an, gr, giro=0.0, trozos=1, cuesta=0.0):
    """Una tabla de `x0` a `x1`, partida a lo largo en `trozos` para que se pueda mojar a manchas. `cuesta`: lo que sube por metro hacia +y."""
    b = len(vs); xs = np.linspace(x0, x1, trozos + 1)
    for q in xs: vs += [(q, y + s * an / 2 + giro * (q - (x0 + x1) / 2), z + t * gr / 2 + s * an / 2 * cuesta) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(trozos): fs += [(b + 4 * i + j, b + 4 * i + (j + 1) % 4, b + 4 * i + 4 + (j + 1) % 4, b + 4 * i + 4 + j)[::-1] for j in range(4)]
    fs += [(b, b + 1, b + 2, b + 3), tuple(b + 4 * trozos + j for j in (3, 2, 1, 0))]


def muelle(P, c, az):
    """El muelle: tablas sobre dos largueros y pilotes clavados en el fondo. Donde cae el agua, se moja."""
    X0, X1, Y0, Y1, zt = P.muelle["caja"]; m = _madera(); vs, fs = [], []; y = Y0 + 0.075; pu = P.muelle.get("puente"); alto = (lambda y: float(P.tapa_alta(np.array((X0 + X1) / 2), np.array(float(np.clip(y, Y0 + 1e-3, Y1 - 1e-3)))))) if pu else (lambda y: zt)
    while y < Y1: _tabla(vs, fs, X0 - az.uniform(0, 0.05), X1 + az.uniform(0, 0.05), y, alto(y) - 0.0225 + az.normal(0, 0.003 if not pu else 0.0015), 0.145, 0.045, az.normal(0, 0.004), 14, (alto(y + 0.05) - alto(y - 0.05)) / 0.1 if pu else 0.0); y += 0.153
    o = malla("Muelle · tablas", vs, fs, c, mats=[m]); o.data.polygons.foreach_set("use_smooth", [False] * len(fs)); b = o.modifiers.new("Canto", "BEVEL"); b.width = 0.005; b.limit_method = "ANGLE"
    if pu:                                                     # el puente: los largueros en arco, y una barandilla a cada lado
        ys = np.linspace(Y0, Y1, 25); va = lambda n, x, de, gr, an: F.perfil(n, c, [(v, alto(v) + de) for v in ys] + [(v, alto(v) + de - gr) for v in ys[::-1]], an, (x, 0, 0), m, canto=0.006); n = max(2, int(round((Y1 - Y0) / 1.35)))
        for i, (x, s) in enumerate(((X0 + 0.10, -1), (X1 - 0.10, 1))):
            va(f"Puente · larguero {i + 1}", x, -0.045, 0.19, 0.10); va(f"Puente · pasamanos {i + 1}", x + 0.06 * s, 1.0, 0.05, 0.085); va(f"Puente · travesaño {i + 1}", x + 0.06 * s, 0.54, 0.07, 0.035)
            for j, v in enumerate(np.linspace(Y0 + 0.06, Y1 - 0.06, n + 1)): F.caja(f"Puente · poste {i + 1}.{j + 1}", c, (0.075, 0.075, 1.12), (x + 0.06 * s, float(v), alto(v) + 0.39), m, canto=0.006)
    else: [F.caja(f"Muelle · larguero {i + 1}", c, (0.16, Y1 - Y0, 0.20), (x, (Y0 + Y1) / 2, zt - 0.145), m) for i, x in enumerate((X0 + 0.25, X1 - 0.25))]
    nv, ola = (lambda x, y: P.nivel_en(x, y), 0.0) if pu else (lambda x, y: P.nv, P.D["ola"])
    for i, (x, y_) in enumerate(P.muelle["pilotes"]): z0 = float(P.suelo(np.array(x), np.array(y_))) - 0.6; z1 = alto(y_) - 0.06 if pu else zt + (0.42 if i % 4 < 2 else 0.10); agua = nv(x, y_); p = F.cilindro(f"Muelle · pilote {i + 1}", c, 0.13, z1 - z0, (x, y_, (z0 + z1) / 2), m, (float(az.normal(0, 0.8)), float(az.normal(0, 0.8)), 0), 18); q = np.empty(len(p.data.vertices) * 3); p.data.vertices.foreach_get("co", q); z = q[2::3] + (z0 + z1) / 2; SU.pon(p, "mojado", suave(agua + 1.1 * ola + 0.25, agua + 0.5 * ola, z) * 0.98)
    if w := P.muelle.get("mojado"):
        L = np.zeros((*w["w"].shape, 6), np.float32); L[..., 5] = w["w"]; q = L.reshape(-1, 6); A2 = dict(lento=L, mallas=(None, SU._puntos("Muelle · lo mojado", q[:, [0, 1, 4]], b=q[:, [2, 3, 5]]))); p = np.array(vs); M = A_.MENUDO; SU.moja(o, A2, np.clip((p[:, 1] - w["y"][0]) / w["paso"], 0, len(w["y"]) - 1) * M, np.clip((p[:, 0] - w["x"][0]) / w["paso"], 0, len(w["x"]) - 1) * M)
    return o


def barca(nombre, c, eslora=4.2, manga=1.55, color="#3f6f8f", franja="#e8e2d2"):
    """Una barca de madera, con la proa hacia +x y la línea de flotación en z = 0: cuadernas, regala, bancos y remos."""
    L, W, H, K = eslora / 2, manga / 2, 0.46, 0.17; n, m = 33, 15; u = np.linspace(-1, 1, n); an = np.where(u > -0.15, np.clip(1 - (np.maximum(0, u + 0.15) / 1.15) ** 2.6, 0, 1), 1 - 0.30 * (np.maximum(0, -u - 0.15) / 0.85) ** 2) ** 0.62; so = H + 0.16 * np.clip(u, 0, 1) ** 2 + 0.05 * u ** 2; qu = -K * np.clip(1 - np.clip(u, 0, 1) ** 4, 0, 1) + 0.02 * u ** 2; t = np.linspace(-1, 1, m); vs, fs = [], []; bw = np.maximum(an * W, 0.012)
    for g in (0.0, 0.028):                                     # por fuera y por dentro
        for i in range(n): s = np.sign(t) * np.abs(t) ** 0.8; vs += [(u[i] * L + 0.10 * eslora * 0.5 * max(0, u[i]) ** 3 * (z - qu[i]) / H, y, z) for y, z in zip(s * (bw[i] - g * (bw[i] > 0.05)), qu[i] + g + (so[i] - qu[i] - g) * np.abs(t) ** 2.3)]
    k = n * m
    for i in range(n - 1): fs += [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for j in range(m - 1)] + [(k + i * m + j, k + (i + 1) * m + j, k + (i + 1) * m + j + 1, k + i * m + j + 1) for j in range(m - 1)]; fs += [(i * m, (i + 1) * m, k + (i + 1) * m, k + i * m), (i * m + m - 1, k + i * m + m - 1, k + (i + 1) * m + m - 1, (i + 1) * m + m - 1)]
    fs += [tuple(range(m))[::-1]]; pi = F.material("Barca · pintura " + color, color, 0.42, desgaste=0.35, relieve=0.15, escala=10, capa=0.2); ma = F.material("Barca · madera", "#a5794a", 0.6, relieve=0.4, escala=18, desgaste=0.3); fr = F.material("Barca · franja", franja, 0.45, desgaste=0.3); e = objeto(nombre, None, c); e.empty_display_size = 0.4; ca = malla(nombre + " · casco", vs, fs, c, mats=[pi, ma], ix=[1 if min(f) >= k else 0 for f in fs]); P = [ca]
    for s in (-1, 1): P.append(F.tubo(nombre + " · regala", c, [(vs[i * m + (m - 1 if s > 0 else 0)][0], s * (bw[i] + 0.004), so[i] + 0.004) for i in range(n)], 0.024, fr, 8))
    pis = [(x, 0.055) for x in np.arange(-0.80, 0.66, 0.075)]; [P.append(F.caja(nombre + " · piso", c, (0.07 * L, float(np.interp(x, u, bw)) * 1.40, 0.018), (x * L, 0, 0.055), ma)) for x, _ in pis]
    for x in (-0.62, -0.10, 0.38): P.append(F.caja(nombre + " · banco", c, (0.24, 2 * float(np.interp(x, u, bw)) * 0.97, 0.03), (x * L, 0, 0.30), ma))
    for s in (-1, 1): y = s * float(np.interp(-0.28, u, bw)); P.append(F.tubo(nombre + " · remo", c, [(-0.28 * L - 0.9, y * 0.55, 0.36), (-0.28 * L + 0.9, y * 0.80, 0.41)], 0.021, ma, 8)); P.append(F.caja(nombre + " · pala de remo", c, (0.46, 0.13, 0.016), (-0.28 * L + 1.08, y * 0.82, 0.415), ma)); P.append(F.cilindro(nombre + " · escalamo", c, 0.012, 0.13, (-0.24 * L, y, float(np.interp(-0.24, u, so)) + 0.05), F.material("Hierro negro", "#2a2b2d", 0.55, 0.6, 0.5)))
    for o in P: o.parent = e
    e["bancos"] = [float(x * L) for x in (-0.62, -0.10, 0.38)]; e["alto_banco"] = 0.315; return e


def anima(o, x, y, z, giro, cabecea=None, balancea=None, desde=1):
    """El sitio y el giro de un objeto, una clave por fotograma. `giro`, en radianes; `cabecea` y `balancea`, en grados, respecto a su +x."""
    a = bpy.data.actions.new(f"{o.name} · va con el agua"); ra, b = canal(a, o); ad = o.animation_data or o.animation_data_create(); ad.action = a; ad.action_slot = ra; o.rotation_mode = "XYZ"; [curva(b, "location", e, v, desde=desde) for e, v in enumerate((x, y, z))]; ce, ba = (np.radians(np.zeros(len(z)) if q is None else q) for q in (cabecea, balancea)); g = np.unwrap(np.broadcast_to(giro, len(z)).astype(float))
    [curva(b, "rotation_euler", e, v, desde=desde) for e, v in enumerate((ba, -ce, g))]; o.location = (x[0], y[0], z[0]); return o


def _suelta(s, c, az):
    """Algo que flota o se hunde: una pieza sencilla con su forma y su color."""
    n = max((k for k in FLOTAN() if s.nombre.startswith(k)), key=len, default="caja"); L, W, H = s.tam; co = FLOTAN()[n][4]; m = F.material(f"{n} que flota", co, 0.6, relieve=0.5, escala=14, desgaste=0.3)
    if n in ("tronco",): o = F.cilindro(s.nombre, c, W / 2, L, (0, 0, 0), F.material("Corteza de tronco", co, 0.95, relieve=1.0, escala=26, desgaste=0.4), (0, 90, 0), 20)
    elif n in ("pelota",): o = F.bulto(s.nombre, c, W / 2, (0, 0, 0), F.material("Pelota", co, 0.35, capa=0.4), az, 0.0, (1, 1, 1), 4)
    elif n in ("botella",): o = F.torno(s.nombre, c, [(0, -L / 2), (W / 2, -L / 2 + 0.01), (W / 2, L * 0.18), (W * 0.18, L * 0.34), (W * 0.18, L / 2), (0, L / 2)], (0, 0, 0), F.material("Vidrio verde", co, 0.08, capa=0.5), (0, 90, 0))
    elif n in ("barril",): o = F.torno(s.nombre, c, [(0, -L / 2), (W * 0.42, -L / 2), (W * 0.5, 0), (W * 0.42, L / 2), (0, L / 2)], (0, 0, 0), m, (0, 90, 0))
    elif n in ("salvavidas",): an = np.linspace(0, 2 * np.pi, 33)[:-1]; o = F.tubo(s.nombre, c, [((L / 2 - H / 2) * np.cos(a), (W / 2 - H / 2) * np.sin(a), 0) for a in an], H / 2, F.material("Salvavidas", co, 0.5), 14, True)
    elif n in ("piedra",): o = F.bulto(s.nombre, c, 1.0, (0, 0, 0), SU.material_fondo("roca", "Piedra que cae"), az, 0.12, (L / 2, W / 2, H / 2), 4, 0.3)
    elif n in ("rama",):                                       # una vara con dos que le salen, algo curvas
        cz = F.material("Corteza de rama", co, 0.95, relieve=0.9, escala=40, desgaste=0.4); cu = lambda x: 0.10 * W * np.sin(3.1 * x / L); vara = lambda q, de, a, da, r: F.tubo(f"{s.nombre} · {q}", c, [tuple(np.array(de) + t * (np.array(a) - np.array(de)) + [0, cu(t * L), 0.0]) for t in np.linspace(0, 1, 7)], [r + t * (da - r) for t in np.linspace(0, 1, 7)], cz, 8)
        o = vara("vara", (-L / 2, 0, 0), (L / 2, 0, 0), 0.10 * H, 0.32 * H)
        for q, x, y in (("ramita", 0.05, 0.5), ("otra", 0.22, -0.45)): z = vara(q, (x * L, 0, 0), ((x + 0.20) * L, y * W, 0.3 * H), 0.05 * H, 0.16 * H); z.parent = o
    elif "papel" in n:                                         # el de siempre: el casco doblado en dos y el pico en medio
        q = lambda y: [(-L / 2, 0, 0.02 * H), (-0.24 * L, 0, -H / 2), (0.24 * L, 0, -H / 2), (L / 2, 0, 0.02 * H), (0, y * W / 2, -0.10 * H)]; vs = q(1) + q(-1) + [(-0.24 * L, 0, -0.14 * H), (0.24 * L, 0, -0.14 * H), (0, 0.13 * W, -0.14 * H), (0, -0.13 * W, -0.14 * H), (0, 0, H / 2)]
        o = malla(s.nombre, vs, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (6, 5, 9), (7, 6, 9), (8, 7, 9), (10, 12, 14), (12, 11, 14), (13, 10, 14), (11, 13, 14)], c, mats=[F.material("Papel", co, 0.85, relieve=0.15, escala=60)])
    elif n in ("sombrero",): o = F.torno(s.nombre, c, [(0, 0.5 * H), (0.17 * L, 0.48 * H), (0.23 * L, 0.30 * H), (0.25 * L, -0.34 * H), (0.42 * L, -0.42 * H), (L / 2, -0.30 * H), (L / 2, -0.36 * H), (0.42 * L, -H / 2), (0, -H / 2)], (0, 0, 0), F.material("Paja", co, 0.9, relieve=0.8, escala=70), (0, 0, 0))
    elif n in ("cesta",): o = F.torno(s.nombre, c, [(0, -H / 2), (0.36 * L, -H / 2), (0.48 * L, 0.1 * H), (L / 2, H / 2), (0.46 * L, H / 2), (0.42 * L, 0.1 * H), (0.32 * L, -0.40 * H), (0, -0.40 * H)], (0, 0, 0), F.material("Mimbre", co, 0.9, relieve=1.0, escala=60), (0, 0, 0)); o.scale = (1.0, W / L, 1.0)
    elif n in ("flor",):                                       # cinco pétalos abiertos
        an = np.linspace(0, 2 * np.pi, 6)[:-1]; vs = [(0, 0, 0)] + [(k * L / 2 * np.cos(a + d), k * L / 2 * np.sin(a + d), z * H) for a in an for k, d, z in ((0.62, -0.42, 0.25), (1.0, 0.0, 0.5), (0.62, 0.42, 0.25))]; o = malla(s.nombre, vs, [(0, 1 + 3 * i, 2 + 3 * i, 3 + 3 * i) for i in range(5)], c, mats=[F.material("Pétalo", co, 0.6)])
    elif n in ("hoja",): o = malla(s.nombre, [(-L / 2, 0, 0), (0, W / 2, 0.004), (L / 2, 0, 0.002), (0, -W / 2, 0.004)], [(0, 3, 2, 1)], c, mats=[m])
    else: o = F.caja(s.nombre, c, s.tam, (0, 0, 0), m, canto=0.008)
    p = objeto("Flota · " + s.nombre, None, c); p.empty_display_size = 0.2; o.location = (0, 0, 0); o.parent = p; return p


def FLOTAN(): from parajes import FLOTAN as Q; return Q


# ---- todo junto
def _gotas(P, c):
    if not P.gotas: return []
    b = P.clase == "mar" and P.D["ola"] > 0.8; return [q for q in (SU.gotas(P.gotas, c, "Gotas que saltan", P.viento, blanca=b), b and P.D["ola"] > 1.4 and SU.rocio(P.gotas, c, P.viento)) if q]


def monta(P, c, S, esc, total, calidad="normal", cosas=None):
    """El sitio entero. Devuelve (lo que la cámara no tiene que esquivar, lo que se mueve con el agua: {nombre: objeto})."""
    az = np.random.default_rng(P.semilla + 31); D, C, A = P.D, P.C, P.A; quita, van = [], {}; lejos = 60.0
    if P.otra is not None:                                     # un lago: la misma orilla, con hierba detrás y tierra enfrente
        mt = SU.material("Agua: " + D["tipo"], D["color"], float(D["turbiedad"]), float(D["espuma"]), float(D["turbulencia"]), 1.0, aire=900.0); al = _alrededor(D, "hierba"); fm = SU.material_fondo(D["lecho"] or "cantos", "Lecho y orilla", encima=al); an = float(D["ancho"]); cerca = min(70.0, 0.55 * an)
        quita += SU.mar(P.O, C.x, C.y, c, mt, "Lago", fondo=P.suelo, A=A, borrego=float(D["borrego"]), lados=(True, True, False, True), t0=P.t0, une=P.une, espejos=P.espejos, lejos=1.35 * an + 20.0); SU.tierra(A, C.x, C.y, c, fm, P.suelo, "Orilla", orilla=P.orilla, fino=1 if calidad == "previa" else 2, lejos=cerca, espejos=P.espejos, mojado=mojado_de(P)); quita.append(_enfrente(P, c, fm, cerca)); _ribera(P, c, S, az, calidad, al)
        if P.muelle: muelle(P, c, az)
    elif P.clase == "mar":
        s = D["situacion"]; O = P.O; mt = SU.material("Agua del mar", D["color"], float(D["turbiedad"]), float(D["espuma"]) + (0.3 if s == "orilla" else 0.0), 0.6 if s == "orilla" else 0.7, 1.0, aire=260.0 if D["ola"] > 1.5 else 900.0)
        if s == "abierto": quita += SU.mar(O, C.x, C.y, c, mt, fondo=None, A=A, borrego=D["borrego"], lados=(True,) * 4, t0=P.t0, une=3.0)
        else:
            quita += SU.mar(O, C.x, C.y, c, mt, fondo=P.suelo, A=A, borrego=D["borrego"], lados=(True, True, False, True), t0=P.t0, une=P.une, espejos=P.espejos); que = _alrededor(D, "arena"); fm = SU.material_fondo("cantos" if que == "grava" else que if que in ("roca", "nieve", "tierra", "barro") else "arena", "Arena de la playa") if s == "orilla" else SU.material_fondo("roca", "Roca de la costa", nivel=P.nv, musgo=1.0); quita_no = SU.tierra(A, C.x, C.y, c, fm, P.suelo, "Arena" if s == "orilla" else "Rocas", fino=2, lejos=90.0, espejos=P.espejos, mojado=mojado_de(P)); P.fondos = list(quita_no)
        if P.muelle: muelle(P, c, az)
        SU.horizonte(esc, 0.22)
    elif P.clase in ("corre", "quieta") and P.suyo:
        mt = SU.material("Agua del " + D["tipo"], D["color"], float(D["turbiedad"]), float(D["espuma"]), float(D["turbulencia"]) + 0.05); quita.append(SU.superficie(A, c, mt)); ho = D["orilla"] == "hormigon"; al = _alrededor(D, "hierba" if D["orilla"] in ("hierba", "hormigon") else D["orilla"] or "hierba"); fm = SU.material_fondo(D["lecho"] or "tierra", "Lecho y orilla", encima=al); SU.tierra(A, C.x, C.y, c, fm, P.suelo, "Orilla", orilla=P.orilla, fino=1 if calidad == "previa" else 2 if C.paso > 0.055 else 1, lejos=lejos, mojado=mojado_de(P))
        if P.clase == "corre": quita.append(SU.sigue(P, c, mt)); P.muelle and muelle(P, c, az)
        _piedras(P, c, az); _ribera(P, c, S, az, calidad, al) if not ho or al == "hierba" else None
    else:                                                      # sobre el suelo que ya tiene la escena
        mt = SU.material("Agua del suelo" if P.clase != "mana" else "Agua que mana", D["color"], float(D["turbiedad"]), float(D["espuma"]), float(D["turbulencia"]) + 0.05); quita.append(SU.superficie(A, c, mt)); P.clase == "sube" and quita.append(_mas_alla(P, c, mt, total)); P.clase == "mana" and quita.extend(_chorro(P, c, mt, az))
    for b in P.barcas:                                         # la barca de remos es de la casa; lo demás que flota viene con su modelo, o con su bulto: su delante mira a -y, y su quilla está en z = 0
        if b.get("objeto"): o = objeto("Flota · " + b["nombre"], None, c); o.empty_display_size = 0.4; h = b["objeto"]; h.parent = o; h.location = (0, 0, -b["calado"]); h.rotation_euler = (0, 0, np.pi / 2)
        else: o = barca(b["nombre"], c, b["eslora"], b["manga"], b["color"])
        anima(o, b["x"], b["y"], b["z"], np.radians(b["rumbo"]), b["cabecea"], b["balancea"]); van[b["nombre"]] = o
    for s in P.sueltas:
        o = (cosas or {}).get(s.nombre); v = np.array(s.va); p = _suelta(s, c, az)
        if o: [bpy.data.objects.remove(h, do_unlink=True) for h in p.children]; o.location = (0, 0, -s.tam[2] / 2); o.rotation_euler = (0, 0, 0); o.parent = p
        anima(p, v[:, 0], v[:, 1], v[:, 2], v[:, 3], v[:, 4], v[:, 5]); van[s.nombre] = p
    quita += _gotas(P, c); return quita, van


def de_que(P, x, y):
    """De qué es el suelo en ese punto, como se pinta aquí: «arena», «hierba», «roca»… None, en las tablas del muelle."""
    if P.tapa_alta is not None and float(P.tapa_alta(np.array(float(x)), np.array(float(y)))) > -50: return None
    D = P.D; lago = P.otra is not None
    if P.clase == "mar" and not lago: return _alrededor(D, "arena") if D["situacion"] == "orilla" else "roca"
    al = _alrededor(D, "hierba" if lago or D["orilla"] in ("hierba", "hormigon") else D["orilla"] or "hierba"); return al if float(np.ravel(P.orilla(np.array([float(x)]), np.array([float(y)])))[0]) > 0.5 else D["lecho"] or ("cantos" if lago else "tierra")


def _alrededor(D, si_no):
    """De qué es el suelo de fuera del agua: lo que diga `alrededor` (o el sitio que se describe), si se sabe pintar."""
    return D["alrededor"] if D.get("alrededor") in SU.FONDOS else si_no


def _enfrente(P, c, mat, lejos):
    """La tierra que cierra el lago: anillos alrededor del agua, hasta el horizonte. Por este lado, solo desde donde se acaba el suelo de cerca."""
    O = P.otra; x0, x1, y0, y1 = P.dominio; L = (x1 - x0) * P.espejos + lejos - 2.0; g = np.linspace(0, 360, 361); d = np.r_[np.linspace(-8, 30, 26), 30 + np.geomspace(2.5, 2600, 26)]; X, Y = O.punto(*np.meshgrid(g, d)); ya = (X > x0 - L) & (X < x1 + L) & (Y > y0 - lejos + 2.0) & (Y < y1 + lejos - 2.0); Z = P.suelo(X, Y) - 0.08 * ya; n = len(g); j, i = (q.ravel() for q in np.mgrid[0:len(d) - 1, 0:n - 1])
    f = np.stack([j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1], 1); f = f[~ya.ravel()[f].all(1)]; usa = np.unique(f); ix = np.full(X.size, -1); ix[usa] = np.arange(len(usa)); o = SU.malla_de("La otra orilla", np.stack([X.ravel()[usa], Y.ravel()[usa], Z.ravel()[usa]], 1), ix[f], c, [mat]); SU.pon(o, "orilla", P.orilla(X.ravel()[usa], Y.ravel()[usa])); return o


def _mas_alla(P, c, mt, total):
    """Más allá de lo que se calcula, el agua de una inundación sigue, a la altura que lleva en el borde."""
    C, A = P.C, P.A; borde = lambda a: np.r_[a[1], a[-2], a[:, 1], a[:, -2]]; tie = borde(C.b); baja = tie < np.quantile(tie, 0.05) + max(0.02, 0.9 * P.D["profundidad"]); b = np.array([np.median(borde(a)[baja]) for a in A["alto"]]); x, y, f, _ = SU.alrededor(C.x, C.y, 40.0, True, (True,) * 4, 1.25); o = SU.malla_de("Agua · más allá", np.stack([x, y, 0 * x], 1), f, c, [mt]); [SU.pon(o, k, np.full(len(x), v)) for k, v in (("hondo", 0.6 * P.D["profundidad"]), ("veloz", 0.25), ("peso", 0.5), ("espuma", 0.0))]; SU.pon(o, "lleva_a", np.stack([x, y, 0 * x], 1), "FLOAT_VECTOR"); SU.pon(o, "lleva_b", np.stack([x + 3, y, 0 * x + 5], 1), "FLOAT_VECTOR")
    a = bpy.data.actions.new("El agua sube"); ra, q = canal(a, o); ad = o.animation_data_create(); ad.action = a; ad.action_slot = ra; curva(q, "location", 2, np.repeat(b, A["cada"])[:total]); return o


def _chorro(P, c, mt, az):
    """Lo que sale del tubo, hasta donde cae: un cordón de agua que se va abriendo, con la textura corriendo por él; y el tubo."""
    J = P.boca; T = J["vuelo"]; n, m = 44, 14; s = np.linspace(0, 1, n); p0, v0 = np.array(J["p"]), np.array(J["v"]); ej = p0 + v0 * (s * T)[:, None] + np.array([0, 0, -0.5 * A_.G]) * ((s * T) ** 2)[:, None]; ve = v0 + np.array([0, 0, -A_.G]) * (s * T)[:, None]; t = ve / np.linalg.norm(ve, axis=1)[:, None]; u = np.cross(t, [0, 0, 1.0]); u /= np.maximum(1e-6, np.linalg.norm(u, axis=1))[:, None]; w = np.cross(t, u); r = J["r"] * np.sqrt(np.linalg.norm(v0) / np.linalg.norm(ve, axis=1)) * (1 + 1.1 * s ** 1.5); an = np.linspace(0, 2 * np.pi, m, endpoint=False); V = np.concatenate([ej[i] + r[i] * (np.cos(an)[:, None] * u[i] + np.sin(an)[:, None] * w[i]) for i in range(n)]); fs = np.array([(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)])
    o = SU.malla_de("Chorro", V, fs, c, [mt]); L = np.repeat(s * T, m); SU.pon(o, "edad", L); SU.pon(o, "vuelta", np.tile(an, n)); [SU.pon(o, k, np.full(len(V), v)) for k, v in (("hondo", 0.05), ("veloz", 1.6), ("peso", 0.5))]; SU.pon(o, "espuma", np.clip(0.18 + 0.75 * np.repeat(s, m), 0, 1)); SU.pon(o, "radial", (V - np.repeat(ej, m, 0)) / np.repeat(r, m)[:, None], "FLOAT_VECTOR")
    g, q = SU._grupo("Chorro"); ma = lambda op, a, b=0.0: q("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]; at = lambda k, t="FLOAT": q("GeometryNodeInputNamedAttribute", data_type=t, _ent={"Name": k}).outputs[0]; seg = ma("DIVIDE", q("GeometryNodeInputSceneTime").outputs["Frame"], float(FPS)); e = ma("SUBTRACT", at("edad"), seg); xyz = lambda a, b, d: q("ShaderNodeCombineXYZ", _ent={"X": a, "Y": b, "Z": d}).outputs[0]; geo = q("NodeGroupInput").outputs[0]; vu = at("vuelta")
    for k, d in (("lleva_a", 0.0), ("lleva_b", 4.0)): geo = q("GeometryNodeStoreNamedAttribute", data_type="FLOAT_VECTOR", domain="POINT", _ent={"Geometry": geo, "Name": k, "Value": xyz(ma("MULTIPLY", ma("COSINE", vu), 0.12), ma("MULTIPLY", ma("SINE", vu), 0.12), ma("ADD", ma("MULTIPLY", e, 3.0), d))}).outputs[0]
    ru = q("ShaderNodeTexNoise", _ent={"Vector": xyz(ma("COSINE", vu), ma("SINE", vu), ma("MULTIPLY", e, 11.0)), "Scale": 1.6, "Detail": 3.0}).outputs[0]; de = q("ShaderNodeVectorMath", operation="SCALE", _ent={0: at("radial", "FLOAT_VECTOR"), "Scale": ma("MULTIPLY", ma("SUBTRACT", ru, 0.45), ma("ADD", 0.25 * J["r"], ma("MULTIPLY", at("edad"), 1.9 * J["r"] / max(T, 0.05))))}).outputs[0]; g.links.new(q("GeometryNodeSetPosition", _ent={"Geometry": geo, "Offset": de}).outputs[0], q("NodeGroupOutput").inputs[0]); coloca(g); o.modifiers.new("Chorro", "NODES").node_group = g
    me = F.material("Tubería de hierro", "#6d6f6e", 0.55, 0.7, 0.6, relieve=0.3); x, y, z = p0; h = np.array([v0[0], v0[1], 0.0]); h /= max(1e-6, np.linalg.norm(h))
    if P.D["tipo"] == "tuberia": l = np.array([-h[1], h[0], 0.0]); F.tubo("Tubería rota", c, [p0 - l * 4.0 - h * 0.07, p0 - h * 0.07, p0 + l * 4.0 - h * 0.07], 0.085, me, 20); F.tubo("Rotura", c, [p0 - h * 0.05, p0 + h * 0.015], 1.35 * J["r"], me, 12)
    else: F.cilindro("Boca de riego", c, 0.10, z + 0.08, (x - h[0] * 0.10, y - h[1] * 0.10, (z + 0.08) / 2), F.material("Rojo máquina", "#a9281f", 0.4, desgaste=0.5)); F.tubo("Boquilla", c, [p0 - h * 0.10, p0 + v0 / np.linalg.norm(v0) * 0.02], 1.4 * J["r"], me, 14)
    return [o]


# ---- la ropa de quien se mete
def _mojada(m, nombre, quien, van):
    """Una copia del material, mojada hasta donde llegó el agua: por debajo de la línea, empapada; un palmo por encima, salpicada. `van`: los nudos «hasta dónde», que comparten todas las piezas de la persona."""
    m = m.copy(); m.name = nombre; hecho = False
    for x in [x for x in m.node_tree.nodes if x.type == "GROUP" and x.node_tree and x.node_tree.name.startswith(("Estado", "Mojado"))]:
        g = x.node_tree.copy(); g.name = "Mojado hasta aquí · " + quien; x.node_tree = g; n = nodos(g); L = [l for a in g.nodes if a.type == "ATTRIBUTE" and a.attribute_name == "estado_mojado" for s in a.outputs for l in s.links]; mm = next((s.links[0].to_node for l in L if l.to_node.type == "MAP_RANGE" for s in l.to_node.outputs if s.links and s.links[0].to_node.type == "MATH"), None)
        if not mm: continue
        va = [l.to_socket for l in mm.outputs[0].links]; ma = lambda op, a, b=0.0: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]; ram = lambda v, a, b: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": v, "From Min": a, "From Max": b}).outputs[0]; co = n("ShaderNodeAttribute", attribute_name="reposo").outputs["Vector"]; q = n("ShaderNodeSeparateXYZ", _ent={"Vector": co}).outputs; ru = lambda e, d=3.0: n("ShaderNodeTexNoise", _ent={"Vector": co, "Scale": e, "Detail": d}).outputs[0]
        def num(k):
            v = n("ShaderNodeValue"); v.name = v.label = k; t, y = van[k]
            for i in range(len(t)): v.outputs[0].default_value = float(y[i]); v.outputs[0].keyframe_insert("default_value", frame=int(t[i]) + 1)
            for fc in g.animation_data.action.fcurves if g.animation_data and g.animation_data.action else (): [setattr(p, "interpolation", "LINEAR") for p in fc.keyframe_points]
            return v.outputs[0]
        todo = []
        if "Pierna izquierda: hasta dónde" in van: lado = ram(q["X"], -0.008, 0.008); li = ma("ADD", ma("MULTIPLY", num("Pierna izquierda: hasta dónde"), lado), ma("MULTIPLY", num("Pierna derecha: hasta dónde"), ma("SUBTRACT", 1.0, lado))); hay = ram(li, 0.002, 0.02); d = ma("SUBTRACT", li, q["Z"]); todo.append(ma("MULTIPLY", hay, ma("MAXIMUM", ram(ma("ADD", d, ma("ADD", ma("MULTIPLY", ma("SUBTRACT", ru(11.0), 0.5), 0.07), ma("MULTIPLY", ma("SUBTRACT", ru(60.0), 0.5), 0.018))), -0.010, 0.012), ma("MULTIPLY", ram(ma("ADD", ru(95.0, 1.0), ma("MULTIPLY", d, 1.1)), 0.60, 0.66), ram(d, -0.30, -0.02)))))
        for l, k in (("L", "Mano izquierda: hasta dónde"), ("R", "Mano derecha: hasta dónde")):
            if k not in van: continue
            W, u, xm = van[k + " (eje)"]; s = n("ShaderNodeVectorMath", operation="DOT_PRODUCT", _ent={0: n("ShaderNodeVectorMath", operation="SUBTRACT", _ent={0: co, 1: tuple(W)}).outputs[0], 1: tuple(u)}).outputs["Value"]; fu = ram(ma("MULTIPLY", q["X"], 1.0 if l == "L" else -1.0), xm, xm + 0.02); li = num(k); d = ma("SUBTRACT", li, s); todo.append(ma("MULTIPLY", ma("MULTIPLY", fu, ram(li, 0.002, 0.02)), ram(ma("ADD", d, ma("MULTIPLY", ma("SUBTRACT", ru(24.0), 0.5), 0.05)), -0.008, 0.012)))
        w = todo[0]
        for y in todo[1:]: w = ma("MAXIMUM", w, y)
        su = ma("MAXIMUM", mm.outputs[0], w); [g.links.new(su, s) for s in va]; sal = next(y for y in g.nodes if y.type == "GROUP_OUTPUT").inputs; ca = next(y for y in g.nodes if y.type == "GROUP_INPUT").outputs["Cala"]; te = ma("MULTIPLY", w, ca)      # la tela empapada se oscurece y brilla algo, no como el charol
        if (s := sal["Rugosidad"]).links: g.links.new(ma("MAXIMUM", s.links[0].from_socket, ma("MULTIPLY", te, ma("ADD", 0.44, ma("MULTIPLY", ru(30.0), 0.14)))), s)
        if (s := sal["Especular"]).links: g.links.new(ma("MULTIPLY", s.links[0].from_socket, ma("SUBTRACT", 1.0, ma("MULTIPLY", te, 0.5))), s)
        coloca(g); hecho = True
    if not hecho: bpy.data.materials.remove(m); return None
    return m


def _claves(a):
    """De un valor por fotograma que solo sube, las claves que hacen falta."""
    a = np.asarray(a, float); t = [0]
    for i in range(1, len(a)):
        if abs(a[i] - a[t[-1]]) > 0.004 or i == len(a) - 1:
            if i - 1 > t[-1]: t.append(i - 1)
            t.append(i)
    return t, a[t]


def moja_gente(rig, quien, lineas, total):
    """La ropa y la piel de `quien`, mojadas hasta donde les ha llegado el agua en cada momento. `lineas`: {"L", "R": metros desde el suelo, en reposo; "mano_L", "mano_R": metros desde la punta de los dedos}. Devuelve cuántas piezas."""
    van = {}; e = float(rig.scale[0]); B = rig.data.bones
    if "L" in lineas or "R" in lineas: van["Pierna izquierda: hasta dónde"], van["Pierna derecha: hasta dónde"] = (_claves(lineas.get(l, np.zeros(total)) / e) for l in "LR")
    for l, k in (("L", "Mano izquierda: hasta dónde"), ("R", "Mano derecha: hasta dónde")):
        if f"mano_{l}" in lineas: co, mu = (np.array(B[f"ORG-{x}.{l}"].head_local) for x in ("forearm", "hand")); pu = np.array(B[f"ORG-f_middle.03.{l}"].tail_local); u = (co - pu) / np.linalg.norm(co - pu); van[k] = _claves(lineas[f"mano_{l}"] / e); van[k + " (eje)"] = (pu, u, abs(float(B[f"ORG-upper_arm.{l}"].head_local.x)) * 1.02)
    if not van: return 0
    ya, n = {}, 0
    for o in [o for o in rig.children_recursive if o.type == "MESH" and not o.hide_render and "reposo" in o.data.attributes]:
        for i, s in enumerate(o.material_slots):
            m = s.material
            if not m or not m.use_nodes: continue
            if m.name not in ya: ya[m.name] = _mojada(m, f"{m.name} · {quien}, en el agua", quien, van)
            if ya[m.name]:
                if o.data.library is not None and o.data.shape_keys is None: o.data = o.data.copy()
                if o.data.library is None: o.data.materials[i] = ya[m.name]
                else: s.link = "OBJECT"; s.material = ya[m.name]
                n += 1
    return n
