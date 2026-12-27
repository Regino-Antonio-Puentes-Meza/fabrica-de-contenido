"""El taller de modelos, en Blender: una persona de dibujos 3D (estilo «3D detallado», prototipo G1), a un fichero .glb.

    blender -b --python motor/taller/persona.py -- <ficha.json> <salida.glb> --piezas <carpeta con lo bajado> [--foto x.png]

Parte de la malla base de MakeHuman (MPFB, extensión de Blender) y de sus paquetes CC0: sistema (ropa, ojos, cejas, pelo),
hair01, shoes01, faceunits01 (52 gestos de cara, los nombres de ARKit) y visemes02 (15 formas de boca). Solo se usan piezas
CC0: si su ficha dice otra cosa, se para. La ficha:

    {"cuerpo": {"gender": 0, "age": 0.5, "weight": 0.45, ...},     macros de MakeHuman, de 0 a 1
     "dibujo": {"cabeza": 1.6, "ojos": [1.6, 1.6, 2], "boca": [0.8, 0.9, 0.6], "separa": 0.1, "nariz": 0.6},      el estilo
     "rasgos": {"nose/nose-scale-vert-decr": 0.6, ...},             objetivos de MakeHuman
     "ropa": ["female_casualsuit01"], "calzado": "shoes06", "pelo": "toigo_blunt_bob_with_bangs", "ceja": {"alto": 0.02}}

Las proporciones de dibujo son una deformación del espacio (la cabeza crece desde el cuello y cada ojo desde su centro), y se
aplica igual a la malla y a cada gesto: por eso los párpados siguen cerrando sobre unos ojos más grandes. La ropa, el pelo
y los ojos se ajustan después a la malla ya deformada, que es como MakeHuman los viste.
"""
import json
import re
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

import importlib
MP = next(m for m in (a.module for a in bpy.context.preferences.addons) if m.endswith(".mpfb"))
HumanService = importlib.import_module(MP + ".services.humanservice").HumanService
TargetService = importlib.import_module(MP + ".services.targetservice").TargetService

args = sys.argv[sys.argv.index("--") + 1:]
arg = lambda n, d=None: args[args.index(n) + 1] if n in args else d
FICHA = json.loads(Path(args[0]).read_text(encoding="utf-8"))
SALIDA, PIEZAS = Path(args[1]), Path(arg("--piezas"))


def coords(datos) -> np.ndarray:
    v = np.empty(len(datos) * 3); datos.foreach_get("co", v); return v.reshape(-1, 3)


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


# ---- 1. el cuerpo, con sus rasgos ya fundidos en la malla
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
macro = TargetService.get_default_macro_info_dict()
for k, v in FICHA.get("cuerpo", {}).items():
    if k == "race": macro["race"] = v
    else: macro[k] = v
h = HumanService.create_human(macro_detail_dict=macro, detailed_helpers=True, extra_vertex_groups=True)
bpy.context.view_layer.objects.active = h
for n, v in FICHA.get("rasgos", {}).items():
    ruta = TargetService.target_full_path(n.split("/")[-1])
    if not ruta: sys.exit(f"MakeHuman no tiene el rasgo {n}")
    TargetService.load_target(h, ruta, weight=min(v, 1.0))
    if v > 1:                                          # más allá de lo que da: se exagera
        kb = h.data.shape_keys.key_blocks[-1]; kb.slider_max = v; kb.value = v
TargetService.bake_targets(h)
P0 = coords(h.data.vertices)

# ---- 2. el dibujo: la cabeza y los ojos, más grandes
grupos = {g.index: g.name for g in h.vertex_groups}
def centro(nombre):
    i = h.vertex_groups[nombre].index
    return P0[[v.index for v in h.data.vertices if any(g.group == i for g in v.groups)]].mean(axis=0)
OJOS = [centro("joint-l-eye"), centro("joint-r-eye")]
CUELLO, NUCA = centro("joint-neck"), centro("joint-head")
D = FICHA.get("dibujo", {})


_delante = P0[(np.abs(P0[:, 0]) < 0.004) & (P0[:, 2] > NUCA[2] - 0.05) & (P0[:, 2] < OJOS[0][2] + 0.01)]
PUNTA = _delante[np.argmin(_delante[:, 1])]            # la punta de la nariz: lo que más sale por delante


_i = h.vertex_groups["lips"].index; LABIOS = P0[[v.index for v in h.data.vertices if any(g.group == _i for g in v.groups)]]
BOCA, MEDIA = (LABIOS.min(axis=0) + LABIOS.max(axis=0)) / 2, (LABIOS.max(axis=0) - LABIOS.min(axis=0)) / 2


def dibuja(p: np.ndarray) -> np.ndarray:
    lejos = np.linalg.norm(OJOS[0] - OJOS[1]) / 2; mueve = np.zeros_like(p)
    for e in OJOS:                                     # cada ojo, desde su centro: entero hasta el párpado, y se apaga por la mejilla
        d = p - e; r = np.linalg.norm(d * np.array([1.0, 0.8, 1.0]), axis=1)
        mueve += d * (np.array(D.get("ojos", [1, 1, 1])) - 1) * (1 - suave(0.4 * lejos, 1.55 * lejos, r))[:, None]      # [ancho, fondo, alto]
        mueve[:, 0] += np.sign(e[0]) * D.get("separa", 0) * lejos * (1 - suave(0.4 * lejos, 1.9 * lejos, r))
    n = PUNTA + np.array([0, 0.016, 0.006]); d = p - n    # la nariz, hacia su base: más corta, más estrecha y menos saliente
    w = np.exp(-((np.linalg.norm(d * np.array([1.0, 0.8, 0.75]), axis=1) / 0.021) ** 2)) * (1 - D.get("nariz", 1))
    b = p - BOCA; wb = 1 - suave(1.0, 2.1, np.linalg.norm(b / (MEDIA * np.array([1.0, 1.6, 1.5])), axis=1))      # la boca: [ancho, fondo, alto]
    q = p + mueve - d * w[:, None] + b * (np.array(D.get("boca", [1, 1, 1])) - 1) * wb[:, None]
    c = CUELLO + (NUCA - CUELLO) * 0.6                 # la cabeza, desde lo alto del cuello
    w = suave(CUELLO[2] + 0.1 * (NUCA[2] - CUELLO[2]), NUCA[2] + 0.02, q[:, 2])
    return c + (q - c) * (1 + (D.get("cabeza", 1) - 1) * w)[:, None]


# al agrandar el ojo, la piel de alrededor se aprieta en un anillo y hace cercos: ahí se alisa (cada punto, hacia la media de
# sus vecinos). Es una cuenta lineal con pesos fijos, así que vale igual para los gestos
def del_grupo(n):
    i = h.vertex_groups[n].index; return np.array([v.index for v in h.data.vertices if any(g.group == i for g in v.groups)])
ARI = np.empty(len(h.data.edges) * 2, int); h.data.edges.foreach_get("vertices", ARI); ARI = ARI.reshape(-1, 2)
VEC = np.maximum(1, np.bincount(ARI.ravel(), minlength=len(P0)))
_lejos = np.linalg.norm(OJOS[0] - OJOS[1]) / 2; _r = np.min([np.linalg.norm(P0 - e, axis=1) for e in OJOS], axis=0) / _lejos
ALISA = np.zeros(len(P0)); _piel = del_grupo("body"); ALISA[_piel] = 1
ALISA *= suave(0.5, 0.72, _r) * (1 - suave(1.9, 2.5, _r)) * (P0[:, 1] < OJOS[0][1] + 0.03); _l = P0[del_grupo("lips")]
ALISA *= suave(0.006, 0.016, np.linalg.norm(np.maximum(0, np.maximum(_l.min(axis=0) - P0, P0 - _l.max(axis=0))), axis=1))      # la boca, no
ALISA *= suave(0.008, 0.02, np.linalg.norm(P0 - PUNTA, axis=1))                                                              # ni la punta de la nariz
def alisa(p, veces=D.get("alisa", 14)):
    for _ in range(veces):
        m = np.stack([np.bincount(ARI[:, 0], p[ARI[:, 1], k], len(p)) + np.bincount(ARI[:, 1], p[ARI[:, 0], k], len(p)) for k in range(3)], 1) / VEC[:, None]
        p = p + (m - p) * (0.6 * ALISA)[:, None]
    return p
_dibuja = dibuja
P1 = alisa(_dibuja(P0))
h.data.vertices.foreach_set("co", P1.ravel())

# ---- 3. esqueleto con dedos, y lo que lleva puesto
rig = HumanService.add_builtin_rig(h, "game_engine")
def pieza(nombre, tipo):
    f = next((x for x in PIEZAS.rglob("*.mhclo") if x.parent.name == nombre), None)
    if not f: sys.exit(f"no está la pieza {nombre}")
    cab = f.read_text(encoding="utf-8", errors="replace")[:1500]
    if not re.search(r"license[: ]*cc-?0|released as CC0", cab, re.I): sys.exit(f"{nombre} no es CC0: no se usa")
    o = HumanService.add_mhclo_asset(str(f), h, asset_type=tipo, subdiv_levels=0, material_type="NONE" if tipo == "Eyes" else "MAKESKIN")
    o.name = tipo.lower() + ":" + nombre
    return o
puesto = [pieza("high-poly", "Eyes")]

# las cejas, propias: una cinta de trazo limpio sobre la frente, gruesa por dentro y afilada por fuera
def cejas(alto=0.021, largo=0.03, grueso=0.0042, arco=0.006):
    from mathutils.bvhtree import BVHTree
    arbol = BVHTree.FromPolygons([tuple(v) for v in P1], [tuple(f.vertices) for f in h.data.polygons if all(any(grupos.get(g.group) == "body" for g in h.data.vertices[i].groups) for i in f.vertices)])
    k = D.get("cabeza", 1); vs, fs = [], []; ojos = dibuja(np.array(OJOS)); C = FICHA.get("ceja", {})
    alto, largo, grueso, arco = (C.get(n, v) * k for n, v in (("alto", alto), ("largo", largo), ("grueso", grueso), ("arco", arco)))
    for e in ojos:
        s = np.sign(e[0]); b0 = len(vs); N = 16
        for i in range(N + 1):
            u = i / N; x = e[0] + s * (u - 0.44) * largo; z = e[2] + alto + arco * np.sin(min(1, u * 1.25) * np.pi * 0.62) - 0.35 * arco * u * u
            g = grueso * (0.62 + 0.5 * np.sin(min(1.0, u * 2.2 + 0.25) * np.pi / 2)) * (1 - u ** 2.6) + 0.0004
            for dz in (-1, -0.35, 0.35, 1):
                hit = arbol.ray_cast(Vector((x, e[1] - 0.3, z + dz * g)), Vector((0, 1, 0)))[0]
                y = hit.y if hit else e[1]; vs.append((x, y - 0.0006 - 0.0011 * k * (1 - dz * dz), z + dz * g))
        for i in range(N):
            for m in range(3): q = b0 + 4 * i + m; f = (q, q + 4, q + 5, q + 1); fs.append(f if s > 0 else f[::-1])
    me = bpy.data.meshes.new("cejas"); me.from_pydata(vs, [], fs); o = bpy.data.objects.new("eyebrows:trazo", me); bpy.context.collection.objects.link(o)
    o.vertex_groups.new(name="head").add(range(len(vs)), 1.0, "REPLACE"); o.parent = rig; o.modifiers.new("Armature", "ARMATURE").object = rig
    return o
puesto.append(cejas())
if FICHA.get("pelo"): puesto.append(pieza(FICHA["pelo"], "Hair"))
for n in FICHA.get("ropa", []): puesto.append(pieza(n, "Clothes"))
if FICHA.get("calzado"): puesto.append(pieza(FICHA["calzado"], "Clothes"))

# ---- 4. los gestos de cara y las formas de la boca, con la misma deformación
CARA_PUESTA = [o for o in puesto if o.name.startswith(("eyebrows", "eyelashes"))]      # siguen a la piel que tienen debajo
from mathutils.kdtree import KDTree
piel = sorted(v.index for v in h.data.vertices if any(grupos.get(g.group) == "body" for g in v.groups))
kd = KDTree(len(piel))
for i in piel: kd.insert(P1[i], i)
kd.balance()
agarre = {}
for o in CARA_PUESTA:
    vs = coords(o.data.vertices); ix = np.zeros((len(vs), 4), int); w = np.zeros((len(vs), 4))
    for j, c in enumerate(vs):
        for k, (_, i, d) in enumerate(kd.find_n(c, 4)): ix[j, k], w[j, k] = i, 1 / (d + 1e-4)
    agarre[o.name] = (vs, ix, w / w.sum(axis=1, keepdims=True)); o.shape_key_add(name="Basis", from_mix=False)
DELTAS = {}
for f in sorted([*PIEZAS.rglob("targets/faceunits/*.target"), *PIEZAS.rglob("targets/visemes/*.target")]):
    d = np.zeros_like(P0); hay = False
    for linea in f.read_text(encoding="utf-8", errors="replace").splitlines():
        t = linea.split()
        if len(t) == 4 and t[0].isdigit():             # los .target: decímetros, y hacia arriba; la malla: metros, z arriba
            d[int(t[0])] = (float(t[1]) * 0.1, -float(t[3]) * 0.1, float(t[2]) * 0.1); hay = True
    if not hay: continue
    if not h.data.shape_keys: h.shape_key_add(name="Basis", from_mix=False)
    kb = h.shape_key_add(name=f.stem, from_mix=False); kb.value = 0
    P = alisa(_dibuja(P0 + d)); kb.data.foreach_set("co", P.ravel())
    DELTAS[f.stem] = P - P1
    for o in CARA_PUESTA:
        vs, ix, w = agarre[o.name]; m = ((P - P1)[ix] * w[..., None]).sum(axis=1)
        if np.abs(m).max() > 1e-4:
            ko = o.shape_key_add(name=f.stem, from_mix=False); ko.value = 0; ko.data.foreach_set("co", (vs + m).ravel())

# ---- 4b. el color de la cara: labios (los de la malla base), mejillas y punta de la nariz, en los vértices
labios = np.zeros(len(P0)); labios[del_grupo("lips")] = 1
rubor = np.zeros(len(P0))
for n in ("cheekPuff",):
    m = np.linalg.norm(DELTAS[n], axis=1)
    for s in (-1, 1):
        lado = np.sign(P1[:, 0]) == s; c = P1[lado][np.argmax(m[lado])] + np.array([0, 0, 0.012 * D.get("cabeza", 1)])
        rubor = np.maximum(rubor, np.exp(-((np.linalg.norm(P1 - c, axis=1) / (0.022 * D.get("cabeza", 1))) ** 2)))
capa = h.data.color_attributes.new(name="Color", type="FLOAT_COLOR", domain="POINT")      # r: labios · g: rubor
capa.data.foreach_set("color", np.stack([labios, rubor, np.zeros(len(P0)), np.ones(len(P0))], axis=1).ravel())

# ---- 4c. los dientes y la lengua: los de la malla base, cada uno en su pieza y con sus gestos
def aparte(nombre, gs, f=lambda p: p):
    ix = np.unique(np.concatenate([del_grupo(g) for g in gs])); pos = {int(v): i for i, v in enumerate(ix)}
    fs = [[pos[v] for v in p.vertices] for p in h.data.polygons if all(v in pos for v in p.vertices)]
    me = bpy.data.meshes.new(nombre); me.from_pydata([tuple(v) for v in f(P1[ix])], [], fs); o = bpy.data.objects.new(nombre, me); bpy.context.collection.objects.link(o)
    o.shape_key_add(name="Basis", from_mix=False)
    for n, dl in DELTAS.items():
        if np.abs(dl[ix]).max() > 2e-4: ko = o.shape_key_add(name=n, from_mix=False); ko.value = 0; ko.data.foreach_set("co", f(P1[ix] + dl[ix]).ravel())
    print("APARTE", nombre, len(ix), len(fs), "jawOpen", np.abs(DELTAS["jawOpen"][ix]).max(axis=0).round(4))
    o.vertex_groups.new(name="head").add(range(len(ix)), 1.0, "REPLACE"); o.parent = rig; o.modifiers.new("Armature", "ARMATURE").object = rig; puesto.append(o)
aparte("dientes", ["helper-upper-teeth", "helper-lower-teeth"]); aparte("lengua", ["helper-tongue"])
# las pestañas, una raya limpia en el párpado de arriba: la tira de la malla base, recortada (más larga hacia fuera)
for l, e in zip("lr", dibuja(np.array(OJOS))):
    arriba = max((f"helper-{l}-eyelashes-{k}" for k in (1, 2)), key=lambda g: P1[del_grupo(g)][:, 2].mean()); r0 = np.linalg.norm(P1[del_grupo(arriba)] - e, axis=1).min()
    def corta(p, e=e, r0=r0):
        d = p - e; r = np.linalg.norm(d, axis=1, keepdims=True); fuera = np.clip(d[:, :1] * np.sign(e[0]) / r0, 0, 1)
        return e + d / r * (r0 + (r - r0) * (0.3 + 0.35 * fuera) + 0.0006)
    aparte(f"eyelashes:{l}", [arriba], corta)

# ---- 5. fuera lo que no se ve: las ayudas de MakeHuman y la piel tapada por la ropa
def vertices_de(o, nombres):
    ix = {g.index for g in o.vertex_groups if g.name in nombres}
    return {v.index for v in o.data.vertices if any(g.group in ix and g.weight > 0.5 for g in v.groups)}
tapados = [m.vertex_group for m in h.modifiers if m.type == "MASK" and m.invert_vertex_group]
fuera = vertices_de(h, tapados) | (set(range(len(P0))) - vertices_de(h, ["body"]))
for m in list(h.modifiers):
    if m.type == "MASK": h.modifiers.remove(m)
import bmesh
bm = bmesh.new(); bm.from_mesh(h.data); bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[bm.verts[i] for i in fuera], context="VERTS"); bm.to_mesh(h.data); bm.free()
h.name = "piel"
for o in [h, *puesto]:
    for m in list(o.modifiers):
        if m.type not in ("ARMATURE",): o.modifiers.remove(m)
    for p in o.data.polygons: p.use_smooth = True
    if o.name.startswith("clothes") and not o.data.shape_keys:      # la ropa, un pelo por fuera: la piel no asoma al moverse
        n = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("normal", n)
        o.data.vertices.foreach_set("co", (coords(o.data.vertices) + n.reshape(-1, 3) * 0.0035).ravel())
    for g in [g for g in o.vertex_groups if g.name not in rig.data.bones]: o.vertex_groups.remove(g)
    # los nombres dicen al motor qué material lleva cada una; las texturas, las suyas
    print("PIEZA", o.name, len(o.data.vertices), len(o.data.polygons), [m.name for m in o.data.materials], "grupos", len(o.vertex_groups))
    ps = coords(o.data.vertices); print("   caja", ps.min(axis=0).round(3), ps.max(axis=0).round(3))
print("GESTOS", len(h.data.shape_keys.key_blocks) - 1, "HUESOS", len(rig.data.bones), [b.name for b in rig.data.bones][:70])

# ---- 6. las texturas, a 1024 como mucho; y las camisetas de MakeHuman, sin su dibujo
def pixeles(im):
    a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); return a.reshape(im.size[1], im.size[0], 4)
usadas = {n.image for o in puesto for m in o.data.materials if m and m.use_nodes for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image}
for im in usadas:
    if im.name.startswith("female_casualsuit") and "diffuse" in im.name:
        # la camiseta, lisa: todo lo que no es azul en su parte de la textura (el dibujo, los ribetes y el fondo gris, que
        # asomaba por las costuras). Los píxeles van de abajo arriba
        a = pixeles(im); r, b = a[..., 0], a[..., 2]; f, c = np.indices(r.shape); f = 1 - f / r.shape[0]; c = c / r.shape[1]
        camiseta = (f < 0.432) | ((c > 0.725) & (f < 0.87)); azul = (b > 1.7 * r) & (b > 0.2)
        a[camiseta & ~azul, :3] = np.median(a[camiseta & azul][:, :3], axis=0); im.pixels.foreach_set(a.ravel())
    if max(im.size) > 1024: im.scale(*[max(1, s * 1024 // max(im.size)) for s in im.size])
    im.update(); im.pack()
rig["ojos"] = [[round(float(c), 5) for c in dibuja(e[None])[0]] for e in OJOS]      # en Blender: z arriba, mira a -y

bpy.ops.object.select_all(action="DESELECT")
for o in [rig, h, *puesto]: o.hide_set(False); o.select_set(True)
SALIDA.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(SALIDA), export_format="GLB", use_selection=True, export_apply=False, export_morph=True, export_morph_normal=False,
                          export_skins=True, export_animations=False, export_yup=True, export_image_format="WEBP", export_image_quality=85, export_extras=True, export_vertex_color="ACTIVE", export_all_vertex_colors=True,
                          export_try_sparse_sk=True, export_tangents=False)
print("GLB", SALIDA, round(SALIDA.stat().st_size / 1e6, 2), "MB")
