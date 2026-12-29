"""Generadores: piezas del mundo hechas con medidas, no sacadas de un catálogo. El guion de cada vídeo (`ejemplos/*.py`) los llama con lo
que pide su texto, y combina con `cambios.py` para que las cosas se armen, se deshagan o se conviertan en otras delante de la cámara.

Todos devuelven los objetos sueltos (o en trozos) para poder animarlos uno a uno. Medidas en metros; z arriba; los puentes van a lo
largo de y. Lo que se repite comparte malla: mil trozos pesan como uno."""
import bpy
import numpy as np

from comun import lineal, malla, nodos, objeto, suave
from formas import bulto, caja, cilindro, hueco, material, perfil, torno, tubo  # noqa: F401   (todas: un guion las usa como GE.torno, GE.perfil…)


# ---- herramientas
def junta(nombre, col, os, padre=None):
    """Varias piezas en una sola malla (con sus modificadores ya aplicados), con el origen en el suelo de la escena."""
    import bmesh
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new(); mats = []
    for o in os:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); b = len(bm.faces); suyos = [m for m in me.materials]
        for m in suyos: m in mats or mats.append(m)
        bm.from_mesh(me); bm.faces.ensure_lookup_table()
        for f in bm.faces[b:]: f.material_index = mats.index(suyos[min(f.material_index, len(suyos) - 1)])
        bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free(); [me.materials.append(m) for m in mats]
    for o in os: bpy.data.objects.remove(o)
    return objeto(nombre, me, col, padre)


def copia(o, col, sitio, giro=0.0, escala=(1, 1, 1)):
    c = o.copy(); col.objects.link(c); c.location = sitio; c.rotation_euler = (0, 0, giro); c.scale = escala; return c


def ruido2(x, y, semilla=0):
    """Ruido suave de dos dimensiones, de -1 a 1, repetible."""
    t = np.random.default_rng(semilla).random((256, 256)) * 2 - 1; i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - i, y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v); g = lambda a, b: t[a % 256, b % 256]
    return (g(i, j) * (1 - u) + g(i + 1, j) * u) * (1 - v) + (g(i, j + 1) * (1 - u) + g(i + 1, j + 1) * u) * v


def fractal(x, y, escala, octavas=6, semilla=0, crestas=False):
    s, a, t = np.zeros_like(x, float), 1.0, 0.0
    for o in range(octavas): n = ruido2(x / escala * 2 ** o + 17.3 * o, y / escala * 2 ** o - 9.1 * o, semilla + o); s += a * ((1 - 2 * np.abs(n)) if crestas else n); t += a; a *= 0.5
    return s / t


# ---- la ciudad
def pasarela(col, y0, y1, ancho=3.0, paso=1.0):
    """Puente peatonal de hormigón con baranda de acero. Devuelve (losas, barandas): un trozo cada `paso` metros, y cada losa en dos
    mitades, para que el suelo pueda abrirse bajo los pies."""
    ho, ac, os = material("Hormigón de la pasarela", "#8f8d88", 0.85, relieve=0.25, escala=14, desgaste=0.2), material("Acero cepillado", "#b9bdc2", 0.32, 0.9), material("Acero oscuro", "#5a5f66", 0.45, 0.8); g = paso / 2
    lo = junta("Losa", col, [caja("l", col, (ancho / 2 - 0.004, paso - 0.012, 0.20), (0, 0, -0.102), ho, canto=0.008), caja("b", col, (0.22, paso, 0.35), (0.25, 0, -0.38), ho, canto=0.02)])
    ba = [tubo("t", col, [(0, -g, 1.06), (0, g, 1.06)], 0.048, ac, 16), tubo("t", col, [(0, -g, 0.62), (0, g, 0.62)], 0.026, ac, 12), tubo("t", col, [(0, -g, 0.14), (0, g, 0.14)], 0.020, ac, 10), caja("p", col, (0.035, 0.09, 1.02), (0, 0, 0.52), os, canto=0.006), caja("z", col, (0.14, paso * 0.9, 0.12), (0, 0, 0.05), ho, canto=0.02)] + [tubo("v", col, [(0, y, 0.14), (0, y, 0.62)], 0.009, ac, 8) for y in np.linspace(-g, g, 9)[:-1] if abs(y) > 0.03]
    ba = junta("Baranda", col, ba); ys = np.arange(y0 + g, y1, paso); losas = [copia(lo, col, (s * ancho / 4, y, 0), 0 if s > 0 else np.pi) for y in ys for s in (-1, 1)]; bar = [copia(ba, col, (s * (ancho / 2 - 0.1), y, 0)) for y in ys for s in (-1, 1)]; bpy.data.objects.remove(lo); bpy.data.objects.remove(ba); return losas, bar


def _fachada(nombre, color, luz):
    """Muro con ventanas hechas en el material: a cada una le toca, por su sitio, estar encendida o no, y su tono."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True; t = m.node_tree; n = nodos(t); b = t.nodes["Principled BSDF"]; mat = lambda op, *a: n("ShaderNodeMath", operation=op, _ent=dict(enumerate(a))).outputs[0]
    co = n("ShaderNodeSeparateXYZ", _ent={"Vector": n("ShaderNodeTexCoord").outputs["Object"]}).outputs; N = n("ShaderNodeSeparateXYZ", _ent={"Vector": n("ShaderNodeNewGeometry").outputs["True Normal"]}).outputs; h = n("ShaderNodeMix", data_type="FLOAT", _ent={"Factor": mat("GREATER_THAN", mat("ABSOLUTE", N["X"]), 0.5), 2: co["X"], 3: co["Y"]}).outputs[0]
    u, v = mat("DIVIDE", h, 1.5), mat("DIVIDE", co["Z"], 2.9); den = lambda x, a, z: mat("MULTIPLY", mat("GREATER_THAN", mat("FRACT", mat("ADD", x, 500.0)), a), mat("LESS_THAN", mat("FRACT", mat("ADD", x, 500.0)), z)); ven = mat("MULTIPLY", mat("MULTIPLY", den(u, 0.20, 0.80), den(v, 0.30, 0.80)), mat("LESS_THAN", mat("ABSOLUTE", N["Z"]), 0.5))
    az = n("ShaderNodeTexWhiteNoise", noise_dimensions="4D", _ent={"Vector": n("ShaderNodeCombineXYZ", _ent={"X": mat("FLOOR", u), "Y": mat("FLOOR", v), "Z": mat("GREATER_THAN", mat("ABSOLUTE", N["X"]), 0.5)}).outputs[0], "W": n("ShaderNodeObjectInfo").outputs["Random"]}).outputs; enc = mat("MULTIPLY", ven, mat("LESS_THAN", az["Value"], luz))
    L = t.links.new; c = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": ven, 6: lineal(color), 7: lineal("#1d2935")}).outputs[2]; L(c, b.inputs["Base Color"]); L(n("ShaderNodeMix", data_type="FLOAT", _ent={"Factor": ven, 2: 0.85, 3: 0.12}).outputs[0], b.inputs["Roughness"]); ca = n("ShaderNodeValToRGB", _ent={"Fac": n("ShaderNodeSeparateColor", _ent={"Color": az["Color"]}).outputs[1]}); e = ca.color_ramp.elements; e[0].color, e[1].color = lineal("#ff9f45"), lineal("#ffdca0"); L(ca.outputs[0], b.inputs["Emission Color"]); L(mat("MULTIPLY", enc, mat("ADD", 0.5, mat("MULTIPLY", az["Value"], 3.0))), b.inputs["Emission Strength"]); L(n("ShaderNodeBump", _ent={"Strength": 1.0, "Distance": 0.12, "Height": mat("SUBTRACT", 1.0, ven)}).outputs[0], b.inputs["Normal"]); m.cycles.emission_sampling = "NONE"; return m      # se ven encendidas, pero no cuentan como luces: cientos de ventanas alumbrando cuestan mucho y no se nota


def barrio(col, sitios, suelo, az, luz=0.45):
    """Edificios en `sitios` [(x, y)], cada uno con su planta, su altura y su color. Nacen con el origen en el suelo: pueden hundirse."""
    m = [_fachada(f"Fachada {i}", c, luz) for i, c in enumerate(("#8c5a4a", "#b8ab98", "#737d84", "#a08c78", "#8b9490"))]; cu = material("Cubierta", "#5b5f63", 0.9); r = []
    for x, y in sitios:
        a, f, h = az.uniform(7, 12), az.uniform(7, 12), az.uniform(8, 24); o = junta("Edificio", col, [caja("e", col, (a, f, h), (0, 0, h / 2), m[int(az.integers(5))], canto=0), caja("c", col, (a + 0.4, f + 0.4, 0.5), (0, 0, h), cu, canto=0.03), caja("k", col, (a * 0.3, f * 0.3, 2.2), (a * 0.15, 0, h + 1.2), cu, canto=0.03)]); o.location = (x, y, suelo); r.append(o)
    return r


def farolas(col, sitios, alto=5.0, watios=260.0):
    """Farolas de brazo, con su luz de verdad. Devuelve (postes, luces)."""
    me, vi = material("Poste", "#6d737a", 0.45, 0.7), material("Lámpara", "#ffe2a8", 0.3, luz=22.0); t = np.linspace(0, 1, 10); r, luces, base = [], [], None
    for x, y, z in sitios:
        s = -np.sign(x) or 1.0; o = junta("Farola", col, [tubo("p", col, [(0, 0, 0), (0, 0, alto * 0.6), (0, 0, alto)], [0.075, 0.065, 0.055], me, 14), tubo("b", col, [(s * 0.9 * np.sin(q * np.pi / 2), 0, alto - 0.25 + 0.45 * np.sin(q * np.pi * 0.62)) for q in t], 0.03, me, 10), bulto("g", col, 0.16, (s * 0.92, 0, alto + 0.12), vi, np.random.default_rng(1), 0.0, (1, 1, 0.75), 3)]); o.location = (x, y, z); r.append(o)
        l = bpy.data.lights.new("Luz de farola", "POINT"); l.energy = watios; l.color = lineal("#ffd08a")[:3]; l.shadow_soft_size = 0.16; q = objeto("Luz de farola", l, col, o); q.location = (s * 0.92, 0, alto - 0.12); luces.append(q)
    return r, luces


def arbol(col, sitio, alto=5.0, az=None, color="#5d7f34"):
    """Tronco que se ramifica y copa de hojas sueltas (repartidas con Geometry Nodes sobre unos bultos)."""
    az = az or np.random.default_rng(3); tr = material("Corteza", "#6a5340", 0.95, relieve=0.8, escala=20); ho = bpy.data.materials.get("Hoja " + color)
    if not ho: ho = material("Hoja " + color, color, 0.55); b = ho.node_tree.nodes["Principled BSDF"]; n = nodos(ho.node_tree); ho.node_tree.links.new(n("ShaderNodeHueSaturation", _ent={"Hue": 0.5, "Value": n("ShaderNodeMapRange", _ent={"Value": n("ShaderNodeObjectInfo").outputs["Random"], "To Min": 0.55, "To Max": 1.45}).outputs[0], "Color": lineal(color)}).outputs[0], b.inputs["Base Color"]); b.inputs["Transmission Weight"].default_value = 0.0; b.inputs["Subsurface Weight"].default_value = 0.2; b.inputs["Subsurface Scale"].default_value = 0.02
    h = alto; tro = [tubo("t", col, [(0, 0, 0), (0.05 * h * az.normal(), 0.03 * h * az.normal(), h * 0.3), (0, 0, h * 0.62)], [0.032 * h, 0.024 * h, 0.014 * h], tr, 12)]; cop = []
    for i in range(7): a = i * 2.4 + az.uniform(0, 0.6); r = h * az.uniform(0.10, 0.26); p = np.array([r * np.cos(a), r * np.sin(a), h * az.uniform(0.58, 0.92)]); tro.append(tubo("r", col, [(0, 0, h * 0.38), p * [0.45, 0.45, 0.8], p], [0.012 * h, 0.008 * h, 0.003 * h], tr, 8)); cop.append(bulto("c", col, h * az.uniform(0.13, 0.19), p, tr, az, 0.10, (1, 1, 0.8), 3))
    t = junta("Tronco", col, tro); c = junta("Copa", col, cop, t); t.location = sitio; hoja = bpy.data.objects.get("Hoja suelta")
    if not hoja: hoja = malla("Hoja suelta", [(0, 0, 0), (0.035, 0.05, 0.012), (0, 0.13, 0), (-0.035, 0.05, 0.012)], [(0, 1, 2, 3)], col); hoja.location = (0, 0, -900)
    H = hoja.copy(); H.data = hoja.data.copy(); H.data.materials.clear(); H.data.materials.append(ho); col.objects.link(H); H.name = "Hoja de " + t.name; reparte(c, H, 260.0 / (alto / 5) ** 2, (0.7, 1.7), cae=1.6, junto=False); return t


def de_una_pieza(t, col):
    """Un árbol con sus hojas ya dentro de la malla: así se copia por el campo sin contar cada hoja en cada fotograma."""
    c = next(o for o in t.children if o.name.startswith("Copa")); g = c.modifiers["Reparte"].node_group; n = nodos(g); s = next(x for x in g.nodes if x.type == "GROUP_OUTPUT"); de = s.inputs[0].links[0].from_socket
    g.links.new(n("GeometryNodeRealizeInstances", _ent={0: de}).outputs[0], s.inputs[0]); return junta("Árbol de una pieza", col, [t, c])


def reparte(o, que, densidad, escala=(0.7, 1.3), cae=0.12, junto=True, empinado=None, factor=None, semilla=0):
    """Geometry Nodes: copias de `que` por toda la superficie de `o`. `empinado`: solo donde la normal mira hacia arriba al menos eso.
    `factor`: nombre de una propiedad del objeto que multiplica el tamaño (de 0 a 1: así crecen)."""
    g = bpy.data.node_groups.new("Reparte " + que.name, "GeometryNodeTree"); g.is_modifier = True; n = nodos(g)
    for io in ("INPUT", "OUTPUT"): g.interface.new_socket("Geometry", in_out=io, socket_type="NodeSocketGeometry")
    a = n("NodeGroupInput"); ent = {"Mesh": a.outputs[0], "Density": densidad, "Seed": semilla}; den = n("GeometryNodeInputNamedAttribute", data_type="FLOAT", _ent={"Name": "cuanto"}); hay = "cuanto" in o.data.attributes
    if hay: ent["Density"] = n("ShaderNodeMath", operation="MULTIPLY", _ent={0: den.outputs[0], 1: densidad}).outputs[0]
    p = n("GeometryNodeDistributePointsOnFaces", _ent=ent); al = n("FunctionNodeRandomValue", data_type="FLOAT_VECTOR", _ent={0: (-cae, -cae, 0), 1: (cae, cae, 6.28), "Seed": semilla + 1}); es = n("FunctionNodeRandomValue", data_type="FLOAT", _ent={2: escala[0], 3: escala[1], "Seed": semilla + 2}).outputs[1]
    if factor: g.interface.new_socket("Tamaño", in_out="INPUT", socket_type="NodeSocketFloat"); es = n("ShaderNodeMath", operation="MULTIPLY", _ent={0: es, 1: n("NodeGroupInput").outputs[1]}).outputs[0]
    i = n("GeometryNodeInstanceOnPoints", _ent={"Points": p.outputs[0], "Instance": n("GeometryNodeObjectInfo", _ent={"Object": que}).outputs["Geometry"], "Rotation": al.outputs[0], "Scale": es}); s = i.outputs[0]
    if junto: j = n("GeometryNodeJoinGeometry"); g.links.new(s, j.inputs[0]); g.links.new(a.outputs[0], j.inputs[0]); s = j.outputs[0]
    g.links.new(s, n("NodeGroupOutput").inputs[0]); m = o.modifiers.new("Reparte", "NODES"); m.node_group = g
    if factor:
        from comun import conductor
        ident = next(s.identifier for s in g.interface.items_tree if s.item_type == "SOCKET" and s.name == "Tamaño"); m[ident] = 1.0; conductor(o, f'modifiers["{m.name}"]["{ident}"]', "x", x=(o, f'["{factor}"]'))
    return m


# ---- el campo
def malla_terreno(nombre, col, lejos, n, altos, mat, potencia=1.9, centro=(0, 0)):
    """Un terreno de lado 2·`lejos`, con más detalle cerca de `centro`. `altos`: una función de altura por estado; el primero es la forma
    de partida, y cada uno de los demás, una Shape Key con su nombre: el suelo pasa de uno a otro."""
    u = np.linspace(-1, 1, n); g = np.sign(u) * np.abs(u) ** potencia * lejos; X, Y = np.meshgrid(g + centro[0], g + centro[1]); fs = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)]; it = iter(altos.items()); _, f0 = next(it); P = lambda f: np.stack([X, Y, f(X, Y)], -1).reshape(-1, 3); o = malla(nombre, P(f0), fs, col, mats=[mat]); o.shape_key_add(name="Basis")
    for k, f in it: q = o.shape_key_add(name=k); q.data.foreach_set("co", P(f).ravel()); q.value = 0
    return o


def suelo_de_montana(nombre="Montaña", de="#55585c"):
    """Hierba dorada en lo tendido, roca en lo empinado, nieve arriba. La propiedad `cambio` del objeto (0 a 1) lo trae desde el color `de`."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True; t = m.node_tree; n = nodos(t); b = t.nodes["Principled BSDF"]; g = n("ShaderNodeNewGeometry").outputs; z = n("ShaderNodeSeparateXYZ", _ent={"Vector": g["Position"]}).outputs["Z"]; nz = n("ShaderNodeSeparateXYZ", _ent={"Vector": g["Normal"]}).outputs["Z"]; ru = lambda e, d=6.0: n("ShaderNodeTexNoise", _ent={"Vector": g["Position"], "Scale": e, "Detail": d, "Roughness": 0.62}).outputs[0]; mat = lambda op, x, y: n("ShaderNodeMath", operation=op, _ent={0: x, 1: y}).outputs[0]; ram = lambda v, x, y: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": v, "From Min": x, "From Max": y}).outputs[0]; mez = lambda f, x, y: n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": f, 6: x, 7: y}).outputs[2]
    r1, r2, r3 = ru(0.05), ru(0.6), ru(5.0, 9.0); hie = mez(ram(r1, 0.35, 0.65), mez(ram(r2, 0.3, 0.7), lineal("#8f7d4b"), lineal("#6c6a3d")), mez(ram(r2, 0.3, 0.7), lineal("#5b6338"), lineal("#857444"))); est = n("ShaderNodeTexNoise", _ent={"Vector": n("ShaderNodeMapping", _ent={"Vector": g["Position"], "Scale": (0.07, 0.07, 0.48)}).outputs[0], "Scale": 1.0, "Detail": 8.0, "Roughness": 0.76, "Distortion": 0.12}).outputs[0]
    roc = mez(ram(est, 0.38, 0.62), mez(ram(r3, 0.3, 0.7), lineal("#5a4d43"), lineal("#7d6b5a")), mez(ram(r2, 0.3, 0.7), lineal("#a18c74"), lineal("#8a7a69"))); c = mez(ram(mat("ADD", nz, mat("MULTIPLY", mat("SUBTRACT", r2, 0.5), 0.35)), 0.62, 0.80), roc, hie); c = mez(mat("MULTIPLY", ram(mat("ADD", z, mat("MULTIPLY", mat("SUBTRACT", r1, 0.5), 60.0)), 62.0, 80.0), ram(nz, 0.35, 0.6)), c, lineal("#eef2f6"))
    lejos = n("ShaderNodeCameraData").outputs["View Distance"]; c = mez(mat("MULTIPLY", ram(lejos, 40.0, 420.0), 0.62), c, lineal("#a9c0d6")); ca = n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="cambio").outputs["Fac"]; t.links.new(mez(ca, lineal(de), c), b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.95; b.inputs["Specular IOR Level"].default_value = 0.2; t.links.new(n("ShaderNodeBump", _ent={"Strength": mat("MULTIPLY", ca, 0.9), "Distance": 0.7, "Height": mat("ADD", mat("ADD", mat("MULTIPLY", r2, 0.4), mat("MULTIPLY", r3, 0.30)), mat("MULTIPLY", est, 1.0))}).outputs[0], b.inputs["Normal"]); return m


def mata(col, nombre="Mata de ichu", alto=0.55, briznas=26, colores=("#a8904f", "#7c763f"), az=None):
    """Una mata de hierba alta de altura, abierta en abanico. Se esconde bajo tierra: la reparte `reparte`."""
    az = az or np.random.default_rng(8); vs, fs, ix = [], [], []
    for q in range(briznas):
        a, r, h, w = az.uniform(0, 6.28), az.uniform(0, 0.05), alto * az.uniform(0.55, 1.0), 0.006; d = np.array([np.cos(a), np.sin(a)]); nn = np.array([-d[1], d[0]]); b = len(vs)
        for t in (0, 0.4, 0.75, 1): e = d * (r + 0.55 * h * t * t); an = w * (1 - 0.95 * t); vs += [(*(e - nn * an), h * t * (1 - 0.18 * t)), (*(e + nn * an), h * t * (1 - 0.18 * t))]
        fs += [(b + 2 * i, b + 2 * i + 1, b + 2 * i + 3, b + 2 * i + 2) for i in range(3)]; ix += [q % 2] * 3
    o = malla(nombre, vs, fs, col, mats=[material(f"{nombre} {i}", c, 0.8) for i, c in enumerate(colores)], ix=ix); o.location = (0, 0, -900); return o


def rio(col, z, lejos, ancho, color="#3f6f6a"):
    m = material("Agua del río", color, 0.08); t = m.node_tree; n = nodos(t); g = n("ShaderNodeNewGeometry").outputs["Position"]; r = n("ShaderNodeTexNoise", _ent={"Vector": n("ShaderNodeMapping", _ent={"Vector": g, "Scale": (0.35, 1, 1)}).outputs[0], "Scale": 1.4, "Detail": 7.0, "Distortion": 0.6}).outputs[0]; b = t.nodes["Principled BSDF"]; t.links.new(n("ShaderNodeBump", _ent={"Strength": 0.7, "Distance": 0.25, "Height": r}).outputs[0], b.inputs["Normal"]); t.links.new(n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": n("ShaderNodeMapRange", _ent={"Value": r, "From Min": 0.55, "From Max": 0.70}).outputs[0], 6: lineal(color), 7: lineal("#dfeceb")}).outputs[2], b.inputs["Base Color"]); return malla("Río", [(-lejos, -ancho, z), (lejos, -ancho, z), (lejos, ancho, z), (-lejos, ancho, z)], [(0, 1, 2, 3)], col, mats=[m])


# ---- el puente de cuerda
def _soga(nombre, col, lineas, r, mat, cae, vuelta=0.22, cabos=3):
    """Sogas torcidas: cada una, `cabos` cordones que giran unos sobre otros. Curvas con grosor: `bevel_factor` las teje de punta a punta.
    La Shape Key «cae» las baja a su catenaria."""
    cu = bpy.data.curves.new(nombre, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r * 0.56; cu.bevel_resolution = 2; cu.materials.append(mat); cu.bevel_factor_mapping_start = cu.bevel_factor_mapping_end = "SPLINE"; P = []
    for q in lineas:
        q = np.array(q, float); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; m = max(6, int(l[-1] / vuelta * 7)); s = np.linspace(0, l[-1], m); p = np.stack([np.interp(s, l, q[:, e]) for e in range(3)], 1); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); U = np.cross(T, [0.0, 0, 1] if abs(T[0][2]) < 0.9 else [1.0, 0, 0]); U /= np.linalg.norm(U, axis=1, keepdims=True); V = np.cross(T, U)
        for c in range(cabos): a = (s / vuelta + c / cabos) * 2 * np.pi; P.append(p + r * 0.55 * (np.cos(a)[:, None] * U + np.sin(a)[:, None] * V)); sp = cu.splines.new("POLY"); sp.points.add(m - 1); sp.points.foreach_set("co", np.c_[P[-1], np.ones(m)].ravel()); sp.use_smooth = True
    o = objeto(nombre, cu, col); o.shape_key_add(name="Basis"); k = o.shape_key_add(name="cae"); T = np.concatenate(P); T[:, 2] += cae(T[:, 1]); k.data.foreach_set("co", T.ravel()); k.value = 1; return o


def puente_de_cuerda(col, largo=28.0, ancho=1.1, flecha=1.1, az=None):
    """Puente colgante de hierba trenzada: cuatro cables de suelo, dos pasamanos, la red de los lados y el piso de ramas y estera.
    Devuelve (cables, redes, piso, cae): `cae(y)` es cuánto baja el piso en cada punto."""
    az = az or np.random.default_rng(6); ich, osc = material("Ichu trenzado", "#b08f50", 0.9, relieve=0.8, escala=60, desgaste=0.0), material("Ichu viejo", "#8a6d3c", 0.95, relieve=0.8, escala=60); ram = material("Rama", "#7a5a3a", 0.9, relieve=0.6, escala=30); L = largo / 2; cae = lambda y: -flecha * np.clip(1 - (np.asarray(y) / L) ** 2, 0, None); a = ancho / 2; Y = np.linspace(-L - 1.0, L + 1.0, 80); alto = lambda y: 1.08 + 0.55 * (np.abs(y) / L) ** 2
    cables = [_soga(f"Cable {i}", col, [[(x, y, -0.09) for y in Y]], 0.055, ich, cae, 0.30) for i, x in enumerate(np.linspace(-a, a, 4))] + [_soga(f"Pasamanos {s}", col, [[(s * (a + 0.16 + 0.0 * y), y, alto(y)) for y in Y]], 0.050, ich, cae, 0.28) for s in (-1, 1)]; redes, piso = [], []
    paso = 0.42; ys = np.arange(-L, L - paso / 2, paso)
    for i in range(0, len(ys), 4): redes.append(_soga(f"Red {i}", col, [[(s * a, y + d0, -0.06), (s * (a + 0.10), y + (d0 + d1) / 2, 0.5 * alto(y)), (s * (a + 0.16), y + d1, alto(y + d1))] for y in ys[i:i + 4] for s in (-1, 1) for d0, d1 in ((0, paso * 0.5), (paso, paso * 0.5))], 0.014, osc, cae, 0.12, 2))
    q = 0.7
    for y in np.arange(-L + q / 2, L, q):
        pz = [tubo("r", col, [(-a - az.uniform(0.02, 0.12), v + az.normal(0, 0.012), az.normal(-0.028, 0.004)), (0, v + az.normal(0, 0.012), -0.026 + az.normal(0, 0.004)), (a + az.uniform(0.02, 0.12), v + az.normal(0, 0.012), az.normal(-0.028, 0.004))], az.uniform(0.012, 0.019), ram, 7) for v in np.arange(-q / 2, q / 2, 0.075)]; es = np.linspace(-a * 0.82, a * 0.82, 15); pz += [tubo("e", col, [(x + 0.012 * np.sin(v * 40 + j * 2), v, -0.006 + 0.007 * np.sin(v / 0.075 * np.pi + j * np.pi)) for v in np.linspace(-q / 2 - 0.02, q / 2 + 0.02, 18)], 0.016, ich, 6) for j, x in enumerate(es)]
        o = junta("Piso de ramas", col, pz); o.location = (0, y, float(cae(y))); o["y"] = float(y); piso.append(o)
    return cables, redes, piso, cae
