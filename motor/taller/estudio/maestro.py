"""El maestro de un personaje principal (Key, Regi o cualquiera que se haya guardado): su .blend congelado en la librería y su miniatura en la galería.

    blender -b --python motor/taller/estudio/maestro.py -- <quien>… [--vestuario] [--libreria <carpeta>] [--piezas <lo bajado de MakeHuman>]
    blender -b --python motor/taller/estudio/maestro.py -- --todos          los que no tengan maestro o tengan la miniatura vieja
    blender -b --python motor/taller/estudio/maestro.py -- --nuevos         la miniatura de los que esperan «¿guardar como principal?», si les falta o es vieja
    blender -b --python motor/taller/estudio/maestro.py -- --comprueba      que ninguno ha cambiado desde que se congeló

Se fabrica una sola vez, en `<librería>/principales/<id>_v<versión>/`, y ahí se queda aunque el código del taller cambie: la versión solo sube cuando alguien
edita su cuerpo en la galería. Sus rasgos (las Shape Keys de identidad) quedan bloqueados, y `maestro.json` guarda la huella de la malla. `--vestuario` deja
hecha toda su ropa de una vez, para que la primera escena no espere. La escena también lo fabrica sola si falta."""
import copy
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import capa as CP      # noqa: E402
import variacion as V      # noqa: E402
from comun import coords      # noqa: E402


def huella_malla() -> str:
    """La identidad, en una línea: la cara y el cuerpo en reposo y lo que mueve cada rasgo, al 0,01 mm."""
    k = bpy.data.objects["piel"].data.shape_keys; h = hashlib.sha1()
    for kb in [k.reference_key, *(x for x in k.key_blocks if x.name.startswith("rasgo_"))]: h.update(np.round(coords(kb.data) * 1e5).astype(np.int32).tobytes())
    return h.hexdigest()[:16]


def congela(d: Path, nombre: str):
    """Los rasgos de identidad, bloqueados, y la huella de la malla apuntada. Lo llama hazlo.py al acabar de fabricar un principal."""
    for o in bpy.data.objects:
        for kb in (o.data.shape_keys.key_blocks if o.type == "MESH" and o.data.shape_keys else ()):
            if kb.name.startswith("rasgo_"): kb.lock_shape = True
    next(o for o in bpy.data.objects if o.type == "ARMATURE" and "alto" in o)["maestro"] = nombre; (d / "maestro.json").write_text(json.dumps({"maestro": nombre, "malla": huella_malla(), "codigo": V.VERSION, "creado": time.strftime("%Y-%m-%dT%H:%M:%S")}, indent=1), encoding="utf-8", newline="\n"); print("MAESTRO", nombre, "congelado")


def abre(blend, capa):
    """El .blend de un personaje, abierto y con su capa puesta. Devuelve el rig."""
    bpy.ops.wm.open_mainfile(filepath=str(blend)); rig = next(o for o in bpy.data.objects if o.type == "ARMATURE" and "alto" in o); CP.aplica(rig, list(bpy.data.collections["Malla"].objects), capa, bpy.data.objects["Cara_mandos"]); return rig


def retrata(blend, capa, ruta: Path, ancho=360, muestras=40, cual="cara"):
    """Un retrato de estudio, en JPEG: con su sonrisa, que es como se reconoce a alguien."""
    import escena as E
    rig = abre(blend, capa); ma = bpy.data.objects["Cara_mandos"]; esc = bpy.context.scene; esc.render.engine = "CYCLES"; E.gpu(esc); esc.cycles.samples = muestras; esc.cycles.use_denoising = True; esc.view_settings.look = "AgX - Medium High Contrast"; son = json.loads(ma["sonrisa"]) if ma.get("sonrisa") else {"mouthSmileLeft": 0.4, "mouthSmileRight": 0.4}
    for n, v in son.items():
        if n in ma and cual == "cara": ma[n] = float(v)
    ma.update_tag(); bpy.context.view_layer.update(); CP._foto(rig, ruta.parent, ruta.stem, cual, ancho, 1.02, True); os.replace(ruta.parent / f"{ruta.stem}-{cual}.jpg", ruta); print("MINIATURA", ruta)


if __name__ == "__main__":
    import escena as E
    from reparto import PR
    a = sys.argv[sys.argv.index("--") + 1:]; arg = lambda n, d=None: a[a.index(n) + 1] if n in a else d; LIB = Path(arg("--libreria", str(Path.home() / "estudio3d/libreria"))).expanduser().resolve(); PZ = Path(arg("--piezas", str(Path.home() / "taller-3d/bajadas"))).expanduser().resolve(); tmp = PR.carpeta() / "nuevos"; tmp.mkdir(exist_ok=True)
    def cuerpo_de(f): return {**copy.deepcopy(f["cuerpo"]), "maestro": PR.maestro(f)}
    if "--comprueba" in a:
        mal = 0
        for f in PR.todos():
            c = cuerpo_de(f); d = V.sitio(LIB, c); m = d / "maestro.json"
            if not m.exists(): print(f"{f['nombre']}: sin maestro en {LIB} todavía"); continue
            bpy.ops.wm.open_mainfile(filepath=str(d / f"{V.huella(c)}.blend")); h, j = huella_malla(), json.loads(m.read_text(encoding="utf-8")); mal += h != j["malla"]; print(f"{'BIEN' if h == j['malla'] else 'MAL '} {f['nombre']}: {j['maestro']}, congelado el {j['creado'][:10]}, malla {h}")
        sys.exit(1 if mal else 0)
    if "--nuevos" in a: quienes = [(x["cuerpo"], [x["capa"]], tmp / f"{x['id']}.jpg", lambda _, x=x: PR.retratado(x)) for x in PR.sin_retrato()]
    else:
        pide = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in ("--libreria", "--piezas"))]; fs = [PR._uno(q) for q in pide] if pide else PR.sin_maestro(LIB); quienes = []
        for f in fs:
            av = []; k0 = f["capa"]; ve = f.get("vestuario") or {}; kk = [V.retoca({"personaje_id": f["id"], "ropa": r}, f["cuerpo"], k0, av)[1] for n, r in ve.items() if "--vestuario" in a or n == f.get("ropa")]; quienes.append((cuerpo_de(f), kk or [k0], PR.carpeta() / f["id"] / "foto.jpg", lambda ruta, i=f["id"]: PR.pon_foto(i, ruta))); [print("  aviso:", x) for x in av]
    if not quienes: print("nada que hacer: todos tienen su maestro y su miniatura")
    else:
        bs = E.fabrica([(c, k, [], False) for c, kk, _, _ in quienes for k in kk], LIB, PZ); i = 0
        for c, kk, ruta, apunta in quienes:
            t0 = time.time(); retrata(bs[i], kk[0], ruta); i += len(kk); apunta(ruta); print(f"HECHO {ruta.parent.name if ruta.stem == 'foto' else ruta.stem} · {len(kk)} conjuntos · retrato en {time.time() - t0:.0f} s")
