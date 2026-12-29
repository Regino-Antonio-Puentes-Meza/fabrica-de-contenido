"""El tiempo y la hora: cielo, sol, niebla, lluvia y cómo queda el suelo. Todo sale de tres datos: condición, hora e intensidad.

El cielo es un HDRI si está en `<librería>/hdri/<nombre>.hdr|.exr`; si no, uno hecho con nodos (cielo físico y nubes) para esa hora.
La lluvia va con Geometry Nodes, no con el sistema de partículas: cada gota es una instancia cuyo sitio depende solo del fotograma, así
que un render repartido entre máquinas, o que empieza a la mitad, da las mismas gotas y no hay simulación que guardar."""
import bpy
import numpy as np

from comun import coloca, lineal, malla, nodos, objeto

# altura del sol en grados, color del sol, y del horizonte y del cenit con cielo despejado
HORAS = {"amanecer": (6, "#ffb98a", "#ffc9a0", "#6f8fc0"), "manana": (32, "#fff0d8", "#cfe3f2", "#4f86c6"), "mediodia": (66, "#fffaf0", "#d6e8f4", "#3f7cc4"), "tarde": (30, "#ffe2b8", "#dfe3e0", "#5b8cc4"), "atardecer": (7, "#ff9a5a", "#ffb27c", "#5d6fa6"), "noche": (35, "#9db8e8", "#1b2740", "#070c18")}
# sol, tamaño del sol en grados, cielo, cuánto cubren las nubes, niebla
CONDICION = {"soleado": (4.2, 0.6, 0.85, 0.15, 0.0), "despejado": (4.2, 0.6, 0.85, 0.0, 0.0), "nublado": (0.9, 25, 0.95, 0.95, 0.004), "lluvia": (1.0, 30, 1.45, 1.0, 0.008), "tormenta": (0.25, 40, 0.5, 1.0, 0.018), "niebla": (0.5, 40, 0.9, 1.0, 0.035)}
SINONIMO = {"lluvioso": "lluvia", "lloviendo": "lluvia", "llovizna": "lluvia", "sol": "soleado", "nubes": "nublado", "cubierto": "nublado", "claro": "despejado", "dia": "mediodia", "ocaso": "atardecer", "anochecer": "atardecer", "puesta_de_sol": "atardecer", "alba": "amanecer", "madrugada": "amanecer", "medio_dia": "mediodia"}


def lee(cl, avisos):
    from variacion import limpio
    c, h = (SINONIMO.get(limpio(x), limpio(x)) for x in (cl.get("condicion") or "soleado", cl.get("hora_dia") or "tarde"))
    if c not in CONDICION: avisos.append(f"clima «{c}»: no lo conozco; queda nublado"); c = "nublado"
    if h not in HORAS: avisos.append(f"hora «{h}»: no la conozco; queda la tarde"); h = "tarde"
    return c, h, float(np.clip(cl.get("intensidad", 0.6), 0, 1))


def cielo(esc, col, c, h, fuerza, hdri, lib, avisos, notas):
    alt, csol, hor, cen = HORAS[h]; sol, tam, luz, nubes, niebla = CONDICION[c]; noche = h == "noche"; w = bpy.data.worlds.new("Cielo"); esc.world = w; w.use_nodes = True; w.node_tree.nodes.clear(); n = nodos(w.node_tree); L = w.node_tree.links.new; v = n("ShaderNodeTexCoord").outputs["Generated"]; giro = 40
    f = next((p for p in (lib / "hdri").glob(f"{hdri}.*") if p.suffix.lower() in (".hdr", ".exr")), None) if hdri else None
    if f: c0 = n("ShaderNodeTexEnvironment", image=bpy.data.images.load(str(f)), _ent={"Vector": v}).outputs[0]; notas["cielo"] = f"HDRI {f.name}"
    else:
        if hdri: avisos.append(f"HDRI «{hdri}»: no está en {lib / 'hdri'}; el cielo se hace con nodos")
        notas["cielo"] = f"hecho con nodos: {c}, {h}"; z = n("ShaderNodeSeparateXYZ", _ent={"Vector": v}).outputs["Z"]; r = n("ShaderNodeValToRGB", _ent={"Fac": z}); e = r.color_ramp.elements; e[0].position, e[0].color, e[1].position, e[1].color = 0.0, lineal(hor), 0.6, lineal(cen); c0 = r.outputs[0]
        if not noche and c in ("soleado", "despejado"):
            s = n("ShaderNodeTexSky", sky_type="NISHITA", sun_disc=False, sun_elevation=np.radians(max(alt, 3)), sun_rotation=np.radians(180 + giro)).outputs[0]; c0 = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": 0.45, 6: c0, 7: n("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", _ent={"Factor": 1.0, 6: s, 7: (0.22, 0.22, 0.22, 1)}).outputs[2]}).outputs[2]
        if nubes:
            p = n("ShaderNodeVectorMath", operation="DIVIDE", _ent={0: v, 1: n("ShaderNodeCombineXYZ", _ent={k: n("ShaderNodeMath", operation="MAXIMUM", _ent={0: z, 1: 0.08}).outputs[0] for k in "XYZ"}).outputs[0]}).outputs[0]; q = n("ShaderNodeTexNoise", _ent={"Vector": p, "Scale": 0.9, "Detail": 7.0, "Roughness": 0.55, "Distortion": 0.4}).outputs[0]
            os = {"soleado": ("#ffffff", "#c8d2dc"), "nublado": ("#d3d8dc", "#8f99a3"), "lluvia": ("#b3bbc2", "#69737e"), "tormenta": ("#7d8792", "#353d48"), "niebla": ("#d5d9db", "#c3c9cd")}.get(c, ("#ffffff", "#c8d2dc")); tinte = {"atardecer": "#f0b48c", "amanecer": "#eec2a4", "noche": "#1a2233"}.get(h, "#ffffff")
            cb = n("ShaderNodeValToRGB", _ent={"Fac": q}); e = cb.color_ramp.elements; e[0].position, e[0].color, e[1].position, e[1].color = 0.35, lineal(os[1]), 0.68, lineal(os[0]); nb = n("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", _ent={"Factor": 0.85, 6: cb.outputs[0], 7: lineal(tinte)}).outputs[2]; tapa = n("ShaderNodeMapRange", _ent={"Value": q, "From Min": 0.62 - 0.7 * nubes, "From Max": 0.80 - 0.7 * nubes}).outputs[0]; c0 = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": tapa, 6: c0, 7: nb}).outputs[2]
    fw = luz * (0.30 if noche else 0.75 if h in ("amanecer", "atardecer") else 1) * (1 - 0.30 * fuerza if c in ("lluvia", "tormenta") else 1); fo = n("ShaderNodeBackground", _ent={"Color": c0, "Strength": 1.0 if f else fw}); so = n("ShaderNodeOutputWorld"); L(fo.outputs[0], so.inputs[0]); coloca(w.node_tree)
    l = bpy.data.lights.new("Sol", "SUN"); l.energy = sol * (0.45 if noche else 0.8 if alt < 10 else 1); l.angle = np.radians(tam); l.color = lineal(csol)[:3]; o = objeto("Sol", l, col); o.rotation_euler = (np.radians(90 - alt), 0, np.radians(-giro))
    if niebla:                                                       # la humedad en el aire: lo lejano se apaga. Una caja, no el mundo entero: así el cielo se sigue viendo
        m = bpy.data.materials.new("Bruma"); m.use_nodes = True; m.node_tree.nodes.clear(); q = nodos(m.node_tree); m.node_tree.links.new(q("ShaderNodeVolumeScatter", _ent={"Color": lineal("#c4ccd4"), "Density": niebla * (0.5 + 0.8 * fuerza), "Anisotropy": 0.3}).outputs[0], q("ShaderNodeOutputMaterial").inputs["Volume"]); a, b, t = 30, 30, 12; x = malla("Bruma", [(i, j, k) for i in (-a, a) for j in (-b, b) for k in (-0.5, t)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], col, mats=[m]); x.display_type = "BOUNDS"; x.visible_shadow = False


SUELOS = {"tierra": ("#6d5138", "#4d3725", 0.95, 1.0), "barro": ("#4f3826", "#35251a", 0.75, 1.3), "hierba": ("#5f7f3a", "#6d5138", 0.95, 0.7), "asfalto": ("#4a4d51", "#3a3d41", 0.88, 0.12), "hormigon": ("#96938b", "#7d7a73", 0.85, 0.10), "arena": ("#c9a877", "#b08e60", 0.95, 0.6), "nieve": ("#e8edf2", "#cdd8e4", 0.7, 0.5)}


def material_suelo(tipo, charcos, barro, lluvia, relieve=True):
    """Tierra (o asfalto) con barro y charcos: los charcos llenan lo hondo del mismo ruido que levanta el terreno, planos y con brillo."""
    a, b, ru, rel = SUELOS[tipo]; m = bpy.data.materials.new("Suelo"); m.use_nodes = True; t = m.node_tree; P = t.nodes["Principled BSDF"]; n = nodos(t); mat = lambda op, x, y=0.0: n("ShaderNodeMath", operation=op, _ent={0: x, 1: y}).outputs[0]; ram = lambda v, x, y: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": v, "From Min": x, "From Max": y}).outputs[0]; mez = lambda f, x, y: n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": f, 6: x, 7: y}).outputs[2]; mf = lambda f, x, y: n("ShaderNodeMix", data_type="FLOAT", _ent={"Factor": f, 2: x, 3: y}).outputs[0]
    co = n("ShaderNodeNewGeometry").outputs["Position"]; r = lambda e, d=6.0: n("ShaderNodeTexNoise", _ent={"Vector": co, "Scale": e, "Detail": d, "Roughness": 0.6}).outputs[0]; r1, r2, r3 = r(0.9), r(4.5, 8.0), r(26.0)
    mojado = max(lluvia, charcos * 0.6); tierra = mez(ram(r2, 0.35, 0.65), lineal(a), lineal(b)); mb = ram(r1, 0.72 - 0.62 * barro, 0.86 - 0.62 * barro) if barro else 0.0; c = mez(mb, tierra, mez(ram(r3, 0.3, 0.7), lineal("#3d2919"), lineal("#5b4029"))); osc = n("ShaderNodeHueSaturation", _ent={"Value": 1 - 0.45 * mojado, "Color": c}).outputs[0]; rug = mf(mb, ru - 0.35 * mojado, 0.62 - 0.30 * mojado)
    hondo = n("ShaderNodeAttribute", attribute_name="hondo").outputs["Fac"]; mc = ram(mat("ADD", hondo, mat("MULTIPLY", mat("SUBTRACT", r2, 0.5), 0.12)), 0.985 - 0.72 * charcos, 1.03 - 0.72 * charcos) if charcos else 0.0; agua = mez(0.75, osc, lineal("#1f1912" if tipo in ("tierra", "barro") else "#17191b"))
    L = t.links.new; L(mez(mc, osc, agua), P.inputs["Base Color"]); L(mf(mc, rug, 0.02), P.inputs["Roughness"]); L(mf(mc, 0.35 + 0.3 * mojado, 0.75), P.inputs["Specular IOR Level"])
    al = mat("ADD", mat("MULTIPLY", r2, 0.55), mat("MULTIPLY", r3, 0.30)); seco = n("ShaderNodeBump", _ent={"Strength": 0.9 * min(1, rel), "Distance": 0.045 * rel, "Height": al}).outputs[0]; liso = n("ShaderNodeNewGeometry").outputs["Normal"]
    if lluvia:                                                      # las ondas de cada gota en el charco: anillos que nacen en celdas distintas y crecen con el tiempo
        vo = n("ShaderNodeTexVoronoi", voronoi_dimensions="2D", _ent={"Vector": co, "Scale": 5.0}); d = vo.outputs["Distance"]; ti = n("ShaderNodeValue"); ti.name = "Tiempo"; fc = ti.outputs[0].driver_add("default_value").driver; fc.expression = "frame/30"; fase = mat("FRACT", mat("ADD", mat("MULTIPLY", ti.outputs[0], 1.7), n("ShaderNodeSeparateColor", _ent={"Color": vo.outputs["Color"]}).outputs[0])); an = mat("MULTIPLY", n("ShaderNodeMath", operation="SINE", _ent={0: mat("MULTIPLY", mat("SUBTRACT", d, mat("MULTIPLY", fase, 0.6)), 55.0)}).outputs[0], mat("MULTIPLY", ram(mat("ABSOLUTE", mat("SUBTRACT", d, mat("MULTIPLY", fase, 0.6))), 0.16, 0.0), mat("SUBTRACT", 1.0, fase))); liso = n("ShaderNodeBump", _ent={"Strength": 0.28 * lluvia, "Distance": 0.01, "Height": an}).outputs[0]
    L(n("ShaderNodeMix", data_type="VECTOR", _ent={"Factor": mc, 4: seco, 5: liso}).outputs[1], P.inputs["Normal"]); coloca(t); return m


def moja(m, charcos, mojado):
    """Un suelo que ya tiene su material (losas, asfalto, hierba): más oscuro, con brillo, y charcos donde manda el ruido."""
    t = m.node_tree; P = t.nodes.get("Principled BSDF"); n = nodos(t); L = t.links.new; co = n("ShaderNodeNewGeometry").outputs["Position"]; r = n("ShaderNodeTexNoise", _ent={"Vector": co, "Scale": 0.8, "Detail": 5.0}).outputs[0]; q = n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": r, "From Min": 0.66 - 0.30 * charcos, "From Max": 0.70 - 0.30 * charcos, "To Max": 1.0 if charcos else 0.0}).outputs[0]
    for z, seco, agua in (("Base Color", 1 - 0.42 * mojado, 0.32), ("Roughness", 1 - 0.62 * mojado, 0.04)):
        i = P.inputs[z]; de = i.links[0].from_socket if i.links else None; f = n("ShaderNodeMix", data_type="FLOAT", _ent={"Factor": q, 2: seco, 3: agua}).outputs[0]
        if z == "Roughness": L(n("ShaderNodeMath", operation="MULTIPLY", _ent={0: de or i.default_value, 1: f}).outputs[0], i)
        else: L(n("ShaderNodeHueSaturation", _ent={"Value": f, "Color": de or tuple(i.default_value)}).outputs[0], i)


def se_moja(m, claves, charcos=0.3, cuanto=0.9):
    """Lo mismo, a la vista: el material empieza seco y se moja con `claves`, [(segundo, de 0 a 1)]."""
    from cambios import clave
    t = m.node_tree; P = t.nodes.get("Principled BSDF"); I = {z: P.inputs[z] for z in ("Base Color", "Roughness")}; antes = {z: i.links[0].from_socket if i.links else tuple(i.default_value) if z == "Base Color" else i.default_value for z, i in I.items()}; moja(m, charcos, cuanto); n = nodos(t); v = n("ShaderNodeValue"); v.name = "Mojado"; clave(v.outputs[0], "default_value", claves)
    for z, i in I.items(): tipo, a, b = ("RGBA", 6, 7) if z == "Base Color" else ("FLOAT", 2, 3); x = n("ShaderNodeMix", data_type=tipo, _ent={"Factor": v.outputs[0], a: antes[z], b: i.links[0].from_socket}); t.links.new(x.outputs[2 if tipo == "RGBA" else 0], i)
    coloca(t)


def suelo(col, tipo, charcos, barro, lluvia, az, llano):
    """El terreno: ondula fuera de donde se pisa y guarda en `hondo` lo bajo que está cada punto (0 a 1): ahí se junta el agua."""
    N = 260; g = np.sign(u := np.linspace(-1, 1, N)) * np.abs(u) ** 1.9 * 45; X, Y = np.meshgrid(g, g); f = az.uniform(0, 6.28, 10); rel = SUELOS[tipo][3]
    b = sum(w * np.sin(X * k * np.cos(q) + Y * k * np.sin(q) + p) for w, k, q, p in zip((1, 0.8, 0.6, 0.5, 0.35), (0.55, 0.9, 1.5, 2.4, 3.9), f[:5], f[5:])); b = (b - b.min()) / np.ptp(b); orden = np.argsort(np.argsort(b.ravel())).reshape(b.shape) / b.size; hondo = 1 - orden; Z = (np.maximum(b, np.quantile(b, max(0.0, 0.30 * charcos))) - b.max()) * 0.16 * min(1, rel)
    lejos = np.hypot(X, Y)
    if rel > 0.4: Z = Z + 3.2 * np.clip((lejos - 17) / 22, 0, 1) ** 1.5 * (0.45 + 1.1 * b); hondo = hondo * np.clip((24 - lejos) / 8, 0, 1)      # lomas al fondo: que el horizonte no sea una raya
    cerca = np.ones_like(Z)
    for x, y, r in llano: cerca = np.minimum(cerca, np.clip((np.hypot(X - x, Y - y) - r) / 1.2, 0, 1))
    Z = Z * cerca; hondo = hondo * (0.35 + 0.65 * np.clip(cerca + 0.25, 0, 1)); o = malla("Suelo", np.stack([X, Y, Z], -1).reshape(-1, 3), [(j * N + i, j * N + i + 1, (j + 1) * N + i + 1, (j + 1) * N + i) for j in range(N - 1) for i in range(N - 1)], col, mats=[material_suelo(tipo, charcos, barro, lluvia)]); a = o.data.attributes.new("hondo", "FLOAT", "POINT"); a.data.foreach_set("value", hondo.astype(np.float32).ravel())
    return o, lambda x, y: float(Z[np.abs(g - y).argmin(), np.abs(g - x).argmin()])


def lluvia(esc, col, fuerza, techo, az, viento=(0.10, 0.04), salpica=None):
    """Gotas que caen y salpicaduras en el suelo. `techo`: a partir de esa y no llueve (dentro del túnel). `salpica`: (x0, x1, y0, y1, z), dónde salpican, si no es en todo el suelo (la caja de un vagón, un muelle). Pegadas a la cámara no hay gotas: una sola, desenfocada, cruzaba el cuadro como una franja blanca."""
    ag = bpy.data.materials.new("Gota"); ag.use_nodes = True; b = ag.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = lineal("#dfe8ee"); b.inputs["Roughness"].default_value = 0.05; b.inputs["Alpha"].default_value = 0.34; b.inputs["Emission Color"].default_value = lineal("#cfdbe4"); b.inputs["Emission Strength"].default_value = 0.10
    an = np.linspace(0, 2 * np.pi, 6, endpoint=False); L = 0.17; pe = ((0.0002, 0), (0.0013, 0.12), (0.0010, 0.6), (0.0001, 1)); g = malla("Gota", [(r * np.cos(a), r * np.sin(a), z * L) for r, z in pe for a in an], [(i * 6 + j, i * 6 + (j + 1) % 6, (i + 1) * 6 + (j + 1) % 6, (i + 1) * 6 + j) for i in range(3) for j in range(6)], col, mats=[ag]); g.visible_shadow = False
    vs, fs = [], []                                                 # la salpicadura: una corona de gotitas
    for q in range(7):
        a = q * 0.9; c = np.array([np.cos(a), np.sin(a), 0.7 + 0.3 * np.sin(q * 2.1)]) * 0.5; k = len(vs); vs += [tuple(c + 0.09 * np.array(d)) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]; fs += [(k + i, k + j, k + z) for i, j in ((0, 2), (2, 1), (1, 3), (3, 0)) for z in (4, 5)]
    sp = malla("Salpicadura", vs, fs, col, mats=[ag]); sp.visible_shadow = False
    for o in (g, sp): o.location = (0, 0, -60)
    x0, x1, y0, y1, H = -9, 9, -9, min(9, techo or 9), 6.5; A = (x1 - x0) * (y1 - y0); G = bpy.data.node_groups.new("Lluvia", "GeometryNodeTree"); G.is_modifier = True; E = G.interface.new_socket; E("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); E("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); s = E("Intensidad", in_out="INPUT", socket_type="NodeSocketFloat"); s.default_value, s.min_value, s.max_value = fuerza, 0, 1
    n = nodos(G); en = n("NodeGroupInput").outputs; m = lambda op, a, b=0.0: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]; rnd = lambda a, b, s: n("FunctionNodeRandomValue", data_type="FLOAT", _ent={2: a, 3: b, "Seed": s}).outputs[1]; seg = n("GeometryNodeInputSceneTime").outputs["Seconds"]; xyz = lambda x, y, z: n("ShaderNodeCombineXYZ", _ent={"X": x, "Y": y, "Z": z}).outputs[0]
    cuantas = lambda k: m("ROUND", m("MULTIPLY", en["Intensidad"], k)); caida = m("FRACT", m("ADD", m("MULTIPLY", seg, m("DIVIDE", rnd(7.5, 9.5, 1), H)), rnd(0, 1, 2))); z = m("MULTIPLY", m("SUBTRACT", 1.0, caida), H); p = n("GeometryNodePoints", _ent={"Count": cuantas(26 * A), "Position": xyz(m("ADD", rnd(x0, x1, 3), m("MULTIPLY", z, -viento[0])), m("ADD", rnd(y0, y1, 4), m("MULTIPLY", z, -viento[1])), z)})
    cam = n("GeometryNodeObjectInfo", transform_space="RELATIVE", _ent={"Object": n("GeometryNodeInputActiveCamera").outputs[0]}).outputs["Location"]; lejos = m("GREATER_THAN", n("ShaderNodeVectorMath", operation="DISTANCE", _ent={0: n("GeometryNodeInputPosition").outputs[0], 1: cam}).outputs["Value"], 1.2)      # encogida y no borrada: si faltara, a las demás les cambiaría el tamaño
    i1 = n("GeometryNodeInstanceOnPoints", _ent={"Points": p.outputs[0], "Instance": n("GeometryNodeObjectInfo", _ent={"Object": g}).outputs["Geometry"], "Rotation": (viento[1], -viento[0], 0.0), "Scale": m("MULTIPLY", rnd(0.6, 1.25, 5), lejos)})
    ciclo = m("ADD", m("MULTIPLY", seg, 5.0), rnd(0, 1, 6)); vez = n("ShaderNodeMath", operation="FLOOR", _ent={0: ciclo}).outputs[0]; e = m("FRACT", ciclo); xa, xb, ya, yb, zs = salpica or (x0, x1, y0, y1, 0.0); azar = n("ShaderNodeTexWhiteNoise", noise_dimensions="2D", _ent={"Vector": xyz(n("GeometryNodeInputIndex").outputs[0], vez, 0.0)}).outputs["Color"]; sc = n("ShaderNodeSeparateXYZ", _ent={"Vector": azar}).outputs; tam = m("MULTIPLY", m("SQRT", e), 0.05); q = n("GeometryNodePoints", _ent={"Count": cuantas(9 * (xb - xa) * (yb - ya)), "Position": xyz(m("ADD", m("MULTIPLY", sc[0], xb - xa), xa), m("ADD", m("MULTIPLY", sc[1], yb - ya), ya), zs + 0.004)})
    i2 = n("GeometryNodeInstanceOnPoints", _ent={"Points": q.outputs[0], "Instance": n("GeometryNodeObjectInfo", _ent={"Object": sp}).outputs["Geometry"], "Scale": xyz(tam, tam, m("MULTIPLY", m("SINE", m("MULTIPLY", e, np.pi)), 0.055)), "Rotation": xyz(0.0, 0.0, m("MULTIPLY", sc[2], 6.28))}); j = n("GeometryNodeJoinGeometry"); G.links.new(i2.outputs[0], j.inputs[0]); G.links.new(i1.outputs[0], j.inputs[0]); G.links.new(j.outputs[0], n("NodeGroupOutput").inputs[0]); coloca(G)
    o = malla("Lluvia", [(0, 0, 0)], [], col); o.modifiers.new("Lluvia", "NODES").node_group = G; o.visible_shadow = False; return o
