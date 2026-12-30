"""El tiempo y la hora: cielo, sol, niebla, lluvia y cómo queda el suelo. Todo sale de tres datos: condición, hora e intensidad.

El cielo es un HDRI si está en `<librería>/hdri/<nombre>.hdr|.exr`; si no, uno hecho con nodos (cielo físico y nubes) para esa hora.
La lluvia va con Geometry Nodes, no con el sistema de partículas: cada gota es una instancia cuyo sitio depende solo del fotograma, así
que un render repartido entre máquinas, o que empieza a la mitad, da las mismas gotas y no hay simulación que guardar. Con la lluvia se va la luz (`oscurece`): sobre un día de sol no se la cree nadie."""
import json
import re

import bpy
import numpy as np

from comun import coloca, lineal, malla, nodos, objeto
from tiempo import CONDICION, HORAS, SINONIMO, lee      # noqa: F401


def _gris(n, color, cuanto, luz):
    """El color de un cielo con las nubes delante: menos color, un punto azulado, y menos luz. `cuanto` y `luz`, números o la salida de un nudo."""
    bn = n("ShaderNodeVectorMath", operation="MULTIPLY", _ent={0: n("ShaderNodeRGBToBW", _ent={"Color": color}).outputs[0], 1: (0.86, 0.98, 1.16)}).outputs[0]; q = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": n("ShaderNodeMath", operation="MULTIPLY", _ent={0: cuanto, 1: 0.62}).outputs[0], 6: color, 7: bn}).outputs[2]
    return n("ShaderNodeVectorMath", operation="SCALE", _ent={0: q, "Scale": luz}).outputs[0]


SOL_CLARO, CIELO_CLARO = 4.6, 0.50      # la energía del sol y la claridad media del cielo de un día despejado


def oscurece(esc, sol, lluvia, cuanto=1.0, antes=3.0, luego=4.0):
    """La luz se va con la lluvia, y un poco antes que ella: baja el sol y se le ablandan las sombras, baja el cielo, se cubre y se pone gris azulado. `lluvia`: de 0 a 1, en cada fotograma. Quita solo lo que le
    falta a cada cielo para ser de lluvia: uno que ya se puso negro (`cambios.cielo`) no se apaga dos veces. Devuelve cuánta luz queda del sol y del cielo en el momento más oscuro."""
    from cambios import FPS, clave
    f = np.asarray(lluvia, float); N = len(f); a, b = int(min(antes * FPS, 0.75 * np.argmax(f > 0))), int(luego * FPS); q = np.r_[np.zeros(b), f, np.full(a, f[-1])]; k = np.array([q[i:i + a + b + 1].max() for i in range(N)]); w = max(3, int(min(1.6 * FPS, 1.4 * a if f[0] <= 0 < a else 9e9))) | 1; k = np.convolve(np.pad(k, w // 2, "edge"), np.hanning(w + 2)[1:-1] / np.hanning(w + 2).sum(), "valid") * cuanto
    if k.max() <= 0 or not esc.world: return 1.0, 1.0
    t = np.arange(N) / FPS; L = json.loads(esc.world.get("luces") or "[]"); de = lambda i: np.interp(t, [x for q in L for x in (q[0], q[1] + 1e-6)], [v for j, q in enumerate(L) for v in (L[max(0, j - 1)][i] if q[0] != q[1] else q[i], q[i])]) if L else np.full(N, (CIELO_CLARO, SOL_CLARO, 0.0, 1.0)[i - 2]); cie, so = np.maximum(de(2), 1e-3), np.maximum(de(3), 1e-3); falta = k * np.clip((0.85 - de(4)) / 0.6, 0, 1); fz = np.maximum(de(5), 1e-3)
    qc, qs = np.minimum(1.0, CIELO_CLARO * (1 - 0.76 * k) / cie), np.minimum(1.0, SOL_CLARO * (1 - 0.84 * k) / so); van = [*range(0, N, 5), N - 1] if N > 1 else [0]; pon = lambda n, nombre, v: (lambda x: (setattr(x, "name", nombre), setattr(x, "label", nombre), clave(x.outputs[0], "default_value", [(float(t[i]), float(v[i])) for i in van], "LINEAR"), x.outputs[0])[-1])(n("ShaderNodeValue"))
    m = esc.world.node_tree; n = nodos(m); fo = next(x for x in m.nodes if x.type == "BACKGROUND"); i = fo.inputs["Color"]; c = i.links[0].from_socket if i.links else tuple(i.default_value); c = _gris(n, c, pon(n, "Nublado por la lluvia", k), pon(n, "Luz que le queda al cielo", qc))
    if falta.max() > 0.02:                                     # a un cielo despejado, además, se le echan las nubes encima: las mismas de `cielo`, bajas y grises
        v = n("ShaderNodeTexCoord").outputs["Generated"]; mf = lambda op, x, y: n("ShaderNodeMath", operation=op, _ent={0: x, 1: y}).outputs[0]; ram = lambda x, p, q, **r: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": x, "From Min": p, "From Max": q, **r}).outputs[0]; z = n("ShaderNodeSeparateXYZ", _ent={"Vector": v}).outputs["Z"]; h = mf("MAXIMUM", mf("ADD", z, 0.12), 0.05)
        nu = n("ShaderNodeTexNoise", _ent={"Vector": n("ShaderNodeVectorMath", operation="DIVIDE", _ent={0: v, 1: n("ShaderNodeCombineXYZ", _ent={x: h for x in "XYZ"}).outputs[0]}).outputs[0], "Scale": 0.55, "Detail": 8.0, "Roughness": 0.54, "Distortion": 0.15}).outputs[0]
        fa = pon(n, "Nubes que trae la lluvia", falta); llega = ram(nu, *(n("ShaderNodeMapRange", clamp=False, _ent={"Value": fa, "To Min": p, "To Max": q}).outputs[0] for p, q in ((0.78, 0.10), (0.96, 0.34)))); gr = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": ram(nu, 0.36, 0.66), 6: lineal("#939fa9"), 7: lineal("#4a5560")}).outputs[2]
        c = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": llega, 6: c, 7: n("ShaderNodeVectorMath", operation="SCALE", _ent={0: gr, "Scale": pon(n, "Luz de esas nubes", 0.80 * CIELO_CLARO * (1 - 0.76 * k) / 0.21 / fz)}).outputs[0]}).outputs[2]
    m.links.new(c, i); coloca(m)
    l = sol.data; l.use_nodes = True; m = l.node_tree; n = nodos(m); em = next(x for x in m.nodes if x.type == "EMISSION"); m.links.new(pon(n, "Luz que le queda al sol", qs), em.inputs["Strength"]); coloca(m)
    c = [x for x in (l.animation_data.action.layers[0].strips[0].channelbag(l.animation_data.action_slot).fcurves if l.animation_data and l.animation_data.action else []) if x.data_path == "angle"]; an = np.array([c[0].evaluate(1 + i) for i in range(N)]) if c else np.full(N, l.angle); [c[0].keyframe_points.clear() for _ in c[:1]]; clave(l, "angle", [(float(t[i]), float(max(an[i], np.radians(24) * min(1.0, k[i])))) for i in van], "LINEAR"); return float(qs.min()), float(qc.min())


def abre(c, h, fuerza):
    """Cuánto se abre el diafragma cuando las nubes dejan poca luz, en pasos: una cámara expone para lo que hay. No lo compensa entero, que una tormenta se tiene que ver más oscura que un día gris; y de noche no se abre, que parecería de día."""
    if h == "noche" or c not in ("lluvia", "tormenta"): return 0.0
    y = lambda q: float(np.dot(lineal(q)[:3], (0.2126, 0.7152, 0.0722))); claro = lambda c, k: CONDICION[c][2] * k * float(np.mean([y(q) for q in NUBES[c]])); return float(np.clip(0.62 * np.log2(claro("nublado", 1.0) / claro(c, 1 - 0.30 * fuerza)), 0.0, 2.0))


NUBES = {"soleado": ("#ffffff", "#c8d2dc"), "nublado": ("#d3d8dc", "#8f99a3"), "lluvia": ("#b3bbc2", "#69737e"), "tormenta": ("#7d8792", "#353d48"), "niebla": ("#d5d9db", "#c3c9cd"), "nevada": ("#dadfe4", "#a6afb8")}      # la parte clara y la oscura de las de cada tiempo


def por_la_calle(q, alto_sol):
    """Los grados que se gira el sol para que entre en una calle (lugares.calle): con casas a los dos lados y el sol de través, todo lo que pasa en ella queda a la sombra."""
    return float(np.clip(np.degrees(np.arcsin(min(1.0, 0.6 * (q["medio"] + q["acera"]) * np.tan(np.radians(alto_sol)) / q["sube"]))), 2, GIRO))


def sin_sombra(alto, donde, alto_sol, cerca=1.2):
    """Los grados que se gira el sol para que no se los quede la ladera que tienen al lado: el de siempre, si les da; si no, el más parecido en que les dé. `alto(x, y)`: la altura del suelo; `donde`: el sitio de cada uno.
    Se mira también a `cerca` metros alrededor: quien trabaja se va moviendo."""
    d = np.arange(0.6, 45.0, 0.4); tan = np.tan(np.radians(alto_sol)); r = []; donde = [(x + a, y + b) for x, y, *_ in donde for a, b in ((0, 0), (cerca, 0), (-cerca, 0), (0, cerca), (0, -cerca))]
    for g in (GIRO, 28.0, -GIRO, -28.0, 14.0, -14.0, 58.0, -58.0):
        u = hacia_el_sol(g); tapa = 0.0
        for x, y, *_ in donde: z = np.array([float(alto(x + u[0] * e, y + u[1] * e)) for e in d]) - float(alto(x, y)); tapa += np.mean([(z > h + d * tan).any() for h in (0.15, 0.8, 1.5)])
        r.append((tapa / max(1, len(donde)), g))
        if tapa == 0: break
    return min(r, key=lambda q: q[0])[1]


def cielo(esc, col, c, h, fuerza, hdri, lib, avisos, notas, giro=None):
    """El cielo y el sol. `giro`: a cuántos grados cae de la espalda de la cámara, hacia su izquierda."""
    giro = GIRO if giro is None else giro
    alt, csol, hor, cen = HORAS[h]; sol, tam, luz, nubes, niebla = CONDICION[c]; noche = h == "noche"; w = bpy.data.worlds.new("Cielo"); esc.world = w; w["nubes"] = nubes; w.use_nodes = True; w.node_tree.nodes.clear(); n = nodos(w.node_tree); L = w.node_tree.links.new; v = n("ShaderNodeTexCoord").outputs["Generated"]
    f = next((p for p in (lib / "hdri").glob(f"{hdri}.*") if p.suffix.lower() in (".hdr", ".exr")), None) if hdri else None
    if f: c0 = n("ShaderNodeTexEnvironment", image=bpy.data.images.load(str(f)), _ent={"Vector": v}).outputs[0]; notas["cielo"] = f"HDRI {f.name}"
    else:
        if hdri: avisos.append(f"HDRI «{hdri}»: no está en {lib / 'hdri'}; el cielo se hace con nodos")
        notas["cielo"] = f"hecho con nodos: {c}, {h}"; z = n("ShaderNodeSeparateXYZ", _ent={"Vector": v}).outputs["Z"]; r = n("ShaderNodeValToRGB", _ent={"Fac": z}); e = r.color_ramp.elements; e[0].position, e[0].color, e[1].position, e[1].color = 0.0, lineal(hor), 0.6, lineal(cen); c0 = r.outputs[0]
        if not noche and c in ("soleado", "despejado"):
            s = n("ShaderNodeTexSky", sky_type="NISHITA", sun_disc=False, sun_elevation=np.radians(max(alt, 3)), sun_rotation=np.radians(180 + giro)).outputs[0]; c0 = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": 0.45, 6: c0, 7: n("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", _ent={"Factor": 1.0, 6: s, 7: (0.22, 0.22, 0.22, 1)}).outputs[2]}).outputs[2]
        if nubes:
            p = n("ShaderNodeVectorMath", operation="DIVIDE", _ent={0: v, 1: n("ShaderNodeCombineXYZ", _ent={k: n("ShaderNodeMath", operation="MAXIMUM", _ent={0: z, 1: 0.08}).outputs[0] for k in "XYZ"}).outputs[0]}).outputs[0]; q = n("ShaderNodeTexNoise", _ent={"Vector": p, "Scale": 0.9, "Detail": 7.0, "Roughness": 0.55, "Distortion": 0.4}).outputs[0]
            os = NUBES.get(c, NUBES["soleado"]); tinte = {"atardecer": "#f0b48c", "amanecer": "#eec2a4", "noche": "#1a2233"}.get(h, "#ffffff")
            cb = n("ShaderNodeValToRGB", _ent={"Fac": q}); e = cb.color_ramp.elements; e[0].position, e[0].color, e[1].position, e[1].color = 0.35, lineal(os[1]), 0.68, lineal(os[0]); nb = n("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", _ent={"Factor": 0.85, 6: cb.outputs[0], 7: lineal(tinte)}).outputs[2]; tapa = n("ShaderNodeMapRange", _ent={"Value": q, "From Min": 0.62 - 0.7 * nubes, "From Max": 0.80 - 0.7 * nubes}).outputs[0]; c0 = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": tapa, 6: c0, 7: nb}).outputs[2]
    if c in ("lluvia", "tormenta"): c0 = _gris(n, c0, 0.5 + 0.5 * fuerza, 1 - (0.62 if c == "tormenta" else 0.50) * fuerza if f else 1.0)      # un HDRI de día despejado también se nubla
    fw = luz * (0.30 if noche else 0.75 if h in ("amanecer", "atardecer") else 1) * (1 - 0.30 * fuerza if c in ("lluvia", "tormenta") else 1); fo = n("ShaderNodeBackground", _ent={"Color": c0, "Strength": 1.0 if f else fw}); so = n("ShaderNodeOutputWorld"); L(fo.outputs[0], so.inputs[0]); coloca(w.node_tree)
    l = bpy.data.lights.new("Sol", "SUN"); l.energy = sol * (0.45 if noche else 0.8 if alt < 10 else 1); l.angle = np.radians(tam); gr = {"lluvia": 0.55, "tormenta": 0.80, "nevada": 0.45}.get(c, 0.0); l.color = [a + gr * (b - a) for a, b in zip(lineal(csol)[:3], lineal("#e6ebf0")[:3])]      # la que atraviesa unas nubes de agua llega sin color
    o = objeto("Sol", l, col); o.rotation_euler = (np.radians(90 - alt), 0, np.radians(-giro))
    if niebla:                                                       # la humedad en el aire: lo lejano se apaga. Una caja, no el mundo entero: así el cielo se sigue viendo
        m = bpy.data.materials.new("Bruma"); m.use_nodes = True; m.node_tree.nodes.clear(); q = nodos(m.node_tree); m.node_tree.links.new(q("ShaderNodeVolumeScatter", _ent={"Color": lineal("#c4ccd4"), "Density": niebla * (0.5 + 0.8 * fuerza), "Anisotropy": 0.3}).outputs[0], q("ShaderNodeOutputMaterial").inputs["Volume"]); a, b, t = 30, 30, 12; x = malla("Bruma", [(i, j, k) for i in (-a, a) for j in (-b, b) for k in (-0.5, t)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], col, mats=[m]); x.display_type = "BOUNDS"; x.visible_shadow = False


SUELOS = {"tierra": ("#6d5138", "#4d3725", 0.95, 1.0), "tierra_batida": ("#a88c68", "#8b6f50", 0.95, 0.30), "barro": ("#4f3826", "#35251a", 0.75, 1.3), "hierba": ("#5f7f3a", "#6d5138", 0.95, 0.7), "asfalto": ("#4a4d51", "#3a3d41", 0.88, 0.12), "hormigon": ("#96938b", "#7d7a73", 0.85, 0.10), "losas": ("#b0a48f", "#93877a", 0.78, 0.10), "adoquines": ("#8d867b", "#6b655c", 0.82, 0.14), "arena": ("#c9a877", "#b08e60", 0.95, 0.6), "nieve": ("#e8edf2", "#cdd8e4", 0.7, 0.5), "roca": ("#8a8378", "#5f5a52", 0.92, 1.5), "grava": ("#9a958b", "#6f6a61", 0.95, 1.1)}


JUNTAS = {"losas": (0.80, 0.52, 0.012, 0.006), "adoquines": (0.22, 0.135, 0.016, 0.014)}      # lo que se pone pieza a pieza: lo que mide cada una, lo ancha que es la junta y lo honda


def material_suelo(tipo, charcos, barro, lluvia, relieve=True, camino=None):
    """Tierra (o asfalto) con barro y charcos: los charcos llenan lo hondo del mismo ruido que levanta el terreno, planos y con brillo."""
    a, b, ru, rel = SUELOS[tipo]; m = bpy.data.materials.new("Suelo"); m.use_nodes = True; t = m.node_tree; P = t.nodes["Principled BSDF"]; n = nodos(t); mat = lambda op, x, y=0.0: n("ShaderNodeMath", operation=op, _ent={0: x, 1: y}).outputs[0]; ram = lambda v, x, y: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": v, "From Min": x, "From Max": y}).outputs[0]; mez = lambda f, x, y: n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": f, 6: x, 7: y}).outputs[2]; mf = lambda f, x, y: n("ShaderNodeMix", data_type="FLOAT", _ent={"Factor": f, 2: x, 3: y}).outputs[0]
    co = n("ShaderNodeNewGeometry").outputs["Position"]; r = lambda e, d=6.0: n("ShaderNodeTexNoise", _ent={"Vector": co, "Scale": e, "Detail": d, "Roughness": 0.6}).outputs[0]; r1, r2, r3 = r(0.9), r(4.5, 8.0), r(26.0)
    mojado = max(lluvia, charcos * 0.6); fino = r(260.0, 2.0) if tipo in ("arena", "nieve") else None; tierra = mez(ram(r2, 0.35, 0.65) if fino is None else ram(mat("ADD", mat("MULTIPLY", r(1.4), 0.6), mat("MULTIPLY", fino, 0.4)), 0.35, 0.65), lineal(a), lineal(b)); pi = None
    if tipo in JUNTAS: q = JUNTAS[tipo]; pi = n("ShaderNodeTexBrick", offset=0.5, _ent={"Vector": co, "Color1": (1.14, 1.12, 1.08, 1), "Color2": (0.74, 0.73, 0.72, 1), "Mortar": (0.34, 0.32, 0.29, 1), "Scale": 1.0, "Mortar Size": q[2] / 2, "Mortar Smooth": 0.25, "Bias": 0.0, "Brick Width": q[0], "Row Height": q[1]}).outputs; tierra = n("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", _ent={"Factor": 1.0, 6: tierra, 7: pi["Color"]}).outputs[2]      # cada pieza, de su tono
    mb = ram(r1, 0.72 - 0.62 * barro, 0.86 - 0.62 * barro) if barro else 0.0; c = mez(mb, tierra, mez(ram(r3, 0.3, 0.7), lineal("#3d2919"), lineal("#5b4029")))
    if tipo in ("tierra", "barro"): c = mez(mat("MULTIPLY", ram(mat("ADD", n("ShaderNodeVectorMath", operation="LENGTH", _ent={0: co}).outputs["Value"], mat("MULTIPLY", mat("SUBTRACT", r(0.16, 4.0), 0.5), 26.0)), 15.0, 27.0), 0.9), c, mez(ram(r(1.3), 0.35, 0.65), lineal("#7d8458"), lineal("#6d6a48")))      # la tierra pelada es la de alrededor; más allá, a manchas, el campo
    if camino: q = ("#d3dbe3", "#bcc6d0") if tipo == "nieve" and camino == "tierra_batida" else SUELOS[camino][:2]; pisado = ram(mat("ADD", n("ShaderNodeAttribute", attribute_name="camino").outputs["Fac"], mat("MULTIPLY", mat("SUBTRACT", r(5.0, 5.0), 0.5), 0.9)), 0.38, 0.66); c = mez(pisado, c, mez(ram(mat("ADD", mat("MULTIPLY", r2, 0.7), mat("MULTIPLY", r3, 0.3)), 0.35, 0.65), lineal(q[0]), lineal(q[1])))      # por donde se anda: el borde, comido a trozos; en la nieve, la que está pisada
    osc = n("ShaderNodeHueSaturation", _ent={"Value": 1 - 0.45 * mojado, "Color": c}).outputs[0]; rug = mf(mb, ru - 0.35 * mojado, 0.62 - 0.30 * mojado)
    hondo = n("ShaderNodeAttribute", attribute_name="hondo").outputs["Fac"]; mc = ram(mat("ADD", hondo, mat("MULTIPLY", mat("SUBTRACT", r2, 0.5), 0.12)), 0.985 - 0.72 * charcos, 1.03 - 0.72 * charcos) if charcos else 0.0; agua = mez(0.70, osc, lineal("#4d3c2a" if tipo in ("tierra", "barro") else "#17191b"))      # en la tierra, agua de barro: desde arriba se ve parda, y no negra
    L = t.links.new; L(mez(mc, osc, agua), P.inputs["Base Color"]); L(mf(mc, rug, 0.02), P.inputs["Roughness"]); L(mf(mc, 0.35 + 0.3 * mojado, 0.75), P.inputs["Specular IOR Level"])
    al = mat("ADD", mat("MULTIPLY", r2, 0.55), mat("MULTIPLY", r3, 0.30))
    if fino is not None:                                            # arena o nieve: grano fino y un ondulado suave; y en la arena seca, las rizaduras que deja el viento, a corros
        al = mat("ADD", mat("MULTIPLY", r(3.0, 4.0), 0.55), mat("MULTIPLY", fino, 0.05))
        if tipo == "arena" and not mojado: al = mat("ADD", al, mat("MULTIPLY", n("ShaderNodeTexWave", wave_type="BANDS", bands_direction="DIAGONAL", _ent={"Vector": co, "Scale": 1.7, "Distortion": 7.0, "Detail": 2.0, "Detail Scale": 0.35}).outputs[1], mat("MULTIPLY", ram(r(0.22, 2.0), 0.42, 0.60), 0.26)))
    seco = n("ShaderNodeBump", _ent={"Strength": 0.9 * min(1, rel), "Distance": 0.045 * rel, "Height": al}).outputs[0]; seco = seco if pi is None else n("ShaderNodeBump", _ent={"Strength": 0.8, "Distance": JUNTAS[tipo][3], "Height": mat("SUBTRACT", mat("MULTIPLY", al, 0.5), pi["Fac"])}).outputs[0]; liso = n("ShaderNodeNewGeometry").outputs["Normal"]
    if lluvia:                                                      # las ondas de cada gota en el charco: anillos que nacen en celdas distintas y crecen con el tiempo
        vo = n("ShaderNodeTexVoronoi", voronoi_dimensions="2D", _ent={"Vector": co, "Scale": 5.0}); d = vo.outputs["Distance"]; ti = n("ShaderNodeValue"); ti.name = "Tiempo"; fc = ti.outputs[0].driver_add("default_value").driver; fc.expression = "frame/30"; fase = mat("FRACT", mat("ADD", mat("MULTIPLY", ti.outputs[0], 1.7), n("ShaderNodeSeparateColor", _ent={"Color": vo.outputs["Color"]}).outputs[0])); an = mat("MULTIPLY", n("ShaderNodeMath", operation="SINE", _ent={0: mat("MULTIPLY", mat("SUBTRACT", d, mat("MULTIPLY", fase, 0.6)), 55.0)}).outputs[0], mat("MULTIPLY", ram(mat("ABSOLUTE", mat("SUBTRACT", d, mat("MULTIPLY", fase, 0.6))), 0.16, 0.0), mat("SUBTRACT", 1.0, fase))); liso = n("ShaderNodeBump", _ent={"Strength": 0.28 * lluvia, "Distance": 0.01, "Height": an}).outputs[0]
    L(n("ShaderNodeMix", data_type="VECTOR", _ent={"Factor": mc, 4: seco, 5: liso}).outputs[1], P.inputs["Normal"]); coloca(t); return m


MADERA = re.compile(r"mader|tabl[ao]|tablon|travies|duela|parquet|tarima|tronc|roble|\bpino|nogal|muelle|embarcadero")
SE_MOJAN = re.compile(r"^(losa|asfalto|piedra|adoquin|tierra|hormigon|cemento|acera|calle|camino|baldosa|teja|anden)")


def es_madera(m) -> bool:
    """Lo dice el material (`m["superficie"] = "madera"`) o su nombre: «Tablón 0», «Madera de cerca», «Traviesa»."""
    from variacion import limpio
    return m.get("superficie") == "madera" or "superficie" not in m and bool(MADERA.search(limpio(m.name).replace("_", " ")))


def a_la_intemperie():
    """Los materiales de esta escena que la lluvia moja sin que nadie lo pida: la madera, y los suelos de piedra, tierra o asfalto."""
    from variacion import limpio
    return [m for m in bpy.data.materials if not m.library and m.users and m.node_tree and "Principled BSDF" in m.node_tree.nodes and "Mojado" not in m.node_tree.nodes and "Tiempo" not in m.node_tree.nodes and (es_madera(m) or SE_MOJAN.search(limpio(m.name)))]


def _moja_madera(m, mojado):
    """La madera bebe: el tono se hace más hondo y más vivo, no solo más oscuro, y la veta se cierra (menos rugosidad). Encima queda una película de agua con su propio brillo, seguida en lo que está
    llano y a trozos: por eso refleja el cielo y no parece barnizada."""
    t = m.node_tree; P = t.nodes["Principled BSDF"]; n = nodos(t); L = t.links.new; de = lambda z: (lambda i: i.links[0].from_socket if i.links else tuple(i.default_value) if z == "Base Color" else i.default_value)(P.inputs[z]); mf = lambda op, a, b: n("ShaderNodeMath", operation=op, use_clamp=op != "MULTIPLY", _ent={0: a, 1: b}).outputs[0]; ram = lambda v, a, b: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": v, "From Min": a, "From Max": b}).outputs[0]
    co = n("ShaderNodeTexCoord").outputs["Object"]; r = n("ShaderNodeTexNoise", _ent={"Vector": co, "Scale": 2.6, "Detail": 5.0, "Roughness": 0.62}).outputs[0]; llano = ram(n("ShaderNodeSeparateXYZ", _ent={"Vector": n("ShaderNodeNewGeometry").outputs["True Normal"]}).outputs["Z"], 0.55, 0.92); pel = mf("MULTIPLY", ram(r, 0.64 - 0.26 * mojado, 0.74 - 0.26 * mojado), llano)
    L(n("ShaderNodeHueSaturation", _ent={"Saturation": 1 + 0.32 * mojado, "Value": 1 - 0.40 * mojado, "Color": de("Base Color")}).outputs[0], P.inputs["Base Color"]); L(mf("MULTIPLY", de("Roughness"), 1 - 0.55 * mojado), P.inputs["Roughness"]); L(mf("ADD", de("Specular IOR Level"), 0.22 * mojado), P.inputs["Specular IOR Level"])
    L(n("ShaderNodeMix", data_type="FLOAT", _ent={"Factor": pel, 2: 0.22 * mojado, 3: 0.92 * mojado}).outputs[0], P.inputs["Coat Weight"]); P.inputs["Coat Roughness"].default_value = 0.07; P.inputs["Coat IOR"].default_value = 1.33


def moja(m, charcos, mojado):
    """Un suelo que ya tiene su material (losas, asfalto, hierba): más oscuro, con brillo, y charcos donde manda el ruido. La madera, a su manera."""
    if es_madera(m): return _moja_madera(m, mojado)
    t = m.node_tree; P = t.nodes.get("Principled BSDF"); n = nodos(t); L = t.links.new; co = n("ShaderNodeNewGeometry").outputs["Position"]; r = n("ShaderNodeTexNoise", _ent={"Vector": co, "Scale": 0.8, "Detail": 5.0}).outputs[0]; q = n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": r, "From Min": 0.66 - 0.30 * charcos, "From Max": 0.70 - 0.30 * charcos, "To Max": 1.0 if charcos else 0.0}).outputs[0]
    for z, seco, agua in (("Base Color", 1 - 0.42 * mojado, 0.32), ("Roughness", 1 - 0.62 * mojado, 0.04)):
        i = P.inputs[z]; de = i.links[0].from_socket if i.links else None; f = n("ShaderNodeMix", data_type="FLOAT", _ent={"Factor": q, 2: seco, 3: agua}).outputs[0]
        if z == "Roughness": L(n("ShaderNodeMath", operation="MULTIPLY", _ent={0: de or i.default_value, 1: f}).outputs[0], i)
        else: L(n("ShaderNodeHueSaturation", _ent={"Value": f, "Color": de or tuple(i.default_value)}).outputs[0], i)


def nieva(m, cuanto=1.0):
    """Nieve posada encima de ese material: blanco lo que mira al cielo, con el borde roto, y lo demás como estaba. Vale para un tejado, la copa de un árbol o el banco de una calle."""
    t = m.node_tree; P = t.nodes.get("Principled BSDF"); n = nodos(t); L = t.links.new; i = P.inputs["Base Color"]; de = i.links[0].from_socket if i.links else tuple(i.default_value); ge = n("ShaderNodeNewGeometry").outputs; ma = lambda op, a, b: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]; r = lambda e: n("ShaderNodeTexNoise", _ent={"Vector": ge["Position"], "Scale": e, "Detail": 5.0}).outputs[0]
    z = n("ShaderNodeSeparateXYZ", _ent={"Vector": ge["True Normal"]}).outputs["Z"]; z = ma("ABSOLUTE", z, 0.0) if m.get("hoja") else z; q = n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": ma("ADD", z, ma("MULTIPLY", ma("SUBTRACT", ma("ADD", r(1.7), ma("MULTIPLY", ma("SUBTRACT", r(14.0), 0.5), 0.5)), 0.5), 0.9)), "From Min": 0.62 - 0.35 * cuanto, "From Max": 0.80 - 0.35 * cuanto}).outputs[0]
    L(n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": q, 6: de, 7: lineal("#e9eef3")}).outputs[2], i); ru = P.inputs["Roughness"]; L(n("ShaderNodeMix", data_type="FLOAT", _ent={"Factor": q, 2: ru.links[0].from_socket if ru.links else ru.default_value, 3: 0.75}).outputs[0], ru); coloca(t)


def nieva_en(col, cuanto=1.0, menos=("Suelo", "Agua", "Vidrio", "A lo lejos", "Lago", "Mar", "Llanura", "Lejos", "Lecho")):
    """Lo mismo, a todo lo que hay en esa colección, menos el suelo que ya es de nieve, el agua y los cristales. Devuelve cuántos materiales."""
    v = {s.material for o in col.all_objects if o.type == "MESH" for s in o.material_slots if s.material and not s.material.library and s.material.node_tree and "Principled BSDF" in s.material.node_tree.nodes and not s.material.name.startswith(menos)}; [nieva(m, cuanto * (0.3 if m.name.startswith("Corteza") else 1.0)) for m in sorted(v, key=lambda m: m.name)]; return len(v)      # en una rama, solo el lomo: blanca entera parece un palo


def se_moja(m, claves, charcos=0.3, cuanto=0.9):
    """Lo mismo, a la vista: el material empieza seco y se moja con `claves`, [(segundo, de 0 a 1)]. No se funde de seco a mojado: caen gotas, cada una deja su mancha, crecen y se juntan."""
    from cambios import clave
    t = m.node_tree; P = t.nodes.get("Principled BSDF"); I = {z: P.inputs[z] for z in ("Base Color", "Roughness", "Specular IOR Level", "Coat Weight")}; sale = lambda i: i.links[0].from_socket if i.links else None; antes = {z: sale(i) or (tuple(i.default_value) if z == "Base Color" else i.default_value) for z, i in I.items()}; era = {z: sale(i) for z, i in I.items()}; moja(m, charcos, cuanto); n = nodos(t); v = n("ShaderNodeValue"); v.name = "Mojado"; clave(v.outputs[0], "default_value", claves)
    vo = n("ShaderNodeTexVoronoi", _ent={"Vector": n("ShaderNodeTexCoord").outputs["Object"], "Scale": 62.0}); mf = lambda op, a, b, c=0.0: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b, 2: c}).outputs[0]; radio = mf("MULTIPLY_ADD", v.outputs[0], 2.30, mf("MULTIPLY", n("ShaderNodeSeparateColor", _ent={"Color": vo.outputs["Color"]}).outputs[0], -0.85)); k = n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": mf("SUBTRACT", radio, vo.outputs["Distance"]), "From Min": 0.0, "From Max": 0.30}).outputs[0]
    for z, i in I.items():
        if sale(i) is None or sale(i) == era[z]: continue      # eso no lo cambia el agua en este material
        tipo, a, b = ("RGBA", 6, 7) if z == "Base Color" else ("FLOAT", 2, 3); x = n("ShaderNodeMix", data_type=tipo, _ent={"Factor": k, a: antes[z], b: sale(i)}); t.links.new(x.outputs[2 if tipo == "RGBA" else 0], i)
    coloca(t)


GIRO = 40.0      # hacia dónde cae el sol, visto desde la gente: detrás de la cámara, a la izquierda
hacia_el_sol = lambda giro=None: np.array([-np.sin(np.radians(GIRO if giro is None else giro)), -np.cos(np.radians(GIRO if giro is None else giro))])


def al_sol(x, y, alto_sol, ancho=8.0, giro=None):
    """Lo que puede levantar algo en ese punto sin quitarle el sol a la gente, y cuánto está de lleno en su camino (0 a 1). `alto_sol`: sus grados sobre el horizonte."""
    x, y = np.asarray(x, float), np.asarray(y, float); u0, u1 = hacia_el_sol(giro); s = x * u0 + y * u1; t = np.abs(x * u1 - y * u0); u = np.clip((ancho + 10.0 - t) / 10.0, 0, 1); return np.maximum(0.0, s - 6.0) * np.tan(np.radians(alto_sol)), u * u * (3 - 2 * u) * np.clip(s / 6.0, 0, 1)


LADO = 45.0             # hasta dónde llega el terreno que se detalla, a cada lado: de ahí al horizonte, la llanura (`paisaje._llanura`)


def rejilla(): u = np.linspace(-1, 1, 260); return np.sign(u) * np.abs(u) ** 1.9 * LADO      # sus filas y sus columnas: más juntas donde se pisa


def suelo(col, tipo, charcos, barro, lluvia, az, llano, relieve=None, sol=None, giro=None, camino=None):
    """El terreno: ondula fuera de donde se pisa y guarda en `hondo` lo bajo que está cada punto (0 a 1): ahí se junta el agua. `relieve(X, Y, natural)`: el de un sitio descrito (paisaje.relieve), que trae también sus lomas del fondo. `sol`: a cuántos grados está (y `giro`, hacia dónde); ninguna loma se lo tapa a la gente. `camino`: (cuánto hay en cada punto, de qué es), el de `paisaje.camino`: algo hundido, de tanto pisarlo."""
    g = rejilla(); N = len(g); X, Y = np.meshgrid(g, g); f = az.uniform(0, 6.28, 10); rel = SUELOS[tipo][3]
    b = sum(w * np.sin(X * k * np.cos(q) + Y * k * np.sin(q) + p) for w, k, q, p in zip((1, 0.8, 0.6, 0.5, 0.35), (0.55, 0.9, 1.5, 2.4, 3.9), f[:5], f[5:])); b = (b - b.min()) / np.ptp(b); orden = np.argsort(np.argsort(b.ravel())).reshape(b.shape) / b.size; hondo = 1 - orden; Z = (np.maximum(b, np.quantile(b, max(0.0, 0.30 * charcos))) - b.max()) * 0.16 * min(1, rel)
    lejos = np.hypot(X, Y)
    if rel > 0.4 and not relieve: from generadores import fractal; Z = Z + 3.0 * np.clip((lejos - 17) / 24, 0, 1) ** 1.5 * (0.60 + 0.65 * fractal(X, Y, 36.0, 3, int(1000 * f[0])))      # anchas y tendidas, no conos
    if rel > 0.4: hondo = hondo * np.clip((24 - lejos) / 8, 0, 1)      # lomas al fondo: que el horizonte no sea una raya
    if relieve: Z = Z + relieve(X, Y, rel > 0.4)
    if sol: h, w = al_sol(X, Y, sol, giro=giro); Z = Z - w * np.maximum(0.0, Z - h)
    cerca = np.ones_like(Z)
    for x, y, r in sorted(llano, key=lambda p: -np.hypot(p[0], p[1])):
        c = np.clip((np.hypot(X - x, Y - y) - r) / 1.2, 0, 1); cerca = np.minimum(cerca, c)
        if relieve: z = float(Z[np.abs(g - y).argmin(), np.abs(g - x).argmin()]) if np.hypot(x, y) > 14 else 0.0; Z = Z * c + z * (1 - c)      # lo que está lejos se allana a la altura que tiene ahí la loma, y no hasta el fondo de un hoyo
    ca = np.asarray(camino[0](X, Y), float) if camino else None; Z = Z if relieve else Z * cerca; Z = Z if ca is None else Z - 0.035 * ca; hondo = hondo * (0.35 + 0.65 * np.clip(cerca + 0.25, 0, 1)); o = malla("Suelo", np.stack([X, Y, Z], -1).reshape(-1, 3), [(j * N + i, j * N + i + 1, (j + 1) * N + i + 1, (j + 1) * N + i) for j in range(N - 1) for i in range(N - 1)], col, mats=[material_suelo(tipo, charcos, barro, lluvia, camino=camino and camino[1])]); [o.data.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", v.astype(np.float32).ravel()) for k, v in (("hondo", hondo), ("camino", ca)) if v is not None]
    return o, lambda x, y: float(Z[np.abs(g - y).argmin(), np.abs(g - x).argmin()])


def nevada(esc, col, fuerza, techo, az, viento=(0.32, 0.10)):
    """Copos que caen, cada uno a su paso y meciéndose: ninguno baja recto. Como la lluvia, cada uno depende solo del fotograma. `viento`: hacia dónde se los lleva, en metros por segundo; `techo`: a partir de esa y no nieva. A menos de un metro de la cámara no hay ninguno: desenfocado, tapaba una cara."""
    ma = bpy.data.materials.new("Copo"); ma.use_nodes = True; b = ma.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = lineal("#f4f7fa"); b.inputs["Roughness"].default_value = 0.95; b.inputs["Emission Color"].default_value = lineal("#dfe7ef"); b.inputs["Emission Strength"].default_value = 0.10      # la luz que le entra por detrás
    q = np.random.default_rng(5); vs = [np.array(v, float) * q.uniform(0.7, 1.25) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 0.7), (0, 0, -0.7))]; g = malla("Copo", [tuple(0.0058 * v) for v in vs], [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)], col, mats=[ma]); g.visible_shadow = False; g.location = (0, 0, -60)
    x0, x1, y0, y1, H = -9, 9, -9, min(9, techo or 9), 6.5; A = (x1 - x0) * (y1 - y0); cae = 1.15; G = bpy.data.node_groups.new("Nevada", "GeometryNodeTree"); G.is_modifier = True; E = G.interface.new_socket; E("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); E("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); s = E("Intensidad", in_out="INPUT", socket_type="NodeSocketFloat"); s.default_value, s.min_value, s.max_value = fuerza, 0, 1
    n = nodos(G); en = n("NodeGroupInput").outputs; m = lambda op, a, b=0.0: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]; rnd = lambda a, b, s: n("FunctionNodeRandomValue", data_type="FLOAT", _ent={2: a, 3: b, "Seed": s}).outputs[1]; seg = n("GeometryNodeInputSceneTime").outputs["Seconds"]; xyz = lambda x, y, z: n("ShaderNodeCombineXYZ", _ent={"X": x, "Y": y, "Z": z}).outputs[0]
    z = m("MULTIPLY", m("SUBTRACT", 1.0, m("FRACT", m("ADD", m("MULTIPLY", seg, m("DIVIDE", rnd(0.75 * cae, 1.3 * cae, 1), H)), rnd(0, 1, 2)))), H); mece = lambda i: m("MULTIPLY", rnd(0.04, 0.17, i), m("SINE", m("MULTIPLY", 2 * np.pi, m("ADD", m("MULTIPLY", seg, rnd(0.22, 0.55, i + 1)), rnd(0, 1, i + 2)))))
    p = n("GeometryNodePoints", _ent={"Count": m("ROUND", m("MULTIPLY", en["Intensidad"], 120 * A)), "Position": xyz(*(m("ADD", m("ADD", rnd(a, b, 20 + i), m("MULTIPLY", z, -v / cae)), mece(30 + 5 * i)) for i, (a, b, v) in enumerate(((x0, x1, viento[0]), (y0, y1, viento[1])))), z)})
    cam = n("GeometryNodeObjectInfo", transform_space="RELATIVE", _ent={"Object": n("GeometryNodeInputActiveCamera").outputs[0]}).outputs["Location"]; lejos = m("GREATER_THAN", n("ShaderNodeVectorMath", operation="DISTANCE", _ent={0: n("GeometryNodeInputPosition").outputs[0], 1: cam}).outputs["Value"], 1.0)
    i = n("GeometryNodeInstanceOnPoints", _ent={"Points": p.outputs[0], "Instance": n("GeometryNodeObjectInfo", _ent={"Object": g}).outputs["Geometry"], "Rotation": xyz(m("MULTIPLY", seg, rnd(-2.0, 2.0, 50)), rnd(0, 6.28, 51), m("MULTIPLY", seg, rnd(-2.5, 2.5, 52))), "Scale": m("MULTIPLY", rnd(0.55, 1.35, 53), lejos)}); G.links.new(i.outputs[0], n("NodeGroupOutput").inputs[0]); coloca(G)
    o = malla("Nevada", [(0, 0, 0)], [], col); o.modifiers.new("Nevada", "NODES").node_group = G; o.visible_shadow = False; return o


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
