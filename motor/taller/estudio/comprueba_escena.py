"""Una escena montada por escena.py, contra el JSON que la pidió. Sale con código 1 si algo no cuadra.

    blender -b <escena.blend> --python motor/taller/estudio/comprueba_escena.py -- <escena.json>
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import escena as EE      # noqa: E402
import variacion as V      # noqa: E402
from comun import lineal      # noqa: E402

J = EE.lee(sys.argv[sys.argv.index("--") + 1], []); [p.setdefault("personaje_id", f"personaje_{i + 1}") for i, p in enumerate(J["personajes"])]; AQUI = Path(bpy.data.filepath).parent; INF = json.loads((AQUI / "informe.json").read_text(encoding="utf-8")); esc, O = bpy.context.scene, bpy.data.objects; mal = []
def mira(que, bien, dato=""):
    print(("  bien  " if bien else "  MAL   ") + que + (f" · {dato}" if dato != "" else ""))
    if not bien: mal.append(que)


print("COMPRUEBA", J["escena_id"]); rotos = [f"{o.name}: {f.data_path}" for o in O if o.animation_data for f in o.animation_data.drivers if not f.driver.is_valid]; mira("los drivers se resuelven", not rotos, rotos[:3] or sum(len(o.animation_data.drivers) for o in O if o.animation_data))
mira("todo enlazado con ruta relativa y sin ficheros perdidos", all(l.filepath.startswith("//") and Path(bpy.path.abspath(l.filepath)).exists() for l in bpy.data.libraries if l.parent is None), len(bpy.data.libraries))
rigs = {k: O[n] for k, n in json.loads(esc.get("personajes", "{}")).items() if n in O}; mira("están todos los personajes", set(rigs) == {p["personaje_id"] for p in J["personajes"]}, list(rigs))
for p in J["personajes"]:
    r = rigs[p["personaje_id"]]
    for k, v in (p.get("estado") or (p["ropa"] if isinstance(p.get("ropa"), dict) else {}).get("estado") or {}).items():
        esc.frame_set(1); a = r["estado_" + k]; esc.frame_set(esc.frame_end); b = r["estado_" + k]; q = v if isinstance(v, list) else [v, v]; ta = p["personaje_id"] in json.loads(esc.get("trabajos", "{}")); mira(f"{p['personaje_id']}: {k} como pide el JSON" + (", o más: lo que ensucia el trabajo" if ta else ""), a > q[0] - 0.02 and b > q[-1] - 0.02 and (ta or a < q[0] + 0.02 and b < q[-1] + 0.02), f"{a:.2f} → {b:.2f}")
    dg = bpy.context.evaluated_depsgraph_get(); pz = [o for o in O if o.type in ("MESH", "CURVES") and "estado_barro" in o and o.parent and not o.hide_viewport and (o.parent == r or o.parent.parent == r)]; mira(f"{p['personaje_id']}: su estado llega a cada pieza por drivers", pz and all(abs(o.evaluated_get(dg)["estado_" + k] - r["estado_" + k]) < 1e-3 for o in pz for k in ("barro", "mojado", "polvo")), f"{len(pz)} piezas")
    # su capa: lleva lo que dice el informe y nada más, y cada color llega a su pieza
    i = next(x for x in INF["personajes"] if x["id"] == p["personaje_id"]); k = i["capa"]; suyas = [o for o in O if o.get("pieza") and o.override_library and o.parent and (o.parent == r or o.parent.parent == r)]; mira(f"{i['id']}: lleva lo suyo y nada más", {o["pieza"] for o in suyas if not o.hide_render} == set(i["lleva"]) == set(V.piezas(k)), f"{len(i['lleva'])} de las {len(suyas)} de su armario"); piel = next(o for o in pz if o.name.startswith("piel"))
    mal2 = [n for o, n, c in [(piel, "color_piel", k["piel"]), (piel, "color_labios", k["labios"]), *((o, "color_tela", k["colores"][{"abajo": "abajo", "calzado": "calzado"}.get(o["pieza"].split("|")[0], "arriba")]) for o in pz if (o.get("pieza") or "").startswith(("arriba", "abajo", "entero", "cosido", "calzado"))), *((o, "color_pelo", k["pelo"]["color"]) for o in pz if (o.get("pieza") or "").startswith("pelo"))] if c and not np.allclose(list(o.evaluated_get(dg)[n])[:3], lineal(c)[:3], atol=2e-3)]; mira(f"{i['id']}: cada color, en su pieza", not mal2, mal2 or f"piel {k['piel']}")
    ma = next(o for o in O if o.name.startswith("Cara_mandos") and o.parent and o.parent.parent == r); mira(f"{i['id']}: su cara y su altura", all(abs(ma[n] - v) < 1e-3 for n, v in k["rasgos"].items()) and abs(r.scale[0] - (k["altura"] or 1)) < 1e-4, f"{len(k['rasgos'])} rasgos, a escala {r.scale[0]:.3f}")
    if i["actuacion"]: ca = [t.name for t in r.animation_data.nla_tracks if t.name.startswith("actuación")]; mira(f"{i['id']}: su actuación, en capas sobre la locomoción", bool(ca) and any(t.name.startswith("locomoción") for t in r.animation_data.nla_tracks), ca)
log = (AQUI / "pendientes.log").read_text(encoding="utf-8") if (AQUI / "pendientes.log").exists() else ""; pend = 0
for o in J["objetos"]:
    if o["objeto_id"] not in O: mira(f"{o['objeto_id']} está", False); continue
    e = O[o["objeto_id"]]; c = e.instance_collection; mira(f"{o['objeto_id']}: con algo que enseñar", c is not None and len(c.all_objects) > 0, c.name if c else "")
    if e.get("pendiente"): pend += 1; mira(f"{o['objeto_id']}: pendiente, con su etiqueta y en el registro", c.name == e["pendiente"] and e["pendiente"] in log and (not o.get("placeholder_tag") or e["pendiente"] == o["placeholder_tag"]))
    elif o.get("existe_en_libreria"): mira(f"{o['objeto_id']}: enlazado de la librería", c.library is not None)
    if o.get("posicion"): mira(f"{o['objeto_id']}: en su sitio", np.allclose(e.location[:2], o["posicion"][:2], atol=1e-3) and abs(np.degrees(e.rotation_euler.z) - o.get("rotacion_y", 0)) < 0.01, [round(v, 2) for v in e.location])
# nadie atraviesa una pared: del sitio de la cadera en un fotograma al del siguiente no hay nada
for k, r in rigs.items():
    ocultos = [o for o in O if not o.hide_viewport and (o.override_library or any(c.type == "CHILD_OF" for c in o.constraints))]; [setattr(o, "hide_viewport", True) for o in ocultos if o.type != "ARMATURE"]; q = []
    for f in range(1, esc.frame_end + 1, 5): esc.frame_set(f); e = r.evaluated_get(bpy.context.evaluated_depsgraph_get()); q.append(e.matrix_world @ e.pose.bones["DEF-spine.003"].head)
    choca = [(1 + 5 * i, x[4].name) for i, (a, b) in enumerate(zip(q, q[1:])) if (b - a).length > 0.02 and (x := esc.ray_cast(bpy.context.evaluated_depsgraph_get(), a, (b - a).normalized(), distance=(b - a).length))[0]]; mira(f"{k}: no atraviesa nada", not choca, choca[:3] or ""); [setattr(o, "hide_viewport", False) for o in ocultos]
# lo que va en la mano o puesto: que no se despegue en todo el plano
for o in O:
    if o.type in ("MESH", "CURVES") and o.override_library: o.hide_viewport = True
rel = {}; fr = range(1, esc.frame_end + 1, max(1, esc.frame_end // 60))
def hijos(): return [(e, next(c for c in e.constraints if c.type == "CHILD_OF")) for e in O if e.library is None and any(c.type == "CHILD_OF" for c in e.constraints) and e.instance_collection]
for f in fr:
    esc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    for e, c in hijos(): r = c.target.evaluated_get(dg); rel.setdefault(e.name, []).append(np.array(((r.matrix_world @ r.pose.bones[c.subtarget].matrix).inverted() @ e.evaluated_get(dg).matrix_world))[:3])
for n, q in rel.items(): q = np.array(q); d = 1000 * np.linalg.norm(q[:, :, 3] - q[0, :, 3], axis=1).max(); mira(f"{n}: no se despega", d < 2, f"{d:.2f} mm en {len(q)} fotogramas")
mira("cada cosa asignada a un personaje, sujeta", {o["objeto_id"] for o in J["objetos"] if o.get("asignado_a_personaje")} <= set(rel), list(rel))
sec = J["camara"].get("secuencia") or [0]; mk = sorted(esc.timeline_markers, key=lambda m: m.frame); solos = not J["camara"] and "trabajos" in esc; mira("un plano por cada cámara pedida", (len(mk) == len(sec) or solos) and all(m.camera for m in mk), [f"{m.frame}: {m.camera.name}" for m in mk])      # sin pedir cámara, un trabajo pone sus planos
if s := J["salida"].get("duracion_segundos"): mira("la duración es la pedida", esc.frame_end == round(s * 30), esc.frame_end)
if s := J["salida"].get("resolucion"): mira("la resolución es la pedida", (esc.render.resolution_x, esc.render.resolution_y) == tuple(int(v) for v in s.split("x")))
# la cámara ve al personaje: el rayo de la cámara a su pecho no choca con nada (la lluvia y la bruma no cuentan)
for n in ("Lluvia", "Bruma", "Gota", "Salpicadura", "Multitud"):
    if n in O: O[n].hide_viewport = True
for e, _ in hijos(): e.hide_viewport = True
for t in json.loads(esc.get("trabajos", "{}")).values():
    for n in (t["herramienta"], t["terrones"]):
        if n in O: O[n].hide_viewport = True
for o in O:
    if o.name.startswith(("Terron", "Tierra_removida", "Monton_")): o.hide_viewport = True
if rigs:
    P = rigs[J["personajes"][0]["personaje_id"]]; ve, cerca = [], []
    for f in fr:
        esc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); m = [m for m in mk if m.frame <= f][-1]; a = m.camera.evaluated_get(dg).matrix_world.translation; b = P.evaluated_get(dg); b = b.matrix_world @ b.pose.bones["DEF-spine.003"].head; d = b - a; ve.append(not esc.ray_cast(dg, a, d.normalized(), distance=d.length - 0.35)[0]); cerca.append(d.length)
    mira("la cámara ve al protagonista", np.mean(ve) > 0.97, f"{np.mean(ve):.0%} del plano"); mira("la cámara no se le echa encima", min(cerca) > 1.0, f"de {min(cerca):.2f} a {max(cerca):.2f} m"); v = np.abs(np.diff(cerca)); mira("sin saltos dentro de un plano", np.sort(v)[-len(mk)] < 1.2 if len(v) > len(mk) else True, f"{np.sort(v)[-len(mk)]:.2f} m entre medidas")
cl = J["escenario"].get("clima") or ""; cl = V.limpio(str(cl.get("condicion") or "" if isinstance(cl, dict) else cl)); mira("llueve si, y solo si, lo pide", ("Lluvia" in O) == (cl in ("lluvia", "tormenta", "lluvioso")), cl); mira("nieva si, y solo si, lo pide", ("Nevada" in O) == (cl in ("nevada", "nieve", "nevando", "nieva", "ventisca", "nevado")), cl)
if (cu := json.loads(esc.get("gotas") or "{}")):                # las gotas de la ropa: pegadas a su prenda, y hacia abajo
    import gotas as GO
    lejos, sube = [], []
    for o in [o for o in O if o.name.startswith("Gotas de ")]:
        ropa = next(v for v in o.modifiers["Gotas"].values() if isinstance(v, bpy.types.Object) and v.type == "MESH" and v.name != "Gota que rueda"); v = [np.array([x.value for x in o.data.attributes[k].data]) for k in ("va", "vb", "vc")]; w = np.empty(len(v[0]) * 3); o.data.attributes["pesos"].data.foreach_get("vector", w); w = w.reshape(-1, 3); dg = bpy.context.evaluated_depsgraph_get(); e = ropa.evaluated_get(dg); me = e.to_mesh(); M = np.array(e.matrix_world); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; e.to_mesh_clear(); p = sum(co[a] * w[:, i:i + 1] for i, a in enumerate(v)).reshape(-1, GO.PASOS, 3); d = np.linalg.norm(np.diff(p, axis=1), axis=2); lejos.append(d.max()); sube.append((p[:, -1, 2] - p[:, 0, 2]).max())
    mira("las gotas van por la tela, sin saltos", not lejos or max(lejos) < 0.06, f"{max(lejos, default=0) * 1000:.0f} mm en un paso"); mira("y hacia abajo", not sube or max(sube) < 0.03, f"{max(sube, default=0) * 1000:.0f} mm"); mira("y mojan la ropa por donde pasan", all(x["mojado_al_acabar"] > 0 for q in cu.values() for x in q.values() if x["ruedan"]), cu)
if J["multitud"].get("activa"): u = INF["multitud"]; mira("la multitud, con gente distinta", u["personas"] >= 0.8 * J["multitud"].get("cantidad", 30) and u["cuerpos_distintos"] >= 6, u["personas"]); a, b = J["multitud"]["rango_seeds"]; mira("sus semillas, dentro del rango y sin repetir", all(a <= s < b for s in u["seeds"]) and len(set(u["seeds"])) == len(u["seeds"]))
print("TODO BIEN" if not mal else f"FALLA: {mal}"); sys.exit(1 if mal else 0)
