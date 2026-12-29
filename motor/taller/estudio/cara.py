"""La cara: ojos en tres piezas (globo, iris hundido y córnea), pestañas en curvas, labios con sus bucles y su arco de cupido, y los
rasgos en Shape Keys. Los rasgos son deformaciones del espacio alrededor de los ojos, la nariz y la boca: el mismo campo se
aplica a la piel, a los dientes y a las pestañas, y por eso todo sigue encajando al mover un deslizador."""
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from comun import arbol, conductor, coords, malla, objeto, propiedad, suave
from rasgos import DE_CAMPO as RASGOS, veces


class Cara:
    """Dónde está cada cosa en la cara de este personaje, en reposo. Metros; z arriba y mira a -y."""
    def __init__(self, rig, piel, escala, medidos=False):
        self.k = escala; self.medidos = medidos; self.ojos = [np.array(v) for v in rig["ojos"]]; self.L = abs(self.ojos[0][0] - self.ojos[1][0]) / 2
        p = coords(piel.data.vertices); lab = mascara(piel)[:, 0] > 0.5; delante = p[lab][:, 1] < np.percentile(p[lab][:, 1], 60); q = p[lab][delante]
        self.boca = np.array([0, q[:, 1].min(), (q[:, 2].min() + q[:, 2].max()) / 2]); self.media = np.array([p[lab][:, 0].max(), 0.02 * self.k, (q[:, 2].max() - q[:, 2].min()) / 2])
        m = p[(np.abs(p[:, 0]) < 0.006) & (p[:, 2] > self.boca[2] + 0.004) & (p[:, 2] < self.ojos[0][2])]; self.nariz = m[np.argmin(m[:, 1])]
        self.tope = p[:, 2].max(); self.menton = self.boca[2] - 0.030 * self.k
        a = piel.data.attributes.get("oreja"); w = np.zeros(len(p), np.float32); a and a.data.foreach_get("value", w); self.orejas = p[w > 0.93]      # sus puntos (persona.py los marca)

    def alrededor(self, p):
        """El ángulo de cada punto alrededor de la cabeza: 0, la frente; 180, la nuca. La oreja cae hacia los 110."""
        return np.degrees(np.abs(np.arctan2(p[..., 0], -(p[..., 1] - self.ojos[0][1] - 0.052 * self.k))))

    def rasgo(self, n, p):
        """Cuánto mueve el rasgo `n`, a +1, cada punto de `p`."""
        m = np.zeros_like(p); vez = veces(n, self.medidos)
        if not vez: return m                                   # este lo hace persona.py
        k, L, B = self.k, self.L, self.boca; g = lambda c, s: np.exp(-((np.linalg.norm((p - c) / s, axis=1)) ** 2)); cabeza = suave(self.menton - 0.012 * k, self.menton + 0.02 * k, p[:, 2])
        if n.startswith("ojos"):
            for e in self.ojos:
                d = p - e; s = np.sign(e[0]); r = np.linalg.norm(d * [1, 0.8, 1], axis=1) / L
                if n == "ojos_grandes": m += d * 0.13 * (1 - suave(0.85, 1.7, r))[:, None]
                elif n == "ojos_separados": m[:, 0] += s * 0.10 * L * (1 - suave(0.8, 1.9, r)) * suave(0, 0.3 * L, p[:, 0] * s)
                else: m[:, 2] += 0.16 * s * d[:, 0] * (1 - suave(0.8, 1.6, r)) * suave(0, 0.3 * L, p[:, 0] * s)
        elif n == "nariz_ancha": m[:, 0] = 0.55 * p[:, 0] * g(self.nariz + [0, 0.008 * k, 0], np.array([0.014, 0.014, 0.012]) * k)
        elif n == "nariz_larga": w = g(self.nariz, np.array([0.012, 0.016, 0.014]) * k); m[:, 1] = -0.0065 * k * w; m[:, 2] = -0.003 * k * w
        elif n == "nariz_respingona": w = g(self.nariz, np.array([0.012, 0.012, 0.010]) * k); m[:, 2] = 0.0055 * k * w; m[:, 1] = -0.0015 * k * w
        elif n == "boca_ancha": m[:, 0] = 0.26 * p[:, 0] * (1 - suave(0.9, 2.1, np.linalg.norm((p - B) / (self.media * [1, 2, 2.2]), axis=1)))
        elif n == "labios_gruesos": w = 1 - suave(0.7, 1.7, np.linalg.norm((p - B) / (self.media * [1, 1.3, 1.25]), axis=1)); m[:, 2] = 0.42 * (p - B)[:, 2] * w * (1 - suave(0.45, 0.9, np.abs(p[:, 0]) / self.media[0])); m[:, 1] = -0.0025 * k * w      # la comisura no baja: sería una cara triste
        elif n == "mandibula_ancha":
            m[:, 0] = 0.15 * p[:, 0] * cabeza * (1 - suave(B[2], self.ojos[0][2], p[:, 2]))
            if self.medidos: m[:, 0] *= suave(self.media[0], 2 * self.media[0], np.abs(p[:, 0]))      # la boca no se ensancha con ella
        elif n == "menton_largo": m[:, 2] = -0.010 * k * (1 - suave(self.menton, B[2] - 0.004 * k, p[:, 2])) * suave(self.menton - 0.05 * k, self.menton - 0.01 * k, p[:, 2]) * (1 - suave(-0.09 * k, -0.05 * k, p[:, 1]))
        elif n == "mejillas_llenas":
            for e in self.ojos: c = np.array([e[0] * 1.15, e[1] + 0.004 * k, (e[2] + B[2]) / 2 - 0.004 * k]); w = g(c, np.array([0.022, 0.03, 0.02]) * k)[:, None]; m += w * np.array([np.sign(e[0]) * 0.006, -0.004, 0]) * k
        elif n == "cara_ancha": m[:, 0] = 0.09 * p[:, 0] * cabeza
        elif n == "cejas_altas":
            for e in self.ojos: m[:, 2] += 0.005 * k * g(e + np.array([0, -0.03, 0.024]) * k, np.array([0.024, 0.03, 0.010]) * k)
        return m * vez


def mascara(o):
    """Los colores de los vértices que pone persona.py: rojo, labios; verde, rubor. En azul, el labio de arriba (lo pone `labios`)."""
    c = o.data.color_attributes["Color"]; v = np.empty(len(c.data) * 4, np.float32); c.data.foreach_get("color", v); return v.reshape(-1, 4)


def baja_dientes(o, cara):
    """Los dientes de arriba de la malla base acaban 1,5 mm por encima de la raya de los labios y al sonreír quedaba un hueco negro. En una persona asoman
    un par de milímetros por debajo del labio de arriba: ahí se ponen, en todas sus Shape Keys."""
    me = o.data; vec = [[] for _ in me.vertices]; [(vec[a].append(b), vec[b].append(a)) for a, b in (e.vertices for e in me.edges)]; isla = np.full(len(vec), -1)
    for i in range(len(vec)):
        if isla[i] < 0:
            q = [i]; isla[i] = i
            while q: a = q.pop(); [(isla.__setitem__(b, i), q.append(b)) for b in vec[a] if isla[b] < 0]
    p = coords(me.shape_keys.key_blocks[0].data if me.shape_keys else me.vertices); arriba = isla == max(set(isla), key=lambda i: p[isla == i, 2].mean()); m = np.zeros_like(p); m[arriba] = np.array([0, -0.0004, 0]) * cara.k; m[arriba, 2] = cara.boca[2] - 0.0021 * cara.k - p[arriba, 2].min()
    for kb in me.shape_keys.key_blocks if me.shape_keys else (): kb.data.foreach_set("co", (coords(kb.data) + m).ravel())
    me.vertices.foreach_set("co", (p + m).ravel()); me.update()


def arco_dental(o, cara):
    """Por vértice, en qué diente cae (contando desde el centro, a lo largo del arco): el material dibuja con ello las separaciones."""
    p = coords(o.data.vertices); c = np.array([0, p[:, 1].max()]); a = np.arctan2(p[:, 0], c[1] - p[:, 1]); R = c[1] - p[:, 1].min()
    d = o.data.attributes.new("diente", "FLOAT", "POINT"); d.data.foreach_set("value", (a * R / (0.0074 * cara.k)).astype(np.float32))


def _tapado(A, p, N, ix, lejos, rayos):
    """De los puntos `ix`, qué parte de lo que ven (rayos hacia fuera, hasta `lejos` metros) se lo tapa la propia malla."""
    r = np.zeros(len(p))
    for i in ix: d = rayos + N[i] * 1.001; d /= np.linalg.norm(d, axis=1, keepdims=True); o = Vector(p[i] + N[i] * 0.0005); r[i] = np.mean([A.ray_cast(o, Vector(x), lejos)[0] is not None for x in d])
    return r


def _normales(me): N = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("normal", N); return N.reshape(-1, 3)
RAYOS = np.random.default_rng(4).normal(0, 1, (36, 3)); RAYOS /= np.linalg.norm(RAYOS, axis=1, keepdims=True)


def narinas(piel, cara):
    """Los orificios de la nariz: la malla base trae una hendidura de 3 mm, que con la luz bajo la piel no se ve. Aquí se ahonda, en todas las Shape
    Keys por igual. Devuelve cuánto es orificio cada vértice."""
    me = piel.data; p = coords(me.vertices); N = _normales(me); k = cara.k; base = cara.nariz + np.array([0, 0.017, -0.005]) * k; ix = np.nonzero((np.linalg.norm(p - base, axis=1) < 0.022 * k) & (N[:, 2] < -0.2) & (np.abs(p[:, 0]) > 0.004 * k) & (p[:, 2] > cara.boca[2] + cara.media[2] + 0.004 * k))[0]
    oc = _tapado(arbol(piel), p, N, ix, 0.008 * k, RAYOS); w = np.zeros(len(p))
    for s in (-1, 1):
        q = ix[p[ix, 0] * s > 0]
        if not len(q) or oc[q].max() < 0.2: continue
        c = p[q[oc[q] >= 0.8 * oc[q].max()]].mean(axis=0); w = np.maximum(w, np.clip(1 - (np.linalg.norm((p - c) * [1, 0.8, 1], axis=1) / (0.0052 * k)) ** 2, 0, 1) ** 1.5 * (N[:, 2] < 0.3))
    m = w[:, None] * np.array([0, 0.30, 0.95]) * 0.0048 * k
    for kb in me.shape_keys.key_blocks: kb.data.foreach_set("co", (coords(kb.data) + m).ravel())
    me.vertices.foreach_set("co", (p + m).ravel()); me.update(); return w


def sombras(piel, cara, orificio):
    """Dos datos por vértice de la cabeza. `oculto`: cuánto tapa la propia cara a cada punto, a un centímetro (los orificios de la nariz, el pliegue del
    párpado, la raya de los labios, la oreja por dentro): con luz bajo la piel, sin esto se borran. `barba`: dónde sale, para la sombra de unos días sin afeitar."""
    me = piel.data; p = coords(me.vertices); k, e, B, m = cara.k, cara.ojos[0], cara.boca, cara.media; ocu = _tapado(arbol(piel), p, _normales(me), np.nonzero(p[:, 2] > cara.menton - 0.02 * k)[0], 0.011 * k, RAYOS); ori = suave(0.05, 0.45, orificio); ocu = ocu * (1 - ori) + 0.66 * ori      # el orificio, oscuro sin llegar a negro: de frente apenas se tiene que ver
    az = np.degrees(np.arctan2(np.abs(p[:, 0]), -(p[:, 1] - e[1] - 0.052 * k))); alta = np.interp(az, [0, 26, 45, 64, 76, 84], [cara.nariz[2] - 0.007 * k, B[2] + 0.013 * k, B[2] + 0.006 * k, B[2] + 0.012 * k, e[2] - 0.034 * k, e[2] - 0.004 * k]); b = suave(alta + 0.004 * k, alta - 0.005 * k, p[:, 2]) * suave(cara.menton - 0.040 * k, cara.menton - 0.016 * k, p[:, 2]) * suave(88, 80, az)
    b *= 1 - 0.75 * np.exp(-(((np.abs(p[:, 0]) - 0.9 * m[0]) / (0.010 * k)) ** 2 + ((p[:, 2] - B[2] + 0.010 * k) / (0.008 * k)) ** 2)); b[mascara(piel)[:, 0] > 0.3] = 0      # a los lados de la boca, menos; en los labios, nada
    for n, v in (("oculto", ocu), ("barba", b)): a = me.attributes.get(n) or me.attributes.new(n, "FLOAT", "POINT"); a.data.foreach_set("value", v.astype(np.float32))


# ---- labios
def labios(piel, cara):
    """Un bucle a cada lado del borde del labio, y la forma encima: arco de cupido, el filo que coge la luz y más labio de abajo."""
    me = piel.data; antes = len(me.vertices); rojo = mascara(piel)[:, 0] > 0.5
    if me.has_custom_normals:
        bpy.context.view_layer.objects.active = piel; bpy.ops.mesh.customdata_custom_splitnormals_clear()
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); capas = [bm.verts.layers.shape[n] for n in bm.verts.layers.shape.keys()]
    p0 = {v.index: v.co.copy() for v in bm.verts}
    borde = {v.index for v in bm.verts if rojo[v.index] and any(not rojo[e.other_vert(v).index] for e in v.link_edges) and v.co.y < cara.boca[1] + 0.03 * cara.k}
    corta = []
    for e in bm.edges:
        a, b = (v.index for v in e.verts)
        if (a in borde) != (b in borde): corta.append(e)
    entre = {}
    for e in corta: a, b = (v.index for v in e.verts); entre[frozenset((a, b))] = (a, b) if a in borde else (b, a)
    bmesh.ops.subdivide_edges(bm, edges=corta, cuts=1, use_grid_fill=True); bm.verts.ensure_lookup_table(); bm.verts.index_update()
    # cada vértice nuevo, pegado al borde (al 35 % del camino) y en todas las shape keys a la vez
    pares = []
    for v in bm.verts[antes:]:
        c = min(entre.values(), key=lambda q: ((p0[q[0]] + p0[q[1]]) / 2 - v.co).length_squared)
        if ((p0[c[0]] + p0[c[1]]) / 2 - v.co).length < 1e-5: pares.append((v.index, *c))
    for i, a, b in pares:
        for l in capas: bm.verts[i][l] = bm.verts[a][l].lerp(bm.verts[b][l], 0.35)
        bm.verts[i].co = bm.verts[a].co.lerp(bm.verts[b].co, 0.35)
    bm.to_mesh(me); bm.free(); me.update()
    # la forma, igual en todas las shape keys
    p = coords(me.vertices); k, B, M = cara.k, cara.boca, cara.media; u = p[:, 0] / M[0]; m = np.zeros_like(p); delante = 1 - suave(B[1] + 0.008 * k, B[1] + 0.022 * k, p[:, 1])
    de_borde = np.zeros(len(p)); de_borde[list(borde)] = 1
    fuera = np.array([i for i, a, b in pares if not rojo[b]], int); alto = p[:, 2] > B[2]; de_borde[fuera] = 0.75
    arco = 0.0024 * k * (np.exp(-((np.abs(u) - 0.24) / 0.16) ** 2) - 0.95 * np.exp(-(u / 0.11) ** 2)); sigue = de_borde.copy(); tope = np.full(len(p), 0.0011 * k)
    for i, a, b in pares:
        if rojo[b]: tope[a] = min(tope[a], 0.25 * np.linalg.norm(p[a] - p[b]))
    for i, a, b in pares: tope[i] = tope[a]; sigue[i] = 0.65 if rojo[b] else 0.75
    m[:, 2] += np.clip(arco * sigue, -tope, tope) * alto * delante            # dos picos y el valle; sin pasar del bucle de al lado, que en un labio fino haría un pliegue
    m[:, 1] -= 0.00035 * k * de_borde * np.clip(1 - u * u, 0, 1) * delante                                                                                    # el filo
    rojo2 = np.zeros(len(p), bool); rojo2[:antes] = rojo; rojo2[[i for i, a, b in pares if rojo[b]]] = True
    abajo = rojo2 & ~alto; m[abajo, 1] -= (0.0022 * k * np.clip(1 - (u[abajo] / 0.8) ** 2, 0, 1) * delante[abajo]); sube = rojo2 & alto; m[sube, 1] -= 0.0012 * k * np.exp(-(u[sube] / 0.2) ** 2) * delante[sube]
    for kb in me.shape_keys.key_blocks: kb.data.foreach_set("co", (coords(kb.data) + m).ravel())
    me.vertices.foreach_set("co", (p + m).ravel())
    c = mascara(piel).copy(); c[:, 0] = rojo2; c[list(borde), 0] = 0.62; c[:, 2] = rojo2 & (coords(me.vertices)[:, 2] > B[2] + 0.0002 * k); me.color_attributes["Color"].data.foreach_set("color", c.ravel()); me.update()
    print("LABIOS: borde", len(borde), "vértices nuevos", len(me.vertices) - antes, "en los dos bucles", len(pares))
    return len(pares)


# ---- los rasgos, y los mandos de la cara
def mandos(ancla, piel, col):
    """Un objeto con todos los deslizadores: los rasgos (quién es) y los gestos (qué hace con la cara)."""
    c = objeto("Cara_mandos", None, col, ancla); c.empty_display_type = "CIRCLE"; c.empty_display_size = 0.06; c.rotation_euler = (0, 0, 0)
    for n, que in RASGOS.items(): propiedad(c, "rasgo_" + n, 0, -1, 1, que)
    propiedad(c, "mira_x", 0, -1, 1, "Los ojos, a un lado o a otro"); propiedad(c, "mira_y", 0, -1, 1, "Los ojos, arriba o abajo")
    de_serie = {"mouthSmileLeft": 0.28, "mouthSmileRight": 0.25, "eyeBlinkLeft": 0.03, "eyeBlinkRight": 0.03}      # neutra: con menos, la comisura cae y parece triste; la sonrisa se pide
    for kb in list(piel.data.shape_keys.key_blocks)[1:]: ra = kb.name.startswith("rasgo_"); propiedad(c, kb.name, de_serie.get(kb.name, 0), -1 if ra else 0, 1, "Rasgo de la cara" if ra else "Gesto de la cara")
    return c


def pon_rasgos(o, cara, ctrl):
    """Los rasgos como Shape Keys de este objeto (malla o curva), y todas sus llaves atadas a los mandos."""
    if not o.data.shape_keys: o.shape_key_add(name="Basis", from_mix=False)
    base = o.data.shape_keys.key_blocks[0]; p = coords(base.data)
    for n in RASGOS:
        m = cara.rasgo(n, p)
        if np.abs(m).max() < 1e-5: continue
        kb = o.shape_key_add(name="rasgo_" + n, from_mix=False); kb.slider_min = -1; kb.value = 0; kb.data.foreach_set("co", (p + m).ravel())
    for kb in list(o.data.shape_keys.key_blocks)[1:]:
        kb.slider_min = min(kb.slider_min, -1 if kb.name.startswith("rasgo_") else 0)
        conductor(kb, "value", "v", v=(ctrl, f'["{kb.name}"]'))


# ---- ojos
def elipsoide(o, lado):
    """El globo de persona.py es un elipsoide (el ojo de dibujo, más alto que ancho): su centro y sus tres radios."""
    p = coords(o.data.vertices); p = p[p[:, 0] * lado > 0]; x = np.linalg.lstsq(np.c_[p ** 2, p], np.ones(len(p)), rcond=None)[0]
    c = -x[3:] / (2 * x[:3]); return c, np.sqrt((1 + (x[:3] * c * c).sum()) / x[:3])


def ojo(l, c, r, ancla, ctrl, col, mats, k, iris=None, medidos=False):
    """Un ojo en tres mallas de radio 1 dentro de una órbita estirada: al girar el globo, la forma de fuera no cambia y el párpado
    sigue ajustando. El iris es un cuenco de verdad, hundido detrás de la córnea, con la pupila al fondo."""
    orb = objeto(f"Orbita.{l}", None, col, ancla); orb.empty_display_type = "SPHERE"; orb.empty_display_size = 1; orb.location = c; orb.scale = r
    giro = objeto(f"Mira.{l}", None, col, orb); giro.empty_display_size = 0.2
    N = 64; an = np.linspace(0, 2 * np.pi, N, endpoint=False); R = iris * r[0] if iris else 0.0128 * k; lx, lz = R / r[0] * np.cos(an), R / r[2] * np.sin(an)
    def corona(anillos, cierra=False, mat=lambda i: 0):
        vs = np.concatenate(anillos); fs, ix = [], []
        for i in range(len(anillos) - 1):
            for j in range(N): q = (j + 1) % N; fs.append((i * N + j, i * N + q, (i + 1) * N + q, (i + 1) * N + j)); ix.append(mat(i))
        if cierra: vs = np.concatenate([vs, [anillos[-1].mean(axis=0)]]); b = (len(anillos) - 1) * N; fs += [(b + j, b + (j + 1) % N, len(vs) - 1) for j in range(N)]; ix += [mat(len(anillos) - 1)] * N
        return vs, fs, ix
    esfera = lambda x, z: np.stack([x, -np.sqrt(np.clip(1 - x * x - z * z, 0, 1)), z], 1)
    # el globo: del borde del iris hasta detrás
    lim = esfera(lx, lz); th0 = np.arccos(np.clip(-lim[:, 1], -1, 1)); ps = np.arctan2(lz, lx); glo = []
    for t in np.linspace(0, 1, 26): th = th0 + (np.pi - 0.02 - th0) * t ** 1.2; glo.append(np.stack([np.sin(th) * np.cos(ps), -np.cos(th), np.sin(th) * np.sin(ps)], 1))
    vs, fs, ix = corona(glo[::-1]); g = malla(f"Globo.{l}", vs, fs, col, giro, [mats["esclera"]])
    # el iris: baja en cuenco hasta la pupila; la pupila, un pozo
    y0 = lim[:, 1].mean(); pup = 0.40; ani = [lim]                                # el primer anillo, cosido al globo; los demás, planos y cada vez más hondos
    for s in (0.985, 0.93, 0.86, 0.78, 0.70, 0.62, 0.54, 0.46, pup): ani.append(np.stack([lx * s, np.full(N, y0 + 0.050 + 0.10 * (1 - s) ** 0.8), lz * s], 1))
    for s, h in ((pup * 0.97, 0.20), (pup * 0.9, 0.30)): ani.append(np.stack([lx * s, np.full(N, y0 + h), lz * s], 1))
    vs, fs, ix = corona(ani, True, lambda i: 1 if i >= 9 else 0); i = malla(f"Iris.{l}", vs, fs, col, giro, [mats["iris"], mats["pupila"]], ix)
    uv = i.data.uv_layers.new(name="UVMap"); lo = np.empty(len(i.data.loops), int); i.data.loops.foreach_get("vertex_index", lo); uv.data.foreach_set("uv", np.stack([0.5 + 0.5 * vs[lo, 0] * r[0] / R, 0.5 + 0.5 * vs[lo, 2] * r[2] / R], 1).ravel())
    # la córnea: una cúpula que sale un poco del globo, entera por encima del iris
    cor = []
    for s in np.linspace(1.16, 0.06, 14): q = esfera(lx * s, lz * s); q *= 1.004; q[:, 1] -= 0.055 * np.clip(1 - (s / 1.16) ** 2, 0, 1) ** 1.3; cor.append(q)
    vs, fs, ix = corona(cor, True); co = malla(f"Cornea.{l}", vs, fs, col, giro, [mats["cornea"]]); co.visible_shadow = False
    for o in (g, i, co): o.hide_select = True
    s = 1 if l == "L" else -1; v = {n: (ctrl, f'["{p}"]') for n, p in (("x", "mira_x"), ("y", "mira_y"))}
    conductor(giro, "rotation_euler", "x*0.42", 2, x=v["x"]); conductor(giro, "rotation_euler", "-y*0.30", 0, y=v["y"])
    # los rasgos que mueven el ojo entero; y al cerrar el párpado (recto por delante de un globo redondo), el ojo se mete un poco
    e = {"g": (ctrl, '["rasgo_ojos_grandes"]'), "a": (ctrl, '["rasgo_cara_ancha"]'), "s": (ctrl, '["rasgo_ojos_separados"]'), "p": (ctrl, f'["eyeBlink{"Left" if s > 0 else "Right"}"]')}
    g_, a_, s_ = (cuanto * veces(n, medidos) for n, cuanto in (("ojos_grandes", 0.13), ("cara_ancha", 0.09), ("ojos_separados", 0.10)))      # lo mismo que mueven la piel de alrededor
    for q in range(3): conductor(orb, "scale", f"{r[q]:.6f}*(1+{g_:g}*g{f'+{a_:g}*a' if q == 0 else ''})", q, **{n: e[n] for n in ("g", "a")[:2 if q == 0 else 1]})
    conductor(orb, "location", f"{c[0]:.6f}*(1+{a_:g}*a)+{s * s_ * abs(c[0]):.6f}*s", 0, a=e["a"], s=e["s"]); conductor(orb, "location", f"{c[1]:.6f}+{0.0038 * k:.6f}*p", 1, p=e["p"])
    return orb


def canto(piel, c, r, s, abajo=False):
    """El borde del párpado visto de frente, de la nariz hacia fuera: con rayos, a cada paso, el trozo en el que el globo se ve; su final de arriba (o de `abajo`) es el
    borde. Donde el ojo ya está cerrado, en los dos rincones, no hay borde."""
    A = arbol(piel); q = []; Z = np.linspace(-0.95, 0.98, 170); paso = (Z[1] - Z[0]) * r[2]
    for x in np.linspace(-0.30, 0.66, 12) if abajo else np.linspace(-0.93, 0.97, 58):
        X = c[0] + s * x * r[0]; ys = np.empty(len(Z)); ve = np.zeros(len(Z), bool)
        for i, z in enumerate(Z): hit = A.ray_cast(Vector((X, c[1] - 0.2, c[2] + z * r[2])), Vector((0, 1, 0)))[0]; w = 1 - ((X - c[0]) / r[0]) ** 2 - z * z; ys[i] = hit.y if hit else np.nan; ve[i] = w > 0 and not (hit and hit.y < c[1] - r[1] * np.sqrt(w) - 0.0002)
        b = np.flatnonzero(np.diff(np.r_[0, ve, 0])); a, f = b[::2], b[1::2]      # los trozos a la vista: [a, f)
        if not len(a): continue
        j = int(np.argmax(f - a)); i = a[j] - 1 if abajo else f[j]
        if (f[j] - a[j]) * paso > 0.0006 and 0 <= i < len(Z) and np.isfinite(ys[i]): q.append((x, X, ys[i], c[2] + Z[i] * r[2]))
    return np.array(q)


def raya(piel, cara, cantos):
    """La sombra de las pestañas en el párpado de arriba, por vértice (`raya`): cuanto más cerca del borde y más hacia fuera, más oscura. Con un 1 en la capa, ojos pintados."""
    p = coords(piel.data.vertices); k = cara.k; w = np.zeros(len(p))
    for q in cantos:
        m = q[:, 1:]; cerca = np.nonzero(np.linalg.norm(p - m.mean(axis=0), axis=1) < 0.035 * k)[0]; d = np.linalg.norm(p[cerca, None] - m[None], axis=2); j = d.argmin(axis=1); w[cerca] = np.maximum(w[cerca], suave(0.0062 * k, 0.0008 * k, d.min(axis=1)) * (p[cerca, 2] > m[j, 2] - 0.0012 * k) * (0.35 + 0.65 * suave(-0.6, 0.5, q[j, 0])))
    a = piel.data.attributes.new("raya", "FLOAT", "POINT"); a.data.foreach_set("value", w.astype(np.float32))


# ---- pestañas
def _tira(o, c):
    """El borde del párpado, de fuera adentro: el lado largo de la tira de pestañas de persona.py que está pegado al ojo."""
    vec = {i: set() for i in range(len(o.data.vertices))}; cuantas = {}
    for f in o.data.polygons:
        for a, b in f.edge_keys: cuantas[a, b] = cuantas.get((a, b), 0) + 1
    for (a, b), n in cuantas.items():
        if n == 1: vec[a].add(b); vec[b].add(a)
    caras = np.bincount([v for f in o.data.polygons for v in f.vertices], minlength=len(vec)); esq = [i for i in vec if caras[i] == 1]; p = coords(o.data.vertices); lados = []
    for e in esq:
        for s in vec[e]:
            q = [e, s]
            while caras[q[-1]] != 1: q.append(next(x for x in vec[q[-1]] if x != q[-2]))
            lados.append(q)
    largo = max(map(len, lados)); return min((q for q in lados if len(q) == largo), key=lambda q: np.linalg.norm(p[q] - c, axis=1).mean())


def pestanas(l, tira, c, r, piel, ancla, col, mat, k, borde_, semilla=7, cuanto=1.0):
    """Cada pestaña, una curva con grosor (bevel) que se afila hasta la punta. Las de arriba nacen en el borde del párpado (`borde_`, de `canto`) y heredan los
    gestos de la tira de persona.py; al cerrar el ojo, además giran hacia abajo. Las de abajo, cortas y sueltas. Y a lo largo del borde, la línea que forman juntas."""
    az = np.random.default_rng(semilla); s = 1 if l == "L" else -1; borde = _tira(tira, c); p = coords(tira.data.vertices)[borde]; orden = np.argsort(p[:, 0] * s); borde = np.array(borde)[orden]; xt = p[orden][:, 0] * s; p = borde_[:, 1:] + [0, -0.00012 * k, 0.0001 * k]
    bal = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; bal /= bal[-1]; pon = lambda q, u: np.stack([np.interp(u, bal, q[:, i]) for i in range(3)], 1); de_tira = lambda q, ra: np.stack([np.interp(ra[:, 0] * s, xt, q[:, i]) for i in range(3)], 1)
    n = 58; u = np.clip(np.linspace(0.10, 0.995, n) + az.normal(0, 0.007, n), 0.06, 1); raiz = pon(p, u); K = 7; t = np.linspace(0, 1, K); ul = np.linspace(0.03, 1, 26); raizl = pon(p, ul)
    def dibuja(raiz, u, largo, cae=0.0, abajo=False):
        d = (raiz - c) / r; d /= np.linalg.norm(d, axis=1, keepdims=True); fuera = np.stack([d[:, 0] * 0.35 + s * (0.05 + 0.75 * (u - 0.35)), -np.ones(len(u)), np.zeros(len(u))], 1); fuera /= np.linalg.norm(fuera, axis=1, keepdims=True)
        z = np.array([0, 0, -1.0 if abajo else 1.0]); th = (0.02 + 1.15 * t[None]) * (0.75 if abajo else 1) - cae      # sale hacia delante y se va levantando
        paso = (np.cos(th)[..., None] * fuera[:, None] + np.sin(th)[..., None] * z) * (largo[:, None, None] / (K - 1)); q = np.cumsum(paso, axis=1); q -= q[:, :1]
        return raiz[:, None] + q
    grupo = 0.5 + 0.5 * np.cos(u * n / 3 * 2 * np.pi); largo = 0.0105 * cuanto * k * (0.38 + 0.85 * suave(0, 0.8, u) - 0.15 * suave(0.85, 1, u)) * (0.82 + 0.18 * grupo) * az.uniform(0.9, 1.08, n); arriba = dibuja(raiz, u, largo)
    ab = canto(piel, c, r, s, True); ab[:, 2] -= 0.0002; ab[:, 3] -= 0.0006 * k; ab[:, 0] = (ab[:, 0] + 0.30) / 0.96
    ua = ab[:, 0]; ra = ab[:, 1:]; la = 0.0034 * k * (0.6 + 0.6 * ua) * az.uniform(0.85, 1.1, len(ab)); abajo = dibuja(ra, ua, la, abajo=True)
    todas = np.concatenate([arriba, abajo]); cu = bpy.data.curves.new(f"Pestañas.{l}", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.00058 * k * cuanto ** 0.7; cu.bevel_resolution = 2; cu.resolution_u = 3; cu.materials.append(mat)
    for i, q in enumerate(todas):
        sp = cu.splines.new("NURBS"); sp.points.add(K - 1); sp.points.foreach_set("co", np.c_[q, np.ones(K)].ravel()); sp.order_u = 4; sp.use_endpoint_u = True
        sp.points.foreach_set("radius", (0.8 if i < n else 0.42) * (1 - 0.94 * t ** 1.3))
    sp = cu.splines.new("NURBS"); sp.points.add(len(ul) - 1); sp.points.foreach_set("co", np.c_[raizl, np.ones(len(ul))].ravel()); sp.order_u = 4; sp.use_endpoint_u = True; sp.points.foreach_set("radius", 1.05 * (0.15 + 0.85 * suave(0.05, 0.75, ul)) * (1 - 0.7 * suave(0.93, 1.0, ul)))
    o = objeto(f"Pestañas.{l}", cu, col, ancla); o.shape_key_add(name="Basis", from_mix=False)
    if tira.data.shape_keys:
        base = coords(tira.data.shape_keys.key_blocks[0].data)[borde]
        for kb in list(tira.data.shape_keys.key_blocks)[1:]:
            m = de_tira(coords(kb.data)[borde] - base, raiz)
            if np.abs(m).max() < 1e-4: continue
            q = dibuja(raiz + m, u, largo, cae=0.95 if "Blink" in kb.name else 0.0); ko = o.shape_key_add(name=kb.name, from_mix=False); ko.data.foreach_set("co", np.concatenate([np.concatenate([q, abajo]).reshape(-1, 3), raizl + de_tira(coords(kb.data)[borde] - base, raizl)]).ravel())
    return o
