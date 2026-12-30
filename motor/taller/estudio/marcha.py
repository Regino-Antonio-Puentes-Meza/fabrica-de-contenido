"""Algo que va en marcha, y el mundo por el que pasa: un tren por su vía, un coche por la carretera, un barco por el agua, un avión por el aire. Con esto se rueda la **toma
aérea** (`plano: "aerea"`, en `encuadre.py`): un dron que ve el vehículo entero desde lejos y se acerca, sin cortes, hasta la gente que lleva.

    V = ob.marcha("tren")                                                       # uno de los de aquí (MODELOS) o de la librería (carro, camion, moto…)
    V = ob.marcha([*mis_piezas], por="via", pisa=-1.2)                           # lo que se haya modelado para el vídeo; `pisa`: a qué altura están los carriles o la carretera
    ob.planos({"de": "p17", "plano": "aerea", "a": V, "llega": [ana, luis]}, …)

**El vehículo no se mueve: corre el mundo**, hacia -x. Así la gente se sienta, anda y habla dentro como en cualquier otro sitio, y todo va hacia +x. Lo de cada clase de
camino y de paisaje son datos (CAMINOS, PAISAJES), y los vehículos que se conocen, con su velocidad, están en `herramientas/vehiculos.py`: añadir uno es añadir una línea."""
import bpy
import numpy as np

import cambios as CA
import encuadre as EN
import generadores as GE
import vehiculos as VE      # de herramientas/: actuacion.py la deja en el camino
from comun import lineal, malla, nodos, objeto
from formas import bulto, caja, cilindro, material, perfil, torno, tubo

# lo que baja el suelo desde donde pisa el vehículo, a cuántos metros empieza la hierba, y cuánto se aparta el camino para ir por su carril
CAMINOS = {"via": (0.55, 3.2, 0.0), "carretera": (0.12, 5.6, 1.8), "camino": (0.05, 2.4, 0.0), "agua": (0.0, None, 0.0), "aire": (260.0, 0.0, 0.0)}
PAISAJES = {      # la hierba, otra más oscura, la tierra, otro cultivo; las copas de los árboles, y cuántos hay
    "campo seco": ("#b39a56", "#7f7a3c", "#8a6a48", "#c4ae6a", ("#66803a", "#7b8440", "#557433"), 1.0),
    "campo verde": ("#6f8f3e", "#4d6b2c", "#7d6244", "#9aa84c", ("#4f7a2e", "#5f8536", "#3f6829"), 1.2),
    "bosque": ("#5b7339", "#3c5227", "#665038", "#6a7a3a", ("#3d6229", "#4a6e2f", "#325424"), 4.0),
    "desierto": ("#cda36b", "#b98a55", "#a87348", "#d6b27e", ("#7d8451", "#8b8a55", "#6f7748"), 0.06),
}


# ---- el mundo que pasa
def _tierra(nombre, C, escala):
    """El campo visto desde el aire y de cerca: parcelas de distinto tono, manchas, calvas de tierra, y el aire azulado a lo lejos."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True; t = m.node_tree; n = nodos(t); b = t.nodes["Principled BSDF"]; co = n("ShaderNodeTexCoord").outputs["Object"]
    r = lambda e, d=5.0: n("ShaderNodeTexNoise", _ent={"Vector": co, "Scale": e, "Detail": d, "Roughness": 0.6}).outputs[0]
    ram = lambda v, x, y: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": v, "From Min": x, "From Max": y}).outputs[0]
    mez = lambda f, x, y: n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": f, 6: x, 7: y}).outputs[2]
    par = n("ShaderNodeSeparateColor", _ent={"Color": n("ShaderNodeTexVoronoi", feature="SMOOTH_F1", distance="CHEBYCHEV", _ent={"Vector": co, "Scale": 0.011 / escala, "Smoothness": 0.16}).outputs["Color"]}).outputs; c = mez(ram(r(0.05 / escala), 0.35, 0.65), lineal(C[0]), lineal(C[1])); c = mez(ram(par[0], 0.55, 0.60), c, mez(ram(par[1], 0.4, 0.6), lineal(C[3]), lineal(C[1]))); c = mez(ram(r(0.35 / escala), 0.60, 0.74), c, lineal(C[2])); c = mez(ram(r(7.0 / escala, 3.0), 0.40, 0.75), c, lineal(C[1]))
    k = n("ShaderNodeMath", operation="MULTIPLY", _ent={0: ram(n("ShaderNodeCameraData").outputs["View Distance"], 150.0 * escala, 1900.0 * escala), 1: 0.80}).outputs[0]; t.links.new(mez(k, c, lineal("#9db6cc")), b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.95; b.inputs["Specular IOR Level"].default_value = 0.12
    t.links.new(n("ShaderNodeBump", _ent={"Strength": 0.6, "Distance": 0.10, "Height": r(9.0)}).outputs[0], b.inputs["Normal"]); return m


def _agua():
    """Una lámina de agua con su rizo y sus crestas: para ir por ella, no para ver romper una ola."""
    m = material("Agua en marcha", "#1f5064", 0.09); t = m.node_tree; n = nodos(t); co = n("ShaderNodeTexCoord").outputs["Object"]; b = t.nodes["Principled BSDF"]; r = lambda e, d, x: n("ShaderNodeTexNoise", _ent={"Vector": n("ShaderNodeMapping", _ent={"Vector": co, "Scale": (1, x, 1)}).outputs[0], "Scale": e, "Detail": d, "Distortion": 0.4}).outputs[0]
    a = n("ShaderNodeMath", operation="MULTIPLY_ADD", _ent={0: r(0.10, 3.0, 0.5), 1: 3.0, 2: r(0.9, 6.0, 0.7)}).outputs[0]; t.links.new(n("ShaderNodeBump", _ent={"Strength": 0.75, "Distance": 0.35, "Height": a}).outputs[0], b.inputs["Normal"]); t.links.new(n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": n("ShaderNodeMapRange", _ent={"Value": r(0.7, 8.0, 0.6), "From Min": 0.66, "From Max": 0.76}).outputs[0], 6: lineal("#1f5064"), 7: lineal("#cfdee0")}).outputs[2], b.inputs["Base Color"]); return m


def _repite(o, largo, paso):
    m = o.modifiers.new("Repite", "ARRAY"); m.count = max(1, int(largo / paso)); m.use_relative_offset = False; m.use_constant_offset = True; m.constant_offset_displace = (paso, 0, 0); return o


def _a_lo_largo(n, col, contorno, largo, x0, mat):
    """Un perfil (y, z) estirado a lo largo del camino."""
    return perfil(n, col, contorno, largo, (x0 + largo / 2, 0, 0), mat, canto=0)


def _via(col, x0, largo, y):
    """El balasto, las traviesas, los carriles y los postes del telégrafo."""
    gr, hi, ma, br = material("Balasto", "#7d776f", 0.95, relieve=1.0, escala=34, desgaste=0.3), material("Carril", "#6b5a4e", 0.4, 0.8, desgaste=0.3), material("Traviesa", "#54412f", 0.9, relieve=0.6, escala=12), material("Carril pulido", "#b9bcc0", 0.22, 1.0)
    r = [_a_lo_largo("Balasto", col, [(-2.9, -0.62), (-1.75, -0.20), (1.75, -0.20), (2.9, -0.62)], largo, x0, gr), _repite(caja("Traviesas", col, (0.24, 2.5, 0.16), (x0, 0, -0.21), ma, canto=0), largo, 0.62)]
    for s in (-0.75, 0.75): r += [caja("Carril", col, (largo, 0.07, 0.13), (x0 + largo / 2, s, -0.075), hi, canto=0), caja("Carril pulido", col, (largo, 0.05, 0.012), (x0 + largo / 2, s, -0.006), br, canto=0)]
    po = GE.junta("Postes", col, [tubo("p", col, [(0, 0, -0.9), (0, 0, 6.8)], [0.13, 0.085], ma, 8), *[caja("c", col, (0.10, 1.7, 0.11), (0, 0, z), ma, canto=0) for z in (6.0, 6.4)]]); po.location = (x0, 7.6, 0); r.append(_repite(po, largo, 40.0)); t = np.linspace(0, 40.0, 9)
    for d, z in ((-0.7, 6.08), (0.7, 6.08), (0.3, 6.48)): r.append(_repite(tubo("Cables", col, [(x0 + a, 7.6 + d, z - 0.8 * np.sin(np.pi * a / 40.0)) for a in t], 0.016, material("Cable", "#23262a", 0.5), 5), largo, 40.0))
    return r


def _carretera(col, x0, largo, y):
    """Dos carriles con su raya, sus bordes, el arcén de tierra y los hitos."""
    a, b, c = material("Asfalto en marcha", "#4a4b4d", 0.88, relieve=0.4, escala=30, desgaste=0.15), material("Raya blanca", "#e2e0d8", 0.6, desgaste=0.2), material("Arcén", "#8d7a5e", 0.95, relieve=0.6, escala=20); s = lambda n, y0, y1, z, m: _a_lo_largo(n, col, [(y + y0, z - 0.4), (y + y0, z), (y + y1, z), (y + y1, z - 0.4)], largo, x0, m)
    return [s("Arcén", -5.2, 5.2, -0.045, c), s("Asfalto", -3.8, 3.8, 0.0, a), *[s("Borde", k - 0.06, k + 0.06, 0.006, b) for k in (-3.5, 3.5)], _repite(caja("Raya", col, (4.0, 0.13, 0.012), (x0, y, 0.004), b, canto=0), largo, 11.0), *[_repite(caja("Hito", col, (0.10, 0.14, 1.0), (x0, y + k, 0.42), b, canto=0), largo, 30.0) for k in (-4.6, 4.6)]]


def _camino(col, x0, largo, y):
    c, h = material("Tierra de camino", "#9a7a55", 0.95, relieve=0.8, escala=9), material("Rodada", "#80623f", 0.95, relieve=0.8, escala=14); return [_a_lo_largo("Camino", col, [(-2.0, -0.4), (-1.7, 0.0), (1.7, 0.0), (2.0, -0.4)], largo, x0, c), *[_a_lo_largo("Rodada", col, [(s - 0.22, -0.2), (s - 0.22, 0.008), (s + 0.22, 0.008), (s + 0.22, -0.2)], largo, x0, h) for s in (-0.8, 0.8)]]


def mundo(col, por, pisa, corre, paisaje="campo verde", semilla=7):
    """El camino, el campo con sus árboles y las lomas del fondo, colgados de un Empty que es el que se mueve. `corre`: los metros que va a pasar."""
    from variacion import limpio
    k = {limpio(x): x for x in PAISAJES}; C = PAISAJES[k.get(limpio(paisaje), "campo verde")]; baja, libre, carril = CAMINOS[por]; P = objeto("Mundo en marcha", None, col); P.location = (0, 0, pisa); az = np.random.default_rng(semilla); e = 4.0 if por == "aire" else 1.0; x0, x1 = -900.0 * e, 2600.0 * e + corre; r = []
    if por == "agua": r = [malla("Agua", [(x0 * 3, -6000, 0), (x1 * 3, -6000, 0), (x1 * 3, 6000, 0), (x0 * 3, 6000, 0)], [(0, 1, 2, 3)], col, mats=[_agua()])]
    else:
        r = {"via": _via, "carretera": _carretera, "camino": _camino}[por](col, x0 * 0.3, x1 - x0 * 0.3, carril) if por != "aire" else []
        def Z(x, y): d = np.abs(y - carril); s = np.clip((d - 260 * e) / (900 * e), 0, 1); return -baja + 1.6 * e * GE.fractal(x, y, 70.0 * e, 3, semilla) * np.clip((d - 14) / 50, 0, 1) + e * s ** 1.4 * (45 + 120 * np.abs(GE.fractal(x, y, 420.0 * e, 6, semilla + 3, crestas=True)))
        def rejilla(n, x, y, mats=(), cuanto=None):
            X, Y = np.meshgrid(x, y); a, b = X.shape; o = malla(n, np.stack([X, Y, Z(X, Y)], -1).reshape(-1, 3), [(j * b + i, j * b + i + 1, (j + 1) * b + i + 1, (j + 1) * b + i) for j in range(a - 1) for i in range(b - 1)], col, mats=mats)
            if cuanto is not None: o.data.attributes.new("cuanto", "FLOAT", "POINT").data.foreach_set("value", np.clip(cuanto(X, Y), 0, 1).ravel())
            return o
        u = np.linspace(-1, 1, 121); r.append(rejilla("Campo", np.linspace(x0, x1, 260), carril + np.sign(u) * np.abs(u) ** 2.2 * 1500 * e, [_tierra("Campo en marcha", C, e)]))
        # árboles: cada clase, una malla que se repite; en bosquecillos, y nunca encima del camino
        fuera = 15.0 if por != "aire" else 0.0
        for i, (h, c, e_) in enumerate(zip((7.0, 5.0, 9.0), C[4], ("roble", "frutal", "arce"))):
            a = GE.arbol(col, (0, 0, -9000), h, az, c, e_, True)
            r.append(s := rejilla(f"Siembra {i}", np.linspace(x0 * 0.4, x1 * 0.55, 150), carril + np.linspace(-420, 420, 90) * min(e, 2.0), cuanto=lambda X, Y: np.where(np.abs(Y - carril) < fuera, 0, 0.05 + 1.6 * np.clip(GE.fractal(X, Y, 85.0, 3, semilla + 11 + i) - 0.10, 0, 1)) * np.clip(1.6 - np.abs(Y - carril) / (330 * min(e, 2.0)) + 0.7 * GE.fractal(X, Y, 160.0, 3, semilla + 31), 0, 1))); GE.reparte(s, a, 0.012 * C[5], (0.7, 1.35), 0.06, False, semilla=semilla + i)
        if libre and C[5] > 0.2:               # la hierba de al lado del camino, que es la que se ve cuando el dron llega; donde no crecen árboles, tampoco
            q = GE.mata(col, "Hierba de la cuneta", 0.45, 20, (C[0], C[1]), az)
            for lado in (-1, 1): r.append(s := rejilla("Cuneta", np.arange(-40, corre + 90, 4.0), np.sort(carril + lado * (libre + np.linspace(0, 13, 8))))); GE.reparte(s, q, 1.3, (0.6, 1.5), 0.15, False, semilla=semilla + 20 + lado)
    for o in r: o.parent = P
    return P


# ---- los vehículos que se hacen aquí: el frente hacia +x, las ruedas (o la línea de flotación) en z = 0
def _largo(n, col, contorno, ancho, sitio, mat, canto=0.03): return perfil(n, col, [(-x, z) for x, z in contorno], ancho, sitio, mat, (0, 0, 90), canto)      # un contorno (x, z), con `ancho` de lado a lado
def _bogies(col, xs, ne): return [torno("r", col, [(0, -0.07), (0.45, -0.07), (0.45, 0.0), (0.50, 0.0), (0.50, 0.07), (0, 0.07)], (x + d, y, 0.46), ne, (90, 0, 0), 24) for x in xs for d in (-0.9, 0.9) for y in (-0.75, 0.75)] + [caja("b", col, (2.9, 0.16, 0.34), (x, s * 1.0, 0.55), ne) for x in xs for s in (-1, 1)]
def _hierro(): return material("Hierro de tren", "#2f3336", 0.55, 0.6, desgaste=0.4)
def _pinta(c, d=0.4): return material("Pintura de vagón " + c, c, 0.5, desgaste=d, capa=0.15, escala=2.5)


def _locomotora(col, color="#2b5a78"):
    P, F, N, A, V = _pinta(color, 0.25), _pinta("#d8a126", 0.3), _hierro(), material("Rejilla de locomotora", "#3c4348", 0.6, 0.5), material("Cristal oscuro", "#1c2a33", 0.06, capa=1.0); L = 17.0; q = [caja("bastidor", col, (L, 2.9, 0.42), (0, 0, 1.22), N), caja("franja", col, (L - 0.1, 2.93, 0.14), (0, 0, 1.36), F, canto=0), caja("capó", col, (10.6, 2.1, 2.05), (-2.7, 0, 2.45), P, canto=0.10), _largo("cabina", col, [(2.7, 1.4), (5.6, 1.4), (5.6, 2.9), (5.35, 4.05), (2.7, 4.05)], 2.9, (0, 0, 0), P, 0.06), _largo("morro", col, [(5.6, 1.4), (8.1, 1.4), (8.1, 2.3), (7.6, 2.65), (5.6, 2.75)], 2.2, (0, 0, 0), P, 0.10), caja("techo", col, (3.1, 3.0, 0.10), (4.1, 0, 4.08), N), caja("depósito", col, (4.2, 2.5, 0.72), (0, 0, 0.72), N, canto=0.12), caja("banda", col, (10.7, 2.13, 0.42), (-2.7, 0, 1.95), F, canto=0.02)]
    q += [caja("luna", col, (0.03, 1.05, 0.72), (5.54, s * 0.68, 3.40), V, (0, -12, 0)) for s in (-1, 1)] + [caja("ventanilla", col, (1.3, 0.03, 0.75), (4.1, s * 1.46, 3.35), V) for s in (-1, 1)] + [cilindro("ventilador", col, 0.62, 0.16, (x, 0, 3.52), N, lados=28) for x in (-6.8, -5.2, -3.6)] + [caja("escape", col, (0.7, 0.35, 0.35), (-1.2, 0, 3.60), N)] + [caja("rejilla", col, (1.9, 0.03, 0.9), (x, s * 1.06, 2.75), A) for x in (-6.6, -4.4) for s in (-1, 1)] + [caja("puerta", col, (0.70, 0.03, 1.25), (x, s * 1.06, 2.75), P, canto=0.02) for x in np.arange(-2.6, 2.2, 0.8) for s in (-1, 1)] + [tubo("baranda", col, [(-8.2, s * 1.38, 2.42), (2.6, s * 1.38, 2.42)], 0.022, F, 8) for s in (-1, 1)] + [tubo("pie", col, [(x, s * 1.38, 1.42), (x, s * 1.38, 2.42)], 0.018, F, 6) for x in np.arange(-8.2, 2.7, 1.35) for s in (-1, 1)] + [cilindro("faro", col, 0.13, 0.08, (8.12, s * 0.30, 2.05), material("Faro de tren", "#fff1cf", 0.2, luz=8.0), (0, 90, 0)) for s in (-1, 1)] + [_largo("quitapiedras", col, [(8.1, 0.25), (8.75, 0.25), (8.5, 1.1), (8.1, 1.1)], 2.6, (0, 0, 0), F, 0.02)]
    return GE.junta("Locomotora", col, q + _bogies(col, (-5.6, 5.4), N)), L + 0.9


def _vagon(col, clase, color, az):
    """cerrado, cisterna, troncos, tolva o contenedor."""
    N, P, M = _hierro(), _pinta(color), material("Madera de vagón", "#8b6b49", 0.85, relieve=0.4, escala=7, desgaste=0.3); L = 13.0; q = [caja("bastidor", col, (L, 2.7, 0.34), (0, 0, 1.10), N)]
    if clase == "cisterna": q += [torno("tanque", col, [(0, -6.0), (0.9, -5.85), (1.38, -5.4), (1.38, 5.4), (0.9, 5.85), (0, 6.0)], (0, 0, 2.55), P, (0, 90, 0), 40), cilindro("domo", col, 0.55, 0.6, (0, 0, 4.0), P, lados=24), caja("pasarela", col, (7.0, 0.7, 0.05), (0, 0, 3.98), N), *[torno("cincho", col, [(1.385, -0.05), (1.42, -0.05), (1.42, 0.05), (1.385, 0.05)], (x, 0, 2.55), N, (0, 90, 0), 40) for x in (-4.2, -1.4, 1.4, 4.2)]]
    elif clase == "troncos": q += [cilindro("tronco", col, az.uniform(0.21, 0.27), 11.6 + az.uniform(-0.5, 0.5), (az.uniform(-0.2, 0.2), -1.02 + 0.51 * j + 0.25 * (i % 2), 1.55 + 0.44 * i), M, (0, 90, 0), 14) for i in range(4) for j in range(5 - i % 2)] + [caja("telero", col, (0.12, 0.10, 2.0), (x, s * 1.33, 2.2), N) for x in (-5, -1.7, 1.7, 5) for s in (-1, 1)]
    elif clase == "tolva": q += [_largo("costado", col, [(-6.2, 3.35), (-5.6, 1.35), (5.6, 1.35), (6.2, 3.35)], 0.09, (0, s * 1.38, 0), P, 0.01) for s in (-1, 1)] + [caja("testera", col, (0.09, 2.8, 2.1), (s * 5.88, 0, 2.33), P, (0, 16 * s, 0)) for s in (-1, 1)] + [caja("costilla", col, (0.10, 0.10, 1.95), (x, s * 1.46, 2.34), P) for x in np.arange(-4.9, 5, 1.4) for s in (-1, 1)] + [bulto("carbón", col, 1.0, (x, 0, 2.75), material("Carbón", "#1f1f21", 0.7, relieve=1.0, escala=9), az, 0.10, (2.3, 1.28, 0.95)) for x in (-3.6, 0, 3.6)]
    elif clase == "contenedor": q += [caja("contenedor", col, (l, 2.44, 2.6), (x, 0, 2.60), _pinta(c), canto=0.03) for l, x, c in ((6.0, -3.1, color), (6.0, 3.1, "#b56a2e"))] + [caja("nervio", col, (0.08, 2.50, 2.4), (x, 0, 2.60), N if i % 7 == 0 else P if x < 0 else _pinta("#b56a2e"), canto=0.01) for i, x in enumerate(np.arange(-5.95, 6.0, 0.43)) if abs(x) > 0.2]
    else: q += [caja("caja", col, (12.6, 2.9, 2.85), (0, 0, 2.70), P, canto=0.05), caja("techo", col, (12.8, 3.0, 0.12), (0, 0, 4.18), N, canto=0.04), caja("puerta", col, (2.6, 3.0, 2.4), (0, 0, 2.62), _pinta("#4b4f52"), canto=0.02)] + [caja("nervio", col, (0.09, 2.98, 2.75), (x, 0, 2.70), P, canto=0.02) for x in np.arange(-6.0, 6.1, 0.92) if abs(x) > 1.4]
    return GE.junta("Vagón " + clase, col, q + _bogies(col, (-4.4, 4.4), N)), L + 0.8


def tren(ob, desde=None, vagones=("cerrado", "cisterna", "troncos", "contenedor", "tolva"), pisa=0.0, color="#2b5a78", carril=0.0):
    """Los vagones, de atrás adelante, y la locomotora delante. `desde`: la x donde engancha el último (para seguir un vagón modelado para el vídeo); sin decirla, el tren
    queda centrado. Devuelve sus objetos."""
    col, az = ob.col("Tren"), np.random.default_rng(5); colores = ("#7c3f2c", "#5f6b70", "#46614a", "#2f6a72", "#6a5a48"); r = [_vagon(col, c, colores[i % 5], az) for i, c in enumerate(vagones)] + [_locomotora(col, color)]; x = -sum(l for _, l in r) / 2 if desde is None else desde
    for o, l in r: o.location = (x + l / 2, 0, pisa); x += l
    en = [caja("Enganche", col, (1.1, 0.22, 0.20), (o.location.x - l / 2, 0, pisa + 1.0), _hierro()) for o, l in r]; return [o for o, _ in r] + en


def _autobus(ob):
    col = ob.col("Autobús"); P, V, N, B = material("Pintura de autobús", "#d9dcd6", 0.3, desgaste=0.1, capa=0.8), material("Cristal oscuro", "#1c2a33", 0.06, capa=1.0), material("Plástico negro", "#1d1e20", 0.5), material("Banda de autobús", "#1f7a8c", 0.35, capa=0.6); L = 11.6
    q = [_largo("caja", col, [(-L / 2, 0.38), (L / 2, 0.38), (L / 2 + 0.12, 1.3), (L / 2 - 0.12, 3.0), (L / 2 - 0.4, 3.15), (-L / 2, 3.15)], 2.5, (0, 0, 0), P, 0.10), caja("banda", col, (L - 0.2, 2.53, 0.30), (0, 0, 0.98), B, canto=0.01), caja("lunas", col, (L - 1.3, 2.53, 0.92), (-0.35, 0, 2.05), V, canto=0.02), _largo("parabrisas", col, [(L / 2 + 0.06, 1.35), (L / 2 + 0.14, 1.35), (L / 2 - 0.08, 2.85), (L / 2 - 0.2, 2.85)], 2.2, (0, 0, 0), V, 0.01), caja("aire", col, (3.0, 1.7, 0.26), (-1.5, 0, 3.26), P, canto=0.06)] + [caja("montante", col, (0.09, 2.56, 0.95), (x, 0, 2.05), P, canto=0.01) for x in np.arange(-4.3, 5.0, 1.55)] + [caja("faro", col, (0.08, 0.42, 0.18), (L / 2 + 0.06, s * 0.88, 0.78), material("Faro", "#fff1cf", 0.2, luz=3.0)) for s in (-1, 1)] + [caja("luna trasera", col, (0.03, 1.9, 0.85), (-L / 2 - 0.01, 0, 2.15), V, canto=0.01)] + [caja("piloto", col, (0.04, 0.22, 0.40), (-L / 2 - 0.02, s * 1.02, 1.1), material("Piloto", "#c0201c", 0.25, luz=0.7)) for s in (-1, 1)]
    return [GE.junta("Autobús", col, q + [cilindro("rueda", col, 0.50, 0.32, (x, s * 1.12, 0.50), N, (90, 0, 0), 32) for x in (-3.4, 3.7) for s in (-1, 1)] + [cilindro("llanta", col, 0.28, 0.34, (x, s * 1.12, 0.50), P, (90, 0, 0), 24) for x in (-3.4, 3.7) for s in (-1, 1)])]


def _barco(ob, L=16.0):
    """Un pesquero: casco con su proa, cubierta, puente, mástil, y la estela detrás. A otro largo, `L`, crece entero."""
    col = ob.col("Barco"); e = L / 16.0; C, B, M, V, N = material("Casco", "#24506e", 0.4, desgaste=0.4, capa=0.4), material("Blanco de barco", "#e6e4dc", 0.45, desgaste=0.3), material("Cubierta", "#9a7650", 0.8, relieve=0.3, escala=8), material("Cristal oscuro", "#1c2a33", 0.06, capa=1.0), _hierro()
    xs = np.linspace(-8, 8, 25); w = 2.35 * np.clip(1 - np.clip((xs - 1) / 7.05, 0, 1) ** 2.3, 0.01, 1) * np.where(xs < -5, 0.88 + 0.04 * (xs + 8), 1); al = 1.5 + 1.1 * np.clip((xs + 1) / 9, 0, 1) ** 2; an = np.linspace(0, np.pi, 15); vs = [(x + 0.7 * (z := -1.1 + (a + 1.1) * (1 - np.sin(t)) ** 0.8) / 2 * (x > 5), -b * np.cos(t) * (0.72 + 0.28 * (1 - np.sin(t))), z) for x, b, a in zip(xs, w, al) for t in an]; k = len(an)
    q = [malla("casco", vs, [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for i in range(24) for j in range(k - 1)] + [tuple(range(k))], col, mats=[C]), malla("cubierta", [(x, s * b * 0.97, a - 0.55) for x, b, a in zip(xs, w, al) for s in (-1, 1)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(24)], col, mats=[M])] + [tubo("regala", col, [(x + 0.7 * a / 2 * (x > 5), s * b, a) for x, b, a in zip(xs, w, al)], 0.09, B, 10) for s in (-1, 1)]
    q += [caja("puente", col, (3.2, 2.7, 2.3), (-3.6, 0, 2.05), B, canto=0.08), caja("techo", col, (3.7, 3.0, 0.12), (-3.5, 0, 3.26), B, canto=0.04), caja("lunas", col, (3.24, 2.74, 0.62), (-3.6, 0, 2.62), V, canto=0.02), tubo("mástil", col, [(-1.2, 0, 1.0), (-1.2, 0, 6.6)], [0.09, 0.05], B, 12), tubo("pluma", col, [(-1.1, 0, 2.2), (3.4, 0, 5.0)], 0.05, B, 10), *[tubo("jarcia", col, [(-1.2, 0, 6.4), p], 0.012, N, 5) for p in ((7.4, 0, 2.5), (-7.6, 1.6, 1.5), (-7.6, -1.6, 1.5))], *[cilindro("boya", col, 0.24, 0.16, (x, -2.36, 1.25), material("Boya", "#e2792b", 0.6), (90, 0, 0), 20) for x in (-1, 1.5)], caja("cajas", col, (1.6, 1.4, 0.7), (2.6, 0, 1.35), M)]
    b = GE.junta("Barco", col, q); b.scale = (e, e, e); es = material("Estela", "#e3ecec", 0.5)
    if not es.get("estela"):      # se deshace hacia atrás y hacia los lados
        es["estela"] = 1; t = es.node_tree; n = nodos(t); s = n("ShaderNodeSeparateXYZ", _ent={"Vector": n("ShaderNodeTexCoord").outputs["UV"]}).outputs; r = n("ShaderNodeTexNoise", _ent={"Vector": n("ShaderNodeTexCoord").outputs["Object"], "Scale": 0.9, "Detail": 7.0}).outputs[0]; f = n("ShaderNodeMath", operation="MULTIPLY", _ent={0: n("ShaderNodeMapRange", _ent={"Value": r, "From Min": 0.42, "From Max": 0.62}).outputs[0], 1: s["Y"]}).outputs[0]; t.links.new(f, t.nodes["Principled BSDF"].inputs["Alpha"])
    m = 26; o = malla("Estela del barco", [(-6.5 * e - 70 * e * u, s * e * (1.9 + 5.5 * u) * a, 0.03) for u in np.linspace(0, 1, m) for s, a in ((-1, 1.0), (-1, 0.55), (1, 0.55), (1, 1.0))], [(4 * i + j, 4 * i + j + 1, 4 * i + j + 5, 4 * i + j + 4) for i in range(m - 1) for j in range(3)], col, mats=[es]); uv = o.data.uv_layers.new(name="UV"); [setattr(uv.data[l.index], "uv", (0, (1 - (l.vertex_index // 4) / (m - 1)) ** 1.3)) for l in o.data.loops]; o["fuera"] = 1; return [b, o]


def _avion(ob):
    """Un bimotor de pasajeros."""
    col = ob.col("Avión"); B, A, V, N = material("Blanco de avión", "#eceeee", 0.25, capa=0.8, desgaste=0.05), material("Azul de avión", "#1d4f86", 0.3, capa=0.8), material("Cristal oscuro", "#1c2a33", 0.06, capa=1.0), material("Gris de motor", "#8d9499", 0.35, 0.7); r = 1.95
    q = [torno("fuselaje", col, [(0, -17), (0.35, -16.6), (1.0, -13.5), (r, -8), (r, 12), (1.75, 14), (1.2, 15.8), (0.55, 16.8), (0, 17.1)], (0, 0, 0), B, (0, 90, 0), 48), caja("raya", col, (24, 2 * r + 0.02, 0.32), (0.5, 0, -0.35), A, canto=0), caja("cabina", col, (1.3, 1.9, 0.5), (14.7, 0, 0.92), V, (0, 28, 0), 0.08)] + [caja("ventanilla", col, (0.26, 2 * r + 0.03, 0.36), (x, 0, 0.42), V, canto=0.06) for x in np.arange(-9, 12, 0.85)]
    def ala(n, c0, c1, y1, x0, x1, z0, z1, g, m, s): p = [(x0, 0, z0), (x0 - c0, 0, z0), (x1 - c1, y1, z1), (x1, y1, z1)]; v = [(x, s * y, z + d * g * (1 if y < 1 else 0.35)) for d in (-1, 1) for x, y, z in p]; return malla(n, v, [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], col, mats=[m])
    for s in (-1, 1): q += [ala("ala", 6.2, 1.6, 17.0, 4.0, -4.4, -0.9, 0.7, 0.36, B, s), ala("estabilizador", 3.0, 1.2, 6.2, -12.6, -15.2, 0.6, 0.9, 0.14, B, s), torno("motor", col, [(0.75, -1.9), (1.05, -1.2), (1.12, 1.2), (0.95, 1.75), (0.80, 1.7), (0.78, 0.6), (0, 0.6)], (3.4, s * 5.6, -1.9), N, (0, 90, 0), 32), caja("pilón", col, (2.4, 0.22, 1.0), (1.9, s * 5.6, -0.8), B)]
    q.append(_largo("deriva", col, [(-11.2, 1.2), (-14.6, 6.8), (-16.6, 6.8), (-16.4, 0.8)], 0.30, (0, 0, 0), A, 0.05)); o = GE.junta("Avión", col, q); [setattr(p, "use_smooth", False) for p in o.data.polygons if p.area > 4]; return [o]


MODELOS = {"tren": tren, "autobus": _autobus, "barco": _barco, "lancha": lambda ob: _barco(ob, 7.0), "avion": _avion}


# ---- ponerlo en marcha
def solo(ob, cosas, de, hasta, al_reves=False):
    """Esos objetos (y lo que cuelga de ellos) se pintan solo entre esos dos momentos; `al_reves`, en todos menos en esos. Lo que no se pinta no cuesta."""
    a, b = (max(1, 1 + int(round(ob.t(x) * CA.FPS))) for x in (de, hasta)); todas = dict.fromkeys(y for x in cosas for y in (x, *x.children_recursive))
    for o in todas:
        o["solo"] = [a, b, int(al_reves)]      # para que las cámaras de los demás planos no lo esquiven (encuadre.py)
        for k, v in ((1, not al_reves), (a, al_reves), (b, not al_reves)):
            if k == a == 1 and v != al_reves: continue      # empieza con el plano: no hay un antes
            o.hide_render = v; o.keyframe_insert("hide_render", frame=k)


def marcha(ob, que, por=None, vel=None, paisaje="campo verde", pisa=0.0, durante=None, en_vez_de=(), semilla=7):
    """Pone en marcha `que`: un nombre, un objeto o una lista de objetos. Devuelve el Empty al que apunta la toma aérea (`"a": V`).

    por          vía, carretera, camino, agua o aire; y `vel`, metros por segundo. Sin decirlos, los de ese vehículo
    paisaje      uno de PAISAJES · pisa   la z de los carriles, de la carretera o del agua
    durante      (desde, hasta): el mundo solo está en ese rato, el de la toma aérea; `en_vez_de`, los objetos del decorado de siempre, que en ese rato se quitan"""
    from variacion import limpio
    k = VE.busca(que) if isinstance(que, str) else ""; col = ob.col("En marcha"); d = VE.VEHICULOS.get(k, {}); por = limpio(por or d.get("por") or "carretera"); vel = float(vel or d.get("vel") or 14)
    if por not in CAMINOS: raise ValueError(f"no se puede ir por «{por}»: hay {', '.join(CAMINOS)}")
    if isinstance(que, str):
        if k in MODELOS: cosas = MODELOS[k](ob)
        else: cosas = [ob.pon(que, (0, 0, 0), 90)]
        for o in cosas: o.location.z += pisa
    else: cosas = list(que) if isinstance(que, (list, tuple)) else [que]
    bpy.context.view_layer.update(); q = np.array([EN._caja(o) for o in cosas if not o.get("fuera")]); lo, hi = q[:, 0].min(0), q[:, 1].max(0); V = objeto("Vehículo en marcha", None, col); V["caja"] = [float(x) for x in (*lo, *hi)]; V["vel"] = vel
    if isinstance(que, str):      # lo que se hace aquí se mece un poco: el traqueteo, o el agua
        for o in cosas: o.parent = V
        t = np.arange(0, ob.total / CA.FPS + 0.2, 0.1); az = np.random.default_rng(3); a, w = {"agua": (0.10, 0.45), "aire": (0.25, 0.15)}.get(por, (0.0, 0.0))
        if a: CA.clave(V, "location", list(zip(t.tolist(), (a * np.sin(2 * np.pi * w * t)).tolist())), indice=2); CA.clave(V, "rotation_euler", [(x, (0.02 * np.sin(2.1 * w * 2 * x), 0.018 * np.sin(2 * np.pi * w * x + 1), 0)) for x in t.tolist()])
        else: CA.clave(V, "location", list(zip(t.tolist(), (0.006 * az.normal(0, 1, len(t))).tolist())), indice=2)
    a, b = (0.0, ob.total / CA.FPS) if durante is None else (ob.t(durante[0]), ob.t(durante[1])); T = b - a + 0.2; P = mundo(col, por, pisa, vel * T, paisaje, semilla); CA.clave(P, "location", [(a, 0.0), (a + T, -vel * T)], "LINEAR", indice=0)
    if durante is not None: solo(ob, [P, *(o for o in cosas if o.get("fuera"))], *durante); en_vez_de and solo(ob, en_vez_de, *durante, al_reves=True)
    return V
