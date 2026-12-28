"""Los escenarios: cada uno en su .blend, con el personaje ENLAZADO (colección Character_Linked), nunca copiado.

    blender -b --python motor/taller/estudio/escenarios.py -- <personaje.blend> <carpeta de salida> estudio|urbano|naturaleza [postura]

`estudio` lo trae como library override (se puede posar y animar aquí): coge una taza, con la cámara en órbita y luego en dron.
`urbano` y `naturaleza`, como Collection Instance: lo más ligero, con la postura que tenga en su fichero.
"""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agarre as G      # noqa: E402
import camaras as K      # noqa: E402
from comun import PERSONAJE, coleccion, lineal, malla, nodos, objeto      # noqa: E402


def suelto(nombre, color, rugosidad=0.6):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = lineal(color); b.inputs["Roughness"].default_value = rugosidad; return m


def luz(col, nombre, sitio, a, fuerza, tam, color="#ffffff"):
    l = bpy.data.lights.new(nombre, "AREA"); l.energy = fuerza; l.size = tam; l.color = lineal(color)[:3]; o = objeto(nombre, l, col); o.location = sitio; o.rotation_euler = (Vector(a) - Vector(sitio)).to_track_quat("-Z", "Y").to_euler(); return o


def caja(nombre, col, tam, sitio, mat, canto=0.0):
    x, y, z = (t / 2 for t in tam); vs = [(a, b, c) for a in (-x, x) for b in (-y, y) for c in (-z, z)]; o = malla(nombre, vs, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], col, mats=[mat]); o.data.polygons.foreach_set("use_smooth", [False] * 6); o.location = sitio
    if canto: b = o.modifiers.new("Canto", "BEVEL"); b.width = canto; b.segments = 3
    return o


def cielo(fuerza, sol, giro, color="#fff0dc", grados=1.5):
    """Un cielo en degradado y el sol. (Sin HDRI: nada que bajar ni que atribuir.)"""
    w = bpy.data.worlds.new("Cielo"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes.clear(); n = nodos(w.node_tree); z = n("ShaderNodeSeparateXYZ", _ent={"Vector": n("ShaderNodeTexCoord").outputs["Generated"]}); r = n("ShaderNodeValToRGB", _ent={"Fac": z.outputs["Z"]}); e = r.color_ramp.elements
    e[0].position, e[0].color = 0.0, lineal("#dfe9ee"); e[1].position, e[1].color = 0.55, lineal("#6fa3d6"); w.node_tree.links.new(n("ShaderNodeBackground", _ent={"Color": r.outputs[0], "Strength": fuerza}).outputs[0], n("ShaderNodeOutputWorld").inputs[0])
    l = bpy.data.lights.new("Sol", "SUN"); l.energy = sol; l.angle = np.radians(grados * 2); l.color = lineal(color)[:3]; o = objeto("Sol", l, bpy.context.scene.collection); o.rotation_euler = np.radians(giro); return o


def ajustes(esc, muestras=128):
    esc.render.fps = 30; esc.render.engine = "CYCLES"; esc.cycles.samples = muestras; esc.cycles.use_denoising = True; esc.render.resolution_x, esc.render.resolution_y = 1080, 1920; esc.view_settings.look = "AgX - Medium High Contrast"


def enlaza(personaje, col, editable):
    """La colección del personaje, enlazada con ruta relativa. `editable`: library override; si no, una instancia."""
    r = bpy.path.relpath(str(personaje))
    with bpy.data.libraries.load(r, link=True, relative=True) as (hay, trae): trae.collections = [PERSONAJE]
    c = trae.collections[0]; e = objeto("Personaje", None, col); e.instance_type = "COLLECTION"; e.instance_collection = c
    if not editable: return e, None
    esc, vl = bpy.context.scene, bpy.context.view_layer; vl.update(); c.override_hierarchy_create(esc, vl, reference=e, do_fully_editable=True)
    e.instance_type = "NONE"; e.instance_collection = None; vl.update()      # la instancia original, fuera: si no, hay dos cuerpos en el mismo sitio
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o.override_library and o.library is None and not o.name.endswith("metarig")); return e, rig


def postura(rig, nombre):
    """Otra postura de su biblioteca, en una pista NLA nueva de este escenario: la acción sigue siendo la del personaje."""
    ac = next((a for a in bpy.data.actions if a.name == "postura_" + nombre), None)
    if not ac: raise SystemExit(f"no hay postura «{nombre}»")
    t = rig.animation_data.nla_tracks.new(); t.name = "postura aquí · " + nombre; s = t.strips.new(nombre, 1, ac); s.action_slot = ac.slots[0]; s.extrapolation = "HOLD"


def estudio(esc, col, personaje, pos):
    e, rig = enlaza(personaje, col, True); k, alto = rig["escala"], rig["alto"]; mu, cam = coleccion("Muestra"), coleccion("Camaras"); en = next(o for o in bpy.data.objects if o.name.startswith("Agarre_objeto") and o.library is None)
    if pos: postura(rig, pos)
    esc.frame_start, esc.frame_end = 1, 360; B = rig.data.bones; hom = B["ORG-upper_arm.R"].head_local; L = B["ORG-upper_arm.R"].length + B["ORG-forearm.R"].length; R, H = 0.021 * k, 0.062 * k; rig["radio_objeto"] = R
    c0 = hom + Vector((0.16 * L, -0.92 * L, -0.42 * L)); en.location = c0; t = G.taza(mu, k, R, H); t.location = c0; t.rotation_euler.z = np.radians(200); t.data.materials.append(suelto("Loza", "#e8c15a", 0.25))
    rm, zt = 0.15 * alto / 1.7, c0.z - H / 2; an = np.linspace(0, 2 * np.pi, 48, endpoint=False); vs = [(rm * a * np.cos(x), rm * a * np.sin(x), z) for a, z in ((1, 0), (1, -0.022), (0.12, -0.03), (0.12, 0.03 - zt), (0.8, 0.012 - zt), (0.8, -zt)) for x in an]; fs = [(i * 48 + j, i * 48 + (j + 1) % 48, (i + 1) * 48 + (j + 1) % 48, (i + 1) * 48 + j) for i in range(5) for j in range(48)] + [tuple(range(48))[::-1]]
    me = malla("Mesita", vs, fs, mu, mats=[suelto("Madera", "#8a5a3a", 0.5)]); me.location = (c0.x - 0.02, c0.y - 0.075 * alto / 1.7, zt); me.modifiers.new("Canto", "BEVEL").width = 0.004
    # llega, cierra los dedos, y solo entonces la taza se queda con la mano; a la vuelta, al revés
    G.anima(rig, '["alcance"]', (1, 0), (60, 0), (86, 1), (222, 1), (250, 0)); G.anima(rig, '["agarre"]', (1, 0), (80, 0), (94, 1), (206, 1), (220, 0))
    cerca = Vector((hom.x * 0.45, hom.y - 0.70 * L, hom.z + 0.10 * L))
    for f, p in ((1, c0), (98, c0), (128, cerca), (168, cerca), (200, c0), (360, c0)): en.location = p; en.keyframe_insert("location", frame=f)
    luz(mu, "Clave", (1.6, -2.4, 2.6), (0, 0, alto * 0.7), 105, 1.4, "#fff1e0"); luz(mu, "Relleno", (-2.4, -1.6, 1.5), (0, 0, alto * 0.6), 34, 2, "#dfe9ff"); luz(mu, "Contra", (-1.0, 2.4, 2.4), (0, 0, alto * 0.75), 120, 1)
    caja("Suelo", mu, (200, 200, 0.02), (0, 0, -0.012), suelto("Fondo", "#8fa7b8", 0.9))
    pi, gr, co = K.orbita(cam, rig, alto, 1, 240); cd = K.dron(cam, rig, pi, alto, 241, 360); K.corta(esc, (1, co), (241, cd)); ajustes(esc)
    w = bpy.data.worlds.new("Mundo"); esc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = lineal("#a9bfce"); w.node_tree.nodes["Background"].inputs[1].default_value = 0.45


def _foco(cam, e, alto):
    """La cámara enfoca al personaje: aquí es una instancia, así que el foco es un Empty a la altura de sus ojos."""
    f = objeto("Foco_personaje", None, bpy.context.scene.collection, e); f.empty_display_size = 0.1; f.location = (0, -0.1, alto * 0.9); cam.data.dof.focus_object = f; cam.data.dof.focus_subtarget = ""


def ciudad(col, az):
    """Una calle: acera, bordillo, calzada, fachadas con sus ventanas y farolas."""
    caja("Calzada", col, (60, 9, 0.1), (0, -5.6, -0.20), suelto("Asfalto", "#3f4348", 0.9)); caja("Bordillo", col, (60, 0.25, 0.16), (0, -1.0, -0.08), suelto("Piedra", "#a9a59c", 0.8), 0.02); losa = suelto("Losa", "#b9b2a6", 0.85)
    for i in range(-14, 15):
        for j in range(4): caja("Losa", col, (1.19, 1.19, 0.1), (i * 1.2 + 0.3, -0.25 + j * 1.2, -0.05 - az.uniform(0, 0.004)), losa, 0.008)
    for i in range(-20, 21): caja("Raya", col, (1.0, 0.12, 0.004), (i * 2.2, -5.6, -0.148), suelto("Pintura", "#e8e4d8", 0.7) if i == -20 else bpy.data.materials["Pintura"])
    vid = suelto("Cristal", "#33465a", 0.08); marco = suelto("Marco", "#efe9dc", 0.6); calido = suelto("Ventana encendida", "#ffce7a", 0.3); b = calido.node_tree.nodes["Principled BSDF"]; b.inputs["Emission Color"].default_value = lineal("#ffc46a"); b.inputs["Emission Strength"].default_value = 1.6; x = -16.0; colores = ["#c9785a", "#d9b48a", "#8fa3a0", "#b86a5a", "#d8cbb0", "#7f8fa8"]; i = 0
    while x < 16:
        an = az.uniform(3.4, 5.2); al = az.uniform(6.5, 11); m = suelto(f"Fachada {i}", colores[i % 6], 0.9); y = 4.6 + az.uniform(0, 0.25); caja("Edificio", col, (an, 4, al), (x + an / 2, y + 2, al / 2 - 0.05), m); caja("Cornisa", col, (an + 0.2, 0.35, 0.22), (x + an / 2, y - 0.05, al - 0.1), marco, 0.03); nv = int(an // 1.25)
        for p in range(int((al - 1.2) // 1.9)):
            for v in range(nv):
                X = x + an * (v + 0.5) / nv; Z = 1.55 + p * 1.9; caja("Marco", col, (0.86, 0.12, 1.26), (X, y - 0.02, Z), marco, 0.015); caja("Cristal", col, (0.70, 0.14, 1.10), (X, y - 0.03, Z), calido if az.random() < 0.22 else vid)
        x += an + 0.04; i += 1
    h = suelto("Hierro", "#22282c", 0.5)
    for X in (-6.2, 2.6, 9.5): caja("Farola", col, (0.10, 0.10, 3.6), (X, -0.7, 1.75), h, 0.03); caja("Farol", col, (0.34, 0.34, 0.44), (X, -0.7, 3.7), calido, 0.05); caja("Tapa", col, (0.44, 0.44, 0.08), (X, -0.7, 3.98), h, 0.02)


def campo(col, az):
    """Un claro: suelo ondulado, hierba en Hair Curves nativas repartidas con Geometry Nodes, árboles y piedras."""
    N = 90; g = np.linspace(-18, 18, N); X, Y = np.meshgrid(g, g); al = lambda x, y: (0.5 * np.sin(x * 0.35 + 1) * np.cos(y * 0.3) + 0.25 * np.sin(x * 0.9 + y * 0.7)) * np.clip((np.hypot(x, y) - 2.0) / 6, 0, 1) + np.clip((y - 6) / 10, 0, 1) * 1.6
    Z = al(X, Y); fs = [(j * N + i, j * N + i + 1, (j + 1) * N + i + 1, (j + 1) * N + i) for j in range(N - 1) for i in range(N - 1)]; s = malla("Suelo", np.stack([X, Y, Z], -1).reshape(-1, 3), fs, col, mats=[suelto("Tierra", "#6d8a45", 0.95)])
    vs, f2 = [], []; hoja = suelto("Hierba", "#6fa044", 0.7)                      # una mata: briznas dobladas; el nodo la reparte
    for q in range(22):
        a, r, h, w = az.uniform(0, 6.28), az.uniform(0, 0.05), az.uniform(0.05, 0.13), 0.0035; c = np.array([r * np.cos(a), r * np.sin(a)]); d = np.array([np.cos(a), np.sin(a)]); n = np.array([-d[1], d[0]]); b = len(vs)
        for t in (0, 0.4, 0.75, 1): e = c + d * 0.5 * h * t * t; an = w * (1 - t * 0.95); vs += [(*(e - n * an), h * t), (*(e + n * an), h * t)]
        f2 += [(b + 2 * i, b + 2 * i + 1, b + 2 * i + 3, b + 2 * i + 2) for i in range(3)]
    mata = malla("Mata", vs, f2, col, mats=[hoja]); mata.location = (0, 0, -50); G2 = bpy.data.node_groups.new("Hierba", "GeometryNodeTree"); G2.is_modifier = True
    for io in ("INPUT", "OUTPUT"): G2.interface.new_socket("Geometry", in_out=io, socket_type="NodeSocketGeometry")
    n = nodos(G2); a = n("NodeGroupInput"); p = n("GeometryNodeDistributePointsOnFaces", distribute_method="RANDOM", _ent={"Mesh": a.outputs[0], "Density": 42.0}); ri = n("FunctionNodeRandomValue", data_type="FLOAT_VECTOR", _ent={0: (-0.15, -0.15, 0), 1: (0.15, 0.15, 6.28)}); es = n("FunctionNodeRandomValue", data_type="FLOAT", _ent={2: 0.6, 3: 1.5, "Seed": 3})
    ins = n("GeometryNodeInstanceOnPoints", _ent={"Points": p.outputs[0], "Instance": n("GeometryNodeObjectInfo", _ent={"Object": mata}).outputs["Geometry"], "Rotation": ri.outputs[0], "Scale": es.outputs[1]}); j = n("GeometryNodeJoinGeometry"); G2.links.new(ins.outputs[0], j.inputs[0]); G2.links.new(a.outputs[0], j.inputs[0]); G2.links.new(j.outputs[0], n("NodeGroupOutput").inputs[0]); s.modifiers.new("Hierba", "NODES").node_group = G2
    tr = suelto("Tronco", "#6b4a34", 0.9); ho = [suelto(f"Copa {i}", c, 0.8) for i, c in enumerate(("#4f8a3e", "#6aa548", "#3f7a45"))]; pi = suelto("Piedra", "#8d8f8a", 0.9)
    def bola(nombre, r, sitio, m, bulto, plano=1.0):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1); o = bpy.context.object; o.name = nombre
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o); c = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", c); c = c.reshape(-1, 3); fa = az.uniform(0, 6, 3); c *= (1 + bulto * (np.sin(c @ [5, 3, 4] + fa[0]) * np.sin(c @ [-3, 6, 2] + fa[1]) + 0.5 * np.sin(c @ [9, -8, 7] + fa[2])))[:, None]; o.data.vertices.foreach_set("co", (c * r * [1, 1, plano]).ravel()); o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons)); o.data.materials.append(m); o.location = sitio
    for i in range(20):
        a = az.uniform(0.15, np.pi - 0.15); d = az.uniform(6, 14); x, y = d * np.cos(a) * 1.2, d * np.sin(a); z = float(al(x, y)); h = az.uniform(1.6, 2.8); caja("Tronco", col, (0.24, 0.24, h + 0.4), (x, y, z + h / 2 - 0.2), tr, 0.08)
        for q in range(4): bola("Copa", az.uniform(0.6, 1.1), (x + az.uniform(-0.6, 0.6), y + az.uniform(-0.6, 0.6), z + h + az.uniform(0, 1.2)), ho[int(az.integers(3))], 0.10)
    for i in range(12): x, y = az.uniform(-6, 6), az.uniform(0.9, 6); bola("Piedra", az.uniform(0.08, 0.32), (x, y, float(al(x, y))), pi, 0.12, 0.6)


def instancia(esc, col, personaje, cual):
    az = np.random.default_rng(4); e, _ = enlaza(personaje, col, False); rig = next(o for o in e.instance_collection.all_objects if o.type == "ARMATURE"); alto = rig["alto"]; cam = coleccion("Camaras"); (ciudad if cual == "urbano" else campo)(coleccion("Escenario"), az)
    if cual == "urbano": cielo(0.8, 3.0, (52, 8, 38), "#ffe2bd")
    else: cielo(0.9, 3.6, (48, -12, -35))
    esc.frame_start, esc.frame_end = 1, 240; pi = K.orbita(cam, rig, alto, 1, 120)[0]; c = K.dron(cam, rig, pi, alto, 121, 240); co = bpy.data.objects["Camara_orbita"]; gr = bpy.data.objects["Grua_orbita"]; gr.animation_data_clear(); gr.rotation_euler.z = 0; G.anima(gr, "rotation_euler", (1, np.radians(-32)), (120, np.radians(30)), indice=2); G.anima(gr, "location", (1, alto * 0.45), (120, alto * 0.8), indice=2)
    for x in (co, c): _foco(x, e, alto)
    K.corta(esc, (1, co), (121, c)); ajustes(esc)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]; PER, SAL, CUAL = Path(args[0]).resolve(), Path(args[1]).resolve(), args[2]; F = SAL / f"escenario_{CUAL}.blend"; SAL.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; esc = bpy.context.scene; bpy.ops.wm.save_as_mainfile(filepath=str(F)); col = coleccion("Reparto")      # guardado antes de enlazar: la ruta al personaje queda relativa
    estudio(esc, col, PER, args[3] if len(args) > 3 else None) if CUAL == "estudio" else instancia(esc, col, PER, CUAL)
    if CUAL == "estudio":      # recién creada, la animación aún no llega a los drivers del personaje enlazado: se reabre, y entonces la mano ya está en la taza
        bpy.ops.wm.save_as_mainfile(filepath=str(F)); bpy.ops.wm.open_mainfile(filepath=str(F)); esc = bpy.context.scene; esc.frame_set(88); G.fija(bpy.data.objects["Taza"], next(o for o in bpy.data.objects if o.type == "ARMATURE" and o.library is None))
    esc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=str(F), compress=True, relative_remap=True); print("HECHO", F)
