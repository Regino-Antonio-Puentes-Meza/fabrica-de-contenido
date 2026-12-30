"""Los planos de un vídeo: una cámara por corte, que encuadra a quien se le diga, sigue a quien anda y esquiva lo que se ponga en medio. Los nombres
son los del motor de dibujos (motor/API.md, § 6). Y, con la escena ya montada, qué se ve de cada cara en cada fotograma (`bocas`): con eso comprueba
`herramientas/labios.py` si los labios van con la voz, y `herramientas/realista.py` si un subtítulo tapa una cara.

    planos(esc, col, [{"de": 0, "plano": "conjunto", "a": ["key", "regi"]}, {"de": 2.4, "plano": "primer", "a": "key"}, …], gente, total)

    de        cuándo empieza, en segundos. Acaba donde empieza el siguiente
    plano     detalle, primer, medio, americano, entero, conjunto, general, gran_general; o `alto`: los metros que se ven de arriba abajo
    a         a quién (uno o varios: caben todos), un objeto de la escena por su nombre, o un punto [x, y, z]. Sin decirlo, a todos
    lado      grados alrededor: 0 es la cámara de frente al sitio, donde está el público (-y); positivo, a la derecha. Sin decirlo, de tres cuartos a
              donde mire la persona (de lado, si se aleja), y siempre del lado del público: así dos que hablan se miran en todos los cortes
    altura    grados por encima de los ojos (negativo, contrapicado) · apunta   a qué altura del cuerpo mira: 0 los pies, 1 la coronilla
    tras      por encima del hombro de quien se diga · desplaza   [x, y], mueve al sujeto en el cuadro, en partes del cuadro
    focal     en mm. La distancia sale sola: el encuadre no cambia, cambia cuánto se ve del fondo
    empuje    lo que avanza por segundo, en partes de la distancia (0,045; 0, quieta; 0,1, una palabra fuerte)
    gira, sube   grados y metros que recorre durante el plano · sigue   false: se queda quieta y quien anda cruza el cuadro
    enfoca    a quién (o a qué objeto), si no es a quien encuadra · diafragma   el número f; más alto, más nítido el fondo
    relleno   cuánta luz suave se le pone a una cara que queda a la sombra (1; 0, ninguna; 1,5, más)
    con       quien también sale, aunque no se encuadre por él (quien cava, si se apunta al hoyo): no cuenta como estorbo

**La toma aérea**, `"plano": "aerea"`: un dron que ve entero un vehículo en marcha (`"a": V`, lo que devuelve `ob.marcha`) y se acerca sin cortar. Vale para uno de dos metros
y para uno de cien: la distancia de salida sale de lo que mide. Si el vehículo se mueve por la escena, va con él.
    llega     a quién se acerca: gente, un objeto o un punto. Sin decirlo, al vehículo · alto   los metros que se ven al llegar
    desde     [lado, altura] al salir, en grados; `lado` y `altura` son los de llegada. En vertical sale casi desde atrás, para que lo largo quepa de abajo arriba

Los ojos quedan por encima del 40 % del cuadro y los subtítulos van al 70 %: no tapan la cara. Metros, segundos y grados.

**La luz de las caras se mide, no se adivina**: en el sitio de cada cara se pone una bola gris y se mira cuánta luz devuelve hacia la cámara, con el sol, el cielo, las
farolas y las sombras que haya en ese momento. Si le llega menos de lo que pide la escena, se le pone al lado de la cámara una luz suave que solo le da a esa persona."""
import json
import tempfile
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Matrix, Vector

import corros as CO
import variacion as V
from cambios import curvas
from cara import mascara
from comun import coords, objeto
from movimiento import FPS, _grados, _hacia, alisa, canal, curva, suave

# metros que se ven de arriba abajo con alguien de 1,70 m, a qué altura del cuadro van sus ojos (0 arriba, 1 abajo), lente en mm, diafragma y grados por encima
ENCUADRE = {"detalle": (0.46, 0.35, 85, 2.8, 0), "primer": (0.80, 0.36, 70, 2.8, 1), "medio": (1.25, 0.32, 55, 3.5, 2), "americano": (1.75, 0.28, 50, 4.5, 3), "entero": (2.45, 0.22, 42, 6.3, 4),
            "conjunto": (2.45, 0.30, 40, 5.6, 4), "general": (5.5, 0.38, 32, 9.0, 8), "gran_general": (13.0, 0.46, 26, 11.0, 14)}
IGUAL = {"primer_plano": "primer", "primerisimo_primer_plano": "detalle", "primerisimo": "detalle", "plano_detalle": "detalle", "close_up": "primer", "plano_medio": "medio", "plano_americano": "americano", "plano_entero": "entero", "cuerpo_entero": "entero", "dos": "conjunto", "plano_conjunto": "conjunto", "plano_general": "general", "lejos": "general", "gran_plano_general": "gran_general"}
CLAVES = {"llega", "desde", "de", "plano", "alto", "a", "lado", "altura", "apunta", "tras", "desplaza", "focal", "empuje", "gira", "sube", "sigue", "enfoca", "diafragma", "relleno", "con"}
EMPUJE = 0.045
AEREA = {"aerea", "toma_aerea", "dron", "drone", "dron_aereo"}
APARTA = (0, 14, -14, 28, -28, 42, -42, 60, -60)      # grados que se prueba a mover la cámara si algo tapa
ESPALDA = 115      # y a quien se aleja no se le mira más por detrás que esto, contado desde su frente: antes, del otro lado o desde más al fondo
DE_UN_NINO = 100, 3.6      # a un menor, siempre con su cara y nunca más por detrás que esto; salvo en un plano que enseñe más metros que estos, donde es uno más del paisaje
PEGADO = 0.13, 0.25        # metros: a esta distancia del eje de otra persona, su cabeza tapa, y su cuerpo
BRAZOS = 0.82              # metros que ocupan de más, a lo ancho, los que salen juntos: los hombros y los brazos de los de los lados
PIES = 0.66                # a esta altura del cuadro van los pies, como poco, cuando el cuerpo cabe entero: justo por encima de los subtítulos, y sin medio cuadro de suelo vacío
ENTEROS, BAJA = {"entero", "conjunto", "general", "gran_general"}, 0.3      # los que enseñan el cuerpo; y qué parte de lo que alguien se agacha baja con él la cámara
LUZ = 0.055, 0.30, 0.5     # lo que tiene que devolver la bola gris de una cara: como poco, como mucho y, entre medias, la mitad de lo que devuelve la que está a plena luz (al sol de la tarde, 0,6)
CABEZA, PECHO = "DEF-spine.006", "DEF-spine.003"


# ---- por dónde va cada uno
def _cuerpos(gente): r = {g.rig for g in gente.values()}; return [o for o in bpy.data.objects if o.type in ("MESH", "CURVES", "CURVE") and o.parent and (o.parent in r or o.parent.parent in r)]


@contextmanager
def _a_solas(gente, quita=()):
    """Sin la piel, la ropa ni el pelo de nadie: así pasar un fotograma cuesta milisegundos, y un rayo no choca con quien se está encuadrando."""
    era = {o: o.hide_viewport for o in [*_cuerpos(gente), *quita]}
    for o in era: o.hide_viewport = True
    try: yield
    finally:
        for o, v in era.items(): o.hide_viewport = v


@contextmanager
def despejado(esc, gente, quita=()):
    """Para quien busca desde dónde se ve algo: da una función que dice qué parte del camino de un sitio a la cámara está libre, de 0 a 1, sin contar a la gente ni lo que se quite."""
    with _a_solas(gente, quita): dg = bpy.context.evaluated_depsgraph_get(); yield lambda de, a: _pasa(esc, dg, de, a)


def _puntos(rig):
    """Los ojos, la boca, la coronilla y la barbilla, respecto al hueso de la cabeza; y hacia dónde miran la cara y el pecho, cada uno en su hueso."""
    B = rig.data.bones; c, p = B[CABEZA].matrix_local, B[PECHO].matrix_local; a = rig["alto"]; k = rig.get("escala", a / 1.7); y = B[CABEZA].head_local.y; i = c.inverted(); ojos, boca = (0, y - 0.09 * k, a - 0.095 * k), (0, y - 0.10 * k, a - 0.155 * k)
    suyo = {o.name.split(".")[0]: o for o in bpy.data.objects if o.type == "MESH" and o.parent and rig in (o.parent, o.parent.parent)}      # con su malla delante, sin aproximar: los labios son los de su máscara, y los ojos, las pestañas
    if (o := suyo.get("piel")) and o.data.shape_keys: q = coords(o.data.shape_keys.key_blocks[0].data); m = mascara(o)[:, 0] > 0.5; boca = tuple(q[m].mean(0)) if m.any() else boca
    if o := suyo.get("Pestañas"): q = coords(o.data.shape_keys.key_blocks[0].data if o.data.shape_keys else o.data.vertices); ojos = (0, float(q[:, 1].mean()), float(q[:, 2].mean()))
    return [i @ Vector(q) for q in (ojos, boca, (0, y, a), (0, boca[1], boca[2] - 0.048 * k))], c.to_3x3().inverted() @ Vector((0, -1, 0)), p.to_3x3().inverted() @ Vector((0, -1, 0))


def pistas(esc, gente, total, paso=2):
    """{quién: por fotograma, [ojos, boca, coronilla, barbilla, hacia dónde mira la cara, y el pecho, la cadera, y los pies]}. Se mira uno de cada `paso` y se unen."""
    fr = np.unique(np.r_[np.arange(1, total + 1, paso), total]); R = {k: np.empty((len(fr), 8, 3)) for k in gente}; pie = lambda g: g.rig.data.bones["DEF-foot.L"].head_local.z * g.rig.scale[0]; Q = {k: _puntos(g.rig) for k, g in gente.items()}
    for i, f in enumerate(fr):
        esc.frame_set(int(f)); dg = bpy.context.evaluated_depsgraph_get()
        for k, g in gente.items(): e = g.rig.evaluated_get(dg); c, p = (e.matrix_world @ e.pose.bones[n].matrix for n in (CABEZA, PECHO)); pts, cara, pecho = Q[k]; R[k][i] = [*(c @ x for x in pts), (c.to_3x3() @ cara).normalized(), (p.to_3x3() @ pecho).normalized(), *_abajo(e, pie(g))]
    t = np.arange(1, total + 1); return {k: np.stack([np.interp(t, fr, x[:, i, e]) for i in range(8) for e in range(3)], 1).reshape(total, 8, 3) for k, x in R.items()}


def _abajo(rig, tobillo):
    """El medio de la cadera, y dónde pisa: entre los dos pies, a la altura del que está más abajo."""
    b = rig.pose.bones; M = rig.matrix_world; en = lambda n: np.mean([M @ b[n + l].head for l in "LR"], 0); p = en("DEF-foot."); return en("DEF-thigh."), (p[0], p[1], min((M @ b["DEF-foot." + l].head).z for l in "LR") - tobillo)


# ---- los planos
def _centro(R, ids, ojos, s, entero):
    """Por dónde va el centro de lo que se encuadra (N, 3), y lo que llega a medir de alto cada uno en ese plano. De cerca, los ojos. De cuerpo entero, el cuerpo: si alguien se agacha, la cámara baja con él
    solo una parte (`BAJA`); bajar con sus ojos dejaría medio cuadro de suelo vacío y el cuerpo cortado por un lado."""
    talla = {k: float((R[k][s, 2, 2] - R[k][s, 7, 2]).max()) for k in ids}; q = ojos.copy()
    if entero:
        for i, k in enumerate(ids): x = R[k][s]; de = ojos[i, :, 2] - x[:, 7, 2]; q[i, :, :2] = 0.5 * (ojos[i, :, :2] + x[:, 6, :2]); q[i, :, 2] += (1 - BAJA) * (de.max() - de)
    E = (q.min(0) + q.max(0)) / 2; E[:, 2] = q[:, :, 2].mean(0); return E, talla


def _de_lado(R, ids, s):
    """Dos que están frente a frente se ven los dos de perfil: la cámara va a un lado de la línea que los une, el que menos se aparte del frente. Quienes van a la par hacia un lado, de tres cuartos y desde delante: de perfil, el de
    acá tapa al otro; y desde atrás no se les ve la cara. Los demás grupos, de frente."""
    m = np.stack([R[k][s, 5, :2].mean(0) for k in ids]); m = (m / np.maximum(1e-6, np.linalg.norm(m, axis=1))[:, None]).mean(0); rum = _grados(m)
    if np.linalg.norm(m) > 0.9 and 25 < abs(rum) <= 125: return CO.lado_de(rum)
    if len(ids) != 2: return 0.0
    a, b = (R[k][s] for k in ids)
    if float((a[:, 5, :2] * b[:, 5, :2]).sum(1).mean()) > -0.2: return 0.0
    return float(np.clip((_grados((b[:, 0, :2] - a[:, 0, :2]).mean(0)) + 180) % 180 - 90, -56, 56))


def _a_quien(q, gente, ancla, notas, n):
    """A quién encuadra: ([ids], punto fijo o None, tamaño si es una cosa)."""
    a = q.get("a")
    if a is None: return (list(gente) if len(gente) == 1 or not q.get("plano") or IGUAL.get(V.limpio(q["plano"]), V.limpio(q["plano"])) in ("conjunto", "entero", "general", "gran_general") else list(gente)[:1]), None, None
    if callable(a): return [], a, None
    if isinstance(a, (list, tuple)) and len(a) == 3 and all(isinstance(x, (int, float)) for x in a): return [], np.array(a, float), None
    ids, resto = [], []
    for x in [a] if isinstance(a, (str, bpy.types.Object)) or not isinstance(a, (list, tuple)) else a:
        x = getattr(getattr(x, "P", None), "id", x); y = next((g for g in gente if not isinstance(x, bpy.types.Object) and V.limpio(g) == V.limpio(str(x))), None)
        if y: ids.append(y)
        elif o := x if isinstance(x, bpy.types.Object) else ancla.get(str(x)) or bpy.data.objects.get(str(x)): resto.append(o)
        else: notas.append(f"plano {n}: «{x}» no está en la escena; hay: {', '.join(gente) or 'nadie'}")
    if ids: return ids, None, None
    if resto: lo, hi = _caja(resto[0]); return [], (lo + hi) / 2, hi - lo
    return list(gente), None, None


def _menores(gente):
    """Quiénes son niños o niñas: lo dice la ficha de su cuerpo."""
    lib = {k: g.rig.override_library and g.rig.override_library.reference.library for k, g in gente.items()}; return {k for k, l in lib.items() if l and V.es_menor(bpy.path.abspath(l.filepath))}


def _caja(o):
    """Lo que ocupa un objeto en el mundo, también si es una colección enlazada. Lo que está en marcha (`marcha.py`) lo lleva apuntado."""
    if "caja" in o: return np.array(o["caja"][:3]), np.array(o["caja"][3:])
    dentro = [(o.matrix_world @ Matrix.Translation(-o.instance_collection.instance_offset) @ x.matrix_world, x) for x in o.instance_collection.all_objects] if o.instance_type == "COLLECTION" and o.instance_collection else [(x.matrix_world, x) for x in (o, *o.children_recursive)]
    p = np.array([M @ Vector(c) for M, x in dentro if x.type in ("MESH", "CURVE", "FONT", "SURFACE") for c in x.bound_box] or [o.matrix_world.translation] * 2); return p.min(0), p.max(0)


def _pasa(esc, dg, de, a, margen=0.35):
    """Qué parte del camino de `de` a `a` está libre, de 0 a 1. Cinco rayos: uno solo se cuela entre dos barras."""
    d = Vector(a) - Vector(de); L = d.length; d.normalize(); lado = d.cross(Vector((0, 0, 1))); lado = lado.normalized() if lado.length > 1e-3 else Vector((1, 0, 0)); libre = L
    for x, z in ((0, 0), (0.08, 0), (-0.08, 0), (0, 0.06), (0, -0.05)):
        si, p, *_ = esc.ray_cast(dg, Vector(de), (d + lado * x + Vector((0, 0, z))).normalized(), distance=L + margen)
        if si: libre = min(libre, (p - Vector(de)).length - margen)
    return float(np.clip(libre / L, 0.0, 1.0))


def _estorba(cam, cara, otro, holgura=0.0):
    """¿Está `otro` entre la cámara y una cara? `cara` y `otro`, sus ojos. Por encima de su coronilla no estorba; a la altura de su cabeza, lo que ocupa; más abajo, los hombros."""
    d = cara[:2] - cam[:2]; L = np.linalg.norm(d); t = float(np.dot(otro[:2] - cam[:2], d) / max(1e-6, L * L)); z = cam[2] + (cara[2] - cam[2]) * t - otro[2]
    return 0.02 < t < 0.94 and z < 0.13 + holgura and np.linalg.norm(cam[:2] + d * t - otro[:2]) < PEGADO[int(z < -0.14)] + holgura


def _espalda(cam, cara, ojos, mira):
    """¿Tapa esa cara (o esa boca) quien está delante? Quien sale de espaldas en primer término va justo a propósito, así que se mide por alturas: su cabeza (con su centro, no sus ojos), su cuello y sus hombros."""
    o = ojos - 0.09 * mira; d = cara[:2] - cam[:2]; t = float(np.dot(o[:2] - cam[:2], d) / max(1e-6, d @ d)); z = cam[2] + (cara[2] - cam[2]) * t - o[2]
    return 0.02 < t < 0.94 and np.linalg.norm(cam[:2] + d * t - o[:2]) < (0.0 if z > 0.13 else 0.12 if z > -0.16 else 0.09 if z > -0.28 else 0.25)


def _cortado(cam, c, W, otro):
    """¿Se queda `otro` a medias en el borde del cuadro? `c`: el centro; `W`: lo que se ve a lo ancho a su distancia."""
    d = (c - cam)[:2]; L = np.linalg.norm(d); d = d / max(L, 1e-6); q = otro[:2] - cam[:2]; z = float(q @ d); x = abs(float(q @ [-d[1], d[0]])); return z > 0.15 and abs(x - W * z / L / 2) < 0.20


def _esta(f):
    """Lo que solo se pinta en algunos planos (`marcha.solo`), delante de las cámaras solo en ellos: lo que no se ve no estorba."""
    for o in bpy.data.objects:
        if "solo" in o: a, b, r = o["solo"]; o.hide_viewport = (a <= f < b) == bool(r)


def _graba(col, nombre, CP, lente, f0):
    """Una cámara con sus claves: `CP`, por fotograma, a dónde mira y dónde está."""
    c = bpy.data.cameras.new(nombre); c.lens = lente; c.clip_start, c.clip_end = 0.03, 3000; o = objeto(c.name, c, col); o.rotation_mode = "QUATERNION"; Q, antes = np.empty((len(CP), 4)), None
    for j, (ce, p) in enumerate(CP):
        g = (Vector(ce) - Vector(p)).to_track_quat("-Z", "Y")
        if antes and g.dot(antes) < 0: g.negate()
        Q[j] = antes = g
    P = np.array([p for _, p in CP]); ac = bpy.data.actions.new("cámara · " + c.name); ra, bo = canal(ac, o); [curva(bo, "location", e, P[:, e], desde=f0) for e in range(3)]; [curva(bo, "rotation_quaternion", e, Q[:, e], desde=f0) for e in range(4)]; ad = o.animation_data_create(); ad.action = ac; ad.action_slot = ra; o.location, o.rotation_quaternion = P[0], Q[0]; return o


def _va(q, ancla):
    """A qué vuela una toma aérea: el objeto que se diga o, sin decirlo, lo que esté en marcha."""
    a = q.get("a"); return a if isinstance(a, bpy.types.Object) else (ancla or {}).get(str(a)) or bpy.data.objects.get(str(a)) or bpy.data.objects.get("Vehículo en marcha")


def _aerea(esc, q, gente, R, s, f0, T, asp, ancla, notas, n):
    """El vuelo del dron, fotograma a fotograma: [(a dónde mira, dónde está)…], la lente y los metros que se ven al llegar."""
    N = len(T); o = _va(q, ancla); lo, hi = _caja(o); va = np.empty((N, 3))
    for j in range(N): esc.frame_set(f0 + j); va[j] = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation
    va = alisa(va - va[0], 8) if N > 3 else va - va[0]; va[:, 2] = 0 if np.ptp(va[:, 2]) < 0.5 else va[:, 2]; esq = np.array([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]); C0 = (lo + hi) / 2; tam = hi - lo
    ll = _a_quien({"a": q["llega"]}, gente, ancla or {}, notas, n) if q.get("llega") is not None else ([], None, None)
    if ll[0]: E = np.stack([R[k][s, 0] for k in ll[0]]).mean(0) - [0, 0, 0.45]; E = alisa(E, 8) if N > 3 else E; H1 = 5.0
    elif ll[1] is not None: E = np.tile(ll[1], (N, 1)) + va; H1 = max(3.0, 2.2 * float(ll[2].max()) if ll[2] is not None else 5.0)
    else: E = C0 + va; H1 = max(3.0, 2.4 * tam[2], min(40.0, 1.25 * float(max(tam[:2])) / asp))
    H1 = float(q.get("alto") or H1); foco = float(q.get("focal") or 28); an, al = 18 / foco * min(1.0, asp), 18 / foco * min(1.0, 1 / asp); th0, el0 = q.get("desde") or ((-64, 27) if asp < 1 else (-38, 20)); th1 = float(q["lado"]) if q.get("lado") is not None else -26.0; D1 = H1 / 2 / al
    def desde(th, el): e = np.radians(el); return np.array([*(_hacia(th) * np.cos(e)), np.sin(e)])
    u0 = desde(th0, el0); D0 = max(20.0, 1.6 * D1); F = -u0; r = np.cross(F, (0, 0, 1.0)); r /= np.linalg.norm(r); U = np.cross(r, F)
    for _ in range(200):      # hasta que quepa entero, con aire alrededor y por encima de los subtítulos
        v = esq - (C0 + u0 * D0); z = v @ F
        if z.min() > 1 and np.abs(v @ r / z).max() < 0.80 * an and (v @ U / z).max() < 0.78 * al and (v @ U / z).min() > -0.50 * al: break
        D0 *= 1.03
    x = T / max(T[-1], 1e-6); x = 0.6 * x + 0.4 * suave(0, 1, x); D = 0.45 * (D0 + (D1 - D0) * x) + 0.55 * D0 * (D1 / D0) ** x; k = np.clip((D - D1) / max(D0 - D1, 1e-6), 0, 1)[:, None] ** 1.4      # siempre acercándose, sin pararse ni dar un tirón
    def tapa(c, p):
        si, h, *_ = esc.ray_cast(dg, Vector(p), (Vector(c) - Vector(p)).normalized(), distance=float(np.linalg.norm(c - p))); h = np.array(h); return si and np.linalg.norm(h - c) > 1.5 and (bool(ll[0]) or not (np.all(h > lo - 0.6) and np.all(h < hi + 0.6)))
    for mas in (0, 8, 16, 26):
        el1 = float(q.get("altura", 9)) + mas; CP = []
        for j in range(N): c = E[j] + (C0 + va[j] - E[j]) * k[j]; CP.append((c, c + D[j] * desde(th0 + (th1 - th0) * suave(0, 1, x[j]), el0 + (el1 - el0) * suave(0, 1, x[j]))))
        feo = []
        for j in range(N // 3, N, max(1, N // 12)):
            esc.frame_set(f0 + j); dg = bpy.context.evaluated_depsgraph_get()
            if tapa(E[j], CP[j][1]): feo.append(j)      # lo que tiene que verse es a quien va, no el punto del tren al que mira de camino
        if not feo: break
    if mas: notas.append(f"plano {n}: el dron llega {mas}° más alto porque algo tapaba" + (", y aún tapa: prueba con otro «lado»" if feo else ""))
    v = np.linalg.norm(np.diff([p - w for (_, p), w in zip(CP, va)], axis=0), axis=1).max() * FPS if N > 1 else 0
    if v > 45 + 0.35 * float(tam.max()): notas.append(f"plano {n}: el dron va a {v:.0f} m por segundo, demasiado para seguirlo con la vista: dale más tiempo, o que llegue menos cerca (más «alto»)")
    return CP, foco, H1


def planos(esc, col, lista, gente, total, quita=(), ancla=None, ras=None):
    """Una cámara por plano, con sus claves, y un marcador en cada corte. Devuelve (lo que se ha hecho, plano a plano; lo que conviene saber). `quita`: objetos que
    no cuentan como obstáculo. `ancla`: {nombre: objeto}, las cosas a las que se puede apuntar. `ras(x, y)`: lo más bajo que puede ir ahí una cámara, sin meterse en el agua ni en la ladera."""
    w, h = esc.render.resolution_x, esc.render.resolution_y; asp = w / h; notas, hechos, cortes = [], [], []; pl = []
    for q in lista:
        q = {"plano": q} if isinstance(q, str) else dict(q); [notas.append(f"plano {len(pl) + 1}: no sé qué es «{k}»") for k in q.keys() - CLAVES]; q["f"] = 1 + int(round(float(q.get("de") or 0) * FPS)); pl.append(q)
    pl.sort(key=lambda q: q["f"]); pl = [q for i, q in enumerate(pl) if (i + 1 == len(pl) or pl[i + 1]["f"] > q["f"]) and q["f"] <= total]
    if not pl: return [], ["sin planos"]
    pl[0]["f"] = 1
    ninos = _menores(gente); atras = lambda mira, t: abs((mira - t + 180) % 360 - 180)      # cuánto se ve por detrás a quien mira hacia ahí, con la cámara en `t`: 0, de frente
    with _a_solas(gente, quita):
        R = pistas(esc, gente, total)
        for i, q in enumerate(pl):
            n = i + 1; f0, f1 = q["f"], pl[i + 1]["f"] - 1 if i + 1 < len(pl) else total; N = f1 - f0 + 1; T = np.arange(N) / FPS; s = slice(f0 - 1, f1); nom = V.limpio(q.get("plano") or ""); nom = IGUAL.get(nom, nom)
            _esta(f0)
            if nom in AEREA and not _va(q, ancla): notas.append(f"plano {n}: una toma aérea pide a qué vuela (lo que devuelve ob.marcha, o un objeto); sale un plano general"); nom = "gran_general"; q = {**q, "plano": nom}
            if nom in AEREA:
                CP, foco, H = _aerea(esc, q, gente, R, s, f0, T, asp, ancla, notas, n); o = _graba(col, f"Plano_{n:02d}_aerea", CP, foco, f0); o.data.clip_start, o.data.clip_end = 0.1, 12000; cortes.append((f0, o)); hechos.append({"n": n, "de": f0, "a": f1, "plano": "aerea", "quien": [], "lado": 0, "alto": round(H, 2), "cerca": False}); continue
            ids, punto, tam = _a_quien(q, gente, ancla or {}, notas, n)
            chicos = [k for k in ids if k in ninos]
            if chicos and (nom == "detalle" or float(q.get("apunta", 1.0)) < 0.8): q = {k: v for k, v in q.items() if k not in ("apunta", "alto", "desplaza", "sube")}; nom = "entero" if len(ids) < 2 else "conjunto"; notas.append(f"plano {n}: a {' y '.join(chicos)}, que es menor, se le saca de cuerpo entero")
            if nom not in ENCUADRE: nom and notas.append(f"plano {n}: no hay un encuadre «{q['plano']}»; hay: {', '.join(ENCUADRE)}"); nom = "conjunto" if len(ids) > 1 else "medio" if ids else "entero"
            H, yo, foco, dia, sube = ENCUADRE[nom]; foco = float(q.get("focal") or foco); dia = float(q.get("diafragma") or dia); sube = float(q.get("altura", sube)); cerca = nom in ("detalle", "primer", "medio", "americano")
            # dónde están los que salen, y si se mueven
            if ids: ojos = np.stack([R[k][s, 0] for k in ids]); E, talla = _centro(R, ids, ojos, s, nom in ENTEROS); H *= float(np.mean([gente[k].alto for k in ids])) / 1.7 if len(ids) == 1 else 1.0
            else: talla = {}; E = np.array([punto(f0 / FPS + t) for t in T], float) if callable(punto) else np.tile(punto, (N, 1)); ojos = E[None]; yo = 0.44; H = max(tam[2], np.hypot(*tam[:2]) / asp, 0.12) * {"detalle": 1.15, "primer": 1.4, "medio": 1.8, "americano": 2.2, "entero": 2.6}.get(nom, 4.0) if tam is not None and q.get("plano") else max(1.8 * (max(tam[2], np.hypot(*tam[:2]) / asp) if tam is not None else 0.6), 0.3) if tam is not None else H
            H = float(q.get("alto") or H); anda = min(float(np.linalg.norm(np.ptp(y[:, :2], axis=0))) for y in ojos) > 0.22 or float(np.ptp(E[:, 2])) > 0.35; sigue = bool(q.get("sigue", anda)); C0 = alisa(E, 8) if sigue and N > 3 else np.tile(E.mean(0), (N, 1)); em = float(q.get("empuje", EMPUJE)); em = min(em, 0.35 / max(T[-1], 0.5)) if em > 0 else em
            if len(ids) == 1 and nom in ENTEROS and em > 0 and "apunta" not in q: t_ = 0.93 * talla[ids[0]]; em = min(em, max(0.0, float(np.log(H * (0.97 - max(yo, min(0.60, PIES - t_ / H))) / t_))) / max(T[-1], 0.5))      # por mucho que se acerque, de cuerpo entero es con los pies
            # desde dónde: por el hombro de alguien, lo que diga `lado`, o de tres cuartos a donde mire. A quien se aleja, de lado: por detrás no se le ve la cara ni lo que hace
            tras = next((k for k in gente if V.limpio(k) == V.limpio(str(getattr(getattr(q.get("tras"), "P", None), "id", q.get("tras"))))), None) if q.get("tras") else None
            if q.get("tras") and (not tras or tras in ids): notas.append(f"plano {n}: no puede ir por el hombro de «{q['tras']}»"); tras = None
            rum = _grados(np.stack([R[k][s, 5, :2].mean(0) for k in ids]).sum(0)) if ids else 0.0; manda = q.get("lado") is not None; hacia = {k: _grados(R[k][s, 5, :2].mean(0)) for k in chicos}; suyo = CO.lado_de(rum); suyo = float(np.copysign(DE_UN_NINO[0] - 5, suyo)) if chicos and abs(rum) > 125 else suyo
            de_espaldas = lambda t: H < DE_UN_NINO[1] and any(atras(h, t) > DE_UN_NINO[0] for h in hacia.values())
            if manda and de_espaldas(float(q["lado"])):
                era = q["lado"]; bien = next((t for d in range(5, 61, 5) for t in (float(era) + d, float(era) - d) if not any(atras(h, t) > DE_UN_NINO[0] - 5 for h in hacia.values())), None); manda = bien is not None; q = {**q, "lado": bien} if manda else q      # lo más cerca de donde se pide
                notas.append(f"plano {n}: con «lado»: {era} se ve por detrás a {' y '.join(chicos)}; se mira desde donde se le vea la cara")
            if manda: th = float(q["lado"])
            elif len(ids) == 1: th = suyo
            else: th = _de_lado(R, ids, s); th = suyo if de_espaldas(th) else th
            alza = lambda p: max(0.0, float(ras(p[0], p[1])) - p[2]) if ras else 0.0; asoma = lambda c: c + [0, 0, max(0.0, alza(c) - 0.12)]      # unos pies dentro del agua se miran desde donde salen de ella
            def donde(th, al, j, k=1.0, alzada=True):
                """El centro del cuadro y la cámara en el fotograma `j` del plano. `k`: qué parte de la distancia se queda."""      # H (lo que se ve de alto) y corre (hacia un lado): los pone `cabe`
                a, u = th + float(q.get("gira", 0)) * suave(0, 1, (T[j] / max(T[-1], 1e-6))), float(np.exp(-em * T[j])); d = np.array([*_hacia(a), 0.0]); r = np.array([np.cos(np.radians(a)), np.sin(np.radians(a)), 0.0]); HH = H * u; W = HH * asp; c = C0[j] + r * corre
                if "apunta" in q and ids: pie = np.mean([R[x][f0 - 1 + j, 7, 2] for x in ids]); c[2] = pie + float(q["apunta"]) * float(np.mean([gente[x].alto for x in ids]))
                else: c[2] -= (0.5 - yo) * HH
                if len(ids) == 1 and not tras: c += r * (0.075 * W * np.sin(np.radians(rum - a)))      # aire delante de la cara
                x, y = q.get("desplaza") or (0, 0); c -= r * x * W; c[2] -= y * HH; b = np.radians(al); D = HH * foco / 36 * max(1.0, asp) * k; p = c + D * (d * np.cos(b) + np.array([0, 0, np.sin(b)])); p[2] += float(q.get("sube", 0)) * suave(0, 1, T[j] / max(T[-1], 1e-6)); p[2] += alza(p) * alzada; return c, p
            H0, yo0, corre, mira = H, yo, 0.0, sorted({0, N // 3, 2 * N // 3, N - 1})
            def ojos_a(H): return max(yo0, min(0.60, PIES - 0.93 * float(np.mean([talla[k] for k in ids])) / H)) if ids and not tras and "apunta" not in q else yo0
            def cabe(t, al):
                """Con varios en el cuadro, cuánto se corre y se abre para que quepan todos con sus brazos (y los pies, si el plano es de cuerpo entero), durante todo el plano:
                quien está más cerca de la cámara ocupa más, y no puede quedarse cortado por el borde."""
                nonlocal H, yo, corre
                H, corre = H0, 0.0; yo = ojos_a(H)
                if len(ids) < 2 or tras or "alto" in q: return
                an, alto_ = 18 / foco * min(1.0, asp), 18 / foco * min(1.0, 1 / asp)
                for _ in range(60):
                    X, Y = [], []
                    for j in mira:
                        c, p = donde(t, al, j); F = (c - p) / np.linalg.norm(c - p); r = np.cross(F, (0, 0, 1.0)); r /= np.linalg.norm(r); U = np.cross(r, F)
                        for i, k in enumerate(ids): v = ojos[i, j] - p; z = max(float(v @ F), 0.2); X += [(float(v @ r) + e * BRAZOS / 2) / z for e in (-1, 1)]; cuerpo = R[k][f0 - 1 + j]; X += [float((cuerpo[6] - p) @ r) / z]; pie = cuerpo[7]; Y += [float((pie + (0, 0, talla[k]) - p) @ U) / z, float((pie - p) @ U) / z]
                    ancho, medio = (max(X) - min(X)) / 2, (max(X) + min(X)) / 2; corre += medio * H * foco / 36 * max(1.0, asp); falta = ancho / an
                    if nom in ("conjunto", "entero"): falta = max(falta, -min(Y) / alto_ / 0.96, max(Y) / alto_ / 0.96)
                    if falta > 1.0: H *= min(1.25, max(1.01, falta)); yo = ojos_a(H)
                    elif abs(medio) < 0.004: break
            if tras:
                k_ = tras; o = R[k_][s, 0].mean(0); e = E.mean(0); u = (o - e)[:2]; L = np.linalg.norm(u); u = u / max(L, 1e-6); la = np.array([-u[1], u[0]]); la = la if la[1] < 0 else -la; p = np.array([*(o[:2] + u * 0.72 + la * 0.33), e[2] + 0.05]); th = _grados(p[:2] - e[:2]); foco = float(q.get("focal") or np.clip(36 * np.linalg.norm(p - e) / H / max(1.0, asp), 24, 110)); H = H0 = 36 * np.linalg.norm(p - e) / foco / max(1.0, asp); sube = 1.5; q.setdefault("desplaza", [0.05 * float(np.sign(la @ [np.cos(np.radians(th)), np.sin(np.radians(th))])), 0]); manda = True
            con = [q["con"]] if isinstance(q.get("con"), str) else q.get("con") or (); con = {V.limpio(str(k)) for k in con}; otros = [k for k in gente if k not in ids and k != tras and V.limpio(k) not in con]; esc.frame_set(f0); dg = bpy.context.evaluated_depsgraph_get(); mejor = None
            sale = (len(ids) == 1 or bool(chicos)) and not tras and not manda and abs(rum) > 125; lados = (0,) if manda else (*APARTA, *(a - 2 * th for a in APARTA)) if sale else APARTA
            ve = [(a, x) for a in (sube, sube + 14, sube + 28) for x in lados if manda or abs(th + x) <= (112 if sale else 84) and not (sale and x and atras(rum, th + x) > ESPALDA)] or [(sube, 0)]
            for al, x in [q_ for q_ in ve if not de_espaldas(th + q_[1])] or ve:
                t = th + x; cabe(t, al); v, feo, tapa = 1.0, 0.0, ""
                for j in mira:
                    c, p = donde(t, al, j); l = _pasa(esc, dg, asoma(c), p)
                    for o in otros:
                        if any(_estorba(p, y[j], R[o][f0 - 1 + j, 0], 0.10) for y in ojos): l, tapa = min(l, 0.30), o
                        elif cerca and _cortado(p, c, H * asp, R[o][f0 - 1 + j, 0]): feo = 0.05
                    if len(ids) > 1 and not manda: r = np.array([np.cos(np.radians(t)), np.sin(np.radians(t))]); z = np.sort(ojos[:, j, :2] @ r); l = min(l, 0.5) if len(z) > 1 and np.diff(z).min() < 0.26 else l
                    if len(ids) > 1 and chicos and any(_estorba(p, ojos[ids.index(a), j], ojos[b, j]) for a in chicos for b in range(len(ids)) if ids[b] != a): l = min(l, 0.3)      # de lado, el menor va delante: detrás de un mayor no se le ve
                    v = min(v, l)
                nota = v - 0.002 * (min(abs(x), abs(x + 2 * th) + 10) if sale else abs(x)) - 0.004 * (al - sube) - feo      # de lado, tan bien se está a un lado como al otro
                if mejor is None or nota > mejor[0] + 0.02: mejor = (nota, v, t, al, tapa)
                if v >= 0.97 and (not feo or abs(x) >= 28): break
            _, v, th2, al, tapa = mejor; cabe(th2, al)
            if tapa: notas.append(f"plano {n}: «{tapa}» se pone delante de {' y '.join(ids) or 'lo que se encuadra'}")
            if tras and (x := [j for j in mira if any(_espalda(donde(th2, al, j)[1], y[j], R[tras][f0 - 1 + j, 0], R[tras][f0 - 1 + j, 4]) for y in ojos)]):
                notas.append(f"plano {n}: «{tras}», de espaldas, tapa la cara de {' y '.join(ids)} {'todo el plano' if len(x) == len(mira) else 'al empezar' if x[0] == 0 else 'al acabar' if x[-1] == N - 1 else 'a mitad del plano'}. Que esté ya en su sitio en ese momento, o quítale el «tras»")
            if th2 != th or al != sube: notas.append(f"plano {n}: la cámara se aparta {abs(th2 - th):.0f}° y sube {al - sube:.0f}° porque algo tapaba")
            k = 1.0 if v >= 0.97 or tapa else max(v, 0.35)
            if k < 1: notas.append(f"plano {n}: se acerca hasta el {k:.0%} de su distancia para no atravesar nada; el encuadre se mantiene")
            # las claves: dónde, hacia dónde y con qué lente
            CP = [donde(th2, al, j, k, False) for j in range(N)]; sube_ = np.array([alza(p) for _, p in CP])
            if sube_.max() > 0: sube_ = alisa(np.array([[sube_[max(0, j - 12):j + 13].max()] for j in range(N)]), 5)[:, 0]; [p.__setitem__(2, p[2] + z) for (_, p), z in zip(CP, sube_)]      # sin escalones: el suelo va a cuadros
            o = _graba(col, f"Plano_{n:02d}_{nom}", CP, max(14.0, foco * k), f0); c = o.data
            en = q.get("enfoca"); en = getattr(getattr(en, "P", None), "id", en); fo = next((k for k in gente if en and V.limpio(k) == V.limpio(str(en))), None) or (ids[0] if ids and not en else None); ob = (ancla or {}).get(str(en)) or bpy.data.objects.get(str(en)) if en and not fo else None; c.dof.use_dof = True; c.dof.aperture_fstop = dia
            if fo and not en and float(q.get("apunta", 1.0)) < 0.6: L = [float(np.linalg.norm(a - b)) for a, b in CP]; ac = o.animation_data.action; c.dof.focus_distance = L[0]; [(setattr(c.dof, "focus_distance", L[j]), c.dof.keyframe_insert("focus_distance", frame=f0 + j)) for j in sorted({0, N // 2, N - 1})]      # a lo que se mira: las manos, los pies
            elif fo: c.dof.focus_object = gente[fo].rig; c.dof.focus_subtarget = CABEZA
            elif ob: c.dof.focus_object = ob
            else: c.dof.focus_distance = float(np.linalg.norm(CP[0][0] - CP[0][1]))
            cortes.append((f0, o)); hechos.append({"n": n, "de": f0, "a": f1, "plano": nom, "quien": ids, "lado": round(th2), "alto": round(H, 2), "cerca": cerca, **({"tras": tras} if tras else {})})
        for o in bpy.data.objects:
            if "solo" in o: o.hide_viewport = False
        _rellena(esc, col, gente, R, pl, hechos, [o for _, o in cortes], quita)
    [esc.timeline_markers.remove(m) for m in list(esc.timeline_markers) if m.camera]
    for f, o in cortes: m = esc.timeline_markers.new(o.name, frame=f); m.camera = o
    esc.camera = cortes[0][1]; esc["planos"] = json.dumps(hechos); return hechos, notas


# ---- la luz de las caras
@contextmanager
def _fotometro(esc, gente, quita):
    """Pinta lo justo para medir luz: sin la gente, muy pequeño y con el procesador. Da una función: (cámara, fotograma, ancho, alto) -> rojo, verde y azul de media, tal como están en la escena."""
    r, c = esc.render, esc.cycles; fuera = {o: o.hide_render for o in {*_cuerpos(gente), *quita}}; era = [(x, k, getattr(x, k)) for x, ks in ((r, ("resolution_x", "resolution_y", "resolution_percentage", "filepath", "use_motion_blur", "use_persistent_data", "engine", "use_simplify", "simplify_subdivision_render")), (r.image_settings, ("file_format", "color_mode", "color_depth")), (c, ("samples", "use_denoising", "use_adaptive_sampling", "max_bounces", "device"))) for k in ks]; cam = esc.camera
    with tempfile.TemporaryDirectory() as d:
        try:
            for o in fuera: o.hide_render = True
            r.engine, r.use_motion_blur, r.use_persistent_data, r.resolution_percentage, r.use_simplify, r.simplify_subdivision_render, r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth, r.filepath, c.samples, c.use_denoising, c.use_adaptive_sampling, c.max_bounces, c.device = "CYCLES", False, True, 100, True, 0, "OPEN_EXR", "RGB", "16", d + "/luz.exr", 48, False, False, 3, "CPU"
            def mide(camara, f, w, h):
                esc.camera, r.resolution_x, r.resolution_y = camara, w, h; esc.frame_set(f); bpy.ops.render.render(write_still=True); im = bpy.data.images.load(d + "/luz.exr"); x = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(x); bpy.data.images.remove(im); return np.clip(x.reshape(-1, 4)[:, :3], 0, 1.0).mean(0)
            yield mide
        finally:
            for o, v in fuera.items(): o.hide_render = v
            for x, k, v in era: setattr(x, k, v)      # en su orden: los bits de color dependen del formato
            esc.camera = cam


def tramos_de_luz(da, cara, de, salto=4, corto=10, trozo=3.0):
    """Los trozos de un plano en que a una cara le da el sol o no, [(desde, hasta)…]: quien anda entra y sale de la sombra, y no pide la misma luz en un sitio que en otro (30-12-2026: al llegar a la acera se quedaba casi negra).
    `da`: la parte del sol que le llega, de 0 a 1, un fotograma de cada `salto`; None si no hay sol: entonces, un trozo por cada `trozo` metros que anda, que va de farola en farola. `cara`: por dónde va, en cada fotograma."""
    N = len(cara); a = de + N - 1
    if da is None: n = int(np.clip(np.linalg.norm(np.diff(cara, axis=0), axis=1).sum() // trozo, 1, 4)); c = [round(q) for q in np.linspace(0, N, n + 1)]; return [(de + x, de + y - 1) for x, y in zip(c, c[1:])]
    al = alisa(np.asarray(da, float)[:, None], 1.5)[:, 0] > 0.5; c = [0, *(int(i) for i in np.flatnonzero(np.diff(al)) + 1), len(al)]
    while len(c) > 2 and (largo := np.diff(c) * salto).min() < corto: i = int(largo.argmin()); c.pop(i if i else 1)      # un claro entre dos ramas no es un tramo
    while len(c) > 5: i = int(np.diff(c).argmin()); c.pop(i if i else 1)
    return [(de + x * salto, a if y == len(al) else de + y * salto - 1) for x, y in zip(c, c[1:])]


def al_sol(esc, cara, salto=4):
    """La parte del sol que le llega a una cara por donde va, un fotograma de cada `salto`; None si no hay sol. Sin contar a la gente, que está escondida."""
    sol = next((o for o in esc.objects if o.type == "LIGHT" and o.data.type == "SUN" and not o.hide_render and o.data.energy > 0.3), None)
    if not sol: return None
    d = (sol.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized(); dg = bpy.context.evaluated_depsgraph_get(); de = [Vector(q) for q in ((0.05, 0, 0.04), (-0.05, 0, 0.04), (0, 0.05, -0.05), (0, -0.05, -0.05))]; return [np.mean([not esc.ray_cast(dg, Vector(p) + x + d * 0.14, d, distance=400.0)[0] for x in de]) for p in cara[::salto]]


def _rellena(esc, col, gente, R, pl, hechos, camaras, quita):
    """A cada cara de cerca que queda a la sombra, su luz: suave, del color de la que ya le llega, al lado de la cámara y solo para esa persona. Si a mitad del plano pasa del sol a la sombra, sube según entra. En los demás planos está apagada."""
    pide = [(i, k) for i, h in enumerate(hechos) for k in h["quien"] if h["alto"] < 3.4 and k in gente and float(pl[i].get("relleno", 1)) > 0]
    if not pide or not bpy.context.preferences.addons.get("cycles"): return
    bola = bpy.data.objects.new("Bola gris", bpy.data.meshes.new("Bola gris")); import bmesh; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=0.10); [setattr(x, "smooth", True) for x in bm.faces]; bm.to_mesh(bola.data); bm.free(); gris = bpy.data.materials.new("Bola gris"); gris.use_nodes = True; b = gris.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.5, 0.5, 0.5, 1); b.inputs["Roughness"].default_value = 1.0; b.inputs["Specular IOR Level"].default_value = 0.0; bola.data.materials.append(gris); col.objects.link(bola); cam = bpy.data.objects.new("Fotometro", bpy.data.cameras.new("Fotometro")); cam.data.type = "ORTHO"; cam.data.ortho_scale = 0.12; cam.data.clip_start = 0.01; col.objects.link(cam); LUMA = np.array([0.2126, 0.7152, 0.0722])
    try:
        tramos = {(i, k): tramos_de_luz(al_sol(esc, q), q, hechos[i]["de"]) for i, k in pide for q in [R[k][hechos[i]["de"] - 1:hechos[i]["a"], 0]]}
        with _fotometro(esc, gente, quita) as mide:
            mira = {}
            for (i, k), (de, a) in ((x, t) for x, ts in tramos.items() for t in ts):
                f = (de + a) // 2; esc.frame_set(f); p = np.array(camaras[i].evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation); cara = R[k][f - 1, 0] - [0, 0, 0.03]; u = p - cara; u /= np.linalg.norm(u); bola.location = cara; cam.location = cara + u * 0.5; cam.rotation_euler = Vector(-u).to_track_quat("-Z", "Y").to_euler(); luz = mide(cam, f, 12, 12); mira.setdefault((i, k), []).append((f, cara, u, luz, float(luz @ LUMA), 0.12 * max([o.data.energy for o in esc.objects if o.type == "LIGHT" and o.data.type == "SUN"], default=0.0)))
            for (i, k), van in mira.items():
                f, cara, u, luz, hay, sol = min(van, key=lambda q: q[4]); h = hechos[i]; meta = float(np.clip(LUZ[2] * max(sol, *(q[4] for v in mira.values() for q in v)), *LUZ[:2])) * float(pl[i].get("relleno", 1)); h.setdefault("luz", {})[k] = [round(hay, 3), round(max(hay, meta), 3)]
                if hay > 0.85 * meta: continue
                esc.frame_set(f)
                # al lado de la cámara, hacia donde mira, y al otro lado de quien quede en primer término; más cerca si algo se interpone
                az = _grados(u[:2]); lado = np.sign((_grados(R[k][f - 1, 4, :2]) - az + 180) % 360 - 180) or 1.0; lado = -np.sign((_grados((R[h["tras"]][f - 1, 0] - cara)[:2]) - az + 180) % 360 - 180) or lado if h.get("tras") else lado; e = np.radians(np.degrees(np.arcsin(u[2])) + 20); v = np.array([*(_hacia(az + 30 * lado) * np.cos(e)), np.sin(e)]); bola.hide_viewport = True; dg = bpy.context.evaluated_depsgraph_get(); si, x, *_ = esc.ray_cast(dg, Vector(cara + v * 0.12), Vector(v), distance=1.7); bola.hide_viewport = False; d = float(np.clip((Vector(cara) - x).length - 0.15, 0.6, 1.7)) if si else 1.7
                pone = lambda hay: (meta - hay) / 0.085 * np.pi * d * d * (hay <= 0.85 * meta); w = pone(hay); W = alisa(np.concatenate([np.full(y - x + 1, pone(q[4])) for (x, y), q in zip(tramos[i, k], van)])[:, None], 4)[:, 0]; l = bpy.data.lights.new(f"Relleno_{h['n']:02d}_{k}", "AREA"); l.shape, l.size, l.energy = "DISK", 0.55 * d, w; l.color = np.clip((luz / max(hay, 1e-5)) ** 0.6, 0.2, 2.0) if hay > 1e-4 else (1, 1, 1); o = objeto(l.name, l, col); o.rotation_euler = Vector(-v).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False
                s = slice(h["de"] - 1, h["a"]); P = alisa(R[k][s, 0], 6) + v * d; ac = bpy.data.actions.new("luz · " + l.name); ra, bo = canal(ac, o); [curva(bo, "location", x, P[:, x], desde=h["de"]) for x in range(3)]; ad = o.animation_data_create(); ad.action = ac; ad.action_slot = ra; o.location = P[0]
                varia = [j for j in range(1, len(W)) if j % 2 == 0 and abs(W[j] - W[j - 1]) > 1e-3 * w or j == len(W) - 1] if np.ptp(W) > 0.02 * w else []
                for t, y in ((1, 0.0), (h["de"], float(W[0])), *((h["de"] + j, float(W[j])) for j in varia), (h["a"] + 1, 0.0)): l.energy = y; l.keyframe_insert("energy", frame=t)
                for c in curvas(l): [setattr(q, "interpolation", "LINEAR" if varia and h["de"] <= q.co.x < h["a"] else "CONSTANT") for q in c.keyframe_points]
                suyo = bpy.data.collections.get("Luz de " + k) or bpy.data.collections.new("Luz de " + k); [suyo.objects.link(q) for q in _cuerpos({k: gente[k]}) if q.name not in suyo.objects]; o.light_linking.receiver_collection = suyo; h["relleno"] = {**h.get("relleno", {}), k: round(w, 1)}
    finally:
        for o in (bola, cam): x = o.data; bpy.data.objects.remove(o); (bpy.data.meshes if isinstance(x, bpy.types.Mesh) else bpy.data.cameras).remove(x)
        bpy.data.materials.remove(gris)


def por_turnos(turnos, gente, total):
    """Los planos de quien no los pide: se abre con todos, y luego se corta a quien habla, cada vez que cambia. `turnos`: [(segundo, quién)…]."""
    if len(gente) < 2 or not turnos: return [{"de": 0, "plano": "medio" if len(gente) == 1 else "conjunto"}]
    r, cerca = [], ("medio", "primer")
    for i, (t, k) in enumerate(turnos):
        if k in gente and t < total / FPS - 0.5 and (not r or t - r[-1]["de"] >= 0.8): r.append({"de": max(0.0, t - 0.10), "plano": cerca[i % 2], "a": k})
    if not r or r[0]["de"] > 0.9: r.insert(0, {"de": 0, "plano": "conjunto"})
    r[0] = {"de": 0, "plano": "conjunto", "a": list(gente)} if len(r) > 1 or r[0]["plano"] == "conjunto" else {**r[0], "de": 0}; return r


# ---- lo que se ve de cada cara
def gente_de(esc): return {k: SimpleNamespace(rig=bpy.data.objects[n], alto=bpy.data.objects[n]["alto"] * bpy.data.objects[n].scale[0]) for k, n in json.loads(esc.get("personajes", "{}")).items() if n in bpy.data.objects}


def escribe(esc, abre, ruta, **mas):
    """`bocas.json`: los cortes, qué palabras de la voz dice cada uno y lo que hace cada boca, para comprobarlo fuera de Blender sin volver a abrir la escena."""
    r = esc.render; mas["dice"] = {k: [w["i"] for w in d["palabras"] if "i" in w] for k, d in json.loads(esc.get("dichos", "{}")).items()}; Path(ruta).write_text(json.dumps({"fps": FPS, "ancho": r.resolution_x, "alto": r.resolution_y, "planos": json.loads(esc.get("planos", "[]")), **mas, "fotogramas": bocas(esc, gente_de(esc), abre)}, ensure_ascii=False), encoding="utf-8", newline="\n")


def bocas(esc, gente, abre):
    """Por fotograma, qué hace y dónde queda la boca de cada uno: [[{actor, plano, abre, giro, alto, en, dentro, oculto}…]…], con la misma forma que da el motor de dibujos
    (motor/herramientas/labios.mjs). `abre`: {quién: lo abierta que está, por fotograma, de 0 a 1}. `giro`: grados entre la cara y la cámara."""
    w, h, N = esc.render.resolution_x, esc.render.resolution_y, esc.frame_end; asp = w / h; cortes = sorted((m.frame, m.camera) for m in esc.timeline_markers if m.camera) or [(1, esc.camera)]; r = []
    with _a_solas(gente):
        R = pistas(esc, gente, N)
        for f in range(1, N + 1):
            n, cam = next((i + 1, c) for i, (g, c) in reversed(list(enumerate(cortes))) if g <= f or not i); esc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); M = cam.matrix_world.inverted(); p0 = cam.matrix_world.translation; k = cam.data.lens / 36 * h * (1.0 if asp <= 1 else asp); l = []
            ve = lambda p: (w / 2 + k * q.x / -q.z, h / 2 - k * q.y / -q.z) if (q := M @ Vector(p)).z < -0.02 else None      # noqa: B023
            for a in gente:
                ojos, boca, alto, baja, cara, _ = R[a][f - 1]; b, c, d = ve(boca), ve(alto), ve(baja); u = Vector(p0 - Vector(boca)).normalized(); tapa = False
                if b: L = (Vector(boca) - p0).length; si, x, *_ = esc.ray_cast(dg, p0, -u, distance=max(0.01, L - 0.12)); tapa = bool(si) or any(_espalda(np.array(p0), np.array(boca), R[o][f - 1, 0], R[o][f - 1, 4]) for o in gente if o != a)      # por alturas: en un plano por encima del hombro la cara se ve entera
                l.append({"actor": a, "plano": n, "abre": round(float(abre[a][f - 1]) if a in abre else 0.0, 3), "giro": round(float(np.degrees(np.arccos(np.clip(u.dot(Vector(cara)), -1, 1))))), "alto": round(abs(d[1] - c[1]) if c and d else 0),
                          "en": [round(b[0]), round(b[1])] if b else [0, 0], "dentro": bool(b and 0 <= b[0] < w and 0 <= b[1] < h), "oculto": tapa})
            r.append(l)
    return r
