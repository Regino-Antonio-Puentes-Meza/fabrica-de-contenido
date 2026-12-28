"""De un personaje, sus copias ligeras para una multitud: horneado en tres posturas, sin huesos, con menos hebras de pelo.

    blender -b <cuerpo.blend> --python motor/taller/estudio/extras.py -- <salida.blend> <prefijo> <capa.json>
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import capa as CP      # noqa: E402
import esqueleto as S      # noqa: E402
from comun import PERSONAJE, coleccion, objeto      # noqa: E402

POSTURAS = ("peso_izquierda", "peso_derecha", "relajado")


def es_pelo(o): return o.get("pieza", "").startswith("pelo|")


def aligera(geo):
    """El pelo, con menos hebras y más gruesas: de lejos se ve igual."""
    for o in geo.objects:
        if o.hide_render: continue
        for m in o.modifiers:
            if m.type == "NODES" and m.node_group.name.startswith("Duplicate"): m["Input_2"], m["Input_4"] = 1, 1.0
            if es_pelo(o) and m.type == "NODES" and m.node_group.name.startswith("Set Hair"): m["Input_3"] = m["Input_3"] * 2.2


def hornea(o, dg, nombre, col, mechones=None):
    """El objeto tal como se ve ahora (postura, rasgos y pelo ya puestos), en una malla o unas curvas sueltas. `mechones`: como mucho
    tantos, de 12 puntos y más gruesos; con una multitud entera, el pelo completo no cabe en la memoria."""
    ev = o.evaluated_get(dg)
    if o.type == "CURVES":
        d = ev.data; n = len(d.curves); pos = np.empty(len(d.points) * 3, np.float32); d.attributes["position"].data.foreach_get("vector", pos); r = np.empty(len(d.points), np.float32); d.attributes["radius"].data.foreach_get("value", r); q = np.empty(n, int); d.curves.foreach_get("points_length", q)
        if mechones and n > 0:
            ini = np.r_[0, np.cumsum(q)[:-1]]; cu = np.random.default_rng(1).permutation(n)[:mechones]; ix = (ini[cu][:, None] + np.round(np.linspace(0, 1, 12)[None] * (q[cu][:, None] - 1)).astype(int)).ravel(); pos = pos.reshape(-1, 3)[ix].ravel(); r = r[ix] * max(1.0, (n / len(cu)) ** 0.5); q = np.full(len(cu), 12)
        c = bpy.data.hair_curves.new(nombre); c.add_curves(q.tolist()); c.attributes["position"].data.foreach_set("vector", pos); (c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", r); datos = c
        for m in o.data.materials: c.materials.append(m)
    else: datos = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    x = objeto(nombre, datos, col); [x.__setitem__(k, ev[k]) for k in ev.keys() if k.startswith("color_") or k in CP.NUMEROS]; x.matrix_world = ev.matrix_world.copy(); x.visible_shadow = o.visible_shadow; return x


if __name__ == "__main__":
    SAL, PRE, CAPA = sys.argv[sys.argv.index("--") + 1:][:3]; bpy.context.preferences.filepaths.save_version = 0; rig = next(o for o in bpy.data.objects if o.type == "ARMATURE" and "alto" in o); geo = bpy.data.collections["Malla"]; ctrl = bpy.data.objects["Cara_mandos"]; CP.aplica(rig, list(geo.objects), json.loads(Path(CAPA).read_text(encoding="utf-8")), ctrl); aligera(geo); az = np.random.default_rng(int.from_bytes(PRE.encode()[-4:], "little"))
    for i, p in enumerate(POSTURAS):
        ctrl["mira_x"] = float(az.uniform(-0.4, 0.4)); s = float(az.uniform(0.1, 0.6)); ctrl["mouthSmileLeft"], ctrl["mouthSmileRight"] = s, s * 0.9; ctrl.update_tag(); S.cambia_postura(rig, p); bpy.context.scene.frame_set(1 + i * 30); dg = bpy.context.evaluated_depsgraph_get(); c = coleccion(f"{PRE}_{i}")
        for o in list(geo.objects):
            if o.type in ("MESH", "CURVE", "CURVES") and not o.hide_render: hornea(o, dg, f"{o.name}·{PRE}·{i}", c, 3000 if es_pelo(o) else 500)
    for o in list(bpy.data.objects):
        if not any(c.name.startswith(PRE + "_") for c in o.users_collection): bpy.data.objects.remove(o)
    for c in [c for c in bpy.data.collections if not c.name.startswith(PRE + "_")]: bpy.data.collections.remove(c)
    bpy.data.orphans_purge(do_recursive=True); Path(SAL).parent.mkdir(parents=True, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(Path(SAL).resolve()), compress=True); print("EXTRA", PRE)
