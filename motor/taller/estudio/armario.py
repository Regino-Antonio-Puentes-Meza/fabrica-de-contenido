"""El armario de un cuerpo: el pelo y las prendas que alguien ha pedido alguna vez para él. Lo que falta se añade a su .blend y ahí se queda,
oculto; quién lleva qué lo dice la capa (`capa.py`). Las claves de cada pieza salen de `variacion.piezas`.

    blender -b <cuerpo.blend> --python motor/taller/estudio/armario.py -- --percha <base.blend> [--sueltas <prendas.blend>] <clave> <clave>…

- `arriba|x`, `abajo|x`, `entero|x`, `calzado|x`: prendas CC0, ya ajustadas a este cuerpo por `persona.py --vestir` (en `--sueltas`).
- `cosido|vestido|largo=0.5|…`: cosidas aquí (prendas.py) sobre la percha, que es el cuerpo con sus huesos de antes de Rigify.
- `pelo|peinado|corte|lados=0.2|gorra|sobre …` (con `gorra`, solo lo que asoma por debajo de ella), `gorra`, `reloj|L`, `tira|x` y `tira|x|polo` (con su cuello), `gafas`, `bigote` (estas dos ya
  vienen en el cuerpo).
- `barba|forma|largo|sobre …` y `bigote|forma|largo`: con volumen (barba.py).
- `par§abajo§encima`: qué trozo del pantalón no se ve con esa prenda puesta.

Cada prenda dice qué piel tapa: un modificador Mask en la piel por prenda, que se enciende cuando se lleva."""
import json
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import barba as BA      # noqa: E402
import capa as CP      # noqa: E402
import cara as C      # noqa: E402
import esqueleto as S      # noqa: E402
import estados      # noqa: E402
import materiales as MT      # noqa: E402
import pelo as PE      # noqa: E402
import prendas      # noqa: E402
from comun import arbol, coords, corto, mete      # noqa: E402


def tapa(o, nombre, ix):
    """Un Mask en `o` que esconde esos vértices; apagado, y antes de la subdivisión."""
    ix = [int(i) for i in ix if i >= 0]
    if not ix: return
    g = o.vertex_groups.new(name=nombre); g.add(ix, 1.0, "REPLACE"); m = o.modifiers.new(nombre, "MASK"); m.vertex_group = nombre; m.invert_vertex_group = True; m.show_viewport = m.show_render = False; s = next((i for i, x in enumerate(o.modifiers) if x.type in ("SUBSURF", "SOLIDIFY")), None)
    if s is not None: o.modifiers.move(len(o.modifiers) - 1, s)


def trae(ruta, vale):
    """Los objetos de otro .blend que cumplan `vale`, copiados a este."""
    with bpy.data.libraries.load(str(ruta), link=False) as (hay, t): t.objects = [n for n in hay.objects if vale(n)]; t.images = [n for n in hay.images if n.startswith("tinte ") and n not in bpy.data.images]      # los tintes van sueltos: ningún material los usa aún
    return [o for o in t.objects if o]


def debajo(abajo, encima):
    """Los vértices de una prenda (`abajo`: la de dentro) que la de encima ya tapa. Con botas altas, el pantalón va por dentro; bajo una falda larga, lo mismo; y la
    camiseta, metida en la falda."""
    p = coords(abajo.data.vertices); q = encima["pieza"]
    if q.startswith("abajo") and abajo["pieza"].startswith("arriba"): return np.nonzero(p[:, 2] < coords(encima.data.vertices)[:, 2].max() - 0.012)[0]
    if q.startswith("calzado"): return np.nonzero(p[:, 2] < coords(encima.data.vertices)[:, 2].max() - 0.035)[0]
    if q.startswith("cosido"): return np.nonzero(p[:, 2] > encima["bajo"] + 0.05)[0]
    N = np.empty(len(p) * 3); abajo.data.vertices.foreach_get("normal", N); N = N.reshape(-1, 3); A = arbol(encima); r = []; hueco = 0.015 if abajo["pieza"].startswith("calzado") else 0.006      # la caña y el calcetín pueden salirse más de la pernera
    for i in np.nonzero(p[:, 2] > coords(encima.data.vertices)[:, 2].min() - 0.02)[0]:      # por fuera de él hay tela, y 2,5 cm más abajo también: no es el borde
        n = Vector(N[i]); n.z *= 0.3; n.normalize(); a = Vector(p[i]) - n * hueco
        if A.ray_cast(a, n, 0.10)[0] is not None and A.ray_cast(a - Vector((0, 0, 0.025)), n, 0.10)[0] is not None: r.append(i)
    return np.array(r, int)


def corta(o, z, k):
    """Un pantalón, cortado a la altura `z` de las perneras, con su dobladillo hacia dentro."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_inner=True); uv = bm.loops.layers.uv.active; borde = [e for e in bm.edges if e.is_boundary and all(abs(v.co.z - z) < 1e-4 for v in e.verts)]
    llave = lambda v: tuple(round(x, 5) for x in v.co); de = {llave(v): v.link_loops[0][uv].uv.copy() for e in borde for v in e.verts}; medio = {s: np.mean([v.co[:2] for e in borde for v in e.verts if (v.co.x > 0) == s], axis=0) for s in (True, False)}; g = bmesh.ops.extrude_edge_only(bm, edges=borde)["geom"]
    for f in (x for x in g if isinstance(x, bmesh.types.BMFace)):
        f.smooth = True
        for l in f.loops: l[uv].uv = de[llave(l.vert)]      # el dobladillo, del color de su borde
    for v in (x for x in g if isinstance(x, bmesh.types.BMVert)): d = Vector((*(medio[v.co.x > 0] - np.array(v.co[:2])), 0)); v.co += d.normalized() * 0.007 * k + Vector((0, 0, 0.014 * k))
    bm.to_mesh(o.data); bm.free()


def franja(o, B):
    """A qué altura va cada punto, en metros, para las rayas: la del cuerpo; en la manga, lo que lleva de brazo desde el hombro."""
    p = coords(o.data.vertices); brazo = {g.index: "l" if ".L" in g.name else "r" for g in o.vertex_groups if g.name.startswith(("DEF-upper_arm", "DEF-forearm"))}; w = np.zeros((len(p), 2))
    for i, v in enumerate(o.data.vertices):
        for g in v.groups:
            if g.group in brazo: w[i, "lr".index(brazo[g.group])] += g.weight
    f = p[:, 2] * (1 - np.clip(w.sum(axis=1), 0, 1))
    for e, l in enumerate("lr"): a, b = (np.array(B[n + l][0]) for n in ("upperarm_", "hand_")); f += np.clip(w[:, e], 0, 1) * (a[2] - (p - a) @ (b - a) / np.linalg.norm(b - a))
    (o.data.attributes.get("franja") or o.data.attributes.new("franja", "FLOAT", "POINT")).data.foreach_set("value", f.astype(np.float32))


def haz(claves, percha, sueltas=None):
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE" and "alto" in o); piel = bpy.data.objects["piel"]; geo = bpy.data.collections["Malla"]; B = {n: tuple(Vector(v) for v in q) for n, q in json.loads(rig["huesos"]).items()}; cara = C.Cara(rig, piel, rig["escala"]); piezas = {o["pieza"]: o for o in geo.objects if o.get("pieza")}; nuevas = []; Ws = {}
    for o in geo.objects: o.hide_viewport = True      # mientras se cose no hace falta deformar nada
    def entra(o, clave, ix=()):
        for c in list(o.users_collection): c.objects.unlink(o)
        geo.objects.link(o); o["pieza"] = clave; piezas[clave] = o; nuevas.append(o); tapa(piel, "Tapa " + corto(clave), ix); return o
    def a_rigify(o):                                       # de los huesos de persona.py a los de Rigify
        S.pesos(o, B); o.parent = rig; o.matrix_parent_inverse.identity()
        for m in o.modifiers:
            if m.type == "ARMATURE": m.object = rig
    # 1. las prendas CC0
    if sueltas:
        for o in trae(sueltas, lambda n: n.split(" ")[0] in ("arriba", "abajo", "entero", "calzado")):
            if o["pieza"] in piezas: continue
            q = o["pieza"]; ms = [m.copy() for m in o.data.materials]; o.data.materials.clear(); [o.data.materials.append(m) for m in ms]; entra(o, q, o["tapa"]); a_rigify(o); del o["tapa"]; o.name = q.replace("|", " ")
            if not o.data.materials: o.data.materials.append(MT.de_vertices(o.name))      # las sandalias
            MT.ropa(o); [setattr(m, "name", o.name) for m in ms]
    for c in claves:                                       # un pantalón corto es uno largo, cortado
        if c in piezas or not c.endswith("+corto"): continue
        l = piezas[c[:-6]]; z = B["calf_l"][0].z + 0.05 * rig["escala"]; o = l.copy(); o.data = l.data.copy(); o.animation_data_clear(); [o.modifiers.remove(m) for m in list(o.modifiers) if m.name.startswith("Par ")]; corta(o, z, rig["escala"]); g = piel.vertex_groups["Tapa " + corto(c[:-6])].index; q = coords(piel.data.vertices)
        entra(o, c, [v.index for v in piel.data.vertices if q[v.index, 2] > z + 0.02 and any(x.group == g for x in v.groups)]); o.name = c.replace("|", " ")
    # 2. lo que se cose aquí, sobre la percha
    cos = [c for c in claves if c not in piezas and c.split("|")[0] in ("cosido", "reloj", "gorra")]
    if cos:
        per = trae(percha, lambda n: True); rp = next(o for o in per if o.type == "ARMATURE"); pp = next(o for o in per if o.name.startswith("piel")); [mete(o, geo) for o in (rp, pp)]; bpy.context.view_layer.update()
        for c in cos:
            if c.startswith("reloj"): o = entra(prendas.reloj(rp, pp, geo, c[-1].lower(), [MT.liso("Correa", "#b9bec4", 0.35, 0.8), MT.liso("Caja", "#d5d8dc", 0.18, 1.0), MT.liso("Esfera", "#27506b", 0.12)]), c); a_rigify(o); continue
            if c == "gorra": m = MT.liso("Gorra", "#22304c", 0.88); n = MT.nodos(m.node_tree); m.node_tree.links.new(MT.parametro(n, "color_gorra", "#22304c"), m.node_tree.nodes["Principled BSDF"].inputs["Base Color"]); o = entra(prendas.gorra(rp, pp, geo, cara, m), c); a_rigify(o); continue
            _, que, *v = c.split("|"); v = dict(x.split("=") for x in v); tela = v.pop("tela", "raso"); q = {k: x if k == "cierre" else float(x) for k, x in v.items()}; m1, m2 = MT.raso(que.capitalize(), "#b3121d", mate=tela == "lana"), MT.raso(que.capitalize() + " cierre", "#6b4a34", "color_segundo", mate=tela == "lana"); o, ix = prendas.vestido(rp, pp, geo, [m1, m2], **q); entra(o, c, ix); a_rigify(o); o.name = que
            if q.get("cierre") == "lazo": MT.frunces(m1, o["nudo"])
        for o in per: bpy.data.objects.remove(o)
    for c in claves:
        if c in piezas or not c.startswith("tira|"): continue
        def tela(nombre, cual):                            # del color que se pida o, si no, del de la prenda
            m = MT.liso(nombre, "#8a8a8a", 0.88); t = m.node_tree; n = MT.nodos(t); t.links.new(MT.parametro(n, cual, MT.parametro(n, "color_tela", "#8a8a8a")), t.nodes["Principled BSDF"].inputs["Base Color"]); return m
        polo = c.endswith("|polo"); entra(prendas.botonadura(B["neck_01"][0], piezas["arriba|" + c.split("|")[1]], geo, tela("Tira", "color_tira"), MT.liso("Boton", "#e4e1da", 0.3) if polo else MT.liso("Boton", "#cfccd2", 0.25, 0.6), polo=(piel, rig["escala"], tela("Ribete", "color_segundo")) if polo else None), c)
    # 3. el pelo, que cae por fuera de la ropa que haya debajo
    for c in claves:
        if c in piezas or not c.startswith("pelo|"): continue
        q, _, sobre = c.partition("|sobre "); _, est, *v = q.split("|"); o = PE.cabello(piel, cara, est, geo, bpy.data.materials["Pelo"], ropa=[piezas[sobre]] if sobre else [], gorra="gorra" in v, **{"lados" if x.startswith("lados=") else "corte": float(x.split("=")[-1]) for x in v if x != "gorra"}); entra(o, c); o.name = "Pelo " + est
    for c in claves:
        if c in piezas or not c.startswith(("barba|", "bigote|")): continue
        CP.en_rig(rig); q, _, sobre = c.partition("|sobre "); que, forma, t = q.split("|"); o = getattr(BA, que)(piel, cara, forma, float(t), geo, bpy.data.materials["Pelo"], ropa=[piezas[sobre]] if sobre else []); entra(o, c); o.name = f"{que.capitalize()} {forma}"
    # 4. lo que un pantalón deja de enseñar con cada prenda encima
    for c in claves:
        if not c.startswith("par§"): continue
        _, a, e = c.split("§"); a = piezas[a]; n = "Par " + corto(e)
        if n not in a.modifiers: tapa(a, n, debajo(a, piezas[e]))
    for o in nuevas:
        if o["pieza"].startswith(("arriba", "entero", "cosido")): franja(o, B)
    estados.en_personaje(rig, nuevas, rig["alto"], [tuple(rig.data.bones["ORG-hand." + l].tail_local) for l in "LR"]); [CP.ata(o, rig) for o in nuevas]
    for o in geo.objects:
        if o.get("pieza"): o.hide_viewport = o.hide_render = True
        else: o.hide_viewport = False
    print("ARMARIO", len(piezas), "piezas; nuevas:", [o["pieza"][:60] for o in nuevas])


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; op = {}
    for k in ("--percha", "--sueltas"):
        if k in a: i = a.index(k); op[k] = a[i + 1]; del a[i:i + 2]
    bpy.context.preferences.filepaths.save_version = 0; haz(a, op["--percha"], op.get("--sueltas")); bpy.data.orphans_purge(do_recursive=True); bpy.ops.wm.save_mainfile(compress=True)
