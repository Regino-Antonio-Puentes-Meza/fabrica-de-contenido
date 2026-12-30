"""Nubes con volumen: una tormenta que se ve venir, un cúmulo, un techo de nubes.

No es una malla. Geometry Nodes calcula una rejilla de densidad (unos bultos que dan la forma, la coliflor con Voronoi de varias octavas y los jirones con un Noise 3D fractal)
y Cycles la atraviesa como lo que es, agua en el aire: el borde se deshace, el sol la enciende por arriba y la panza se queda a oscuras porque la luz no llega.
No hay simulación ni fichero de caché: con los mismos números sale la misma nube, en cualquier máquina y en cualquier fotograma."""
import bpy
import numpy as np

from comun import coloca, lineal, malla, nodos

# cómo es cada una: bultos (cuántos, y qué parte de ellos arriba), cuánto se abre el yunque, coliflor, jirones, lo blando que es el borde, densidad (cuánta luz para por metro, para una nube de 100 m de alto), y cómo queda la panza: su resplandor y la luz que se come
CLASES = {"tormenta": dict(bultos=15, yunque=0.60, coliflor=1.15, jirones=0.45, borde=0.10, densa=0.34, panza="#39434f", gris="#8c98a8", luz=0.045),
          "cumulo": dict(bultos=9, yunque=0.0, coliflor=1.0, jirones=0.35, borde=0.12, densa=0.22, panza="#8d9aa8", gris="#dfe5eb", luz=0.10),
          "techo": dict(bultos=18, yunque=0.0, coliflor=0.5, jirones=0.8, borde=0.24, densa=0.16, panza="#4b5561", gris="#a3adb9", luz=0.08)}


def _bultos(az, k, clase):
    """La forma, en una caja de 1 x 1 x 1 con la base en 0: [(centro, radios)…]."""
    n, B = k["bultos"], []
    if clase == "techo": return [((az.uniform(-0.42, 0.42), az.uniform(-0.40, 0.40), az.uniform(0.34, 0.62)), (az.uniform(0.16, 0.26), az.uniform(0.16, 0.26), az.uniform(0.26, 0.40))) for _ in range(n)]
    for i in range(n):                                          # ancha abajo, torres en el medio, más altas cuanto más al centro
        x = -0.36 + 0.72 * (i + 0.5) / n + az.uniform(-0.04, 0.04); y = az.uniform(-0.18, 0.18); torre = np.exp(-(x / 0.22) ** 2) * az.uniform(0.72, 1.0); z = 0.20 + 0.44 * torre * az.uniform(0.45, 1.0); r = 0.15 + 0.07 * torre; B.append(((x, y, z), (r, r * 1.35, r * az.uniform(1.0, 1.35))))
    B += [((x, 0.0, 0.17), (0.22, 0.30, 0.15)) for x in (-0.24, 0.0, 0.24)]                                  # la panza, seguida
    if k["yunque"]: B += [((0.0, 0.0, 0.70), (0.17, 0.24, 0.24))] + [((x * k["yunque"], 0.0, 0.82), (0.27, 0.30, 0.075)) for x in (-0.50, 0.0, 0.42)]      # arriba el aire no la deja subir más, y se abre
    return B


def _rejilla(k, B, medidas, voxeles, semilla):
    """El grupo de Geometry Nodes: de la forma a la densidad, voxel a voxel."""
    G = bpy.data.node_groups.new("Nube", "GeometryNodeTree"); G.is_modifier = True; E = G.interface.new_socket; E("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); E("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    for q, v in (("Coliflor", k["coliflor"]), ("Jirones", k["jirones"]), ("Cubre", 1.0)): s = E(q, in_out="INPUT", socket_type="NodeSocketFloat"); s.default_value, s.min_value, s.max_value = v, 0, 2
    n = nodos(G); en = n("NodeGroupInput").outputs; m = lambda op, a, b=0.0, c=None: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b, **({2: c} if c is not None else {})}).outputs[0]; ve = lambda op, a, b, s=0: n("ShaderNodeVectorMath", operation=op, _ent={0: a, 1: b}).outputs[s]; ram = lambda v, a, b: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": v, "From Min": a, "From Max": b}).outputs[0]
    A, F, H = medidas; p = n("GeometryNodeInputPosition").outputs[0]; u = ve("DIVIDE", p, (A, F, H)); real = ve("ADD", ve("DIVIDE", p, (H, H, H)), (semilla * 3.17, semilla * 1.31, 0.0))      # `u`, la caja; `real`, en alturas de nube: los ruidos no se estiran
    tuerce = n("ShaderNodeTexNoise", noise_dimensions="3D", _ent={"Vector": real, "Scale": 2.6, "Detail": 2.0}).outputs[1]; u = ve("ADD", u, ve("MULTIPLY", ve("SUBTRACT", tuerce, (0.5, 0.5, 0.5)), (0.10, 0.10, 0.10)))
    d = None
    for c, r in B: q = m("SUBTRACT", 1.0, ve("LENGTH", ve("DIVIDE", ve("SUBTRACT", u, c), r), (0, 0, 0), 1)); d = q if d is None else m("SMOOTH_MAX", d, q, 0.12)
    # la coliflor: bolas sobre bolas, cada octava más pequeña. Más prieta arriba, donde sube; abajo se deshace en jirones
    z = n("ShaderNodeSeparateXYZ", _ent={"Vector": u}).outputs["Z"]; sube = ram(z, 0.10, 0.45)
    bo = n("ShaderNodeTexVoronoi", voronoi_dimensions="3D", feature="F1", normalize=True, _ent={"Vector": real, "Scale": 4.6, "Detail": 3.0, "Roughness": 0.50, "Lacunarity": 2.3}).outputs["Distance"]; fi = n("ShaderNodeTexNoise", noise_dimensions="3D", noise_type="FBM", normalize=True, _ent={"Vector": real, "Scale": 4.4, "Detail": 9.0, "Roughness": 0.60, "Lacunarity": 2.1}).outputs[0]
    d = m("ADD", d, m("MULTIPLY", m("SUBTRACT", 0.30, bo), m("MULTIPLY", en["Coliflor"], m("MULTIPLY_ADD", sube, 1.4, 0.6)))); d = m("ADD", d, m("MULTIPLY", m("SUBTRACT", fi, 0.5), m("MULTIPLY", en["Jirones"], m("MULTIPLY_ADD", sube, -0.9, 1.9))))
    base = ram(z, 0.02, 0.10); borde = m("MULTIPLY", ram(m("ABSOLUTE", n("ShaderNodeSeparateXYZ", _ent={"Vector": ve("DIVIDE", p, (A, F, H))}).outputs["X"]), 0.5, 0.43), ram(m("ABSOLUTE", n("ShaderNodeSeparateXYZ", _ent={"Vector": ve("DIVIDE", p, (A, F, H))}).outputs["Y"]), 0.5, 0.42))
    de = m("MULTIPLY", m("MULTIPLY", ram(d, 0.0, k["borde"]), base), m("MULTIPLY", borde, en["Cubre"])); por = max(medidas) / voxeles; cu = n("GeometryNodeVolumeCube", _ent={"Density": de, "Min": (-A / 2, -F / 2, 0.0), "Max": (A / 2, F / 2, H), **{f"Resolution {e}": max(8, int(round(x / por))) for e, x in zip("XYZ", medidas)}})
    G.links.new(n("GeometryNodeSetMaterial", _ent={"Geometry": cu.outputs[0], "Material": bpy.data.materials[k["material"]]}).outputs[0], n("NodeGroupOutput").inputs[0]); coloca(G); return G


def _material(nombre, k, medidas, densidad):
    """Agua en el aire. La luz que rebota muchas veces por dentro no se calcula (costaría horas): la suple un resplandor muy leve, gris azulado, más oscuro en la panza."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True; m.cycles.volume_step_rate = 4.0      # a pasos de cuatro cubitos sale la misma nube (45 dB contra uno a uno, y sin parpadeo) en 19 s y no en 31
    t = m.node_tree; t.nodes.clear(); n = nodos(t); H = medidas[2]; mat = lambda op, a, b=0.0: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]
    de = n("ShaderNodeAttribute", attribute_name="density").outputs["Fac"]; co = n("ShaderNodeTexCoord").outputs["Object"]; z = mat("DIVIDE", n("ShaderNodeSeparateXYZ", _ent={"Vector": co}).outputs["Z"], H); sube = n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": z, "From Min": 0.08, "From Max": 0.62}).outputs[0]
    # el detalle que no cabe en la rejilla: muerde solo el borde, que es donde se ve
    fino = n("ShaderNodeTexNoise", noise_dimensions="3D", _ent={"Vector": co, "Scale": 26.0 / H, "Detail": 4.0, "Roughness": 0.62}).outputs[0]; de = n("ShaderNodeMath", operation="MULTIPLY_ADD", use_clamp=True, _ent={0: mat("SUBTRACT", fino, 0.62), 1: mat("MULTIPLY", mat("SUBTRACT", 1.0, de), 1.5), 2: de}).outputs[0]; ex = mat("MULTIPLY", de, k["densa"] * densidad * 100.0 / H)
    c = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": sube, 6: lineal(k["panza"]), 7: lineal("#e9eef3")}).outputs[2]; agua = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": sube, 6: lineal(k["gris"]), 7: lineal("#f4f6f8")}).outputs[2]; v = n("ShaderNodeVolumePrincipled", _ent={"Color": agua, "Density": ex, "Anisotropy": 0.30, "Emission Color": c, "Emission Strength": mat("MULTIPLY", ex, k["luz"])}); v.inputs["Density Attribute"].default_value = ""; t.links.new(v.outputs[0], n("ShaderNodeOutputMaterial").inputs["Volume"]); coloca(t); return m


def cortina(nombre, col, sitio, ancho, alto, fuerza=0.8, color="#5d6b78"):
    """La lluvia de lejos: un velo gris con vetas, que se deshace por los lados y por arriba. De cerca no vale: ahí llueve de verdad (`llueve`)."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); n = nodos(t); uv = n("ShaderNodeSeparateXYZ", _ent={"Vector": n("ShaderNodeTexCoord").outputs["Generated"]}); x, z = uv.outputs["X"], uv.outputs["Z"]; mu = lambda a, b: n("ShaderNodeMath", operation="MULTIPLY", _ent={0: a, 1: b}).outputs[0]; ram = lambda v, a, b: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": v, "From Min": a, "From Max": b}).outputs[0]
    ve = n("ShaderNodeTexNoise", _ent={"Vector": n("ShaderNodeCombineXYZ", _ent={"X": n("ShaderNodeMath", operation="ADD", _ent={0: mu(x, 26.0), 1: mu(z, 5.0)}).outputs[0], "Z": mu(z, 0.8)}).outputs[0], "Scale": 1.0, "Detail": 3.0}).outputs[0]; k = mu(mu(mu(ram(x, 0.0, 0.30), ram(x, 1.0, 0.70)), ram(z, 1.0, 0.72)), mu(ram(ve, 0.25, 0.75), fuerza))
    t.links.new(n("ShaderNodeMixShader", _ent={0: k, 1: n("ShaderNodeBsdfTransparent").outputs[0], 2: n("ShaderNodeEmission", _ent={"Color": lineal(color), "Strength": 0.75}).outputs[0]}).outputs[0], n("ShaderNodeOutputMaterial").inputs[0]); a, h = ancho / 2, alto; o = malla(nombre, [(-a, 0, 0), (a, 0, 0), (a, 0, h), (-a, 0, h)], [(0, 1, 2, 3)], col, mats=[m]); o.location = sitio; o.visible_shadow = False; return o


def nube(esc, col, sitio, clase="tormenta", ancho=260.0, alto=None, fondo=None, semilla=1, densidad=1.0, detalle=240, llueve=0.0, suelo=0.0, nombre="Nube de tormenta"):
    """Una nube con volumen. `sitio`: el centro de su base. `ancho`, `alto` y `fondo`, en metros. `densidad`: 1, la de su clase; con 0,5 se transparenta. `detalle`: cuántos cubitos a lo ancho
    (240 para una que se ve entera a lo lejos; 120 en una previa o si solo es fondo; 360 si llena el cuadro). `llueve`, de 0 a 1: los velos de lluvia que le cuelgan hasta `suelo`.
    Devuelve el objeto: para que venga, se le dan claves a su sitio."""
    if clase not in CLASES: raise ValueError(f"no hay una nube «{clase}». Hay {', '.join(CLASES)}")
    k = dict(CLASES[clase]); alto = alto or ancho * {"tormenta": 0.52, "cumulo": 0.55, "techo": 0.16}[clase]; fondo = fondo or ancho * {"techo": 1.0}.get(clase, 0.42); az = np.random.default_rng(semilla); M = (float(ancho), float(fondo), float(alto)); ma = _material(nombre, k, M, densidad); k["material"] = ma.name
    o = malla(nombre, [(0, 0, 0)], [], col, mats=[ma]); o.location = sitio; o.modifiers.new("Nube", "NODES").node_group = _rejilla(k, _bultos(az, k, clase), M, detalle, semilla)
    c = esc.cycles; c.volume_step_rate = 1.0; c.volume_max_steps = 256; c.volume_bounces = max(c.volume_bounces, 1)
    if llueve:
        x, y, z = sitio
        for i, (dx, dy, an, f) in enumerate(((-0.03, -0.10, 0.62, 1.0), (0.10, -0.16, 0.36, 0.82), (-0.18, -0.20, 0.30, 0.76))): q = cortina(f"{nombre} · velo {i + 1}", col, (dx * ancho, dy * fondo, suelo - z), an * ancho, z - suelo + 0.22 * alto, llueve * f); q.parent = o
    return o
