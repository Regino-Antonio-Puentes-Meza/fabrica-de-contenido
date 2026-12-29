"""Trabajar con una herramienta en las manos: por dónde va la herramienta, cómo se pone el cuerpo para llevarla y dónde la coge cada mano. Nada está grabado: cada palada
sale de dónde entra la hoja (`tierra.paladas`), del cuerpo de quien cava, del ritmo y del ánimo, y no hay dos iguales.

    prepara(trabajo, talle, segundos)      todo lo que pasa, en números:
        reparte      cuántas paladas caben en el plano, y dónde se salta el tiempo si no caben todas
        agenda       cuándo empieza y acaba cada parte de cada palada
        recorrido    la herramienta, fotograma a fotograma: la punta, hacia dónde va el mango y cuánto está girada; sin cruzar la tierra (`salva`) ni darle en el cuerpo (`cuanto_vence`)
        cuerpo       la postura: se busca la que deja las dos manos en el mango, los pies en su sitio y el peso encima de ellos
        aparta       el mango, por fuera del cuerpo y de la ropa: `Talle.bulto` es lo que abulta, medido de la malla con lo que lleva puesto
        agarra       cómo la coge cada mano, y `nudillos`, cuánto se cierra cada dedo hasta tocarla
        mirada       a dónde mira
    capas(…)                               eso, a los mandos del esqueleto (lo pide actuacion.py)
    monta(…)                               y a Blender: la herramienta, el hoyo, el montón y los terrones

Las cuentas son de numpy, sin Blender. Se hacen siempre con el montón a la izquierda (+x), la mano izquierda abajo y el pie derecho en la hoja; si va al otro lado, `espejo` le da la
vuelta a todo. Metros y grados, en el sistema de quien trabaja: él mira a -y y su izquierda es +x."""
import json
from types import SimpleNamespace

import numpy as np

import tierra as TI
import trabajos as TR
from movimiento import FPS, _eje, _rot, _une, alisa, suave

DEDOS = ("f_index", "f_middle", "f_ring", "f_pinky", "thumb")


# ---- la herramienta
def util(H, alto):
    """La herramienta, de la talla de quien la lleva: nadie cava a gusto con una pala que le llega al hombro."""
    e = float(np.clip(alto / 1.80, 0.55, 1.0)); return {**H, "escala": e, **{k: H[k] * e for k in ("ancho", "clava", "largo", "pisa", "lado")}, "litros": H["litros"] * e ** 2.5, "radio": tuple(r * e for r in H["radio"])}


# ---- el cuerpo que trabaja
class Talle:
    """Las medidas del esqueleto en reposo. `B(hueso, "cabeza" | "cola")` da su sitio en metros, y `B(hueso, "ejes")`, sus ejes en columnas."""
    def __init__(s, B, alto):
        p = lambda n, q="cabeza": np.array(B(n, q), float); d = lambda a, b: float(np.linalg.norm(a - b)); s.alto = float(alto); s.k = s.alto / 1.7; s.torso, s.pecho, s.esp, s.cuello, s.cabeza = p("torso"), p("chest"), p("DEF-spine.003"), p("neck"), p("head"); s.coronilla = p("DEF-spine.006", "cola"); s.hombro, s.codo, s.muneca, s.cadera, s.rodilla, s.tobillo, s.bola, s.dedo = ({l: p(n + "." + l) for l in "LR"} for n in ("ORG-upper_arm", "ORG-forearm", "ORG-hand", "ORG-thigh", "ORG-shin", "ORG-foot", "ORG-toe", "ORG-toe")); s.punta = {l: p("ORG-toe." + l, "cola") for l in "LR"}
        s.brazo, s.ante, s.muslo, s.espinilla = d(s.hombro["L"], s.codo["L"]), d(s.codo["L"], s.muneca["L"]), d(s.cadera["L"], s.rodilla["L"]), d(s.rodilla["L"], s.tobillo["L"]); s.arm, s.pierna = s.brazo + s.ante, s.muslo + s.espinilla; s.mano = {}
        for l in "LR":                                         # hacia dónde van los dedos y a dónde mira la palma, en reposo (como en agarre.py)
            m = s.muneca[l]; f = _une(p("ORG-f_middle.01." + l) - m); n = _une(np.cross(p("ORG-f_index.01." + l) - p("ORG-f_pinky.01." + l), f)); q = p("ORG-f_middle.03." + l, "cola") - p("ORG-f_middle.01." + l); n = -n if n @ (q - f * (q @ f)) < 0 else n; n = _une(n - f * (n @ f)); s.mano[l] = SimpleNamespace(f=f, n=n, largo=d(p("ORG-f_middle.01." + l), m), dedos={q: [p(f"ORG-{q}.0{j}.{l}") for j in (1, 2, 3)] + [p(f"ORG-{q}.03.{l}", "cola")] for q in DEDOS}, ejes={q: [np.array(B(f"{q}.0{j}.{l}", "ejes"), float) for j in (1, 2, 3)] for q in DEDOS})

        s.bulto = {q: np.array(v) * s.k if q != "falda" else v for q, v in BULTO.items()}

    @classmethod
    def de(cls, rig):
        """Las de ese personaje, con lo que lleve puesto."""
        import bpy
        from comun import coords
        e = float(rig.scale[0]); b = rig.data.bones; t = cls(lambda n, q: np.array(b[n].matrix_local.to_3x3()) if q == "ejes" else np.array(b[n].head_local if q == "cabeza" else b[n].tail_local) * e, rig["alto"] * e); P = []
        for o in bpy.data.objects:
            if o.type != "MESH" or o.library or not o.parent or rig not in (o.parent, o.parent.parent) or o.hide_render or not (o.name.startswith("piel") or str(o.get("pieza", "")).split("|")[0] in ("arriba", "abajo", "entero", "cosido")): continue
            g = {x.index for x in o.vertex_groups if any(q in x.name for q in ("arm", "hand", "DEF-f_", "thumb", "palm"))}; no = np.array([sum(x.weight for x in v.groups if x.group in g) < 0.5 for v in o.data.vertices], bool); P.append(coords(o.data.vertices)[no] * e)
        if P: t.bulto = abulta(t, np.concatenate(P).astype(float))
        return t


# lo que abulta quien no se ha medido, con 1,70 m: medio ancho y fondo del tronco, de la cadera al cuello; el grueso de la pierna por delante, de la cadera al tobillo; y hasta dónde llega la falda (1, la rodilla; 2, el tobillo)
BULTO = dict(a=[0.175, 0.170, 0.165, 0.163, 0.166, 0.172, 0.185, 0.184, 0.184, 0.170, 0.110], f=[0.155, 0.163, 0.172, 0.176, 0.180, 0.175, 0.168, 0.157, 0.132, 0.095, 0.070], r=[0.140, 0.125, 0.118, 0.110, 0.100, 0.088, 0.072, 0.063, 0.060, 0.060, 0.062, 0.066, 0.070], falda=0.4)


def abulta(t, p):
    """De los puntos del cuerpo y de la ropa en reposo (sin los brazos), lo que hay que rodear: como `BULTO`, en metros. Vale para cualquier cuerpo y cualquier ropa: una falda es tela entre las dos piernas."""
    k, (ca, ro, to), es, cu = t.k, (t.cadera["L"], t.rodilla["L"], t.tobillo["L"]), t.esp, t.cuello; eje = lambda z: np.interp(z, [ca[2], es[2], cu[2]], [ca[1], es[1], cu[1]]); a, f, r = [], [], []; hay = lambda c, x, por: float(np.percentile(x, por)) if len(c) > 2 else None
    for z in np.linspace(ca[2], cu[2], 11): c = p[np.abs(p[:, 2] - z) < 0.02 * k]; a.append(hay(c, np.abs(c[:, 0]), 97)); c = c[np.abs(c[:, 0]) < 0.75 * (a[-1] or 1)]; f.append(hay(c, eje(z) - c[:, 1], 94))
    for w in np.linspace(0, 2, 13): A, D, x = (ca, ro, w) if w < 1 else (ro, to, w - 1); q = A + (D - A) * x; m = np.abs(p[:, 2] - q[2]) < 0.02 * k; c = p[m & (p[:, 0] > 0.01 * k) & (np.abs(p[:, 0] - q[0]) < 0.05 * k)]; r.append(hay(c, q[1] - c[:, 1], 92)); c = p[m & (p[:, 0] > 0)]; r[-1] = min(r[-1], float(q[0] - c[:, 0].min())) if len(c) > 2 and r[-1] and not (m & (np.abs(p[:, 0]) < 0.02 * k)).any() else r[-1]      # por delante o por dentro, lo que menos: por ahí pasa el mango
    v = {q: np.array([y if y is not None else b * k for y, b in zip(x, BULTO[q])]) for q, x in (("a", a), ("f", f), ("r", r))}; m = p[(np.abs(p[:, 0]) < 0.025 * k) & (p[:, 2] < ca[2] - 0.12 * k) & (p[:, 1] < 0)]; h = float(m[:, 2].min()) if len(m) else ca[2]; v["r"][1:] = np.minimum(v["r"][1:], 1.6 * np.maximum.accumulate(v["r"][::-1])[::-1][1:])
    v["falda"] = float((ca[2] - h) / (ca[2] - ro[2]) if h > ro[2] else 1 + (ro[2] - h) / (ro[2] - to[2])); return v


def _rodillas(t, q, tob, rod):
    """Dónde queda cada rodilla con esas caderas y esos tobillos. `rod`: hacia dónde apunta, en grados."""
    r = {}
    for l in "LR": J = q["cadera"][l]; d = tob[l] - J; L = np.maximum(1e-6, np.linalg.norm(d, axis=1)); u = d / L[:, None]; Lc = np.clip(L, 0.05, 0.999 * t.pierna); x = (t.muslo ** 2 - t.espinilla ** 2 + Lc ** 2) / (2 * Lc); h = np.sqrt(np.maximum(1e-8, t.muslo ** 2 - x ** 2)); g = np.radians(rod[l]); fw = np.stack([np.sin(g), -np.cos(g), 0 * g], 1); r[l] = J + u * x[:, None] + _une(fw - (fw * u).sum(1, keepdims=True) * u) * h[:, None]
    return r


LARGO_S = np.linspace(0.36, 1.0, 8)      # por dónde se mira el mango, de la hoja a la empuñadura


def estorba(t, q, U, pi):
    """Lo que el mango, y las manos que van en él, se meten en el cuerpo o en la ropa, en metros (N, por dónde del mango, en qué parte); en negativo, lo que les falta para tocarlos."""
    b, Lg = t.bulto, U.H["largo"]; s = LARGO_S * Lg; H = U.P[:, None] + U.u[:, None] * s[None, :, None]; gr = U.H["radio"][0] + 0.004 + 0.030 * t.k * np.maximum(np.exp(-((s - np.asarray(U.abajo)[:, None]) / 0.06) ** 2), np.exp(-((s - Lg) / 0.05) ** 2)); r = []; tob, rod = {l: pi[l].P for l in "LR"}, {l: pi[l].rod for l in "LR"}; J, K = q["cadera"], _rodillas(t, q, tob, rod)
    W, we = np.linspace(0, 1, 11), (t.esp[2] - t.cadera["L"][2]) / (t.cuello[2] - t.cadera["L"][2]); W2 = np.linspace(0, 2, 13)
    for A, D, M, w0, w1 in ((0.5 * (J["L"] + J["R"]), q["esp"], q["Rt"], 0.0, we), (q["esp"], q["cuello"], q["Rp"], we, 1.0)):      # el tronco, en dos trozos: por dónde lo cruza, y cuánto le falta para salir
        e = D - A; w = np.einsum("nmj,nj->nm", H - A[:, None], e) / (e * e).sum(1)[:, None]; c = np.clip(w, 0, 1); v = H - A[:, None] - c[..., None] * e[:, None]; x, y = np.einsum("nmj,nj->nm", v, M[:, :, 0]), np.einsum("nmj,nj->nm", v, M[:, :, 1]); c = w0 + c * (w1 - w0); L = np.sqrt(x * x + y * y + 1e-8); ro = np.sqrt((x / (np.interp(c, W, b["a"]) + gr)) ** 2 + (y / (np.interp(c, W, b["f"]) + gr)) ** 2) + 1e-6; r.append(np.minimum(L / ro - L, 0.35) - 2.0 * np.maximum(0, np.abs(w - 0.5) - 0.55) * np.sqrt((e * e).sum(1))[:, None])
    for f in (0.0, 1.0) if b["falda"] < 0.05 else (0.0, 0.25, 0.5, 0.75, 1.0):      # las piernas y, con falda, la tela de una a otra
        P = [J["L"] * (1 - f) + J["R"] * f, K["L"] * (1 - f) + K["R"] * f, tob["L"] * (1 - f) + tob["R"] * f]
        for w0 in (0, 1):
            if f in (0.25, 0.5, 0.75) and b["falda"] <= w0: continue
            e = P[w0 + 1] - P[w0]; w = np.clip(np.einsum("nmj,nj->nm", H - P[w0][:, None], e) / (e * e).sum(1)[:, None], 0, 1); v = H - P[w0][:, None] - w[..., None] * e[:, None]; r.append(np.interp(w0 + w, W2, b["r"]) + gr - np.sqrt((v * v).sum(2) + 1e-8) - (0.0 if f in (0.0, 1.0) else 1.0) * np.maximum(0, w0 + w - b["falda"]))
    return np.stack(r, 2)


def _lleva_torso(x):
    """El tronco y el pecho: los giros y el sitio, de los nueve números de cada fotograma."""
    Rt = _rot("z", x[:, 5]) @ _rot("y", x[:, 4]) @ _rot("x", x[:, 3]); Rc = _rot("z", x[:, 8]) @ _rot("y", x[:, 7]) @ _rot("x", x[:, 6]); return Rt, Rc


def _huesos(t, x):
    """Dónde quedan hombros, caderas, cuello y cabeza con esa postura (N, 3). Es lo que hacen `torso` y `chest` de Rigify, con milímetros de error."""
    Rt, Rc = _lleva_torso(x); Rm = _rot("z", x[:, 8] / 2) @ _rot("y", x[:, 7] / 2) @ _rot("x", x[:, 6] / 2); de = lambda R, v: np.einsum("nij,j->ni", R, v); al = lambda q: t.torso + x[:, :3] + np.einsum("nij,nj->ni", Rt, q - t.torso)
    p3 = t.pecho + de(Rm, t.esp - t.pecho); H = {l: al(p3 + de(Rc, t.hombro[l] - t.esp)) for l in "LR"}; J = {l: al(np.broadcast_to(t.cadera[l], (len(x), 3))) for l in "LR"}; cu = al(p3 + de(Rc, t.cuello - t.esp)); return dict(hombro=H, cadera=J, cuello=cu, pecho=al(np.broadcast_to(t.pecho, (len(x), 3))), esp=al(p3), cabeza=al(p3 + de(Rc, t.cabeza - t.esp)), Rt=Rt, Rp=Rt @ Rc)


# ---- el tiempo
def agenda(ps, W, H, segundos, semilla, desde=0.0, cansado=0.0, acaba=True):
    """Las paladas que caben, con sus momentos: [{"p", "cerca", "toca", "dentro", "suelta", "boca", "arriba", "lanza", "fin", "cae"}…] y el descanso del final, si queda sitio. Segundos."""
    az = np.random.default_rng(int(semilla) + 21); r, t = [], desde
    for p in ps:
        F = {k: v / W["ritmo"] * az.uniform(0.93, 1.08) for k, v in H["fases"].items()}; F["clava"] *= 0.75 + 0.6 * W["_M"]["dureza"]; F["apunta"] *= 1.0 + 0.25 * cansado * az.random(); F["echa"] = max(0.42, F["echa"]); F["palanca"] *= 1.2 if p.get("pie") else 1.0; F["levanta"] = max(0.42, F["levanta"]) + 0.08 + 0.9 * float(np.clip(-p["E"][2], 0, 0.8)) / W["ritmo"] ** 0.5; a = dict(p=p, cerca=t); t0 = t
        for k, n in (("apunta", "toca"), ("clava", "dentro"), ("palanca", "suelta"), ("levanta", "arriba"), ("echa", "lanza")): t0 += F[k]; a[n] = t0
        sube = max(0.0, -p["E"][2]) + 0.17; a["boca"] = a["suelta"] + (a["arriba"] - a["suelta"]) * float(np.clip((sube + 0.10) / (sube + 0.45), 0.42, 0.70)); a["fin"] = t0 + 0.24; a["cae"] = t0 + 0.36; t = max(t0 + F["vuelve"], a["fin"] + 0.42); a["vuelve"] = t
        if a["fin"] > segundos - (0.0 if not acaba else 0.15) and r: break
        r.append(a)
    return r


def _hermite(ts, vs, ve, t):
    """Una curva que pasa por esas claves con esa velocidad en cada una (None: la que toca, según las de al lado)."""
    ts = np.array(ts, float); V = np.array([np.atleast_1d(v) for v in vs], float); m = np.zeros_like(V)
    for i in range(len(ts)):
        if ve[i] is not None: m[i] = ve[i]
        elif 0 < i < len(ts) - 1: a, b = (V[i] - V[i - 1]) / max(1e-6, ts[i] - ts[i - 1]), (V[i + 1] - V[i]) / max(1e-6, ts[i + 1] - ts[i]); m[i] = np.where(a * b > 0, 2 * a * b / np.where(np.abs(a + b) < 1e-9, 1, a + b), 0)      # sin pasarse de largo
    j = np.clip(np.searchsorted(ts, t, "right") - 1, 0, len(ts) - 2); h = (ts[j + 1] - ts[j])[:, None]; u = np.clip((t - ts[j]) / h[:, 0], 0, 1)[:, None]; return (2 * u ** 3 - 3 * u ** 2 + 1) * V[j] + (u ** 3 - 2 * u ** 2 + u) * h * m[j] + (-2 * u ** 3 + 3 * u ** 2) * V[j + 1] + (u ** 3 - u ** 2) * h * m[j + 1]


def mango(th, az):
    """Hacia dónde sube el mango: vencido `th` grados desde la vertical, hacia el lado contrario al que mira la hoja (`az`: 0, al frente; positivo, a su izquierda)."""
    t, a = np.radians(th), np.radians(az); return np.stack([-np.sin(a) * np.sin(t), np.cos(a) * np.sin(t), np.cos(t) * np.ones_like(a)], -1)


def ejes(th, az, ro):
    """La base de la herramienta (…, 3, 3): x, a lo ancho de la hoja; -y, la cara que lleva la tierra; z, el mango. `ro`: cuánto gira sobre él."""
    u = mango(th, az); t, a = np.radians(th), np.radians(az); y = np.stack([-np.sin(a) * np.cos(t), np.cos(a) * np.cos(t), -np.sin(t) * np.ones_like(a)], -1); x = np.cross(y, u); return np.stack([x, y, u], -1) @ _rot("z", ro)


def cuanto_vence(t, Lg, P, a, th0):
    """Hasta cuántos grados se puede vencer el mango, girando en `P` y con `Lg` metros hasta la empuñadura, sin que ella dé en el cuerpo: por delante de los muslos, que al agacharse salen más; o por detrás, si pasa por
    fuera de la cadera. Como poco, `th0`."""
    th = np.arange(th0, 57.0); G = np.asarray(P, float) + Lg * mango(th, np.full(len(th), float(a))); fuera = G[:, 0] < -(t.bulto["a"][0] + 0.075 * t.k); bien = G[:, 1] < np.where(fuera, 0.14, -0.04 - 0.35 * np.clip(0.75 - G[:, 2] / t.k, 0, 0.5)) * t.k; return float(th[bien].max(initial=th0))


def salva(H, P, R, suelo, hoja=None):
    """Lo menos que hay que mover la herramienta para que no cruce la tierra. Por fotograma, los metros que se va hacia donde mira la hoja y, si con eso no basta, los grados que se endereza el mango. `suelo(x, y)`: el de ese
    momento; `hoja`: cuándo cuenta también ella (mientras corta, no). Sin decirlo, es que va a entrar: cuenta entera, con sus lados, y no se endereza, que ahí está la rodilla de quien la pisa."""
    entra = hoja is None; la, giros, pesa = ((-0.36 * H["ancho"], 0.0, 0.36 * H["ancho"]), (0.0,), 3) if entra else ((0.0,), (0.0, 3.0, 6.0, 9.0, 12.0), 8); n = len(P); hoja = np.ones(n, bool) if entra else np.asarray(hoja, bool); s, z = np.linspace(H["pisa"] + 0.012, H["largo"], 40), np.linspace(0.02, H["pisa"], 8); k = 8 * len(la); r = np.r_[np.full(40, H["radio"][0] + 0.002), np.zeros(k)]; cu = np.concatenate([np.ones((n, 40), bool), np.repeat(hoja[:, None], k, 1)], 1); D = np.arange(0, 0.36, 0.006); va, gi, falta, no = np.zeros(n), np.zeros(n), np.full(n, 9.9), np.full(n, 99.0)
    for g in giros:                                            # un roce no vale un paseo: cada centímetro que se mete cuenta como `pesa` de moverla, y cada grado, como un tercio
        i = np.nonzero(falta > 0.004)[0]
        if not len(i): break
        Q = R[i] @ _rot("x", g); X = np.concatenate([Q[:, None, :, 2] * s[:, None]] + [Q[:, None, :, 2] * z[:, None] + Q[:, None, :, 0] * x for x in la], 1) + P[i][:, None]; m = np.empty((len(i), len(D)))
        for j, d in enumerate(D): W = X - (Q[:, :, 1] * d)[:, None]; m[:, j] = np.where(cu[i], suelo(W[..., 0], W[..., 1]) + r - W[..., 2], 0.0).max(1).clip(0)
        co = pesa * m + D + 0.0033 * g; c = co.argmin(1); f = np.arange(len(i)); w = co[f, c] < no[i]; j = i[w]; no[j], va[j], gi[j], falta[j] = co[f, c][w], D[c[w]], g, m[f, c][w]
    return va, gi


def libra(H, A, T, P, R):
    """La herramienta por el hueco, en todo su recorrido: al entrar, sin cortar el borde; en la palanca, el mango apoyado en él; y al salir, sin llevarse la pared. Lo mismo que `salva`, sin tirones."""
    n = len(T); va, gi = np.zeros(n), np.zeros(n); liso = lambda x, s: alisa(np.max([np.roll(np.pad(x, 2, "edge"), i)[2:-2] for i in range(-2, 3)], axis=0), s)
    for q in A:
        for j, m, s, w in ((0, (T >= q["cerca"]) & (T < q["toca"]), 2.4, suave(q["toca"], q["toca"] - 0.15, T)), (1, (T >= q["dentro"]) & (T <= q["arriba"]), 2.6, suave(q["dentro"], q["dentro"] + 0.15, T) * suave(q["arriba"] + 0.1, q["arriba"] - 0.1, T))):
            if m.any(): x, g = np.zeros(n), np.zeros(n); x[m], g[m] = salva(H, P[m], R[m], q["suelo"][j], T[m] >= q["suelta"] if j else None); va += liso(x, s) * w; gi += liso(g, s) * w
    return va, gi


def recorrido(A, W, t, H, F, n, semilla, cansado=0.0, alto=None, acaba=True):
    """La herramienta en cada fotograma, desde el segundo 0. Cada palada de `A` lleva en `blanco` a dónde echa la tierra. `acaba`: al terminar se apoya en ella; si no, va a por la siguiente. `alto(x, y)`: el suelo que pisa. Devuelve P (la punta), th, az, ro, y dónde coge cada mano (`abajo`: a cuánto de la punta)."""
    T = np.arange(n) / FPS; k, Hh = t.k, t.alto; Lg = H["largo"]; az = np.random.default_rng(int(semilla) + 31); K = []; S = []; alza = 1 - 0.10 * cansado; suelo = alto or (lambda x, y: 0.0)      # K: (segundo, empuñadura, v, th, v, az, v, ro, v)
    def clave(s, P, th, a, ro=0.0, v=None, vth=None, vaz=None, vro=None):
        """En ese segundo, la punta en `P` y el mango así. Se guarda dónde queda la empuñadura: la mano va derecha de un sitio a otro, y es la hoja la que da la vuelta."""
        q, z = np.radians(th), np.radians(a); du = np.array([-np.sin(z) * np.cos(q), np.cos(z) * np.cos(q), -np.sin(q)]) * np.radians(vth or 0) + np.array([-np.cos(z) * np.sin(q), -np.sin(z) * np.sin(q), 0]) * np.radians(vaz or 0); K.append((s, np.asarray(P, float) + Lg * mango(th, a), None if v is None else np.asarray(v, float) + Lg * du, th, vth, a, vaz, ro, vro))
    def cerca(s, E, th, a, az_): u = mango(th, a); cb = float(np.clip((E[2] + Lg * u[2] - 0.54 * Hh) / 0.12, 0, 1)); clave(s, np.array(E) + [0, 0.03, 0.12 - 0.05 * cb + 0.04 * az_], th + 4 + 22 * cb, a + 6 * cb)      # la empuñadura, a la altura de la cintura: en alto le daría en el pecho
    cl = []
    for i, q in enumerate(A):
        p = q["p"]; E = np.array(p["E"]); th, a = p["th"], p["az"]; u = mango(th, a); d = E - u * (p["d"] - 0.02); d = q["d"] = float(max(min(p["d"], 0.12), p["d"] - max(0.0, float(q["suelo"][1](d[0], d[1])) - d[2] - 0.05) / u[2])); q["az"] = a;      # al rascar el fondo se clava menos: por debajo de ahí nadie saca nada
        cerca(q["cerca"], E, th, a, az.random()); clave(q["toca"], E, th, a, v=(0, 0, 0) if q["empuja"] else -u * 0.5, vth=0, vaz=0, vro=0)
        # la palanca: gira sobre el borde, y lo que sube al final ya va deprisa. En lo hondo, lo que deja la boca del hoyo
        tras = np.arange(0, 0.9, 0.02); bo = q["suelo"][1](E[0] - np.sin(np.radians(a)) * tras, E[1] + np.cos(np.radians(a)) * tras) - E[2]; lim = float(np.degrees(np.arctan2(tras + 0.03, np.maximum(bo, 1e-6)))[bo > 0.03].min(initial=84)) + 6; lim = min(lim, cuanto_vence(t, Lg - d, E, a, th)); q["vence"] = float(np.clip(min(th + 27 + 5 * az.random(), max(lim, th + 9)), th + 6, 48))
        ve = mango(q["vence"], a); s_ = q["suelta"] - q["tira"]; vth = 0.9 * (q["vence"] - th) / s_; fin = E - ve * (d - 0.055); clave(q["dentro"], E - u * d, th, a, v=(0, 0, 0), vth=0, vaz=0); clave(q["suelta"], fin, q["vence"], a, v=ve * 0.165 / s_ - ejes(q["vence"], a, 0.0)[:, 1] * (d - 0.055) * np.radians(vth), vth=vth, vaz=0)      # empieza a subir con la velocidad con que acaba la palanca
        # sale tirando hacia arriba, con la empuñadura por delante de la cadera, hasta que la hoja pasa por la boca; tumbarla antes sería cortar la pared
        sube = max(0.05, float(suelo(E[0], E[1])) + 0.03 - fin[2]); fin = np.array([fin[0], min(fin[1], max(F["centro"][1] - F["ancho"] / 2 + 0.05, fin[1] - 0.6 * sube)), fin[2] + sube]); clave(q["boca"], fin, max(th + 4, cuanto_vence(t, Lg, fin, a, 8.0)), a)
        # arriba, con la mano de la empuñadura en la cintura, donde el cuerpo es estrecho; y a echarla: gira la cadera y la mano va con ella, la hoja va hacia el montón y se para de golpe
        zg = [(0.590 + s * az.normal()) * Hh * alza for s in (0.010, 0.012)]; cad = max(0.19 * k, float(np.interp(zg[0] - 0.03 * k, np.linspace(t.cadera["L"][2], t.cuello[2], 11), t.bulto["a"])) + 0.05 * k); G = np.array([-cad, -0.12 * k, zg[0]]); th4, a4 = 73 + 2 * az.normal(), 13 + 3 * az.normal(); clave(q["arriba"], G - Lg * mango(th4, a4), th4, a4)
        L = np.array(q["blanco"], float); q["vira"] = float(np.clip(np.degrees(np.arctan2(L[0], -L[1])) - 36, 12, 36)); vi = np.radians(q["vira"]); G5 = np.array([-cad * np.cos(vi) + 0.05 * k * np.sin(vi), -cad * np.sin(vi) - 0.05 * k * np.cos(vi), zg[1]]); a5 = float(np.degrees(np.arctan2(L[0] - G5[0], -(L[1] - G5[1])))) - 6 + 3 * az.normal(); a5 = float(np.clip(a5, 14, 108)); th5 = 76 + 2 * az.normal(); P5 = G5 - Lg * mango(th5, a5)
        va = np.array([L[0] - P5[0], L[1] - P5[1]]); lejos = np.linalg.norm(va); va = va / max(1e-6, lejos); vh = np.clip((lejos - 0.02) / 0.42, 0.55, 2.4) * (0.85 + 0.15 * W["fuerza"]); q["v"] = np.array([va[0] * vh, va[1] * vh, 0.45]); clave(q["lanza"], P5, th5, a5, -6, v=q["v"] * [0.9, 0.9, 0.8], vaz=(a5 - a4) / (q["lanza"] - q["arriba"]) * 0.9, vro=-160)
        P6 = P5 + q["v"] * 0.10 + [0, 0, 0.02]; clave(q["fin"], P6, th5 + 7, a5 + 7, -46 - 6 * az.random(), v=(0, 0, -0.1), vth=0, vaz=0, vro=0); cl.append((q["cerca"], 0.77)); cl += [(q["dentro"], 0.82), (q["suelta"], 0.72), (q["arriba"], 0.64), (q["lanza"], 0.64), (q["fin"], 0.65)]
    ult = A[-1]["fin"] if A else 0.0
    if acaba and n / FPS > ult + 0.5:                                    # y al acabar, se apoya en ella: la punta en tierra firme, delante y a un lado
        x, y, th, a, ab = apoyo(t, H); z = float(suelo(x, y)) + 0.004; s = ult + 1.25 / W["ritmo"]; clave(s, (x, y, z), th, a, v=(0, 0, 0), vth=0, vaz=0, vro=0); clave(s + 60, (x, y, z), th, a, v=(0, 0, 0)); cl += [(s, ab), (s + 60, ab)]; S.append(s)
    elif A: q = A[-1]["p"]; cerca(ult + 0.75 / W["ritmo"], q["E"], q["th"], A[-1]["az"], 0.3); cl.append((ult + 0.75, 0.74))      # el plano se corta aquí: iba a por la siguiente
    K.sort(key=lambda q: q[0]); ts = [q[0] for q in K]; th, a, ro = (_hermite(ts, [q[i] for q in K], [q[i + 1] for q in K], T)[:, 0] for i in (3, 5, 7)); P = _hermite(ts, [q[1] for q in K], [q[2] for q in K], T) - Lg * mango(th, a); entra = np.zeros(n); pesa = np.zeros(n); lleva = np.zeros(n)
    for q in A:                                                # clavar y hacer palanca no son curvas entre dos puntos: la hoja va por su línea, y luego gira sobre el borde
        p = q["p"]; E = np.array(p["E"]); d, th0, az0 = q["d"], p["th"], q["az"]; m = (T >= q["toca"]) & (T < q["dentro"]); x = (T[m] - q["toca"]) / (q["dentro"] - q["toca"])
        s = 0.36 * suave(0.10, 0.44, x) + 0.64 * suave(0.50, 0.97, x) if q["empuja"] else 0.55 * suave(-0.35, 0.40, x) - 0.0 + 0.45 * suave(0.45, 0.95, x); s = np.clip((s - (0.55 * suave(-0.35, 0.40, 0.0) if not q["empuja"] else 0)) / (1 - (0.55 * suave(-0.35, 0.40, 0.0) if not q["empuja"] else 0)), 0, 1); entra[m] = s * d; P[m] = E - mango(th0, az0) * (s * d)[:, None]; th[m], a[m], ro[m] = th0, az0, 2.2 * np.sin(9 * x) * W["_M"]["dureza"] * (1 - x)
        m = (T >= q["dentro"]) & (T < q["suelta"]); x = np.clip((T[m] - q["tira"]) / (q["suelta"] - q["tira"]), 0, 1); s = x * x * (2.1 - 1.1 * x); th[m] = th0 + (q["vence"] - th0) * s; a[m], ro[m] = az0, 0; P[m] = E - mango(th[m], np.full(m.sum(), az0)) * (d - 0.055 * x ** 3)[:, None]; entra[m] = d * (1 - 0.6 * s)
        pesa += suave(q["toca"] + 0.02, q["toca"] + 0.35 * (q["dentro"] - q["toca"]), T) * suave(q["suelta"], q["dentro"], T); lleva += suave(q["dentro"], q["suelta"], T) * suave(q["lanza"] + 0.10, q["lanza"] - 0.02, T)
    mas, gi = libra(H, A, T, P, ejes(th, a, ro)); th = th - gi; P = P - ejes(th, a, ro)[:, :, 1] * mas[:, None]; P, th, a, ro = alisa(P, 0.9), alisa(th, 1.0), alisa(a, 1.0), alisa(ro, 1.0); ab = _hermite(*zip(*[(s, v * H["escala"], 0) for s, v in sorted(cl)]), T)[:, 0]; return SimpleNamespace(H=H, n=n, T=T, P=P, th=th, az=a, ro=ro, u=mango(th, a), R=ejes(th, a, ro), abajo=ab, entra=entra, pesa=np.clip(pesa, 0, 1), lleva=np.clip(lleva, 0, 1), descansa=S[0] if S else None)


# ---- los pies
def pies(U, A, t, W, alto=None):
    """Los tobillos (N, 3), sus giros, hacia dónde apunta la rodilla (`rod`) y cuánto peso lleva cada uno. El derecho sube a la pisadera, con la rodilla hacia fuera para que el mango pase por dentro, empuja y vuelve a su
    sitio; el izquierdo no se mueve."""
    n, T, k = U.n, U.T, t.k; suelo = alto or (lambda x, y: 0.0); q = {"L": np.array([0.175 * k, -0.045 * k]), "R": np.array([-0.165 * k, 0.055 * k])}; ya = {"L": 16.0, "R": -22.0}; r = {}
    for l in "LR": z = float(suelo(*q[l])); r[l] = SimpleNamespace(P=np.tile([*q[l], z + t.tobillo[l][2]], (n, 1)), ya=np.full(n, ya[l]), rod=np.full(n, 0.5 * ya[l]), sube=np.zeros(n), peso=np.full(n, 0.5), pisa=np.ones(n, bool), dedos=np.zeros(n), en=np.zeros(n))
    de = r["R"]; base = de.P.copy(); abre = np.zeros(n)
    for a in A:
        if not a["empuja"]: continue
        t0, t1, t2, t3 = a["toca"] - 0.42, a["toca"] + 0.03, a["dentro"], a["dentro"] + 0.42 / max(1.0, W["ritmo"]) ** 0.5; m = (T > t0) & (T < t3); sub, baj = suave(t0, t1, T), suave(t2 + 0.02, t3, T); w = sub * (1 - baj)
        cu = np.radians(0.55 * U.th); pit = -np.degrees(cu); con = U.P + U.u * U.H["pisa"] - U.R[:, :, 0] * U.H["lado"]; yaw = np.full(n, -10.0); Rf = _rot("z", yaw) @ _rot("x", pit); c = np.array([0.0, t.bola["R"][1] * 0.62 - t.tobillo["R"][1] * 0.62, -t.tobillo["R"][2] + 0.004]); ank = con - np.einsum("nij,j->ni", Rf, c); fij = np.clip(T, t1, t2); ank = np.stack([np.interp(fij, T, ank[:, e]) for e in range(3)], 1); pit = np.interp(fij, T, pit)
        arco = 0.10 * k * (np.sin(np.pi * sub) * (T < t1) + 0.7 * np.sin(np.pi * baj) * (T > t2)); de.P[m] = (base * (1 - w[:, None]) + ank * w[:, None] + np.stack([0 * arco, 0 * arco, arco], 1))[m]; de.ya[m] = (ya["R"] * (1 - w) + yaw * w)[m]; de.en[m] = w[m]; abre = np.maximum(abre, sub * (1 - suave(t2 + 0.12, t3 + 0.28, T))); de.sube[m] = (pit * w + 24 * np.sin(np.pi * np.clip(sub * 1.6, 0, 1)) * (T < t1) * (1 - sub) + 10 * np.sin(np.pi * baj) * (T > t2))[m]; de.pisa[m] = False
    carga = U.pesa * np.array([1.0 if any(a["empuja"] and a["toca"] <= x <= a["suelta"] for a in A) else 0.0 for x in T]); de.peso = np.where(de.pisa, 0.5, 0.42 * carga); gira = np.zeros(n)
    for a in A: gira += suave(a["arriba"] - 0.15, a["lanza"] + 0.05, T) * suave(a["fin"] + 0.45, a["fin"], T)
    de.rod = 0.5 * de.ya - 32.0 * abre; de.peso = alisa(de.peso * (1 - 0.45 * gira), 3); r["L"].peso = 1 - de.peso; return r


# ---- la postura
def cuerpo(U, A, t, W, pi, manos, cansado=0.0, vueltas=26, rodea=True):
    """Busca, en cada fotograma, cómo ponerse: nueve números (sitio, giro y vencida del tronco; giro y vencida del pecho). `manos`: {"L": muñeca, "R": muñeca} (N, 3), a donde tiene que llegar. `rodea`: sin meterse en el mango."""
    n, T, k = U.n, U.T, t.k; gira = np.zeros(n); vira = np.zeros(n); dobla = np.zeros(n); rec = np.zeros(n)
    for a in A: y = suave(a["arriba"] - 0.25, a["lanza"] + 0.02, T) * suave(a["fin"] + 0.45, a["fin"] - 0.02, T); gira += y; vira += y * a["vira"]; dobla += suave(a["toca"] - 0.1, a["dentro"], T) * suave(a["arriba"], a["suelta"], T)
    if U.descansa: rec = suave(U.descansa - 0.45, U.descansa + 0.1, T)
    cede = 7 * cansado; x0 = np.zeros((n, 9)); hondo = alisa(np.clip(0.60 * t.alto - (U.P + U.u * U.H["largo"])[:, 2], 0, 0.55), 4); x0[:, 2] = -0.035 * k - 0.05 * k * dobla - 0.38 * hondo; x0[:, 3] = 17 + cede * 0.6 + 17 * dobla - 9 * rec; x0[:, 5] = vira - 5 * (1 - gira) * (1 - rec); x0[:, 6] = 10 + cede + 7 * dobla - 3 * rec; x0[:, 8] = 24 * gira - 9 * (1 - gira) * (1 - rec); x0[:, 1] = 0.03 * k
    carga = (0.5 * W["_M"]["densidad"] / 1400) * U.lleva; tob = {l: pi[l].P for l in "LR"}; peso = {l: pi[l].peso for l in "LR"}; apo = sum(peso[l][:, None] * (tob[l][:, :2] + [0, -0.055 * k]) for l in "LR"); ho = lambda v: np.maximum(0, v)
    sig = np.array([0.05 * k, 0.07 * k, 0.09 * k, 13, 6, 13, 9, 6, 13])
    def resto(x):
        q = _huesos(t, x); r = [(x - x0) / sig * 0.55]
        for l in "LR":
            v = manos[l] - q["hombro"][l]; e = np.linalg.norm(v, axis=1) / t.arm; r += [ho(e - 0.955)[:, None] / 0.012, ho(0.60 - e)[:, None] / 0.06, ((e - (0.90 if l == "L" else 0.80)) / 0.20)[:, None], ho(0.07 * k + (v * q["Rp"][:, :, 1]).sum(1))[:, None] / 0.04];      # las manos, por delante del pecho: detrás del hombro no hay muñeca que apriete g = np.linalg.norm(tob[l] - q["cadera"][l], axis=1) / t.pierna; r += [ho(g - 0.987)[:, None] / 0.006, ho(0.60 - g)[:, None] / 0.05]
        com = 0.44 * 0.5 * (q["cadera"]["L"] + q["cadera"]["R"]) + 0.40 * q["esp"] + 0.16 * q["cabeza"]; com = com[:, :2] * (1 - 0.10 * carga[:, None]) + 0.10 * carga[:, None] * (U.P + 0.15 * U.u)[:, :2]; r.append((com - apo) / (0.075 * k) * 0.9)
        c = q["cabeza"] + (q["cabeza"] - q["cuello"]) * 0.9; v = c - U.P; s = np.clip((v * U.u).sum(1), 0, U.H["largo"] + 0.015); r.append(ho(0.20 * k - np.linalg.norm(v - U.u * s[:, None], axis=1))[:, None] / 0.02); r.append(ho(np.abs(x[:, 8]) - 34)[:, None] / 4); r.append(ho(x[:, 3] + x[:, 6] - 66)[:, None] / 4); rodea and r.append(ho(estorba(t, q, U, pi)).max(1) / 0.035); return np.concatenate(r, 1)
    x = x0.copy(); paso = np.array([1e-3] * 3 + [0.05] * 6)
    for v in range(vueltas):
        r = resto(x); J = np.stack([(resto(x + np.eye(9)[i] * paso[i]) - r) / paso[i] for i in range(9)], 2); A_ = np.einsum("nri,nrj->nij", J, J) + np.eye(9) * 1e-3; g = np.einsum("nri,nr->ni", J, r); dx = -np.linalg.solve(A_, g[..., None])[..., 0]; lim = np.array([0.05] * 3 + [8.0] * 6); x = x + np.clip(dx, -lim, lim)
        if v % 4 == 3 and v < vueltas - 3: x = alisa(x, 2.2)
    return SimpleNamespace(x=alisa(x, 2.0), resto=resto)


# ---- las manos en el mango
HUNDE = 0.013            # lo que el mango se mete en la palma desde la raíz de los dedos, donde lo deja agarre.py; en metros, con 1,70 m de alto
DOBLA = dict(muneca=(18.0, 34.0), lado=(8.0, 15.0), gira=42.0, tope=(45.0, 85.0))      # cómo está cómoda una mano que aprieta un mango: la muñeca echada 18° hacia atrás y 8° hacia el meñique; lo que se aparta sin que se note; y desde dónde ya no puede: la muñeca y el antebrazo


def _palma(l, b=0.0, vuelta=False):
    """En los ejes de lo que se coge (lo largo, en z): hacia dónde van los dedos y a dónde mira la palma en el agarre de agarre.py, y el giro que cruza la mano `b` grados, para que el mango
    vaya de la base del índice al talón de la mano, que es como se aprieta. `vuelta`: el pulgar, hacia el otro extremo."""
    s = 1 if l == "R" else -1; f = _une(np.array([s * 0.30, -1, 0.04])); m = np.array([s, 0.30, -0.06]); m = _une(m - f * (m @ f)); return f, m, (np.diag([1.0, -1.0, -1.0]) if vuelta else np.eye(3)) @ _eje(m, -s * b)


def _sitio(t, l, M, r, lejos=0.0):
    """Con la guía girada así (…, 3, 3): hacia dónde van los dedos, a dónde mira la palma, hacia dónde queda el pulgar y dónde cae la muñeca, respecto al centro de lo que coge. `lejos`: metros que se aparta la palma."""
    f, m, _ = _palma(l); z = np.cross(f, m); z = z if z[2] > 0 else -z; g = lambda v: np.einsum("...ij,j->...i", M, v); N = g(m); return g(f), N, g(z), g(-f * (t.mano[l].largo * 1.02 - HUNDE * t.k) - m * (r + 0.011 * t.k) - np.array([0, 0, 0.009 * t.k])) - N * np.asarray(lejos, float)[..., None]


def _guia(l, Q, a, vuelta, b): return Q @ _rot("z", a) @ _palma(l, b, vuelta)[2]      # `Q`: los ejes de lo que coge, con lo largo en z; `a`: por dónde lo rodea, en grados


def _brazo(t, l, S, Wr, F, N, Z, Rp, fi):
    """Lo incómodo que está un brazo con el codo en cada punto de su círculo (`fi`, en grados: 0, hacia atrás con el brazo caído, y hacia abajo con el brazo al frente). Devuelve (coste, codo, hacia dónde apunta, y lo que se doblan la muñeca, de lado, y el antebrazo)."""
    s = 1 if l == "L" else -1; d = Wr - S; L = np.linalg.norm(d, axis=-1); u = d / np.maximum(1e-6, L)[..., None]; Lc = np.clip(L, 0.02, t.arm * 0.9985); x = (t.brazo ** 2 - t.ante ** 2 + Lc ** 2) / (2 * Lc); h = np.sqrt(np.maximum(1e-8, t.brazo ** 2 - x ** 2))
    ba = np.einsum("...ij,j->...i", Rp, _une(np.array([s * 0.40, 0.90, -0.70]))); e1 = _une(ba - (ba * u).sum(-1, keepdims=True) * u); e2 = np.cross(u, e1); w = np.radians(fi); p = e1[..., None, :] * np.cos(w)[:, None] + e2[..., None, :] * np.sin(w)[:, None]; codo = S[..., None, :] + u[..., None, :] * x[..., None, None] + p * h[..., None, None]; fa = _une(Wr[..., None, :] - codo); q = lambda v: (fa * v[..., None, :]).sum(-1)
    fl = np.degrees(np.arctan2(q(N), q(F))); de = np.degrees(np.arcsin(np.clip(q(Z), -1, 1))); med = np.cross(p, np.broadcast_to(u[..., None, :], p.shape)) * s; Np = N[..., None, :] - q(N)[..., None] * fa; ps = np.degrees(np.arctan2((np.cross(med, Np) * fa).sum(-1), (med * Np).sum(-1))); dentro = np.einsum("...ji,...kj->...ki", Rp, codo - S[..., None, :])[..., 0] * s
    co = ((fl - DOBLA["muneca"][0]) / DOBLA["muneca"][1]) ** 2 + ((de - DOBLA["lado"][0]) / DOBLA["lado"][1]) ** 2 + (np.maximum(0, np.abs(ps) - 25) / DOBLA["gira"]) ** 2 + (np.maximum(0, np.abs(fl - DOBLA["muneca"][0]) - DOBLA["tope"][0]) / 12) ** 2 + (np.maximum(0, np.abs(ps) - DOBLA["tope"][1]) / 15) ** 2 + (fi / 62.0) ** 2 + (np.maximum(0, 0.02 * t.k - dentro) / 0.06) ** 2; return co + (np.maximum(0, L / t.arm - 0.985) / 0.01)[..., None] ** 2 + (np.maximum(0, 0.42 - L / t.arm) / 0.08)[..., None] ** 2, codo, p, fl, de, ps


def _seguido(C, w):
    """De un coste por momento y opción (N, K), la opción de cada momento que sale mejor sin ir a saltos. Las opciones dan la vuelta (un ángulo)."""
    n, K = C.shape; d = np.abs(np.arange(K)[:, None] - np.arange(K)[None]); d = np.minimum(d, K - d); D = w * d ** 2; de = np.zeros((n, K), int); ac = C[0].copy()
    for i in range(1, n): q = ac[:, None] + D; de[i] = q.argmin(0); ac = q.min(0) + C[i]
    r = [int(ac.argmin())]
    for i in range(n - 1, 0, -1): r.append(int(de[i][r[-1]]))
    return np.array(r[::-1]), float(ac.min()) / n


def _coge(H, R, u, P, l, abajo):
    """Lo que coge cada mano: los ejes, con lo largo en z, y el centro. La izquierda, el mango; la derecha, el travesaño de la empuñadura."""
    return (R, P + u * np.asarray(abajo)[..., None]) if l == "L" else (np.stack([R[..., 2], R[..., 1], -R[..., 0]], -1), P + u * H["largo"])


CRUZA = {"L": (6, 13, 20), "R": (0, 10)}      # cuánto se cruza la mano en lo que coge, en grados: en un mango largo, bastante


def apoyo(t, H):
    """Cómo se apoya en la herramienta al acabar: de todos los sitios donde puede ponerla delante, el que deja los dos brazos más cómodos. (x, y, th, az, dónde coge la mano de abajo, en partes de 1)."""
    k = t.k; Q = np.array([(x * k, y * k, th, a, ab) for x in (-0.30, -0.20, -0.10, 0.0) for y in (-0.34, -0.42, -0.50, -0.58) for th in (3, 9, 16) for a in (-12, 10, 32) for ab in (0.64, 0.76, 0.88)]); n = len(Q); x = np.zeros((n, 9)); x[:, 1:4] = 0.03 * k, -0.03 * k, 8; x[:, 6] = 7; q = _huesos(t, x); R = ejes(Q[:, 2], Q[:, 3], 0.0); u = R[:, :, 2]; P = np.c_[Q[:, :2], np.zeros(n)]; no = np.zeros(n); FI = np.arange(-90, 91, 30.0)
    for l in "LR":
        X, G = _coge(H, R, u, P, l, Q[:, 4] * H["escala"]); mejor = np.full(n, 1e9)
        for vu in (0, 1):
            for b in CRUZA[l][::2]:
                for a in np.arange(0, 360, 24.0): F, N, Z, w = _sitio(t, l, _guia(l, X, a, vu, b), H["radio"][l == "R"]); mejor = np.minimum(mejor, _brazo(t, l, q["hombro"][l], G + w, F, N, Z, q["Rp"], FI)[0].min(-1))
        no += mejor
    no += 0.35 * np.abs(Q[:, 0] / k + 0.12) / 0.1 + 0.1 * (Q[:, 2] > 12); return tuple(float(v) for v in Q[no.argmin()])


def agarra(U, t, C, l, cada=4, como=None):
    """Cómo coge la mano `l` en cada fotograma: el giro alrededor del mango (o de la empuñadura) y hacia dónde queda el codo, doblando la muñeca lo menos posible y sin cambiar a saltos. Si al acabar le va
    mejor cogerlo de otra manera, abre la mano, la gira y vuelve a cerrarla, como hace cualquiera. `como`: de la misma manera que esa vez; solo se busca el codo. En `mal`, lo incómoda que llega a estar."""
    q = _huesos(t, C.x); n, r = U.n, U.H["radio"][l == "R"]; Q, G = _coge(U.H, U.R, U.u, U.P, l, U.abajo); A = np.arange(0, 360, 12.0); FI = np.arange(-105, 106, 15.0); c = int(np.clip((U.descansa - 0.42) * FPS, 0, n)) if U.descansa is not None else n; U.cambia = c; T = []
    if como: T = como
    for x0, x1 in [] if como else [(0, c), (c, n)]:
        if x1 - x0 < 3: continue
        i = np.arange(x0, x1, cada); mejor = None
        for vu in (0, 1):
            for b in CRUZA[l]:
                co = np.empty((len(i), len(A)))
                for j, a in enumerate(A): F, N, Z, w = _sitio(t, l, _guia(l, Q[i], a, vu, b), r); co[:, j] = _brazo(t, l, q["hombro"][l][i], G[i] + w, F, N, Z, q["Rp"][i], FI)[0].min(-1)
                ca, nota = _seguido(co, 0.35); nota += 1.0 * bool(T and vu != T[0][4])      # darle la vuelta a la mano, solo si compensa
                if mejor is None or nota < mejor[0]: mejor = (nota, vu, b, np.degrees(np.unwrap(np.radians(A[ca]))))
        T.append((x0, x1, i, *mejor))
    f = np.arange(n); s = np.zeros(n); x0, x1, i, nota, vu, b, a = T[0]; a1 = alisa(np.interp(f, i, a), 3.0); M = _guia(l, Q, a1, vu, b); suelta = np.zeros(n)
    if len(T) > 1:
        _, _, i2, _, vu2, b2, a = T[1]; a = a + 360 * np.round((a1[c] - a[0]) / 360); a2 = alisa(np.interp(f, i2, a), 3.0); s = suave(c - 5, c + 8, f); D = _rot("z", a2[c]) @ _palma(l, b2, vu2)[2] @ (_rot("z", a1[c]) @ _palma(l, b, vu)[2]).T; g = float(np.degrees(np.arccos(np.clip((np.trace(D) - 1) / 2, -1, 1))))
        if g > 1:                                              # el giro más corto de una manera de cogerlo a la otra; si es más que recolocarla, la mano se aparta un poco
            v = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]]); w_, V_ = np.linalg.eigh((D + D.T) / 2); e = V_[:, -1]; e = e if np.linalg.norm(v) < 1e-6 or e @ v > 0 else -e; M = Q @ _rot("z", s * (a2 - a2[c])) @ _eje(np.broadcast_to(e, (n, 3)), g * s) @ _rot("z", a1) @ _palma(l, b, vu)[2]; suelta = np.sin(np.pi * s) * np.clip((g - 12) / 25, 0, 1)
    F, N, Z, w = _sitio(t, l, M, r, 0.055 * t.k * suelta); FI = np.arange(-180, 180, 10.0); co, _, p, *_ = _brazo(t, l, q["hombro"][l], G + w, F, N, Z, q["Rp"], FI); K = len(FI); p = np.einsum("nji,nkj->nki", q["Rp"], p); ac = co[0].copy(); de = np.zeros((n, K), int)      # hacia dónde apunta el codo, visto desde el pecho: así no gira de golpe cuando la mano pasa por la cadera
    for x in range(1, n): z = ac[:, None] + 60.0 * ((p[x - 1][:, None] - p[x][None]) ** 2).sum(-1); de[x] = z.argmin(0); ac = z.min(0) + co[x]
    o = [int(ac.argmin())]
    for x in range(n - 1, 0, -1): o.append(int(de[x][o[-1]]))
    v, u, e = alisa(p[np.arange(n), np.array(o[::-1])], 2.5), np.einsum("nji,nj->ni", q["Rp"], _une(G + w - q["hombro"][l])), p[:, K // 2]; fi = np.degrees(np.arctan2((np.cross(u, e) * v).sum(1), (e * v).sum(1))); y = [_brazo(t, l, q["hombro"][l][x:x + 1], (G + w)[x:x + 1], F[x:x + 1], N[x:x + 1], Z[x:x + 1], q["Rp"][x:x + 1], fi[x:x + 1]) for x in range(n)]; g = lambda e: np.array([x[e][0, 0] for x in y])
    return SimpleNamespace(mal=float(np.percentile(g(0), 97)), guia=M, lejos=F * HUNDE * t.k - N * (0.055 * t.k * suelta)[:, None], suelta=suelta, T=T, como=[(q_[4], q_[5], round(q_[3], 2)) for q_ in T], F=F, N=N, Z=Z, muneca=G + w, centro=G, codo=g(1), hacia=g(2), dobla=g(3), lado=g(4), gira=g(5))


def nudillos(t, l, radio, b=0.0):
    """Cuánto se dobla cada nudillo hasta que el dedo toca un mango de ese radio, uno a uno y de la base a la yema; el pulgar se opone y cierra por el otro lado. {dedo: [(grados en x, grados en z)…]}, en los ejes de cada hueso."""
    m, k, s = t.mano[l], t.k, 1 if l == "L" else -1; f0, m0, R = _palma(l, b); H = np.stack([m.f, m.n, np.cross(m.f, m.n)], 1) @ np.stack([f0, m0, np.cross(f0, m0)], 1).T; c = t.muneca[l] + H @ (f0 * (m.largo * 1.02 - HUNDE * k) + m0 * (radio + 0.011 * k) + np.array([0, 0, 0.009 * k])); e = H @ R.T @ np.array([0, 0, 1.0]); r = {}
    lejos = lambda p, q: float(np.linalg.norm(np.cross(p + (q - p) * np.linspace(0.45, 1, 6)[:, None] - c, e), axis=1).min())
    def dobla(J, E, j, eje, g): G = _eje(E[j][:, eje], float(g)); return J[:j + 1] + [J[j] + G @ (x - J[j]) for x in J[j + 1:]], E[:j] + [G @ x for x in E[j:]]
    def cierra(J, E, j, tope, gordo):
        g = 0.0
        while g < tope and lejos(J[j], J[j + 1]) > radio + gordo: J, E = dobla(J, E, j, 0, 2.0); g += 2.0
        return J, E, g
    for n, J in m.dedos.items():
        J, E = [np.array(x) for x in J], [np.array(x) for x in m.ejes[n]]; gordo = (0.0100 if n == "thumb" else 0.0088 if n != "f_pinky" else 0.0075) * k
        if n != "thumb":
            an = []
            for j, tope in ((0, 88), (1, 104), (2, 72)):
                a0 = 0.0
                while j == 0 and a0 > -14 and lejos(J[0], J[1]) < radio + gordo: J, E = dobla(J, E, 0, 0, -2.0); a0 -= 2.0      # lo que coge es tan gordo que el dedo se abre
                J, E, g = cierra(J, E, j, tope, gordo); an.append((a0 + g, 0.0))
            r[n] = an; continue
        mejor = None
        for op in range(-10, 61, 5):                           # el pulgar: cuánto se opone y cuánto cruza la base; lo demás, hasta tocar
            for x1 in range(-15, 36, 10):
                J1, E1 = dobla(J, E, 0, 2, s * op); J1, E1 = dobla(J1, E1, 0, 0, x1); J2, E2, g2 = cierra(J1, E1, 1, 58, gordo); J2, E2, g3 = cierra(J2, E2, 2, 68, gordo); no = abs(lejos(J2[2], J2[3]) - radio - gordo) + 1.5 * max(0.0, radio + 0.7 * gordo - lejos(J2[1], J2[2])) + 1.5 * max(0.0, radio + 0.7 * gordo - lejos(J2[0], J2[1])) + 0.00006 * (abs(op - 25) + abs(x1 - 5)) + 0.02 * abs((J2[3] - c) @ e / (0.045 * k) - 0.6) * 0.05
                if mejor is None or no < mejor[0]: mejor = (no, [(float(x1), float(s * op)), (g2, 0.0), (g3, 0.0)])
        r[n] = mejor[1]
    return r


# ---- a dónde mira
def mirada(U, A, t, q, descansa=(0.2, -7.0, 1.25)):
    """Los ojos van delante de las manos: a donde va a clavar, a la hoja mientras la levanta, y al montón antes de echarla. Devuelve lo que gira y baja la cabeza, y lo que ponen los ojos, en grados."""
    n, T = U.n, U.T; hoja = U.P + 0.14 * U.u; cl = []
    for i, a in enumerate(A): E = np.tile(np.array(a["p"]["E"], float), (n, 1)); cl += [(a["cerca"] - 0.25 if i else -9.0, E), (a["dentro"] + 0.10, hoja), (a["arriba"] - 0.12, np.tile([*a["blanco"], 0.12], (n, 1)))]
    if A: ult = A[-1]["p"]["E"]; cl.append((A[-1]["fin"] + 0.10, np.tile([ult[0], ult[1], ult[2] - 0.1], (n, 1))))
    if U.descansa is not None: cl += [(U.descansa + 0.75, np.tile(np.array(descansa, float) * [1, 1, t.alto / 1.7], (n, 1)))]
    if not cl: cl = [(-9.0, np.tile([0, -4.0, 1.2], (n, 1)))]
    cab, ojo = cl[0][1].copy(), cl[0][1].copy()
    for s, p in cl[1:]: x = suave(s, s + 0.36, T)[:, None]; cab = cab * (1 - x) + p * x; x = suave(s - 0.07, s + 0.07, T)[:, None]; ojo = ojo * (1 - x) + p * x
    de = q["cabeza"] + (q["cabeza"] - q["cuello"]) * 0.5 + np.einsum("nij,j->ni", q["Rp"], [0, -0.08 * t.k, 0]); pe = -q["Rp"][:, :, 1]; al = _une(0.35 * _une(pe[:, :2]) + [0, -0.65])
    def an(p): d = p - de; h = d[:, :2] + al * np.maximum(0, 0.30 * t.k - (d[:, :2] * al).sum(1))[:, None]; return np.degrees(np.arctan2(h[:, 0], -h[:, 1])), np.degrees(np.arctan2(d[:, 2], np.hypot(h[:, 0], h[:, 1])))
    g, s = an(cab); go, so = an(ojo); pg, ps = np.degrees(np.arctan2(pe[:, 0], -pe[:, 1])), np.degrees(np.arcsin(np.clip(pe[:, 2], -1, 1)))
    g = alisa(np.clip(0.86 * g, pg - 58, pg + 58), 2.0); s = alisa(np.clip(0.80 * s, ps - 34, ps + 42), 2.0); return SimpleNamespace(gira=g, baja=-s, ojos=np.stack([np.clip(go - g, -34, 34), np.clip(so - s, -30, 24)], 1))


# ---- todo junto
def antebrazos(t, g, J, K, tob):
    """Lo que los antebrazos se meten en cada pierna, en metros: {pierna: (N,)}; en negativo, lo que les falta para tocarla. La cadera no cuenta: ahí el brazo se apoya."""
    r, wa, ra = {}, np.linspace(0, 1, 11)[None, :, None], t.k * np.linspace(0.050, 0.036, 11)[:, None]
    for p in "LR":
        m = []
        for w0, a, b, de in ((0, J[p], K[p], 0.3), (1, K[p], tob[p], 0.0)):
            w = np.linspace(de, 1, 11)[None, :, None]; c = a[:, None] * (1 - w) + b[:, None] * w; rp = np.interp(w0 + w[0, :, 0], np.linspace(0, 2, 13), t.bulto["r"])
            for l in "LR": x = g[l].codo[:, None] * (1 - wa) + g[l].muneca[:, None] * wa; m.append((rp + ra - np.linalg.norm(x[:, :, None] - c[:, None], axis=3)).max((1, 2)))
        r[p] = np.max(m, axis=0)
    return r


def rodillas_fuera(U, t, q, pi, g):
    """Donde el mango o un antebrazo se meterían en una pierna, esa rodilla se aparta lo justo, hacia el lado que menos cueste y con tiempo (4° por fotograma como mucho: si hay que cruzar por donde va a estar
    el brazo, cruza antes), sin dar en la otra. El pie no se mueve; si la rodilla se le va mucho, en ese plano está puesto de otra manera desde el principio."""
    G = np.arange(-48.0, 49.0, 8.0); J, tob = q["cadera"], {l: pi[l].P for l in "LR"}; de = {l: pi[l].rod.copy() for l in "LR"}; r_ = lambda w: float(np.interp(w, np.linspace(0, 2, 13), t.bulto["r"])); sobra = lambda x, libre=0.0: np.maximum(0, x - libre); ro = 1.75 * min(r_(1.0), 0.07 * t.k)      # con falda, lo que abulta ahí es la tela: las rodillas se juntan por dentro
    for l, o, c, junta in (("R", "L", slice(-2, None), 0.2), ("L", "R", slice(2, 4), 0.7)):      # la izquierda, después, le hace sitio
        co = []
        for x in G:
            pi[l].rod = de[l] + x; K = _rodillas(t, q, tob, {p: pi[p].rod for p in "LR"}); w = np.linspace(0.4, 1.0, 5)[None, :, None]; otra = J[o][:, None] * (1 - w) + K[o][:, None] * w
            m = 1.2 * sobra(estorba(t, q, U, pi)[:, :, c].max((1, 2)), 0.015) + sobra(antebrazos(t, g, J, K, tob)[l], 0.005) + junta * sobra(ro - np.linalg.norm(otra - K[l][:, None], axis=2).min(1)); m = np.max([np.roll(np.pad(m, 4, "edge"), i)[4:-4] for i in range(-4, 5)], axis=0); co.append(m + 30 * m * m + 0.0002 * abs(x))
        co = np.array(co); fi = np.empty((2 * len(G) - 1, U.n)); fi[::2], fi[1::2] = co, (co[1:] + co[:-1]) / 2; ac = np.pad(fi[:, 0], 1, constant_values=1e9); vino = np.zeros((U.n, len(fi)), int)
        for f in range(1, U.n): z = np.stack([ac[:-2] + 0.004, ac[1:-1], ac[2:] + 0.004]); vino[f] = z.argmin(0) - 1; ac[1:-1] = z.min(0) + fi[:, f]
        s = [int(ac[1:-1].argmin())]
        for f in range(U.n - 1, 0, -1): s.append(s[-1] + int(vino[f][s[-1]]))
        pi[l].rod = de[l] + alisa(G[0] + 4.0 * np.array(s[::-1]), 3.0); tu = pi[l].rod - pi[l].ya; tu = tu[np.abs(tu).argmax()]; pi[l].ya = pi[l].ya + np.sign(tu) * np.clip(abs(tu) - 34, 0, 30) * (1 - pi[l].en)


def resuelve(U, A, t, W, cansado=0.0, alto=None):
    """El cuerpo se pone para llegar con las manos, las manos cogen según cómo está el cuerpo, y otra vuelta con las muñecas ya en su sitio. Al final, si a ese cuerpo le va mejor otro agarre, se coge así."""
    pi = pies(U, A, t, W, alto); suyo = U.abajo.copy(); m = {l: _coge(U.H, U.R, U.u, U.P, l, U.abajo)[1] for l in "LR"}
    for v in range(5):                                         # la última vuelta, ya sin tocar ni la herramienta ni cómo la coge: solo el cuerpo, que llegue
        if 0 < v < 4:                                                # la mano de abajo se corre por el mango si ese brazo no llega, o si al otro le falta sitio
            H_ = _huesos(t, C.x)["hombro"]; e, e2 = (np.linalg.norm(m[l] - H_[l], axis=1) / t.arm for l in "LR"); mas = (np.clip(e - 0.92, 0, 0.35) + 0.8 * np.clip(0.50 - e2, 0, 0.3)) * t.arm * 1.5; mas = alisa(np.max([np.roll(np.pad(mas, 6, "edge"), i)[6:-6] for i in range(-6, 7)], axis=0), 4) + 0.6 * (U.abajo - suyo); ab = np.minimum(suyo + mas, np.maximum(suyo, 0.86 * U.H["largo"])); m["L"] = m["L"] + U.u * (ab - U.abajo)[:, None]; U.abajo = ab
            aparta(U, A, t, _huesos(t, C.x), pi); m = {l: m[l] + _coge(U.H, U.R, U.u, U.P, l, U.abajo)[1] - va[l] for l in "LR"}
        va = {l: _coge(U.H, U.R, U.u, U.P, l, U.abajo)[1] for l in "LR"}; C = cuerpo(U, A, t, W, pi, m, cansado, 26 if v == 0 else 14, v > 0); g = {l: min([agarra(U, t, C, l, como=c) for c in ([g[l].T, None] if v == 4 else [None])], key=lambda x: x.mal) for l in "LR"}; m = {l: alisa(g[l].muneca, 1.0) for l in "LR"}
    q = _huesos(t, C.x); rodillas_fuera(U, t, q, pi, g); return SimpleNamespace(U=U, A=A, pies=pi, x=C.x, manos=g, huesos=q, mira=mirada(U, A, t, q))


def aparta(U, A, t, q, pi):
    """Quien lleva una herramienta larga la pasa por fuera de su cuerpo: donde el mango se metería en el tronco, en una pierna o en la falda, la empuñadura se aparta lo justo, hacia donde ya está o hacia delante. Con la
    hoja en la tierra gira sobre la punta; en el aire se va entera. La cara de la hoja sigue mirando a donde miraba."""
    n, Lg = U.n, U.H["largo"]; tierra = np.zeros(n)
    for a in A: tierra = np.maximum(tierra, suave(a["toca"] - 0.30, a["toca"] - 0.02, U.T) * suave(a["boca"] + 0.20, a["boca"] - 0.05, U.T))
    if U.descansa is not None: tierra = np.maximum(tierra, suave(U.descansa - 0.30, U.descansa, U.T))
    if not hasattr(U, "base"): U.base = SimpleNamespace(P=U.P.copy(), u=U.u.copy(), R=U.R.copy(), H=U.H, abajo=U.abajo); U.va = np.zeros(n)
    U.base.abajo = U.abajo; P0, u0, R0 = U.base.P, U.base.u, U.base.R; G0 = P0 + u0 * Lg; ve = SimpleNamespace(H=U.H, abajo=U.abajo); ca = 0.5 * (q["cadera"]["L"] + q["cadera"]["R"]); de = -q["Rt"][:, :2, 1]; v = G0[:, :2] - ca[:, :2]; v = v - de * np.minimum(0, (v * de).sum(1))[:, None] + 0.10 * t.k * de; e = _une(alisa(_une(v), 8))
    def pon(d): m = np.c_[e * d[:, None], np.zeros(n)]; G = G0 + m; P = P0 + m * (1 - tierra)[:, None]; ve.u = _une(G - P); ve.P = P * tierra[:, None] + (G - ve.u * Lg) * (1 - tierra)[:, None]; return estorba(t, q, ve, pi).max((1, 2))
    d = np.zeros(n); tope = 0.07 + 0.15 * (1 - tierra)
    for _ in range(10):                                        # hasta que no toque, y sin pasarse: lo que sobra se devuelve
        m = pon(d); g = (pon(d + 0.006) - m) / 0.006; d = np.clip(d + np.where(m > 0, m, 0.6 * np.minimum(0, m + 0.004) * (d > 0)) / np.clip(-g, 0.35, 1.0), 0, tope)
    d = alisa(np.max([np.roll(np.pad(d, 5, "edge"), i)[5:-5] for i in range(-5, 6)], axis=0), 4.0); d = U.va = 0.5 * (U.va + d) if U.va.any() else d; pon(d); w = np.cross(u0, ve.u); c = (u0 * ve.u).sum(1); K = np.zeros((n, 3, 3)); K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -w[:, 2], w[:, 1], w[:, 2], -w[:, 0], -w[:, 1], w[:, 0]; U.R = (np.eye(3) + K + K @ K / (1 + c)[:, None, None]) @ R0
    mas, gi = libra(U.H, A, U.T, ve.P, U.R); U.R = U.R @ _rot("x", gi); U.u = U.R[:, :, 2]; U.P = ve.P - U.R[:, :, 1] * mas[:, None]; U.th = np.degrees(np.arccos(np.clip(U.u[:, 2], -1, 1)))


def espejo(S):
    """Lo mismo, visto en un espejo: el montón a la derecha, la mano derecha abajo y el pie izquierdo en la hoja."""
    v, m = np.array([-1.0, 1, 1]), np.diag([-1.0, 1, 1]); U, o = S.U, {"L": "R", "R": "L"}; U2 = SimpleNamespace(**{**vars(U), "P": U.P * v, "u": U.u * v, "R": m @ U.R @ m, "az": -U.az, "ro": -U.ro})
    pi = {l: SimpleNamespace(**{**vars(p), "P": p.P * v, "ya": -p.ya, "rod": -p.rod}) for l, p in ((l, S.pies[o[l]]) for l in "LR")}; ma = {l: SimpleNamespace(**{**vars(g), "guia": m @ g.guia @ m, **{k: getattr(g, k) * v for k in ("lejos", "F", "N", "Z", "muneca", "centro", "codo", "hacia")}}) for l, g in ((l, S.manos[o[l]]) for l in "LR")}
    q = S.huesos; hu = {**{k: x * v for k, x in q.items() if isinstance(x, np.ndarray) and x.ndim == 2}, **{k: m @ q[k] @ m for k in ("Rt", "Rp")}, **{k: {l: q[k][o[l]] * v for l in "LR"} for k in ("hombro", "cadera")}}; mi = SimpleNamespace(gira=-S.mira.gira, baja=S.mira.baja, ojos=S.mira.ojos * [-1, 1]); return SimpleNamespace(U=U2, A=S.A, pies=pi, x=S.x * [-1, 1, 1, 1, -1, -1, 1, -1, -1], manos=ma, huesos=hu, mira=mi)


# ---- el trabajo entero, en números
ALCANZA = dict(largo=1.10, ancho=0.95, hondo=0.80)      # lo más grande que cava sin moverse del sitio, y sin meterse dentro, alguien de 1,70 m


def reparte(N, W, H, segundos, elipsis=None, empezado=0.0, cortes=None):
    """Cómo caben N paladas en ese tiempo: seguidas, si caben; y si no, en trozos con un salto entre medias: al empezar, a la mitad y al acabar. `elipsis`: cuántos saltos, o false; `empezado`, de 0 a 1:
    lo que ya está hecho. `cortes`: los segundos en que cambia el plano, si ya están decididos: solo ahí se puede saltar. [(segundo en que empieza, segundo en que acaba, primera palada)…]"""
    una = sum(H["fases"].values()) / W["ritmo"]; fin = 1.25 / W["ritmo"] + 1.1; i0 = min(N - 1, int(round(float(empezado or 0) * N))); q = N - i0; caben = max(1, int((segundos - fin + 0.35) / una))
    if elipsis is False or elipsis == 0 or q <= caben: return [(0.0, segundos, max(i0, N - caben))]
    corto = 0.80 * una + 0.15; salta = int(elipsis) if isinstance(elipsis, (int, float)) and elipsis is not True else int(np.clip((segundos - fin - 0.85 * una) / corto, 0, 3)); ult = max(1, int((segundos - salta * max(corto, segundos / (salta + 1.6)) - fin + 0.35) / una))
    if cortes is not None:                                     # con los planos ya decididos: de esos cortes, los que dejan sitio para una palada antes y para acabar después
        b = [0.0]; [b.append(c) for c in sorted(cortes) if c - b[-1] >= corto - 0.35 and segundos - c >= 0.85 * una + fin - 0.6 and len(b) <= salta]; salta = len(b) - 1; b.append(segundos); ult = max(1, int((segundos - b[-2] - fin + 0.35) / una))
        if salta: return [(b[j], b[j + 1], i0 + int(round((q - ult) * j / salta))) for j in range(salta + 1)]
    if not salta: return [(0.0, segundos, max(i0, N - caben))]
    largo = (segundos - (ult * una * 0.85 + fin)) / salta; return [(j * largo, (j + 1) * largo if j < salta else segundos, i0 + int(round((q - ult) * j / salta))) for j in range(salta + 1)]


def a_medias(plan, ps, W, H, segundos, semilla, cansado):
    """Si en una sola toma cabe una palada y sobra media, empieza con la de antes ya cargada en la hoja, en vez de acabar con ese rato mirando el hoyo. Devuelve el plan y el segundo en que empieza a contar."""
    if len(plan) > 1 or not plan[0][2]: return plan, -0.35
    i0 = plan[0][2] - 1; q = agenda(ps[i0:], W, H, 1e3, semilla, 0.0, cansado); d = -q[0]["suelta"] - 0.15; return ([(0.0, segundos, i0)], d) if q[-1]["fin"] + d + 1.25 / W["ritmo"] + 0.7 <= segundos else (plan, -0.35)


def _donde(W, k, M):
    """Lo que se va a cavar, con el tope de lo que alcanza sin moverse, dónde queda el montón y lo que ocupa; todo con el montón a la izquierda. `k`: su talla entre 1,70."""
    F = dict(planta=W["planta"], **{q: min(W[q], tope * k) for q, tope in ALCANZA.items()}); cy = -(0.36 * k + F["ancho"] / 2); F["centro"] = (-DIESTRO * k, cy); lit = (np.pi / 4 if F["planta"] == "elipse" else 1.0) * F["largo"] * F["ancho"] * F["hondo"] * 0.8; r = (3 * lit * M["esponja"] / (np.pi * np.tan(np.radians(M["pendiente"])))) ** (1 / 3)
    return F, {"delante": (0.30, cy - F["ancho"] / 2 - r - 0.16), "detras": (F["largo"] / 2 + 0.6 * r + 0.42, 0.50 + 0.3 * r)}.get(W["lado"], (F["largo"] / 2 + r + 0.24, cy + 0.10)), r


def _parcela(F, mo, r):
    """El rectángulo de suelo que se le abre, (x0, x1, y0, y1): el hoyo, el montón y un margen."""
    cy = F["centro"][1]; return F["centro"][0] - F["largo"] / 2 - 0.50, mo[0] + r + 0.50, min(cy - F["ancho"] / 2, mo[1] - r) - 0.50, max(0.42, mo[1] + r + 0.45)


def en_fila(trabajos, alto=1.95):
    """Dónde se ponen los que trabajan a la vez, uno al lado del otro y mirando hacia el mismo sitio, para que el suelo que abre cada uno no pise el de al lado: [x…], con el medio en 0. `alto`: aún no se sabe
    lo que miden, y se cuenta con alguien alto."""
    x, q = [], 0.0
    for W in trabajos: a, b = sorted(_signo(W) * v for v in _parcela(*_donde(W, alto / 1.7, TR.MATERIALES[W["material"]]))[:2]); x.append(q - a); q += b - a + 0.04
    return [v - (x[0] + x[-1]) / 2 for v in x]


DIESTRO = 0.08          # el hoyo queda un palmo hacia la mano de la empuñadura: así el mango pasa por ese lado del cuerpo, y no por en medio


def pasa(t, H):
    """Los grados que hay que girar el mango, según dónde entre la hoja (x), para que al hacer palanca la empuñadura pase por fuera de la cadera."""
    return lambda x: np.degrees(np.arcsin(np.clip((np.asarray(x, float) + t.bulto["a"][0] + 0.05 * t.k) / (0.66 * H["largo"]), 0.10, 0.60)))


def _signo(W): return -1 if W["lado"] == "derecha" or W["lado"] in ("delante", "detras") and W.get("mano") == "izquierda" else 1


def zona(W, alto=1.7):
    """El suelo que ocupa ese trabajo, en círculos (x, y, radio) y en el sistema de quien lo hace: ahí no se pone nada."""
    F, mo, r = _donde(W, alto / 1.7, TR.MATERIALES[W["material"]]); return [(0.0, 0.1, 0.8), (_signo(W) * F["centro"][0], F["centro"][1], max(F["largo"], F["ancho"]) / 2 + 0.35), (_signo(W) * mo[0], mo[1], r + 0.30)]


def prepara(W, t, segundos, altura=None, cortes=None):
    """Todo el trabajo: el terreno de antes, lo que le pasa y cuándo, y cómo se mueve quien lo hace. `altura(X, Y)`: el suelo que hay, respecto al que pisa y en su sistema. Se calcula con el montón a la
    izquierda; si va a la derecha, se mira en un espejo al final."""
    M, H = TR.MATERIALES[W["material"]], util(TR.HERRAMIENTAS[W["herramienta"]], t.alto); W = {**W, "_M": M}; ca, sem, k, av = TR.cansancio(W["animo"]), int(W["semilla"]), t.k, []; es = _signo(W)
    if W.get("mano") and W["mano"] == W["lado"]: av.append(f"echa la tierra a su {W['lado']}: coge la pala como quien cava {'a derechas' if es > 0 else 'a izquierdas'}")
    av += [f"{q} de {W[q]:.1f} m: desde donde está llega a {tope * k:.1f}; se ve ese trozo" for q, tope in ALCANZA.items() if W[q] > tope * k]
    F, mo, r = _donde(W, k, M); al = None if altura is None else lambda x, y: altura(es * np.asarray(x, float), np.asarray(y, float))
    T = TI.Terreno(*_parcela(F, mo, r), al); Zt = TI.perfil(T, F, M, sem); ps = TI.paladas(T, F, Zt, M, H, W["fuerza"], sem, gira=pasa(t, H)); pide = T.litros(T.Z0 - Zt)
    piso = lambda x, y: float(T.alto(x, y, T.Z0)); N = len(ps); az = np.random.default_rng(sem + 61); n = int(round(segundos * FPS)); ve = lambda: T.Z + T.grano; hecho, claves, tr, partes, saltos, cosas, sale, sube = 0, [], [], [], [], [], 0.0, 0.0
    for i, p in enumerate(ps):
        p["blanco"] = np.array(mo) + az.normal(0, 0.055 + 0.03 * r, 2); p["pie"] = bool(H["pisa"]) and M["dureza"] >= 0.35 and p["E"][2] - piso(*p["E"][:2]) > -0.30 * k
        if p["pie"]: p["th"] = 6.0 if p["th"] < 15 else 8.0      # la que se pisa entra casi derecha: con el mango echado hacia él, la rodilla no cabe
    def palada(i):
        nonlocal sale, sube; p = ps[i]; b = p["blanco"]; Za, va = T.Z.copy(), ve(); TI.saca(T, p, Zt, M, H, sem + 100 + i); Zb, vb = T.Z.copy(), ve(); TI.echa(T, b, p["sale"] * M["esponja"], M, sem + 700 + i, 0.15 * H["escala"], 0.11 * H["escala"], float(np.degrees(np.arctan2(b[0], -b[1])))); sale += p["sale"]; sube += T.litros(T.Z - Zb); return Za, Zb, T.Z.copy(), va, vb, ve()
    def monton(a, b, cuando):                                  # las paladas que no se ven: todas de una vez
        if b <= a: return
        Za, va = T.Z.copy(), ve(); s0 = sale; [palada(i) for i in range(a, b)]; D = T.Z - Za; tr.append(TI.trozos(T, {"sale": min(sale - s0, 60.0)}, None, Za, Za + np.minimum(D, 0), Za, Za + np.maximum(D, 0), None, M, sem + 40 * b, 30 * (b - a) + 60, cuando)); cuando is not None and claves.append((f"Entre medias {len(saltos)}", ve() - va, cuando - 1e-3, cuando + 1e-3))
    plan, desde = a_medias(reparte(N, W, H, segundos, W.get("elipsis"), W.get("empezado"), cortes), ps, W, H, segundos, sem, ca); monton(0, plan[0][2], None); Z0 = ve(); vistas = 0; van = []
    for j, (s0, s1, i0) in enumerate(plan):
        f0, f1 = int(round(s0 * FPS)), min(n, int(round(s1 * FPS)))
        if j: saltos.append(f0); monton(hecho, i0, f0 + 0.5)
        A = agenda(ps[i0:], W, H, (f1 - f0) / FPS, sem + 5 * j, -0.35 if j else desde, ca, j == len(plan) - 1); Q = []
        for a in A: i = i0 + len(Q); Q.append(palada(i)); a["suelo"] = [lambda x, y, Z=Z: T.alto(x, y, Z) for Z in Q[-1][:2]]; a["p"], a["blanco"], a["empuja"], a["i"] = ps[i], ps[i]["blanco"], ps[i]["pie"], i; a["tira"] = a["dentro"] + (0.22 * (a["suelta"] - a["dentro"]) if a["empuja"] else 0.0)      # si la ha pisado, primero baja el pie
        hecho = i0 + len(Q); U = recorrido(A, W, t, H, F, f1 - f0, sem + 5 * j, ca, piso, j == len(plan) - 1); S = resuelve(U, A, t, W, ca, piso)
        for a, (Za, Zb, Zc, va, vb, vc) in zip(A, Q):
            d = TI.trozos(T, a["p"], a, Za, Zb, Zb, Zc, U, M, sem + 100 + a["i"], 330); de, x = f0 + 1 + a["tira"] * FPS, (a["suelta"] - a["tira"]) * FPS; claves.append((f"Hoyo {a['i'] + 1:02d}", vb - va, de, de + 0.6 * x)); van.append((f0 + 1 + a["toca"] * FPS, de, a["i"])); c0, c1 = (np.percentile(d["t3"], 10), np.percentile(d["t4"], 80)) if d else (a["cae"] * FPS, a["cae"] * FPS + 12); claves.append((f"Montón {a['i'] + 1:02d}", vc - vb, f0 + c0, f0 + c1))
            if d: d.update({q: d[q] + f0 for q in ("t0", "t1", "t2", "t3", "t4")}); tr.append(d)
            E, b = a["p"]["E"], a["blanco"]; q = lambda s, que, x, y, fu: cosas.append(dict(s=round(s0 + s, 3), que=que, en=[round(es * float(x), 2), round(float(y), 2)], fuerza=round(float(fu), 2))); a["empuja"] and q(a["toca"], "pisa la hoja", E[0], E[1], 0.6); q(a["toca"] + 0.45 * (a["dentro"] - a["toca"]), "clava", E[0], E[1], 0.5 + 0.5 * M["dureza"]); q(a["dentro"] + 0.12, "arranca", E[0], E[1], a["p"]["sale"] / 5); q(a["lanza"], "echa", b[0], b[1], a["p"]["sale"] / 5); q((c0 - 1) / FPS, "cae", b[0], b[1], a["p"]["sale"] / 5)
        if U.descansa is not None: cosas.append(dict(s=round(s0 + U.descansa, 3), que="se apoya", en=[0, -0.4], fuerza=0.4))
        partes.append((f0, f1, S if es > 0 else espejo(S))); vistas += len(A)
    b = {l: sorted({q[2] for *_, S in partes for q in S.manos[l].como}) for l in "LR"}; nu = {l: {x: nudillos(t, l, H["radio"][(l == "R") == (es > 0)], x) for x in b[l]} for l in "LR"}; cosas = sorted((c for c in cosas if 0 <= c["s"] <= segundos), key=lambda c: c["s"])
    if len(plan) > 1 or hecho - plan[0][2] < N: av.append(f"{'la' if W['forma'].endswith('a') else 'el'} {W['forma']} pide {N} paladas y en {segundos:.0f} s se ven {vistas}: " + (f"hay {len(plan) - 1} saltos de tiempo" if len(plan) > 1 else f"empieza con {plan[0][2]} ya dadas"))
    return SimpleNamespace(W=W, M=M, H=H, F=F, T=T, t=t, es=es, n=n, Z0=Z0, claves=claves, trozos=[d for d in tr if d], partes=partes, saltos=saltos, nudillos=nu, sucesos=cosas, avisos=av, monton=(es * mo[0], mo[1], r), cansado=ca, van=van, cortes=[p[2] for p in plan],
        cuentas=dict(paladas=N, se_ven=vistas, litros_pedidos=round(pide, 1), litros_sacados=round(sale, 1), litros_del_monton=round(sube, 1), esponja=round(sube / max(1e-6, sale), 3), hondo=round(float((T.Z0 - T.Z).max()), 3), alto_del_monton=round(float((T.Z - T.Z0).max()), 3)))


def capas(D, base, info, rodilla, polo):
    """Lo que hace el cuerpo mientras trabaja, en lugar de la espera: los giros y sitios de cada mando, como los deja `movimiento.cuerpo_entero`. `rodilla`: hacia dónde le apunta en reposo; `polo`: dónde está en reposo el mando de cada codo."""
    R, i, n, t = dict(base), dict(info), D.n, D.t; j = lambda f: np.concatenate([f(S) for *_, S in D.partes]); T = np.arange(n) / FPS; x = j(lambda S: S.x); ca = D.cansado; az = np.random.default_rng(D.W["semilla"] + 3); re = np.sin(2 * np.pi * T / (3.6 - 1.4 * min(1, ca))) * (0.6 + 1.5 * ca); tiembla = lambda s: alisa(az.normal(0, 1, n), 9) * s * 4
    x[:, 6] -= re; Rt, Rc = _lleva_torso(x); R["torso"], R["chest"], R["hips"] = (Rt, x[:, :3]), (Rc, None), (np.tile(np.eye(3), (n, 1, 1)), None); g, b = j(lambda S: S.mira.gira) + tiembla(0.6), j(lambda S: S.mira.baja) + tiembla(0.5) - 0.5 * re
    for h, p in (("neck", 0.35), ("head", 0.65)): R[h] = (_rot("z", g * p) @ _rot("x", b * p), None)
    ro = {}; co = codos(D)
    for l, m in (("L", 1), ("R", -1)): p = SimpleNamespace(**{q: j(lambda S: getattr(S.pies[l], q)) for q in ("P", "ya", "rod", "sube")}); R["foot_ik." + l] = (_rot("z", p.ya) @ _rot("x", p.sube), p.P - t.tobillo[l]); R["toe_ik." + l] = (np.tile(np.eye(3), (n, 1, 1)), None); ro[l] = -(p.rod - m * rodilla); R["shoulder." + l] = (_rot("y", -m * (1.2 * re + 3.0 * ca)), None); R["upper_arm_ik_target." + l] = (np.tile(np.eye(3), (n, 1, 1)), co[l] - polo[l])
    nu = {}
    for l in "LR":                                             # los nudillos: cerrados del todo, y medio abiertos mientras la mano se recoloca
        def uno(S, d):
            m = S.manos[l]; a = [np.array(D.nudillos[l][q[2]][d]) for q in m.como]; w = np.zeros(len(m.suelta)) if len(a) < 2 else suave(*np.array([-5, 8]) + S.U.cambia, np.arange(len(m.suelta))); v = a[0] + (a[-1] - a[0]) * w[:, None, None]; return v * (1 - 0.6 * m.suelta)[:, None, None]
        nu[l] = {d: j(lambda S: uno(S, d)) for d in DEDOS}
    i.update(rodilla=ro, nudillos=nu, ojos=j(lambda S: S.mira.ojos), saltos=D.saltos, baja=float(-x[:, 2].min()), pecho=0.0); return R, i


# ---- en Blender
def suelo_de(sitio):
    """Lo que hay debajo de los pies en ese sitio: el objeto en que se va a cavar. None si no hay nada, o si viene enlazado de la librería y no se puede tocar."""
    import bpy
    from mathutils import Vector
    if s := bpy.data.objects.get("Suelo"): return s
    si, _, _, _, o, _ = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector(sitio) + Vector((0, 0, 0.4)), Vector((0, 0, -1))); return o if si and o.type == "MESH" and o.library is None and not o.get("rig_id") else None


def de_indicacion(que, campos, rig, sitio, giro, segundos, suelo=None, semilla=3, cortes=None, aprobado=None):
    """La frase (o los campos), hecha números para esa persona, en ese sitio (x, y, z) y con ese giro. `aprobado`: de dónde salen los trabajos que ya gustaron (trabajos.lee). Devuelve (el trabajo o None, lo que
    conviene saber, lo que se pide y aún no se sabe hacer)."""
    from mathutils import Euler, Matrix
    suelo = suelo or suelo_de(sitio); W = TR.lee(que, campos, semilla, float(rig["alto"] * rig.scale[0]), aprobado)
    if W["verbo"] is None: return None, W["avisos"], W["pendientes"]
    M = Matrix.LocRotScale(sitio, Euler((0, 0, np.radians(giro))), None); D = prepara(W, Talle.de(rig), segundos, TI.altura_de(suelo, M) if suelo else None, cortes); D.matriz, D.sitio, D.giro, D.suelo = M, tuple(sitio), float(giro), suelo; du = float(W.get("segundos") or segundos)
    return D, W["avisos"] + D.avisos + ([f"dice que dura {du:g} s, y la escena, {segundos:g}: trabaja toda la escena"] if abs(du - segundos) > 0.1 else []), W["pendientes"]


def dicho(D):
    """Lo que se hizo, para el informe y la memoria: de qué trabajo se trata, con qué medidas, las cuentas de la tierra y lo que suena."""
    return {**{k: D.W[k] for k in ("verbo", "herramienta", "material", "forma", "largo", "ancho", "hondo", "lado", "ritmo", "fuerza", "animo", "plantilla")}, "indicacion": D.W["dice"], **D.cuentas, "sucesos": D.sucesos}


def caras(D):
    """La cara de quien trabaja, si nadie pide otra: aprieta los dientes al clavar y al levantar y, entre una palada y otra, coge aire; más, cuanto más cansado."""
    r, ca, du = [(0.0, "cansado", min(1.0, 0.35 + 0.6 * D.cansado)) if D.cansado > 0.25 else (0.0, "serio", 0.7)], D.cansado, 0.45 + 0.5 * D.M["dureza"]; entre = r[0][1:]
    for f0, f1, S in D.partes:
        s0 = f0 / FPS
        if f0: r.append((s0, *entre))
        for a in S.A: r += [(max(s0, s0 + a["toca"] - 0.10), "esfuerzo", du), (s0 + a["dentro"] + 0.15, *entre), (s0 + a["suelta"] - 0.05, "esfuerzo", 0.35 + 0.35 * ca), (s0 + a["lanza"] + 0.20, *entre)]
        if S.U.descansa is not None: r.append((s0 + S.U.descansa + 0.2, "cansado", min(1.0, 0.55 + 0.45 * ca)))
    r = sorted(((max(0.0, t), *q) for t, *q in r if t < D.n / FPS), key=lambda q: q[0]); return [q for q, s in zip(r, [*r[1:], (1e9,)]) if s[0] > q[0]]      # una sola cara en cada momento: lo de antes de empezar ya ha pasado


def _cuadro(P, lado, altura, focal, asp, aire=0.06, bajo=0.70):
    """El cuadro más pequeño en que caben esos puntos vistos desde ahí, contando con que lo de cerca se ve más grande: (metros que se ven de arriba abajo, el centro). Si sobra sitio a lo alto, lo de más
    abajo queda a `bajo` del cuadro, donde van los subtítulos, y no centrado."""
    a, b = np.radians(lado), np.radians(altura); d = np.array([np.sin(a) * np.cos(b), -np.cos(a) * np.cos(b), np.sin(b)]); r = np.array([np.cos(a), np.sin(a), 0.0]); u = np.cross(d, r); c = P.mean(0); H = 3.0
    for _ in range(25): q = P - c; L = H * focal / 36 * max(1.0, asp); z = L / np.maximum(0.3, L - q @ d); x, y = q @ r * z, q @ u * z; c = c + r * (x.max() + x.min()) / 2 + u * (y.max() + y.min()) / 2; H = max(np.ptp(y), np.ptp(x) / asp) * (1 + 2 * aire)
    y = y - (y.max() + y.min()) / 2; return float(H), c + u * max(y.max() - (0.5 - aire) * H, (bajo - 0.5) * H + y.min())      # por el plano de la imagen: subir la mira en vertical acercaba la cámara, y ya no cabía


def _ve(D, f):
    """Lo que hay que ver de quien trabaja en el plano que empieza en ese fotograma, en su sistema: él de pie, sus piernas, el hoyo, el montón (y a medio hacer), y por donde pasan la herramienta y, aunque se yerga, la cabeza."""
    al, (cx, cy), (mx, my, r) = D.t.alto, (D.es * D.F["centro"][0], D.F["centro"][1]), D.monton; w = np.linspace(0, 2 * np.pi, 12, endpoint=False); S = next((S for a, b, S in D.partes if a <= f < b), D.partes[-1][2]); U, q, h = S.U, S.huesos, al - D.t.cabeza[2]
    yo = np.array([(0, 0, al + 0.03), (0.34 * al / 1.7, 0, 0.55 * al), (-0.34 * al / 1.7, 0, 0.55 * al), (0.2, 0.1, 0), (-0.2, 0.1, 0)]); ho = np.stack([cx + D.F["largo"] / 2 * np.cos(w), cy + D.F["ancho"] / 2 * np.sin(w), 0 * w], 1); mo = np.concatenate([np.stack([mx + r * np.cos(w), my + r * np.sin(w), 0 * w], 1), [(mx, my, 0.8 * r)]])
    co = (q["cabeza"] + _une(q["cabeza"] - q["cuello"]) * 0.45 * h)[::5]; pasa = np.concatenate([np.maximum(U.P[::5], [-9, -9, 0]), co + [0, 0, 0.8 * h], co + [0, 0.55 * h, 0.55 * h]]); pies = np.array([(0.24, 0.12, 0), (-0.24, 0.12, 0), (0.16, 0, 0.42 * al), (-0.16, 0, 0.42 * al)]); return dict(yo=yo, pies=pies, hoyo=ho, monton=mo, medio=0.5 * mo + 0.5 * mo.mean(0), pasa=pasa, claro=np.array([(0, -0.1, 0.92 * al), (cx, cy, 0.15), (mx, my, r)]))      # `claro`: lo que nada puede tapar


def planos(D, quien, asp=9 / 16, otros=(), libre=None):
    """Los planos de un trabajo, si nadie los pide: de cuerpo entero al empezar, con el sitio donde va a caer la tierra; de cerca, donde entra la hoja, cuando va por la mitad; y al acabar, desde más arriba, el hoyo y el
    montón. En cada uno cabe por donde pasa la herramienta y, aunque se yerga, la cabeza. Desde el lado en que cabe todo en un cuadro más pequeño. `asp`: lo ancho entre lo alto. `otros`: [(su trabajo, quién)…] los que
    trabajan a la vez: al empezar y al acabar se les ve a todos, y de cerca, a uno cada vez. `libre(de, a)`: qué parte del camino de un sitio a la cámara está libre (encuadre.despejado), para no ponerla detrás de un árbol."""
    s = [round(a / FPS, 3) for a, _, _ in D.partes]; son = [(D, quien), *otros]; aqui = np.linalg.inv(np.array(D.matriz)); varios = (25, 32, 40, 48, 56, 64)
    def todo(E, con, P, claro, altura, focal, de=varios if otros else (25, 30, 35, 40, 45), empuje=0.008):
        M, r = np.array(E.matriz), None; en = lambda p: M[:3, :3] @ p + M[:3, 3]
        for i, g in enumerate((*de, *(-x for x in de))):       # por el otro lado, si son varios da lo mismo; si es uno, solo cuando por este hay algo delante
            g *= E.es; H, c = _cuadro(P, g, altura, focal, asp); a, b = np.radians(g), np.radians(altura); p = c + H * focal / 36 * max(1.0, asp) * np.array([np.sin(a) * np.cos(b), -np.cos(a) * np.cos(b), np.sin(b)])
            nota = H + 0.012 * abs(abs(g) - 35) + 3.0 * (i >= len(de) and not otros) + (5.0 * (1 - min(libre(en(q), en(p)) for q in (c, *claro))) if libre else 0.0)
            if r is None or nota < r[0] - 1e-9: r = nota, H, c, g
        _, H, c, g = r; return dict(a=[round(float(v), 3) for v in en(c + [0, 0, 0.06 * H])], alto=round(H, 2), altura=altura, lado=round(((E.giro + g + 180) % 360) - 180, 1), focal=focal, con=con, empuje=empuje)
    def plano(j):
        f = D.partes[j][0]; ellos = quien if not otros else [q for _, q in son]
        def ve(*que):                                          # de todos, visto desde el primero
            r = []
            for E, _ in son: A, V = aqui @ np.array(E.matriz), _ve(E, f); r += [V[k] if E is D else V[k] @ A[:3, :3].T + A[:3, 3] for k in que]
            return np.concatenate(r)
        if j == len(s) - 1: return todo(D, ellos, ve("yo", "hoyo", "medio" if otros else "monton", "pasa"), ve("claro"), 20, 35)
        if j % 2: E, q = son[j // 2 % len(son)]; V = _ve(E, f); return todo(E, q, np.concatenate([V["pies"], V["hoyo"], V["pasa"]]), V["claro"][:2], 30, 45, (25, 30, 35, 40, 45), 0.02)
        return todo(D, ellos, ve("yo", "hoyo", "medio", "pasa"), ve("claro"), 8, 40, *(((-25, -30, -35),) if j and not otros else ()))
    return [{"de": q, **plano(j)} for j, q in enumerate(s)]


def manchas(D):
    """Lo que se va ensuciando, por fotograma: (la herramienta, quien trabaja), cada uno {estado: valores}. Sube con cada palada; en un salto de tiempo, de golpe, que es cuando ha dado las que no se ven. La
    hoja, ya metida en la tierra: así sale sucia y no se mancha a la vista."""
    f, N, e = np.arange(1, D.n + 1), D.cuentas["paladas"], D.M["ensucia"]; p, h = np.zeros(D.n), np.zeros(D.n)
    for (f0, f1, _), i0 in zip(D.partes, D.cortes): p[f0:f1] = i0 / N; h[f0:f1] = float(i0 > 0)
    for toca, de, i in D.van: x = suave(toca, toca + 12, f); fin = next((b for a, b, _ in D.partes if a <= toca - 1 < b), D.n); x[fin:] = 0; p = np.maximum(p, x * (i + 1) / N); y = suave(de - 4, de + 6, f); y[fin:] = 0; h = np.maximum(h, y)
    return ({k: h * (0.28 + 0.22 * v + 0.10 * p) for k, v in e.items()}, {k: v * 0.34 * (0.12 + 0.88 * p ** 0.7) * np.clip(p * N, 0, 1) for k, v in e.items()})


def _claves(o, nombre, saltos, **canales):
    """Una acción con esas curvas, un valor por fotograma: {ruta: (N, ejes)}."""
    import bpy
    from movimiento import canal, curva
    ac = bpy.data.actions.new(nombre); ra, bolsa = canal(ac, o); [curva(bolsa, ruta, e, v[:, e], None, 1, saltos) for ruta, v in canales.items() for e in range(v.shape[1])]; ad = o.animation_data or o.animation_data_create(); ad.action = ac; ad.action_slot = ra


def monta(D, rig, cosas, trae, col, nombre, bolsa=None):
    """La herramienta con sus claves, las manos en ella, el terreno que se abre (en `D.suelo`) y los terrones. Todo cuelga de un Empty, «Obra · quien», puesto en su sitio y con su giro: se mueve entero. `trae(nombre)`: la colección de ese objeto. `bolsa`: las curvas del esqueleto, para lo que se mancha."""
    import bpy
    from comun import objeto
    from movimiento import _cuat, curva
    e, es, sa, suelo = D.H["escala"], D.es, D.saltos, D.suelo; j = lambda f: np.concatenate([f(S) for *_, S in D.partes]); ob = objeto(f"Obra · {nombre}", None, col); ob.empty_display_size = 0.4; ob.location = D.sitio; ob.rotation_euler.z = np.radians(D.giro)
    he = objeto(f"{D.H['objeto'].capitalize()} · {nombre}", None, col, ob); he.instance_type = "COLLECTION"; he.instance_collection = trae(D.H["objeto"]); he.scale = (e,) * 3; he.empty_display_size = 0.2; he.rotation_mode = "QUATERNION"; P, R = j(lambda S: S.U.P), j(lambda S: S.U.R); sucia, sucio = manchas(D); [he.__setitem__("estado_" + k, 0.0) for k in ("barro", "mojado", "polvo")]; _claves(he, f"obra · {he.name}", sa, location=P, rotation_quaternion=_cuat(R), **{f'["estado_{k}"]': v[:, None] for k, v in sucia.items()})
    for k, v in sucio.items():                                 # a lo que ya traiga puesto
        if bolsa is not None and "estado_" + k in rig: curva(bolsa, f'["estado_{k}"]', 0, np.maximum(v, float(rig["estado_" + k])), None, 1, sa)
    for l, z in (("R", ""), ("L", "_izq")):                    # las guías cuelgan de la herramienta: si alguien la mueve en Blender, las manos van con ella
        g = objeto(f"Guía {'derecha' if l == 'R' else 'izquierda'} · {nombre}", None, col, he); g.empty_display_type = "ARROWS"; g.empty_display_size = 0.08; g.rotation_mode = "QUATERNION"; ma = lambda S: S.manos[l]; ce = j(lambda S: ma(S).centro + ma(S).lejos); _claves(g, f"obra · {g.name}", sa, location=np.einsum("nji,nj->ni", R, ce - P) / e, rotation_quaternion=_cuat(np.einsum("nji,njk->nik", R, j(lambda S: ma(S).guia))))
        a = cosas["Agarre_objeto" + z]; a.scale = rig.scale
        for tipo in ("COPY_LOCATION", "COPY_ROTATION"): c = a.constraints.new(tipo); c.name = "Obra: a la herramienta"; c.target = g
        rig["alcance" + z], rig["agarre" + z], rig["radio_objeto" + z] = 1.0, 0.0, float(D.H["radio"][(l == "R") == (es > 0)] / rig.scale[0])
        # el codo, hacia donde le toca
        q = rig.pose.bones["upper_arm_parent." + l]; q["pole_vector"] = True; "pole_parent" in q and q.__setitem__("pole_parent", 0)
    m = TI.material_tierra(f"Tierra abierta · {nombre}", D.M, TI.de_siempre(suelo.data.materials[0]) if suelo and suelo.data.materials else None, suelo); te = TI.monta(D.T, D.Z0, D.claves, col, ob, m, f"Hoyo · {nombre}", es, sa); T = D.T
    if suelo: b = TI.BORDE; x = sorted((es * (T.x[0] + b), es * (T.x[-1] - b))); TI.esconde(suelo, ob, *x, T.y[0] + b, T.y[-1] - b); TI.siega(suelo, te)
    to = TI.terrones(D.trozos, col, ob, he, TI.material_tierra("Terrones · " + D.W["material"], D.M), f"Terrones · {nombre}", es, e)
    esc = bpy.context.scene; esc["trabajos"] = json.dumps({**json.loads(esc.get("trabajos", "{}")), nombre: {"herramienta": he.name, "hoyo": te.name, "terrones": to.name if to else None, "agarres": [cosas["Agarre_objeto" + z].name for z in ("", "_izq")], "largo": D.H["largo"] / e, "cuentas": D.cuentas, "esponja": D.M["esponja"], "saltos": sa, "paladas": [(n, round(float(a), 1)) for n, _, a, _ in D.claves if n.startswith("Hoyo") and a > 1]}}, ensure_ascii=False)      # para medidas.py
    return SimpleNamespace(obra=ob, herramienta=he, hoyo=te, terrones=to)


def codos(D):
    """Hacia dónde va cada codo, en el sistema de quien trabaja: {lado: puntos (N, 3)}, a un palmo por fuera."""
    j = lambda f: np.concatenate([f(S) for *_, S in D.partes]); return {l: alisa(j(lambda S: S.manos[l].codo + S.manos[l].hacia * 0.30 * D.t.k), 0) for l in "LR"}
