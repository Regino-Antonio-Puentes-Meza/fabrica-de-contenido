"""Sentarse en algo, y no en el aire: en una silla, varios en una banca, en una roca, en el borde de la cama, a la mesa, alrededor de una fogata o en el suelo.

    busca(que)          cómo se sienta uno en eso: a qué altura, dónde le cae la cadera, cuántos caben
    pide(J, avisos)     del JSON, quién se sienta y dónde: a cada uno le busca su sitio entre los objetos de la escena, o lo pide
    unidades, corrillo  quiénes se sientan juntos, y dónde va cada asiento respecto a lo que tienen en medio
    desde(…)            desde dónde llega quien se va a sentar
    pie(A, i, c, alto)  dónde se tiene que parar ese cuerpo, de espaldas al asiento, para caer sentado en su sitio
    camino(A, P, de)    por dónde llega hasta ahí sin atravesarlo

La postura no está aquí: sale del cuerpo y de la altura (movimiento.py § sentarse), y por eso a un niño le cuelgan los pies en la silla de un adulto. ASIENTOS dice cómo es cada uno; añadir uno es añadir su línea. En lo que no esté se sienta uno
encima, si no es muy alto (tipos.MIDEN).

Un asiento mira a su -y y tiene su base en z = 0, como todos los objetos. Metros y grados; sin Blender."""
import re
from types import SimpleNamespace

import numpy as np

import movimiento as MV
import tipos as TP
from movimiento import _rot

# alto: del suelo a donde uno se sienta. tras: cuánto más atrás del medio le cae la cadera. borde: del medio al canto de delante. largo: lo que hay para sentarse, de lado a lado; y `cada`, lo que ocupa uno (sin él, es de uno solo). modelo y escala: con cuál de la librería sale, si no es el suyo
ASIENTOS = {
    "silla de ruedas": dict(dicen=("silla ruedas",), alto=0.50, tras=0.05, borde=0.21, largo=0.45),
    "silla": dict(dicen=("silla", "sillita", "asiento", "pupitre"), alto=0.48, tras=0.04, borde=0.22, largo=0.44, modelo="silla"),
    "banca": dict(dicen=("banca", "banco", "banquita"), alto=0.465, tras=0.07, borde=0.24, largo=1.56, cada=0.52, modelo="banca"),
    "taburete": dict(dicen=("taburete", "banqueta", "banquito", "banquillo", "butaco"), alto=0.46, tras=0.02, borde=0.17, largo=0.36, modelo="taburete"),
    "sillon": dict(dicen=("sillon", "butaca", "butacon", "poltrona", "mecedora"), alto=0.42, tras=0.05, borde=0.38, largo=0.60), "sofa": dict(dicen=("sofa", "divan"), alto=0.42, tras=0.06, borde=0.42, largo=1.80, cada=0.60), "trono": dict(dicen=("trono",), alto=0.50, tras=0.08, borde=0.40, largo=0.66),
    "cama": dict(dicen=("cama", "catre", "colchon", "litera"), alto=0.50, tras=-0.78, borde=1.00, largo=1.40, cada=0.62), "tumbona": dict(dicen=("tumbona", "hamaca", "reposera"), alto=0.36, tras=-0.66, borde=0.93, largo=0.66),
    "roca": dict(dicen=("roca", "piedra", "penasco", "penon"), alto=0.44, tras=0.02, borde=0.25, largo=0.60, modelo="roca", escala=0.62), "tronco": dict(dicen=("tronco", "leno", "madero"), alto=0.40, tras=0.0, borde=0.17, largo=1.80, cada=0.60, modelo="tronco"),
    "gradas": dict(dicen=("grada", "escalon", "escalera", "escalinata", "peldano"), alto=0.38, tras=-0.22, borde=0.45, largo=2.60, cada=0.62), "murete": dict(dicen=("murete", "muro", "tapia", "bordillo", "sardinel", "barandal", "baranda"), alto=0.48, tras=0.0, borde=0.18, largo=2.00, cada=0.62),
    "toalla": dict(dicen=("toalla", "alfombra", "esterilla", "manta", "estera", "petate", "tapete"), alto=0.015, tras=0.34, borde=0.85, largo=0.80), "cojin": dict(dicen=("cojin", "almohada", "puf"), alto=0.14, tras=0.28, borde=0.25, largo=0.55),
}
SUELO = "suelo", "piso", "tierra", "arena", "hierba", "cesped", "pasto", "grama", "nieve", "barro", "lodo", "orilla", "playa", "prado", "pradera", "campo", "muelle", "puente", "acera", "anden", "calle", "ladera", "colina", "rincon", "musgo", "hojas", "duna", "tablas"      # donde uno se sienta sin asiento
MESAS = "mesa", "escritorio", "comedor", "barra", "mostrador"      # a lo que se sienta uno con su silla
DE_SERIE = {"silla": ("casa", "cocina", "salon", "sala", "oficina", "cuarto", "habitacion", "dormitorio", "aula", "escuela", "colegio", "restaurante", "cafeteria", "cafe", "bar", "biblioteca", "hospital", "consultorio", "despacho", "taller", "terraza", "patio", "interior", "vacio"), "banca": ("parque", "plaza", "jardin", "calle", "ciudad", "pueblo", "avenida", "paseo", "estacion", "parada", "urbano", "mercado", "iglesia", "museo")}      # en qué, si nadie lo dice, según dónde se está. En lo demás, en el suelo
EN_EL_SUELO = {"que": "suelo", "alto": 0.0, "tras": 0.0, "borde": 0.62, "largo": 0.62, "cada": None}      # lo que ocupa, con sus piernas, quien se sienta en el suelo
ALTO = 0.95                # en lo que no está en ASIENTOS, si es más alto que esto no se sube nadie a sentarse
LLEGA, LEJOS = 1.7, 3.4    # desde dónde viene quien se va a sentar, en metros: si solo se sienta, y si antes camina hasta ahí


def _uno(p): return p[:-2] if p.endswith("es") and p[:-2] in _EN_ES else p[:-1] if p.endswith("s") else p


_EN_ES = {"sillon", "butacon", "colchon", "escalon", "cojin", "penon", "divan"}
_DICEN = sorted(((tuple(_uno(x) for x in p.split()), k) for k, d in ASIENTOS.items() for p in d["dicen"]), key=lambda x: -len(x[0]))


def busca(que):
    """Cómo se llama ese asiento en ASIENTOS: «sillas blancas» → «silla». None si no está."""
    w = [_uno(p) for p in TP._llano(que or "")]; return next((k for p, k in _DICEN if any(tuple(w[i:i + len(p)]) == p for i in range(len(w)))), None)


def en_el_suelo(que): return bool({_uno(p) for p in TP._llano(que or "")} & {_uno(p) for p in SUELO}) and not busca(que)


def a_la_mesa(que): return bool({_uno(p) for p in TP._llano(que or "")} & set(MESAS))


def ficha(que, tam=None):
    """Cómo se sienta uno en eso, o None si ahí no se sienta nadie. `tam`: lo que mide, si no es lo de siempre."""
    if k := busca(que): return {"cada": None, **ASIENTOS[k], "que": k}
    m = tam or (TP.mide(que) or (None,))[:3]
    return None if m[0] is None or m[2] > ALTO or min(m[:2]) < 0.22 or a_la_mesa(que) else dict(que=str(que), alto=float(m[2]), tras=0.0, borde=0.5 * float(m[1]), largo=float(m[0]), cada=0.60)


def plazas(d, escala=1.0): return 1 if not d.get("cada") else max(1, int(d["largo"] * escala / d["cada"] + 1e-6))


def puesto(que, sitio, giro=0.0, z=0.0, escala=1.0, tam=None):
    """Un asiento ya en su sitio: `sitio`, su medio; `giro`, hacia dónde mira; `z`, la altura del suelo que pisa. `van`: cuántos se sientan en él."""
    d = ficha(que, tam); e = escala if tam is None or busca(que) else 1.0; return SimpleNamespace(d=d, p=np.array([float(v) for v in sitio[:2]]), giro=float(giro), z=float(z) + d["alto"] * e, tras=d["tras"] * e, borde=d["borde"] * e, largo=d["largo"] * e, cada=(d["cada"] or 0.0), van=1, mesa=0.0)


def pie(A, i, c, alto=lambda x, y: 0.0):
    """Dónde se para, de espaldas al asiento, quien tiene ese cuerpo (movimiento.Cuerpo) para caer sentado en el hueco `i`: (el sitio, hacia dónde mira, a qué altura de sus pies le queda el asiento). Con la corva en el borde, como mucho: un niño se sienta más adelante."""
    R = _rot("z", A.giro)[:2, :2]; x = (i - (A.van - 1) / 2) * min(A.cada, A.largo / max(1, A.van)) if A.van > 1 else 0.0; h = A.z - float(alto(*A.p))
    for _ in range(3):
        bajo = h < MV.BAJO * c.k; atras = MV.TALONES["cadera"][0] * c.k if bajo and c.falda else float(MV._asiento(c, np.array([h]))[0][0]); y = (A.tras if bajo else min(A.tras, c.muslo - 0.03 * c.k - A.borde)) - atras; P = A.p + R @ [x, y]; h = A.z - float(alto(*P))
    return P, A.giro, h


def camino(A, P, de):
    """Por dónde se llega a `P`, delante del asiento, desde `de`, sin atravesarlo: quien viene de detrás lo rodea por el lado que le pilla más cerca."""
    R = _rot("z", A.giro)[:2, :2]; a, b = R.T @ (np.asarray(de, float)[:2] - A.p), R.T @ (np.asarray(P, float)[:2] - A.p); m = 0.5 * A.largo + 0.45; y = min(b[1], -A.borde - 0.30)
    if a[1] < -A.borde - 0.12: return np.array([P], float)
    s = 1.0 if a[0] >= 0 else -1.0; r = ([(s * m, a[1])] if abs(a[0]) < m - 0.05 else []) + [(s * max(m, min(abs(a[0]), m + 0.3)), y)]; return np.array([*(A.p + R @ np.array(q) for q in r), P], float)


def medido(d, pts):
    """La ficha de un asiento modelado aparte, con lo que dice su malla (`pts`, sus puntos): a qué altura queda de verdad donde uno se sienta, y hasta dónde llega."""
    p = np.asarray(pts, float); a, b = p.min(0), p.max(0); m = 0.5 * (a + b); w, l = b[0] - a[0], b[1] - a[1]; q = p[(np.abs(p[:, 0] - m[0]) < 0.28 * w) & (np.abs(p[:, 1] - m[1]) < 0.28 * l) & (p[:, 2] > 0.22) & (p[:, 2] < 0.66), 2]
    return {**d, "alto": float(np.quantile(q, 0.9)) if len(q) else d["alto"], "borde": float(-a[1]), "largo": float(0.86 * w) if d.get("cada") else d["largo"]}


# ---- lo que pide el JSON
def ordena(p):
    """Los sitios de `hace` en que esa persona se sienta: [(cuál, sus campos)…]. «Sentado» como animación o como pose es una orden más, y la primera."""
    import manejo as MJ
    for k in ("animacion", "pose", "accion", "actuacion"):
        if isinstance(p.get(k), str) and _es_sentarse(p[k]): v = p.pop(k); p["hace"] = [{"sienta": _donde_dice(v), "ya": "sentad" in v.lower()}, *_lista(p.get("hace"))]
    h = _lista(p.get("hace")); r = []
    for i, o in enumerate(h):
        try: q = MJ.lee([o])
        except (ValueError, IndexError, TypeError): continue
        if len(q) == 1 and q[0][0] == "sienta": r.append((i, dict(q[0][1])))
    if r: p["hace"] = h
    return r


def _lista(h): return [h] if isinstance(h, (str, dict)) else list(h or [])


def _es_sentarse(x): w = TP._llano(x)[:1]; return bool(w) and MV.VERBOS.get(w[0], w[0]) == "sienta" or bool(w) and re.fullmatch(r"sentad[oa]s?", w[0]) is not None


def _donde_dice(x): w = TP._llano(x)[1:]; return " ".join(p for p in w if p != "en") or None      # «sentado_en_una_silla»


def de_serie(J, sitio=None):
    """En qué se sienta quien no dice en qué: en un parque, en una banca; en una casa, en una silla; en el campo, en el suelo."""
    e = J.get("escenario") or {}; w = {_uno(p) for k in ("tipo", "descripcion") for p in TP._llano(str(e.get(k) or ""))} | {_uno(p) for p in TP._llano(str((sitio or {}).get("dice") or ""))}
    if J.get("mar") or J.get("agua"): return "suelo"
    return next((k for k, q in DE_SERIE.items() if k == "banca" and w & set(q)), None) or ("silla" if w & set(DE_SERIE["silla"]) and "descripcion" not in e and not sitio or not w else "silla" if w & set(DE_SERIE["silla"]) - {"vacio"} else "suelo")


def _lejos(p, o):
    a, b = p.get("posicion"), o.get("posicion"); return float(np.hypot(a[0] - b[0], a[1] - b[1])) if isinstance(a, list) and isinstance(b, list) and len(a) > 1 < len(b) else 0.0


def pide(J, avisos, sitio=None):
    """Quién se sienta y dónde, según el JSON: {"sienta": "banca"}, «sentado», «sentarse»… A cada uno le busca su plaza entre los objetos (por su nombre o por lo que son) y, si no la hay, pide el asiento. Deja cada orden con el nombre del suyo y su `hueco`, y en el objeto, quiénes son (`_sienta`)."""
    import manejo as MJ
    usa = {}; de = lambda o: str(o.get("asset") or o.get("objeto_id") or ""); llano = lambda x: " ".join(_uno(p) for p in TP._llano(x)); escala = lambda o: float(o.get("escala") or 1.0)
    def cabe(o, pid): q = usa.setdefault(id(o), []); return pid in q or len(q) < plazas(ficha(de(o), o.get("tamano")), escala(o))
    def nuevo(que, pid, **mas):
        n = llano(que).replace(" ", "_"); hay = {str(o.get("objeto_id")) for o in J["objetos"]}; i = next(i for i in range(1, 99) if (n if i == 1 else f"{n}_{i}") not in hay); o = {"objeto_id": n if i == 1 else f"{n}_{i}", "asset": que, **mas}; J["objetos"].append(o); return o
    for i, p in enumerate(J["personajes"]):
        pid = str(p.get("personaje_id") or f"personaje_{i + 1}"); quiere = [] if p.get("_sobre") or p.get("trabajo") else ordena(p)
        for j, q in quiere:
            que = str(q.pop("en", None) or q.pop("que", None) or "")
            if que and llano(que) in {llano(n) for n in MJ.nombradas(p["hace"], p.get("lleva"))}: p["hace"][j] = {"sienta": que}; continue      # en la silla que trae él
            me = q.get("mesa") or (que if a_la_mesa(que) else None); al = q.get("alrededor")
            if a_la_mesa(que): que = "silla"
            exacto = next((o for o in J["objetos"] if que and str(o.get("objeto_id")) == que and ficha(de(o), o.get("tamano"))), None)
            if not que and not al:
                que = next((de(o) for o in sorted(J["objetos"], key=lambda o: _lejos(p, o)) if busca(de(o)) and cabe(o, pid) and not o.get("asignado_a_personaje")), None)      # en lo que ya hay
                if not que: que = de_serie(J, sitio); avisos.append(f"{pid}: no se dice en qué se sienta; {'en el suelo' if que == 'suelo' else f'en una {que}'}")
            if al and not que: que = "suelo"
            if en_el_suelo(que) or que == "suelo": o = None
            elif exacto is not None and cabe(exacto, pid): o = exacto
            elif ficha(que) is None and exacto is None: avisos.append(f"{pid}: en «{que}» no se sienta nadie, que yo sepa; se sienta en el suelo"); o = None
            else:
                k = busca(que) or llano(que); o = next((o for o in sorted(J["objetos"], key=lambda o: _lejos(p, o)) if (busca(de(o)) or llano(de(o))) == k and not o.get("asignado_a_personaje") and cabe(o, pid)), None)
                if o is None: igual = next((o for o in J["objetos"] if (busca(de(o)) or llano(de(o))) == k), {}); o = nuevo(que, pid, **{x: igual[x] for x in ("color", "escala", "tamano") if x in igual})      # la segunda silla, como la primera
            if o is not None: o.setdefault("objeto_id", llano(de(o)).replace(" ", "_")); y = usa.setdefault(id(o), []); pid in y or y.append(pid); o["_sienta"] = y; q["hueco"] = y.index(pid); m = ASIENTOS.get(busca(de(o)), {}); m.get("modelo") and o.setdefault("_modelo", m["modelo"]); "tamano" in o or not m.get("escala") or o.setdefault("escala", m["escala"])
            if me: m = next((o for o in J["objetos"] if str(o.get("objeto_id")) == str(me) or a_la_mesa(de(o))), None) or nuevo("mesa", pid); m.setdefault("objeto_id", "mesa"); m["_a_la_mesa"] = [*m.get("_a_la_mesa", []), pid]; q["mesa"] = m["objeto_id"]
            if al: m = next((o for o in J["objetos"] if llano(str(o.get("objeto_id"))) == llano(al) or llano(de(o)) == llano(al)), None) or nuevo(al, pid); m["_alrededor"] = [*m.get("_alrededor", []), pid]; q["alrededor"] = m["objeto_id"]
            p["hace"][j] = {"sienta": o["objeto_id"] if o is not None else "suelo", **{k: v for k, v in q.items() if not k.startswith("_") and v not in (None, False)}}


# ---- dónde se pone cada uno
def unidades(objetos, sientan):
    """Quienes se sientan, por grupos: los de cada mesa, los de alrededor de algo y los demás. `sientan`: {persona: su orden de sentarse}. [(«mesa», «alrededor» o None, lo que tienen en medio, [(el asiento, o None si es el suelo, [quiénes])…])…]"""
    de = {str(o.get("objeto_id")): o for o in objetos}; r = {}
    for pid, q in sientan.items():
        en = next(((k, str(q[k])) for k in ("mesa", "alrededor") if str(q.get(k)) in de), (None, None)); a = str(q["sienta"]); r.setdefault(en, {}).setdefault(a if a in de else ("suelo", pid), []).append(pid)
    return [(k, de.get(m), [(None if isinstance(a, tuple) else de[a], v) for a, v in q.items()]) for (k, m), q in r.items()]


def corrillo(que, medio, fs):
    """Dónde va cada asiento de un grupo respecto a lo que tienen en medio: ([(x, y, giro)…], el radio del suelo que ocupan). `medio`: lo que mide eso, (ancho, fondo); `fs`: la ficha de cada asiento."""
    n = len(fs); f = max(fs, key=lambda d: d["borde"]); ancho = max(d["largo"] for d in fs)
    if que == "mesa" and ancho > 1.0: q = 0.5 * medio[1] + 0.20 - f["tras"]; p = [(0.0, q, 0.0), (0.0, -q, 180.0)][:n] + a_su_mesa(n, *medio, f)[2:]      # bancas: una por detrás y otra por delante
    elif que == "mesa": p = a_su_mesa(n, *medio, f)
    elif que == "alrededor": arco = np.radians(min(112.0, 52.0 + 20.0 * n)) * 2; p = en_corro(n, max(0.5 * max(medio) + 0.40 + f["borde"], sum(d["largo"] + 0.30 for d in fs) / arco if n > 1 else 0.0))
    else: p = fila([d["largo"] + (0.42 if d["que"] == "suelo" or not d.get("cada") else 0.60) for d in fs])
    return p, max(float(np.hypot(x, y)) + 0.5 * d["largo"] + 0.35 for (x, y, _), d in zip(p, fs))


def fila(anchos, por_fila=4, abre=13.0):
    """Asientos, o gente en el suelo, unos al lado de otros y algo vueltos hacia el medio; si son muchos, en varias filas: [(x, y, giro)…], con el grupo en medio y los de detrás en los huecos."""
    r = []; filas = [anchos[i:i + por_fila] for i in range(0, len(anchos), por_fila)]
    for j, q in enumerate(filas): x = np.cumsum([0.0, *q]); c = 0.5 * (x[:-1] + x[1:]) - 0.5 * x[-1]; m = max(0.6, np.abs(c).max()); r += [(float(a) + 0.4 * q[0] * (j % 2 and len(q) == len(filas[0])), 1.2 * j + 0.10 * abs(float(a)) / m, -abre * float(a) / m) for a in c]
    return r


def en_corro(n, radio):
    """Alrededor de algo, en medio corro abierto hacia la cámara: a todos se les ve la cara y nadie queda tapado justo detrás: [(x, y, giro)…], respecto a ello."""
    t = np.linspace(-1, 1, n) * min(112.0, 52.0 + 20.0 * n) if n > 1 else np.array([48.0]); t = np.where(np.abs(t) < 30, np.where(t < -1e-6, -34.0, 34.0), t); return [(float(radio * np.sin(np.radians(a))), float(radio * np.cos(np.radians(a))), -float(a)) for a in t]


def a_su_mesa(n, ancho, fondo, d):
    """Los de una mesa: detrás de ella, de cara, los que quepan; luego, los de los lados; y, si son más, los de delante. [(x, y, giro)…] del medio de cada asiento (`d`, su ficha), respecto al de la mesa."""
    caben = max(1, int(ancho / 0.62)); q = 0.20 - d["tras"]; x = lambda m: [(i - (m - 1) / 2) * min(0.80, ancho / max(1, m)) for i in range(m)]; r = [(a, 0.5 * fondo + q, 0.0) for a in x(min(n, caben))]; r += [(s * (0.5 * ancho + q), 0.0, -90.0 * s) for s in (1, -1)][:max(0, n - len(r))]; m = n - len(r)
    return r + [(a, -0.5 * fondo - q, 180.0) for a in x(m)]


def desde(A, P, lado, lejos=LLEGA):
    """De dónde viene, andando, quien se va a sentar: de un lado y algo por delante. (el sitio, hacia dónde mira)"""
    q = np.asarray(P, float) + _rot("z", A.giro if A else 0.0)[:2, :2] @ [lado * lejos * 0.94, -lejos * 0.34]; return q, float(MV._grados(np.asarray(P, float)[:2] - q))


def planos(ids, T, altos, mesa=False):
    """Sin que nadie pida cámara, a quienes solo están sentados: primero ellos con lo que los rodea; luego, más cerca, que se les vea la cara. De tres cuartos y algo por encima, que es como se ve bien a alguien sentado."""
    if mesa and len(ids) > 2:                                  # a la mesa, de frente: de lado, la cabeza del de la punta tapa al de detrás
        return [{"de": 0.0, "plano": "general", "a": ids, "lado": 8, "altura": 9}, *([{"de": round(0.5 * T, 2), "plano": "conjunto", "a": ids[:2], "con": ids[2:], "lado": -8, "altura": 9, "apunta": 0.60}] if T >= 4.5 else [])]      # por encima del tablero
    if len(ids) > 1: return [{"de": 0.0, "plano": "general", "a": ids, "lado": 16, "altura": 9}, *([{"de": round(0.5 * T, 2), "plano": "conjunto", "a": ids[:3], "lado": -18, "altura": 7}] if T >= 4.5 else [])]
    return [{"de": 0.0, "plano": "entero", "a": ids[0], "alto": round(1.30 * altos[0], 2), "lado": 28, "altura": 8}, *([{"de": round(0.5 * T, 2), "plano": "medio", "a": ids[0], "lado": -24, "altura": 5}] if T >= 4.5 else [])]


def primera(hace):
    """La primera orden de sentarse de alguien, y si es con lo que empieza."""
    return next(((o, i == 0) for i, o in enumerate(hace or []) if isinstance(o, dict) and "sienta" in o), (None, False))
