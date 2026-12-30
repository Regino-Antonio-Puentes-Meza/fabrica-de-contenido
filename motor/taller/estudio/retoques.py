"""Lo que se le retoca a una persona de la librería al traerla a una escena: el pelo justo, las cejas en paz, la pierna que asoma por un pantalón corto, el polvo en la piel y una prenda que se sale por encima de otra.

Son arreglos de cómo se ve, y no piden rehacer su cuerpo: se hacen sobre lo que esa escena tiene suyo (los pelos, copiados aquí; un modificador más en la piel). A los personajes principales, ni las cejas ni la cara: son los que aprobó el dueño."""
import json
from pathlib import Path

import bpy
import numpy as np

import melena as ME
import variacion as V
from comun import coleccion, coords, corto, nodos, objeto

CEJA = 0.0135, 0.0030      # metros, en una cabeza adulta: a qué altura del ojo va la ceja de las fichas nuevas, y cuánto se levanta por dentro la de las antiguas
BAJO = 0.05, 0.07          # metros por encima de la rodilla a los que corta el pantalón corto (armario.py), y lo que sigue la pierna por dentro de él


def sombra_de_pelo(m, deja=0.6):
    """Ese pelo, con la sombra más clara: un mechón suelto deja pasar luz, y al sol la suya, dura y casi negra, se veía en la cara como manchas de la piel (29-12-2026). Es una copia de esta escena; en lo demás, el mismo."""
    if not m or not m.node_tree or not any(x.type == "BSDF_HAIR_PRINCIPLED" for x in m.node_tree.nodes): return m
    q = next((x for x in bpy.data.materials if x.get("sombra_de") == m.name_full), None)
    if q: return q
    q = m.copy(); q["sombra_de"] = m.name_full; t = q.node_tree; n = nodos(t); s = next(x for x in t.nodes if x.type == "OUTPUT_MATERIAL").inputs["Surface"]; de = s.links[0].from_socket
    t.links.new(n("ShaderNodeMixShader", _ent={0: n("ShaderNodeMath", operation="MULTIPLY", _ent={0: n("ShaderNodeLightPath").outputs["Is Shadow Ray"], 1: deja}).outputs[0], 1: de, 2: n("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], s); return q


def pelo_justo(nuevos):
    """Del pelo de una persona, lo que hace falta aquí. Los peinados de su armario que no lleva puestos se quedan sin datos: con siete de un mismo cuerpo eran 27 millones de puntos, y el fichero, de 434 MB; así, 161. Y el
    que lleva, como líneas de puntos (el porqué, en `rueda.pelo_de_puntos`), en datos de esta escena: los enlazados vuelven a como estaban al abrirla."""
    for o in nuevos:
        if o.type != "CURVES" or not o.data: continue
        d = o.data
        if o.hide_render: o.data = bpy.data.hair_curves.get("Sin pelo") or bpy.data.hair_curves.new("Sin pelo")
        else: o.data = q = d.make_local(clear_liboverride=True) if d.library is None else d.copy(); q.set_types(type="POLY"); d = None if q == d else d
        if d and d.library is None and not d.users: bpy.data.hair_curves.remove(d)
        for r in () if o.hide_render else o.material_slots: r.material = sombra_de_pelo(r.material)


def ceja_de(blend):
    """La ceja de la ficha con que se hizo ese cuerpo, si es de las antiguas y no la de un personaje principal ni la de una de las dos fichas tal cual, que se parecen a su foto. Si no, None."""
    j = Path(blend).with_suffix(".json"); f = json.loads(j.read_text(encoding="utf-8")) if j.exists() else {}; c = f.get("ceja") or {}
    if f.get("maestro") or "principales" in j.parts or not c or "dentro" in c: return None
    for n in ("ref_hombre", "ref_mujer"):
        r = json.loads((Path(V.__file__).parent / "fichas" / f"{n}.json").read_text(encoding="utf-8"))
        if r["cuerpo"] == f.get("cuerpo") and r.get("rasgos", {}) == f.get("rasgos", {}): return None
    return c


def baja_cejas(p, ceja, y_de):
    """Los puntos de los pelos de las dos cejas, movidos por la piel: más cerca del ojo y, por dentro, más levantados. `y_de(x, z)`: dónde está la piel."""
    p = np.array(p, float)
    for s in (1.0, -1.0):
        i = np.flatnonzero(p[:, 0] * s > 0)
        if len(i) < 9: continue
        x = p[i, 0] * s; a, b = np.quantile(x, (0.01, 0.99)); k = (b - a) / ceja.get("largo", 0.03); u = np.clip((x - a) / (b - a), 0, 1); z = p[i, 2] + k * (CEJA[1] * np.clip(1 - u / 0.6, 0, 1) ** 1.3 - max(0.0, ceja.get("alto", 0.021) - CEJA[0]))
        p[i, 1] += y_de(p[i, 0], z) - y_de(p[i, 0], p[i, 2]); p[i, 2] = z
    return p


def cejas_en_paz(o, piel, ceja):
    """Las dos primeras fichas llevaban la ceja alta y con la punta de dentro caída, y a quien no tenía ningún gesto le ponían cara de enfado (29-12-2026). Se la baja y se le allana aquí, como en las que se hicieron después."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    at = o.data.attributes["position"].data; p = np.empty(len(at) * 3, np.float32); at.foreach_get("vector", p); p = p.reshape(-1, 3); q = coords(piel.data.vertices); A = BVHTree.FromPolygons(q.tolist(), [tuple(f.vertices) for f in piel.data.polygons]); y0 = float(p[:, 1].min()) - 0.06
    def y_de(x, z): r = [A.ray_cast(Vector((a, y0, b)), Vector((0, 1, 0)))[0] for a, b in zip(x, z)]; return np.array([h.y if h else 0.0 for h in r])
    at.foreach_set("vector", baja_cejas(p, ceja, y_de).astype(np.float32).ravel()); o.data.update_tag()


def _pierna():
    """Los nodos que quitan la piel que tapa el pantalón, pero solo desde más arriba del borde."""
    n_ = "Piel bajo el pantalón corto"; g = bpy.data.node_groups.get(n_)
    if g: return g
    g = bpy.data.node_groups.new(n_, "GeometryNodeTree"); g.is_modifier = True; S = g.interface.new_socket; S("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); [S(k, in_out="INPUT", socket_type=t) for k, t in (("Geometry", "NodeSocketGeometry"), ("Lo que tapa", "NodeSocketString"), ("Desde", "NodeSocketFloat"))]
    n = nodos(g); e = n("NodeGroupInput").outputs; mas = lambda a, b: n("FunctionNodeCompare", data_type="FLOAT", operation="GREATER_THAN", _ent={"A": a, "B": b}).outputs[0]; ta = n("GeometryNodeInputNamedAttribute", data_type="FLOAT", _ent={"Name": e[1]}).outputs[0]; re_ = n("GeometryNodeInputNamedAttribute", data_type="FLOAT_VECTOR", _ent={"Name": "rest_position"}).outputs[0]
    y = n("FunctionNodeBooleanMath", operation="AND", _ent={0: mas(ta, 0.5), 1: mas(n("ShaderNodeSeparateXYZ", _ent={"Vector": re_}).outputs["Z"], e[2])}).outputs[0]; n("NodeGroupOutput", _ent={0: n("GeometryNodeDeleteGeometry", domain="POINT", _ent={"Geometry": e[0], "Selection": y}).outputs[0]}); return g


def pierna_del_corto(rig, piel, lleva):
    """El armario esconde la piel de debajo de un pantalón corto desde dos centímetros por encima de su borde: al doblar la rodilla se veía el corte, con picos (29-12-2026). Aquí la pierna sigue unos centímetros más por dentro de la pernera."""
    c = next((c for c in lleva if c.endswith("+corto")), None); t = "Tapa " + corto(c) if c else None; m = piel.modifiers.get(t) if t else None
    if not m or not piel.add_rest_position_attribute: return
    m.show_viewport = m.show_render = False; g = _pierna(); q = piel.modifiers.new(g.name, "NODES"); q.node_group = g; e = {s.name: s.identifier for s in g.interface.items_tree if s.item_type == "SOCKET" and s.in_out == "INPUT"}; q[e["Lo que tapa"]] = t; q[e["Desde"]] = float(json.loads(rig["huesos"])["calf_l"][0][2] + sum(BAJO) * rig["escala"])


def piel_por_dentro(rig, piel, ropa, margen=0.0015):
    """La piel que en reposo ya se sale de una prenda ceñida, sin que el armario la escondiera: era un punto del pecho en mitad de la camisa (30-12-2026). Se hunde lo que sobresale y un poco más, ella y la de alrededor que esté tapada; la que se ve no se toca. Devuelve cuántos puntos."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    if not piel.add_rest_position_attribute: return 0
    k = _talla(rig); me = piel.data; p, N = coords(me.vertices), np.empty(len(me.vertices) * 3); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3); de = {m.vertex_group for m in piel.modifiers if m.type == "MASK" and m.show_render}; de = {g.index for g in piel.vertex_groups if g.name in de}; libre = [v.index for v in me.vertices if not any(g.group in de and g.weight > 0.5 for g in v.groups)]; hunde, tapada = np.zeros(len(p)), np.zeros(len(p), bool)
    for o in ropa:
        v = coords(o.data.vertices); lo, hi = v.min(0) - 0.02 * k, v.max(0) + 0.02 * k; B = BVHTree.FromPolygons(v.tolist(), [tuple(f.vertices) for f in o.data.polygons])
        for i in libre:
            if (p[i] < lo).any() or (p[i] > hi).any(): continue
            P, M = Vector(p[i]), Vector(N[i]); c, n = B.ray_cast(P + M * 1e-4, M, 0.05 * k)[:2]
            if c is not None: tapada[i] |= n.dot(M) > 0.3; continue
            c, n, _, d = B.ray_cast(P, -M, 0.014 * k)
            if c is not None and n.dot(M) > 0.5: hunde[i] = max(hunde[i], d + margen * k); tapada[i] = True
    if not hunde.any(): return 0
    a = np.empty(len(me.edges) * 2, int); me.edges.foreach_get("vertices", a); a = a.reshape(-1, 2); fuera = int((hunde > 0).sum())
    for x in (0.6, 0.35): al = np.zeros(len(p)); np.maximum.at(al, a[:, 0], hunde[a[:, 1]]); np.maximum.at(al, a[:, 1], hunde[a[:, 0]]); hunde = np.where(tapada, np.maximum(hunde, x * al), hunde)
    fs = [tuple(f.vertices) for f in me.polygons if hunde[list(f.vertices)].any()]; ix = sorted({i for f in fs for i in f}); nu = {i: j for j, i in enumerate(ix)}; q = bpy.data.meshes.new(f"Piel que se hunde · {rig.name}"); q.from_pydata(p[ix].tolist(), [], [tuple(nu[i] for i in f) for f in fs]); q.attributes.new("hunde", "FLOAT", "POINT").data.foreach_set("value", hunde[ix].astype(np.float32)); o = objeto(q.name, q, coleccion("Lo que va por dentro")); o.hide_render = o.hide_viewport = True
    g, n, e = _nodos("La piel, por dentro de la ropa", ("Por dónde", "Object"))
    if n:
        d = n("GeometryNodeObjectInfo", transform_space="ORIGINAL", _ent={"Object": e[1]}).outputs["Geometry"]; r = n("GeometryNodeInputNamedAttribute", data_type="FLOAT_VECTOR", _ent={"Name": "rest_position"}).outputs[0]; ma = lambda op, a, b: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]
        h = next(s for s in n("GeometryNodeSampleNearestSurface", data_type="FLOAT", _ent={"Mesh": d, "Value": n("GeometryNodeInputNamedAttribute", data_type="FLOAT", _ent={"Name": "hunde"}).outputs[0], "Sample Position": r}).outputs if s.enabled); c = n("GeometryNodeProximity", target_element="FACES", _ent={0: d, "Sample Position": r}).outputs["Distance"]
        n("NodeGroupOutput", _ent={0: n("GeometryNodeSetPosition", _ent={"Geometry": e[0], "Offset": n("ShaderNodeVectorMath", operation="SCALE", _ent={0: n("GeometryNodeInputNormal").outputs[0], "Scale": ma("MULTIPLY", ma("MULTIPLY", h, -1.0), ma("LESS_THAN", c, 0.004))}).outputs[0]}).outputs[0]})
    _pon_nodos(piel, g, **{"Por dónde": o}); return fuera


def _nodos(nombre, *entradas):
    """Un grupo de Geometry Nodes para un modificador, con esas entradas de más: (el grupo, su fábrica de nodos, sus entradas); la fábrica, None si ya estaba hecho."""
    g = bpy.data.node_groups.get(nombre)
    if g: return g, None, None
    g = bpy.data.node_groups.new(nombre, "GeometryNodeTree"); g.is_modifier = True; S = g.interface.new_socket; S("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); [S(k, in_out="INPUT", socket_type="NodeSocket" + t) for k, t in (("Geometry", "Geometry"), *entradas)]; n = nodos(g); return g, n, n("NodeGroupInput").outputs


def _pon_nodos(o, g, **entradas):
    q = o.modifiers.new(g.name, "NODES"); q.node_group = g; e = {s.name: s.identifier for s in g.interface.items_tree if s.item_type == "SOCKET" and s.in_out == "INPUT"}
    for k, v in entradas.items(): q[e[k]] = v


def poco_polvo(piel):
    """Lo que cae del aire se queda en la ropa y en el pelo; en la piel, poco: se suda y se limpia. En una cara, y más en una oscura, el polvo de los hombros era una mancha clara en la nariz, como de piel sin color (29-12-2026)."""
    g, n, e = _nodos("Poco polvo en la piel")
    if n: a = n("GeometryNodeInputNamedAttribute", data_type="FLOAT", _ent={"Name": "zona_alta"}).outputs[0]; n("NodeGroupOutput", _ent={0: n("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="POINT", _ent={"Geometry": e[0], "Name": "zona_alta", "Value": n("ShaderNodeMath", operation="MULTIPLY", _ent={0: a, 1: 0.12}).outputs[0]}).outputs[0]})
    _pon_nodos(piel, g)


def _por_debajo():
    """Los nodos que meten lo que se sale de una prenda que va por encima: cada punto que está fuera de esa tela, y justo delante de ella, vuelve a quedar detrás. Lo que asoma por debajo de su borde, no: eso es que acaba ahí."""
    g, n, e = _nodos("Por debajo de la otra prenda", ("Prenda", "Object"), ("Hasta", "Float"), ("Holgura", "Float"))
    if not n: return g
    ma = lambda op, a, b=0.0: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]; ve = lambda op, a, b, s="Vector": n("ShaderNodeVectorMath", operation=op, _ent={0: a, 1: b}).outputs[s]
    f = n("GeometryNodeObjectInfo", transform_space="RELATIVE", _ent={"Object": e[1]}).outputs["Geometry"]; p = n("GeometryNodeInputPosition").outputs[0]; c = n("GeometryNodeProximity", target_element="FACES", _ent={0: f}).outputs; N = n("GeometryNodeSampleNearestSurface", data_type="FLOAT_VECTOR", _ent={"Mesh": f, "Value": n("GeometryNodeInputNormal").outputs[0]}).outputs[0]
    N = n("ShaderNodeVectorMath", operation="NORMALIZE", _ent={0: N}).outputs[0]; s = ve("DOT_PRODUCT", ve("SUBTRACT", p, c["Position"]), N, "Value"); si = ma("MULTIPLY", ma("GREATER_THAN", ma("ADD", s, e[3]), 0.0), ma("MULTIPLY", ma("LESS_THAN", c["Distance"], e[2]), ma("GREATER_THAN", ma("ABSOLUTE", s), ma("MULTIPLY", c["Distance"], 0.75))))
    n("NodeGroupOutput", _ent={0: n("GeometryNodeSetPosition", _ent={"Geometry": e[0], "Selection": n("ShaderNodeMath", operation="GREATER_THAN", _ent={0: si, 1: 0.5}).outputs[0], "Position": ve("SUBTRACT", c["Position"], n("ShaderNodeVectorMath", operation="SCALE", _ent={0: N, "Scale": e[3]}).outputs[0])}).outputs[0]}); return g


def _talla(rig): return float(rig["alto"]) / 1.7      # lo grande que es el cuerpo; `rig["escala"]` es la de la cabeza, que en un niño es casi la de un adulto


MUSLOS = "DEF-thigh.L", "DEF-thigh.L.001", "DEF-thigh.R", "DEF-thigh.R.001"


def _se_posa(vueltas=8, tela=10):
    """Los nodos que posan el bajo de una camisa en el regazo de quien se agacha. El regazo es lo que abarcan los dos muslos juntos: ahí la tela va tirante de uno a otro, no se cuela en medio. Lo de delante sale por la cara de arriba del muslo, y lo de los lados y lo de detrás, por donde más cerca esté, y nunca por dentro del pantalón: todo poco a poco, y la tela de al lado va con ello, y nunca más de lo que da su `tope` ni de lo que tiene detrás: muy agachado, la tripa y los muslos se tocan, y la tela saldría por la espalda. Solo depende de cómo está el cuerpo en ese fotograma."""
    g, n, e = _nodos("Se posa en el regazo", ("Molde", "Object"), ("Hasta", "Float"), ("Holgura", "Float"), ("Ceñida", "Float"))
    if not n: return g
    ma = lambda op, a, b=0.0: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]; ve = lambda op, a, b=(0, 0, 0), s="Vector": n("ShaderNodeVectorMath", operation=op, _ent={0: a, 1: b}).outputs[s]; por = lambda v, x: n("ShaderNodeVectorMath", operation="SCALE", _ent={0: v, "Scale": x}).outputs[0]; poco = lambda x, a, b: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": x, "From Min": a, "From Max": b}).outputs[0]
    p = n("GeometryNodeInputPosition").outputs[0]; no = n("GeometryNodeInputNormal").outputs[0]; at = lambda q, t="FLOAT": n("GeometryNodeInputNamedAttribute", data_type=t, _ent={"Name": q}).outputs[0]; sal = lambda x: next(s for s in x.outputs if s.enabled)
    m = n("GeometryNodeObjectInfo", transform_space="RELATIVE", _ent={"Object": e[1]}).outputs["Geometry"]; hay = ma("SUBTRACT", n("GeometryNodeAttributeDomainSize", component="MESH", _ent={0: m}).outputs["Point Count"], 4.0); marca = lambda i: sal(n("GeometryNodeSampleIndex", data_type="FLOAT_VECTOR", domain="POINT", _ent={"Geometry": m, "Value": p, "Index": ma("ADD", hay, float(i))}))
    # las cuatro marcas del molde: cadera y rodilla de cada lado. Hacia dónde da la cara de arriba del muslo: de pie, hacia delante; sentado, hacia arriba
    ci, ri_, cd, rd = (marca(i) for i in range(4)); delante, baja, no_mas = at("delante"), at("faldon"), at("tope"); eje = ve("ADD", ve("NORMALIZE", ve("SUBTRACT", ri_, ci)), ve("NORMALIZE", ve("SUBTRACT", rd, cd))); U = ve("NORMALIZE", ve("CROSS_PRODUCT", eje, ve("SUBTRACT", ci, cd)))
    w = at(MUSLOS[0])
    for q in MUSLOS[1:]: w = ma("ADD", w, at(q))
    f = n("GeometryNodeConvexHull", _ent={0: n("GeometryNodeSeparateGeometry", domain="POINT", _ent={0: m, 1: ma("MULTIPLY", ma("GREATER_THAN", w, 0.6), ma("LESS_THAN", n("GeometryNodeInputIndex").outputs[0], hay))}).outputs[0]}).outputs[0]
    def mira(): c = n("GeometryNodeProximity", target_element="FACES", _ent={0: f}).outputs; N = ve("NORMALIZE", sal(n("GeometryNodeSampleNearestSurface", data_type="FLOAT_VECTOR", _ent={"Mesh": f, "Value": no}))); r = n("GeometryNodeRaycast", data_type="FLOAT", _ent={"Target Geometry": f, "Source Position": p, "Ray Direction": U, "Ray Length": 1.0}).outputs; return N, ma("MULTIPLY", ma("SUBTRACT", e[3], ve("DOT_PRODUCT", ve("SUBTRACT", p, c["Position"]), N, "Value")), ma("MULTIPLY", r["Is Hit"], ma("GREATER_THAN", ve("DOT_PRODUCT", r["Hit Normal"], U, "Value"), 0.0))), ma("ADD", r["Hit Distance"], e[3])      # por dónde está más cerca de salir y cuánto le falta (0 si está fuera: hacia arriba no encuentra una cara por dentro), y cuánto hacia arriba
    def tapa(w): c = n("GeometryNodeProximity", target_element="FACES", _ent={0: m}).outputs; N = ve("NORMALIZE", sal(n("GeometryNodeSampleNearestSurface", data_type="FLOAT_VECTOR", _ent={"Mesh": m, "Value": no}))); return por(N, ma("MULTIPLY", n("ShaderNodeClamp", _ent={0: ma("SUBTRACT", e[3], ve("DOT_PRODUCT", ve("SUBTRACT", p, c["Position"]), N, "Value")), 1: 0.0, 2: 0.025}).outputs[0], ma("MULTIPLY", ma("MULTIPLY", ma("MAXIMUM", ma("SUBTRACT", 1.0, delante), e[4]), w), ma("SUBTRACT", 1.0, poco(c["Distance"], 0.018, 0.038)))))      # por detrás y por los lados no hay regazo: por encima del pantalón mismo, donde lo toca. Si no, al agacharse mucho la cinturilla asoma a dientes por la espalda
    def sube(cuanto): N, s, d = mira(); w = ma("MULTIPLY", baja, cuanto); return ve("ADD", tapa(w), ve("ADD", por(U, ma("MULTIPLY", ma("MINIMUM", d, e[2]), ma("MULTIPLY", ma("MULTIPLY", poco(s, 0.0, 0.02), delante), w))), por(N, ma("MULTIPLY", n("ShaderNodeClamp", _ent={0: s, 1: 0.0, 2: 0.05}).outputs[0], ma("MULTIPLY", ma("SUBTRACT", 1.0, delante), w)))))
    ri, ro = n("GeometryNodeRepeatInput"), n("GeometryNodeRepeatOutput"); ri.pair_with_output(ro); ri.inputs["Iterations"].default_value = vueltas; L = g.links.new; an = at("antes", "FLOAT_VECTOR")
    L(n("GeometryNodeStoreNamedAttribute", data_type="FLOAT_VECTOR", domain="POINT", _ent={"Geometry": e[0], "Name": "antes", "Value": p}).outputs[0], ri.inputs["Geometry"])
    q = n("GeometryNodeRaycast", data_type="FLOAT", _ent={"Target Geometry": n("GeometryNodeSeparateGeometry", domain="FACE", _ent={0: e[0], 1: ma("LESS_THAN", delante, 0.3)}).outputs[0], "Source Position": an, "Ray Direction": U, "Ray Length": 1.0}).outputs; no_mas = ma("MINIMUM", no_mas, ma("ADD", ma("MULTIPLY", q["Hit Distance"], 0.55), ma("MULTIPLY", ma("SUBTRACT", 1.0, q["Is Hit"]), 1.0)))      # la espalda, donde está ahora
    tope = lambda v: por(v, ma("MINIMUM", 1.0, ma("DIVIDE", no_mas, ma("MAXIMUM", ve("LENGTH", v, s="Value"), 1e-6))))      # lo que se ha movido en total
    b = n("GeometryNodeBlurAttribute", data_type="FLOAT_VECTOR", _ent={"Iterations": tela}); L(ve("SUBTRACT", ve("ADD", p, sube(0.6)), an), next(x for x in b.inputs if x.enabled and x.name == "Value")); L(n("GeometryNodeSetPosition", _ent={"Geometry": ri.outputs["Geometry"], "Position": ve("ADD", an, tope(sal(b)))}).outputs[0], ro.inputs["Geometry"])
    x = n("GeometryNodeSetPosition", _ent={"Geometry": ro.outputs["Geometry"], "Position": ve("ADD", an, tope(ve("SUBTRACT", ve("ADD", p, sube(1.0)), an)))}).outputs[0]; N, s, _ = mira(); x = n("GeometryNodeSetPosition", _ent={"Geometry": x, "Offset": por(N, ma("MULTIPLY", n("ShaderNodeClamp", _ent={0: s, 1: 0.0, 2: 0.02}).outputs[0], baja))}).outputs[0]; x = n("GeometryNodeSetPosition", _ent={"Geometry": x, "Offset": tapa(baja)}).outputs[0]
    n("NodeGroupOutput", _ent={0: n("GeometryNodeRemoveAttribute", _ent={"Geometry": x, "Name": "antes"}).outputs[0]}); return g


def _faldon(o, rig, falda=None):
    """Qué parte de una camisa se posa: lo que cuelga cerca de la cadera (y no la manga que pasa entre las piernas); de eso, qué es lo de delante; y cuánto puede moverse cada punto sin salirse por la espalda, que en los costados es poco. Se mira en reposo, que doblado ya no se sabe. `falda`: qué puntos son de una falda, y entonces se posan ellos, desde la cintura, y los demás no."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    H = json.loads(rig["huesos"]); k = _talla(rig); c = np.array(H["thigh_l"][0]); o.data = o.data.copy(); v = coords(o.data.vertices); paso = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    de = paso(c[1] - v[:, 1], 0.02 * k, 0.07 * k); fa = paso(c[2] + 0.20 * k - v[:, 2], 0.0, 0.07 * k) * paso(c[0] + 0.15 * k - np.abs(v[:, 0]), 0.0, 0.04 * k)
    if falda is not None: fa = np.where(falda, paso(v[falda][:, 2].max() - v[:, 2], 0.0, 0.05 * k), 0.0); de = de * falda
    B = BVHTree.FromPolygons(v.tolist(), [tuple(f.vertices) for f in o.data.polygons if falda is None or falda[f.vertices[0]]]); hondo = np.zeros(len(v))
    for i in np.flatnonzero((fa > 0) & (de > 0)): q = B.ray_cast(Vector((v[i][0], 1.0, max(v[i][2], v[:, 2].min() + 0.06 * k))), Vector((0, -1, 0)))[0]; hondo[i] = q.y - v[i][1] if q else 0.0      # desde atrás, que por delante la botonadura va doble
    for n, x in (("delante", de), ("faldon", fa), ("tope", np.maximum(0.0 if falda is None else 0.06 * k, de * np.minimum(0.12 * k, 0.55 * hondo) * paso(hondo, 0.13 * k, 0.23 * k) + (1 - de) * 0.04 * k))): (o.data.attributes.get(n) or o.data.attributes.new(n, "FLOAT", "POINT")).data.foreach_set("value", x.astype(np.float32))      # una falda, que cae suelta, siempre puede apartarse algo


def _molde(o, rig, deja=None):
    """La misma prenda, a solas con su esqueleto y sin pintarse, y con cuatro puntos de más, los de las caderas y las rodillas: a la que mira la de arriba para posarse. Si mirase a la de verdad, que a su vez se mete por debajo de ella, se morderían la cola. `deja(sitio, hueso)`: con qué puntos se queda, si no hacen falta todos."""
    import bmesh
    nom = o.data.name + " (molde)"; me = bpy.data.meshes.new(nom) if deja else o.data.copy(); me.name = nom
    if deja:                                                   # de la piel, que tiene sus Shape Keys, una malla nueva: copiada con ellas, Blender no la guarda
        n = [g.name for g in o.vertex_groups]; bm = bmesh.new(); bm.from_mesh(o.data); d = bm.verts.layers.deform.verify(); de = lambda x: max(((w, n[g]) for g, w in x[d].items() if n[g].startswith("DEF-")), default=(0, ""))[1]; bmesh.ops.delete(bm, geom=[x for x in bm.verts if not deja(x.co, de(x))], context="VERTS"); bm.to_mesh(me); bm.free()
    q = bpy.data.objects.new(o.name + " (molde)", me); deja and [q.vertex_groups.new(name=x) for x in n]; next((c for c in o.users_collection if not c.library and not c.override_library), bpy.context.scene.collection).objects.link(q); q.parent = o.parent; q.matrix_parent_inverse = o.matrix_parent_inverse.copy(); q.matrix_basis = o.matrix_basis.copy(); q.hide_render = q.hide_viewport = True
    H = json.loads(rig["huesos"]); a = len(me.vertices); me.vertices.add(4)
    for i, (h, g) in enumerate(zip(("thigh_l", "calf_l", "thigh_r", "calf_r"), MUSLOS)): me.vertices[a + i].co = H[h][0]; (q.vertex_groups.get(g) or q.vertex_groups.new(name=g)).add([a + i], 1.0, "REPLACE")
    m, a = q.modifiers.new("Armature", "ARMATURE"), next(m for m in o.modifiers if m.type == "ARMATURE"); m.object = a.object; m.use_deform_preserve_volume = a.use_deform_preserve_volume; return q


def _al_aire(m):
    """Ese material, sin la sombra que lleva pintada cerca del borde de arriba de la prenda (su atributo `borde`). Es una copia de esta escena; en lo demás, el mismo."""
    s = m and m.node_tree and next((x for x in m.node_tree.links if x.from_node.type == "TEX_IMAGE" and x.from_node.image and "_ao" in x.from_node.image.name.lower()), None)
    if not s: return m
    q = next((x for x in bpy.data.materials if x.get("al_aire_de") == m.name_full), None)
    if q: return q
    de, a = (s.from_node.name, s.from_socket.name), (s.to_node.name, s.to_socket.identifier); q = m.copy(); q["al_aire_de"] = m.name_full; t = q.node_tree; n = nodos(t)
    x = n("ShaderNodeMix", data_type="RGBA"); t.links.new(n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": n("ShaderNodeAttribute", attribute_name="borde").outputs["Fac"], "From Min": 0.09, "From Max": 0.15, "To Min": 1.0, "To Max": 0.0}).outputs[0], x.inputs[0]); t.links.new(t.nodes[de[0]].outputs[de[1]], x.inputs[6]); x.inputs[7].default_value = (1, 1, 1, 1); t.links.new(x.outputs[2], next(e for e in t.nodes[a[0]].inputs if e.identifier == a[1])); return q


def cenida(p, eje, k):
    """Los puntos de una bota alta con la vuelta de la caña recogida: la que trae abría 22 cm, y con un pantalón por dentro parecía una campana. `eje`: de la rodilla al tobillo de cada pierna; lo que se aleja de él más que la pantorrilla se queda casi pegado. El pie no se toca."""
    p = np.array(p, float); R = 0.064 * k
    for a, b in eje:
        a, b = np.array(a, float), np.array(b, float); s = np.sign(b[0]) * p[:, 0] > 0; c = a + (b - a) * ((p[:, 2:3] - a[2]) / (b[2] - a[2])); d = p[:, :2] - c[:, :2]; r = np.maximum(1e-6, np.linalg.norm(d, axis=1)); q = np.where(r > R, (R + 0.16 * (r - R)) / r, 1.0); t = np.clip((p[:, 2] - b[2] - 0.02 * k) / (0.04 * k), 0, 1); w = t * t * (3 - 2 * t) * s
        p[:, :2] += d * ((q - 1) * w)[:, None]
    return p


def bota_alta(o, rig):
    """Lo mismo, en la prenda de esta escena."""
    if o["pieza"].partition("|")[2] not in V.ALTAS: return False
    H = json.loads(rig["huesos"]); o.data = o.data.copy(); o.data.vertices.foreach_set("co", cenida(coords(o.data.vertices), [H["calf_" + l] for l in "lr"], _talla(rig)).astype(np.float32).ravel()); o.data.update(); return True


def _entero(o, rig, salvo=()):
    """Un pantalón al que se le va a ver la cintura. Sin las máscaras con que el armario le esconde lo que tapa cada prenda de encima, que son para una camisa por fuera y quieta: si va metida no tapa nada, y si sube, quedaba un hueco negro.
    Y sin la sombra que trae pintada su textura, la de la camisa de su conjunto, casi negra hasta un palmo por debajo de la cintura: la de verdad ya la echa el sol. Deja en `borde` lo lejos que está cada punto de ella."""
    from mathutils.kdtree import KDTree
    for m in o.modifiers:
        if m.type == "MASK" and m.name.startswith("Par ") and m.name not in salvo: m.show_viewport = m.show_render = False
    o.data = me = o.data.copy(); v = coords(me.vertices); veces = {}; zc = json.loads(rig["huesos"])["thigh_l"][0][2]
    for f in me.polygons:
        for a in f.edge_keys: veces[a] = veces.get(a, 0) + 1
    borde = sorted({i for a, c in veces.items() if c == 1 and min(v[i][2] for i in a) > zc for i in a}); x = np.ones(len(v), np.float32)
    if borde: T = KDTree(len(borde)); [T.insert(v[i], i) for i in borde]; T.balance(); x[:] = [T.find(p)[2] / _talla(rig) for p in v]
    (me.attributes.get("borde") or me.attributes.new("borde", "FLOAT", "POINT")).data.foreach_set("value", x)
    for i, m in enumerate(me.materials): me.materials[i] = _al_aire(m)


def _como_mas_abajo(o, k, linea=0.045):
    """La tela de junto a la cintura, y la que se le ha añadido, con el dibujo de la de más abajo: en la textura está desteñida, que no se veía nunca. Cada punto toma el del que está igual de lejos al otro lado de una línea a `linea` metros del borde, como en un espejo: así no se nota dónde empieza.
    Todas las esquinas de una cara, del mismo trozo de la textura: si no, la cruzaría entera."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from mathutils.interpolate import poly_3d_calc
    me = o.data; uv = me.uv_layers.active
    if not uv: return 0
    v = [p.co.copy() for p in me.vertices]; b = np.empty(len(v), np.float32); me.attributes["borde"].data.foreach_get("value", b); U = np.empty(len(me.loops) * 2, np.float32); uv.data.foreach_get("uv", U); U = U.reshape(-1, 2); caras = [(tuple(p.vertices), tuple(p.loop_indices)) for p in me.polygons]; cerca = [i for i, (c, _) in enumerate(caras) if b[list(c)].mean() < linea]; de = sorted(set(range(len(caras))) - set(cerca))
    if not cerca or not de: return 0
    padre = {i: i for i in de}; lados = {}
    def raiz(i):
        while padre[i] != i: padre[i] = padre[padre[i]]; i = padre[i]
        return i
    for i in de:
        c, l = caras[i]
        for a in range(len(c)):
            p, q = sorted(((c[a], l[a]), (c[a - 1], l[a - 1]))); s = (p[0], q[0], *U[p[1]].round(4).tolist(), *U[q[1]].round(4).tolist())
            if s in lados: padre[raiz(i)] = raiz(lados[s])
            lados[s] = i
    trozos = {}; [trozos.setdefault(raiz(i), []).append(i) for i in de]; arbol = lambda l: BVHTree.FromPolygons(v, [caras[i][0] for i in l]); todos = arbol(de); suyo = {}
    baja = lambda p, d: p - Vector((0, 0, 2 * (linea - d) * k))
    for i in cerca:
        c, l = caras[i]; f = todos.find_nearest(baja(sum((v[j] for j in c), Vector()) / len(c), float(b[list(c)].mean())))[2]; r = raiz(de[f]); T = suyo.get(r) or suyo.setdefault(r, arbol(trozos[r]))
        for j, a in zip(c, l): p, _, f, _ = T.find_nearest(baja(v[j], float(b[j]))); q, w = caras[trozos[r][f]]; uv.data[a].uv = (np.array(poly_3d_calc([v[x] for x in q], p)) @ U[list(w)]).tolist()
    return len(cerca)


def _con_cintura(o, camisa, rig, sube=(0.03, 0.06, 0.10), dentro=0.007):
    """El pantalón de los conjuntos de partida acaba donde empieza la camisa, sin cintura. Si la camisa sube, por ahí se veía otro hueco: aquí se le añade la tela que falta, por dentro de la camisa y moviéndose con ella."""
    import bmesh
    from mathutils import Vector
    from mathutils.kdtree import KDTree
    k = _talla(rig); zc = json.loads(rig["huesos"])["thigh_l"][0][2]; v, w = camisa.data.vertices, [g.name for g in camisa.vertex_groups]; T = KDTree(len(v)); [T.insert(p.co, i) for i, p in enumerate(v)]; T.balance(); o.data = o.data.copy(); g = {x.name: x.index for x in o.vertex_groups}; bm = bmesh.new(); bm.from_mesh(o.data); de = bm.verts.layers.deform.verify(); lejos = bm.verts.layers.float["borde"]; borde = [a for a in bm.edges if a.is_boundary and min(p.co.z for p in a.verts) > zc]; z0 = {}
    for h in sube if borde else ():
        r = bmesh.ops.extrude_edge_only(bm, edges=borde); antes = {a: b for a, b in ((next((x for x in (e.other_vert(q) for e in q.link_edges) if x not in r["geom"]), None), q) for q in r["geom"] if isinstance(q, bmesh.types.BMVert)) if a}
        for a, q in antes.items():
            z0[q] = z0.pop(a, None) or a.co.z; _, i, _ = T.find(Vector((a.co.x, a.co.y, z0[q] + h * k))); q.co = v[i].co - v[i].normal * dentro * k; q[lejos] = -h; q[de].clear()
            for x in v[i].groups:
                n = w[x.group]
                if x.weight > 0.001 and n.startswith("DEF-"):
                    if n not in g: g[n] = o.vertex_groups.new(name=n).index
                    q[de][g[n]] = x.weight
        for c in (c for c in r["geom"] if isinstance(c, bmesh.types.BMFace)):
            c.smooth = True; ve = next((x for e in c.edges for x in e.link_faces if x is not c and x not in r["geom"]), None)
            if ve: c.material_index = ve.material_index
        borde = [e for e in r["geom"] if isinstance(e, bmesh.types.BMEdge) and e.is_boundary and all(q in z0 for q in e.verts)]
    bm.normal_update(); bm.to_mesh(o.data); bm.free(); o.data.update()


def _recorta(camisa, falda, k, deja=0.04):
    """De una camisa metida en el pantalón (o en la falda), lo que queda más de `deja` metros por debajo de la cintura no se ve nunca, y al doblarse asomaba a trozos por la espalda: fuera."""
    import bmesh
    from mathutils.bvhtree import BVHTree
    B = BVHTree.FromPolygons([tuple(v.co) for v in falda.data.vertices], [tuple(f.vertices) for f in falda.data.polygons]); alto = max(v.co.z for v in falda.data.vertices); arriba = type(falda.data.vertices[0].co)((0, 0, deja * k)); camisa.data = camisa.data.copy(); bm = bmesh.new(); bm.from_mesh(camisa.data); fuera = []
    for v in bm.verts:
        if v.co.z > alto: continue
        q, n, _, d = B.find_nearest(v.co, 0.05 * k); a = B.find_nearest(v.co + arriba, 0.05 * k)[0]
        if q is not None and (v.co - q).dot(n) < 0.002 * k and a is not None and a.z > v.co.z + (deja - 0.01) * k: fuera.append(v)      # la cintura no está a la misma altura por delante que por detrás: se mira si ahí mismo sigue habiendo pantalón
    bmesh.ops.delete(bm, geom=fuera, context="VERTS"); bm.to_mesh(camisa.data); bm.free(); camisa.data.update(); return len(fuera)


def _por_encima(o, b, k, vueltas=7):
    """Las dos piezas de un bañador van igual de pegadas al cuerpo, y donde se montan asomaba una a través de la otra, a mordiscos (30-12-2026). La de arriba (`o`) pasa por encima del grueso de la de abajo (`b`), y al salir de ella vuelve poco a poco a su sitio. En reposo, que las dos se mueven con el mismo cuerpo. False si no se montan, o si alguna va suelta."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    v = coords(o.data.vertices); B = BVHTree.FromPolygons(coords(b.data.vertices).tolist(), [tuple(f.vertices) for f in b.data.polygons]); pasa = next((m.thickness for m in b.modifiers if m.type == "SOLIDIFY"), 0.001) + 0.0008 * k; sube, s = np.zeros(len(v)), []
    for i, p in enumerate(v):
        q, n, _, d = B.find_nearest(Vector(p), 0.03 * k)
        if q is not None and (abs(x := (Vector(p) - q).dot(n)) > 0.75 * d or d < 1e-4): s.append(abs(x)); sube[i] = max(0.0, pasa - x)
    if len(s) < 25 or np.median(s) > 0.004 * k: return False
    a = np.empty(len(o.data.edges) * 2, int); o.data.edges.foreach_get("vertices", a); a = a.reshape(-1, 2); cuantos = np.maximum(1, np.bincount(a.ravel(), minlength=len(v)))
    for _ in range(vueltas): sube = np.maximum(sube, 0.94 * (np.bincount(a[:, 0], sube[a[:, 1]], len(v)) + np.bincount(a[:, 1], sube[a[:, 0]], len(v))) / cuantos)
    N = np.empty(len(v) * 3); o.data.vertices.foreach_get("normal", N); o.data = o.data.copy(); o.data.vertices.foreach_set("co", (v + N.reshape(-1, 3) * np.minimum(sube, 0.006 * k)[:, None]).astype(np.float32).ravel()); o.data.update(); return True


def cual_va_debajo(a, b, k=1.0):
    """De dos prendas en reposo, cuál va por dentro: la que tiene casi todos sus puntos detrás de la tela de la otra donde se montan. (la de dentro, la de fuera, en qué parte), o None si no se montan."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    va, vb = coords(a.data.vertices), coords(b.data.vertices); B = BVHTree.FromPolygons(vb.tolist(), [tuple(f.vertices) for f in b.data.polygons]); lo, hi = vb.min(0) - 0.01, vb.max(0) + 0.01; i = np.flatnonzero(((va > lo) & (va < hi)).all(1)); r = []
    for j in i[:: max(1, len(i) // 900)]:
        q, n, _, d = B.find_nearest(Vector(va[j]), 0.03 * k)
        if q is not None and abs(s := (Vector(va[j]) - q).dot(n)) > 0.75 * d: r.append(s < 0)
    if len(r) < 25: return None
    m = float(np.mean(r)); return (a, b, m) if m >= 0.5 else (b, a, 1 - m)


def prendas_en_orden(lleva, rig):
    """La camisa que va por fuera, por fuera, también al andar: el pantalón se asomaba por encima de ella, a dentelladas, en la cadera (29-12-2026). Y al agacharse se posa en los muslos, que la atravesaban. `lleva`: {hueco: pieza a la vista}."""
    b = lleva.get("abajo"); r = []; k = float(rig["escala"])
    for h in ("arriba", "cosido"):
        if b and lleva.get(h) and "|corte|" in b["pieza"] and "|corte|" in lleva[h]["pieza"] and _por_encima(lleva[h], b, _talla(rig)): r.append((b["pieza"], lleva[h]["pieza"], 1.0)); continue      # la de abajo se queda escondida donde la tapa la otra, que tan ceñida no se levanta
        q = lleva.get(h) and b and cual_va_debajo(b, lleva[h], k)
        if not q or q[2] < 0.70: continue
        _entero(b, rig, {"Par " + corto(z["pieza"])} if (z := lleva.get("calzado")) else ())      # metido en una bota alta sigue sin verse: asomaba por el tobillo
        if q[0] is b:                                          # y ella no se esconde donde el armario creía que iba metida por dentro: le faltaba un trozo del bajo
            for m in q[1].modifiers:
                if m.type == "MASK" and m.name == "Par " + corto(b["pieza"]): m.show_viewport = m.show_render = False
            _con_cintura(b, q[1], rig)
        _como_mas_abajo(b, _talla(rig))
        if q[0] is b: _faldon(q[1], rig); posa = dict(Molde=_molde(b, rig), Hasta=0.12 * _talla(rig), Holgura=0.0035 * _talla(rig)); _pon_nodos(q[1], _se_posa(), **posa)
        else: _recorta(*q[:2], _talla(rig))
        fuera = q[1]
        if any(m.type == "SOLIDIFY" for m in fuera.modifiers):      # una tela con su grosor tiene dos caras, y la de dentro mira al revés: la otra prenda se creía por fuera, y salía entera a través de ella (30-12-2026). Se mira en una copia de una sola cara
            fuera = _molde(q[1], rig); q[0] is b and _pon_nodos(fuera, _se_posa(), **posa)
        _pon_nodos(q[0], _por_debajo(), Prenda=fuera, Hasta=0.030 * k, Holgura=0.0025 * k); r.append((q[0]["pieza"], q[1]["pieza"], round(q[2], 2)))
    return r


TRAJE = "|male_elegantsuit01"      # en esa tela, un dibujo casi no se nota; y las rayas son un hilo, a lo largo


def _con_dibujo(m, que, fuerza=1.0):
    """Ese material, con un dibujo de los de `cortes.py` encima de su tela, con el color de la prenda y el segundo; donde la tela tiene botones o deja ver lo de debajo, no. Es una copia de esta escena; en lo demás, el mismo. Un material que no es de tela se queda como está."""
    if not m or not m.node_tree: return m
    at = lambda t, x: next((y for y in t.nodes if y.type == "ATTRIBUTE" and y.attribute_name == x), None); clave = f"{m.name_full} · {que}"; q = next((x for x in bpy.data.materials if x.get("dibujo_de") == clave), None)
    if q or not at(m.node_tree, "color_tela"): return q or m
    import cortes as CO
    import materiales as MT
    q = m.copy(); q["dibujo_de"] = clave; t = q.node_tree; n = nodos(t); L = t.links; mat = lambda op, x, y=0.0, z=None: n("ShaderNodeMath", operation=op, _ent={0: x, 1: y, **({2: z} if z is not None else {})}).outputs[0]; mez = lambda f, x, y: n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": f, 6: x, 7: y}).outputs[2]; entra = lambda e: e.links[0].from_socket if e.links else (tuple(e.default_value) if hasattr(e.default_value, "__len__") else e.default_value); sale = lambda s: s.links[0].to_node
    r = at(t, "rayas"); donde = 1.0
    if r: por = sale(sale(r.outputs["Fac"]).outputs[0]); donde, x = entra(por.inputs[1]), sale(por.outputs[0])      # materiales.franjas: donde irían las rayas
    else: a = at(t, "color_tela"); donde = entra(sale(a.outputs["Alpha"]).inputs[1]) if sale(a.outputs["Alpha"]).type == "MATH" else 1.0; s = at(t, "color_segundo"); x = sale(sale(s.outputs["Alpha"]).outputs[0]) if s else sale(a.outputs["Alpha"])      # un pantalón o una falda no llevan rayas: encima de sus dos colores
    van = [l.to_socket for l in x.outputs[2].links]; c1 = entra(x.inputs[6]) if r else x.outputs[2]; f = next((entra(y.inputs["Scale"]) for y in t.nodes if y.type == "VECT_MATH" and y.operation == "SCALE" and y.inputs["Scale"].links), None); c2 = MT.parametro(n, "color_segundo", "#e9e6df")
    if f is not None: c2 = n("ShaderNodeVectorMath", operation="SCALE", _ent={0: c2, "Scale": f}).outputs[0]      # con las mismas arrugas que la tela
    uv = n("ShaderNodeSeparateXYZ", _ent={"Vector": n("ShaderNodeUVMap", uv_map="dibujo").outputs[0]}).outputs; fl = mez(fuerza, c1, c2) if fuerza < 1 else c2; c = mez(mat("LESS_THAN", mat("FRACT", mat("ADD", mat("DIVIDE", uv[0], 0.017), 50.0)), 0.13), c1, fl) if fuerza < 1 and que.startswith("rayas") else CO._dibuja(n, que, uv[0], uv[1], c1, fl, mat, mez, None); c = c if isinstance(donde, float) and donde == 1.0 else mez(donde, c1, c)
    for e in van: L.new(c, e)
    return q


def estampa(o, rig, que):
    """Flores, lunares, cuadros, hojas o rayas en una prenda que viene lisa: una camisa, una falda, un vestido cosido."""
    traje = TRAJE in o["pieza"]; me = _extendida(o, rig, "dibujo")
    for j, m in enumerate(me.materials): me.materials[j] = _con_dibujo(m, que, 0.42 if traje else 1.0)


def _extendida(o, rig, nombre):
    """La tela extendida, en metros, con la prenda en reposo: ahí se pinta su dibujo. Por el tronco y las piernas se mira de frente o de lado, según hacia dónde da cada cara, con la costura en el costado; por la manga, lo mismo a lo largo del brazo. En el vuelo de una falda no se estira."""
    o.data = me = o.data.copy(); H = json.loads(rig["huesos"]); v = coords(me.vertices); w = np.zeros((len(v), 2)); br = {g.index: 0 if ".L" in g.name else 1 for g in o.vertex_groups if g.name.startswith(("DEF-upper_arm", "DEF-forearm"))}
    for i, p in enumerate(me.vertices):
        for g in p.groups:
            if g.group in br: w[i, br[g.group]] += g.weight
    N = np.empty(len(me.polygons) * 3); me.polygons.foreach_get("normal", N); N = N.reshape(-1, 3); cu = np.empty(len(me.polygons), int); me.polygons.foreach_get("loop_total", cu); cara = np.repeat(np.arange(len(cu)), cu); i = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", i); media = lambda x: np.bincount(cara, x[i], len(cu)) / cu
    lado = np.abs(N[:, 0]) > 1.15 * np.abs(N[:, 1]); p = v[i]; u = np.where(lado[cara], p[:, 1] * np.sign(N[cara, 0]), p[:, 0] * -np.sign(N[cara, 1])) + 0.37 * lado[cara]; z = p[:, 2].copy()      # que por la espalda y por los costados no salga al revés
    for s, l in enumerate("lr"):
        es = (media(w[:, s]) > 0.5)[cara]
        if not es.any(): continue
        a, b = (np.array(H[n + l][0]) for n in ("upperarm_", "hand_")); e = (b - a) / np.linalg.norm(b - a); y = np.array([0.0, -1.0, 0.0]); y -= e * (y @ e); y /= np.linalg.norm(y); x = np.cross(e, y); d = p[es] - a; nx, ny = N[cara[es]] @ x, N[cara[es]] @ y; la = np.abs(nx) > 1.15 * np.abs(ny); u[es], z[es] = np.where(la, (d @ y) * -np.sign(nx), (d @ x) * np.sign(ny)) + 0.37 * la, a[2] - d @ e
    uv = me.uv_layers.get(nombre) or me.uv_layers.new(name=nombre, do_init=False); uv.data.foreach_set("uv", np.stack([u, z], 1).astype(np.float32).ravel()); return me


VUELTA = 132       # los puntos que lleva cada vuelta de una falda (cortes._falda)


def de_la_falda(n, lados):
    """De una prenda cortada, de `n` puntos y con esas aristas (parejas de puntos): cuáles son los de su falda, que es una pieza suelta hecha a vueltas. Ninguno, si no lleva."""
    de = np.arange(n)
    while True:                                                # de qué pieza es cada punto: el número más bajo de los que están unidos a él
        x = de.copy(); np.minimum.at(x, lados[:, 0], de[lados[:, 1]]); np.minimum.at(x, lados[:, 1], de[lados[:, 0]]); x = x[x]
        if (x == de).all(): return np.isin(de, [i for i, c in zip(*np.unique(de, return_counts=True)) if c >= 8 * VUELTA and c % VUELTA == 0])
        de = x


def faldita(o, rig, piel):
    """La falda corta de un bañador, o un pareo, también se posa en los muslos de quien dobla las piernas: los sigue casi del todo, y ese casi bastaba para que la atravesaran al cavar en la playa (30-12-2026). Es lo mismo que el bajo de una camisa en el regazo, y lo de debajo es la piel. False si esa prenda no tiene falda."""
    me = o.data; a = np.empty(len(me.edges) * 2, int); me.edges.foreach_get("vertices", a); cual = de_la_falda(len(me.vertices), a.reshape(-1, 2))
    if not cual.any(): return False
    k, H = _talla(rig), json.loads(rig["huesos"]); alto, bajo = H["thigh_l"][0][2] + 0.17 * k, H["calf_l"][0][2] - 0.04 * k; _faldon(o, rig, cual); _pon_nodos(o, _se_posa(), Molde=_molde(piel, rig, lambda p, h: bajo < p.z < alto and h.startswith(("DEF-thigh", "DEF-spine", "DEF-pelvis", "DEF-shin"))), Hasta=0.12 * k, Holgura=0.004 * k, **{"Ceñida": 1.0}); return True


TRAMOS = 18        # en cuántos puntos de cada pelo se mira por dónde va: lo demás va con ellos, y los rizos no se aplastan


def suelto(p, de):
    """De cada pelo, desde qué punto cuelga: (cuál es, contando desde la raíz; a qué largo cae; y de 0 a 1, cuánto le puede su peso), y el centro y los radios del cráneo. `p`: los puntos, con la cabeza derecha; `de`: dónde empieza cada pelo, y el final.
    Hasta la altura de la oreja lo sostiene la cabeza. Lo que se queda de pie, o recogido en un moño, no cuelga: lo dice hacia dónde va su punta."""
    p, de = np.asarray(p, float), np.asarray(de, int); a, b = de[:-1], de[1:]; r = p[a]; m = r.mean(0) * [0, 1, 1]; M = np.c_[r[:, 0] ** 2, (r[:, 1] - m[1]) ** 2, (r[:, 2] - m[2]) ** 2, r[:, 1] - m[1], r[:, 2] - m[2]]
    A, B, C, E, F = np.linalg.lstsq(M, np.ones(len(r)), rcond=None)[0]; medio = 0.5 * np.ptp(r, axis=0)
    if min(A, B, C) > 0: c = m + [0, -E / (2 * B), -F / (2 * C)]; k = 1 + E * E / (4 * B) + F * F / (4 * C); rad = np.clip(np.sqrt(k / np.array([A, B, C])), 0.8 * medio, 1.5 * medio)
    else: c, rad = 0.5 * (r.min(0) + r.max(0)) * [0, 1, 1], medio      # de tan pocas raíces no sale un cráneo: la caja que ocupan
    paso = np.r_[0.0, np.linalg.norm(np.diff(p, axis=0), axis=1)]; paso[a] = 0; s = np.cumsum(paso); s -= np.repeat(s[a], b - a); lejos = (np.linalg.norm((p - c) / rad, axis=1) - 1) * rad.mean(); cogido = (p[:, 2] > c[2] - 0.25 * rad[2]) | (lejos < 0.012)
    i = np.arange(len(p)); u = np.minimum(np.maximum.reduceat(np.where(cogido, i, 0), a), b - 1); u = np.maximum(u, a); v = p[b - 1] - p[u]; L = s[b - 1] - s[u]; ab = -v[:, 2] / np.maximum(1e-6, np.linalg.norm(v, axis=1)); g = lambda x, y, z: (lambda t: t * t * (3 - 2 * t))(np.clip((z - x) / (y - x), 0, 1))
    return u - a, s[u], g(0.25, 0.70, ab) * g(0.03, 0.07, L), c, rad


def _cae():
    """Los nodos que mueven el pelo suelto. Cada pelo gira en el punto donde deja de apoyarse en la cabeza hasta colgar a plomo, y se aparta de ahí lo que se apartan las tres mechas que tiene más cerca (`peina`: su peso, su inercia y con qué
    tropiezan); y lo que aun así cae dentro de la ropa o de la piel que de verdad hay ahí, se apoya por fuera. Con la cabeza derecha y quieta no cambia nada, y no cuesta: ni se calcula. Solo depende del fotograma."""
    g, n, e = _nodos("El pelo cae", ("Cabeza", "Object"), ("Pecho", "Object"), ("Talla", "Float"), ("Cuerpo", "Object"), ("Ropa", "Object"), ("Encima", "Object"), ("Mechas", "Object"), ("Cuántas", "Int"), ("Momentos", "Int"))
    if not n: return g
    ma = lambda op, a, b=0.0: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]; ve = lambda op, a, b=(0, 0, 0), s="Vector": n("ShaderNodeVectorMath", operation=op, _ent={0: a, 1: b}).outputs[s]; por = lambda v, k: n("ShaderNodeVectorMath", operation="SCALE", _ent={0: v, "Scale": k}).outputs[0]; dot = lambda a, b: ve("DOT_PRODUCT", a, b, "Value")
    ram = lambda x, a, b: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": x, "From Min": a, "From Max": b}).outputs[0]; lee = lambda k, t="FLOAT": n("GeometryNodeInputNamedAttribute", data_type=t, _ent={"Name": k}).outputs[0]; mz = lambda f, a, b: n("ShaderNodeMix", data_type="VECTOR", _ent={0: f, 4: a, 5: b}).outputs[1]; mira = lambda op, a, b: n("FunctionNodeCompare", data_type="FLOAT", operation=op, _ent={"A": a, "B": b}).outputs[0]
    info = lambda o, sp="RELATIVE": n("GeometryNodeObjectInfo", transform_space=sp, _ent={"Object": o}).outputs; ca, pe = info(e["Cabeza"]), info(e["Pecho"]); gira = lambda v, r: n("FunctionNodeRotateVector", _ent={0: v, 1: r}).outputs[0]; L = g.links.new; pos = n("GeometryNodeInputPosition").outputs[0]; indice = n("GeometryNodeInputIndex").outputs[0]
    toma = lambda geo, v, j: next(s for s in n("GeometryNodeSampleIndex", data_type="FLOAT_VECTOR", domain="POINT", clamp=True, _ent={"Geometry": geo, "Value": v, "Index": j}).outputs if s.enabled); xyz = lambda v: n("ShaderNodeSeparateXYZ", _ent={"Vector": v}).outputs
    yo = info(n("GeometryNodeSelfObject").outputs[0], "ORIGINAL"); plomo = gira((0, 0, -1.0), n("FunctionNodeInvertRotation", _ent={0: yo["Rotation"]}).outputs[0]); d = gira((0, 0, -1.0), ca["Rotation"]); eje = ve("CROSS_PRODUCT", d, plomo); an = ma("ARCTAN2", ve("LENGTH", eje, s="Value"), dot(d, plomo))
    # las mechas, en este fotograma: lo que se aparta de ir a plomo cada uno de sus puntos
    son = ma("MULTIPLY", e["Cuántas"], float(ME.PUNTOS)); de = n("GeometryNodeObjectInfo", transform_space="ORIGINAL", _ent={"Object": e["Mechas"]}).outputs["Geometry"]; q = xyz(toma(de, pos, ma("ADD", ma("MULTIPLY", e["Momentos"], son), ma("MAXIMUM", ma("SUBTRACT", n("GeometryNodeInputSceneTime").outputs["Frame"], 1.0), 0.0))))      # detrás de los momentos va, por fotograma, entre qué dos cae (`melena.entre`)
    ahora = n("GeometryNodePoints", _ent={"Count": son, "Position": mz(q["Z"], *(toma(de, pos, ma("ADD", ma("MULTIPLY", q[k], son), indice)) for k in "XY"))}).outputs[0]
    # dónde deja de apoyarse cada pelo: uno por pelo, no por punto
    k = n("GeometryNodePointsOfCurve", _ent={"Curve Index": indice, "Sort Index": lee("suelto_k", "INT")}).outputs["Point Index"]; en = n("GeometryNodeFieldAtIndex", data_type="FLOAT_VECTOR", domain="POINT", _ent={"Index": k, "Value": pos}).outputs[0]
    cu = n("GeometryNodeCaptureAttribute", domain="CURVE"); [cu.capture_items.new(t, q) for t, q in (("VECTOR", "En"), ("FLOAT", "Largo"))]; L(e["Geometry"], cu.inputs["Geometry"]); L(en, cu.inputs["En"]); L(n("GeometryNodeSplineLength").outputs["Length"], cu.inputs["Largo"]); A, largo = cu.outputs["En"], cu.outputs["Largo"]
    cuelga = lambda s: ma("MULTIPLY", ram(ma("SUBTRACT", s, lee("suelto_s")), 0.0, ME.CUELGA), lee("suelto_c")); cae = lambda w: n("ShaderNodeVectorRotate", rotation_type="AXIS_ANGLE", _ent={"Vector": pos, "Center": A, "Axis": eje, "Angle": ma("MULTIPLY", an, w)}).outputs[0]; por_el_pelo = n("GeometryNodeSplineParameter").outputs
    va = ma("MULTIPLY", ma("DIVIDE", por_el_pelo["Index"], TRAMOS - 1.0), largo); w = cuelga(va); s = lee("suelto_s"); v = ma("MULTIPLY", n("ShaderNodeClamp", _ent={0: ma("DIVIDE", ma("SUBTRACT", va, s), ma("MAXIMUM", ma("SUBTRACT", largo, s), 1e-4))}).outputs[0], ME.PUNTOS - 1.0); j = ma("MINIMUM", ma("FLOOR", v), ME.PUNTOS - 2.0); f = ma("SUBTRACT", v, j); aparta = None      # en unos pocos puntos de cada uno, repartidos por igual
    for m, pesa in zip(xyz(lee("mecha_de", "FLOAT_VECTOR")), xyz(lee("mecha_pesa", "FLOAT_VECTOR"))): i = ma("ADD", ma("MULTIPLY", m, float(ME.PUNTOS)), j); x = por(mz(f, toma(ahora, pos, i), toma(ahora, pos, ma("ADD", i, 1.0))), pesa); aparta = x if aparta is None else ve("ADD", aparta, x)
    aparta = gira(por(aparta, ram(lee("suelto_c"), 0.0, 0.3)), ca["Rotation"])
    def apoya(m):
        """Por fuera de lo que lleva puesto y de su piel, tal como están en ese fotograma: lo que tropieza las mechas es un cuerpo sencillo, sin cuellos, sin hombreras y sin pliegues. Lo que estaba más hondo queda más pegado: el mechón conserva algo de su grueso."""
        k = e["Talla"]; todos = n("GeometryNodeJoinGeometry"); [L(n("GeometryNodeObjectInfo", transform_space="RELATIVE", _ent={"Object": e[q]}).outputs["Geometry"], todos.inputs[0]) for q in ("Cuerpo", "Ropa", "Encima")]; lejos = ve("LENGTH", ve("SUBTRACT", pos, pe["Location"]), s="Value"); aqui = lambda r: ma("LESS_THAN", lejos, ma("MULTIPLY", k, r)); f = n("GeometryNodeSeparateGeometry", domain="FACE", _ent={0: todos.outputs[0], 1: aqui(0.46)}).outputs[0]
        c = n("GeometryNodeProximity", target_element="FACES", _ent={0: f}).outputs; N = ve("NORMALIZE", next(s for s in n("GeometryNodeSampleNearestSurface", data_type="FLOAT_VECTOR", _ent={"Mesh": f, "Value": n("GeometryNodeInputNormal").outputs[0]}).outputs if s.enabled)); a = ma("MULTIPLY", k, 0.014); s = ma("MINIMUM", dot(ve("SUBTRACT", pos, c["Position"]), N), a); cuanto = lee("suelto_m")
        sale = ma("MULTIPLY", ma("SUBTRACT", ma("MULTIPLY", a, ma("EXPONENT", ma("DIVIDE", ma("SUBTRACT", s, a), ma("MULTIPLY", a, 2.2)))), s), ma("MULTIPLY", cuanto, ram(ma("DIVIDE", s, k), -0.11, -0.07))); return n("GeometryNodeSetPosition", _ent={"Geometry": m, "Selection": n("FunctionNodeBooleanMath", operation="AND", _ent={0: mira("GREATER_THAN", cuanto, 0.02), 1: aqui(0.40)}).outputs[0], "Offset": por(N, sale)}).outputs[0]
    cuelgan = mira("GREATER_THAN", lee("suelto_c"), 0.01); pone = lambda m, q: n("GeometryNodeSetPosition", _ent={"Geometry": m, "Selection": cuelgan, "Position": q}).outputs[0]; guarda = lambda m, k, x, t="FLOAT": n("GeometryNodeStoreNamedAttribute", data_type=t, domain="POINT", _ent={"Geometry": m, "Selection": cuelgan, "Name": k, "Value": x}).outputs[0]
    m = n("GeometryNodeResampleCurve", _ent={"Curve": cu.outputs["Geometry"], "Count": TRAMOS}).outputs[0]; P = cae(w); m = guarda(guarda(m, "suelto_p", P, "FLOAT_VECTOR"), "suelto_a", aparta, "FLOAT_VECTOR"); m = guarda(m, "suelto_m", ma("MULTIPLY", ram(ve("LENGTH", ve("SUBTRACT", ve("ADD", lee("suelto_p", "FLOAT_VECTOR"), lee("suelto_a", "FLOAT_VECTOR")), pos), s="Value"), 0.003, 0.02), ram(w, 0.0, 0.25))); m = apoya(pone(m, ve("ADD", lee("suelto_p", "FLOAT_VECTOR"), lee("suelto_a", "FLOAT_VECTOR"))))
    # lo que se ha apartado cada uno de esos puntos se lo aparta el trozo de pelo que tiene al lado: los rizos no se aplastan
    u = ma("MULTIPLY", por_el_pelo["Factor"], TRAMOS - 1.0); i = ma("MINIMUM", ma("FLOOR", u), TRAMOS - 2.0); va = ma("ADD", ma("MULTIPLY", n("GeometryNodeCurveOfPoint").outputs["Curve Index"], float(TRAMOS)), i); fue = ve("SUBTRACT", pos, lee("suelto_p", "FLOAT_VECTOR")); ya = pone(cu.outputs["Geometry"], ve("ADD", cae(cuelga(por_el_pelo["Length"])), mz(ma("SUBTRACT", u, i), toma(m, fue, va), toma(m, fue, ma("ADD", va, 1.0)))))
    algo = n("GeometryNodeAttributeStatistic", data_type="FLOAT", domain="POINT", _ent={"Geometry": ahora, 2: ve("LENGTH", pos, s="Value")}).outputs["Max"]; n("NodeGroupOutput", _ent={0: n("GeometryNodeSwitch", input_type="GEOMETRY", _ent={"Switch": n("FunctionNodeBooleanMath", operation="OR", _ent={0: mira("GREATER_THAN", an, float(np.radians(3.0))), 1: mira("GREATER_THAN", algo, 0.0015)}).outputs[0], "False": e["Geometry"], "True": ya}).outputs[0]}); return g


def _con_el_hueso(rig, hueso, nombre):
    """Un Empty que se mueve lo que se mueve ese hueso: con el cuerpo como se modeló está en el origen, sin girar."""
    from mathutils import Matrix
    o = next((x for x in rig.children if x.get("con_el_hueso") == hueso), None)
    if o: return o
    b = rig.data.bones[hueso]; o = bpy.data.objects.new(nombre, None); o["con_el_hueso"] = hueso; o.empty_display_size = 0.05; bpy.context.scene.collection.objects.link(o); o.parent, o.parent_type, o.parent_bone = rig, "BONE", hueso; o.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted(); return o


def el_pelo_cae(rig, o, piel, ropa=()):
    """Una melena, una coleta o unas trenzas iban tiesas con la cabeza: al agacharse salían disparadas hacia atrás (30-12-2026). Aquí, lo que cuelga, cuelga. `ropa`: lo que lleva de cintura para arriba."""
    d = o.data; n = len(d.curves)
    if n < 50 or "DEF-spine.003" not in rig.data.bones or "DEF-spine.006" not in rig.data.bones: return False
    p = np.empty(len(d.points) * 3, np.float32); d.attributes["position"].data.foreach_get("vector", p); de = np.empty(n + 1, np.int32); d.curve_offset_data.foreach_get("value", de); p = p.reshape(-1, 3); k, s, c, ce, ra = suelto(p, de)
    if (c > 0.3).mean() < 0.04: return False                 # un corte corto, un afro o un moño: no hay nada que cuelgue
    t = _talla(rig); H = lambda h: np.array(rig.data.bones[h].head_local); nu = H("DEF-spine.004"); q = coords(piel.data.vertices); q = q[(np.abs(q[:, 0]) < 0.08 * t) & (np.abs(nu[2] - 0.15 * t - q[:, 2]) < 0.05 * t)]; y0, y1 = (float(q[:, 1].min()), float(q[:, 1].max())) if len(q) > 9 else (float(nu[1]) - 0.13 * t, float(nu[1]) + 0.09 * t); y = 0.5 * (y0 + y1)      # el pecho y la espalda, a un palmo por debajo del cuello
    [_apunta(d, nombre, v) for nombre, v in (("suelto_k", k), ("suelto_s", s), ("suelto_c", c))]; quien = rig.get("quien") or o.name; hombro = abs(H("DEF-upper_arm.L")[0]) if "DEF-upper_arm.L" in rig.data.bones else 0.155 * t
    o["melena"] = json.dumps({"nuca": nu.tolist(), "craneo": ce.tolist(), "radios": (ra + 0.004).tolist(), "cuello": 0.050 * t, "tronco": [float(hombro) + 0.02 * t, 0.5 * (y1 - y0) + 0.012, y], "talla": t})      # con qué tropieza: `peina`
    _pon_nodos(o, _cae(), Cabeza=_con_el_hueso(rig, "DEF-spine.006", f"Con la cabeza · {quien}"), Pecho=_con_el_hueso(rig, "DEF-spine.003", f"Con el pecho · {quien}"), Talla=float(t), Cuerpo=piel, **dict(zip(("Ropa", "Encima"), ropa))); return True


def _apunta(d, nombre, v):
    """Un número, o tres, para cada pelo."""
    v = np.asarray(v); tipo = "FLOAT_VECTOR" if v.ndim == 2 else "INT" if v.dtype.kind == "i" else "FLOAT"; (d.attributes.get(nombre) or d.attributes.new(nombre, tipo, "CURVE")).data.foreach_set("vector" if v.ndim == 2 else "value", v.ravel().astype(np.int32 if tipo == "INT" else np.float32))


def _sin_nadie(cuerpos=("MESH", "CURVES", "CURVE", "VOLUME", "POINTCLOUD", "META")): return {o: o.hide_viewport for o in bpy.context.scene.objects if o.type in cuerpos}


def peina(esc, gente, total, suelo=None):
    """Por dónde va cada melena durante toda la escena, con todos ya moviéndose: lo calcula `melena.py` una vez, y se queda en la escena. `gente`: (nombre, rig); `suelo(x, y)`: a qué altura está. Devuelve {nombre: cuántas mechas, y lo más que se mueve una en un fotograma, en cm}."""
    van = [(q, r, o, m) for q, r in gente for o in r.children_recursive if o.type == "CURVES" and o.get("melena") and (m := o.modifiers.get("El pelo cae"))]
    if not van: return {}
    era, f0 = _sin_nadie(), esc.frame_current; fr = np.arange(1, total + ME.PASO, ME.PASO); va = {r: ([], [], []) for _, r, *_ in van}
    for o in era: o.hide_viewport = True
    for f in fr:
        esc.frame_set(int(f)); dg = bpy.context.evaluated_depsgraph_get()
        for r, (H, C, B) in va.items(): e = r.evaluated_get(dg); M, b = e.matrix_world, e.pose.bones; [l.append(np.array(M @ b[h].matrix @ r.data.bones[h].matrix_local.inverted())) for l, h in ((H, "DEF-spine.006"), (C, "DEF-spine.003"))]; B.append([[M @ b[h + l].head for h in ("DEF-upper_arm.", "DEF-forearm.", "DEF-hand.")] for l in "LR"])
    donde = lambda M: np.asarray(M)[..., :3, 3] + np.asarray(M)[..., :3, :3] @ [0, 0, 1.4]; corta = {r: {i: None for i in ME.saltos(C, json.loads(o["melena"])["nuca"])} for _, r, o, _ in van for C in [va[r][1]]}
    for i in sorted({i for q in corta.values() for i in q}):      # el fotograma que cae justo en un corte: de qué lado está
        esc.frame_set(int(fr[i]) - 1); dg = bpy.context.evaluated_depsgraph_get()
        for r, q in corta.items():
            if i in q: e = r.evaluated_get(dg); x = donde(np.array(e.matrix_world @ e.pose.bones["DEF-spine.003"].matrix @ r.data.bones["DEF-spine.003"].matrix_local.inverted())); a, b = (np.linalg.norm(x - donde(va[r][1][k])) for k in (i - 1, i)); q[i] = bool(b < a)
    for o, v in era.items(): o.hide_viewport = v
    esc.frame_set(f0); r_ = {}
    for quien, r, o, m in van:
        d, med = o.data, {k: np.array(v) if isinstance(v, list) else v for k, v in json.loads(o["melena"]).items()}; p = np.empty(len(d.points) * 3, np.float32); d.attributes["position"].data.foreach_get("vector", p); de = np.empty(len(d.curves) + 1, np.int32); d.curve_offset_data.foreach_get("value", de); H, C, B = (np.array(x, float) for x in va[r]); u = {}
        for k in "ksc": u[k] = np.empty(len(d.curves), np.int32 if k == "k" else np.float32); d.attributes["suelto_" + k].data.foreach_get("value", u[k])
        me = ME.mechas(p.reshape(-1, 3), de, u["k"], u["s"], u["c"]); x = H[:, :3, :3] @ med["craneo"] + H[:, :3, 3]; D = ME.cae(me, H, C, B, med, [suelo(float(a), float(b)) for a, b, _ in x] if suelo else None); X = np.stack([ME.a_plomo(me, H[i]) + D[i] @ H[i][:3, :3].T for i in range(len(H))]); _apunta(d, "mecha_de", me.de.astype(np.float32)); _apunta(d, "mecha_pesa", me.pesa)
        todo = np.concatenate([D.reshape(-1, 3), ME.entre(total, corta[r])]).astype(np.float32); q = bpy.data.meshes.new(f"Melena · {quien}"); q.vertices.add(len(todo)); q.vertices.foreach_set("co", todo.ravel()); w = objeto(q.name, q, coleccion("Por dónde va el pelo")); w.hide_render = True; w.display_type = "BOUNDS"; w.visible_camera = False; e = {s.name: s.identifier for s in m.node_group.interface.items_tree if s.item_type == "SOCKET" and s.in_out == "INPUT"}
        for k, v in (("Mechas", w), ("Cuántas", D.shape[1]), ("Momentos", len(D))): m[e[k]] = v
        va_ = np.linalg.norm(np.diff(X, axis=0), axis=-1).max((1, 2)); va_[[i - 1 for i in corta[r]]] = 0; r_[quien] = {"mechas": D.shape[1], "cm_por_fotograma": round(float(va_.max(initial=0)) * 100 / ME.PASO, 1)}; print("MELENA", quien, json.dumps(r_[quien]))
    return r_


def retoca(rig, nuevos, capa, blend, estado=None):
    """Todo lo de aquí, a quien se acaba de enlazar con su capa puesta. `estado`: lo sucio que va."""
    prendas_en_orden({o["pieza"].split("|")[0]: o for o in nuevos if o.type == "MESH" and o.get("pieza") and not o.hide_render}, rig)
    [bota_alta(o, rig) for o in nuevos if o.type == "MESH" and not o.hide_render and str(o.get("pieza") or "").startswith("calzado|")]
    dib = capa.get("dibujos") or {}; [estampa(o, rig, dib[p]) for o in nuevos if o.type == "MESH" and not o.hide_render and (h := str(o.get("pieza") or "").split("|")[0]) in ("arriba", "entero", "cosido", "abajo") and "|corte|" not in o["pieza"] and (p := "abajo" if h == "abajo" else "arriba") in dib]
    for o in nuevos:                                           # la falda de una prenda cortada: su dibujo se estiraba hacia el bajo, y los lunares salían ovalados
        if o.type == "MESH" and not o.hide_render and "|corte|" in str(o.get("pieza") or "") and (q := V.de_corte(o["pieza"].partition("|")[2])[1])["falda"] > 0 and q["dibujo"] in ("lunares", "flores", "hojas", "cuadros"): _extendida(o, rig, "tela")
    pelo_justo(nuevos); piel = next((o for o in nuevos if o.type == "MESH" and o.name.startswith("piel")), None); arriba = [o for o in nuevos if o.type == "MESH" and str(o.get("pieza") or "").split("|")[0] in ("entero", "cosido", "arriba") and not o.hide_render]; piel and [el_pelo_cae(rig, o, piel, arriba) for o in nuevos if o.type == "CURVES" and o.name.startswith("Pelo") and not o.hide_render and o.data]; cejas = next((o for o in nuevos if o.type == "CURVES" and o.name.startswith("Cejas") and not o.hide_render), None)
    if not piel: return
    mas = lambda k: max(v) if isinstance(v := (estado or {}).get(k) or 0, list) else v
    if mas("polvo") > 0 and not mas("mojado"): poco_polvo(piel)      # mojada, esa misma zona es por donde le corre el agua
    [faldita(o, rig, piel) for o in nuevos if o.type == "MESH" and "|corte|" in str(o.get("pieza") or "") and not o.hide_render]
    pierna_del_corto(rig, piel, V.piezas(capa)); piel_por_dentro(rig, piel, [o for o in nuevos if o.type == "MESH" and str(o.get("pieza") or "").split("|")[0] in ("entero", "cosido", "arriba", "abajo") and not o.hide_render]); c = ceja_de(blend) if cejas else None; c and cejas_en_paz(cejas, piel, c)
