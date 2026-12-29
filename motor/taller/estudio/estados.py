"""Barro, mojado y polvo sobre cualquier material (piel, ropa, máquinas), con un número de 0 a 1 para cada uno. Los números son
propiedades del objeto (`estado_barro`, `estado_mojado`, `estado_polvo`); en un personaje, todas sus piezas las copian del rig por
drivers. El grupo de nodos «Estado» va entre el color, la rugosidad y el relieve de siempre y el Principled."""
import bpy
import numpy as np

from comun import coloca, conductor, coords, lineal, nodos, propiedad, suave

NOMBRES = ("barro", "mojado", "polvo")
VERSION = 2                                                    # la del grupo: el que ya trajera un personaje guardado se pone al día aquí mismo


def grupo():
    g = next((x for x in bpy.data.node_groups if x.name.startswith("Estado") and not x.library), None)
    if g and g.get("version") == VERSION: return g
    if g: g.nodes.clear()
    else: g = bpy.data.node_groups.new("Estado", "ShaderNodeTree")
    g["version"] = VERSION; hay = {(s.in_out, s.name): s for s in g.interface.items_tree}; S = lambda n, in_out, socket_type: hay.get((in_out, n)) or g.interface.new_socket(n, in_out=in_out, socket_type=socket_type)
    for n, t, v in (("Color", "Color", (0.8, 0.8, 0.8, 1)), ("Rugosidad", "Float", 0.6), ("Especular", "Float", 0.5), ("Normal", "Vector", None), ("Cala", "Float", 1.0)):      # `Cala`: cuánto oscurece el agua; la tela la bebe, la piel no
        s = S(n, in_out="INPUT", socket_type="NodeSocket" + t)
        if v is not None: s.default_value = v
        else: s.hide_value = True
    for n, t in (("Color", "Color"), ("Rugosidad", "Float"), ("Especular", "Float"), ("Normal", "Vector"), ("Limpio", "Float")): S(n, in_out="OUTPUT", socket_type="NodeSocket" + t)      # `Limpio`: lo que se sigue viendo del material
    n = nodos(g); L = g.links.new; e = n("NodeGroupInput").outputs; at = lambda x, t="GEOMETRY": n("ShaderNodeAttribute", attribute_type=t, attribute_name=x).outputs["Fac"]; mat = lambda op, a, b=0.0, c=None: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b, **({2: c} if c is not None else {})}).outputs[0]
    rampa = lambda v, a, b: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": v, "From Min": a, "From Max": b}).outputs[0]; mez = lambda f, a, b, tipo="RGBA", modo="MIX": (n("ShaderNodeMix", data_type="RGBA", blend_type=modo, _ent={"Factor": f, 6: a, 7: b}).outputs[2] if tipo == "RGBA" else n("ShaderNodeMix", data_type="FLOAT", _ent={"Factor": f, 2: a, 3: b}).outputs[0])
    # INSTANCER: el número de la instancia si lo tiene (una máquina enlazada) y, si no, el del propio objeto
    co = n("ShaderNodeAttribute", attribute_name="reposo").outputs["Vector"]      # dónde estaba cada punto en reposo: la mancha va con la tela
    ruido = lambda esc, det=6.0, rug=0.6: n("ShaderNodeTexNoise", _ent={"Vector": co, "Scale": esc, "Detail": det, "Roughness": rug}).outputs[0]; r1, r2 = ruido(7.0), ruido(38.0); gr = n("ShaderNodeTexNoise", _ent={"Vector": co, "Scale": 160.0, "Detail": 3.0}).outputs[0]
    geo = n("ShaderNodeNewGeometry"); pun = rampa(geo.outputs["Pointiness"], 0.47, 0.56); ao = n("ShaderNodeAmbientOcclusion", samples=4, only_local=True, _ent={"Distance": 0.06}).outputs["AO"]; hueco = mat("SUBTRACT", 1.0, ao)
    ba, mo, po = (at("estado_" + x, "INSTANCER") for x in NOMBRES); baja, alta = at("zona_baja"), at("zona_alta")
    # barro: donde la zona, el relieve (cantos y pliegues) y el ruido pasan de un listón que baja al subir el barro. En los pies mandan las salpicaduras y no los manchones: si no, un zapato
    # salía cubierto y el otro limpio
    grande = mat("MULTIPLY_ADD", rampa(baja, 0.70, 0.95), -0.72, 1.0); fino = mat("SUBTRACT", 2.0, grande)
    v = mat("ADD", mat("ADD", mat("MULTIPLY", baja, 1.0), mat("MULTIPLY", mat("MULTIPLY_ADD", r1, 0.75, -0.37), grande)), mat("ADD", mat("MULTIPLY", mat("MULTIPLY_ADD", r2, 0.35, -0.17), fino), mat("ADD", mat("MULTIPLY", pun, 0.12), mat("MULTIPLY", hueco, 0.22)))); lis = mat("MULTIPLY_ADD", ba, -1.02, 1.12); mb = mat("MULTIPLY", rampa(mat("SUBTRACT", v, lis), -0.05, 0.10), rampa(ba, 0.0, 0.05))
    cb = n("ShaderNodeValToRGB", _ent={"Fac": mat("MULTIPLY_ADD", r2, 0.6, mat("MULTIPLY", r1, 0.4))}); cr = cb.color_ramp.elements; cr[0].position, cr[0].color, cr[1].position, cr[1].color = 0.30, lineal("#3a2517"), 0.72, lineal("#7a5636")
    # mojado: chorretones (Wave) que bajan desde donde cae el agua; con todo mojado, casi parejo
    ond = n("ShaderNodeTexWave", wave_type="BANDS", bands_direction="X", _ent={"Vector": n("ShaderNodeMapping", _ent={"Vector": co, "Scale": (1.0, 1.0, 0.16)}).outputs[0], "Scale": 5.5, "Distortion": 9.0, "Detail": 3.0, "Detail Scale": 1.6}).outputs[1]; mm = mat("MULTIPLY", rampa(mat("ADD", mat("ADD", mat("MULTIPLY", ond, 0.55), mat("MULTIPLY", alta, 0.45)), mat("ADD", mat("MULTIPLY_ADD", r1, 0.5, -0.25), mat("MULTIPLY_ADD", mo, 1.55, -1.0))), 0.0, 0.35), rampa(mo, 0.0, 0.05))
    # polvo: lo que cae, en hombros y cabeza; el del suelo, abajo
    zp = mat("MAXIMUM", mat("MULTIPLY", alta, 0.95), mat("MULTIPLY", baja, 0.8)); mp = mat("MULTIPLY", mat("MULTIPLY", rampa(mat("ADD", mat("ADD", zp, mat("MULTIPLY", mat("MULTIPLY_ADD", r1, 0.8, -0.4), grande)), mat("MULTIPLY", hueco, 0.2)), mat("MULTIPLY_ADD", po, -0.95, 0.95), mat("MULTIPLY_ADD", po, -0.75, 1.30)), mat("MULTIPLY_ADD", gr, 0.5, 0.45)), mat("MULTIPLY", rampa(po, 0.0, 0.05), mat("SUBTRACT", 1.0, mat("MULTIPLY", mm, 0.85)))); cp = n("ShaderNodeValToRGB", _ent={"Fac": r2}); cr = cp.color_ramp.elements; cr[0].position, cr[0].color, cr[1].position, cr[1].color = 0.3, lineal("#9b8a70"), 0.7, lineal("#c2b496")
    c = mez(mat("MULTIPLY", mp, 0.85), e["Color"], cp.outputs[0]); c = mez(mb, c, cb.outputs[0]); osc = n("ShaderNodeHueSaturation", _ent={"Saturation": 1.12, "Value": 0.52, "Color": c}).outputs[0]; c = mez(mat("MULTIPLY", mm, mat("MAXIMUM", e["Cala"], mb)), c, osc)
    ru = mez(mp, e["Rugosidad"], 0.97, "F"); ru = mez(mb, ru, 0.82, "F"); ru = mez(mm, ru, mez(e["Cala"], 0.16, mez(mb, 0.36, 0.28, "F"), "F"), "F"); es = mez(mp, e["Especular"], 0.15, "F"); es = mez(mm, es, 0.75, "F")
    got = n("ShaderNodeTexVoronoi", feature="SMOOTH_F1", _ent={"Vector": co, "Scale": 210.0, "Smoothness": 0.4, "Randomness": 1.0}).outputs[0]; gota = mat("MULTIPLY", rampa(got, 0.42, 0.12), mat("MULTIPLY", mm, rampa(r2, 0.42, 0.62)))
    b1 = n("ShaderNodeBump", _ent={"Strength": 0.7, "Distance": 0.006, "Height": mat("MULTIPLY", mb, mat("ADD", mat("MULTIPLY", r2, 0.9), mat("ADD", mat("MULTIPLY", gr, 0.25), 0.5))), "Normal": e["Normal"]}).outputs[0]; b2 = n("ShaderNodeBump", _ent={"Strength": 0.35, "Distance": 0.0012, "Height": gota, "Normal": b1}).outputs[0]
    s = n("NodeGroupOutput")
    for k, v in (("Color", c), ("Rugosidad", ru), ("Especular", es), ("Normal", b2), ("Limpio", mat("SUBTRACT", 1.0, mat("MAXIMUM", mb, mat("MULTIPLY", mp, 0.8))))): L(v, s.inputs[k])
    coloca(g); return g


def en_material(m):
    """Mete el grupo «Estado» delante de cada Principled del material (una sola vez)."""
    if not m or not m.use_nodes or any(x.type == "GROUP" and x.node_tree and x.node_tree.name.startswith("Estado") for x in m.node_tree.nodes): return
    for b in [x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"]:
        t = m.node_tree; g = t.nodes.new("ShaderNodeGroup"); g.node_tree = grupo(); g.inputs["Cala"].default_value = 0.10 if "piel" in m.name.lower() else 1.0; g.location = (b.location.x - 220, b.location.y - 60)
        for a, z in (("Color", "Base Color"), ("Rugosidad", "Roughness"), ("Especular", "Specular IOR Level"), ("Normal", "Normal")):
            i = b.inputs[z]
            if i.links: t.links.new(i.links[0].from_socket, g.inputs[a])
            elif a != "Normal": g.inputs[a].default_value = i.default_value
            elif a == "Normal": t.links.new(t.nodes.new("ShaderNodeNewGeometry").outputs["Normal"], g.inputs[a])
            t.links.new(g.outputs[a], i)
        i = b.inputs["Metallic"]                               # el barro no es de metal: sobre acero, sin esto, parecía óxido
        if "Limpio" in g.outputs and (i.links or i.default_value > 0): x = t.nodes.new("ShaderNodeMath"); x.operation = "MULTIPLY"; x.location = (b.location.x - 110, b.location.y - 220); t.links.new(g.outputs["Limpio"], x.inputs[0]); x.inputs[1].default_value = i.default_value; i.links and t.links.new(i.links[0].from_socket, x.inputs[1]); t.links.new(x.outputs[0], i)


def zonas(o, baja, alta):
    """Los tres datos por vértice que lee el grupo: dónde estaba, si es zona baja (salpica el barro) y si es alta (cae el agua y el polvo)."""
    p = coords(o.data.shape_keys.key_blocks[0].data if o.data.shape_keys else o.data.vertices); me = o.data
    for n, t, k, v in (("reposo", "FLOAT_VECTOR", "vector", p), ("zona_baja", "FLOAT", "value", baja), ("zona_alta", "FLOAT", "value", alta)):
        a = me.attributes.get(n) or me.attributes.new(n, t, "POINT"); a.data.foreach_set(k, np.asarray(v, np.float32).ravel())


def en_personaje(rig, objetos, alto, manos):
    """Los tres números en el rig, sus drivers en cada pieza, y las zonas del cuerpo: el barro sube de los pies a la rodilla y sigue
    muslo arriba; las manos y las rodillas, antes que lo de alrededor."""
    for n, q in zip(NOMBRES, ("Barro: 0 limpio, 0,6 hasta las rodillas, 1 hasta la cintura", "Mojado: 0 seco, 1 empapado", "Polvo o tierra seca")): propiedad(rig, "estado_" + n, 0, 0, 1, q)
    for o in objetos:
        if o.type not in ("MESH", "CURVES"): continue
        for n in NOMBRES: o["estado_" + n] = 0.0; o.property_overridable_library_set(f'["estado_{n}"]', True); conductor(o, f'["estado_{n}"]', "v", v=(rig, f'["estado_{n}"]'))
        if o.type != "MESH": continue
        p = coords(o.data.shape_keys.key_blocks[0].data if o.data.shape_keys else o.data.vertices); z = p[:, 2] / alto; N = np.empty(len(p) * 3); o.data.vertices.foreach_get("normal", N); N = N.reshape(-1, 3)
        baja = np.interp(z, [0, 0.08, 0.22, 0.29, 0.36, 0.5, 0.65], [1.05, 0.95, 0.66, 0.66, 0.42, 0.20, 0.05]) + 0.10 * (N[:, 1] < -0.3) * (np.abs(z - 0.27) < 0.05)
        for c in manos: baja = np.maximum(baja, 0.72 * (1 - suave(0.055 * alto, 0.13 * alto, np.linalg.norm(p - np.array(c), axis=1))))
        alta = suave(0.62, 0.86, z) * (0.35 + 0.65 * suave(0.0, 0.7, N[:, 2])); zonas(o, baja, alta)
        for m in o.data.materials: en_material(m)


def en_objeto(objetos):
    """Lo mismo para una máquina o un mueble: el barro, por debajo; el polvo y el agua, por arriba."""
    ms = [o for o in objetos if o.type == "MESH" and len(o.data.vertices)]
    if not ms: return
    W = {o: np.c_[coords(o.data.vertices), np.ones(len(o.data.vertices))] @ np.array(o.matrix_world).T for o in ms}; a, b = min(w[:, 2].min() for w in W.values()), max(w[:, 2].max() for w in W.values())
    for o in ms:
        z = (W[o][:, 2] - a); N = np.empty(len(z) * 3); o.data.vertices.foreach_get("normal", N); nz = (N.reshape(-1, 3) @ np.array(o.matrix_world.to_3x3()).T)[:, 2]; zonas(o, 0.95 - 0.75 * suave(0, max(0.35, min(1.1, 0.5 * (b - a))), z), 0.35 + 0.65 * suave(0, 0.7, nz)); o.data.attributes["reposo"].data.foreach_set("vector", W[o][:, :3].astype(np.float32).ravel())
        for n in NOMBRES: o["estado_" + n] = 0.0; o.property_overridable_library_set(f'["estado_{n}"]', True)
        for m in o.data.materials: en_material(m)
