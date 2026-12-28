"""Cambia los bultos pendientes de una escena por los objetos que ya se han modelado. El Empty es el mismo: su sitio, su animación, sus
restricciones y las cámaras no se tocan; solo cambia la colección que enseña.

    blender -b <escena.blend> --python motor/taller/estudio/reemplaza.py -- [--libreria <carpeta>]
"""
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import libreria as LB      # noqa: E402

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; lib = Path(a[a.index("--libreria") + 1] if "--libreria" in a else Path.home() / "estudio3d/libreria").expanduser().resolve(); ind = LB.indice(lib); bpy.context.preferences.filepaths.save_version = 0; quedan = []
for e in [o for o in bpy.data.objects if o.get("pendiente")]:
    n = LB.busca(e.get("objeto_id") or e.name, ind) or LB.busca(e["pendiente"].replace("PENDIENTE_", ""), ind)
    if not n: quedan.append(f"pendiente de modelado: {e.name} · colección «{e['pendiente']}»"); continue
    with bpy.data.libraries.load(ind[n]["blend"], link=True, relative=True) as (hay, trae): trae.collections = [n]
    e.instance_collection = trae.collections[0]; print("PUESTO", e.name, "→", n); del e["pendiente"]
log = Path(bpy.data.filepath).parent / "pendientes.log"
if quedan: log.write_text("\n".join(quedan) + "\n", encoding="utf-8", newline="\n"); print("\n".join(quedan))
else: log.unlink(missing_ok=True); print("NADA PENDIENTE")
bpy.ops.wm.save_mainfile(compress=True)
