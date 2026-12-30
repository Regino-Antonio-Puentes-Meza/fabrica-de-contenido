"""Los sitios con agua de una escena: un arroyo que se cruza, un río, un canal, un estanque, un lago, una calle que se inunda, una tubería que revienta, la orilla, las rocas, mar abierto con una barca.

Cada uno es lo mismo: un fondo con la forma que le toca, un agua que corre por él (`agua.Cuenca`) y, si es el mar, las olas que le llegan (`mar.Oleaje`). Se hace en tres veces, porque la gente necesita saber
dónde pisa y por dónde le llega el agua antes de moverse, y el agua necesita saber por dónde va la gente:

    P = prepara(D, …)        la forma, y el agua ya corriendo, sin nadie. `P.alto(x, y)`: el suelo; `P.honda(x, y)`: cuánta agua hay ahí
    vive(P, total, gente)    el agua otra vez, con quien se mete en ella: la empuja, salpica y se moja; y con lo que lleva flotando
    ribera.monta(P, …)       y a Blender (ribera.py)

`D` son los campos `agua` o `mar` del JSON; lo que falte sale del registro de cada clase (`agua.AGUAS`, `mar.ESTADOS`). Las cuentas no necesitan Blender."""
from types import SimpleNamespace

import numpy as np

import agua as A
import mar as M
from agua import AGUAS, FPS, G, ROZA, SECO, suave
from tierra import ruido

CALIDAD = {"previa": 1.6, "normal": 1.0, "primer_plano": 0.72}      # lo que mide cada cuadro, en veces el normal
CAMPOS_AGUA = {"tipo", "recorrido", "centro", "ancho", "caudal", "velocidad", "pendiente", "profundidad", "turbiedad", "color", "espuma", "turbulencia", "piedras", "lecho", "orilla", "curva", "hasta", "segundos", "salto", "alto", "sube", "hacia", "calidad", "flota", "alrededor", "cae", "ya", "puente"}
CAMPOS_MAR = {"estado", "situacion", "altura", "periodo", "separacion", "direccion", "viento", "espuma", "color", "turbiedad", "marea", "muelle", "barcas", "calidad", "flota", "orilla", "tamano_rocas", "hasta", "cae"}
SITUACION = {"orilla": ("orilla", "playa", "arena", "rompiente", "costa", "cala"), "rocas": ("rocas", "roca", "acantilado", "espigon", "escollera", "rompeolas", "farallon", "arrecife"), "abierto": ("abierto", "mar abierto", "alta mar", "mar adentro", "altamar", "oceano")}


def _llano(t): from trabajos import llano; return llano(t).strip()
def _elige(q, tabla, si_no):
    q = _llano(q or "").replace("_", " ").strip(); return next((k for k, v in tabla.items() if q == k.replace("_", " ") or q in v), None) or next((k for k, v in tabla.items() if q and any(x in q for x in v)), si_no)


def lee(J, avisos):
    """Los campos `agua` y `mar`, completos. `agua`: una palabra («arroyo»), un dict o una lista; `mar`, una palabra («temporal») o un dict."""
    r = []; ag = J.get("agua"); ag = [] if not ag else ag if isinstance(ag, list) else [ag]
    for q in ag:
        q = {"tipo": q} if isinstance(q, str) else dict(q); t = _elige(q.get("tipo") or "arroyo", {k: v["dicen"] for k, v in AGUAS.items()}, None)
        if not t: avisos.append(f"agua «{q.get('tipo')}»: no conozco esa; hay: {', '.join(AGUAS)}. Uso «arroyo»"); t = "arroyo"
        if AGUAS[t]["clase"] == "mar" and 0 < float(q.get("ancho") or 99) < 40: t = "estanque"      # de menos de cuarenta metros se ve entero: es un estanque grande
        olas = AGUAS[t]["clase"] == "mar"; sabe = CAMPOS_AGUA | (CAMPOS_MAR if olas else set()); [avisos.append(f"agua: no conozco «{k}»; se queda fuera") for k in q.keys() - sabe]; W = cuadra({**AGUAS[t], **{k: v for k, v in q.items() if v is not None and k in sabe}, "tipo": t}, q)
        if olas: e = _elige(q.get("estado") or "", {k: v["dicen"] for k, v in M.ESTADOS.items()}, None); W.update(situacion="orilla", ola=float(q.get("altura") or (np.clip(0.35 * M.ESTADOS[e]["ola"], 0.04, 0.40) if e else W["ola"]))); q.get("periodo") or W["ola"] > 0.12 and W.pop("periodo")      # un lago no tiene sitio para olas grandes
        r.append(W)
    if m := J.get("mar"):
        q = {"estado": m} if isinstance(m, str) else {} if m is True else dict(m); [avisos.append(f"mar: no conozco «{k}»; se queda fuera") for k in q.keys() - CAMPOS_MAR]; e = _elige(q.get("estado") or "", {k: v["dicen"] for k, v in M.ESTADOS.items()}, None)
        if not e: q.get("estado") and avisos.append(f"mar «{q['estado']}»: no conozco ese estado; hay: {', '.join(M.ESTADOS)}. Queda rizada"); e = "rizada"
        E = M.ESTADOS[e]; r.append({"tipo": "mar", "clase": "mar", **E, "turbiedad": 0.25, "marea": 0.0, "direccion": 8.0, **{k: v for k, v in q.items() if v is not None}, "estado": e, "situacion": _elige(q.get("situacion") or ("abierto" if q.get("barcas") and not q.get("muelle") else "orilla"), SITUACION, "orilla"), "ola": float(q.get("altura") or E["ola"])})
    return r


def cuadra(D, puesto=()):
    """Las medidas de un agua que corre, de acuerdo entre ellas: el caudal es ancho por hondo por deprisa, y con esa cuesta y ese fondo corre a lo que corre. Lo que se haya pedido manda; lo demás se ajusta."""
    if D["clase"] != "corre": return D
    f = 0.72                                                   # el cauce no es una caja: por los lados hay menos agua
    if puesto and "caudal" in puesto and D.get("caudal"):
        q = float(D["caudal"]) / 1000
        if "velocidad" in puesto and "profundidad" in puesto and "ancho" not in puesto: D["ancho"] = q / (f * D["profundidad"] * max(0.05, D["velocidad"]))
        elif "profundidad" in puesto: D["velocidad"] = q / (f * D["ancho"] * D["profundidad"])
        elif "velocidad" in puesto: D["profundidad"] = q / (f * D["ancho"] * max(0.05, D["velocidad"]))
        else: n = ROZA.get(D["lecho"], 0.04) * 1.35; D["profundidad"] = float((q * n / (f * D["ancho"] * np.sqrt(max(1e-4, D["pendiente"] / 100)))) ** 0.6); D["velocidad"] = q / (f * D["ancho"] * D["profundidad"])
    if puesto and "pendiente" not in puesto: n = ROZA.get(D["lecho"], 0.04) * 1.35; D["pendiente"] = float(np.clip(100 * (D["velocidad"] * n / D["profundidad"] ** (2 / 3)) ** 2, 0.05, 6.0))
    D["caudal"] = round(1000 * f * D["ancho"] * D["profundidad"] * D["velocidad"], 1); return D


# ---- por dónde va un cauce
class Traza:
    """La línea del centro de un cauce. De un punto cualquiera, a cuánto queda de ella (positivo, a la izquierda de la corriente) y a qué altura del recorrido."""
    def __init__(s, P):
        P = np.array(P, float); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = max(12, int(l[-1] / 0.25)); q = np.linspace(0, l[-1], n); s.P = np.stack([np.interp(q, l, P[:, e]) for e in (0, 1)], 1)
        for _ in range(8): s.P[1:-1] = 0.5 * s.P[1:-1] + 0.25 * (s.P[2:] + s.P[:-2])
        s.l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s.P, axis=0), axis=1))]

    def de(s, X, Y):
        x, y = np.asarray(X, np.float32).ravel(), np.asarray(Y, np.float32).ravel(); d, l = np.full(len(x), 1e9, np.float32), np.zeros(len(x), np.float32); m = len(s.P) - 1
        for i in range(m):                                     # en los extremos sigue recto
            a, b = s.P[i], s.P[i + 1]; u = b - a; L = np.hypot(*u); u = u / L; w = (x - a[0]) * u[0] + (y - a[1]) * u[1]; w = np.clip(w, -1e6 if i == 0 else 0, 1e6 if i == m - 1 else L); px, py = x - a[0] - w * u[0], y - a[1] - w * u[1]; e = np.hypot(px, py); k = e < np.abs(d); d = np.where(k, np.where(u[0] * py - u[1] * px >= 0, e, -e), d); l = np.where(k, s.l[i] + w, l)
        return d.reshape(np.shape(X)), l.reshape(np.shape(X))


def campo(semilla, llano=()):
    """El suelo de un campo: ondulado, llano donde va a estar la gente y con lomas a lo lejos."""
    def f(X, Y):
        X, Y = np.asarray(X, float), np.asarray(Y, float); r = np.hypot(X, Y); return 0.07 * ruido(X, Y, 3.2, semilla, 4) * suave(0.5, 4.0, r) + 0.02 * ruido(X, Y, 0.7, semilla + 1, 3) + 2.6 * suave(14, 46, Y + 4 * ruido(X, 0 * Y, 17.0, semilla + 2, 2)) + 1.2 * suave(12, 40, np.abs(X))
    return f


# ---- el paraje
class Paraje:
    """Un sitio con agua, ya con su forma. Lo que hay que saber de él: `alto`, `honda`, `nivel`; y lo que se pinta."""
    def __init__(s, D, semilla): s.D, s.semilla, s.clase, s.O, s.C, s.A, s.piedras, s.t0, s.suyo, s.sucesos, s.gotas, s.flotan, s.muelle, s.barcas, s.viento, s.tapa_alta = D, int(semilla), D["clase"], None, None, None, [], 0.0, True, [], None, [], None, [], (0.0, 0.0), None; s.llueve, s.hondo = 0.0, None      # `llueve`: de 0 a 1, lo que cae encima; `hondo`: lo que cubre donde entra el mar

    def alto(s, x, y): z = float(s.suelo(np.array(float(x)), np.array(float(y)))); return max(z, float(s.tapa_alta(np.array(float(x)), np.array(float(y))))) if s.tapa_alta else z      # encima del muelle se pisa el muelle
    def cubre(s, x, y):
        """Lo que le cubre el agua a quien esté de pie ahí: nada, encima del muelle o de un puente."""
        return 0.0 if s.tapa_alta and float(s.tapa_alta(np.array(float(x)), np.array(float(y)))) > -50 else float(s.honda(x, y))

    def en_tablas(s, X, Y, m=0.12):
        """Dónde hay un muelle o un puente encima, con `m` metros de margen: ahí no crece nada."""
        if not s.muelle: return np.zeros(np.shape(X), bool)
        a, b, c, d, _ = s.muelle["caja"]; return (X > a - m) & (X < b + m) & (Y > c - m) & (Y < d + m)

    une = 2.5                                                  # los metros en que lo calculado se funde con el mar abierto
    espejos = 0                                                # cuántas veces se repite a cada lado lo calculado, vuelto como en un espejo. Los costados de la cuenta son paredes, y una pared y un espejo son lo mismo para el agua: casa solo

    def dobla(s, x):
        """A qué x de lo calculado se parece esa, si la costa sigue a los lados."""
        if not s.espejos or s.C is None: return x
        a, L = float(s.C.x[0]), float(s.C.x[-1] - s.C.x[0]); u = np.mod(np.asarray(x, float) - a, 2 * L); return a + np.where(u > L, 2 * L - u, u)

    def dentro(s, x):
        """Cuántos metros faltan para que se acabe por los lados lo que se sabe del agua (negativo, ya se ha acabado)."""
        a, b = float(s.C.x[0]), float(s.C.x[-1]); L = (b - a) * s.espejos; x = np.asarray(x, float); return np.minimum(x - a + L, b + L - x)

    def superficie_en(s, x, y, seg):
        """A qué altura está el agua ahí en ese segundo del plano, también donde solo hay mar abierto. Donde se juntan, la mezcla que se ve."""
        g = lambda: A.altura(s.A, s.dobla(x), y, np.clip(np.asarray(seg, float) * FPS, 0, s.A["cuadros"] - 1))
        if s.clase != "mar" or s.O is None: return g()
        o = s.O.altura(np.asarray(x, float), np.asarray(y, float), np.asarray(seg, float) + s.t0); d = np.minimum(s.dentro(x), float(s.C.y[-1]) - np.asarray(y, float)); w = suave(0.0, s.une, d); return o if np.all(w <= 0) else o * (1 - w) + g() * w

    def honda(s, x, y):
        """El agua que hay en ese punto cuando nadie la ha tocado. Con olas, la de un rato, no la de un momento."""
        va = x; x = np.where(s.dentro(x) > 0, s.dobla(x), x) if s.espejos else x; C = s.C; H = s.media if s.media is not None else C.h; dentro = (np.asarray(x) >= C.x[0]) & (np.asarray(x) <= C.x[-1]) & (np.asarray(y) >= C.y[0]) & (np.asarray(y) <= C.y[-1])
        return np.where(dentro, A.lee_en(H, (np.asarray(x, float) - C.x[0]) / C.paso, (np.asarray(y, float) - C.y[0]) / C.paso), np.maximum(0.0, s.nv - s.suelo(np.asarray(va, float), np.asarray(y, float))) if s.clase == "mar" and not np.all(dentro) else 0.0)      # más allá de lo calculado, el mar sigue

    media = traza = otra = None                                # `otra`: en un lago, la orilla de enfrente
    def _en(s, Q, x, y): return A.lee_en(Q, (np.asarray(s.dobla(x), float) - s.C.x[0]) / s.C.paso, (np.asarray(y, float) - s.C.y[0]) / s.C.paso)
    def nivel_en(s, x, y): return float(s._en(s.C.b + s.media, x, y))      # a qué altura queda el agua ahí
    def sobre_el_agua(s, x, y, aire=0.24):
        """Lo más bajo que puede ir ahí una cámara sin mojarse: None donde no hay agua."""
        if float(s.honda(x, y)) < 0.02: return None
        return (s.nv + 0.6 * float(s.D.get("ola") or 0) if s.clase == "mar" else s.nivel_en(x, y)) + aire
    def seco(s, x, y):
        """Si ahí no le llega nunca el agua."""
        C = s.C
        if not (s.dentro(x) >= 0 and C.y[0] <= y <= C.y[-1]): return s.clase != "mar" or float(s.suelo(np.array(float(x)), np.array(float(y)))) > s.nv + 0.05
        return float(s._en(s.media, x, y)) < 0.004 and float(s._en(C.moja, x, y)) < 0.10

    def a_lo_largo(s, de, metros=None):
        """Siguiendo la orilla, sin acercarse ni alejarse del agua: el camino, punto a punto, desde `de` y hacia donde quede más sitio. `metros`: lo que haya que andar mientras dure el plano."""
        metros = metros or 4.6; n = max(8, int(np.ceil(metros / 0.6))); u = np.linspace(1 / n, 1, n)[:, None]; sg = -1.0 if de[0] > 0 else 1.0
        if s.traza is not None:                                # por la ribera
            T = s.traza; d, l = (float(v[0]) for v in T.de(np.array([de[0]]), np.array([de[1]]))); w = T.P[-1] - T.P[0]; sg *= 1.0 if w[0] >= 0 else -1.0; q = l + sg * metros * u[:, 0]; x, y = (np.interp(q, T.l, T.P[:, e]) for e in (0, 1)); tx, ty = (np.interp(q, T.l, np.gradient(T.P[:, e])) for e in (0, 1)); m = np.hypot(tx, ty); return np.stack([x - ty / m * d, y + tx / m * d], 1)
        if s.clase == "quieta": c = np.array(s.D.get("centro") or (0.0, 0.0), float)[:2]; r = de - c; R = max(0.8, float(np.hypot(*r))); a = sg * metros / R * u[:, 0]; return c + np.stack([r[0] * np.cos(a) - r[1] * np.sin(a), r[0] * np.sin(a) + r[1] * np.cos(a)], 1)
        return de + u * [sg * metros, 0.0]
    def mira(s, nombre, desde):
        """A dónde se mira si se mira «el mar», «la barca», «el río» o «el muelle»: (x, y, z)."""
        q = _llano(nombre).replace("_", " "); de = np.array(desde, float)[:2]
        if any(x in q for x in ("barca", "barco", "bote", "lancha", "velero")) and s.barcas: b = min(s.barcas, key=lambda b: np.hypot(*(np.array(b["p"]) - de))); return (*map(float, b["p"]), s.nv + 0.7)
        if any(x in q for x in ("muelle", "puente", "pasarela")) and s.muelle: a, b, c, d, z = s.muelle["caja"]; return ((a + b) / 2, (c + d) / 2, z + 0.4)
        if s.clase == "mar": return (float(de[0] * 0.4), float(getattr(s, "y0", 4.0) + 22.0), s.nv + 0.6)
        p = s.sitio("agua", de); return None if p is None else (float(p[0]), float(p[1]), s.nivel_en(*p) + 0.05)
    def sitio(s, nombre, desde, hondo=None, metros=None):
        """Dónde cae un sitio con nombre para quien está en `desde`: (x, y). «Otra orilla», enfrente; «orilla», donde acaba el agua; «muelle» o «punta del muelle»; «barca»; y el agua, por cualquiera de sus nombres, donde cubra `hondo` metros (sin
        decirlo, lo justo para llenar un cubo). None si aquí no hay eso."""
        q = _llano(nombre).replace("_", " "); C, H = s.C, s.media; de = np.array(desde, float)[:2]; hay = lambda *w: any(x in q for x in w)
        if hay("otr", "enfrente", "opuest") and not hay("agua"):
            if s.traza is None: return None
            if s.muelle and not s.D.get("hasta"):              # por el puente, que para eso está: hasta él, y recto por él
                a, b, c, d, _ = s.muelle["caja"]; m = min(0.42, 0.3 * (b - a)); x = float(np.clip(de[0], a + m, b - m)); ida, fin = (d + 0.35, c - 1.1) if de[1] > 0.5 * (c + d) else (c - 0.35, d + 1.1); r = np.array([[x, ida], [x, fin]]); return r[1] if abs(de[0] - x) < 0.05 or c < de[1] < d else r
            f = lambda p: float(s.traza.de(np.array([p[0]]), np.array([p[1]]))[0][0]); e = 0.05; n = np.array([f(de + [e, 0]) - f(de - [e, 0]), f(de + [0, e]) - f(de - [0, e])]) / (2 * e); n = n / max(1e-6, np.linalg.norm(n)); d = f(de); return de - n * (d + np.copysign(s.D["ancho"] / 2 + 1.15, d))
        if hay("muelle", "embarcadero", "pantalan", "puente", "pasarela"): return None if not s.muelle else np.array([(s.muelle["caja"][0] + s.muelle["caja"][1]) / 2, s.muelle["caja"][3] - 0.7 if hay("punta", "final", "extremo") else s.muelle["caja"][2] + 0.9 if hay("principio", "entrada") else (s.muelle["caja"][2] + s.muelle["caja"][3]) / 2])
        if q.startswith("por ") or hay("a lo largo"): return s.a_lo_largo(de, metros)
        if hay("barca", "bote", "lancha"):
            if not s.barcas: return None
            b = min(s.barcas, key=lambda b: np.hypot(*(np.array(b["p"]) - de))); d = de - b["p"]; return np.array(b["p"]) + d / max(1e-6, np.linalg.norm(d)) * (b["manga"] / 2 + 0.45)
        agua = H > 0.02; z0 = s.alto(*de); va = (np.abs(C.b + H - z0) < 1.1) & (np.hypot(C.X - de[0], C.Y - de[1]) < 14.0)      # a donde se puede llegar andando: ni al pie de un acantilado ni encima de una cascada
        if hay("orilla", "borde", "tierra", "fuera", "seco", "ribera"):
            m = max(1, int(round(0.35 / C.paso))); cerca = A.difumina(agua.astype(np.float32), m) > 0.02; vale = cerca & (H < 0.006) if s.clase != "mar" else (np.abs(C.b - s.nv - 0.03) < 0.05)
        else: ho = 0.17 if hondo is None else float(hondo); vale = H >= min(ho, 0.92 * float((H * va).max(initial=0.05))); [vale.__iand__(np.hypot(C.X - x, C.Y - y) > r + 0.20) for x, y, r, *_ in s.piedras]
        vale = vale & va
        if not vale.any(): return None
        j, i = np.nonzero(vale); e = int(np.argmin(np.hypot(C.x[i] - de[0], C.y[j] - de[1]) + 0.35 * np.abs(C.x[i] - de[0]))); return np.array([float(C.x[i[e]]), float(C.y[j[e]])])      # lo más cerca, y mejor de frente que en diagonal


def _piedras(P, D, traza, a, nivel, az, libre):
    """Las piedras del cauce: de todos los tamaños, algunas asoman; ninguna por donde va a pasar la gente. (x, y, radio, lo que levanta, altura de su pie)."""
    r = []; C = P.dominio; pr = D["profundidad"]; n = int(D["piedras"] * 0.75 * (C[1] - C[0]) * D["ancho"] / max(0.25, D["ancho"] / 6))
    for _ in range(int(n * 6)):
        if len(r) >= n: break
        i = az.uniform(0.5, len(traza.P) - 1.5); j = int(i); q = traza.P[j] + (traza.P[j + 1] - traza.P[j]) * (i - j); d = az.normal(0, 0.55) * a; u = traza.P[j + 1] - traza.P[j]; u = u / np.hypot(*u); x, y = q + np.array([-u[1], u[0]]) * d; ra = float(np.clip(np.exp(az.normal(np.log(0.62 * pr + 0.05), 0.42)), 0.07, 0.75))
        if not (C[0] < x < C[1] and C[2] < y < C[3]) or any(np.hypot(x - q[0], y - q[1]) < ra + q[2] for q in libre) or any(np.hypot(x - b[0], y - b[1]) < 0.75 * (ra + b[2]) for b in r): continue
        r.append((float(x), float(y), ra, ra * az.uniform(0.75, 1.15)))
    return r


def _puente(P, T, a, cx, cy):
    """Un puente de tablas de orilla a orilla, algo arqueado: lo que pisa quien lo cruza. `puente`: True, o {"ancho": …, "x": …} en metros. Si es largo, sobre dos pares de pilares, que el agua rodea."""
    q = P.D["puente"] if isinstance(P.D["puente"], dict) else {}; x = cx + float(q.get("x") or 0.0); w = 0.5 * float(np.clip(float(q.get("ancho") or 1.7), 0.9, 4.0)); ys = np.arange(cy - 3 * a - 4, cy + 3 * a + 4, 0.05); moja = (np.abs(T.de(*np.meshgrid([x - w, x, x + w], ys))[0]) < 1.14 * a + 0.10).any(1)
    if not moja.any(): return
    y0, y1 = float(ys[moja][0]) - 0.95, float(ys[moja][-1]) + 0.95; L = y1 - y0; pisa = lambda y: float(np.max(P.suelo(np.array([x - w, x, x + w]), np.full(3, y)))) + 0.045; za, zb, sube = pisa(y0), pisa(y1), float(np.clip(0.05 * L, 0.12, 0.55)); z = lambda y: (lambda u: za + (zb - za) * u + 4 * sube * u * (1 - u))((np.asarray(y, float) - y0) / L)
    P.muelle = dict(caja=(x - w, x + w, y0, y1, za), puente=True, pilotes=[(e, y0 + u * L) for u in ((0.34, 0.66) if L > 6.5 else ()) for e in (x - w + 0.14, x + w - 0.14)]); P.tapa_alta = lambda X, Y: np.where((X > x - w) & (X < x + w) & (Y > y0) & (Y < y1), z(Y), -99.0)


def prepara_cauce(D, semilla=3, libre=(), calidad="normal", alto=1.7, base=None):
    """Un arroyo, un río, un canal o una cascada. `libre`: círculos (x, y, radio) por donde pasa la gente: ahí no hay piedras."""
    P = Paraje(D, semilla); az = np.random.default_rng(semilla + 11); a = D["ancho"] / 2; pr = float(D["profundidad"]); S = D["pendiente"] / 100; cx, cy = (float(v) for v in (D.get("centro") or (0.0, 0.0))); L = max(4.6, 1.7 * D["ancho"]); cu = float(D["curva"]) * min(1.2, a); f = az.uniform(-0.6, 0.6)
    if D.get("recorrido"): pts = np.array(D["recorrido"], float)[:, :2]
    else: q = np.linspace(-L - 3, L + 3, 40); q = q if str(D.get("hacia") or "derecha")[0] not in "i" else q[::-1]; y = cu * (np.sin(q * 0.75 / max(0.8, a) + f) - np.sin(f)); g = np.radians(float(D["direccion"])) if D.get("direccion") else 0.0; pts = np.stack([cx + q * np.cos(g) - y * np.sin(g), cy + y * np.cos(g) + q * np.sin(g)], 1)
    T = Traza(pts); d0, l0 = T.de(np.array([cx]), np.array([cy])); l0 = float(l0[0]); hueco = 0.05 + 0.10 * min(1.0, D["ancho"] / 3) if D["orilla"] != "hormigon" else 0.14; hormigon = D["lecho"] == "hormigon"; C0 = campo(semilla); sal = float(D.get("salto") or 0.0); le = l0 - 2.2 * 1.0
    cae = lambda l: sal * suave(le + 0.18, le - 0.18, l) if sal else 0.0      # una cascada: el cauce da un salto aguas arriba de la gente
    nivel = lambda l: -hueco - S * np.clip(l - l0, -L - 2, L + 2) + cae(l)
    def suelo(X, Y):
        d, l = T.de(X, Y); an = a * (1 + (0.0 if hormigon else 0.13 * ruido(l, np.sign(d) * 3.0, 1.9, semilla + 5, 3))); x = np.abs(d) / an; nv = nivel(l); tierra = (C0(X, Y) if not hormigon else 0 * nv) + cae(l)
        if hormigon: return np.where(np.abs(d) < a, nv - pr, np.where(np.abs(d) < a + 0.22, 0.05 + cae(l), tierra))
        m = nv + 0.11; h = np.clip(0.5 + 0.5 * (tierra - m) / 0.06, 0, 1); tierra = m * (1 - h) + tierra * h + 0.06 * h * (1 - h)      # el prado queda siempre por encima del agua que le pasa al lado: aguas arriba, con las piedras frenándola, se salía a los hoyos de la hierba
        hondo = nv - pr * (1 - np.clip(x, 0, 1) ** 2.4) - (0.35 * pr * suave(le + 1.4, le + 0.3, l) * suave(le - 0.1, le + 0.2, l) if sal else 0) + 0.05 * pr * ruido(X, Y, 0.55, semilla + 6, 3); sube = nv + (np.abs(d) - an) * 0.42 + 0.02 * ruido(X, Y, 0.35, semilla + 7, 3); k = 0.09; h = np.clip(0.5 + 0.5 * (tierra - sube) / k, 0, 1); return np.where(x < 1, hondo, tierra * (1 - h) + sube * h - k * h * (1 - h))      # la orilla sube hasta el prado sin hacer escalón
    P.suelo = suelo; P.orilla = lambda X, Y: (lambda q: suave(1.02, 1.55, np.abs(q[0]) / a))(T.de(X, Y)) if not hormigon else (np.abs(T.de(X, Y)[0]) > a + 0.22).astype(float); m = a + cu + (1.0 if not hormigon else 0.35); lo, hi = pts.min(0), pts.max(0); P.dominio = (cx - L, cx + L, cy - m, cy + m) if not D.get("recorrido") else (lo[0], hi[0], lo[1] - (m if lo[1] > hi[1] - 2 * L else 0), hi[1] + (m if lo[1] > hi[1] - 2 * L else 0)); paso = float(np.clip(D["ancho"] / 58, 0.036, 0.11)) * CALIDAD.get(calidad, 1.0)
    D.get("puente") and _puente(P, T, a, cx, cy); pilares = (P.muelle or {}).get("pilotes", ())
    P.piedras = _piedras(P, D, T, a, nivel, az, [*libre, *((*q, 0.35) for q in pilares)]) if D["piedras"] > 0 else []; pie = np.array([suelo(np.array(q[0]), np.array(q[1])) for q in P.piedras]) if P.piedras else np.zeros(0)
    def fondo(X, Y):
        z = suelo(X, Y)
        for (x, y, r, h, *_), b in zip(P.piedras, pie): q = 1 - ((X - x) ** 2 + (Y - y) ** 2) / r ** 2; z = np.maximum(z, np.where(q > 0, b - 0.3 * h + 1.25 * h * np.sqrt(np.clip(q, 0, 1)), -9))
        for x, y in pilares: z = np.where(np.hypot(X - x, Y - y) < max(0.13, 0.62 * (abs(float(X[0, 1] - X[0, 0])) if np.ndim(X) == 2 and np.shape(X)[1] > 1 else paso)), z + 2.5, z)
        return z
    n = float(np.clip(pr ** (2 / 3) * np.sqrt(S) / max(0.05, D["velocidad"]), 0.012, 0.075)); C = P.C = A.Cuenca(*P.dominio, 2.2 * paso, fondo, roza=n); P.piedras = [(*q, float(b)) for q, b in zip(P.piedras, pie)]; d, l = T.de(C.X, C.Y); C.llena(np.where(np.abs(d) < a * 1.1, nivel(l), -99)); P.nivel, P.traza = nivel, T
    # por qué borde entra: el que cruza la línea del centro, y con ella el agua, que trae de aguas arriba la forma del cauce
    def borde(x, y): q = {"x0": x - P.dominio[0], "x1": P.dominio[1] - x, "y0": y - P.dominio[2], "y1": P.dominio[3] - y}; return min(q, key=lambda k: abs(q[k]))
    i = np.flatnonzero((T.P[:, 0] >= P.dominio[0]) & (T.P[:, 0] <= P.dominio[1]) & (T.P[:, 1] >= P.dominio[2]) & (T.P[:, 1] <= P.dominio[3])); de, a_ = borde(*T.P[i[0]]), borde(*T.P[i[-1]]); e = (slice(None), 0 if de[1] == "0" else -1) if de[0] == "x" else (0 if de[1] == "0" else -1, slice(None)); h = np.maximum(0, nivel(l[e]) - C.b[e]); v = h ** (2 / 3); q = v * h * (np.abs(d[e]) < a * 1.05); q = q * (D["caudal"] / 1000 / max(1e-6, q.sum() * C.paso)); C.pon_entrada(de, q.astype(np.float32))
    if a_ != de: C.bordes[a_] = "sale"; C.sale[a_] = np.sqrt(max(S, 3e-4)) / n
    def cuadran(tope):
        """Hasta que sale tanta agua como entra."""
        for _ in range(int(tope / 2.5)):
            _asienta(P, 2.5); e_, s_ = (float(np.abs((P.C.qx if k[0] == "x" else P.C.qy)[(slice(None), 0 if k[1] == "0" else -1) if k[0] == "x" else (0 if k[1] == "0" else -1, slice(None))]).sum()) for k in (de, a_))
            if a_ == de or abs(s_ / max(1e-9, e_) - 1) < 0.05: break
    P.corriente = tuple((T.P[i[-1]] - T.P[i[0]]) / np.linalg.norm(T.P[i[-1]] - T.P[i[0]]) * D["velocidad"]); cuadran(40.0)
    en = (np.abs(l - l0) < 1.6) & (np.abs(d) < 0.30 * a); lib = en & (C.b < nivel(l) - 0.55 * pr)      # las piedras frenan el agua y la hacen subir: se le da la que haga falta para que en medio cubra lo que se ha pedido
    for _ in range(5):                                         # con cuadros gordos, que van diez veces más deprisa; y luego, los de verdad
        hay = float(np.median(C.h[lib])) if lib.any() else pr; va = float(np.median(np.hypot(*C.corriente())[lib])) if lib.any() else D["velocidad"]
        if abs(hay / pr - 1) < 0.05 and va > 0.85 * D["velocidad"]: break
        if va < 0.85 * D["velocidad"]: k = float(np.clip(va / D["velocidad"], 0.65, 1.0)); n = max(0.012, n * k); C.roza[:] = n; C.pon_fondo(C.b); C.sale = {l: v / k for l, v in C.sale.items()}      # si va más lenta de lo pedido, es que el fondo frena de más
        k = float(np.clip((pr / max(0.05, hay)) ** 1.5, 0.45, 2.2)); q = q * k; C.pon_entrada(de, q.astype(np.float32)); m = np.abs(d) < a * 1.2; C.h[m] = np.maximum(0, C.h[m] + (pr - hay) * (C.h[m] > 0.03)); cuadran(25.0)
    f = P.C = _afina(C, A.Cuenca(*P.dominio, paso, fondo, roza=n)); f.pon_entrada(de, (np.interp(f.y if de[0] == "x" else f.x, C.y if de[0] == "x" else C.x, q) * (q.sum() * C.paso)).astype(np.float32)); w = f.entra[de](0); f.pon_entrada(de, (w * (q.sum() * C.paso / max(1e-9, float(w.sum()) * f.paso))).astype(np.float32))
    if a_ != de: f.bordes[a_] = "sale"; f.sale[a_] = C.sale[a_]
    P.caudal = float(q.sum() * C.paso); cuadran(10.0); d, l = T.de(f.X, f.Y); f.escurre(np.abs(d) < 1.1 * a, nivel(l) + 0.05 + 0.5 * D["velocidad"] ** 2 / A.G); P.media = f.h.copy(); return P


def _afina(C, f):
    """Lo que ya corre en una cuenca de cuadros gordos, pasado a otra de cuadros finos."""
    i, j = np.meshgrid((f.x - C.x[0]) / C.paso, (f.y - C.y[0]) / C.paso); z = A.lee_en(np.where(C.h > SECO, C.b + C.h, C.b), i, j); u, v = (A.lee_en(q, i, j) for q in C.corriente()); f.h = np.maximum(0, z - f.b).astype(np.float32) * (A.lee_en(C.h, i, j) > 0.004); mo = f.h > SECO; f.u[:, 1:-1] = 0.5 * (u[:, 1:] + u[:, :-1]) * (mo[:, 1:] & mo[:, :-1]); f.v[1:-1] = 0.5 * (v[1:] + v[:-1]) * (mo[1:] & mo[:-1]); f.F = A.lee_en(C.F, i, j).astype(np.float32); f.moja = np.where(mo, 1, A.lee_en(A.difumina(C.moja, 2), i, j)).astype(np.float32); f.t = C.t; return f


def _asienta(P, segundos, espuma=1.0, dura=2.6):
    """El agua, corriendo sola hasta que se acomoda al sitio."""
    for _ in range(int(segundos * FPS / 2)): P.C.corre(2 / FPS); P.C.hace_espuma(2 / FPS, espuma, dura)


def prepara_quieta(D, semilla=3, libre=(), calidad="normal", alto=1.7, base=None):
    """Un charco o un estanque: un hoyo tendido con agua hasta arriba. Un charco se abre en el suelo que haya; un estanque trae el suyo."""
    P = Paraje(D, semilla); a, pr = D["ancho"] / 2, float(D["profundidad"]); cx, cy = (float(v) for v in (D.get("centro") or (0.0, 0.0))); z0 = 0.0 if D["orilla"] or not base else float(base(cx, cy)); C0 = campo(semilla) if D["orilla"] else (lambda X, Y: z0 + 0.0 * np.asarray(X, float)); hueco = 0.12 if D["orilla"] else -0.004 - z0; radio = lambda X, Y: np.hypot(X - cx, (Y - cy) * 1.25) / (a * (1 + 0.20 * ruido(np.arctan2(Y - cy, X - cx) * 1.1, 0 * X, 1.0, semilla + 5, 3) * suave(0.1, 0.6, np.hypot(X - cx, Y - cy) / a)))
    def suelo(X, Y): X, Y = np.asarray(X, float), np.asarray(Y, float); r = radio(X, Y); t = C0(X, Y); hondo = -hueco - pr * (1 - np.clip(r, 0, 1) ** 2.0) + 0.06 * pr * ruido(X, Y, 0.5, semilla + 6, 3); return np.where(r < 1, hondo, np.minimum(t, -hueco + (r - 1) * a * (0.35 if D["orilla"] else 0.05)))
    P.suelo, P.orilla, P.suyo = suelo, (lambda X, Y: suave(1.02, 1.35, radio(X, Y))), bool(D["orilla"]); m = a * 1.35 + 0.4; P.dominio = (cx - m, cx + m, cy - m * 0.85, cy + m * 0.85); paso = float(np.clip(D["ancho"] / 80, 0.02, 0.07)) * CALIDAD.get(calidad, 1.0); P.C = A.Cuenca(*P.dominio, paso, suelo, roza=0.03).llena(-hueco); P.corriente = (0.0, 0.0); P.media = P.C.h.copy(); P.C.moja = np.maximum(suave(1.12, 1.02, radio(P.C.X, P.C.Y)) * 0.5, P.C.h > A.SECO).astype(np.float32); P.nivel = lambda l: -hueco; return P


class Enfrente:
    """La orilla de enfrente de un lago. El agua que se calcula es un trozo de orilla; desde ella el lago se abre en óvalo, se cierra a lo lejos y por detrás sube la tierra."""
    def __init__(s, P, ancho, semilla): s.P, s.semilla, s.b, s.a = P, semilla, ancho / 2 + 1.8, 0.62 * ancho + 14.0; s.lejos = ancho      # medio alto y medio ancho del óvalo

    def _sale(s, t): return 1 + 0.17 * ruido(1.4 * np.cos(t) + 5.0, 1.4 * np.sin(t) + 5.0, 1.0, s.semilla + 21, 3) * suave(-0.35, 0.35, np.sin(t))      # entrantes y salientes; por este lado, ninguno

    def fuera(s, x, y):
        """Cuántos metros tierra adentro está ese punto; en negativo, dentro del agua."""
        u, v = np.asarray(x, float) / s.a, (np.asarray(y, float) - s.P.y0 + 3.5 - s.b) / s.b; t = np.arctan2(v, u); return (np.hypot(u, v) - s._sale(t)) * np.hypot(s.a * np.cos(t), s.b * np.sin(t))

    def punto(s, grados, d=0.0):
        """El sitio que queda `d` metros tierra adentro en esa dirección, vista desde el centro del lago: 90, justo enfrente; 0, a la derecha."""
        t = np.radians(np.asarray(grados, float)); k = s._sale(t) + np.asarray(d, float) / np.hypot(s.a * np.cos(t), s.b * np.sin(t)); return k * s.a * np.cos(t), s.P.y0 - 3.5 + s.b + k * s.b * np.sin(t)

    def alto(s, x, y):
        """Lo que sube la tierra sobre el agua: un escalón al salir, y luego lomas."""
        d = s.fuera(x, y); return np.where(d < 0, np.maximum(0.16 * d, -2.6), 0.30 * suave(0, 1.6, d) + 1.2 * suave(2, 26, d) + 6.5 * suave(20, 150, d) * (0.5 + 0.5 * ruido(x, y, 75.0, s.semilla + 23, 4)))


def picos_abajo(y, cada):
    """Hasta dónde llega cada ola que sube por la arena: los puntos en que deja de avanzar."""
    m = int(0.8 * FPS / cada); r = [y[i] for i in range(m, len(y) - m) if y[i] == min(y[i - m:i + m + 1]) and y[i] < max(y[i - m:i + m + 1]) - 0.03]; return r or [min(y)]


class Altamar(A.Cuenca):
    """Un trozo de mar abierto alrededor de lo que haya en él: la altura la dan las olas largas, y encima van las ondas y la espuma que deja quien pasa."""
    def __init__(s, O, lado, paso): super().__init__(-lado, lado, -lado, lado, paso, lambda X, Y: 0 * X - 40.0); s.O, s.larga, s.barcas = O, O.larga(1.0), []; s.corre(0.0)
    def corre(s, dt, **_): s.t += dt; s.h = (s.O._suma(s.X, s.Y, s.t, s.larga)[0] + s.O.nivel + 40.0).astype(np.float32); return s
    def hace_espuma(s, dt, *_):
        s.F *= np.float32(np.exp(-dt / 3.2)); s.moja[:] = 1
        for x, y, r, k in s.barcas: s.F = np.maximum(s.F, (k * suave(r, 0.4 * r, np.hypot(s.X - x, s.Y - y) + 0.12 * ruido(s.X, s.Y, 0.3, 3, 2))).astype(np.float32))


def _muelle(P, x, y0, y1, ancho, zt):
    """Un muelle desde la tierra: sus tablas (una caja: x0, x1, y0, y1 y a qué altura) y sus pilotes, que el agua rodea."""
    X0, X1 = x - ancho / 2, x + ancho / 2; P.muelle = dict(caja=(X0, X1, y0, y1, zt), pilotes=[(a, float(b)) for b in np.arange(y0 + 0.35, y1, 2.3) for a in (X0 + 0.10, X1 - 0.10)]); P.tapa_alta = lambda x, y: np.where((x > X0) & (x < X1) & (y > y0) & (y < y1), zt, -99.0)


def _con_pilotes(P, paso):
    """El fondo, con los pilotes del muelle asomando: son paredes para el agua."""
    if not P.muelle: return P.suelo
    def f(X, Y):
        z = P.suelo(X, Y)
        for x, y in P.muelle["pilotes"]: z = np.where(np.hypot(X - x, Y - y) < max(0.14, 0.62 * paso), P.muelle["caja"][4] + 1.5, z)
        return z
    return f


COLOR_BARCA = ("#3f6f8f", "#a4473a", "#4f7a52", "#d8b45a")


def _barcas(P, sitios):
    """Las que pida `barcas`: cuántas, o una a una. Cada una queda con su sitio, su rumbo (en grados desde +x) y a qué va."""
    q = P.D.get("barcas"); q = [{} for _ in range(int(q))] if isinstance(q, (int, float)) and not isinstance(q, bool) else [{}] if q is True else [q] if isinstance(q, dict) else list(q or [])
    for i, b in enumerate(q): b = {"nombre": b} if isinstance(b, str) else dict(b); x, y, r = sitios[i % len(sitios)]; x, y = b.get("posicion") or (x + 5.5 * (i // len(sitios)), y); P.barcas.append(dict(nombre=str(b.get("nombre") or ("Barca" if len(q) == 1 else f"Barca {i + 1}")), eslora=float(b.get("eslora", 4.2)), manga=float(b.get("manga", 1.55)), color=b.get("color") or COLOR_BARCA[i % 4], p=(float(x), float(y)), rumbo0=float(b.get("rumbo", r)), va=float(b.get("velocidad", 0.0))))


def prepara_mar(D, semilla=3, libre=(), calidad="normal", alto=1.7, base=None):
    """La orilla, las rocas o mar abierto. El mar queda al fondo (+y) y la tierra, del lado de la cámara; la gente, en el origen: en la orilla, donde llega la ola de vez en cuando."""
    P = Paraje(D, semilla); sit, ola = D["situacion"], float(D["ola"]); mar_ = float(M.MAREAS.get(_llano(D["marea"]), 0.0) if isinstance(D["marea"], str) else D["marea"] or 0.0); T = float(D["periodo"]) if D.get("periodo") else float(np.sqrt(2 * np.pi * float(D["separacion"]) / G)) if D.get("separacion") else None; O = P.O = M.Oleaje(ola, 270 + float(D["direccion"]), T, semilla, viento=D["viento"]); k = CALIDAD.get(calidad, 1.0); f = np.radians(270 + float(D["direccion"])); P.viento = (0.16 * O.viento * np.cos(f), 0.16 * O.viento * np.sin(f)); P.corriente = (0.0, 0.0); P.nivel = lambda l: 0.0
    if sit == "abierto": P.suelo = lambda X, Y: np.full(np.shape(X), -40.0); P.dominio = (-14, 14, -14, 14); P.orilla = None; P.nv = 0.0; O.nivel = 0.0; P.C = Altamar(O, 14, 0.20 * k); P.media = P.C.h.copy(); _barcas(P, [(0.0, 0.0, 205.0), (7.5, 5.0, 190.0), (-8.0, 7.0, 215.0)]); return P
    if sit == "orilla":
        cae = float(D.get("cae") or 0.075); sube = 0.55 * np.sqrt(ola * 1.56 * O.T ** 2) * cae / 0.075 * 0.10; lejos = float(np.clip((1.9 * ola + 0.45) / cae, 9.0, 30.0)); corre = sube / cae; P.y0 = y0 = float(np.clip(0.55 + 0.25 * corre, 0.8, 4.0)); base = M.rampa(cae, float(D["barra"]) if "barra" in D else 0.10 + 0.06 * min(1, ola), semilla); P.cero = lambda: float(base(np.array(0.0), np.array(-P.y0)))
        if D.get("ancho"): recta = base; base = lambda X, Y: recta(X, Y + 0.55 * (ruido(X, 0 * X, 5.0, semilla + 9, 3) - float(ruido(np.array(0.0), np.array(0.0), 5.0, semilla + 9, 3)))); P.otra = Enfrente(P, float(D["ancho"]), semilla)      # la orilla de un lago no es recta
        def suelo(X, Y):
            z = base(P.dobla(X), np.asarray(Y, float) - P.y0) - P.cero()
            if P.otra is None: return z
            m = np.maximum(suave(22, 42, np.abs(X)), suave(P.y0 + 12, P.y0 + 28, Y)); return z + m * (np.maximum(z, P.nv + P.otra.alto(X, Y)) - z)
        P.espejos = 1; P.suelo = suelo; z0 = -P.cero(); P.nv = z0; ancho = float(np.clip(0.85 * (lejos + 5), 9.0, 18.0)); P.dominio = (-ancho / 2, ancho / 2, -5.0 - 1.4 * corre, y0 + lejos); paso = float(np.clip(lejos / 170, 0.06, 0.16)) * k; roza = 0.020; honda = cae * lejos + 0.1
        if D.get("muelle"): _muelle(P, 0.33 * ancho, -1.8, y0 + min(0.7 * lejos, 9.0), 1.9, max(0.40, z0 + 0.60 * ola + 0.45))
        _barcas(P, [(-0.28 * ancho, y0 + max(3.2, 5.5 * ola + 2.2), 80.0), (0.10 * ancho, y0 + 0.62 * lejos, 100.0)])
    else:
        tam = float(D.get("tamano_rocas") or np.clip(0.75 + 0.26 * ola, 0.7, 1.7)); P.une = 3.5 * tam; honda = 3.1 * tam; mu = D.get("muelle"); base = M.rocas(tam, semilla, honda, (6.5 * tam, 3.4) if mu else None); y0 = 4.5 * tam; P.nv = z0 = -1.9 * tam; P.suelo = lambda X, Y, fino=True: base(X, np.asarray(Y, float) - y0, fino) + z0; P.dominio = (-12.5 * tam, 12.5 * tam, -8.5 * tam, y0 + 13.0 * tam); paso = 0.155 * tam * k; roza = 0.035; P.tam = tam; P.y0 = y0
        if mu: _muelle(P, 6.5 * tam, -3.2 * tam, y0 + 4.5 * tam, 2.3, max(z0 + 0.55 * ola + 0.35, -0.25))
        _barcas(P, [(6.5 * tam - 2.6, y0 + 2.6 * tam, 88.0), (6.5 * tam + 2.8, y0 + 3.4 * tam, 92.0)])
    O.nivel = P.nv; P.hondo = honda; P.orilla = None if P.otra is None else lambda X, Y: suave(0.05, 0.22, P.suelo(X, Y) - P.nv); gordo = 2.0; C = P.C = A.Cuenca(*P.dominio, gordo * paso, _con_pilotes(P, gordo * paso), roza=roza); C.llena(P.nv); C.pon_mar("y1", P.nv, O.entrada(C.x, np.full_like(C.x, C.y[-1]), honda)); med = np.zeros_like(C.h); n = 0; pre = float(np.clip(7.0 * O.T + 6, 18, 50)) if sit == "orilla" else float(np.clip(1.6 * O.T + 6, 9, 20)); cada = 2; llega = []      # con cuadros gordos, que van ocho veces más deprisa; y luego unos segundos con los de verdad
    for f in range(int(pre * FPS / cada)):
        C.corre(cada / FPS); C.hace_espuma(cada / FPS, 1.0, 4.0, 7.0)
        if f > pre * FPS / cada * 0.35: med += C.h; n += 1; sit == "orilla" and llega.append(float(C.y[(C.h > 0.012).mean(1) > 0.25].min(initial=C.y[-1])))
    P.media = (med / max(1, n)).astype(np.float32)
    def afina():
        G_ = P.C; f = _afina(G_, A.Cuenca(*P.dominio, paso, _con_pilotes(P, paso), roza=roza)); f.pon_mar("y1", P.nv, O.entrada(f.x, np.full_like(f.x, f.y[-1]), honda)); P.media = A.lee_en(P.media, *np.meshgrid((f.x - G_.x[0]) / G_.paso, (f.y - G_.y[0]) / G_.paso)).astype(np.float32) * (f.b < P.nv + 0.6 * ola + 0.3); P.C = f
        for _ in range(int(2.5 * FPS / cada)): f.corre(cada / FPS); f.hace_espuma(cada / FPS, 1.0, 4.0, 7.0)
        P.t0 = f.t
    if sit == "orilla":                                       # el agua llega justo delante de la gente; o, si se pide, hasta donde le cubra lo que se diga
        pide = float(D.get("hasta_m") or 0.0); fila = np.median(P.media, 1); y = float(np.interp(pide, fila[C.y < P.y0 + 6 / cae], C.y[C.y < P.y0 + 6 / cae])) if pide > 0.03 else float(np.percentile(picos_abajo(llega, cada), 35)) - (0.10 if P.otra is None else 0.70); _corre_la_orilla(P, -y)      # en un lago no hay ola que los alcance: se quedan a un paso del agua
    afina(); return P


def _suelo_de(P, base):
    """El suelo que ya tiene la escena, para echarle agua encima. `base(x, y)`: su altura, de punto en punto."""
    f = np.vectorize(base, otypes=[float]) if base else (lambda X, Y: 0.0 * np.asarray(X, float)); P.suelo = lambda X, Y: f(np.asarray(X, float), np.asarray(Y, float)); P.suyo = False; P.orilla = None; return P


def prepara_sube(D, semilla=3, libre=(), calidad="normal", alto=1.7, base=None):
    """El agua que entra por un lado y va subiendo hasta la altura pedida, en los segundos pedidos. `hacia`: a dónde va; «camara», del fondo a la cámara, como baja por una calle. `ya`: qué parte ha subido cuando empieza el plano (de 0 a 1), si hay quien va andando por ella."""
    P = _suelo_de(Paraje(D, semilla), base); pr, T = float(D["profundidad"]), max(1.0, float(D["segundos"])); P.dominio = (-7.5, 7.5, -5.5, 7.0); paso = 0.11 * CALIDAD.get(calidad, 1.0); C = P.C = A.Cuenca(*P.dominio, paso, lambda X, Y: P.suelo(X, Y) - 0.010 * (0.5 + 0.5 * ruido(X, Y, 1.4, semilla, 3)), roza=0.024); lado = {"i": "x1", "d": "x0", "f": "y0", "c": "y1"}.get(_llano(D.get("hacia") or "derecha")[:1], "x0"); L = 15.0 if lado[0] == "x" else 12.5; q = 1.05 * pr * L / T; bajo = {"x0": C.b[:, 0], "x1": C.b[:, -1], "y0": C.b[0], "y1": C.b[-1]}[lado] < float(np.quantile(C.b, 0.05)) + pr      # por encima de una acera que no llega a cubrir, no entra
    C.pon_entrada(lado, lambda t: bajo * np.float32(q * float(suave(1.3, 2.3, t) * suave(T + 3.5, T + 2.5, t)))); s = -1 if lado[1] == "1" else 1; P.corriente = (s * 0.4, 0.0) if lado[0] == "x" else (0.0, s * 0.4); P.nivel = lambda l: pr; ya = float(np.clip(float(D.get("ya") or 0), 0, 1)); P.media = np.clip((0.5 + 0.5 * ya) * pr - (C.b - float(np.quantile(C.b, 0.05))), 0, None).astype(np.float32); ya and _asienta(P, max(0.0, ya * T + 1.8 - 2.5)); return P


def prepara_mana(D, semilla=3, libre=(), calidad="normal", alto=1.7, base=None):
    """Un tubo que revienta o un surtidor: el agua sale con su fuerza, vuela, cae donde le toca y corre por el suelo."""
    P = _suelo_de(Paraje(D, semilla), base); cx, cy = (float(v) for v in (D.get("centro") or (-1.5, 1.3))); a = {"i": 180.0, "d": 0.0, "f": -90.0, "c": -90.0}.get(_llano(D.get("hacia") or "")[:1], -18.0) if not isinstance(D.get("hacia"), (int, float)) else float(D["hacia"]); g, e = np.radians(a), np.radians(float(D.get("sube") or 0.0)); v = float(D["velocidad"]); r = 0.5 * float(D["ancho"]) * 0.7; z0 = float(P.suelo(cx, cy)); p = np.array([cx, cy, z0 + float(D.get("alto") or 0.5)]); V = v * np.array([np.cos(e) * np.cos(g), np.cos(e) * np.sin(g), np.sin(e)]); T = (V[2] + np.sqrt(V[2] ** 2 + 2 * G * (p[2] - z0))) / G; L = p + V * T; P.boca = dict(p=p, v=V, r=r, vuelo=float(T), cae=L[:2])
    m = 2.6; P.dominio = (min(cx, L[0]) - m, max(cx, L[0]) + m, min(cy, L[1]) - m, max(cy, L[1]) + m); C = P.C = A.Cuenca(*P.dominio, 0.05 * CALIDAD.get(calidad, 1.0), lambda X, Y: P.suelo(X, Y) - 0.014 * (0.5 + 0.5 * ruido(X, Y, 1.1, semilla, 3)), roza=0.02, bordes={k: "sale" for k in ("x0", "x1", "y0", "y1")}); q = float(D["caudal"]) / 1000 if D.get("caudal") else v * np.pi * r * r; w = np.exp(-0.5 * ((C.X - L[0]) ** 2 + (C.Y - L[1]) ** 2) / (1.8 * r + 0.05) ** 2); C.mana = [{"q": q, "donde": (w / w.sum()).astype(np.float32)}]; P.corriente = tuple(0.15 * V[:2]); _asienta(P, float(D.get("segundos") or 6.0)); P.media = C.h.copy(); P.nivel = lambda l: z0; fu = float(np.linalg.norm(V + [0, 0, -G * T]))
    def chorrea(t, az):
        n, k = 9, 15; a = az.uniform(0, 2 * np.pi, k); s = fu * az.uniform(0.10, 0.34, k); de = A.gotas(n, p + az.normal(0, 0.35 * r, (n, 3)), V * az.uniform(0.93, 1.05, (n, 1)) + az.normal(0, 0.045 * v, (n, 3)), t + az.uniform(0, 1 / FPS, n), 0.0045, az, frena=2.0); h = float(C.h[int(round((L[1] - C.y[0]) / C.paso)), int(round((L[0] - C.x[0]) / C.paso))]); return A.junta([de, A.gotas(k, np.stack([L[0] + 1.3 * r * np.cos(a), L[1] + 1.3 * r * np.sin(a), np.full(k, z0 + h)], 1), np.stack([s * np.cos(a) + 0.18 * V[0], s * np.sin(a) + 0.18 * V[1], fu * az.uniform(0.12, 0.42, k)], 1), t + az.uniform(0, 1 / FPS, k), 0.0036, az)])
    P.chorrea = chorrea; return P


def _corre_la_orilla(P, dy):
    """Mueve la playa entera (la arena, el agua y las olas) `dy` metros, y a la altura que toque para que el origen siga a ras de suelo."""
    C, O = P.C, P.O; a = P.cero(); P.y0 += dy; dz = a - P.cero(); O.f = O.f - O.K[:, 1] * dy; _, ola = C.mar["y1"]; C.y = C.y + np.float32(dy); C.Y = C.Y + np.float32(dy); P.dominio = (*P.dominio[:2], P.dominio[2] + dy, P.dominio[3] + dy); h, F, m = C.h, C.F, C.moja; C.pon_fondo(C.b + np.float32(dz)); P.nv += dz; O.nivel = P.nv; C.pon_mar("y1", P.nv, ola)
    if P.muelle: X0, X1, Y0, Y1, zt = P.muelle["caja"]; _muelle(P, (X0 + X1) / 2, Y0 + dy, Y1 + dy, X1 - X0, zt + dz)
    for b in P.barcas: b["p"] = (b["p"][0], b["p"][1] + dy)


HACE = {"corre": prepara_cauce, "quieta": prepara_quieta, "sube": prepara_sube, "mana": prepara_mana, "mar": prepara_mar}


def prepara(D, semilla=3, libre=(), calidad=None, alto=1.7, base=None):
    """El sitio de ese agua, con ella ya corriendo. `alto`: lo que mide quien se va a meter, para «el agua por la rodilla». `base(x, y)`: la altura del suelo de la escena, para lo que no trae el suyo (un charco, una inundación, un tubo)."""
    if D.get("hasta"):
        from trabajos import HASTA
        q = _llano(D["hasta"]).replace("_", " "); h = next((v for k, v in HASTA.items() if q == k or q.rstrip("s") == k.rstrip("s")), None) if not isinstance(D["hasta"], (int, float)) else None; D["profundidad"] = h * alto if h else float(D["hasta"]) if isinstance(D["hasta"], (int, float)) else D.get("profundidad"); D.get("clase") == "corre" and cuadra(D, {"profundidad", "velocidad"}); D["hasta_m"] = D["profundidad"]
    return HACE[D["clase"]](D, semilla, libre, calidad or D.get("calidad") or "normal", alto, base)


# ---- quien se mete
class Pierna:
    """Una pierna (o un brazo) que toca el agua: sus cuatro puntos de cada fotograma, de abajo arriba (planta, tobillo, rodilla, cadera), lo gorda que es en cada uno y a qué altura del cuerpo en reposo están:
    con eso se sabe hasta dónde se ha mojado la ropa."""
    def __init__(s, puntos, grueso, alto, quien="", cual=""): s.p = np.asarray(puntos, float); s.v = np.gradient(s.p, axis=0) * FPS if len(s.p) > 1 else np.zeros_like(s.p); s.r, s.alto, s.quien, s.cual = np.asarray(grueso, float), np.asarray(alto, float), quien, cual; m = min(10, len(s.p)); s.va = s.v[:m, -1].mean(0)

    def en(s, f):
        """Dónde está y a qué velocidad va, en ese fotograma (de 0 en adelante, con decimales). Antes del primero, venía andando igual."""
        if f <= 0 or len(s.p) < 2: return s.p[0] + s.va * min(0, f) / FPS, s.v[0] if f >= 0 else np.broadcast_to(s.va, s.v[0].shape)
        f = min(f, len(s.p) - 1.001); i = int(f); w = f - i; return s.p[i] * (1 - w) + s.p[i + 1] * w, s.v[i] * (1 - w) + s.v[i + 1] * w

    def corta(s, f, z):
        """Por dónde sale del agua, si la tiene a esa altura: (x, y, grueso, velocidad, a qué altura del cuerpo le llega); None si no la toca."""
        P, V = s.en(f)
        if P[0, 2] > z + 0.003: return None
        j = next((j for j in range(len(P) - 1) if P[j + 1, 2] >= z), len(P) - 2); u = float(np.clip((z - P[j, 2]) / max(1e-6, P[j + 1, 2] - P[j, 2]), 0, 1)); de = lambda q: q[j] * (1 - u) + q[j + 1] * u; x = de(P); return x[0], x[1], float(de(s.r)), de(V), float(de(s.alto))


def piernas_de(info, c, quien=""):
    """Las dos piernas de quien anda, de lo que ya calculó `movimiento.cuerpo_entero`."""
    r = []; h = np.radians(info["h"]); f = np.stack([np.sin(h), -np.cos(h), 0 * h], 1); a, b = c.muslo, c.espinilla
    for l in "LR":
        T, H = info["tobillos"][l][0], info["caderas"][l]; d = T - H; D = np.clip(np.linalg.norm(d, axis=1), 0.2, a + b - 1e-3); u = d / np.linalg.norm(d, axis=1)[:, None]; x = (a * a - b * b + D * D) / (2 * D); w = f - (f * u).sum(1)[:, None] * u; w /= np.maximum(1e-6, np.linalg.norm(w, axis=1))[:, None]; K = H + u * x[:, None] + w * np.sqrt(np.maximum(0, a * a - x * x))[:, None]
        r.append(Pierna(np.stack([T - [0, 0, c.tobillo[2]] + f * 0.045 * c.k, T, K, H], 1), np.array([0.046, 0.042, 0.058, 0.080]) * c.k, [0.0, c.tobillo[2], c.medio[2], c.cadera[2]], quien, l))
    return r


FLOTAN = {      # largo, ancho y alto en metros; cuánto pesa respecto al agua (menos de 1, flota; más, se hunde); de qué color
    "tronco": (1.30, 0.20, 0.20, 0.62, "#6b5138"), "tabla": (0.95, 0.20, 0.03, 0.55, "#a08258"), "hoja": (0.09, 0.05, 0.004, 0.30, "#a9762f"), "pelota": (0.22, 0.22, 0.22, 0.12, "#c9402f"), "botella": (0.24, 0.07, 0.07, 0.25, "#3f7f5c"), "barril": (0.85, 0.58, 0.58, 0.45, "#7a5632"), "caja": (0.42, 0.32, 0.26, 0.40, "#b0895a"), "cubo": (0.32, 0.32, 0.34, 0.35, "#5d6f86"), "salvavidas": (0.72, 0.72, 0.12, 0.10, "#e0662b"),
    "rama": (0.90, 0.34, 0.06, 0.50, "#6f573c"), "barco de papel": (0.24, 0.11, 0.11, 0.10, "#f1efe8"), "barquito de papel": (0.24, 0.11, 0.11, 0.10, "#f1efe8"), "sombrero": (0.36, 0.33, 0.13, 0.20, "#c9a86a"), "cesta": (0.42, 0.30, 0.22, 0.25, "#a8824f"), "flor": (0.08, 0.08, 0.02, 0.30, "#e6a2b8"),
    "piedra": (0.20, 0.16, 0.13, 2.60, "#7d7a72"), "ladrillo": (0.24, 0.115, 0.07, 1.90, "#a24d33"), "moneda": (0.026, 0.026, 0.002, 8.0, "#c9a227"), "llave": (0.08, 0.03, 0.004, 7.8, "#9aa0a3")}


class Suelta:
    """Algo que va con el agua: flota y se lo lleva la corriente, o se hunde hasta el fondo. `tam`: largo, ancho y alto; `pesa`: respecto al agua; `cae`: a qué segundo toca el agua (0, ya estaba)."""
    def __init__(s, nombre, x, y, giro=0.0, tam=(0.4, 0.3, 0.2), pesa=0.4, cae=0.0, desde=0.8): s.nombre, s.tam, s.pesa, s.cae, s.desde = nombre, tam, float(pesa), float(cae), float(desde); s.q = np.array([x, y, 0.0, np.radians(giro), 0.0, 0.0]); s.v = np.zeros(3); s.va = []; s.ya = s.cae <= 0; s.fondo = False; s.vz = 0.0

    def anda(s, C, f, dt):
        """Un fotograma más. Devuelve la fuerza con que ha caído al agua, si ha caído justo ahora."""
        i, j = (float(np.clip((s.q[e] - v[0]) / C.paso, 0, len(v) - 1.001)) for e, v in ((0, C.x), (1, C.y))); de = lambda Q: float(A.lee_en(Q, np.array(i), np.array(j))); h, b = de(C.h), de(C.b); z = b + h; L, W, H = s.tam; golpe = 0.0; t = f * dt; cala = H * min(1.0, s.pesa)
        if t < s.cae: u = s.cae - t; s.q[2] = z + H / 2 - cala + s.desde if u > np.sqrt(2 * s.desde / G) else z + H / 2 - cala + 0.5 * G * u * u; s.va.append(s.q.copy()); return 0.0
        if not s.ya: s.ya = True; golpe = float(np.sqrt(2 * G * s.desde)); s.vz = -0.45 * golpe
        uc, vc = C.corriente(); u, v = de(uc), de(vc); e = max(0.10, 0.25 * L); du, dv = (float(A.lee_en(vc, np.array(np.clip(i + e / C.paso, 0, len(C.x) - 1.01)), np.array(j))) - v, float(A.lee_en(uc, np.array(i), np.array(np.clip(j + e / C.paso, 0, len(C.y) - 1.01)))) - u)
        if s.pesa >= 1:                                        # se hunde a lo suyo: cuanto más pesada y grande, más deprisa
            vt = float(np.clip(np.sqrt(1.6 * G * H * (s.pesa - 1)), 0.15, 1.6)); s.vz += (-vt - s.vz) * min(1, dt / 0.12); k = 0.0 if s.fondo else 0.5; s.q[2] += s.vz * dt if not s.fondo else 0.0
            if s.q[2] <= b + H / 2 or s.fondo: s.fondo = True; s.q[2] = b + H / 2; s.vz = 0.0
        else: k = 1.0 if h > cala + 0.01 else 0.0; pide = max(z + H / 2 - cala, b + H / 2); a = 60 * (pide - s.q[2]) - 7 * s.vz; s.q[2], s.vz = (s.q[2] + (s.vz + a * dt) * dt, s.vz + a * dt) if t > 0.0 else (pide, 0.0)
        if s.pesa < 1 and h < cala + 0.07:                     # llega a una piedra o a la orilla: no encalla, resbala hacia donde cubre y sigue con la corriente de al lado
            a_ = lambda Q, x, y: float(A.lee_en(Q, np.array(np.clip(i + x / C.paso, 0, len(C.x) - 1.01)), np.array(np.clip(j + y / C.paso, 0, len(C.y) - 1.01)))); g = max(0.12, 0.6 * L); V = [(np.cos(q), np.sin(q)) for q in np.arange(16) * np.pi / 8]; pesan = np.array([a_(C.h, g * x, g * y) + a_(C.h, 2 * g * x, 2 * g * y) for x, y in V]); va = np.array([x * a_(uc, 1.5 * g * x, 1.5 * g * y) + y * a_(vc, 1.5 * g * x, 1.5 * g * y) for x, y in V]); q = V[int(np.argmax(np.minimum(pesan, 4 * cala + 0.10) * (0.4 + np.clip(va, 0, 1)) ))]; f_ = float(np.clip((cala + 0.07 - h) / 0.07, 0, 1)); w_ = max(0.18, float(np.hypot(a_(uc, 1.5 * g * q[0], 1.5 * g * q[1]), a_(vc, 1.5 * g * q[0], 1.5 * g * q[1])))); u, v, k = u * k * (1 - f_) + f_ * w_ * q[0], v * k * (1 - f_) + f_ * w_ * q[1], 1.0
        s.v += (np.array([u * k, v * k, k * (du - dv) / e * 0.35]) - s.v) * min(1, dt / (0.10 if k == 0 else 0.35)); s.q[:2] = np.clip(s.q[:2] + s.v[:2] * dt, [C.x[0] - 6, C.y[0] - 6], [C.x[-1] + 6, C.y[-1] + 6]); s.q[3] += s.v[2] * dt; gx, gy = (float(np.degrees(np.arctan((de_(1) - de_(-1)) / (2 * e)))) for de_ in (lambda q: float(A.lee_en(C.b + C.h, np.array(np.clip(i + q * e / C.paso, 0, len(C.x) - 1.01)), np.array(j))), lambda q: float(A.lee_en(C.b + C.h, np.array(i), np.array(np.clip(j + q * e / C.paso, 0, len(C.y) - 1.01)))))); s.q[4:] += (np.clip([gx, gy], -20, 20) * (1.0 if s.pesa < 1 else 0.3) - s.q[4:]) * min(1, dt / 0.2); s.va.append(s.q.copy()); return golpe


def _navega(b, total, altura):
    """Por dónde va una barca y cómo se mueve con las olas, fotograma a fotograma."""
    t = np.arange(total) / FPS; r = np.full(total, b["rumbo0"]) + 3.0 * np.sin(2 * np.pi * t / 9.0); a = np.radians(b["rumbo0"]); b["x"], b["y"] = b["p"][0] + b["va"] * t * np.cos(a), b["p"][1] + b["va"] * t * np.sin(a); q = M.flota(altura, b["x"], b["y"], r, b["eslora"], b["manga"]); b.update(rumbo=r, z=q["z"], cabecea=q["cabecea"], balancea=q["balancea"])


def picos(E, desde, separa=1.2):
    """Los momentos en que algo llega a lo más: [(fotograma, cuánto)…], separados al menos esos segundos."""
    E = np.asarray(E, float); r = []; m = int(separa * FPS / 2)
    for i in range(len(E)):
        if E[i] >= desde and E[i] == E[max(0, i - m):i + m + 1].max() and (not r or i - r[-1][0] > m): r.append((i, float(E[i])))
    return r


def _foco(P):
    """Lo que se mira en una costa de rocas (su x): las que hay junto al muelle o, si no lo hay, las de en medio."""
    return 0.5 * float(sum(P.muelle["caja"][:2])) if P.muelle else 0.0


def _a_la_ola(P, cuando, previo):
    """En una costa de rocas, la ola que mejor revienta no puede llegar cuando le toque, o con el plano ya acabado. Se mira lo que va a venir en nueve olas grandes, con cuadros gordos y siempre los mismos (tarda un segundo), y el plano empieza justo para que esa llegue a los
    `cuando` segundos: el mar es el mismo, solo se elige desde qué momento se ve. Devuelve los segundos que se ha esperado."""
    C, O = P.C, P.O; d = 0.5 * P.tam; G_ = A.Cuenca(*P.dominio, d, _con_pilotes(P, d), roza=float(C.roza.flat[0])); G_.pon_mar("y1", P.nv, O.entrada(G_.x, np.full_like(G_.x, G_.y[-1]), P.hondo)); _afina(C, G_); era = {k: getattr(G_, k).copy() for k in ("h", "u", "v", "F", "moja")}; t0 = G_.t; w = np.exp(-((G_.X - _foco(P)) / (3.4 * P.tam)) ** 2); e = []
    for _ in range(int((previo + cuando + 9 * O.T) * FPS / 2)): G_.corre(2 / FPS); da, _, _, ll = M.choque(G_, 2 / FPS); e.append(float((np.clip(da - 1.2, 0, None) ** 2 * np.minimum(G_.h, 1.5) * ll * w).sum()))
    i = int((previo + cuando) * FPS / 2); k = int(np.argmax(np.convolve(e, np.ones(9), "same")[i:]))
    if not k: return 0.0
    [getattr(G_, a).__setitem__(Ellipsis, v) for a, v in era.items()]; G_.t = t0; [(G_.corre(2 / FPS), G_.hace_espuma(2 / FPS, 1.0, 4.0, 7.0)) for _ in range(k)]; _afina(G_, C); return 2.0 * k / FPS


def vive(P, total, piernas=(), sueltas=(), calidad="normal", previo=2.5):
    """El agua durante el plano, con quien se mete en ella. Deja en `P.A` lo grabado; en `P.gotas`, las que saltan y las que chorrean; en `P.lineas`, hasta dónde se ha mojado cada uno en cada fotograma, y en `P.sucesos`,
    lo que suena y cuándo. `piernas`: `Pierna`s; `sueltas`: `Suelta`s."""
    if P.D.get("situacion") == "rocas": _a_la_ola(P, 0.42 * total / FPS, previo)
    C, D, dt = P.C, P.D, 1 / FPS; az = np.random.default_rng(P.semilla + 21); Q, S, L = [], P.sucesos, {}; mar_ = P.clase == "mar"; ola = float(D.get("ola", 0.0)); dentro = {id(x): None for x in piernas}; T0 = C.t + previo; ulti = {}; E = {"choca": [], "rompe": [], "sube": []}; C._antes = None; FA = C.F.copy()
    def nivel(x, y):
        i, j = int(round((x - C.x[0]) / C.paso)), int(round((y - C.y[0]) / C.paso))
        if not (0 <= i < len(C.x) and 0 <= j < len(C.y)): return None, 0.0
        h = float(C.h[j, i]); return (float(C.b[j, i]) + h, h) if h > 0.006 else (None, 0.0)
    def cuerpos(t):
        r = []; f = (t - T0) * FPS
        for x in piernas:
            p, _ = x.en(f); z, h = nivel(p[1, 0], p[1, 1])
            if z is not None and (q := x.corta(f, z)): r.append((q[0], q[1], q[2], q[3][0], q[3][1], float(np.clip((z - p[0, 2]) / max(h, 0.02), 0, 1))))
        return r
    if piernas: C.cuerpos = cuerpos
    for b in P.barcas if D.get("situacion") == "abierto" else (): _navega(b, total, lambda x, y, t: P.O.altura(x, y, t + T0))
    honda = float(np.median(P.media[P.media > 0.03])) if (P.media > 0.03).any() else 0.2; R = A.Rizos(C, honda, P.corriente) if piernas or sueltas or P.clase in ("quieta", "mana") else None; uc = [None, None]
    def toca(f):
        """Lo que hace cada pierna en ese fotograma: entra, empuja, sale."""
        g, a = [], []; uc[:] = C.corriente() if piernas else (None, None); t = f * dt
        for x in piernas:
            p, v = x.en(f); z, h = nivel(p[1, 0], p[1, 1]); q = x.corta(f, z) if z is not None else None; antes = dentro[id(x)]; dentro[id(x)] = q; k = (x.quien, x.cual)
            if q:
                i, j = int(round((q[0] - C.x[0]) / C.paso)), int(round((q[1] - C.y[0]) / C.paso)); i, j = min(max(i, 0), len(C.x) - 1), min(max(j, 0), len(C.y) - 1); rel = q[3][:2] - [uc[0][j, i], uc[1][j, i]]; w = float(np.hypot(*rel)); a.append((q[0], q[1], q[2], min(0.06, 0.9 * w * w / (2 * G)))); L.setdefault(k, {})[f] = q[4]
                if not antes and f > -previo * FPS + 2: fu = float(np.clip(0.6 * abs(min(0, v[0, 2])) + 0.35 * np.hypot(*v[0, :2]), 0.25, 2.0)) * float(np.clip(h / 0.05, 0.35, 1)); g.append((q[0], q[1], 0.08, -(0.012 + 0.02 * fu) * min(1, h / 0.08))); Q.append(A.pisa(q[0], q[1], z, t, 0.55 + 0.75 * fu, v[0, :2] * 0.8, az, q[2] * 1.25, 70)); f >= 0 and S.append({"seg": round(t, 2), "que": "pisada en agua", "quien": x.quien, "fuerza": round(min(1.0, fu / 1.4), 2)})
                elif w > 0.95 and h > 0.05:                    # la que pasa por dentro levanta agua por delante
                    Q.append(A.pisa(q[0] + 0.7 * q[2] * rel[0] / w, q[1] + 0.7 * q[2] * rel[1] / w, z, t, 0.35 * w, rel, az, q[2] * 0.7, 12 * (w - 0.8)))
                    if f >= 0 and f - ulti.get(k, -99) > 14: ulti[k] = f; S.append({"seg": round(t, 2), "que": "pierna que empuja el agua", "quien": x.quien, "fuerza": round(min(1.0, w / 2.2), 2)})
            elif antes: i0 = max(0, f); en = lambda s_, x=x: x.en(s_ * FPS)[0][1] - [0, 0, 0.03]; ve = lambda s_, x=x: x.en(s_ * FPS)[1][1]; g.append((antes[0], antes[1], 0.06, 0.008)); Q.append(A.gotea(en, ve, i0 * dt, az, 22, 0.45)); Q.append(A.gotea(lambda s_, x=x: x.en(s_ * FPS)[0][1:3].mean(0), lambda s_, x=x: x.en(s_ * FPS)[1][1:3].mean(0), i0 * dt, az, 14, 2.4))
        for s_ in sueltas:
            if f >= 0 and (w := s_.anda(C, f, dt)): x, y = s_.q[:2]; z, h = nivel(x, y); r = 0.5 * float(np.hypot(*s_.tam[:2])) * 0.7; g.append((x, y, max(0.06, r), -0.5 * s_.tam[2])); Q.append(A.pisa(x, y, z if z is not None else 0.0, t, 0.5 * w, (0, 0), az, max(0.03, r), 90 * min(2.0, r / 0.1 + 0.3))); S.append({"seg": round(t, 2), "que": "algo cae al agua", "quien": s_.nombre, "fuerza": round(min(1.0, w * r), 2)})
            elif f >= 0 and s_.ya and s_.pesa < 1: a.append((s_.q[0], s_.q[1], max(0.05, 0.35 * s_.tam[1]), 0.004))
        if D.get("situacion") == "abierto": C.barcas = []
        for b in P.barcas if D.get("situacion") == "abierto" else ():      # el casco empuja el agua al pasar y al caer sobre la ola
            i = min(max(f, 0), total - 1); s0 = np.radians(b["rumbo"][i]); d = np.array([np.cos(s0), np.sin(s0)]); q = np.array([b["x"][i], b["y"][i]]) + d * b["va"] * min(0, f) * dt; cae_ = float(max(0.0, -np.gradient(b["cabecea"])[i] * FPS)) if total > 2 else 0.0; a += [(*(q + d * u * b["eslora"]), 0.26 * b["manga"], min(0.05, 0.006 + 0.5 * b["va"] ** 2 / (2 * G))) for u in (-0.32, -0.1, 0.12, 0.34)]; b["va"] > 0.5 and C.barcas.append((*(q - d * 0.52 * b["eslora"]), 0.34 * b["manga"], float(np.clip(0.25 + 0.3 * b["va"], 0, 0.9))))
            if cae_ > 9 and f - ulti.get(b["nombre"], -99) > 24:
                ulti[b["nombre"]] = f; pr_ = q + d * 0.46 * b["eslora"]; z = float(P.O.altura(np.array(pr_[0]), np.array(pr_[1]), C.t)); k_ = min(1.0, cae_ / 30); [Q.append(A.pisa(*(pr_ + np.array([-d[1], d[0]]) * l * 0.18 * b["manga"]), z, t, 1.0 + 1.4 * k_, np.array([-d[1], d[0]]) * l * 1.6 + d, az, 0.16, 110)) for l in (-1, 1)]; g.append((*pr_, 0.30, -0.05 * k_)); C.barcas.append((*pr_, 0.42, 0.8)); f >= 0 and S.append({"seg": round(t, 2), "que": "proa contra la ola", "quien": b["nombre"], "fuerza": round(k_, 2)})
        if P.clase == "mana": g += [(P.boca["cae"][0] + az.normal(0, 0.05), P.boca["cae"][1] + az.normal(0, 0.05), 0.05, az.normal(0, 0.012))]
        return g, a
    def pasa(f):
        nonlocal FA
        t = f * dt
        if mar_:
            fu = float(np.clip(ola / 3.4, 0.05, 1.0))
            if D["situacion"] == "rocas" or P.muelle: Q.append(M.salpicones(C, t, az, {"previa": 0.25, "primer_plano": 0.8}.get(calidad, 0.5), 0.7 + 0.5 * fu, 1.25 + 0.75 * fu, 0.012 + 0.033 * fu, fu)); da, *_ = M.choque_ya(C); E["choca"].append(float((np.clip(da - 0.8, 0, None) * np.minimum(C.h, 1.2)).sum()) * C.paso ** 2)
            E["rompe"].append(float(np.clip(C.F - FA, 0, None).sum()) * C.paso ** 2); E["sube"].append(float(C.h[C.b > P.nv].sum()) * C.paso ** 2)
        elif D.get("salto") and f % 2 == 0: Q.append(_rocia(P, t, az))
        elif P.clase == "mana": Q.append(P.chorrea(t, az))
        FA = C.F.copy()
    for f in range(-int(previo * FPS), 0): C.corre(dt); C.hace_espuma(dt, 1.0, 4.0 if mar_ else 2.6, 7.0 if mar_ else 5.0); g, a = toca(f); R is not None and R.anda(dt, g, a); pasa(f)
    for k in E: E[k].clear()
    C.t = T0; P.t0 = T0; cel = float((P.media > SECO).sum()) * 1.25; cada = int(np.clip(np.ceil(total * cel / 14e6), 1, 4)); P.A = A.graba(C, total, cada, R, toca, 1.0, 4.0 if mar_ else 2.6, 7.0 if mar_ else 5.0, pasa); C.cuerpos = None
    P.sueltas = list(sueltas); J = A.junta(Q); P.lineas = {}
    [_navega(b, total, P.superficie_en) for b in P.barcas if D.get("situacion") != "abierto"]
    if J:
        x0, y0, B = C.x[0], C.y[0], C.b; ta = P.tapa_alta; te = lambda x, y, t: np.maximum(np.where((x > C.x[0]) & (x < C.x[-1]) & (y > C.y[0]) & (y < C.y[-1]), np.maximum(A.lee_en(B, (x - x0) / C.paso, (y - y0) / C.paso), A.altura(P.A, x, y, np.clip(t * FPS, 0, total - 1))), P.suelo(x, y)), ta(x, y) if ta else -99); A.cae(J, te, P.viento, 2.6 if not mar_ else 4.0); vale = J["t1"] > 0; P.gotas = {k: v[vale] for k, v in J.items()}
        _moja_de_gotas(P, total)
    if P.llueve: P.A["lento"][..., 5] = np.maximum(P.A["lento"][..., 5], mojado_de(P))
    for k, x in L.items():                                     # la ropa no se seca en un plano, y el agua sube un poco por ella: unos dedos, en unos segundos
        a = np.zeros(total); a[[max(0, f) for f in x]] = 0; [a.__setitem__(max(0, f), max(a[max(0, f)], v)) for f, v in x.items() if f < total]; a = np.maximum.accumulate(a); s_ = np.where(a > 0)[0]; de = s_[0] if len(s_) else total; a = a + (a > 0) * (0.012 + 0.045 * (1 - np.exp(-np.maximum(0, np.arange(total) - de) / FPS / 5.0))); P.lineas.setdefault(k[0], {})[k[1]] = a
    if mar_:
        for n, que, un in (("rompe", "ola que rompe", 1.2), ("choca", "ola que choca contra la roca", 1.0)) if P.otra is None else ():
            e = np.asarray(E[n]); mx = e.max(initial=0.0); [S.append({"seg": round(i / FPS, 2), "que": que, "fuerza": round(float(np.clip(v / mx * (0.35 + 0.65 * min(1, ola / 2.5)), 0, 1)), 2)}) for i, v in (picos(np.convolve(e, np.ones(5) / 5, "same"), 0.35 * mx, un) if mx > 0 else ())]
        D["situacion"] == "orilla" and P.otra is None and [S.append({"seg": round(i / FPS, 2), "que": "agua que se retira de la arena", "fuerza": round(float(min(1.0, 0.3 + 0.3 * ola)), 2)}) for i, _ in picos(E["sube"], 0.5 * max(E["sube"], default=0), 1.5)]
    S.append({"seg": 0.0, "hasta": round(total / FPS, 2), "que": {"corre": "agua que corre", "quieta": "agua quieta", "sube": "agua que sube", "mana": "chorro de agua", "mar": "mar de fondo" if P.otra is None else "agua que lame la orilla"}[P.clase], "fuerza": round(float(np.clip(ola / 3.0 if mar_ else D.get("velocidad", 0) / 2.0, 0.08, 1.0)), 2)}); S.sort(key=lambda q: q["seg"]); return P


def comprueba(P):
    """Lo que se puede medir del agua ya grabada: {"medidas", "fallos"}. Que no asoma donde nunca ha llegado, que no da saltos, que no crece ni mengua sola, que corre hacia donde baja y que ninguna gota se queda en el aire."""
    Q, D = P.A, P.D; al, b, li = Q["alto"], Q["fondo"], Q["litros"]; m, f = {}, []; seco, ca = ~Q["alguna"], Q["cada"]; X, Y = np.meshgrid(Q["x"], Q["y"]); ola = float(D.get("ola", 0.0)); n = len(li)
    if not np.isfinite(al).all(): return {"medidas": {}, "fallos": ["el agua se ha disparado: hay alturas que no son números"]}
    if P.clase != "mar" or D["situacion"] != "abierto":
        dentro = seco & ~(suave(0, 1, np.pad((~seco).astype(float), 1)[:-2, 1:-1] + np.pad((~seco).astype(float), 1)[2:, 1:-1] + np.pad((~seco).astype(float), 1)[1:-1, :-2] + np.pad((~seco).astype(float), 1)[1:-1, 2:]) > 0); asoma = float((al[:, dentro] - np.maximum(b, P.suelo(X, Y))[dentro]).max()) if dentro.any() else -1.0; m["asoma_mm"] = round(1000 * max(0.0, asoma), 1)      # donde está seco, y sus vecinos también
        if asoma > 0.004: f.append(f"el agua asoma {1000 * asoma:.0f} mm por encima del suelo donde nunca ha llegado")
    if len(al) > 1:
        def cerca(q, que):                                     # lo más alto, o lo más bajo, que hay a dos cuadros: hasta ahí llega una ola en un fotograma
            for _ in range(2): z = np.pad(q, ((0, 0), (1, 1), (1, 1)), "edge"); q = que.reduce([z[:, 1:-1, 1:-1], z[:, :-2, 1:-1], z[:, 2:, 1:-1], z[:, 1:-1, :-2], z[:, 1:-1, 2:]])
            return q
        moj = al > b + 0.004; dos = moj[1:] & moj[:-1]; v = np.maximum(al[1:] - cerca(al[:-1], np.maximum), cerca(al[:-1], np.minimum) - al[1:]) / ca; v = float(np.percentile(v[dos], 99.95).clip(0)) if dos.any() else 0.0; m["salto_cm"] = round(100 * v, 1)
        if v > 0.03 + 0.06 * ola + (0.05 if D.get("salto") else 0.0): f.append(f"el agua salta {100 * v:.0f} cm de un fotograma a otro")
        v = 0.0
        for e in (1, 2):                                       # arriba, abajo, arriba, abajo, de cuadro en cuadro: no es una ola, es la cuenta, que se dispara
            d = np.moveaxis(np.diff(np.where(al > b + 0.05, al, np.nan), axis=e), e, 0); d, e_, g = d[:-2], d[1:-1], d[2:]; q = np.where((d * e_ < 0) & (e_ * g < 0), np.minimum(np.minimum(np.abs(d), np.abs(e_)), np.abs(g)), 0); v = max(v, float(np.percentile(q, 99.95)))
        m["dientes_cm"] = round(100 * v, 1)
        if v > 0.015 + 0.03 * ola + 0.02 * min(2.5, float(D.get("salto") or 0)): f.append(f"el agua hace dientes de {100 * v:.0f} cm, de cuadro en cuadro")
        v, moj = 0.0, al > b + 0.03
        for e in (0, 1): z, w, B = np.moveaxis(al, e + 1, 0), np.moveaxis(moj, e + 1, 0), np.moveaxis(b, e, 0); q = (np.abs(z[2:] - 2 * z[1:-1] + z[:-2]) - 2 * (np.abs(B[2:] - B[1:-1]) + np.abs(B[1:-1] - B[:-2]))[:, None]) * (w[2:] & w[1:-1] & w[:-2]); v = max(v, float(np.partition(np.moveaxis(q, 1, 0).reshape(len(al), -1), -5, axis=1)[:, -5].max()) / Q["paso"])      # lo que se quiebra la lámina sin que se quiebre el fondo, en partes del cuadro, donde más: que en un mismo fotograma le pase a cinco
        m["picos_pc"] = round(100 * v)
        if v > 0.8 and D.get("situacion") != "rocas": f.append(f"el agua se quiebra de un cuadro a otro ({100 * v:.0f} % de lo que mide el cuadro): sale en picos, como cristal roto")
    if li[0] > 1 and P.clase in ("corre", "quieta"):
        v = float(np.abs(li / li[0] - 1).max()); m["crece_pc"] = round(100 * v, 1)
        if v > (0.15 if P.clase == "corre" else 0.04): f.append(f"hay un {100 * v:.0f} % más o menos de agua que al empezar, y no entra ni sale")
    if P.clase == "sube" and n > 60:
        baja = float((np.maximum.accumulate(li) - li).max() / max(1.0, li.max())); m["llega_cm"] = round(100 * float(li[-1]) / 1000 / max(1e-6, X[Q["alguna"]].size * Q["paso"] ** 2), 1)
        if baja > 0.05: f.append(f"el agua tiene que subir, y ha bajado un {100 * baja:.0f} %")
    if P.clase == "corre" and P.traza is not None:
        p = P.traza.P; en = (p[:, 0] > Q["x"][2]) & (p[:, 0] < Q["x"][-3]) & (p[:, 1] > Q["y"][2]) & (p[:, 1] < Q["y"][-3]); p = p[en]; z = altura(P, p); d = np.gradient(p, axis=0); u, w = P.C.corriente(); lado = np.sign(float(np.dot(P.corriente, d.mean(0))) or 1.0); d = d / np.maximum(1e-9, np.linalg.norm(d, axis=1))[:, None]
        # lo que pasa de orilla a orilla en cada sitio: detrás de una piedra, o al pie de un salto, un poco de agua da la vuelta
        t = np.arange(-0.62, 0.63, 0.04)[None] * float(D["ancho"]); x, y = p[:, :1] - d[:, 1:] * t, p[:, 1:] + d[:, :1] * t; i, j = ((q - o) / Q["paso"] for q, o in ((x, Q["x"][0]), (y, Q["y"][0]))); en = (i >= 0) & (i <= len(Q["x"]) - 1) & (j >= 0) & (j <= len(Q["y"]) - 1); i, j = np.clip(i, 0, len(Q["x"]) - 1).round().astype(int), np.clip(j, 0, len(Q["y"]) - 1).round().astype(int)
        pasa = (np.maximum(0, al[-1] - b)[j, i] * (u[j, i] * d[:, :1] + w[j, i] * d[:, 1:]) * en).sum(1) * lado; va = float((pasa > 0).mean()); cae = float((z[0] - z[-1]) * lado); m["cae_cm"], m["hacia_abajo_pc"] = round(100 * cae, 1), round(100 * va)
        if cae < -0.02: f.append(f"el agua sube {-100 * cae:.0f} cm yendo cuesta arriba")
        if va < 0.8: f.append(f"en el {100 - 100 * va:.0f} % de su recorrido la corriente va al revés")
    if P.gotas:
        q = P.gotas; v = float((q["t1"] - q["t0"] > (4.0 if P.clase == "mar" else 2.6) - 1e-6).mean()); m["gotas"] = int(len(q["t0"])); m["en_el_aire_pc"] = round(100 * v, 1)
        if v > 0.02: f.append(f"un {100 * v:.0f} % de las gotas desaparece en el aire")
    return {"medidas": m, "fallos": f}


def altura(P, p):
    """La superficie a mitad del plano en esos puntos."""
    return np.asarray(A.altura(P.A, p[:, 0], p[:, 1], P.A["cuadros"] // 2), float)


def mojado_de(P):
    """Lo mojado que está todo lo que no toca el agua: seco; o, si llueve, empapado y con brillo a trozos."""
    return 0.5 + 0.30 * min(1.0, 1.3 * P.llueve) if P.llueve else 0.0


def _moja_de_gotas(P, total):
    """Donde cae una gota se queda mojado un rato: la roca por encima de la ola, y las tablas del muelle."""
    q = P.gotas; k, m = A.DESPACIO, A.MENUDO; C, L = P.C, P.A["lento"]; f = np.clip((q["t1"] * FPS / k).astype(int) + 1, 0, len(L) - 1); x, y = q["fin"][:, 0], q["fin"][:, 1]; ta = P.tapa_alta; en = ta(x, y) > -50 if ta else np.zeros(len(x), bool); ny, nx = L.shape[1:3]; i, j = np.round((x - C.x[0]) / (C.paso * m)).astype(int), np.round((y - C.y[0]) / (C.paso * m)).astype(int); va = ~en & (i >= 0) & (i < nx) & (j >= 0) & (j < ny) & (q["r"] > 0.0025); M_ = np.zeros(L.shape[:3], np.float32); np.add.at(M_, (f[va], j[va], i[va]), (q["r"][va] / 0.02) ** 1.5 * 0.5); w = np.zeros(L.shape[1:3], np.float32); b = 0.0
    for z in range(len(L)): w = np.where(w > 0.5, np.maximum(0.5, w - 0.5 * k / FPS / 7.0), w); w = np.minimum(1, w + M_[z]); L[z, ..., 5] = np.maximum(L[z, ..., 5], w)
    if P.muelle:                                               # y las tablas, en su propia cuadrícula
        X0, X1, Y0, Y1, zt = P.muelle["caja"]; d = 0.16; nx, ny = int((X1 - X0) / d) + 2, int((Y1 - Y0) / d) + 2; W = np.zeros((len(L), ny, nx), np.float32); i, j = np.round((x[en] - X0) / d).astype(int).clip(0, nx - 1), np.round((y[en] - Y0) / d).astype(int).clip(0, ny - 1); np.add.at(W, (f[en], j, i), (q["r"][en] / 0.02) ** 1.5 * 0.7); xs, ys = X0 + np.arange(nx) * d, Y0 + np.arange(ny) * d; XX, YY = np.meshgrid(xs, ys); ba = max(0.5 if P.D["ola"] > 1.5 else 0.0, mojado_de(P)); se = max(0.5, ba); w = np.full((ny, nx), ba, np.float32)
        for z in range(len(L)): pasa = A.altura(P.A, XX, YY, min(z * k, total - 1)) > zt; w = np.where(w > se, np.maximum(se, w - 0.5 * k / FPS / 7.0), w); w = np.where(pasa, 1, np.minimum(1, w + W[z])); W[z] = w
        P.muelle["mojado"] = dict(x=xs, y=ys, paso=d, w=W)


def _rocia(P, t, az):
    """Al pie de una cascada: gotas menudas que saltan de donde cae el agua."""
    C = P.C; q = C.F * suave(0.8, 2.2, np.hypot(*C.corriente())) * (C.h > 0.03); j, i = np.nonzero(q > 0.25)
    if not len(j): return None
    n = int(min(90, 0.22 * len(j))); e = az.integers(0, len(j), n); j, i = j[e], i[e]; u, v = C.corriente(); w = np.hypot(u[j, i], v[j, i]); a = az.uniform(0, 2 * np.pi, n); s = az.uniform(0.15, 0.55, n) * w; return A.gotas(n, np.stack([C.x[i], C.y[j], C.b[j, i] + C.h[j, i]], 1), np.stack([u[j, i] * 0.4 + s * np.cos(a), v[j, i] * 0.4 + s * np.sin(a), az.uniform(0.35, 1.0, n) * w * 0.7], 1), t, 0.0042, az, frena=0.5)


def trae_suelo(D): return D["clase"] in ("corre", "mar") or D["clase"] == "quieta" and bool(D.get("orilla"))      # los demás (un charco, una inundación, un tubo que revienta) van sobre el suelo de la escena


def ocupa(P):
    """El suelo donde no se puede dejar nada porque está el agua, en círculos (x, y, radio)."""
    if P.traza is not None: a, b, c, d = P.muelle["caja"][:4] if P.muelle else (0, 0, 0, 0); return [(float(x), float(y), float(P.D["ancho"]) / 2 + 0.35) for x, y in P.traza.P[::3]] + [(0.5 * (a + b), float(y), 0.5 * (b - a) + 0.35) for y in (np.arange(c - 2.5, d + 2.6, 0.8) if P.muelle else ())]      # y el puente, con sus dos entradas
    if P.clase == "mar": return [(x, P.y0 + 6.2, 6.0) for x in range(-18, 19, 4)] if P.D["situacion"] != "abierto" else [(0.0, 0.0, 40.0)]
    a = float(P.D["ancho"]) / 2; return [(*(float(v) for v in (P.D.get("centro") or (0.0, 0.0))), 1.2 * a)] if P.clase == "quieta" else []


def mundo(P):
    """Lo que tiene que saber de este sitio quien ande por él o coja cosas (manejo.mundo)."""
    import manejo as MJ
    m = MJ.mundo(P.alto, P.cubre, lambda x, y: P.corriente, None, P.nivel_en, P.seco); m.sitios = lambda n, p, hondo=None: P.sitio(n, p, hondo, m.tramo); return m


# ---- lo que flota, y desde dónde se mira
def calado(manga, dato=None): return float((dato or {}).get("calado") or 0.04 + 0.11 * manga)      # lo que se hunde un casco


def cabe_a_flote(P, x, y, cala):
    """Si algo que cala tanto flota ahí, también entre ola y ola."""
    ola = float(P.D.get("ola", 0.0))
    if P.clase == "mar": return float(P.nv - P.suelo(np.array(float(x)), np.array(float(y)))) >= cala + 0.15 + 0.55 * ola
    return P.clase == "sube" and P.dominio[0] < x < P.dominio[1] and P.dominio[2] < y < P.dominio[3] and P.D["profundidad"] > cala or P.clase in ("corre", "quieta") and float(P.honda(x, y)) > cala + 0.05


def atraca(P, cosas, avisos):
    """Echa al agua las cosas de la escena que flotan (un barco, una canoa…): dónde, hacia dónde miran y a qué van, si no lo dicen. Con fondo bastante, a la vista, a la distancia que pide su tamaño y sin pisarse. `cosas`: [dict(nombre, eslora, manga, calado, objeto,
    p, rumbo, va)…]. Quedan en `P.barcas`; devuelve las que no caben, que se quedan en tierra."""
    fuera = []; az = np.random.default_rng(P.semilla + 57); ya = [(*b["p"], 0.55 * b["eslora"]) for b in P.barcas]
    for i, b in enumerate(cosas):
        L, W = b["eslora"], b["manga"]; q = [tuple(b["p"][:2])] if b.get("p") else []; r = b.get("rumbo")
        if q: pass
        elif P.clase == "mar" and P.D["situacion"] == "abierto": q = [(k * (6 + 0.9 * L) * (1 if (i + k) % 2 else -1), 4.0 + 0.8 * L + 3 * k) for k in range(8)]
        elif P.clase == "mar": q = [((0.24, -0.21, 0.06, -0.38, 0.36, -0.08)[(i + v) % 6] * (y + 8), y) for v in range(60) for y in [P.y0 + 5.0 + 1.7 * L + 1.6 * v]]
        elif P.clase == "corre": T = P.traza; o = np.argsort(np.abs(T.l - T.l.mean() - 2.0)); q = [tuple(map(float, T.P[k])) for k in o[::3]]
        else: c = [float(v) for v in (P.D.get("centro") or (0.0, 1.5))]; q = [(c[0] + (0.9 * L + 0.4) * k * (1 if (i + k) % 2 else -1) * 0.6, c[1] + 0.5 * k) for k in range(7)]
        si = next(((x, y) for x, y in q if cabe_a_flote(P, x, y, b["calado"]) and all(np.hypot(x - u, y - v) > 0.55 * L + w for u, v, w in ya)), None)
        if si is None: avisos.append(f"«{b['nombre']}» mide {L:.1f} m y cala {b['calado']:.1f}: " + ("ahí no hay agua bastante" if b.get("p") else "no hay aquí agua para que flote") + "; se queda en tierra"); fuera.append(b); continue
        if r is None: r = (180.0 if si[0] > 0 else 0.0) + float(az.uniform(-16, 16)) if P.clase != "corre" else float(np.degrees(np.arctan2(*np.gradient(P.traza.P, axis=0)[int(np.hypot(*(P.traza.P - si).T).argmin())][::-1])))
        ya.append((*si, 0.55 * L)); P.barcas.append(dict(nombre=b["nombre"], eslora=L, manga=W, color=None, p=si, rumbo0=float(r), va=float(b.get("va") or 0.0), objeto=b["objeto"], calado=b["calado"]))
    return fuera


def sueltas_de(P, avisos):
    """Lo que pide `flota`: un nombre («tronco»), varios, o {"que", "posicion", "cae", "tamano", "pesa"}. Sin decir dónde, aguas arriba, para que pase por delante."""
    q = P.D.get("flota"); r = []; az = np.random.default_rng(P.semilla + 41); C = P.C
    for i, b in enumerate([] if not q else q if isinstance(q, list) else [q]):
        b = {"que": b} if isinstance(b, str) else dict(b); n = next((k for k in FLOTAN if f" {k}" in " " + _llano(b.get("que") or "")), None)
        if not n: avisos.append(f"flota: no conozco «{b.get('que')}»; hay: {', '.join(FLOTAN)}. Va una caja"); n = "caja"
        L, W, H, pesa, _ = FLOTAN[n]; tam = tuple(b.get("tamano") or (L, W, H)); ya = sum(x.nombre.split(" ")[0] == n for x in r); cae = float(b.get("cae") or 0.0)
        if b.get("posicion"): x, y = b["posicion"][:2]
        elif P.traza is not None: T = P.traza; j = int(np.argmin(np.hypot(*(T.P - (T.P[len(T.P) // 2] - np.array(P.corriente) / max(0.05, np.hypot(*P.corriente)) * (0.4 if cae else 1.5 + 0.9 * i))).T))); x, y = T.P[j] + az.normal(0, 0.08 * P.D["ancho"], 2)
        else: vale = np.argwhere(P.media > max(0.05, 0.5 * float(P.media.max()))); f = vale[np.argsort(np.hypot(C.x[vale[:, 1]] - (0.9 * (i - 0.5)), C.y[vale[:, 0]] - 0.4 * i))[min(3, len(vale) - 1)]]; x, y = C.x[f[1]], C.y[f[0]]
        r.append(Suelta(n if not ya else f"{n} {ya + 1}", float(x), float(y), float(b.get("rotacion_z", az.uniform(0, 180))), tam, float(b.get("pesa") or pesa), cae))
    return r


def _golpe(P, T):
    """La ola que mejor revienta junto a lo que se mira: a qué segundo, y dónde están sus gotas medio segundo después. Nada, si no hay ninguna que valga la pena."""
    q = P.gotas
    if not q: return None
    m = (q["v"][:, 2] > 3.0) & (np.abs(q["p"][:, 0] - _foco(P)) < 5.5 * P.tam) & (q["t0"] > 0.12 * T) & (q["t0"] < 0.85 * T)
    if m.sum() < 60: return None
    w = np.exp(-((q["p"][:, 0] - _foco(P)) / (3.4 * P.tam)) ** 2); h, _ = np.histogram(q["t0"][m], np.arange(0, T + 0.1, 0.1), weights=(q["v"][:, 2] * w)[m]); t = 0.1 * (int(np.argmax(np.convolve(h, np.ones(5), "same"))) + 0.5); s = m & (np.abs(q["t0"] - t) < 0.5) & (w > 0.25); g = {k: v[s] for k, v in q.items()}; p = A.donde(g, np.maximum(0.0, t + 0.5 - g["t0"]), P.viento); vivas = g["t1"] > t + 0.5; return (t, p[vivas]) if vivas.sum() > 30 else (t, p)


def _mirador(P, a, H, focal, asp, salta=None, evita=()):
    """El mejor lado para mirar una costa: (grados, cuánto sube la cámara). Se prueba alrededor, y de cada sitio se mira lo que saldría en el cuadro: que se vea lo que salta y el muelle, que ninguna roca lo tape ni llene la mitad del cuadro, y que detrás estén el mar y
    un trozo de cielo, que es contra lo que se lee la espuma. `salta`: por dónde van las gotas. `evita`: los lados ya usados: el corte tiene que notarse."""
    C, D = P.C, P.D; ola = float(D["ola"]); d = 0.5; xs, ys = np.arange(C.x[0], C.x[-1], d), np.arange(C.y[0], C.y[-1], d); Z = np.maximum(P.suelo(*np.meshgrid(xs, ys)), P.nv + 0.25 * ola); mu = P.muelle and P.muelle["caja"]; az = np.random.default_rng(P.semilla + 5)
    def alto(x, y): z = A.lee_en(Z, (x - xs[0]) / d, (y - ys[0]) / d); return np.maximum(z, np.where((x > mu[0]) & (x < mu[1]) & (y > mu[2]) & (y < mu[3]), mu[4], -99)) if mu else z
    s = salta[az.choice(len(salta), min(90, len(salta)), False)] if salta is not None and len(salta) else None; ta = np.stack([np.full(10, 0.5 * (mu[0] + mu[1])), np.linspace(mu[2] + 0.4 * (mu[3] - mu[2]), mu[3], 10), np.full(10, mu[4] + 0.1)], 1) if mu else None; h, L = 18 / focal, H * focal / 36 * max(1.0, asp); r = None; h = h if asp < 1 else h / asp
    for g in range(-100, 101, 10):
        if any(abs(g - e) < 25 for e in evita): continue
        for sube in (3, 6, 10, 14, 18, 24):
            q, b = np.radians(g), np.radians(sube); cam = a + L * np.array([np.sin(q) * np.cos(b), -np.cos(q) * np.cos(b), np.sin(b)])
            if not (xs[0] + 1 < cam[0] < xs[-1] - 1 and ys[0] + 1 < cam[1] < ys[-1] - 1): continue      # fuera de lo calculado se vería dónde se acaba el agua
            f = (a - cam) / L; de = np.cross(f, [0, 0, 1.0]); de /= np.linalg.norm(de); ar = np.cross(de, f); an = h * asp; yy, xx = np.meshgrid(np.linspace(-0.95, 0.95, 18) * h, np.linspace(-0.9, 0.9, 9) * an, indexing="ij"); R = f + xx.ravel()[:, None] * de + yy.ravel()[:, None] * ar; w = np.geomspace(0.6, 80, 70); Q = cam + R[None] * w[:, None, None]; den = (Q[..., 0] > xs[0]) & (Q[..., 0] < xs[-1]) & (Q[..., 1] > ys[0]) & (Q[..., 1] < ys[-1])
            to = Q[..., 2] < np.where(den, alto(np.clip(Q[..., 0], xs[0], xs[-1]), np.clip(Q[..., 1], ys[0], ys[-1])), np.where(Q[..., 1] < ys[0], 3.0 * P.tam, P.nv)); l = np.where(to.any(0), w[to.argmax(0)], 999.0); cielo, cerca = float((l > 900).mean()), float((l < 0.45 * L).mean())
            def sale(p): e = np.stack([(p - cam) @ f, (p - cam) @ de, (p - cam) @ ar], 1); u = np.linspace(0.03, 0.98, 40)[:, None, None]; K = cam + (p - cam)[None] * u; return float(((e[:, 0] > 0) & (np.abs(e[:, 1]) < an * e[:, 0]) & (np.abs(e[:, 2]) < h * e[:, 0]) & (K[..., 2] > alto(K[..., 0], K[..., 1])).all(0)).mean())
            nota = (3.0 * (1 - sale(s)) if s is not None else 0.0) + (1.2 * (1 - sale(ta)) if mu else 0.0) + 2.5 * max(0.0, cerca - 0.12) + 1.6 * abs(cielo - 0.27) + 4 * max(0.0, 1.2 - cam[2] + max(float(alto(cam[0], cam[1])), P.nv + 0.8 * ola)) + 0.003 * abs(g)
            if r is None or nota < r[0] - 1e-9: r = nota, g, sube
    return (float(r[1]), float(r[2])) if r else None


def planos(P, total, asp=9 / 16):
    """Los planos de un sitio con agua en el que no hay nadie: abierto al empezar; de cerca, donde más salpica y justo cuando salpica; y abierto otra vez. Cada uno, desde un lado en que ni una roca ni una ola tape lo que se mira."""
    T = total / FPS; D, C = P.D, P.C; ola = float(D.get("ola", 0.0)); s = D.get("situacion"); mar_ = P.clase == "mar"; agua = lambda x, y: P.nv + 0.9 * ola if mar_ else P.nivel_en(x, y) if C.x[0] < x < C.x[-1] and C.y[0] < y < C.y[-1] else -9.0
    def desde(c, H, altura, focal, lados, **k):
        r = None
        for i, g in enumerate(lados):
            for sube in (0, 7, 14):
                a, b = np.radians(g), np.radians(altura + sube); q = np.array(c) + H * focal / 36 * max(1.0, asp) * np.array([np.sin(a) * np.cos(b), -np.cos(a) * np.cos(b), np.sin(b)]); u = np.linspace(0.12, 1, 26); p = np.array(c) + (q - c) * u[:, None]; techo = np.array([max(P.alto(x, y), agua(x, y)) for x, y, _ in p]) + 0.10; nota = 6 * float((p[:, 2] < techo).mean()) + 4.0 * (q[2] < techo[-1] + 0.25) + 0.05 * i + 0.02 * sube
                if r is None or nota < r[0] - 1e-9: r = nota, g, altura + sube
        return dict(a=[round(float(x), 3) for x in c], alto=round(float(H), 2), lado=float(r[1]), altura=float(r[2]), focal=focal, **k)
    lados = (35, -35, 50, -50, 20, -20, 65, -65, 80, -80); picos_ = sorted((q for q in P.sucesos if q["que"] in ("ola que choca contra la roca", "ola que rompe", "algo cae al agua", "proa contra la ola") and 0.22 * T < q["seg"] < 0.72 * T), key=lambda q: (not (s == "rocas" and "choca" in q["que"]), -q["fuerza"])); t1 = max(2.2, picos_[0]["seg"] - 0.9) if picos_ else 0.42 * T
    if mar_ and s == "rocas":
        k = P.tam; mu = P.muelle and P.muelle["caja"]; go = _golpe(P, T); x = _foco(P); de_ = lambda c, H, focal, lado, **q: dict(a=[round(float(v), 3) for v in c], alto=round(float(H), 2), lado=lado[0], altura=lado[1], focal=focal, **q)
        t1 = max(0.12 * T, go[0] - 1.3) if go else 0.42 * T; sa = go[1] if go else None; hasta = float(np.clip(np.percentile(sa[:, 2], 96) - P.nv, 3.2 * k, 7.5 * k)) if go else 4.0 * k; H1, H2 = 9.5 * k, float(np.clip(1.45 * hasta, 7.0 * k, 10.5 * k)); cx, cy = np.median(sa[:, :2], 0) if go else (x, P.y0 - 0.6 * k)
        c1, c2 = np.array([0.7 * x + 0.3 * cx, P.y0 + 0.6 * k, P.nv + 0.5 * ola + 0.14 * H1]), np.array([0.35 * x + 0.65 * cx if mu else cx, cy, P.nv + 0.36 * H2]); c3 = np.array([x, 0.45 * mu[2] + 0.55 * mu[3], mu[4] + 0.08 * H1]) if mu else np.array([-0.6 * cx, P.y0, P.nv + 0.5 * ola + 0.14 * H1])
        l2 = _mirador(P, c2, H2, 35, asp, sa) or (-40.0, 16.0); l1 = _mirador(P, c1, H1, 30, asp, None, (l2[0],)) or (40.0, 16.0); l3 = _mirador(P, c3, 0.62 * H1, 38, asp, None, (l2[0],)) or l1; r = [de_(c1, H1, 30, l1, empuje=0.012), de_(c2, H2, 35, l2, empuje=0.02), de_(c3, 0.62 * H1 if mu else H1, 38, l3, empuje=0.015)]
    elif mar_ and s == "orilla": c = np.array([0.0, P.y0 + 1.2 + 1.5 * ola, P.nv + 0.4 * ola]); b = P.barcas[0] if P.barcas else None; r = [desde(c, 5.5 + 2.4 * ola, 12, 32, lados, empuje=0.012), desde(np.array([0.3, 0.45 * P.y0, 0.05]), 1.9 + 0.6 * ola, 9, 45, lados, empuje=0.02), desde(np.array([*b["p"], P.nv + 0.5]) if b else c, 4.6 if b else 7.5 + 3.0 * ola, 9 if b else 18, 45 if b else 28, lados[::-1], empuje=0.0)]
    elif mar_: b = P.barcas[0] if P.barcas else None; c = np.array([*(b["p"] if b else (0.0, 0.0)), 0.5]); r = [desde(c, 6.5 + 1.5 * ola, 9, 38, lados), desde(c, 3.4, 7, 50, lados[1:]), desde(c, 10 + 3 * ola, 16, 30, lados)]; [q.update(a=b["nombre"]) for q in r if b]
    elif P.clase == "corre":
        a = float(D["ancho"]); cx, cy = (float(v) for v in (D.get("centro") or (0.0, 0.0))); F = A.difumina(C.F, 6) * (np.abs(C.X - cx) < 0.36 * (C.x[-1] - C.x[0])) * (C.h > 0.02); j, i = np.unravel_index(int(F.argmax()), F.shape); f = np.array([C.x[i], C.y[j], float(C.b[j, i] + C.h[j, i])]); sal = float(D.get("salto") or 0); c = np.array([cx, cy, P.nivel_en(cx, cy)])
        if sal: le = P.traza.l[int(np.argmin(np.hypot(*(P.traza.P - [cx, cy]).T)))] - 2.2; q = P.traza.P[int(np.argmin(np.abs(P.traza.l - le)))]; c = np.array([*(0.65 * q + 0.35 * c[:2]), c[2] + 0.42 * sal])
        r = [desde(c, max(1.75 * a, 2.1 * sal) + 1.4, 15, 35, lados, empuje=0.015), desde(f, 0.55 * a + 0.7, 13, 55, lados, empuje=0.02), desde(c, max(2.3 * a, 2.4 * sal) + 2.2, 24, 30, lados[::-1], empuje=0.0)]
    elif P.clase == "quieta": a = float(D["ancho"]); c = np.array([*(D.get("centro") or (0.0, 0.0)), P.nivel(0)]); r = [desde(c, 1.25 * a + 0.8, 22, 38, lados, empuje=0.02), desde(c, 0.55 * a + 0.5, 14, 55, lados[1:], empuje=0.02), desde(c, 1.5 * a + 1.4, 30, 32, lados, empuje=0.0)]
    elif P.clase == "mana": p, q = np.array(P.boca["p"]), np.array([*P.boca["cae"], P.nivel(0)]); L = float(np.linalg.norm(p - q)); c = 0.5 * (p + q); r = [desde(c, 1.35 * L + 0.9, 9, 40, lados, empuje=0.02), desde(q + [0, 0, 0.12], 0.6 * L + 0.4, 14, 55, lados, empuje=0.02), desde(c, 1.7 * L + 1.6, 18, 35, lados[::-1], empuje=0.0)]
    else: c = np.array([0.0, 0.8, 0.5]); r = [desde(c, 3.4, 9, 35, lados, empuje=0.015), desde(np.array([0.0, 0.2, 0.25]), 1.7, 8, 45, lados, empuje=0.02), desde(c, 4.6, 16, 32, lados[::-1], empuje=0.0)]
    t2 = max(t1 + (3.4 if s == "rocas" else 2.4), 0.70 * T)
    b = next((x for x in getattr(P, "sueltas", ()) if x.pesa < 1 and x.cae <= t1 and len(x.va) >= total), None) if not mar_ else None
    if b and T >= 4.5:                                         # si hay algo que baja con el agua, se va con ello
        va = np.array(b.va)[:, :3]; en = lambda t: va[int(np.clip(t * FPS, 0, len(va) - 1))]; fin = min(t2, T)
        if C.x[0] < en(fin)[0] < C.x[-1] and C.y[0] < en(fin)[1] < C.y[-1]: r[1] = {**desde(en(0.5 * (t1 + fin)), float(np.clip(6.5 * max(b.tam), 1.2, 4.5)), 16, 50, lados), "a": en}
    de = [0.0] if T < 4.5 else [0.0, t1] if T < 7.5 or T - t2 < 2.0 else [0.0, t1, t2]; return [{"de": round(float(q), 2), **x} for q, x in zip(de, r)]
