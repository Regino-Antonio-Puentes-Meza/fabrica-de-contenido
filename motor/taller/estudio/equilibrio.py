"""Ir de pie sobre algo que se mueve: una tabla que baja una ola, una de remo, una barca que cabecea, un monopatín, la nieve.

    pide(J, avisos)    del JSON, quién va encima de qué («surfeando», "sobre": "monopatín"…), y su cosa entre los objetos de la escena
    apoyo(que, …)      por dónde va eso y cómo se inclina, fotograma a fotograma: lo lleva una ola, el agua o el suelo
    postura(E, t)      el cuerpo encima: los pies clavados a la cubierta, el peso donde tiene que caer y los brazos compensando
    capas(E, …)        eso mismo, a los huesos; sustituye al cuerpo que esperaba de pie (movimiento.cuerpo_entero)
    de_escena(…)       con el sitio ya montado: a cada uno su apoyo, y a quien surfea, su ola

No hay una animación de surf. Hay un apoyo que se mueve, y nadie se cae si su peso queda en la línea de los pies, contando la gravedad y lo que el apoyo acelera: por eso al frenar se echa atrás y en una curva se inclina hacia dentro, solo. SOPORTES dice cómo se
pone uno en cada cosa; añadir una es añadir su línea, y lo que no esté se pone según su forma (tipos.MIDEN).

Los sitios, en metros; z, hacia arriba. El apoyo mira a su -y y tiene su base en z = 0, como todos los objetos. Los números no necesitan Blender."""
import re
from types import SimpleNamespace

import numpy as np

import faena as FA
import movimiento as MV
import tipos as TP
from movimiento import FPS, _eje, _lleva, _rot, _une, alisa, suave

G = 9.81
# postura: `lado`, un pie delante del otro y el cuerpo de costado; `frente`, los dos a la par. abre: lo que se separan los pies, en partes de la estatura. agacha: cuánto doblan las piernas. sobre: qué lo mueve. vel: a cuánto va, si no se dice (m/s)
SOPORTES = {
    "tabla_surf": dict(dicen=("tabla surf", "surf", "longboard", "tabla corta", "bodyboard"), postura="lado", abre=0.43, agacha=0.235, sobre="ola", vel=5.5), "tabla_remo": dict(dicen=("tabla remo", "paddle", "paddle surf", "sup"), postura="frente", abre=0.22, agacha=0.050, sobre="agua", vel=0.9),
    "monopatin": dict(dicen=("monopatin", "patineta", "skate", "skateboard"), postura="lado", abre=0.27, agacha=0.110, sobre="suelo", vel=3.6, curva=0.55), "tabla_nieve": dict(dicen=("tabla nieve", "snowboard"), postura="lado", abre=0.31, agacha=0.200, sobre="suelo", vel=6.0, curva=2.0),
    "barca": dict(dicen=("barca", "bote", "lancha", "barco", "canoa", "kayak", "piragua", "yate", "velero", "balsa"), postura="frente", abre=0.27, agacha=0.035, sobre="agua", vel=0.0),
}
# con qué verbos se dice; y «de pie en…», «en equilibrio sobre…» valen para cualquier cosa
VERBOS = (("tabla_surf", r"surfe\w+|surfing|(?:hac|practic)\w+ (?:el )?surf|(?:cog|corr|cabalg|mont)\w+ (?:una |la |las )?olas?"), ("tabla_remo", r"paddle\w*|rem\w+ de pie"), ("tabla_nieve", r"snowboard\w*|baj\w+ en snow"), ("monopatin", r"(?:patin|va|mont|desli|rued)\w* (?:en|con|sobre) (?:un |el |su )?(?:monopatin|patineta|skate)\w*|skateboarding"))
ENCIMA = r"(?:de pie|subid[oa]s?|montad[oa]s?|en equilibrio|equilibrio|equilibrandose|navegando|viajando) (?:en|sobre|encima de|a bordo de) (?:(?:un|una|el|la|los|las|su|sus) )?((?:\w+ de \w+|\w+))"
VIAJA = r"(?:van?|iban?|yendo|naveg\w+|viaj\w+|pase\w+|cruz\w+ (?:el |la )?\w+) (?:en|sobre) (?:(?:un|una|el|la|su) )?((?:\w+ de \w+|\w+))"      # y con estos, solo si es de SOPORTES: «van en lancha»
DE_LADO = dict(postura="lado", abre=0.32, agacha=0.13, vel=2.5); DE_FRENTE = dict(postura="frente", abre=0.24, agacha=0.05, vel=0.0)
AGUANTE = 0.09             # segundos que tarda el cuerpo en responder a un vaivén: lo que se inclina llega un poco tarde, y los brazos tapan el hueco
MARGEN = 24                # fotogramas de más por cada lado: las medias y las derivadas necesitan saber de dónde viene y a dónde va


def busca(que):
    """Cómo se pone uno encima de eso: (cómo se llama, su línea). Lo que no está, por su forma: en una tabla, de lado; en lo demás, de frente."""
    w = TP._llano(que); s = lambda p: p[:-1] if p.endswith("s") else p; w = [s(p) for p in w]
    for k, d in SOPORTES.items():
        for p in d["dicen"]:
            q = [s(x) for x in TP._llano(p)]
            if any(w[i:i + len(q)] == q for i in range(len(w))): return k, d
    m = TP.mide(que); return None, {**(DE_LADO if m and m[3] == "tabla" else DE_FRENTE), "sobre": "agua" if m and m[3] == "casco" else "suelo"}


def lee(q, avisos=(), quien=""):
    """El campo `sobre` de una persona: «tabla de surf», o {"que", "sobre", "vel", "hacia", "pie", "ola", "curva", "nombre"}."""
    q = {"que": q} if isinstance(q, str) else dict(q or {}); que = str(q.get("que") or "tabla"); k, d = busca(que)
    if k is None and not TP.mide(que): avisos.append(f"{quien}: no sé cómo se va de pie en «{que}»; se pone de frente, con los pies separados")
    ha = str(q.get("hacia") or ""); return {**d, **{x: v for x, v in q.items() if v is not None}, "que": que, "clase": k, "hacia": -1 if ha[:1] in ("i", "-") else 1 if ha else 0, "pie": 0 if not q.get("pie") else -1 if str(q["pie"])[:1] in ("d", "D", "R") else 1}


def dichos(t) -> list:
    """Dónde dice un texto (ya llano) que alguien va encima de algo, y de qué: [(desde, hasta, qué)…], en letras."""
    r = [(m.start(), m.end(), k) for k, p in VERBOS for m in re.finditer(rf"(?<!\S)(?:{p})(?!\S)", t)]
    r += [(m.start(), m.end(), m[1]) for m in re.finditer(rf"(?<!\S){ENCIMA}(?!\S)", t) if busca(m[1])[0] or TP.mide(m[1]) or m[1] == "tabla"] + [(m.start(), m.end(), m[1]) for m in re.finditer(rf"(?<!\S){VIAJA}(?!\S)", t) if busca(m[1])[0]]; return sorted(r, key=lambda x: (x[0], -x[1]))


def entiende(texto, solo=False):
    """Sobre qué va, si lo dice: «surfeando», «un hombre de pie en una barca». `solo`: vale también el nombre a secas («surf»), que es lo que se escribe en una animación. None si no va sobre nada."""
    from trabajos import llano
    t = llano(str(texto).replace("_", " ")).strip(); r = dichos(t); return r[0][2] if r else busca(t)[0] if solo and t else None


def pide(J, avisos):
    """Quién va encima de qué, según el JSON: su campo `sobre` o, si no lo trae, lo que digan su animación, su pose o su descripción. A cada uno le busca la cosa entre los objetos (o la pide), y si le hace falta agua y no hay, la pone. Deja `_sobre` en la persona y `_lleva` en el objeto."""
    usa = {}; de = lambda o: busca(o.get("asset") or o.get("objeto_id") or "")[0]; llama = lambda o: " ".join(TP._llano(o.get("asset") or o.get("objeto_id") or "")); mar = J.get("mar"); hay = bool(mar or J.get("agua")); calma = "calma" in str(mar.get("estado") if isinstance(mar, dict) else mar)
    for i, p in enumerate(J["personajes"]):
        pid = str(p.get("personaje_id") or f"personaje_{i + 1}"); q = p.get("sobre")
        for k in ("animacion", "pose", "accion", "actuacion"):      # lo que se diga ahí ya queda dicho: que nadie lo busque entre los andares
            if isinstance(p.get(k), str) and (x := entiende(p[k], True)): q = q or x; p.pop(k)
        for k in ("descripcion", "prompt"): q = q or isinstance(p.get(k), str) and entiende(p[k]) or None
        if not q: continue
        D = lee(q, avisos, pid)
        if D["clase"] is None and TP._llano(D["que"]) == ["tabla"]: D = lee({**(q if isinstance(q, dict) else {}), "que": next((n for o in J["objetos"] for n in [de(o)] if n and "tabla" in n), "tabla_surf" if hay else "monopatin")}, avisos, pid)
        if D["sobre"] == "ola" and (calma or hay and not mar): avisos.append(f"{pid}: {'con el mar en calma' if calma else 'aquí'} no hay ola que surfear; va de pie en la tabla, que se deja llevar"); D = {**D, "sobre": "agua", "vel": 0.6}
        if D["sobre"] in ("ola", "agua") and not hay: J["mar"] = mar = {"estado": "marejadilla" if D["sobre"] == "ola" else "calma"}; hay = True; avisos.append(f"{pid}: para ir en «{D['que']}» hace falta agua y la escena no dice cuál; se pone el mar ({mar['estado']})")
        es = lambda o: de(o) == D["clase"] and (D["clase"] != "barca" or llama(o) == " ".join(TP._llano(D["que"])) or isinstance(q, str)) if D["clase"] else llama(o) == " ".join(TP._llano(D["que"])); libres = [o for o in J["objetos"] if es(o) and not o.get("asignado_a_personaje")]; o = next((o for o in libres if id(o) not in usa), None)
        if o is None and D["clase"] == "barca" and libres: o = min(libres, key=lambda o: len(usa[id(o)]))      # en una barca caben varios
        if o is None: o = {"objeto_id": f"{D['clase'] if D['clase'] and D['clase'] != 'barca' else '_'.join(TP._llano(D['que']))}_{pid}", "asset": D["clase"] if D["clase"] and D["clase"] != "barca" else D["que"], "categoria": "lo que lleva a alguien"}; J["objetos"].append(o)
        o.setdefault("objeto_id", f"{D['clase'] or 'soporte'}_{pid}"); usa.setdefault(id(o), []).append(pid); o["_lleva"] = usa[id(o)]
        if D["sobre"] == "agua": o["en"] = "agua"; D.get("vel") and o.setdefault("velocidad", D["vel"])
        if D["sobre"] == "ola": o.pop("posicion", None)
        p["_sobre"] = {**D, "objeto": o["objeto_id"], "puesto": len(usa[id(o)]) - 1}


def flota(D): return bool(D) and D["sobre"] in ("ola", "agua")


# ---- la ola que se surfea
class Ola:
    """Una ola que rompe abriéndose hacia un lado. Vista desde el punto en que rompe está siempre igual: la forma no cambia, viaja. Por eso es una malla que se mueve entera, y quien va delante de lo que rompe se queda en el mismo sitio de ella.

    `s`: metros a lo largo de la cresta desde donde rompe (delante, lo que aún no ha roto; detrás, la espuma). `u`, de 0 a 1: de la espalda a la cresta, el labio que cae, la pared y el agua de delante. `alto`: de abajo a la cresta. `hacia`: 1, se abre hacia +x."""
    def __init__(s, alto=1.45, hacia=1, sitio=(0.0, 30.0), honda=None, abre=None, semilla=3, dura=8.0):
        s.H, s.d, s.semilla, s.dura = float(alto), float(hacia), int(semilla), float(dura); honda = 1.28 * s.H if honda is None else float(honda); s.c = float(np.sqrt(G * (honda + 0.5 * s.H))); s.v = float(abre) if abre else 0.86 * s.c; s.p0 = np.array(sitio, float)      # lo que corre hacia la orilla, y lo que tarda en ir rompiendo
        s.cae = float(np.sqrt(2 * 0.92 * s.H / G)); s.echa = 0.80 * np.sqrt(G * s.H); s.fin = 36.0      # lo que tarda el labio en llegar abajo, y a cuánto sale

    def sitio(s, t): t = np.asarray(t, float); return np.stack([s.p0[0] + s.d * s.v * t, s.p0[1] - s.c * t], -1)

    def alto(s, a):
        """Lo alta que es la cresta en ese punto de ella."""
        a = np.asarray(a, float); return s.H * np.where(a > 0, 1 - 0.55 * suave(3, 24, a), 0.97 - 0.42 * suave(0, 20, -a)) * suave(s.fin, s.fin - 9, np.abs(a))

    def corte(s, a, n=(34, 12, 12, 30, 12)):
        """La ola cortada por `a` (M,): (hacia la orilla, altura, espuma) de cada punto, (M, sum(n))."""
        a = np.asarray(a, float)[:, None]; H = s.alto(a); e = np.exp(-np.maximum(a, 0) / 4.5); tb = np.maximum(-a, 0) / s.v; w = suave(0.95 * s.cae, 2.0 * s.cae, tb); roto = np.maximum(-a, 0); B, L1, L2, C, D = n; q = lambda m, ini=True: np.linspace(0, 1, m + (not ini))[(not ini):][None]
        Lb = 2.4 * s.H + 1.6 + 3.5 * suave(0, 8, roto); Lf = s.H * (1.45 + 2.6 * (1 - e)); k = 2.1 + 1.5 * e; cara = lambda t: (1 - t) ** k * (1 + k * t); echa = lambda z: 0.42 * s.H * e ** 2 * np.clip(z, 0, 1) ** 2.5; al = 0.045 * s.H; z0 = -0.07
        # sin romper: la espalda, y la pared, que se va poniendo de pie
        tb_ = 1 - q(B); xb = -Lb * tb_; zb = np.cos(np.pi * tb_ / 2) ** 2; tf = np.r_[0.20 * q(L1 + L2, False)[0], 0.20 + 0.80 * q(C, False)[0]][None] ** 1.12; xf, zf = Lf * tf, cara(tf); X = np.concatenate([np.broadcast_to(xb, (len(a), B)), xf], 1); Z = np.concatenate([np.broadcast_to(zb, (len(a), B)), zf], 1); X = X + echa(Z); Z = Z * H
        # rompiendo: el labio sale hacia delante y cae como cualquier cosa que se tira; por debajo, el hueco
        tj = np.minimum(tb, s.cae); xc, zc = echa(np.ones(1)), H; a1, a2 = q(L1, False), q(L2, False); jx = lambda v: xc + s.echa * tj * v * (H / s.H) ** 0.5; jz = lambda v: zc - 0.5 * G * (tj * v) ** 2 * H / s.H; g = (0.20 * (1 - a2) ** 0.8 + 0.02) * s.H; ts = lambda v: np.hypot(jx(1) * 0 + s.echa, G * tj * v); vx, vz = s.echa / ts(1 - a2), -G * tj * (1 - a2) / ts(1 - a2)
        X1, Z1 = jx(a1), jz(a1); X2, Z2 = jx(1 - a2) + vz * g, jz(1 - a2) - vx * g; h = suave(0.0, 0.16, tb); tc = q(C, False); hu = 0.55 * s.H * np.minimum(1, tj / s.cae); xr, zr = X2[:, -1:], Z2[:, -1:]; xt = np.maximum(xc + 0.9 * Lf, jx(1) + 0.15); X3 = xr + (xt - xr) * tc ** 1.5 - hu * np.sin(np.pi * tc) ** 1.2 * (1 - 0.4 * tc); Z3 = zr * (1 - tc) ** 1.7 * (1 + 0.15 * tc)
        i = slice(B, B + L1 + L2 + C); X[:, i] = X[:, i] * (1 - h) + np.concatenate([X1, X2, X3], 1) * h; Z[:, i] = Z[:, i] * (1 - h) + np.concatenate([Z1, Z2, Z3], 1) * h
        # rota: un montón de agua y aire que rueda, con el frente de pie
        r = np.r_[q(L1 + L2 + C, False)[0]][None]; Lw = 1.9 * s.H + 0.10 * roto ** 0.8; xw, zw = xc + 0.2 * s.H + Lw * r - 0.2 * s.H * (1 - r), H * np.clip(1 - r ** 2.6, 0, 1) ** 0.62; X[:, i] = X[:, i] * (1 - w) + xw * w; Z[:, i] = Z[:, i] * (1 - w) + zw * w
        # y el agua de delante, hasta que se pierde en la del mar
        xd = X[:, -1:] + (2.6 * s.H) * q(D, False) ** 1.2; X = np.concatenate([X, xd], 1); Z = np.concatenate([Z, np.zeros((len(a), D)) + al * (1 - q(D, False))], 1); u = np.arange(X.shape[1]); borde = np.minimum(suave(0, 7, u), suave(X.shape[1] - 1, X.shape[1] - 9, u))[None] * suave(s.fin, s.fin - 6, np.abs(a)); Z = (Z + 0.02) * borde + z0 * (1 - borde)
        # la espuma: en el filo del labio, donde cae, en lo roto y, detrás, lo que va dejando
        fi = np.r_[np.zeros(B), 0.25 + 0.75 * a1[0] ** 0.8, 0.95 - 0.55 * a2[0], 0.10 + 0.90 * suave(0.62, 0.95, tc[0]), 1 - q(D, False)[0]][None] * suave(0.0, 0.30, tb); fb = np.r_[suave(0.15, 0.96, q(B)[0]), np.ones(L1 + L2 + C), suave(0.75, 0.0, q(D, False)[0])][None]; F = np.maximum(fi, fb * suave(0.7 * s.cae, 1.5 * s.cae, tb) * (1 - 0.42 * suave(4, 26, roto))); antes = np.r_[0.30 * suave(0.80, 1.0, q(B)[0]), 0.42 * (1 - q(L1 + L2, False)[0]) ** 0.7, np.zeros(C + D)][None] * suave(2.6, 0.0, np.maximum(a, 0)); F = np.maximum(F, antes)
        s.punta = np.broadcast_to(np.r_[np.zeros(B), a1[0] ** 3, (1 - a2[0]) ** 3, np.zeros(C + D)][None] * suave(0.05, 0.4, tb) * (1 - w), X.shape); A = np.cumsum(np.concatenate([np.zeros((len(a), 1)), np.hypot(np.diff(X, axis=1), np.diff(Z, axis=1))], 1), 1); s.largo = (A - A[:, B - 1:B]) * (1 - w) + (X - X[:, B - 1:B]) * w      # el filo del labio; y lo que hay de cada punto a la cresta siguiendo el agua, no en línea recta
        la = np.r_[np.zeros(B), np.ones(L1 + L2), suave(0.25, 0.0, tc[0]), np.zeros(D)][None] * suave(0.0, 0.25, tb) * (1 - w); s.hondo = 2.8 - 2.0 * np.clip(Z / np.maximum(H, 0.1), 0, 1) ** 4 * e * (1 - w); s.hondo = s.hondo * (1 - la) + 0.26 * la; s.fino = np.maximum(la * np.r_[np.zeros(B), 0.75 * np.ones(L1), np.ones(L2), np.ones(C + D)][None], 0.55 * np.clip(Z / np.maximum(H, 0.1), 0, 1) ** 5 * e * (1 - w))      # cuánta agua hay detrás: por el labio y por lo alto de la pared pasa la luz
        return X, Z, np.clip(F, 0, 1)

    def pared(s, a, x):
        """La altura de la pared (sin el labio) y lo que baja por metro hacia la orilla, a `x` metros de la cresta."""
        def z(a, x): e = np.exp(-np.maximum(a, 0) / 4.5); Lf = s.H * (1.45 + 2.6 * (1 - e)); k = 2.1 + 1.5 * e; t = np.clip(x / Lf, 0, 1); h = (1 - t) ** k * (1 + k * t); return s.alto(a) * h + 0.02
        a, x = np.asarray(a, float), np.asarray(x, float); d = 0.05; return z(a, x), (z(a, x + d) - z(a, x - d)) / (2 * d), (z(a + d, x) - z(a - d, x)) / (2 * d)

    def sube(s, a, x):
        """Los metros de pared que hay de la cresta a ese punto, siguiendo el agua."""
        u = np.linspace(0, 1, 24)[:, None] * np.asarray(x, float)[None]; z = s.pared(np.broadcast_to(np.asarray(a, float), u.shape), u)[0]; return np.hypot(np.diff(u, axis=0), np.diff(z, axis=0)).sum(0) * np.sign(x)

    def frente(s, a):
        """Lo que mide la pared, de la cresta abajo."""
        e = np.exp(-np.maximum(np.asarray(a, float), 0) / 4.5); return s.H * (1.45 + 2.6 * (1 - e))


# ---- por dónde va el apoyo
def _ejes(e, up):
    """El giro que deja el -y mirando a `e` y el z hacia `up` (N, 3, 3), en columnas."""
    y = -_une(e); z = _une(up - (up * y).sum(-1, keepdims=True) * y); return np.stack([np.cross(y, z), y, z], -1)


def apoyo(D, n, sitio=(0.0, 0.0), rumbo=0.0, alto=lambda x, y: 0.0, agua=None, ola=None, medidas=(0.56, 2.1, 0.07), semilla=3, cala=0.0):
    """Por dónde va lo que lo lleva y cómo se inclina: `p` (N, 3), el centro de su base, y `R` (N, 3, 3). `D`: su línea (lee). `rumbo`: hacia dónde va, en grados (0, a cámara). `agua(x, y, s)`: la superficie, para lo que flota; `ola`: la suya."""
    n = n + 2 * MARGEN; t = (np.arange(n) - MARGEN) / FPS; az = np.random.default_rng(semilla + 311); W, L, z_ = medidas; sua = lambda hz, s: (lambda x: x / max(1e-6, x.std()) * s)(alisa(az.normal(0, 1, n + 400), FPS / hz / 4))[200:200 + n]; v = float(D.get("vel") or 0.0); E = SimpleNamespace(D=D, n=n, t=t, en=np.array([0.0, 0.0, float(z_)]), medidas=medidas, ola=ola, semilla=semilla, sobre=D["sobre"]); me = 0.5 * (t[0] + t[-1])
    if D["sobre"] == "ola" and ola:                            # delante de donde rompe, bajando y subiendo por la pared
        T = az.uniform(2.5, 3.1); f = az.uniform(0, 6.28); vai = np.sin(2 * np.pi * t / T + f); a = 2.9 + 0.55 * np.sin(2 * np.pi * t / T + f + 1.9) + sua(0.18, 0.18); x = ola.frente(a) * (0.57 + 0.155 * vai + 0.03 * np.sin(4.1 * t + f)); z, bx, ba = ola.pared(a, x); c = ola.sitio(t); d = ola.d; q = np.stack([c[:, 0] + d * a, c[:, 1] - x, z], 1)
        if agua: q[:, 2] += alisa(np.asarray(agua(q[:, 0], q[:, 1], t), float), 2)      # la ola va encima del mar que haya
        ve = np.gradient(q, axis=0) * FPS; ve[:, 2] = 0; e = _une(ve); no = _une(np.stack([-d * ba, bx, np.ones(n)], 1)); cu = -(e[:, 0] * no[:, 0] + e[:, 1] * no[:, 1]) / no[:, 2]; ta = _une(np.stack([e[:, 0], e[:, 1], cu + 0.075], 1)); up = _une(0.62 * no + 0.38 * np.array([0, 0, 1.0])); E.p, E.R = q + [0, 0, 0.015], _ejes(ta, up); E.a, E.x, E.v = a, x, ve
    elif D["sobre"] in ("agua", "ola"):                        # flota: sube, cabecea y se balancea con lo que tiene debajo
        import mar as M
        g = rumbo + 4.0 * np.sin(2 * np.pi * t / 7.7 + az.uniform(0, 6)); h = MV._hacia(rumbo); m = (t - me)[:, None] * v * h; q = np.asarray(sitio, float)[:2] + m; w = M.flota(agua or (lambda x, y, s: 0.0 * np.asarray(x, float)), q[:, 0], q[:, 1], g - 90.0, L, W); f = np.stack([MV._hacia(r) for r in g]); ta = np.concatenate([f * np.cos(np.radians(w["cabecea"]))[:, None], np.sin(np.radians(w["cabecea"]))[:, None]], 1); ba = np.radians(w["balancea"]); la = np.stack([-f[:, 1], f[:, 0]], 1)
        up = np.concatenate([la * -np.sin(ba)[:, None], np.cos(ba)[:, None]], 1); E.p, E.R = np.column_stack([q, w["z"] - cala]), _ejes(ta, up); E.v = np.gradient(E.p, axis=0) * FPS
    else:                                                      # rueda o resbala: va haciendo eses, más abiertas cuanto más deprisa
        h, l = MV._hacia(rumbo), MV._hacia(rumbo + 90.0); T = az.uniform(2.6, 3.4); A_ = float(D.get("curva") or 0.4); m = (t - me)[:, None]; q = np.asarray(sitio, float)[:2] + m * v * h + (A_ * np.sin(2 * np.pi * t / T + az.uniform(0, 6)))[:, None] * l; z = alisa(np.array([alto(*u) for u in q], float), 3); q = np.column_stack([q, z]); ve = np.gradient(q, axis=0) * FPS; e = _une(np.where(np.linalg.norm(ve, axis=1, keepdims=True) > 0.05, ve, np.r_[h, 0])); ac = alisa(np.gradient(ve, axis=0) * FPS, 4); canto = float(D.get("canto", 0.35 if D.get("clase") == "monopatin" else 0.85)); up = _une(np.array([0, 0, 1.0]) + canto * ac * [1, 1, 0] / G); E.p, E.R, E.v = q, _ejes(e, up), ve
    return _acelera(E)


def _acelera(E): d = lambda v, s: alisa(np.gradient(v, axis=0) * FPS, s); E.ac = d(d(alisa(E.p, 3), 2), 3); return E


def de_barca(b, D, en, medidas, semilla=3):
    """El apoyo de quien va en una barca que ya flota (parajes.vive dejó en ella por dónde va y cómo cabecea). `en`: dónde se planta, en la barca."""
    mas = lambda v: np.pad(np.asarray(v, float), MARGEN, mode="reflect", reflect_type="odd"); x, y, z, r, ce, ba = (mas(b[k]) for k in ("x", "y", "z", "rumbo", "cabecea", "balancea")); n = len(x); R0 = _rot("z", r) @ _rot("y", -ce) @ _rot("x", ba); g = np.radians(r); E = SimpleNamespace(D=D, n=n, t=(np.arange(n) - MARGEN) / FPS, en=np.asarray(en, float), medidas=medidas, ola=None, semilla=semilla, sobre="agua"); E.R = R0 @ _rot("z", np.full(n, 90.0)); E.p = np.stack([x, y, z], 1) - b["calado"] * R0[:, :, 2]; E.v = np.stack([np.cos(g), np.sin(g), 0 * g], 1) * max(0.31, b["va"]); return _acelera(E)


# ---- el cuerpo encima
def recorta(E):
    """Fuera los fotogramas de más."""
    n = E.n; co = lambda v: v[MARGEN:-MARGEN] if isinstance(v, np.ndarray) and len(v) == n else {a: co(b) for a, b in v.items()} if isinstance(v, dict) else tuple(co(b) for b in v) if isinstance(v, tuple) else v
    for a, b in list(vars(E).items()):
        if a not in ("D", "en", "medidas", "ola", "talle"): setattr(E, a, co(b))
    E.n = n - 2 * MARGEN; return E


def _com(q): return 0.44 * 0.5 * (q["cadera"]["L"] + q["cadera"]["R"]) + 0.40 * q["esp"] + 0.16 * q["cabeza"]


def postura(E, t):
    """El cuerpo sobre ese apoyo, con las medidas de esa persona (`t`, faena.Talle). Deja en `E` hacia dónde mira la cadera (`h`), los tobillos, la postura en nueve números y los brazos."""
    import manejo as MJ
    D, n, k = E.D, E.n, t.k; lado = D["postura"] == "lado"; pie = D.get("pie") or 1; az = np.random.default_rng(E.semilla + 77); W, L, _ = E.medidas; ab = min(D["abre"] * t.alto, 0.62 * L if lado else 0.80 * max(W, 0.35)); arr = E.p + np.einsum("nij,j->ni", E.R, E.en); ru = np.unwrap(np.arctan2(-E.R[:, 0, 1], E.R[:, 1, 1]))      # ru: hacia dónde apunta la tabla, en radianes
    # los pies: dónde y hacia dónde, en la cubierta. De lado, el de delante más abierto que el de atrás
    P, al = ({"L": np.array([0, -0.54 * ab]), "R": np.array([0, 0.46 * ab])}, {"L": -52.0, "R": -84.0}) if lado else ({"L": np.array([0.5 * ab, 0.0]), "R": np.array([-0.5 * ab, 0.02 * k])}, {"L": 9.0, "R": -9.0})
    if lado and pie < 0: P, al = {"L": P["R"], "R": P["L"]}, {"L": -al["R"], "R": -al["L"]}      # con el derecho delante
    E.h = np.degrees(ru) + (-60.0 * pie if lado else 0.0); Rh = _rot("z", E.h); en = lambda v: np.einsum("nji,nj->ni", Rh, v); E.raiz = arr.copy(); E.pies = {}; E.tob = {}
    for l in "LR": c = np.array([t.tobillo[l][0], 0.5 * (t.tobillo[l][1] + t.bola[l][1]) + 0.02 * k, 0.0]); S = np.einsum("nji,njk->nik", Rh, E.R @ _rot("z", al[l])); p = en(arr - E.raiz + np.einsum("nij,j->ni", E.R, np.r_[P[l], 0.0])); E.pies[l] = (S, p); E.tob[l] = p + np.einsum("nij,j->ni", S, t.tobillo[l] - c); E.pies[l] += (np.degrees(ru) + al[l] - E.h,)
    # hacia dónde cae el peso: la gravedad, menos lo que acelera el apoyo. El cuerpo responde algo tarde
    ac = np.stack([np.interp(E.t - AGUANTE, E.t, alisa(E.ac[:, i], 2)) for i in range(3)], 1); gz = np.maximum(4.0, G + ac[:, 2]); le = en(np.column_stack([ac[:, :2] / gz[:, None], np.zeros(n)]))[:, :2]; le = le * np.minimum(1, 0.42 / np.maximum(1e-6, np.linalg.norm(le, axis=1)))[:, None]; E.inclina = le; gr = np.degrees(np.arctan(le))
    # de qué postura se parte: doblado por las rodillas, la cadera atrás y el pecho hacia delante. Con el peso ya en su sitio, la cadera baja hasta que la pierna que más lejos tiene el pie no va tiesa
    ag = D["agacha"] * (1 + 0.07 * alisa(az.normal(0, 1, n), 14) * 7); re = np.sin(2 * np.pi * E.t / 3.3); cen = 0.5 * (E.pies["L"][1] + E.pies["R"][1]); ce = 0.5 * (E.tob["L"] + E.tob["R"]); x0 = np.zeros((n, 9)); x0[:, 0] = ce[:, 0]; x0[:, 1] = ce[:, 1] + 0.30 * ag * t.pierna; x0[:, 2] = ce[:, 2] - t.tobillo["L"][2] - ag * t.pierna
    x0[:, 3] = 4 + 84 * ag - 0.45 * gr[:, 1]; x0[:, 4] = 0.55 * gr[:, 0]; x0[:, 5] = (8.0 * pie) * lado; x0[:, 6] = 4 + 36 * ag - 0.5 * re; x0[:, 8] = (16.0 * pie) * lado; tope = (0.955 - 0.34 * ag) * t.pierna
    for _ in range(4):
        q0 = FA._huesos(t, x0); c0 = _com(q0); x0[:, :2] += 0.8 * (cen[:, :2] + le * np.maximum(0.3, c0[:, 2] - cen[:, 2])[:, None] - c0[:, :2]); q0 = FA._huesos(t, x0)
        x0[:, 2] -= alisa(np.max([q0["cadera"][l][:, 2] - E.tob[l][:, 2] - np.sqrt(np.maximum(0.2 * tope ** 2, tope ** 2 - ((q0["cadera"][l] - E.tob[l])[:, :2] ** 2).sum(1))) for l in "LR"], 0).clip(0 if _ else -0.04, None), 2)
    c0 = _com(FA._huesos(t, x0)); me = cen[:, :2] + le * np.maximum(0.3, c0[:, 2] - cen[:, 2])[:, None]; E.x, E.q = MJ.postura(t, x0, {}, E.tob, c0[:, :2] - me, vueltas=14, piernas=1.0); c = _com(E.q); E.cae = c[:, :2] - le * (c[:, 2] - cen[:, 2])[:, None] - cen[:, :2]      # por dónde pasa el peso, respecto al centro de los pies
    # los brazos: abiertos, el de delante hacia donde va, y contra lo que se inclina: cuando el apoyo se va de golpe, suben
    gi = np.gradient(alisa(le, 3), axis=0) * FPS; vi = np.clip(gi / 0.9, -1, 1); o = np.ones(n); fuerte = np.clip(ag / 0.22, 0.15, 1.15) if lado else np.full(n, 0.35 if D.get("vel") else 0.18); m1 = alisa(az.normal(0, 1, n), 11) * 5; m2 = alisa(az.normal(0, 1, n), 13) * 5; E.brazos = {}
    for l, s0, m in (("L", 1, m1), ("R", -1, m2)):
        de = lado and (l == "L") == (pie > 0); sube = 0.10 * m - 0.55 * s0 * vi[:, 0] + 0.25 * np.abs(vi[:, 1])
        if lado: a, b = ((0.72 * s0 * o, -0.52 - 0.10 * m, -0.46 + 0.36 * sube), (0.70 * s0 * o, -0.66 * o, 0.02 + 0.34 * sube)) if de else ((0.86 * s0 * o, 0.16 + 0.08 * m, -0.44 + 0.40 * sube), (0.72 * s0 * o, -0.42 - 0.12 * m, 0.10 + 0.42 * sube))
        else: a, b = (0.62 * s0 * o, -0.20 + 0.06 * m, -0.74 + 0.55 * sube), (0.55 * s0 * o, -0.62 * o, -0.40 + 0.55 * sube)
        a0, b0 = np.array([0.17 * s0, 0.02, -1.0]), np.array([0.10 * s0, -0.24, -1.0]); f = np.clip(fuerte, 0, 1)[:, None]; E.brazos[l] = (_une(a0 * (1 - f) + np.stack(a, 1) * f), _une(b0 * (1 - f) + np.stack(b, 1) * f), s0 * 6.0 * o)
    return recorta(E)


def capas(E, base, info, rodilla, mira=None):
    """El cuerpo, en los mandos de Rigify: lo que había de espera, con el tronco, los brazos y los pies de `postura`. `rodilla`: hacia dónde le apunta en reposo. `mira`: hacia dónde mira, en grados del mundo y de altura (sin decirlo, a donde va)."""
    R, i, n, D = dict(base), dict(info), E.n, E.D; x, t = E.x, E.talle; Rt, Rc = FA._lleva_torso(x); I = np.tile(np.eye(3), (n, 1, 1)); R["torso"], R["chest"], R["hips"] = (Rt, x[:, :3]), (Rc, None), (I, None); ro = {}
    for l, m in (("L", 1), ("R", -1)): S, _, ya = E.pies[l]; R["foot_ik." + l] = (S, E.tob[l] - t.tobillo[l]); R["toe_ik." + l] = (I, None); ro[l] = -(0.80 * ya - m * rodilla)
    ve = np.where(np.linalg.norm(E.v[:, :2], axis=1) > 0.3, np.degrees(np.unwrap(np.arctan2(E.v[:, 0], -E.v[:, 1]))), np.degrees(np.unwrap(np.arctan2(-E.R[:, 0, 1], E.R[:, 1, 1])))) if mira is None else np.full(n, float(mira[0])); g = alisa((ve - E.h + 180) % 360 - 180, 5); sube = -7.0 if mira is None else float(mira[1]); cab = np.clip(0.86 * g, -66, 66); b, h = R["neck"][0], R["head"][0]; R["neck"], R["head"] = (_rot("z", 0.38 * cab) @ b, None), (_rot("z", 0.62 * cab) @ h @ _rot("x", np.full(n, -0.7 * sube)), None); i["ojos"] = info["ojos"] * 0.4 + np.stack([np.clip(g - cab, -22, 22), np.full(n, 0.3 * sube)], 1)
    i.update(brazos=E.brazos, mano={l: info["mano"][l] * 0.5 + 4.0 for l in "LR"}, dedos={l: info["dedos"][l] * 0.72 for l in "LR"}, rodilla=ro, raiz=E.raiz, h=E.h, baja=float(-x[:, 2].min()), pecho=float(x[:, 6].max()), tobillos={l: (E.raiz + np.einsum("nij,nj->ni", _rot("z", E.h), E.tob[l]), np.ones(n, bool)) for l in "LR"}, caderas={l: E.raiz + np.einsum("nij,nj->ni", _rot("z", E.h), E.q["cadera"][l]) for l in "LR"}); i["estira"] = np.max([np.linalg.norm(E.tob[l] - E.q["cadera"][l], axis=1) for l in "LR"], 0) / t.pierna; return R, i


def comprueba(E):
    """Lo que se puede medir sin pintar: que el peso cae entre los pies, que las piernas llegan y no van tiesas, y que nada da saltos."""
    t = E.talle; m, f = {}, []; a, b = E.pies["L"][1][:, :2], E.pies["R"][1][:, :2]; u = _une(b - a); c = E.cae + 0.5 * (a + b) - a; lar = np.linalg.norm(b - a, axis=1); s = (c * u).sum(1); fu = np.maximum(0, np.maximum(-s, s - lar)); tr = np.abs(c[:, 0] * u[:, 1] - c[:, 1] * u[:, 0]); m["peso_cm"] = round(100 * float(np.percentile(np.hypot(fu, np.maximum(0, tr - 0.10 * t.k)), 95)), 1); est = np.max([np.linalg.norm(E.tob[l] - E.q["cadera"][l], axis=1) for l in "LR"], 0) / t.pierna; m["pierna"] = round(float(est.max()), 3)
    v = np.gradient(E.raiz + np.einsum("nij,nj->ni", _rot("z", E.h), E.q["cabeza"]), axis=0) * FPS; ac = np.linalg.norm(np.gradient(v, axis=0) * FPS, axis=1); m["tiron_ms2"] = round(float(np.percentile(ac, 99)), 1); m["agacha_pc"] = round(100 * float(1 - est.mean()), 0)
    if m["peso_cm"] > 5: f.append(f"el peso se le sale {m['peso_cm']:.0f} cm de los pies: se caería")
    if m["pierna"] > 0.999: f.append("una pierna no llega a la cubierta")
    if m["tiron_ms2"] > 14: f.append(f"la cabeza da tirones de {m['tiron_ms2']:.0f} m/s²")
    return {"medidas": m, "fallos": f}


# ---- en Blender
def cubierta(e, D, alto=1.7):
    """Dónde se pone de pie en esa cosa y a qué altura le queda el suelo: mira su malla desde arriba y busca, de la mitad hacia los extremos, un sitio llano para los dos pies que no sea el techo. (x, y, z), en la cosa."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    W, L, H = (float(v) / float(e.scale[0]) for v in e["mide"]); c = e.instance_collection; T = []
    for o in c.all_objects if c else ():
        if o.type == "MESH" and len(o.data.polygons): M = o.matrix_world; T.append(BVHTree.FromPolygons([M @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]))
    def z(x, y): h = [q[0].z for t in T for q in [t.ray_cast(Vector((x, y, H + 5.0)), Vector((0, 0, -1)))] if q[0] is not None]; return max(h) if h else None
    ab = 0.5 * min(D["abre"] * alto, 0.62 * L if D["postura"] == "lado" else 0.80 * max(W, 0.35)); pie = [(0, -ab), (0, ab)] if D["postura"] == "lado" else [(-ab, 0), (ab, 0)]; mejor = None; k = int(D.get("puesto") or 0); salta = 0
    for y in [s * q for q in np.arange(0, 0.36 * L, 0.15) for s in ((1, -1) if q else (1,))]:
        h = [z(x + a, y + b) for x in (0.0,) for a, b in (*pie, (0, 0))]
        if any(v is None for v in h): continue
        nota = max(h) - min(h) + (0.5 if H > 1.2 and max(h) > 0.72 * H else 0) + 0.02 * abs(y) / L
        if nota < 0.05 and salta < k and (mejor is None or abs(y - mejor[1][1]) > 0.8): salta += 1; mejor = (nota, (0.0, float(y), float(max(h)))); continue      # los sitios de los que ya van en ella
        if mejor is None or nota < mejor[0] - 0.01 or salta and abs(y - mejor[1][1]) > 0.8 and nota < 0.05: mejor = (nota, (0.0, float(y), float(max(h))))
        if nota < 0.03 and salta >= k: break
    return tuple(v * float(e.scale[0]) for v in (mejor[1] if mejor else (0.0, 0.0, H)))


def de_escena(per, obj, S, total, semilla, avisos, cabe=None):
    """Con el agua ya corriendo: a cada uno su apoyo (`P.apoyo`), y a quien surfea una ola para él, más allá de la rompiente, que pasa por delante de la cámara a mitad del plano. `cabe`: cuánto hay libre hacia un lado."""
    A_ = S.parajes[0] if S.parajes else None; T = total / FPS; k = 0
    for P in per:
        D = P.sobre
        if not D: continue
        e, o, _ = obj[D["objeto"]]; me = tuple(float(v) for v in e["mide"]); az = semilla + 17 * per.index(P); al = float(P.alto or 1.7); b = next((b for b in A_.barcas if b.get("objeto") is e), None) if A_ else None; en = cubierta(e, D, al); P.objeto = e; P.lleva_el_agua = b is not None
        D["pie"] = D["pie"] or (1 if D["hacia"] >= 0 else -1)      # de cara a la playa, que es donde está la cámara
        if D["sobre"] == "ola" and A_ and A_.clase == "mar" and A_.O is not None and A_.otra is None:
            ola = float(A_.D["ola"]); al_ = float(D.get("ola") or np.clip(2.5 * ola, 1.05, 2.9)); O = Ola(al_, D["hacia"] or 1, semilla=az, dura=T); fin = float(A_.C.y[-1]) + A_.une + 3.4 * al_ + 2.5; O.p0 = np.array([(0.0, 9.0, -9.0, 17.0)[k % 4] - O.d * (O.v * T / 2 + 2.9), fin + O.c * T + 19.0 * k]); k += 1
            E = apoyo(D, total, agua=lambda x, y, s: A_.O.altura(x, y, s + A_.t0), ola=O, medidas=me, semilla=az); E.en = np.array(en)
        elif b: E = de_barca(b, D, en, me, az)
        else:                                                  # por el suelo, o donde se haya quedado la cosa
            en_agua = D["sobre"] != "suelo"; x, y = P.sitio[:2] if not en_agua else e.location[:2]; ru = float(P.giro) if P.giro else 68.0 * (1 if D["hacia"] >= 0 else -1); D = {**D, "sobre": "suelo", **({"vel": 0.0, "curva": 0.0} if en_agua else {})}; v = float(D.get("vel") or 0.0); h = np.array(MV._hacia(ru))
            if v and cabe: hay = 2 * min(cabe((x, y), h, v * T / 2, S), cabe((x, y), -h, v * T / 2, S)); D["vel"] = min(v, max(0.0, hay / T)); hay < v * T - 0.1 and avisos.append(f"{P.id}: hacia donde va solo hay {hay:.0f} m libres; va más despacio")
            E = apoyo(D, total, (x, y), ru, S.alto, medidas=me, semilla=az); E.en = np.array(en)
        P.apoyo = E; P.sitio = tuple(float(v) for v in E.p[MARGEN])


def suena(P):
    """Lo que se oye mientras va: la ola rompiendo todo el rato y cada golpe de la tabla al girar; o las ruedas."""
    import parajes as PA
    E = P.apoyo; T = E.n / FPS; gi = alisa(np.abs(np.gradient(np.unwrap(np.arctan2(E.v[:, 1], E.v[:, 0])))) * FPS, 2)
    if E.ola: return [{"seg": 0.0, "que": "ola que rompe", "fuerza": round(float(np.clip(E.ola.H / 2.4, 0.3, 1)), 2), "hasta": round(T, 2)}] + [{"seg": round(f / FPS, 2), "que": "tabla que corta el agua", "quien": P.id, "fuerza": round(float(np.clip(v / 1.5, 0.2, 1)), 2)} for f, v in PA.picos(gi, 0.3)]
    return [{"seg": 0.0, "que": f"{P.sobre['que']} rodando" if P.sobre["clase"] == "monopatin" else f"{P.sobre['que']} que se desliza", "quien": P.id, "fuerza": 0.6, "hasta": round(T, 2)}] if E.sobre == "suelo" and float(E.D.get("vel") or 0) > 0.5 else []


def planos(P, total, desde=0.0):
    """Sin que nadie pida cámara: primero, dónde está y qué lo lleva; luego, él. `desde`: el segundo en que se le empieza a mirar."""
    T = total / FPS - desde; s = 1 if (P.apoyo.v[:, 0].mean() >= 0) else -1; r = [{"de": round(desde, 2), "plano": "general", "a": P.id, "lado": s * 24, "altura": 5, "sigue": True}]; return r + ([{"de": round(desde + 0.52 * T, 2), "plano": "entero", "a": P.id, "lado": s * 38, "altura": 4, "sigue": True}] if T >= 4.2 else [])


def monta(per, S, col, total, esc):
    """La ola de cada uno, lo que salta, y su tabla en marcha. Devuelve lo que la cámara no tiene que esquivar."""
    import json

    import bpy
    import superficie as SU
    from comun import coleccion
    r, q = [], json.loads(esc.get("apoyos", "{}")); A_ = S.parajes[0] if S.parajes else None
    for P in per:
        E = P.apoyo
        if not E: continue
        if not P.lleva_el_agua: anima(P.objeto, E)
        if E.ola: c = coleccion("Ola", col); r.append(monta_ola(E.ola, A_.O, c, bpy.data.materials["Agua del mar"], total, A_.t0, f"Ola que rompe · {P.id}", E)); J = rocio(E, E.ola, A_.O, A_.t0, np.random.default_rng(E.semilla + 5), {"previa": 0.4}.get(S.calidad, 1.0)); g = SU.gotas(J, c, f"Gotas de la ola · {P.id}", A_.viento, blanca=True) if J else None; g and r.append(g)
        if A_: A_.sucesos += suena(P)
        q[P.id] = {"objeto": P.objeto.name, "en": [round(float(v), 4) for v in E.en], **({"ola": r[0].name} if E.ola else {}), **comprueba(E)}
    esc["apoyos"] = json.dumps(q, ensure_ascii=False); return r


def sube(E, rig, talle=None):
    """Quien va encima, con sus medidas: el cuerpo entero, ya resuelto."""
    E.talle = talle or FA.Talle.de(rig); return postura(E, E.talle)


def anima(o, E):
    """El objeto, por donde va el apoyo: una clave por fotograma."""
    import bpy
    from movimiento import canal, curva
    a = bpy.data.actions.new(f"{o.name} · lleva a alguien"); ra, b = canal(a, o); ad = o.animation_data or o.animation_data_create(); ad.action = a; ad.action_slot = ra; o.rotation_mode = "QUATERNION"; import manejo as MJ; [curva(b, "location", i, E.p[:, i]) for i in range(3)]; q = MJ._cua(E.R); [curva(b, "rotation_quaternion", i, q[:, i]) for i in range(4)]; o.location, o.rotation_quaternion = E.p[0], q[0]; return o


def _estela(E, O):
    """La cola de la tabla en cada fotograma, en metros de la ola: a lo largo de la cresta, y pared abajo. Desde un segundo antes de empezar."""
    n = E.n; f = np.arange(-FPS, n); i = np.clip(f, 0, n - 1); co = E.p[i] + np.einsum("nij,j->ni", E.R[i], np.array([0, 0.40 * E.medidas[1], 0])); c = O.sitio(i / FPS); a, x = (co[:, 0] - c[:, 0]) * O.d, c[:, 1] - co[:, 1]; return np.stack([a, O.sube(a, np.maximum(x, 0.05))], 1)


def monta_ola(O, mar, col, mat, total, t0=0.0, nombre="Ola que rompe", E=None):
    """La ola, en su malla: viaja entera, y por encima le pasan las olas pequeñas y el agua del mar, que no viaja con ella: sube por la pared, y se lleva hacia arriba y hacia atrás la espuma y la estela de la tabla de `E`. `mar`: su mar.Oleaje. Devuelve el objeto."""
    import bpy
    import superficie as SU
    from comun import coloca
    a = np.concatenate([-np.geomspace(4.0, O.fin, 60)[::-1], np.linspace(-4.0, 3.0, 118)[1:-1], np.geomspace(3.0, O.fin, 64)]); X, Z, F = O.corte(a); m, k = X.shape; V = np.stack([O.d * np.broadcast_to(a[:, None], X.shape), -X, Z], -1).reshape(-1, 3); j, i = np.mgrid[0:m - 1, 0:k - 1]; j, i = j.ravel(), i.ravel(); f = np.stack([j * k + i, (j + 1) * k + i, (j + 1) * k + i + 1, j * k + i + 1], 1); f = f if O.d < 0 else f[:, ::-1]
    o = SU.malla_de(nombre, V, f, col, [mat]); SU.pon(o, "blanca", F); SU.pon(o, "largo", O.largo); SU.pon(o, "fondo_de", O.hondo); SU.pon(o, "fino", O.fino); SU.pon(o, "cresta_en", np.broadcast_to(a[:, None], X.shape)); SU.pon(o, "rueda", 0.18 * O.punta + np.clip(suave(0.9 * O.cae, 1.8 * O.cae, np.maximum(-a, 0) / O.v)[:, None] * np.minimum(1, Z / (0.25 * O.H)).clip(0, 1), 0, 1)); SU.pon(o, "alta", np.clip(Z / O.H, 0, 1)); g, n = SU._grupo(nombre); ma = lambda op, x, y=0.0: n("ShaderNodeMath", operation=op, _ent={0: x, 1: y}).outputs[0]; ve = lambda op, x, y: n("ShaderNodeVectorMath", operation=op, _ent={0: x, 1: y}).outputs[0]; at = lambda q: n("GeometryNodeInputNamedAttribute", data_type="FLOAT", _ent={"Name": q}).outputs[0]; seg = ma("DIVIDE", ma("SUBTRACT", n("GeometryNodeInputSceneTime").outputs["Frame"], 1.0), float(FPS)); geo = n("NodeGroupInput").outputs[0]
    va = n("ShaderNodeCombineXYZ", _ent={"X": ma("ADD", ma("MULTIPLY", seg, O.d * O.v), float(O.p0[0])), "Y": ma("ADD", ma("MULTIPLY", seg, -O.c), float(O.p0[1]))}).outputs[0]; po = ve("ADD", n("GeometryNodeInputPosition").outputs[0], va); s = n("ShaderNodeSeparateXYZ", _ent={"Vector": po}).outputs; gr = n("GeometryNodeGroup", node_tree=SU._olas(mar, 1.0), _ent={"Sitio": n("ShaderNodeCombineXYZ", _ent={"X": s["X"], "Y": s["Y"]}).outputs[0], "Segundo": ma("ADD", seg, float(t0)), "Cuadro": 0.25, "Afila": float(mar.q)}).outputs
    hz = n("ShaderNodeSeparateXYZ", _ent={"Vector": gr["Todas"]}).outputs["Z"]; po = ve("ADD", po, n("ShaderNodeCombineXYZ", _ent={"Z": ma("ADD", hz, float(mar.nivel))}).outputs[0])      # encima del mar de verdad, y con él
    ru = lambda e, vel, d=3.0: n("ShaderNodeTexNoise", noise_dimensions="4D", _ent={"Vector": po, "W": ma("MULTIPLY", seg, vel), "Scale": e, "Detail": d, "Roughness": 0.6}).outputs[0]; bu = ma("ADD", ma("MULTIPLY", ma("SUBTRACT", ru(0.9, 1.5), 0.5), 0.85 * O.H), ma("MULTIPLY", ma("SUBTRACT", ru(2.8, 2.6), 0.5), 0.36 * O.H)); rz = ma("MULTIPLY", ma("SUBTRACT", ru(1.7, 0.35), 0.5), 0.05 * O.H); no = n("GeometryNodeInputNormal").outputs[0]; po = ve("ADD", po, n("ShaderNodeVectorMath", operation="SCALE", _ent={0: no, "Scale": ma("ADD", ma("MULTIPLY", bu, at("rueda")), ma("MULTIPLY", rz, at("alta")))}).outputs[0])
    es = ma("MULTIPLY", at("blanca"), ma("ADD", 1.10, ma("MULTIPLY", ru(1.4, 0.8), 0.80)))
    if E is not None:                                          # la estela: por dónde pasó la cola hace un momento, llevada por el agua
        tb = SU._puntos(f"{nombre} · estela (tabla)", np.column_stack([_estela(E, O), np.zeros(E.n + FPS)])); ri, ro = n("GeometryNodeRepeatInput"), n("GeometryNodeRepeatOutput"); ri.pair_with_output(ro); [ro.repeat_items.remove(x) for x in list(ro.repeat_items)]; ro.repeat_items.new("FLOAT", "Queda"); ri.inputs["Iterations"].default_value = 18; it = ri.outputs["Iteration"]; ha = ma("MULTIPLY", it, 0.05); ge = n("GeometryNodeObjectInfo", _ent={"Object": tb}).outputs["Geometry"]
        p = n("ShaderNodeSeparateXYZ", _ent={"Vector": n("GeometryNodeSampleIndex", data_type="FLOAT_VECTOR", domain="POINT", clamp=True, _ent={"Geometry": ge, "Value": n("GeometryNodeInputPosition").outputs[0], "Index": n("FunctionNodeFloatToInt", rounding_mode="ROUND", _ent={0: ma("SUBTRACT", ma("MULTIPLY", ma("ADD", seg, 1.0), float(FPS)), ma("MULTIPLY", ha, float(FPS)))}).outputs[0]}).outputs[0]}).outputs; da = ma("SUBTRACT", at("cresta_en"), ma("SUBTRACT", p["X"], ma("MULTIPLY", ha, float(O.v)))); dl = ma("SUBTRACT", at("largo"), ma("SUBTRACT", p["Y"], ma("MULTIPLY", ha, 0.80 * float(O.c)))); di = ma("SQRT", ma("ADD", ma("MULTIPLY", da, da), ma("MULTIPLY", dl, dl))); an = ma("ADD", 0.16, ma("MULTIPLY", ha, 0.55))
        q = ma("MULTIPLY", n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": ma("DIVIDE", di, an), "From Min": 1.25, "From Max": 0.35}).outputs[0], ma("SUBTRACT", 1.0, ma("MULTIPLY", ha, 0.72))); g.links.new(ma("MAXIMUM", ri.outputs["Queda"], q), ro.inputs["Queda"]); es = ma("MAXIMUM", es, ma("MULTIPLY", ro.outputs["Queda"], ma("ADD", 0.55, ma("MULTIPLY", ru(3.0, 1.0), 0.75))))
    va_y = ma("SUBTRACT", ma("SUBTRACT", float(O.p0[1]), ma("MULTIPLY", seg, O.c)), at("largo")); lle = lambda w: n("ShaderNodeCombineXYZ", _ent={"X": s["X"], "Y": va_y, "Z": ma("ADD", ma("MULTIPLY", seg, 0.22), w)}).outputs[0]
    for q, v_, tp in (("lleva_a", lle(0.0), "FLOAT_VECTOR"), ("lleva_b", lle(5.0), "FLOAT_VECTOR"), ("peso", 0.5, "FLOAT"), ("espuma", es, "FLOAT"), ("hondo", at("fondo_de"), "FLOAT"), ("veloz", 0.5 + 0.10 * float(mar.viento), "FLOAT"), ("cresta", at("alta"), "FLOAT")): geo = n("GeometryNodeStoreNamedAttribute", data_type=tp, domain="POINT", _ent={"Geometry": geo, "Name": q, "Value": v_}).outputs[0]
    g.links.new(n("GeometryNodeSetPosition", _ent={"Geometry": geo, "Position": po}).outputs[0], n("NodeGroupOutput").inputs[0]); coloca(g); o.modifiers.new("Viaja", "NODES").node_group = g; o["agua"] = True; return o


def rocio(E, O, mar, t0, az, cuanto=1.0):
    """Lo que salta: el labio al caer, el polvo de agua que el viento le arranca a la cresta, y el abanico que levanta la tabla al girar."""
    import agua as A
    Q = []; H = O.H; _une = lambda v: np.asarray(v, float) / max(1e-6, float(np.linalg.norm(v))); V = np.array([O.d * O.v, -O.c, 0.0]); nivel = lambda x, y, t: mar.altura(np.array(float(x)), np.array(float(y)), t + t0)
    gi = np.abs(np.gradient(np.unwrap(np.arctan2(E.v[:, 1], E.v[:, 0])))) * FPS; gi = alisa(gi, 2)
    for f in range(-20, E.n):
        t = f / FPS; c = O.sitio(t); zm = float(nivel(*c, t)); n = az.poisson(26 * cuanto); a = -O.v * O.cae * az.uniform(0.95, 1.9, n); x = 0.42 * H + O.echa * O.cae * az.uniform(0.85, 1.25, n)      # donde cae el labio
        Q.append(A.gotas(n, np.stack([c[0] + O.d * a, c[1] - x, zm + 0.10 * H + 0 * a], 1), V * 0.75 + np.stack([az.normal(0, 0.7, n), az.normal(-0.5, 0.8, n), az.uniform(1.0, 3.6, n) * np.sqrt(H / 1.4)], 1), t + az.uniform(0, 1 / FPS, n), 0.016, az))
        n = az.poisson(30 * cuanto); a = az.uniform(-2.2, 2.6, n) ; Q.append(A.gotas(n, np.stack([c[0] + O.d * a, c[1] - 0.35 * H * np.exp(-np.maximum(a, 0) / 3), zm + O.alto(a) * 1.0], 1), V * az.uniform(0.35, 0.8, (n, 1)) + np.stack([az.normal(0, 0.35, n), az.normal(0.3, 0.4, n), az.uniform(0.2, 1.5, n)], 1), t + az.uniform(0, 1 / FPS, n), 0.007, az))
        if f < 0: continue
        fu = float(np.clip(0.25 + 1.4 * gi[f], 0.2, 2.2)); n = az.poisson(34 * fu * cuanto); W, L, _ = E.medidas; at = E.p[f] + E.R[f] @ np.array([0, 0.40 * L, 0.0]); la = E.R[f][:, 0] * -O.d; u = -_une(E.v[f]); w = np.array([0, 0, 1.0]); lado = az.choice([-1, 1], n, p=[0.3, 0.7])[:, None]
        Q.append(A.gotas(n, at + la * lado * W * 0.4 + u * az.uniform(0, 0.3, (n, 1)), E.v[f] * 0.35 + (u * az.uniform(0.2, 1.4, (n, 1)) + la * lado * az.uniform(0.4, 1.9, (n, 1)) + w * az.uniform(0.6, 2.6, (n, 1))) * (0.55 + 0.5 * fu), t + az.uniform(0, 1 / FPS, n), 0.008, az))
    J = A.junta(Q)
    if J: A.cae(J, lambda x, y, t: mar.altura(x, y, t + t0) + 0.02, (0.0, 0.0), 2.4)
    return J
