"""El pelo y las cejas, en Hair Curves nativos: mechones peinados aquí (raíz en la piel, dirección, gravedad y choque con la
cabeza) y, encima, los nodos de pelo que trae Blender para multiplicarlos, agruparlos (clump), encresparlos (frizz) y rizarlos.
Van pegados a la piel por sus UV: siguen al esqueleto y a los gestos sin huesos propios."""
import os

import bpy
import numpy as np
from mathutils import Vector

from comun import arbol, coords, mete, nodos, objeto, suave

# largo y caída en metros para una cabeza de tamaño 1. `gravedad`, cuánto tira hacia abajo; `volumen`, cuánto se separa del cráneo
PEINADOS = {
    "melena": dict(corte=-0.055, flequillo=0.018, gravedad=1.25, volumen=0.0045, clump=0.5, frizz=0.0010, rizo=0),
    "largo": dict(corte=-0.13, flequillo=None, gravedad=1.25, volumen=0.009, clump=0.5, frizz=0.0015, rizo=0),
    "rizado_largo": dict(corte=-0.165, flequillo=None, gravedad=1.0, volumen=0.020, clump=0.0, frizz=0.0018, rizo=0.0066, vueltas=13.0, cerca=0.0105),
    "rizos_sueltos": dict(corte=-0.27, flequillo=None, clump=0.0, frizz=0.0011, rizo=0.0043, paso=0.0168, mechones=3000, tirabuzones=1250, hebras=5, raya=-0.012, sueltas=5),      # tirabuzones finos desde cerca de la raíz: la raya estrecha, pegados a la cara y sin abrirse; y unas mechas sueltas por la frente
    "corto": dict(largo=0.017, arriba=0.050, gravedad=0.22, volumen=0.0045, clump=0.5, frizz=0.0007, rizo=0),
    "degradado": dict(largo=0.0040, arriba=0.0165, gravedad=0.02, volumen=0.0012, clump=0.12, frizz=0.0005, rizo=0, tieso=0.42),      # corto y arreglado: los lados rebajados, y arriba hacia delante y de pie
    "ondulado_corto": dict(lados=0.25, arriba=0.037, clump=0.0, frizz=0.00055, rizo=0, onda=0.0034, paso_onda=0.027, mechones=20500, matas=430),      # ondas suaves y parejas por arriba; los lados y la nuca, cortos y pegados: `lados`, de 0 (amotilado) a 1 (crecido)
    "rapado": dict(largo=0.011, arriba=0.016, gravedad=0.05, volumen=0.001, clump=0.1, frizz=0.0006, rizo=0),
    "afro": dict(largo=0.034, arriba=0.042, gravedad=0.0, volumen=0.0, clump=0.0, frizz=0.0009, rizo=0.0031, paso=0.0088, mechones=4600, tirabuzones=1500, hebras=4),      # rizos cortos y apretados hacia fuera, no púas
    "coleta": dict(cola=0.15, gravedad=0.5, volumen=0.004, clump=0.6, frizz=0.001, rizo=0),
    "coleta_rizada": dict(cola=0.21, gordo=0.030, gravedad=0.5, volumen=0.004, clump=0.0, frizz=0.0010, rizo=0.0043, paso=0.0168, mechones=4200, tirabuzones=330, hebras=6, raya=-0.012, sueltas=4),      # los rizos de siempre, recogidos: tirantes hasta el nudo, y la cola en tirabuzones
    "trenza": dict(trenzas=1, baja=-0.26, grueso=0.0150, gravedad=0.0, volumen=0.004, clump=0.5, frizz=0.0005, rizo=0),      # una, por la espalda
    "trenzas": dict(trenzas=2, baja=-0.24, grueso=0.0115, gravedad=0.0, volumen=0.004, clump=0.5, frizz=0.0005, rizo=0),      # dos, por delante de los hombros
    # el moño: el pelo tirante hasta el nudo y, encima, enroscado. `mono`, hacia dónde queda desde el centro del cráneo; `vueltas_mono`, las que da la rosca
    "mono_alto": dict(mono=(0, 0.50, 0.87), rosca=0.0225, cabo=0.0125, vueltas_mono=1.9, gravedad=0.0, volumen=0.004, clump=0.5, frizz=0.0007, rizo=0),
    "mono_bajo": dict(mono=(0, 0.80, -0.60), rosca=0.0245, cabo=0.0120, vueltas_mono=1.8, gravedad=0.0, volumen=0.004, clump=0.5, frizz=0.0005, rizo=0),
}
PEINADOS.update({n + "_rizado": {**PEINADOS[n], "clump": 0.0, "frizz": 0.0010, "rizo": 0.0040, "paso": 0.0168, "tirabuzones": 230, "hebras": 6, "raya": -0.012, "sueltas": 4} for n in ("mono_alto", "mono_bajo")})      # los rizos de siempre, recogidos


def de_ficha(f) -> str:
    """Qué peinado le toca a una ficha del taller: `estudio.peinado` si lo dice; si no, por el que lleva hoy."""
    p = f.get("estudio", {}).get("peinado")
    if p: return p
    n = f.get("pelo", "")
    return "afro" if "afro" in n else "coleta" if "ponytail" in n else "melena" if "bob" in n else "largo" if "long" in n else "corto"


def grupo(nombre):
    """Un grupo de nodos de la biblioteca de pelo de Blender (se copia al fichero, no queda enlazado)."""
    if nombre in bpy.data.node_groups: return bpy.data.node_groups[nombre]
    r = os.path.join(bpy.utils.system_resource("DATAFILES"), "assets", "geometry_nodes", "procedural_hair_node_assets.blend")
    with bpy.data.libraries.load(r, link=False) as (hay, trae): trae.node_groups = [nombre]
    return bpy.data.node_groups[nombre]


def modificador(o, nombre, **ent):
    g = grupo(nombre); m = o.modifiers.new(nombre, "NODES"); m.node_group = g; ids = {s.name: s.identifier for s in g.interface.items_tree if s.item_type == "SOCKET" and s.in_out == "INPUT"}
    for k, v in ent.items(): m[ids[k.replace("_", " ")]] = v
    return m


def pega_a_la_piel(o):
    """Primer modificador: las curvas siguen a la piel ya deformada (nodo «Deform Curves on Surface»)."""
    g = bpy.data.node_groups.get("Pegar a la piel")
    if not g:
        g = bpy.data.node_groups.new("Pegar a la piel", "GeometryNodeTree"); g.is_modifier = True
        g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        n = nodos(g); a = n("NodeGroupInput"); d = n("GeometryNodeDeformCurvesOnSurface", _ent={"Curves": a.outputs[0]}, _en=(200, 0)); s = n("NodeGroupOutput", _en=(400, 0)); g.links.new(d.outputs[0], s.inputs[0])
    m = o.modifiers.new("Pegar a la piel", "NODES"); m.node_group = g


def _datos(nombre, tam, p, radio, uv, piel, mat):
    """Unas curvas de pelo: cuántos puntos tiene cada una, dónde están, su grosor, y dónde nace cada una en la piel."""
    c = bpy.data.hair_curves.new(nombre); c.add_curves([int(x) for x in tam]); c.attributes["position"].data.foreach_set("vector", p.astype(np.float32).ravel())
    a = c.attributes.get("surface_uv_coordinate") or c.attributes.new("surface_uv_coordinate", "FLOAT2", "CURVE"); a.data.foreach_set("vector", uv.astype(np.float32).ravel())
    r = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT"); r.data.foreach_set("value", np.broadcast_to(radio, sum(map(int, tam))).astype(np.float32))
    c.surface = piel; c.surface_uv_map = piel.data.uv_layers.active.name; c.materials.append(mat); return c


def curvas(nombre, pts, uv, radio, piel, col, mat):
    """`pts`: mechones x puntos x 3, en reposo; o varios grupos así, cada uno con sus puntos. `uv`: dónde nace cada mechón en la piel."""
    pts = pts if isinstance(pts, list) else [pts]; c = _datos(nombre, [g.shape[1] for g in pts for _ in g], np.concatenate([g.reshape(-1, 3) for g in pts]), radio, uv, piel, mat); piel.add_rest_position_attribute = True
    o = objeto(nombre, c, col, piel); pega_a_la_piel(o); return o


def hornea(o, piel, sobra=None):
    """El ruido, el encrespado, las hebras y el grosor, hechos curvas de verdad. No cambian con la pose, y recalcularlos en cada fotograma pedía más de
    1 GB por cabeza: dos personas con todo su pelo no cabían en 8 GB. Queda solo el modificador que pega cada pelo a la piel. `sobra` dice, punto a
    punto, por dónde no puede pasar ninguno: el que pase, se quita entero."""
    pega, *resto = o.modifiers; pega.show_viewport = False; visto, o.hide_viewport = o.hide_viewport, False
    for m in resto:
        for s in m.node_group.interface.items_tree:
            if s.item_type == "SOCKET" and s.name == "Viewport Amount": m[s.identifier] = 1.0
    o.update_tag(); d = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; n, m = len(d.curves), len(d.points); tam, p, r, uv = np.empty(n, int), np.empty(m * 3, np.float32), np.empty(m, np.float32), np.empty(n * 2, np.float32)
    d.curves.foreach_get("points_length", tam); d.attributes["position"].data.foreach_get("vector", p); d.attributes["radius"].data.foreach_get("value", r); d.attributes["surface_uv_coordinate"].data.foreach_get("vector", uv)
    if sobra: mal = np.zeros(n, bool); mal[np.repeat(np.arange(n), tam)[sobra(p.reshape(-1, 3))]] = True; q = np.repeat(~mal, tam); p, r, uv, tam = p.reshape(-1, 3)[q], r[q], uv.reshape(-1, 2)[~mal], tam[~mal]
    viejo = o.data; o.data = _datos(viejo.name, tam, p, r, uv, piel, viejo.materials[0]); bpy.data.hair_curves.remove(viejo)
    for x in resto: o.modifiers.remove(x)
    pega.show_viewport = True; o.hide_viewport = visto; return o


def raices(piel, peso, n, az, dato=None):
    """`n` puntos al azar en la piel, según el peso de cada vértice: dónde, hacia dónde mira la piel, y su UV. Con `dato` (un número por vértice), también cuánto vale en cada punto."""
    me = piel.data; me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3); L = np.empty(len(T) * 3, int); me.loop_triangles.foreach_get("loops", L); L = L.reshape(-1, 3)
    p = coords(me.vertices); N = np.empty(len(p) * 3); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3); uv = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    area = np.linalg.norm(np.cross(p[T[:, 1]] - p[T[:, 0]], p[T[:, 2]] - p[T[:, 0]]), axis=1) * peso[T].mean(axis=1); i = az.choice(len(T), n, p=area / area.sum()); a, b = az.random(n), az.random(n); q = a + b > 1; a[q], b[q] = 1 - a[q], 1 - b[q]; w = np.stack([1 - a - b, a, b], 1)
    s = lambda x, ix: (x[ix] * w[..., None]).sum(axis=1); d = s(N, T[i]); r = s(p, T[i]), d / np.linalg.norm(d, axis=1, keepdims=True), s(uv, L[i]); return r if dato is None else (*r, (dato[T[i]] * w).sum(axis=1))


def nacimiento(p, cara, patilla=0.0):
    """A qué altura nace el pelo en la dirección de cada punto: la frente, las sienes, la patilla (0, no baja; 1, hasta media oreja) y, por detrás de la oreja, hasta la nuca."""
    e = cara.ojos[0]; alto = cara.tope - e[2]; q = cara.orejas; a0, a1, zt, zb = (*np.percentile(cara.alrededor(q), (4, 96)), (q[:, 2].max() - e[2]) / alto, (q[:, 2].min() - e[2]) / alto) if len(q) else (98.0, 122.0, 0.14, -0.50); m = zt - zb; pat = zt + 0.03 - patilla * (0.03 + 0.58 * m); medio = (a0 + a1) / 2
    return e[2] + alto * np.interp(cara.alrededor(p), [0, 25, 42, 55, a0 - 21, a0 - 14, medio, medio + 1, a1 + 6, a1 + 24, 180], [0.60, 0.61, 0.56, 0.44, 0.22, pat, pat, zb, zb + 0.06 * m, zb - 0.10 * m, zb - 0.12 * m])


def cuero(piel, cara, dentro=0.0, patilla=0.0):
    """Dónde nace el pelo, de 0 a 1 por vértice: por encima de su línea, y alrededor de la oreja, hasta su borde. `dentro`, cuánto más adentro de esa línea en la frente."""
    p = coords(piel.data.vertices); k = cara.k; dentro = dentro * suave(64, 40, cara.alrededor(p)); w = suave((dentro - 0.004) * k, (dentro + 0.004) * k, p[:, 2] - nacimiento(p, cara, patilla)); e = cara.ojos[0]; w[(np.hypot(p[:, 0], p[:, 1] - e[1] - 0.052 * k) < 0.045 * k) & (p[:, 2] < e[2] + 0.05 * k)] = 0      # el paladar y la garganta quedan por dentro: un pelo que naciera ahí saldría despedido al abrir la boca
    if len(q := cara.orejas):
        c = np.nonzero((np.linalg.norm(p[:, None] - [q[q[:, 0] * s > 0].mean(axis=0) for s in (1, -1)], axis=2).min(axis=1) < 0.075 * k) & (w > 0))[0]; d = np.concatenate([np.linalg.norm(x[:, None] - q[None], axis=2).min(axis=1) for x in np.array_split(p[c], 1 + len(c) // 500)]); w[c] *= d > 1e-6      # en la oreja, nada; en su borde, ya sí
    return w


def _une(v): return v / np.maximum(1e-9, np.linalg.norm(v, axis=-1, keepdims=True))


def _gira(a, b, t):
    """De la dirección `a` a la `b`, por el arco que las une."""
    an = np.arccos(np.clip((a * b).sum(axis=1, keepdims=True), -0.995, 0.9999)); return _une((a * np.sin((1 - t) * an) + b * np.sin(t * an)) / np.sin(an))


def peina(piel, cara, estilo, n, az, ropa=(), E=None):
    """Los mechones guía: cada uno nace en la piel, sale con el peinado, la gravedad lo va tumbando y la cabeza lo para."""
    E = E or PEINADOS[estilo]; k = cara.k; K = 24 if E.get("corte", 0) < -0.1 else 14; w = cuero(piel, cara, patilla=float("arriba" in E))
    if "mono" in E: q = coords(piel.data.vertices); w = w * (1 + 2.4 * suave(0.030 * k, 0.004 * k, q[:, 2] - nacimiento(q, cara))); n = int(n * 1.4)      # peinado hacia atrás, lo del borde solo lo tapa el pelo que nace en él: ahí, más junto
    r, N, uv = raices(piel, w, n, az); A = arbol(piel, *ropa); e = cara.ojos[0]; alto = cara.tope - e[2]; c = np.array([0, e[1] + 0.052 * k, e[2] + 0.45 * alto])
    if "mono" in E: bien = az.random(n) < suave(-0.003 * k, (0.008 + 0.010 * suave(120, 150, cara.alrededor(r))) * k, r[:, 2] - nacimiento(r, cara)); r, N, uv = r[bien], N[bien], uv[bien]; n = len(r)      # tirante, el borde del pelo se ve: clarea pelo a pelo, y no en dientes, por los triángulos de la malla
    abajo = np.array([0, 0, -1.0]); u = _une(r - c); raya = 0.012 * k; lado = np.where(np.abs(r[:, 0] - raya) < 1e-6, 1, np.sign(r[:, 0] - raya)); frente = suave(0.35, 0.85, -u[:, 1]) * suave(0.1, 0.5, u[:, 2]); h = np.clip((r[:, 2] - e[2]) / alto, -1, 1)
    corta = None
    if "corte" in E:
        fleq = E["flequillo"] is not None; delante = fleq & (frente > 0.25) & (np.abs(r[:, 0]) < 0.040 * k)
        peine = _une(np.stack([lado * (0.9 - 0.4 * np.abs(u[:, 0])), np.where(u[:, 1] < 0, 0.30, 0.55) * np.ones(n), np.full(n, -0.25)], 1)); atras = suave(-0.15, 0.35, u[:, 1])[:, None]; peine = _une(peine * (1 - atras) + _une(np.stack([u[:, 0], u[:, 1] + 0.15, np.full(n, -0.45)], 1)) * atras)      # la raya acaba en la coronilla
        peine[delante] = _une(np.stack([r[delante, 0] * 6 / k, np.full(delante.sum(), -1.0), np.full(delante.sum(), -0.35)], 1))
        fin = np.where(delante, e[2] + (E["flequillo"] or 0) * k + 0.004 * k * np.abs(r[:, 0]) / (0.04 * k), e[2] + E["corte"] * k + az.normal(0, 0.003 * k, n) + 0.010 * k * suave(0.02, -0.06, r[:, 1])); corta = fin
        largo = np.where(delante, 0.085 * k, 0.12 * k + (r[:, 2] - fin) * 1.15); g = np.where(delante, 0.9, E["gravedad"]); sale = 0.28
    elif estilo == "coleta":
        nudo = c + np.array([0, 0.082, 0.012]) * k; peine = None; largo = np.linalg.norm(nudo - r, axis=1) * 1.25; g = np.zeros(n); sale = 0.0
    elif "mono" in E: h_, nn, *_ = A.ray_cast(Vector(c), Vector(E["mono"]).normalized()); nudo = np.array(h_ + nn * 0.004 * k); peine = None; largo = np.linalg.norm(nudo - r, axis=1) * 1.25; g = np.zeros(n); sale = 0.0
    elif "trenzas" in E:                                       # una en la nuca, o una detrás de cada oreja
        lados = np.array([-1.0, 1.0]) if E["trenzas"] == 2 else np.zeros(1); nudos = _fuera(A, np.array([[0.056 * s, e[1] / k + 0.098, e[2] / k - 0.040] if s else [0, e[1] / k + 0.165, e[2] / k - 0.030] for s in lados]) * k, E["grueso"] * 0.8 * k); de = (r[:, 0] > 0).astype(int) if len(lados) == 2 else np.zeros(n, int); nudo = nudos[de]; peine = None; largo = np.linalg.norm(nudo - r, axis=1) * 1.25; g = np.zeros(n); sale = 0.0
    elif estilo == "afro": peine = _une(u * 1.0 + 0.35 * N); largo = (E["largo"] + (E["arriba"] - E["largo"]) * np.clip(h, 0, 1)) * k * az.uniform(0.9, 1.05, n); g = np.zeros(n); sale = 1.0
    else:
        remolino = np.stack([0.55 * lado * np.clip(1.2 - h, 0, 1) + 0.35, np.where(u[:, 1] < 0.25, -0.85, 0.25), 0.55 * frente - 0.55 * (1 - np.clip(h, 0, 1))], 1); peine = _une(remolino); largo = (E["largo"] + (E["arriba"] - E["largo"]) * suave(0.35, 0.8, h)) * k * az.uniform(0.85, 1.08, n) * (0.45 + 0.55 * suave(-0.45, 0.25, h)); g = np.full(n, E["gravedad"]); sale = E.get("tieso", 0.30)
        if "tieso" in E: peine = _une(np.stack([0.25 * lado + az.normal(0, 0.09, n), np.where(u[:, 1] < 0.25, -0.55, 0.15) + az.normal(0, 0.09, n), 0.75 * np.clip(h, 0, 1) - 0.7 * (1 - np.clip(h, 0, 1))], 1))
    P = np.empty((n, K, 3)); P[:, 0] = r - N * 0.0008 * k; tirante = estilo == "coleta" or "trenzas" in E or "mono" in E
    if tirante:                                    # tirante hasta el nudo, por encima del cráneo; la cola se hace aparte
        a, b = r - c, nudo - c; ra, rb = (np.linalg.norm(x, axis=1, keepdims=True) for x in (np.broadcast_to(a, r.shape), np.broadcast_to(b, r.shape))); ua, ub = a / ra, b / rb; uc = _une(ua + ub + np.array([0, 0, 0.35 if E.get("trenzas") == 2 else 1.1]) * suave(0.1, 0.8, -ua[:, 1])[:, None])      # sobre el cráneo, no a través de él; y lo de la frente, por arriba
        for i in range(1, K): t = i / (K - 1); P[:, i] = c + _gira(_gira(ua, uc, t), _gira(uc, ub, t), t) * (ra * (1 - t) + rb * t)
    else:
        d = _une(N * sale + peine * (1 - sale * 0.6)); paso = largo / (K - 1); dentro = np.zeros((n, 3)); por = np.where((u[:, 1] < 0.15) & (az.random(n) < 0.6), -1.0, 1.0) * 0.45
        if corta is not None: dentro[~delante, :2] = u[~delante, :2] * (1.5 if K == 14 else 0.25)                  # las puntas, hacia el cuello
        for i in range(1, K):
            s = i / (K - 1); tira = g * (0.30 + 1.1 * s); d = _une(d + peine * 0.35 * (1 - s) ** 2 + abajo * tira[:, None] - dentro * suave(0.38, 0.9, s))
            if K == 24: cae = (suave(-0.09 * k, -0.14 * k, P[:, i - 1, 2] - e[2]) * suave(0.045 * k, 0.075 * k, np.abs(P[:, i - 1, 0])))[:, None]; d = _une(d + cae * np.stack([-0.55 * np.sign(r[:, 0]), por, np.full(n, -0.4)], 1))      # en el hombro: por delante o por detrás, no resbala hacia el brazo
            P[:, i] = P[:, i - 1] + d * paso[:, None]
            if estilo != "afro": P[:, i] = _fuera(A, P[:, i], (0.0022 + E["volumen"] * suave(0, 0.45, s) * (0.45 + 0.55 * np.clip(h, 0, 1))) * k); d = _une(P[:, i] - P[:, i - 1])
    if tirante:
        for i in range(1, K): x = np.sin(np.pi * i / (K - 1)); y = suave(0, 0.32, i / (K - 1)); P[:, i] = _entre(A, P[:, i], (0.0008 + 0.0017 * y + 0.002 * x * y) * k, np.full(n, (0.0014 + 0.0031 * y + 0.0035 * x * y) * k)) if "mono" in E else _fuera(A, P[:, i], (0.0025 + 0.004 * x) * k)      # con un moño, si no se le pone tope, queda ahuecado; y sale de la piel poco a poco: levantado desde la raíz, por la nuca parece una melena corta
        P[:, -1] = nudo + az.normal(0, 0.0035 * k, (n, 3))
    if "trenzas" in E:
        q = [(trenza(A, x, s, e[2] + E["baja"] * k, E["grueso"] * k, k, az), uv[np.argmin(np.linalg.norm(r - x, axis=1))]) for x, s in zip(nudos, lados)]; return [P, *(t for t, _ in q)], np.concatenate([uv, *(np.tile(u, (len(t), 1)) for t, u in q)])
    if "mono" in E: q = mono(nudo, np.array(nn), E, k, az); return [P, q], np.concatenate([uv, np.tile(uv[np.argmin(np.linalg.norm(r - nudo, axis=1))], (len(q), 1))])
    if estilo == "coleta":
        m = n // 3; j = az.choice(n, m); t = np.linspace(0, 1, K)[None, :, None]; ab = az.normal(0, 1, (m, 3)); ab[:, 1] *= 0.7; anc = E.get("gordo", 0.013) * k * np.sin(np.pi * np.clip(t * 0.85 + 0.08, 0, 1)); eje = nudo + np.array([0, 0.055, 0]) * k * np.sin(np.clip(t * 1.7, 0, np.pi / 2)) + np.array([0, 0, -1.0]) * E["cola"] * k * t ** 1.5 * az.uniform(0.85, 1.05, (m, 1, 1))
        cola = eje + ab[:, None] * anc; P, uv = np.concatenate([P, cola]), np.concatenate([uv, uv[j]])
    if corta is not None:
        P = _corta(P, corta); m = P[:, K // 2:]; bien = ~((np.abs(m[..., 0]) < 0.036 * k) & (m[..., 1] < e[1] + 0.078 * k) & (m[..., 2] < e[2] - 0.03 * k)).any(axis=1)
        if K == 24:                      # ni se va por encima del brazo, ni cae un mechón solo por el cuello
            bien &= np.abs(P[..., 0]).max(axis=1) < 0.150 * k; bien &= ~((np.abs(P[..., 0]) < 0.066 * k) & (P[..., 1] < e[1] + 0.090 * k) & (P[..., 2] < e[2] - 0.075 * k) & (P[..., 2] > e[2] - 0.185 * k)).any(axis=1)
        P, uv = P[bien], uv[bien]      # ninguno cruza por delante de la garganta
    return P, uv


def trenza(A, nudo, lado, fin, R, k, az, n=900):
    """Una trenza de tres cabos desde el nudo hasta la altura `fin`: cae por delante del hombro (`lado`, -1 o 1) o por la espalda (0), apoyada en
    lo que haya debajo. Cada cabo va de lado a lado y pasa por encima y por debajo de los otros dos; por debajo de la goma, un mechón suelto."""
    eje = [np.array(nudo)]; d = np.array([0.15 * lado, -0.2 if lado else 0.3, -1.0]); paso = 0.004 * k
    while eje[-1][2] > fin and len(eje) < 200:
        d = _une(d * 0.75 + np.array([0.10 * lado, -0.42 if lado and len(eje) < 34 else 0.0, -0.9]) * 0.25); q = _fuera(A, (eje[-1] + d * paso)[None], R * 0.95)[0]; q[2] = min(q[2], eje[-1][2] - 0.25 * paso); eje.append(q)
    eje = np.array(eje)
    for _ in range(6): eje[1:-1] = (eje[:-2] + 2 * eje[1:-1] + eje[2:]) / 4
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(eje, axis=0), axis=1))]; S = int(np.clip(l[-1] / (0.0035 * k), 40, 140)); s = np.linspace(0, l[-1], S); C = np.stack([np.interp(s, l, eje[:, i]) for i in range(3)], 1); T = _une(np.gradient(C, axis=0)); U = _une(np.cross(T, [0, -1.0 if lado else 1.0, 0])); V = np.cross(T, U)
    goma = l[-1] - 0.035 * k; a = np.interp(s, [0, 0.02 * k, goma * 0.6, goma, goma + 0.012 * k, l[-1]], [0.75, 1, 0.95, 0.62, 0.75, 0.35]) * R; trenzado = 1 - suave(goma - 0.006 * k, goma, s); f = 2 * np.pi * s / (4.4 * R)
    j = az.integers(0, 3, n); ro, th = np.sqrt(az.random(n)) * 0.50, az.uniform(0, 2 * np.pi, n); f = f[None] + (2 * np.pi * j / 3)[:, None]; x = trenzado * 0.62 * np.sin(f) + (ro * np.cos(th))[:, None] * (1 + 0.5 * (1 - trenzado)); y = trenzado * 0.36 * np.sin(2 * f) + (ro * np.sin(th))[:, None] * (1 + 0.5 * (1 - trenzado))
    return C + (x * a)[..., None] * U + (y * a)[..., None] * V


def mono(nudo, N, E, k, az, n=900, K=64):
    """Un moño: el cabo de pelo sale del nudo, se enrosca alrededor de él subiendo y cerrándose, y esconde la punta en el centro. Cada pelo sigue el cabo retorciéndose con él."""
    U0 = _une(np.cross(N, [1.0, 0.0, 0.0] if abs(N[0]) < 0.9 else [0.0, 1.0, 0.0])); V0 = np.cross(N, U0); R, a = E["rosca"] * k, E["cabo"] * k; vu = E["vueltas_mono"]
    s0, s1 = az.uniform(0, 0.16, n), az.uniform(0.80, 1.0, n); s = s0[:, None] + (s1 - s0)[:, None] * np.linspace(0, 1, K)[None]; f = 2 * np.pi * vu * s + 0.9; ro = R * np.interp(s, [0, 0.08, 0.5, 0.82, 1], [0.35, 1.0, 1.0, 0.56, 0.12]); alto = a * np.interp(s, [0, 0.08, 0.5, 0.82, 1], [0.35, 0.72, 1.15, 2.30, 1.75])
    d = np.cos(f)[..., None] * U0 + np.sin(f)[..., None] * V0; C = nudo + d * ro[..., None] + N * alto[..., None]; gordo = a * np.interp(s, [0, 0.10, 0.75, 1], [0.55, 1.0, 0.95, 0.55]); q = az.uniform(0, 2 * np.pi, n)[:, None] + 2 * np.pi * 1.7 * s; m = np.sqrt(az.random(n))[:, None] * gordo
    return C + d * (np.cos(q) * m)[..., None] + N * (np.sin(q) * m * 1.08)[..., None]


def _fuera(A, q, hueco):
    """Los puntos que se han metido en la cabeza (o casi), a `hueco` metros de la piel."""
    q = q.copy()
    for i, p in enumerate(q):
        v = Vector(p); c, nn, _, d = A.find_nearest(v)
        if c is None: continue
        o = hueco[i] if np.ndim(hueco) else hueco; dentro = (v - c).dot(nn) < 0
        if dentro or d < o: q[i] = c + nn * o
    return q


def _reparte(q, K):
    """Los puntos de cada curva, `K` y a la misma distancia unos de otros."""
    l = np.concatenate([np.zeros((len(q), 1)), np.cumsum(np.linalg.norm(np.diff(q, axis=1), axis=2), axis=1)], 1); t = np.linspace(0, 1, K); return np.stack([np.stack([np.interp(t * x[-1], x, p[:, i]) for i in range(3)], 1) for p, x in zip(q, l)])


def _silueta(r, uv, cara, E, az, A, K=26):
    """El pelo largo y rizado, por su silueta: cada mechón sale de la raya, rodea el cráneo hasta donde le toca caer (el de la frente, por la sien; el de la
    coronilla, por detrás) y baja pegado a la cara o más afuera, sin pasarse del ancho que lleva el peinado a cada altura. Por detrás, recto desde la cabeza: no se mete en la nuca. En el hombro, por delante o por detrás."""
    n = len(r); k = cara.k; e = cara.ojos[0]; cy = e[1] + 0.052 * k; c = np.array([0, cy, e[2] + 0.045 * k]); raya = E["raya"] * k; x = r[:, 0] - raya * suave(cy + 0.075 * k, cy + 0.03 * k, r[:, 1]) + az.normal(0, 0.0012 * k, n); lado = np.where(x < 0, -1.0, 1.0)
    y0 = r[(np.abs(r[:, 0]) < 0.02 * k) & (r[:, 2] > e[2]), 1].min(); atras = np.clip((r[:, 1] - y0) / (cy + 0.045 * k - y0), 0, 1); de_lado = np.clip(np.abs(x) / (0.068 * k), 0, 1); fr = np.degrees(np.arctan2(np.abs(r[:, 0]), -(r[:, 1] - cy))); dz = (r[:, 2] - e[2]) / k
    f = 57 + 108 * atras ** 1.15 + az.normal(0, 5, n); f = f + (np.maximum(fr, 56) - f) * np.maximum(de_lado ** 1.6, suave(0.055, 0.01, dz)); f = np.clip(f, 55, 180); atr = suave(100, 135, f); hondo = az.random(n) ** (0.8 - 0.45 * atr); fin = E["corte"] + az.normal(0, 0.012, n) - 0.02 * suave(110, 160, f)
    def en(f, h):                                              # dónde está el mechón a la altura `h` (en cabezas, desde los ojos)
        ax = np.interp(-h, [-0.10, -0.05, 0.0, 0.065, 0.105, 0.20, 0.30], [0.069, 0.079, 0.0905, 0.0925, 0.0965, 0.113, 0.116]) * E.get("ancho", 1.0); grosor = np.interp(-h, [-0.05, 0.0, 0.065, 0.105, 0.20], [0.05, 0.13, 0.28, 0.34, 0.42]) * (1 - 0.55 * atr); g = f + suave(0.11, 0.19, -h) * np.where(f < 104, -0.8 * (f - 56), 0.4 * np.maximum(0, 142 - f)); g = np.radians(g); s, co = np.sin(g), np.cos(g); ay = np.where(co > 0, 0.078, np.interp(-h, [-0.05, 0.0, 0.20, 0.30], [0.119, 0.123, 0.134, 0.137])); R = (1 - (1 - hondo) * grosor) / np.sqrt((s / ax) ** 2 + (co / ay) ** 2)
        return np.stack([lado * R * s * k, cy - R * co * k, e[2] + h * k], 1)
    hf = np.minimum(0.050 - 0.012 * atras, dz - 0.012); F = en(f, hf); ua, ub = r - c, F - c; ra, rb = np.linalg.norm(ua, axis=1, keepdims=True), np.linalg.norm(ub, axis=1, keepdims=True); ua, ub = ua / ra, ub / rb; h = np.clip(dz / 0.10, 0, 1); alza = 0.0026 + 0.0058 * h * hondo
    q = [r - _une(ua) * 0.0006 * k] + [_fuera(A, c + _gira(ua, ub, t) * (ra * (1 - t) + rb * t), (0.0012 + alza * suave(0, 0.35, t)) * k) for t in np.linspace(0, 1, 13)[1:]] + [_fuera(A, en(f, hf + (fin - hf) * t), 0.0042 * k) for t in np.linspace(0, 1, 30)[1:]]
    q = np.stack(q, 1)
    for _ in range(3): q[:, 1:-1] = (q[:, :-2] + 2 * q[:, 1:-1] + q[:, 2:]) / 4
    return _reparte(q, K), uv


def _sueltas(r, uv, cara, E, az, A, K=26):
    """Unas mechas finas que se han salido del peinado: de la raya o de la sien, por el borde de la frente y junto al ojo, hasta la mandíbula. Cada una, un solo tirabuzón."""
    k = cara.k; e = cara.ojos[0]; P, U = [], []; caminos = [(1, [0.014, 0.041, 0.053, 0.0595, 0.062, 0.060, 0.057], -0.130), (-1, [0.034, 0.046, 0.053, 0.057, 0.059, 0.059, 0.058], -0.085), (-1, [0.042, 0.051, 0.057, 0.060, 0.061, 0.060, 0.060], -0.140), (1, [0.038, 0.050, 0.057, 0.061, 0.062, 0.062, 0.062], -0.100), (-1, [0.024, 0.041, 0.051, 0.057, 0.061, 0.062, 0.062], -0.050), (1, [0.028, 0.045, 0.055, 0.060, 0.062, 0.063, 0.063], -0.060)]
    for lado, xs, baja in caminos[:E["sueltas"]]:
        x0 = lado * xs[0] * k + E["raya"] * k * (xs[0] < 0.02); frente = r[np.abs(r[:, 0] - x0) < 0.006 * k]; o = frente[np.argmin(np.abs(frente[:, 1] - frente[:, 1].min() - 0.010 * k) + (frente[:, 2] < e[2] + 0.02 * k))]; h = np.linspace(o[2], e[2] + baja * k, 24); x = lado * np.interp((h - e[2]) / k, np.linspace(-0.10, 0.062, 7), xs[::-1]) * k; x = x0 + (x - x0) * suave(0, 0.25, np.linspace(0, 1, 24)); q = [o]
        for X, z in zip(x[1:], h[1:]):
            hit = A.ray_cast(Vector((X, e[1] - 0.3 * k, z)), Vector((0, 1, 0)))[0]; q.append([X, min(hit.y if hit else 9, e[1] + 0.012 * k) - 0.0085 * k, z])
        q = np.array(q)
        for _ in range(4): q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        m = az.integers(1, 3); P.append(np.repeat(q[None], m, 0) + az.normal(0, 0.0003 * k, (m, 1, 3))); U.append(np.repeat(uv[np.argmin(np.linalg.norm(r - o, axis=1))][None], m, 0))
    return _reparte(np.concatenate(P), K), np.concatenate(U), np.repeat(np.arange(len(P)), [len(x) for x in P])


def _corta(P, z):
    """Las puntas, a la altura `z` de cada mechón; y los puntos, repartidos otra vez por igual."""
    n, K = P.shape[:2]; R = P.copy()
    for i in range(n):
        q = P[i]; b = np.nonzero(q[:, 2] < z[i])[0]; b = b[b > 1]
        if len(b): j = b[0]; f = np.clip((q[j - 1, 2] - z[i]) / max(1e-9, q[j - 1, 2] - q[j, 2]), 0.02, 1); q = np.concatenate([q[:j], [q[j - 1] + (q[j] - q[j - 1]) * f]])
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; t = np.linspace(0, l[-1], K); R[i] = np.stack([np.interp(t, l, q[:, e]) for e in range(3)], 1)
    return R


def _matas(r, m, az):
    """A qué mata va cada pelo: la de la raíz más cercana de `m` elegidas al azar."""
    c = az.choice(len(r), min(m, len(r)), replace=False); q = np.empty(len(r), int)
    for i in range(0, len(r), 2000): q[i:i + 2000] = c[np.argmin(((r[i:i + 2000, None] - r[c][None]) ** 2).sum(-1), axis=1)]
    return q


def _marco(eje, u):
    """Dos direcciones a lo ancho de cada curva, sin retorcerse por el camino."""
    T = _une(np.gradient(eje, axis=1)); U = np.empty_like(eje)
    for i in range(eje.shape[1]): u = _une(u - T[:, i] * np.sum(u * T[:, i], axis=1, keepdims=True)); U[:, i] = u
    return U, np.cross(T, U)


def _ondulado(r, N, uv, cara, E, az, A, K=10):
    """El pelo corto con onda: a los lados y en la nuca, corto y peinado hacia abajo (`lados`: 0, amotilado; 1, crecido); arriba, ondas suaves de la coronilla hacia
    delante y a un lado, todas a una, con el pelo de la frente levantado. El contorno sale redondo: nadie se separa de la cabeza más de lo suyo."""
    n = len(r); k = cara.k; e = cara.ojos[0]; alto = cara.tope - e[2]; u = _une(r - np.array([0, e[1] + 0.052 * k, e[2] + 0.45 * alto])); h = (r[:, 2] - e[2]) / alto; L = E["lados"]; s = np.linspace(0, 1, K)
    alta = suave(0.40, 0.76, h) * suave(0.85, 0.30, u[:, 1]); frente = suave(0.45, 0.85, -u[:, 1]) * alta; largo = ((0.0064 + 0.0110 * L) * (1 - 0.30 * suave(-0.2, -0.6, h)) * (1 - alta) + E["arriba"] * alta) * k * az.uniform(0.74 + 0.10 * alta, 1.14 - 0.06 * alta)
    D = (1 - alta)[:, None] * [0.0, 0.30, -0.95] + alta[:, None] * np.stack([0.66 - 0.10 * frente, -0.60 + 0.50 * frente, 0.12 * frente], 1) + az.normal(0, 1, (n, 3)) * (0.20 - 0.10 * alta)[:, None]; D = _une(D - N * (D * N).sum(axis=1, keepdims=True)); B = np.cross(N, D); sube = np.radians(21 + 8 * L * (1 - alta) + 29 * alta + 16 * frente + az.normal(0, 6, n)); P = np.empty((n, K, 3)); P[:, 0] = r - N * 0.0006 * k
    for i in range(1, K): t = (sube * (1 - 1.2 * s[i]))[:, None]; P[:, i] = P[:, i - 1] + (D * np.cos(t) + N * np.sin(t)) * (largo / (K - 1))[:, None]
    j, j2 = _matas(r, E["matas"], az), _matas(r, 2600, az); P = P + (P[j] - P) * ((0.44 * suave(0.1, 0.95, s))[None] * alta[:, None])[..., None]; P = P + ((P[j2] - P[j2, :1]) - (P - P[:, :1])) * ((0.45 * suave(0.2, 0.9, s))[None] * (1 - alta)[:, None])[..., None]; x = 2 * np.pi * (largo[:, None] * s[None] + (r @ np.array([0.7, -0.7, 0.0]))[:, None]) / (E["paso_onda"] * k) + az.normal(0, 0.55, n)[j][:, None] + az.normal(0, 0.22, n)[:, None]
    a = E["onda"] * k * suave(0.05, 0.40, s)[None] * np.maximum(alta, 0.16 + 0.34 * suave(0.4, 1.0, L))[:, None]; P = P + B[:, None] * (np.sin(x) * a)[..., None] + N[:, None] * (0.55 * np.cos(x) * a)[..., None]; tope = ((0.0062 + 0.0075 * L) * (1 - alta) + (0.0225 + 0.0030 * frente) * alta) * k
    for i in range(1, K): P[:, i] = _entre(A, P[:, i], 0.0009 * k, tope)
    bien = ~((frente > 0.1) & (P[..., 2].min(axis=1) < r[:, 2] - 0.0025 * k)) & (r[:, 2] > nacimiento(r, cara, 1.0) - 0.0005 * k); return P[bien], uv[bien]      # nada cae por la frente, y el borde, limpio


def _entre(A, q, hueco, tope):
    """Como `_fuera`, y además sin pasar de `tope` (metros, uno por punto): cuanto más se acerca, menos avanza, así que no queda plano."""
    q = q.copy()
    for i, p in enumerate(q):
        v = Vector(p); c, nn, _, d = A.find_nearest(v)
        if c is not None: d = d if (v - c).dot(nn) > 0 else 0.0; q[i] = c + (v - c).normalized() * float(tope[i] * np.tanh(d / tope[i])) if d > hueco * 1.5 else c + nn * max(d, hueco)
    return q


def tirabuzones(P, E, k, az, q=None):
    """Rizos en espiral: los pelos se reparten en tirabuzones (o vienen ya repartidos, `q`), los de uno siguen el mismo eje con el mismo ancho, paso y sentido, y
    cada tirabuzón es distinto del de al lado y se aparta de él hacia abajo. (Un rizo igual para todos, o demasiado gordo, se lee como una trenza.)"""
    n = len(P); fino = q is not None; l = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(axis=1); S = int(np.clip(l.max() / (E["paso"] * k) * 5.6, 44, 116)); t = np.linspace(0, 1, P.shape[1]); s = np.linspace(0, 1, S); j = np.clip(np.searchsorted(t, s, "right") - 1, 0, len(t) - 2); f = (s * (len(t) - 1) - j)[None, :, None]
    eje = P[:, j] * (1 - f) + P[:, j + 1] * f
    if fino: u = np.unique(q, return_index=True)[1]; q = u[q]; ancho = az.uniform(0.60, 0.85, n)[q]; paso = az.uniform(0.95, 1.30, n)[q] * E["paso"] * k
    else:
        q = _matas(P[:, 0], E["tirabuzones"], az); eje = eje + (eje[q] - eje) * (0.88 * suave(0.0, 0.16, s))[None, :, None]; eje = eje + az.normal(0, 1, (n, 1, 3))[q] * [1, 1, 0.3] * 0.0040 * k * (s ** 1.2)[None, :, None]
        ancho = np.where(az.random(n) < 0.35, az.uniform(0.35, 0.65, n), az.uniform(0.75, 1.30, n))[q]; paso = E["paso"] * k * az.uniform(0.70, 1.55, n)[q]
    U, V = _marco(eje, _une(az.normal(0, 1, (n, 3)))[q]); r = E["rizo"] * k * ancho * az.uniform(0.82, 1.18, n); r = r[:, None] * ((0.55 + 0.45 * suave(0.12, 0.32, s)) * suave(0.0, 0.09, s) * (1 - 0.30 * suave(0.85, 1, s)))[None]
    vaiven = 0.8 * np.sin(s[None] * az.uniform(4, 11, n)[q][:, None] + az.uniform(0, 6, n)[q][:, None]); a = az.uniform(0, 2 * np.pi, n)[q][:, None] + az.normal(0, 0.16 if fino else 0.38, n)[:, None] + az.choice([-1, 1], n)[q][:, None] * 2 * np.pi * l[q][:, None] * s[None] / paso[:, None] + vaiven
    return eje + U * (np.cos(a) * r)[..., None] + V * (np.sin(a) * r)[..., None]


def bajo_gorra(P, uv, cara):
    """El pelo que se ve con una gorra puesta: el que nace o cae por debajo de su borde. Lo demás, fuera: no asoma a través de ella."""
    from prendas import borde_gorra
    r, u, i0 = [], [], 0
    for q in P if isinstance(P, list) else [P]:
        K = q.shape[1]; sobre = q[..., 2] > borde_gorra(q, cara) + 0.002 * cara.k; ult = np.where(sobre.any(axis=1), K - 1 - np.argmax(sobre[:, ::-1], axis=1), 0); queda = ult < 0.86 * (K - 1); v = uv[i0:i0 + len(q)][queda]; i0 += len(q); q, ult = q[queda].copy(), np.maximum(0, ult[queda] - 1); s = np.linspace(0, 1, K)
        for i in np.nonzero(ult > 0)[0]: x = ult[i] + (K - 1 - ult[i]) * s; q[i] = np.stack([np.interp(x, np.arange(K), q[i, :, e]) for e in range(3)], 1)
        if len(q): r.append(q); u.append(v)
    return r, np.concatenate(u)


def marca_cuero(piel, cara):
    """El tono del pelo en la piel, en dos atributos: `cuero`, y `patilla`, lo que baja por delante de la oreja con el pelo corto. En la frente empieza un poco más
    adentro que el pelo: en el borde se ve piel, no una banda."""
    a, b = cuero(piel, cara, 0.007), cuero(piel, cara, 0.007, 1.0)
    for n, v in (("cuero", a), ("patilla", np.clip(b - a, 0, 1))): (piel.data.attributes.get(n) or piel.data.attributes.new(n, "FLOAT", "POINT")).data.foreach_set("value", v.astype(np.float32))


def cabello(piel, cara, estilo, col, mat, n=7000, semilla=5, ropa=(), corte=None, lados=None, gorra=False):
    """Un peinado de los de arriba; `corte`, hasta dónde llega si no es lo suyo (metros desde los ojos); `lados`, en uno corto, cuánto pelo hay a los lados (0, amotilado; 1, crecido); `gorra`, solo lo que se ve con ella puesta."""
    E = dict(PEINADOS[estilo]); lados is not None and E.update(lados=lados, **({"largo": 0.0042 + 0.0110 * lados} if "largo" in E else {})); k = cara.k; corte is not None and E.update({"baja" if "trenzas" in E else "corte": corte} if "corte" in E or "trenzas" in E else {}); az = np.random.default_rng(semilla)
    suelto, rizada, afro = "paso" in E and "corte" in E, "paso" in E and "cola" in E, estilo == "afro"; n = E["mechones"] if "mechones" in E else 5200 if E.get("vueltas") else n; e = cara.ojos[0]
    if suelto: r, _, uv0 = raices(piel, cuero(piel, cara), n, az); P, uv = _silueta(r, uv0, cara, E, az, arbol(piel, *ropa)); P = tirabuzones(P, E, k, az)
    elif rizada: P, uv = peina(piel, cara, "coleta", n, az, ropa, E); a, b, q = _sueltas(*raices(piel, cuero(piel, cara), n, az)[::2], cara, E, az, arbol(piel)); m = n // 3; P, uv = [P[:-m], tirabuzones(P[-m:], E, k, az), tirabuzones(a, E, k, az, q)], np.concatenate([uv, b])
    elif "mono" in E:
        P, uv = peina(piel, cara, estilo, n, az, ropa, E)
        if E["rizo"]: a, b, q = _sueltas(*raices(piel, cuero(piel, cara), n, az)[::2], cara, E, az, arbol(piel)); P, uv = [P[0], tirabuzones(P[1], E, k, az), tirabuzones(a, E, k, az, q)], np.concatenate([uv, b])
    elif "onda" in E: q = coords(piel.data.vertices); r, N, uv = raices(piel, cuero(piel, cara, patilla=1.0) * (1.7 - 0.7 * suave(0.35, 0.75, (q[:, 2] - e[2]) / (cara.tope - e[2]))), n, az); P, uv = _ondulado(r, N, uv, cara, E, az, arbol(piel, *ropa))
    else: P, uv = peina(piel, cara, estilo, n, az, ropa, E); P = tirabuzones(P, E, k, az) if afro else P
    if suelto: cruza = ((np.abs(P[..., 0]) < 0.0535 * k) & (P[..., 1] < e[1] + 0.02 * k) & (P[..., 2] < nacimiento(P, cara) - 0.007 * k) & (P[..., 2] > e[2] - 0.15 * k)).sum(axis=1) > 3; P, uv = P[~cruza], uv[~cruza]      # ninguno cruza la frente ni la cara
    if suelto: q = P.reshape(-1, 3); cerca = np.nonzero((q[:, 1] < e[1] + 0.045 * k) & (q[:, 2] > e[2] - 0.15 * k) & (np.arange(len(q)) % P.shape[1] > 1))[0]; q[cerca] = _fuera(arbol(piel), q[cerca], 0.0013 * k)      # por delante, ninguna vuelta del rizo se mete en la piel
    if suelto and E["sueltas"]: a, b, q = _sueltas(r, uv0, cara, E, az, arbol(piel)); P, uv = [P, tirabuzones(a, E, k, az, q)], np.concatenate([uv, b])
    if gorra: P, uv = bajo_gorra(P, uv, cara)
    o = curvas("Pelo", P, uv, 0.0003 * k, piel, col, mat); rapado = estilo == "rapado"
    if suelto or rizada or afro or "mono" in E: pass
    elif E["rizo"]: modificador(o, "Curl Hair Curves", Guide_Distance=E.get("cerca", 0.010) * k, Existing_Guide_Map=False, Radius=E["rizo"] * k, Frequency=E.get("vueltas", 8.0), Curl_Start=0.1, Subdivision=2, Factor_End=1.0, Random_Offset=1.0)
    elif not rapado and "trenzas" not in E and "onda" not in E: modificador(o, "Clump Hair Curves", Guide_Distance=0.0085 * k, Existing_Guide_Map=False, Factor=E["clump"], Shape=0.35, Tip_Spread=0.0012 * k, Preserve_Length=False)
    modificador(o, "Hair Curves Noise", Distance=0.0022 * k * (0.12 if "onda" in E else 0.3 if rapado or E["rizo"] or "tieso" in E or "trenzas" in E or "mono" in E else 1), Scale=14.0 / k, Shape=0.6, Preserve_Length=False); modificador(o, "Frizz Hair Curves", Distance=E["frizz"] * k, Shape=0.7, Factor=0.8)
    modificador(o, "Duplicate Hair Curves", Amount=E.get("hebras", 4 if "onda" in E else 5), Viewport_Amount=0.2, Radius=(0.0017 if "paso" in E or "mono" in E else 0.0022) * k, Distribution_Shape=0.3, Tip_Roundness=0.2); modificador(o, "Set Hair Curve Profile", Radius=(0.00024 if "paso" in E else 0.00021) * k, Shape=0.35, Factor_Min=0.25)
    junta = E.get("corte") is not None and not (suelto or afro); hornea(o, piel, (lambda p: (np.abs(p[:, 0]) < 0.034 * k) & (p[:, 1] < e[1] + 0.078 * k) & (p[:, 2] < e[2]) & (p[:, 2] > e[2] - 0.2 * k)) if junta else None)      # al juntar mechones, uno de cada lado de la raya acaba a medio camino: por delante de la cara y de la garganta
    print("PELO", estilo, len(o.data.curves), "pelos,", len(o.data.points), "puntos"); return o


def cejas(piel, cara, trazo, col, mat, semilla=9, nombre="Cejas", espesa=1.0, alza=0.0):
    """Pelos cortos sobre la forma de la ceja (o del bigote) de la ficha, el trazo de persona.py: de dentro hacia fuera, tumbados sobre la piel.
    `espesa`: cuántos pelos lleva la ceja (1, los de siempre; 0,5, una ceja clara). `alza`: cuánto sube la mitad de dentro sobre el trazo, en metros: el de las fichas
    de antes está dibujado con la punta de fuera más alta, y tal cual da cara de enfado."""
    bigote = nombre == "Bigote"
    if not bigote: return _cejas(piel, cara, trazo, col, mat, np.random.default_rng(semilla), espesa, alza)
    az = np.random.default_rng(semilla); k = cara.k; b = coords(trazo.data.shape_keys.key_blocks[0].data if trazo.data.shape_keys else trazo.data.vertices); F = np.array([list(f.vertices) for f in trazo.data.polygons]); A = arbol(piel); me = piel.data; uvs = me.uv_layers.active.data
    n = 4200; q = b[F]; ar = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 3] - q[:, 0]), axis=1); i = az.choice(len(F), n, p=ar / ar.sum()); s, t = az.random((2, n, 1)); r = (q[i, 0] * (1 - s) + q[i, 1] * s) * (1 - t) + (q[i, 3] * (1 - s) + q[i, 2] * s) * t
    from mathutils.interpolate import poly_3d_calc
    P, U = np.empty((n, 6, 3)), np.empty((n, 2)); x = b[:, 0]
    for j, p in enumerate(r):
        c, nn, f, _ = A.find_nearest(Vector(p)); g = me.polygons[f]; w = poly_3d_calc([me.vertices[v].co for v in g.vertices], c); U[j] = sum((np.array(uvs[l].uv) * a for l, a in zip(g.loop_indices, w)), np.zeros(2)); sg = np.sign(p[0]); lado = np.abs(x[np.sign(x) == sg]); u = (abs(p[0]) - lado.min()) / (lado.max() - lado.min())
        d = np.array([sg * (0.35 + 0.65 * u), 0, -0.95 + 0.45 * u]) + az.normal(0, 0.12, 3); nn = np.array(nn); d -= nn * (d @ nn); d /= np.linalg.norm(d); la = 0.0105 * k * (1 - 0.35 * u) * az.uniform(0.75, 1.1); e = np.linspace(0, 1, 6)[:, None]
        P[j] = np.array(c) - nn * 0.0004 * k + d * la * e + nn * 0.0006 * k * np.sin(e * np.pi * 0.7)
    o = curvas(nombre, P, U, 0.0002 * k, piel, col, mat); modificador(o, "Clump Hair Curves", Guide_Distance=0.0025 * k, Existing_Guide_Map=False, Factor=0.25, Shape=0.4); modificador(o, "Set Hair Curve Profile", Radius=0.00028 * k, Shape=0.5, Factor_Min=0.1); return o


def _cejas(piel, cara, trazo, col, mat, az, espesa, alza):
    """Las cejas, pelo a pelo: cada uno se centra en su punto del trazo (si naciera ahí, los de dentro lo pasarían por arriba y la cara saldría triste),
    sigue la ceja, se tumba hacia el centro desde los dos bordes y va pegado a la piel."""
    k = cara.k; b = coords(trazo.data.shape_keys.key_blocks[0].data if trazo.data.shape_keys else trazo.data.vertices).reshape(2, -1, 4, 3); A = arbol(piel); me = piel.data; uvs = me.uv_layers.active.data; n = int(900 * espesa); P, U = [], []
    from mathutils.interpolate import poly_3d_calc
    for lado in b:
        lado = lado.copy(); lado[..., 2] += (alza * k * np.interp(np.linspace(0, 1, len(lado)), [0, 0.3, 0.6, 1], [1, 0.62, 0.2, -0.12]))[:, None]; sg = np.sign(lado[..., 0].mean()); x = lado[:, 0, 0] * sg; z0, z1 = lado[:, 0, 2], lado[:, 3, 2]; pinta = np.maximum(z1 - z0, 1e-5); u = np.interp(az.random(n), np.r_[0, np.cumsum((pinta[1:] + pinta[:-1]) * np.diff(x))] / ((pinta[1:] + pinta[:-1]) * np.diff(x)).sum(), np.linspace(0, 1, len(x))); v = np.clip(az.uniform(-1, 1, n) * az.uniform(0.75, 1, n) + az.normal(0, 0.12, n), -1.3, 1.3); vale = az.random(n) < (0.45 + 0.55 * suave(0.0, 0.22, u)) * (1 - 0.45 * suave(0.6, 1.2, np.abs(v))); u, v = u[vale], v[vale]; n = len(u)      # por dentro y en los bordes, más claras
        de = lambda a: np.interp(u, np.linspace(0, 1, len(x)), a); X, Z = de(x), de((z0 + z1) / 2) + v * de(z1 - z0) / 2; cuesta = np.degrees(np.arctan2(de(np.gradient((z0 + z1) / 2)), de(np.gradient(x)))); an = np.radians(cuesta + np.interp(u, [0, 0.12, 0.35, 0.7, 1], [58, 40, 19, 6, 0]) - 13 * v + az.normal(0, 7, n)); la = k * np.interp(u, [0, 0.2, 0.6, 1], [0.0048, 0.0060, 0.0056, 0.0040]) * az.uniform(0.7, 1.1, n); y = lado[..., 1].mean()
        for i in range(n):
            d = np.array([sg * np.cos(an[i]), 0, np.sin(an[i])]); q = np.array([sg * X[i], y, Z[i]]) + d * la[i] * (np.linspace(0, 1, 6)[:, None] - 0.45); q[:, 2] -= 0.05 * la[i] * np.linspace(0, 1, 6) ** 2; tira = np.empty((6, 3))
            for j in range(6): h = A.ray_cast(Vector((q[j, 0], y - 0.05 * k, q[j, 2])), Vector((0, 1, 0))); c, nn, g = (h[0], h[1], h[2]) if h[0] else A.find_nearest(Vector(q[j]))[:3]; tira[j] = np.array(c) + np.array(nn) * k * (-0.0004 if j == 0 else 0.00022 + 0.0005 * np.sin(np.pi * 0.75 * j / 5)); raiz = (c, g) if j == 0 else raiz
            g = me.polygons[raiz[1]]; w = poly_3d_calc([me.vertices[a].co for a in g.vertices], raiz[0]); U.append(sum((np.array(uvs[l].uv) * a for l, a in zip(g.loop_indices, w)), np.zeros(2))); P.append(tira)
    o = curvas("Cejas", np.array(P), np.array(U), 0.00012 * k, piel, col, mat); modificador(o, "Clump Hair Curves", Guide_Distance=0.0016 * k, Existing_Guide_Map=False, Factor=0.12, Shape=0.4); modificador(o, "Set Hair Curve Profile", Radius=0.00012 * k, Shape=0.5, Factor_Min=0.1); return o
