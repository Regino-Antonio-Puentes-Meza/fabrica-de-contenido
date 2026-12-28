"""Lo que se puede medir, medido. Sale con código 1 si algo falla.

    blender -b <fichero.blend> --python motor/taller/estudio/comprueba.py
"""
import sys

import bpy
import numpy as np

mal = []
def mira(que, bien, dato=""):
    print(("  bien  " if bien else "  MAL   ") + que + (f" · {dato}" if dato != "" else ""))
    if not bien: mal.append(que)


esc = bpy.context.scene; todos = list(bpy.data.objects); rig = next((o for o in todos if o.type == "ARMATURE" and "alto" in o and o.library is None), None) or next((o for o in todos if o.type == "ARMATURE" and "alto" in o), None); nombre = bpy.path.basename(bpy.data.filepath); print("COMPRUEBA", nombre)
rotos = [f"{d.name}: {f.data_path}" for b in (bpy.data.objects, bpy.data.shape_keys) for d in b if d.animation_data for f in d.animation_data.drivers if not f.driver.is_valid]; cuantos = sum(len(d.animation_data.drivers) for b in (bpy.data.objects, bpy.data.shape_keys) for d in b if d.animation_data)
mira("los drivers se resuelven", not rotos, f"{cuantos} drivers" if not rotos else rotos[:4])
mira("sin texturas ni ficheros perdidos", not [i for i in bpy.data.images if i.source == "FILE" and not i.packed_file and not i.has_data and i.library is None and i.users])
if rig and rig.library is None and not rig.override_library:
    mira("Rigify con columna, IK y FK", all(n in rig.pose.bones for n in ("torso", "chest", "spine_fk.001", "hand_ik.R", "upper_arm_fk.L", "foot_ik.L"))); piel = bpy.data.objects["piel"]; me = piel.data; defs = {b.name for b in rig.data.bones if b.use_deform}
    grupos = {g.index for g in piel.vertex_groups if g.name in defs}; sueltos = sum(1 for v in me.vertices if abs(sum(g.weight for g in v.groups if g.group in grupos) - 1) > 0.02); mira("cada vértice de la piel, con sus pesos enteros", not sueltos, sueltos)
    mira("malla en cuadriláteros", (q := sum(len(p.vertices) == 4 for p in me.polygons) / len(me.polygons)) > 0.99, f"{q:.1%}"); mira("pestañas, cejas y pelo con volumen", all(o.type in ("CURVE", "CURVES") for o in todos if o.name.startswith(("Pestañas", "Cejas", "Bigote", "Pelo"))) and all(bpy.data.objects[f"Pestañas.{l}"].data.bevel_depth > 0 for l in "LR"))
    pies = []
    for t in [t for t in rig.animation_data.nla_tracks if t.name.startswith("postura")]:
        for u in rig.animation_data.nla_tracks:
            if u.name.startswith("postura"): u.mute = u != t
        esc.frame_set(2); esc.frame_set(1); m = lambda n: rig.pose.bones[n]; pies.append(max(abs(m("DEF-foot." + l).head.z - rig.data.bones["DEF-foot." + l].head_local.z) for l in "LR")); h = m("ORG-shoulder.L").tail.z - m("ORG-shoulder.R").tail.z; c = m("ORG-thigh.L").head.z - m("ORG-thigh.R").head.z
        mira(f"{t.name}: hombros y cadera, al contrario", h * c < 0 or max(abs(h), abs(c)) < 0.012, f"hombros {h * 100:+.1f} cm, cadera {c * 100:+.1f} cm")
    mira("los pies, en el suelo en todas las posturas", max(pies) < 0.004, f"{max(pies) * 1000:.1f} mm como mucho")
t = bpy.data.objects.get("Taza")
if t and rig:
    ma = lambda: rig.matrix_world @ rig.pose.bones["DEF-hand.R"].matrix; dg = bpy.context.evaluated_depsgraph_get(); P, rel = {}, {}; r2 = rig.evaluated_get(dg)
    for f in range(1, 261, 3): esc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); e = rig.evaluated_get(dg); M = e.matrix_world @ e.pose.bones["DEF-hand.R"].matrix; T = t.evaluated_get(dg).matrix_world; P[f] = np.array(T.translation); rel[f] = np.array((M.inverted() @ T).translation)
    a = max(np.linalg.norm(P[f] - P[1]) for f in P if f <= 97); mira("la taza no se mueve hasta que la mano la tiene", a < 0.002, f"{a * 1000:.2f} mm"); q = [rel[f] for f in P if 97 <= f <= 200]; b = max(np.linalg.norm(x - q[0]) for x in q); mira("mientras la lleva, no resbala", b < 0.002, f"{b * 1000:.2f} mm")
    v = max(np.linalg.norm(P[f] - P[1]) for f in P if f >= 225); mira("la deja donde estaba", v < 0.004, f"{v * 1000:.2f} mm"); s = max(np.linalg.norm(P[f] - P[1]) for f in P); mira("la levanta de verdad", s > 0.1, f"{s * 100:.0f} cm")
    d = [rig.pose.bones["f_middle.02.R"].constraints["Agarre: cierre"]]; mira("Child Of con driver, sin parentesco directo", t.parent is None and any(c.type == "CHILD_OF" for c in t.constraints) and bool(t.animation_data and t.animation_data.drivers))
if any(o.instance_collection and o.instance_collection.library for o in todos) or (rig and rig.override_library):
    mira("el personaje está enlazado, con ruta relativa", len(bpy.data.libraries) >= 1 and all(l.filepath.startswith("//") for l in bpy.data.libraries), [l.filepath for l in bpy.data.libraries]); copias = [m.name for m in bpy.data.meshes if m.library is None and m.name.startswith(("piel", "clothes")) and not m.override_library]; mira("sin copias de su malla", not copias, copias)
if not bpy.data.objects.get("Reparto_multitud"):
    dg = bpy.context.evaluated_depsgraph_get(); n = sum(1 for x in dg.object_instances if x.object.name.startswith("piel") and x.show_self); mira("un solo cuerpo en escena", n == 1, n)
for c in [o for o in todos if o.type == "CAMERA"]: mira(f"{c.name}: mira y enfoca al personaje", any(x.type == "TRACK_TO" and x.target for x in c.constraints) and c.data.dof.use_dof and c.data.dof.focus_object is not None)
s = bpy.data.objects.get("Reparto_multitud")
if s:
    dg = bpy.context.evaluated_depsgraph_get(); q = [(x.matrix_world.to_euler().z, x.matrix_world.to_scale().x, x.object.name) for x in dg.object_instances if x.is_instance and x.object.name.startswith("piel")]; mira("hay multitud", len(q) > 20, len(q)); mira("cada uno mira a un lado", np.std([x[0] for x in q]) > 0.3, f"{np.degrees(np.std([x[0] for x in q])):.0f}° de desviación"); mira("y mide lo suyo", np.std([x[1] for x in q]) > 0.02); mira("salen todas las variantes", len({x[2] for x in q}) == len(bpy.data.collections["Variantes"].children), len({x[2] for x in q}))
print("TODO BIEN" if not mal else f"FALLA: {mal}"); sys.exit(1 if mal else 0)
