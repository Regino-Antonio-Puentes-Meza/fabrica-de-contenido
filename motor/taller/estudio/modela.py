"""Un objeto a prueba, antes de que entre en la librería (`herramientas/modelar.py`): lo monta con su código, lo mide y le hace cuatro fotos.

    blender -b --python motor/taller/estudio/modela.py -- <pieza.py> <carpeta>

`pieza.py`: una función como las de objetos.py. Deja en la carpeta `<objeto>.blend`, igual que los de libreria.py; `medidas.json`; y `frente.jpg`, `lado.jpg`,
`detras.jpg` y `tamano.jpg`, esta al lado de un maniquí de 1,70 m o, si es pequeño, de una lata de refresco."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import libreria as LB      # noqa: E402
from comun import coleccion, coords, objeto      # noqa: E402
from formas import caja, cilindro, material, torno, tubo      # noqa: E402

LADO, MUESTRAS, LENTE = 560, 48, 70


def mallas(col):
    """De cada pieza, su nombre, sus puntos en metros y sus caras, con los modificadores ya puestos."""
    dg = bpy.context.evaluated_depsgraph_get(); r = []
    for o in col.all_objects:
        if o.type != "MESH": continue
        e = o.evaluated_get(dg); me = e.to_mesh(); v = np.c_[coords(me.vertices), np.ones(len(me.vertices))] @ np.array(o.matrix_world).T; r.append((o.name, v[:, :3], [tuple(p.vertices) for p in me.polygons])); e.to_mesh_clear()
    return [x for x in r if len(x[1])]


def sueltas(ms, toca):
    """Las piezas a las que no se llega desde el suelo pasando de una a otra, y cuánto les falta para tocar la más cercana: [[nombre, metros], …]."""
    C = [(v.min(0), v.max(0)) for _, v, _ in ms]; B = [None] * len(ms)
    def bvh(i): B[i] = B[i] or BVHTree.FromPolygons([Vector(p) for p in ms[i][1]], ms[i][2]); return B[i]
    def hueco(i, j):
        (a0, a1), (b0, b1) = C[i], C[j]; d = float(np.linalg.norm(np.maximum(0, np.maximum(a0 - b1, b0 - a1))))
        if d > toca: return d
        if ((a0 >= b0 - toca).all() and (a1 <= b1 + toca).all()) or ((b0 >= a0 - toca).all() and (b1 <= a1 + toca).all()) or bvh(i).overlap(bvh(j)): return 0.0      # una dentro de otra, o que se cruzan
        return min((bvh(q).find_nearest(Vector(p))[3] or 9.0 for k, q in ((i, j), (j, i)) for p in ms[k][1][::max(1, len(ms[k][1]) // 160)]), default=9.0)
    llega = {i for i, (a, _) in enumerate(C) if a[2] < 0.02}; nuevas = list(llega)
    while nuevas:
        i = nuevas.pop()
        for j in range(len(ms)):
            if j not in llega and hueco(i, j) <= toca: llega.add(j); nuevas.append(j)
    return [[ms[i][0], round(min((hueco(i, j) for j in range(len(ms)) if j != i), default=9.0), 3)] for i in range(len(ms)) if i not in llega]


def mide(col, ficha):
    ms = mallas(col); q = np.concatenate([v for _, v, _ in ms]) if ms else np.zeros((1, 3)); a, b = q.min(0), q.max(0); t = b - a; f = lambda v: [round(float(x), 3) for x in v]
    return {"ficha": ficha, "piezas": len(ms), "vertices": int(sum(len(v) for _, v, _ in ms)), "tamano": f(t), "suelo": round(float(a[2]), 3), "centro": f((a + b)[:2] / 2), "sueltas": sueltas(ms, max(0.003, 0.002 * float(t.max())))[:12] if len(ms) <= 700 else [],
            "sin_material": [o.name for o in col.all_objects if o.type == "MESH" and not any(o.data.materials)][:12]}


def _maniqui(c, x):
    m = material("Maniquí", "#8d939b", 0.9); torno("Tronco", c, [(0, 0.80), (0.16, 0.82), (0.17, 0.98), (0.135, 1.12), (0.18, 1.34), (0.10, 1.45), (0.055, 1.48), (0.055, 1.54), (0, 1.54)], (x, 0, 0), m).scale = (1, 0.62, 1)
    o = torno("Cabeza", c, [(0.088 * np.sin(a), -0.115 * np.cos(a)) for a in np.linspace(0, np.pi, 14)], (x, -0.01, 1.585), m); o.scale = (0.88, 1.05, 1)
    for s in (-1, 1): tubo("Pierna", c, [(x + s * 0.09, 0, 0.84), (x + s * 0.09, -0.01, 0.46), (x + s * 0.09, 0, 0.05)], [0.082, 0.058, 0.042], m); tubo("Pie", c, [(x + s * 0.09, 0.05, 0.035), (x + s * 0.10, -0.17, 0.028)], [0.04, 0.034], m); tubo("Brazo", c, [(x + s * 0.09, 0, 1.385), (x + s * 0.165, 0, 1.365), (x + s * 0.205, 0, 1.30), (x + s * 0.235, 0, 1.10), (x + s * 0.25, -0.05, 0.82)], [0.04, 0.052, 0.046, 0.037, 0.03], m)


def _lata(c, x): cilindro("Lata", c, 0.033, 0.115, (x, 0, 0.0575), material("Lata", "#b9bec4", 0.3, 1.0), canto=0.004); cilindro("Etiqueta", c, 0.0334, 0.07, (x, 0, 0.055), material("Etiqueta", "#7c8794", 0.45, 0.3), canto=0.0005)


def fotos(m, sal):
    """El objeto en un estudio a su medida: las luces, el suelo y la cámara crecen con él."""
    import escena as E
    esc = bpy.context.scene; est = coleccion("Estudio de foto"); t = np.array(m["tamano"]); cx, cy = m["centro"]; pequeno = float(t.max()) < 0.45
    junto = -(float(t[0]) / 2 + (0.06 if pequeno else 0.42)) + cx; ref = coleccion("Referencia"); (_lata if pequeno else _maniqui)(ref, junto)
    esc.render.engine = "CYCLES"; E.gpu(esc); esc.cycles.samples = MUESTRAS; esc.cycles.use_denoising = True; esc.view_settings.view_transform = "AgX"; esc.view_settings.look = "AgX - Medium High Contrast"
    r = esc.render; r.resolution_x = r.resolution_y = LADO; r.resolution_percentage = 100; r.image_settings.file_format = "JPEG"; r.image_settings.color_mode = "RGB"; r.image_settings.quality = 88
    for p in r.bl_rna.properties.keys():
        if p.startswith("use_stamp_"): setattr(r, p, False)
    w = bpy.data.worlds.new("Foto"); esc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.34, 0.36, 0.39, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    cam = objeto("Cámara", bpy.data.cameras.new("Cámara"), est); esc.camera = cam; cam.data.lens = LENTE; cam.data.clip_start = 0.005; cam.data.clip_end = 500; luces = [objeto(n, bpy.data.lights.new(n, "AREA"), est) for n in ("Principal", "Relleno", "Contra")]
    def tira(nombre, desde, a, b, con):
        ref.hide_render = not con; c = (a + b) / 2; radio = max(0.03, float(np.linalg.norm(b - a)) / 2); k = radio / 0.95; mira = Vector(c); d = Vector(desde).normalized()
        for l, (p, e, s) in zip(luces, (((-1.6, -2.4, 2.4), 150, 1.4), ((2.2, -1.8, 1.5), 45, 2.0), ((1.0, 2.2, 2.5), 110, 0.9))):      # las luces van con la cámara: por detrás se tiene que ver igual de bien
            g = np.arctan2(d.x, -d.y); x, y = p[0] * np.cos(g) - p[1] * np.sin(g), p[0] * np.sin(g) + p[1] * np.cos(g); l.location = Vector((c[0] + x * k, c[1] + y * k, p[2] * k)); l.data.energy = e * k * k; l.data.size = s * k; l.rotation_euler = (mira - l.location).to_track_quat("-Z", "Y").to_euler()
        cam.location = mira + d * radio / np.sin(np.arctan(18 / LENTE)) * 1.04; cam.rotation_euler = (mira - cam.location).to_track_quat("-Z", "Y").to_euler(); r.filepath = str(sal / f"{nombre}.jpg"); bpy.ops.render.render(write_still=True); print("FOTO", nombre)
    a = np.array([cx - t[0] / 2, cy - t[1] / 2, m["suelo"]]); b = a + t; g = max(6.0, 14 * float(t.max())); caja("Suelo", est, (g, g, 0.02), (cx, cy, -0.0105 + min(0.0, m["suelo"])), material("Suelo de foto", "#8f9296", 0.75), canto=0.0)
    for n, d in (("frente", (-0.62, -1, 0.42)), ("lado", (1, -0.06, 0.16)), ("detras", (0.62, 1, 0.42))): tira(n, d, a, b, False)
    h = 0.115 if pequeno else 1.72; tira("tamano", (0.12, -1, 0.14), np.minimum(a, [junto - (0.034 if pequeno else 0.28), cy - 0.05, 0]), np.maximum(b, [junto, cy + 0.05, h]), True)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; sal = Path(a[1]).resolve(); sal.mkdir(parents=True, exist_ok=True); n = LB.carga(a[0]); ficha = LB.monta(n, sal / f"{n}.blend"); col = bpy.data.collections[n]; m = mide(col, ficha); m["junto_a"] = "lata" if max(m["tamano"]) < 0.45 else "maniqui"
    if not m["piezas"]: raise ValueError("la función no ha hecho ninguna pieza")
    (sal / "medidas.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n"); print("MEDIDAS", m["piezas"], "piezas", m["tamano"]); fotos(m, sal); print("HECHO", n)
