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
    "rizos_sueltos": dict(corte=-0.31, flequillo=None, gravedad=1.25, volumen=0.022, clump=0.0, frizz=0.0030, rizo=0.0052, paso=0.0175, mechones=1250, hebras=18),
    "corto": dict(largo=0.017, arriba=0.050, gravedad=0.22, volumen=0.0045, clump=0.5, frizz=0.0007, rizo=0),
    "degradado": dict(largo=0.0040, arriba=0.0165, gravedad=0.02, volumen=0.0012, clump=0.12, frizz=0.0005, rizo=0, tieso=0.42),      # corto y arreglado: los lados rebajados, y arriba hacia delante y de pie
    "rapado": dict(largo=0.011, arriba=0.016, gravedad=0.05, volumen=0.001, clump=0.1, frizz=0.0006, rizo=0),
    "afro": dict(largo=0.034, arriba=0.042, gravedad=0.0, volumen=0.0, clump=0.35, frizz=0.0012, rizo=0.0032),
    "coleta": dict(cola=0.15, gravedad=0.5, volumen=0.004, clump=0.6, frizz=0.001, rizo=0),
    "trenza": dict(trenzas=1, baja=-0.26, grueso=0.0150, gravedad=0.0, volumen=0.004, clump=0.5, frizz=0.0005, rizo=0),      # una, por la espalda
    "trenzas": dict(trenzas=2, baja=-0.24, grueso=0.0115, gravedad=0.0, volumen=0.004, clump=0.5, frizz=0.0005, rizo=0),      # dos, por delante de los hombros
}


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


def curvas(nombre, pts, uv, radio, piel, col, mat):
    """`pts`: mechones x puntos x 3, en reposo; o varios grupos así, cada uno con sus puntos. `uv`: dónde nace cada mechón en la piel."""
    pts = pts if isinstance(pts, list) else [pts]; tam = [g.shape[1] for g in pts for _ in g]; c = bpy.data.hair_curves.new(nombre); c.add_curves(tam); c.attributes["position"].data.foreach_set("vector", np.concatenate([g.reshape(-1, 3) for g in pts]).astype(np.float32).ravel())
    a = c.attributes.get("surface_uv_coordinate") or c.attributes.new("surface_uv_coordinate", "FLOAT2", "CURVE"); a.data.foreach_set("vector", uv.astype(np.float32).ravel())
    r = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT"); r.data.foreach_set("value", np.full(sum(tam), radio, np.float32))
    c.surface = piel; c.surface_uv_map = piel.data.uv_layers.active.name; c.materials.append(mat); piel.add_rest_position_attribute = True
    o = objeto(nombre, c, col, piel); pega_a_la_piel(o); return o


def raices(piel, peso, n, az):
    """`n` puntos al azar en la piel, según el peso de cada vértice: dónde, hacia dónde mira la piel, y su UV."""
    me = piel.data; me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3); L = np.empty(len(T) * 3, int); me.loop_triangles.foreach_get("loops", L); L = L.reshape(-1, 3)
    p = coords(me.vertices); N = np.empty(len(p) * 3); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3); uv = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    area = np.linalg.norm(np.cross(p[T[:, 1]] - p[T[:, 0]], p[T[:, 2]] - p[T[:, 0]]), axis=1) * peso[T].mean(axis=1); i = az.choice(len(T), n, p=area / area.sum()); a, b = az.random(n), az.random(n); q = a + b > 1; a[q], b[q] = 1 - a[q], 1 - b[q]; w = np.stack([1 - a - b, a, b], 1)
    s = lambda x, ix: (x[ix] * w[..., None]).sum(axis=1); d = s(N, T[i]); return s(p, T[i]), d / np.linalg.norm(d, axis=1, keepdims=True), s(uv, L[i])


def cuero(piel, cara):
    """Dónde nace el pelo, de 0 a 1 por vértice: la línea de la frente, las sienes, por detrás de la oreja y la nuca."""
    p = coords(piel.data.vertices); k = cara.k; e = cara.ojos[0]; alto = cara.tope - e[2]; c = np.array([0, e[1] + 0.052 * k, 0]); d = p - c; az = np.degrees(np.abs(np.arctan2(d[:, 0], -d[:, 1])))      # 0, la frente; 180, la nuca
    linea = e[2] + alto * np.interp(az, [0, 25, 42, 58, 72, 88, 118, 140, 180], [0.60, 0.61, 0.56, 0.38, 0.10, 0.12, 0.08, -0.32, -0.46]); w = suave(-0.004 * k, 0.004 * k, p[:, 2] - linea)
    # la oreja sobresale del cráneo: fuera
    arriba = p[(p[:, 2] > e[2] + 0.3 * alto)]; ancho = np.abs(arriba[:, 0]).max(); w *= ~((np.abs(p[:, 0]) > ancho * 1.0) & (p[:, 2] < e[2] + 0.18 * alto) & (az > 55) & (az < 150)); return w


def _une(v): return v / np.maximum(1e-9, np.linalg.norm(v, axis=-1, keepdims=True))


def _gira(a, b, t):
    """De la dirección `a` a la `b`, por el arco que las une."""
    an = np.arccos(np.clip((a * b).sum(axis=1, keepdims=True), -0.995, 0.9999)); return _une((a * np.sin((1 - t) * an) + b * np.sin(t * an)) / np.sin(an))


def peina(piel, cara, estilo, n, az, ropa=(), E=None):
    """Los mechones guía: cada uno nace en la piel, sale con el peinado, la gravedad lo va tumbando y la cabeza lo para."""
    E = E or PEINADOS[estilo]; k = cara.k; K = 24 if E.get("corte", 0) < -0.1 else 14; w = cuero(piel, cara); r, N, uv = raices(piel, w, n, az); A = arbol(piel, *ropa); e = cara.ojos[0]; alto = cara.tope - e[2]; c = np.array([0, e[1] + 0.052 * k, e[2] + 0.45 * alto])
    abajo = np.array([0, 0, -1.0]); u = _une(r - c); raya = 0.012 * k + (az.normal(0, 0.010 * k, n) if "paso" in E else 0); lado = np.where(np.abs(r[:, 0] - raya) < 1e-6, 1, np.sign(r[:, 0] - raya)); frente = suave(0.35, 0.85, -u[:, 1]) * suave(0.1, 0.5, u[:, 2]); h = np.clip((r[:, 2] - e[2]) / alto, -1, 1)
    corta = None
    if "corte" in E:
        fleq = E["flequillo"] is not None; delante = fleq & (frente > 0.25) & (np.abs(r[:, 0]) < 0.040 * k)
        peine = _une(np.stack([lado * (0.9 - 0.4 * np.abs(u[:, 0])), np.where(u[:, 1] < 0, 0.30, 0.55) * np.ones(n), np.full(n, -0.25)], 1)); atras = suave(-0.15, 0.35, u[:, 1])[:, None]; peine = _une(peine * (1 - atras) + _une(np.stack([u[:, 0], u[:, 1] + 0.15, np.full(n, -0.45)], 1)) * atras)      # la raya acaba en la coronilla
        peine[delante] = _une(np.stack([r[delante, 0] * 6 / k, np.full(delante.sum(), -1.0), np.full(delante.sum(), -0.35)], 1))
        fin = np.where(delante, e[2] + (E["flequillo"] or 0) * k + 0.004 * k * np.abs(r[:, 0]) / (0.04 * k), e[2] + E["corte"] * k + az.normal(0, 0.003 * k, n) + 0.010 * k * suave(0.02, -0.06, r[:, 1])); corta = fin
        largo = np.where(delante, 0.085 * k, 0.12 * k + (r[:, 2] - fin) * 1.15); g = np.where(delante, 0.9, E["gravedad"]); sale = 0.28
    elif estilo == "coleta":
        nudo = c + np.array([0, 0.082, 0.012]) * k; peine = None; largo = np.linalg.norm(nudo - r, axis=1) * 1.25; g = np.zeros(n); sale = 0.0
    elif "trenzas" in E:                                       # una en la nuca, o una detrás de cada oreja
        lados = np.array([-1.0, 1.0]) if E["trenzas"] == 2 else np.zeros(1); nudos = _fuera(A, np.array([[0.056 * s, e[1] / k + 0.098, e[2] / k - 0.040] if s else [0, e[1] / k + 0.165, e[2] / k - 0.030] for s in lados]) * k, E["grueso"] * 0.8 * k); de = (r[:, 0] > 0).astype(int) if len(lados) == 2 else np.zeros(n, int); nudo = nudos[de]; peine = None; largo = np.linalg.norm(nudo - r, axis=1) * 1.25; g = np.zeros(n); sale = 0.0
    elif estilo == "afro": peine = _une(u * 1.0 + 0.35 * N); largo = (E["largo"] + (E["arriba"] - E["largo"]) * np.clip(h, 0, 1)) * k * az.uniform(0.9, 1.05, n); g = np.zeros(n); sale = 1.0
    else:
        remolino = np.stack([0.55 * lado * np.clip(1.2 - h, 0, 1) + 0.35, np.where(u[:, 1] < 0.25, -0.85, 0.25), 0.55 * frente - 0.55 * (1 - np.clip(h, 0, 1))], 1); peine = _une(remolino); largo = (E["largo"] + (E["arriba"] - E["largo"]) * suave(0.35, 0.8, h)) * k * az.uniform(0.85, 1.08, n) * (0.45 + 0.55 * suave(-0.45, 0.25, h)); g = np.full(n, E["gravedad"]); sale = E.get("tieso", 0.30)
        if "tieso" in E: peine = _une(np.stack([0.25 * lado + az.normal(0, 0.09, n), np.where(u[:, 1] < 0.25, -0.55, 0.15) + az.normal(0, 0.09, n), 0.75 * np.clip(h, 0, 1) - 0.7 * (1 - np.clip(h, 0, 1))], 1))
    P = np.empty((n, K, 3)); P[:, 0] = r - N * 0.0008 * k; tirante = estilo == "coleta" or "trenzas" in E
    if tirante:                                    # tirante hasta el nudo, por encima del cráneo; la cola se hace aparte
        a, b = r - c, nudo - c; ra, rb = (np.linalg.norm(x, axis=1, keepdims=True) for x in (np.broadcast_to(a, r.shape), np.broadcast_to(b, r.shape))); ua, ub = a / ra, b / rb; uc = _une(ua + ub + np.array([0, 0, 0.35 if E.get("trenzas") == 2 else 1.1]) * suave(0.1, 0.8, -ua[:, 1])[:, None])      # sobre el cráneo, no a través de él; y lo de la frente, por arriba
        for i in range(1, K): t = i / (K - 1); P[:, i] = c + _gira(_gira(ua, uc, t), _gira(uc, ub, t), t) * (ra * (1 - t) + rb * t)
    else:
        d = _une(N * sale + peine * (1 - sale * 0.6)); paso = largo / (K - 1); dentro = np.zeros((n, 3)); por = np.where((u[:, 1] < 0.15) & (az.random(n) < 0.6), -1.0, 1.0) * (1.1 if "paso" in E else 0.45)
        if corta is not None: dentro[~delante, :2] = u[~delante, :2] * (1.5 if K == 14 else 0.25)                  # las puntas, hacia el cuello
        for i in range(1, K):
            s = i / (K - 1); tira = g * (0.30 + 1.1 * s); d = _une(d + peine * 0.35 * (1 - s) ** 2 + abajo * tira[:, None] - dentro * suave(0.38, 0.9, s))
            if K == 24: cae = (suave(-0.09 * k, -0.14 * k, P[:, i - 1, 2] - e[2]) * suave(0.045 * k, 0.075 * k, np.abs(P[:, i - 1, 0])))[:, None]; d = _une(d + cae * np.stack([-0.55 * np.sign(r[:, 0]), por, np.full(n, -0.4)], 1))      # en el hombro: por delante o por detrás, no resbala hacia el brazo
            P[:, i] = P[:, i - 1] + d * paso[:, None]
            if estilo != "afro": P[:, i] = _fuera(A, P[:, i], (0.0022 + E["volumen"] * suave(0, 0.45, s) * (0.45 + 0.55 * np.clip(h, 0, 1))) * k); d = _une(P[:, i] - P[:, i - 1])
    if tirante:
        for i in range(1, K): P[:, i] = _fuera(A, P[:, i], (0.0025 + 0.004 * np.sin(np.pi * i / (K - 1))) * k)
        P[:, -1] = nudo + az.normal(0, 0.0035 * k, (n, 3))
    if "trenzas" in E:
        q = [(trenza(A, x, s, e[2] + E["baja"] * k, E["grueso"] * k, k, az), uv[np.argmin(np.linalg.norm(r - x, axis=1))]) for x, s in zip(nudos, lados)]; return [P, *(t for t, _ in q)], np.concatenate([uv, *(np.tile(u, (len(t), 1)) for t, u in q)])
    if estilo == "coleta":
        m = n // 3; j = az.choice(n, m); t = np.linspace(0, 1, K)[None, :, None]; ab = az.normal(0, 1, (m, 3)); ab[:, 1] *= 0.7; anc = 0.013 * k * np.sin(np.pi * np.clip(t * 0.85 + 0.08, 0, 1)); eje = nudo + np.array([0, 0.055, 0]) * k * np.sin(np.clip(t * 1.7, 0, np.pi / 2)) + np.array([0, 0, -1.0]) * E["cola"] * k * t ** 1.5 * az.uniform(0.85, 1.05, (m, 1, 1))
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


def _fuera(A, q, hueco):
    """Los puntos que se han metido en la cabeza (o casi), a `hueco` metros de la piel."""
    q = q.copy()
    for i, p in enumerate(q):
        v = Vector(p); c, nn, _, d = A.find_nearest(v)
        if c is None: continue
        o = hueco[i] if np.ndim(hueco) else hueco; dentro = (v - c).dot(nn) < 0
        if dentro or d < o: q[i] = c + nn * o
    return q


def _corta(P, z):
    """Las puntas, a la altura `z` de cada mechón; y los puntos, repartidos otra vez por igual."""
    n, K = P.shape[:2]; R = P.copy()
    for i in range(n):
        q = P[i]; b = np.nonzero(q[:, 2] < z[i])[0]; b = b[b > 1]
        if len(b): j = b[0]; f = np.clip((q[j - 1, 2] - z[i]) / max(1e-9, q[j - 1, 2] - q[j, 2]), 0.02, 1); q = np.concatenate([q[:j], [q[j - 1] + (q[j] - q[j - 1]) * f]])
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; t = np.linspace(0, l[-1], K); R[i] = np.stack([np.interp(t, l, q[:, e]) for e in range(3)], 1)
    return R


def tirabuzones(P, E, k, az):
    """Rizos en espiral, sueltos: cada mechón guía se enrolla sobre sí mismo con su propio ancho, paso, fase y sentido, y se aparta de
    sus vecinos hacia abajo. (Un rizo igual para todos se lee como una trenza.)"""
    n = len(P); l = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(axis=1); S = int(np.clip(l.max() / (E["paso"] * k) * 8, 60, 170)); t = np.linspace(0, 1, P.shape[1]); s = np.linspace(0, 1, S); j = np.clip(np.searchsorted(t, s, "right") - 1, 0, len(t) - 2); f = (s * (len(t) - 1) - j)[None, :, None]
    eje = P[:, j] * (1 - f) + P[:, j + 1] * f; ab = az.normal(0, 1, (n, 1, 3)) * [1, 1, 0.3]; eje = eje + ab * 0.0075 * k * (s ** 1.2)[None, :, None]
    T = _une(np.gradient(eje, axis=1)); R = _une(az.normal(0, 1, (n, 3))); U = np.empty_like(eje); u = R
    for i in range(S): u = _une(u - T[:, i] * np.sum(u * T[:, i], axis=1, keepdims=True)); U[:, i] = u
    V = np.cross(T, U); paso = E["paso"] * k * az.uniform(0.75, 1.35, (n, 1)); r = E["rizo"] * k * az.uniform(0.65, 1.30, (n, 1)) * suave(0.0, 0.14, s)[None] * (1 - 0.35 * suave(0.85, 1, s))[None]
    a = az.uniform(0, 2 * np.pi, (n, 1)) + az.choice([-1, 1], (n, 1)) * 2 * np.pi * l[:, None] * s[None] / paso + 0.8 * np.sin(s[None] * az.uniform(4, 11, (n, 1)) + az.uniform(0, 6, (n, 1)))
    return eje + U * (np.cos(a) * r)[..., None] + V * (np.sin(a) * r)[..., None]


def marca_cuero(piel, cara): a = piel.data.attributes.get("cuero") or piel.data.attributes.new("cuero", "FLOAT", "POINT"); a.data.foreach_set("value", cuero(piel, cara).astype(np.float32))


def cabello(piel, cara, estilo, col, mat, n=7000, semilla=5, ropa=(), corte=None):
    """Un peinado de los de arriba; `corte`, hasta dónde llega si no es lo suyo (metros desde los ojos)."""
    E = dict(PEINADOS[estilo]); k = cara.k; corte is not None and E.update({"baja" if "trenzas" in E else "corte": corte} if "corte" in E or "trenzas" in E else {}); az = np.random.default_rng(semilla)
    suelto = "paso" in E; n = E["mechones"] if suelto else 5200 if E.get("vueltas") else n; P, uv = peina(piel, cara, estilo, n, az, ropa, E); P = tirabuzones(P, E, k, az) if suelto else P; o = curvas("Pelo", P, uv, 0.0003 * k, piel, col, mat); rapado = estilo == "rapado"
    if suelto: pass
    elif E["rizo"]: modificador(o, "Curl Hair Curves", Guide_Distance=E.get("cerca", 0.010) * k, Existing_Guide_Map=False, Radius=E["rizo"] * k, Frequency=E.get("vueltas", 8.0), Curl_Start=0.1, Subdivision=2, Factor_End=1.0, Random_Offset=1.0)
    elif not rapado and "trenzas" not in E: modificador(o, "Clump Hair Curves", Guide_Distance=0.0085 * k, Existing_Guide_Map=False, Factor=E["clump"], Shape=0.35, Tip_Spread=0.0012 * k, Preserve_Length=False)
    modificador(o, "Hair Curves Noise", Distance=0.0022 * k * (0.3 if rapado or E["rizo"] or "tieso" in E or "trenzas" in E else 1), Scale=14.0 / k, Shape=0.6, Preserve_Length=False); modificador(o, "Frizz Hair Curves", Distance=E["frizz"] * k, Shape=0.7, Factor=0.8)
    modificador(o, "Duplicate Hair Curves", Amount=E.get("hebras", 5), Viewport_Amount=0.2, Radius=(0.0046 if suelto else 0.0022) * k, Distribution_Shape=0.3, Tip_Roundness=0.2); modificador(o, "Set Hair Curve Profile", Radius=0.00021 * k, Shape=0.35, Factor_Min=0.25)
    print("PELO", estilo, [g.shape for g in P] if isinstance(P, list) else P.shape); return o


def cejas(piel, cara, trazo, col, mat, semilla=9, nombre="Cejas"):
    """Pelos cortos sobre la forma de la ceja (o del bigote) de la ficha, el trazo de persona.py: de dentro hacia fuera, tumbados sobre la piel."""
    bigote = nombre == "Bigote"
    az = np.random.default_rng(semilla); k = cara.k; b = coords(trazo.data.shape_keys.key_blocks[0].data if trazo.data.shape_keys else trazo.data.vertices); F = np.array([list(f.vertices) for f in trazo.data.polygons]); A = arbol(piel); me = piel.data; uvs = me.uv_layers.active.data
    n = 4200 if bigote else 1700; q = b[F]; ar = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 3] - q[:, 0]), axis=1); i = az.choice(len(F), n, p=ar / ar.sum()); s, t = az.random((2, n, 1)); r = (q[i, 0] * (1 - s) + q[i, 1] * s) * (1 - t) + (q[i, 3] * (1 - s) + q[i, 2] * s) * t
    from mathutils.interpolate import poly_3d_calc
    P, U = np.empty((n, 6, 3)), np.empty((n, 2)); x = b[:, 0]
    for j, p in enumerate(r):
        c, nn, f, _ = A.find_nearest(Vector(p)); g = me.polygons[f]; w = poly_3d_calc([me.vertices[v].co for v in g.vertices], c); U[j] = sum((np.array(uvs[l].uv) * a for l, a in zip(g.loop_indices, w)), np.zeros(2)); sg = np.sign(p[0]); lado = np.abs(x[np.sign(x) == sg]); u = (abs(p[0]) - lado.min()) / (lado.max() - lado.min())
        d = np.array([sg * (0.35 + 0.75 * u), 0, 1.05 * (1 - u) ** 1.5 - 0.45 * u * u]) + az.normal(0, 0.10, 3); d = np.array([sg * (0.35 + 0.65 * u), 0, -0.95 + 0.45 * u]) + az.normal(0, 0.12, 3) if bigote else d; nn = np.array(nn); d -= nn * (d @ nn); d /= np.linalg.norm(d); la = (0.0105 if bigote else 0.0062) * k * (1 - 0.35 * u) * az.uniform(0.75, 1.1); e = np.linspace(0, 1, 6)[:, None]
        P[j] = np.array(c) - nn * 0.0004 * k + d * la * e + nn * 0.0006 * k * np.sin(e * np.pi * 0.7)
    o = curvas(nombre, P, U, 0.0002 * k, piel, col, mat); modificador(o, "Clump Hair Curves", Guide_Distance=0.0025 * k, Existing_Guide_Map=False, Factor=0.25, Shape=0.4); modificador(o, "Set Hair Curve Profile", Radius=0.00028 * k, Shape=0.5, Factor_Min=0.1); return o
