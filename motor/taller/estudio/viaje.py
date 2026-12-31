"""La copia de viaje de un acto: un solo .blend con lo que hace falta para pintarlo, y nada más. Es lo que sube a una máquina alquilada (`herramientas/cuadrilla.py`).

    blender -b <acto.blend> --python motor/taller/estudio/viaje.py -- <copia.blend>
    blender -b --factory-startup --python motor/taller/estudio/viaje.py -- --junta <actos.tar.zst> plaza=<copia.blend> calle=<copia.blend>…

**Varios actos van juntos** (`--junta`), en un fichero en el que lo repetido va una vez: la misma gente sale en casi todos y es casi todo el peso. Cinco actos con las mismas tres
personas pasan de 432 MB a 93, y cada acto de más pesa unos 5 (29-12-2026). Allí los abre `rueda.py --abre`.

El acto de aquí enlaza a sus personajes y sus objetos (así, si cambia el maestro, cambia él) y guarda todos los peinados de cada uno. Allí eso son cientos de megas que nadie
va a tocar: la copia lleva dentro lo enlazado, deja en casa el pelo que no sale y empaqueta las imágenes sueltas. Un acto con Key y Regi pasa de 330 MB a 80 (28-12-2026), y se
pinta igual, píxel a píxel.

La máquina es de un desconocido. En la copia no va ninguna ruta de este ordenador (llevan el nombre del usuario), ni la voz, ni los textos y guiones del .blend. Se comprueba en
el fichero ya guardado: Blender apunta rutas donde no se espera (la carpeta que abrió el último explorador de ficheros, 28-12-2026)."""
import getpass
import os
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rueda import sin_manchas  # noqa: E402


def borra(x, que):
    """Vacía un texto de Blender. Al ponerle "" solo quita la primera letra, y las demás se guardan en el fichero: antes se tapan."""
    try: nada = type(getattr(x, que))(); setattr(x, que, (b"x" if nada == b"" else "x") * 1000); setattr(x, que, nada)
    except (AttributeError, TypeError, RuntimeError): pass


def se_ve_alguna_vez(o):
    """¿Se pinta en algún momento? Con algo que le mueva el ojo, sí."""
    a = o.animation_data; toca = lambda l: any("hide_render" in f.data_path for f in l); return not o.hide_render or bool(a and (toca(a.drivers) or a.action and toca(a.action.fcurves) or a.nla_tracks))


def todos(): return [x for x in bpy.data.user_map() if isinstance(x, bpy.types.ID)]


def aligera():
    """Fuera los peinados que no salen. Solo el pelo: es casi todo el peso, y nada más depende de él (una malla oculta puede ser la guía de otra)."""
    for o in [o for o in bpy.data.objects if o.type == "CURVES" and not o.library and not se_ve_alguna_vez(o)]: bpy.data.objects.remove(o)


def suelta():
    """Todo dentro. Con un enlace roto Blender no se queja: sigue sin lo que falta, y la copia sale mal. Primero lo que ya era una copia de aquí (library override), que se queda con sus cambios; después, lo enlazado."""
    if rotos := [l.filepath for l in bpy.data.libraries if not os.path.isfile(bpy.path.abspath(l.filepath))]: raise SystemExit(f"la escena enlaza cosas que ya no están ({', '.join(rotos[:3])}): hay que volver a montarla")
    for x in [x for x in todos() if x.override_library and not x.library]: x.make_local(clear_liboverride=True)
    bpy.ops.object.make_local(type="ALL")
    if q := [x for x in todos() if x.library]: raise SystemExit(f"no se ha podido meter dentro: {', '.join(f'{x.name} ({x.library.name})' for x in q[:5])}")
    for l in list(bpy.data.libraries): bpy.data.libraries.remove(l)


def limpia(esc):
    for t in list(bpy.data.texts): bpy.data.texts.remove(t)
    for s in list(bpy.data.sounds): bpy.data.sounds.remove(s)
    for k in ("voz", "personajes", "fijas", "sostiene", "apoyan", "manejo", "trabajos", "cosas"): esc.pop(k, None)
    for _ in range(4): bpy.data.orphans_purge(do_recursive=True)
    for i in bpy.data.images:
        if i.source in ("FILE", "TILED") and not i.packed_file:
            try: i.pack()
            except RuntimeError as e: raise SystemExit(f"la imagen {i.name} no está dentro y no se encuentra: {e}")
        for p in i.packed_files: borra(p, "filepath")
        borra(i, "filepath_raw")
    for f in bpy.data.fonts: f.packed_file is None and f.filepath != "<builtin>" and f.pack(); f.filepath != "<builtin>" and borra(f, "filepath")
    for s in bpy.data.scenes: borra(s.render, "filepath"); s.render.filepath = "//"
    for e in [e for p in bpy.data.screens for z in p.areas for e in z.spaces if e.type == "FILE_BROWSER" and e.params]: borra(e.params, "directory"); borra(e.params, "filename")


def roza():
    """¿Hay algún material con sombras de contacto (la suciedad y el barro las llevan)? Le piden a la tarjeta otros programas, y se pueden tener listos (rueda.py --calienta)."""
    return any(n.bl_idname in ("ShaderNodeAmbientOcclusion", "ShaderNodeBevel") for t in [*bpy.data.node_groups, *(m.node_tree for m in bpy.data.materials if m.node_tree)] for n in t.nodes)


def de_quien(f):
    """Lo que hay en el .blend guardado que diga de quién es este ordenador: su carpeta y su nombre de usuario."""
    import zstandard
    with open(f, "rb") as g: d = zstandard.ZstdDecompressor().stream_reader(g, read_across_frames=True).read()
    casa = os.path.expanduser("~"); quien = getpass.getuser(); return [q for q in {casa, *([quien] if len(quien) > 4 else [])} if len(q) > 5 and q.encode() in d]


def junta(sale, copias):
    """Blender comprime cada .blend a trozos de un mega y no ve lo que se repite: aquí se abren y se comprimen seguidos, mirando hasta un giga atrás."""
    import io
    import tarfile
    import zstandard
    como = zstandard.ZstdCompressionParameters.from_level(3, window_log=30, enable_ldm=True, ldm_hash_log=22, threads=-1)
    with open(sale, "wb") as g, zstandard.ZstdCompressor(compression_params=como).stream_writer(g) as z, tarfile.open(fileobj=z, mode="w|") as t:
        for acto, f in copias:
            with open(f, "rb") as q: d = zstandard.ZstdDecompressor().stream_reader(q, read_across_frames=True).read()
            i = tarfile.TarInfo(f"actos/{acto}.blend"); i.size = len(d); t.addfile(i, io.BytesIO(d))
    print(f"JUNTOS {sale} {os.path.getsize(sale)}", flush=True)


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    if a[0] == "--junta": return junta(a[1], [x.split("=", 1) for x in a[2:]])
    sale = Path(sys.argv[sys.argv.index("--") + 1]).resolve(); esc = bpy.context.scene; se_pinta = lambda: {o.name for o in esc.objects if not o.hide_render}; antes = se_pinta(); aligera(); suelta(); limpia(esc); sin_manchas()
    if falta := antes - se_pinta(): raise SystemExit(f"en la copia faltan cosas: {', '.join(sorted(falta)[:6])}")
    sale.parent.mkdir(parents=True, exist_ok=True); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=str(sale), copy=True, compress=True, relative_remap=False)
    if q := de_quien(sale): sale.unlink(); raise SystemExit(f"en la copia se ha quedado algo de este ordenador ({', '.join(q)}): no sale de aquí")
    print(f"VIAJE {sale} {os.path.getsize(sale)}" + " roce" * roza(), flush=True)


if __name__ == "__main__": main()
