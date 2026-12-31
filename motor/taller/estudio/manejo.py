"""Coger, llevar, llenar, dar y dejar cosas. Nada está grabado: de lo que hace cada uno («coge», «llena», «da»…), de lo que es cada cosa (agarres.py) y del cuerpo de quien la coge sale todo lo demás.

    lee(…)          las órdenes, con su nombre de la casa
    agenda(…)       dónde se pone cada uno, por qué lado coge la cosa y a qué hora pasa cada parte: mira, alcanza, toca, cierra, prueba el peso, levanta, lleva, apoya, suelta
    resuelve(…)     por dónde va la cosa y, con ella en las manos, cómo se pone el cuerpo: se agacha lo que haga falta para alcanzar, se inclina para compensar el peso y no se le mete la caja en la tripa
    prepara(…)      las dos cosas, para toda la gente que coge algo en una escena (quien da y quien recibe se calculan a la vez)
    capas(…)        eso, a los mandos del esqueleto (lo pide actuacion.py)
    monta(…)        y a Blender: la cosa y las manos, con sus claves

Lo que lleva cada mano son momentos: `alcanza` (sale de donde colgaba, ya abierta), `toca`, `cierra`, `suelta` y `fin` (otra vez suelta). La cosa va de un sitio a otro (`ancla`): el suelo, como la lleva alguien, el agua, la boca, la mano de otro. Hasta que la
mano no se ha cerrado, no se mueve. Las cuentas son de numpy, sin Blender: metros, segundos y grados; quien mira, mira a -y y su izquierda es +x."""
import json
from types import SimpleNamespace

import numpy as np

import agarres as AG
import asientos as AS
import corros as CO
import faena as FA
import huellas as HU
import movimiento as MV
from movimiento import FPS, _eje, _lleva, _rot, _une, alisa, suave

DEDOS = FA.DEDOS
LADO = (0.15, 0.45, 0.20, 0.65)      # dónde queda lo que se coge del suelo con una mano: a este lado y delante del pie (partes de quien mide 1,72), y lo que se suma por lo que abulta
DELANTE = 0.27      # y lo que va bajo el brazo, cuánto por delante de quien se agacha a cogerlo
CABE = 0.34, 3.0        # lo que un adulto se pone bajo un brazo, contra la cadera, para tener libre el otro: metros y kilos
DE_MANOS = "coge", "deja", "da", "llena", "vacia", "bebe", "ensena", "cambia", "lee"      # lo que se hace con una cosa en las manos
JUNTO = (0.23, 0.26)      # lo que cuelga de un asa se coge poniéndose al lado: a cuánto de quien la coge, y cuánto más adelante
PASEO = 7.0      # lo que dura, como poco, el plano de quien anda sin ir a ningún sitio
PUNTA = 0.29      # y si no tiene asas, a cuánto de su punta: más cerca, al andar le dan las rodillas en ella
ENTRE = 0.32      # y lo que llevan entre dos por sus asas, a cuánto de su costado va cada uno: más cerca, al agacharse la rodilla se mete en ello
ESTIRA, PIDE = 0.965, 0.22      # lo que se estira el brazo hacia lo que va a coger; y los segundos antes de tocarlo en que el cuerpo ya tiene que estar a su alcance
GIRO = 34.0      # lo que gira la cintura, como mucho, por alcanzar algo: más, se retuerce
RECTO = 0.965      # lo estirado que va el brazo con que se alcanza lo que está bajo, como poco: es el cuerpo el que baja o se echa delante, y no el codo el que se dobla
FIEL = 12.0      # cuánto se ciñe el cuerpo a como se le dice que se levante o se agache con algo colgando de la mano
CEDE, ABRE = 0.015, 0.000006      # lo que cede la tripa contra los muslos de quien se agacha, y lo que cuesta abrir las rodillas: las justas, y no como un luchador de sumo
MUCHO = 0.38      # más de esto, respecto a lo que pesa uno, no se lleva a solas sin ir doblado: se avisa
VERBOS = {      # cómo se dice cada cosa que se hace con las manos (en una orden; de las frases se encarga indicacion.py)
    "coge": ("coger", "agarra", "agarrar", "toma", "tomar", "recoge", "recoger", "levanta", "levantar", "pilla", "alza"), "deja": ("dejar", "suelta", "soltar", "apoya", "apoyar", "pon", "pone", "poner", "coloca", "colocar", "posa", "baja"),
    "da": ("dar", "entrega", "entregar", "pasa", "pasar", "ofrece", "alcanza"), "llena": ("llenar", "rellena"), "vacia": ("vaciar", "vuelca", "volcar", "echa", "derrama", "riega", "regar", "vierte", "verter"), "bebe": ("beber", "toma_un_trago", "sorbe"),
    "ensena": ("enseñar", "enseña", "muestra", "mostrar", "mira_la_cosa"), "cambia": ("cambia_de_mano", "cambiar_de_mano"), "lee": ("leer", "leyendo", "ojea", "hojea")}
DICE = {d: v for v, q in VERBOS.items() for d in (v, *q)}
A_DONDE = {"cruza": "otra orilla", "atraviesa": "otra orilla", "vadea": "otra orilla", "entra": "agua", "mete": "agua", "sale": "orilla", "va": None, "acerca": None, "vuelve": None}      # {"cruza": "arroyo"}: andar hasta un sitio con nombre


def lee(ordenes):
    """[(verbo, {…})…]: lo que se hace con las manos y lo que se anda, en el orden en que se hace. Admite {"coge": "cubo"}, {"da": "cubo", "a": "Padre"}, {"cruza": "arroyo"}, {"corre": "orilla"}, ("camina", {…}) y lo que admite movimiento.lee."""
    r = []
    for o in ordenes:
        if isinstance(o, dict) and "verbo" not in o and "accion" not in o and (w := next((k for k in o if MV.VERBOS.get(k, k) == "sienta"), None)): o = ("sienta", {**({"en": o[w]} if isinstance(o[w], str) else {}), **{k: x for k, x in o.items() if k != w}})      # {"sienta": "banca"} (asientos.py)
        if isinstance(o, dict) and "verbo" not in o and "accion" not in o:
            v = next((k for k in o if DICE.get(k)), None); w = None if v else next((k for k, x in o.items() if isinstance(x, (str, list, tuple)) and (k in A_DONDE or MV.VERBOS.get(k, k) in MV.VELOCIDAD)), None)
            o = (v, {"que": o[v], **{k: x for k, x in o.items() if k != v}}) if v else ("camina" if w in A_DONDE else w, {"a": A_DONDE.get(w) or o[w], **{k: x for k, x in o.items() if k != w}}) if w else o
        elif isinstance(o, dict): q = dict(o); o = (q.pop("verbo", None) or q.pop("accion", "espera"), q)
        if isinstance(o, dict) and isinstance(o.get("cara"), str) or not isinstance(o, (str, dict)) and str(o[0]) == "cara": r.append(("cara", {"cual": o["cara"] if isinstance(o, dict) else o[1]["cual"]})); continue
        if ges := next((MV.GESTO_DE.get(k, k) for k in ([o] if isinstance(o, str) else o if isinstance(o, dict) else [str(o[0])]) if MV.GESTO_DE.get(k, k) in MV.GESTOS), None): seg = next((x for k, x in o.items() if isinstance(x, (int, float))), None) if isinstance(o, dict) else o[1].get("seg") if not isinstance(o, str) and len(o) > 1 else None; r.append(("gesto", {"cual": ges, **({"seg": float(seg)} if seg else {})})); continue
        if not isinstance(o, dict) and not isinstance(o, str) and DICE.get(str(o[0]).lower().replace(" ", "_")): r.append((DICE[str(o[0]).lower().replace(" ", "_")], dict(o[1]) if len(o) > 1 else {}))
        elif isinstance(o, str) and DICE.get(o): r.append((DICE[o], {}))
        else: r += MV.lee([o])
    return r


# ---- quién y qué
def persona(nombre, t, c, sitio, giro=0.0, hace=(), animo=None, mano="R", semilla=None, en_marcha=False, gestos=(), desvio=(0.0, 0.0), a_la_par=None): return SimpleNamespace(desvio=np.array(desvio, float), a_la_par=a_la_par, id=nombre, t=t, c=c, sitio=(float(sitio[0]), float(sitio[1])), giro=float(giro), hace=lee(hace), animo=animo, mano=mano, semilla=MV.semilla_de(nombre) if semilla is None else semilla, en_marcha=en_marcha, gestos=gestos)


def cosa(nombre, d, sitio=(0, 0, 0), giro=0.0, lleno=0.0, quien=None, escala=None, puesta=True): return SimpleNamespace(nombre=nombre, d=d, p=np.array([float(v) for v in (*sitio, 0)[:3]]), giro=float(giro), lleno=float(lleno), quien=quien, e=escala, puesta=puesta)      # `puesta`: False, no se ha dicho dónde está: al alcance de quien la coja


def mundo(alto=None, honda=None, corriente=None, sitios=None, nivel=None, seco=None, pisa=None, asientos=None):
    """Lo que hay alrededor: `alto(x, y)`, el suelo; `honda(x, y)`, los metros de agua; `nivel(x, y)`, a qué altura queda su superficie; `sitios(nombre, desde, hondo)`, dónde cae un sitio que se pide por su nombre (con el agua a `hondo` metros); y `seco(x, y)`,
    si ahí no llega el agua nunca. `pisa(x, y)`: de qué suelo blando es, si se hunden los pies (huellas.que_se_pisa). `asientos`: {nombre: asientos.puesto(…)}, donde uno se puede sentar."""
    return SimpleNamespace(tramo=4.6, asientos=asientos or {}, pisa=pisa, alto=alto or (lambda x, y: 0.0), honda=honda, corriente=corriente, sitios=sitios or (lambda n, p, hondo=None: None), nivel=nivel or (lambda x, y: (alto(x, y) if alto else 0.0) + (honda(x, y) if honda else 0.0)), seco=seco or (lambda x, y: honda is None or honda(x, y) < 0.005))


def _hondo(q, alto):
    """«Por la rodilla», «hasta la cintura», 0.4: los metros de agua que son para quien mide `alto`."""
    if q is None or isinstance(q, (int, float)): return None if q is None else float(q)
    from trabajos import HASTA
    q = AG._llano(q); return next((v * alto for k, v in HASTA.items() if k in q), None)


def _a_giro(d): return float(np.degrees(np.arctan2(d[0], -d[1])))


def _dif(a, b): return (a - b + 180) % 360 - 180


def _en(h, v): return _rot("z", h) @ np.asarray(v, float)


def modo_de(c, f=0.0, pedido=None):
    """Cómo se lleva esa cosa: lo que diga ella, o lo que se pida («al hombro»)."""
    m = pedido or c.d["lleva"]; return "lado" if m == "hombro" and not pedido and c.d.get("barra") else m


def _sentado(modo): return {"colgando": "regazo", "lado": "regazo", "costado": "regazo", "hombro": "delante", "abrazo": "delante"}.get(modo, modo)      # sentado no cuelga nada del brazo: se tiene delante, encima de las piernas


def _al_empujar(t, c):
    """A cuánto le quedan las manos por delante a quien empuja: junto a las caderas, si va entre unas varas; a lo que no tiene ruedas, con los brazos por delante y sitio para dar el paso, o con los codos doblados y bajos si tiene las palmas contra su cara, que con el brazo recto la muñeca se le doblaría del todo."""
    if c.d.get("eje_rueda"): return 0.10 * t.k
    q = c.d["puntos"][0]; z = float(np.mean([t.hombro[l][2] for l in "LR"])) - q["p"][2] * c.e; return 0.17 * t.k + (max(0.40 * t.k, 0.93 * float(np.sqrt(max(0.0, t.arm ** 2 - z ** 2)))) if (q.get("dedos") or (0, 0, 1))[2] < 0.5 else 0.33 * t.k)      # los 17 cm, lo que se echa encima


def manos_de(c, modo, libre, prefiere):
    """Con qué mano o manos: las dos, si la cosa trae un punto para cada una; si no, la que prefiera quien la coge, o la que tenga libre."""
    if len(c.d["puntos"]) > 1 and modo != "costado": return ["L", "R"]
    return [prefiere if prefiere in libre or not libre else libre[0]]


def _su_punto(c, modo, l): return AG.costado(c.d)[l][1] if modo == "costado" else c.d["puntos"][0]      # por dónde la coge una mano sola


def _tabla(c): return c.d["lleva"] == "costado" and int(np.argmin(c.d["tam"])) == 2      # algo plano que se ha modelado tumbado: para cogerlo o dejarlo, de canto


def reposo(c, p, giro, blando=False):
    """Cómo queda una cosa dejada en `p`: de pie, o tumbada si es larga y no se tiene (una pala), con el medio ahí. Boca arriba o, si se dejó así (`c.vuelta`), boca abajo. Una tabla de las que van bajo el brazo, de canto; y si el suelo es `blando` (arena, nieve), clavada en él, casi derecha."""
    p = np.array(p, float)
    if _tabla(c): e = c.e or 1.0; h = blando and AG.se_clava(c.d, e); G = AG.costado(c.d); _, an, la = np.sort(c.d["tam"]) * e; R = _rot("z", giro) @ (_rot("x", -85.0) @ np.array(G["L"][0]) if h else np.array(G[getattr(c, "canto", "L")][0])); return p + [0, 0, 0.5 * (la if h else an) - h] - R @ np.array([0, 0, 0.5 * c.d["tam"][2] * e]), R
    if not c.d.get("barra") or c.d.get("gira") == 0: return p, _rot("z", giro)
    e = c.e or 1.0; x, y, _ = c.d["tam"]; R = _rot("z", giro) @ _rot("x", 90.0) @ _rot("z", (90.0 if x < y else 0.0) + 180.0 * getattr(c, "vuelta", False)); return p + [0, 0, 0.5 * min(x, y) * e] - R @ np.array([0, 0, 0.5 * c.d["tam"][2] * e]), R


def _a_los_pies(t, c, P, R):
    """Cuánto estorba a los pies de quien está en el origen, mirando a -y, algo largo tumbado así: 0 si los deja libres; 1 o más, si lo pisa o le pasa entre ellos."""
    e = c.e or 1.0; h = np.array(c.d["tam"], float) * e; me, la = np.argsort(h)[1:]; b = c.d.get("barra"); w = np.linspace(-0.5, 0.5, 33) * h[la]; z = w + (h[2] / 2 if la == 2 else 0.0); de, al = sorted(float(q[la]) * e for q in b[:2]) if isinstance(b, (tuple, list)) else (z[0], z[-1])
    an = np.where((z >= de) & (z <= al), min(0.025, h[me] / 2), h[me] / 2)      # fuera del mango va lo ancho: la hoja, las puntas del pico
    X = (P + R @ [0, 0, h[2] / 2])[:2] + (w[:, None, None] * R[:2, la] + (an[:, None] * np.linspace(-1, 1, 9))[..., None] * R[:2, me]).reshape(-1, 2); x, y = np.abs(t.tobillo["L"][:2])
    d = np.maximum(0, [np.abs(X[:, 0]) - x - 0.045 * t.k, np.maximum(X[:, 1] - y - 0.05 * t.k, -0.19 * t.k - X[:, 1])]); return max(0.0, 1.0 - float(np.linalg.norm(d, axis=0).min()) / (0.05 * t.k)) + 2.0 * float((d.max(0) <= 0).mean())


# ---- por qué lado la coge
def variantes(c, l, i=0, q=None):
    """Las maneras de coger ese punto que valen lo mismo, por cómo es la cosa: girada media vuelta o un cuarto, con el pulgar hacia un lado o hacia el otro."""
    d = c.d; q = q or d["puntos"][i]; T = AG.TIPOS[q["tipo"]]; gi = {0: range(0, 360, 20), 4: (0, 90, 180, 270), 2: (0, 180), 1: (0,)}[d.get("gira", 2)] if T["sobre"] != "plano" else (0,); r = []
    for v in gi:
        R = _rot("z", v); g = {**q, **{k: None if q.get(k) is None else tuple(R @ np.array(q[k], float)) for k in ("p", "palma", "eje", "dedos")}}; r.append(g)
        if q.get("eje") is not None and q["tipo"] in ("gancho", "puno") and (q["tipo"] == "gancho" or abs(q["eje"][2]) < 0.5 or d.get("tumbada")): r.append({**g, "eje": tuple(-np.array(g["eje"], float))})
    return r


def maneras(c, l, q, i=0):
    """Todas las de coger ese punto: alrededor, si es un palo derecho; y si no, las que da la cosa (`variantes`)."""
    if q["tipo"] in ("puno", "pinza") and abs(q["eje"][2]) > 0.5 and (c.d.get("gira") == 0 or c.d.get("barra")): return [{**q, "palma": tuple(_rot("z", a) @ np.array(q["palma"], float)), "eje": tuple(b * np.array(q["eje"], float))} for a in range(0, 360, 20) for b in ((1, -1) if c.d.get("barra") else (1,))]
    return variantes(c, l, i, q)


def _comodo(g, l, W, A, S=None, Rp=None):
    """Lo incómodo que está ese brazo con la muñeca ahí (N, 3) y la mano así (N, 3, 3), en el sistema de quien coge: el cuerpo se pone como haga falta."""
    n = len(W); t = g.t; m = t.mano[l]
    if S is None: x0 = np.zeros((n, 9)); q = postura(t, x0, {l: (W, np.ones(n))}, _de_pie(t, n), vueltas=12, liso=False)[1]; S, Rp = q["hombro"][l], q["Rp"]
    F, N = A @ m.f, A @ m.n; Z = (1 if l == "R" else -1) * np.cross(F, N); return FA._brazo(t, l, S, W, F, N, Z, Rp, np.arange(-105, 106, 15.0))[0].min(1)


def _de_pie(t, n): return {l: np.tile(t.tobillo[l], (n, 1)) for l in "LR"}


def _quieto(g):
    """Quien está de pie sin hacer nada, como estado: para saber dónde va a quedar lo que lleve."""
    x = np.zeros((1, 9)); q = FA._huesos(g.t, x); return SimpleNamespace(g=g, x=x, xe=x, x0=x, q=q, qe=q, q0=q, tob=_de_pie(g.t, 1), rod={l: np.zeros(1) for l in "LR"}, honda=np.zeros(1))


def _queda(g, c, modo, manos, coge, giro=0.0):
    """Dónde va a ir esa cosa, en el sistema de quien la lleve de ese modo: (sitio, giro)."""
    P, R = _porte(g, c, SimpleNamespace(modo=modo, manos=list(manos), coge=coge, giro=giro), _quieto(g)); return P[0], np.broadcast_to(R, (1, 3, 3))[0]


def elige(g, l, c, P, R, i=0, q=None, luego=None, suelo=False, V=None, coste=False):
    """De las maneras de coger ese punto de la cosa, puesta en `P` y girada `R` (en el sistema de quien la coge), la que deja el brazo más cómodo. Un mango o un tronco se cogen por cualquier lado. `luego`: (P, R) de donde la va a llevar cogida así,
    que también cuenta; `suelo`: está tumbada en él, y la mano no puede venir de debajo."""
    q = q or c.d["puntos"][i]; V = V or maneras(c, l, q, i)
    if q["tipo"] == "gancho": V = [v for v in V if AG.giro(l, v)[0][2] < 0.3] or V      # un asa se coge con la mano por encima y los dedos hacia abajo: al revés, al levantarla lo que cuelga se daría la vuelta
    if q["tipo"] == "puno": V = [{**v, "cruza": x} for v in V for x in ((0, -22, 22) if q["radio"] < 0.022 else (0, -20, 20, -38, 38))]      # una botella, aún más en diagonal que un mango
    if q["tipo"] == "pinza" and q.get("eje") is not None: V = [{**v, "cruza": x} for v in V for x in ((-85, -65, -45, 45, 65, 85) if q.get("sueltos") else (0, -35, 35, -65, 65))]      # y un tallo, entre las yemas, como venga
    if q.get("sueltos"): V = [v for v in V if (R @ AG.giro(l, v)[0])[2] < -0.35] or V      # una pieza menuda, desde arriba y con las puntas de tres dedos: de lado, los otros dos se cierran en puño alrededor
    if len(V) == 1 and not coste: return V[0]
    al = (0, -45, 45) if _suelto_en_barra(c, V[0]) else (0,); X = [_ruede(AG.apunta(g.t, l, c.d, v, c.e), v, c.e, x) for v in V for x in al]; no = lambda P, R, S=None, Rp=None: _comodo(g, l, np.array([P + R @ w for w, _ in X]), np.array([R @ a for _, a in X]), S, Rp).reshape(len(V), len(al)).min(1); co = no(P, R)
    if suelo: co = co + 60 * np.maximum(0, np.array([(R @ AG.giro(l, v)[1])[2] for v in V]) + 0.45)
    if luego is not None: s = _quieto(g); co = co + sum(1.5 * no(*x, np.tile(s.q["hombro"][l], (len(X), 1)), np.tile(s.q["Rp"], (len(X), 1, 1))) for x in (luego if isinstance(luego, list) else [luego]))
    return (V[int(co.argmin())], float(co.min())) if coste else V[int(co.argmin())]


def _apoya(g, l, c, P, R):
    """Dónde se pone la mano en lo que va al hombro: de la cara de arriba, la de delante y la de fuera, el sitio y hacia dónde van los dedos que dejan el brazo más cómodo."""
    h = np.array(c.d["tam"], float) / 2; s = 1 if l == "L" else -1; V = []; b = 1.0 if c.d.get("forma") != "bola" else 0.72
    for i in range(3):
        for sg in (1, -1):
            n = np.zeros(3); n[i] = sg; w = R @ n
            if w[1] > 0.4 or w[2] < -0.4 or w[0] * s < -0.4: continue      # por detrás, por debajo y por el lado de la cabeza, no
            j, k = [x for x in range(3) if x != i]
            for u in (-0.75, -0.4, 0.0, 0.4, 0.75):
                for v in (-0.4, 0.0, 0.4):
                    p = np.array([0, 0, h[2]]) + n * h[i] * (1.0 if b == 1 else np.sqrt(max(0.0, 1 - u * u - v * v))); p[j] += u * h[j]; p[k] += v * h[k]
                    for a in range(0, 360, 30): f = np.zeros(3); f[j], f[k] = np.cos(np.radians(a)), np.sin(np.radians(a)); V.append(AG.punto("apoyada", tuple(p), tuple(-n), dedos=tuple(f)))
    X = [AG.apunta(g.t, l, c.d, v, c.e) for v in V]; q = _quieto(g).q; m = len(V); co = _comodo(g, l, np.array([P + R @ x.W for x in X]), np.array([R @ x.A for x in X]), np.tile(q["hombro"][l], (m, 1)), np.tile(q["Rp"], (m, 1, 1))); return V[int(co.argmin())]


def _asa(c, P, R, b):
    """El asa de un cubo gira en sus orejas: dónde queda, girada `b` grados, vista como si fuera otra cosa. Sin asa que gire, la cosa misma."""
    if not c.d.get("asa"): return P, R
    en = np.array(c.d["asa"]["en"], float) * (c.e or 1); Ra = R @ _rot("x", b); return P + np.einsum("...ij,j->...i", R - Ra, en), Ra


def _suelto_en_barra(c, q): return q["tipo"] == "gancho" or q["tipo"] == "puno" and c.d["lleva"] in ("empuja", "delante")      # la mano puede rodar por el asa o por la vara sin que la cosa se incline


def _ruede(a, q, e, x):
    """La muñeca y la mano de ese agarre, rodadas `x` grados alrededor de la barra."""
    if not x: return a.W, a.A
    p, B = np.array(q["p"], float) * e, _eje(_une(np.array(q["eje"], float)), float(x)); return p + B @ (a.W - p), B @ a.A


# ---- la agenda
def agenda(G, C, M, prisa=1.0):
    """Las órdenes de cada uno, con los sitios y las horas ya puestos. Deja en cada persona `O` (lo que se anda y se espera, para movimiento.plan), `manos` (los momentos de cada una), `mira` y `carga`; y en cada cosa, `va`, los sitios por los que
    pasa. Devuelve (lo que conviene saber, lo que suena, cuánto dura)."""
    av, suena = [], []; S = {}
    for c in C.values(): c.va, c.llena, c.asa = [], [(0.0, c.lleno)], []
    for g in G: g.O, g.manos, g.mira, g.lleva_, g.busca, g.a_su_hora, g.pone_cara = [], {"L": [], "R": []}, [], [], [], [], []; S[g.id] = SimpleNamespace(g=g, tiene={}, t=0.0, p=np.array(g.sitio), h=g.giro, i=0, r=prisa * float(np.clip(MV.ajustes(g.animo)["vel"], 0.55, 1.3)) ** 0.7, con=None, asiento=None, listo=0.0)
    def plan(g, **k): return MV.plan(g.O or [("espera", {"seg": 1 / FPS})], g.c, g.sitio, g.giro, g.en_marcha, semilla=g.semilla, medio=M.honda, corriente=M.corriente, **k)
    def corre(s): Q = plan(s.g); s.t = (len(Q["h"]) - Q["n0"]) / FPS if s.g.O else 0.0; s.p, s.h = np.array(Q["p"][-1]), float(Q["h"][-1])
    def kilos(c): return AG.pesa(c.d, c.llena[-1][1], c.e)
    def fuerza(g): return sum(AG.carga_de(kilos(c) / len(c.quienes), g.t.alto) for c in {id(c): c for c in S[g.id].tiene.values()}.values())      # lo que lleva, respecto a lo que pesa
    def pon(s, *o): s.g.O += [x for x in o if x]; corre(s)
    def vel(s, v="camina", a=None): return MV.vel_de(v, a or s.g.animo, s.g.t.k) * prisa * float(np.clip(1 - 0.9 * fuerza(s.g), 0.6, 1))
    def espera(s, seg): seg > 1e-3 and pon(s, ("sienta", {**s.asiento, "ya": True, "seg": float(seg), "animo": s.g.animo}) if s.asiento else ("espera", {"seg": float(seg), "animo": s.g.animo}))
    def levanta(s):
        """Se pone de pie, si estaba sentado."""
        if s.asiento: pon(s, ("sienta", {**s.asiento, "ya": True, "seg": 1.25 if s.asiento["asiento"] > MV.BAJO * s.g.c.k else 2.0, "animo": s.g.animo})); s.asiento = None
    def cuerpo(s): return s.p if not s.asiento else s.p + _en(s.h, (0, MV.TALONES["cadera"][0] * s.g.c.k if s.g.c.falda and s.asiento["asiento"] < MV.BAJO * s.g.c.k else float(MV._asiento(s.g.c, np.array([s.asiento["asiento"]]))[0][0]), 0))[:2]      # sentado, la cadera queda más atrás que los pies
    def a_mano(s, p):
        """Si lo alcanza sentado, sin levantarse."""
        k = s.g.t.k; d = _en(-s.h, np.append(np.array(p, float)[:2] - cuerpo(s), 0)); return bool(s.asiento) and d[1] < 0.10 * k and np.hypot(d[0], d[1]) < 0.74 * k and 0.10 * k < float(p[2]) - suelo_en(s.p) - s.asiento["asiento"] + 0.20 * k < 1.0 * k
    def en_la_mesa(s): return np.append(cuerpo(s) + _en(s.h, ((1 if s.g.mano == "L" else -1) * 0.15 * s.g.t.k, -0.46 * s.g.t.k, 0))[:2], suelo_en(s.p) + s.asiento["mesa"])
    def su_asiento(s, q):
        """Dónde se para para sentarse ahí, hacia dónde mira y a qué altura le queda. Vale también lo que haya dejado alguien en el suelo (una silla que trae él mismo). En el suelo, donde esté."""
        A = M.asientos.get(q.get("en")); c = next((c for k, c in C.items() if q.get("en") and AG._llano(k) == AG._llano(q["en"])), None) if A is None else None
        if c is not None and AS.ficha(c.nombre): any(x is c for x in s.tiene.values()) and deja(s, {}, c); c.puesta or situa(s, c); A = AS.puesto(c.nombre, c.p, c.giro, c.p[2], talla(c, s.g))
        if A is None: return None, None, dict(asiento=0.0, mesa=0.0)
        P, h, al = AS.pie(A, q.get("hueco", 0), s.g.c, lambda x, y: pie_en(s, (x, y))); return P, h, dict(asiento=float(al), mesa=A.mesa, en=A, **({"manos": q["manos"]} if q.get("manos") else {}))      # `manos`: cómo las pone en la mesa (conversa.EN_LA_MESA)
    def sienta(s, q):
        """Llega a su asiento sin atravesarlo, se vuelve de espaldas a él y se sienta."""
        seg = float(q.get("seg") or 3.0)
        if not s.asiento or (s.asiento.get("en") is None) != (M.asientos.get(q.get("en")) is None) or s.asiento.get("en") is not M.asientos.get(q.get("en")):
            levanta(s); P, h, como = su_asiento(s, q); ya = bool(q.get("ya")) and s.t < 1e-6
            if P is not None and not ya: np.linalg.norm(P - s.p) > 0.10 and pon(s, ("camina", {"a": AS.camino(como["en"], P, s.p), "vel": vel(s), "animo": s.g.animo})); ve(s, P, h, 0.03)
            pon(s, ("sienta", {**como, "ya": ya, "seg": seg if ya else seg + 1.2, "animo": s.g.animo})); s.asiento = como
        else: espera(s, seg)
        if q.get("se_levanta"): levanta(s); espera(s, 1.0)
    def ve(s, a, giro=None, lejos=0.10):
        """Va hasta ahí y se queda mirando a `giro`. Si estaba sentado, se levanta."""
        a = np.array(a, float)[:2]
        if s.asiento and (np.linalg.norm(a - s.p) > lejos or giro is not None and abs(_dif(giro, s.h)) > 6): levanta(s)
        if np.linalg.norm(a - s.p) > lejos: pon(s, ("camina", {"a": [float(v) for v in a], "vel": vel(s), "animo": s.g.animo}))
        if giro is not None and abs(_dif(giro, s.h)) > 6: pon(s, ("gira", {"grados": float(_dif(giro, s.h)), "animo": s.g.animo}))
    def clavada(c, p): return bool(AG.se_clava(c.d, c.e or 1.0)) and M.pisa is not None and M.pisa(float(p[0]), float(p[1])) is not None and abs(float(p[2]) - suelo_en(p)) < 0.05      # de pie en la arena, y no tumbada en ella
    def en_suelo(c, p, giro, de_pie=False): P, R = (np.array(p, float), _rot("z", giro)) if de_pie else reposo(c, p, giro, clavada(c, p)); return SimpleNamespace(tipo="sitio", P=P, R=R, clavada=not de_pie and clavada(c, p))
    def busca_cosa(s, n):
        c = C.get(n) or next((x for k, x in C.items() if AG._llano(k) == AG._llano(n)), None) or next((x for x in s.tiene.values() if n is None or AG.busca(n) == x.d.get("nombre")), None) or next((x for x in C.values() if n is not None and AG.busca(n) and AG.busca(n) == x.d.get("nombre")), None)
        if c is None: av.append(f"{s.g.id}: no hay ningún «{n}» que coger; eso se salta")
        return c
    def talla(c, g):
        if c.e is None: c.e = AG.talla(c.d, g.t.alto)
        return c.e
    def situa(s, c):
        """Lo que no se ha dicho dónde está: en el suelo y en seco, cerca de quien va a cogerlo y donde no estorbe a nadie. A quien está a la mesa, encima de ella."""
        if s.asiento and s.asiento["mesa"]: c.puesta = True; c.p, c.giro = en_la_mesa(s), s.h; c.va[:] = [en_suelo(c, c.p, c.giro, True)]; c.va[0].t0 = c.va[0].t1 = -9.0; return
        k = s.g.t.k; r = 0.5 * float(np.hypot(*c.d["tam"][:2])) * talla(c, s.g) if max(c.d["tam"][:2]) < 1 else 0.6; c.puesta = True; sg = 1 if s.g.mano == "L" else -1
        for L in (1.15, 0.9, 1.5, 1.9):
            for v in (25, -25, 0, 50, -50, 80, -80, 115, -115, 180):
                p = s.p + _en(s.h + sg * v, (0, -L * k - r, 0))[:2]
                if M.seco(*p) and all(np.linalg.norm(p - o.p) > 0.60 + r for o in S.values()) and all(np.linalg.norm(p - x.p[:2]) > 0.40 + r for x in C.values() if x is not c and x.puesta): break
            else: continue
            break
        c.p, c.giro, c.donde_sea = np.append(p, suelo_en(p)), s.h - 35.0 * sg * bool(c.d.get("barra")), True; c.va[:] = [en_suelo(c, c.p, c.giro)]; c.va[0].t0 = c.va[0].t1 = -9.0
    def junto_a(s, c, l): k = s.g.t.k; return np.array([(1 if l == "L" else -1) * (JUNTO[0] * k + 0.5 * c.d["tam"][1] * c.e + 0.012), -JUNTO[1] * k, 0.0])      # dónde queda, respecto a quien la coge o la deja, lo que cuelga de un asa: al lado del pie, sin tocarle la pierna
    def al_costado(s, c, l, giro, pie=False):
        """Dónde se pone para coger (o dejar) con la mano `l` algo que va bajo el brazo, puesto así: (hacia dónde mira, dónde le queda el medio de la cosa). A su lado y algo por delante, que es donde cae el hombro al agacharse; lo que está clavado de pie, sin agacharse, por el canto de delante."""
        k, e = s.g.t.k, c.e; G = AG.costado(c.d)[l][0]; f = int(np.argmin(c.d["tam"])); sg = 1 if l == "L" else -1
        if pie: return giro + 90 - 90 * sg, np.array([sg * (0.235 * k + 0.5 * c.d["tam"][f] * e), -0.06 * k, 0.0])      # clavada: al lado, y la coge por el canto de delante
        return giro - (0.0 if f == 2 else float(np.degrees(np.arctan2(G[1, 0], G[0, 0])))), np.array([sg * (0.21 * k + 0.5 * c.d["tam"][f] * e), -DELANTE * k, 0.0])
    def frente(s, c, p, giro, modo, manos, alza):
        """Dónde se pone para coger (o dejar) una cosa que está (o va a estar) en `p`: el sitio, hacia dónde mira y cuánto queda girada la cosa respecto a quien la coge."""
        k, e, (tx, ty, _) = s.g.t.k, c.e, c.d["tam"]; d = p[:2] - s.p; h = _a_giro(d) if np.linalg.norm(d) > 0.05 else s.h; sg = 1 if manos[0] == "L" else -1
        if len(manos) == 2 or modo in ("delante", "abrazo", "empuja"):
            va = {4: (0, 90, 180, 270), 2: (0, 180), 0: (0,), 1: (0,)}[c.d.get("gira", 2)]; v = 0.0 if c.d.get("gira") == 0 or modo == "abrazo" else min(va, key=lambda x: abs(_dif(giro + x, h))); h = h if c.d.get("gira") == 0 or modo == "abrazo" else giro + v
            if modo == "empuja": return p[:2] - _en(giro, (0, -(c.d["puntos"][0]["p"][1] * e + _al_empujar(s.g.t, c)), 0))[:2], giro, 0.0      # por detrás, que es donde tiene las varas o por donde se le empuja
            fo = (ty if v % 180 == 0 else tx) * e / 2 if modo != "abrazo" else c.d.get("cepellon", (0.14, 0))[0] * e; return p[:2] - _en(h, (0, -((0.24 + 0.08 * s.g.t.con_falda if alza < 0.45 * s.g.t.alto else 0.20) * k + fo), 0))[:2], h, _dif(giro, h)
        if modo == "colgando" and alza < 0.45 * s.g.t.alto and giro is not None:      # de un asa: a su lado y con ella en la dirección en que mira, y sube derecha, sin doblar la muñeca ni pasar por delante de las piernas. De los dos lados, el que le pille más a mano
            ej = np.array(c.d["puntos"][0].get("eje") or (1, 0, 0), float); u = giro + float(np.degrees(np.arctan2(ej[1], ej[0]))); V = []
            for h in (u + 90, u - 90): si = p[:2] - _en(h, junto_a(s, c, manos[0]))[:2]; va = si - s.p; L = np.linalg.norm(va); V.append((L + 0.7 * abs(_dif(h, _a_giro(va) if L > 0.3 else s.h)) / 90, si, h))
            _, si, h = min(V, key=lambda v: v[0]); return si, h, _dif(giro, h)
        if modo == "costado" and np.argmax(c.d["tam"]) != 2: h, o = al_costado(s, c, manos[0], giro, clavada(c, p)); return p[:2] - _en(h, o)[:2], h, _dif(giro, h)
        r = 0.5 * min(tx, ty) * e if max(tx, ty) < 1 else 0.05; x, y = sg * (LADO[0] * k + LADO[1] * r), -(LADO[2] * k + LADO[3] * r)
        if alza > 0.45 * s.g.t.alto: x, y = sg * 0.14 * k, -(0.30 * k + 0.4 * r)
        return p[:2] - _en(h, (x, y, 0))[:2], h, _dif(giro, h)
    def tumbada(c): return bool(c.d.get("barra")) and c.d.get("gira") != 0
    def ante_la_barra(s, c, p, giro, l, modo):
        """Algo largo tumbado en `p`: dónde se pone y hacia dónde mira para cogerlo por su sitio con el brazo cómodo. Mira hacia donde venía, si no hay nada mucho mejor."""
        k = s.g.t.k; q = c.d["en_hombro"] if modo == "hombro" and "en_hombro" in c.d else c.d["puntos"][0]; P, R = reposo(c, p, giro); ag = P + R @ (np.array(q["p"], float) * c.e); d = ag[:2] - s.p; h0 = _a_giro(d) if np.linalg.norm(d) > 0.05 else s.h; rel = np.array([(1 if l == "L" else -1) * 0.13 * k, -0.30 * k, 0]); mejor = None
        for dh in (0, 30, -30, 60, -60, 90, -90):
            si = ag[:2] - _en(h0 + dh, rel)[:2]; Ri = _rot("z", -(h0 + dh)); _, co = elige(s.g, l, c, Ri @ np.append(P[:2] - si, P[2] - pie_en(s, si)), Ri @ R, suelo=True, coste=True, V=[{**q, "palma": tuple(_rot("z", a) @ np.array(q["palma"], float)), "eje": tuple(b * np.array(q["eje"], float))} for a in range(0, 360, 40) for b in (1, -1)]); co += (dh / 40) ** 2 + 14 * _a_los_pies(s.g.t, c, Ri @ np.append(P[:2] - si, 0), Ri @ R) ** 2      # ni pisándola ni con ella entre los pies
            if mejor is None or co < mejor[0]: mejor = (co, si, h0 + dh)
        return mejor[1:]
    def tumba(s, c, l, Q):
        """Por cada manera de tener cogido algo largo (`Q`), cómo se deja mejor en el suelo: (lo que cuesta, hacia dónde se tumba, dónde queda su medio respecto a quien lo deja, y si va boca abajo). Con el brazo cómodo, la palma hacia abajo y los pies libres."""
        k = s.g.t.k; rel = np.array([(1 if l == "L" else -1) * 0.13 * k, -0.30 * k, 0]); W, A, K, O = [], [], [], []
        for q in Q:
            G = AG.mano(s.g.t, l, c.d, q, c.e)
            for v in range(0, 720, 20): P, R = reposo(SimpleNamespace(**{**vars(c), "vuelta": v >= 360}), (0, 0, 0), v % 360); o = (rel - R @ (np.array(q["p"], float) * c.e) - P) * [1, 1, 0]; W.append(P + o + R @ G.W); A.append(R @ G.A); O.append(o); K.append(60 * max(0, (R @ G.N)[2] + 0.45) + 14 * _a_los_pies(s.g.t, c, P + o, R) ** 2)
        co = (_comodo(s.g, l, np.array(W), np.array(A)) + K).reshape(len(Q), 36); return [(float(x[i]), 20.0 * (i % 18), O[36 * j + i], i >= 18) for j, x in enumerate(co) for i in [int(x.argmin())]]
    def momentos(s, l, c, q, alcanza, toca, **k): m = SimpleNamespace(cosa=c, q=q, g=AG.mano(s.g.t, l, c.d, q, c.e), alcanza=alcanza, toca=toca, cierra=toca + 0.17, suelta=1e6, fin=1e6 + 9, **k); s.g.manos[l].append(m); return m
    def suelta(s, c, t, sale=0.50):
        for l in [l for l, x in s.tiene.items() if x is c]: m = s.g.manos[l][-1]; m.suelta, m.fin = t, t + sale; del s.tiene[l]
    def suelo_en(p): return float(M.alto(float(p[0]), float(p[1])))
    def pie_en(s, p): return float(HU.Blando(M.alto, M.pisa, s.g.c)(0, float(p[0]), float(p[1])))      # a esa altura le quedan los pies: en la nieve o en la arena, algo más abajo
    def porte(s, c, t0, t1, modo, manos, giro=0.0, **k): c.va.append(SimpleNamespace(tipo="porte", t0=t0, t1=t1, quien=s.g.id, modo=modo, manos=list(manos), giro=giro, **k)); c.quienes = [s.g.id]
    def toma(s, c, modo, manos, t, P, giro, qs=None, echada=False):
        """Las manos van a la cosa, que está en `P` (mundo) girada `giro` (`echada`: como queda en el suelo): por dónde la coge cada una."""
        R0 = _rot("z", -s.h); Q = P
        pie = echada and clavada(c, P)
        if echada: Q, giro_ = reposo(c, P, giro, pie); giro = giro_ if pie or c.d.get("barra") and c.d.get("gira") != 0 else giro
        P0 = R0 @ (np.append(Q[:2] - s.p, Q[2] - pie_en(s, s.p))); Ro = _rot("z", _dif(giro, s.h)) if np.ndim(giro) == 0 else R0 @ giro; r = {}; P0, Ro = _asa(c, P0, Ro, c.asa[-1][1] if c.asa else 0.0)
        for i, l in enumerate(manos):
            q = (qs or {}).get(l)
            if q is None and len(manos) == 2:                  # de los dos puntos, el que le cae a cada lado
                p2 = c.d["puntos"][:2]; x = [float((Ro @ np.array(q["p"], float))[0]) for q in p2]; q = p2[int(np.argmax(x) if l == "L" else np.argmin(x))] if abs(x[0] - x[1]) > 0.02 else p2[0 if l == "L" else 1]; r[l] = {**q}
                if q["tipo"] in ("lados", "apoyada"):          # las palmas, una a cada lado de quien la coge, y los dedos hacia delante: da igual de qué lado haya llegado
                    sg = 1 if l == "L" else -1; an = abs(_dif(giro, s.h)) % 180 if np.ndim(giro) == 0 else 0.0; p, N = np.array(q["p"], float), np.array(q["palma"], float); ha = np.hypot(*p[:2]) if 45 > an or an > 135 else c.d["tam"][1] / 2; y = float((Ro @ p)[1]) if 45 > an or an > 135 else 0.0; r[l] = {**q, "p": tuple(Ro.T @ [sg * ha, y, p[2]]), "palma": tuple(Ro.T @ [-sg * np.hypot(*N[:2]), 0.0, N[2]]), "dedos": tuple(Ro.T @ AG._abajo)} if q["tipo"] == "lados" else {**q, "dedos": tuple(q.get("dedos") or Ro.T @ [0, 0, 1.0])}
                    if q["tipo"] == "lados" and modo in ("delante", "abrazo", "hombro", "pecho"):      # cuánto miran hacia abajo los dedos: lo que venga bien para cogerla y también para llevarla
                        v = _dif(giro, s.h) if np.ndim(giro) == 0 else 0.0; lu = [_queda(s.g, c, "pecho" if modo == "hombro" else modo, manos, {x: r.get(x) or p2[i] for i, x in enumerate(manos)}, v)] + ([_queda(s.g, c, "hombro", [s.g.mano], {s.g.mano: q}, v)] if modo == "hombro" and l != s.g.mano else [])
                        r[l] = elige(s.g, l, c, P0, Ro, q=q, luego=lu, V=[{**r[l], "dedos": tuple(Ro.T @ [0, -np.cos(np.radians(b)), np.sin(np.radians(b))])} for b in (-35, -12, 12)])
                else: r[l] = elige(s.g, l, c, P0, Ro, q=q)
            elif modo == "costado": r[l] = q                   # por el canto que va a ir abajo, y no por el otro
            else: r[l] = elige(s.g, l, c, P0, Ro, q=q, suelo=np.ndim(giro) > 0 and echada, luego=_queda(s.g, c, "hombro", [l], {l: q}) if modo == "hombro" and q is not None else None)
        return r
    def coge(s, q, c, otro=None):
        if not c.puesta: situa(s, c)
        g = s.g; e = talla(c, g); f = AG.carga_de(AG.pesa(c.d, c.llena[-1][1], e), g.t.alto); modo = modo_de(c, f, q.get("modo")); manos = manos_de(c, modo, [l for l in "LR" if l not in s.tiene], q.get("mano", g.mano)); P, giro = c.p, c.giro; alza = P[2] - suelo_en(P); quieto = a_mano(s, P); modo = _sentado(modo) if quieto else modo
        if modo == "costado":                                  # con la del lado por el que llega y mirando hacia donde ya iba: no la rodea ni la pisa. Si nadie la ha movido aún, puede estar vuelta de un lado o del otro
            suelta_ = c.va[-1].t1 < 0; pie = clavada(c, P); li = [q["mano"]] if "mano" in q else [l for l in "LR" if l not in s.tiene] or manos; li = li if pie or suelta_ or not _tabla(c) or getattr(c, "canto", None) not in li else [c.canto]; V = []
            for l in li:
                for v in (0, 180) if suelta_ and _tabla(c) else (0,): si, h, _ = frente(s, c, P, giro + v, modo, [l], alza); d = si - s.p; L = np.linalg.norm(d); V.append((L + 0.2 * (l != g.mano) + 0.7 * abs(_dif(h, _a_giro(d) if L > 0.3 else s.h)) / 90, l, giro + v))
            _, l, giro = min(V, key=lambda v: v[0]); manos = [l]
            if suelta_ and _tabla(c): c.canto, c.giro = l, giro; c.va[-1] = en_suelo(c, P, giro); c.va[-1].t0 = c.va[-1].t1 = -9.0
        if f > MUCHO and c.d["lleva"] != "empuja": av.append(f"{g.id}: «{c.nombre}» pesa {AG.pesa(c.d, c.llena[-1][1], e):.0f} kg, demasiado para llevarlo a solas: irá muy doblado; mejor entre dos")
        if any(l in s.tiene for l in manos): av.append(f"{g.id}: ya lleva algo y para «{c.nombre}» le hacen falta las manos: deja lo otro antes"); [deja(s, {}, x) for x in {id(x): x for l, x in list(s.tiene.items()) if l in manos}.values()]
        sitio, h, v = (s.p, s.h, _dif(giro, s.h)) if quieto else (*ante_la_barra(s, c, P, giro, manos[0], modo), 0.0) if tumbada(c) and len(manos) < 2 else frente(s, c, P, giro, modo, manos, alza); ve(s, sitio, h); t = s.t; L = 1 / s.r; hondo = 0.0 if clavada(c, P) else float(np.clip((0.55 * g.t.alto - alza - c.d["puntos"][0]["p"][2] * e) / (0.5 * g.t.alto), 0, 1)); Tr = (0.58 + 0.62 * hondo) * L
        toca = t + 0.10 + Tr; pr = (0.06 + 0.9 * min(f, 0.4) + 0.24 * bool(c.d.get("asa"))) * L; sube = toca + 0.19 + pr; ya = sube + (0.55 + 0.70 * hondo + 0.10 * clavada(c, P)) * (1 + 1.3 * min(f, 0.45) + 0.7 * (modo == "costado")) * L; caida(c, _dif(giro, s.h), -9.0) if c.d.get("asa") and not c.asa else None; en = c.d.get("en_hombro"); solo = modo == "hombro" and en and AG.TIPOS[en["tipo"]]["sobre"] == "barra"; qs = toma(s, c, modo, manos, t, P, giro, {manos[0]: en} if solo else {manos[0]: _su_punto(c, modo, manos[0])} if modo == "costado" else None, True); ya += 0.35 * L * bool(solo); c.asa and c.asa.extend([(toca + 0.10, c.asa[-1][1]), (sube + 0.12, 0.0)])
        for l in manos: momentos(s, l, c, qs[l], toca - Tr + 0.05 * (l != manos[0]), toca + 0.03 * (l != manos[0])); s.tiene[l] = c
        porte(s, c, sube, ya, modo, manos, v, coge=qs); g.mira += [(max(0.0, t - 0.8), c.nombre), (ya - 0.30, None)]; suena.append(dict(s=toca, que=f"coge {c.nombre}", en=P[:2], fuerza=0.3 + min(0.6, f))); alza < 0.05 and suena.append(dict(s=sube, que=f"levanta {c.nombre}", en=P[:2], fuerza=0.2 + min(0.6, f))); espera(s, ya - 0.12 - t)
        if solo: c.va[-1].lado = manos[0]
        elif modo == "hombro" and en: al_hombro(s, c, ya)
    def caida(c, gi, t):                                       # el asa suelta descansa en el borde, hacia quien la va a coger
        c.asa.append((t, c.d["asa"]["cae"] * (-1 if np.cos(np.radians(gi)) > 0 else 1)))
    def al_hombro(s, c, t):
        """Del pecho al hombro: la sube, la acomoda con las dos y se queda con una mano encima."""
        l = s.g.mano; o = "L" if l == "R" else "R"; L = 1 / s.r; ya = t + 1.10 * L; a = c.va[-1]; a.modo = "pecho"; q = _apoya(s.g, l, c, *_queda(s.g, c, "hombro", [l], a.coge, a.giro)); porte(s, c, t, ya, "hombro", [l], a.giro, lado=l, coge=a.coge)
        for x in ("L", "R"):
            if s.tiene.get(x) is c: m = s.g.manos[x][-1]; m.suelta, m.fin = (t + 0.22 * (ya - t), t + 0.85 * (ya - t)) if x == l else (ya + 0.10, ya + 0.85); x != l and s.tiene.pop(x)
        momentos(s, l, c, q, t + 0.24 * (ya - t), ya); s.tiene[l] = c; espera(s, ya + 0.25 - t)
    def donde(s, que, c):
        """Un sitio, como (x, y, z): de unas coordenadas, del nombre de una cosa (encima de ella) o de los que sabe la escena."""
        if que is None or isinstance(que, str) and AG._llano(que) in ("suelo", "el suelo", "ahi", "aqui"): return None
        if isinstance(que, str):
            o = C.get(que) or next((x for k, x in C.items() if AG._llano(k) == AG._llano(que)), None)
            if o is not None and o is not c: o.puesta or situa(s, o); return np.array([o.p[0], o.p[1], o.p[2] + o.d["tam"][2] * (o.e or 1)])
            w = next((x for k, x in S.items() if x is not s and AG._llano(k) == AG._llano(que)), None)
            if w is not None: d = s.p - w.p; d = d / max(1e-6, np.linalg.norm(d)) if np.linalg.norm(d) > 0.05 else _en(w.h, (0, -1, 0))[:2]; q = w.p + _en(28, (*d, 0))[:2] * 0.62; return np.append(q, suelo_en(q))      # «al lado de Regi»: a su lado, donde no le estorbe
            r = M.sitios(que, s.p)
            if r is None: av.append(f"{s.g.id}: no sé dónde está «{que}»; lo deja donde está"); return None
            que = r[-1] if np.ndim(r) == 2 else r              # un camino («por la orilla»): donde acaba
        q = np.array([float(v) for v in que]); return q if len(q) > 2 else np.append(q, suelo_en(q))
    def por_donde(s, que, c):
        """El camino de lo que llevan entre dos, desde donde está la cosa: los puntos de «por la orilla», o solo el sitio al que van."""
        r = M.sitios(que, c.p[:2]) if isinstance(que, str) and que not in C and que not in S else que
        if np.ndim(r) == 2: return np.array(r, float)[:, :2]
        q = donde(s, que, c); return None if q is None else q[None, :2]
    def deja(s, q, c):
        g = s.g; manos = [l for l, x in s.tiene.items() if x is c]; a = c.va[-1]; modo = a.modo; f = fuerza(g); k = g.t.k; P = donde(s, q.get("en", q.get("a")), c); fo = c.d["tam"][1] * c.e / 2; P = en_la_mesa(s) if s.asiento and s.asiento["mesa"] and (P is None or not a_mano(s, P)) else P; quieto = P is not None and a_mano(s, P); s.asiento and not quieto and levanta(s)
        if modo == "hombro": bajar(s, c); manos, modo, a = ["L", "R"] if len(c.d["puntos"]) > 1 else manos, "delante" if len(c.d["puntos"]) > 1 else "lado", c.va[-1]
        sg = 1 if manos[0] == "L" else -1
        if tumbada(c) and len(manos) < 2:
            d = np.zeros(2) if P is None else P[:2] - s.p; h = _a_giro(d) if np.linalg.norm(d) > 0.45 else s.h; _, v, o, c.vuelta = tumba(s, c, manos[0], [a.coge[manos[0]]])[0]; o = _en(h, o)[:2]; P is not None and ve(s, P[:2] - o, h); P = np.append(s.p + o if P is None else P[:2], 0 if P is None else P[2]); P[2] = suelo_en(P) if d.any() == False else P[2]; giro = h + v
        elif modo == "colgando" and (P is None or P[2] - suelo_en(P) < 0.45 * g.t.alto):      # al lado, como la lleva, sin girarla; si hay que ir hasta un sitio, se llega andando y queda junto al pie
            gi = _giro_de(g, c, a); rel = junto_a(s, c, manos[0])
            if P is not None: d = P[:2] - s.p; h = float(q["giro"]) - gi if "giro" in q else _a_giro(d) if np.linalg.norm(d) > 0.25 else s.h; ve(s, P[:2] - _en(h, rel)[:2], h)
            else: P = np.append(s.p + _en(s.h, rel)[:2], 0); P[2] = suelo_en(P)
            giro = s.h + gi
        elif modo == "costado" and np.argmax(c.d["tam"]) != 2:
            gi = s.h if P is None else _a_giro(P[:2] - s.p) if np.linalg.norm(P[:2] - s.p) > 0.45 else s.h; pie = clavada(c, np.append(s.p, suelo_en(s.p)) if P is None else [*P[:2], P[2] or suelo_en(P)]); h, o = al_costado(s, c, manos[0], 0.0, pie); giro = gi - h; c.canto = manos[0]; P is not None and ve(s, P[:2] - _en(gi, o)[:2], gi); P = np.append(s.p + _en(gi, o)[:2], 0) if P is None else P; P[2] = suelo_en(P) if P[2] == 0 else P[2]
        elif P is None: rel = (0, -(c.d["puntos"][0]["p"][1] * c.e + _al_empujar(g.t, c)), 0) if modo == "empuja" else (0, -(0.225 * k + (fo if modo != "abrazo" else c.d.get("cepellon", (0.14, 0))[0] * c.e)), 0) if len(manos) > 1 else (sg * (0.15 * k + 0.45 * fo), -(0.20 * k + 0.65 * fo), 0); P = np.append(s.p + _en(s.h, rel)[:2], 0); P[2] = suelo_en(P); giro = float(q["giro"]) if "giro" in q else s.h + a.giro
        else: d = P[:2] - s.p; h = _a_giro(d) if np.linalg.norm(d) > 0.25 else s.h; giro = float(q["giro"]) if "giro" in q else (s.h if quieto else h) + a.giro; sitio, h, v = (s.p, s.h, a.giro) if quieto else frente(s, c, P, giro, modo, manos, P[2] - suelo_en(P)); ve(s, sitio, h)
        L = 1 / s.r; alza = P[2] - suelo_en(P); hondo = 0.0 if clavada(c, P) else float(np.clip((0.55 * g.t.alto - alza) / (0.55 * g.t.alto), 0, 1)); t = s.t; toca = t + 0.12 + (0.55 + 0.50 * hondo + 0.70 * clavada(c, P)) * (1 + 0.7 * min(f, 0.45)) * L; an = en_suelo(c, P, giro); an.t0, an.t1 = t + 0.08, toca; c.va.append(an); c.p, c.giro = P, giro
        baja = 0.35 * (modo == "costado") * L; suelta(s, c, toca + 0.10 + 0.4 * baja, (0.55 + 0.20 * hondo) * L + baja); c.quienes = []; c.d.get("asa") and (c.asa.append((toca + 0.22, 0.0)), caida(c, _dif(giro, s.h), toca + 0.55)); g.mira += [(max(0.0, t - 0.5), tuple(P)), (toca + 0.35, None)]; suena.append(dict(s=toca, que=f"{'clava' if clavada(c, P) else 'apoya'} {c.nombre}", en=P[:2], fuerza=0.25 + min(0.7, f))); espera(s, toca + (0.45 + 0.35 * hondo) * L + baja - t)
    def bajar(s, c):
        """Del hombro al pecho, con las dos manos, para poder dejarla."""
        l = c.va[-1].lado; L = 1 / s.r; t = s.t; v = c.va[-1].giro; qs = c.va[-1].coge; va = t + 0.55 * L; ya = va + 0.95 * L
        if len(qs) < 2: return                                 # una herramienta: de la misma mano
        porte(s, c, va, ya, "pecho", ["L", "R"], v, coge=qs); m = s.g.manos[l][-1]; m.suelta, m.fin = va + 0.08, ya      # primero llega la otra mano; luego baja, y la de encima la coge por su lado
        for x, y in qs.items(): momentos(s, x, c, y, va + 0.10 if x == l else t, ya if x == l else va - 0.10); s.tiene[x] = c
        espera(s, ya - t)
    def da(s, q, c):
        g = s.g; o = S.get(q.get("a")) or next((x for n, x in S.items() if AG._llano(n) == AG._llano(q.get("a") or "")), None) or next((x for n, x in S.items() if x is not s), None)
        if o is None: av.append(f"{g.id}: no hay nadie a quien darle «{c.nombre}»; lo deja en el suelo"); return deja(s, {}, c)
        adelanta(o)                                            # lo que hace el otro antes de que se lo den
        b = o.g; manos = [l for l, x in s.tiene.items() if x is c]; a = c.va[-1]; f = fuerza(g); L = 1 / min(s.r, o.r)
        if a.modo == "hombro": bajar(s, c); manos, a = ["L", "R"], c.va[-1]
        D = 0.215 * (g.t.alto + b.t.alto) + (0.5 * c.d["tam"][1] * c.e if len(manos) > 1 else 0.06); d = s.p - o.p; d = d / max(1e-6, np.linalg.norm(d)) if np.linalg.norm(d) > 0.05 else _en(o.h, (0, -1, 0))[:2]; sitio = o.p + d * D
        if s.asiento and o.asiento and np.linalg.norm(cuerpo(s) - cuerpo(o)) > 1.15: levanta(s)
        if s.asiento or o.asiento:                             # con uno sentado, va el otro, por un lado de sus pies; con los dos, se la pasan sin moverse
            x, y = (o, s) if o.asiento else (s, o)
            if not y.asiento: v = _dif(_a_giro(y.p - cuerpo(x)), x.h); l0, l1 = (62, 80) if x.asiento["mesa"] else (24, 52); q_ = cuerpo(x) + _en(x.h + (1 if v >= 0 else -1) * float(np.clip(abs(v), l0, l1)), (0, -D, 0))[:2]; ve(y, q_); ve(y, y.p, _a_giro(cuerpo(x) - y.p))
            ha, hb = s.h, o.h
        else:
            if np.linalg.norm(sitio - s.p) > 0.25: ve(s, sitio)
            ha, hb = _a_giro(o.p - s.p), _a_giro(s.p - o.p); ve(s, s.p, ha)
        sp, op = cuerpo(s), cuerpo(o)
        if abs(_dif(hb, o.h)) > 6: gira = max(o.t, s.t - 0.9 - abs(_dif(hb, o.h)) / 170); espera(o, gira - o.t); pon(o, ("gira", {"grados": float(_dif(hb, o.h)), "animo": b.animo}))
        t = max(s.t, o.t - 0.35, 0.0); z = float(np.clip(0.31 * (g.t.alto + b.t.alto), 0.50 * b.t.alto, 0.82 * g.t.alto)); z = min([z, *(x.asiento["asiento"] + 0.30 * x.g.t.alto for x in (s, o) if x.asiento)]); w = g.t.alto / (g.t.alto + b.t.alto); m = sp + (op - sp) * (0.02 + 0.96 * w) + (_en(s.h, (0, -0.33 * g.t.k, 0))[:2] if s.asiento and o.asiento else 0); q0 = g.manos[manos[0]][-1].q; e = c.e; mb = manos_de(c, a.modo, [l for l in "LR" if l not in o.tiene], {"L": "R", "R": "L"}[manos[0]] if len(manos) < 2 and not any(v_ == "bebe" for v_, _ in b.hace[o.i:]) else b.mano); de_s, de_o = (np.array(p_) + _en(h_, w.g.t.hombro[l])[:2] for w, p_, h_, l in ((s, sp, ha, manos[0]), (o, op, hb, mb[0]))); giro = ha + (a.giro if len(manos) > 1 else _dif(_a_giro(de_o - de_s), ha) + min((0, 180), key=lambda v: abs(_dif(v, _giro_de(g, c, a)))) if q0["tipo"] == "gancho" else _mira_palma(AG.mano(g.t, manos[0], c.d, q0, e), 1 if manos[0] == "L" else -1, (-0.17, -0.42)))      # el asa, atravesada a la línea que va de un hombro al otro: así ninguno de los dos dobla la muñeca de lado
        P = np.append(m, max(suelo_en(s.p), suelo_en(o.p)) + z - q0["p"][2] * e); Rg = giro
        if len(manos) < 2 and q0["tipo"] == "puno" and q0["eje"][2] < -0.5: Rg = _rot("z", giro) @ _rot("y", 180.0); P[2] = max(suelo_en(s.p), suelo_en(o.p)) + z + q0["p"][2] * e      # la lleva con el pulgar hacia la hoja: se la da con la hoja hacia arriba
        te = t + 0.12 + 0.60 * L; toca = te + 0.02; sue = toca + 0.17 + (0.22 + 0.5 * min(f, 0.4)) * L; an = en_suelo(c, P, giro, True); an.R = Rg if np.ndim(Rg) else an.R; an.t0, an.t1 = t + 0.05, te; an.tipo = "entrega"; an.de = g.id; c.va.append(an)
        qb = recibe(o, c, a, mb, P, Rg, hb, s); fb = AG.carga_de(kilos(c), b.t.alto); ya = sue + 0.10 + (0.65 + 0.5 * min(fb, 0.4)) * L; me = {l: {**q0, "eje": tuple(np.array(q0["eje"], float) * (1 if np.dot(q0["eje"], q["eje"]) > 0 else -1)), "palma": q["palma"]} for l, q in qb.items()} if q0["tipo"] == "gancho" else {}
        for l in mb: momentos(o, l, c, qb[l], toca - 0.62 * L, toca, corre=(AG.mano(b.t, l, c.d, me[l], e), sue + 0.05, ya) if me else None); o.tiene[l] = c
        espera(o, max(0.0, sue - o.t)); modo = modo_de(c, fb, "colgando" if a.modo == "colgando" else None); modo = _sentado(modo) if o.asiento else modo; suelta(s, c, sue, 0.55 * L)
        porte(o, c, sue + 0.08, ya, modo, mb, _dif(giro, hb), coge={**qb, **me}); g.mira += [(max(0, t - 0.7), b.id), (t + 0.10, c.nombre), (sue - 0.05, b.id), (ya + 0.3, None)]; b.mira += [(max(0, t - 1.0), g.id), (t + 0.15, c.nombre), (ya - 0.2, g.id), (ya + 0.5, None)]; suena.append(dict(s=toca + 0.1, que=f"{b.id} coge {c.nombre}", en=P[:2], fuerza=0.3)); espera(s, max(0.05, sue + 0.55 * L - s.t)); espera(o, max(0.05, ya - 0.10 - o.t))
    def recibe(o, c, a, mb, P, giro, hb, s):
        """Por dónde la coge quien la recibe: por el mismo sitio, un palmo más allá, para no cogerle la mano al otro."""
        r = toma(o, c, a.modo, mb, 0, P, giro)
        for l, q in r.items():
            suya = next((np.array(m[-1].q["p"], float) for m in s.g.manos.values() if m and m[-1].cosa is c and np.linalg.norm(np.array(m[-1].q["p"], float) - np.array(q["p"], float)) < 0.09), None)
            if suya is None: continue
            if q["tipo"] == "gancho": r[l] = AG.en_el_arco(c.d, q, 0.088 * (1 if (_rot("z", _dif(giro, hb)) @ np.array(q["eje"], float))[1] <= 0 else -1)); continue      # al lado de la otra mano y más cerca de él; en cuanto se la sueltan, la corre al medio
            hacia = _en(_dif(hb, giro), (0, 1, 0)) if np.ndim(giro) == 0 else np.array([0.0, 0, 1]); u = _une(np.array(q["eje"], float)) if q.get("eje") is not None and q["tipo"] != "lados" else hacia; sg = 1 if u @ hacia >= -1e-6 else -1; r[l] = {**q, "p": tuple(np.array(q["p"], float) + sg * u * min(0.095, 0.32 * max(c.d["tam"][0], c.d["tam"][1] if abs(u[1]) > 0.5 else 0, c.d["tam"][2] if abs(u[2]) > 0.5 else 0)))}
            if abs(u[2]) > 0.5: r[l] = {**q, "p": (q["p"][0], q["p"][1], float(np.clip(q["p"][2] + 0.09 * (1 if np.ndim(giro) == 0 else -1), 0.03, c.d["tam"][2] - 0.03)))}      # en algo de pie, por encima de la otra mano
        return r
    def llena(s, q, c):
        g = s.g; k = g.t.k; manos = [l for l, x in s.tiene.items() if x is c]; H = c.d.get("dentro")
        if not H: av.append(f"{g.id}: «{c.nombre}» no se puede llenar"); return
        en = q.get("en"); ho = 0.10 * g.t.alto; p = None if en is None or not M.honda else M.sitios(en, s.p, ho) if isinstance(en, str) else np.array(en, float)
        if M.honda and p is None: p = M.sitios("agua", s.p, ho)
        if p is None: av.append(f"{g.id}: no hay agua donde llenar «{c.nombre}»: se queda como está"); return
        p = np.array(p, float)[:2]; d = p - s.p; h = _a_giro(d) if np.linalg.norm(d) > 0.05 else s.h; e = c.e; sg = 1 if manos[0] == "L" else -1; rel = junto_a(s, c, manos[0]) if len(manos) < 2 else np.array([0.0, -(0.27 * k + 0.04 * e), 0]); hz = float(M.honda(*p)); nv = float(M.nivel(*p)); R, rb, hb, H1 = H[1] * e, H[0] * e, H[2] * e, H[3] * e
        be = next((b for b in range(30, 76 if c.d.get("asa") else 37, 3) if hz >= (H1 * np.cos(np.radians(b)) - R * np.sin(np.radians(b)) + rb * np.sin(np.radians(b)) + 0.025)), 75 if c.d.get("asa") else 36); bajo = min(-0.02, max(-hz + rb * np.sin(np.radians(be)) + 0.01, -(H1 * np.cos(np.radians(be)) - R * np.sin(np.radians(be)) + 0.05)))
        if len(manos) < 2 and c.d.get("asa"): rel = rel + [0, c.d["asa"]["en"][2] * e * np.sin(np.radians(be)), 0]      # al tumbarlo, el asa se echa hacia delante: es ella la que tiene que quedar a mano, y no la base
        ve(s, p - _en(h, rel)[:2], h); t = s.t; L = 1 / s.r
        if hz < 0.06: av.append(f"{g.id}: ahí solo hay {100 * hz:.0f} cm de agua: «{c.nombre}» se llena a medias")
        cu = float(np.clip(q.get("cuanto", 1.0), 0.05, 1)) * float(np.clip(hz / 0.10, 0.25, 1)); a = c.va[-1]; mete = t + 0.15 + 0.75 * L; moja = mete - 0.18; saca = mete + (0.45 + 0.75 * cu) * L; f = AG.carga_de(AG.pesa(c.d, cu, e), g.t.alto); ya = saca + (0.85 + 1.2 * min(f, 0.4)) * L
        c.va.append(SimpleNamespace(tipo="agua", t0=t + 0.10, t1=mete, P=np.append(p, nv + bajo), R=_rot("z", h + a.giro), tumba=be, hacia=h, quien=g.id, hasta=saca, manos=manos, nivel=nv, sube=None)); c.llena += [(mete - 0.05, c.llena[-1][1]), (saca - 0.30, max(cu, c.llena[-1][1]))]
        if f > 0.10 and len(manos) < 2 and all(l not in s.tiene for l in "LR" if l != manos[0]): s.ayuda = True
        porte(s, c, saca, ya, a.modo, manos, a.giro, coge=a.coge); g.mira += [(max(0.0, t - 0.9), c.nombre), (ya - 0.2, None)]; suena.extend([dict(s=moja, que=f"{c.nombre} entra en el agua", en=p, fuerza=0.5), dict(s=saca + 0.15, que=f"{c.nombre} sale chorreando", en=p, fuerza=0.6)]); espera(s, ya - 0.10 - t)
    def vacia(s, q, c):
        g = s.g; k = g.t.k; manos = [l for l, x in s.tiene.items() if x is c]; P = donde(s, q.get("en"), c); L = 1 / s.r
        if P is not None: P = np.append(P[:2], suelo_en(P)); d = P[:2] - s.p; h = _a_giro(d); ve(s, P[:2] - _en(h, (0, -0.62 * k, 0))[:2], h)
        t = s.t; a = c.va[-1]; ya = t + 0.65 * L; fin = ya + (0.5 + 1.0 * c.llena[-1][1]) * L; c.va.append(SimpleNamespace(tipo="vierte", t0=t + 0.05, t1=ya, quien=g.id, manos=manos, hasta=fin, giro=a.giro, modo=a.modo)); c.llena += [(ya - 0.15, c.llena[-1][1]), (fin, 0.0)]; porte(s, c, fin + 0.05, fin + 0.7 * L, a.modo, manos, a.giro, coge=a.coge)
        g.mira += [(max(0.0, t - 0.3), tuple(P) if P is not None else c.nombre), (fin + 0.3, None)]; suena.append(dict(s=ya - 0.1, que=f"cae el agua de {c.nombre}", en=s.p, fuerza=0.5)); espera(s, fin + 0.65 * L - t)
    def bebe(s, q, c):
        g = s.g; manos = [l for l, x in s.tiene.items() if x is c]; t = s.t; L = 1 / s.r; a = c.va[-1]; ya = t + 0.75 * L; fin = ya + float(q.get("seg", 1.5)) * L
        if "boca" not in c.d: av.append(f"{g.id}: de «{c.nombre}» no se bebe"); return
        c.va.append(SimpleNamespace(tipo="boca", t0=t, t1=ya, quien=g.id, manos=manos, hasta=fin)); porte(s, c, fin, fin + 0.75 * L, a.modo, manos, a.giro, coge=a.coge); suena.append(dict(s=ya + 0.2, que="bebe", en=s.p, fuerza=0.3)); s.g.busca.append((ya, fin)); espera(s, fin + 0.7 * L - t)
    def ensena(s, q, c):
        g = s.g; manos = [l for l, x in s.tiene.items() if x is c]; t = s.t; L = 1 / s.r; a = c.va[-1]; ya = t + 0.65 * L; fin = ya + float(q.get("seg", 1.4)) * L; o = S.get(q.get("a"))
        if o is not None: s.asiento or ve(s, s.p, _a_giro(o.p - s.p)); t = s.t; ya, fin = t + 0.65 * L, t + 0.65 * L + float(q.get("seg", 1.4)) * L
        porte(s, c, t, ya, "ensena", manos, a.giro, coge=a.coge); porte(s, c, fin, fin + 0.65 * L, a.modo, manos, a.giro, coge=a.coge); g.mira += [(t + 0.1, c.nombre), (ya + 0.25, o.g.id if o is not None else None), (fin, None)]; espera(s, fin + 0.6 * L - t)
    def lee_(s, q, c):
        """Se pone a leerlo, y ahí se queda, con los ojos en ello: sentado, en el regazo o encima de la mesa; de pie, a la altura del pecho."""
        manos = [l for l, x in s.tiene.items() if x is c]; t = s.t; a = c.va[-1]
        if not s.asiento and a.modo != "ensena": porte(s, c, t, t + 0.65 / s.r, "ensena", manos, a.giro, coge=a.coge)
        s.g.mira += [(t + 0.05, c.nombre)]; espera(s, float(q.get("seg", 4.0))); s.i < len(s.g.hace) and s.g.mira.append((s.t, None))
    def cambia(s, q, c):
        manos = [l for l, x in s.tiene.items() if x is c]
        if len(manos) != 1 or any(x is not c for x in s.tiene.values()): av.append(f"{s.g.id}: no puede cambiar «{c.nombre}» de mano: tiene las dos ocupadas"); return
        l = manos[0]; o = "L" if l == "R" else "R"; t = s.t; L = (1 + 0.45 * float(np.clip(max(c.d["tam"]) * c.e - 0.5, 0, 1))) / s.r; a = c.va[-1]; ya = t + 0.50 * L; toca = ya + 0.02; sue = toca + 0.35 * L; q0 = a.coge[l]; mo = "cruzada" if tumbada(c) else "centro"; porte(s, c, t, ya, mo, [l], a.giro, coge=a.coge); P, R = _queda(s.g, c, mo, [l], a.coge, a.giro); u = _une(np.array(q0.get("eje") or (0, 0, 1), float)); sg = np.sign((R @ u)[0] * (1 if o == "L" else -1)) if abs((R @ u)[2]) < 0.6 else np.sign((R @ u)[2]); qb = {**q0, "p": tuple(np.array(q0["p"], float) + u * 0.095 * sg / c.e)}
        if tumbada(c): V = [elige(s.g, o, c, P, R, V=[{**qb, "palma": tuple(_rot("z", x) @ np.array(qb["palma"], float)), "eje": tuple(b * u)}], coste=True) for x in range(0, 360, 20) for b in (1, -1)]; qb = V[int(np.argmin([x[1] + d[0] for x, d in zip(V, tumba(s, c, o, [x[0] for x in V]))]))][0]      # y como luego se pueda dejar sin retorcerse
        else: qb = elige(s.g, o, c, P, R, q=qb)
        # al lado de la otra, o encima. Lo largo se cambia con más calma: la punta recorre mucho
        momentos(s, o, c, qb, toca - 0.5 * L, toca); m = s.g.manos[l][-1]; m.suelta, m.fin = sue, sue + 0.5 * L; del s.tiene[l]; s.tiene[o] = c; porte(s, c, sue + 0.05, sue + 0.6 * L, a.modo, [o], a.giro, coge={o: qb}); s.g.mira += [(t, c.nombre), (sue + 0.3, None)]; espera(s, sue + 0.6 * L - t)
    def al_brazo(s):
        """Una mano libre, para saludar o para señalar: lo que lleva con las dos, si pesa poco y cabe (una pelota, un paquete), se lo pasa a la cadera y lo sujeta con el brazo izquierdo. False si no se puede, o si luego va a hacer algo más con ello."""
        g = s.g; c = s.tiene.get("L"); k = g.t.k; L = 1 / s.r; a = c.va[-1] if c is not None else None; t = s.t
        if a is None or c is not s.tiene.get("R") or a.tipo != "porte" or a.modo != "delante" or c.d.get("eje_rueda") or a.coge["L"]["tipo"] != "lados" or max(c.d["tam"]) * c.e > CABE[0] * k ** 0.5 or kilos(c) > CABE[1] * k * k or any(v in DE_MANOS for v, _ in g.hace[s.i:]): return False
        q = a.coge["L"]; e_ = _rot("z", -a.giro) @ [0, -1.0, 0]; n = np.array(q["palma"], float) * [1, 1, 0]; n = _une(n); me = np.array([0, 0, 0.5 * c.d["tam"][2]]); r = float(abs((np.array(q["p"], float) - me) @ n)); bola = c.d.get("forma") == "bola"; V = []
        for y in (0, 15, 30) if bola else (0,):                # la palma, por fuera y algo por debajo; los dedos, hacia abajo y hacia delante: lo que deje el brazo más cómodo
            w = n * np.cos(np.radians(y)) + [0, 0, np.sin(np.radians(y))]
            for x in (15, 35, 55, 75, 90): d = e_ * np.cos(np.radians(x)) - np.array([0, 0, np.sin(np.radians(x))]); V.append({**q, "p": tuple(me - w * (0.5 * c.d["tam"][2] if bola else r)), "palma": tuple(w), "dedos": tuple(_une(d - w * (d @ w)))})
        q = elige(g, "L", c, *_queda(g, c, "cadera", ["L"], a.coge, a.giro), V=V); m, o = g.manos["L"][-1], g.manos["R"][-1]; m.corre = (AG.mano(g.t, "L", c.d, q, c.e), t + 0.10 * L, t + 0.65 * L); o.suelta, o.fin = t + 0.15 * L, t + 0.65 * L; del s.tiene["R"]
        porte(s, c, t + 0.05, t + 0.75 * L, "cadera", ["L"], a.giro, coge={"L": q}); g.mira += [(t, c.nombre), (t + 0.5 * L, None)]; espera(s, 0.70 * L); return True
    def entre_dos(s, o, q, c, manda):
        """Los dos a la vez: cada uno a un lado, la levantan juntos y van a la par."""
        c.entre = True
        lados = c.d.get("entre_dos") == "asas"; k = 0.5 * (s.g.t.k + o.g.t.k); d = manda[min(1, len(manda) - 1)] - c.p[:2] if manda is not None else _en(s.h, (0, -1, 0))[:2]; h = _a_giro(d) if np.linalg.norm(d) > 0.1 else s.h; x = c.d["tam"][0] / 2 * c.e; u = _en(h, (1, 0, 0))[:2]
        if not lados and manda is None and getattr(c, "donde_sea", False): c.giro = -90.0 * AG.puntas(c.d, k / c.e)[0]; c.va[:] = [en_suelo(c, c.p, c.giro)]; c.va[0].t0 = c.va[0].t1 = -9.0      # nadie dice hacia dónde: de lado a lado de la escena, que se vea a los dos
        if not lados:                                          # algo largo y sin asas: uno en cada punta, cara a cara, y el de delante va de espaldas
            return cara_a_cara(s, o, q, c, h)
        sep = x + ENTRE * k; pos = [c.p[:2] + u * sep, c.p[:2] - u * sep]; cr = np.linalg.norm(s.p - pos[0]) + np.linalg.norm(o.p - pos[1]) > np.linalg.norm(s.p - pos[1]) + np.linalg.norm(o.p - pos[0]); par = [(s, pos[1] if cr else pos[0], cr), (o, pos[0] if cr else pos[1], not cr)]
        for w, a, _ in par: ve(w, a, h)
        t = max(s.t, o.t); [espera(w, t - w.t) for w, *_ in par]; giro = h if abs(_dif(c.giro, h)) < 90 else h + 180; c.giro = giro; c.va[-1].R = _rot("z", giro); f = 0.5 * AG.carga_de(AG.pesa(c.d, c.llena[-1][1], c.e), s.g.t.alto); L = 1 / min(s.r, o.r); de_antes = bool(q.get("ya")) and t < 0.05; toca = -8.0 if de_antes else t + 0.10 + 1.0 * L; sube = toca + 0.30 + 0.5 * f; ya = sube + 1.0 * L * (1 + f); qs = {}      # `ya`: cuando empieza el plano ya lo llevan
        for w, _, izq in par:                                  # quien va a la izquierda del camino lo lleva a su derecha; y cada uno, del asa que tiene a su lado, no de la otra dándole la vuelta
            l = "R" if not izq else "L"; R0 = _rot("z", _dif(giro, w.h)); P0 = _rot("z", -w.h) @ np.append(c.p[:2] - w.p, 0); i = int(np.argmin([np.linalg.norm((P0 + R0 @ np.array(p["p"], float))[:2]) for p in c.d["puntos"]])); asa = np.array(c.d["puntos"][i]["p"], float); qs[w.g.id] = {l: elige(w.g, l, c, P0, R0, i, V=[x for x in variantes(c, l, i) if np.linalg.norm(np.array(x["p"], float) - asa) < 0.02])}; momentos(w, l, c, qs[w.g.id][l], toca - 0.95 * L, toca); w.tiene[l] = c; w.g.mira += [(max(0, t - 0.6), c.nombre), (ya - 0.2, None)] if not de_antes else []
        c.va.append(SimpleNamespace(tipo="entre", t0=sube, t1=ya, quienes=[w.g.id for w, *_ in par], coge=qs, giro=giro, lados=True, modo="entre")); c.quienes = [w.g.id for w, *_ in par]; [espera(w, ya - 0.05 - w.t) for w, *_ in par]; s.con, o.con = o, s; de_antes or suena.append(dict(s=sube, que=f"levantan {c.nombre}", en=c.p[:2], fuerza=0.5))
    def cara_a_cara(s, o, q, c, h):
        k = 0.5 * (s.g.t.k + o.g.t.k); eje, *pu = AG.puntas(c.d, k / c.e); u = _en(c.giro + 90 * eje, (1, 0, 0))[:2]; sep = c.d["tam"][eje] / 2 * c.e + PUNTA * k; pos = [c.p[:2] + u * sep, c.p[:2] - u * sep]; cr = np.linalg.norm(s.p - pos[0]) + np.linalg.norm(o.p - pos[1]) > np.linalg.norm(s.p - pos[1]) + np.linalg.norm(o.p - pos[0]); par = [(s, pos[1] if cr else pos[0], -1 if cr else 1), (o, pos[0] if cr else pos[1], 1 if cr else -1)]
        for w, a, _ in par: ve(w, a, _a_giro(c.p[:2] - a))
        t = max(s.t, o.t); [espera(w, t - w.t) for w, *_ in par]; f = 0.5 * AG.carga_de(AG.pesa(c.d, c.llena[-1][1], c.e), s.g.t.alto); L = 1 / min(s.r, o.r); de_antes = bool(q.get("ya")) and t < 0.05; toca = -8.0 if de_antes else t + 0.10 + 1.15 * L; sube = toca + 0.30 + 0.5 * f; ya = sube + 1.0 * L * (1 + f); qs = {}
        for w, _, sg in par:
            Ro = _rot("z", _dif(c.giro, w.h)); lejos, an, z = pu[0 if sg > 0 else 1]; qs[w.g.id] = {l: {**AG.punto("lados", tuple(np.eye(3)[eje] * sg * lejos + [0, 0, z] + Ro.T @ [(1 if l == "L" else -1) * an, 0, 0]), tuple(Ro.T @ [-1.0 if l == "L" else 1.0, 0, 0]), dedos=tuple(Ro.T @ np.array([0, -0.93, -0.36])))} for l in "LR"}
            for l in "LR": momentos(w, l, c, qs[w.g.id][l], toca - 1.10 * L, toca); w.tiene[l] = c
            w.g.mira += [(max(0, t - 0.6), c.nombre), (ya - 0.2, (o if w is s else s).g.id), (ya + 1.2, None)] if not de_antes else []
        c.va.append(SimpleNamespace(tipo="entre", t0=sube, t1=ya, quienes=[w.g.id for w, *_ in par], coge=qs, giro=c.giro, lados=False, modo="entre")); c.quienes = [w.g.id for w, *_ in par]; [espera(w, ya - 0.05 - w.t) for w, *_ in par]; s.con, o.con = o, s; de_antes or suena.append(dict(s=sube, que=f"levantan {c.nombre}", en=c.p[:2], fuerza=0.5))
    def juntos(s, a, sigue=False):
        """Van a la par: el mismo camino, cada uno por su lado. En una curva giran los dos con ella, y mientras dura el de fuera, que anda más, va más deprisa."""
        o = s.con; t = max(s.t, o.t); [espera(w, t - w.t) for w in (s, o)]; m = 0.5 * (s.p + o.p); K = np.vstack([m, np.reshape(np.array(a, float), (-1, np.shape(a)[-1]))[:, :2]]); d = K[1] - m; a_una = abs(_dif(s.h, o.h)) < 90; v = min(vel(s), vel(o)) * (1.0 if a_una else 0.62)
        g = np.zeros(len(K)); trozos = lambda q: np.linalg.norm(np.diff(q, axis=0), axis=1)
        if a_una and len(K) > 2: C = MV.redondea(K); i = np.linspace(0, len(C) - 1, 1 + max(2, int(round(trozos(C).sum() / 0.25)))).round().astype(int); g = np.unwrap(np.arctan2(*np.gradient(C, axis=0).T[::-1]))[i]; g -= g[0]; K = C[i]
        for w in (s, o):
            e = w.p - m; Kw = K + np.stack([np.cos(g) * e[0] - np.sin(g) * e[1], np.sin(g) * e[0] + np.cos(g) * e[1]], 1); de_espaldas = abs(_dif(_a_giro(d), w.h)) > 60
            pon(w, *(("camina", {"a": [float(x) for x in p], "vel": v * float(b / max(1e-6, a)), "sigue": sigue, "animo": w.g.animo, **({"mirando": float(w.h)} if de_espaldas else {})}) for p, a, b in zip(Kw[1:], trozos(K), trozos(Kw))))
    def dejan(s, c):
        o = s.con; t = max(s.t, o.t); [espera(w, t - w.t) for w in (s, o)]; m = 0.5 * (s.p + o.p); a = c.va[-1]; P = np.append(m, suelo_en(m)); giro = a.giro + _dif(s.h, s.h0) if hasattr(s, "h0") else a.giro; an = en_suelo(c, P, giro); L = 1 / min(s.r, o.r); an.t0, an.t1 = t + 0.1, t + 0.1 + 1.05 * L; c.va.append(an); c.p, c.giro = P, giro
        for w in (s, o): suelta(w, c, an.t1 + 0.10, 0.6 * L); w.g.mira += [(t, tuple(P)), (an.t1 + 0.3, None)]; espera(w, an.t1 + 0.7 * L - w.t)
        c.quienes = []; s.con = o.con = None; suena.append(dict(s=an.t1, que=f"dejan {c.nombre}", en=P[:2], fuerza=0.6))
    def adonde(s, q):
        """«Hasta la orilla», «hacia su padre», «por la calle»: el punto o el camino, desde donde está ahora (None si aquí no hay eso), y si es un sitio y no una persona o una cosa."""
        if AG._llano(q["a"]) == "donde estaba": return np.array(s.g.sitio, float), True
        o = next((x for n, x in S.items() if AG._llano(n) == AG._llano(q["a"])), None); c = next((x for n, x in C.items() if AG._llano(n) == AG._llano(q["a"])), None)
        if o is not None: d = s.p - o.p; return o.p + d / max(1e-6, np.linalg.norm(d)) * 0.9, False
        if c is not None: d = s.p - c.p[:2]; return c.p[:2] + d / max(1e-6, np.linalg.norm(d)) * 0.7, False
        a = M.sitios(q["a"], s.p - s.g.desvio, _hondo(q.get("hasta"), s.g.t.alto)); return None if a is None else np.array(a, float)[..., :2] + s.g.desvio, True      # quien va con otros, por el camino de todos y a su lado
    for s in S.values():                                       # quien empieza el plano andando ya viene andando, y de cara adonde va: ni arranca de parado ni da la vuelta delante de la cámara
        v, q = next(iter(s.g.hace), ("", {})); a = q.get("a"); v1, q1 = next(((x, y) for x, y in s.g.hace if x not in ("gesto", "cara")), ("", {}))
        if v1 == "sienta" and q1.get("ya"): s.asiento = su_asiento(s, q1)[2]; continue      # lo está desde el principio, aunque lo primero que haga sea saludar
        if v == "sienta" and not q.get("ya") and M.asientos.get(q.get("en")) is not None and not s.g.en_marcha and np.linalg.norm((P := su_asiento(s, q)[0]) - s.p) > 0.9: h = _a_giro(AS.camino(M.asientos[q["en"]], P, s.p)[0] - s.p); s.g.en_marcha, s.g.giro, s.h = True, h, h      # quien se va a sentar llega andando
        if s.g.en_marcha or v not in MV.VELOCIDAD or v in MV.RUMBO or "mirando" in q: continue
        if isinstance(a, str): a = adonde(s, q)[0]
        d = [] if a is None else [x for x in np.reshape(np.array(a, float), (-1, np.shape(a)[-1]))[:, :2] - s.p if np.linalg.norm(x) > 0.5]; h = _a_giro(d[0]) if len(d) else s.h
        if ("a" not in q or len(d)) and (not s.g.giro or abs(_dif(h, s.g.giro)) < 40): s.g.en_marcha, s.g.giro, s.h = True, h, h      # salvo que se haya dicho que mira a otro lado: entonces, primero se vuelve
    def uno(s):
        v, q = s.g.hace[s.i]; s.i += 1
        if v == "sienta": return sienta(s, q)
        if s.asiento and (v in MV.VELOCIDAD or v in ("gira", "salta", "agacha")): levanta(s)
        elif s.asiento and v == "espera": return espera(s, q.get("seg", MV.QUIETO["espera"]))
        hace = {"coge": coge, "deja": deja, "da": da, "llena": llena, "vacia": vacia, "bebe": bebe, "ensena": ensena, "cambia": cambia, "lee": lee_}.get(v)
        if v == "cara": s.g.pone_cara.append((s.t, q["cual"])); return espera(s, 1.6) if s.i == len(s.g.hace) else None      # la última, que dé tiempo a verla
        if v == "gesto":                                       # cuando le toca, y con una mano libre
            if len(s.tiene) > 1 and not al_brazo(s): av.append(f"{s.g.id}: tiene las dos manos ocupadas y no puede hacer «{q['cual']}»; eso se salta"); return
            s.g.a_su_hora.append((q["cual"], s.t + 0.1, q.get("seg", 2.0))); return espera(s, q.get("seg", 2.0))
        if hace is None:
            q = dict(q); luego = None
            if isinstance(q.get("a"), str):
                a, sitio = adonde(s, q); por = AG._llano(q["a"]).startswith("por ")
                if sitio: q["sigue"] = por; q.pop("hasta", None)
                if sitio and not por and np.ndim(a) > 1: luego = {"a": a[1:], "sigue": True, "vel": vel(s), "animo": s.g.animo}; a = a[0]      # al otro lado de la calle, sigue por la acera, y andando
                if a is None: av.append(f"{s.g.id}: no sé dónde está «{q['a']}»; no va"); return
                q["a"] = [float(x) for x in a[:2]] if np.ndim(a) == 1 else a
            if v in MV.VELOCIDAD and s.con is not None and "a" not in q: q["a"] = s.p + _en(s.h, (0, -1, 0))[:2] * max(float(q.get("metros") or 3.0), M.tramo * bool(q.get("sigue")))      # «llevan un sofá», sin decir adónde: hacia donde mira el primero
            if v in MV.VELOCIDAD and s.con is not None: K = np.reshape(np.array(q["a"], float), (-1, 2)); return juntos(s, K + 0.5 * (s.con.p - s.p) * (len(K) > 1), bool(q.get("sigue")))
            if q.get("sigue") and "metros" in q: q["metros"] = max(float(q["metros"]), M.tramo)
            if v in MV.VELOCIDAD and "vel" not in q: q["vel"] = min(MV.vel_de(v, q.get("animo", m), k) for k, m in s.g.a_la_par or [(s.g.t.k, s.g.animo)]) * prisa * float(np.clip(1 - 0.9 * fuerza(s.g), 0.6, 1))
            q.setdefault("animo", s.g.animo); return pon(s, (v, q), ("camina", luego) if luego else None)
        c = busca_cosa(s, q.get("que"))
        if c is None: return
        o = S.get(q.get("con")) or next((x for n, x in S.items() if q.get("con") and AG._llano(n) == AG._llano(q["con"])), None)
        if v == "coge" and o is not None: adelanta(o); talla(c, s.g); c.puesta or situa(s, c); a = q.get("a"); manda = por_donde(s, a, c) if a is not None else None; entre_dos(s, o, q, c, manda); return juntos(s, manda, isinstance(a, str) and AG._llano(a).startswith("por ")) if manda is not None else None
        if v == "deja" and s.con is not None: return dejan(s, c)
        if v != "coge" and not any(x is c for x in s.tiene.values()): coge(s, {}, c)      # para dar algo, primero hay que cogerlo
        hace(s, q, c)
    def adelanta(o):
        while o.i < len(o.g.hace) and o.g.hace[o.i][0] != "da": uno(o)      # si el otro también tiene que dar algo, que lo dé después
    for c in C.values():                                       # lo que ya lleva puesto alguien al empezar
        c.va.append(en_suelo(c, c.p, c.giro)); c.va[0].t0 = c.va[0].t1 = -9.0; c.quienes = []
        if c.quien:
            s = S.get(c.quien)
            if s is None: av.append(f"«{c.nombre}» lo lleva «{c.quien}», que no está"); continue
            talla(c, s.g); modo = modo_de(c, 0, getattr(c, "modo", None)); modo = _sentado(modo) if s.asiento else modo; manos = manos_de(c, modo, [l for l in "LR" if l not in s.tiene], s.g.mano); f = 0.36 * s.g.t.k + (0.5 * c.d["tam"][1] * c.e if len(manos) > 1 else 0); en = c.d.get("en_hombro")
            if modo == "hombro" and en: m = s.g.mano; qs = toma(s, c, "pecho", manos, 0, np.append(s.p + _en(s.h, (0, -f, 0))[:2], suelo_en(s.p) + 0.5 * s.g.t.alto), s.h) if len(manos) > 1 else {m: en}; donde_ = _queda(s.g, c, "hombro", [m], {**qs, m: en}); suya = elige(s.g, m, c, *donde_, q=en) if AG.TIPOS[en["tipo"]]["sobre"] == "barra" else _apoya(s.g, m, c, *donde_); manos = [m]; momentos(s, m, c, suya, -9.0, -8.0); s.tiene[m] = c; porte(s, c, -7.0, -6.0, modo, manos, 0.0, coge=qs if len(qs) > 1 else {m: suya}, lado=m); continue
            qs = toma(s, c, modo, manos, 0, np.append(s.p + _en(s.h, (0, -f, 0))[:2], suelo_en(s.p) + 0.5 * s.g.t.alto), s.h) if len(manos) > 1 else {manos[0]: _su_punto(c, modo, manos[0])}      # en una mano, como la lleva sale de cómo la coge: derecha
            for l in manos: momentos(s, l, c, qs[l], -9.0, -8.0); s.tiene[l] = c
            porte(s, c, -7.0, -6.0, modo, manos, 0.0, coge=qs)
        elif c.e is None and not any(q.get("que") for g in G for _, q in g.hace): c.e = 1.0
    while any(s.i < len(s.g.hace) for s in S.values()): s = min((s for s in S.values() if s.i < len(s.g.hace)), key=lambda s: s.t); uno(s)
    for c in C.values(): c.e = c.e or 1.0
    return av, suena, (min if _se_va(G) else max)([s.t for s in S.values()] or [0.0])      # si acaban andando, lo que dura el primero que se queda sin camino: que ninguno se pare antes que los demás


# ---- el cuerpo que alcanza y que carga
FINO = 2e-4      # cuándo se da por buena una postura: lo que ya no mejora al darle otra vuelta
AGACHA = np.array([(0.20, 0.15, 31.0, 20.0), (0.14, 0.40, 12.0, 9.0)])      # con qué se baja a por algo: lo que admite la cadera, hacia atrás y hacia abajo (partes de quien mide 1,70), y la espalda, por la cintura y por el pecho (grados). Primero, si es ligero; después, si pesa
ATADO = 0.03      # qué parte de lo que admite cada número de la postura puede cambiar de velocidad de un fotograma a otro, sin que cueste


def _a_una(A, g, d, W):
    """El paso de todos los fotogramas a la vez. `A` (N, 9, 9) y `g` (N, 9): lo de cada uno; `d` (N, 9): lo que ya se aparta de como andaba; `W` (9,): lo que cuesta cada cambio de velocidad, que ata cada fotograma a los dos de
    antes y los dos de después. De dos en dos, el sistema queda en tres bandas de bloques."""
    n = len(A); q = np.diff(d, 2, axis=0) * W; b = -g.copy(); b[2:] -= q; b[1:-1] += 2 * q; b[:-2] -= q; c0, c1, c2 = np.zeros(n + 2), np.zeros(n + 2), np.zeros(n + 2); c0[:n - 2] += 1; c0[1:n - 1] += 4; c0[2:n] += 1; c1[:n - 2] -= 2; c1[1:n - 1] -= 2; c2[:n - 2] = 1
    if n % 2: A, b, n = np.concatenate([A, np.eye(9)[None]]), np.concatenate([b, np.zeros((1, 9))]), n + 1
    m = n // 2; w = np.diag(W); B, C, b = np.zeros((m, 18, 18)), np.zeros((m - 1, 18, 18)), b.reshape(m, 18, 1); e = c0[:n, None, None] * w; B[:, :9, :9], B[:, 9:, 9:] = A[::2] + e[::2], A[1::2] + e[1::2]; B[:, :9, 9:] = B[:, 9:, :9] = c1[0:n:2, None, None] * w
    C[:, :9, :9], C[:, :9, 9:], C[:, 9:, 9:] = c2[0:n - 2:2, None, None] * w, c1[1:n - 2:2, None, None] * w, c2[1:n - 2:2, None, None] * w; F = []
    for j in range(m):
        if j: B[j] -= C[j - 1] @ F[-1][:, :18]; b[j] -= C[j - 1] @ F[-1][:, 18:]
        F.append(np.linalg.solve(B[j], np.concatenate([C[j].T if j < m - 1 else np.zeros((18, 18)), b[j]], 1)))
    x = np.empty((m, 18)); x[-1] = F[-1][:, 18]
    for j in range(m - 2, -1, -1): x[j] = F[j][:, 18] - F[j][:, :18] @ x[j + 1]
    return x.reshape(n, 9)[:len(d)]


def postura(t, x0, manos, tob, tira=None, vueltas=16, x=None, piernas=0.0, liso=True, ref=None, inclina=None, ante=(), rod=None, lleva=None, coge=None, guia=None, sentado=None):
    """De una postura (nueve números por fotograma: faena._huesos), la más parecida con la que las manos llegan. `manos`: {lado: (muñeca (N, 3), cuánto cuenta (N,))}; `tira`: hacia dónde tira lo que lleva (N, 2), en metros; `piernas`, de 0 a 1:
    cuánto lo hace con ellas y no con la espalda (lo que pesa). `ref`: a qué se tiene que parecer, si no es a `x0`. `inclina`: lo que se
    echa el tronco al otro lado de lo que pesa (N, 2), en grados: hacia delante y hacia su izquierda; lo que falte para no caerse lo pone la cadera. `ante`: lo que tiene entre las piernas o delante de ellas (`_en_medio`), en lo que no se mete
    ninguna, con las rodillas hacia `rod`. `lleva`: {lado: (N,)}, cuándo esa mano ya solo lleva lo que tiene; y `coge`, cuándo tiene cogido algo
    que está quieto en su sitio: si está bajo, no se agacha más de lo que pide un brazo casi recto. `guia`: por dónde se levanta o se agacha con lo que cuelga de él (N, 9), y cuánto lleva ya subido (N,). `sentado` (N,), de 0 a 1: la cadera se queda en el asiento, y alcanza con la espalda y los brazos."""
    n, k = len(x0), t.k; ho = lambda v: np.maximum(0, v); base = (x0 if inclina is None else x0 + np.stack([0 * x0[:, 0]] * 3 + [inclina[:, 0], inclina[:, 1], 0 * x0[:, 0], 0.35 * inclina[:, 0], 0.35 * inclina[:, 1], 0 * x0[:, 0]], 1)) ; ref = base if ref is None else ref; en = np.zeros((n, 1), bool) if guia is None else guia[1][:, None] < 1; ref = np.where(en, x0 + guia[0] + (base - x0) * guia[1][:, None], ref) if en.any() else ref; fiel = 0.5 + FIEL * en; sig = np.array([0.07 * k, 0.12 * k, (0.27 + 0.13 * piernas) * k, 15 - 4 * piernas, 7, 15, 11 - 3 * piernas, 6, 15]); com = lambda q: (0.44 * 0.5 * (q["cadera"]["L"] + q["cadera"]["R"]) + 0.40 * q["esp"] + 0.16 * q["cabeza"])[:, :2]
    q0 = FA._huesos(t, x0); c0 = com(q0); g0 = {l: np.maximum(0.985, np.linalg.norm(tob[l] - q0["cadera"][l], axis=1) / t.pierna + 0.003) for l in "LR"}; tira = np.zeros((n, 2)) if tira is None else tira
    corre_ = lambda v, d: v if d == 0 or n < 12 else np.concatenate([v[d:], np.repeat(v[-1:], d, 0)]) if d > 0 else np.concatenate([np.repeat(v[:1], -d, 0), v[:d]])
    metas = [(l, corre_(W, d), np.minimum(w, corre_(w, d)) * (1 - (lleva or {}).get(l, 0.0)) if d else w) for l, (W, w) in manos.items() for d in ((0, 5, -4) if liso else (0,))]      # el cuerpo se adelanta: ya puede llegar a donde va a estar la mano dentro de un momento. Con la cosa ya en la mano, no: lo que sube y baja al andar lo haría ir agachado
    bajo = [(l, W, (coge or {}).get(l, np.zeros(n)) * suave(0.0, 0.15 * k, q0["hombro"][l][:, 2] - W[:, 2] - 0.93 * t.arm)) for l, (W, _) in manos.items()]; bajo = [x for x in bajo if x[2].any()]
    ba = np.zeros(n)                                           # lo que hay que bajar para llegar: sin ello, la cadera casi no se mueve de su altura, y quien lleva algo delante no anda en cuclillas
    for l, W, w in metas: ba = np.maximum(ba, w * np.clip(q0["hombro"][l][:, 2] - W[:, 2] - 0.93 * t.arm, 0, 0.8 * k))
    suyo = np.tile(sig, (n, 1)); suyo[:, 2] = 0.09 * k; suyo[:, [1, 2, 3, 6]] += ((AGACHA[0] + (AGACHA[1] - AGACHA[0]) * piernas) * [k, k, 1, 1] - suyo[:, [1, 2, 3, 6]]) * suave(0.0, 0.18 * k, _tapa(ba, 9, 5.0) if liso else ba)[:, None]      # y al agacharse por algo ligero se echa más hacia delante; por algo que pesa, dobla más las piernas
    de_pie = np.ones(n) if sentado is None else 1.0 - np.clip(sentado, 0, 1); suyo[:, :3] *= (0.04 + 0.96 * de_pie)[:, None]; ba = ba * de_pie
    def resto(x):
        q = FA._huesos(t, x); r = [(x - ref) / suyo * fiel]
        for l, W, w in metas: v = W - q["hombro"][l]; e = np.linalg.norm(v, axis=1) / t.arm; r += [(w * ho(e - 0.978))[:, None] / 0.008, (w * ho(0.42 - e))[:, None] / 0.06, (0.04 * w * (e - 0.93))[:, None] / 0.2]
        for l, W, w in bajo: r.append((w * ho(RECTO - np.linalg.norm(W - q["hombro"][l], axis=1) / t.arm))[:, None] / 0.02)
        for l in "LR": g = np.linalg.norm(tob[l] - q["cadera"][l], axis=1) / t.pierna; r += [ho(g - g0[l])[:, None] / 0.005, (de_pie * ho(0.46 - g))[:, None] / 0.04, (de_pie * ho(0.42 - (q["cadera"][l][:, 2] - tob[l][:, 2]) / t.pierna))[:, None] / 0.02]
        if ante: L, gr = _zancas(t, q, tob, rod); r += [_en_la_tripa(t, q, L, gr).reshape(n, 4, -1).max(2)[:, [0, 2]] / 0.025]; r += [w[:, None] * ho(np.minimum(gr, g) + 0.010 - _a_cuanto(b, P, R, L)).reshape(n, 4, -1).max(2) / 0.02 for b, P, R, w, g in ante if b]
        r += [(com(q) - c0 + tira) / (0.055 * k) * 0.9 * (0.12 + 0.88 * de_pie)[:, None], ho(np.abs(x[:, 8:9]) - 36) / 5, ho(np.abs(np.stack([x[:, 5], x[:, 5] + x[:, 8]], 1)) - GIRO) / 5, ho(x[:, 3:4] + x[:, 6:7] - 76) / 5, ho(x0[:, 3:4] - 10 - x[:, 3:4]) / 3]; return np.concatenate(r, 1)
    if x is None:                                              # se empieza ya agachado hacia lo que está bajo, con la cadera atrás: así no se busca de espaldas
        x = x0.copy(); x[:, 2] -= 0.55 * ba; x[:, 1] += 0.30 * ba; x[:, 3] += 62 * ba / k; x[:, 6] += 20 * ba / k
    x = x.copy(); paso = np.array([1e-3] * 3 + [0.05] * 6); lim = np.array([0.08] * 3 + [10.0] * 6); la = np.full(n, 0.03); r = resto(x); D = 1 / sig ** 2 * 0.25
    if liso and n > 6:                                         # todos los fotogramas a la vez, atados unos a otros por lo que cuesta cambiar de velocidad: sueltos, cada uno buscaba su manera de agacharse y saltaba de una a otra
        lib = sig.copy(); lib[[3, 6]] = (AGACHA[0] + (AGACHA[1] - AGACHA[0]) * piernas)[2:]; ata = 1 / (lib * ATADO) ** 2; la = 0.03; cuanto = lambda x, r: float((r ** 2).sum() + (ata * np.diff(x - x0, 2, axis=0) ** 2).sum()); co = cuanto(x, r); J = None
        for v in range(vueltas):
            if J is None: J = np.stack([(resto(x + np.eye(9)[i] * paso[i]) - r) / paso[i] for i in range(9)], 2); H, g = np.einsum("nri,nrj->nij", J, J), np.einsum("nri,nr->ni", J, r)
            y = x + np.clip(_a_una(H + np.eye(9) * D * (la * 40), g, x - x0, ata), -2 * lim, 2 * lim); r2 = resto(y); c2 = cuanto(y, r2)
            if c2 < co: fin = co - c2 < FINO * co; x, r, co, la, J = y, r2, c2, max(la * 0.3, 1e-4), None
            else: la, fin = la * 6.0, la > 1e3
            if fin: break
        return x, FA._huesos(t, x)
    for v in range(vueltas):                                   # cada fotograma, a su paso: si uno empeora, se vuelve atrás y lo intenta más corto
        J = np.stack([(resto(x + np.eye(9)[i] * paso[i]) - r) / paso[i] for i in range(9)], 2); y = x + np.clip(-np.linalg.solve(np.einsum("nri,nrj->nij", J, J) + np.eye(9) * D * (la * 40)[:, None, None], np.einsum("nri,nr->ni", J, r)[..., None])[..., 0], -lim, lim); r2 = resto(y); bien = (r2 ** 2).sum(1) < (r ** 2).sum(1); x = np.where(bien[:, None], y, x); la = np.clip(np.where(bien, la * 0.35, la * 5.0), 1e-4, 1e4); r = np.where(bien[:, None], r2, r)
        if liso and v % 5 == 4 and v < vueltas - 4: x = x0 + alisa(x - x0, 2.2); r = resto(x); la = np.minimum(la, 0.3)
    x = x0 + alisa(x - x0, 1.8) if liso else x; return x, FA._huesos(t, x)


def _angulos(M):
    """Los giros de una matriz Rz·Ry·Rx, en grados: (x, y, z)."""
    return np.degrees(np.stack([np.arctan2(M[:, 2, 1], M[:, 2, 2]), np.arcsin(np.clip(-M[:, 2, 0], -1, 1)), np.arctan2(M[:, 1, 0], M[:, 0, 0])], 1))


def _de_paso(t, R, info):
    """La postura con que anda (movimiento.cuerpo_entero), en los nueve números; los tobillos, y dónde van las manos sueltas."""
    n = len(info["h"]); x0 = np.concatenate([np.broadcast_to(R["torso"][1], (n, 3)), _angulos(R["torso"][0]), _angulos(R["chest"][0])], 1); Rh = _rot("z", info["h"]); tob = {l: R["foot_ik." + l][1] + t.tobillo[l] for l in "LR"}; su = {}      # los pies que de verdad le salen, ya acercados si la pierna no llegaba
    for l in "LR":
        a, b, tw = info["brazos"][l]; u0, f0 = _une(t.codo[l] - t.hombro[l]), _une(t.muneca[l] - t.codo[l]); Q1 = _lleva(u0, a); lo = np.einsum("nji,nj->ni", Q1, b); su[l] = (a * t.brazo + b * t.ante, Q1 @ _eje(lo, tw) @ _lleva(f0, lo) @ MV.la_mano(info["mano"][l]), a)
    return SimpleNamespace(x0=x0, tob=tob, suelta=su, Rh=Rh)


def _cua(M):
    """Cuaterniones (w, x, y, z) de cada giro, seguidos y sin saltos de signo; también los de media vuelta justa, en los que `movimiento._cuat` no puede saber el signo (algo inclinado en manos de quien mira exactamente al fondo)."""
    a, b, c = M[:, 0, 0], M[:, 1, 1], M[:, 2, 2]; w, x, y = M[:, 2, 1] - M[:, 1, 2], M[:, 0, 2] - M[:, 2, 0], M[:, 1, 0] - M[:, 0, 1]; p, q, r = M[:, 0, 1] + M[:, 1, 0], M[:, 0, 2] + M[:, 2, 0], M[:, 1, 2] + M[:, 2, 1]
    K = np.stack([np.stack(f, 1) for f in ((1 + a + b + c, w, x, y), (w, 1 + a - b - c, p, q), (x, p, 1 - a + b - c, r), (y, q, r, 1 - a - b + c))], 1); Q = _une(K[np.arange(len(M)), np.argmax(np.einsum("nii->ni", K), 1)]); return Q * np.r_[1, np.cumprod(np.where((Q[1:] * Q[:-1]).sum(1) < 0, -1, 1))][:, None]


def _mezcla(A, B, s):
    """Del giro `A` al `B` (N, 3, 3), por el camino más corto; `s`, de 0 a 1."""
    D = np.einsum("nji,njk->nik", A, B); c = np.clip((np.trace(D, axis1=1, axis2=2) - 1) / 2, -1, 1); g = np.degrees(np.arccos(c)); v = np.stack([D[:, 2, 1] - D[:, 1, 2], D[:, 0, 2] - D[:, 2, 0], D[:, 1, 0] - D[:, 0, 1]], 1); L = np.linalg.norm(v, axis=1)
    e = np.where((L > 1e-4)[:, None], v / np.maximum(1e-9, L)[:, None], [1.0, 0, 0])
    for i in np.flatnonzero((L <= 1e-4) & (g > 90)): w, V = np.linalg.eigh((D[i] + D[i].T) / 2); e[i] = V[:, -1]
    if len(e) > 1: si = np.r_[1, np.cumprod(np.where(((e[1:] * e[:-1]).sum(1) < -0.5) & (g[1:] > 150), -1, 1))]; g = np.where(si < 0, 360 - g, g); e = e * si[:, None]      # cerca de la media vuelta, siempre hacia el mismo lado
    return A @ _eje(e, g * s)


def _vuelve(A, B, s):
    """De una postura a otra de una cosa (N, 3, 3): su eje de pie va por el camino más corto y, aparte, gira sobre sí misma. Si fuera todo junto, un cubo que da media vuelta se pondría boca abajo por el camino."""
    za, zb = A[:, :, 2], B[:, :, 2]; e = np.cross(za, zb); L = np.linalg.norm(e, axis=1); e = np.where((L > 1e-6)[:, None], e / np.maximum(L, 1e-9)[:, None], A[:, :, 0]); g = np.degrees(np.arctan2(L, (za * zb).sum(1))); X = _eje(e, g) @ A
    tw = np.unwrap(np.arctan2((X[:, :, 1] * B[:, :, 0]).sum(1), (X[:, :, 0] * B[:, :, 0]).sum(1))); m = int(np.argmin(np.abs(s - 0.5))); tw = np.degrees(tw - 2 * np.pi * np.round(tw[m] / (2 * np.pi))); return _eje(e, g * s) @ A @ _rot("z", tw * s)


# ---- por dónde va la cosa
def _porte(g, c, a, E):
    """Cómo la lleva encima quien la lleva, en su sistema: (P (N, 3), R (N, 3, 3)) de la cosa. Si va en la mano, sale de la mano."""
    t, k, e = g.t, g.t.k, c.e; q, x, n = E.qe, E.xe, len(E.x); f = AG.carga_de(AG.pesa(c.d, 1.0 if c.d.get("lleno") and max(v for _, v in c.llena) > 0.3 else 0.0, e), t.alto); tx, ty, tz = (v * e for v in c.d["tam"]); va = x[:, :3] * [1, 1, 0.9]; pecho = x[:, 5] + x[:, 8]; m = a.modo; l = a.manos[0]; s = 1 if l == "L" else -1; un = np.ones(n); hon = E.honda
    if m in ("delante", "abrazo", "pecho", "ensena") and (m != "ensena" or len(a.manos) > 1):
        z = float(np.mean([p["p"][2] for p in a.coge.values()])) * e; hz = (0.585 - 0.075 * min(1, f / 0.3)) * t.alto
        if m == "pecho" or m == "ensena": hz = 0.70 * t.alto
        ba = min(hz - z, 0.80 * t.alto - tz) if m == "delante" else hz - z; ba = max(ba, 0.33 * t.alto); alto = np.maximum(ba, hon + 0.10 * (hon > 0.02)) if m != "abrazo" else ba * un; fo = (ty if abs(_dif(a.giro, 0)) < 45 or abs(_dif(a.giro, 180)) < 45 else tx) / 2; R = _rot("z", a.giro + 0.55 * pecho)
        p = np.stack([0 * un, -(0.13 * k + fo + (0.20 * k if m == "ensena" else 0)) * un, alto], 1)
        if m == "abrazo":                                      # el cepellón contra la tripa, por encima de los muslos, y la copa a un lado de la cara
            rc, zc = (v * e for v in c.d.get("cepellon", (0.14, 0.30))); so = 1 if max(a.coge, key=lambda l: a.coge[l]["p"][2]) == "L" else -1; p = np.stack([so * 0.05 * k * un, -(t.bulto["f"][3] + rc + 0.015) * un, np.maximum(0.565 * t.alto - zc / 2, hon + 0.05 * (hon > 0.02))], 1); R = _rot("z", 0.55 * pecho) @ _rot("y", so * 10.0) @ _rot("x", 7.0) @ _rot("z", a.giro)
        return va + np.einsum("nij,nj->ni", _rot("z", 0.55 * pecho), p), R
    if m == "empuja":
        if not c.d.get("eje_rueda"): return np.stack([0 * un, -(c.d["puntos"][0]["p"][1] * e + _al_empujar(t, c)) * un, 0 * un], 1), _rot("z", 0 * un)      # por el suelo, delante de él
        hz = float(np.mean([t.hombro[l][2] for l in "LR"])) - 0.930 * t.arm - 0.085 * k; ru = np.array(c.d["eje_rueda"], float) * e; pu = np.array(c.d["puntos"][0]["p"], float) * e; al = np.degrees(np.arcsin(np.clip((hz - pu[2]) / np.hypot(pu[1] - ru[1], 0.01), -0.4, 0.4))); R = _rot("x", al * un); y = -(0.10 * k) - (R[0] @ (pu - ru))[1]      # las varas, a la altura de las manos; la rueda, en el suelo
        return np.stack([0 * un, y * un, ru[2] * un], 1) - np.einsum("nij,j->ni", R, ru), R
    if m == "cadera":                                          # una pelota contra la cadera, con el brazo por fuera y algo doblado, y a la altura que eso le pida
        x = t.bulto["a"][1] + 0.004 * k + (tx if abs(_dif(2 * a.giro, 0)) < 90 else ty) / 2; lado = 2 * x - t.bulto["a"][1] - abs(t.hombro[l][0]); z = np.clip(t.hombro[l][2] - np.sqrt(max(0.10 * t.arm ** 2, (0.84 * t.arm) ** 2 - lado ** 2)) - 0.07 * k, 0.53 * t.alto, 0.62 * t.alto) - tz / 2; return va + np.einsum("nij,nj->ni", _rot("z", 0.55 * pecho), np.stack([s * x * un, -0.03 * k * un, z * un], 1)), _rot("z", a.giro + 0.55 * pecho)
    H = q["hombro"][l]; Q = a.coge[l]; G = AG.mano(t, l, c.d, Q, e); me = t.mano[l]; base = AG.tri(me.f, me.n).T; giro = _rot("z", 0.5 * pecho)
    if m == "costado":                                         # bajo el brazo: de canto contra la cadera, algo echada hacia el cuerpo por arriba, y la mano por fuera
        R = giro @ _rot("y", -7.0 * s) @ np.array(AG.costado(c.d)[l][0]); v = np.einsum("nij,j->ni", R, G.W); f = int(np.argmin(c.d["tam"])); den = np.einsum("nij,j->ni", R, np.array(Q["p"], float) * e - np.eye(3)[f] * float(np.ptp(c.d.get("grueso") or (0, c.d["tam"][f]))) * e); L = 0.955 * t.arm; W = H + np.einsum("nij,j->ni", giro, [0, -0.03 * k, 0]); de = np.maximum(t.bulto["a"][1] + 0.014 * k, _fuera(E, s, W, H[:, 2] - 1.15 * t.arm, float(np.sort(c.d["tam"])[1]) * e, 0.0, 0.5 * max(c.d["tam"]) * e)); W[:, 0] = s * de - den[:, 0] + v[:, 0];      # sin que le dé la pierna al andar
        W[:, 2] = H[:, 2] - np.sqrt(np.maximum(0.2 * L * L, L * L - (W[:, 0] - H[:, 0]) ** 2 - (W[:, 1] - H[:, 1]) ** 2)); return W - v, R
    if m in ("colgando", "lado"):                              # la mano cuelga: los dedos hacia abajo, la palma hacia el muslo y el pulgar delante
        A = giro @ AG.tri(np.array([0, 0, -1.0]) if m == "colgando" else np.array([0, -0.10, -1.0]) / np.hypot(1, 0.1), np.array([-s * 1.0, 0, 0])) @ base; R = A @ G.A.T; r = _rueda(c, Q, G); v = np.einsum("nij,j->ni", R, G.W - np.array(Q["p"], float) * e) * (r > 0)
        L = 0.962 * t.arm; W = H + np.einsum("nij,j->ni", giro, [0, -0.05 * k, 0]); fu = _fuera(E, s, W, H[:, 2] - 0.93 * L + (G.W * [0, 0, -1])[2], _macizo(c), 0.5 * min(tx, ty), 0.5 * max(tx, ty)) if m == "colgando" else 0 * un; W[:, 0] = s * np.maximum(s * W[:, 0], np.maximum(fu, (t.bulto["a"][1] + 0.034 * k) * un)); W[:, 2] = H[:, 2] + v[:, 2] - np.sqrt(np.maximum(0.2 * L * L, (L + r) ** 2 - (W[:, 0] - v[:, 0] - H[:, 0]) ** 2 - (W[:, 1] - v[:, 1] - H[:, 1]) ** 2)); alza = np.maximum(0, hon + 0.02 - (W[:, 2] + (G.W * [0, 0, -1])[2])) if m == "colgando" else 0 * hon; W[:, 2] += np.minimum(alza, 0.45 * t.arm); W[:, 1] -= np.minimum(alza, 0.45 * t.arm) * 0.7; return W - np.einsum("nij,j->ni", R, G.W), R
    if m == "hombro":
        al = c.d.get("barra") is not None; ho = H + np.einsum("nij,j->ni", q["Rp"], [-s * 0.015 * k, 0.015 * k, 0.062 * k])
        if al: pm = H + np.einsum("nij,j->ni", giro, [-s * 0.03 * k, -0.22 * k, -0.13 * k]); u = _une(pm - ho); X = _une(np.cross(np.broadcast_to([0, 0, 1.0], u.shape), u)); R = np.stack([X, np.cross(u, X), u], -1); return pm - np.einsum("nij,j->ni", R, np.array(Q["p"], float) * e), R
        la = max(abs(t.hombro["L"][0]), 0.105 * k + min(tx, ty) / 2); R = giro @ _rot("x", 3.0 * un) @ _rot("z", 90.0 * (1 if c.d["tam"][0] >= c.d["tam"][1] else 0) * s); return np.stack([ho[:, 0] + s * (la - abs(t.hombro["L"][0])), ho[:, 1] + 0.02 * k, ho[:, 2]], 1), R
    if m == "cruzada":                                         # algo largo que se pasa a la otra mano: cruzado delante, a la altura de la cadera y con las palmas hacia abajo. De pie, una de las dos iría retorcida. Su sitio es el de quien está derecho: si siguiera al hombro, se alejaría de la otra mano según esta la busca
        H, giro = E.q0["hombro"][l], _rot("z", 0.5 * (E.x0[:, 5] + E.x0[:, 8])); A = giro @ AG.tri(_une(np.array([0, -1.0, -0.25])), _une(np.array([0, 0.25, -1.0]))) @ base; R = A @ G.A.T; return H + np.einsum("nij,j->ni", giro, np.array([-s * 0.12, -0.36, -0.52]) * k) - np.einsum("nij,j->ni", R, np.array(Q["p"], float) * e), R
    # en una mano, de pie: el codo doblado y la cosa derecha
    d = {"alto": (-0.05, -0.23, -0.15), "palma": (0.09, -0.30, -0.27), "ensena": (-0.10, -0.42, -0.10), "centro": (-0.17, -0.30, -0.42)}.get(m, (0.03, -0.27, -0.36)); P = H + np.einsum("nij,j->ni", giro, np.array([s * d[0], d[1], d[2]]) * k); R = giro @ _rot("z", a.giro if m == "palma" else _mira_palma(G, s, d)); R = np.broadcast_to(R, (n, 3, 3)); p = np.array(Q["p"], float) * e
    if m == "alto": R = giro @ _rot("x", -6.0) @ _rot("z", _mira_palma(G, s, d))
    return P - np.einsum("nij,j->ni", R, p), R


def _rueda(c, q, G):
    """De un asa por la que la mano puede rodar, a cuánto queda la muñeca: el brazo y la mano van en línea, del hombro al asa. Contando solo hasta la muñeca, esta se venía hacia el cuerpo y el codo se doblaba. De lo demás, 0."""
    if not _suelto_en_barra(c, q): return 0.0
    v, u = G.W - np.array(q["p"], float) * c.e, _une(np.array(q["eje"], float)); return float(np.linalg.norm(v - (v @ u) * u))


def _giro_de(g, c, a):
    """Cuánto gira la cosa, respecto a quien la lleva en una mano, en ese modo."""
    l = a.manos[0]; s = 1 if l == "L" else -1; G = AG.mano(g.t, l, c.d, a.coge[l], c.e)
    if a.modo not in ("colgando", "lado"): return _mira_palma(G, s)
    me = g.t.mano[l]; R = AG.tri(np.array([0, 0, -1.0]), np.array([-s * 1.0, 0, 0])) @ AG.tri(me.f, me.n).T @ G.A.T; return float(np.degrees(np.arctan2(R[1, 0], R[0, 0])))


def _mira_palma(G, s, d=(0.03, -0.27)):
    """Cuánto hay que girar una cosa que se tiene de pie, a `d` del hombro (hacia fuera y hacia delante), para que la palma que la rodea quede como la deja el antebrazo: mirando hacia dentro y un poco hacia delante."""
    f = _une(np.array([s * d[0], d[1] - 0.05])); t = 0.94 * np.array([s * f[1], -s * f[0]]) + 0.34 * f; N = G.N; return _dif(_a_giro(t), _a_giro(N[:2])) if np.hypot(*N[:2]) > 0.3 else 0.0


def _ancla(c, a, E, T):
    """Dónde pone la cosa ese sitio, en el mundo, en cada fotograma."""
    n = len(T); un = np.ones(n)
    if a.tipo in ("sitio", "entrega"): return np.tile(a.P, (n, 1)), np.broadcast_to(a.R, (n, 3, 3))
    if a.tipo == "porte": s = E[a.quien]; P, R = _porte(s.g, c, a, s); P[:, 2] += _alza(s, c, a, P - [0, 0.06 * s.g.t.k, 0], R); P = P + _empuja(s, c, a, P, R); P[:, 2] += _en_las_piernas(s, c, P, R); return s.raiz + np.einsum("nij,nj->ni", s.Rh, P), s.Rh @ R
    if a.tipo == "entre":                                      # de lo que alza cada uno su lado
        X, D = [], []
        for i in a.quienes:
            s = E[i]; k = s.g.t.k; D.append(np.mean([np.array(q["p"], float) for q in a.coge[i].values()], 0) * c.e)
            if a.lados: l = next(iter(a.coge[i])); la = max(0.05 * k, ENTRE * k - abs(float(s.g.t.hombro[l][0]))); W = s.qe["hombro"][l] + [(1 if l == "L" else -1) * la, -0.01, -np.sqrt((0.945 * s.g.t.arm + 0.075 * k) ** 2 - la ** 2)]
            else: ho = 0.5 * (s.qe["hombro"]["L"] + s.qe["hombro"]["R"]); an = 0.5 * np.linalg.norm(np.subtract(*(np.array(q["p"], float)[:2] for q in a.coge[i].values()))) * c.e; W = ho + [0, -(PUNTA + 0.05) * k, -np.sqrt(max(0.10 * k * k, (0.945 * s.g.t.arm + 0.06 * k) ** 2 - max(0.0, an - abs(float(s.g.t.hombro["L"][0]))) ** 2 - ((PUNTA + 0.05) * k) ** 2))]      # con los brazos casi rectos; lo ancho los abre y va más alto
            X.append(s.raiz + np.einsum("nij,nj->ni", s.Rh, W))
        x = _une(X[1] - X[0]); d = _une(D[1] - D[0]); z = _une(np.array([0, 0, 1.0]) - x * x[:, 2:3]); d = _une(d * [1, 1, 0]); R = np.stack([x, np.cross(z, x), z], -1) @ np.stack([d, np.cross([0, 0, 1.0], d), [0, 0, 1.0]]); return 0.5 * (X[0] + X[1]) - np.einsum("nij,j->ni", R, 0.5 * (D[0] + D[1])), R
    s = E[a.quien]; t = s.g.t; k = t.k                         # en el agua se tumba y se endereza debajo de la mano, que no se mueve: si girara por la base, el asa se le echaría encima y el brazo se encogería
    if a.tipo == "agua": w = _tumba(a, T); de = lambda w: _rot("z", a.hacia) @ _rot("x", a.tumba * w) @ _rot("z", -a.hacia) @ a.R; R = de(w); P = np.tile(a.P, (n, 1)); P[:, :2] += np.einsum("nij,j->ni", de(un) - R, np.array(c.d["asa"]["en"] if c.d.get("asa") else (0, 0, 0), float) * c.e)[:, :2]; P[:, 2] += 0.012 * np.sin(2 * np.pi * 0.9 * (T - a.t1)) * w + (a.sube if getattr(a, "sube", None) is not None else 0.0); return P, R
    if a.tipo == "boca":                                       # la boca de la botella en los labios, y el fondo cada vez más alto
        cab = s.q["cabeza"] + np.einsum("nij,j->ni", _rot("x", -8.0 * un), [0, -0.105 * k, 0.045 * k]); w = suave(a.t1 - 0.25, a.t1 + 0.6, T); R = _rot("x", -(38 + 52 * w)) @ _rot("z", _mira_palma(AG.mano(t, a.manos[0], c.d, s.g.manos[a.manos[0]][-1].q if False else _suyo(s.g, a.manos[0], c, a.t0), c.e), 1 if a.manos[0] == "L" else -1)); p = np.array(c.d["boca"], float) * c.e; return s.raiz + np.einsum("nij,nj->ni", s.Rh, cab - np.einsum("nij,j->ni", R, p)), s.Rh @ R
    if a.tipo == "vierte": w = suave(a.t1 - 0.25, a.t1 + 0.35, T) * suave(a.hasta + 0.30, a.hasta - 0.05, T); R = _rot("x", (30 + 88 * w)) @ _rot("z", a.giro); b = 1 if a.manos[0] == "L" else -1; P = np.stack([b * 0.10 * k * un, -0.46 * k * un, 0.60 * t.alto - c.d["tam"][2] * c.e * 0.62 * un], 1); return s.raiz + np.einsum("nij,nj->ni", s.Rh, P), s.Rh @ R
    raise ValueError(a.tipo)


def _tumba(a, T): return suave(a.t0 + 0.35 * (a.t1 - a.t0), a.t1, T) * suave(a.hasta + 0.10, a.hasta - 0.45, T)      # cuánto está tumbado el cubo que se llena: se endereza en el agua, y luego se levanta


def _suyo(g, l, c, t): return next(m for m in reversed(g.manos[l]) if m.cosa is c and m.alcanza <= t + 1e-6).q


def _piernas(s, q=None): return _zancas(s.g.t, q or s.q, s.tob, s.rod)      # con `s.qe`, las que tendrá al levantarse: las que cuentan para lo que ya lleva


_POR = np.linspace(0, 1, 7)      # en qué puntos de cada muslo y de cada espinilla se mira


def _zancas(t, q, tob, rod, w=_POR):
    """Los puntos de los muslos y las espinillas y lo gordos que son, en su sistema: (N, M, 3), (M,)."""
    K = FA._rodillas(t, q, tob, rod); P, r = [], []
    for l in "LR":
        for A, B, i in ((q["cadera"][l], K[l], 0), (K[l], tob[l], 1)): P.append(A[:, None] * (1 - w)[None, :, None] + B[:, None] * w[None, :, None]); r.append(np.interp(i + w, np.linspace(0, 2, 13), t.bulto["r"]))
    return np.concatenate(P, 1), np.concatenate(r)


def _macizo(c): return (c.d.get("macizo") or c.d["tam"][2] * (0.66 if c.d["puntos"][0]["tipo"] == "gancho" else 1.0)) * (c.e or 1.0)      # hasta qué altura abulta: por encima, el asa


def _bulto(c):
    """Lo que ocupa una cosa, para que las piernas no se le metan: (de qué forma, medio ancho, medio fondo, alto). Nada, si es una vara o se empuja."""
    if c.d.get("barra") or c.d["lleva"] == "empuja" and not getattr(c, "entre", False): return None
    e = c.e or 1.0; x, y, z = c.d["tam"][0] * e, c.d["tam"][1] * e, _macizo(c)
    if c.d.get("cepellon"): x, z = 2 * c.d["cepellon"][0] * e, c.d["cepellon"][1] * e; return "tubo", x / 2, x / 2, z
    return c.d["forma"] if c.d.get("forma") in ("bola", "ovalo") else "tubo" if abs(x - y) < 0.06 * max(x, y) and all(q["tipo"] != "lados" for q in c.d["puntos"]) else "caja", x / 2, y / 2, z


def _a_cuanto(b, P, R, X):
    """A cuánto están unos puntos (N, M, 3) de la superficie de lo que ocupa `b`, puesto en `P` y girado `R`; en negativo, lo que están dentro."""
    f, hx, hy, z = b; p = np.einsum("nji,nmj->nmi", R, X - P[:, None]) - [0, 0, z / 2]
    if f == "bola": return (np.linalg.norm(p / [hx, hy, z / 2], axis=-1) - 1) * min(hx, hy, z / 2)
    q = np.stack([(np.hypot(p[..., 0] / hx, p[..., 1] / hy) - 1) * min(hx, hy), np.abs(p[..., 2]) - z / 2], -1) if f in ("tubo", "ovalo") else np.abs(p) - [hx, hy, z / 2]; return np.minimum(q.max(-1), 0) + np.linalg.norm(np.maximum(q, 0), axis=-1)


def _en_medio(s, OB, T):
    """Lo que está cogiendo del suelo o del agua, o dejando ahí, mientras lo hace: [(lo que ocupa, dónde, cómo de girado, cuánto cuenta, hasta dónde abulta ahí una pierna)…], en su sistema. Una vara no ocupa nada (None), pero por ella también se agacha."""
    r, Ri = [], np.swapaxes(s.Rh, 1, 2)
    for c in {id(m.cosa): m.cosa for l in "LR" for m in s.g.manos[l]}.values():
        b = _bulto(c); w = np.zeros(len(T))
        for a, o in zip(c.va, [*c.va[1:], None]):
            if a.tipo in ("sitio", "agua"): w = np.maximum(w, suave(a.t0 - 0.05, a.t0 + 0.20, T) * (suave(o.t1 + 0.10, o.t1 - 0.15, T) if o else 1.0))
        w = w * np.max([suave(m.alcanza - 0.35, m.alcanza + 0.10, T) * suave(m.fin + 0.25, m.fin - 0.15, T) for l in "LR" for m in s.g.manos[l] if m.cosa is c], axis=0)
        if w.max() > 0: P, R = OB[id(c)][:2]; r.append((b, np.einsum("nij,nj->ni", Ri, P - s.raiz), Ri @ R, w, 0.085 * s.g.t.k if any(getattr(a, "modo", "") == "costado" for a in c.va) else 1.0))      # por el costado, una pierna abulta menos que por delante
    return r


def _en_la_tripa(t, q, L, gr):
    """Lo que cada punto de los muslos se mete en el tronco de quien se agacha doblado sobre ellos (N, M), en metros: solo de medio muslo a la rodilla, que por arriba salen de él."""
    k = t.k; gr = np.minimum(gr, 0.085 * k); p = np.einsum("nji,nmj->nmi", q["Rt"], L - 0.5 * (q["cadera"]["L"] + q["cadera"]["R"])[:, None]); h = p[:, :, 2] / (t.cuello[2] - t.cadera["L"][2]); a, f = (np.minimum(np.interp(h, np.linspace(0, 1, 11), t.bulto[x]), m * k) for x, m in (("a", 0.165), ("f", 0.150))); m = np.minimum(f + gr + p[:, :, 1], 0.92 * a + 0.5 * gr - np.abs(p[:, :, 0]))
    return np.where((h > 0.10) & (h < 0.95) & (np.tile(np.r_[_POR, 1 + _POR], 2) > 0.45), np.maximum(0, m), 0.0)


def _abre(s, ante, G=np.arange(-16.0, 41.0, 8.0)):
    """Las rodillas se apartan de lo que tiene entre las piernas o a un lado, y del propio tronco si se dobla sobre ellas, lo justo y sin tirones: hacia fuera, para agacharse con ello en medio, o un poco hacia dentro. Los pies no se mueven. Con falda, hacia fuera nada: se agacha con las rodillas juntas, que abiertas se le sube la tela."""
    s.rod = dict(s.rod0); G = G[G <= 0] if s.g.t.con_falda else G
    if not ante: return
    for i, l in enumerate("LR"):
        co, tr = [], None
        for x in G:
            L, gr = _zancas(s.g.t, s.q, s.tob, {**s.rod0, l: s.rod0[l] + (x if l == "L" else -x)}); m = np.max([np.zeros(len(L)), *(w * np.maximum(0, np.minimum(gr, g) + 0.010 - _a_cuanto(b, P, R, L))[:, 14 * i:14 * i + 14].max(1) for b, P, R, w, g in ante if b)], axis=0)
            if x <= 32 or tr is None: tr = np.maximum(0, 0.7 * _en_la_tripa(s.g.t, s.q, L, gr)[:, 14 * i:14 * i + 14].max(1) - 0.7 * CEDE * s.g.t.k)      # por no doblarse sobre ellas, abiertas hasta ahí; por lo que hay en medio, lo que haga falta
            m = np.maximum(m, tr); m = np.max([np.roll(np.pad(m, 4, "edge"), j)[4:-4] for j in range(-4, 5)], axis=0); co.append(m + 30 * m * m + 0.0003 * abs(x) + ABRE * x * x)
        s.rod[l] = s.rod0[l] + (1 if l == "L" else -1) * FA.sin_tirones(np.array(co), G)


def _fuera(E, s, W, z0, tz, r, largo=None):
    """A cuánto del medio tiene que ir lo que cuelga para no dar en la pierna de ese lado al andar: `z0`, a qué altura queda su base; `r`, lo que abulta, y `largo`, lo que se alarga hacia delante y hacia atrás. La ropa cede un poco: si es ancha, como un pantalón corto, cuenta casi hasta donde asoma."""
    L, gr = _piernas(E, E.qe); k = E.g.t.k; gr = np.minimum(gr, 0.085 * k); fu = E.g.t.bulto.get("fuera"); gr = gr if fu is None else np.maximum(gr, np.minimum(np.interp(np.tile(np.r_[_POR, 1 + _POR], 2), np.linspace(0, 2, 13), fu) - 0.010 * k, 0.125 * k)); m = (L[:, :, 2] > z0[:, None] - gr) & (L[:, :, 2] < z0[:, None] + tz + gr) & (np.abs(L[:, :, 1] - W[:, None, 1]) < (largo or r) + gr); return _tapa(np.where(m, s * L[:, :, 0] + gr + r + 0.008, 0.0).max(1), 7, 4.0)


def _erguido(s):
    """La postura de la que cuelga lo que lleva: la suya, y mientras está agachado, la que tendrá al levantarse. Si no, lo que se lleva bajaría con quien se agacha a cogerlo, y nunca se levantaría."""
    d = s.x - s.x0; ag = np.maximum(-d[:, 2] / s.g.t.k, 0.0028 * (d[:, 3] + d[:, 6] - 12)); s.xe = s.x0 + d * alisa(suave(0.10, 0.03, ag), 2.5)[:, None]; s.xe[:, 2] = np.maximum(s.xe[:, 2], s.x0[:, 2]); s.qe = FA._huesos(s.g.t, s.xe); s.guia, s.sube = 0 * s.x0, 1.0 + 0 * s.x0[:, 0]      # agachado, de rodillas o de cintura


def _empuja(s, c, a, P, R):
    """Lo que hay que separar lo que se lleva delante para que no se meta en el cuerpo ni en las piernas."""
    if a.modo not in ("delante", "abrazo", "pecho"): return 0.0
    t, k, e = s.g.t, s.g.t.k, c.e; n = len(P); tz = c.d["tam"][2] * e; L, r = _piernas(s, s.qe); r = np.minimum(r, 0.10 * k); gi = abs(_dif(a.giro, 0)) % 180; hx, hy = (c.d["tam"][0] * e / 2, c.d["tam"][1] * e / 2) if gi < 45 or gi > 135 else (c.d["tam"][1] * e / 2, c.d["tam"][0] * e / 2)
    if a.modo == "abrazo": rc, tz = (v * e for v in c.d.get("cepellon", (0.14, 0.30))); hx = hy = rc
    z = L[:, :, 2] - P[:, None, 2]; to = (z > -r) & (z < tz + r); m = to & (np.abs(L[:, :, 0] - P[:, None, 0]) < hx + r * 0.6); falta = np.where(m, (P[:, None, 1] + hy) - (L[:, :, 1] - r) + 0.012, 0.0).max(1) * (s.info["sentado"] < 0.05); q = s.qe; w = np.linspace(0, 1, 6)      # como va erguido: si contara lo que se agacha y se echa para alcanzarla, la empujaría, y para alcanzarla se agacharía más
    for A, B, a0, a1 in ((0.5 * (q["cadera"]["L"] + q["cadera"]["R"]), q["esp"], 0, 0.42), (q["esp"], q["cuello"], 0.42, 0.95)): X = A[:, None] * (1 - w)[None, :, None] + B[:, None] * w[None, :, None]; f = np.interp(a0 + (a1 - a0) * w, np.linspace(0, 1, 11), t.bulto["f"]); zz = X[:, :, 2] - P[:, None, 2]; falta = np.maximum(falta, np.where((zz > -0.03) & (zz < tz + 0.03), (P[:, None, 1] + hy) - (X[:, :, 1] - f) + 0.012, 0.0).max(1))
    return np.stack([0 * falta, -_tapa(np.clip(falta, 0, 0.35)), 0 * falta], 1)


def _alza(s, c, a, P, R):
    """Lo ancho y lo hondo se lleva más arriba: donde lleguen los brazos sin tener que doblarse sobre ello ni andar agachado."""
    f = np.zeros(len(P))
    if a.modo not in ("delante", "abrazo"): return f
    t = s.g.t
    for l, q in a.coge.items(): W = P + np.einsum("nij,j->ni", R, AG.mano(t, l, c.d, q, c.e).W); H = s.qe["hombro"][l]; f = np.maximum(f, H[:, 2] - np.sqrt(np.maximum((0.25 * t.arm) ** 2, (0.95 * t.arm) ** 2 - ((W - H)[:, :2] ** 2).sum(1))) - W[:, 2])
    return alisa(np.clip(np.minimum(f, 0.88 * t.alto - c.d["tam"][2] * c.e - P[:, 2]) if a.modo == "delante" else f, 0, 0.25 * t.alto), 5.0)


def _en_las_piernas(s, c, P, R):
    """Lo que hay que subir lo que tiene quien está sentado para que no se le meta en los muslos; ni en la mesa, si está a ella."""
    se = s.info["sentado"]
    if not se.any(): return 0.0
    k, e = s.g.t.k, c.e; h = np.array(c.d["tam"], float) * e; X = np.einsum("nij,mj->nmi", R, np.array([(x * h[0] / 2, y * h[1] / 2, z * h[2]) for x in (-1, 1) for y in (-1, 1) for z in (0, 1)])) + P[:, None]; J = 0.5 * (s.qe["cadera"]["L"] + s.qe["cadera"]["R"]); K = 0.5 * sum(MV._rodilla(s.g.c, s.qe["cadera"][l], s.tob[l], s.rod0[l]) for l in "LR"); u = np.clip((J[:, 1] - X[:, :, 1].mean(1)) / np.maximum(0.05, J[:, 1] - K[:, 1]), 0, 1); en = (X[:, :, 1].min(1) < J[:, 1]) & (X[:, :, 1].max(1) > K[:, 1] - 0.05 * k) & (np.abs(X[:, :, 0]).min(1) < 0.20 * k)
    x = X[:, :, 2].min(1); return np.maximum(np.maximum(0.0, J[:, 2] * (1 - u) + K[:, 2] * u + 0.098 * k - x) * se * alisa(en * 1.0, 3.0), np.maximum(0.0, s.info["mesa"] + 0.03 * k - x) * (s.info["mesa"] > 0.2))


def _tapa(v, n=5, s=3.0): return alisa(np.max([np.roll(np.pad(v, n, "edge"), i)[n:-n] for i in range(-n, n + 1)], axis=0), s)      # lo que hace falta, llegando con tiempo y sin tirones


def _rodea(c, E, T, P, R):
    """De un sitio a otro, una cosa no pasa por dentro de las piernas de quien la lleva: las rodea por fuera."""
    b = _bulto(c)
    for de, a in zip(c.va, c.va[1:]) if b else ():
        s = E.get(getattr(a, "quien", None) or getattr(de, "quien", None)); j = np.flatnonzero((T > a.t0 - 0.12) & (T < a.t1 + 0.12))
        if s is None or len(j) < 8: continue
        if "costado" in (getattr(a, "modo", ""), getattr(de, "modo", "")): continue      # sube y baja en su plano, al lado de la pierna
        L, gr = _piernas(s); gr = np.minimum(gr, 0.085 * s.g.t.k); Ri = np.swapaxes(s.Rh[j], 1, 2); p = np.einsum("nij,nj->ni", Ri, P[j] - s.raiz[j]); u = _une(p * [1, 1, 0]); x = np.zeros(len(j))
        for _ in range(5): x = x + np.clip((gr + 0.006 - _a_cuanto(b, p + u * x[:, None], Ri @ R[j], L[j])).max(1), 0, 0.08)
        x = _tapa(np.minimum(x, 0.30), 3, 2.0) * suave(a.t0 - 0.05, a.t0 + 0.12, T[j]) * suave(a.t1 + 0.08, a.t1 - 0.10, T[j]); P[j] += np.einsum("nij,nj->ni", s.Rh[j], u * x[:, None])
    return P


def _en_el_pecho(s, c, l, q, P, R, j):
    """Lo que se mete en el tronco de `s`, en los fotogramas `j`, lo que lleva en la mano `l` cogido por `q`, o la propia mano: metros hacia atrás de donde lleva la ropa. En los ejes del tronco, desde la línea que va de la cadera al cuello."""
    b, t = _bulto(c), s.g.t; k = t.k; G = AG.mano(t, l, c.d, q, c.e); X = np.array([*([0, 0, b[3] * v] for v in np.linspace(0, 1, 6)), G.W, G.W + 0.05 * k * G.F, G.W + 0.09 * k * G.F]); r = np.r_[np.full(6, min(b[1], b[2])), np.full(3, 0.036 * k)]
    J = 0.5 * (s.q["cadera"]["L"] + s.q["cadera"]["R"])[j]; p = np.einsum("nji,nmj->nmi", s.Rh[j], P[j][:, None] + np.einsum("nij,mj->nmi", R[j], X) - s.raiz[j][:, None]) - J[:, None]; u = s.q["cuello"][j] - J; L = np.linalg.norm(u, axis=1)[:, None]; u = u / L; h = np.einsum("nmj,nj->nm", p, u) / L
    d = np.einsum("nji,nmj->nmi", s.q["Rt"][j], p - (np.clip(h, 0, 1) * L)[:, :, None] * u[:, None]); an, fo = (np.interp(np.clip(h, 0, 1), np.linspace(0, 1, 11), t.bulto[x]) for x in "af"); return np.where((h > 0) & (h < 1.04) & (np.abs(d[:, :, 0]) < an + r), fo * np.sqrt(np.maximum(0, 1 - (d[:, :, 0] / (an + r)) ** 2)) + r + d[:, :, 1], -1.0).max(1)


def _ante_el_pecho(c, E, T, P, R):
    """De la cintura a la boca, y de vuelta, lo que se bebe pasa por delante del cuerpo: ni ello ni la mano que lo lleva le cruzan el pecho a quien se echa hacia atrás para beber."""
    b = _bulto(c)
    for de, a in zip(c.va, c.va[1:]) if b else ():
        s = E.get(getattr(a, "quien", None) or getattr(de, "quien", None)); j = np.flatnonzero((T > a.t0 - 0.10) & (T < a.t1 + 0.10))
        if "boca" not in (a.tipo, de.tipo) or s is None or len(j) < 8: continue
        l = (a if a.tipo == "boca" else de).manos[0]; x = _tapa(np.clip(_en_el_pecho(s, c, l, _suyo(s.g, l, c, a.t0), P, R, j) + 0.012, 0, 0.26), 4, 2.5) * suave(a.t0 - 0.10, a.t0 + 0.10, T[j]) * suave(a.t1 + 0.10, a.t1 - 0.06, T[j]); P[j] += np.einsum("nij,njk,k->ni", s.Rh[j], s.q["Rt"][j], [0, -1.0, 0]) * x[:, None]
    return P


def _agarrada(s, c, a, *sitios):
    """Por dónde va cogida, en la cosa, y dónde queda ese punto en cada uno de esos sitios [(P, R)], en el sistema de quien la lleva."""
    p = np.array(a.coge[a.manos[0]]["p"], float) * c.e; Ri = np.swapaxes(s.Rh, 1, 2); return p, Ri, [np.einsum("nij,nj->ni", Ri, P + np.einsum("nij,j->ni", R, p) - s.raiz) for P, R in sitios]


def _desclava(s, c, a, suelo, lleva, u, i0):
    """Lo que está clavado de pie en la arena (`u` = 0) y se lleva bajo el brazo (`u` = 1): sale tirando hacia arriba, y la punta baja hacia delante. Clavarlo es lo mismo al revés. (P, R)."""
    p, Ri, (g0, g1) = _agarrada(s, c, a, suelo, lleva); u = np.clip(u, 0, 1); va = suave(0.18, 1.0, u); W = g0 + (g1 - g0) * va[:, None]; R = _vuelve(Ri @ suelo[1], Ri @ lleva[1], va); P = W - np.einsum("nij,j->ni", R, p)
    h = np.array(c.d["tam"], float) * c.e / 2; Q = np.array([(x * h[0], y * h[1], z * h[2]) for x in (-1, 1) for y in (-1, 1) for z in (0, 2)]); bajo = (P[:, None, 2] + np.einsum("nj,mj->nm", R[:, 2], Q)).min(1); P[:, 2] += _tapa(np.maximum(0, -AG.se_clava(c.d, c.e) * (1 - suave(0, 0.30, u)) - bajo), 3, 2.5) * suave(0, 0.12, u) * suave(1, 0.9, u); return s.raiz + np.einsum("nij,nj->ni", s.Rh, P), s.Rh @ R


def _de_canto(s, c, a, suelo, lleva, u, i0):
    """Lo que está de canto en el suelo (`u` = 0) y se lleva bajo el brazo (`u` = 1): sube derecho, con el cuerpo, colgando del brazo estirado. `i0`: el fotograma en que está agachado a por ello. (P, R)."""
    l = a.manos[0]; p, Ri, (g0, g1) = _agarrada(s, c, a, suelo, lleva); sube = suave(0, 1, u); i0 = int(np.clip(i0, 0, len(sube) - 1)); d = s.x[i0] - s.x0[i0]; ho = lambda k: FA._huesos(s.g.t, s.x0 + d * (1 - k)[:, None])["hombro"][l]; m = (u > 0) & (u < 1); s.guia[m], s.sube[m] = d * (1 - sube[m])[:, None], sube[m]
    D0, D1 = g0 - ho(0 * sube), g1 - ho(0 * sube + 1); D = D0 + (D1 - D0) * sube[:, None]; L0, L1, L = (np.linalg.norm(v, axis=1) for v in (D0, D1, D)); W = ho(sube) + D * ((L0 + (L1 - L0) * sube) / np.maximum(L, 1e-6))[:, None]
    R = _vuelve(Ri @ suelo[1], Ri @ lleva[1], sube); return s.raiz + np.einsum("nij,nj->ni", s.Rh, W - np.einsum("nij,j->ni", R, p)), s.Rh @ R


def _cuelga(s, c, a, suelo, lleva, b, u, i0):
    """Lo que cuelga de una mano, de su sitio en el suelo o en el agua (`u` = 0) a como se lleva (`u` = 1), o al revés: es el cuerpo el que lo sube y lo baja, y el brazo va estirado todo el camino. `i0`: el fotograma en que está agachado a por ello; `b`: lo que va girada su asa. (P, R)."""
    l = a.manos[0]; Ri = np.swapaxes(s.Rh, 1, 2); G = AG.mano(s.g.t, l, c.d, a.coge[l], c.e).W; mu = lambda R: (lambda q: q[0] + np.einsum("nij,j->ni", q[1], G))(_asa(c, 0 * s.raiz, R, b)); en = lambda P, R: np.einsum("nij,nj->ni", Ri, P + mu(R) - s.raiz)      # la muñeca, en el sistema de quien la lleva
    n = len(s.raiz); u = np.clip(u, 0, 1); sube = suave(0, 1, u); va = suave(0.12, 1, u); i0 = int(np.clip(i0, 0, n - 1)); d = s.x[i0] - s.x0[i0]; ho = lambda w: FA._huesos(s.g.t, s.x0 + d * (1 - w)[:, None])["hombro"][l]; m = (u > 0) & (u < 1); s.guia[m], s.sube[m] = d * (1 - sube[m])[:, None], sube[m]
    D0, D1 = en(*suelo) - ho(0 * u), en(*lleva) - ho(0 * u + 1); D = D0 + (D1 - D0) * va[:, None]; L0, L1, L = (np.linalg.norm(v, axis=1) for v in (D0, D1, D)); W = ho(sube) + D * ((L0 + (L1 - L0) * va) / np.maximum(L, 1e-6))[:, None]
    R = _vuelve(Ri @ suelo[1], Ri @ lleva[1], va); R = s.Rh @ R; P = s.raiz + np.einsum("nij,nj->ni", s.Rh, W) - mu(R); P[:, 2] = np.maximum(P[:, 2], suelo[0][:, 2]); return P, R


def _cosa(c, E, T):
    """La cosa, en cada fotograma: por los sitios por los que pasa, uno detrás de otro."""
    P, R = _ancla(c, c.va[0], E, T); P, R = np.array(P), np.array(R); b = alisa(np.interp(T, *zip(*c.asa)), 1.2) if c.asa else np.zeros(len(T))
    for a in c.va:
        if a.tipo == "agua" and c.d.get("asa"): b = b - a.tumba * _tumba(a, T) * np.cos(np.radians(_dif(a.hacia, _angulos(a.R[None])[0, 2])))      # el cubo se tumba, y el asa sigue hacia arriba
    for i, a in enumerate(c.va[1:], 1):
        if a.t0 > T[-1] + 0.1: break
        Pa, Ra = _ancla(c, a, E, T); s = suave(a.t0, a.t1, T); de = c.va[i - 1]
        if a.tipo == "porte" and de.tipo == "sitio" and a.modo == "costado": P, R = (_desclava if de.clavada else _de_canto)(E[a.quien], c, a, (P, R), (Pa, Ra), (T - a.t0) / (a.t1 - a.t0), int(a.t0 * FPS))
        elif a.tipo == "sitio" and de.tipo == "porte" and de.modo == "costado": P, R = (_desclava if a.clavada else _de_canto)(E[de.quien], c, de, (Pa, Ra), (P, R), (a.t1 - T) / (a.t1 - a.t0), int(a.t1 * FPS))
        elif a.tipo == "porte" and de.tipo in ("sitio", "agua") and a.modo in ("colgando", "lado") and len(a.manos) == 1: P, R = _cuelga(E[a.quien], c, a, (P, R), (Pa, Ra), b, (T - a.t0) / (a.t1 - a.t0), int(a.t0 * FPS))
        elif a.tipo in ("sitio", "agua") and de.tipo == "porte" and de.modo in ("colgando", "lado") and len(de.manos) == 1: P, R = _cuelga(E[de.quien], c, de, (Pa, Ra), (P, R), b, (a.t1 - T) / (a.t1 - a.t0), int(a.t1 * FPS))
        elif a.tipo == "porte" and de.tipo in ("sitio", "agua") and a.modo in ("delante", "abrazo", "pecho", "colgando", "lado"):      # del suelo o del agua: primero hacia arriba, y luego hacia el cuerpo
            sh = suave(a.t0 + (0.45 if de.tipo == "agua" else 0.22) * (a.t1 - a.t0), a.t1, T); P = np.stack([P[:, 0] + (Pa[:, 0] - P[:, 0]) * sh, P[:, 1] + (Pa[:, 1] - P[:, 1]) * sh, P[:, 2] + (Pa[:, 2] - P[:, 2]) * s], 1); R = _vuelve(R, Ra, sh)
        elif a.tipo == "sitio" and de.tipo in ("porte", "entre"): sh = suave(a.t0, a.t1 - 0.28 * (a.t1 - a.t0), T); P = np.stack([P[:, 0] + (Pa[:, 0] - P[:, 0]) * sh, P[:, 1] + (Pa[:, 1] - P[:, 1]) * sh, P[:, 2] + (Pa[:, 2] - P[:, 2]) * s], 1); R = _vuelve(R, Ra, sh)
        else:
            arco = 0.10 * np.sin(np.pi * s) * (a.tipo == "porte" and a.modo == "hombro"); P = P + (Pa - P) * s[:, None]; P[:, 2] += arco; R = _vuelve(R, Ra, s)
            if a.tipo == "porte" and a.modo == "cadera": g = E[a.quien]; P = P + np.einsum("nij,j->ni", g.Rh, np.array([0.7 if a.manos[0] == "L" else -0.7, -0.7, 0.0]) * 0.09 * g.g.t.k) * np.sin(np.pi * s)[:, None]      # de delante a la cadera, rodeando la tripa
        q = T >= a.t1; P[q], R[q] = Pa[q], Ra[q]
    P = _ante_el_pecho(c, E, T, _rodea(c, E, T, P, R), R); return (P, R, *_asa(c, P, R, b))


def _mece(c, P, R, T, E):
    """Lo que cuelga de un asa se mece: un péndulo del que tira la mano, y que hacia dentro da en la pierna y se para. Devuelve la cosa ya mecida; la mano no se entera."""
    ho = np.zeros(len(T))
    for i, a in enumerate(c.va):
        b = c.va[i + 1] if i + 1 < len(c.va) else None
        if a.tipo == "porte" and a.modo == "colgando": ho = np.maximum(ho, suave(a.t0 + 0.05, a.t1 + 0.1, T) * (suave(b.t0 + 0.05, b.t0 - 0.35, T) if b else 1.0))
    if not ho.any(): return P, R, None, None
    q = next(a for a in c.va if a.tipo == "porte" and a.modo == "colgando"); p = np.array(next(iter(q.coge.values()))["p"], float) * c.e; X = P + np.einsum("nij,j->ni", R, p); ac = alisa(np.gradient(np.gradient(alisa(X[:, :2], 1.5), axis=0), axis=0) * FPS * FPS, 1.5); L = 0.62 * p[2] + 0.02; w2 = 9.81 / L; w = np.sqrt(w2); an, v = np.zeros(2), np.zeros(2); r = np.zeros((len(T), 2)); dt = 1 / FPS / 6; den = E[q.quien].Rh[:, :2, 0] * (-1 if q.manos[0] == "L" else 1)
    for i in range(len(T)):
        for _ in range(6): v = v + (-w2 * an - 2 * 0.30 * w * v - ac[i] / L) * dt; an = an + v * dt; an = an - max(0.0, an @ den[i] - 0.02) * den[i]; v = v - max(0.0, v @ den[i]) * den[i] * (an @ den[i] > 0.0199)
        r[i] = an
    r = np.degrees(0.20 * np.tanh(r / 0.20)) * ho[:, None]; B = _rot("y", -r[:, 0]) @ _rot("x", r[:, 1]); return X - np.einsum("nij,nj->ni", B @ R, np.broadcast_to(p, (len(T), 3))), B @ R, B, X


# ---- las manos
def _mano(s, l, OB, T):
    """La muñeca y el giro de esa mano en cada fotograma, en el sistema de quien la mueve: colgando, yendo a la cosa, cogida a ella o de vuelta. Y cuánto manda el IK, cuánto se abre y cuánto se cierra cada momento.
    El brazo va hacia la cosa estirado, y es el cuerpo el que lo acerca echándose hacia delante o agachándose: `meta` es a dónde tiene que poder llegar la mano, y `pide`, de 0 a 1, cuándo. Si el cuerpo bajara antes, el brazo se le encogería."""
    t = s.g.t; H, Rp = s.q["hombro"][l], s.q["Rp"]; v, A0, _ = s.suelta[l]; A = Rp @ A0; W = H + np.einsum("nij,nj->ni", Rp, v); X, pide = W.copy(), np.zeros(len(T)); largo = lambda v: np.maximum(1e-6, np.linalg.norm(v, axis=1, keepdims=True)); da = ESTIRA * t.arm; ik = np.zeros(len(T)); op, ci, cu, al_ = np.zeros(len(T)), [], np.zeros(len(T)), np.zeros(len(T)); Ri = np.swapaxes(s.Rh, 1, 2)
    for m in s.g.manos[l]:
        P, R = OB[id(m.cosa)][2:]; Rh = Ri @ R; gW, gA, gN = m.g.W, m.g.A, m.g.N
        if getattr(m, "corre", None): w = suave(m.corre[1], m.corre[2], T); u_ = lambda x: np.tile(x, (len(T), 1, 1)); gA = _mezcla(u_(gA), u_(m.corre[0].A), w); gW, gN = (x + (y - x) * w[:, None] for x, y in ((gW, m.corre[0].W), (gN, m.corre[0].N)))      # la mano corre por el asa hasta el medio
        en = lambda v: np.einsum("nij,...j->ni" if np.ndim(v) == 1 else "nij,nj->ni", Rh, v); Wo = np.einsum("nij,nj->ni", Ri, P - s.raiz) + en(gW); Ao = Rh @ gA; N = en(gN)
        if _suelto_en_barra(m.cosa, m.q):                      # rueda en la mano: la muñeca se queda recta con el antebrazo
            u, F0 = (np.einsum("nij,j->ni", Rh, v) for v in (_une(np.array(m.q["eje"], float)), m.g.F)); de = getattr(s, "codos", {}).get(l); fa = _une(Wo - (H + [0, 0, 0] if de is None else de)); x, y = (fa * F0).sum(1), (fa * np.cross(u, F0)).sum(1); al = alisa(np.clip(0.9 * np.degrees(np.arctan2(y, np.maximum(x, 1e-3))), -62, 62) * suave(0.20, 0.60, np.hypot(x, y)), 3.0); B = _eje(u, al); ce = np.einsum("nij,nj->ni", Ri, P - s.raiz) + np.einsum("nij,j->ni", Rh, np.array(m.q["p"], float) * m.cosa.e); Wo = ce + np.einsum("nij,nj->ni", B, Wo - ce); Ao = B @ Ao; N = np.einsum("nij,nj->ni", B, N)
        Tr = m.toca - m.alcanza; se = 0.070 * t.k; plano = AG.TIPOS[m.q["tipo"]]["sobre"] == "plano"
        pre = Wo - N * se + [0, 0, 0.0 if plano else 0.025 * t.k]; s1 = suave(m.alcanza, m.toca - 0.16 * Tr, T) * suave(m.fin, m.suelta + 0.10, T); s2 = suave(m.toca - 0.34 * Tr, m.toca, T) * suave(m.suelta + 0.26, m.suelta + 0.04, T); ga = suave(m.alcanza, m.toca - 0.12 * Tr, T) * suave(m.fin, m.suelta + 0.12, T)
        a, b, c = W - H, pre - H, Wo - H; La, Lb, Lc = largo(a), largo(b), largo(c); s1_, s2_ = s1[:, None], s2[:, None]; ya = (suave(m.toca - 0.12, m.toca, T) * suave(m.suelta + 0.12, m.suelta, T))[:, None]
        me = H + _une(a / La * (1 - s1_) + b / Lb * s1_ + s1_ * (1 - s1_) * [0, -0.5, 0]) * (La + (np.minimum(Lb, da) - La) * s1_); W = me + (H + c / Lc * (np.minimum(Lc, da) + np.maximum(0, Lc - da) * ya) - me) * s2_      # gira desde donde colgaba hasta apuntar a ella, y hasta que el cuerpo no la acerca se queda a lo que da el brazo
        w = suave(m.toca - PIDE, m.toca - 0.03, T) * suave(m.suelta + PIDE, m.suelta + 0.03, T); X = np.where((pide > 0.01)[:, None], X + (Wo - X) * w[:, None], Wo); pide = np.maximum(pide, w)
        A = _mezcla(A, Ao, ga); ik = np.maximum(ik, suave(m.alcanza, m.alcanza + 0.13, T) * suave(m.fin, m.fin - 0.13, T)); cu = np.maximum(cu, s2); al_ = np.maximum(al_, s1); op = np.maximum(op, suave(m.alcanza, m.toca - 0.30 * Tr, T) * suave(m.fin, m.suelta + 0.22, T)); ci.append((m, suave(m.toca - 0.03, m.cierra, T) * suave(m.suelta + 0.15, m.suelta - 0.02, T)))
    return SimpleNamespace(W=W + _por_fuera(s, l, W, A) * (al_ * (1 - cu))[:, None], A=A, ik=ik, abre=op, cierra=ci, cogida=cu, va=al_, meta=X, pide=pide)


def _por_fuera(s, l, W, A):
    """Lo que tiene que apartarse la mano que baja a por algo, o que vuelve de dejarlo, para no pasar por dentro de una pierna: a quien se agacha, la rodilla se le pone en medio del camino."""
    t = s.g.t; k = t.k; L, gr = _piernas(s); gr = np.minimum(gr, 0.085 * k); X = W[:, None] + np.einsum("nij,j->ni", A, t.mano[l].f)[:, None] * (np.array([0.02, 0.06, 0.10, 0.14]) * k)[None, :, None]; v = X[:, :, None] - L[:, None]; d = np.linalg.norm(v, axis=-1); en = (gr + 0.022 * k - d).reshape(len(W), -1); i = en.argmax(1); j = np.arange(len(W)); u = v.reshape(len(W), -1, 3)[j, i] * [1, 1, 0] + [0.03 * k * (1 if l == "L" else -1), 0, 0]
    return alisa(_une(u) * np.clip(en[j, i], 0, 0.10 * k)[:, None], 2.5)


def _codo(s, l, m):
    """Hacia dónde va el codo en cada fotograma: doblando la muñeca lo menos posible, sin saltos, y donde la mano está suelta, donde lo tenía."""
    t = s.g.t; me = t.mano[l]; F, N = m.A @ me.f, m.A @ me.n; Z = (1 if l == "R" else -1) * np.cross(F, N); FI = np.arange(-180, 180, 12.0); H, Rp = s.q["hombro"][l], s.q["Rp"]; co, _, p, fl, de, ps = FA._brazo(t, l, H, m.W, F, N, Z, Rp, FI); n, K = co.shape
    a = np.einsum("nij,nj->ni", Rp, s.suelta[l][2]); u = _une(m.W - H); pf = _une(a - (a * u).sum(1, keepdims=True) * u); co = co + 40.0 * (1 - suave(0.0, 0.9, m.cogida))[:, None] ** 2 * ((p - pf[:, None]) ** 2).sum(-1); pc = np.einsum("nji,nkj->nki", Rp, p); ac = co[0].copy(); vi = np.zeros((n, K), int)
    for x in range(1, n): z = ac[:, None] + 60.0 * ((pc[x - 1][:, None] - pc[x][None]) ** 2).sum(-1); vi[x] = z.argmin(0); ac = z.min(0) + co[x]
    o = [int(ac.argmin())]
    for x in range(n - 1, 0, -1): o.append(int(vi[x][o[-1]]))
    o = np.array(o[::-1]); f = np.arange(n); d = _une(alisa(pc[f, o], 2.5)); d = np.einsum("nij,nj->ni", Rp, d); d = _une(d - (d * u).sum(1, keepdims=True) * u); L = np.clip(np.linalg.norm(m.W - H, axis=1), 0.05, 0.9985 * t.arm); x = (t.brazo ** 2 - t.ante ** 2 + L ** 2) / (2 * L); C = H + u * x[:, None] + d * np.sqrt(np.maximum(1e-8, t.brazo ** 2 - x ** 2))[:, None]
    m.codo, m.hacia = C, d; fa = _une(m.W - C); w = lambda v: (fa * v).sum(1); m.dobla, m.lado = np.degrees(np.arctan2(w(N), w(F))), np.degrees(np.arcsin(np.clip(w(Z), -1, 1))); m.gira = ps[f, o]; m.largo = np.linalg.norm(m.W - H, axis=1) / t.arm; return m


def _ya_lleva(g, l, T):
    """Cuándo esa mano ya no coge ni deja, solo lleva: de 0 a 1, en cada fotograma. Lo que va bajo el brazo cuelga de él desde que se levanta hasta que se apoya: sube con el cuerpo, y el cuerpo no lo espera agachado."""
    w = np.zeros(len(T))
    for m in g.manos[l]:
        for a, b in zip(m.cosa.va, [*m.cosa.va[1:], None]):
            if a.tipo == "porte" and a.quien == g.id and l in a.manos and m.toca - 0.1 < a.t0 < m.suelta: al = a.modo in ("costado", "colgando", "lado") and len(a.manos) == 1; w = np.maximum(w, (suave(a.t0, a.t0 + 0.2, T) if al else suave(a.t1 + 0.1, a.t1 + 0.5, T)) * ((suave(b.t1, b.t1 - 0.2, T) if al else suave(b.t0 - 0.2, b.t0 - 0.6, T)) if b is not None else 1.0))
    return w


def _quieta(g, l, T):
    """Cuándo está quieto en su sitio lo que coge o deja esa mano, o entrando en el agua, o en ella hasta que sale: de 0 a 1, en cada fotograma. Es cuando el cuerpo no se agacha más de lo que pide un brazo recto."""
    r = [np.zeros(len(T))]
    for m in g.manos[l]:
        for a, b in zip(m.cosa.va, [*m.cosa.va[1:], None]):
            if a.tipo in ("sitio", "agua"): fin = 0.0 if b is None or a.tipo == "sitio" else b.t0 + 0.45 * (b.t1 - b.t0); r.append(suave(a.t1 - 0.10, a.t1 + 0.02, T) * (suave(max(b.t0, fin) + 0.10, max(b.t0, fin), T) if b is not None else 1.0) * suave(m.alcanza - 0.05, m.alcanza, T) * suave(m.fin + 0.05, m.fin, T))
            if b is not None and b.tipo == "agua" and a.tipo == "porte" and a.modo == "colgando" and a.quien == g.id and a.manos == [l] and m.toca - 0.1 < b.t1 and b.t0 < m.suelta + 0.1: r.append(suave(b.t0 - 0.05, b.t0 + 0.05, T) * suave(b.t1 + 0.15, b.t1 - 0.05, T))
    return np.max(r, axis=0)


# ---- todo junto
def resuelve(G, C, M, N, vueltas=4):
    """Con la agenda hecha, los números de cada fotograma: por dónde va cada cosa y cómo se pone cada cuerpo. Deja en cada persona `S` (su estado) y en cada cosa `P`, `R` y `lleno_`."""
    T = np.arange(N) / FPS; E = {}
    for g in G:
        suelo = HU.Blando(M.alto, M.pisa, g.c); lleva = [l for l in "LR" if g.manos[l]]; Q = MV.plan(g.O or [("espera", {"seg": N / FPS})], g.c, g.sitio, g.giro, g.en_marcha, segundos=N / FPS, semilla=g.semilla, medio=M.honda, corriente=M.corriente); R, info = MV.cuerpo_entero(Q, g.c, suelo=suelo, lleva=lleva, gestos=[*g.gestos, *g.a_su_hora]); d = _de_paso(g.t, R, info); g.Q = Q
        E[g.id] = SimpleNamespace(g=g, info=info, raiz=info["raiz"], h=info["h"], Rh=d.Rh, x0=d.x0, x=d.x0, q0=FA._huesos(g.t, d.x0), tob=d.tob, suelta=d.suelta, q=FA._huesos(g.t, d.x0), rod=_rodea_grados(info, g), rod0=_rodea_grados(info, g), honda=info.get("honda", np.zeros(N)))
    for c in C.values(): t, v = zip(*c.llena); c.lleno_ = np.interp(T, t, v) if len(t) > 1 else np.full(N, v[0])
    for v in range(vueltas):
        [_erguido(s) for s in E.values()]; OB = {id(c): _cosa(c, E, T) for c in C.values()}
        for g in G:
            s = E[g.id]
            if not any(g.manos.values()): continue
            s.m = {l: _mano(s, l, OB, T) for l in "LR" if g.manos[l]}; tira, inc, pi = np.zeros((N, 2)), np.zeros((N, 2)), 0.0; Ri = np.swapaxes(s.Rh, 1, 2); apo = 0.5 * (s.tob["L"] + s.tob["R"])[:, :2] - [0, 0.03 * g.t.k]
            for c in {id(m.cosa): m.cosa for l in "LR" for m in g.manos[l]}.values():      # lo que pesa, mientras lo tiene él
                w = np.zeros(N)
                for a, b in zip(c.va, [*c.va[1:], None]):
                    if a.tipo in ("sitio", "entrega") or g.id not in (getattr(a, "quien", None), *getattr(a, "quienes", ())): continue
                    w = np.maximum(w, suave(a.t0 - 0.08, a.t0 + 0.25, T) * (suave(b.t1, b.t1 - 0.25, T) if b is not None and b.tipo in ("sitio", "entrega") else 1.0 if b is None or getattr(b, "quien", g.id) == g.id else suave(b.t0 + 0.2, b.t0 - 0.05, T)))
                P, R = OB[id(c)][:2]; f = np.array([AG.carga_de(AG.pesa(c.d, x, c.e), g.t.alto) for x in np.unique(np.round(c.lleno_, 2))])[np.unique(np.round(c.lleno_, 2), return_inverse=True)[1]] / (2 if any(a.tipo == "entre" for a in c.va) else 1); em = any(getattr(a, "modo", "") == "empuja" for a in c.va); a_pulso = em and not c.d.get("eje_rueda"); f = f * (0.30 if em else 1); ce = np.einsum("nij,nj->ni", Ri, P + np.einsum("nij,j->ni", R, np.array([0, 0, 0.45 * c.d["tam"][2] * c.e])) - s.raiz)[:, :2] - apo; ti = (w * f / (1 + f))[:, None] * np.clip(ce, -0.6, 0.6) if not a_pulso else np.stack([0 * w, w * np.minimum(0.11, 0.5 * f)], 1) * g.t.k; tira += ti; inc += 0 if em and not a_pulso else np.degrees(ti[:, ::-1] * [0.5, -0.5] / (0.196 * g.t.k)); pi = max(pi, 1.0 if any(getattr(a, "lados", False) for a in c.va) else float(np.clip(f.max() / 0.22, 0, 1)))      # con el asa a un lado se baja en cuclillas, el tronco derecho: doblándose se tumbaría encima. Lo que se lleva echa el cuerpo hacia atrás; a lo que se arrastra a pulso se le echa el cuerpo encima
            ante = () if s.info["sentado"].max() > 0.5 else _en_medio(s, OB, T); s.tira = tira; s.x, s.q = postura(g.t, s.x0, {l: (m.meta, m.pide) for l, m in s.m.items()}, s.tob, tira, 16 if v == 0 else 9, s.x if v else None, pi, True, s.x0 + alisa(s.x - s.x0, 8.0) if v >= vueltas - 1 else None, 9 * np.tanh(inc / 9), ante if v else (), s.rod, {l: _ya_lleva(g, l, T) for l in s.m}, {l: m.pide * _quieta(g, l, T) for l, m in s.m.items()}, (s.guia, s.sube), s.info["sentado"]); _abre(s, ante)      # la última vez, parecido a lo de antes ya suavizado: se agacha con tiempo, y no de golpe
    [_erguido(s) for s in E.values()]; OB = {id(c): _cosa(c, E, T) for c in C.values()}
    for g in G:
        s = E[g.id]
        if any(g.manos.values()): s.m = {l: _codo(s, l, _mano(s, l, OB, T)) for l in "LR" if g.manos[l]}
        g.S = s
    for c in C.values(): P, R, Pa, Ra = OB[id(c)]; c.Pm, c.Rm = P, R; c.P, c.R, B, X = _mece(c, P, R, T, E); c.Pa, c.Ra = (Pa, Ra) if B is None else (X - np.einsum("nij,nj->ni", B, X - Pa), B @ Ra)
    return E


def _rodea_grados(info, g):
    """Hacia dónde apunta cada rodilla, en grados respecto a quien anda: lo que `movimiento` le pide al esqueleto, deshecho."""
    return {l: -info["rodilla"][l] + (1 if l == "L" else -1) * g.c.rodilla for l in "LR"}


def _se_va(G):
    """Si acaban andando sin ir a ningún sitio («por la orilla», «llevan un sofá»): el plano se corta mientras andan, y no se les ve pararse sin motivo."""
    fin = [g.O[-1] for g in G if g.O]; return bool(fin) and all(v in MV.VELOCIDAD and q.get("sigue") for v, q in fin)


def prepara(G, C, M, segundos=None, prisa=None, tope=40.0):
    """Todo, para esa gente y esas cosas en ese tiempo. Si no les da tiempo, se dan prisa (hasta un 30 %), y si aun así no, se avisa. Sin `segundos`, lo que haga falta, hasta `tope`. Devuelve lo que hace falta para montarlo."""
    hechas = [(c.p.copy(), c.giro, c.e, c.puesta) for c in C.values()]; libre = segundos is None; M.tramo = 4.6
    def otra(v): [setattr(c, k, x) for c, (p, *q) in zip(C.values(), hechas) for k, x in zip(("p", "giro", "e", "puesta"), (p.copy(), *q))]; return agenda(G, C, M, v)
    for v in ([prisa] if prisa else [1.0, 1.12, 1.3]):
        av, suena, dura = otra(v); va = _se_va(G); llega = (PASEO if libre else segundos) + 0.7
        for _ in range(4):                                     # andan todo lo que dure el plano; a quien antes cruza una calle le hace falta más de una vuelta
            if not va or dura >= llega: break
            M.tramo += (llega - dura) * 1.1 * max(q.get("vel") or 1.4 for _, q in (g.O[-1] for g in G if g.O)); av, suena, dura = otra(v)
        segundos = float(np.clip(max(PASEO, np.floor(2 * (dura - 0.6)) / 2) if va else max(np.ceil(2 * (dura + 0.9)) / 2, 6.0 * all(v_ in ("sienta", "lee", "espera", "gesto", "cara") for g_ in G for v_, _ in g_.hace)), getattr(M, "minimo", 4.0), tope)) if libre else segundos
        if va or dura <= segundos + 0.15: break
    N = int(round(segundos * FPS))
    if dura > segundos + 0.15 and not va: av.append(f"lo que hacen pide {dura:.1f} s y la escena dura {segundos:g}: se corta antes de acabar. Que empiecen más cerca, que hagan menos cosas o que dure más")
    elif v > 1.0 and not prisa: av.append(f"para que quepa en {segundos:g} s van un {100 * (v - 1):.0f} % más deprisa")
    resuelve(G, C, M, N); M.honda and [_mira_el_agua(g, N) for g in G]; suena = sorted(({**x, "s": round(float(x["s"]), 3), "en": [round(float(p), 2) for p in x["en"]], "fuerza": round(float(x["fuerza"]), 2)} for x in suena if 0 <= x["s"] <= segundos), key=lambda x: x["s"])
    return SimpleNamespace(gente={g.id: g for g in G}, cosas=C, n=N, avisos=av, sucesos=suena, dura=dura, prisa=v, mundo=M)


def _mira_el_agua(g, N):
    """Quien se mete en el agua mira dónde pisa al entrar, y la otra orilla antes de salir; el resto del tiempo, a donde va."""
    s = g.S; w = s.honda > 0.06
    if not w.any(): return
    i = np.flatnonzero(np.diff(np.r_[0, w.astype(int), 0])); Rh, ra = s.Rh, s.raiz
    for a, b in zip(i[::2], i[1::2]):
        if (b - a) < 0.8 * FPS: continue
        ta, tb = a / FPS, b / FPS; de = lambda f, x: tuple(ra[min(max(0, f), N - 1)] + Rh[min(max(0, f), N - 1)] @ np.array([0, -x * g.t.k, 0.0])); libre = lambda x, y: not any(x - 0.3 < t < y + 0.3 for t, _ in g.mira)
        if a > 4 and libre(ta - 0.8, ta + 1.1): g.mira += [(max(0.0, ta - 0.8), de(a, 0.75)), (ta + 1.1, None)]
        m = 0.5 * (ta + tb)
        if tb - ta > 4.0 and libre(m - 0.5, m + 0.6): g.mira += [(m - 0.5, de(int(m * FPS), 0.9)), (m + 0.6, None)]
        if b < N - 4 and tb - ta > 2.2 and libre(tb - 0.9, tb + 0.3): g.mira += [(tb - 0.9, de(b, 0.35)), (tb + 0.3, None)]


def mirada(g, D):
    """A dónde mira por hacer lo que hace: lo que gira y baja la cabeza y lo que ponen los ojos, en grados, y cuánto manda eso (N,)."""
    s = g.S; n = D.n; T = np.arange(n) / FPS; q = s.q; k = g.t.k; de = q["cabeza"] + (q["cabeza"] - q["cuello"]) * 0.5 + np.einsum("nij,j->ni", q["Rp"], [0, -0.08 * k, 0]); pe = -q["Rp"][:, :, 1]; Ri = np.swapaxes(s.Rh, 1, 2); an, ma = np.zeros((n, 2)), np.zeros(n); oj = np.zeros((n, 2)); mo = np.zeros(n)
    for t0, que in sorted(g.mira, key=lambda x: x[0]):
        e, eo = suave(t0, t0 + 0.40, T), suave(t0 - 0.07, t0 + 0.07, T)
        if que is None: ma, mo = ma * (1 - e), mo * (1 - eo); continue
        if isinstance(que, str):
            c = next((c for c in D.cosas.values() if c.nombre == que), None); o = D.gente.get(que)
            if c is not None: P = c.P + [0, 0, 0.6 * c.d["tam"][2] * c.e]
            elif o is not None: so = o.S; P = so.raiz + np.einsum("nij,nj->ni", so.Rh, so.q["cabeza"] + [0, 0, 0.07 * o.t.k])
            else: continue
        else: P = np.tile(np.array(que, float), (n, 1))
        d = np.einsum("nij,nj->ni", Ri, P - s.raiz) - de; h = np.hypot(d[:, 0], d[:, 1]); g_ = np.degrees(np.arctan2(d[:, 0], -np.minimum(d[:, 1], -0.05))); y = np.stack([g_, np.degrees(np.arctan2(d[:, 2], np.maximum(h, 0.12 * k)))], 1); an = an + (y - an) * np.where(ma > 0.02, e, 1.0)[:, None]; oj = oj + (y - oj) * np.where(mo > 0.02, eo, 1.0)[:, None]; ma, mo = np.maximum(ma * (1 - e), 0) + e, np.maximum(mo * (1 - eo), 0) + eo
    pg, ps = np.degrees(np.arctan2(pe[:, 0], -pe[:, 1])), np.degrees(np.arcsin(np.clip(pe[:, 2], -1, 1))); ca = np.stack([np.clip(0.80 * an[:, 0], pg - 60, pg + 60), np.clip(0.78 * an[:, 1], ps - 32, ps + 45)], 1); ca = alisa(ca * ma[:, None], 1.5); return SimpleNamespace(gira=ca[:, 0], sube=ca[:, 1], ojos=np.stack([np.clip(oj[:, 0] * mo - ca[:, 0], -34, 34), np.clip(oj[:, 1] * mo - ca[:, 1], -30, 24)], 1), manda=ma)


def capas(D, quien, base, info, polo):
    """Lo que hace el cuerpo mientras maneja cosas, encima de lo que ya hacía al andar: el tronco, los brazos, los dedos y la cabeza. Los pies no se tocan, salvo el talón de quien se agacha del todo. `polo`: dónde está en reposo el mando de cada codo."""
    g = D.gente[quien]; s = g.S; R, i, n, t = dict(base), dict(info), D.n, g.t; x = s.x; Rt, Rc = FA._lleva_torso(x); R["torso"], R["chest"] = (Rt, x[:, :3]), (Rc, None); m = mirada(g, D); b, h = R["neck"][0], R["head"][0]
    # la cabeza va estable por su cuenta: solo se le suma a dónde mira
    R["neck"], R["head"] = (_rot("z", 0.35 * m.gira) @ b @ _rot("x", -0.35 * m.sube), None), (_rot("z", 0.65 * m.gira) @ h @ _rot("x", -0.65 * m.sube), None); i["ojos"] = info["ojos"] * (1 - m.manda)[:, None] + m.ojos * m.manda[:, None]; nu = {}
    for l in "LR":
        su = {d: MV.sueltos(info, l, d) for d in DEDOS}; nu[l] = su
        if l not in getattr(s, "m", {}): continue
        q = s.m[l]; R["upper_arm_ik_target." + l] = (np.tile(np.eye(3), (n, 1, 1)), q.codo + q.hacia * 0.30 * t.k - polo[l]); ab = AG.abierta(l)
        for d in DEDOS:
            y = su[d] + (ab[d][None] - su[d]) * q.abre[:, None, None]
            for mo, w in q.cierra:
                ce = mo.g.nu[d][None]; co = getattr(mo, "corre", None); ce = ce + (co[0].nu[d][None] - ce) * suave(co[1], co[2], np.arange(n) / FPS)[:, None, None] if co else ce; y = y + (ce - y) * w[:, None, None]      # si la mano ha corrido a otro sitio, como se cierra allí
            nu[l][d] = y
    i["nudillos"] = nu; i["rodilla"] = {l: info["rodilla"][l] - s.rod[l] + s.rod0[l] for l in "LR"}; ple = {l: np.linalg.norm(s.tob[l] - s.q["cadera"][l], axis=1) / t.pierna for l in "LR"}
    for l in "LR":                                             # agachado del todo, el talón se levanta
        w = 24.0 * _tapa(suave(0.68, 0.53, ple[l]), 4, 2.5)
        if w.max() < 1: continue
        Q, d = R["foot_ik." + l]; B = _rot("x", w); bo = (t.bola[l] - t.tobillo[l]) * [1, 1, 1]; R["foot_ik." + l] = (Q @ B, d + np.einsum("nij,nj->ni", Q, np.broadcast_to(bo, (n, 3)) - np.einsum("nij,j->ni", B, bo))); R["toe_ik." + l] = (R["toe_ik." + l][0] @ _rot("x", -w), None)
    i["baja"] = max(float(info["baja"]), float(np.maximum(0, s.x0[:, 2] - x[:, 2]).max())); return R, i


def carga_en(D, quien):
    """El centro de lo que lleva, en el mundo, para que lo que mide el equilibrio lo cuente: [(fotograma en que lo coge, en que lo suelta, nombre, kilos)…]."""
    g = D.gente[quien]; r = []
    for l in "LR": r += [(int(m.toca * FPS), int(min(m.suelta, 1e6) * FPS), m.cosa.nombre, round(AG.pesa(m.cosa.d, float(m.cosa.lleno_.max()), m.cosa.e), 2)) for m in g.manos[l]]
    return sorted(set(r))


def dicho(D):
    """Lo que ha salido, para el informe: qué se lleva cada uno y a qué horas."""
    return {"segundos": round(D.dura, 2), "prisa": D.prisa, "cosas": {n: {"objeto": c.d["objeto"], "kilos": round(AG.pesa(c.d, float(c.lleno_.max()), c.e), 1), "escala": round(c.e, 2), **({"medido": True} if c.d.get("calculado") else {})} for n, c in D.cosas.items()}, "gente": {g.id: [[v, *(str(q[k]) for k in ("que", "a", "en") if isinstance(q.get(k), str))] for v, q in g.hace] for g in D.gente.values()}}


def pasos(D):
    """Lo que hay que ver, por orden: [(desde, hasta, qué pasa, quiénes, dónde)…]."""
    r = []
    for c in D.cosas.values():
        for i, a in enumerate(c.va[1:], 1):
            de = c.va[i - 1]; b = c.va[i + 1] if i + 1 < len(c.va) else None; q = getattr(a, "quien", None)
            if a.t1 < 0: continue
            if a.tipo == "porte" and de.tipo == "sitio": r.append((a.t0 - 1.0, a.t1 + 0.2, "coge", [q], de.P))
            elif a.tipo == "entre": r.append((a.t0 - 1.1, a.t1 + 0.3, "entre", list(a.quienes), de.P))
            elif a.tipo == "agua": r.append((a.t0 - 0.2, a.hasta + 0.7, "llena", [q], a.P))
            elif a.tipo == "entrega" and b is not None: r.append((a.t0 - 0.4, b.t1 + 0.5, "da", [a.de, b.quien], a.P))
            elif a.tipo in ("boca", "vierte"): r.append((a.t0 - 0.1, a.hasta + 0.5, a.tipo, [q], None))
            elif a.tipo == "porte" and a.modo == "ensena": r.append((a.t0 - 0.1, a.t1 + 1.4, "ensena", [q], None))
            elif a.tipo == "sitio" and len(getattr(de, "quienes", ())) > 1: r.append((a.t0 - 0.3, a.t1 + 0.7, "entre", list(de.quienes), a.P))      # lo dejan los dos
            elif a.tipo == "sitio": r.append((a.t0 - 0.3, a.t1 + 0.7, "deja", [q or getattr(de, "quien", None) or next(iter(getattr(de, "quienes", [])), None)], a.P))
    for g in D.gente.values():
        w = np.flatnonzero(g.S.honda > 0.05)
        if len(w) > 1.6 * FPS and np.linalg.norm(np.ptp(g.S.raiz[w, :2], axis=0)) > 1.0: r.append((w[0] / FPS - 0.3, w[-1] / FPS, "cruza", [g.id], np.append(g.S.raiz[w].mean(0)[:2], g.S.raiz[w, 2].mean() + float(g.S.honda.max()))))
    return sorted(((max(0.0, a), b, que, [q for q in quienes if q], p) for a, b, que, quienes, p in r), key=lambda x: x[0])


def planos(D, total, asp=9 / 16, P=None):
    """Los planos, si nadie los pide: todos al empezar; de cerca, cuando alguien coge, llena o da algo; los pies en el agua cuando la cruza; y otra vez de cuerpo entero entre una cosa y la siguiente. Ninguno dura menos de dos segundos."""
    T = total / FPS; M = pasos(D); todos = list(D.gente); alto = {g.id: g.t.alto for g in D.gente.values()}; r = []; MIN = 2.0
    def pon(t, **q):
        t = round(float(t), 2)
        if r and t - r[-1]["de"] < MIN: return False
        if T - t < 1.6: return False
        r.append({"de": t, **q}); return True
    def cerca(que, quienes, p):
        h = alto[quienes[0]]; ag = next((a for c in D.cosas.values() for a in c.va if que == "llena" and a.tipo == "agua" and a.quien == quienes[0] and np.allclose(a.P, p) and len(a.manos) == 1), None); lado = {"lado": round(_dif(a.hacia + (62 if a.manos[0] == "L" else -62), 0))} if (a := ag) else {}      # del lado de la mano con que lo llena: por el otro lo tapa el cuerpo
        if que in ("da", "entre"): return dict(plano="conjunto", a=quienes)
        if que in ("bebe", "boca", "ensena"): return dict(plano="medio", a=quienes[0])
        return dict(plano="entero", a=quienes[0], apunta=0.47 if que != "llena" else 0.45, alto=round((1.36 if que != "llena" else 1.30) * h, 2), altura=7, empuje=0.012, **lado)      # las manos en medio, y sin cortarle la cabeza cuando se levanta
    cruce = next((m for m in M if m[2] == "cruza"), None)
    if cruce and not any(m[2] in ("llena", "da", "coge") for m in M):      # solo cruza: la orilla entera, los pies en el agua, y él
        a, b, _, q, p = cruce; g = D.gente[q[0]]; va = g.S.raiz[int(a * FPS):int(b * FPS) + 1, :2]; an = float(np.linalg.norm(np.ptp(va, axis=0))); al = max(1.0 * an + 1.9, 1.9 * g.t.alto)
        if float(np.ptp(va[:, 0])) + 0.7 > al * asp: r.append({"de": 0.0, "plano": "entero", "a": q[0], "alto": round(2.4 * g.t.alto, 2), "lado": 34 if va[-1, 0] > va[0, 0] else -34, "altura": 8})      # de lado a lado del cuadro (una calle) no cabe: la cámara va con él
        else: r.append({"de": 0.0, "a": [round(float(v), 3) for v in p + [0, 0, 0.35 * g.t.alto]], "alto": round(al, 2), "lado": 24, "altura": 9, "focal": 35, "empuje": 0.02})
        t1 = max(MIN, a + 0.28 * (b - a)); hon = max((float(D.mundo.honda(*v)) for v in va[::8]), default=0.0) / g.t.alto if D.mundo.honda else 0.2; hon < 0.42 and pon(t1, plano="medio", a=q[0], apunta=round(hon + 0.07, 3), alto=round(0.62 * g.t.alto, 2), altura=8)      # las piernas en el agua, de la cintura abajo: ni media cara cortada
        pon(max(t1 + 2.1, a + 0.66 * (b - a)), plano="americano", a=q[0]); return r
    M = [m for m in M if m[2] != "cruza" and m[3]]
    if not M and (sen := [g.id for g in D.gente.values() if g.S.info["sentado"].mean() > 0.55]) and 2 * len(sen) > len(todos): return AS.planos(sen, T, [alto[k] for k in sen], any(D.gente[k].S.info["mesa"].max() > 0.2 for k in sen))
    if not M and len(todos) > 1: return CO.planos_andando(todos, T)      # solo andan, y juntos
    if not M and len(todos) == 1 and T >= 4.5: return [{"de": 0.0, "plano": "entero", "a": todos[0], "alto": round(2.0 * alto[todos[0]], 2)}, {"de": round(0.46 * T, 2), "plano": "americano", "a": todos[0]}]      # solo anda: él y por dónde va; y luego, más cerca
    ya = bool(M) and M[0][0] < MIN; ella = M[0][3] if ya else todos; r.append({"de": 0.0, "plano": "conjunto" if len(ella) > 1 else "entero", "a": ella[:3] if len(ella) > 1 else ella[0], **({} if len(ella) > 1 else {"alto": round(1.42 * alto[ella[0]], 2)})})      # si alguien empieza ya a hacer algo, con quien lo hace
    for i, (a, b, que, quienes, p) in enumerate(M):
        if not (i == 0 and ya) and not (que == "da" and pon(a - 0.9, **cerca(que, quienes, p))) and not pon(a, **cerca(que, quienes, p)): continue      # al dar algo, los dos ya cuando el que lo trae está llegando
        sig = M[i + 1] if i + 1 < len(M) else None; hasta = sig[0] if sig else T
        q = quienes[-1]; igual = r[-1].get("plano") == "entero" and r[-1]["a"] == q and "apunta" not in r[-1]
        if hasta - b > MIN + 0.4 and not igual:      # y anda hacia lo siguiente. Si se aleja a llenar algo, desde el mismo lado que cuando lo llene: ni salta el eje ni lo tapa el cuerpo
            lo = cerca(*sig[2:5]).get("lado") if sig and sig[3][-1] == q else None; va = D.gente[q].S.raiz[[int(b * FPS), int(hasta * FPS)], :2] if lo is not None else None; ru = float(np.degrees(np.arctan2(va[1, 0] - va[0, 0], va[0, 1] - va[1, 1]))) if lo is not None else 0.0
            pon(b, plano="entero", a=q, alto=round(1.4 * alto[q], 2), **({"lado": round(_dif(ru + np.copysign(85, _dif(lo, ru)), 0))} if abs(ru) > 125 else {}))
        if hasta - b > 4.8: van = list(dict.fromkeys([q, *(sig[3] if sig else ())]))[:3]; pon(b + 0.5 * (hasta - b), plano="general", a=van if len(van) > 1 else q, alto=round(2.3 * max(alto[x] for x in van), 2), altura=9)      # si va para rato, a medio camino se ve también a dónde
    return r


def con_todos(pl, ids, T):
    """Si a alguien no lo saca ningún plano (los que miran), el último trozo es para que se vea a todos."""
    salen = {k for q in pl for k in (q["a"] if isinstance(q.get("a"), (list, tuple)) else [q.get("a")]) if isinstance(k, str)}
    return [*pl, {"de": round(T - 2.4, 2), "plano": "general", "a": list(ids), "altura": 9}] if pl and set(ids) - salen and T - 2.4 - pl[-1]["de"] >= 2.0 else pl


# ---- en Blender
def ocupadas(D, quien): return [l for l in "LR" if D.gente[quien].manos[l]]


def calla(D, quien, mira):
    """Las miradas que se han pedido, menos mientras mira lo que tiene entre manos: ahí manda eso, y al acabar vuelve a donde miraba."""
    r = sorted(mira or [], key=lambda m: m[0]); tr = []
    for t, que in sorted(D.gente[quien].mira, key=lambda m: m[0]):
        if que is None: tr and tr[-1][1] is None and tr[-1].__setitem__(1, t)
        elif not tr or tr[-1][1] is not None: tr.append([t, None])
    def vale(t): x = [m for m in r if m[0] <= t]; return tuple(x[-1][1:]) if x else (None,)
    s = [m for m in r if not any(a <= m[0] < (b or 1e9) for a, b in tr)]
    for a, b in tr: s.append((a, None)); b is not None and s.append((b, *vale(b)))
    return sorted(s, key=lambda m: m[0])


def nombradas(hace, lleva=()):
    """Las cosas que se nombran en lo que hace alguien, en orden: las que coge, da, llena… y las que ya lleva."""
    r = [str(x["que"]) if isinstance(x, dict) else str(x) for x in ([lleva] if isinstance(lleva, (str, dict)) else lleva or [])]; return list(dict.fromkeys(r + [str(x) for v, q in lee(hace or []) if v in VERBOS for x in (q.get("que"), q.get("en") if isinstance(q.get("en"), str) and AG.busca(q["en"]) else None) if x]))      # también dónde se deja o se vacía, si es otra cosa


def ya_lo_llevan(G, C, M):
    """Quienes empiezan el plano llevando algo entre los dos («llevan un cofre»): la cosa, entre ellos, y cada uno en su sitio, de cara adonde van. Devuelve los que ha movido."""
    r = []; esta = lambda n: next((c for k, c in C.items() if AG._llano(k) == AG._llano(str(n))), None)
    for p in G:
        v, q = next(iter(p.hace), ("", {})); o = next((x for x in G if x is not p and AG._llano(x.id) == AG._llano(str(q.get("con") or ""))), None); c = esta(q.get("que"))
        if v != "coge" or not q.get("ya"): continue
        if o is None or c is None or c.puesta: q.pop("ya"); continue      # si la cosa ya está en algún sitio, hay que ir a por ella
        m = 0.5 * (np.array(p.sitio) + np.array(o.sitio)); a = q.get("a"); a = M.sitios(a, m) if isinstance(a, str) else a; K = np.zeros((0, 2)) if a is None else np.atleast_2d(np.array(a, float))[:, :2]; quietos = not len(K) and not any(v in MV.VELOCIDAD for v, _ in p.hace[1:]); d = K[min(1, len(K) - 1)] - m if len(K) else np.array([1.0, 0.0]) if quietos and c.d.get("entre_dos") != "asas" else _en(p.giro, (0, -1, 0))[:2]; h = _a_giro(d); k = 0.5 * (p.t.k + o.t.k); c.p, c.puesta, c.e = np.append(m, M.alto(*m)), True, c.e or AG.talla(c.d, p.t.alto); eje = AG.puntas(c.d)[0]
        if c.d.get("entre_dos") == "asas": u = _en(h, (1, 0, 0))[:2] * (c.d["tam"][0] / 2 * c.e + ENTRE * k); van = [(m + u, h), (m - u, h)]
        else: c.giro = h + 90 - 90 * eje; u = _en(h, (0, -1, 0))[:2] * (c.d["tam"][eje] / 2 * c.e + PUNTA * k); van = [(m - u, h), (m + u, h + 180)]
        for y, (s, gi) in zip((p, o), van): y.sitio, y.giro, y.en_marcha = (float(s[0]), float(s[1])), float(gi), bool(len(K)) or any(v in MV.VELOCIDAD for v, _ in p.hace[1:2]); r.append(y)
    return r


def ya_sentados(G, M):
    """Quienes empiezan el plano sentados: de espaldas a su asiento y a la distancia que pide su cuerpo. Devuelve los que ha movido."""
    r = []
    for p in G:
        v, q = next(((v, q) for v, q in p.hace if v not in ("gesto", "cara")), ("", {})); A = M.asientos.get(q.get("en"))
        if v == "sienta" and q.get("ya") and A is not None: P, p.giro, _ = AS.pie(A, q.get("hueco", 0), p.c, M.alto); p.sitio = (float(P[0]), float(P[1])); r.append(p)
    return r


def elige_ficha(o, n, ficha, avisos):
    """Cómo se coge algo, y con qué modelo. `o`: lo que dice el JSON; `n`: cómo se le llama; `ficha`: la de `de_escena`. Lo de agarres.COSAS trae su modelo, y ese es el que se pone; el de la librería, si se ha pedido por su nombre («cubo_con_asa») o si dice él mismo por dónde se coge."""
    que = o.get("asset") or n; f = ficha(o.get("asset") or o.get("objeto_id") or n) or (None, None, None); el = f[0] and o.get("asset") and (AG._llano(que).replace(" ", "_") == f[0] or (f[1] or {}).get("coge")); suyo = None if el else AG.busca(que)
    d = AG.de(suyo or f[0] or n, *(f[1:] if not suyo else (None, None)), avisos) if suyo or f[0] else None; return d and {**d, "objeto": d.get("objeto") or f[0]}


def de_escena(gente, objetos, M, segundos, avisos, ficha=lambda n: None, tope=40.0, semilla=3):
    """La gente y las cosas de una escena de Blender, hechas números y ya resueltas. `gente`: los que cogen algo o andan entre ellos, cada uno con `id`, `rig`, `sitio`, `giro`, `hace`, `lleva`, `animo`, `mano`; `objetos`: los del JSON que alguien coge ({"objeto_id",
    "asset", "posicion", "rotacion_z", "lleno", "escala", "agarre"}); `ficha(nombre)`: (cómo se llama en la librería, lo que se sabe de él, su malla) de algo que no está en agarres.COSAS. Sin `segundos`, dura lo que haga falta, hasta `tope`."""
    C = {}; G_ = []
    def esta(n): return next((k for k in C if AG._llano(k) == AG._llano(n)), None) or (None if AG._llano(n)[-1:].isdigit() else next((k for k, c in C.items() if AG.busca(n) and AG.busca(n) == c.d.get("nombre")), None))      # «cubo 2» es otro
    def pon(n, o=None, quien=None, modo=None, lleno=None):
        o = o or {}; d = elige_ficha(o, n, ficha, avisos)
        if isinstance(o.get("agarre"), dict): d = {**(d or {}), **o["agarre"], "nombre": n} if d or "puntos" in o["agarre"] else d      # sus puntos de agarre, dichos en el JSON
        if d is None: avisos.append(f"«{n}»: no sé por dónde se coge; no se coge"); return None
        p = o.get("posicion"); c = cosa(n, d, p or (0, 0, 0), float(o.get("rotacion_z", 0) or 0), o.get("lleno", lleno) or 0.0, quien, o.get("escala")); c.modo = modo; c.puesta = bool(p); c.ficha = o; C[n] = c
        if p: c.p[2] += M.alto(*c.p[:2])
        return c
    for o in objetos: pon(str(o.get("nombre") or o.get("objeto_id") or o.get("asset")), o)
    for g in gente:
        ll = [g.lleva] if isinstance(g.lleva, (str, dict)) else list(g.lleva or [])
        for x in ll:
            x = {"que": x} if isinstance(x, str) else dict(x); k = esta(x["que"]); c = C.get(k) or pon(str(x["que"]), None, g.id)
            if c: c.quien, c.modo, c.lleno = g.id, x.get("modo", c.modo), float(x.get("lleno", c.lleno)); c.puesta = True
        for n in nombradas(g.hace): esta(n) or pon(n)
        G_.append(persona(g.id, FA.Talle.de(g.rig), MV.Cuerpo.de(g.rig), g.sitio[:2], g.giro, g.hace or [], g.animo if isinstance(g.animo, str) else None, g.mano or "R", getattr(g, "semilla", None), desvio=getattr(g, "desvio", (0.0, 0.0)), a_la_par=[(MV.Cuerpo.de(o.rig).k, o.animo if isinstance(o.animo, str) else None) for o in getattr(g, "con", None) or []], gestos=[(n, t, d or 1.6, *q) for n, t, d, *q in getattr(g, "gestos", None) or []]))
    de = {p.id: g for g, p in zip(gente, G_)}
    for p in [*ya_lo_llevan(G_, C, M), *ya_sentados(G_, M)]: g = de[p.id]; g.sitio, g.giro = (*p.sitio, float(M.alto(*p.sitio))), p.giro; g.rig.location = g.sitio; g.rig.rotation_euler.z = np.radians(g.giro)
    [setattr(p.c, "grueso", float(np.interp(0.55, np.linspace(0, 2, 13), p.t.bulto["r"]))) for p in G_ if "r" in (getattr(p.t, "bulto", None) or {})]      # lo que abulta el muslo: ahí apoya las manos quien se sienta
    D = prepara(G_, C, M, segundos, tope=tope); avisos += D.avisos
    for p in G_: de[p.id].giro = p.giro; de[p.id].rig.rotation_euler.z = np.radians(p.giro); p.a_su_hora and de[p.id].gestos.extend(p.a_su_hora); p.pone_cara and de[p.id].caras.extend([] if de[p.id].caras else [(0.0, "neutro")], ) or de[p.id].caras.extend(p.pone_cara)      # quien empieza andando, de cara adonde va
    return D


def en_el_agua(D):
    """Los brazos y los cubos que se meten en el agua, como `parajes.Pierna`: salpican, dejan onda y salen chorreando."""
    import parajes as PA
    r = []
    for c in D.cosas.values():
        if not any(a.tipo == "agua" for a in c.va): continue
        e = c.e; z = np.array([0.0, 0.33, 0.66, 1.0]) * c.d["dentro"][3] * e; r.append(PA.Pierna(c.P[:, None] + np.einsum("nij,kj->nki", c.R, np.stack([0 * z, 0 * z, z], 1)), np.full(4, 0.92 * c.d["dentro"][1] * e), z, c.nombre, "cosa"))
        for a in (a for a in c.va if a.tipo == "agua"):
            g = D.gente[a.quien]; s, t = g.S, g.t
            for l in a.manos:
                if any(x.quien == g.id and x.cual == "mano_" + l for x in r): continue
                m = s.m[l]; u = _une(m.A @ t.mano[l].f); h = np.linalg.norm(t.muneca[l] - t.codo[l]); P = np.stack([m.W + 0.17 * t.k * u, m.W, m.codo, s.q["hombro"][l]], 1); r.append(PA.Pierna(s.raiz[:, None] + np.einsum("nij,nkj->nki", s.Rh, P), np.array([0.034, 0.030, 0.046, 0.058]) * t.k, np.array([0, 0.17 * t.k, 0.17 * t.k + h, 0.17 * t.k + h + t.brazo]), g.id, "mano_" + l))
    return r


def a_nivel(D, altura):
    """Con el agua ya calculada, los cubos se hunden en la que hay de verdad en ese momento, y no en la de la media: con olas cambia. `altura(x, y, fotogramas)`. Devuelve si ha habido que recalcular."""
    T = np.arange(D.n) / FPS; toca = False
    for c in D.cosas.values():
        for a in (a for a in c.va if a.tipo == "agua"):
            z = altura(np.full(D.n, a.P[0]), np.full(D.n, a.P[1]), np.arange(D.n)); w = (T > a.t0 + 0.3 * (a.t1 - a.t0)) & (T < a.hasta + 0.25); d = z - a.nivel; d = np.where(np.isfinite(d) & (np.abs(d) < 0.6), d, 0.0); d = np.interp(T, T[w], alisa(d[w], 4.0)) if w.any() else 0 * T; a.sube = np.clip(d, -0.25, 0.35)
            if np.abs(a.sube).max() > 0.012: toca = True
    if toca: resuelve(list(D.gente.values()), D.cosas, D.mundo, D.n)
    return toca


def monta(D, quien, rig, cosas, bolsa):
    """Las manos de esa persona: sus guías, con una clave por fotograma en el mundo, y cuánto manda en cada una. Las cosas se montan aparte (`pon_cosas`), porque pasan de unas manos a otras."""
    import bpy
    from movimiento import curva
    g = D.gente[quien]; s = g.S; t = g.t; e = float(rig.scale[0]); r = 0.02
    for l, z in (("R", ""), ("L", "_izq")):
        if l not in getattr(s, "m", {}): continue
        q = s.m[l]; me = t.mano[l]; A = s.Rh @ q.A; F, N = A @ me.f, A @ me.n; M = AG.guia(l, F, N); W = s.raiz + np.einsum("nij,nj->ni", s.Rh, q.W); C = W - AG.del_empty(t, l, M, r); a = cosas["Agarre_objeto" + z]; a.scale = rig.scale; a.rotation_mode = "QUATERNION"; FA._claves(a, f"manejo · {quien} · {a.name}", (), location=C, rotation_quaternion=_cua(M)); a.location = C[0]
        rig["agarre" + z], rig["radio_objeto" + z] = 0.0, r / e; rig["alcance" + z] = float(q.ik[0]); curva(bolsa, f'["alcance{z}"]', 0, q.ik); p = rig.pose.bones["upper_arm_parent." + l]; p["pole_vector"] = True; "pole_parent" in p and p.__setitem__("pole_parent", 0)
    esc = bpy.context.scene; esc["manejo"] = json.dumps({**json.loads(esc.get("manejo", "{}")), quien: {"rig": rig.name, "manos": {l: [dict(cosa=m.cosa.nombre, que=m.cosa.d.get("nombre") or m.cosa.nombre, tipo=m.q["tipo"], clase=m.q.get("clase") or AG.CLASE.get(m.q["tipo"]), mano=dict(W=np.round(m.g.W, 5).tolist(), A=np.round(m.g.A, 5).tolist(), nu={d: np.round(v, 2).tolist() for d, v in m.g.nu.items()}), alcanza=round(m.alcanza, 3), toca=round(m.toca, 3), cierra=round(m.cierra, 3), suelta=round(float(m.suelta), 3), guia=cosas["Agarre_objeto" + ("" if l == "R" else "_izq")].name) for m in g.manos[l]] for l in "LR" if g.manos[l]}}}, ensure_ascii=False)      # para medidas.py, y para que el revisor sepa qué corregir (revisor.propone)


def pon_cosas(D, trae, col):
    """Las cosas, con sus claves. `trae(nombre)`: la colección de ese objeto. La que tiene un asa que gira la lleva aparte; si alguna se llena, dentro lleva su agua, siempre a nivel. Devuelve {nombre: su Empty}."""
    import bpy
    import variacion as V
    from comun import objeto
    from formas import pintada
    r = {}
    for n, c in D.cosas.items():
        dice = getattr(c, "ficha", None) or {}; color = V.hexa(dice["color"], None, [], n) if dice.get("color") else None
        def uno(nombre, que, P, R): o = objeto(nombre, None, col); o.instance_type = "COLLECTION"; o.instance_collection = pintada(trae(que), color); o.empty_display_size = 0.2; o.rotation_mode = "QUATERNION"; o.scale = (c.e,) * 3; FA._claves(o, f"manejo · {nombre}", (), location=P, rotation_quaternion=_cua(R)); o.location = P[0]; return o
        r[n] = uno(n, c.d["objeto"], c.P, c.R)
        if c.d.get("asa"): r[n + " · asa"] = uno(n + " · asa", c.d["asa"]["objeto"], c.Pa, c.Ra)
        if c.d.get("dentro") and c.lleno_.max() > 0.01: _agua(c, r[n], col, D.n)
        for k, v in (dice.get("estado") or {}).items(): r[n]["estado_" + k] = float(v)
    esc = bpy.context.scene; esc["cosas"] = json.dumps({n: {"objeto": r[n].name, "tam": [round(v * c.e, 3) for v in c.d["tam"]], "kilos": round(AG.pesa(c.d, float(c.lleno_.max()), c.e), 2), "bulto": [b[0], *(round(float(v), 4) for v in b[1:])] if (b := _bulto(c)) else None, "apoyada": [[round(a.t0, 3), round(a.t1, 3), round(float(a.P[2]), 3)] for a in c.va if a.tipo == "sitio"]} for n, c in D.cosas.items()}, ensure_ascii=False); return r


def _agua(c, o, col, n):
    """El agua de un cubo: un disco que sube con lo que lleva y se queda a nivel aunque el cubo se incline."""
    from comun import malla
    rb, R, z0, z1 = c.d["dentro"]; le = np.clip(c.lleno_, 0, 1); z = z0 + (z1 - z0) * (0.06 + 0.84 * le); r = (rb + (R - rb) * (z - z0) / (z1 - z0)) * 0.985; a = np.linspace(0, 2 * np.pi, 48, endpoint=False); an = np.array([1.0, 0.75, 0.45]); V = [(0, 0, 0)] + [(x * np.cos(b), x * np.sin(b), 0.0) for x in an for b in a]; F = [(0, 1 + 96 + i, 1 + 96 + (i + 1) % 48) for i in range(48)] + [(1 + j * 48 + i, 1 + j * 48 + (i + 1) % 48, 1 + (j + 1) * 48 + (i + 1) % 48, 1 + (j + 1) * 48 + i) for j in (0, 1) for i in range(48)]
    w = malla(f"Agua · {c.nombre}", V, F, col, o); w.data.materials.append(_material_agua()); w.rotation_mode = "QUATERNION"; u = _une(c.R[:, 2, :]); an_ = np.degrees(np.arccos(np.clip(u[:, 2], -1, 1))); es = np.where(an_ > 24, 0.0, 1.0) * (le > 0.004); Q = _lleva(np.array([0, 0, 1.0]), u); FA._claves(w, f"manejo · {w.name}", (), location=np.stack([0 * z, 0 * z, z], 1), rotation_quaternion=_cua(Q), scale=np.stack([np.maximum(1e-4, r * es)] * 2 + [np.ones(n)], 1)); [p.__setattr__("use_smooth", True) for p in w.data.polygons]; return w


def _material_agua():
    import bpy
    if m := bpy.data.materials.get("Agua en un cubo"): return m
    m = bpy.data.materials.new("Agua en un cubo"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.10, 0.17, 0.18, 1); b.inputs["Roughness"].default_value = 0.03; b.inputs["IOR"].default_value = 1.33; b.inputs["Specular IOR Level"].default_value = 0.6; return m
