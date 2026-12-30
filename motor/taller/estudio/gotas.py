"""La lluvia en la ropa, gota a gota: cada una cae donde de verdad da (el cuerpo, un ala de sombrero o un paraguas tapan), la tela se la bebe o rueda por ella, y por donde pasa deja mojado.

- El camino de cada gota se busca una vez, al montar, sobre la prenda ya puesta y en la postura de ese momento: tira la gravedad, y los pliegues la llevan. Va a tirones, pierde agua, y al llegar al
  borde de la prenda gotea. Se guarda en qué punto de la tela está en cada momento, no en qué sitio del mundo: si la persona se mueve, la gota va con ella.
- Lo mojado es un mapa por prenda que guarda EN QUÉ SEGUNDO llega el agua a cada punto, y cuánta. El material lo compara con el reloj: así el rastro aparece justo detrás de la gota, y la mancha crece sola,
  como crece en una tela. Nada de un velo igual para toda la prenda.

No hay simulación que guardar ni que repetir: todo depende del fotograma, y cualquier máquina pinta cualquier trozo."""
import json
import os
import struct
import tempfile
import zlib

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from comun import coloca, coords, lineal, malla, nodos

FPS = 30
PIEZAS = ("arriba", "abajo", "entero", "cosido")
LLUEVE = 950.0          # gotas gordas por metro cuadrado (de cara a la lluvia) y segundo, con la lluvia a tope. Las de verdad son más, pero más chicas: esto moja lo mismo
PASOS, DT = 72, 1 / 12  # lo que se guarda del camino de cada una: seis segundos
TOPE = 500              # las que ruedan, como mucho, por prenda
ANTES = 25.0            # segundos que se da por hecho que llevaba lloviendo si el plano ya empieza con lluvia
CALA = 0.0045           # lo que corre el agua por la tela: metros por raíz de segundo
PREVIO = 4.0            # el reloj del mapa empieza estos segundos antes que el plano: lo que ya venía mojado no brilla como recién caído
GRUPO = "Ropa con gotas"


# ---- los caminos
def _rueda(A, p, n, az, viento, radio, largo, v0):
    """El camino de una gota desde `p`: [(cara, punto, radio)…], cada DT segundos, y si acaba goteando."""
    g = Vector((0.35 * viento[0], 0.35 * viento[1], -1.0)).normalized(); d, hecho, quieta, cae = None, 0.0, 0, False; f = az.uniform(0, 6.28, 3); w = az.uniform(0.35, 0.75, 3); i0 = A.find_nearest(p)[2]; r = [(i0, p.copy(), radio)]
    for k in range(1, PASOS):
        baja = g - n * g.dot(n); s = baja.length
        if n.z < -0.60: cae = True; break                      # por debajo de una manga: se descuelga
        if s < 0.16: break                                     # en llano no rueda: se la bebe la tela
        dirn = baja / s; d = dirn if d is None else (d * 0.40 + dirn * 0.60).normalized()
        tiron = max(0.0, 0.42 + 0.50 * np.sin(w[0] * k + f[0]) + 0.38 * np.sin(2.3 * w[1] * k + f[1])); paso = v0 * s ** 0.5 * tiron * DT
        q, nor, i, _ = A.find_nearest(p + d * paso + d.cross(n) * (0.30 * paso * np.sin(w[2] * k + f[2])))
        if q is None: break
        va = (q - p).length; quieta = quieta + 1 if paso > 1e-4 and va < 0.3 * paso else 0
        if quieta >= 3: cae = True; break                      # no hay más tela hacia abajo: el dobladillo
        hecho += va; p, n = q.copy(), (n * 0.35 + nor * 0.65).normalized()
        if hecho >= largo: break
        r.append((i, p.copy(), radio * (1 - 0.72 * hecho / largo) ** (1 / 3)))
    return r, cae


def _pesos(C, F, cara, p):
    """De qué tres vértices cuelga un punto de una cara de cuatro lados, y cuánto de cada uno."""
    v = F[cara]; mejor = None
    for t in ((0, 1, 2), (0, 2, 3)):
        a, b, c = (C[v[k]] for k in t); u, w, x = b - a, c - a, p - a; uu, uw, ww, xu, xw = u @ u, u @ w, w @ w, x @ u, x @ w; de = max(uu * ww - uw * uw, 1e-18); y, z = (ww * xu - uw * xw) / de, (uu * xw - uw * xu) / de; fuera = max(0, -y, -z, y + z - 1)
        if mejor is None or fuera < mejor[0]: q = np.clip([1 - y - z, y, z], 0, 1); mejor = (fuera, [v[k] for k in t], q / q.sum())
    return mejor[1], mejor[2]


def _cubre(dg, cerca, fuera):
    """Lo que puede tapar la lluvia a los que están en `cerca` (una caja), para tirar rayos: [(árbol, del mundo a su sitio)…]."""
    r, (lo, hi) = [], cerca
    for x in dg.object_instances:
        o = x.object
        if o.type != "MESH" or o.name in fuera or not len(o.data.polygons): continue
        M = np.array(x.matrix_world); q = np.array(o.bound_box) @ M[:3, :3].T + M[:3, 3]
        if (q.max(0) < lo).any() or (q.min(0) > hi).any() or np.ptp(q[:, 2]) > 60: continue
        try: r.append((BVHTree.FromObject(o.original, dg), x.matrix_world.inverted()))
        except (RuntimeError, ValueError, TypeError): pass
    return r


def _tapada(cubre, p, d):
    for A, M in cubre:
        if A.ray_cast(M @ p, (M.to_3x3() @ d).normalized())[0] is not None: return True
    return False


# ---- el mapa: en qué segundo se moja cada punto
def _losetas(F, lado):
    """Un trozo cuadrado del mapa para cada cara, sin solaparse con ningún otro: (texeles por lado, columnas, UV de cada esquina). Los texeles del borde caen justo en el borde de la cara, así que dos
    caras vecinas dan lo mismo en su costura y no se nota la junta. (Las UV de la prenda no valen: las dos mangas comparten las suyas.)"""
    n = int(np.clip(round(lado / 0.0013), 5, 16)); col = int(np.ceil(np.sqrt(len(F)))); S = col * n
    if S > 2048: n = max(3, 2048 // col); S = col * n
    k = np.arange(len(F)); o = np.stack([k % col, k // col], -1) * n + 0.5; e = np.array([(0, 0), (n - 1, 0), (n - 1, n - 1), (0, n - 1)]); return n, col, S, (o[:, None] + e[None]) / S


def _llegadas(P, sucesos):
    """El segundo en que llega el agua a cada texel, y cuánta (de 0 a 1: el borde de una mancha no es un corte). `P`: dónde está cada uno en la tela extendida; `sucesos`: (x, y, z, segundo, radio, hasta dónde cala)."""
    P = P.astype(np.float32); T, Q, C = np.full(len(P), np.inf), np.zeros(len(P)), np.full(len(P), np.inf); E = np.asarray(sucesos, np.float32).reshape(-1, 6)
    trama = 1 + 0.12 * np.sin(P @ np.array([513, 227, 381], np.float32) + 1.6 * np.sin(P @ np.array([211, 397, 303], np.float32)))      # el borde de una mancha nunca es un círculo
    vec = np.array([(a, b, d) for a in (-1, 0, 1) for b in (-1, 0, 1) for d in (-1, 0, 1)]); mas = 0.003; chica = E[:, 5] < 0.0085
    for E in (E[chica], E[~chica]):                            # las manchas chicas y las grandes, cada una con su rejilla: con una sola, por cada gota se miraban cuatro veces más puntos
        if not len(E): continue
        h = (float(E[:, 5].max()) + mas) * 1.15; lo = P.min(0) - 2 * h; c = np.floor((P - lo) / h).astype(np.int64); m = c.max(0) + 3; K = lambda q: (q[..., 0] * m[1] + q[..., 1]) * m[2] + q[..., 2]; k = K(c); orden = np.argsort(k, kind="stable"); ks = k[orden]; ec = np.floor((E[:, :3] - lo) / h).astype(np.int64)
        for i in range(0, len(E), 2500):
            e = E[i:i + 2500]; q = K(np.clip(ec[i:i + 2500, None] + vec[None], 0, m - 1)); a, b = np.searchsorted(ks, q, "left").ravel(), np.searchsorted(ks, q, "right").ravel(); cu = b - a; quien = np.repeat(np.repeat(np.arange(len(e)), 27), cu)
            if not len(quien): continue
            t = orden[np.repeat(a - np.r_[0, np.cumsum(cu)[:-1]], cu) + np.arange(cu.sum())]; d = P[t] - e[quien, :3]; d = np.sqrt((d * d).sum(1)) * trama[t]; r = e[quien, 5]; ok = d < r + mas; d, t, quien, r = d[ok], t[ok], quien[ok], r[ok]
            x = e[quien, 3] + (np.maximum(0.0, d - e[quien, 4]) / CALA) ** 2; dentro = d < r; np.minimum.at(T, t[dentro], x[dentro]); np.minimum.at(C, t, x); np.maximum.at(Q, t, np.clip((1 - d / r) / 0.30, 0, 1))      # (el reloj sigue un par de texeles más allá del borde: si no, al mezclar con un punto que no se moja nunca salía una sierra)
    return np.where(np.isfinite(T), T, C), Q


def _png16(ruta, G):
    """De 16 bits: el reloj del mapa necesita más de 256 momentos. En el rojo, cuándo; en el verde, cuánto; en el azul, lo húmeda que ya venía la zona."""
    h, w = G.shape[:2]; crudo = np.zeros((h, 1 + 6 * w), np.uint8); crudo[:, 1:] = G[::-1].astype(">u2").view(np.uint8).reshape(h, 6 * w); t = lambda n, d: struct.pack(">I", len(d)) + n + d + struct.pack(">I", zlib.crc32(n + d))
    with open(ruta, "wb") as f: f.write(b"\x89PNG\r\n\x1a\n" + t(b"IHDR", struct.pack(">IIBBBBB", w, h, 16, 2, 0, 0, 0)) + t(b"IDAT", zlib.compress(crudo.tobytes(), 6)) + t(b"IEND", b""))


def _humedad(T, Q, F, n, nv):
    """Entre mancha y mancha, una tela que lleva rato bajo la lluvia tampoco está seca. Lo mojada que ya venía cada zona (unos centímetros alrededor), en cada texel. Sin esto, un overol calado parecía de camuflaje."""
    q = (Q * (T <= 0)).reshape(len(F), -1).mean(1)
    if q.max() <= 0: return np.zeros(len(T))
    cu = np.maximum(1, np.bincount(F.ravel(), minlength=nv))
    for _ in range(7): v = np.bincount(F.ravel(), np.repeat(q, 4), nv) / cu; q = v[F].mean(1)
    g = np.linspace(0, 1, n); a, b = np.meshgrid(g, g); c = v[F]; return (c[:, None, None, 0] * (1 - a) * (1 - b) + c[:, None, None, 1] * a * (1 - b) + c[:, None, None, 2] * a * b + c[:, None, None, 3] * (1 - a) * b).ravel()


def _imagen(nombre, T, Q, H, F, n, col, S, total):
    G = np.zeros((S, S, 3), np.uint16); k = np.arange(len(F))
    for e, v in enumerate(((np.where(np.isfinite(T), T, 2 * total) + PREVIO) / (total + PREVIO), Q, H)): A = np.zeros((col, col, n, n), np.uint16); A[k // col, k % col] = np.round(np.clip(v, 0, 1) * 65535).astype(np.uint16).reshape(len(F), n, n); G[..., e] = A.transpose(0, 2, 1, 3).reshape(S, S)
    f, ruta = tempfile.mkstemp(suffix=".png"); os.close(f); _png16(ruta, G); im = bpy.data.images.load(ruta); im.name = nombre; im.colorspace_settings.name = "Non-Color"; im.pack(); im.filepath_raw = "//" + "".join(c if c.isalnum() else "_" for c in nombre) + ".png"; os.unlink(ruta); return im


# ---- el material
def _tela(m, nombre, im, total, base):
    """La tela de la prenda, en copia propia: su grupo «Estado» deja de mojarse por igual y mira el mapa. `base`: lo mojada que ya venía, si alguien lo pidió; None, lo que diga la persona en cada momento."""
    from cambios import clave
    m = m.copy(); m.name = nombre
    for x in [x for x in m.node_tree.nodes if x.type == "GROUP" and x.node_tree and x.node_tree.name.startswith("Estado")]:
        g = x.node_tree.copy(); g.name = GRUPO; x.node_tree = g; n = nodos(g); mo = [a for a in g.nodes if a.type == "ATTRIBUTE" and a.attribute_name == "estado_mojado"]; L = [l for a in mo for s in a.outputs for l in s.links]
        mm = next((s.links[0].to_node for l in L if l.to_node.type == "MAP_RANGE" for s in l.to_node.outputs if s.links and s.links[0].to_node.type == "MATH"), None)
        if not mm: return None                                 # un grupo que no es como lo dejó estados.py: se queda como estaba
        van = [l.to_socket for l in mm.outputs[0].links]
        if base is not None:
            for l in L: q = l.to_socket; g.links.remove(l); q.default_value = base
        re = n("ShaderNodeValue"); re.name = re.label = "Reloj"; clave(re.outputs[0], "default_value", [(0, PREVIO / (total + PREVIO)), (total, 1.0)], "LINEAR"); uv = n("ShaderNodeUVMap", uv_map="agua").outputs[0]; ll = n("ShaderNodeTexImage", image=im, interpolation="Linear", extension="EXTEND", _ent={"Vector": uv}); ll.name = ll.label = "Cuándo llega el agua, y cuánta"; dos = n("ShaderNodeSeparateColor", _ent={"Color": ll.outputs[0]}).outputs
        edad = n("ShaderNodeMath", operation="MULTIPLY", _ent={0: n("ShaderNodeMath", operation="SUBTRACT", _ent={0: re.outputs[0], 1: dos[0]}).outputs[0], 1: total + PREVIO}).outputs[0]; ram = lambda a, b: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": edad, "From Min": a, "From Max": b}).outputs[0]
        por = lambda a, b: n("ShaderNodeMath", operation="MULTIPLY", _ent={0: a, 1: b}).outputs[0]; mas = lambda a, b: n("ShaderNodeMath", operation="MAXIMUM", _ent={0: a, 1: b}).outputs[0]; moja = mas(mas(mm.outputs[0], por(ram(0.0, 0.40), dos[1])), por(dos[2], 0.74))
        for s in van:                                          # las perlitas quietas del grupo no: aquí las gotas son de verdad
            if not (s.node.type == "MATH" and s.node.operation == "MULTIPLY" and any(i.links and i.links[0].from_node.type == "MAP_RANGE" for i in s.node.inputs if i != s)): g.links.new(moja, s)
        # recién pasada, el agua sigue encima y brilla; en un par de segundos la tela se la bebe y queda oscura y casi mate (si no, un traje empapado parecía de charol)
        sal = next(y for y in g.nodes if y.type == "GROUP_OUTPUT").inputs; s, s2 = sal["Rugosidad"], sal["Especular"]; mez = lambda k, a, b: n("ShaderNodeMix", data_type="FLOAT", _ent={"Factor": k, 2: a, 3: b}).outputs[0]; de = n("ShaderNodeMath", operation="MAXIMUM", _ent={0: s.links[0].from_socket, 1: por(moja, 0.56)}).outputs[0]; brilla = por(por(ram(0.0, 0.25), dos[1]), n("ShaderNodeMath", operation="SUBTRACT", _ent={0: 0.75, 1: por(ram(0.8, 3.2), 0.75)}).outputs[0])
        g.links.new(mez(brilla, de, 0.15), s); g.links.new(mez(brilla, mez(moja, s2.links[0].from_socket, 0.36), 0.75), s2); coloca(g)
    return m


def _agua():
    """Una gota: se ve por el borde y por el brillo; por el centro se ve la tela, algo más oscura. El cristal de verdad, con los pocos rebotes de un vídeo, sale negro."""
    if m := bpy.data.materials.get("Gota en la ropa"): return m
    m = bpy.data.materials.new("Gota en la ropa"); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); n = nodos(t); k = n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": n("ShaderNodeLayerWeight", _ent={"Blend": 0.5}).outputs["Facing"], "From Min": 0.30, "From Max": 1.0, "To Min": 0.0, "To Max": 0.30}).outputs[0]
    s = n("ShaderNodeMixShader", _ent={0: k, 1: n("ShaderNodeBsdfTransparent", _ent={"Color": lineal("#d5dde3")}).outputs[0], 2: n("ShaderNodeBsdfDiffuse", _ent={"Color": lineal("#dfe9f0")}).outputs[0]}).outputs[0]; t.links.new(n("ShaderNodeMixShader", _ent={0: n("ShaderNodeFresnel", _ent={"IOR": 1.6}).outputs[0], 1: s, 2: n("ShaderNodeBsdfGlossy", _ent={"Roughness": 0.04}).outputs[0]}).outputs[0], (su := n("ShaderNodeAddShader")).inputs[0])
    # lo que hace que se lea como agua: el punto de cielo que recoge arriba, y la luz que junta abajo como una lente. Con la luz de una tormenta el reflejo solo no llega
    no = n("ShaderNodeNewGeometry").outputs["Normal"]; pt = lambda d, a, b: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": n("ShaderNodeVectorMath", operation="DOT_PRODUCT", _ent={0: no, 1: d}).outputs["Value"], "From Min": a, "From Max": b}).outputs[0]; me = lambda op, a, b: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]
    t.links.new(n("ShaderNodeEmission", _ent={"Color": lineal("#e6eef5"), "Strength": me("ADD", me("MULTIPLY", pt((-0.24, -0.62, 0.75), 0.90, 0.97), 0.55), me("MULTIPLY", pt((0.1, -0.60, -0.79), 0.70, 1.0), 0.07))}).outputs[0], su.inputs[1]); t.links.new(su.outputs[0], n("ShaderNodeOutputMaterial").inputs[0]); coloca(t); return m


# ---- las que se ven rodar
def _grupo():
    """Geometry Nodes: por cada gota, en qué punto de la tela va en este fotograma, hacia dónde y de qué tamaño."""
    if g := bpy.data.node_groups.get("Gotas que ruedan"): return g
    G = bpy.data.node_groups.new("Gotas que ruedan", "GeometryNodeTree"); G.is_modifier = True; E = G.interface.new_socket; E("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); E("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); E("Prenda", in_out="INPUT", socket_type="NodeSocketObject"); E("Gota", in_out="INPUT", socket_type="NodeSocketObject"); E("Cuántas", in_out="INPUT", socket_type="NodeSocketInt")
    n = nodos(G); en = n("NodeGroupInput").outputs; m = lambda op, a, b=0.0, c=None: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b, **({2: c} if c is not None else {})}).outputs[0]; v = lambda op, a, b=(0, 0, 0): n("ShaderNodeVectorMath", operation=op, _ent={0: a, 1: b}).outputs[0]; por = lambda a, k: n("ShaderNodeVectorMath", operation="SCALE", _ent={0: a, "Scale": k}).outputs[0]
    tela = n("GeometryNodeObjectInfo", transform_space="RELATIVE", _ent={"Object": en["Prenda"]}).outputs["Geometry"]; ent = lambda x: n("FunctionNodeFloatToInt", rounding_mode="ROUND", _ent={0: x}).outputs[0]
    def saca(geo, campo, j, tipo): return n("GeometryNodeSampleIndex", data_type=tipo, domain="POINT", clamp=True, _ent={"Geometry": geo, "Value": campo, "Index": j}).outputs[0]
    guardado = lambda nombre, j, tipo="FLOAT": saca(en["Geometry"], n("GeometryNodeInputNamedAttribute", data_type=tipo, _ent={"Name": nombre}).outputs[0], j, tipo)
    pos, nor = n("GeometryNodeInputPosition").outputs[0], n("GeometryNodeInputNormal").outputs[0]
    def en_tela(j, campo):                                     # tres vértices y sus pesos
        w = n("ShaderNodeSeparateXYZ", _ent={"Vector": guardado("pesos", j, "FLOAT_VECTOR")}).outputs; r = None
        for k, q in enumerate("abc"): x = por(saca(tela, campo, guardado("v" + q, j, "INT"), "FLOAT_VECTOR"), w[k]); r = x if r is None else v("ADD", r, x)
        return r
    i0 = m("MULTIPLY", n("GeometryNodeInputIndex").outputs[0], PASOS); t = m("SUBTRACT", n("GeometryNodeInputSceneTime").outputs["Seconds"], 1 / FPS); u = m("DIVIDE", m("SUBTRACT", t, guardado("nace", ent(i0))), DT); ult = guardado("ultimo", ent(i0)); uc = m("MINIMUM", m("MAXIMUM", u, 0.0), ult); k = m("MINIMUM", m("FLOOR", uc), m("MAXIMUM", m("SUBTRACT", ult, 1.0), 0.0)); fr = m("SUBTRACT", uc, k); j, j2 = ent(m("ADD", i0, k)), ent(m("ADD", m("ADD", i0, k), 1.0))
    p, q, N = en_tela(j, pos), en_tela(j2, pos), n("ShaderNodeVectorMath", operation="NORMALIZE", _ent={0: en_tela(j, nor)}).outputs[0]; mez = n("ShaderNodeMix", data_type="VECTOR", _ent={"Factor": fr, 4: p, 5: q}).outputs[1]; r = n("ShaderNodeMix", data_type="FLOAT", _ent={"Factor": fr, 2: guardado("radio", j), 3: guardado("radio", j2)}).outputs[0]
    pasado = m("MULTIPLY", m("MAXIMUM", m("SUBTRACT", m("SUBTRACT", u, ult), 4.0), 0.0), DT); baja = m("MULTIPLY", m("MULTIPLY", m("MULTIPLY", pasado, pasado), 4.9), guardado("gotea", ent(i0)))      # en el borde se queda colgando un momento, y cae
    sitio = v("SUBTRACT", v("ADD", mez, por(N, m("MULTIPLY", r, 0.28))), n("ShaderNodeCombineXYZ", _ent={"Z": baja}).outputs[0]); anda = v("SUBTRACT", q, p); largo = n("ShaderNodeVectorMath", operation="LENGTH", _ent={0: anda}).outputs["Value"]; hacia = v("ADD", anda, (0.0, 0.0, -0.0004))
    viva = m("MULTIPLY", m("GREATER_THAN", u, 0.0), m("LESS_THAN", baja, guardado("suelo", ent(i0)))); r = m("MULTIPLY", r, viva); estira = m("ADD", 1.0, m("MINIMUM", m("MULTIPLY", largo, 90.0), 1.1)); esc = n("ShaderNodeCombineXYZ", _ent={"X": m("MULTIPLY", r, estira), "Y": m("MULTIPLY", r, 0.92), "Z": m("MULTIPLY", r, 0.62)}).outputs[0]
    pu = n("GeometryNodePoints", _ent={"Count": en["Cuántas"], "Position": sitio}).outputs[0]; gi = n("FunctionNodeAxesToRotation", primary_axis="Z", secondary_axis="X", _ent={0: N, 1: hacia}).outputs[0]
    G.links.new(n("GeometryNodeInstanceOnPoints", _ent={"Points": pu, "Instance": n("GeometryNodeObjectInfo", _ent={"Object": en["Gota"]}).outputs["Geometry"], "Rotation": gi, "Scale": esc}).outputs[0], n("NodeGroupOutput").inputs[0]); coloca(G); return G


def _gota(col):
    if o := bpy.data.objects.get("Gota que rueda"): return o
    an, el = np.linspace(0, 2 * np.pi, 10, endpoint=False), np.linspace(-0.5, 0.5, 7) * np.pi; vs = [(np.cos(e) * np.cos(a) * (1.0 if np.cos(a) > 0 else 1.25), np.cos(e) * np.sin(a) * (1 + 0.18 * np.cos(a)), np.sin(e)) for e in el for a in an]      # algo más gorda por delante
    o = malla("Gota que rueda", vs, [(i * 10 + j, i * 10 + (j + 1) % 10, (i + 1) * 10 + (j + 1) % 10, (i + 1) * 10 + j) for i in range(6) for j in range(10)], col, mats=[_agua()]); o.location = (0, 0, -60); o.visible_shadow = False; return o


def _objeto(nombre, col, prenda, D, n_de, gota):
    """Los caminos, guardados en una malla de puntos: PASOS por gota."""
    M = len(D); o = malla(nombre, np.zeros((M * PASOS, 3)), [], col); me = o.data; va, pe, ra, ul, na, ca, su = np.zeros((M, PASOS, 3), np.int32), np.zeros((M, PASOS, 3), np.float32), np.zeros((M, PASOS), np.float32), np.zeros((M, PASOS), np.float32), np.zeros((M, PASOS), np.float32), np.zeros((M, PASOS), np.float32), np.zeros((M, PASOS), np.float32)
    for i, d in enumerate(D):
        k = len(d["v"]); v = n_de[np.array(d["v"])]; va[i, :k], va[i, k:] = v, v[-1]; pe[i, :k], pe[i, k:] = d["w"], d["w"][-1]; r = np.array(d["r"]); r[0] = 0.0; ra[i, :k] = r
        if d["gotea"]: ra[i, k:] = r[-1]
        elif k < PASOS: k += 1                                 # la que se bebe la tela mengua hasta nada; no desaparece
        else: ra[i, -1] = 0.0
        ul[i], na[i], ca[i], su[i] = k - 1, d["t"], d["gotea"], d["suelo"] if d["gotea"] else 1e6
    for n, t, q, x in (("va", "INT", "value", va[..., 0]), ("vb", "INT", "value", va[..., 1]), ("vc", "INT", "value", va[..., 2]), ("pesos", "FLOAT_VECTOR", "vector", pe), ("radio", "FLOAT", "value", ra), ("ultimo", "FLOAT", "value", ul), ("nace", "FLOAT", "value", na), ("gotea", "FLOAT", "value", ca), ("suelo", "FLOAT", "value", su)): me.attributes.new(n, t, "POINT").data.foreach_set(q, x.ravel())
    mo = o.modifiers.new("Gotas", "NODES"); g = _grupo(); mo.node_group = g; ids = {s.name: s.identifier for s in g.interface.items_tree if s.in_out == "INPUT"}; mo[ids["Prenda"]], mo[ids["Gota"]], mo[ids["Cuántas"]] = prenda, gota, M; o.visible_shadow = False; return o


def prendas(rig):
    """Las piezas de tela que lleva puestas y se ven, y a las que se les puede seguir la malla."""
    return [o for o in rig.children_recursive if o.type == "MESH" and not o.hide_render and o.name.split()[0] in PIEZAS and "reposo" in o.data.attributes and {m.type for m in o.modifiers} <= {"ARMATURE", "MASK"} and all(p.loop_total == 4 for p in o.data.polygons)]


def en_ropa(esc, col, gente, lluvia, viento=(0.10, 0.04), semilla=1, base=None, quita=()):
    """Moja la ropa de `gente` ([(nombre, esqueleto)…]) con la lluvia de cada fotograma (`lluvia`, de 0 a 1) y su `viento`. `base`: {nombre: lo mojado que ya venía} de quien lo pidió; quien no esté, llega seco, o
    calado de antes si el plano empieza lloviendo. Devuelve los objetos de las gotas (para que no estorben a las cámaras) y las cuentas de cada prenda."""
    lluvia = np.asarray(lluvia, float); N = len(lluvia); total = N / FPS; hechos, cuentas, base = [], {}, base or {}
    ropa = [(q, r, o) for q, r in gente for o in prendas(r)]
    if not ropa or lluvia.max() <= 0: return hechos, cuentas
    era, fuera = {o: o.hide_viewport for _, r in gente for o in r.children_recursive if o.type == "MESH" and not o.hide_render}, {"Gota", "Salpicadura", "Lluvia", *(getattr(x, "name", x) for x in quita)}; f0 = esc.frame_current; cae = Vector((viento[0], viento[1], -1.0)).normalized(); X = {}
    for o in era: o.hide_viewport = False
    for q, r, o in ropa:                                       # la malla, propia: con su mapa y con el número de cada vértice, para encontrarlos si una máscara quita alguno
        me = o.data.copy(); me.name = f"{o.name} · con gotas"; F = np.empty(len(me.loops), np.int64); me.loops.foreach_get("vertex_index", F); F = F.reshape(-1, 4); R = np.empty(len(me.vertices) * 3); me.attributes["reposo"].data.foreach_get("vector", R); R = R.reshape(-1, 3); lado = float(np.median(np.linalg.norm(R[F[:, 0]] - R[F[:, 1]], axis=1))); n, c, S, uv = _losetas(F, lado)
        act = me.uv_layers.active.name if me.uv_layers.active else None; rn = next((u.name for u in me.uv_layers if u.active_render), None); u = me.uv_layers.new(name="agua", do_init=False); u.uv.foreach_set("vector", uv.astype(np.float32).ravel())
        for y in me.uv_layers: y.active_render = y.name == rn
        if act: me.uv_layers.active = me.uv_layers[act]
        me.attributes.new("numero", "INT", "POINT").data.foreach_set("value", np.arange(len(me.vertices), dtype=np.int32)); o.data = me; X[o] = dict(F=F, R=R, n=n, c=c, S=S, sucesos=[], D=[], van={True: 0, False: 0}, az=np.random.default_rng([semilla, zlib.crc32(f"{q} {o.name.split('.')[0]}".encode())]), pasa=np.cumsum(lluvia) / FPS)
    desde = int(np.argmax(lluvia > 0)); cuantas = int(np.clip(np.ceil((N - desde) / FPS / 1.5), 1, 14)); tramos = np.linspace(desde, N, cuantas + 1).astype(int)
    for a, b in zip(tramos, tramos[1:]):
        esc.frame_set(int((a + b) // 2) + 1 if a else 1); dg = bpy.context.evaluated_depsgraph_get(); B = [np.array(r.matrix_world.translation) for _, r in gente]; caja = (np.min(B, 0) - [1.6, 1.6, -0.6], np.max(B, 0) + [1.6, 1.6, 9.0]); cubre = _cubre(dg, caja, fuera)
        for q, r, o in ropa:
            x = X[o]; e = o.evaluated_get(dg); me = e.to_mesh(); M = np.array(e.matrix_world); C = coords(me.vertices) @ M[:3, :3].T + M[:3, 3]; num = np.empty(len(C), np.int32); me.attributes["numero"].data.foreach_get("value", num); fe = np.empty(len(me.loops), np.int64); me.loops.foreach_get("vertex_index", fe); fe = fe.reshape(-1, 4); e.to_mesh_clear(); x["a"] = np.zeros(len(x["R"]), np.int32); x["a"][num] = np.arange(len(num)); az = x["az"]
            c = C[fe]; nn = np.cross(c[:, 2] - c[:, 0], c[:, 3] - c[:, 1]) / 2; ar = np.linalg.norm(nn, axis=1); nn = nn / np.maximum(ar, 1e-12)[:, None]; da = ar * np.maximum(0.04, -(nn @ np.array(cae))); ley = np.cumsum(da)
            if ley[-1] <= 0: continue
            A = None; lotes = [(int(az.poisson(LLUEVE * ley[-1] * lluvia[a:b].sum() / FPS)), lambda k: np.sort(np.interp(az.uniform(0, 1, k) * lluvia[a:b].sum(), np.r_[0, np.cumsum(lluvia[a:b])], np.arange(a, b + 1) / FPS)), True)]
            if a == 0 and lluvia[0] > 0: lotes.insert(0, (int(az.poisson(LLUEVE * ley[-1] * lluvia[0] * ANTES)), lambda k: -np.sort(az.uniform(0, ANTES, k))[::-1], False))      # venían de estar debajo: mojados aunque ahora los tape un paraguas
            for k, horas, mira in lotes:
                k = min(k, 6000); ca = np.minimum(np.searchsorted(ley, az.uniform(0, ley[-1], k)), len(ley) - 1); s, t = az.uniform(0, 1, (2, k)); P = (c[ca, 0] * ((1 - s) * (1 - t))[:, None] + c[ca, 1] * (s * (1 - t))[:, None] + c[ca, 2] * (s * t)[:, None] + c[ca, 3] * ((1 - s) * t)[:, None]); PR = x["R"][num[fe[ca]]]; PR = PR[:, 0] * ((1 - s) * (1 - t))[:, None] + PR[:, 1] * (s * (1 - t))[:, None] + PR[:, 2] * (s * t)[:, None] + PR[:, 3] * ((1 - s) * t)[:, None]; T = horas(k); gr = az.uniform(0.0017, 0.0036, k)
                rueda = az.uniform(0, 1, k); f = np.clip(np.floor(T * FPS).astype(int), 0, N - 1); calado = 1 - np.exp(-(x["pasa"][f] + (ANTES * lluvia[0] if a == 0 or lluvia[0] > 0 else 0)) / 9.0)
                for i in range(k):
                    N3 = Vector(nn[ca[i]]); p = Vector(P[i])
                    if _tapada(cubre, p + N3 * 0.012 - cae * 0.012, -cae) if mira else N3.z < -0.2: continue
                    x["sucesos"].append((*PR[i], T[i], 1.3 * gr[i], 1.3 * gr[i] + (az.uniform(0.002, 0.008) if mira else az.uniform(0.005, 0.014))))      # la de hace rato ya ha corrido por la tela
                    # la tela seca se la bebe; la que ya está calada no puede, y rueda. Cuanto más de pie, más
                    if rueda[i] > (0.08 + 0.26 * calado[i]) * np.clip(1.25 - N3.z, 0, 1) or N3.z > 0.93 or x["van"][mira] >= (TOPE if mira else 260): continue
                    if A is None: A = BVHTree.FromPolygons(C.tolist(), fe.tolist())
                    x["van"][mira] += 1; cam, gotea = _rueda(A, p, N3, az, viento, gr[i] * az.uniform(0.75, 1.15), az.uniform(0.10, 0.62), az.uniform(0.06, 0.20))
                    if len(cam) < 4: continue
                    VW = [_pesos(C, fe, y, np.array(z)) for y, z, _ in cam]; v = num[np.array([y for y, _ in VW])]; w = np.array([z for _, z in VW]); pr = (x["R"][v] * w[..., None]).sum(1); rad = np.array([z for *_, z in cam]); ti = T[i] + np.arange(len(cam)) * DT
                    va = np.linalg.norm(np.diff(pr, axis=0), axis=1); s = np.r_[0, np.cumsum(va)]; j = np.r_[np.arange(0, s[-1], 0.0022), s[-1]]; s = s + np.arange(len(s)) * 1e-9; x["sucesos"] += np.c_[[np.interp(j, s, pr[:, e]) for e in range(3)] + [np.interp(j, s, ti), 0.9 * np.interp(j, s, rad), 0.9 * np.interp(j, s, rad) + 0.0034]].T.tolist()      # punto a punto, cada dos milímetros: el rastro sale seguido
                    if ti[-1] > 0: x["D"].append(dict(v=v, w=w, r=rad, t=T[i], gotea=float(gotea), suelo=max(0.02, float(cam[-1][1].z - r.matrix_world.translation.z))))
    for q, r, o in ropa:
        x = X[o]; F, R, n = x["F"], x["R"], x["n"]; g = np.linspace(0, 1, n); u, v = np.meshgrid(g, g); c = R[F]; P = (c[:, None, None, 0] * ((1 - u) * (1 - v))[..., None] + c[:, None, None, 1] * (u * (1 - v))[..., None] + c[:, None, None, 2] * (u * v)[..., None] + c[:, None, None, 3] * ((1 - u) * v)[..., None]).reshape(-1, 3)
        T, Q = _llegadas(P, x["sucesos"]); im = _imagen(f"Agua en {q} · {o.name}", T, Q, _humedad(T, Q, F, n, len(R)), F, n, x["c"], x["S"], total); me = o.data
        for i, m in enumerate(me.materials):
            if m and (z := _tela(m, f"{m.name} · {q}, con gotas", im, total, base.get(q, 0.0))): me.materials[i] = z
        if x["D"]: hechos.append(_objeto(f"Gotas de {q} · {o.name}", col, o, x["D"], x["a"], _gota(col)))
        cuentas.setdefault(q, {})[o.name] = {"gotas": len(x["sucesos"]), "ruedan": len(x["D"]), "mojado_al_empezar": round(float((T <= 0).mean()), 3), "mojado_al_acabar": round(float((T <= total).mean()), 3), "mapa": x["S"]}
    for o, v in era.items(): o.hide_viewport = v
    esc.frame_set(f0); esc["gotas"] = json.dumps(cuentas, ensure_ascii=False); return hechos, cuentas
