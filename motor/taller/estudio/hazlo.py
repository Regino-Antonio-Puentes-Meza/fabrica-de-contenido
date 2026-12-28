"""El estudio de Blender: de un personaje del taller (persona.py --blend) a un .blend con todo nativo. Ayuda, en LEEME.md.

    blender -b <base.blend> --python motor/taller/estudio/hazlo.py -- <ficha.json> <carpeta de salida> [--solo-cara]
"""
import json
import sys
import time
from pathlib import Path

import addon_utils
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cara as C      # noqa: E402
import materiales as MT      # noqa: E402
import pelo as PE      # noqa: E402
import prendas      # noqa: E402
from comun import PERSONAJE, coleccion, mete, objeto      # noqa: E402

T0 = [time.time()]
def dice(q): print(f"TIEMPO {q}: {time.time() - T0[0]:.1f} s"); T0[0] = time.time()


args = sys.argv[sys.argv.index("--") + 1:]
FICHA, NOMBRE, SALIDA = json.loads(Path(args[0]).read_text(encoding="utf-8")), Path(args[0]).stem, Path(args[1]).resolve(); SALIDA.mkdir(parents=True, exist_ok=True)
addon_utils.enable("rigify", default_set=True); bpy.context.preferences.filepaths.save_version = 0

rig = next(o for o in bpy.data.objects if o.type == "ARMATURE"); piel = bpy.data.objects["piel"]; pinta = json.loads(rig["pinta"]); O = lambda n: next((o for o in bpy.data.objects if o.name.startswith(n)), None)
col = coleccion(PERSONAJE); geo, ctl = coleccion("Malla", col), coleccion("Mandos", col); mete(rig, ctl)
for o in [o for o in bpy.data.objects if o.type == "MESH"]: mete(o, geo)
cara = C.Cara(rig, piel, FICHA.get("dibujo", {}).get("cabeza", 1))

# 1. la cara
C.labios(piel, cara); dice("labios"); MAT = MT.haz(piel, cara, pinta, SALIDA / "texturas", NOMBRE)
ancla = objeto("Cabeza_ancla", None, ctl); ancla.empty_display_size = 0.05      # todo lo que va con la cabeza cuelga de aquí, en las medidas del reposo
ctrl = C.mandos(ancla, piel, ctl); ctrl.location = (0.28, cara.boca[1], cara.ojos[0][2])
ojos = O("eyes")
for l, s in (("L", 1), ("R", -1)):
    c, r = C.elipsoide(ojos, s); C.ojo(l, c, r, ancla, ctrl, geo, MAT, cara.k, FICHA.get("estudio", {}).get("iris")); p = C.pestanas(l, O("eyelashes:" + l.lower()), c, r, piel, ancla, geo, MAT["pestanas"], cara.k, cuanto=FICHA.get("estudio", {}).get("pestanas", 1.0)); C.pon_rasgos(p, cara, ctrl)
dice("cara y materiales")
# 2. pelo y cejas, antes de tocar las llaves de la piel: nacen en su forma de reposo
E = FICHA.get("estudio", {})
if E.get("vestido"): ve = prendas.vestido(rig, piel, geo, MT.raso("Vestido", E["vestido"].get("color", "#b3121d")), escote=E["vestido"].get("escote", 0.30), vuelo=E["vestido"].get("vuelo", 1.0)); MT.frunces(ve.data.materials[0], ve["nudo"])
if E.get("botonadura"): prendas.botonadura(rig, next(o for o in geo.objects if o.name.startswith("clothes") and "shoes" not in o.name), geo, MT.liso("Tira", E["botonadura"], 0.85), MT.liso("Boton", "#cfccd2", 0.25, 0.6))
if E.get("reloj"): prendas.reloj(rig, piel, geo, E["reloj"].lower(), [MT.liso("Correa", "#b9bec4", 0.35, 0.8), MT.liso("Caja", "#d5d8dc", 0.18, 1.0), MT.liso("Esfera", "#27506b", 0.12)])
for g, v in E.get("gestos", {}).items(): ctrl[g] = float(v)
if E.get("sonrisa"): ctrl["sonrisa"] = json.dumps(E["sonrisa"])      # cómo sonríe esta persona, para cuando se le pida
PE.cabello(piel, cara, PE.de_ficha(FICHA), geo, MAT["pelo"], ropa=[o for o in geo.objects if o.name.startswith("clothes") and "shoes" not in o.name]); PE.cejas(piel, cara, O("eyebrows:trazo"), geo, MAT["cejas"])
if O("eyebrows:bigote"): PE.cejas(piel, cara, O("eyebrows:bigote"), geo, MAT["pelo"], 10, "Bigote")
dice("pelo y cejas")
for o in (piel, O("dientes"), O("lengua")):
    if o: C.pon_rasgos(o, cara, ctrl)
piel.data.materials.clear(); piel.data.materials.append(MAT["piel"])
for n, m in (("dientes", "dientes"), ("lengua", "lengua"), ("gafas", "gafas")):
    if O(n): O(n).data.materials.clear(); O(n).data.materials.append(MAT[m])
if O("dientes"): C.arco_dental(O("dientes"), cara)
for n in ("eyes", "eyelashes:l", "eyelashes:r", "eyebrows:trazo", "eyebrows:bigote", "hair:"):
    if O(n): bpy.data.objects.remove(O(n))
for o in geo.objects:
    if o.name.startswith("clothes"):
        if E.get("mono") and "worksuit" in o.name: MT.tine_peto(o, E["mono"])
        MT.ropa(o)
MT.ordena(MAT)
sub = piel.modifiers.new("Subdivisión", "SUBSURF"); sub.levels, sub.render_levels = 1, 2

if "--solo-cara" not in args:
    import resto; resto.haz(rig, piel, ancla, ctl, geo, cara, NOMBRE); dice("esqueleto y posturas")
bpy.ops.wm.save_as_mainfile(filepath=str(SALIDA / f"{NOMBRE}.blend"), compress=True); print("HECHO", SALIDA / f"{NOMBRE}.blend")
