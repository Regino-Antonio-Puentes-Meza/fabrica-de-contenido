"""Piezas sueltas con las que se hacen los objetos y los escenarios: cajas, cilindros, tubos por puntos, bloques extruidos, terrenos."""
import bpy
import numpy as np

from comun import lineal, malla, nodos


def material(nombre, color, rugosidad=0.6, metal=0.0, desgaste=0.0, relieve=0.0, escala=6.0, luz=0.0, capa=0.0):
    """Un material PBR; si ya existe con ese nombre, el mismo. `desgaste`: cantos y manchas más claros o con óxido; `relieve`: grano."""
    m = bpy.data.materials.get(nombre)
    if m: return m
    m = bpy.data.materials.new(nombre); m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]; n = nodos(t); E = b.inputs; E["Base Color"].default_value = lineal(color); E["Roughness"].default_value = rugosidad; E["Metallic"].default_value = metal; E["Coat Weight"].default_value = capa
    if luz: E["Emission Color"].default_value = lineal(color); E["Emission Strength"].default_value = luz
    if desgaste or relieve:
        co = n("ShaderNodeTexCoord").outputs["Object"]; r = n("ShaderNodeTexNoise", _ent={"Vector": co, "Scale": escala, "Detail": 8.0, "Roughness": 0.65}).outputs[0]
        if relieve: t.links.new(n("ShaderNodeBump", _ent={"Strength": relieve, "Distance": 0.02, "Height": r}).outputs[0], E["Normal"])
        if desgaste:
            pu = n("ShaderNodeMapRange", _ent={"Value": n("ShaderNodeNewGeometry").outputs["Pointiness"], "From Min": 0.51, "From Max": 0.58}).outputs[0]; ma = n("ShaderNodeMapRange", _ent={"Value": r, "From Min": 0.55, "From Max": 0.72}).outputs[0]; f = n("ShaderNodeMath", operation="MULTIPLY", _ent={0: n("ShaderNodeMath", operation="MAXIMUM", _ent={0: pu, 1: ma}).outputs[0], 1: desgaste}).outputs[0]
            ox = "#5a3826" if metal or capa else "#8a8378"; t.links.new(n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": f, 6: lineal(color), 7: lineal(ox)}).outputs[2], E["Base Color"]); t.links.new(n("ShaderNodeMix", data_type="FLOAT", _ent={"Factor": f, 2: rugosidad, 3: 0.85}).outputs[0], E["Roughness"])
    return m


def pintada(c, color):
    """La misma cosa, de otro color: el material que más se ve de ella, repintado; los herrajes, las gomas y lo demás, como están. Si era de metal, ahora está pintada. El bulto rayado de lo que aún no se ha modelado no se pinta."""
    if not color or c.name.startswith("PENDIENTE_"): return c
    n = f"{c.name} · {color}"
    if r := bpy.data.collections.get(n): return r
    ve = {}
    for o in c.all_objects:
        if o.type != "MESH" or not o.material_slots: continue
        k = len(o.data.polygons); a, q = np.empty(k), np.empty(k, int); o.data.polygons.foreach_get("area", a); o.data.polygons.foreach_get("material_index", q); e = abs(o.matrix_world.determinant()) ** (2 / 3) or 1.0
        for x in np.unique(q):
            if w := o.material_slots[min(int(x), len(o.material_slots) - 1)].material: ve[w] = ve.get(w, 0.0) + e * float(a[q == x].sum())
    if not ve: return c
    de = max(ve, key=ve.get); m = de.copy(); m.name = n; li = lineal(color)
    for b in [x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"] if m.node_tree else ():
        s = b.inputs["Base Color"]; metal = b.inputs["Metallic"].default_value > 0.5
        while s.links:                                         # aguas arriba, hasta el color de partida: por debajo del estado (barro, polvo) y del desgaste
            a = s.links[0].from_node; s = next((x for x in a.inputs if x.type == "RGBA" and x.enabled and (a.type != "GROUP" or x.name == "Color")), None)
            if s is None: break
        if s is None: x = m.node_tree.nodes.new("ShaderNodeMix"); x.data_type, x.blend_type = "RGBA", "COLOR"; y = b.inputs["Base Color"]; m.node_tree.links.new(y.links[0].from_socket, x.inputs[6]); x.inputs[0].default_value, x.inputs[7].default_value = 1.0, li; m.node_tree.links.new(x.outputs[2], y)
        else: s.default_value = li
        if metal: b.inputs["Metallic"].default_value, b.inputs["Coat Weight"].default_value = 0.0, 0.35
    r = bpy.data.collections.new(n); r.instance_offset = c.instance_offset; r.color_tag = c.color_tag; de_ = {o: o.copy() for o in c.all_objects}
    for o, q in de_.items():
        q.parent = de_.get(o.parent); q.matrix_parent_inverse = o.matrix_parent_inverse.copy(); r.objects.link(q)
        for s in q.material_slots:
            if s.material == de: s.link = "OBJECT"; s.material = m
    return r


def _ya(o, sitio, giro, canto=0.0, pasos=2, plano=False):
    o.location = sitio; o.rotation_euler = np.radians(giro)
    if plano: o.data.polygons.foreach_set("use_smooth", [False] * len(o.data.polygons))
    if canto: b = o.modifiers.new("Canto", "BEVEL"); b.width = canto; b.segments = pasos; b.limit_method = "ANGLE"; b.harden_normals = False
    return o


def caja(n, col, tam, sitio, mat, giro=(0, 0, 0), canto=0.01):
    """Una caja de tamaño `tam` (x, y, z) centrada en `sitio`, con los cantos matados. `giro`, en grados."""
    x, y, z = (t / 2 for t in tam); vs = [(a, b, c) for a in (-x, x) for b in (-y, y) for c in (-z, z)]; return _ya(malla(n, vs, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], col, mats=[mat]), sitio, giro, min(canto, min(tam) * 0.3), plano=True)


def torno(n, col, perfil, sitio, mat, giro=(0, 0, 0), lados=32):
    """Una pieza de revolución sobre su eje Z: `perfil`, los puntos (radio, altura)."""
    an = np.linspace(0, 2 * np.pi, lados, endpoint=False); vs = [(max(r, 1e-4) * np.cos(a), max(r, 1e-4) * np.sin(a), z) for r, z in perfil for a in an]; fs = [(i * lados + j, i * lados + (j + 1) % lados, (i + 1) * lados + (j + 1) % lados, (i + 1) * lados + j) for i in range(len(perfil) - 1) for j in range(lados)]
    o = malla(n, vs, fs, col, mats=[mat]); o.shadow_terminator_geometry_offset = 0.1; e = o.modifiers.new("Aristas", "EDGE_SPLIT"); e.split_angle = np.radians(40); return _ya(o, sitio, giro)


def cilindro(n, col, r, alto, sitio, mat, giro=(0, 0, 0), lados=28, canto=0.0):
    """Un cilindro macizo centrado en `sitio`, de pie; tumbado, con giro (90, 0, 0) mira a y, y con (0, 90, 0), a x."""
    c = min(canto or 0.06 * min(r, alto), 0.02); h = alto / 2; return torno(n, col, [(0, -h), (r - c, -h), (r, -h + c), (r, h - c), (r - c, h), (0, h)], sitio, mat, giro, lados)


def hueco(n, col, r, grueso, alto, sitio, mat, giro=(0, 0, 0), lados=40):
    """Un tubo recto y abierto por los dos lados: `r` por fuera, y la pared, de `grueso`."""
    h = alto / 2; i = r - grueso; return torno(n, col, [(i, -h), (r, -h), (r, h), (i, h), (i, -h)], sitio, mat, giro, lados)


def tubo(n, col, puntos, r, mat, lados=12, cierra=False):
    """Un tubo macizo que pasa por los puntos (x, y, z). `r` puede ser uno por punto; `cierra`: el último se une al primero."""
    p = np.array(puntos, float); m = len(p); r = np.broadcast_to(r, m); vs, fs = [], []; u0 = None
    for i in range(m):
        a, b = (p[i - 1], p[(i + 1) % m]) if cierra else (p[max(0, i - 1)], p[min(m - 1, i + 1)]); t = (b - a) / max(1e-9, np.linalg.norm(b - a)); u = np.cross(t, [0, 0, 1] if abs(t[2]) < 0.95 else [1, 0, 0]) if u0 is None else u0 - t * (u0 @ t); u /= np.linalg.norm(u); u0 = u; v = np.cross(t, u); vs += [p[i] + r[i] * (np.cos(c) * u + np.sin(c) * v) for c in np.linspace(0, 2 * np.pi, lados, endpoint=False)]
    for i in range(m if cierra else m - 1): fs += [(i * lados + j, i * lados + (j + 1) % lados, ((i + 1) % m) * lados + (j + 1) % lados, ((i + 1) % m) * lados + j) for j in range(lados)]
    if not cierra: fs += [tuple(range(lados))[::-1], tuple((m - 1) * lados + j for j in range(lados))]
    o = malla(n, vs, fs, col, mats=[mat])
    if not cierra: o.modifiers.new("Aristas", "EDGE_SPLIT").split_angle = np.radians(50)      # las tapas, planas
    return o


def perfil(n, col, contorno, ancho, sitio, mat, giro=(0, 0, 0), canto=0.015):
    """Un contorno (y, z) con `ancho` en x: brazos de máquina, carrocerías, cuñas."""
    c = np.array(contorno, float); m = len(c); w = ancho / 2; vs = [(-w, y, z) for y, z in c] + [(w, y, z) for y, z in c]; return _ya(malla(n, vs, [tuple(range(m)), tuple(range(2 * m - 1, m - 1, -1))] + [(j, m + j, m + (j + 1) % m, (j + 1) % m) for j in range(m)], col, mats=[mat]), sitio, giro, canto, plano=True)


def bulto(n, col, r, sitio, mat, az, ruido=0.12, aplasta=(1, 1, 1), sub=4, anguloso=0.0):
    """Una bola con bultos: rocas, copas de árbol, montones de tierra."""
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); c = np.array([v.co[:] for v in bm.verts]); fs = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free(); d = np.ones(len(c))
    for e, w in ((2.3, 1.0), (4.7, 0.5), (9.5, 0.25)): a = az.normal(0, e, (3, 3)); f = az.uniform(0, 6.3, 3); d += ruido * w * np.sin(c @ a + f).prod(axis=1) * 2.2
    if anguloso:
        for q in az.normal(0, 1, (9, 3)): q /= np.linalg.norm(q); s = c * d[:, None] @ q; l = az.uniform(0.72, 0.95); d = np.where(s > l, d * (1 - anguloso * (1 - l / np.maximum(s, 1e-6))), d)
    o = malla(n, c * d[:, None] * np.array(aplasta) * r, fs, col, mats=[mat]); o.location = sitio; return o


def espejo(f, *lados):
    """Lo que va a los dos lados: llama a `f(-1)` y a `f(1)`."""
    for s in lados or (-1, 1): f(s)
