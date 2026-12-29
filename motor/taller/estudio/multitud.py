"""Una multitud del mismo personaje con Geometry Nodes.

    blender -b <personaje.blend> --python motor/taller/estudio/multitud.py -- <salida.blend> [--variantes 8] [--semilla 1]

Las copias de un «Instance on Points» comparten la malla, así que los Shape Keys no pueden cambiar de una a otra dentro del nodo. Por
eso los rasgos y las posturas se reparten antes, en unas cuantas variantes del mismo rig y la misma malla (cada una sale de su
semilla), y el nodo elige una por copia. La altura, el giro y los colores (piel, pelo, iris y ropa) sí son distintos en cada copia.
"""
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import camaras as K      # noqa: E402
import esqueleto as S      # noqa: E402
from cara import RASGOS      # noqa: E402
from comun import PERSONAJE, coleccion, coloca, malla, nodos, objeto      # noqa: E402
from escenarios import ajustes, cielo, suelto      # noqa: E402
from extras import es_pelo, hornea      # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]; arg = lambda n, d: type(d)(args[args.index(n) + 1]) if n in args else d
SALIDA, CUANTAS, SEMILLA = Path(args[0]).resolve(), arg("--variantes", 8), arg("--semilla", 1); esc = bpy.context.scene; rig = next(o for o in bpy.data.objects if o.type == "ARMATURE" and "alto" in o); ALTO = rig["alto"]; ctrl = bpy.data.objects["Cara_mandos"]; geo = bpy.data.collections["Malla"]
az = np.random.default_rng(SEMILLA); var = coleccion("Variantes"); posturas = list(S.POSTURAS)
for v in range(CUANTAS):
    for n in RASGOS: ctrl["rasgo_" + n] = float(np.clip(az.normal(0, 0.3 if "rasgo_papada" in ctrl else 0.5), -0.9, 0.9)) if v else 0.0      # la primera, el personaje tal cual
    s = az.uniform(0.2, 0.7); ctrl["mouthSmileLeft"], ctrl["mouthSmileRight"] = s, s * az.uniform(0.8, 1); ctrl["mira_x"] = float(az.uniform(-0.4, 0.4)); ctrl.update_tag(); S.cambia_postura(rig, posturas[v % len(posturas)]); esc.frame_set(1 + int(az.integers(0, 96))); dg = bpy.context.evaluated_depsgraph_get(); c = coleccion(f"Variante_{v + 1}", var)
    for o in list(geo.objects):
        if o.type in ("MESH", "CURVE", "CURVES") and not o.hide_render: hornea(o, dg, f"{o.name}·{v + 1}", c, 3000 if es_pelo(o) else 500)
    print("VARIANTE", v + 1, posturas[v % len(posturas)], len(c.objects), "piezas")
# fuera el personaje: el fichero se queda con las variantes
per = bpy.data.collections[PERSONAJE]; ap = bpy.data.collections.get("Metarig (para regenerar)")
for o in {*per.all_objects, *(ap.all_objects if ap else ())}: bpy.data.objects.remove(o)
for c in [*per.children_recursive, per, *([ap] if ap else [])]: bpy.data.collections.remove(c)
bpy.data.orphans_purge(do_recursive=True); bpy.context.view_layer.layer_collection.children["Variantes"].exclude = True

g = bpy.data.node_groups.new("Multitud", "GeometryNodeTree"); g.is_modifier = True; E = g.interface.new_socket; E("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); E("Suelo", in_out="INPUT", socket_type="NodeSocketGeometry"); E("Variantes", in_out="INPUT", socket_type="NodeSocketCollection")
def num(n, v, a, b, t="Float"): s = E(n, in_out="INPUT", socket_type="NodeSocket" + t); s.default_value, s.min_value, s.max_value = v, a, b
num("Semilla", 0, 0, 9999, "Int"); num("Separación (m)", 0.85, 0.3, 10); num("Densidad", 1.6, 0, 50); num("Altura mínima", 0.90, 0.3, 2); num("Altura máxima", 1.08, 0.3, 2); num("Giro máximo (grados)", 75.0, 0, 180)
n = nodos(g); a = n("NodeGroupInput").outputs; mat = lambda op, x, y: n("ShaderNodeMath", operation=op, _ent={0: x, 1: y}).outputs[0]; otra = lambda i: n("FunctionNodeIntegerMath", operation="ADD", _ent={0: a["Semilla"], 1: i}).outputs[0]
p = n("GeometryNodeDistributePointsOnFaces", distribute_method="POISSON", _ent={"Mesh": a["Suelo"], "Distance Min": a["Separación (m)"], "Density Max": a["Densidad"], "Seed": a["Semilla"]})
cual = n("FunctionNodeRandomValue", data_type="INT", _ent={4: 0, 5: CUANTAS - 1, "Seed": otra(1)}); giro = n("FunctionNodeRandomValue", data_type="FLOAT", _ent={2: mat("MULTIPLY", mat("RADIANS", a["Giro máximo (grados)"], 0.0), -1.0), 3: mat("RADIANS", a["Giro máximo (grados)"], 0.0), "Seed": otra(2)})
alto = n("FunctionNodeRandomValue", data_type="FLOAT", _ent={2: a["Altura mínima"], 3: a["Altura máxima"], "Seed": otra(3)}); sem = n("FunctionNodeRandomValue", data_type="FLOAT", _ent={2: 0.0, 3: 1.0, "Seed": otra(4)})      # cada valor sale del ID del punto: quitar gente no cambia a los demás
i = n("GeometryNodeInstanceOnPoints", _ent={"Points": p.outputs["Points"], "Instance": n("GeometryNodeCollectionInfo", _ent={"Collection": a["Variantes"], "Separate Children": True, "Reset Children": True}).outputs[0], "Pick Instance": True, "Instance Index": cual.outputs[2], "Rotation": n("ShaderNodeCombineXYZ", _ent={"Z": giro.outputs[1]}).outputs[0], "Scale": alto.outputs[1]})
x = i.outputs[0]
for nom, v in (("semilla", sem.outputs[1]), ("en_multitud", 1.0)): x = n("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="INSTANCE", _ent={"Geometry": x, "Name": nom, "Value": v}).outputs[0]
j = n("GeometryNodeJoinGeometry"); g.links.new(x, j.inputs[0]); g.links.new(a["Suelo"], j.inputs[0]); g.links.new(j.outputs[0], n("NodeGroupOutput").inputs[0]); coloca(g)
q = 5.2; N = 24; r = np.linspace(-q, q, N); s = malla("Reparto_multitud", [(x, y, 0) for y in r for x in r], [(b * N + c, b * N + c + 1, (b + 1) * N + c + 1, (b + 1) * N + c) for b in range(N - 1) for c in range(N - 1)], esc.collection, mats=[suelto("Plaza", "#cfc4b2", 0.9)])
m = s.modifiers.new("Multitud", "NODES"); m.node_group = g; ids = {e.name: e.identifier for e in g.interface.items_tree if e.item_type == "SOCKET" and e.in_out == "INPUT"}; m[ids["Variantes"]] = var; m[ids["Semilla"]] = SEMILLA
f = malla("Suelo", [(-90, -90, -0.01), (90, -90, -0.01), (90, 90, -0.01), (-90, 90, -0.01)], [(0, 1, 2, 3)], esc.collection, mats=[bpy.data.materials["Plaza"]]); cielo(0.8, 3.2, (50, 6, 32), "#ffe8cc")
c = bpy.data.cameras.new("Camara_multitud"); c.lens = 50; o = objeto("Camara_multitud", c, esc.collection); o.location = (1.5, -13.0, 4.3); pi = objeto("Pivote_multitud", None, esc.collection); pi.location = (0, -0.6, 0.75); t = o.constraints.new("TRACK_TO"); t.target = pi; t.track_axis, t.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"; c.dof.use_dof = True; c.dof.focus_object = pi; c.dof.aperture_fstop = 2.8; esc.camera = o; ajustes(esc); esc.render.resolution_x, esc.render.resolution_y = 1920, 1080
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); print("PERSONAS", len({tuple(round(z, 3) for z in x.parent.matrix_world.translation) for x in ()} ) or sum(1 for x in dg.object_instances if x.is_instance and x.object.name.startswith("piel")))
SALIDA.parent.mkdir(parents=True, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(SALIDA), compress=True); print("HECHO", SALIDA)
