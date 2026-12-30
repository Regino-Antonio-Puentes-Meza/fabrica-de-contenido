"""El agua, en Blender: la superficie que calculó `agua.py`, su material, el fondo que se moja y las gotas que saltan.

Lo grabado va en dos mallas de puntos que no se pintan («Agua · alturas» y «Agua · lo que lleva»), y unos Geometry Nodes ponen en cada fotograma la superficie donde toca: no hay simulación ni caché que
llevar aparte, viaja dentro del `.blend`, y cada fotograma sale solo de su número. Se toca en Blender: el color, la turbiedad, la espuma y el rizo son números con su nombre en el material."""
import bpy
import numpy as np

import agua as A_
from comun import coloca, coleccion, lineal, malla, nodos, objeto
from movimiento import FPS

DATOS = "Datos del agua"


def _grupo(nombre, *entradas):
    g = bpy.data.node_groups.new(nombre, "GeometryNodeTree"); g.is_modifier = True; g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); return g, nodos(g)


def pon(o, nombre, valores, tipo="FLOAT", donde="POINT"):
    a = o.data.attributes.new(nombre, tipo, donde); a.data.foreach_set("vector" if tipo in ("FLOAT_VECTOR", "FLOAT2") else "value", np.asarray(valores, np.int32 if tipo == "INT" else np.float32).ravel())


def _puntos(nombre, p, **mas):
    """Una malla de puntos sueltos que solo guarda números: ni se ve ni se pinta."""
    me = bpy.data.meshes.new(nombre); me.vertices.add(len(p)); me.vertices.foreach_set("co", np.asarray(p, np.float32).ravel()); o = objeto(nombre, me, coleccion(DATOS)); o.hide_render = o.hide_viewport = False; o.hide_render = True; o.display_type = "BOUNDS"; o.visible_camera = False
    for k, v in mas.items(): pon(o, k, v, "FLOAT_VECTOR")
    return o


class _Lee:
    """Los nodos que leen lo grabado en el fotograma en que está la escena: la altura de cada punto, y lo que arrastra la corriente."""
    def __init__(s, n, A, alt, len_, desde):
        s.n = n; m = s.m = lambda op, a, b=0.0: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]; s.at = lambda k, t="FLOAT": n("GeometryNodeInputNamedAttribute", data_type=t, _ent={"Name": k}).outputs[0]; F = n("GeometryNodeInputSceneTime").outputs["Frame"]; s.f = m("MAXIMUM", m("SUBTRACT", F, float(desde)), 0.0)
        s.t = m("DIVIDE", s.f, float(FPS)); s.A, s.alt, s.len = A, alt, len_

    def _info(s, o): return s.n("GeometryNodeObjectInfo", transform_space="ORIGINAL", _ent={"Object": o}).outputs["Geometry"]

    def _en(s, geo, valor, j): return s.n("GeometryNodeSampleIndex", data_type="FLOAT_VECTOR", domain="POINT", clamp=True, _ent={"Geometry": geo, "Value": valor, "Index": j}).outputs[0]

    def altura(s):
        n, m, A = s.n, s.m, s.A; N = int(A["indice"].max()) + 1; T = len(A["alto"]) - 1; q = m("MINIMUM", m("DIVIDE", s.f, float(A["cada"])), float(T)); q0 = m("FLOOR", q); w = m("SUBTRACT", q, q0); geo = s._info(s.alt); po = n("GeometryNodeInputPosition").outputs[0]; i = s.at("indice", "INT"); r = []
        for k in (q0, m("MINIMUM", m("ADD", q0, 1.0), float(T))):      # de tres en tres: cada punto guarda tres fotogramas, uno en cada coordenada
            j = n("FunctionNodeIntegerMath", operation="MULTIPLY_ADD", _ent={0: n("FunctionNodeFloatToInt", rounding_mode="FLOOR", _ent={0: m("DIVIDE", m("ADD", k, 0.01), 3.0)}).outputs[0], 1: N, 2: i}).outputs[0]; c = m("SUBTRACT", k, m("MULTIPLY", 3.0, m("FLOOR", m("DIVIDE", m("ADD", k, 0.01), 3.0)))); uno = n("ShaderNodeCombineXYZ", _ent={x: m("COMPARE", c, float(e)) for e, x in enumerate("XYZ")})
            for x in uno.inputs: x.links[0].from_node.inputs[2].default_value = 0.3
            r.append(n("ShaderNodeVectorMath", operation="DOT_PRODUCT", _ent={0: s._en(geo, po, j), 1: uno.outputs[0]}).outputs["Value"])
        return n("ShaderNodeMix", data_type="FLOAT", _ent={"Factor": w, 2: r[0], 3: r[1]}).outputs[0]

    def lento(s, cuales=("a", "b")):
        """(dx, dy, espuma) y (dx, dy, mojado), entre los cuatro puntos que hay alrededor y los dos momentos."""
        n, m, A = s.n, s.m, s.A; N = A["lento"].shape[1] * A["lento"].shape[2]; T = len(A["lento"]) - 1; q = m("MINIMUM", m("DIVIDE", s.f, float(A_.DESPACIO)), float(T)); q0 = m("FLOOR", q); w = m("SUBTRACT", q, q0); geo = s._info(s.len); R = {}
        for c in cuales:
            val = n("GeometryNodeInputPosition").outputs[0] if c == "a" else s.at("b", "FLOAT_VECTOR"); dos = []
            for k in (q0, m("MINIMUM", m("ADD", q0, 1.0), float(T))):
                b = n("FunctionNodeIntegerMath", operation="MULTIPLY", _ent={0: n("FunctionNodeFloatToInt", rounding_mode="ROUND", _ent={0: k}).outputs[0], 1: N}).outputs[0]; v = [s._en(geo, val, n("FunctionNodeIntegerMath", operation="ADD", _ent={0: b, 1: s.at(f"c{e}", "INT")}).outputs[0]) for e in range(4)]; me = lambda x, y, k: n("ShaderNodeMix", data_type="VECTOR", _ent={"Factor": s.at(k), 4: x, 5: y}).outputs[1]; dos.append(me(me(v[0], v[1], "cx"), me(v[2], v[3], "cx"), "cy"))
            R[c] = n("ShaderNodeMix", data_type="VECTOR", _ent={"Factor": w, 4: dos[0], 5: dos[1]}).outputs[1]
        return R


def _donde(o, A, js, is_):
    """Apunta en cada punto de la malla a qué cuatro de lo que se guarda despacio mira (`c0`…`c3`) y cuánto de cada uno (`cx`, `cy`). `js`, `is_`: su fila y su columna, con decimales si cae entre dos."""
    M = A_.MENUDO; ny, nx = A["lento"].shape[1:3]; v, u = np.clip(np.asarray(js, float) / M, 0, ny - 1), np.clip(np.asarray(is_, float) / M, 0, nx - 1); j0, i0 = v.astype(int), u.astype(int); j1, i1 = np.minimum(j0 + 1, ny - 1), np.minimum(i0 + 1, nx - 1)
    for e, q in enumerate((j0 * nx + i0, j0 * nx + i1, j1 * nx + i0, j1 * nx + i1)): pon(o, f"c{e}", q, "INT")
    pon(o, "cx", u - i0); pon(o, "cy", v - j0)


def guarda(A):
    """Las dos mallas de números. Solo guarda los puntos por los que alguna vez pasa el agua, y los que los rodean."""
    c = A["alguna"].copy()
    for _ in range(4): d = c.copy(); d[1:] |= c[:-1]; d[:-1] |= c[1:]; d[:, 1:] |= c[:, :-1]; d[:, :-1] |= c[:, 1:]; c = d
    A["cerca"] = c; A["indice"] = np.where(c, np.cumsum(c.ravel()).reshape(c.shape) - 1, -1); H = A["alto"][:, c]; r = -len(H) % 3; H = np.concatenate([H, np.repeat(H[-1:], r, 0)]) if r else H; p = H.reshape(-1, 3, H.shape[1]).transpose(0, 2, 1); L = A["lento"]; L2 = L.reshape(-1, 6); k = len([o for o in coleccion(DATOS).objects if o.name.startswith("Agua · alturas")]); nom = f" {k + 1}" if k else ""
    A["mallas"] = _puntos("Agua · alturas" + nom, p.reshape(-1, 3)), _puntos("Agua · lo que lleva" + nom, L2[:, [0, 1, 4]], b=L2[:, [2, 3, 5]]); return A["mallas"]


def _rejilla(A, cerca):
    """Los puntos y las caras de un trozo de la malla: los que marca `cerca`."""
    ny, nx = cerca.shape; q = cerca[:-1, :-1] & cerca[1:, :-1] & cerca[:-1, 1:] & cerca[1:, 1:]; j, i = np.nonzero(q); usa = np.zeros((ny, nx), bool)
    for a, b in ((0, 0), (0, 1), (1, 0), (1, 1)): usa[j + a, i + b] = True
    ix = np.where(usa, np.cumsum(usa.ravel()).reshape(usa.shape) - 1, -1); f = np.stack([ix[j, i], ix[j, i + 1], ix[j + 1, i + 1], ix[j + 1, i]], 1); js, is_ = np.nonzero(usa); return js, is_, f


def espejo(x, veces):
    """Las líneas `x` de una malla y, a cada lado, `veces` más, vueltas como en un espejo. Devuelve dónde cae cada una, de cuál es copia y si está vuelta (-1) o no (1)."""
    x = np.asarray(x, float); n = len(x) - 1; c = np.arange(-veces * n, (veces + 1) * n + 1); q = np.mod(c, 2 * n); return x[0] + c * (x[-1] - x[0]) / n, np.where(q > n, 2 * n - q, q), np.where(q > n, -1.0, 1.0)


def malla_de(nombre, v, f, col, mats=()):
    """Una malla de cuadros, deprisa: las de aquí tienen decenas de miles."""
    me = bpy.data.meshes.new(nombre); me.vertices.add(len(v)); me.vertices.foreach_set("co", np.asarray(v, np.float32).ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.astype(np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype=np.int32)); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(f), bool)); [me.materials.append(m) for m in mats]; me.validate(); return objeto(nombre, me, col)


def superficie(A, col, mat, nombre="Agua", desde=1):
    """La lámina de agua, que en cada fotograma se pone a su altura. `desde`: el fotograma en que empieza lo grabado."""
    if "mallas" not in A: guarda(A)
    js, is_, f = _rejilla(A, A["cerca"]); o = malla_de(nombre, np.stack([A["x"][is_], A["y"][js], A["alto"][0][js, is_]], 1), f, col, [mat]); pon(o, "indice", A["indice"][js, is_], "INT"); _donde(o, A, js, is_); pon(o, "fondo", A["fondo"][js, is_]); pon(o, "veloz", A["veloz"][js, is_])
    g, n = _grupo(nombre); L = _Lee(n, A, *A["mallas"], desde); m = L.m; z = L.altura(); R = L.lento(); xyz = n("ShaderNodeSeparateXYZ", _ent={"Vector": n("GeometryNodeInputPosition").outputs[0]}).outputs; se = lambda v: n("ShaderNodeSeparateXYZ", _ent={"Vector": v}).outputs; a, b = se(R["a"]), se(R["b"])
    geo = n("NodeGroupInput").outputs[0]; guarda_ = lambda geo, k, v, t: n("GeometryNodeStoreNamedAttribute", data_type=t, domain="POINT", _ent={"Geometry": geo, "Name": k, "Value": v}).outputs[0]
    for e, q in enumerate((a, b)):                             # por dónde va la textura: donde estaba cada trozo de agua cuando empezó su relevo. La tercera coordenada, el tiempo: cambia aunque no corra
        p = m("ADD", m("DIVIDE", L.t, A_.RELEVO), 0.5 * e); geo = guarda_(geo, f"lleva_{'ab'[e]}", n("ShaderNodeCombineXYZ", _ent={"X": m("ADD", m("SUBTRACT", xyz["X"], q["X"]), m("MULTIPLY", m("FLOOR", p), 7.31)), "Y": m("SUBTRACT", xyz["Y"], q["Y"]), "Z": m("ADD", m("MULTIPLY", L.t, 0.22), 5.0 * e)}).outputs[0], "FLOAT_VECTOR")
    p = m("FRACT", m("DIVIDE", L.t, A_.RELEVO)); geo = guarda_(geo, "peso", m("ABSOLUTE", m("SUBTRACT", m("MULTIPLY", p, 2.0), 1.0)), "FLOAT"); geo = guarda_(geo, "espuma", a["Z"], "FLOAT"); geo = guarda_(geo, "hondo", m("SUBTRACT", z, L.at("fondo")), "FLOAT")
    q = n("GeometryNodeSetPosition", _ent={"Geometry": geo, "Position": n("ShaderNodeCombineXYZ", _ent={"X": xyz["X"], "Y": xyz["Y"], "Z": z}).outputs[0]}).outputs[0]; g.links.new(q, n("NodeGroupOutput").inputs[0]); coloca(g); o.modifiers.new("Agua", "NODES").node_group = g; o["agua"] = True; return o


def sigue(P, col, mat, desde=1, lejos=45.0):
    """El cauce, más allá de lo que se calcula: la misma agua, a su nivel y a su velocidad, siguiendo la línea del centro. Lo que se mueve es la textura."""
    T, C, A = P.traza, P.C, P.A; a = P.D["ancho"] / 2; x0, x1, y0, y1 = P.dominio; u0, u1 = (T.P[1] - T.P[0]), (T.P[-1] - T.P[-2]); u0, u1 = u0 / np.linalg.norm(u0), u1 / np.linalg.norm(u1); q = np.arange(0.4, lejos, 0.6)[:, None]; L = np.concatenate([T.P[0] - (u0 * q)[::-1], T.P, T.P[-1] + u1 * q]); l = np.r_[-q[::-1, 0], T.l, T.l[-1] + q[:, 0]]; u = np.gradient(L, axis=0); u /= np.linalg.norm(u, axis=1)[:, None]; w = np.linspace(-1.2, 1.2, 17); X, Y = L[:, :1] - u[:, 1:] * w * a, L[:, 1:] + u[:, :1] * w * a; fu = (X < x0 + 0.02) | (X > x1 - 0.02) | (Y < y0 + 0.02) | (Y > y1 - 0.02); f = np.array([(i * 17 + j, (i + 1) * 17 + j, (i + 1) * 17 + j + 1, i * 17 + j + 1) for i in range(len(L) - 1) for j in range(16) if fu[i:i + 2, j:j + 2].any()])
    me = P.media + C.b; Z = np.zeros_like(X); mo = P.media > 0.04
    for k, i in enumerate(l):                                  # en el borde casa con lo calculado, y se va a su altura en un par de metros
        p = L[k].clip([x0, y0], [x1, y1]); d = float(np.linalg.norm(L[k] - p)); j, i_ = int(round((p[1] - C.y[0]) / C.paso)), int(round((p[0] - C.x[0]) / C.paso)); j, i_ = min(max(j, 1), len(C.y) - 2), min(max(i_, 1), len(C.x) - 2); n0 = float(P.nivel(np.array(i))); _, lb = T.de(p[:1], p[1:]); Z[k] = n0 + ((float(me[j, i_]) - float(P.nivel(lb)[0])) if mo[j, i_] else 0.0) * float(np.exp(-d / 2.5))
    o = malla_de("Agua · más allá", np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1), f, col, [mat]); v = P.D["velocidad"] * np.clip(1 - (w / 1.05) ** 2, 0, 1) ** 0.5; V = u[:, None, :] * v[None, :, None]; pon(o, "corre", np.concatenate([V, np.zeros((*V.shape[:2], 1))], 2), "FLOAT_VECTOR"); pon(o, "hondo", np.maximum(0.0, Z - np.asarray(P.suelo(X, Y)))); pon(o, "veloz", np.broadcast_to(v, X.shape)); pon(o, "espuma", np.zeros(X.size))
    g, n = _grupo("Agua · más allá"); s = _Lee(n, A, None, None, desde); m = s.m; geo = n("NodeGroupInput").outputs[0]; pos = n("GeometryNodeInputPosition").outputs[0]; ve = lambda op, a, b: n("ShaderNodeVectorMath", operation=op, _ent={0: a, 1: b}).outputs[0]
    for e, k in enumerate(("lleva_a", "lleva_b")): p = m("ADD", m("DIVIDE", s.t, A_.RELEVO), 0.5 * e); geo = n("GeometryNodeStoreNamedAttribute", data_type="FLOAT_VECTOR", domain="POINT", _ent={"Geometry": geo, "Name": k, "Value": ve("ADD", ve("SUBTRACT", pos, n("ShaderNodeVectorMath", operation="SCALE", _ent={0: s.at("corre", "FLOAT_VECTOR"), "Scale": m("MULTIPLY", m("FRACT", p), A_.RELEVO)}).outputs[0]), n("ShaderNodeCombineXYZ", _ent={"X": m("MULTIPLY", m("FLOOR", p), 7.31), "Z": m("ADD", m("MULTIPLY", s.t, 0.22), 5.0 * e)}).outputs[0])}).outputs[0]
    geo = n("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="POINT", _ent={"Geometry": geo, "Name": "peso", "Value": m("ABSOLUTE", m("SUBTRACT", m("MULTIPLY", m("FRACT", m("DIVIDE", s.t, A_.RELEVO)), 2.0), 1.0))}).outputs[0]; g.links.new(geo, n("NodeGroupOutput").inputs[0]); coloca(g); o.modifiers.new("Sigue", "NODES").node_group = g; o["agua"] = True; return o


def moja(o, A, js, is_, desde=1):
    """El fondo, o la arena de la orilla, sabe en cada fotograma si está mojado: 1, con agua encima o recién ida; 0,5, húmedo; 0, seco. `js`, `is_`: en qué fila y columna de lo grabado cae cada punto, con decimales (-1, en ninguna)."""
    if "mallas" not in A: guarda(A)
    fuera = np.asarray(js) < 0; _donde(o, A, np.maximum(js, 0), np.maximum(is_, 0)); pon(o, "esta", np.where(fuera, 0.0, 1.0)); g, n = _grupo("Lo que se moja"); L = _Lee(n, A, *A["mallas"], desde); v = n("ShaderNodeSeparateXYZ", _ent={"Vector": L.lento("b")["b"]}).outputs["Z"]
    q = n("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="POINT", _ent={"Geometry": n("NodeGroupInput").outputs[0], "Name": "mojado", "Value": L.m("MULTIPLY", v, L.at("esta"))}).outputs[0]; g.links.new(q, n("NodeGroupOutput").inputs[0]); coloca(g); o.modifiers.new("Se moja", "NODES").node_group = g


# ---- de qué está hecha
def _numero(n, nombre, v): x = n("ShaderNodeValue"); x.name = x.label = nombre; x.outputs[0].default_value = float(v); return x.outputs[0]


def material(nombre, color="#5f6f5a", turbiedad=0.12, espuma=0.6, rizo=0.6, sal=0.0, sol=1.0, aire=0.0):
    """Agua que se ve como agua: refleja más cuanto más de lado se mira, deja ver el fondo tanto como lo clara que sea, y se tiñe con lo honda que está. La luz la atraviesa y dibuja el fondo.
    `rizo`: cuánto se arruga la superficie donde corre. `sal`: cuánto aguanta la espuma en encaje, como la del mar. `aire`: a cuántos metros se pierde en la bruma (0, nunca). No es cristal de verdad: con los pocos rebotes de un vídeo, saldría negra."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); n = nodos(t); L = t.links.new; ma = lambda op, a, b=0.0: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]; ram = lambda x, a, b, c=0.0, d=1.0: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": x, "From Min": a, "From Max": b, "To Min": c, "To Max": d}).outputs[0]
    at = lambda k, s="Fac": n("ShaderNodeAttribute", attribute_name=k).outputs[s]; va, vb, pe = at("lleva_a", "Vector"), at("lleva_b", "Vector"), at("peso"); mez = lambda x, y: n("ShaderNodeMix", data_type="FLOAT", _ent={"Factor": pe, 2: x, 3: y}).outputs[0]; dos = lambda f: mez(f(va), f(vb)); hondo = n("ShaderNodeClamp", _ent={"Value": at("hondo"), "Min": 0.0, "Max": 30.0}).outputs[0]; veloz = at("veloz")
    li = np.array(lineal(color)[:3]); su = float(np.clip((turbiedad - 0.45) / 0.35, 0, 1)); enc = 0.46 - 0.34 * su; blanco = (1 - su) * np.array([0.80, 0.82, 0.82]) + su * (0.14 + 0.36 * li / max(li.max(), 1e-3))      # la espuma de un agua sucia es sucia, y va a grumos: el encaje es del mar
    rz = _numero(n, "Cuánto se riza", rizo); tur = _numero(n, "Turbiedad", turbiedad); esp = _numero(n, "Cuánta espuma", espuma)
    # la superficie: dos tamaños de rizo que se van con la corriente, más vivos donde corre y nada donde solo es una película
    ru = lambda e, d, dis=0.0: dos(lambda v: n("ShaderNodeTexNoise", _ent={"Vector": v, "Scale": e, "Detail": d, "Roughness": 0.55, "Distortion": dis}).outputs[0]); gr, fi = ru(3.6, 3.0, 0.4), ru(15.0, 3.0); viv = ma("MULTIPLY", rz, ma("ADD", 0.16, ma("MULTIPLY", ram(veloz, 0.05, 1.6), 0.95))); viv = ma("MULTIPLY", viv, ram(hondo, 0.0, 0.10, 0.12, 1.0)); alt = ma("ADD", ma("MULTIPLY", gr, 0.060), ma("MULTIPLY", fi, 0.016)); no = n("ShaderNodeBump", _ent={"Strength": ma("MINIMUM", viv, 1.0), "Distance": 1.0, "Height": alt}).outputs[0]
    # cuánta agua atraviesa la mirada: más que lo honda que está, si se mira de lado
    geo = n("ShaderNodeNewGeometry").outputs; c = ma("ABSOLUTE", n("ShaderNodeVectorMath", operation="DOT_PRODUCT", _ent={0: geo["Incoming"], 1: geo["Normal"]}).outputs["Value"]); cr = ma("SQRT", ma("SUBTRACT", 1.0, ma("MULTIPLY", ma("SUBTRACT", 1.0, ma("MULTIPLY", c, c)), 0.565))); largo = ma("DIVIDE", hondo, cr)
    base = np.exp(-(0.25 + (1 - li / max(li.max(), 1e-3)) * 1.5 + (1 - li) * 0.5)); tinte = n("ShaderNodeGamma", _ent={"Color": (*base, 1.0), "Gamma": ma("MULTIPLY", largo, ma("ADD", 0.55, ma("MULTIPLY", tur, 6.0)))}).outputs[0]; tapa = ma("SUBTRACT", 1.0, ma("EXPONENT", ma("MULTIPLY", largo, ma("SUBTRACT", ma("MULTIPLY", ma("POWER", tur, 1.5), -16.0), 0.30))))
    # la luz que pasa: con el rizo se junta en líneas que bailan sobre el fondo
    vo = lambda v: n("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", voronoi_dimensions="3D", _ent={"Vector": n("ShaderNodeVectorMath", operation="ADD", _ent={0: n("ShaderNodeVectorMath", operation="MULTIPLY", _ent={0: v, 1: (1, 1, 6.0)}).outputs[0], 1: n("ShaderNodeVectorMath", operation="SCALE", _ent={0: n("ShaderNodeTexNoise", _ent={"Vector": v, "Scale": 4.0, "Detail": 1.0}).outputs["Color"], "Scale": 0.16}).outputs[0]}).outputs[0], "Scale": 5.5}).outputs["Distance"]; lin = ram(dos(vo), 0.16, 0.0); hay = ma("MULTIPLY", ram(hondo, 0.02, 0.16), _numero(n, "Luz que baila en el fondo", sol * (1 - turbiedad))); baila = ma("ADD", ma("SUBTRACT", 1.0, ma("MULTIPLY", hay, 0.34)), ma("MULTIPLY", ma("MULTIPLY", lin, lin), ma("MULTIPLY", hay, 2.1)))
    pasa = n("ShaderNodeVectorMath", operation="SCALE", _ent={0: tinte, "Scale": ma("MULTIPLY", baila, ma("SUBTRACT", 1.0, ma("MULTIPLY", tapa, 0.75)))}).outputs[0]
    lp = n("ShaderNodeLightPath").outputs; so = ma("MAXIMUM", lp["Is Shadow Ray"], lp["Is Diffuse Ray"]); den = n("ShaderNodeBsdfRefraction", _ent={"Color": tinte, "Roughness": 0.0, "IOR": 1.33, "Normal": no}).outputs[0]; ba = n("ShaderNodeBsdfDiffuse", _ent={"Color": lineal(color), "Normal": no}).outputs[0]; cu = n("ShaderNodeMixShader", _ent={0: tapa, 1: den, 2: ba}).outputs[0]; fino = at("fino"); cu = n("ShaderNodeMixShader", _ent={0: fino, 1: cu, 2: n("ShaderNodeMixShader", _ent={0: 0.72, 1: ba, 2: n("ShaderNodeBsdfTranslucent", _ent={"Color": (*np.clip(li / max(li.max(), 1e-3) * 0.9 + 0.06, 0, 1), 1.0), "Normal": no}).outputs[0]}).outputs[0]}).outputs[0]      # `fino`: una lámina con el sol detrás, como el labio de una ola: se enciende
    ref = n("ShaderNodeBsdfGlossy", _ent={"Color": (1, 1, 1, 1), "Roughness": 0.045, "Normal": no}).outputs[0]; ag = n("ShaderNodeMixShader", _ent={0: n("ShaderNodeFresnel", _ent={"IOR": 1.33, "Normal": no}).outputs[0], 1: cu, 2: ref}).outputs[0]
    # la espuma: donde hay mucha, tapa; donde queda poca, un encaje de burbujas que se abre
    ce = dos(lambda v: n("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", voronoi_dimensions="2D", _ent={"Vector": n("ShaderNodeVectorMath", operation="ADD", _ent={0: v, 1: n("ShaderNodeVectorMath", operation="SCALE", _ent={0: n("ShaderNodeTexNoise", _ent={"Vector": v, "Scale": 5.0, "Detail": 2.0}).outputs["Color"], "Scale": 0.20}).outputs[0]}).outputs[0], "Scale": 7.0 - 2.0 * sal}).outputs["Distance"]); me = ru(34.0, 3.0); gd = ru(0.55 if sal else 1.6, 5.0, 0.6); md = ru(2.6, 4.0, 0.8); di = ma("ADD", ma("ADD", 0.5 * (0.46 - enc) + 0.10 * su, ma("MULTIPLY", ram(ce, 0.0, 0.32), enc)), ma("ADD", ma("MULTIPLY", me, 0.30), ma("ADD", ma("MULTIPLY", ram(gd, 0.34, 0.66), 0.42), ma("MULTIPLY", ram(md, 0.34, 0.66), 0.30)))); f = ma("MULTIPLY", at("espuma"), ma("ADD", 0.55, ma("MULTIPLY", esp, 1.05))); hayf = n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": f, "From Min": ma("SUBTRACT", di, 0.10), "From Max": ma("ADD", di, 0.22)}).outputs[0]; hayf = ma("MULTIPLY", hayf, ram(f, 0.02, 0.12))
    # no es nieve: donde es fina deja ver el agua que tiene debajo, y tiene surcos y bultos de todos los tamaños
    esco = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": ram(ma("SUBTRACT", f, di), 0.05, 0.75), 6: (*(0.34 * (1 - 0.6 * su) + 0.35 * li), 1.0), 7: (*blanco, 1.0)}).outputs[2]; bul = ma("ADD", ma("MULTIPLY", me, 0.008), ma("ADD", ma("MULTIPLY", md, 0.10), ma("ADD", ma("MULTIPLY", ram(ce, 0.0, 0.25), -0.012), ma("MULTIPLY", hayf, 0.012)))); bl = n("ShaderNodeBsdfDiffuse", _ent={"Color": esco, "Normal": n("ShaderNodeBump", _ent={"Strength": 0.9, "Distance": 1.0, "Height": bul}).outputs[0]}).outputs[0]; todo = n("ShaderNodeMixShader", _ent={0: ma("MULTIPLY", hayf, 0.94), 1: ag, 2: bl}).outputs[0]
    tr = n("ShaderNodeBsdfTransparent", _ent={"Color": n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": ma("MULTIPLY", hayf, ma("SUBTRACT", 0.7, ma("MULTIPLY", fino, 0.35))), 6: pasa, 7: (0.25, 0.25, 0.25, 1)}).outputs[2]}).outputs[0]
    todo = n("ShaderNodeMixShader", _ent={0: ma("MULTIPLY", ram(hondo, 0.0, 0.012, 1.0, 0.0), ma("SUBTRACT", 1.0, hayf)), 1: todo, 2: n("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0]      # donde se acaba, la lámina se desvanece: cortada por los cuadros de las dos mallas dejaba un canto recto sobre la arena
    if aire: todo = n("ShaderNodeMixShader", _ent={0: ma("SUBTRACT", 1.0, ma("EXPONENT", ma("DIVIDE", ma("MULTIPLY", n("ShaderNodeCameraData").outputs["View Distance"], -1.0), _numero(n, "Metros de bruma", aire)))), 1: todo, 2: n("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0]
    L(n("ShaderNodeMixShader", _ent={0: so, 1: todo, 2: tr}).outputs[0], n("ShaderNodeOutputMaterial").inputs[0]); coloca(t); return m


def turbia(nombre, color="#6d5a41", lluvia=0.0, clara=0.35):
    """El agua de un hoyo o de un charco: poca, revuelta y casi quieta. Deja ver el fondo solo por la orilla, refleja el cielo y, si llueve, tiembla con cada gota. No necesita nada grabado."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); n = nodos(t); L = t.links.new; ma = lambda op, a, b=0.0: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]; co = n("ShaderNodeTexCoord").outputs["Object"]; re = _numero(n, "Reloj", 0.0); k = re.node; to = bpy.context.scene.frame_end
    for f, v in ((1, 0.0), (to + 1, to / FPS)): k.outputs[0].default_value = v; k.outputs[0].keyframe_insert("default_value", frame=f)
    for c in t.animation_data.action.fcurves: [setattr(p, "interpolation", "LINEAR") for p in c.keyframe_points]
    ru = lambda e, v, d=2.0: n("ShaderNodeTexNoise", noise_dimensions="4D", _ent={"Vector": co, "W": ma("MULTIPLY", re, v), "Scale": e, "Detail": d}).outputs[0]; al = ma("ADD", ma("MULTIPLY", ru(9.0, 0.35), 0.010), ma("MULTIPLY", ru(38.0, 0.9), 0.0016))
    if lluvia:                                                 # cada gota, su anillo, que se abre y se va: dos tandas que se turnan
        for i, s in enumerate((0.0, 0.5)): ti = ma("ADD", ma("MULTIPLY", re, 1.7), s + 3.1 * i); vo = n("ShaderNodeTexVoronoi", voronoi_dimensions="4D", _ent={"Vector": co, "W": ma("MULTIPLY", ma("FLOOR", ti), 13.7), "Scale": 13.0}).outputs["Distance"]; ed = ma("FRACT", ti); x = ma("SUBTRACT", vo, ma("MULTIPLY", ed, 0.55)); al = ma("ADD", al, ma("MULTIPLY", ma("MULTIPLY", ma("SINE", ma("MULTIPLY", x, 55.0)), ma("EXPONENT", ma("MULTIPLY", ma("MULTIPLY", x, x), -260.0))), ma("MULTIPLY", ma("SUBTRACT", 1.0, ed), 0.0030 * lluvia)))
    no = n("ShaderNodeBump", _ent={"Strength": 0.75, "Distance": 1.0, "Height": al}).outputs[0]; li = np.array(lineal(color)[:3]); ba = n("ShaderNodeBsdfDiffuse", _ent={"Color": (*li, 1.0), "Normal": no}).outputs[0]; tr = n("ShaderNodeBsdfTransparent", _ent={"Color": (*np.clip(li * 1.9 + 0.12, 0, 1), 1.0)}).outputs[0]; cu = n("ShaderNodeMixShader", _ent={0: 1 - clara, 1: tr, 2: ba}).outputs[0]
    L(n("ShaderNodeMixShader", _ent={0: n("ShaderNodeFresnel", _ent={"IOR": 1.33, "Normal": no}).outputs[0], 1: cu, 2: n("ShaderNodeBsdfGlossy", _ent={"Roughness": 0.05, "Normal": no}).outputs[0]}).outputs[0], n("ShaderNodeOutputMaterial").inputs[0]); coloca(t); return m


def horizonte(esc, alto=0.13):
    """Donde el cielo toca el mar no hay nubes dibujadas, sino aire: el color de esa parte del cielo, liso. Sin esto, las nubes de un cielo hecho con nodos se estiran al llegar abajo como un telón."""
    if not esc.world or not esc.world.node_tree: return
    m = esc.world.node_tree; n = nodos(m); fo = next(x for x in m.nodes if x.type == "BACKGROUND"); i = fo.inputs["Color"]
    if not i.links: return
    c = i.links[0].from_socket; z = n("ShaderNodeSeparateXYZ", _ent={"Vector": n("ShaderNodeTexCoord").outputs["Generated"]}).outputs["Z"]; ra = [x for x in m.nodes if x.type == "VALTORGB"]; e = [q.color[:3] for x in ra for q in x.color_ramp.elements][:4]; nu = float(np.clip((esc.world.get("nubes", 0.5) - 0.5) / 0.5, 0, 1)); me = (1 - nu) * np.mean([e[0], *e[2:4]], 0) + nu * np.mean([0.45 * np.array(e[0]), *e[2:4]], 0) if len(e) >= 4 else np.array(e[0] if e else (0.5, 0.55, 0.6)); m.links.new(n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": z, "From Min": 0.0, "From Max": alto}).outputs[0], 6: (*me, 1.0), 7: c}).outputs[2], i); coloca(m)


def material_gota(blanca=False):
    """Una gota en el aire: casi toda reflejo y luz que la atraviesa. `blanca`: la que arranca el mar al romper: agua llena de aire, que no deja ver lo de detrás."""
    nom = "Gota de mar" if blanca else "Gota que salta"
    if m := bpy.data.materials.get(nom): return m
    m = bpy.data.materials.new(nom); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); n = nodos(t); f = n("ShaderNodeLayerWeight", _ent={"Blend": 0.45}).outputs["Facing"]; cl = n("ShaderNodeMixShader", _ent={0: 0.45 if blanca else 0.2, 1: n("ShaderNodeBsdfDiffuse", _ent={"Color": lineal("#f4f7f8")}).outputs[0], 2: n("ShaderNodeBsdfTranslucent", _ent={"Color": lineal("#f4f7f8")}).outputs[0]}).outputs[0]
    q = n("ShaderNodeMixShader", _ent={0: 0.62, 1: n("ShaderNodeBsdfTransparent").outputs[0], 2: cl}).outputs[0] if blanca else n("ShaderNodeMixShader", _ent={0: n("ShaderNodeMapRange", _ent={"Value": f, "From Min": 0.2, "From Max": 1.0, "To Min": 0.22, "To Max": 0.72}).outputs[0], 1: n("ShaderNodeBsdfTransparent", _ent={"Color": lineal("#e4ecef")}).outputs[0], 2: cl}).outputs[0]
    t.links.new(n("ShaderNodeMixShader", _ent={0: n("ShaderNodeFresnel", _ent={"IOR": 1.33 if blanca else 1.5}).outputs[0], 1: q, 2: n("ShaderNodeBsdfGlossy", _ent={"Roughness": 0.25 if blanca else 0.08}).outputs[0]}).outputs[0], n("ShaderNodeOutputMaterial").inputs[0]); coloca(t); return m


# ---- las gotas
def _racimos(mat, cuantos=4):
    """Lo que levanta el mar al romper no son bolas, sino agua hecha pedazos: unos puñados distintos, cada uno con muchas gotas menudas y unas pocas gordas, más juntas en medio. Miden alrededor de 1 de radio."""
    nom = "Racimos de " + mat.name.lower()
    if c := bpy.data.collections.get(nom): return c
    c = bpy.data.collections.new(nom); V = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float); F = np.array([(i, j, k) if x * y * z > 0 else (j, i, k) for i, x in ((0, 1), (1, -1)) for j, y in ((2, 1), (3, -1)) for k, z in ((4, 1), (5, -1))])      # de un par de píxeles: con ocho caras sobra
    for i in range(cuantos):
        az = np.random.default_rng(70 + i); n = 130; p = az.normal(0, 1, (n, 3)) * [0.36, 0.36, 0.62]; r = 0.012 + 0.048 * az.uniform(0, 1, n) ** 5; e = az.uniform(0.8, 1.25, (n, 3)); malla(f"Racimo {i}", (V[None] * (r[:, None] * e)[:, None] + p[:, None]).reshape(-1, 3).tolist(), (F[None] + (np.arange(n) * len(V))[:, None, None]).reshape(-1, 3).tolist(), c, mats=[mat])
    return c


def gotas(Q, col, nombre="Gotas que saltan", viento=(0.0, 0.0), desde=1, estira=0.10, blanca=False):
    """Todas las gotas en un objeto: un punto cada una con dónde nace, con qué velocidad y cuándo cae. Nacen de nada y crecen al salir del agua, y se van al volver a ella: ninguna aparece ni desaparece a la vista. Pegada a la cámara ninguna es una bola. `blanca`: las del mar que rompe, y cada
    punto es un racimo de gotas que se abre según vuela."""
    if not Q or not len(Q["t0"]): return None
    mat = material_gota(blanca); fo = mat.name + " (forma)"; bola = bpy.data.objects.get(fo)
    if not bola and not blanca:
        import bmesh
        me = bpy.data.meshes.new(fo); b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=2, radius=1.0); b.to_mesh(me); b.free(); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.materials.append(mat); bola = objeto(fo, me, coleccion(DATOS)); bola.hide_render = True; bola.location = (0, 0, -40)
    o = malla(nombre, Q["p"], [], col); [pon(o, k, Q[a]) for k, a in (("nace", "t0"), ("cae", "t1"), ("talla", "r"), ("frena", "T"))]; pon(o, "sale", Q["v"], "FLOAT_VECTOR"); g, n = _grupo(nombre); m = lambda op, a, b=0.0: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]; ve = lambda op, a, b: n("ShaderNodeVectorMath", operation=op, _ent={0: a, 1: b}).outputs[0]; por = lambda a, k: n("ShaderNodeVectorMath", operation="SCALE", _ent={0: a, "Scale": k}).outputs[0]; at = lambda k, t="FLOAT": n("GeometryNodeInputNamedAttribute", data_type=t, _ent={"Name": k}).outputs[0]
    t = m("DIVIDE", m("SUBTRACT", n("GeometryNodeInputSceneTime").outputs["Frame"], float(desde)), float(FPS)); e = m("SUBTRACT", t, at("nace")); viva = n("FunctionNodeBooleanMath", operation="AND", _ent={0: n("FunctionNodeCompare", data_type="FLOAT", operation="GREATER_THAN", _ent={0: e, 1: 0.0}).outputs[0], 1: n("FunctionNodeCompare", data_type="FLOAT", operation="LESS_THAN", _ent={0: t, 1: at("cae")}).outputs[0]}).outputs[0]
    pu = n("GeometryNodeMeshToPoints", _ent={"Mesh": n("NodeGroupInput").outputs[0], "Selection": viva}).outputs[0]; T = at("frena"); vi = n("ShaderNodeCombineXYZ", _ent={"X": float(viento[0]), "Y": float(viento[1]), "Z": m("MULTIPLY", T, -A_.G)}).outputs[0]; ex = n("ShaderNodeMath", operation="EXPONENT", _ent={0: m("DIVIDE", m("MULTIPLY", e, -1.0), T)}).outputs[0]; dv = ve("SUBTRACT", at("sale", "FLOAT_VECTOR"), vi)
    pos = ve("ADD", n("GeometryNodeInputPosition").outputs[0], ve("ADD", por(vi, e), por(dv, m("MULTIPLY", T, m("SUBTRACT", 1.0, ex))))); vel = ve("ADD", vi, por(dv, ex)); ra = n("ShaderNodeVectorMath", operation="LENGTH", _ent={0: vel}).outputs["Value"]; cam = n("GeometryNodeObjectInfo", transform_space="RELATIVE", _ent={"Object": n("GeometryNodeInputActiveCamera").outputs[0]}).outputs["Location"]; lej = n("ShaderNodeVectorMath", operation="DISTANCE", _ent={0: pos, 1: cam}).outputs["Value"]; tam = m("MULTIPLY", m("MINIMUM", m("MAXIMUM", at("talla"), m("MULTIPLY", lej, 0.0011)), m("MULTIPLY", lej, 0.0045)), m("MULTIPLY", n("ShaderNodeMapRange", _ent={"Value": e, "From Min": 0.0, "From Max": 0.05}).outputs[0], n("ShaderNodeMapRange", _ent={"Value": m("SUBTRACT", at("cae"), t), "From Min": 0.0, "From Max": 0.03}).outputs[0]))
    la = m("ADD", 1.0, m("MULTIPLY", ra, estira)); an = m("DIVIDE", 1.0, m("SQRT", la)); gi = n("FunctionNodeAlignRotationToVector", axis="Z", _ent={"Vector": vel}).outputs[0]; que = {} if blanca else {"Instance": n("GeometryNodeObjectInfo", _ent={"Object": bola, "As Instance": True}).outputs["Geometry"]}
    if blanca:                                                 # cada uno, el suyo y vuelto a su manera; y según vuela, se deshace
        pon(o, "suerte", np.random.default_rng(len(Q["t0"])).uniform(0, 1, len(Q["t0"]))); su = at("suerte"); tam = m("MULTIPLY", tam, m("MULTIPLY", 3.4, m("ADD", 0.55, m("MULTIPLY", 1.15, m("MINIMUM", e, 1.6))))); gi = n("FunctionNodeRotateRotation", rotation_space="LOCAL", _ent={0: gi, 1: n("FunctionNodeAxisAngleToRotation", _ent={"Axis": (0, 0, 1), "Angle": m("MULTIPLY", su, 44.0)}).outputs[0]}).outputs[0]
        que = {"Instance": n("GeometryNodeCollectionInfo", _ent={"Collection": _racimos(mat), "Separate Children": True, "Reset Children": True}).outputs[0], "Pick Instance": True, "Instance Index": n("FunctionNodeFloatToInt", rounding_mode="FLOOR", _ent={0: m("MULTIPLY", m("FRACT", m("MULTIPLY", su, 13.0)), 3.999)}).outputs[0]}
    i = n("GeometryNodeInstanceOnPoints", _ent={"Points": n("GeometryNodeSetPosition", _ent={"Geometry": pu, "Position": pos}).outputs[0], **que, "Rotation": gi, "Scale": por(n("ShaderNodeCombineXYZ", _ent={"X": an, "Y": an, "Z": la}).outputs[0], tam)}).outputs[0]; g.links.new(i, n("NodeGroupOutput").inputs[0]); coloca(g); o.modifiers.new("Gotas", "NODES").node_group = g; o["gotas"] = True; return o


def _material_rocio():
    """El agua pulverizada que queda en el aire donde rompe una ola: un jirón blanco, roto por los bordes, que nace espeso y se aclara con la edad."""
    nom = "Rocío de mar"
    if m := bpy.data.materials.get(nom): return m
    m = bpy.data.materials.new(nom); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); n = nodos(t); ma = lambda op, a, b=0.0: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]; ram = lambda x, a, b: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": x, "From Min": a, "From Max": b}).outputs[0]
    s = n("ShaderNodeAttribute", attribute_name="sitio").outputs["Vector"]; su, ed = (n("ShaderNodeAttribute", attribute_type="INSTANCER", attribute_name=k).outputs["Fac"] for k in ("suerte", "edad")); ru = lambda e, d: n("ShaderNodeTexNoise", noise_dimensions="4D", _ent={"Vector": s, "W": ma("MULTIPLY", su, 97.0), "Scale": e, "Detail": d, "Roughness": 0.62}).outputs[0]; r = n("ShaderNodeVectorMath", operation="LENGTH", _ent={0: s}).outputs["Value"]
    a = ma("MULTIPLY", ram(ma("ADD", r, ma("MULTIPLY", ma("SUBTRACT", 0.5, ru(1.5, 5.0)), 1.7)), 0.92, 0.15), ma("ADD", 0.35, ma("MULTIPLY", 0.65, ram(ru(7.0, 4.0), 0.36, 0.72)))); a = ma("MULTIPLY", a, ma("MULTIPLY", 0.62, ma("MULTIPLY", ram(ed, 0.0, 0.10), ma("POWER", ma("SUBTRACT", 1.0, ed), 1.4)))); bl = lineal("#eef3f5")
    t.links.new(n("ShaderNodeMixShader", _ent={0: a, 1: n("ShaderNodeBsdfTransparent").outputs[0], 2: n("ShaderNodeMixShader", _ent={0: 0.5, 1: n("ShaderNodeBsdfDiffuse", _ent={"Color": bl}).outputs[0], 2: n("ShaderNodeBsdfTranslucent", _ent={"Color": bl}).outputs[0]}).outputs[0]}).outputs[0], n("ShaderNodeOutputMaterial").inputs[0]); coloca(t); return m


def _sin_apilar(p, v, t0, dura, talla, vi, T, tope=7):
    """Cuáles de los jirones se quedan para que, desde ningún lado, se junten más de `tope` uno delante de otro: con más no se ve más niebla, y el que pinta, que solo atraviesa 16, deja un hueco negro. Entre un momento y otro llegan a juntarse el doble: de ahí el tope."""
    van = []; R = lambda j, t: (lambda e: (p[j] + vi * e[:, None] + (v[j] - vi) * T * (1 - np.exp(-e / T))[:, None], talla[j] * (0.35 + 1.5 * np.sqrt(np.clip(e / dura[j], 0, 1))), (e > 0) & (e < dura[j])))(np.atleast_1d(t - t0[j])); lados = [np.array([np.cos(a), np.sin(a)]) for a in np.radians([0, 45, 90, 135])]
    for i in range(len(p)):
        bien = True
        for f in (0.08, 0.25, 0.45, 0.65, 0.88) if van else ():
            t = t0[i] + f * dura[i]; q, r, _ = R(np.array([i]), t); Pj, rj, ok = R(np.array(van), t); d = Pj - q
            if any(((np.hypot(d @ np.r_[l, 0], d[:, 2]) < 0.75 * rj) & ok).sum() >= tope for l in lados): bien = False; break
        if bien: van.append(i)
    return np.array(van, int)


def rocio(Q, col, viento=(0.0, 0.0), desde=1, semilla=5, nombre="Rocío que se lleva el viento"):
    """La nube de agua pulverizada que levanta una ola al romper contra algo: jirones siempre de cara a la cámara que salen con las gotas más altas, crecen, los lleva el viento y se deshacen en unos segundos. `Q`: esas gotas."""
    if not Q or not len(Q["t0"]): return None
    sube = Q["v"][:, 2]; m = np.flatnonzero(sube > max(2.4, np.percentile(sube, 70)))
    if len(m) < 40: return None
    az = np.random.default_rng(semilla); w = sube[m] ** 2; i = az.choice(m, min(len(m), int(np.clip(len(m) / 30, 12, 900))), False, w / w.sum()); T = 0.75; dura, talla = az.uniform(1.5, 3.4, len(i)), az.uniform(0.45, 0.9, len(i)) * (0.55 + 0.07 * sube[i]); vi = np.array([0.9 * viento[0], 0.9 * viento[1], -0.45])
    k = _sin_apilar(Q["p"][i], Q["v"][i] * 0.85, Q["t0"][i], dura, talla, vi, T); i, dura, talla = i[k], dura[k], talla[k]; k = len(i); hoja = bpy.data.objects.get("Jirón de rocío")
    if not hoja: c = bpy.data.collections.new("Jirones de rocío"); v = [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)]; hoja = malla("Jirón de rocío", v, [(0, 1, 2, 3)], c, mats=[_material_rocio()]); pon(hoja, "sitio", v, "FLOAT_VECTOR"); hoja.visible_shadow = False
    o = malla(nombre, Q["p"][i], [], col); [pon(o, a, x) for a, x in (("nace", Q["t0"][i]), ("dura", dura), ("suerte", az.uniform(0, 1, k)), ("talla", talla))]; pon(o, "sale", Q["v"][i] * 0.85, "FLOAT_VECTOR"); o.visible_shadow = False
    g, n = _grupo(nombre); ma = lambda op, a, b=0.0: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]; ve = lambda op, a, b: n("ShaderNodeVectorMath", operation=op, _ent={0: a, 1: b}).outputs[0]; por = lambda a, q: n("ShaderNodeVectorMath", operation="SCALE", _ent={0: a, "Scale": q}).outputs[0]; at = lambda q, t="FLOAT": n("GeometryNodeInputNamedAttribute", data_type=t, _ent={"Name": q}).outputs[0]; mira = lambda op, a, b: n("FunctionNodeCompare", data_type="FLOAT", operation=op, _ent={0: a, 1: b}).outputs[0]
    e = ma("SUBTRACT", ma("DIVIDE", ma("SUBTRACT", n("GeometryNodeInputSceneTime").outputs["Frame"], float(desde)), float(FPS)), at("nace")); u = ma("DIVIDE", e, at("dura")); viva = n("FunctionNodeBooleanMath", operation="AND", _ent={0: mira("GREATER_THAN", u, 0.0), 1: mira("LESS_THAN", u, 1.0)}).outputs[0]; vi = tuple(float(q) for q in vi)
    pos = ve("ADD", n("GeometryNodeInputPosition").outputs[0], ve("ADD", por(vi, e), por(ve("SUBTRACT", at("sale", "FLOAT_VECTOR"), vi), ma("MULTIPLY", T, ma("SUBTRACT", 1.0, n("ShaderNodeMath", operation="EXPONENT", _ent={0: ma("DIVIDE", e, -T)}).outputs[0]))))); cam = n("GeometryNodeObjectInfo", transform_space="RELATIVE", _ent={"Object": n("GeometryNodeInputActiveCamera").outputs[0]}).outputs["Location"]
    p = n("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="POINT", _ent={"Geometry": n("GeometryNodeSetPosition", _ent={"Geometry": n("GeometryNodeMeshToPoints", _ent={"Mesh": n("NodeGroupInput").outputs[0], "Selection": viva}).outputs[0], "Position": pos}).outputs[0], "Name": "edad", "Value": u}).outputs[0]
    gi = n("FunctionNodeRotateRotation", rotation_space="LOCAL", _ent={0: n("FunctionNodeAlignRotationToVector", axis="Z", _ent={"Vector": ve("SUBTRACT", cam, n("GeometryNodeInputPosition").outputs[0])}).outputs[0], 1: n("FunctionNodeAxisAngleToRotation", _ent={"Axis": (0, 0, 1), "Angle": ma("MULTIPLY", at("suerte"), 44.0)}).outputs[0]}).outputs[0]
    i = n("GeometryNodeInstanceOnPoints", _ent={"Points": p, "Instance": n("GeometryNodeObjectInfo", _ent={"Object": hoja, "As Instance": True}).outputs["Geometry"], "Rotation": gi, "Scale": ma("MULTIPLY", at("talla"), ma("ADD", 0.35, ma("MULTIPLY", 1.5, ma("SQRT", ma("MAXIMUM", u, 0.0)))))}).outputs[0]; g.links.new(i, n("NodeGroupOutput").inputs[0]); coloca(g); o.modifiers.new("Rocío", "NODES").node_group = g; o["gotas"] = True; return o


# ---- el mar abierto
def _lineas(v, lejos, crece=1.07, lados=(True, True)):
    """Las líneas de una malla que sigue por fuera de otra: cada vez más separadas, hasta `lejos` metros."""
    d = float(v[1] - v[0]); q = [];  p = d; x = 0.0
    while x < lejos: p *= crece; x += p; q.append(x)
    q = np.array(q); return np.r_[(v[0] - q)[::-1] if lados[0] else [], v, v[-1] + q if lados[1] else []]


def alrededor(x, y, lejos=2500.0, hueco=True, lados=(True, True, True, True), crece=1.07):
    """La malla de fuera: sigue las líneas de la de dentro (`x`, `y`) y casa con ella punto con punto; `hueco`: sin lo de dentro. `lados`: x0, x1, y0, y1. Devuelve X, Y, caras y lo que mide cada cuadro."""
    a, b = _lineas(np.asarray(x, float), lejos, crece, lados[:2]), _lineas(np.asarray(y, float), lejos, crece, lados[2:]); X, Y = np.meshgrid(a, b); ny, nx = X.shape; j, i = np.mgrid[0:ny - 1, 0:nx - 1]
    if hueco: cx, cy = 0.5 * (a[1:] + a[:-1]), 0.5 * (b[1:] + b[:-1]); q = ~(((cx > x[0]) & (cx < x[-1]))[None] & ((cy > y[0]) & (cy < y[-1]))[:, None]); j, i = j[q], i[q]
    j, i = j.ravel(), i.ravel(); f = np.stack([j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i], 1); usa = np.unique(f); ix = np.full(nx * ny, -1); ix[usa] = np.arange(len(usa)); cu = np.maximum(np.gradient(a)[None], np.gradient(b)[:, None]) * np.ones_like(X); return X.ravel()[usa], Y.ravel()[usa], ix[f], cu.ravel()[usa]


def _olas(O, honda_corta=1.0):
    """El grupo de nodos que suma las olas en un punto: lo mismo que `mar.Oleaje._suma`. Las olas, en una malla de puntos: (kx, ky, velocidad de giro), su altura y su fase; se pueden cambiar ahí."""
    if g := bpy.data.node_groups.get("Olas del mar"): return g
    n0 = len(O.k); me = bpy.data.meshes.new("Olas (tabla)"); me.vertices.add(n0); me.vertices.foreach_set("co", np.c_[O.K, O.w].astype(np.float32).ravel()); tb = objeto("Olas (tabla)", me, coleccion(DATOS)); tb.hide_render = True; largas = np.zeros(n0); largas[O.larga(honda_corta)] = 1; [pon(tb, k, v) for k, v in (("a", O.a), ("fase", O.f), ("larga", largas))]
    g = bpy.data.node_groups.new("Olas del mar", "GeometryNodeTree"); S = g.interface.new_socket; [S(k, in_out="INPUT", socket_type=t) for k, t in (("Sitio", "NodeSocketVector"), ("Segundo", "NodeSocketFloat"), ("Cuadro", "NodeSocketFloat"), ("Afila", "NodeSocketFloat"))]; [S(k, in_out="OUTPUT", socket_type=t) for k, t in (("Todas", "NodeSocketVector"), ("Cortas", "NodeSocketVector"), ("Aprieta", "NodeSocketVector"))]
    n = nodos(g); en = n("NodeGroupInput").outputs; sa = n("NodeGroupOutput"); m = lambda op, a, b=0.0, c=None: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b, **({2: c} if c is not None else {})}).outputs[0]; v = lambda op, a, b: n("ShaderNodeVectorMath", operation=op, _ent={0: a, 1: b}); xyz = lambda a, b, c: n("ShaderNodeCombineXYZ", _ent={"X": a, "Y": b, "Z": c}).outputs[0]
    ri, ro = n("GeometryNodeRepeatInput"), n("GeometryNodeRepeatOutput"); ri.pair_with_output(ro); [ro.repeat_items.remove(x) for x in list(ro.repeat_items)]; [ro.repeat_items.new("VECTOR", k) for k in ("Todas", "Cortas", "Aprieta")]; ri.inputs["Iterations"].default_value = n0; geo = n("GeometryNodeObjectInfo", _ent={"Object": tb}).outputs["Geometry"]; it = ri.outputs["Iteration"]
    de = lambda val, t: n("GeometryNodeSampleIndex", data_type=t, domain="POINT", clamp=True, _ent={"Geometry": geo, "Value": val, "Index": it}).outputs[0]; at = lambda k: n("GeometryNodeInputNamedAttribute", data_type="FLOAT", _ent={"Name": k}).outputs[0]; K = n("ShaderNodeSeparateXYZ", _ent={"Vector": de(n("GeometryNodeInputPosition").outputs[0], "FLOAT_VECTOR")}).outputs; a, fa, la = (de(at(k), "FLOAT") for k in ("a", "fase", "larga")); P = n("ShaderNodeSeparateXYZ", _ent={"Vector": en["Sitio"]}).outputs
    k = n("ShaderNodeVectorMath", operation="LENGTH", _ent={0: xyz(K["X"], K["Y"], 0.0)}).outputs["Value"]; ve = n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": m("DIVIDE", 2 * np.pi, m("MULTIPLY", k, en["Cuadro"])), "From Min": 2.2, "From Max": 5.0}).outputs[0]; th = m("ADD", m("SUBTRACT", m("ADD", m("MULTIPLY", K["X"], P["X"]), m("MULTIPLY", K["Y"], P["Y"])), m("MULTIPLY", K["Z"], en["Segundo"])), fa); am = m("MULTIPLY", a, ve); co, se = m("COSINE", th), m("SINE", th)
    q = m("MULTIPLY", m("DIVIDE", m("MULTIPLY", am, en["Afila"]), k), m("MULTIPLY", se, -1.0)); su = xyz(m("MULTIPLY", q, K["X"]), m("MULTIPLY", q, K["Y"]), m("MULTIPLY", am, co)); ak = m("MULTIPLY", m("MULTIPLY", a, k), en["Afila"]); ap = xyz(*(m("MULTIPLY", ak, m("COSINE", m("ADD", th, m("MULTIPLY", K["Z"], ta)))) for ta in LAGS)); mas = lambda x, y: v("ADD", x, y).outputs[0]; esc_ = lambda x, f: n("ShaderNodeVectorMath", operation="SCALE", _ent={0: x, "Scale": f}).outputs[0]
    for nom, x in (("Todas", su), ("Cortas", esc_(su, m("SUBTRACT", 1.0, la))), ("Aprieta", ap)): g.links.new(mas(ri.outputs[nom], x), ro.inputs[nom]); g.links.new(ro.outputs[nom], sa.inputs[nom])
    coloca(g); return g


LAGS = (0.0, 0.7, 1.7)      # la espuma de una cresta se queda donde rompió: se mira también lo que apretaba hace un momento


def _borregos(O, cuanto):
    """A partir de cuánto se aprieta una cresta rompe en blanco, para que se vea tanta como toca a ese viento."""
    from statistics import NormalDist
    s = float(np.sqrt(0.5 * ((O.q * O.a * O.k) ** 2).sum())); parte = np.clip(0.11 * cuanto ** 1.6, 1e-5, 0.3); return s * NormalDist().inv_cdf(1 - parte), s


def mar(O, x, y, col, mat, nombre="Mar", fondo=None, A=None, desde=1, borrego=0.3, hueco=True, lejos=2500.0, lados=(True, True, True, True), t0=0.0, une=2.5, espejos=0):
    """El mar alrededor de `x`, `y` (las líneas de la malla de dentro). Con `A`, lo grabado de la zona donde el agua pisa fondo, además la lámina de dentro: en sus bordes se va fundiendo con el mar abierto, y casan.
    `fondo(X, Y)`: la tierra; por debajo de ella no se ve el agua, y donde hay poca la ola se va quedando en nada. `espejos`: cuántas veces sigue a cada lado lo grabado, vuelto (parajes.Paraje.espejos)."""
    xs, cu_, vu = espejo(x, espejos); O_ = _olas(O, 1.0); r = []
    def monta(nom, vx, vy, f, cu, dentro):
        F = np.asarray(fondo(vx, vy), float) if fondo else np.full(len(vx), -40.0); honda = O.nivel - F
        if not dentro and fondo: q = (honda[f] > -0.4 - 1.2 * O.ola).any(1); f = f[q]; usa = np.unique(f); ix = np.full(len(vx), -1); ix[usa] = np.arange(len(usa)); f = ix[f]; vx, vy, cu, F, honda = vx[usa], vy[usa], cu[usa], F[usa], honda[usa]
        o = malla_de(nom, np.stack([vx, vy, np.full(len(vx), O.nivel)], 1), f, col, [mat]); pon(o, "cuadro", cu); pon(o, "tierra", F); pon(o, "cuanta_ola", A_.suave(0.0, max(0.5, 1.3 * O.ola), honda)); g, n = _grupo(nom); L = _Lee(n, A, *(A["mallas"] if dentro else (None, None)), desde); m = L.m; seg = m("ADD", L.t, float(t0)); po = n("GeometryNodeInputPosition").outputs[0]; xyz = n("ShaderNodeSeparateXYZ", _ent={"Vector": po}).outputs; jun = lambda a, b, c: n("ShaderNodeCombineXYZ", _ent={"X": a, "Y": b, "Z": c}).outputs[0]
        ol = n("GeometryNodeGroup", node_tree=O_, _ent={"Sitio": po, "Segundo": seg, "Cuadro": L.at("cuadro"), "Afila": float(O.q)}).outputs; ke = L.at("cuanta_ola"); por = lambda v, k: n("ShaderNodeVectorMath", operation="SCALE", _ent={0: v, "Scale": k}).outputs[0]; mas = lambda a, b: n("ShaderNodeVectorMath", operation="ADD", _ent={0: a, 1: b}).outputs[0]; mez = lambda f, a, b, t="FLOAT": n("ShaderNodeMix", data_type=t, _ent={"Factor": f, **({2: a, 3: b} if t == "FLOAT" else {4: a, 5: b})}).outputs[0 if t == "FLOAT" else 1]
        P = mas(jun(xyz["X"], xyz["Y"], float(O.nivel)), por(ol["Todas"], ke)); u, s = _borregos(O, max(borrego, 0.02)); ap = n("ShaderNodeSeparateXYZ", _ent={"Vector": ol["Aprieta"]}).outputs; ra = lambda x, k: m("MULTIPLY", n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": x, "From Min": u - 0.25 * s, "From Max": u + 0.9 * s}).outputs[0], k); es = m("MULTIPLY", m("MAXIMUM", ra(ap["X"], 1.0), m("MAXIMUM", ra(ap["Y"], 0.72), ra(ap["Z"], 0.40))), min(1.0, borrego * 3)); a_ = jun(xyz["X"], xyz["Y"], m("MULTIPLY", seg, 0.22)); b_ = jun(m("ADD", xyz["X"], 11.7), xyz["Y"], m("ADD", m("MULTIPLY", seg, 0.22), 5.0)); pe = 0.5; hon = m("SUBTRACT", n("ShaderNodeSeparateXYZ", _ent={"Vector": P}).outputs["Z"], L.at("tierra"))
        if dentro:                                             # donde pisa fondo manda lo grabado, con las olas cortas encima; hacia fuera, el mar
            z = L.altura(); R = L.lento(); a, b = (n("ShaderNodeSeparateXYZ", _ent={"Vector": R[k]}).outputs for k in "ab"); h = m("SUBTRACT", z, L.at("fondo")); cor = n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": h, "From Min": 0.25 * max(0.3, O.ola), "From Max": 1.6 * max(0.3, O.ola)}).outputs[0]; ya = L.at("afuera"); P = mez(ya, mas(jun(xyz["X"], xyz["Y"], z), por(ol["Cortas"], cor)), P, "VECTOR"); es = m("MAXIMUM", mez(ya, a["Z"], 0.0), m("MULTIPLY", es, m("MAXIMUM", ya, cor))); hon = mez(ya, h, hon); p = m("DIVIDE", L.t, A_.RELEVO)
            tx = lambda q, e: jun(m("ADD", m("SUBTRACT", xyz["X"], m("MULTIPLY", q["X"], L.at("vuelto"))), m("MULTIPLY", m("FLOOR", m("ADD", p, 0.5 * e)), 7.31)), m("SUBTRACT", xyz["Y"], q["Y"]), m("ADD", m("MULTIPLY", L.t, 0.22), 5.0 * e)); a_, b_ = mez(ya, tx(a, 0), a_, "VECTOR"), mez(ya, tx(b, 1), b_, "VECTOR"); pe = mez(ya, m("ABSOLUTE", m("SUBTRACT", m("MULTIPLY", m("FRACT", p), 2.0), 1.0)), 0.5)
        geo = n("NodeGroupInput").outputs[0]; cr = m("DIVIDE", m("SUBTRACT", n("ShaderNodeSeparateXYZ", _ent={"Vector": P}).outputs["Z"], float(O.nivel)), max(0.15, float(O.ola)))
        for k, val, t in (("lleva_a", a_, "FLOAT_VECTOR"), ("lleva_b", b_, "FLOAT_VECTOR"), ("peso", pe, "FLOAT"), ("espuma", es, "FLOAT"), ("hondo", hon, "FLOAT"), ("cresta", cr, "FLOAT")): geo = n("GeometryNodeStoreNamedAttribute", data_type=t, domain="POINT", _ent={"Geometry": geo, "Name": k, "Value": val}).outputs[0]
        g.links.new(n("GeometryNodeSetPosition", _ent={"Geometry": geo, "Position": P}).outputs[0], n("NodeGroupOutput").inputs[0]); coloca(g); o.modifiers.new("Mar", "NODES").node_group = g; o["agua"] = True; r.append(o); return o
    if A is not None:
        if "mallas" not in A: guarda(A)
        A["cerca"][:, [0, -1]] = True; js, ie, f = _rejilla(A, A["cerca"][:, cu_]); is_ = cu_[ie]; X, Y = xs[ie], A["y"][js]; o = monta(nombre + " · orilla", X, Y, f, np.full(len(X), A["paso"]), True); pon(o, "indice", A["indice"][js, is_], "INT"); _donde(o, A, js, is_); pon(o, "fondo", A["fondo"][js, is_]); pon(o, "veloz", np.maximum(A["veloz"][js, is_], 0.5)); pon(o, "vuelto", vu[ie]); d = np.min([X - xs[0] if lados[0] else np.full(len(X), 99.0), xs[-1] - X if lados[1] else np.full(len(X), 99.0), A["y"][-1] - Y if lados[3] else np.full(len(X), 99.0)], 0); pon(o, "afuera", 1 - A_.suave(0, une, d))
    vx, vy, f, cu = alrededor(xs, y, lejos, hueco, lados); o = monta(nombre, vx, vy, f, cu, False); pon(o, "veloz", np.full(len(o.data.vertices), 0.5 + 0.10 * O.viento)); return r


# ---- el fondo, la arena y la roca
FONDOS = {      # dos colores secos, lo ásperos que son, cuánto oscurece el agua y cuánto brilla recién mojado
    "arena": ("#d9c4a0", "#c2a87f", 0.92, 0.50, 0.85), "cantos": ("#8d877a", "#5f5a50", 0.75, 0.55, 0.9), "roca": ("#7b746a", "#4c4843", 0.85, 0.50, 0.9), "tierra": ("#6d5138", "#4d3725", 0.95, 0.55, 0.6), "tierra_batida": ("#a88c68", "#8b6f50", 0.95, 0.50, 0.6), "hormigon": ("#96938b", "#7d7a73", 0.85, 0.62, 0.8), "losas": ("#b0a48f", "#93877a", 0.78, 0.62, 0.8), "adoquines": ("#8d867b", "#6b655c", 0.82, 0.60, 0.8), "barro": ("#5b4431", "#3c2a1c", 0.80, 0.70, 0.9), "hierba": ("#5c7436", "#6b5a3a", 0.95, 0.35, 0.3), "madera": ("#8d7a62", "#5f5040", 0.80, 0.55, 0.9), "asfalto": ("#4a4d51", "#3a3d41", 0.88, 0.45, 0.9), "nieve": ("#e8edf2", "#cdd8e4", 0.70, 0.30, 0.5), "grava": ("#9a958b", "#6f6a61", 0.90, 0.50, 0.8)}


def _lecho(n, lecho, co, nivel=None, musgo=0.0):
    """El color y el relieve de un suelo: (color, alturas en metros)."""
    a, b, *_ = FONDOS[lecho]; ma = lambda op, x, y=0.0: n("ShaderNodeMath", operation=op, _ent={0: x, 1: y}).outputs[0]; ram = lambda x, p, q, c=0.0, d=1.0: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": x, "From Min": p, "From Max": q, "To Min": c, "To Max": d}).outputs[0]; mez = lambda f, x, y: n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": f, 6: x, 7: y}).outputs[2]
    r = lambda e, d=5.0, ro=0.6, v=co: n("ShaderNodeTexNoise", _ent={"Vector": v, "Scale": e, "Detail": d, "Roughness": ro}).outputs[0]; tuerce = lambda e, k, d=2.0: n("ShaderNodeVectorMath", operation="ADD", _ent={0: co, 1: n("ShaderNodeVectorMath", operation="SCALE", _ent={0: n("ShaderNodeTexNoise", _ent={"Vector": co, "Scale": e, "Detail": d}).outputs["Color"], "Scale": k}).outputs[0]}).outputs[0]
    if lecho in ("arena", "nieve"): g = r(260.0, 2.0); return mez(ram(ma("ADD", ma("MULTIPLY", r(1.4), 0.6), ma("MULTIPLY", g, 0.4)), 0.35, 0.65), lineal(a), lineal(b)), ma("ADD", ma("MULTIPLY", r(7.0, 6.0), 0.020), ma("MULTIPLY", g, 0.0022))
    if lecho in ("cantos", "grava"):                           # guijarros: cada uno de su color, y redondos; la grava, más menuda
        vo = n("ShaderNodeTexVoronoi", feature="SMOOTH_F1", _ent={"Vector": tuerce(6.0, 0.05), "Scale": 16.0 if lecho == "cantos" else 42.0, "Smoothness": 0.25}); u = n("ShaderNodeSeparateColor", _ent={"Color": vo.outputs["Color"]}).outputs; return mez(ram(vo.outputs["Distance"], 0.42, 0.62), mez(u[1], mez(u[0], lineal(a), lineal(b)), mez(u[2], lineal("#a08a6b"), lineal("#6f7468"))), lineal("#4a4032")), ma("ADD", ma("MULTIPLY", ram(vo.outputs["Distance"], 0.7, 0.05), 0.030 if lecho == "cantos" else 0.012), ma("MULTIPLY", r(40.0), 0.003))
    if lecho == "roca":                                        # vetas casi tumbadas, como quedan las capas de la piedra, manchas y poro; las grietas, pocas y torcidas
        g1, g2 = r(1.1, 8.0, 0.62), r(9.0, 8.0, 0.65); ve = r(1.5, 7.0, 0.62, n("ShaderNodeMapping", _ent={"Vector": co, "Rotation": (0.22, 0.12, 0.4), "Scale": (0.55, 0.8, 4.2)}).outputs[0]); gr = ma("ABSOLUTE", ma("SUBTRACT", r(0.85, 5.0, 0.5), 0.5)); c = mez(ram(ma("ADD", ma("MULTIPLY", g1, 0.40), ma("ADD", ma("MULTIPLY", g2, 0.30), ma("MULTIPLY", ve, 0.30))), 0.38, 0.62), lineal(b), lineal(a)); c = mez(ma("MULTIPLY", ram(ve, 0.42, 0.30), 0.55), c, lineal("#2d2823")); gr = ma("ADD", gr, ma("MULTIPLY", ram(r(0.6, 2.0), 0.60, 0.50), 0.05)); c = mez(ma("MULTIPLY", ram(gr, 0.007, 0.0), 0.45), c, lineal("#1f1b18"))
        if nivel is not None and musgo: z = n("ShaderNodeSeparateXYZ", _ent={"Vector": co}).outputs["Z"]; ba = ma("MULTIPLY", ram(ma("ADD", z, ma("MULTIPLY", r(1.7), -0.9)), nivel + 0.35 + 0.5 * musgo, nivel - 0.45), 0.85); c = mez(ba, c, mez(ram(r(5.0), 0.40, 0.62), lineal("#2c2a22"), lineal("#3d4422")))
        return c, ma("ADD", ma("ADD", ma("MULTIPLY", g1, 0.12), ma("MULTIPLY", g2, 0.045)), ma("ADD", ma("MULTIPLY", ve, 0.13), ma("MULTIPLY", ram(gr, 0.0, 0.016), 0.03)))
    if lecho == "hierba": g, h = r(1.3, 4.0), r(30.0, 3.0); return mez(ram(g, 0.42, 0.68), mez(ram(h, 0.3, 0.7), lineal(a), lineal("#48602b")), mez(ram(h, 0.35, 0.65), lineal(b), lineal("#7d7a45"))), ma("ADD", ma("MULTIPLY", r(5.0, 7.0), 0.045), ma("MULTIPLY", h, 0.018))
    g = r(4.5, 8.0); f = 1.0 if lecho in ("tierra", "barro") else 0.12; return mez(ram(g, 0.35, 0.65), lineal(a), lineal(b)), ma("ADD", ma("MULTIPLY", g, 0.035 * f), ma("MULTIPLY", r(26.0), 0.012 * f))


def material_fondo(lecho="arena", nombre=None, nivel=None, musgo=0.0, encima=None):
    """El suelo que toca el agua: seco, húmedo (más oscuro) o recién mojado (además, brilla), según lo que diga `mojado` en cada punto. `nivel`: la altura del mar en calma; con `musgo`, por ahí la roca está verde
    y negra. `encima`: lo que hay fuera del cauce, y cada punto dice cuánto en `orilla` (0, el lecho; 1, lo de fuera)."""
    m = bpy.data.materials.new(nombre or f"Fondo de {lecho}"); m.use_nodes = True; t = m.node_tree; P = t.nodes["Principled BSDF"]; n = nodos(t); L = t.links.new; ma = lambda op, x, y=0.0: n("ShaderNodeMath", operation=op, _ent={0: x, 1: y}).outputs[0]; ram = lambda x, p, q: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": x, "From Min": p, "From Max": q}).outputs[0]
    co = n("ShaderNodeNewGeometry").outputs["Position"]; ru2 = lambda e, d=5.0: n("ShaderNodeTexNoise", _ent={"Vector": co, "Scale": e, "Detail": d}).outputs[0]; at = lambda k: n("ShaderNodeAttribute", attribute_name=k).outputs["Fac"]; mo = at("mojado"); c, al = _lecho(n, lecho, co, nivel, musgo); _, _, ru, os, br = FONDOS[lecho]
    if encima: c2, al2 = _lecho(n, encima, co); ori = ram(ma("ADD", at("orilla"), ma("MULTIPLY", ma("SUBTRACT", ru2(2.2), 0.5), 0.55)), 0.35, 0.65); fl = lambda a, b: n("ShaderNodeMix", data_type="FLOAT", _ent={"Factor": ori, 2: a, 3: b}).outputs[0]; c = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": ori, 6: c, 7: c2}).outputs[2]; al = fl(al, al2); q = FONDOS[encima]; ru, os, br = fl(ru, q[2]), fl(os, q[3]), fl(br, q[4])
    hu = ram(ma("ADD", mo, ma("MULTIPLY", ma("SUBTRACT", ru2(3.0), 0.5), 0.25)), 0.12, 0.42); pe = ram(mo, 0.55, 0.95)      # húmedo; y con la película de agua todavía encima
    L(n("ShaderNodeHueSaturation", _ent={"Saturation": ma("ADD", 1.0, ma("MULTIPLY", hu, 0.18)), "Value": ma("SUBTRACT", 1.0, ma("MULTIPLY", hu, os)), "Color": c}).outputs[0], P.inputs["Base Color"]); L(ma("SUBTRACT", ma("SUBTRACT", ru, ma("MULTIPLY", hu, 0.25)), ma("MULTIPLY", pe, ma("MULTIPLY", br, 0.60))), P.inputs["Roughness"]); L(ma("ADD", 0.35, ma("MULTIPLY", pe, 0.35)), P.inputs["Specular IOR Level"])
    L(n("ShaderNodeBump", _ent={"Strength": ma("SUBTRACT", 1.0, ma("MULTIPLY", pe, 0.72 if lecho == "arena" else 0.45)), "Distance": 1.0, "Height": al}).outputs[0], P.inputs["Normal"]); coloca(t); return m


def tierra(A, x, y, col, mat, fondo, nombre="Fondo", desde=1, lejos=60.0, lados=(True, True, True, True), crece=1.10, fino=1, orilla=None, espejos=0, mojado=0.0):
    """El suelo de la escena por donde pasa el agua: la parte de dentro, con la malla de lo grabado (`fino` veces más pequeña) y sabiendo cuándo se moja; y alrededor, hasta `lejos`, más basta. `fondo(X, Y)`: su altura. `orilla(X, Y)`: cuánto es de lo de fuera del cauce."""
    x, y = np.asarray(x, float), np.asarray(y, float); xs, ys = (np.interp(np.arange((len(v) - 1) * fino + 1) / fino, np.arange(len(v)), v) for v in (x, y)); X, Y = np.meshgrid(xs, ys); js, is_, f = _rejilla(None, np.ones(X.shape, bool)); o = malla_de(nombre, np.stack([X.ravel(), Y.ravel(), np.asarray(fondo(X, Y), float).ravel()], 1), f, col, [mat])
    if A is not None: moja(o, A, js / fino, is_ / fino, desde)
    xe, co, _ = espejo(x, espejos); n = len(x) - 1; va = []
    for k in [k for k in range(2 * espejos + 1) if k != espejos]:      # a los lados, lo mismo vuelto: también se moja
        X, Y = np.meshgrid(xe[k * n:(k + 1) * n + 1], y); js, i_, f = _rejilla(None, np.ones(X.shape, bool)); q = malla_de(f"{nombre} · sigue {len(va) + 1}", np.stack([X.ravel(), Y.ravel(), np.asarray(fondo(X, Y), float).ravel()], 1), f, col, [mat]); va.append(q); orilla and pon(q, "orilla", orilla(X.ravel(), Y.ravel())); A is not None and moja(q, A, js, co[k * n:(k + 1) * n + 1][i_], desde)
    vx, vy, f, _ = alrededor(xe, y, lejos, True, lados, crece); o2 = malla_de(nombre + " · alrededor", np.stack([vx, vy, np.asarray(fondo(vx, vy), float)], 1), f, col, [mat])
    if orilla: X, Y = np.meshgrid(xs, ys); pon(o, "orilla", orilla(X.ravel(), Y.ravel())); pon(o2, "orilla", orilla(vx, vy))
    if mojado: pon(o2, "mojado", np.full(len(vx), mojado))
    return (o, o2, *va)
