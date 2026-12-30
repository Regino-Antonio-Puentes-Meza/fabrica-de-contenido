"""La rueda: pinta los fotogramas de un .blend ya montado, y nada más. Solo usa Blender: ni el taller, ni MPFB, ni la memoria. Así corre igual aquí y en una máquina
alquilada, a la que solo llegan el .blend y lo que enlaza (`herramientas/realista.py`).

    blender -b <acto.blend> --python motor/taller/estudio/rueda.py -- <carpeta> [--previa] [--desde 1 --hasta 90] [--cada 2] [--huella <texto>]
            [--fotos 1,45,90] [--ancho 540] [--muestras 40] [--umbral 0.1] [--cola cola.txt --turno 0] [--cpu] [--con-tarjeta]
    blender -b --factory-startup --python rueda.py -- <carpeta> --calienta estela,roce      la tarjeta, lista antes de que llegue la escena
    blender -b --factory-startup --python rueda.py -- <carpeta> --abre actos.tar.zst        los actos que viajan juntos (viaje.py --junta), cada uno en su .blend

Deja `f0001.png`… en la carpeta (con `--fotos`, solo esos). El que ya está no se repite: si se corta, se vuelve a lanzar y sigue por donde iba. El que se quedó a medio escribir
se rehace, y si los que hay son de otro montaje o de otra calidad (`--huella`), se borran. Por cada uno dice `RUEDA <fotograma> <segundos>`.
Con `--con-tarjeta`, si Blender no ve ninguna, no pinta y sale con 6: en una máquina alquilada, pintar con el procesador sería pagar por esperar.
Con `--cola`, en vez de una lista fija, lo que diga ese fichero para ese acto (el nombre de la carpeta): «<acto> 1,2,3», un trozo por línea. Se vuelve a leer antes de cada fotograma:
así el cerebro da y quita trabajo a cada máquina mientras pinta (cuadrilla.py), y varios Blender se reparten lo mismo, cada uno el siguiente que no tenga nadie (deja un `va0001` al
empezarlo). Los turnos pares empiezan por los fotogramas quietos, y los impares por los movidos.

**Con qué calidad** (29-12-2026, dos personas en una calle, 1080x1920, RTX 3050 de portátil). Todos los puntos llevan 8 muestras, y hasta 40 los que aún tienen ruido (umbral 0,1): 9 s de
tarjeta por fotograma, y se ve igual que con 40 en todos, que eran 24. Hay que decirle a Cycles ese mínimo: si no, pone él uno tan alto que llegan todos al máximo. El desenfoque de
movimiento se calcula solo donde algo deja estela y en quien la deja (`movidos`, lo apunta medidas.py al montar): en los demás no se ve, y obliga a preparar la escena tres veces más.
Y lo que no se ve no se calcula: ni el pelo que no se distingue (`la_gente`), ni la escena para una ventana que no hay (`sin_ventana`), ni las manchas de quien va limpio (`sin_manchas`)."""
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np

FINAL, PREVIA = dict(muestras=40, umbral=0.10, rebotes=4), dict(muestras=24, umbral=0.10, rebotes=3)
MINIMO = 8                 # las muestras que llevan todos los puntos, antes de mirar cuáles necesitan más


def tarjeta(esc):
    """La tarjeta, por lo más rápido que tenga: OPTIX va mejor que CUDA, pero no está en WSL. Sin ninguna, el procesador."""
    p = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try: p.compute_device_type = t
        except TypeError: continue
        p.get_devices(); q = [d for d in p.devices if d.type == t]
        if q:
            for d in p.devices: d.use = d.type == t
            esc.cycles.device = "GPU"; return f"{t} · {', '.join(d.name for d in q)}"
    esc.cycles.device = "CPU"; return "CPU"


def abre(paquete, carpeta):
    """Los actos que llegan juntos. Solo ficheros, y solo dentro de esa carpeta."""
    import tarfile
    with open(paquete, "rb") as g:
        junto = g.read(4) == b"\x28\xb5\x2f\xfd"; g.seek(0); q = g
        if junto: import zstandard; q = zstandard.ZstdDecompressor(max_window_size=2 ** 31).stream_reader(g)
        with tarfile.open(fileobj=q, mode="r|") as t: t.extractall(carpeta, filter="data")


def entero(f):
    """¿Está el PNG escrito hasta el final?"""
    try:
        with f.open("rb") as g: g.seek(-12, 2); return g.read()[4:8] == b"IEND"
    except OSError: return False


def en_la_cola(cola, acto):
    """Los fotogramas de ese acto que hay ahora en la cola, por orden."""
    try: l = cola.read_text(encoding="utf-8").split("\n")
    except OSError: return []
    return [int(n) for x in l if x.startswith(acto + " ") for n in x[len(acto) + 1:].split(",") if n]


def enlaces_rotos():
    """Las bibliotecas que enlaza el .blend y no están: sin ellas Blender abre la escena igual, vacía, y pinta gente sin ropa sin decir nada."""
    return [l.filepath for l in bpy.data.libraries if not Path(bpy.path.abspath(l.filepath)).is_file()]


def sin_ventana():
    """Al cambiar de fotograma, Blender prepara la escena para pintarla y, además, para la ventana, que aquí no hay. Lo que no se ve en la ventana no se prepara para ella."""
    for o in bpy.data.objects:
        if o.type != "CAMERA": o.hide_viewport = True


def curvas(o):
    """Las curvas de animación de un objeto: las de su acción y las de sus pistas."""
    a = o.animation_data; q = [x for x in [a.action, *(s.action for t in a.nla_tracks for s in t.strips)] if x] if a else []
    return [f for x in q for f in ([f for l in x.layers for s in l.strips for b in s.channelbags for f in b.fcurves] or x.fcurves)]


def mancha(o, cual, hondo=0):
    """¿Lleva ese objeto barro, agua o polvo en algún momento? Lo dice su propiedad (`estados.py`), una animación, o quien se la da con un driver (la pieza de ropa la coge de su dueño)."""
    ruta = f'["estado_{cual}"]'
    if float(o.get("estado_" + cual) or 0) or any(f.data_path == ruta for f in curvas(o)): return True
    return hondo < 4 and any(t.id and mancha(t.id, cual, hondo + 1) for f in (o.animation_data.drivers if o.animation_data else ()) if f.data_path == ruta for v in f.driver.variables for t in v.targets)


def sin_manchas():
    """El barro, el agua y el polvo se calculan en cada punto de la piel, la ropa y las cosas, también de quien va limpio, y era más de la mitad del trabajo de la tarjeta (29-12-2026).
    La mancha que es cero en todo el acto se le da a Cycles como un número fijo, y él quita de la cuenta lo que ya no pinta nada: la imagen es la misma. Lo que no se sabe de quién
    es, se queda como estaba."""
    O, NOMBRES = list(bpy.data.objects), ("barro", "mojado", "polvo"); de = {}
    for m in bpy.data.materials: de[m] = {n.node_tree for n in m.node_tree.nodes if n.type == "GROUP" and n.node_tree and n.node_tree.name.startswith(("Estado", "Ropa con gotas"))} if m.node_tree else set()
    quien, sucias, vistos = {}, set(), set()
    for e in O:                                              # lo enlazado como colección lleva la mancha de quien lo trae
        if e.instance_type == "COLLECTION" and e.instance_collection: [quien.setdefault(o, []).append(e) for o in e.instance_collection.all_objects]
    puntos = {k for o in O if o.type in ("MESH", "POINTCLOUD") for k in NOMBRES if (x := o.data.attributes.get("estado_" + k)) and any(v.value for v in x.data)}      # la multitud, en cada punto
    for o in O:
        gs = set().union(*(de.get(s.material, set()) for s in o.material_slots)); vistos |= gs
        if gs: sucias |= {(g, k) for k in NOMBRES if k in puntos or any(mancha(q, k) for q in (o, *quien.get(o, ()))) for g in gs}
    for g in vistos:
        for k in NOMBRES:
            if (g, k) in sucias: continue
            for l in [l for n in g.nodes if n.type == "ATTRIBUTE" and n.attribute_name == "estado_" + k for s in n.outputs for l in s.links]: a = l.to_socket; g.links.remove(l); a.default_value = 0.0
        if not {(g, "barro"), (g, "polvo")} & sucias: [g.nodes.remove(n) for n in list(g.nodes) if n.type == "AMBIENT_OCCLUSION"]      # solo la miran esas dos, y pide otros programas a la tarjeta
    return len([1 for g in vistos for k in NOMBRES if (g, k) not in sucias])


def con_estela(esc):
    """¿Lleva desenfoque de movimiento ese fotograma? Los que apuntó medidas.py; en un montaje de antes, sin esa cuenta, todos."""
    if not esc.render.use_motion_blur: return lambda n: False
    try: q = [(int(a), int(b)) for a, b in json.loads(esc.get("movidos"))]
    except (TypeError, ValueError): return lambda n: True
    return lambda n: any(a <= n <= b for a, b in q)


def pelo_de_puntos():
    """El pelo, como líneas de puntos. Si no, en cada fotograma Blender subdivide por 12 cada hebra solo para saber lo que ocupa, y Cycles pinta con los puntos de antes: la imagen es la misma. Con siete personas
    eran 860 MB y un tercio de lo que se tarda en preparar un fotograma (29-12-2026). Los montajes nuevos ya vienen así (`escena.reparto`)."""
    [d.set_types(type="POLY") for d in bpy.data.hair_curves if not d.library and len(d.curves)]


def ralo(d, k):
    """El mismo pelo con uno de cada `k`, más gordo para que tape lo mismo. None, si lleva algo que no se sabe copiar."""
    CAMPO = {"FLOAT": ("value", 1, "f4"), "FLOAT2": ("vector", 2, "f4"), "FLOAT_VECTOR": ("vector", 3, "f4"), "FLOAT_COLOR": ("color", 4, "f4"), "INT": ("value", 1, "i4"), "INT8": ("value", 1, "i4"), "BOOLEAN": ("value", 1, "?")}
    suyos = [x for x in d.attributes if not x.name.startswith(".")]
    if any(x.data_type not in CAMPO for x in suyos): return None
    n = len(d.curves); de = np.empty(n + 1, "i4"); d.curve_offset_data.foreach_get("value", de); largo = np.diff(de); van = np.arange(n) % k == 0; puntos = np.repeat(van, largo); q = bpy.data.hair_curves.new(f"{d.name} 1/{k}"); q.add_curves(largo[van].tolist())
    for x in suyos:
        campo, w, t = CAMPO[x.data_type]; v = np.empty(len(x.data) * w, t); x.data.foreach_get(campo, v); v = v.reshape(-1, w)[van if x.domain == "CURVE" else puntos] * (k ** 0.5 if x.name == "radius" else 1)
        (q.attributes.get(x.name) or q.attributes.new(x.name, x.data_type, x.domain)).data.foreach_set(campo, v.astype(t).ravel())
    q.set_types(type="POLY"); [q.materials.append(m) for m in d.materials]; q.surface, q.surface_uv_map = d.surface, d.surface_uv_map; return q


def la_gente(esc):
    """Lo justo de cada persona en cada fotograma, según lo que apuntó medidas.py. Devuelve la función que lo pone.

    El desenfoque, solo en quien se mueve: el pelo de quien no mueve la cabeza, y el cuerpo y la ropa de quien está quieto, no lo necesitan aunque corra el paisaje. Y el pelo, el que se
    distingue: entero en una cara de cerca, la mitad en un plano medio (con un cuarto, los rizos ya se deshacen), un cuarto muy de lejos y un octavo si no sale. Son dos millones de
    puntos que hay que preparar en cada fotograma: la mitad del trabajo del procesador (29-12-2026). El de cada plano no cambia hasta el corte."""
    try: q = json.loads(esc.get("gente") or "{}")
    except (TypeError, ValueError): q = {}
    if not q: return lambda n: None                          # un montaje de antes, o sin nadie
    pelo_de_puntos(); suyos = [(o, q[g.name]) for o in bpy.data.objects if o.type in ("MESH", "CURVES", "CURVE") and (g := next((p for p in (o.parent, o.parent and o.parent.parent) if p and p.name in q), None))]
    entero, hechos, escala = {o: o.data for o, _ in suyos if o.type == "CURVES" and not o.hide_render and len(o.data.curves) > 5000}, {}, min(esc.render.resolution_x, esc.render.resolution_y) / 1080
    def pon(n):
        for o, x in suyos:
            if o.cycles.use_motion_blur != (m := any(a <= n <= b for a, b in x["pelo" if o.type == "CURVES" else "cuerpo"])): o.cycles.use_motion_blur = m; o.update_tag()      # (sin avisar, no se entera)
            if o not in entero or (px := next((p for a, b, p in x["cabeza"] if a <= n <= b), None)) is None: continue
            k = 8 if not px else next((k for k, desde in ((1, 450), (2, 100)) if px * escala >= desde), 4); c = (entero[o], k)
            if c not in hechos: hechos[c] = k > 1 and ralo(entero[o], k) or entero[o]
            if o.data != hechos[c]: o.data = hechos[c]
    return pon


def uno_a_uno(esc, fotogramas, donde):
    """Pinta esos fotogramas, cada uno en `donde(n)`, con lo mismo que ahorra esta pieza; los que ya están enteros, no. Es lo que usan `escena.py` y `obra.py` cuando se les pide pintar a ellas: con todo el pelo de todos, unas fotos con el mar y tres personas pedían 4,8 GB.
    Va dando (cuál, los segundos)."""
    lleva, justo = con_estela(esc), la_gente(esc); sin_ventana(); sin_manchas(); r = esc.render; r.use_persistent_data = True; faltan = [n for n in fotogramas if not entero(Path(donde(n)))]
    for n in sorted(faltan, key=lambda n: lleva(n) != lleva(faltan[0])): t = time.monotonic(); r.use_motion_blur = lleva(n); justo(n); esc.frame_set(n); r.filepath = str(donde(n)); bpy.ops.render.render(write_still=True); yield n, time.monotonic() - t


def calienta(esc, como):
    """La primera vez que una tarjeta pinta con OptiX, el controlador le prepara los programas: de medio minuto a tres, según el procesador (29-12-2026), y quedan guardados. Son unos
    u otros según lleve la escena pelo, desenfoque («estela») o sombras de contacto en algún material («roce»): esta, mínima, pide los mismos que las de verdad."""
    cubo = next(o for o in bpy.data.objects if o.type == "MESH"); m = bpy.data.materials.new("piel"); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]; p.inputs["Subsurface Weight"].default_value = 0.2; cubo.data.materials.clear(); cubo.data.materials.append(m)
    if "roce" in como: a = m.node_tree.nodes.new("ShaderNodeAmbientOcclusion"); m.node_tree.links.new(a.outputs["Color"], p.inputs["Base Color"])
    pelo = bpy.data.hair_curves.new("pelo"); pelo.add_curves([4] * 60); pelo.points.foreach_set("position", [x for i in range(60) for k in range(4) for x in (-1 + i / 30, -1.2, 1 + k * 0.2)]); pelo.points.foreach_set("radius", [0.01] * 240); pelo.materials.append(m); esc.collection.objects.link(bpy.data.objects.new("pelo", pelo))
    for f, x in ((1, 0.0), (3, 0.5)): cubo.location.x = x; cubo.keyframe_insert("location", frame=f)
    r = esc.render; r.resolution_x = r.resolution_y = 64; r.use_motion_blur = "estela" in como; esc.frame_set(2)


def ajusta(esc, previa, ancho, muestras, umbral, cpu):
    r, c, q = esc.render, esc.cycles, PREVIA if previa else FINAL; w = ancho or (r.resolution_x // 2 if previa else r.resolution_x)
    r.resolution_y = 2 * round(w * r.resolution_y / r.resolution_x / 2); r.resolution_x = 2 * round(w / 2); r.resolution_percentage = 100; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.image_settings.color_depth = "8"; r.image_settings.compression = 15
    r.engine = "CYCLES"; c.samples, c.adaptive_threshold, c.use_adaptive_sampling, c.use_denoising = muestras or q["muestras"], umbral or q["umbral"], True, True; c.adaptive_min_samples = min(MINIMO, c.samples)
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces = q["rebotes"], 2, 2; c.transparent_max_bounces = min(c.transparent_max_bounces, 16); c.use_light_tree = True; r.use_persistent_data = True; r.use_overwrite = True
    if previa: r.use_motion_blur = False; r.use_simplify = True; r.simplify_subdivision_render = 1; r.simplify_child_particles_render = 0.5
    if cpu: c.device = "CPU"; return "CPU"
    return tarjeta(esc)


def main():
    a = sys.argv[sys.argv.index("--") + 1:]; arg = lambda n, d=None: a[a.index(n) + 1] if n in a else d; d = Path(a[0]).resolve(); d.mkdir(parents=True, exist_ok=True); esc = bpy.context.scene; previa = "--previa" in a
    if "--abre" in a: abre(arg("--abre"), d); print("RUEDA abiertos", flush=True); return
    if "--calienta" in a: calienta(esc, arg("--calienta")); t = time.monotonic(); con = ajusta(esc, False, 0, 8, 0, False); esc.render.filepath = str(d / "nada.png"); bpy.ops.render.render(write_still=True); print(f"RUEDA lista, con {con}, en {time.monotonic() - t:.0f} s", flush=True); return
    if rotos := enlaces_rotos(): raise SystemExit(f"la escena enlaza cosas que ya no están ({', '.join(rotos[:3])}): hay que volver a montarla")
    con = ajusta(esc, previa, int(arg("--ancho", 0)), int(arg("--muestras", 0)), float(arg("--umbral", 0)), "--cpu" in a); r = esc.render
    if con == "CPU" and "--con-tarjeta" in a: print("RUEDA sin tarjeta", flush=True); sys.exit(6)
    A, B = max(1, int(arg("--desde", 1))), min(esc.frame_end, int(arg("--hasta", esc.frame_end)))
    es = {"huella": arg("--huella", ""), "ancho": r.resolution_x, "alto": r.resolution_y, "muestras": esc.cycles.samples, "umbral": round(esc.cycles.adaptive_threshold, 4), "minimo": esc.cycles.adaptive_min_samples}; f = d / "de.json"
    try: era = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError): era = None
    if era != es:
        viejos = list(d.glob("f*.png")); [x.unlink() for x in viejos]; viejos and print(f"RUEDA los {len(viejos)} fotogramas que había eran de otro montaje: se rehacen"); f.write_text(json.dumps(es), encoding="utf-8")
    cola, turno, fijos = arg("--cola"), int(arg("--turno", 0)), [int(x) for x in arg("--fotos", "").split(",") if x] or list(range(A + (-(A - 1) % max(1, int(arg("--cada", 1)))), B + 1, max(1, int(arg("--cada", 1)))))
    quiere = lambda: en_la_cola(Path(cola), d.name) if cola else fijos
    faltan = [n for n in quiere() if not entero(d / f"f{n:04d}.png")]; print(f"RUEDA con {con} · {r.resolution_x}x{r.resolution_y} · {esc.cycles.samples} muestras · faltan {len(faltan)} de {len(quiere())}", flush=True)
    lleva, justo = con_estela(esc), la_gente(esc); sin_ventana(); sin_manchas()

    def toca():
        """El siguiente, uno a uno. Quitar o poner el desenfoque obliga a preparar la tarjeta otra vez: primero todos los de una clase y luego los de la otra."""
        if not cola: yield from sorted(faltan, key=lambda n: lleva(n) != lleva(faltan[0])); return
        clase = turno % 2 == 1
        while libres := [n for n in quiere() if not (d / f"va{n:04d}").exists() and not entero(d / f"f{n:04d}.png")]:
            n = next((n for n in libres if lleva(n) == clase), libres[0])
            try: (d / f"va{n:04d}").touch(exist_ok=False)
            except FileExistsError: continue                 # se ha adelantado otro
            clase = lleva(n); yield n

    for n in toca():
        t = time.monotonic(); tmp = d / f"medio-{n:04d}.png"; r.use_motion_blur = lleva(n); justo(n); esc.frame_set(n); r.filepath = str(tmp); bpy.ops.render.render(write_still=True)
        if not entero(tmp): raise SystemExit(f"el fotograma {n} no se ha escrito entero: ¿queda sitio en el disco?")
        tmp.replace(d / f"f{n:04d}.png"); print(f"RUEDA {n} {time.monotonic() - t:.2f}", flush=True)
    print("RUEDA hecho", flush=True)


if __name__ == "__main__": main()
