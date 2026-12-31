"""Lo que alguien lleva en la mano (`lleva` de obra.py, `constraint` del JSON): cómo se coge esa cosa, midiéndola a ella y midiendo la mano.

Un frasco salía flotando al lado de la mano y una ficha le cruzaba los dedos (30-12-2026): la mano se cerraba para un palo de 1,8 cm de radio, fuera lo que fuera, y si la cosa giraba, giraba ella sola dentro de una mano quieta. Ahora:

    por_donde(F, p)          de su malla, por dónde se coge en ese punto: rodeándola (`puno`), por el asa (`gancho`), con dos dedos (`pinza`), por el canto, si es fina y plana (`canto`), o por debajo, si es grande (`palma`)
    coge(quien, l, …)        de esas maneras, la más cómoda que de verdad vale en esa mano: si con una el anular cruzaría la ficha, la siguiente
    ajusta(t, l, G, F, piel) la piel de esa mano contra la cosa: la palma se separa lo que se mete, y cada dedo se cierra o se abre hasta que toca. Devuelve también cuánto hubo que corregir: es de lo que se aprende
    Sostiene(P, lado, …)     todo junto, en Blender. La cosa manda y la mano va con ella: si la cosa gira (`inclina`, o sus propias claves), gira la muñeca

No sabe qué es cada cosa ni de qué va la escena. Lo que está en `agarres.COSAS`, y lo que dice su ficha, por donde diga; lo demás, por su forma. Quién comprueba después que está bien cogida es otro: revisor.py."""
import json
from types import SimpleNamespace

import numpy as np

import agarres as AG
import conversa as CV
import faena as FA
import manejo as MJ
import movimiento as MV
from movimiento import FPS, _rot, _une, suave
from solidos import Forma

FINO, HOJA = 0.014, 0.035      # más fino que esto y más ancho que lo otro, es una hoja: se coge por el canto
GRUESO, YEMAS, MENUDO = 0.115, 0.015, 0.125      # lo más gordo que se rodea con una mano; lo que se coge con las yemas; y lo que, de menudo, también (una pieza de ajedrez, un corcho, un frasquito)
APRIETA = 0.0015                # lo que se hunde la yema en lo que aprieta
NUDILLOS = {"01": 0, "02": 1, "03": 2}


# ------------------------------------------------------------------------------------------------ por dónde se coge, de su malla

def _junto(X, p, lado=0.009):
    """De unos puntos en un plano (N, 2), los del trozo que hay en `p`: el asa, y no el cubo que está detrás."""
    c = np.floor(X / lado).astype(int); hay = {}; [hay.setdefault(tuple(q), []).append(i) for i, q in enumerate(c.tolist())]; a = tuple(c[int(np.linalg.norm(X - p, axis=1).argmin())].tolist()); van, ya = [a], {a}
    while van:
        x, y = van.pop()
        for q in ((x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)):
            if q in hay and q not in ya: ya.add(q); van.append(q)
    return np.array(sorted(i for q in ya for i in hay[q]))


def _ejes(P):
    """Los ejes de una cosa: los suyos, y si está modelada torcida, los de su forma."""
    w, v = np.linalg.eigh(np.cov((P - P.mean(0)).T)); v = v[:, ::-1]; v[:, 2] = np.cross(v[:, 0], v[:, 1]); return v if np.ptp(P @ v, axis=0).min() < 0.6 * np.ptp(P, axis=0).min() else np.eye(3)


def borde(F, palabra, arriba, lado):
    """Un sitio de la cosa dicho con palabras, en sus ejes: «arriba», «abajo», «lado», «esquina» (la de abajo de ese lado) o «esquina de arriba». `arriba` y `lado`: hacia dónde quedan, en sus ejes."""
    c = (F.lo + F.hi) / 2; z, x = _une(np.array(arriba, float)), _une(np.array(lado, float)); al = lambda d: d * float(((F.V - c) @ d).max()); w = str(palabra).lower(); r = np.zeros(3)
    if "arriba" in w or "encima" in w or "superior" in w: r = r + al(z)
    elif "abajo" in w or "debajo" in w or "inferior" in w or "esquina" in w: r = r + al(-z)
    if "lado" in w or "esquina" in w or "borde" in w or "margen" in w: r = r + al(x)
    if not r.any(): raise ValueError(f"no sé por dónde es «{palabra}»: por arriba, por abajo, por el lado, por la esquina, o (x, y, z) en los ejes de la cosa")
    return c + r


def por_donde(F, p=(0, 0, 0), arriba=(0, 0, 1), nombre="", margen=None):
    """Las maneras de coger esa cosa (`Forma`, en sus ejes) por el punto `p`, y lo que hay que saber de ella para `agarres.mano`: {"tipo", "V": [puntos de agarre], "d": …}. `arriba`: hacia dónde queda, en sus ejes. `margen`: en algo plano, lo que pueden entrar los dedos desde el borde."""
    p, z = np.array(p, float), _une(np.array(arriba, float)); S = F.puntos(0.005); Q = _ejes(S); X, c0, q0 = S @ Q, (S @ Q).min(0) / 2 + (S @ Q).max(0) / 2, p @ Q; tam = np.ptp(X, axis=0); fi, me, la = np.argsort(tam); v = lambda x: tuple(float(y) for y in Q @ np.array(x, float)); eje = np.eye(3); V = []
    d = dict(tam=tuple(float(x) for x in F.tam), lleva="mano", gira=1, peso=0.3, dicen=(), forma_de_verdad=F, nombre=nombre)
    if tam[fi] < FINO and tam[me] > HOJA:                      # una ficha, una carta, una llave: por el canto que venga mejor; si el punto está cerca de uno, por ese
        bordes = [(e, s) for e in (me, la) for s in (-1, 1)]; cerca = [(e, s) for e, s in bordes if s * (q0[e] - c0[e]) > 0.30 * tam[e]]
        for e, s in cerca or bordes:
            o = me if e == la else la; b = c0.copy(); b[o] = np.clip(q0[o], c0[o] - tam[o] / 2 + min(0.03, 0.45 * tam[o]), c0[o] + tam[o] / 2 - min(0.03, 0.45 * tam[o]))
            for hondo in (min(margen or 0.016, 0.4 * tam[e]), 0.03, 0.045):      # si por ahí no hay canto (una hoja redonda), más adentro
                b[e] = c0[e] + s * (tam[e] / 2 - hondo); ce = X[np.linalg.norm(X - b, axis=1) < 0.014]
                if len(ce) > 3: break
            else: continue
            b[fi] = (ce[:, fi].min() + ce[:, fi].max()) / 2; r = max(0.0006, float(np.ptp(ce[:, fi])) / 2)
            for g in (0, -28, 28, -55, 55):
                de = np.radians(g); u = -s * np.cos(de) * eje[e] + np.sin(de) * eje[o]; V += [AG.punto("canto", v(b), v(m * eje[fi]), dedos=v(u), radio=r) for m in (1, -1)]
        if V: return {"tipo": "canto", "V": V, "d": {**d, "puntos": [V[0]]}}
    mejor = None
    for a in range(3):                                         # lo que se rodea: el trozo más delgado que pasa por ahí, y a lo largo de qué eje
        o = [i for i in range(3) if i != a]; m = np.abs(X[:, a] - q0[a]) < 0.036; Y = X[m]
        if len(Y) < 12: continue
        i = _junto(Y[:, o], q0[o]); de = np.flatnonzero(np.abs(Y[:, a] - q0[a]) < 0.016)
        if len(de) > 11 and np.ptp(Y[i][:, o], axis=0).max() > 0.03 and np.ptp(Y[de][k_ := _junto(Y[de][:, o], q0[o])][:, o], axis=0).max() < 0.5 * np.ptp(Y[i][:, o], axis=0).max(): i = de[k_]      # el asa de una taza: más arriba y más abajo está pegada a ella, y ahí en medio es solo asa
        C = Y[i][:, o]; lo, hi = C.min(0), C.max(0); largo = np.ptp(X[((X[:, o] > lo - 0.012) & (X[:, o] < hi + 0.012)).all(1), a]); no = float((hi - lo).max()) + 0.5 * max(0.0, 0.055 - largo) - 0.004 * min(1.0, largo)
        if mejor is None or no < mejor[0] - 1e-4: mejor = (no, a, o, C, (lo + hi) / 2, float((hi - lo).max()), float(largo), Y[i])
    if mejor and mejor[5] < GRUESO:
        _, a, o, C, m, gordo, largo, Y = mejor; b = np.empty(3); b[o] = m; b[a] = np.clip(q0[a], Y[:, a].min() + min(0.04, 0.5 * np.ptp(Y[:, a])), Y[:, a].max() - min(0.04, 0.5 * np.ptp(Y[:, a]))); u = eje[a]; al = (S - np.array(v(b))) @ z; sec = X[np.abs(X[:, a] - b[a]) < 0.036][:, o]
        asa = gordo < 0.05 and tam[la] > 0.07 and float(np.linalg.norm((sec.min(0) + sec.max(0)) / 2 - m)) > gordo / 2 + 0.012      # un asa queda a un lado de la cosa; el cuello de una botella o el pie de una copa, en medio
        tipo = "gancho" if abs(float(np.array(v(u)) @ z)) < 0.4 and largo < 0.22 and gordo < 0.05 and al.min() < -0.08 and al.max() < 0.05 else "puno" if asa else "pinza" if gordo < YEMAS or gordo < 0.045 and tam[la] < MENUDO else "puno"
        if tipo == "pinza" and not p.any() and abs(float(np.array(v(u)) @ z)) > 0.7: b[a] += 0.22 * np.ptp(Y[:, a]) * np.sign(float(np.array(v(u)) @ z))      # sin decir por dónde, por el tercio de arriba, que es de donde se coge un peón o un tapón
        clase = "asa" if tipo == "gancho" or asa else AG.CLASE[tipo]; f = eje[a]; otros = X - b
        for g in range(0, 360, 20 if tipo != "gancho" else 90):
            n = np.zeros(3); n[o] = np.cos(np.radians(g)), np.sin(np.radians(g)); r = float(((m - C) @ n[o]).max())      # lo gordo que es por donde va la palma: una caja no lo es igual por todos los lados
            if tipo == "gancho" and abs(float(np.array(v(n)) @ z)) > 0.5: continue
            tapa = (otros @ -n > r + 0.004) & (otros @ -n < r + 0.045) & (np.abs(otros @ f) < 0.042) & (np.abs(otros @ np.cross(f, n)) < 0.045)      # donde iría la mano ya hay cosa: el asa de una taza no se coge desde la taza
            V += [{"tapado": int(tapa.sum())} | AG.punto(tipo, v(b), v(n), eje=v(k * u), radio=max(0.002, gordo / 2 if tipo == "pinza" else r)) | ({"sueltos": True} if tipo == "pinza" else {}) for k in (1, -1)]
        poco = min(q["tapado"] for q in V); V = [{k: x for k, x in q.items() if k != "tapado"} | {"clase": clase} for q in V if q["tapado"] <= poco]; return {"tipo": tipo, "V": V, "d": {**d, "puntos": [V[0]]}}
    b = S[np.linalg.norm((S - p) - ((S - p) @ z)[:, None] * z, axis=1) < 0.04]; b = b if len(b) else S; q = b[int((b @ z).argmin())]; x = _une(np.cross(z, [0, 1.0, 0]) if abs(z[1]) < 0.9 else np.cross(z, [1.0, 0, 0])); y = np.cross(z, x)      # grande: en la palma, por debajo
    V = [AG.punto("palma", tuple(float(x_) for x_ in q), tuple(float(x_) for x_ in z), dedos=tuple(float(x_) for x_ in np.cos(np.radians(g)) * x + np.sin(np.radians(g)) * y)) for g in range(0, 360, 30)]; return {"tipo": "palma", "V": V, "d": {**d, "puntos": [V[0]]}}


# ------------------------------------------------------------------------------------------------ la piel de la mano, y ajustarla

def posa(t, l, G, nu, piel):
    """La piel de esa mano con esos nudillos, en los ejes de la cosa. `piel`: {V, C, partes, w: (vértices, 1 + 15 huesos)}, en reposo."""
    m = t.mano[l]; X = piel.V[None].repeat(16, 0).copy()
    for i, n in enumerate(AG.DEDOS):
        J0, E0 = AG._dedo(m, n); J, E = J0, E0
        for j, (x, z) in enumerate(nu[n]): J, E = AG._dobla(*(AG._dobla(J, E, j, 2, z) if z else (J, E)), j, 0, x)
        for j in range(3): R = E[j] @ np.linalg.inv(E0[j]); X[1 + 3 * i + j] = (piel.V - J0[j]) @ R.T + J[j]
    return G.W + (np.einsum("vh,hvx->vx", piel.w, X) - t.muneca[l]) @ G.A.T


def mide(t, l, G, F, piel):
    """Ese agarre, como lo mide el revisor: {"partes", "hondo", "falta", …}, en metros."""
    import revisor as RV
    P = posa(t, l, G, G.nu, piel); m = RV.mide_agarre(F, SimpleNamespace(partes={n: P[i] for n, i in piel.partes.items()}, forma=RV._parcial(P, piel.C))); return {**m, "falta": RV.falta([m])}


def malo(m): return 2 * max(0.0, m["falta"] - 0.004) + sum(max(0.0, -v - 0.005) for v in m["partes"].values()) + max(0.0, m["hondo"] - 0.005)      # lo mal cogido que está, con un poco de margen sobre lo que pide el revisor


def encaja(t, l, G, F, piel, tope=26):
    """El agarre calculado, sobre la cosa y la mano de verdad (`ajusta`). Si aun así algo se mete (el pulgar en la taza que coge por el asa), se prueba a correr y a girar un poco la mano, cerrándola otra vez cada vez, y se queda la mejor. Devuelve lo que `ajusta`, con lo que se ha corrido y girado en "mueve": [mm × 3, grados × 3], en los ejes de la mano."""
    X = np.stack([G.F, G.N, np.cross(G.F, G.N)], 1); x = np.zeros(6); mejor = ajusta(t, l, G, F, piel); ma = malo(mejor[2]); n = 0
    for paso in (1.0, 0.5):
        sigue = True
        while sigue and ma > 0 and n < tope:
            sigue = False
            for e in (1, 0, 2, 5, 3, 4):
                for s in (1, -1):
                    y = x.copy(); y[e] += s * paso * (0.007 if e < 3 else 8.0)
                    if np.abs(y[:3]).max() > 0.022 or np.abs(y[3:]).max() > 25 or n >= tope or ma == 0: continue
                    q = ajusta(t, l, AG.mueve(G, X @ y[:3] * t.k, y[3:], t), F, piel); n += 1; m = malo(q[2])
                    if m < ma - 2e-4: mejor, ma, x, sigue = q, m, y, True; break
    G, c, m = mejor; return G, {**c, "mueve": [round(1000 * float(v), 1) for v in x[:3]] + [round(float(v), 1) for v in x[3:]]} if x.any() else c, m


def coge(quien, l, c, P, R, F, piel, V, luego=None):
    """De las maneras `V` de coger esa cosa, la más cómoda que de verdad vale en esa mano; y si ninguna sale a la primera, la que menos mal quede después de buscarle la vuelta. Coger una ficha en diagonal puede ser lo más cómodo y que el anular la atraviese.
    Devuelve (la manera, el agarre, lo corregido, lo que mide, lo que medía sin corregir, si ha bastado lo aprendido)."""
    t = quien.t; quedan, X = list(V), []; mira = ("p", "palma", "dedos", "eje")
    for _ in range(5):
        q = MJ.elige(quien, l, c, P, R, q=quedan[0], V=quedan, luego=luego); G0 = AG.mano(t, l, c.d, q, crudo=True); antes = mide(t, l, G0, F, piel)
        if malo(antes) > 0 and AG.ajuste(c.d.get("nombre"), q) and malo(m := mide(t, l, G := AG.mano(t, l, c.d, q), F, piel)) == 0: return q, G, None, m, antes, True
        G, co, m = ajusta(t, l, G0, F, piel); X.append((malo(m), len(X), q, G0, antes, G, co, m))
        if malo(m) == 0: return q, G, co, m, antes, False
        quedan = [v for v in quedan if any(v.get(k) != q.get(k) for k in mira)]
        if not quedan: break
    r = []
    for x in dict.fromkeys((0, min(range(len(X)), key=lambda i: X[i][0]))):
        _, _, q, G0, antes, *_ = X[x]; G, co, m = encaja(t, l, G0, F, piel); r.append((malo(m), len(r), (q, G, co, m, antes, False)))
        if malo(m) == 0: break
    return min(r)[2]


def ajusta(t, l, G, F, piel):
    """La palma, fuera de la cosa; y cada dedo, cerrado o abierto hasta que toca. Devuelve (el agarre corregido, {"palma_mm", "cierre": {dedo: grados}}, lo que mide)."""
    G0, m0 = G, mide(t, l, G, F, piel); mal = lambda m: max(0.0, m["falta"] - 0.003) + max(0.0, m["hondo"] - 0.004); G = SimpleNamespace(**{**vars(G), "nu": dict(G.nu)}); k = t.k; sobre = AG.TIPOS[G.tipo]["sobre"]; pasa = 0.0; ci = {}; pal = piel.partes["palma"]
    if sobre in ("barra", "plano"):
        for _ in range(6):
            m = mide(t, l, G, F, piel); P = posa(t, l, G, G.nu, piel)[pal]; x = max(m["hondo"] if m["en"] == "palma" else 0.0, F.hondo(P)[0]); x = x if x > 0.003 else min(0.0, APRIETA - F.arrimo(P, 0.05)) if G.tipo != "gancho" else 0.0      # dentro, se separa; sin llegar, se arrima
            if abs(x) < 0.002 or pasa + x < -0.006: break
            x = float(np.clip(x, -0.004, 0.04)); G.W = G.W - G.N * x; G.G = G.G - G.N * x; pasa += x
    for n in AG.DEDOS:
        i = np.flatnonzero(piel.dedo == AG.DEDOS.index(n)); mio = SimpleNamespace(V=piel.V[i], w=piel.w[i]); base = G.nu[n]
        def hueco(g): P = posa(t, l, G, {**G.nu, n: AG.cerrado(base, n, g)}, mio); x = F.hondo(P, 0.0008)[0]; return -x if x > 0 else F.arrimo(P, 0.06)
        g, y = 0.0, hueco(0.0); mejor = (abs(y + APRIETA) + 3 * max(0.0, -y - 0.003), 0.0)
        for paso in (6.0, 2.0):
            for _ in range(9):
                de = -paso if y < -2 * APRIETA else paso if y > 0.5 * APRIETA else 0.0
                if not de or abs(g + de) > 48: break
                g += de; antes, y = y, hueco(g); no = abs(y + APRIETA) + 3 * max(0.0, -y - 0.003) + 1e-5 * abs(g)
                if no < mejor[0]: mejor = (no, g)
                if (antes < 0) != (y < 0): break
            g = mejor[1]; y = hueco(g)
        if G.tipo in ("canto", "pinza") and n not in ("f_index", "thumb") and (mejor[1] > 0 and hueco(mejor[1]) > 0.002 or mejor[1] < 0 and hueco(0.0) > 0.0): continue      # los que solo acompañan no se cierran al aire
        if mejor[1]: G.nu[n] = AG.cerrado(base, n, mejor[1]); ci[n] = round(mejor[1], 1)
    m = mide(t, l, G, F, piel)
    if mal(m) > mal(m0) + 1e-4 or mal(m0) == 0: return G0, {"palma_mm": 0.0, "cierre": {}}, m0      # ya estaba bien: no se toca
    return G, {"palma_mm": round(1000 * pasa / k, 1), "cierre": ci}, m


# ------------------------------------------------------------------------------------------------ en Blender

def piel_de(rig, l):
    """La piel de esa mano en reposo, en metros, con lo que manda cada hueso en cada vértice. Es la que se pinta, ya suavizada: la malla de partida es más gorda y con un vértice cada centímetro."""
    import bpy
    import re
    o = next((o for o in bpy.data.objects if o.library is None and o.type == "MESH" and o.name.startswith("piel") and rig in (o.parent, o.parent and o.parent.parent)), None)
    if o is None: return None
    import revisor as RV
    G = {}
    for g in o.vertex_groups:
        x = re.match(r"DEF-(?:(hand|palm)[.\d]*|(f_index|f_middle|f_ring|f_pinky|thumb)\.(0\d))\.([LR])", g.name.replace("..", "."))
        if x and x.group(4) == l: G[g.index] = (0, None, "") if x.group(1) else (1 + 3 * AG.DEDOS.index(x.group(2)) + NUDILLOS[x.group(3)], x.group(2), x.group(3))
    era = o.hide_viewport, rig.data.pose_position; o.hide_viewport, rig.data.pose_position = False, "REST"; bpy.context.view_layer.update(); ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh()
    w = np.zeros((len(me.vertices), 16)); fuera = np.zeros(len(me.vertices))
    for v in me.vertices:
        for g in v.groups:
            q = G.get(g.group)
            if q: w[v.index, q[0]] += g.weight
            else: fuera[v.index] += g.weight
    s = w.sum(1); es = (s > 0.5) & (s >= fuera); i = np.flatnonzero(es); w = w[i]; w[:, 0] += fuera[i]; w /= w.sum(1, keepdims=True); d = w.argmax(1); dedo = np.where(d > 0, (d - 1) // 3, -1); nudo = np.where(d > 0, (d - 1) % 3, -1); C = RV._caras(me); C = C[es[C].all(1)]; nuevo = np.full(len(es), -1); nuevo[i] = np.arange(len(i)); V = RV._coords(me)[i] * float(rig.scale[0]); ev.to_mesh_clear(); o.hide_viewport, rig.data.pose_position = era; bpy.context.view_layer.update()
    return SimpleNamespace(V=V, i=i, w=w, C=nuevo[C], dedo=dedo, partes={"palma": np.flatnonzero(dedo < 0), **{n: np.flatnonzero((dedo == j) & (nudo > 0)) for j, n in enumerate(AG.DEDOS)}})


def forma_de(o):
    """La malla de una cosa entera (con lo que cuelga de ella, o la colección que pinta), en sus ejes y con su escala dentro."""
    import bpy
    import revisor as RV
    todos = [o, *o.children_recursive]; era = [(x, x.hide_viewport) for x in todos]
    for x in todos: x.hide_viewport = False
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); P, _ = RV._rigida(np.array(o.evaluated_get(dg).matrix_world)); V, C, b = [], [], 0
    for x in todos:
        if x.hide_render or not (x.type in ("MESH", "CURVE", "SURFACE") or x.type == "EMPTY" and x.instance_type == "COLLECTION" and x.instance_collection) or any(m and RV.Lector._es_aire(m) for m in [q.material for q in x.material_slots]): continue
        for v, c in RV.Lector._de_objeto(None, x, dg): V.append((v - P[:3, 3]) @ P[:3, :3]); C.append(c + b); b += len(v)
    for x, v in era: x.hide_viewport = v
    return Forma(np.concatenate(V), np.concatenate(C)) if V else None


def _curvas(o, n):
    """Dónde está y cómo gira esa cosa por su cuenta en cada fotograma, respecto a de quien cuelga: (sitio (n, 3), giro (n, 3, 3), si su sitio tiene claves, si las tiene su giro)."""
    from mathutils import Euler, Quaternion
    a = o.animation_data and o.animation_data.action; B = [c for y in a.layers for t in y.strips for b in t.channelbags if b.slot == o.animation_data.action_slot for c in b.fcurves] if a else []; f = np.arange(1, n + 1); es = lambda r: [c for c in B if c.data_path == r]
    def lee(r, v): x = np.tile(np.array(v, float), (n, 1)); [x.__setitem__((slice(None), c.array_index), [c.evaluate(int(k)) for k in f]) for c in es(r)]; return x
    L = lee("location", o.location)
    if o.rotation_mode == "QUATERNION": r = "rotation_quaternion"; R = [Quaternion(q).normalized().to_matrix() for q in lee(r, o.rotation_quaternion)]
    elif o.rotation_mode == "AXIS_ANGLE": r = "rotation_axis_angle"; R = [Quaternion(q[1:], q[0]).to_matrix() for q in lee(r, o.rotation_axis_angle)]
    else: r = "rotation_euler"; R = [Euler(q, o.rotation_mode).to_matrix() for q in lee(r, o.rotation_euler)]
    return L, np.array([np.array(m) for m in R]), bool(es("location")), bool(es(r))


class Sostiene:
    """Una cosa en una mano de esa persona, durante `n` fotogramas. `p`: por dónde, en los ejes de la cosa, o con palabras (`borde`). `dos`: la coge con las dos manos, y es la otra (o True, si aún no la hay). Se prepara antes de calcular el cuerpo (los dedos y el codo son suyos) y se monta después, cuando ya se sabe por dónde va."""
    def __init__(s, P, lado, cosa, n, p=(0, 0, 0), delante=0.34, baja=None, hasta=None, inclina=(), grosor=None, t=None, gestos=(), dice=(), margen=None, pulgar=None, dos=None):
        rig = P.rig; s.P, s.l, s.cosa, s.n, s.hasta = P, lado, cosa, n, hasta; e = float(rig.scale[0]); s.t = t = t or FA.Talle.de(rig); s.avisos = []; T = np.arange(n) / FPS
        B = rig.data.bones["ORG-upper_arm." + lado].head_local; k = rig["alto"] / 1.7; s.par = dos if isinstance(dos, Sostiene) else None; s.jefe = s.par is None; s.sitio = np.array([0.0 if dos else B.x * 1.25, B.y - delante * k, B.z - (0.42 if baja is None else baja) * k]) * e + np.zeros((n, 3)); s.solo = baja is None      # respecto a su hombro, en su sistema. Sin decir a qué altura, sigue al hombro: también sentado
        esc = np.array(cosa.scale, float); L, R, l_, r_ = _curvas(cosa, n); s.F = F = forma_de(cosa); de_lado = R[0].T @ [-1.0 if lado == "R" else 1.0, 0, 0]; p = borde(F, p, R[0].T @ [0, 0, 1.0], de_lado) if isinstance(p, str) else np.array(p, float) * esc; c = (F.lo + F.hi) / 2 if dos and F is not None and F.vale else p; p = borde(F, "lado", R[0].T @ [0, 0, 1.0], de_lado) if dos and np.allclose(p, 0) else p; s.gira = g = 1 if lado == "R" else -1      # se vuelca hacia dentro, que es hacia donde gira el antebrazo al verter
        s.vuelca = np.interp(T, *zip(*inclina)) if inclina else np.zeros(n)
        if len(inclina) > 1: s.vuelca = MV.alisa(s.vuelca, 2.0)
        sube, ladea = CV.lleva_al_hablar(T, gestos, dice); s.sitio += sube * k * e; s.vuelca = s.vuelca + ladea
        if not l_:                                             # gira alrededor de la mano y no de su origen
            L = -np.einsum("nij,j->ni", R, c)
            if r_: _anima_sitio(cosa, L)
            cosa.location = L[0]
        s.L, s.R = L, R; Y = _rot("y", g * s.vuelca); s.Po, s.Ro = s.sitio + np.einsum("nij,nj->ni", Y, L), Y @ R; s.tipo, s.categoria, s.G, s.medido, s.corrige = "puno", "cilindrico", None, None, None
        fin = n if hasta is None else max(1, min(n, int(hasta * FPS))); s.fin = fin
        if F is None or not F.vale: s.avisos.append(f"«{cosa.name}» no tiene malla que coger: la mano se cierra como en un palo de {200 * (grosor or 0.018):.1f} cm"); d = dict(tam=(0.04, 0.04, 0.2), lleva="mano", gira=0, puntos=[AG.punto("puno", tuple(p), (0, -1, 0), eje=(0, 0, 1), radio=grosor or 0.018)], nombre=cosa.name); V = [{**d["puntos"][0], "palma": tuple(_rot("z", a) @ np.array([0, -1.0, 0]))} for a in range(0, 360, 20)]
        else:
            como = str(cosa.get("que") or ""); como = (AG.busca(como) if como and not cosa.get("pendiente") else None) or como; d = AG.COSAS.get(como) if not p.any() and not cosa.get("pendiente") else None; q = next((q for q in d["puntos"] if q.get("mano") in (None, lado)), None) if d and d["lleva"] not in ("empuja", "delante", "abrazo", "costado") else None
            if q: x = float(esc.mean()); q = {**q, **{c: tuple(float(y) * x for y in q[c]) for c in ("p",)}, "radio": q["radio"] * x}; d = {**d, "tam": tuple(float(v) for v in F.tam), "forma_de_verdad": F, "nombre": como, "puntos": [q]}; V = None      # la casa ya sabe por dónde se coge
            else:
                x = por_donde(F, p, s.Ro[0].T @ [0, 0, 1.0], como or cosa.name, margen); d, V = x["d"], x["V"]
                if pulgar and x["tipo"] == "canto": V = [v for v in V if (float((s.Ro[0] @ v["palma"])[1]) < 0) == V_limpia(pulgar).startswith("delante")] or V      # por qué cara va el pulgar: la que se ve desde delante, o la que mira hacia quien la lleva
                q = V[0]
        q = d["puntos"][0]; quien = MJ.persona(P.id, t, None, (0, 0)); c = SimpleNamespace(d=d, e=1.0); giro = np.degrees(np.arccos(np.clip((np.einsum("nij,ij->n", s.Ro[:fin], s.Ro[0]) - 1) / 2, -1, 1))); clave = sorted({0, int(giro.argmax()), fin // 2, fin - 1}); luego = [(s.Po[i], s.Ro[i]) for i in clave[1:]] or None; piel = piel_de(rig, lado) if F is not None and F.vale else None
        if piel is None: q = MJ.elige(quien, lado, c, s.Po[0], s.Ro[0], q=q, V=V, luego=luego); s.G = AG.mano(t, lado, d, q)
        else: q, s.G, s.corrige, s.medido, s.antes, s.sabido = coge(quien, lado, c, s.Po[0], s.Ro[0], F, piel, V or MJ.maneras(c, lado, q), luego)
        s.q, s.tipo, s.categoria = q, q["tipo"], q.get("clase") or AG.CLASE[q["tipo"]]
        if piel is not None:
            print(f"COGE {P.id} «{cosa.name}» ({s.tipo}): {100 * s.antes['falta']:.1f} → {100 * s.medido['falta']:.1f} cm sin tocar, {100 * s.antes['hondo']:.1f} → {100 * s.medido['hondo']:.1f} cm dentro; {'con lo aprendido' if s.sabido else json.dumps(s.corrige)}")
        s._pon(); s.suelta = 1 - suave(hasta, hasta + 0.15, T) if hasta is not None else np.ones(n); s.ik = 1 - suave(hasta + 0.25, hasta + 0.9, T) if hasta is not None else np.ones(n)

    def _pon(s):
        """Dónde queda la muñeca con la cosa donde está, y cómo gira la mano. Cuando la suelta, se queda como estaba."""
        i = np.minimum(np.arange(s.n), s.fin - 1); s.sitio, s.Po = (s.par.sitio, s.par.Po) if s.par is not None and hasattr(s.par, "G") else (s.sitio, s.Po); s.W = s.Po[i] + np.einsum("nij,j->ni", s.Ro[i], s.G.W); s.A = s.Ro[i] @ s.G.A

    def _corre(s, d):
        """La cosa, a otro sitio, y con ella la mano. Si la llevan las dos, la mueve la que manda."""
        j = s if s.jefe else s.par; j.sitio, j.Po, j.solo = j.sitio + d, j.Po + d, False; s.solo = False; s._pon()

    def _acerca(s, R):
        """Si la mano no llega a donde se ha pedido (un brazo corto, un gesto que la aleja), la cosa se le acerca: mejor unos centímetros más cerca que en el aire."""
        t = s.t; dt = R["torso"][1]; dt = np.zeros((s.n, 3)) if dt is None else dt; H = t.torso + dt + np.einsum("nij,j->ni", R["torso"][0], t.hombro[s.l] - t.torso); s.acerca = 0.0
        for _ in range(4):
            s._pon(); d = H - s.W; L = np.linalg.norm(d, axis=1); x = np.maximum(0, L - 0.965 * t.arm); x[s.fin:] = 0
            if x.max() < 0.002: break
            x = MV.alisa(np.lib.stride_tricks.sliding_window_view(np.pad(x, 6, "edge"), 13).max(1), 3.0); s._corre(_une(d) * x[:, None]); s.acerca = max(s.acerca, float(x.max()))

    def capa(s, R, i):
        """En lo que hace el cuerpo (`movimiento.cuerpo_entero`): los nudillos de esa mano, y hacia dónde va su codo."""
        if s.solo and R["torso"][1] is not None and np.max(i["sentado"]) > 0.5: d = R["torso"][1] * np.asarray(i["sentado"])[:, None]; s._corre(d)
        s.solo = False; s._acerca(R); s._pon(); t, l = s.t, s.l; nu = dict(i.get("nudillos") or {}); w = s.suelta[:, None, None]; su = {d: MV.sueltos(i, l, d) for d in AG.DEDOS}
        nu[l] = {d: su[d] * (1 - w) + s.G.nu[d][None] * w for d in AG.DEDOS}; i["nudillos"] = nu; lejos, dobla = s._codo(R); s.forzada = dobla
        if not getattr(s, "dicho", False):
            s.dicho = True
            if s.acerca > 0.08: s.avisos.append(f"la mano no llegaba a «{s.cosa.name}» por {100 * s.acerca:.0f} cm: se le ha acercado. Si no la quieres ahí, menos `delante`, o menos `baja`")
            if dobla > FA.DOBLA["tope"][0] + 25: s.avisos.append(f"para llevar así «{s.cosa.name}» la muñeca se dobla {dobla:.0f}°: inclínalo con `inclina`, que gira el antebrazo, o menos; o cógelo por otro sitio (`por`, `pulgar`)")

    def _codo(s, R):
        """Hacia dónde va el codo con la mano donde está. Devuelve lo estirado que va el brazo y lo que se dobla la muñeca, en lo peor."""
        t, l, n = s.t, s.l, s.n; Rt, dt = R["torso"][0], R["torso"][1]; dt = np.zeros((n, 3)) if dt is None else dt; H = t.torso + dt + np.einsum("nij,j->ni", Rt, t.hombro[l] - t.torso); m = t.mano[l]; F, N = s.A @ m.f, s.A @ m.n; Z = (1 if l == "R" else -1) * np.cross(F, N); FI = np.arange(-120, 121, 12.0)
        co, codo, p, fl, de, ps = FA._brazo(t, l, H, s.W, F, N, Z, Rt, FI); o = _camino(co); f = np.arange(n); h = _une(MV.alisa(p[f, o], 2.5)); polo = np.array(s.P.rig.data.bones["upper_arm_ik_target." + l].head_local) * s.P.rig.scale[0]; R["upper_arm_ik_target." + l] = (np.tile(np.eye(3), (n, 1, 1)), codo[f, o] + h * 0.30 * t.k - polo)
        L = np.linalg.norm(s.W - H, axis=1) / t.arm; a = slice(0, s.fin); lejos, dobla = float(L[a].max()), float(np.abs(fl[f, o][a] - FA.DOBLA["muneca"][0]).max()); return lejos, dobla

    def monta(s, info):
        """La guía de la mano y la de la cosa, con una clave por fotograma en el mundo."""
        import bpy
        esc = bpy.context.scene; s._guia(info); s.jefe and s._cuelga(info); esc["sostiene"] = json.dumps([*json.loads(esc.get("sostiene", "[]")), s.dice()], ensure_ascii=False)

    def _donde(s, info):
        if info: return info["raiz"], _rot("z", info["h"])
        rig = s.P.rig; return np.tile(np.array(rig.location, float), (s.n, 1)), np.tile(_rot("z", float(np.degrees(rig.rotation_euler.z))), (s.n, 1, 1))

    def _guia(s, info):
        P, l, t = s.P, s.l, s.t; rig = P.rig; z = "" if l == "R" else "_izq"; r = 0.02; e = float(rig.scale[0]); a = P.cosas["Agarre_objeto" + z]; m = t.mano[l]
        ra, Rh = s._donde(info)
        A = Rh @ s.A; W = ra + np.einsum("nij,nj->ni", Rh, s.W); F, N = A @ m.f, A @ m.n; M = AG.guia(l, F, N); C = W - AG.del_empty(t, l, M, r); a.scale = rig.scale; a.rotation_mode = "QUATERNION"; FA._claves(a, f"lleva · {P.id} · {a.name}", (), location=C, rotation_quaternion=MJ._cua(M)); a.location = C[0]; a.rotation_quaternion = MJ._cua(M)[0]
        rig["agarre" + z], rig["radio_objeto" + z], rig["alcance" + z] = 0.0, r / e, float(s.ik[0])
        if info and np.ptp(s.ik): MV.curva(info["bolsa"], f'["alcance{z}"]', 0, s.ik)
        p = rig.pose.bones["upper_arm_parent." + l]
        if not info:                                           # quien no se mueve no tiene curvas: los dedos se le dejan puestos
            for d, nu in s.G.nu.items():
                for j in range(3): h = rig.pose.bones[f"{d}.0{j + 1}.{l}"]; h.rotation_mode = "XYZ"; h.rotation_euler = (np.radians(nu[j][0]) * rig["cierra"], 0.0, np.radians(nu[j][1]))
        if info: p["pole_vector"] = True; "pole_parent" in p and p.__setitem__("pole_parent", 0)

    def _cuelga(s, info):
        """La cosa, de un Empty que va con quien la lleva."""
        import bpy
        ra, Rh = s._donde(info)
        o = bpy.data.objects.new(f"Agarre_sitio · {s.cosa.name}", None); (s.cosa.users_collection or [bpy.context.scene.collection])[0].objects.link(o); o.empty_display_size = 0.04; o.rotation_mode = "QUATERNION"; X = ra + np.einsum("nij,nj->ni", Rh, s.sitio); G = MJ._cua(Rh @ _rot("y", s.gira * s.vuelca)); FA._claves(o, f"lleva · {s.cosa.name}", (), location=X, rotation_quaternion=G); o.location = X[0]; o.rotation_quaternion = G[0]
        s.cosa.parent = o; s.cosa.matrix_parent_inverse.identity()

    def dice(s):
        """Para el revisor y para lo que se aprende: quién lleva qué, hasta cuándo, cómo lo coge y cuánto hubo que corregir."""
        return {"personaje": s.P.id, "lado": s.l, "objeto": s.cosa.name, "que": str(s.cosa.get("que") or s.cosa.name), "hasta": int(s.fin), "tipo": s.tipo, "categoria": s.categoria, "corrige": s.corrige, "muneca": round(float(getattr(s, "forzada", 0.0))), "sabido": bool(getattr(s, "sabido", False)), **({**{k: round(100 * float(s.medido[k]), 2) for k in ("falta", "hondo")}, "antes": {k: round(100 * float(s.antes[k]), 2) for k in ("falta", "hondo")}} if s.medido else {})}


class Reposa(Sostiene):
    """Una mano clavada donde descansa (la mesa, un mostrador, su propio pecho): el sitio lo ha calculado `movimiento.cuerpo_entero`, y aquí se le pone la guía, como a las que llevan algo, para que no se quede en el aire ni se mueva al respirar."""
    def __init__(s, P, lado, n, t): s.P, s.l, s.n, s.t, s.fin, s.avisos, s.W, s.G = P, lado, n, t, n, [], None, None

    def capa(s, R, i):
        q = (i.get("reposa") or {}).get(s.l)
        if q is None or np.max(q[3]) < 0.05: return
        if s.W is None: m = s.t.mano[s.l]; s.W, F, N = (np.asarray(x, float) for x in q[:3]); s.ik = np.asarray(q[3], float); F = _une(F); N = _une(N - (N * F).sum(1, keepdims=True) * F); s.A = np.stack([F, N, np.cross(F, N)], 2) @ np.stack([m.f, m.n, np.cross(m.f, m.n)], 1).T
        s._codo(R)

    def monta(s, info): s.W is not None and s._guia(info)


def las_que_reposan(P, plan, gestos, n, t=None, ocupadas=()):
    """Las manos libres de esa persona que van a descansar en algún sitio."""
    if plan is None or not (float(np.max(plan["mesa"])) > 0 or any(g[0] in ("apoya", "mano_al_pecho") for g in gestos)): return []
    t = t or FA.Talle.de(P.rig); return [Reposa(P, l, n, t) for l in "RL" if l not in ocupadas]


def en_sus_manos(P, cosas, n, t, gestos=(), dice=()):
    """[(cosa, lado, cómo)…] de esa persona, en `Sostiene`. Lo que lleva con las dos viene dos veces seguidas, y la segunda mano va con la primera."""
    r = []
    for cosa, lado, como in cosas:
        antes = next((x for x in r if x.cosa is cosa and x.jefe), None) if como.get("dos") else None; r.append(Sostiene(P, lado, cosa, n, t=t, gestos=gestos, dice=dice, **{**como, "dos": antes if antes is not None else como.get("dos")}))
    return r


def V_limpia(x): return str(x).lower().replace("á", "a").strip()


def _camino(co):
    """De un coste por fotograma y opción, la opción de cada uno, sin saltos."""
    n, K = co.shape; ac = co[0].copy(); vi = np.zeros((n, K), int); D = 6.0 * (np.arange(K)[:, None] - np.arange(K)[None]) ** 2
    for x in range(1, n): z = ac[:, None] + D; vi[x] = z.argmin(0); ac = z.min(0) + co[x]
    o = [int(ac.argmin())]
    for x in range(n - 1, 0, -1): o.append(int(vi[x][o[-1]]))
    return np.array(o[::-1])


def _anima_sitio(o, L):
    """El sitio de una cosa que ya tiene claves de giro, para que gire alrededor de la mano: en su misma acción."""
    a = o.animation_data; b = next(b for y in a.action.layers for t in y.strips for b in t.channelbags if b.slot == a.action_slot); [MV.curva(b, "location", e, L[:, e]) for e in range(3)]
