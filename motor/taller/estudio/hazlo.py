"""El estudio de Blender: de la malla de un cuerpo (persona.py --estudio) a un .blend con todo nativo. Es un cuerpo genérico: sin ropa, sin pelo y
sin colores. Lo demás son la capa (capa.py) y el armario (armario.py). Lo llama `escena.fabrica`; ayuda, en LEEME.md.

    blender -b <base.blend> --python motor/taller/estudio/hazlo.py -- <cuerpo.json> <carpeta de salida> [--solo-cara]
"""
import json
import sys
import time
from pathlib import Path

import addon_utils
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import capa as CP      # noqa: E402
import cara as C      # noqa: E402
import materiales as MT      # noqa: E402
import pelo as PE      # noqa: E402
import rasgos as RG      # noqa: E402
import variacion as V      # noqa: E402
from comun import PERSONAJE, coleccion, mete, objeto      # noqa: E402

T0 = [time.monotonic()]
def dice(q): print(f"TIEMPO {q}: {time.monotonic() - T0[0]:.1f} s"); T0[0] = time.monotonic()


args = sys.argv[sys.argv.index("--") + 1:]
FICHA, NOMBRE, SALIDA = json.loads(Path(args[0]).read_text(encoding="utf-8")), Path(args[0]).stem, Path(args[1]).resolve(); SALIDA.mkdir(parents=True, exist_ok=True)
addon_utils.enable("rigify", default_set=True); bpy.context.preferences.filepaths.save_version = 0

rig = next(o for o in bpy.data.objects if o.type == "ARMATURE"); piel = bpy.data.objects["piel"]; O = lambda n: next((o for o in bpy.data.objects if o.name.startswith(n)), None)
col = coleccion(PERSONAJE); geo, ctl = coleccion("Malla", col), coleccion("Mandos", col); mete(rig, ctl)
for o in [o for o in bpy.data.objects if o.type == "MESH"]: mete(o, geo)
cara = C.Cara(rig, piel, FICHA.get("dibujo", {}).get("cabeza", 1), RG.son_medidos(FICHA))

# 1. la cara
C.labios(piel, cara); C.sombras(piel, cara, C.narinas(piel, cara)); dice("labios"); MAT = MT.haz(piel, cara, {}, SALIDA / "texturas", NOMBRE, V.anos_de(FICHA["cuerpo"].get("age", 0.5)))
ancla = objeto("Cabeza_ancla", None, ctl); ancla.empty_display_size = 0.05      # todo lo que va con la cabeza cuelga de aquí, en las medidas del reposo
ctrl = C.mandos(ancla, piel, ctl); ctrl.location = (0.28, cara.boca[1], cara.ojos[0][2])
ojos = O("eyes"); CANTO = {l: C.canto(piel, *C.elipsoide(ojos, s), s) for l, s in (("L", 1), ("R", -1))}; C.raya(piel, cara, CANTO.values())
for l, s in (("L", 1), ("R", -1)):
    c, r = C.elipsoide(ojos, s); C.ojo(l, c, r, ancla, ctrl, geo, MAT, cara.k, FICHA.get("estudio", {}).get("iris"), cara.medidos); p = C.pestanas(l, O("eyelashes:" + l.lower()), c, r, piel, ancla, geo, MAT["pestanas"], cara.k, CANTO[l], cuanto=FICHA.get("estudio", {}).get("pestanas", 1.0)); C.pon_rasgos(p, cara, ctrl)
dice("cara y materiales")
# 2. cejas (y bigote, por si alguien lo lleva), antes de tocar las llaves de la piel: nacen en su forma de reposo
E = FICHA.get("estudio", {})
PE.marca_cuero(piel, cara)
if E.get("sonrisa"): ctrl["sonrisa"] = json.dumps(E["sonrisa"])      # cómo sonríe esta persona, para cuando se le pida
PE.cejas(piel, cara, O("eyebrows:trazo"), geo, MAT["cejas"], espesa=FICHA.get("ceja", {}).get("espesa", 1.0), alza=0.0 if "dentro" in FICHA.get("ceja", {}) else 0.0036)
if O("eyebrows:bigote"): PE.cejas(piel, cara, O("eyebrows:bigote"), geo, MAT["pelo"], 10, "Bigote")["pieza"] = "bigote"
dice("cejas")
if O("gafas"): O("gafas")["pieza"] = "gafas"
for o in (piel, O("dientes"), O("lengua"), O("gafas")):
    if o: C.pon_rasgos(o, cara, ctrl)
piel.data.materials.clear(); piel.data.materials.append(MAT["piel"])
for n, m in (("dientes", "dientes"), ("lengua", "lengua"), ("gafas", "gafas")):
    if O(n): O(n).data.materials.clear(); O(n).data.materials.append(MAT[m])
if O("dientes"): C.baja_dientes(O("dientes"), cara); C.arco_dental(O("dientes"), cara)
for n in ("eyes", "eyelashes:l", "eyelashes:r", "eyebrows:trazo", "eyebrows:bigote", "hair:"):
    if O(n): bpy.data.objects.remove(O(n))
MT.ordena(MAT)
sub = piel.modifiers.new("Subdivisión", "SUBSURF"); sub.levels, sub.render_levels = 1, 2

if "--solo-cara" not in args:
    import resto; resto.haz(rig, piel, ancla, ctl, geo, cara, NOMBRE); dice("esqueleto y posturas")
if FICHA.get("maestro"): import maestro; maestro.congela(SALIDA, FICHA["maestro"])      # un personaje principal: esta malla ya no cambia
bpy.ops.wm.save_as_mainfile(filepath=str(SALIDA / f"{NOMBRE}.blend"), compress=True); print("HECHO", SALIDA / f"{NOMBRE}.blend")
