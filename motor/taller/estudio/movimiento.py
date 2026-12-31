"""Cómo se mueve un cuerpo a partir de órdenes: «camina hasta aquí», «corre», «espera», «gira», «salta», «siéntate»… con un ánimo.

No hay una animación por acción. Un plan dice dónde está el cuerpo en cada fotograma; de ahí salen las pisadas (cada una se clava en un
sitio del suelo y no se mueve hasta que el pie se levanta) y de las pisadas, el resto: la cadera sube, baja y se ladea, los hombros van al
revés, los brazos llevan el compás. Andar, correr, arrancar, frenar y girar son las mismas reglas a otra velocidad, y por eso se pasa de
una cosa a otra sin costuras. Todo es numpy hasta `escribe`, que lo deja en los mandos de Rigify como claves normales.

Hacia dónde se va y hacia dónde se mira son cosas distintas. De la diferencia salen tres pesos que siempre suman 1: adelante, de lado y
atrás. Cada pisada y cada balanceo se hacen con esa mezcla. Se mezclan las reglas y no las poses, así que el pie apoyado sigue clavado.

    ordenes = [("camina", {"a": (0, -3)}), ("espera", {"seg": 1.5}), ("lado", {"hacia": "izquierda", "metros": 2}), ("corre", {"metros": 8, "animo": "alegre"})]

Cómo actúa («nerviosa», «confiada», o las dos a medias) son ajustes de esas reglas. Los de las piernas entran antes de pisar; los del tronco,
la cabeza y los brazos salen aparte (`por_capas`), y van al .blend en una pista NLA por estilo, que se suma a la de locomoción.

La persona mira a -y; su izquierda es +x. Metros, segundos y grados."""
import re
import unicodedata
import zlib

import numpy as np

import conversa as CV

FPS = 30
# verbo: metros por segundo (para 1,7 m)
VELOCIDAD = {"pasea": 0.95, "camina": 1.25, "deprisa": 1.70, "trota": 2.6, "corre": 3.8, "esprinta": 5.2, "retrocede": 0.85, "lado_izquierda": 0.55, "lado_derecha": 0.55, "cruza_izquierda": 1.0, "cruza_derecha": 1.0}
RUMBO = {"retrocede": 180, "lado_izquierda": 90, "lado_derecha": -90, "cruza_izquierda": 90, "cruza_derecha": -90}      # los que no van hacia donde miran: a cuántos grados. `lado`: abre y junta; `cruza`: un pie pasa por delante y luego por detrás
QUIETO = {"espera": 1.5, "gira": 0.0, "salta": 0.0, "agacha": 2.0, "sienta": 3.0, "dirige": 3.0}      # verbo: segundos si no se dice
VERBOS = {"andar": "camina", "caminar": "camina", "caminando": "camina", "andando": "camina", "trotando": "trota", "paseando": "pasea", "saltando": "salta", "huyendo": "esprinta", "anda": "camina", "pasear": "pasea", "ir": "camina", "va": "camina", "correr": "corre", "corriendo": "corre", "huir": "esprinta", "huye": "esprinta", "esprintar": "esprinta", "trotar": "trota", "trote": "trota", "de_prisa": "deprisa", "apurar": "deprisa",
          "parar": "espera", "para": "espera", "esperar": "espera", "quieto": "espera", "quieta": "espera", "girar": "gira", "saltar": "salta", "brincar": "salta", "agacharse": "agacha", "agachar": "agacha", "cuclillas": "agacha", "sentarse": "sienta", "sentar": "sienta", "sentado": "sienta", "sentada": "sienta",
          "retroceder": "retrocede", "retrocediendo": "retrocede", "atras": "retrocede", "atrás": "retrocede", "hacia_atras": "retrocede", "lado": "lado_derecha", "lateral": "lado_derecha", "strafe": "lado_derecha", "cruza": "cruza_derecha", "grapevine": "cruza_derecha", "dirigir": "dirige", "vector": "dirige"}
# cómo actúa. De las piernas: rapidez, largo del paso, rebote, cadera, cuánto se agacha, lo irregular del compás y `huye`, lo que aprieta de más si corre. Del resto (ARRIBA): lo que mecen los
# brazos, pecho hacia delante, cabeza hacia abajo, hombros arriba, codo doblado, brazo abierto, puño, vistazos a los lados, temblor y mirar atrás
_DE_SERIE = dict(vel=1.0, paso=1.0, rebote=1.0, cadera=1.0, baja=0.0, irregular=0.0, huye=0.0, brazos=1.0, pecho=0.0, cabeza=0.0, hombros=0.0, codo=0.0, abre=0.0, puno=1.0, vistazos=0.0, tiembla=0.0, atras=0.0)
ARRIBA = ("brazos", "pecho", "cabeza", "hombros", "codo", "abre", "puno", "vistazos", "tiembla", "atras")
ANIMOS = {
    "normal": dict(), "alegre": dict(vel=1.08, rebote=1.45, brazos=1.35, pecho=-3, cabeza=-4, cadera=1.25), "cansado": dict(vel=0.72, paso=0.86, rebote=0.7, brazos=0.55, pecho=11, cabeza=13, baja=0.015, hombros=-4),
    "triste": dict(vel=0.70, paso=0.85, rebote=0.6, brazos=0.45, pecho=8, cabeza=18, hombros=-4), "prisa": dict(vel=1.28, paso=1.05, brazos=1.25, pecho=4), "orgulloso": dict(vel=0.95, brazos=1.1, pecho=-6, cabeza=-5, rebote=1.1),
    "miedo": dict(vel=0.75, paso=0.70, brazos=0.35, pecho=7, cabeza=2, baja=0.04, hombros=8, codo=24, abre=-2, puno=1.5, vistazos=0.8, tiembla=0.8, atras=0.5, irregular=0.15, huye=0.35), "sigiloso": dict(vel=0.55, paso=0.80, brazos=0.35, pecho=14, cabeza=-8, baja=0.10, rebote=0.4), "mayor": dict(vel=0.62, paso=0.70, rebote=0.6, brazos=0.6, pecho=14, cabeza=2, baja=0.02),
    "nervioso": dict(vel=1.10, paso=0.80, rebote=0.8, brazos=0.45, pecho=2, cabeza=4, hombros=7, codo=26, abre=-2, puno=1.7, vistazos=1.0, tiembla=0.6, irregular=0.22), "confiado": dict(vel=1.0, paso=1.12, rebote=1.15, brazos=1.25, cadera=1.15, pecho=-4, cabeza=-3, hombros=-3, abre=4),
    "enfadado": dict(vel=1.18, paso=1.06, rebote=0.85, brazos=1.1, pecho=4, cabeza=7, hombros=5, codo=10, abre=5, puno=3.2), "timido": dict(vel=0.85, paso=0.78, rebote=0.8, brazos=0.35, pecho=4, cabeza=12, hombros=6, codo=12, abre=-3, vistazos=0.3), "relajado": dict(vel=0.85, paso=0.98, brazos=1.05, pecho=-2, cabeza=-1, hombros=-4, cadera=1.1),
}
IGUAL = {"contento": "alegre", "feliz": "alegre", "asustado": "miedo", "aterrado": "miedo", "aterrorizado": "miedo", "temeroso": "miedo", "apurado": "prisa", "apresurado": "prisa", "agotado": "cansado", "inquieto": "nervioso", "ansioso": "nervioso", "intranquilo": "nervioso", "seguro": "confiado", "decidido": "confiado", "furioso": "enfadado", "enojado": "enfadado", "molesto": "enfadado", "abatido": "triste", "deprimido": "triste", "vergonzoso": "timido", "avergonzado": "timido", "tranquilo": "relajado", "sereno": "relajado", "calmado": "relajado", "altivo": "orgulloso", "anciano": "mayor", "sigilo": "sigiloso", "alegria": "alegre", "tristeza": "triste", "rabia": "enfadado", "ira": "enfadado", "furia": "enfadado", "cansancio": "cansado", "nervio": "nervioso", "orgullo": "orgulloso", "timidez": "timido", "tranquilidad": "relajado", "neutro": "normal", "neutral": "normal"}
CUANTO = {"poco": 0.5, "algo": 0.5, "ligeramente": 0.5, "levemente": 0.4, "medio": 0.5, "bastante": 0.9, "muy": 1.25, "sumamente": 1.35}


def _llano(t): return re.sub(r"[\u0300-\u036f]", "", unicodedata.normalize("NFD", str(t).lower())).strip()


def estilo(n):
    """El ánimo que es esa palabra («nerviosa», «asustados»), o None."""
    q = _llano(n); r = [q, q.rstrip("s")]; r += [x[:-1] + "o" for x in r if x.endswith("a")]
    return next((IGUAL.get(x, x) for x in r if IGUAL.get(x, x) in ANIMOS), None)


def actuacion(que):
    """Cómo actúa, siempre como {estilo: cuánto}. Admite «nervioso», «muy cansada y un poco triste», {"nervioso": 0.6, "cansado": 0.4} o None."""
    if not que: return {}
    if isinstance(que, dict): pares = [(estilo(n), float(w), n) for n, w in que.items()]
    else:
        pares, w = [], 1.0
        for t in re.findall(r"\w+", _llano(que)):
            if t in CUANTO: w = CUANTO[t]; continue
            if t in ("y", "e", "un", "una", "pero", "a", "la", "vez", "con", "de"): continue
            pares.append((estilo(t), w, t)); w = 1.0
        if len(pares) > 1: pares = [(n, 0.7 * w, t) for n, w, t in pares]      # dos a la vez: ninguno del todo
    mal = [t for n, _, t in pares if n is None]
    if mal or not pares: raise ValueError(f"no conozco el ánimo «{', '.join(map(str, mal)) or que}»; hay: {', '.join(ANIMOS)}")
    r = {}
    for n, w, _ in pares:
        if n != "normal" and w > 0: r[n] = r.get(n, 0.0) + w
    return r


def ajustes(que):
    """Los números de esa actuación: los de serie, movidos hacia cada estilo lo que pese."""
    r = dict(_DE_SERIE)
    for n, w in actuacion(que).items():
        for k, v in ANIMOS[n].items(): r[k] += w * (v - _DE_SERIE[k])
    r["vel"], r["paso"], r["rebote"], r["brazos"] = max(0.4, r["vel"]), min(1.25, max(0.55, r["paso"])), max(0.3, r["rebote"]), max(0.1, r["brazos"]); return r


def vel_de(verbo, que, k):
    """Metros por segundo de ese verbo con esa actuación, para un cuerpo de escala `k`. Con miedo se anda despacio, pero se corre deprisa."""
    a = ajustes(que); return VELOCIDAD[verbo] * np.sqrt(k) * (a["vel"] + (a["huye"] if VELOCIDAD[verbo] > 2.4 else 0))


# ---- cuentas
def suave(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def alisa(v, s):
    """Media gaussiana de `s` muestras a lo largo del primer eje, sin que tiren los bordes."""
    if s <= 0 or len(v) < 3: return np.array(v, float)
    n = int(3 * s) + 1; w = np.exp(-0.5 * (np.arange(-n, n + 1) / s) ** 2); w /= w.sum(); q = np.asarray(v, float); p = np.concatenate([np.repeat(q[:1], n, 0), q, np.repeat(q[-1:], n, 0)])
    return np.apply_along_axis(lambda c: np.convolve(c, w, "valid"), 0, p)


def _rot(eje, g):
    """Matrices de giro (…, 3, 3) alrededor de x, y o z; `g`, en grados."""
    a = np.radians(np.asarray(g, float)); c, s = np.cos(a), np.sin(a); M = np.zeros(a.shape + (3, 3)); i, j, k = {"x": (0, 1, 2), "y": (1, 2, 0), "z": (2, 0, 1)}[eje]; M[..., i, i] = 1; M[..., j, j] = c; M[..., k, k] = c; M[..., j, k] = -s; M[..., k, j] = s; return M


def _eje(u, g):
    """Giro de `g` grados alrededor de vectores unidad `u` (…, 3)."""
    a = np.radians(np.asarray(g, float))[..., None, None]; K = np.zeros(u.shape[:-1] + (3, 3)); K[..., 0, 1], K[..., 0, 2], K[..., 1, 0], K[..., 1, 2], K[..., 2, 0], K[..., 2, 1] = -u[..., 2], u[..., 1], u[..., 2], -u[..., 0], -u[..., 1], u[..., 0]
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * (K @ K)


def _une(v): return v / np.maximum(1e-9, np.linalg.norm(v, axis=-1, keepdims=True))


def _lleva(a, b):
    """El giro más corto que lleva el vector unidad `a` a cada `b`."""
    a = np.broadcast_to(a, b.shape); v = np.cross(a, b); s = np.linalg.norm(v, axis=-1); c = (a * b).sum(-1); return _eje(v / np.maximum(1e-9, s)[..., None], np.degrees(np.arctan2(s, c)))


def _cuat(M):
    """Cuaterniones (w, x, y, z), seguidos sin saltos de signo."""
    m = M; w = np.sqrt(np.maximum(0, 1 + m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2])) / 2; x = np.sqrt(np.maximum(0, 1 + m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2])) / 2; y = np.sqrt(np.maximum(0, 1 - m[:, 0, 0] + m[:, 1, 1] - m[:, 2, 2])) / 2; z = np.sqrt(np.maximum(0, 1 - m[:, 0, 0] - m[:, 1, 1] + m[:, 2, 2])) / 2
    q = np.stack([w, np.copysign(x, m[:, 2, 1] - m[:, 1, 2]), np.copysign(y, m[:, 0, 2] - m[:, 2, 0]), np.copysign(z, m[:, 1, 0] - m[:, 0, 1])], 1); g = np.r_[1, np.cumprod(np.where((q[1:] * q[:-1]).sum(1) < 0, -1, 1))]; return q * g[:, None]


# ---- el cuerpo
class Cuerpo:
    """Las medidas que hacen falta, del esqueleto en reposo."""
    def __init__(s, alto, cadera, rodilla, tobillo, bola, talon, eje):
        s.alto, s.cadera, s.tobillo, s.eje = alto, np.array(cadera, float), np.array(tobillo, float), np.array(eje, float); s.bola, s.talon = np.array(bola, float) - s.tobillo, np.array(talon, float) - s.tobillo; r = np.array(rodilla, float); u = _une(s.tobillo - s.cadera); q = r - s.cadera; q = q - (q @ u) * u; s.rodilla = float(np.degrees(np.arctan2(q[0], -q[1])))      # hacia dónde apunta la izquierda en reposo: cada cuerpo la trae girada a su manera
        s.pierna = float(np.linalg.norm(s.cadera - r) + np.linalg.norm(r - s.tobillo)); s.k = alto / 1.7; s.medio = r; s.muslo, s.espinilla = float(np.linalg.norm(s.cadera - r)), float(np.linalg.norm(r - s.tobillo))

    @classmethod
    def de(cls, rig):
        b = rig.data.bones; e = float(rig.scale[0]); h = lambda n: np.array(b[n].head_local) * e; t = h("ORG-foot.L"); a = rig["alto"] * e; c = cls(a, h("ORG-thigh.L"), h("ORG-shin.L"), t, h("ORG-toe.L"), t + [0, 0.045 * a / 1.7, -t[2]], h("hips")); c.arriba = cls.tronco(h, np.array(b["ORG-f_middle.03.L"].tail_local) * e); c.falda = _con_falda(rig); c.frente = lambda: _la_malla(rig); return c

    arriba, falda, grueso, frente = None, False, None, None    # el tronco y el brazo izquierdo; si lleva las dos piernas bajo la misma tela; y lo que le abulta el muslo, si se ha medido

    @staticmethod
    def tronco(h, punta):
        """Lo que hace falta para llevar las manos a un sitio sin más ayuda (quien se sienta). `h(hueso)`: dónde empieza cada uno; `punta`: dónde acaba el dedo de en medio."""
        r = {k: h(n) for k, n in (("torso", "torso"), ("pecho", "chest"), ("esp", "DEF-spine.003"), ("hombro", "ORG-upper_arm.L"), ("codo", "ORG-forearm.L"), ("muneca", "ORG-hand.L"))}; m = h("ORG-f_middle.01.L"); f = _une(m - r["muneca"]); n = _une(np.cross(h("ORG-f_index.01.L") - h("ORG-f_pinky.01.L"), f)); q = punta - m
        n = -n if n @ (q - f * (q @ f)) < 0 else n; return {**r, "dedos": f, "palma": _une(n - f * (n @ f))}


def _la_malla(rig):
    """Los puntos del cuerpo y de la ropa, sin los brazos, en reposo."""
    import faena
    return faena.Talle.de(rig).malla


def _con_falda(rig):
    import bpy
    from variacion import es_falda
    return any(o.type == "MESH" and not o.library and o.parent and rig in (o.parent, o.parent.parent) and not o.hide_render and es_falda(o.get("pieza")) for o in bpy.data.objects)


# ---- el plan: dónde está el cuerpo y qué hace
def semilla_de(nombre): return zlib.crc32(str(nombre).encode()) % 9973      # la de cada uno: con la misma, dos nerviosos miran a los lados y parpadean a la vez


def lee(ordenes):
    """Las órdenes, con su verbo de la casa. Admite («corre», {…}), {"accion": "correr", …} o «corre»."""
    r = []
    for o in ordenes:
        if isinstance(o, str): v, q = o, {}
        elif isinstance(o, dict): q = dict(o); v = q.pop("accion", q.pop("verbo", "espera"))
        else: v, q = o[0], dict(o[1]) if len(o) > 1 else {}
        v = str(v).lower().strip().replace(" ", "_"); v = VERBOS.get(v, v)
        if v[:5] in ("lado_", "cruza") and "hacia" in q: v = v.split("_")[0] + ("_izquierda" if str(q["hacia"]).lower().startswith("i") else "_derecha")
        if v not in VELOCIDAD and v not in QUIETO: raise ValueError(f"no sé hacer «{v}»; sé: {', '.join([*VELOCIDAD, *QUIETO])}")
        actuacion(q.get("animo"))
        r.append((v, q))
    return r


def entiende(texto):
    """De «correr cansado», «camina_alegre» o «camina un poco nerviosa» a (verbo, ánimo); (None, …) si no es de moverse."""
    v, a, w = None, [], ""; t = " " + str(texto).lower().replace("_", " ") + " "
    if any(q in t for q in (" lado ", " lateral ", " cruza ", " cruzando ")): v = ("cruza" if " cruza" in t else "lado") + ("_izquierda" if " izquierda " in t else "_derecha")
    elif any(q in t for q in (" atras ", " atrás ", " espaldas ")): v = "retrocede"
    for q in str(texto).lower().replace("_", " ").split():
        if estilo(q): a.append(w + q); w = ""
        elif _llano(q) in CUANTO: w = _llano(q) + " "
        elif v is None: v = q if q in VELOCIDAD or q in QUIETO else VERBOS.get(q)
    return v, estilo(a[0]) if len(a) == 1 and " " not in a[0] else " y ".join(a) or None


GIRA = 3.5      # fotogramas con que se suaviza el rumbo: nadie arranca a girar de golpe, y el cuerpo empieza a volverse un poco antes de echar a andar


def _hacia(g): a = np.radians(g); return np.array([np.sin(a), -np.cos(a)])


def _grados(d): return float(np.degrees(np.arctan2(d[0], -d[1])))


def tope_de(la, fr):
    """Lo más deprisa que se va, para 1,7 m, según hacia dónde: de lado y de espaldas no se corre."""
    return 1.35 * la * la + (9.0 if fr > 0 else 1.6) * fr * fr


def freno(honda, alto):
    """Qué parte de su paso lleva quien anda con `honda` metros de agua: por el tobillo casi no se nota; por la rodilla, la mitad; por la cintura, un tercio."""
    return np.interp(np.asarray(honda, float) / alto, [0.0, 0.03, 0.08, 0.16, 0.275, 0.42, 0.60], [1.0, 0.96, 0.85, 0.70, 0.52, 0.40, 0.30])


def _para_llegar(lejos, dura, vel, ya_anda, a, avisos):
    """A qué velocidad hay que ir para estar allí a la hora (`hasta`), con lo que se tarda en arrancar y en frenar. Sin salirse de ese paso: ni a cámara lenta ni a la carrera."""
    c = (0.0 if ya_anda else 0.29) + 0.33; q = dura * dura - 4 * c * lejos; v = (dura - np.sqrt(q)) / (2 * c) if q > 0 else 9.0
    if v > 1.4 * vel: avisos.append(f"no llega a ({a[0]:.1f}, {a[1]:.1f}) a tiempo: son {lejos:.1f} m en {dura:.1f} s. Que salga de más cerca, que vaya más deprisa, o más tarde")
    return float(np.clip(v, 0.6 * vel, 1.4 * vel))


def redondea(P):
    """El camino que pasa por esos puntos, como lo hace quien anda: un punto cada dos centímetros y sin esquinas."""
    P = np.array(P, float); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; ss = np.linspace(0, l[-1], max(8, int(l[-1] / 0.02))); C = np.stack([np.interp(ss, l, P[:, e]) for e in (0, 1)], 1); recto = 2 * C[0] - C[1:41][::-1], 2 * C[-1] - C[-41:-1][::-1]
    return alisa(np.concatenate([recto[0], C, recto[1]]), min(18, len(C) / 8))[len(recto[0]):][:len(ss)]


def plan(ordenes, cuerpo, sitio=(0, 0), giro=0.0, en_marcha=False, sigue=False, segundos=None, semilla=3, medio=None, corriente=None):
    """Las curvas del cuerpo, un valor por fotograma: sitio, rumbo, velocidad, salto, postura y ánimo. `medio(x, y)`: los metros de agua que hay en ese punto, si la hay, y `corriente(x, y)`, hacia dónde va: por el agua se anda más despacio."""
    k = cuerpo.k; ordenes = lee(ordenes); avisos = []; PRE = 1.6; dt = 1 / FPS; p, h = np.array(sitio, float), float(giro); F = {n: [] for n in ("p", "h", "v", "salto", "alza", "encoge", "sienta", "asiento", "mesa", "agacha", "animo", "marca", "lat", "fre", "cruza", "honda")}; marcas = []; i = 0
    def largo(x):                                              # los metros de un camino; los que van por el agua cuentan más, porque se tarda más
        x = [np.asarray(q, float) for q in x]; return sum(np.linalg.norm(b - a) * (np.mean([1 / freno(medio(*(a + (b - a) * u)), cuerpo.alto) for u in np.linspace(0, 1, 2 + int(np.linalg.norm(b - a) / 0.2))]) if medio else 1.0) for a, b in zip(x, x[1:]))
    if en_marcha and ordenes[0][0] in VELOCIDAD:
        v0 = ordenes[0][1].get("vel") or vel_de(ordenes[0][0], ordenes[0][1].get("animo"), k); o0 = ordenes[0]
        if "hasta" in o0[1] and "a" in o0[1] and "vel" not in o0[1]: x = np.vstack([p, np.reshape(np.array(o0[1]["a"], float), (-1, 2))]); v0 = _para_llegar(largo(x), float(o0[1]["hasta"]), v0, True, x[-1], avisos); ordenes = [(o0[0], {**o0[1], "vel": v0}), *ordenes[1:]]
        p = p - _hacia(_grados(np.reshape(np.array(o0[1]["a"], float), (-1, 2))[0] - p) if "a" in o0[1] and "mirando" in o0[1] else h + RUMBO.get(o0[0], 0)) * v0 * PRE * (float(freno(medio(*p), cuerpo.alto)) if medio else 1.0)
    J = np.zeros(2); v = v0 if en_marcha and ordenes[0][0] in VELOCIDAD else 0.0; ahora = lambda: len(F["h"]) * dt - (PRE if en_marcha and ordenes[0][0] in VELOCIDAD else 0.0)
    def pon(**q):
        base = dict(p=p.copy(), h=h, v=0.0, salto=J.copy(), alza=0.0, encoge=0.0, sienta=0.0, asiento=0.0, mesa=0.0, agacha=0.0, animo="normal", marca=0, lat=0.0, fre=1.0, cruza=0.0, honda=float(medio(*p)) if medio else 0.0); base.update(q); [F[n].append(x) for n, x in base.items()]
    while i < len(ordenes):
        ver, q = ordenes[i]; an = q.get("animo") or "normal"; marcas.append((i, len(F["h"]) * dt))
        if ver in VELOCIDAD:                                    # todo lo que se anda seguido es un solo camino, con la velocidad de cada tramo
            j = i; P = [p.copy()]; tramos = []; hh = h; L = 0.0; primero = i == 0 and en_marcha; tj = 0.0 if primero else ahora()
            while j < len(ordenes) and ordenes[j][0] in VELOCIDAD:
                w, r = ordenes[j]; a = r.get("animo") or "normal"; vel = r.get("vel") or vel_de(w, a, k); dura = float(r["seg"]) if "seg" in r else max(0.2, float(r["hasta"]) - tj) if "hasta" in r else 3.0
                if "a" in r: pts = [np.array(x, float) for x in ([r["a"]] if np.ndim(r["a"]) == 1 else r["a"])]
                else: pts = [P[-1] + _hacia(hh + r.get("giro", 0) + RUMBO.get(w, 0)) * ((r["metros"] if "metros" in r else vel * dura) + (vel * PRE if primero and j == i else 0))]      # lo que ya venía andando antes del plano no cuenta
                fijo = w in RUMBO or "mirando" in r; D = []; hh = hh + r.get("giro", 0) if fijo else hh      # `fijo`: la cara va por su lado, no con el camino
                if "hasta" in r and {"a", "metros"} & r.keys() and "vel" not in r: ya = primero and j == i; vel = _para_llegar(largo([P[-1], *pts]), dura + PRE * ya, vel, ya, pts[-1], avisos)
                for x in pts: L += np.linalg.norm(x - P[-1]); D += [_grados(x - P[-1])] if np.linalg.norm(x - P[-1]) > 0.05 else []; P.append(x)
                tj += dura if not {"a", "metros"} & r.keys() else largo(P[-1 - len(pts):]) / vel; D = D or [hh + RUMBO.get(w, 0)]; ca = r.get("mirando", hh) if fijo else None; ca = hh if isinstance(ca, str) else ca; hh = D[-1] if not fijo else ca if np.ndim(ca) == 0 else _grados(np.array(ca, float)[:2] - P[-1])
                tramos.append((L, vel, a, ca, D[0], D[-1])); j += 1
            if j == len(ordenes) and sigue: P.append(P[-1] + _hacia(tramos[-1][5]) * tramos[-1][1] * 2.2); L += tramos[-1][1] * 2.2; tramos[-1] = (L, *tramos[-1][1:])
            C = redondea(P); lc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; tot = lc[-1]; esc = tot / max(1e-9, L); s = 0.0; sin_fin = j == len(ordenes) and sigue; suelto = any(x[3] is not None for x in tramos)
            while s < tot - 0.004 and len(F["h"]) < 3600 * 3:
                ti = next((e for e, x in enumerate(tramos) if s <= x[0] * esc), len(tramos) - 1); fin, vt, a, ca, d0, d1 = tramos[ti]; d = 0.10; q0, q1 = (np.array([np.interp(x, lc, C[:, e]) for e in (0, 1)]) for x in (max(0, s - d * 0.3), min(tot, s + d))); rumbo = _grados(q1 - q0) if np.linalg.norm(q1 - q0) > 1e-4 else h
                if ca is not None: cara = ca if np.ndim(ca) == 0 else _grados(np.array(ca, float)[:2] - p)
                elif ti + 1 < len(tramos) and tramos[ti + 1][3] is not None and fin * esc - s < 0.9: cara = d1      # la esquina la hacen los pies, no la cara
                elif ti and tramos[ti - 1][3] is not None and s - tramos[ti - 1][0] * esc < 0.9: cara = d0
                else: cara = rumbo
                dif = (cara - h + 180) % 360 - 180
                h += np.clip(dif, -260 * dt, 260 * dt) if abs(dif) > 1 else dif; ac = 1.7 if vt < 2 else 3.4; tope = vt * np.clip(np.cos(np.radians(dif)) * 1.2, 0.0, 1.0); be = np.radians(rumbo - h) if suelto else 0.0; tope = min(tope, tope_de(np.sin(be), np.cos(be)) * np.sqrt(k)); fre = 1.5 if vt < 2 else 2.8
                if medio: tope *= float(freno(medio(*p), cuerpo.alto))
                if not sin_fin: tope = min(tope, np.sqrt(2 * fre * max(0, tot - s)) + 0.02)
                v = float(np.clip(tope, v - 1.6 * fre * dt, v + ac * dt)); s = min(tot, s + v * dt); p = np.array([np.interp(s, lc, C[:, e]) for e in (0, 1)]); pon(v=v, animo=a, marca=j - 1, lat=np.sin(be), fre=np.cos(be), cruza=float(vt > 0.8 * np.sqrt(k)))
            i = j
            if i < len(ordenes): v = 0.0
            continue
        v = 0.0; seg = float(q["seg"]) if "seg" in q else max(1 / FPS, float(q["hasta"]) - ahora()) if "hasta" in q else float(QUIETO[ver])
        if ver == "espera": [pon(animo=an, marca=i) for _ in range(int(round(seg * FPS, 6)))]
        elif ver == "gira":
            g = q["grados"] if "grados" in q else (_grados(np.array(q["hacia"], float) - p) - h + 180) % 360 - 180; n = max(6, int(FPS * (0.35 + abs(g) / 170))); h0 = h
            for x in range(n): h = h0 + g * float(suave(0, 1, (x + 1) / n)); pon(animo=an, marca=i)
        elif ver == "dirige":                                 # como con una palanca: (segundo, (x, y)), x a su derecha, y hacia delante, 1 = andar normal; cada uno vale hasta el siguiente
            V = sorted((float(x[0]), np.array(x[1] if len(x) == 2 else x[1:], float)) for x in q["vector"]); seg = float(q.get("seg", V[-1][0] + 1.5)); u = np.zeros(2); la, fr, cr = 0.0, 1.0, 0.0; rap = np.sqrt(k) * ajustes(an)["vel"]; h0 = h
            for x in range(int(round(seg * FPS))):
                t = x * dt; pal = next((w for tt, w in reversed(V) if tt <= t + 1e-6), np.zeros(2)); g = float(np.hypot(*pal)); d = np.array([-pal[0], pal[1]]) / max(g, 1e-6); w2 = d ** 2; ob = d * min(g * (VELOCIDAD["lado_derecha"] * w2[0] + VELOCIDAD["camina" if d[1] > 0 else "retrocede"] * w2[1]), tope_de(*d)) * rap
                if g > 0.02: cr = float(np.linalg.norm(ob) > 0.8 * np.sqrt(k))
                e = ob - u; u = u + e * min(1.0, 2.0 * dt / max(1e-9, np.linalg.norm(e))); m = q.get("mirando"); cara = h0 if m is None or isinstance(m, str) else m if np.ndim(m) == 0 else _grados(np.array(m, float)[:2] - p); dif = (cara - h + 180) % 360 - 180; h += float(np.clip(dif, -180 * dt, 180 * dt)); v = float(np.linalg.norm(u)); p = p + (_hacia(h + 90) * u[0] + _hacia(h) * u[1]) * dt
                if v > 0.05: la, fr = u / v
                pon(v=v, animo=an, marca=i, lat=la, fre=fr, cruza=cr)
            v = 0.0
        elif ver == "salta":                                  # se encoge, vuela lo que manda la gravedad, y amortigua
            alt, lar = q.get("alto", 0.32) * k, q.get("metros", 0.0); vz = np.sqrt(2 * 9.81 * alt); tv = 2 * vz / 9.81; HU = 0.42 * cuerpo.pierna; hon = min(0.85, 0.13 * vz / HU); n0, ns, n1, n2 = int(0.38 * FPS), max(4, int(round(2 * hon * HU / vz * FPS))), max(4, int(round(tv * FPS))), int(0.60 * FPS); J0, d = J.copy(), _hacia(h) * lar; p0 = p.copy()
            for x in range(n0): pon(agacha=hon * float(suave(0, 1, (x + 1) / n0)), animo=an, marca=i)
            for x in range(ns): pon(agacha=hon * (1 - ((x + 1) / ns) ** 2), animo=an, marca=i)      # sale con la velocidad justa para lo que va a subir
            for x in range(n1): u = (x + 1) / n1; t = u * tv; J = J0 + d * u; p = p0 + d * u; pon(alza=max(0, vz * t - 4.905 * t * t), encoge=np.sin(np.pi * u) ** 1.2 * (0.35 if alt < 0.3 else 0.55), salto=J.copy(), animo=an, marca=i)
            for x in range(ns): pon(agacha=hon * (1 - (1 - (x + 1) / ns) ** 2), animo=an, marca=i)
            for x in range(n2): pon(agacha=hon * (1 - float(suave(0, 1, (x + 1) / n2))), animo=an, marca=i)
        elif ver == "agacha":
            n = max(int(1.6 * FPS), int(seg * FPS)); r = 0.7 * FPS; hon = q.get("cuanto", 1.0); [pon(agacha=hon * float(suave(0, r, x) * suave(n, n - r, x)), animo=an, marca=i) for x in range(n)]
        elif ver == "sienta":
            sube = i < len(ordenes) - 1 and ordenes[i + 1][0] != "sienta"; al = float(q.get("asiento", 0.45)); r = (1.15 if al > BAJO * k else 1.9) * FPS; ya = bool(q.get("ya")); n = max(int(r * (not ya) + r * sube + 0.1 * FPS), int(seg * FPS)); [pon(sienta=float((1 if ya else suave(0, r, x)) * (suave(n, n - r, x) if sube else 1)), asiento=al, mesa=float(q.get("mesa") or 0.0), animo=an, marca=i) for x in range(n)]      # `ya`: cuando le toca, ya está sentado. Se levanta si lo que viene detrás no es seguir sentado
        i += 1
    n0 = int(PRE * FPS) if en_marcha and ordenes[0][0] in VELOCIDAD else 0; N = int(round(segundos * FPS)) if segundos else len(F["h"]) - n0 - (int(1.2 * FPS) if sigue else 0)
    while len(F["h"]) < n0 + N + (int(1.0 * FPS) if sigue else 0): ultimo = {n: F[n][-1] for n in ("sienta", "asiento", "mesa", "animo", "marca")}; pon(**ultimo)
    Q = {n: np.array(F[n]) for n in F if n != "animo"}; que = {repr(a): a for a in F["animo"]}; cual = np.array([list(que).index(repr(a)) for a in F["animo"]]); aj, ac = [ajustes(a) for a in que.values()], [actuacion(a) for a in que.values()]; A = {n: alisa(np.array([x[n] for x in aj])[cual], 9) for n in _DE_SERIE}
    Q["estilos"] = {e: alisa(np.array([x.get(e, 0.0) for x in ac])[cual], 9) for e in dict.fromkeys(e for x in ac for e in x)}      # cuánto pesa cada estilo en cada fotograma: la influencia de su pista
    Q["lat"], Q["fre"] = alisa(Q["lat"], 3.5), alisa(Q["fre"], 3.5); w = np.stack([np.maximum(Q["fre"], 0) ** 2, Q["lat"] ** 2, np.minimum(Q["fre"], 0) ** 2]) + [[1e-6], [0], [0]]; Q["mezcla"] = w / w.sum(0)      # adelante, de lado, atrás
    Q.update(manos=next((o[1]["manos"] for o in ordenes if o[0] == "sienta" and o[1].get("manos")), None), animo=A, n0=n0, N=N, marcas=[(a, max(0.0, t - n0 * dt)) for a, t in marcas], semilla=semilla, avisos=avisos, h=alisa(np.degrees(np.unwrap(np.radians(Q["h"]))), GIRA))
    if medio: Q["honda"] = alisa(Q["honda"], 5); Q["corriente"] = np.array([corriente(*x) for x in Q["p"]], float) if corriente else np.zeros((len(Q["h"]), 2))
    return Q


# ---- las pisadas
# cómo pisa quien anda y quien corre: qué parte del ciclo está apoyado, en qué momento del apoyo pasa el cuerpo por encima del pie, y cuándo despega el talón
PISA = dict(dura=(0.61, 0.25), centro=(0.41, 0.34), talon=(0.56, 0.62), punta=(62, 50), zancada=0.32, estira=0.9975, vuela=0.025, corre=(1.75, 2.25), ancho=(0.86, 0.70, 0.46))      # `ancho`: lo que se separan los pies, en anchos de cadera: parado, andando y corriendo
# de lado y de espaldas: lo que avanza cada paso, cuánto queda entre los pies al juntarlos (en `cruza`, cuánto se pasan) y lo que el que cruza va por delante o por detrás
LADO = dict(junta=(0.225, 0.145, 0.0), cruza=(0.33, -0.20, 0.25)); ATRAS = 0.29
def paso_de(v, cuerpo, corre): H = cuerpo.alto; return (1 - corre) * 0.415 * H * np.sqrt(np.clip(v / (0.78 * H), 0.30, 1.35)) + corre * np.clip(v * PISA["zancada"], 0.40 * H, 0.95 * H)


def pisadas(Q, c):
    """La fase (en ciclos: el pie izquierdo pisa en los enteros, el derecho en los medios) y, por pie, sus pisadas y su recorrido."""
    dt = 1 / FPS; v, h, p, A = Q["v"], Q["h"], Q["p"] - Q["salto"], Q["animo"]; n = len(v); az = np.random.default_rng(Q["semilla"]); corre = suave(PISA["corre"][0] * np.sqrt(c.k), PISA["corre"][1] * np.sqrt(c.k), v); ade, lat, atr = Q["mezcla"]; cr = Q["cruza"]; LL = [x + (y - x) * cr for x, y in zip(LADO["junta"], LADO["cruza"])]; vk = v / np.sqrt(c.k); Ll = LL[0] * c.k * np.sqrt(np.clip(vk / (0.55 + 0.45 * cr), 0.40, 1.5)); L = (paso_de(v, c, corre) * ade + Ll * lat + ATRAS * c.alto * np.sqrt(np.clip(vk / 0.85, 0.30, 1.4)) * atr) * (A["paso"] + 0.7 * A["huye"] * corre); om = np.abs(np.gradient(h)) / dt; dura = PISA["dura"][0] + (PISA["dura"][1] - PISA["dura"][0]) * corre
    ru = alisa(np.random.default_rng(Q["semilla"] + 31).normal(0, 1, n), 9); compas = np.clip(A["irregular"] * ru / max(1e-6, ru.std()), -0.3, 0.3) if A["irregular"].any() else np.zeros(n)      # quien está nervioso no lleva el paso igual
    fase = np.zeros(n); f = 0.08; pend = [None, None]; tp = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1) + np.radians(np.abs(np.diff(h))) * 0.12)]      # lo que falta por andar, contando los giros
    ultima = [0.0, -0.5]; en = [tp[0], tp[0]]; saltos = []; parado = Q["n0"] == 0
    for i in range(n):
        falta = [abs(tp[-1 if v[i] > 0 else i] - e) for e in en]; mueve = v[i] > 0.03 or om[i] > 4
        if mueve and parado and v[i] > 0.03 and lat[min(n - 1, i + 4)] > 0.5 and (f % 1 < 0.5) == (Q["lat"][min(n - 1, i + 4)] > 0): saltos.append((f, f + 0.5)); f += 0.5      # de lado, abre el pie de ese lado: si le tocaba al otro, se le cede el turno (están los dos en el suelo)
        parado = not mueve and max(falta) < 0.012 and 0.06 <= f % 0.5 <= 0.105
        if mueve: f += dt * max(v[i] / (2 * L[i]) * (1 + compas[i]), om[i] / 130.0, 0.72 if v[i] < 0.6 else 0.0)
        elif max(falta) > 0.012 or (f % 0.5) > 0.105 or (f % 0.5) < 0.06: f += dt * 0.85
        for e, f0 in enumerate((0.0, 0.5)):                   # la última vez que pisó cada pie, y por dónde iba el cuerpo en mitad de ese apoyo
            q = np.floor(f - f0) + f0
            if q > ultima[e] + 1e-6: ultima[e] = q
            if f >= ultima[e] + 0.02: en[e] = tp[i] if f <= ultima[e] + dura[i] / 2 + 0.03 else en[e]
        fase[i] = f
    t_de = lambda x: np.interp(x, fase + np.arange(n) * 1e-9, np.arange(n)); en_ = lambda a, t: np.stack([np.interp(t, np.arange(n), a[:, e]) for e in range(a.shape[1])], -1) if a.ndim == 2 else np.interp(t, np.arange(n), a); pies = []
    for e, (f0, lado) in enumerate(((0.0, 1), (0.5, -1))):
        ks = np.arange(np.floor(fase[0]) - 2, np.ceil(fase[-1]) + 3) + f0; D = en_(dura, t_de(ks + 0.25)); an = suave(0.2, 0.9, en_(v, t_de(ks))) * en_(ade, t_de(ks)); cc = en_(corre, t_de(ks)); tm = t_de(ks + D * (0.5 + an * (PISA["centro"][0] - 0.5 + (PISA["centro"][1] - PISA["centro"][0]) * cc)))      # el pie cae cerca del cuerpo y se va más atrás: por eso la pierna llega casi recta
        po, ru, ve = en_(p, tm), en_(h, tm), en_(v, tm); wl, wa = en_(lat, tm), en_(atr, tm); C0, C1, C2 = PISA["ancho"]; ab = c.cadera[0] * (C0 + (C1 - C0) * suave(0.2, 0.9, ve) + (C2 - C1) * suave(2, 3.5, ve)) + az.normal(0, 0.004, len(ks)) * (ve > 0.2)
        de = wl * suave(0.12, 0.40, ve); kr = np.round(en_(cr, tm)) * suave(0.60, 0.85, wl); ab = ab + de * ((en_(Ll, tm) + c.k * (LADO["junta"][1] + (LADO["cruza"][1] - LADO["junta"][1]) * kr)) / 2 - ab); sl = en_(Q["lat"], tm); va = _hacia(ru).T * (de * kr * (sl * lado < 0) * np.where(np.floor(ks) % 2 < 1, 1, -1) * LADO["cruza"][2] * c.k)[:, None]; a = np.radians(ru); po = po + np.stack([np.cos(a), np.sin(a)], 1) * (lado * ab)[:, None] + va
        for f1, f2 in saltos:                                  # quien cede el turno se queda donde estaba
            i1, i2 = (int(np.floor(x - f0) - np.floor(ks[0])) for x in (f1, f2))
            if i2 > i1 >= 0: po[i2], ru[i2], ve[i2] = po[i1], ru[i1], ve[i1]
        fuera = lado * (6 + 4 * (1 - suave(0.2, 0.9, ve)) - 3 * suave(2, 3.5, ve)) + de * (8 * sl - 3 * lado)
        for f1, f2 in saltos: i1, i2 = (int(np.floor(x - f0) - np.floor(ks[0])) for x in (f1, f2)); fuera[i2] = fuera[i1]
        largo = np.r_[np.linalg.norm(np.diff(po, axis=0), axis=1), 0.0]; pies.append(dict(f=ks, dura=D, p=po, yaw=ru + fuera, largo=largo, vel=ve, lat=wl, atr=wa, va=va, sale=suave(0.10, 0.50, en_(v, t_de(ks + D)))))
    for j in range(1, 2 * len(pies[0]["f"])):                 # nadie se pisa: si un pie va a caer junto al otro, cae a su lado
        e, i = j % 2, j // 2; a, b = pies[e], pies[1 - e]; x = np.radians(a["yaw"][i]); m = np.array([np.cos(x), np.sin(x)]) * (1 - 2 * e); q = a["p"][i] - b["p"][i - 1 + e]; ju = 0.13 * c.k * (1 - 0.4 * suave(1.2, 2.5, a["vel"][i])) - q @ m
        if ju > 0 and abs(q[0] * m[1] - q[1] * m[0]) < 0.17 * c.k: a["p"][i] += m * ju
    for a in pies: a["largo"] = np.r_[np.linalg.norm(np.diff(a["p"], axis=0), axis=1), 0.0]
    return fase, corre, pies


def recorrido(pie, otro, fase, corre, c, suelo, T, alza=0.0):
    """Dónde está el tobillo de un pie en cada fotograma, cuánto se inclina la planta (+: la punta arriba) y cuánto se dobla la puntera. `alza`: lo que además se levanta el pie, para sacarlo del agua. Si el suelo es blando (huellas.Blando), `suelo` ya es la altura a la que queda hundido, y su `hunde`, lo que hay que sacarlo."""
    k = c.k; i = np.clip(np.searchsorted(pie["f"], fase + 1e-9, "right") - 1, 0, len(pie["f"]) - 2); u = (fase - pie["f"][i]) / pie["dura"][i]; apoya = u <= 1; w = np.clip((fase - pie["f"][i] - pie["dura"][i]) / (1 - pie["dura"][i]), 0, 1); nom = lambda j: k * (1.25 - 0.72 * pie["lat"][j] - 0.35 * pie["atr"][j])
    ant = np.clip(pie["largo"][np.maximum(0, i - 1)] / nom(i), 0, 1.15); sig = np.clip(pie["largo"][i] / nom(i + 1), 0, 1.15); r = corre; li, bi, ls, bs = pie["lat"][i], pie["atr"][i], pie["lat"][i + 1], pie["atr"][i + 1]
    tal = lambda e: e * np.where(e is ant, 21 * (1 - 0.75 * r) * (1 - li - bi) - 9 * li - 24 * bi, 21 * (1 - 0.75 * r) * (1 - ls - bs) - 9 * ls - 24 * bs); pun = lambda e: -e * pie["sale"][i] * ((PISA["punta"][0] + (PISA["punta"][1] - PISA["punta"][0]) * r) * (1 - ls - bs) + 24 * ls - 9 * bs)      # al pisar, el talón; al irse, la punta. De espaldas, al revés; de lado, casi plano
    en_apoyo = tal(ant) * (1 - suave(0, 1, u / (0.13 + 0.08 * li + 0.17 * bi))) + pun(sig) * suave(PISA["talon"][0] + (PISA["talon"][1] - PISA["talon"][0]) * r, 1.02, u) ** 1.2
    en_aire = pun(sig) * (1 - suave(0.04, 0.60, w)) - (34 * r + 6) * sig * np.sin(np.pi * np.clip(w / 0.62, 0, 1)) + (tal(sig) + 3 * sig * (1 - ls - bs)) * suave(0.50, 0.92, w) - 3 * sig * (1 - ls - bs) * suave(0.92, 1, w); g = np.where(apoya, en_apoyo, en_aire)
    yaw = pie["yaw"][i] + (pie["yaw"][i + 1] - pie["yaw"][i]) * np.where(apoya, 0, suave(0.1, 0.9, w))
    def tobillo(pos, gr, ya, z0):
        """Con la planta inclinada `gr`: gira sobre el talón si la punta sube y sobre la bola del pie si sube el talón."""
        piv = np.where((gr > 0)[:, None], c.talon, c.bola); R = _rot("x", -gr); v = piv - np.einsum("nij,nj->ni", R, piv); v = np.einsum("nij,nj->ni", _rot("z", ya), v); return np.stack([pos[:, 0] + v[:, 0], pos[:, 1] + v[:, 1], z0 + c.tobillo[2] + v[:, 2]], 1)
    zs = lambda P: np.array([suelo(t, x, y) for t, (x, y) in zip(T, P)], float); pa, pb = pie["p"][i], pie["p"][i + 1]; za, zb = zs(pa), zs(pb); hu = getattr(suelo, "hunde", None); hs = lambda P: np.array([hu(*q) for q in P], float); saca = ((lambda a, b: (a + (b - a) * w) * suave(0, 0.30, w) * suave(1, 0.72, w))(hs(pa), hs(pb)) if hu else 0.0); fijo = tobillo(pa, en_apoyo, pie["yaw"][i], za); un = np.ones(len(fase)); sale, llega = tobillo(pa, pun(sig) * un, pie["yaw"][i], za), tobillo(pb, tal(sig) * un, pie["yaw"][i + 1], zb)
    mu = 0.55 + 0.40 * (ls + bs); q = 0.09 * (1 - pie["sale"][i]); w2 = np.clip((w - q) / (1 - q), 0, 1); s = suave(0, 1, w2) * mu + w2 * (1 - mu); aire = sale + (llega - sale) * np.stack([s, s, suave(0.0, 0.85, w)], 1); d = pb - pa; a = np.radians(pie["yaw"][i]); lado = 1 if pie["f"][0] % 1 < 0.25 else -1; aire[:, :2] += np.stack([np.cos(a), np.sin(a)], 1) * (lado * 0.014 * k * np.sin(np.pi * w))[:, None]
    f = _hacia(pie["yaw"][i]).T; cz = np.linalg.norm(pie["va"][i], axis=1) + np.linalg.norm(pie["va"][i + 1], axis=1) > 0.06 * k; aire[:, :2] += f * ((d * f).sum(1) * (suave(0.0, 0.55, w) - s) * cz)[:, None]      # al cruzar, primero se pasa delante o detrás y luego al otro lado
    pc = otro["p"][np.minimum(i + (lado < 0), len(otro["p"]) - 1)]; di = np.maximum(1e-6, np.linalg.norm(d, axis=1)); dn = d / di[:, None]; no = np.stack([-dn[:, 1], dn[:, 0]], 1); no = no * np.where(((pa - pc) * no).sum(1) < 0, -1, 1)[:, None]; no = np.where(np.linalg.norm(pie["va"][i + 1], axis=1)[:, None] > 0.06 * k, f * np.where((pie["va"][i + 1] * f).sum(1) + 1e-6 * lado > 0, 1, -1)[:, None], no); q = aire[:, :2] - pc; lejos = 0.12 * k * (1 - 0.5 * r)      # la pierna que pasa rodea a la que apoya
    tr = np.abs(q[:, 0] * no[:, 1] - q[:, 1] * no[:, 0]) / (1.7 * lejos); aire[:, :2] += no * (np.maximum(0, lejos * np.cos(np.pi / 2 * np.clip(tr, 0, 1)) ** 2 - (q * no).sum(1)) * suave(0, 0.18, w) * suave(1, 0.82, w) * (di > 0.08 * k))[:, None]
    aire[:, 2] += k * sig * (0.030 + 0.18 * r) * np.sin(np.pi * np.clip(w / (0.80 - 0.18 * r), 0, 1)) ** (1.5 + 0.4 * r) + k * 0.035 * (1 - np.minimum(1, sig * 1.6)) * np.sin(np.pi * w) + alza * np.minimum(1, sig * 2) * np.sin(np.pi * w) ** 1.2
    R = _rot("x", -g); bajo = np.minimum((R @ c.talon)[:, 2], (R @ (c.bola + [0, -0.055 * k, -0.008]))[:, 2]); deja = np.maximum(za, zb) * 0 + za + (zb - za) * s + 0.016 * k * np.sin(np.pi * w) ** 0.7 + saca; aire[:, 2] = np.maximum(aire[:, 2], deja - bajo); P = np.where(apoya[:, None], fijo, aire); dobla = np.where(apoya, np.minimum(0, en_apoyo), np.minimum(0, pun(sig)) * (1 - suave(0, 0.22, w)) + np.minimum(0, tal(sig)) * suave(0.80, 1, w))
    return P, g, yaw, dobla, apoya


# ---- los brazos: gestos que se ponen encima. Cada uno da, por brazo, hacia dónde van el brazo y el antebrazo (respecto al pecho) y la muñeca
def _saluda(t, d): c = np.sin(2 * np.pi * 1.7 * t); o = np.ones_like(t); return {"R": (np.stack([-0.72 * o, -0.35 * o, -0.42 * o], 1), np.stack([-0.18 + 0.30 * c, -0.30 * o, 1.0 * o], 1), 20)}
def _explica(t, d):
    a, b = np.sin(2 * np.pi * 0.55 * t), np.sin(2 * np.pi * 0.83 * t + 1.1); o = np.ones_like(t); return {"R": (np.stack([-0.26 * o, -0.16 - 0.08 * a, -1.0 * o], 1), np.stack([-0.12 - 0.22 * a, -0.95 * o, 0.12 + 0.24 * b], 1), 55), "L": (np.stack([0.25 * o, -0.10 - 0.06 * b, -1.0 * o], 1), np.stack([0.06 + 0.16 * b, -0.95 * o, -0.12 + 0.18 * a], 1), -55)}
def _celebra(t, d): c = 0.10 * np.sin(2 * np.pi * 2.4 * t); o = np.ones_like(t); return {"R": (np.stack([-0.55 * o, -0.15 * o, 0.85 + c], 1), np.stack([-0.18 * o, -0.10 * o, 1.0 * o], 1), 0), "L": (np.stack([0.55 * o, -0.15 * o, 0.85 + c], 1), np.stack([0.18 * o, -0.10 * o, 1.0 * o], 1), 0)}
def _jarras(t, d): o = np.ones_like(t); return {"R": (np.stack([-0.86 * o, 0.32 * o, -0.72 * o], 1), np.stack([0.74 * o, -0.42 * o, -0.44 * o], 1), -60), "L": (np.stack([0.86 * o, 0.32 * o, -0.72 * o], 1), np.stack([-0.74 * o, -0.42 * o, -0.44 * o], 1), 60)}
def _piensa(t, d): o = np.ones_like(t); return {"R": (np.stack([-0.16 * o, -0.62 * o, -0.78 * o], 1), np.stack([0.42 * o, -0.42 * o, 0.92 * o], 1), 10), "L": (np.stack([0.20 * o, -0.22 * o, -1.0 * o], 1), np.stack([-0.90 * o, -0.62 * o, 0.10 * o], 1), 10)}
def _protege(t, d): o = np.ones_like(t); return {"R": (np.stack([-0.42 * o, -0.70 * o, -0.35 * o], 1), np.stack([0.10 * o, -0.62 * o, 0.80 * o], 1), 0), "L": (np.stack([0.42 * o, -0.70 * o, -0.35 * o], 1), np.stack([-0.10 * o, -0.62 * o, 0.80 * o], 1), 0)}
def _equilibra(t, d): c = 0.16 * np.sin(2 * np.pi * 1.1 * t); o = np.ones_like(t); return {"R": (np.stack([-1.0 * o, -0.12 * o, -0.42 + c], 1), np.stack([-0.85 * o, -0.42 * o, -0.10 + c], 1), 0), "L": (np.stack([1.0 * o, -0.12 * o, -0.42 - c], 1), np.stack([0.85 * o, -0.42 * o, -0.10 - c], 1), 0)}
GESTOS = {"saluda": _saluda, "explica": _explica, "celebra": _celebra, "en_jarras": _jarras, "piensa": _piensa, "se_protege": _protege, "equilibrio": _equilibra, "señala": None}


GESTO_DE = {"saludar": "saluda", "saludando": "saluda", "hola": "saluda", "explicar": "explica", "explicando": "explica", "hablar": "explica", "hablando": "explica", "celebrar": "celebra", "celebrando": "celebra", "pensar": "piensa", "pensando": "piensa", "protegerse": "se_protege", "en_jarras": "en_jarras"}      # como acción del JSON


def _se_frota(t, d): c = 0.10 * np.sin(2 * np.pi * 1.5 * t); o = np.ones_like(t); return {"R": (np.stack([-0.20 * o, -0.30 * o, -1.0 * o], 1), np.stack([0.62 * o, -0.95 * o, 0.10 + c], 1), 25), "L": (np.stack([0.20 * o, -0.34 * o, -1.0 * o], 1), np.stack([-0.62 * o, -0.95 * o, 0.02 - c], 1), -25)}
def _brazos_cruzados(t, d): o = np.ones_like(t); return {"R": (np.stack([-0.24 * o, -0.42 * o, -1.0 * o], 1), np.stack([0.92 * o, -0.42 * o, 0.20 * o], 1), 20), "L": (np.stack([0.24 * o, -0.52 * o, -1.0 * o], 1), np.stack([-0.92 * o, -0.52 * o, 0.10 * o], 1), -20)}
FORMA = {"señala": (0.10, 4.3, 3.6, 3.2, 3.4)}      # cómo quedan los dedos en un gesto, del índice al pulgar, respecto a la mano suelta (1): 0, estirado; 4, cerrado
GESTOS |= {"se_frota": _se_frota, "cruza_los_brazos": _brazos_cruzados}; GESTO_DE |= {"frotarse_las_manos": "se_frota", "cruzar_los_brazos": "cruza_los_brazos", "brazos_cruzados": "cruza_los_brazos"}

GESTOS |= {k: d["f"] for k, d in CV.CONVERSA.items()}; GESTO_DE |= CV.DEL_JSON      # los de una conversación, en conversa.py


# ---- lo que hace el cuerpo sin querer
def _tiembla(n, semilla): az = np.random.default_rng(abs(int(semilla)) + 400); x = alisa(az.normal(0, 1, n), 0.8); x = x - alisa(x, 4); return x / max(1e-6, x.std())      # un temblor fino, de unas siete veces por segundo


def _vistazos(n, semilla, A):
    """Grados de cabeza por fotograma: los vistazos a los lados de quien está inquieto y, aparte, cuando se vuelve a mirar atrás."""
    az = np.random.default_rng(semilla + 77); vis, sob = np.zeros(n), np.zeros(n); i, lado = az.uniform(0.2, 0.7) * FPS, az.choice([-1, 1])
    if A["vistazos"].any():
        while i < n: q = int(i); vis[q:] = lado * az.uniform(16, 40) * (az.random() > 0.25); lado = -lado if az.random() < 0.75 else lado; i += az.uniform(0.55, 1.5) * FPS      # de golpe a un sitio, un momento, y a otro
    i = az.uniform(0.6, 1.1) * FPS
    if A["atras"].any():
        while i < n: q, d = int(i), int(az.uniform(0.55, 0.85) * FPS); sob[q:q + d] = az.choice([-1, 1]) * az.uniform(72, 88); vis[q:q + d] = 0; i += d + az.uniform(1.3, 2.4) * FPS
    return alisa(vis, 2.2) * np.minimum(1.2, A["vistazos"]), alisa(sob, 2.8) * np.minimum(1.0, A["atras"])


# ---- sentarse
BAJO = 0.22      # más bajo que esto (para 1,70 m), sentarse es sentarse en el suelo: con las rodillas en alto o, con falda, sobre los talones
ESPINILLA = (0.095, 0.25, 0.42, 0.55), (46.0, 25.0, 4.0, -3.0)      # según a qué altura le queda la cadera, lo que se echan los pies por delante de las rodillas, en grados: en una silla caen a plomo; en el suelo, lejos
TALONES = dict(cadera=(-0.03, 0.235), tobillo=(0.012, 0.066), gira=(78.0, 158.0))      # sentada sobre los talones: dónde queda la cadera y dónde el tobillo (atrás, a qué altura), y lo que gira el pie: primero de puntillas y luego con el empeine en el suelo


def _asiento(c, alto):
    """Cómo quedan las piernas de quien se sienta a esa altura (N,), con los pies donde estaban: cuánto más atrás que los tobillos le va la cadera, a qué altura le queda y lo que se le quedan los pies en el aire si no le llegan al suelo. Cuanto más bajo, más lejos los pies y más altas las rodillas."""
    H = alto + 0.095 * c.k; g = np.radians(np.interp(H / c.k, *ESPINILLA)); z = c.tobillo[2] + c.espinilla * np.cos(g); s = np.clip((z - H) / c.muslo, -0.22, 0.96); return c.muslo * np.sqrt(1 - s * s) + c.espinilla * np.sin(g), H, np.maximum(0.0, H + s * c.muslo - z)


def _rodilla(c, J, T, g):
    """Dónde queda la rodilla con esa cadera y ese tobillo, si apunta a `g` grados (0, hacia delante con la pierna a plomo; con la pierna tendida hacia delante, hacia arriba: como la lleva Rigify)."""
    d = T - J; L = np.maximum(1e-6, np.linalg.norm(d, axis=1)); u = d / L[:, None]; Lc = np.clip(L, 0.05, 0.999 * c.pierna); x = (c.muslo ** 2 - c.espinilla ** 2 + Lc ** 2) / (2 * Lc); g = np.radians(g) + 0 * L; fw = np.einsum("nij,nj->ni", _lleva(np.array([0, 0, -1.0]), u), np.stack([np.sin(g), -np.cos(g), 0 * g], 1)); return J + u * x[:, None] + _une(fw) * np.sqrt(np.maximum(1e-8, c.muslo ** 2 - x ** 2))[:, None]


def _lleva_la_mano(c, l, H, Rp, W, F, N, tope=52.0, codo=(0.40, 0.90, -0.70)):
    """El brazo que pone la mano `l` en `W` (N, 3), con los dedos hacia `F` y la palma hacia `N`, desde el hombro `H` y con el pecho girado `Rp`. Devuelve, respecto al pecho, hacia dónde van el brazo y el antebrazo, lo que gira este, y el giro de la mano (eje, grados)."""
    es = np.array([1.0 if l == "L" else -1.0, 1, 1]); a = c.arriba; h0, c0, m0, f0, n0 = (a[q] * es for q in ("hombro", "codo", "muneca", "dedos", "palma")); br, an = np.linalg.norm(c0 - h0), np.linalg.norm(m0 - c0); al = lambda v: np.einsum("nji,nj->ni", Rp, v)
    d = al(W - H); L = np.maximum(1e-6, np.linalg.norm(d, axis=1)); u = d / L[:, None]; Lc = np.clip(L, 0.34 * (br + an), 0.985 * (br + an)); x = (br ** 2 - an ** 2 + Lc ** 2) / (2 * Lc); ba = _une(np.array(codo) * es); p = _une(ba - (u @ ba)[:, None] * u); A = _une(u * x[:, None] + p * np.sqrt(np.maximum(1e-8, br ** 2 - x ** 2))[:, None]); B = _une(u * Lc[:, None] - A * br)
    Q1 = _lleva(_une(c0 - h0), A); X = Q1 @ _lleva(_une(m0 - c0), np.einsum("nji,nj->ni", Q1, B)); Nc, Fc = _une(al(N)), al(F); q = np.einsum("nij,j->ni", X, n0); de = lambda v: v - (v * B).sum(1, keepdims=True) * B; q, w = de(q), de(Nc); tw = np.degrees(np.unwrap(np.arctan2((np.cross(q, w) * B).sum(1), (q * w).sum(1)))); tw = np.clip(tw - 360 * np.round(tw.mean() / 360), -105, 105)
    Fc = _une(Fc - (Fc * Nc).sum(1, keepdims=True) * Nc); M_ = np.stack([Fc, Nc, np.cross(Fc, Nc)], 2) @ np.stack([f0, n0, np.cross(f0, n0)], 1).T; D = np.einsum("nji,njk->nik", _eje(B, tw) @ X, M_); g = np.degrees(np.arccos(np.clip((np.trace(D, axis1=1, axis2=2) - 1) / 2, -1, 1))); e = _une(np.stack([D[:, 2, 1] - D[:, 1, 2], D[:, 0, 2] - D[:, 2, 0], D[:, 1, 0] - D[:, 0, 1]], 1) + 1e-9); return A, B, tw, e, np.minimum(g, tope)


def _a_un_sitio(c, l, H, Rp, W, F, N, en, BR, posa, plana=0.0, **mas):
    """La mano `l` a un sitio, de 0 a 1 según `en`, por encima de lo que estuviera haciendo: cambia `BR` y `posa` ([eje, grados, cuánto, cuánto de plana])."""
    A, B, tw, e, g = _lleva_la_mano(c, l, H, Rp, W, F, N, **mas); u = en[:, None]; BR[l] = [BR[l][0] * (1 - u) + A * u, BR[l][1] * (1 - u) + B * u, BR[l][2] * (1 - en) + tw * en]; e0, g0, w0, p0 = posa.get(l) or (e, 0 * en, 0 * en, 0 * en); v = e0 * (g0 * (1 - en))[:, None] + e * (g * en)[:, None]; posa[l] = [_une(v + 1e-9), np.linalg.norm(v, axis=1), np.maximum(w0 * (1 - en), en), p0 * (1 - en) + plana * en]


def _los_pies(c, P, g, ya, dob, ap, se, uz, cue, tal, T, semilla):
    """Los pies de quien se sienta: si no le llegan al suelo, de puntillas o colgando y columpiándose un poco; sobre los talones, primero de puntillas y luego con el empeine en el suelo. Los de los demás no se mueven."""
    k = c.k; az = np.random.default_rng(int(semilla) + 555); cu = uz * cue * (1 - tal); al = suave(0.06 * k, 0.11 * k, cue); th = np.radians(7.0 * np.sin(2 * np.pi * (az.uniform(0.40, 0.60) * T + az.random()))) * al * uz * (1 - tal); f = _hacia(ya).T; P = P.copy(); P[:, 2] += cu + c.espinilla * (1 - np.cos(th)); P[:, :2] += f * (c.espinilla * np.sin(th))[:, None]; g = g - np.degrees(np.arcsin(np.clip(cu / (0.125 * k), 0, 0.55))) * (1 - 0.45 * al) + np.degrees(th)
    if tal.any():
        a, b = suave(0.12, 0.68, se) * tal, suave(0.60, 1, se) * tal; g1, g2 = TALONES["gira"]; v = c.bola - np.einsum("nij,j->ni", _rot("x", g1 * a), c.bola); y = np.stack([0 * a, 0 * a + TALONES["tobillo"][0] * k, 0 * a + TALONES["tobillo"][1] * k - c.tobillo[2]], 1); P = P + np.einsum("nij,nj->ni", _rot("z", ya), v * (1 - b[:, None]) + y * b[:, None]); g = g - g1 * a - (g2 - g1) * b; dob = dob - g1 * a * (1 - b)
    return P, g, dob, ap & (cu < 0.004) & (tal * se < 0.05)


def _queda(reposa, l, W, F, N, w):
    """Apunta que esa mano está `w` (0 a 1) en un sitio fijo: ahí la clava después agarrado.Reposa, porque llevada por los ángulos del brazo se queda a uno o dos centímetros y se mueve al respirar."""
    W, F, N = (np.broadcast_to(np.asarray(x, float), (len(w), 3)).copy() for x in (W, F, N)); a = reposa.get(l)
    if a is None: reposa[l] = [W, F, N, np.array(w, float)]; return
    m = w > a[3]; [x.__setitem__(m, y[m]) for x, y in zip(a, (W, F, N))]; a[3] = np.maximum(a[3], w)


def _las_manos(c, Q, se, bajo, K, J, tor, Rt, Rp, Rm, Rc, BR, dedos, tendida, reposa, ocupadas=False):
    """Las manos de quien se sienta, a donde descansan. Cambia los brazos (`BR`) y los dedos, y devuelve {lado: [eje, grados, cuánto, cuánto de plana]} con el giro de cada mano. Unos las dejan en los muslos y otros, juntas en el regazo."""
    a = c.arriba; k = c.k; w = suave(0.45, 1.0, se); az = np.random.default_rng(Q["semilla"] + 321); suelta = az.random(); r = {}; de = lambda R, v: np.einsum("nij,...j->ni", R, v) if np.ndim(v) == 1 else np.einsum("nij,nj->ni", R, v); me = float(Q["mesa"].max()); pone = CV.en_la_mesa(Q.get("manos"), Q["semilla"], ocupadas)[1] if me else None
    for l in "LR":
        zs = az.uniform(0.54, 0.66); es = np.array([1.0 if l == "L" else -1.0, 1, 1]); p = a["pecho"] + de(Rm, a["esp"] - a["pecho"]) + de(Rc, a["hombro"] * es - a["esp"]); H = a["torso"] + tor[1] + de(Rt, p - a["torso"]); modo = "mesa" if me else "rodillas" if (bajo * (se > 0.02)).any() and not c.falda else "muslos" if suelta < 0.6 else "regazo"
        largo = 0.88 * (np.linalg.norm(a["codo"] - a["hombro"]) + np.linalg.norm(a["muneca"] - a["codo"])); zs = next((z for z in (zs, 0.90 * zs, 0.80 * zs, 0.70 * zs) if np.linalg.norm(_reposan(c, l, J, K, k, modo, Q["mesa"], z)[0] - H, axis=1)[int(se.argmax())] < largo), 0.62 * zs) if modo == "muslos" else zs      # sin estirar el brazo para llegar
        sitio = _reposan(c, l, J, K, k, modo, Q["mesa"], zs, pone)
        if me and (ya := w > 0.98).any(): sitio = (np.median(sitio[0][ya], 0) + 0 * sitio[0], *sitio[1:]); _queda(reposa, l, *sitio, w)
        A, B, tw, e, g = _lleva_la_mano(c, l, H, Rp, *sitio, **({"tope": 75.0, "codo": (0.75, 0.45, -0.45)} if me else {})); u = w[:, None]; BR[l] = [BR[l][0] * (1 - u) + A * u, BR[l][1] * (1 - u) + B * u, BR[l][2] * (1 - w) + tw * w]; dedos[l] = [x * (1 - w) + {"muslos": 0.45, "mesa": 0.55, "regazo": 0.8, "rodillas": 1.5}[modo] * w for x in dedos[l]]; r[l] = [e, g * w, w, w * (modo == "mesa")]; me and tendida.__setitem__(l, pone[l][3])
    return r


def _reposan(c, l, J, K, k, modo, mesa, zs, pone=None):
    """Dónde descansa cada mano de quien está sentado: en los muslos, juntas en el regazo, por delante de las rodillas o encima de la mesa. `J`, `K`: {lado: cadera}, {lado: rodilla}. `pone`: lo que da `conversa.en_la_mesa`. Devuelve (muñeca, dedos, palma)."""
    s = 1 if l == "L" else -1; n = len(J[l]); fijo = lambda *v: np.tile(np.array(v, float), (n, 1)); u = _une(K[l] - J[l]); up = _une(np.cross(np.cross(u, [0, 0, 1.0]), u)) if modo != "rodillas" else None; r = (c.grueso or 0.088 * k) + 0.032 * k
    if modo == "mesa": W, F, N, _ = pone[l]; return np.stack([0 * mesa + W[0] * k, 0.5 * (J["L"] + J["R"])[:, 1] + (W[1] - CV.LEJOS) * k, mesa + W[2] * k], 1), fijo(*F), fijo(*N)
    if modo == "rodillas": return K[l] + [-s * 0.055 * k, -0.115 * k, -0.085 * k], fijo(-0.93 * s, -0.10, -0.32), fijo(0, 1.0, -0.10)      # cogidas por delante de las espinillas
    if modo == "regazo": m = J[l] + u * (0.44 * c.muslo); m[:, 0] = s * 0.058 * k; return m + up * (r - 0.012 * k + 0.026 * k * (l == "R")), fijo(-0.80 * s, -0.60, -0.06), -up
    return J[l] + u * (zs * c.muslo) + up * r + [s * 0.006 * k, 0, 0], _une(u + [-0.24 * s, 0, 0]), -up


# ---- todo el cuerpo
def cuerpo_entero(Q, c, suelo=lambda t, x, y: 0.0, mira=(), gestos=(), cabeceo=None, lleva=(), dice=()):
    """De un plan, los giros y sitios de cada mando por fotograma. `mira`: (segundo, punto (x, y, z) | (giro, sube) | None[, cuánto de la
    mirada hace la cabeza, de 0 a 1; el resto, los ojos]). `gestos`: (nombre, desde, dura[, punto | {mano, fuerza, ritmo, a, en}]). `lleva`: las manos ocupadas («L», «R»). `dice`: sus palabras con su tiempo: las manos van con ellas (conversa.py)."""
    fase, corre, pies = pisadas(Q, c); n = len(fase); n0, N = Q["n0"], Q["N"]; T = (np.arange(n) - n0) / FPS; k, A = c.k, Q["animo"]; v = Q["v"]; ade, lat, atr = Q["mezcla"]; sl = Q["lat"] * lat; va = ade - 0.7 * atr      # `va`: adelante o atrás, que es lo que mece brazos y cadera
    act = alisa(np.clip(v / ((1.15 * ade + 0.50 * lat + 0.80 * atr) * np.sqrt(k)), 0, 1.15), 3); r = alisa(corre, 3); w = 2 * np.pi * fase; az = np.random.default_rng(Q["semilla"] + 9); S = c.k
    ruido = lambda hz, s: alisa(az.normal(0, 1, n), FPS / hz / 5) * s / max(1e-6, alisa(az.normal(0, 1, 4000), FPS / hz / 5).std()); quieto = 1 - np.clip(act, 0, 1); t = T; ho = Q.get("honda", np.zeros(n)) / c.alto; hon = suave(0.12, 0.45, ho)      # `hon`: cuánto estorba el agua, de 0 (seco) a 1 (por el muslo)
    # el sitio, el rumbo y el suelo que pisa
    raiz = np.concatenate([Q["p"], alisa(np.array([suelo(a, *q) for a, q in zip(T, Q["p"])], float), 3)[:, None] + Q["alza"][:, None]], 1); h = Q["h"]; Rh = _rot("z", h); ac = alisa(np.gradient(v * Q["fre"]) * FPS, 4); al = alisa(np.gradient(v * Q["lat"]) * FPS, 4); om = alisa(np.gradient(h) * FPS, 4)
    # la cadera y el tronco
    gi = -(5.0 + 3.0 * r) * act * va * np.cos(w) + 10 * act * sl; la = -(4.6 - 1.5 * r) * A["cadera"] * act * (1 - 0.5 * lat) * (1 + 0.6 * hon) * np.sin(w + 0.63) + quieto * (1.6 * np.sin(2 * np.pi * t / 7.3) + ruido(0.2, 0.4)); lado = 0.019 * S * act * (1 - lat) * np.sin(w - 0.38) * (1 - 0.5 * r) + quieto * S * 0.012 * np.sin(2 * np.pi * t / 7.3 + 0.2)
    onda = act * (1 - lat) * S * A["rebote"] * ((1 - r) * 0.017 * np.cos(2 * w - 4 * np.pi * 0.31) + r * 0.026 * np.cos(2 * w - 4 * np.pi * 0.40)); ag, se = Q["agacha"], np.clip(Q["sienta"], 0, 1); aire = suave(0, 0.02, Q["alza"]); sen = bool(se.any()); la, lado = la - quieto * se * (1.6 * np.sin(2 * np.pi * t / 7.3)), lado - quieto * se * S * 0.012 * np.sin(2 * np.pi * t / 7.3 + 0.2)      # sentado, no cambia el peso de pie
    bajo = (Q["asiento"] < BAJO * S) * 1.0; tal = bajo * bool(c.falda); uz, uy = se + bajo * (suave(0, 0.8, se) - se), se + bajo * (suave(0.3, 1, se) - se); ats, als, cue = _asiento(c, Q["asiento"]); ats, als, cue = (np.where(tal > 0, x, y) for x, y in ((TALONES["cadera"][0] * S, ats), (TALONES["cadera"][1] * S, als), (0.0, cue)))      # al suelo se baja primero en cuclillas y luego se echa atrás
    delante = 1.5 * act * (1 - r) * va + 7.0 * r + np.clip(ac * 1.2, -4, 2 - 0.5 * r) + 0.6 * np.sin(2 * w + 0.8) * act + 26 * ag + 30 * np.sin(np.pi * se) + se * (-5 + 14 * bajo - 6 * tal + 9 * (Q["mesa"] > 0)) + 6 * hon * act; cur = A["pecho"] * (1 - 0.5 * r) + 14 * ag + se * (5 + 13 * bajo - 11 * tal)
    resp = np.sin(2 * np.pi * t / 3.7) * (1 + 0.8 * r); inclina = -np.clip(om * v * 0.018, -9, 9) + np.clip(1.4 * al, -4, 4); inclina = inclina - np.clip(5 * hon * np.einsum("nji,nj->ni", Rh[:, :2, :2], Q["corriente"])[:, 0], -7, 7) if "corriente" in Q else inclina      # (y dentro de una corriente, contra ella) corriendo, el tronco se inclina entero desde la cadera; al salir de lado, hacia ese lado
    atras = S * 0.20 * ag + uy * ats; Rt = _rot("y", inclina) @ _rot("x", delante)
    # los pies, en el sistema de la persona
    M = {}; tob, apo = [], []; sitios, pol, cad = {}, {}, {}
    for e, (l, pie) in enumerate(zip("LR", pies)):
        cL = Cuerpo.__new__(Cuerpo); cL.__dict__ = dict(c.__dict__); m = np.array([1 if e == 0 else -1, 1, 1]); cL.cadera, cL.tobillo, cL.bola, cL.talon = c.cadera * m, c.tobillo * m, c.bola * m, c.talon * m
        P, g, ya, dob, ap = recorrido(pie, pies[1 - e], fase, corre, cL, suelo, T, 0.15 * k * suave(0.01, 0.07, ho) * suave(0.42, 0.18, ho)); P[:, :2] += Q["salto"]; P[:, 2] += Q["alza"] * 1.0 + Q["encoge"] * 0.22 * S; g = g - 38 * aire * np.sin(np.pi * np.clip(Q["encoge"], 0, 1) * 0.5); P, g, dob, ap = _los_pies(cL, P, g, ya, dob, ap, se, uz, cue, tal, T, e + Q["semilla"]) if sen else (P, g, dob, ap); q = np.einsum("nji,nj->ni", Rh, P - raiz); q[:, 1] += Q["encoge"] * 0.10 * S; tob.append(q); apo.append(ap); sitios[l] = (P, ap)
        R = _rot("z", ya - h) @ _rot("x", -g); M["foot_ik." + l] = (R, q - cL.tobillo); M["toe_ik." + l] = (_rot("x", dob), None); m = 1 if e == 0 else -1; pol[l] = 0.5 * (ya - h) + m * se * (0 if c.falda else 3 + Q["semilla"] % 8); M["_rodilla." + l] = -(pol[l] - m * c.rodilla)      # la rodilla, hacia donde va el pie; sentado, unos las abren más que otros
    gi = gi + 13 * lat * Q["cruza"] * act * np.clip(alisa(tob[0][:, 1] - tob[1][:, 1], 2) / (0.25 * S), -1, 1); Rc = _rot("z", gi) @ _rot("y", la)      # al cruzar, la cadera sigue al pie que va delante
    # la altura de la cadera: la que dejan las piernas apoyadas sin estirarse del todo, sin tirones
    eje = c.eje; caderas = []; tope = np.full(n, 9.0); donde = {}
    for e in (0, 1): j = c.cadera * [1 if e == 0 else -1, 1, 1]; q = np.einsum("nij,nj->ni", Rc, np.broadcast_to(j - eje, (n, 3))) + eje; caderas.append(q); d = tob[e][:, :2] - q[:, :2] - np.stack([lado, atras], 1); L = c.pierna * PISA["estira"]; al = np.sqrt(np.maximum(0.05, L * L - (d ** 2).sum(1))) + tob[e][:, 2] - q[:, 2]; tope = np.minimum(tope, np.where(apo[e], al, 9.0))
    sube = (0.004 + PISA["vuela"] * alisa(suave(2.2, 3.6, v / np.sqrt(k)), 4)) * S; lim = np.minimum(tope, sube) - onda; V = 2; mn = np.min([np.roll(np.pad(lim, V, "edge"), x)[V:-V] for x in range(-V, V + 1)], axis=0); z = alisa(mn, 2.2) + onda - S * 0.002 * r - A["baja"] * (1 - 0.7 * r) * S - 0.42 * c.pierna * ag; z = z * (1 - uz) + uz * (als - c.cadera[2])
    base = np.array([0, 0.002, c.eje[2] - 0.096 * S]); tor = np.stack([lado, atras + 0.02 * S * r, z], 1)
    for e, l in enumerate("LR"):                               # y si el pie se queda lejos de la cadera, se acerca: la pierna no da más de sí
        cad[l] = j = np.einsum("nij,nj->ni", Rt, caderas[e] - base) + base + tor; donde[l] = raiz + np.einsum("nij,nj->ni", Rh, j); q = tob[e] - j; D = np.linalg.norm(q, axis=1); tierra = np.flatnonzero(apo[e]); lejos = np.clip(np.abs(np.arange(n)[:, None] - tierra[None]).min(1) / 3, 0, 1) if len(tierra) else np.ones(n); d0, d1 = 0.91 * c.pierna, 0.997 * c.pierna; so = np.maximum(0, D - np.where(D > d0, d0 + (d1 - d0) * (1 - np.exp(-np.maximum(0, D - d0) / (d1 - d0))), D)) * lejos; so = np.maximum(so, D - d1)      # en el aire se estira poco a poco, sin quedarse tiesa; cerca del suelo, justo a su sitio
        m = -q / D[:, None] * so[:, None]; tob[e] = tob[e] + m; M["foot_ik." + l] = (M["foot_ik." + l][0], M["foot_ik." + l][1] + m)
    M["torso"] = (Rt, np.stack([lado, atras + 0.02 * S * r, z], 1)); M["hips"] = (Rc, None); bu = np.stack([1.0 * act * np.sin(w + 0.63), 0 * w, 0 * w], 1)
    vz, sob = _vistazos(n, Q["semilla"], A)
    gp = (6.5 + 7 * r) * act * va * np.cos(w - 0.15) + 0.20 * sob; cy, cx = 2.2 * act * np.sin(w + 0.63) - 0.7 * la * quieto + bu[:, 0], cur - 0.7 * resp; M["chest"] = (_rot("z", gp) @ _rot("y", cy) @ _rot("x", cx), None); Rp = Rt @ M["chest"][0]; [M.__setitem__("shoulder." + l, (_rot("y", -s0 * (A["hombros"] + 0.6 * resp)), None)) for l, s0 in (("L", 1), ("R", -1))]
    # los brazos, respecto al pecho; `B`: cuánto abren
    vaiven = np.clip(v / (1.25 * np.sqrt(k)), 0, 1.25) * A["brazos"]; vaiven = alisa(vaiven, 5); var = 1 + ruido(0.35, 0.05); BR = {}
    tarde = lambda x, q: np.interp(np.arange(n) - q, np.arange(n), x); mano, dedos = {}, {}      # lo que cuelga llega tarde: la muñeca al antebrazo, y los dedos a la muñeca
    for l, s0 in (("L", 1), ("R", -1)):
        c0 = -s0 * np.cos(w - 0.20); c1 = -s0 * np.cos(w - 0.55); libre = 0.0 if l in lleva else 1.0; mece = va * (1 - 0.75 * lat) * libre; contra = np.clip(0.5 - 0.5 * s0 * Q["lat"], 0, 1); amp = (17 + 15 * r) * np.minimum(vaiven, 1.35 - 0.25 * r) * var * mece * (1 + 0.2 * hon); th = amp * c0 + 4 * act - 13 * r + 2.0 * quieto * np.sin(2 * np.pi * t / 5.1 + s0) - 0.6 * delante * (1 - r) - 0.5 * cur * (1 - r); cod = (14 + 5 * quieto) * (1 - r) + 84 * r + (10 + 2 * r) * vaiven * (c1 * 0.9 * mece + 0.35) + 9 * act * lat + A["codo"] * (1 - 0.6 * r) + 26 * hon * libre; ab = 9 + A["abre"] + 5 * r + 20 * hon * libre + 1.5 * resp + libre * act * lat * (4 + 7 * contra + 2.5 * np.sin(w + 0.6)); dentro = 3 + 21 * r
        th = th + 20 * se + 30 * ag + 40 * aire * Q["encoge"] - 55 * ag * aire; cod = cod + 36 * se + 22 * ag; a1, a2 = np.radians(th), np.radians(th + cod); b1, b2 = np.radians(ab), np.radians(ab - dentro - 7 * se)
        mu = 8 * vaiven * mece * c1 + 5 * libre + quieto * ruido(0.25, 1.5) + A["tiembla"] * _tiembla(n, Q["semilla"] + s0) * 3.0; mano[l] = tarde(mu, 1.5); dedos[l] = [tarde(1 - 0.24 * libre * np.minimum(vaiven, 1) * va * (1 - 0.5 * lat) * c1 + ruido(0.3, 0.05), 3 + 0.35 * q) for q in range(5)]
        BR[l] = [np.stack([s0 * np.sin(b1), -np.sin(a1) * np.cos(b1), -np.cos(a1) * np.cos(b1)], 1), np.stack([s0 * np.sin(b2), -np.sin(a2) * np.cos(b2), -np.cos(a2) * np.cos(b2)], 1), np.full(n, s0 * 4.0)]
    cierra = (1 + 1.9 * r) * (1 + (A["puno"] - 1) * (1 - 0.6 * r)); avisos = list(Q.get("avisos") or []); tendida, reposa = {}, {}; posa = _las_manos(c, Q, se, bajo, {l: _rodilla(c, cad[l], tob[e], pol[l]) for e, l in enumerate("LR")}, cad, M["torso"], Rt, Rp, _rot("z", gp / 2) @ _rot("y", cy / 2) @ _rot("x", cx / 2), M["chest"][0], BR, dedos, tendida, reposa, bool(lleva) or any(x[0] not in ("apoya", "muestra") for x in gestos)) if sen and c.arriba else {}
    Rm_ = _rot("z", gp / 2) @ _rot("y", cy / 2) @ _rot("x", cx / 2); a_ = c.arriba; de_ = lambda R, v: np.einsum("nij,...j->ni", R, v); del_pecho = lambda p: a_["torso"] + M["torso"][1] + np.einsum("nij,nj->ni", Rt, a_["pecho"] + de_(Rm_, a_["esp"] - a_["pecho"]) + de_(M["chest"][0], np.asarray(p) - a_["esp"]) - a_["torso"])      # dónde queda un punto del pecho en reposo
    for nom, t0, dur, *res in gestos:
        if nom not in GESTOS: raise ValueError(f"no conozco el gesto «{nom}»; hay: {', '.join(GESTOS)}")
        en = suave(t0, t0 + 0.42, t) * suave(t0 + dur, t0 + dur - 0.45, t); como = CV.como(res)
        if nom == "muestra":                                   # lo hace con lo que lleva: agarrado.py
            if not lleva: avisos.append("«muestra» es enseñar lo que se tiene en la mano, y no tiene nada")
            continue
        if nom == "apoya":                                     # las palmas, en una mesa o un mostrador: el brazo las lleva a su sitio
            z = como.get("en"); pone = CV.en_la_mesa(como.get("postura") or "planas", Q["semilla"])[1]
            if sen and float(Q["mesa"].max()): continue      # sentado a una mesa ya las tiene ahí
            if not isinstance(z, (int, float)) or c.arriba is None: avisos.append(f"«apoya» necesita saber a qué altura: `en`, en metros{f' (no encuentro «{z}»)' if z else ''}"); continue
            for l in como["mano"] or "LR":
                if l in lleva: continue
                s0 = 1 if l == "L" else -1; es = np.array([s0, 1, 1]); H = del_pecho(a_["hombro"] * es); w0, dd, pa, tendida[l] = pone[l]; W = np.stack([0 * t + (w0[0] + 0.045 * s0 * (como.get("postura") in (None, "planas"))) * k, 0 * t + (w0[1] - 0.29) * k, 0 * t + z - raiz[:, 2] + w0[2] * k], 1); largo = np.linalg.norm(a_["codo"] - a_["hombro"]) + np.linalg.norm(a_["muneca"] - a_["codo"]); falta = float((np.linalg.norm(W - H, axis=1) - 0.985 * largo).max())
                if falta > 0.005 and l == (como["mano"] or "LR")[0]: avisos.append(f"«apoya»: a {z:.2f} m de alto le faltan {100 * falta:.0f} cm de brazo; de pie, un mostrador (0,95 m o más), o siéntalo")
                _queda(reposa, l, W, dd, pa, en); _a_un_sitio(c, l, H, Rp, W, np.tile(dd, (n, 1)), np.tile(pa, (n, 1)), en, BR, posa, 1.0, tope=75.0)
            continue
        if nom == "mano_al_pecho" and a_ is not None:          # hasta tocarse, con el cuerpo y la ropa que tiene
            for l in [l for l in (como["mano"] if como["mano"] in ("L", "R") else "R") if l not in lleva] or [l for l in "LR" if l not in lleva][:1]:
                W, dd, pa, codo = CV.al_pecho(a_, l, c.k, c.frente() if c.frente else None); fijo = lambda v: np.einsum("nij,j->ni", Rp, v); _queda(reposa, l, del_pecho(W), fijo(dd), fijo(pa), en); _a_un_sitio(c, l, del_pecho(a_["hombro"] * [1 if l == "L" else -1, 1, 1]), Rp, del_pecho(W), fijo(dd), fijo(pa), en, BR, posa, tope=60.0, codo=codo); dedos[l] = [y * (1 - en) + z * en for y, z in zip(dedos[l], (0.45, 0.45, 0.5, 0.6, 0.4))]; mano[l] = mano[l] * (1 - en)
            continue
        en = en * min(1.0, como["fuerza"] + 0.25)
        if nom == "señala":
            q = np.array(como["a"], float); m = np.einsum("nji,nj->ni", Rh, q - raiz); izq = np.median(m[en > 0.5][:, 0]) > 0.1 if (en > 0.5).any() else False; izq = como["mano"] == "L" if como["mano"] in ("L", "R") else izq; l = "L" if izq else "R"; s0 = 1 if izq else -1; m = m - [0.17 * S * s0, 0, 1.30 * S]; g = np.arctan2(m[:, 0] * s0, -m[:, 1]); L = np.hypot(m[:, 0], m[:, 1]); atras_ = float(np.degrees(np.median(g[en > 0.5]))) if (en > 0.5).any() else 0.0; g = np.clip(g, -0.7, 1.65); m[:, 0], m[:, 1] = s0 * L * np.sin(g), -L * np.cos(g)      # un brazo no señala hacia atrás: se queda en el costado
            if atras_ > 115: avisos.append(f"lo que señala queda a su espalda ({atras_:.0f}° de donde mira): el brazo se queda en el costado, y quizá no se vea. Gíralo antes, o señala algo que tenga delante")
            d = np.einsum("nji,nj->ni", Rp, _une(m)); G = {l: (d + [0, 0, -0.10], d, 0)}
        else:
            G = GESTOS[nom](t - t0, dur, {**como, "golpes": [x - t0 for x in CV.golpes(dice, t0, t0 + dur)]}) if nom in CV.CONVERSA else GESTOS[nom](t - t0, dur)
            G = CV.que_mano(G, como, lleva) if nom in CV.CONVERSA or como["mano"] or set(G) == {"R"} and "R" in lleva and "L" not in lleva else G      # con la derecha ocupada, saluda con la otra
            if "hombros" in G: ho_ = G.pop("hombros") * en; [M.__setitem__("shoulder." + l, (M["shoulder." + l][0] @ _rot("y", -s0 * ho_), None)) for l, s0 in (("L", 1), ("R", -1))]
        for l, x in G.items():                                 # los dedos que pide el gesto
            if q := x[3] if len(x) > 3 else FORMA.get(nom): dedos[l] = [y * (1 - en) + np.asarray(z) * en for y, z in zip(dedos[l], q)]; mano[l] = mano[l] * (1 - en)
        G = {l: x[:3] for l, x in G.items()}
        for l, (a, b, tw) in G.items(): e = en[:, None]; BR[l][0] = BR[l][0] * (1 - e) + _une(a) * e; BR[l][1] = BR[l][1] * (1 - e) + _une(b) * e; BR[l][2] = BR[l][2] * (1 - en) + tw * en; l in posa and [posa[l].__setitem__(q, posa[l][q] * (1 - en)) for q in (1, 2, 3)]; l in reposa and reposa[l].__setitem__(3, reposa[l][3] * (1 - en))      # si estaban en la mesa, se levantan
    M["_brazos"] = {l: (_une(alisa(a, 1.2)), _une(alisa(b, 1.6)), tw) for l, (a, b, tw) in BR.items()}; M["_mano"] = {l: _eje(posa[l][0], posa[l][1]) @ _rot("x", -v * (1 - posa[l][2])) if l in posa else v for l, v in mano.items()}; M["_dedos"] = {l: np.stack(q, 1) for l, q in dedos.items()}
    # la cabeza: va estable por su cuenta (Rigify la deja mirando al frente) y mira a donde se le diga
    gz, gx = np.zeros(n), np.zeros(n); oj = np.array([0, -0.08, 0.93 * c.alto / k]) * k; cl = sorted(mira, key=lambda q: q[0]) if mira else []; val = [np.zeros((n, 2))]; cuanto = np.full(n, -1.0)
    for t0, q, *x in cl:
        e = suave(t0, t0 + 0.42, t); cuanto = cuanto * (1 - e) + (x[0] if x else -1.0) * e
        if q is None: val.append(np.zeros((n, 2)))
        elif len(q) == 2: val.append(np.broadcast_to(np.array([q[0], q[1]], float), (n, 2)))
        else: d = np.einsum("nji,nj->ni", Rh, np.array(q, float) - raiz) - oj - np.stack([0 * z, 0 * z, z], 1); val.append(np.stack([np.degrees(np.arctan2(d[:, 0], -d[:, 1])), np.degrees(np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1])))], 1))
    o = val[0].copy(); ojos = val[0].copy()
    for (t0, *_), q in zip(cl, val[1:]): e = suave(t0, t0 + 0.42, t)[:, None]; eo = suave(t0 - 0.06, t0 + 0.08, t)[:, None]; o = o * (1 - e) + q * e; ojos = ojos * (1 - eo) + q * eo      # los ojos llegan antes que la cabeza
    # quieta, la cabeza hace casi toda la mirada. En marcha, un 40 %, y el resto los ojos; si el punto queda tan de lado que los ojos no llegan, pone lo que falte
    parte = lambda x, a, b: np.where(cuanto >= 0, x * np.maximum(cuanto, 0), x * a * quieto + (1 - quieto) * np.sign(x) * np.maximum(0.4 * np.abs(x), np.abs(x) - b)); cab = np.stack([np.clip(parte(o[:, 0], 0.82, 20), -72, 72), np.clip(parte(o[:, 1], 0.75, 12), -35, 32)], 1)
    # mira antes de moverse: va 4 fotogramas por delante del giro del cuerpo, y al salir de lado o hacia atrás echa un vistazo hacia allí
    antes = lambda x, q=4: np.interp(np.arange(n) + q, np.arange(n), x); adel = alisa(np.clip(antes(h) - h, -40, 40), 1.5); va_a = antes(np.clip(v / (0.5 * np.sqrt(k)), 0, 1) * (sl + 0.5 * atr * np.sign(Q["lat"] + 1e-3))); lento = np.zeros(n)
    for i in range(1, n): lento[i] = lento[i - 1] + (va_a[i] - lento[i - 1]) / (0.55 * FPS)
    vis = np.sign(va_a) * np.clip((va_a - lento) * np.sign(va_a), 0, np.abs(va_a)); adel = adel + alisa((24 * vis + 3 * va_a) * (1 - 0.6 * np.clip(np.abs(o[:, 0]) / 15, 0, 1)), 1.5); suelta = 1 - 0.75 * np.clip(np.abs(o[:, 0]) / 12, 0, 1); vz, sob = vz * suelta, sob * suelta; gz = cab[:, 0] + adel + vz + sob + quieto * ruido(0.25, 1.2) + 1.2 * act * va * np.cos(w - 0.15); gx = -cab[:, 1] + A["cabeza"] + 1.4 * act * (1 - 0.4 * lat) * np.cos(2 * w - 2.4) + quieto * ruido(0.22, 0.8) - 3 * r + 0.5 * A["tiembla"] * _tiembla(n, Q["semilla"] + 7); ojos = ojos + np.stack([1.25 * vz + 1.15 * sob, 0 * vz], 1)      # en un vistazo, los ojos van un poco más allá que la cabeza
    if cabeceo is not None: gx = gx + np.interp(t, *cabeceo)
    pc = 0.35; M["neck"] = (_rot("z", gz * pc) @ _rot("x", gx * pc), None); M["head"] = (_rot("z", gz * (1 - pc)) @ _rot("x", gx * (1 - pc)) @ _rot("y", -0.10 * gz * np.abs(gz) / 40 + quieto * ruido(0.15, 1.0)), None)
    corta = slice(n0, n0 + N); rec = lambda x: None if x is None else x[corta]
    R = {b: (rec(a), rec(d)) for b, (a, d) in ((q, M[q]) for q in M if q[0] != "_")}; info = dict(avisos=avisos, raiz=raiz[corta], h=h[corta], fase=fase[corta], corre=corre[corta], v=v[corta], ojos=(ojos - np.stack([gz, -gx], 1))[corta], tobillos={l: (a[corta], b[corta]) for l, (a, b) in sitios.items()}, caderas={l: q[corta] for l, q in donde.items()}, honda=(ho * c.alto)[corta], sentado=se[corta], mesa=(se * Q["mesa"])[corta], cierra=cierra[corta], baja=float(A["baja"][corta].max()), pecho=float(np.abs(A["pecho"][corta]).max()), brazos={l: tuple(rec(np.asarray(q)) for q in x) for l, x in M["_brazos"].items()}, mano={l: rec(q) for l, q in M["_mano"].items()}, dedos={l: rec(q) for l, q in M["_dedos"].items()}, plana={l: rec(q[3]) for l, q in posa.items() if np.max(q[3]) > 0}, tendida=tendida, reposa={l: [rec(x) for x in q] for l, q in reposa.items()}, rodilla={l: rec(M["_rodilla." + l]) for l in "LR"}, mezcla=Q["mezcla"][:, corta], estira=np.max([np.linalg.norm(np.einsum("nij,nj->ni", Rt, caderas[e] - [0, 0.002, c.eje[2] - 0.096 * S]) + [0, 0.002, c.eje[2] - 0.096 * S] + M["torso"][1] - tob[e], axis=1) for e in (0, 1)], axis=0)[corta] / c.pierna)
    return R, info


def por_capas(Q, c, **k):
    """El mismo movimiento, repartido como lo quiere el NLA: (base, {estilo: (giros con él entero, cuánto pesa por fotograma)}, info). La base
    lleva las piernas y la cadera ya con su actuación, y el tronco, la cabeza y los brazos sin ella. `info`, lo que se verá con todo sumado."""
    R, info = cuerpo_entero(Q, c, **k)
    if not Q["estilos"]: return (R, info), {}, info
    n = len(Q["v"]); a = slice(Q["n0"], Q["n0"] + Q["N"]); de = lambda q: cuerpo_entero({**Q, "animo": {**Q["animo"], **{x: np.full(n, float(q[x])) for x in ARRIBA}}}, c, **k)
    mas_ = {e: max(1.0, float(w[a].max())) for e, w in Q["estilos"].items()}      # «muy nervioso» pesa más de 1, y una pista del NLA no pasa de 1: la pista ya nace así de nerviosa
    return de(_DE_SERIE), {e: (*de(ajustes({e: mas_[e]})), w[a] / mas_[e]) for e, w in Q["estilos"].items()}, info


# ---- a los mandos de Rigify
DEDOS = {"f_index": 14, "f_middle": 18, "f_ring": 22, "f_pinky": 25, "thumb": 7}      # la mano suelta no está plana: cada dedo, un poco más cerrado que el anterior




def sueltos(i, l, d):
    """Los tres nudillos de ese dedo cuando la mano no coge nada: (n, 3, 2), en grados, en los ejes de cada hueso."""
    ci = np.asarray(i["cierra"], float); v = np.stack([np.stack([DEDOS[d] * f * ci * i["dedos"][l][:, list(DEDOS).index(d)], 0 * ci], 1) for f in (0.8, 1.15, 0.8)], 1); w = (i.get("plana") or {}).get(l)
    if w is None: return v
    p = i["tendida"][l][d]; return v + (p - v) * np.asarray(w)[:, None, None]


def canal(accion, dato):
    """La bolsa de curvas de una acción nueva para `dato` (las acciones por capas de Blender 4.4 en adelante)."""
    ra = accion.slots.new(dato.id_type, dato.name); ca = accion.layers.new("Capa"); ti = ca.strips.new(type="KEYFRAME"); return ra, ti.channelbag(ra, ensure=True)


def curva(bolsa, ruta, i, valores, grupo=None, desde=1, saltos=()):
    """Una curva con un valor por fotograma. `saltos`: los índices en que el plano se corta y todo cambia de sitio; el cambio va entre fotograma y fotograma, para que el desenfoque no lo junte."""
    c = bolsa.fcurves.new(ruta, index=i); valores = np.asarray(valores, float); t = np.arange(len(valores)) + float(desde)
    if saltos: s = np.array([x for x in saltos if 0 < x < len(valores)], int); t = np.r_[t, s + desde - 0.51, s + desde - 0.49]; valores = np.r_[valores, valores[s - 1], valores[s]]; o = np.argsort(t); t, valores = t[o], valores[o]
    n = len(valores)
    if grupo: g = bolsa.groups.get(grupo) or bolsa.groups.new(grupo); c.group = g
    c.keyframe_points.add(n); co = np.empty(2 * n); co[::2] = t; co[1::2] = valores; c.keyframe_points.foreach_set("co", co); c.keyframe_points.foreach_set("interpolation", np.full(n, 1)); c.update(); return c


def la_mano(v): return v if np.ndim(v) == 3 else _rot("x", -v)      # lo que se balancea al andar, en grados; o, si descansa en algo, su giro entero


def canales(rig, R, info, raiz=True):
    """Los giros, que vienen en los ejes del cuerpo, a los de cada hueso: {(hueso, canal): valores por fotograma}. Sin hueso, el objeto entero."""
    B = rig.data.bones; e = float(rig.scale[0]); C = {}
    def pon(nom, Q, d=None):
        b = B[nom]; R0 = np.array(b.matrix_local.to_3x3())
        if rig.pose.bones[nom].rotation_mode == "QUATERNION": C[nom, "rotation_quaternion"] = _cuat(R0.T @ Q @ R0)
        if d is not None: C[nom, "location"] = (d @ R0 if b.use_local_location else d) / e
    for nom, (Q, d) in R.items(): pon(nom, Q, d)
    for l, (a, b, tw) in info["brazos"].items():
        Rh = R["shoulder." + l][0]; a, b = (np.einsum("nji,nj->ni", Rh, x) for x in (a, b))      # el hombro sube sin llevarse el brazo
        u0, f0 = (np.array((B[x + l].tail_local - B[x + l].head_local).normalized()) for x in ("upper_arm_fk.", "forearm_fk.")); Q1 = _eje(a, 0 * tw) @ _lleva(u0, a); loc = np.einsum("nji,nj->ni", Q1, b); Q2 = _eje(loc, tw) @ _lleva(f0, loc); pon("upper_arm_fk." + l, Q1); pon("forearm_fk." + l, Q2); pon("hand_fk." + l, la_mano(info["mano"][l]))
        rig.pose.bones["thigh_ik." + l].rotation_mode = "ZXY"; C["thigh_ik." + l, "rotation_euler"] = np.stack([0 * tw, np.radians(info["rodilla"][l]), 0 * tw], 1)
        for D in DEDOS:                                        # si la mano coge algo, cada nudillo, lo suyo (faena.py, manejo.py, agarrado.py)
            q = np.radians(info["nudillos"][l][D] if l in info.get("nudillos", ()) else sueltos(info, l, D))
            for j in (1, 2, 3): nom = f"{D}.0{j}.{l}"; rig.pose.bones[nom].rotation_mode = "XYZ"; C[nom, "rotation_euler"] = np.stack([q[:, j - 1, 0] * rig["cierra"], 0 * q[:, 0, 0], q[:, j - 1, 1]], 1)
    if raiz: C[None, "location"] = info["raiz"]; h = np.radians(info["h"]); C[None, "rotation_euler"] = np.stack([0 * h, 0 * h, h], 1)
    return C


def diferencia(base, con):
    """Lo que hay que sumar a `base` para que quede como `con`, como suma el NLA en modo COMBINE. Solo los canales que cambian."""
    r = {}
    for k, b in base.items():
        if k[0] is None or k[1] == "location" or k[0].startswith(("foot", "toe", "thigh", "torso", "hips")): continue      # las piernas y el sitio no se tocan: por eso no resbala nadie
        q = con[k]
        if k[1] == "rotation_quaternion":
            w, x, y, z = (b * [1, -1, -1, -1]).T; W, X, Y, Z = q.T; q = np.stack([w * W - x * X - y * Y - z * Z, w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W], 1); q = q * np.where(q[:, :1] < 0, -1, 1)
            if np.abs(q[:, 1:]).max() > 1e-4: r[k] = q
        elif np.abs(q - b).max() > 1e-4: r[k] = q - b
    return r


def pista(rig, nombre, C, mezcla="REPLACE", peso=None, saltos=()):
    """Una acción con esos canales, en su pista NLA. `peso`: la influencia, un número por fotograma. Devuelve su bolsa de curvas."""
    ac = bpy_().data.actions.new(nombre); ra, bolsa = canal(ac, rig); fijo = {"rotation_euler": 0.0, "rotation_quaternion": None, "location": None}
    for (h, ruta), v in C.items():
        for e in range(v.shape[1]):
            if fijo[ruta] is not None and not np.abs(v[:, e]).any() and np.abs(v).any(): continue      # los ejes que no se mueven, sin curva
            curva(bolsa, f'pose.bones["{h}"].{ruta}' if h else ruta, e, v[:, e], h, 1, saltos)
    ad = rig.animation_data or rig.animation_data_create(); t = ad.nla_tracks.new(); t.name = nombre; q = t.strips.new(nombre, 1, ac); q.action_slot = ra; q.blend_type = mezcla; q.extrapolation = "HOLD"; ad.use_nla = True
    if peso is not None:
        if np.ptp(peso) < 1e-3: q.influence = float(np.clip(peso[0], 0, 1))
        else:
            q.use_animated_influence = True; fc = q.fcurves.find("influence"); fc.keyframe_points.clear(); m = len(peso); fc.keyframe_points.add(m); co = np.empty(2 * m); co[::2] = np.arange(m) + 1; co[1::2] = np.clip(peso, 0, 1); fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", np.full(m, 1)); fc.update()
    return bolsa


def bpy_():
    import bpy
    return bpy


def escribe(rig, base, capas, info, nombre):
    """El movimiento, en pistas NLA: «locomoción», y encima una por estilo de actuación, que se suma. Su influencia es cuánto pesa: se puede tocar
    en Blender, o abrir y cerrar pistas, sin que un pie se mueva. Devuelve la bolsa de curvas de la locomoción."""
    rig["baja"], rig["pecho"] = info["baja"], info["pecho"]      # lo que la actuación pide ir agachado y echado hacia delante (lo lee comprueba_movimiento.py)
    C = canales(rig, *base); bolsa = pista(rig, f"locomoción · {nombre}", C, saltos=info.get("saltos", ()))
    for e, (R, i, w) in capas.items(): m = max(1.0, float(w.max())); D = diferencia(C, canales(rig, R, i)); pista(rig, f"actuación · {e} · {nombre}", mas(D, m), "COMBINE", w / m)
    return bolsa


def mas(D, m):
    """La misma diferencia, `m` veces: la influencia de una pista no pasa de 1, y se puede pedir «muy nervioso»."""
    if m <= 1: return D
    r = {}
    for k, v in D.items():
        if k[1] != "rotation_quaternion": r[k] = v * m; continue
        a = np.arccos(np.clip(v[:, :1], -1, 1)); r[k] = np.concatenate([np.cos(a * m), v[:, 1:] / np.maximum(1e-9, np.sin(a)) * np.sin(a * m)], 1)
    return r
