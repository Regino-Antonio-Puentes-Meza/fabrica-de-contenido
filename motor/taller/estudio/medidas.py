"""Lo que se puede medir solo de una escena recién montada, en unos segundos y sin renderizar: si alguien patina, si atraviesa algo (una pared, un
objeto, a otra persona), si la piel, o la prenda de dentro, asoman por la ropa, si los labios de quien habla van con sus palabras y, de quien trabaja con una herramienta, si las manos van en ella, ni el mango ni un antebrazo se le meten en el cuerpo, los pies
no resbalan, el suelo se abre donde entra la hoja (y no antes), sale tanta tierra como se amontona, no aparece nada de golpe y dos personas no abren el mismo suelo. De quien va de pie en algo que se mueve, que sus pies no se despegan de ello y que no se caería. De quien coge algo, que los dedos lo tocan sin atravesarlo y que la cosa no
da saltos; de las máquinas, su tierra; y del agua, que no asoma donde no hay, ni crece sola, y que corre cuesta abajo (parajes.comprueba lo deja medido al montarla). `escena.py` lo apunta en la memoria (herramientas/memoria.py): lo que sale
mal no se vuelve a elegir. Mira unos tramos del plano, no todos los fotogramas; el examen entero es `comprueba_movimiento.py`, con los mismos topes.
Y al ir a renderizar, con cuántas muestras se ve igual que con todas (`basta`) y en qué fotogramas algo deja estela (`movidos`).

    blender -b <escena.blend> --python motor/taller/estudio/medidas.py

Deja la escena como estaba: solo esconde y enseña objetos."""
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from actuacion import LB      # noqa: E402   herramientas/labios.py: la boca se mide igual en todos los estilos
from cara import mascara      # noqa: E402
from comun import coords      # noqa: E402

PIES = 6.0                 # milímetros por fotograma que puede moverse un pie apoyado (el 95 %), para alguien de 1,70
COLOCAN = "Por debajo de la otra", "Se posa en el regazo", "La piel, por dentro"      # los nodos de retoques.py que mueven la ropa o la piel sin quitar ni añadir puntos
ROPA = 1.5                 # % de la piel (o de la prenda de dentro) de alrededor de la ropa que puede asomar
CERCA = 0.30               # metros entre los ejes de dos cuerpos: con menos, se atraviesan
FPS = 30
MANO, HOJA, TIERRA = 12.0, 30.0, 0.06      # de quien trabaja: milímetros que la mano puede separarse de su sitio en el mango; los que el suelo puede bajar antes de que entre la hoja; y lo que puede no cuadrar la tierra (0,06 es un 6 %)
MANGO = 0.06               # metros que el mango puede meterse en la ropa: la hunde, pero no la atraviesa
BRAZO = 0.04               # y los que un antebrazo puede apretarse contra una pierna
PIERNA = 35.0              # milímetros que una pierna puede apretarse contra lo que se coge del suelo o se lleva
DEDO, AIRE = 5.0, 16.0      # milímetros que el hueso de un dedo puede quedar dentro de lo que coge (la carne se aplasta), y los que puede haber entre los dedos y la cosa
SALTA = 0.30               # metros que una cosa puede moverse de un fotograma al siguiente: más es aparecer en otro sitio
BORDE = 0.015              # metros que puede meterse en la tierra: al hacer palanca se apoya en el borde del hoyo y lo aplasta, pero no lo cruza
JUNTOS, ABRE = 1.2, 4.0      # milímetros entre los labios: cerrados del todo, y lo menos que tienen que abrirse alguna vez al hablar
HOLGURA = 1.25             # cuántas veces el ruido de un render completo puede tener uno más corto
CORTOS = ((40, 0.05), (64, 0.03))      # muestras y umbral de ruido que se prueban, de menos a más
ESTELA = 2.0               # píxeles, en un vídeo de 1080 de ancho, que tiene que correr algo con el obturador abierto para que se vea movido
HUESOS = ("DEF-toe.L", "DEF-toe.R", "DEF-spine.003", "DEF-spine")


def _tramos(N, cuantos=3, largo=30):
    """Trozos de fotogramas seguidos, repartidos: un segundo entero cada uno, para que haya un paso completo."""
    if N <= cuantos * largo: return [np.arange(1, N + 1)]
    return [np.arange(a, a + largo) for a in np.linspace(1, N - largo + 1, cuantos).astype(int)]


def _pies(X, k):
    """Lo que resbala un pie mientras está apoyado: la bola del pie a su altura de reposo sobre lo más bajo que pisa cerca."""
    r = []
    for b in X:
        n = len(b); sue = np.stack([b[max(0, i - 10):i + 11, :, 2].min(axis=0) for i in range(n)]); ap = b[:, :, 2] - sue < 0.006 * k
        for e in (0, 1): r += list(np.linalg.norm(np.diff(b[:, e, :2], axis=0), axis=1)[ap[1:, e] & ap[:-1, e]] * 1000)
    return float(np.percentile(r, 95)) if r else 0.0


def _malla(o, dg):
    """La malla como se ve en ese fotograma: puntos en el mundo, normales y caras."""
    e = o.evaluated_get(dg); m = e.to_mesh(); n = len(m.vertices); p, q = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32); m.vertices.foreach_get("co", p); m.vertices.foreach_get("normal", q); M = np.array(e.matrix_world); p = p.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; q = q.reshape(-1, 3) @ np.linalg.inv(M[:3, :3]); q /= np.linalg.norm(q, axis=1, keepdims=True) + 1e-9
    f = [tuple(x.vertices) for x in m.polygons]; e.to_mesh_clear(); return p, q, f


def _asoma(dentro, fuera, k, reposo, tope=2500):
    """Qué parte de `dentro` (puntos y normales) queda por fuera de la prenda `fuera`, de la que va debajo de ella. Un punto asoma si la tela está justo debajo de él, y alrededor la hay a los dos lados: así no
    cuentan los bordes (el cuello, los puños). `reposo`: las dos, sin postura; lo que ahí no está tapado no asoma, aunque la toque (un brazo desnudo pegado al costado)."""
    (p, q, _), (p0, q0, _) = dentro, reposo[0]; Z = BVHTree.FromPolygons([tuple(v) for v in reposo[1][0]], reposo[1][2]); A = BVHTree.FromPolygons([tuple(v) for v in fuera[0]], fuera[2]); lo, hi = fuera[0].min(axis=0) - 0.01, fuera[0].max(axis=0) + 0.01; ix = np.nonzero(((p > lo) & (p < hi)).all(axis=1))[0]
    if len(ix) > tope: ix = ix[np.linspace(0, len(ix) - 1, tope).astype(int)]
    cerca = mal = 0; d = 0.018 * k
    for i in ix:
        if Z.ray_cast(Vector(p0[i]) - Vector(q0[i]) * 0.004 * k, Vector(q0[i]), 2 * d)[0] is None: continue
        a, n = Vector(p[i]), Vector(q[i]); _, m, _, x = A.ray_cast(a + n * 0.0005, n, 2 * d)
        if m is not None: cerca += 1; continue                 # tapada
        _, m, _, x = A.ray_cast(a - n * 0.0015, -n, d)
        if m is not None and m.dot(n) > 0.3:
            t = n.orthogonal().normalized(); u = n.cross(t)      # ¿sigue habiendo tela debajo a un centímetro, a los cuatro lados? Si no, es un borde
            if all(A.ray_cast(a + v * 0.011 * k + n * 0.004, -n, d + 0.006)[0] is not None for v in (t, -t, u, -u)): mal += 1
            cerca += 1
    return (100 * mal / cerca if cerca > 40 else 0.0), mal


def separa_labios(piel, mandos, valores):
    """Lo que se separan los labios en cada fotograma, en milímetros, en la línea de en medio: la malla de este personaje con sus Shape Keys al valor que
    les dan los mandos de la cara (`valores`: {mando: por fotograma}; los demás, como estén). Cerrados, alrededor de 1; en una «a», unos 18."""
    K = piel.data.shape_keys.key_blocks; p = coords(K[0].data); lab = mascara(piel)[:, 0] > 0.5; k = p[:, 2].max() / 1.7; baja = coords(K["viseme_aa"].data)[:, 2] - p[:, 2]
    c = lab & (np.abs(p[:, 0]) < 0.003 * k) & (p[:, 1] < p[lab][:, 1].min() + 0.012 * k); ar, ab = np.nonzero(c & (baja > -0.004 * k))[0], np.nonzero(c & (baja < -0.010 * k))[0]; n = len(next(iter(valores.values()))); A, B = np.tile(p[ar, 2], (n, 1)), np.tile(p[ab, 2], (n, 1))
    for kb in list(K)[1:]:
        v = valores.get(kb.name); v = v if v is not None else np.full(n, float(mandos.get(kb.name, 0.0)))
        if np.abs(v).max() > 1e-4: d = coords(kb.data)[:, 2] - p[:, 2]; A += v[:, None] * d[ar]; B += v[:, None] * d[ab]
    return (A.min(axis=1) - B.max(axis=1)) * 1000 / k


def _boca(dicho, piel, mandos, N, suena=None):
    """Los labios de quien habla, contra sus palabras (y el sonido, si está): ({medidas}, [fallos], cuánto abre la boca al hablar, por fotograma, de 0 a 1). Las
    curvas de su cara, sin pasar fotograma a fotograma."""
    ad = mandos.animation_data; bo = ad.action.layers[0].strips[0].channelbag(ad.action_slot); V = {c.data_path[2:-2]: np.array([c.evaluate(f) for f in range(1, N + 1)]) for c in bo.fcurves}; mm = separa_labios(piel, mandos, V)
    x = LB.mide([(np.arange(N) / FPS, np.clip((mm - JUNTOS) / 10, 0, 1), dicho["palabras"])], suena, dicho["idioma"], "realista"); f = []; LB.juzga(x, "realista", "", f, []); m = {"labios": x["desfase"]} if "desfase" in x else {}
    if "cierres" in x: m["cierres"] = x["cierres"]
    if "desfase_voz" in x: m["labios_voz"] = x["desfase_voz"]
    m["boca_mm"] = round(float(mm.max()), 1)
    if x["segundos"] > 0.5 and mm.max() < ABRE: f.append(f"habla y no abre la boca ({mm.max():.0f} mm)")
    fuera = np.ones(N, bool); hab = sum((v for n, v in V.items() if n.startswith("viseme_")), np.zeros(N))
    for w in dicho["palabras"]: fuera[max(0, int((w["ini"] - 0.25) * FPS)):int((w["fin"] + 0.25) * FPS) + 1] = False
    if fuera.sum() > 10 and (hab[fuera] > 0.15).mean() > 0.15: f.append("mueve la boca cuando no dice nada")
    return m, f, LB.de_hablar(np.clip((mm - JUNTOS) / 10, 0, 1), hab, dicho["palabras"])


def _mango(esc, he, d, rig, suyos, kk, cuantas=18):
    """Lo más que el mango se mete en el cuerpo o en la ropa, en metros, y cuándo. Se mira a lo largo de él, menos donde van las manos; los bordes de la ropa no cuentan."""
    ms = [o for o in suyos if o.type == "MESH" and not o.hide_render and (o.name.startswith("piel") or str(o.get("pieza", "")).split("|")[0] in ("arriba", "abajo", "entero", "cosido"))]; peor = (0.0, 0, ""); Z = np.linspace(0.36, 1.0, 14) * d["largo"]
    for o in ms: o.hide_viewport = False
    for f in np.unique(np.linspace(1, esc.frame_end, cuantas).astype(int)):
        esc.frame_set(int(f)); dg = bpy.context.evaluated_depsgraph_get(); M = he.evaluated_get(dg).matrix_world; r = rig.evaluated_get(dg); b = r.pose.bones; manos = [(r.matrix_world @ b["DEF-hand." + l].head + r.matrix_world @ b["DEF-f_middle.01." + l].head) / 2 for l in "LR"]; P = [p for p in (M @ Vector((0, 0, z)) for z in Z) if min((p - m).length for m in manos) > 0.10 * kk]
        for o in ms:
            v, _, c = _malla(o, dg); T = BVHTree.FromPolygons([tuple(x) for x in v], c)
            for p in P:
                q, n, _, x = T.find_nearest(p, 0.4)
                if q is not None and (q - p).dot(n) > 0.8 * x: peor = max(peor, (x, int(f), "el cuerpo" if o.name.startswith("piel") else f"«{str(o['pieza']).split('|')[1]}»"))
    for o in ms: o.hide_viewport = True
    return peor


def _brazos(esc, d, rig, suyos, kk):
    """Lo más que un antebrazo se mete en una pierna, en metros, y cuándo: al sacar la tierra del fondo pasan muy cerca. Se mira desde que la hoja está dentro hasta que está arriba, en cada palada. Qué es pierna y
    qué es brazo lo dice el cuerpo en reposo, donde están separados; y dentro es estar más cerca del hueso que la piel o la tela que hay por ese lado: la malla, que está abierta por arriba, no sabe decirlo."""
    ms = [o for o in suyos if o.type == "MESH" and not o.hide_render and (o.name.startswith("piel") or str(o.get("pieza", "")).split("|")[0] in ("abajo", "entero", "cosido"))]; peor = (0.0, 0); b, M = rig.data.bones, np.array(rig.matrix_world); en = lambda h: M[:3, :3] @ np.array(b[h].head_local) + M[:3, 3]
    def lejos(p, *q):                                          # de cada punto a la línea que pasa por esos
        r = np.full(len(p), 9.0)
        for i, j in zip(q, q[1:]): e = j - i; w = np.clip((p - i) @ e / (e @ e), 0, 1); r = np.minimum(r, np.linalg.norm(p - i - w[:, None] * e, axis=1))
        return r
    for o in ms: o.hide_viewport = False
    f0 = esc.frame_current; rig.data.pose_position = "REST"; esc.frame_set(f0); dg = bpy.context.evaluated_depsgraph_get(); caras = {}
    for o in ms:
        v, _, c = _malla(o, dg); es = np.zeros(len(v), bool)
        for l in "LR": es |= (lejos(v, *(en(h + l) for h in ("ORG-thigh.", "ORG-shin.", "ORG-foot."))) < lejos(v, *(en(h + l) for h in ("ORG-upper_arm.", "ORG-forearm.", "ORG-hand.", "ORG-f_middle.03.")))) & (v[:, 2] < en("ORG-thigh." + l)[2])
        caras[o.name] = [q for q in c if all(es[i] for i in q)]
    rig.data.pose_position = "POSE"; w = np.linspace(0.08, 0.95, 9); fr = sorted({f for _, a in d["paladas"] for f in range(int(a), min(esc.frame_end, int(a) + 44) + 1, 4)})
    for f in fr:
        esc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); r = rig.evaluated_get(dg); h = r.pose.bones; P = [(r.matrix_world @ h["DEF-forearm." + l].head.lerp(h["DEF-hand." + l].head, float(x)), (0.043 - 0.011 * x) * kk) for l in "LR" for x in w]; H = [[r.matrix_world @ h[n + l].head for n in ("DEF-thigh.", "DEF-shin.", "DEF-foot.")] for l in "LR"]
        for o in ms:
            if not caras[o.name]: continue
            T = BVHTree.FromPolygons([tuple(x) for x in _malla(o, dg)[0]], caras[o.name])
            for p, g in P:
                for a, m, z in H:
                    c = min((i + (j - i) * min(1.0, max(0.0, (p - i).dot(j - i) / (j - i).length_squared)) for i, j in ((a, m), (m, z))), key=lambda c: (p - c).length); u = p - c; L = u.length
                    if not 1e-4 < L < 0.40 * kk: continue
                    s, *_, x = T.ray_cast(c, u / L, 0.40 * kk)
                    if s is not None: peor = max(peor, (g + x - L, f))
    for o in ms: o.hide_viewport = True
    return peor


def _pisan(ho, ot):
    """Cuánto se montan los trozos de suelo que abren dos personas, en metros (0, nada): donde se pisan salen manchas."""
    q = [np.array([(o.matrix_world @ Vector(x))[:2] for x in o.bound_box]) for o in (ho, ot)]; e = [np.array(o.matrix_world)[:2, i] for o in (ho, ot) for i in (0, 1)]; j = [(a @ (x / np.linalg.norm(x)), b @ (x / np.linalg.norm(x))) for a, b in [q] for x in e]; return max(0.0, min(min(a.max(), b.max()) - max(a.min(), b.min()) for a, b in j))


def _borde(esc, he, ho, d):
    """Lo más que el mango se mete en la tierra que hay en ese momento, en metros, y cuándo. Se mira desde que la hoja está dentro hasta que ha salido, en cada palada."""
    b = coords(ho.data.shape_keys.key_blocks[0].data); w = int((np.abs(b[:, 1] - b[0, 1]) < 1e-5).sum()); h = len(b) // w; x0, dx, y0, dy = b[0, 0], (b[w - 1, 0] - b[0, 0]) / (w - 1), b[0, 1], (b[-1, 1] - b[0, 1]) / (h - 1); s = np.linspace(0.33, d["largo"], 40); peor = (0.0, 0); corte = sorted(int(c) for c in d["saltos"]) + [esc.frame_end]
    for _, a in d["paladas"]:
        for f in range(int(a), min(next(c for c in corte if c >= int(a) or c == corte[-1]), int(a) + 54) + 1, 2):
            esc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); M = np.array(ho.matrix_world.inverted() @ he.evaluated_get(dg).matrix_world); e = ho.evaluated_get(dg); me = e.to_mesh(); Z = coords(me.vertices)[:, 2].reshape(h, w); e.to_mesh_clear(); p = M[:3, 3] + M[:3, 2] * s[:, None]; u = M[:3, 2] / np.linalg.norm(M[:3, 2])
            i, j = np.clip((p[:, 0] - x0) / dx, 0, w - 1.001), np.clip((p[:, 1] - y0) / dy, 0, h - 1.001); m, n = i.astype(int), j.astype(int); i, j = i - m, j - n; g = (Z[n, m] * (1 - i) + Z[n, m + 1] * i) * (1 - j) + (Z[n + 1, m] * (1 - i) + Z[n + 1, m + 1] * i) * j; peor = max(peor, (float((g + 0.0175 * np.linalg.norm(M[:3, 2]) - p[:, 2]).max() * np.sqrt(1 - u[2] ** 2)), f))
    return peor


def _en_su_guia(esc, k, rig, agarres, cuando):
    """Lo más que se separa cada muñeca del esqueleto de la guía que tiene que seguir: {mano: (milímetros, fotograma)}. `agarres`: {mano: su «Agarre_objeto»}; `cuando`: {mano: en qué fotogramas la sigue}."""
    O = bpy.data.objects; peor = {l: (0.0, 0) for l in cuando}; de = {l: next((o for o in O if o.name.startswith("Agarre_muneca") and o.library is None and o.get("de", k) == k and o.parent and o.parent.name == agarres.get(l)), None) for l in cuando}
    for q in sorted({x for v in cuando.values() for x in v}):
        esc.frame_set(q); dg = bpy.context.evaluated_depsgraph_get(); r = rig.evaluated_get(dg)
        for l, a in de.items():
            if a and q in cuando[l]: peor[l] = max(peor[l], ((r.matrix_world @ r.pose.bones["DEF-hand." + l].head - a.evaluated_get(dg).matrix_world.translation).length * 1000, q))
    return peor


def _arbol(o):
    """La forma de lo que lleva ese Empty (una herramienta, un cubo), en su sistema, para buscar lo más cercano. None si no lleva nada."""
    V, C = [], []
    for x in (o.instance_collection.all_objects if o.instance_type == "COLLECTION" and o.instance_collection else ()):
        if x.type == "MESH" and not x.hide_render: b = len(V); M = np.array(x.matrix_world); p = coords(x.data.vertices) @ M[:3, :3].T + M[:3, 3]; V += [tuple(v) for v in p]; C += [tuple(b + i for i in q.vertices) for q in x.data.polygons]
    return BVHTree.FromPolygons(V, C) if C else None


DEDOS = ("f_index", "f_middle", "f_ring", "f_pinky", "thumb")


def _dedos(esc, rig, l, o, T, cuando, kk):
    """Cómo va esa mano en lo que coge: (lo más que se mete el hueso de un dedo, lo que le falta al tercero que más cerca está para tocarla, en milímetros, y en qué fotograma se mete más)."""
    hondo, aire = (0.0, 0), 0.0
    for q in cuando:
        esc.frame_set(q); dg = bpy.context.evaluated_depsgraph_get(); r = rig.evaluated_get(dg); M = o.evaluated_get(dg).matrix_world; e = M.to_scale()[0]; I = M.inverted(); falta = []
        for d in DEDOS:
            y = 9.0
            for h in ("02", "03"):
                b = r.pose.bones.get(f"DEF-{d}.{h}.{l}")
                for u in (0.5, 1.0) if b else ():
                    p = I @ (r.matrix_world @ b.head.lerp(b.tail, u)); c, n, _, x = T.find_nearest(p, 0.3)
                    if c is None: continue
                    dentro = (c - p).dot(n) > 0.75 * x; y = min(y, 0.0 if dentro else x * e); hondo = max(hondo, (x * e * 1000, q)) if dentro and x * e < 0.03 else hondo      # más hondo que eso no es dentro: es una cosa hueca, vista por su otra cara
            falta.append(max(0.0, y - 0.0085 * kk) * 1000)
        aire = max(aire, sorted(falta)[2])
    return hondo[0], aire, hondo[1]


def _pierna(esc, rig, o, b, cuando, kk):
    """Lo más que una pierna se mete en lo que coge, lleva o deja, en milímetros, y cuándo. `b`: lo que abulta la cosa (manejo._bulto); con su malla no se sabe, que un cubo está hueco."""
    peor = (0.0, 0)
    if not b: return peor
    import manejo as MJ
    for q in cuando:
        esc.frame_set(q); dg = bpy.context.evaluated_depsgraph_get(); r = rig.evaluated_get(dg); h = r.pose.bones; M = np.array(o.evaluated_get(dg).matrix_world); X, g = [], []
        for l in "LR":
            J = [r.matrix_world @ h[x + l].head for x in ("DEF-thigh.", "DEF-shin.", "DEF-foot.")]
            for i, u in ((0, 0.4), (0, 0.7), (1, 0.0), (1, 0.3), (1, 0.6), (1, 0.9)): X.append(J[i].lerp(J[i + 1], u)); g.append(float(np.interp(i + u, (0, 1, 2), (0.078, 0.056, 0.042))) * kk)
        d = np.array(g) - MJ._a_cuanto(b, M[None, :3, 3], (M[:3, :3] / np.linalg.norm(M[:3, :3], axis=0))[None], np.array(X)[None])[0]; peor = max(peor, (1000 * float(d.max()), int(q)))
    return peor


def _maneja(esc, k, d, rig, kk):
    """Quien coge, lleva o da algo (manejo.py): la mano en su guía mientras lo tiene, y los dedos en la cosa, sin atravesarla."""
    m, f = {}, []; O = bpy.data.objects; cosas = json.loads(esc.get("cosas", "{}")); fr = {l: [q for h in hs for q in np.unique(np.linspace(int(h["cierra"] * FPS) + 3, min(esc.frame_end - 1, int(h["suelta"] * FPS) - 2), 6).astype(int)).tolist() if h["cierra"] < h["suelta"] and 0 < q < esc.frame_end] for l, hs in d["manos"].items()}; ag = {l: hs[0]["guia"] for l, hs in d["manos"].items() if hs}
    if not any(fr.values()): return m, f
    peor = _en_su_guia(esc, k, rig, ag, {l: v for l, v in fr.items() if v}); m["mano_mm"] = round(max(v for v, _ in peor.values()), 1); f += [f"la mano {'izquierda' if l == 'L' else 'derecha'} se separa {v:.0f} mm de lo que lleva (fotograma {q})" for l, (v, q) in peor.items() if v > MANO * kk]; hon, ai, pie = 0.0, 0.0, (0.0, 0, "")
    for l, hs in d["manos"].items():
        for h in hs:
            o = O.get((cosas.get(h["cosa"]) or {}).get("objeto") or ""); asa = O.get(o.name + " · asa") if o and h["tipo"] == "gancho" else None; a, b = max(1, int(h["cierra"] * FPS) + 4), min(esc.frame_end, int(h["suelta"] * FPS) - 3)
            if not o or a >= b or h["tipo"] in ("apoyada", "palma"): continue
            T = _arbol(asa or o)
            if T is None: continue
            if l == "R" or not any(g["cosa"] == h["cosa"] and g["cierra"] == h["cierra"] for g in d["manos"].get("R", ())): z, q = _pierna(esc, rig, o, cosas[h["cosa"]].get("bulto"), sorted({int(np.clip(f, 1, esc.frame_end)) for f in (*range(a - 20, a + 44, 5), *range(a + 60, b - 40, 9), *range(b - 40, b + 12, 5))}), kk); pie = max(pie, (z, q, h["cosa"]))
            x, y, q = _dedos(esc, rig, l, asa or o, T, sorted({a, (a + b) // 2, b}), kk); hon, ai = max(hon, x), max(ai, y); q_ = "la mano izquierda" if l == "L" else "la mano derecha"
            if x > DEDO * kk: f.append(f"un dedo de {q_} se mete {x:.0f} mm en «{h['cosa']}» (fotograma {q})")
            if y > AIRE * kk: f.append(f"{q_} no llega a cerrar en «{h['cosa']}»: quedan {y:.0f} mm")
    if pie[0] > PIERNA * kk: f.append(f"una pierna se mete {pie[0]:.0f} mm en «{pie[2]}» (fotograma {pie[1]})")
    m["dedo_mm"], m["aire_mm"], m["pierna_mm"] = round(hon, 1), round(ai, 1), round(max(0.0, pie[0]), 1); return m, f


def _cosas(esc):
    """Lo que va de mano en mano: que no dé saltos ni se quede en el aire. {nombre: {"medidas", "fallos"}}."""
    r, O, N = {}, bpy.data.objects, esc.frame_end; cs = {n: O[c["objeto"]] for n, c in json.loads(esc.get("cosas", "{}")).items() if c["objeto"] in O}
    if not cs: return r
    P = {n: np.empty((N, 3)) for n in cs}
    for q in range(1, N + 1):
        esc.frame_set(q)
        for n, o in cs.items(): P[n][q - 1] = o.matrix_world.translation
    for n, p in P.items(): v = np.linalg.norm(np.diff(p, axis=0), axis=1) if N > 1 else np.zeros(1); i = int(v.argmax()); r[n] = {"medidas": {"salto_cm": round(100 * float(v[i]), 1)}, "fallos": [f"salta {100 * v[i]:.0f} cm de un fotograma a otro ({i + 2})"] if v[i] > SALTA else []}
    return r


def _trabajo(esc, k, d, rig, kk, suyos=()):
    """Quien trabaja con una herramienta o con las manos (faena.py): ({medidas}, [fallos]). Mira unas cuantas imágenes de cada palada."""
    O, m, f = bpy.data.objects, {}, []; he, ho = (O.get(d.get(n) or "") for n in ("herramienta", "hoyo"))
    if not he or not ho: return m, f
    he.hide_viewport = False                                   # `mide` la esconde: a quien la lleva en las manos no se le cuenta como un choque
    # las manos: la muñeca del esqueleto, contra la guía que lleva la herramienta; en los cortes y cuando se recoloca, no
    fr = [int(x) for x in np.unique(np.linspace(2, esc.frame_end - 1, 48).astype(int))]; peor = _en_su_guia(esc, k, rig, dict(zip("RL", d["agarres"])), {"L": fr, "R": fr})
    m["mano_mm"] = round(max(v for v, _ in peor.values()), 1); f += [f"la mano {'izquierda' if l == 'L' else 'derecha'} se separa {v:.0f} mm de la herramienta (fotograma {q})" for l, (v, q) in peor.items() if v > MANO * kk]
    if d.get("largo") and (T := _arbol(he)) is not None:
        ds = {l: _dedos(esc, rig, l, he, T, v, kk) for l, v in (d.get("cogida") or {}).items() if v}
        if ds: m["dedo_mm"], m["aire_mm"] = round(max(x[0] for x in ds.values()), 1), round(max(x[1] for x in ds.values()), 1); f += [f"un dedo de la mano {'izquierda' if l == 'L' else 'derecha'} se mete {x:.0f} mm en el mango (fotograma {q})" for l, (x, _, q) in ds.items() if x > DEDO * kk] + [f"la mano {'izquierda' if l == 'L' else 'derecha'} no llega a cerrar en el mango: quedan {y:.0f} mm" for l, (_, y, _) in ds.items() if y > AIRE * kk]
    if d.get("largo"):
        v, q, que = _mango(esc, he, d, rig, suyos, kk); m["mango_cm"] = round(100 * v, 1)
        if v > MANGO * kk: f.append(f"el mango se mete {100 * v:.0f} cm en {que} (fotograma {q})")
        v, q = _brazos(esc, d, rig, suyos, kk); m["brazo_cm"] = round(100 * v, 1)
        if v > BRAZO * kk: f.append(f"un antebrazo se mete {100 * v:.0f} cm en una pierna (fotograma {q})")
        if ho.data.shape_keys and d["paladas"]:
            v, q = _borde(esc, he, ho, d); m["borde_cm"] = round(100 * v, 1)
            if v > BORDE: f.append(f"el mango cruza {100 * v:.0f} cm de tierra (fotograma {q})")
    a, b = _tierra(esc, d, he, ho, O.get(d.get("terrones") or ""), kk); m.update(a); return m, f + b


def _tierra(esc, d, he, ho, te, kk):
    """La de una persona o la de una máquina: el hoyo se abre donde está la hoja y no antes de que entre; lo que sale, a lo que se amontona; y los terrones, siempre los mismos y sin saltos."""
    m, f = {}, []; K = ho.data.shape_keys; filo = Vector(d.get("filo") or (0, 0, 0.12))
    if K:
        B = K.key_blocks; base = coords(B[0].data); pe = 0.0; donde = 0.0
        for n, a in d["paladas"]:
            q = B.get(n); ve = "a_la_vista" in d["cuentas"]      # al destapar lo que hay debajo, el suelo se aparta de una vez por toda la tapa: ahí cuenta lo más cerca
            if not q: continue
            dz = coords(q.data)[:, 2] - base[:, 2]; esc.frame_set(int(max(1, a - 2))); pe = max(pe, float(q.value) * float(-dz.min()) * 1000); esc.frame_set(int(min(esc.frame_end, a + 1))); dg = bpy.context.evaluated_depsgraph_get(); M = ho.matrix_world.inverted() @ he.evaluated_get(dg).matrix_world; h = np.array(M @ filo); c = base[dz < 0.5 * dz.min()]; c = c if not ve else c[[np.linalg.norm(c[:, :2] - h[:2], axis=1).argmin()]]; donde = max(donde, float(np.linalg.norm(c[:, :2].mean(axis=0) - h[:2])) if len(c) else 0.0)
        m["hoyo_antes_mm"], m["hoyo_lejos_cm"] = round(pe, 1), round(100 * donde, 1)
        if pe > HOJA: f.append(f"el suelo baja {pe:.0f} mm antes de que entre la hoja")
        if donde > 0.20 * kk: f.append(f"el hoyo se abre a {100 * donde:.0f} cm de la hoja")
    if d.get("lamina") and (w := bpy.data.objects.get(d["lamina"])):      # el agua que mana: nunca por encima del suelo de alrededor
        z = []
        for q in np.unique(np.linspace(1, esc.frame_end, 12).astype(int)): esc.frame_set(int(q)); z.append(w.matrix_world.translation.z)
        m["agua_cm"] = round(100 * (max(z) - ho.matrix_world.translation.z), 1)
        if m["agua_cm"] > 2: f.append(f"el agua del hoyo sube {m['agua_cm']:.0f} cm por encima del suelo")
    es = d["cuentas"]["esponja"]; m["esponja"] = es
    if "a_la_vista" in d["cuentas"]: m["a_la_vista"] = d["cuentas"]["a_la_vista"]; m["a_la_vista"] < 0.7 and f.append(f"lo que desentierra se queda tapado: se ve el {100 * m['a_la_vista']:.0f} %")
    if d["cuentas"]["litros_sacados"] > 0.5 and abs(es / d["esponja"] - 1) > TIERRA: f.append(f"del hoyo salen {d['cuentas']['litros_sacados']} l y el montón gana {d['cuentas']['litros_del_monton']} l; tendría que ser {d['esponja']:.2f} veces más")
    # los terrones: los mismos todo el rato, y ninguno da un salto que no sea caer
    if te:
        te.hide_viewport = False      # `mide` esconde lo que estorba a los rayos, y los terrones van ahí
        def pos(q): esc.frame_set(q); dg = bpy.context.evaluated_depsgraph_get(); return np.array([i.matrix_world.translation[:] for i in dg.object_instances if i.is_instance and i.parent and i.parent.original == te], np.float32).reshape(-1, 3)
        x = pos(1); n0, sal, cu = len(x), 0.0, 0; corte = {int(c) for c in d["saltos"]}
        for q in range(2, esc.frame_end + 1, 1 if esc.frame_end < 200 else 2):
            a, b = (pos(q - 1), pos(q)) if esc.frame_end >= 200 else (x, pos(q)); x = b
            if len(b) != n0: f.append(f"en el fotograma {q} hay {len(b)} terrones y había {n0}"); break
            v = float(np.linalg.norm(b - a, axis=1).max(initial=0)) if q - 1 not in corte else 0.0; sal, cu = max((sal, cu), (v, q))
        m["terrones"], m["terron_cm"] = n0, round(100 * sal, 1)
        if sal > 0.24: f.append(f"un terrón salta {100 * sal:.0f} cm de un fotograma a otro ({cu})")
        if n0 == len(te.data.vertices) and "posa" in te.data.attributes and ho.data.shape_keys:      # y los quietos, en el suelo: si se lo quitan de debajo, bajan con él
            def de(k): w = np.empty(n0, np.float32); te.data.attributes[k].data.foreach_get("value", w); return w
            t0, t3, t4, po, ra = (de(k) for k in ("t0", "t3", "t4", "posa", "talla")); al, cu = 0.0, 0
            for q in sorted({2, esc.frame_end, *np.linspace(1, esc.frame_end, 9).astype(int).tolist(), *(c + 1 for c in corte)}):
                x = pos(q); dg = bpy.context.evaluated_depsgraph_get(); h = ho.evaluated_get(dg); M = np.array(h.matrix_world.inverted()); L = x @ M[:3, :3].T + M[:3, 3]
                for i in np.flatnonzero((q < t0) & (po > 0.5) | (q >= np.maximum(t3, t4)) & (np.abs(po - 1) < 0.5)): si, p, *_ = h.ray_cast((float(L[i, 0]), float(L[i, 1]), 5.0), (0, 0, -1)); al, cu = max((al, cu), (float(L[i, 2] - p[2] - ra[i]), q)) if si else (al, cu)
            m["flota_cm"] = round(100 * al, 1)
            if al > 0.02: f.append(f"hay terrones en el aire, a {100 * al:.0f} cm del suelo ({cu})")
    return m, f


def _apoyo(esc, d, rig, kk):
    """De quien va de pie encima de algo que se mueve: que los pies van clavados a la cubierta, sin resbalar ni separarse. Que el peso le cae entre ellos ya lo midió equilibrio.comprueba al calcularlo."""
    o = bpy.data.objects[d["objeto"]]; m, f, q = dict(d["medidas"]), list(d["fallos"]), []; H = ("DEF-toe.L", "DEF-toe.R", "DEF-foot.L", "DEF-foot.R"); s = float(o.matrix_world.to_scale()[0]); o.hide_viewport = False
    for n in np.linspace(1, esc.frame_end, 24).astype(int): esc.frame_set(int(n)); dg = bpy.context.evaluated_depsgraph_get(); M = o.evaluated_get(dg).matrix_world.inverted(); e = rig.evaluated_get(dg); q.append([M @ (e.matrix_world @ e.pose.bones[h].head) for h in H])
    q = np.array(q) * s; m["resbala_mm"] = round(1000 * float(np.linalg.norm(q - q.mean(0), axis=2).max()), 1); z = np.array([rig.data.bones[h].head_local.z for h in H[:2]]) * rig.scale[0]; m["despega_mm"] = round(1000 * float(np.abs(q[:, :2, 2] - d["en"][2] - z).max()), 1)
    if m["resbala_mm"] > 12 * kk: f.append(f"los pies le resbalan {m['resbala_mm']:.0f} mm encima de «{d['objeto']}»")
    if m["despega_mm"] > 25 * kk: f.append(f"los pies se le separan {m['despega_mm']:.0f} mm de «{d['objeto']}», o se le meten en ella")
    return m, f


def mide(esc=None, abre=None) -> dict:
    """{id: {"medidas": {…}, "fallos": […]}} de los personajes de la escena abierta. En `abre`, si se da un diccionario, deja lo que abre la boca al
    hablar cada uno: {id: por fotograma}."""
    esc = esc or bpy.context.scene; O = bpy.data.objects; quienes = {k: O[n] for k, n in json.loads(esc.get("personajes", "{}")).items() if n in O}; N = esc.frame_end; era = {o.name: o.hide_viewport for o in O}; f0 = esc.frame_current; r = {k: {"medidas": {}, "fallos": []} for k in quienes}
    if not quienes: return _de_nadie(esc, r)
    suyos = {k: [o for o in O if o.library is None and o.type in ("MESH", "CURVES", "CURVE") and o.parent and g in (o.parent, o.parent.parent)] for k, g in quienes.items()}; en_mano = [e for e in O if e.library is None and any(c.type == "CHILD_OF" for c in e.constraints)]; adorno = [O[n] for n in ("Lluvia", "Bruma", "Gota", "Salpicadura", "Multitud") if n in O] + [o for o in O if o.name.startswith(("Terron", "Tierra_removida", "Monton_"))] + [O[d["herramienta"]] for d in json.loads(esc.get("trabajos", "{}")).values() if d.get("herramienta") in O]; en_marcha = {k: d for k, d in json.loads(esc.get("apoyos", "{}")).items() if k in quienes and d["objeto"] in O}; adorno += [O[d["objeto"]] for d in en_marcha.values()] + [o for o in O if o.name.startswith(("Ola que rompe", "Gotas"))]
    for o in {*(o for l in suyos.values() for o in l), *en_mano, *adorno}: o.hide_viewport = True
    # 1. los huesos, en unos tramos: los pies y por dónde pasa
    T = _tramos(N); P = {k: [np.empty((len(t), len(HUESOS), 3)) for t in T] for k in quienes}
    for i, t in enumerate(T):
        for j, f in enumerate(t):
            esc.frame_set(int(f)); dg = bpy.context.evaluated_depsgraph_get()
            for k, g in quienes.items(): e = g.evaluated_get(dg); P[k][i][j] = [e.matrix_world @ e.pose.bones[h].head for h in HUESOS]
    ks = {k: g["alto"] * g.scale[0] / 1.7 for k, g in quienes.items()}
    for k, g in quienes.items():
        if k not in en_marcha and g.animation_data and any(t.name.startswith("locomoción") for t in g.animation_data.nla_tracks):
            v = _pies([x[:, :2] for x in P[k]], ks[k]); r[k]["medidas"]["pies_mm"] = round(v, 1)
            if v > PIES * ks[k]: r[k]["fallos"].append(f"patina: {v:.0f} mm por fotograma con el pie apoyado")
        # las paredes y los objetos: de donde está la cadera a donde estará unos fotogramas después no hay nada, y a su alrededor tampoco
        dg = bpy.context.evaluated_depsgraph_get(); choca = {}; sitio = np.concatenate([x[::6, 2] for x in P[k]]); cuando = np.concatenate([t[::6] for t in T])
        for a, b, f in zip(sitio, sitio[1:], cuando[1:]):
            d = Vector(b - a)
            if d.length > 0.02 and (x := esc.ray_cast(dg, Vector(a), d.normalized(), distance=d.length))[0]: choca.setdefault(x[4].name, int(f))
        for a, f in zip(sitio[::2], cuando[::2]):
            for w in np.linspace(0, 2 * np.pi, 8, endpoint=False):
                if (x := esc.ray_cast(dg, Vector(a), Vector((np.cos(w), np.sin(w), 0)), distance=0.10 * ks[k]))[0]: choca.setdefault(x[4].name, int(f))
        r[k]["medidas"]["choques"] = len(choca); r[k]["fallos"] += [f"atraviesa «{n}» (fotograma {f})" for n, f in list(choca.items())[:3]]
    # 2. unos con otros
    q = list(quienes)
    for i, a in enumerate(q):
        for b in q[i + 1:]:
            d = np.concatenate([np.linalg.norm(x[:, 3, :2] - y[:, 3, :2], axis=1) for x, y in zip(P[a], P[b])]); m = float(d.min())
            if m < CERCA * (ks[a] + ks[b]) / 2: f = int(np.concatenate(T)[int(np.argmin(d))]); [(r[x]["medidas"].update(choques=r[x]["medidas"]["choques"] + 1), r[x]["fallos"].append(f"se mete en «{y}» ({100 * m:.0f} cm entre los dos, fotograma {f})")) for x, y in ((a, b), (b, a))]
    # 3. la ropa: en el fotograma en que más se mueve
    for k, g in quienes.items():
        i, j = max(((i, j) for i, x in enumerate(P[k]) for j in range(1, len(x))), key=lambda c: np.linalg.norm(P[k][c[0]][c[1], :2] - P[k][c[0]][c[1] - 1, :2])); piel = next((o for o in suyos[k] if o.name.startswith("piel")), None); pr = {o["pieza"].split("|")[0]: o for o in suyos[k] if o.get("pieza") and o.type == "MESH" and not o.hide_render and o["pieza"].split("|")[0] in ("arriba", "abajo", "entero", "cosido", "calzado")}
        if not piel or not pr: continue
        for o in (piel, *pr.values()): o.hide_viewport = False
        def mallas(como):                                      # en reposo, sin los nodos que ponen cada prenda en su sitio: si fueran ellos los que la sacan, estaría fuera también ahí, y se daría por bueno (30-12-2026)
            ap = [m for o in (piel, *pr.values()) for m in o.modifiers if como == "REST" and m.type == "NODES" and m.show_viewport and m.name.startswith(COLOCAN)]
            for m in ap: m.show_viewport = False
            g.data.pose_position = como; esc.frame_set(int(T[i][j])); dg = bpy.context.evaluated_depsgraph_get(); r_ = {n: _malla(o, dg) for n, o in (("piel", piel), *pr.items())}
            for m in ap: m.show_viewport = True
            return r_
        m0, m, peor = mallas("REST"), mallas("POSE"), (0.0, "")
        for d, f in [("piel", n) for n in pr if n != "calzado"] + [("abajo", n) for n in ("arriba", "cosido") if n in pr and "abajo" in pr]:
            v, cu = _asoma(m[d], m[f], ks[k], (m0[d], m0[f])); peor = max(peor, (v, f"{'la piel' if d == 'piel' else 'la prenda de abajo'} asoma por «{pr[f]['pieza'].split('|')[1]}»: {v:.1f} %"))
        r[k]["medidas"]["ropa"] = round(peor[0], 1)
        if peor[0] > ROPA: r[k]["fallos"].append(peor[1])
        for o in (piel, *pr.values()): o.hide_viewport = True
    # 4. los labios de quien habla (actuacion.py dejó dicho qué dice cada uno)
    dichos = json.loads(esc.get("dichos", "{}")); voz = json.loads(esc.get("voz", "{}")); suena = LB.sonido(Path(voz["audio"])) if dichos and voz.get("audio") and Path(voz["audio"]).is_file() else None
    if suena: suena = {n: v[int(float(voz.get("desde") or 0) / LB.PASO):] for n, v in suena.items()}      # el plano empieza en ese segundo de la voz
    for k, d in dichos.items():
        piel = next((o for o in suyos.get(k, []) if o.name.startswith("piel")), None); ma = O.get(d["mandos"])
        if piel and ma and d["palabras"]: m, f, x = _boca(d, piel, ma, N, suena); r[k]["medidas"].update(m); r[k]["fallos"] += f; abre is not None and abre.update({k: x})
    # 5. quien trabaja con una herramienta
    tr = json.loads(esc.get("trabajos", "{}"))
    for k, d in tr.items():
        if k in quienes: m, f = _trabajo(esc, k, d, quienes[k], ks[k], suyos[k]); r[k]["medidas"].update(m); r[k]["fallos"] += f + [f"abre el mismo suelo que «{o}» ({100 * x:.0f} cm): sepáralos" for o, e in tr.items() if o != k and d.get("hoyo") != e.get("hoyo") and d.get("hoyo") in O and e.get("hoyo") in O and (x := _pisan(O[d["hoyo"]], O[e["hoyo"]])) > 0.02]
    for k, d in en_marcha.items(): m, f = _apoyo(esc, d, quienes[k], ks[k]); r[k]["medidas"].update(m); r[k]["fallos"] += f
    for k, d in json.loads(esc.get("manejo", "{}")).items():
        if k in quienes: m, f = _maneja(esc, k, d, quienes[k], ks[k]); r[k]["medidas"].update(m); r[k]["fallos"] += f
    _de_nadie(esc, r)
    for n, v in era.items():
        if O[n].hide_viewport != v: O[n].hide_viewport = v
    esc.frame_set(f0); return r


def _de_nadie(esc, r):
    """Lo que no es de una persona: las cosas que van de mano en mano, las máquinas y el agua. Lo añade a `r`."""
    O = bpy.data.objects; f0 = esc.frame_current; r.update(_cosas(esc))
    for k, d in json.loads(esc.get("maquinas", "{}")).items():
        he, ho = O.get(d["herramienta"]), O.get(d["hoyo"])
        if he and ho: m, f = _tierra(esc, d, he, ho, O.get(d.get("terrones") or ""), 2.4); r[k] = {"medidas": m, "fallos": f}
    for k, d in json.loads(esc.get("aguas", "{}")).items(): r[k] = {"medidas": d["medidas"], "fallos": list(d["fallos"])}
    esc.frame_set(f0); return r



# ---- qué se mueve tan deprisa que deja estela
def _se_anima(o):
    """¿Se mueve ese objeto entero, por sí mismo o porque lo lleva otro?"""
    while o:
        a = o.animation_data
        if o.constraints or a and (a.action or a.drivers or a.nla_tracks): return True
        o = o.parent
    return False


def _tramos(con) -> list:
    """[[de, a]…] de los fotogramas marcados. Si solo descansa un instante, no merece la pena quitarlo y volver a ponerlo."""
    s = []
    for f in (int(x) + 1 for x in np.flatnonzero(con)):
        if s and f - s[-1][1] <= 3: s[-1][1] = f
        else: s.append([f, f])
    return s


def movidos(esc=None) -> tuple[list, dict]:
    """([[de, a]…], {esqueleto: {"pelo": [[de, a]…], "cuerpo": […], "cabeza": [[de, a, píxeles]…]}}): los fotogramas en los que algo de lo que se ve deja estela (un cuerpo, un objeto
    que se mueve o, si se mueve la cámara, el fondo), y en cuáles la deja la cabeza de cada persona y algo de su cuerpo. En los demás el desenfoque de movimiento no cambia la imagen,
    y cuesta preparar la escena tres veces más: `rueda.py` lo quita. La lluvia y los terrones llevan la suya en la forma, y no cuentan. Y lo grande que llega a verse la cabeza de cada
    uno en cada plano, en un vídeo de 1080 de ancho (0, si no sale): de ahí, cuánto pelo hace falta pintarle."""
    esc = esc or bpy.context.scene; O = list(esc.objects); r = esc.render; w, h, N = r.resolution_x, r.resolution_y, esc.frame_end; cortes = sorted((m.frame, m.camera) for m in esc.timeline_markers if m.camera) or [(1, esc.camera)]
    if not cortes[0][1] or N < 2: return [], {}
    rigs = [o for o in O if o.type == "ARMATURE"]; viste = lambda o: any(p in rigs for p in (o.parent, o.parent and o.parent.parent)); cosas = [o for o in O if o.type in ("MESH", "CURVE", "FONT") and not viste(o) and not o.hide_render and _se_anima(o)]
    era = {o: o.hide_viewport for o in O}; f0 = esc.frame_current
    for o in O: o.hide_viewport = o.type != "CAMERA" and o not in rigs and o not in cosas
    huesos = [(g, [b.name for b in g.data.bones if b.use_deform] or [b.name for b in g.data.bones]) for g in rigs]; n = sum(len(x) for _, x in huesos); suyos = [slice(k, k + len(x)) for k, (_, x) in zip(np.cumsum([0, *(len(x) for _, x in huesos)]), huesos)]
    CABEZA = np.array([(x, y, z) for x in (-0.11, 0.11) for y in (0.0, 0.24) for z in (-0.13, 0.13)])      # metros, en su hueso: lo que ocupa con el pelo
    C, M, B, K, cual = np.empty((N, 4, 4)), np.empty((N, len(cosas), 4, 4)), np.empty((N, n, 3)), np.empty(N), np.empty(N, int); H, E, P = np.zeros((N, len(rigs) * 8, 3)), np.zeros((N, n)), np.zeros((N, len(rigs))); cajas = None
    for f in range(N):
        esc.frame_set(f + 1); dg = bpy.context.evaluated_depsgraph_get(); i, cam = next((i, c) for i, (g, c) in reversed(list(enumerate(cortes))) if g <= f + 1 or not i); C[f], cual[f] = np.array(cam.evaluated_get(dg).matrix_world), i; K[f] = cam.data.lens / 36 * max(w, h); p = []
        for k, (g, q) in enumerate(huesos):
            e = g.evaluated_get(dg); m = np.array(e.matrix_world); p.append(np.array([e.pose.bones[b].tail for b in q]).reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
            if b := e.pose.bones.get("head"): m = m @ np.array(b.matrix); H[f, 8 * k:8 * k + 8] = CABEZA @ m[:3, :3].T + m[:3, 3]
        if p: B[f] = np.concatenate(p)
        for j, o in enumerate(cosas): M[f, j] = np.array(o.evaluated_get(dg).matrix_world)
        if cajas is None: cajas = [np.array(o.evaluated_get(dg).bound_box) for o in cosas]
    for o, v in era.items(): o.hide_viewport = v
    esc.frame_set(f0)
    # una rejilla de puntos delante de la cámara: lo que caiga dentro de un objeto se mueve con él, y lo demás se queda donde está
    I, a = np.linalg.inv(C), np.linspace(-0.45, 0.45, 5); lejos = np.array([0.5, 1, 1.5, 2, 3, 4, 6, 9, 14, 25, 50]); D = np.zeros(N); rayos = np.array([(x * w, y * h) for x in a for y in a])
    def ve(p, f): q = p @ I[f, :3, :3].T + I[f, :3, 3]; return K[f] * q[:, :2] / np.maximum(-q[:, 2:], 1e-3), -q[:, 2]
    for f in range(N - 1):
        if cual[f] != cual[f + 1]: continue
        r3 = np.concatenate([np.column_stack([rayos / K[f], np.full(len(rayos), -1.0)]) * z for z in lejos]) @ C[f, :3, :3].T + C[f, :3, 3]; z = -(B[f] @ I[f, :3, :3].T + I[f, :3, 3])[:, 2]; cerca = 0.6 * float(z[z > 0.2].min()) if (z > 0.2).any() else 1.5
        antes, luego = [B[f], (q := r3[np.repeat(lejos, len(rayos)) >= cerca])], [B[f + 1], q]
        for j, c in enumerate(cajas):
            if np.abs(M[f + 1, j] - M[f, j]).max() < 1e-6: continue
            lo, hi = c.min(axis=0) - 0.02, c.max(axis=0) + 0.02; l = (r3 - M[f, j, :3, 3]) @ np.linalg.pinv(M[f, j, :3, :3]).T; l = np.concatenate([c, l[((l >= lo) & (l <= hi)).all(axis=1)]]); antes.append(l @ M[f, j, :3, :3].T + M[f, j, :3, 3]); luego.append(l @ M[f + 1, j, :3, :3].T + M[f + 1, j, :3, 3])
        (p, z), (q, y) = ve(np.concatenate(antes), f), ve(np.concatenate(luego), f + 1); ok = (z > 0.05) & (y > 0.05) & (np.abs(p) < (0.52 * w, 0.52 * h)).all(axis=1); d = np.linalg.norm(q - p, axis=1) * ok; D[f] = d.max(initial=0.0); E[f] = d[:n]
        if rigs: (p, z), (q, y) = ve(H[f], f), ve(H[f + 1], f + 1); P[f] = (np.linalg.norm(q - p, axis=1) * ((z > 0.05) & (y > 0.05) & (np.abs(p) < max(w, h)).all(axis=1))).reshape(-1, 8).max(axis=1)      # de una cara muy cerca, las esquinas quedan fuera
    deja = lambda d: _tramos(np.maximum(d, np.concatenate([[0.0], d[:-1]])) * r.motion_blur_shutter > ESTELA * min(w, h) / 1080)
    G, planos = np.zeros((N, len(rigs))), np.flatnonzero(np.diff(cual, prepend=-1, append=-1))
    for f in range(N if rigs else 0):
        p, z = ve(H[f], f); p, z = p.reshape(-1, 8, 2), z.reshape(-1, 8); sale = (p.min(axis=1) < (0.52 * w, 0.52 * h)).all(axis=1) & (p.max(axis=1) > (-0.52 * w, -0.52 * h)).all(axis=1) & (z > 0.05).any(axis=1)
        G[f] = np.where((z > 0.05).all(axis=1), np.ptp(p, axis=1).max(axis=1) * 1080 / min(w, h), 9999) * sale
    # quien no tiene un hueso «head» (un animal) lleva el pelo por todo el cuerpo
    quien = {}
    for k, g in enumerate(rigs):
        hay = "head" in g.data.bones; todo = E[:, suyos[k]].max(axis=1, initial=0.0)
        quien[g.name] = {"pelo": deja(P[:, k] if hay else todo), "cuerpo": deja(np.maximum(P[:, k], todo)), "cabeza": [[int(a) + 1, int(b), min(9999, round(float(G[a:b, k].max())))] for a, b in zip(planos, planos[1:])] if hay else []}
    return deja(D), quien


def apunta_movidos(esc) -> None:
    """En la escena, para `rueda.py`: lo que lleva desenfoque de movimiento, cuándo, y lo grande que se ve cada uno."""
    todo, gente = movidos(esc); esc["movidos"] = json.dumps(todo); esc["gente"] = json.dumps(gente)


# ---- con cuántas muestras basta
def _pix(ruta):
    im = bpy.data.images.load(str(ruta)); w, h = im.size; a = np.empty(w * h * im.channels, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, im.channels)[:, :, :3] * 255; bpy.data.images.remove(im); return a


def distintas(a, b, q=32):
    """Cuánto se separan dos imágenes, de 0 a 255: de media, el 1 % de los píxeles que más, y la peor zona de 32 x 32."""
    d = np.abs(_pix(a) - _pix(b)).mean(axis=2); h, w = (x // q * q for x in d.shape); z = d[:h, :w].reshape(h // q, q, w // q, q).mean(axis=(1, 3)); return np.array([d.mean(), np.percentile(d, 99), z.max()])


def basta(esc, f, ruta) -> dict:
    """Con cuántas muestras se ve en el fotograma `f` lo mismo que con todas. Un render no es exacto: dos completos con distinta semilla ya se separan un poco. Se
    queda el más corto que no se separe del completo bastante más que eso. El completo queda en `ruta`: es ya uno de los del vídeo."""
    m0, u0 = esc.cycles.samples, esc.cycles.adaptive_threshold; tmp = ruta.parent / "muestra"; tmp.mkdir(exist_ok=True); esc.frame_set(f)
    def pinta(donde, m, u, s): esc.cycles.samples, esc.cycles.adaptive_threshold, esc.cycles.seed = m, u, s; esc.render.filepath = str(donde); t = time.monotonic(); bpy.ops.render.render(write_still=True); return time.monotonic() - t
    pinta(ruta, m0, u0, 0); t0 = pinta(tmp / "otra.png", m0, u0, 7); ruido = distintas(ruta, tmp / "otra.png"); r = {"muestras": m0, "umbral": u0, "segundos": round(t0, 1), "completo": round(t0, 1), "ruido": 1.0}
    for m, u in CORTOS:
        t = pinta(tmp / f"m{m}.png", m, u, 7); x = float((distintas(ruta, tmp / f"m{m}.png") / np.maximum(ruido, 0.05)).max())
        if x <= HOLGURA and t < 0.9 * t0: r.update(muestras=m, umbral=u, segundos=round(t, 1), ruido=round(x, 2)); break
    [p.unlink() for p in tmp.glob("*.png")]; tmp.rmdir(); esc.cycles.seed = 0; esc.cycles.samples, esc.cycles.adaptive_threshold = r["muestras"], r["umbral"]; return r


if __name__ == "__main__":
    t0 = time.monotonic(); m = mide()
    for k, x in m.items(): print("MEDIDAS", k, json.dumps(x["medidas"]), "·", "; ".join(x["fallos"]) or "bien")
    print(f"MEDIDAS en {time.monotonic() - t0:.1f} s"); sys.exit(1 if any(x["fallos"] for x in m.values()) else 0)
