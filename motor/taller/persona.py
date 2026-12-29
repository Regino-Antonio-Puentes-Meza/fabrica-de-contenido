"""El taller de modelos, en Blender: una persona de dibujos 3D (estilo «3D detallado», prototipo G1), a un fichero .glb.

    blender -b --python motor/taller/persona.py -- <ficha.json> <salida.glb> --piezas <carpeta con lo bajado> [--blend <x.blend>]

Con `--blend` guarda además la escena de Blender (en cuadriláteros, sin exportar): de ahí parte `estudio/` (su ayuda, en estudio/LEEME.md).
El estudio lo llama de otras dos formas, que solo dejan el .blend: `--estudio`, el cuerpo entero (sin quitar la piel tapada) y con más rasgos en
Shape Keys (`estudio/rasgos.py`); y `--vestir a,b`, nada más que esas prendas ajustadas a ese cuerpo, partidas en arriba, abajo y calzado, con una
máscara de tinte en vez de pintadas, y con la piel que tapa cada una.

Parte de la malla base de MakeHuman (MPFB, extensión de Blender) y de sus paquetes CC0: sistema (ropa, ojos, cejas, pelo),
hair01, shoes01, faceunits01 (52 gestos de cara, los nombres de ARKit) y visemes02 (15 formas de boca). Solo se usan piezas
CC0: si su ficha dice otra cosa, se para. La ficha:

    {"cuerpo": {"gender": 0, "age": 0.5, "weight": 0.45, ...},     macros de MakeHuman, de 0 a 1
     "dibujo": {"cabeza": 1.6, "ojos": [1.6, 1.6, 2], "boca": [0.8, 0.9, 0.6], "separa": 0.1, "nariz": 0.6},      el estilo
     "rasgos": {"nose/nose-scale-vert-decr": 0.6, ...},             objetivos de MakeHuman
     "ropa": ["female_casualsuit01"], "calzado": "shoes06" (o "sandalias", las del taller), "pelo": "toigo_blunt_bob_with_bangs", "ceja": {"alto": 0.02},
     "colores": {"arriba": "#2f6fb5", "abajo": null, "calzado": null, "contraste": 0.3, "rayas": false},      null: el de la textura
     "pinta": {"piel": "#f2c3a4", "pelo": "#7a3a1c", "ojos": "#4f9a86", "altura": 1.68},     lo que el motor usa si el vídeo no dice otra cosa
     "gafas": "#2a2430", "bigote": true}

Las proporciones de dibujo son una deformación del espacio (la cabeza crece desde el cuello y cada ojo desde su centro), y se
aplica igual a la malla y a cada gesto: por eso los párpados siguen cerrando sobre unos ojos más grandes. La ropa, el pelo
y los ojos se ajustan después a la malla ya deformada, que es como MakeHuman los viste.
"""
import gzip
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
ESTUDIO, VESTIR = "--estudio" in args, [x for x in (arg("--vestir") or "").split(",") if x]
if VESTIR: FICHA = {**FICHA, "ropa": [x for x in VESTIR if x != "sandalias"], "calzado": "sandalias" if "sandalias" in VESTIR else None, "gafas": None, "bigote": False}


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
sys.path.insert(0, str(Path(__file__).resolve().parent / "estudio")); import rasgos as RG
MEDIDOS = RG.son_medidos(FICHA)                        # una cara de partida de las nuevas: sus deslizadores están medidos, y envejece de verdad
for n, v in (RG.con_anos(FICHA.get("rasgos", {}), FICHA["cuerpo"].get("age", 0.5)) if MEDIDOS else FICHA.get("rasgos", {})).items():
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
TAPA = {}                                              # de cada prenda, los grupos con la piel que tapa
def pieza(nombre, tipo):
    antes = {m.name for m in h.modifiers}
    f = next((x for x in PIEZAS.rglob("*.mhclo") if x.parent.name == nombre), None)
    if not f: sys.exit(f"no está la pieza {nombre}")
    cab = f.read_text(encoding="utf-8", errors="replace")[:1500]
    if not re.search(r"license[: ]*cc-?0|released as CC0", cab, re.I): sys.exit(f"{nombre} no es CC0: no se usa")
    o = HumanService.add_mhclo_asset(str(f), h, asset_type=tipo, subdiv_levels=0, material_type="NONE" if tipo == "Eyes" else "MAKESKIN")
    o.name = tipo.lower() + ":" + nombre; TAPA[o.name] = [m.vertex_group for m in h.modifiers if m.type == "MASK" and m.invert_vertex_group and m.name not in antes]
    return o
puesto = [] if VESTIR else [pieza("high-poly", "Eyes")]

# las cejas, propias: una cinta de trazo limpio sobre la frente, gruesa por dentro y afilada por fuera
def cejas(alto=0.021, largo=0.03, grueso=0.0042, arco=0.006, sube=0.0):      # sube: la punta de fuera, más alta que la de dentro; `dentro`, qué parte de la ceja queda del ojo hacia la nariz
    from mathutils.bvhtree import BVHTree
    arbol = BVHTree.FromPolygons([tuple(v) for v in P1], [tuple(f.vertices) for f in h.data.polygons if all(any(grupos.get(g.group) == "body" for g in h.data.vertices[i].groups) for i in f.vertices)])
    k = D.get("cabeza", 1); vs, fs = [], []; ojos = dibuja(np.array(OJOS)); C = FICHA.get("ceja", {}); dentro = C.get("dentro", 0.44)
    alto, largo, grueso, arco, sube = (C.get(n, v) * k for n, v in (("alto", alto), ("largo", largo), ("grueso", grueso), ("arco", arco), ("sube", sube)))
    for e in ojos:
        s = np.sign(e[0]); b0 = len(vs); N = 16
        for i in range(N + 1):
            u = i / N; x = e[0] + s * (u - dentro) * largo; z = e[2] + alto + arco * np.sin(min(1, u * 1.25) * np.pi * 0.62) - 0.35 * arco * u * u + sube * (u - 0.4)
            g = grueso * (0.62 + 0.5 * np.sin(min(1.0, u * 2.2 + 0.25) * np.pi / 2)) * (1 - u ** 2.6) * np.sqrt(min(1, 0.12 + 7 * u)) + 0.0004
            for dz in (-1, -0.35, 0.35, 1):
                hit = arbol.ray_cast(Vector((x, e[1] - 0.3, z + dz * g)), Vector((0, 1, 0)))[0]
                y = hit.y if hit else e[1]; vs.append((x, y - 0.0006 - 0.0011 * k * (1 - dz * dz), z + dz * g))
        for i in range(N):
            for m in range(3): q = b0 + 4 * i + m; f = (q, q + 4, q + 5, q + 1); fs.append(f if s > 0 else f[::-1])
    me = bpy.data.meshes.new("cejas"); me.from_pydata(vs, [], fs); o = bpy.data.objects.new("eyebrows:trazo", me); bpy.context.collection.objects.link(o)
    o.vertex_groups.new(name="head").add(range(len(vs)), 1.0, "REPLACE"); o.parent = rig; o.modifiers.new("Armature", "ARMATURE").object = rig
    return o
if not VESTIR: puesto.append(cejas())

# el bigote: dos trazos gruesos desde debajo de la nariz (se mueve con la cara, como las cejas)
def arbol_piel():
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons([tuple(v) for v in P1], [tuple(f.vertices) for f in h.data.polygons if all(any(grupos.get(g.group) == "body" for g in h.data.vertices[i].groups) for i in f.vertices)])
def malla(nombre, vs, fs, hueso="head"):
    me = bpy.data.meshes.new(nombre); me.from_pydata([tuple(v) for v in vs], [], fs); o = bpy.data.objects.new(nombre, me); bpy.context.collection.objects.link(o)
    if hueso: o.vertex_groups.new(name=hueso).add(range(len(vs)), 1.0, "REPLACE")
    o.parent = rig; o.modifiers.new("Armature", "ARMATURE").object = rig; return o
if FICHA.get("bigote"):
    arbol = arbol_piel(); k = D.get("cabeza", 1); lab = P1[del_grupo("lips")]; z0 = lab[:, 2].max() + 0.0075 * k; largo = (lab[:, 0].max() - lab[:, 0].min()) * 0.62; vs, fs = [], []
    for s in (-1, 1):
        b0 = len(vs); N = 14
        for i in range(N + 1):
            u = i / N; x = s * (0.0008 + u * largo); z = z0 + 0.0035 * k * np.sin(min(1, u * 1.7) * np.pi) - 0.016 * k * u ** 2.2; g = 0.0052 * k * (1 - u ** 3) * (0.7 + 0.5 * np.sin(min(1, u * 2) * np.pi / 2)) + 0.0004
            for dz in (-1, -0.5, 0, 0.5, 1):
                hit = arbol.ray_cast(Vector((x, -1, z + dz * g)), Vector((0, 1, 0)))[0]; vs.append((x, (hit.y if hit else lab[:, 1].min()) - 0.0008 - 0.0042 * k * (1 - dz * dz) * (1 - 0.6 * u), z + dz * g))
        for i in range(N):
            for m in range(4): q = b0 + 5 * i + m; f = (q, q + 5, q + 6, q + 1); fs.append(f if s > 0 else f[::-1])
    puesto.append(malla("eyebrows:bigote", vs, fs))

# las gafas: dos aros delante de los ojos, el puente y las patillas
def tubo(pts, r, cierra=False, L=8):
    pts = [np.array(p, float) for p in pts]; n = len(pts); vs, fs = [], []
    for i, p in enumerate(pts):
        a, b = (pts[i - 1], pts[(i + 1) % n]) if cierra else (pts[max(0, i - 1)], pts[min(n - 1, i + 1)])
        t = (b - a) / np.linalg.norm(b - a); u = np.cross(t, [0, 1, 0] if abs(t[1]) < 0.9 else [1, 0, 0]); u /= np.linalg.norm(u); v = np.cross(t, u)
        vs += [p + r * (np.cos(c) * u + np.sin(c) * v) for c in np.linspace(0, 2 * np.pi, L, endpoint=False)]
    for i in range(n if cierra else n - 1):
        for j in range(L): a, b = i * L + j, i * L + (j + 1) % L; c = ((i + 1) % n) * L; fs.append((a, b, c + (j + 1) % L, c + j))
    return vs, fs
if FICHA.get("gafas"):
    k = D.get("cabeza", 1); vs, fs = [], []; ojos = dibuja(np.array(OJOS)); pes = P1[del_grupo("helper-l-eyelashes-1")]; R = 1.12 * (pes[:, 0].max() - pes[:, 0].min()) / 2 + 0.004; cara = P1[del_grupo("body")]
    def mete(par): b = len(vs); vs.extend(par[0]); fs.extend([tuple(i + b for i in f) for f in par[1]])
    cen = []
    for e in ojos:
        c = np.array([(P1[del_grupo("helper-l-eyelashes-1")][:, 0].mean()) * np.sign(e[0]), 0, e[2]]); cerca = cara[(np.linalg.norm(cara[:, [0, 2]] - c[[0, 2]], axis=1) < R * 1.05) & (cara[:, 1] < e[1])]; c[1] = np.percentile(cerca[:, 1], 3) - 0.005 * k; cen.append(c)
        mete(tubo([c + R * np.array([np.cos(a) * 1.06, 0, np.sin(a) * 0.96]) + np.array([0, 0.012 * k * max(0, np.cos(a) * np.sign(e[0])) ** 2, 0]) for a in np.linspace(0, 2 * np.pi, 36, endpoint=False)], 0.0016 * k, True))
        s = np.sign(e[0]); x0 = c[0] + s * R * 1.06; lado = cara[(np.abs(cara[:, 2] - e[2]) < 0.012 * k) & (cara[:, 1] < e[1] + 0.045 * k)]; ancho = np.abs(lado[:, 0]).max() + 0.002
        mete(tubo([(x0, c[1] + 0.012 * k, e[2] + 0.004), (s * max(abs(x0), ancho * 0.9), c[1] + 0.024 * k, e[2] + 0.004), (s * ancho, e[1] + 0.03 * k, e[2] + 0.003), (s * ancho, e[1] + 0.075 * k, e[2] - 0.004)], 0.0013 * k))
    a, b = sorted(cen, key=lambda c: c[0]); medio = cara[(np.abs(cara[:, 0]) < 0.006 * k) & (np.abs(cara[:, 2] - a[2] - 0.008) < 0.008 * k)][:, 1].min(); mete(tubo([(a[0] + R * 1.04, a[1], a[2] + 0.006), ((a[0] + b[0]) / 2, min(a[1], medio) - 0.003 * k, a[2] + 0.011), (b[0] - R * 1.04, b[1], b[2] + 0.006)], 0.0015 * k))
    puesto.append(malla("gafas:aros", vs, fs))

# las sandalias: una suela con la forma del pie y tres tiras (dos por el empeine y la del talón), con los pesos de la piel que tocan
def sandalias():
    arbol = arbol_piel(); vs, fs, mat = [], [], []; pp = P1[del_grupo("body")]; zs = pp[:, 2].min(); ob = []
    for s in (-1, 1):
        pie = pp[(np.sign(pp[:, 0]) == s) & (pp[:, 2] < zs + 0.03)]; y0, y1 = pie[:, 1].min(), pie[:, 1].max(); N = 26; izq, der = [], []
        for i in range(N + 1):
            u = 0.5 - 0.5 * np.cos(np.pi * i / N); y = y0 + (y1 - y0) * u; f = pie[np.abs(pie[:, 1] - y) < 0.012]; izq.append((f[:, 0].min() - 0.005, y)); der.append((f[:, 0].max() + 0.005, y))
        izq, der = np.array(izq), np.array(der)
        for q in (izq, der):
            for _ in range(3): q[1:-1, 0] = (q[:-2, 0] + 2 * q[1:-1, 0] + q[2:, 0]) / 4
        izq[0, 1] -= 0.004; der[0, 1] -= 0.004; izq[-1, 1] += 0.004; der[-1, 1] += 0.004
        for q, r in ((izq, der), (der, izq)): m = (izq[[0, -1]] + der[[0, -1]]) / 2
        borde = np.concatenate([izq, der[::-1]]); c = borde.mean(axis=0); b0 = len(vs); M = len(borde)
        for z, g in ((zs + 0.003, 0.97), (zs + 0.001, 1.0), (zs - 0.014, 1.0), (zs - 0.016, 0.96)): vs += [(*(c + (p - c) * g), z) for p in borde]
        vs += [(c[0], c[1], zs + 0.003), (c[0], c[1], zs - 0.016)]
        for k in range(3):
            for i in range(M): j = (i + 1) % M; fs.append((b0 + k * M + i, b0 + k * M + j, b0 + (k + 1) * M + j, b0 + (k + 1) * M + i)); mat.append(0)
        for i in range(M): j = (i + 1) % M; fs.append((b0 + i, b0 + 4 * M, b0 + j)); mat.append(0); fs.append((b0 + 3 * M + i, b0 + 3 * M + j, b0 + 4 * M + 1)); mat.append(0)
        def tira(u0, u1, w, alto=None):                       # una cinta que rodea el empeine por fuera, de lado a lado de la suela
            b = len(vs); K = 18; filas = 4
            for i in range(K + 1):
                a = np.pi * i / K; dentro = np.array([np.interp(u0, np.linspace(0, 1, len(izq)), (izq[:, 0] + der[:, 0]) / 2), 0]); 
                for j in range(filas):
                    y = y0 + (y1 - y0) * u0 + (j / (filas - 1) - 0.5) * w; cx = np.interp(y, izq[:, 1], (izq[:, 0] + der[:, 0]) / 2); d = Vector((np.cos(a), 0, max(0.0, np.sin(a)))); o = Vector((cx, y, zs + 0.012)); lejos = o + d * 0.2
                    hit = arbol.ray_cast(lejos, -d, 0.2)[0]; r = hit if hit else o + d * 0.03; e = 0.0035 if 0 < j < filas - 1 else 0.001; vs.append(tuple(r + d * e))
            for i in range(K):
                for j in range(filas - 1): q = b + i * filas + j; fs.append((q, q + 1, q + filas + 1, q + filas)); mat.append(1)
        tira(0.27, 0, 0.026); tira(0.52, 0, 0.022)
        b = len(vs); K = 20; ct = np.array([np.interp(0.8, np.linspace(0, 1, len(izq)), (izq[:, 0] + der[:, 0]) / 2), y0 + (y1 - y0) * 0.72])      # la del talón: por detrás, a media altura
        for i in range(K + 1):
            a = -0.15 + (np.pi + 0.3) * i / K; d = Vector((np.cos(a), np.sin(a), 0))
            for j in range(3):
                z = zs + 0.036 + 0.007 * (j - 1) + 0.008 * abs(np.cos(a)); o = Vector((ct[0], ct[1], z)); hit = arbol.ray_cast(o + d * 0.2, -d, 0.2)[0]; vs.append(tuple((hit if hit else o + d * 0.03) + d * (0.003 if j == 1 else 0.001)))
        for i in range(K):
            for j in range(2): q = b + i * 3 + j; fs.append((q, q + 3, q + 4, q + 1)); mat.append(1)
    o = malla("sandalias:par", vs, fs, None); from mathutils.kdtree import KDTree
    ix = del_grupo("body"); ix = ix[P1[ix][:, 2] < zs + 0.14]; kd = KDTree(len(ix)); [kd.insert(P1[i], int(i)) for i in ix]; kd.balance()
    huesos = {g.index: g.name for g in h.vertex_groups if g.name in rig.data.bones}; gs = {}
    for v, c in enumerate(vs):
        suma = {}
        for _, i, d in kd.find_n(c, 4):
            for g in h.data.vertices[i].groups:
                if g.group in huesos: suma[huesos[g.group]] = suma.get(huesos[g.group], 0) + g.weight / (d + 1e-3)
        t = sum(suma.values())
        for n, w in suma.items(): (gs.get(n) or gs.setdefault(n, o.vertex_groups.new(name=n))).add([v], w / t, "REPLACE")
    col = FICHA.get("colores", {}).get("calzado") or "#8a5a34"; capa = o.data.color_attributes.new(name="Color", type="FLOAT_COLOR", domain="CORNER")
    rgb = lambda x: [((int(x[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]; A, B = rgb("#b98a5c"), rgb(col); print("SANDALIAS", len(vs), len(fs))
    capa.data.foreach_set("color", np.array([[*(B if mat[f.index] else A), 1] for f in o.data.polygons for _ in f.vertices], float).ravel()); return o
if FICHA.get("calzado") == "sandalias": puesto.append(sandalias())
if FICHA.get("pelo"): puesto.append(pieza(FICHA["pelo"], "Hair"))
for n in FICHA.get("ropa", []): puesto.append(pieza(n, "Clothes"))
if FICHA.get("calzado") not in (None, "sandalias"): puesto.append(pieza(FICHA["calzado"], "Clothes"))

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
def objetivo(f):                                       # lo que mueve un .target cada punto de la malla
    d = np.zeros_like(P0)
    for linea in (gzip.decompress(f.read_bytes()).decode("utf-8", "replace") if f.suffix == ".gz" else f.read_text(encoding="utf-8", errors="replace")).splitlines():
        t = linea.split()
        if len(t) == 4 and t[0].isdigit(): d[int(t[0])] = (float(t[1]) * 0.1, -float(t[3]) * 0.1, float(t[2]) * 0.1)      # los .target: decímetros, y hacia arriba; la malla: metros, z arriba
    return d
def llave(nombre, P, siguen=CARA_PUESTA):              # una Shape Key en la piel, y en lo que va pegado a ella
    if not h.data.shape_keys: h.shape_key_add(name="Basis", from_mix=False)
    kb = h.shape_key_add(name=nombre, from_mix=False); kb.value = 0; kb.data.foreach_set("co", P.ravel()); DELTAS[nombre] = P - P1
    for o in siguen:
        vs, ix, w = agarre[o.name]; m = ((P - P1)[ix] * w[..., None]).sum(axis=1)
        if np.abs(m).max() > 1e-4:
            ko = o.shape_key_add(name=nombre, from_mix=False); ko.value = 0; ko.data.foreach_set("co", (vs + m).ravel())
for f in [] if VESTIR else sorted([*PIEZAS.rglob("targets/faceunits/*.target"), *PIEZAS.rglob("targets/visemes/*.target")]):
    d = objetivo(f)
    if d.any(): llave(f.stem, alisa(_dibuja(P0 + d)))
if ESTUDIO:                                            # quién es: rasgos de MakeHuman como Shape Keys, con la misma deformación; alrededor del ojo no mueven nada (el globo es otra pieza)
    _o = dibuja(np.array(OJOS)); _l = np.linalg.norm(_o[0] - _o[1]) / 2; _e = np.min([np.linalg.norm(P1 - e, axis=1) for e in _o], axis=0) / _l; _w, _n = suave(0.62, 1.7, _e)[:, None], suave(0.5, 0.95, _e)[:, None]      # la nariz de las medidas, hasta más cerca del ojo: si no, el puente no se ensancha
    for n in RG.de_malla(MEDIDOS): llave("rasgo_" + n, P1 + (alisa(_dibuja(P0 + sum(v * objetivo(Path(TargetService.target_full_path(q.split("/")[-1]))) for q, v in RG.objetivos(n, MEDIDOS)))) - P1) * (_n if MEDIDOS and n.startswith("nariz") else _w))

# ---- 4b. el color de la cara: labios (los de la malla base), mejillas y punta de la nariz, en los vértices
labios = np.zeros(len(P0)); labios[del_grupo("lips")] = 1
rubor = np.zeros(len(P0))
for e in dibuja(np.array(OJOS)):                       # el colorete: por fuera y por debajo del ojo
    k = D.get("cabeza", 1); c = e + np.array([np.sign(e[0]) * 0.008 * k, 0, -0.03 * k]); d = P1 - c
    rubor = np.maximum(rubor, np.exp(-((np.linalg.norm(d[:, [0, 2]] * [0.85, 1.15], axis=1) / (0.015 * k)) ** 2)) * (P1[:, 1] < e[1] + 0.02))
capa = h.data.color_attributes.new(name="Color", type="FLOAT_COLOR", domain="POINT")      # r: labios · g: rubor
capa.data.foreach_set("color", np.stack([labios, rubor, np.zeros(len(P0)), np.ones(len(P0))], axis=1).ravel())
if ESTUDIO:                                            # dónde está la oreja: lo que mueve el rasgo que la sube entera. El pelo la rodea (pelo.py)
    _q = np.linalg.norm(sum(objetivo(Path(TargetService.target_full_path(f"{l}-ear-trans-up"))) for l in "lr"), axis=1); h.data.attributes.new("oreja", "FLOAT", "POINT").data.foreach_set("value", (_q / _q.max()).astype(np.float32))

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
if not VESTIR: aparte("dientes", ["helper-upper-teeth", "helper-lower-teeth"]); aparte("lengua", ["helper-tongue"])
# las pestañas, una raya limpia en el párpado de arriba: la tira de la malla base, recortada (más larga hacia fuera)
for l, e in zip("" if VESTIR else "lr", dibuja(np.array(OJOS))):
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
fuera = (set() if ESTUDIO or VESTIR else vertices_de(h, tapados)) | (set(range(len(P0))) - vertices_de(h, ["body"])); TAPA = {n: vertices_de(h, g) for n, g in TAPA.items()}
for m in list(h.modifiers):
    if m.type == "MASK": h.modifiers.remove(m)
# cómo le da la luz a la piel: las normales, de una copia alisada (los pliegues de las comisuras, la nariz y el cuello se veían
# como manchas de sombra); la forma no cambia. En las personas mayores, menos: sus arrugas sí se ven
def normales(p):
    t = [(f.vertices[0], f.vertices[i], f.vertices[i + 1]) for f in h.data.polygons for i in range(1, len(f.vertices) - 1)]; t = np.array(t); n = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]); r = np.zeros_like(p)
    for k in range(3): np.add.at(r, t[:, k], n)
    return r / np.maximum(1e-12, np.linalg.norm(r, axis=1, keepdims=True))
_pies = np.zeros(len(P1), bool); _pies[del_grupo("body")] = True; _q = P1.copy(); _a = ARI[_pies[ARI[:, 0]] & _pies[ARI[:, 1]]]; _v = np.maximum(1, np.bincount(_a.ravel(), minlength=len(P1)))
for _ in range(10): _q += 0.6 * (np.stack([np.bincount(_a[:, 0], _q[_a[:, 1], k], len(_q)) + np.bincount(_a[:, 1], _q[_a[:, 0], k], len(_q)) for k in range(3)], 1) / _v[:, None] - _q) * (np.bincount(_a.ravel(), minlength=len(P1)) > 2)[:, None]
_w = (D.get("luzSuave", 0.85) * suave(CUELLO[2] - 0.03, CUELLO[2] + 0.01, P1[:, 2]))[:, None]; NORMALES = normales(P1) * (1 - _w) + normales(_q) * _w
import bmesh
bm = bmesh.new(); bm.from_mesh(h.data); bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[bm.verts[i] for i in fuera], context="VERTS"); bm.to_mesh(h.data); bm.free()
h.name = "piel"; _queda = np.array([i for i in range(len(P0)) if i not in fuera])
for o in [h, *puesto]:
    for m in list(o.modifiers):
        if m.type not in ("ARMATURE",): o.modifiers.remove(m)
    for p in o.data.polygons: p.use_smooth = True
    if o.name.startswith("clothes") and not o.data.shape_keys:      # la ropa, más fina y un pelo por fuera: la piel no asoma al moverse
        if not re.search("shoes|boots|flats|booties", o.name) and len(o.data.vertices) < 9000:
            bpy.context.view_layer.objects.active = o; m = o.modifiers.new("fina", "SUBSURF"); m.levels = 1; bpy.ops.object.modifier_move_to_index(modifier="fina", index=0); bpy.ops.object.modifier_apply(modifier="fina")
        n = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("normal", n)
        o.data.vertices.foreach_set("co", (coords(o.data.vertices) + n.reshape(-1, 3) * 0.0045).ravel())
    for g in [g for g in o.vertex_groups if g.name not in rig.data.bones]: o.vertex_groups.remove(g)
    # los nombres dicen al motor qué material lleva cada una; las texturas, las suyas
    print("PIEZA", o.name, len(o.data.vertices), len(o.data.polygons), [m.name for m in o.data.materials], "grupos", len(o.vertex_groups))
    ps = coords(o.data.vertices); print("   caja", ps.min(axis=0).round(3), ps.max(axis=0).round(3))
h.data.normals_split_custom_set_from_vertices([tuple(v / np.linalg.norm(v)) for v in NORMALES[_queda]])
print("GESTOS", len(DELTAS), "HUESOS", len(rig.data.bones), [b.name for b in rig.data.bones][:70])

# ---- 6. las texturas, a 1024 como mucho. La ropa, de un color por prenda (con sus arrugas, suavizadas: sin manchas, dibujos ni
# logotipos); el pelo, en gris: el motor le pone el color. Los píxeles van de abajo arriba, como las UV
def pixeles(im):
    a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); return a.reshape(im.size[1], im.size[0], 4)
def imagenes(o): return [(n.image, m) for m in o.data.materials if m and m.use_nodes for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image]
def trozos(o):                                         # cada prenda de la malla: el número de su trozo, por vértice
    e = np.empty(len(o.data.edges) * 2, int); o.data.edges.foreach_get("vertices", e); e = e.reshape(-1, 2); t = np.arange(len(o.data.vertices))
    while True:
        n = t.copy(); m = np.minimum(t[e[:, 0]], t[e[:, 1]]); np.minimum.at(n, e[:, 0], m); np.minimum.at(n, e[:, 1], m); n = n[n]
        if (n == t).all(): return t
        t = n
def tapa(o, caras, alto, ancho):                       # qué píxeles de la textura usan estas caras (y 3 alrededor)
    m = np.zeros((alto, ancho), bool); uv = np.empty(len(o.data.loops) * 2); o.data.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2) * [ancho, alto]
    for f in caras:
        q = uv[f.loop_start:f.loop_start + f.loop_total]
        for i in range(1, len(q) - 1):
            t = q[[0, i, i + 1]]; x0, y0 = np.maximum(0, np.floor(t.min(axis=0))).astype(int); x1, y1 = np.ceil(t.max(axis=0)).astype(int) + 1; x1, y1 = min(x1, ancho), min(y1, alto)
            if x1 <= x0 or y1 <= y0: continue
            Y, X = np.mgrid[y0:y1, x0:x1]; X = X + 0.5; Y = Y + 0.5; d = (t[1, 1] - t[2, 1]) * (t[0, 0] - t[2, 0]) + (t[2, 0] - t[1, 0]) * (t[0, 1] - t[2, 1])
            if abs(d) < 1e-9: continue
            a = ((t[1, 1] - t[2, 1]) * (X - t[2, 0]) + (t[2, 0] - t[1, 0]) * (Y - t[2, 1])) / d; b = ((t[2, 1] - t[0, 1]) * (X - t[2, 0]) + (t[0, 0] - t[2, 0]) * (Y - t[2, 1])) / d; m[y0:y1, x0:x1] |= (a > -0.02) & (b > -0.02) & (a + b < 1.02)
    for _ in range(3): n = m.copy(); n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]; m = n
    return m
LUZ = np.array([0.3, 0.59, 0.11]); COL = FICHA.get("colores", {}); hexa = lambda x: np.array([int(x[i:i + 2], 16) / 255 for i in (1, 3, 5)])
def difumina(l, m, r):                                 # la media de alrededor (2 r + 1 píxeles), solo con los de la prenda
    v, w = np.where(m, l, 0).astype(float), m.astype(float)
    for _ in range(2):
        for e in (0, 1):
            for q in (0, 1):
                x = v if q == 0 else w; c = np.cumsum(np.pad(x, [(r + 1, r) if k == e else (0, 0) for k in (0, 1)], mode="edge"), axis=e); n = x.shape[e]
                y = (np.take(c, np.arange(2 * r + 1, n + 2 * r + 1), axis=e) - np.take(c, np.arange(n), axis=e)) / (2 * r + 1)
                if q == 0: v = y
                else: w = y
    return v / np.maximum(w, 1e-4)
def pinta(a, m, color, c, liso=False):                 # los píxeles `m`, de `color`, con sus claros y oscuros a `c`; `liso`, sin dibujos
    l = a[..., :3] @ LUZ; l = (difumina(l, m, 26 * a.shape[0] // 1024) if liso else l)[m]; a[m, :3] = np.clip(hexa(color) * np.clip(1 + c * (l / max(0.02, np.mean(l)) - 1), 0.5, 1.35)[:, None], 0, 1)
CADERA = rig.data.bones["thigh_l"].head_local.z; usadas, parejas = set(), {}
# ---- 6b. solo las prendas (`--vestir`): cada una partida en sus partes. El color no se pinta: `tinte` dice, por píxel, cuánto aclara u oscurece la
# tela (rojo, la mitad), dónde va el color de la prenda (verde) y dónde el segundo (azul: la camisa de debajo). `tapa`, la piel que no se ve
def prendas_sueltas(o):
    if o.name.startswith("sandalias"): o["pieza"] = "calzado|sandalias"; o["tapa"] = [-1]; o.name = "calzado sandalias"; return [o]      # hechas aquí, con su color por cara: no tienen textura que teñir
    from mathutils.bvhtree import BVHTree
    nombre = o.name.split(":")[1]; T = trozos(o); co = coords(o.data.vertices); caras = [list(f.vertices) for f in o.data.polygons]; tam = np.bincount(T, minlength=len(T)); parte = np.empty(len(T), object); segundo = np.zeros(len(T), bool)
    if re.search("shoes|boots|flats|booties", nombre): parte[:] = "calzado"
    else:
        for t in np.unique(T): q = T == t; parte[q] = "entero" if co[q, 2].min() < CADERA * 0.6 and co[q, 2].max() > CADERA * 1.22 else "arriba" if co[q, 2].mean() > CADERA + 0.02 else "abajo"
        if (parte == "entero").any(): parte[:] = "entero"
        for p in set(parte): mayor = max(np.unique(T[parte == p]), key=lambda t: tam[t]); segundo |= (parte == p) & (T != mayor) & (tam[T] > (250 if p == "arriba" else 700))
    im = next(im for im, _ in imagenes(o) if im.colorspace_settings.name != "Non-Color" and "normal" not in im.name.lower())
    for x, _ in imagenes(o):
        if max(x.size) > 1024: x.scale(*[max(1, s * 1024 // max(x.size)) for s in x.size])
        x.pack()
    a = pixeles(im); l = a[..., :3] @ LUZ; F, G, B = np.full(l.shape, 0.5), np.zeros(l.shape), np.zeros(l.shape);
    for p in sorted(set(parte)):
        for es2 in (False, True):
            cs = [f for f in o.data.polygons if parte[f.vertices[0]] == p and segundo[f.vertices[0]] == es2]
            if not cs: continue
            m = np.ones(l.shape, bool) if p == "calzado" else tapa(o, cs, *l.shape); q = l
            if "elegantsuit" in nombre and p == "arriba" and nombre.startswith("male"):      # americana, camisa y corbata son una sola malla: lo claro es la camisa, y la corbata se queda como está
                cl = difumina(np.where(l > 0.35, 1.0, 0.0), np.ones(l.shape, bool), 7) > 0.10; B[m & (l > 0.42)] = 1; F[m & cl] = np.clip(l[m & cl] / 0.8, 0.5, 1.2) / 2; m = m & ~cl
            c = 0.8 if p == "calzado" else 0.6 if p == "abajo" else 0.3; me = max(0.02, float(l[m].mean())); q = difumina(l, m, 26 * l.shape[0] // 1024) if p == "arriba" else l; F[m] = np.clip(1 + c * (q[m] / me - 1), 0.5, 1.35) / 2; (B if es2 else G)[m] = 1
    ti = bpy.data.images.new("tinte " + nombre, l.shape[1], l.shape[0], alpha=False); ti.colorspace_settings.name = "Non-Color"; ti.pixels.foreach_set(np.stack([F, G, B, np.ones(l.shape)], -1).astype(np.float32).ravel()); ti.pack()
    ix = {int(v): i for i, v in enumerate(_queda)}; dele = np.array(sorted(v for v in TAPA["clothes:" + nombre] if v in ix), int); hechas = []
    for p in sorted(set(parte)):                       # cada parte, en su objeto; y de la piel que tapaba el conjunto, la que tiene esta parte por fuera
        x = o.copy(); x.data = o.data.copy(); bpy.context.collection.objects.link(x); x.name = f"{p} {nombre}"; bm = bmesh.new(); bm.from_mesh(x.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[v for v in bm.verts if parte[v.index] != p], context="VERTS"); bm.to_mesh(x.data); bm.free()
        A = BVHTree.FromPolygons([tuple(v) for v in co], [f for f in caras if parte[f[0]] == p]); ta = [ix[int(v)] for v in dele if A.ray_cast(Vector(P1[v] - NORMALES[v] / np.linalg.norm(NORMALES[v]) * 0.004), Vector(NORMALES[v]).normalized(), 0.12)[0] is not None] if (parte != p).any() else [ix[int(v)] for v in dele]
        c = x.data.color_attributes.get("Color") or x.data.color_attributes.new(name="Color", type="FLOAT_COLOR", domain="POINT"); c.data.foreach_set("color", np.tile([float(p in ("arriba", "entero")), float(p == "abajo"), 0, 1], (len(x.data.vertices), 1)).ravel()); x["pieza"] = f"{p}|{nombre}"; x["tinte"] = ti.name; x["tapa"] = ta or [-1]; hechas.append(x); print("PRENDA", x["pieza"], len(x.data.vertices), "tapa", len(ta), "de", len(dele))
    bpy.data.objects.remove(o); return hechas
if VESTIR:
    for o in [x for o in puesto for x in prendas_sueltas(o)]:
        if o.get("tinte"): bpy.data.images[o["tinte"]].use_fake_user = True
    bpy.data.objects.remove(h); Path(arg("--blend")).parent.mkdir(parents=True, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(Path(arg("--blend")).resolve()), compress=True); sys.exit(0)
for o in puesto:
    ims = imagenes(o)
    for im, _ in ims:
        if im in usadas: continue
        usadas.add(im)
        if max(im.size) > 1024: im.scale(*[max(1, s * 1024 // max(im.size)) for s in im.size])
        color = im.colorspace_settings.name != "Non-Color" and "normal" not in im.name.lower()
        if color and o.name.startswith("hair"):
            a = pixeles(im); m = a[..., 3] > 0.3; l = a[..., :3] @ LUZ; r = np.clip(0.72 + 0.72 * 0.85 * (l / max(0.02, np.percentile(l[m], 60)) - 1), 0.2, 1); a[..., :3] = r[..., None]; im.pixels.foreach_set(a.ravel())
        elif color and o.name.startswith("clothes"):
            a = pixeles(im); zapato = re.search("shoes|boots|flats|booties", o.name)
            if zapato and COL.get("calzado"): pinta(a, np.ones(a.shape[:2], bool), COL["calzado"], 0.8)
            elif not zapato:
                T = trozos(o); z = coords(o.data.vertices)[:, 2]; parte = np.zeros((len(T), 4)); parte[:, 3] = 1
                for t in np.unique(T):
                    q = T == t; donde = "arriba" if z[q].mean() > CADERA + 0.02 else "abajo" if z[q].max() > CADERA * 0.6 else "pies"; print("   prenda", o.name, int(q.sum()), donde, z[q].min().round(2), z[q].max().round(2))
                    if donde == "pies": continue
                    parte[q, 0 if donde == "arriba" else 1] = 1
                    if COL.get(donde): pinta(a, tapa(o, [f for f in o.data.polygons if T[f.vertices[0]] == t], *a.shape[:2]), COL[donde], COL.get("contraste", 0.3) if donde == "arriba" else COL.get("contrasteAbajo", 0.6), donde == "arriba" and not COL.get("rayas"))
                c = o.data.color_attributes.new(name="Color", type="FLOAT_COLOR", domain="POINT"); c.data.foreach_set("color", parte.ravel())
            im.pixels.foreach_set(a.ravel())
        im.update(); im.pack()
rig["pinta"] = json.dumps({**FICHA.get("pinta", {}), **{k: v for k, v in COL.items() if k in ("arriba", "abajo") and v}, **({"gafas": FICHA["gafas"]} if FICHA.get("gafas") else {})})
rig["ojos"] = [[round(float(c), 5) for c in dibuja(e[None])[0]] for e in OJOS]      # en Blender: z arriba, mira a -y
if arg("--blend"): Path(arg("--blend")).parent.mkdir(parents=True, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(Path(arg("--blend")).resolve()), compress=True)
if ESTUDIO: sys.exit(0)

bpy.ops.object.select_all(action="DESELECT")
for o in [rig, h, *puesto]: o.hide_set(False); o.select_set(True)
SALIDA.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(SALIDA), export_format="GLB", use_selection=True, export_apply=False, export_morph=True, export_morph_normal=False,
                          export_skins=True, export_animations=False, export_yup=True, export_image_format="WEBP", export_image_quality=85, export_extras=True, export_vertex_color="ACTIVE", export_all_vertex_colors=True,
                          export_try_sparse_sk=True, export_tangents=False)
print("GLB", SALIDA, round(SALIDA.stat().st_size / 1e6, 2), "MB")
