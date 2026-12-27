"""El taller de modelos, en Blender: un animal de dibujos 3D (estilo «3D detallado», prototipo G1), a un fichero .glb.

    blender -b --python motor/taller/animal.py -- <ficha.json> <salida.glb>

Se modela aquí, sin nada de fuera: el cuerpo es una suma de bolas (metaballs) fundidas en una sola piel lisa, con sus patas,
cola, hocico y orejas; los colores van en los vértices (la mancha, el pecho, las patas); el esqueleto es sencillo (tronco,
cuello, cabeza, mandíbula, orejas, cola y dos huesos por pata) y los gestos de cara son tres: `parpadeo` (en tres tramos), `boca` y `sonrisa`.
Aparte, si la ficha los pide: `orejas` en punta y `bigotes` (el gato), `alas`, `plumas` de la cola, `pico` y `patas` finas (el pájaro).
Todo sale de la ficha: medidas en metros, con el animal mirando a -y (en el motor, a +z).
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
F = json.loads(Path(args[0]).read_text(encoding="utf-8")); SALIDA = Path(args[1])
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
V = lambda *a: np.array(a, float)
suave = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def bolas(lista, res=F.get("fino", 0.009)):
    """Funde bolas [(centro, radio)] en una malla lisa. Cada tramo entre dos puntos se rellena con bolas seguidas."""
    mb = bpy.data.metaballs.new("m"); mb.resolution = res; mb.threshold = 0.35; o = bpy.data.objects.new("m", mb); bpy.context.collection.objects.link(o)
    for c, r in lista:
        e = mb.elements.new(); e.co = c; e.radius = r * 1.62; e.stiffness = 2.2
    bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o); return me
def tramo(a, b, ra, rb):
    a, b = V(*a), V(*b); n = max(2, int(np.linalg.norm(b - a) / (0.5 * min(ra, rb))) + 1)
    return [(a + (b - a) * t, ra + (rb - ra) * t) for t in np.linspace(0, 1, n)]

# ---- 1. el cuerpo
H = {k: V(*v) for k, v in F["huesos"].items()}
L = []
for a, b, ra, rb in F["tramos"]:
    for s in ((1, -1) if a.endswith("*") else (0,)):
        P = lambda n: H[n.rstrip("*")] * (V(s, 1, 1) if s else 1)
        L += tramo(P(a), P(b), ra, rb)
me = bolas(L); o = bpy.data.objects.new("cuerpo", me); bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active = o
m = o.modifiers.new("s", "SMOOTH"); m.factor = 0.5; m.iterations = 6
d = o.modifiers.new("d", "DECIMATE"); d.ratio = min(1, F.get("caras", 14000) / max(1, len(me.polygons) * 2)); bpy.context.view_layer.update()
nueva = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = nueva
X = np.empty(len(nueva.vertices) * 3); nueva.vertices.foreach_get("co", X); X = X.reshape(-1, 3)
print("CUERPO", len(X), "vértices", X.min(0).round(3), X.max(0).round(3))

# ---- 2. los colores, en los vértices
lin = lambda h: V(*[(lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5)])
C = np.tile(lin(F["color"]), (len(X), 1))
for z in F["manchas"]:
    c = V(*z["en"]); e = V(*z["radio"]); q = X.copy()
    if z.get("espejo"): q[:, 0] = np.abs(q[:, 0])
    w = 1 - suave(0.8, 1.15, np.linalg.norm((q - c) / e, axis=1)); C = C * (1 - w[:, None]) + lin(z["color"]) * w[:, None]
ca = nueva.color_attributes.new("Color", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", np.hstack([C, np.ones((len(X), 1))]).ravel())

# ---- 3. el esqueleto y los pesos (cada vértice, de los huesos que tiene más cerca)
arm = bpy.data.objects.new("rig", bpy.data.armatures.new("rig")); bpy.context.collection.objects.link(arm); bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT"); segs = {}
def hueso(n, a, b, padre):
    e = arm.data.edit_bones.new(n); e.head, e.tail = Vector(a), Vector(b); segs[n] = (V(*a), V(*b))
    if padre: e.parent = arm.data.edit_bones[padre]
for n, a, b, padre in F["esqueleto"]:
    if n.endswith("*"):
        for s, l in ((1, "l"), (-1, "r")): hueso(f"{n[:-1]}_{l}", H[a] * V(s, 1, 1), H[b] * V(s, 1, 1), padre and (padre[:-1] + "_" + l if padre.endswith("*") else padre))
    else: hueso(n, H[a], H[b], padre)
bpy.ops.object.mode_set(mode="OBJECT")
D = np.stack([np.linalg.norm(X - (a + np.clip(((X - a) @ (b - a)) / max(1e-9, (b - a) @ (b - a)), 0, 1)[:, None] * (b - a)), axis=1) / F.get("gordo", {}).get(n.split("_")[0], 0.05) for n, (a, b) in segs.items()], 1)
lado = np.array([0 if n[-2:] not in ("_l", "_r") else (1 if n.endswith("_l") else -1) for n in segs]); D[(lado[None] * X[:, :1]) < -0.004] = 1e3
W = 1 / (D + 0.08) ** 7; W[W < W.max(1, keepdims=True) * 0.04] = 0; W /= W.sum(1, keepdims=True)
for i, n in enumerate(segs):
    g = o.vertex_groups.new(name=n)
    for v in np.nonzero(W[:, i] > 0.01)[0]: g.add([int(v)], float(W[v, i]), "REPLACE")

# ---- 4. los gestos: la boca se abre (baja la mandíbula) y sonríe
o.shape_key_add(name="Basis", from_mix=False)
def gesto(ob, n, Y): k = ob.shape_key_add(name=n, from_mix=False); k.value = 0; k.data.foreach_set("co", Y.ravel())
piezas = [o]
def pieza(n, vs, fs, hu, color):
    mm = bpy.data.meshes.new(n); mm.from_pydata([tuple(v) for v in vs], [], fs); q = bpy.data.objects.new(n, mm); bpy.context.collection.objects.link(q)
    q.vertex_groups.new(name=hu).add(range(len(vs)), 1.0, "REPLACE"); piezas.append(q)
    a = mm.color_attributes.new("Color", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.tile(np.append(lin(color), 1), len(vs))); return q
def esfera(c, r, nu=22, nv=14):
    vs = [c + V(np.sin(v) * np.cos(u), np.sin(v) * np.sin(u), np.cos(v)) * r for v in np.linspace(0, np.pi, nv) for u in np.linspace(0, 2 * np.pi, nu, endpoint=False)]
    return vs, [(i * nu + j, (i + 1) * nu + j, (i + 1) * nu + (j + 1) % nu, i * nu + (j + 1) % nu) for i in range(nv - 1) for j in range(nu)]
from mathutils.bvhtree import BVHTree
arbol = BVHTree.FromPolygons([tuple(v) for v in X], [tuple(p.vertices) for p in nueva.polygons])
ojo = F["ojo"]; _h = arbol.ray_cast(Vector((ojo["en"][0], -5, ojo["en"][2])), Vector((0, 1, 0)))[0]
ojo["en"][1] = _h.y + ojo["radio"] * ojo.get("hundido", 0.35)      # el globo asoma de la piel, no se entierra
def tinta(q, cs): q.data.color_attributes[0].data.foreach_set("color", np.hstack([cs, np.ones((len(cs), 1))]).ravel())
def tubo(pts, rs, nl=8):                               # un tubo por unos puntos, con su grueso en cada uno
    pts = [V(*p) for p in pts]; vs, fs = [], []
    for i, c in enumerate(pts):
        t = pts[min(i + 1, len(pts) - 1)] - pts[max(0, i - 1)]; t = t / np.linalg.norm(t); u = np.cross(t, V(0, 0, 1) if abs(t[2]) < 0.9 else V(1, 0, 0)); u /= np.linalg.norm(u); w = np.cross(t, u)
        vs += [c + rs[i] * (np.cos(a) * u + np.sin(a) * w) for a in np.linspace(0, 2 * np.pi, nl, endpoint=False)]
    fs = [(i * nl + j, i * nl + (j + 1) % nl, (i + 1) * nl + (j + 1) % nl, (i + 1) * nl + j) for i in range(len(pts) - 1) for j in range(nl)] + [tuple(range(nl))[::-1], tuple(range(len(vs) - nl, len(vs)))]
    return vs, fs
def junta(ps):
    vs, fs = [], []
    for v, f in ps: b = len(vs); vs += list(v); fs += [tuple(i + b for i in q) for q in f]
    return vs, fs
def lamina(borde0, borde1, n, m, grueso):              # una hoja con cuerpo entre dos bordes (funciones de u en 0..1): alas y plumas
    vs, us, fs = [], [], []
    for lado in (1, -1):
        for i in range(n + 1):
            for j in range(m + 1):
                u, k = i / n, j / m; a, b = V(*borde0(u)), V(*borde1(u)); e = grueso * (1 - u ** 3) * np.sin(np.pi * min(1, k * 0.9 + 0.1)) ** 0.7 * (1 - 0.6 * k); vs.append(a + (b - a) * k + V(0, 0, lado * e)); us.append((u, k))
    N = (n + 1) * (m + 1)
    for i in range(n):
        for j in range(m): q = i * (m + 1) + j; f = (q, q + m + 1, q + m + 2, q + 1); fs.append(f); fs.append(tuple(x + N for x in f[::-1]))
    return np.array(vs), np.array(us), fs
if "orejas" in F:                                      # en punta: un cono aplastado, con el hueco de dentro rosa
    O = F["orejas"]
    for s, l in ((1, "l"), (-1, "r")):
        a, b = H["oreja0"] * V(s, 1, 1), H["oreja2"] * V(s, 1, 1); vs, fs, cs, nl, nh = [], [], [], 20, 9
        for i in range(nh + 1):
            u = i / nh; r = (1 - u ** 1.35) * 1.0 + 0.03; c = a + (b - a) * u
            for j in range(nl):
                w = 2 * np.pi * j / nl; d = max(0, -np.sin(w)); hueco = d ** 2 * O["fondo"] * 1.5 * (1 - u) * (1 if u > 0.05 else 0.5); vs.append(c + V(np.cos(w) * O["ancho"] * r, np.sin(w) * O["fondo"] * r + hueco, 0)); dentro = d > 0.55 and 0.04 < u < 0.85; cs.append(lin(O["dentro"] if dentro else O["color"]))
        fs = [(i * nl + j, i * nl + (j + 1) % nl, (i + 1) * nl + (j + 1) % nl, (i + 1) * nl + j) for i in range(nh) for j in range(nl)] + [tuple(range(nh * nl, nh * nl + nl))]
        tinta(pieza(f"oreja{s}", vs, fs, f"oreja_{l}", O["color"]), np.array(cs))
if "bigotes" in F:
    W0 = F["bigotes"]; ps = []
    for s in (1, -1):
        for k in (-1, 0, 1):
            x = W0["en"][0]; z = W0["en"][2] + k * 0.006; h0 = arbol.ray_cast(Vector((s * x, -5, z)), Vector((0, 1, 0)))[0]; c = V(s * x, h0.y if h0 else W0["en"][1], z)
            ps.append(tubo([c, c + V(s * 0.4, 0.1, 0.08 * k + 0.05) * W0["largo"], c + V(s, 0.45, 0.25 * k - 0.05) * W0["largo"]], [0.0009, 0.0007, 0.0002], 5))
    pieza("bigotes", *junta(ps), "cabeza", W0["color"])
if "alas" in F:                                        # abiertas en cruz: el motor las pliega
    A = F["alas"]
    for s, l in ((1, "l"), (-1, "r")):
        a, b, c = (H[n] * V(s, 1, 1) for n in ("ala0", "ala1", "ala2")); largo = abs(c[0] - a[0])
        eje = lambda u: a + (c - a) * u + V(0, -0.012 * np.sin(np.pi * u), 0)
        atras = lambda u: eje(u) + V(0, A["cuerda"] * (1 - 0.45 * u ** 2.2) * (1 if u < 0.8 else np.sqrt(max(0.02, 1 - ((u - 0.8) / 0.2) ** 2))) + 0.007 * abs(np.sin(u * np.pi * A["plumas"])), 0)
        vs, us, fs = lamina(eje, atras, 44, 9, 0.006); fs = fs if s > 0 else [f[::-1] for f in fs]; q = pieza(f"ala{s}", vs, fs, f"ala_{l}", A["color"]); q.vertex_groups.clear()
        k = us[:, 1] + 0.25 * us[:, 0] ** 2; cs = np.where((k > 0.86)[:, None], lin(A["puntas"]), np.where((k > 0.5)[:, None], lin(A["medio"]), lin(A["color"]))); tinta(q, cs)
        w2 = suave(0.3, 0.52, us[:, 0]); g1, g2 = q.vertex_groups.new(name=f"ala_{l}"), q.vertex_groups.new(name=f"ala2_{l}")
        for i, w in enumerate(w2): g1.add([i], float(1 - w), "REPLACE"); g2.add([i], float(w), "REPLACE")
if "plumas" in F:                                      # la cola: un abanico
    P = F["plumas"]; ps, cs = [], []
    a, b = H["cola0"], H["cola1"]; e0 = lambda u: a + (b - a) * u + V(-P["ancho"] * (0.3 + 0.7 * u) * (1 - 0.25 * u ** 6), 0, 0); e1 = lambda u: a + (b - a) * u + V(P["ancho"] * (0.3 + 0.7 * u) * (1 - 0.25 * u ** 6), 0, 0)
    vs, us, fs = lamina(e0, e1, 14, 12, 0.005); vs[:, 1] += 0.01 * us[:, 0] ** 3 * np.abs(np.sin(us[:, 1] * np.pi * 3.0)) - 0.008 * us[:, 0]
    tinta(pieza("cola", vs, fs, "cola", P["color"]), np.where((us[:, 0] > 0.8)[:, None], lin(P["puntas"]), lin(P["color"])))
if "patas" in F:                                       # finas: caña y cuatro dedos
    Z = F["patas"]
    for s, l in ((1, "l"), (-1, "r")):
        J = [H[n] * V(s, 1, 1) for n in ("anca", "rodilla", "tobillo")]
        pieza(f"pata0{s}", *tubo([J[0], (J[0] + J[1]) / 2, J[1]], [Z["radio"] * 2.4, Z["radio"] * 1.8, Z["radio"] * 1.05]), f"muslo_{l}", Z["color"]); pieza(f"pata1{s}", *tubo([J[1], J[2]], [Z["radio"], Z["radio"]]), f"pierna_{l}", Z["color"])
        t = J[2]; ps = [tubo([t, t + V(np.sin(a) * d * 0.5, -np.cos(a) * d * 0.5, -t[2] + Z["radio"] * 1.5), t + V(np.sin(a) * d, -np.cos(a) * d, -t[2] + Z["radio"] * 0.8)], [Z["radio"], Z["radio"] * 0.9, Z["radio"] * 0.4]) for a, d in ((-0.5, Z["dedo"]), (0, Z["dedo"] * 1.1), (0.5, Z["dedo"]), (np.pi, Z["dedo"] * 0.75))]
        pieza(f"pata2{s}", *junta(ps), f"pie_{l}", Z["color"])
if "pico" in F:                                        # dos mitades; la de abajo se abre con el gesto `boca`
    K = F["pico"]; c = V(*K["en"])
    for n, abajo in (("pico", 0), ("pico2", 1)):
        vs, nl, nh = [], 14, 8
        for i in range(nh + 1):
            u = i / nh; r = np.sqrt(max(0.0, 1 - u)) * (1 - 0.35 * u) + 0.02
            for j in range(nl): w = 2 * np.pi * j / nl; zz = np.sin(w) * (K["alto"] * (0.55 if abajo else 1)); zz = min(0, zz) if abajo else max(0, zz); vs.append(c + V(np.cos(w) * K["ancho"] * r, -K["largo"] * u * (0.86 if abajo else 1), zz * r - (0 if abajo else 0.25 * K["alto"] * u ** 2)))
        fs = [(i * nl + j, i * nl + (j + 1) % nl, (i + 1) * nl + (j + 1) % nl, (i + 1) * nl + j) for i in range(nh) for j in range(nl)] + [tuple(range(nh * nl, nh * nl + nl))]
        q = pieza(n, vs, fs, "cabeza", K["color"] if not abajo else K["color2"]); q.shape_key_add(name="Basis", from_mix=False); vs = np.array(vs); d = vs - c; a = 0.55 if abajo else -0.12
        gesto(q, "boca", np.stack([d[:, 0], d[:, 1] * np.cos(a) - d[:, 2] * np.sin(a), d[:, 1] * np.sin(a) + d[:, 2] * np.cos(a)], 1) + c)
if "nariz" in F: pieza("nariz", *esfera(V(*F["nariz"]["en"]), V(*F["nariz"]["radio"])), "cabeza", F["nariz"]["color"])
for s in (1, -1):
    c = V(*ojo["en"]) * V(s, 1, 1); pieza(f"ojo{s}", *esfera(c, V(1, 1, 1) * ojo["radio"]), "cabeza", "#ffffff")
    # los párpados: media cáscara del color de la piel, que baja al parpadear
    vs, fs = esfera(V(0, 0, 0), V(1, 1, 1) * ojo["radio"] * 1.07); vs = np.array(vs); keep = {i for i, v in enumerate(vs) if v[2] > -0.002}
    ix = {v: i for i, v in enumerate(sorted(keep))}; vs = vs[sorted(keep)]; fs = [tuple(ix[i] for i in f) for f in fs if all(i in keep for i in f)]
    def gira(a): return np.stack([vs[:, 0], vs[:, 1] * np.cos(a) - vs[:, 2] * np.sin(a), vs[:, 1] * np.sin(a) + vs[:, 2] * np.cos(a)], 1) + c
    q = pieza(f"parpado{s}", gira(-ojo.get("abierto", 0.75)), fs, "cabeza", ojo["parpado"]); q.shape_key_add(name="Basis", from_mix=False)
    a0 = -ojo.get("abierto", 0.75)      # el cierre, en tres tramos: de un tirón, la mezcla en línea recta metía el párpado dentro del ojo
    for i, n in ((1, "parpadeo1"), (2, "parpadeo2"), (3, "parpadeo")): gesto(q, n, gira(a0 + (0.62 - a0) * i / 3))
if "boca" in F:      # la raya de la boca, la lengua: cintas pegadas al hocico
    B = F["boca"]
    def pega(x, z, fuera=0.0012):
        h = arbol.ray_cast(Vector((x, -5, z)), Vector((0, 1, 0)))[0]; return V(x, (h.y if h else B["en"][1]) - fuera, z)
    def raya(sube, g=B["grueso"]):
        vs = []
        for u in np.linspace(-1, 1, 33):
            x = u * B["ancho"]; z = B["en"][2] - B["cae"] * (1 - (1 - 2 * abs(u)) ** 2) * (abs(u) < 1) * 0.9 + sube * u * u * B["ancho"]
            k = g * (1 - 0.7 * u ** 4)
            vs += [pega(x, z - k), pega(x, z + k)]
        return np.array(vs)
    q = pieza("raya", raya(0), [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(32)], "cabeza", F["boca"].get("color") or F["nariz"]["color"]); q.shape_key_add(name="Basis", from_mix=False); gesto(q, "sonrisa", raya(0.75))
    c = V(*B["en"]) + V(0, 0, -B["cae"]); r = V(B["ancho"] * 0.72, B["ancho"] * 0.6, B["ancho"] * 0.95)
    for n, k, col, dy in (("boca", 1.0, "#5a1e28", 0), ("lengua", 0.72, "#ee7f8a", -0.004)):
        vs, fs = esfera(V(0, 0, 0), V(1, 1, 1)); vs = np.array(vs); base = pega(c[0], c[2], 0)
        q = pieza(n, vs * 1e-4 + base + V(0, 0.01, 0), fs, "cabeza", col); q.shape_key_add(name="Basis", from_mix=False); gesto(q, "boca", vs * r * k + base + V(0, r[1] * 0.3 + dy * 1.6, -r[2] * (0.62 + 0.9 * (1 - k))))
for q in piezas:
    q.parent = arm; q.modifiers.new("Armature", "ARMATURE").object = arm
    for p in q.data.polygons: p.use_smooth = True
if "presa" in F: arm["presa"] = [float(x) for x in F["presa"]]      # dónde lleva lo que coge con la boca o el pico
arm["alto"] = F["alto"]
if "iris" in ojo: arm["iris"] = ojo["iris"]
arm["ojos"] = [[ojo["en"][0], ojo["en"][1], ojo["en"][2]], [-ojo["en"][0], ojo["en"][1], ojo["en"][2]]]
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=str(SALIDA), export_format="GLB", use_selection=True, export_morph=True, export_morph_normal=False, export_skins=True, export_animations=False, export_yup=True,
                          export_extras=True, export_vertex_color="ACTIVE", export_all_vertex_colors=True, export_try_sparse_sk=True)
print("GLB", SALIDA, round(SALIDA.stat().st_size / 1e6, 2), "MB", [b.name for b in arm.data.bones])
