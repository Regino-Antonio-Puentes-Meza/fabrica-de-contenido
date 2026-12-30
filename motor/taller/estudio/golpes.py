"""El pico y la azada, que se alzan y caen; y el rastrillo, la azada o el revés de la pala, que se alargan, se posan y se traen. El trabajo es el mismo que con la pala (la tierra, el cuerpo, las manos y
las cuentas son de `faena.py`); aquí está solo lo que cambia: cuándo pasa cada cosa, por dónde va la herramienta y qué hace la tierra que arranca.

    GOLPE        alza, cae de golpe, hace palanca y, si es para sacar la tierra, la trae a rastras hasta el montón
    ARRASTRE     alarga, posa, tira hacia sí y levanta

Las dos manos van en el mango: la de atrás, al final; la de delante se corre por él, cerca de la cabeza al alzar y junto a la otra al caer. Metros y grados, en el sistema de quien trabaja."""
from types import SimpleNamespace

import numpy as np

import faena as FA
import tierra as TI
from movimiento import FPS, alisa, suave

PLANTA = {"golpe": {"L": (0.170, -0.150), "R": (-0.170, 0.115)}, "arrastre": {"L": (0.150, -0.170), "R": (-0.165, 0.130)}}      # los pies, uno delante del otro: para quien mide 1,70


def filo(H): return np.array(H.get("punta", (0.0, 0.0, 0.0)), float)


def llega(X, gx, gy, H, lo=16.0, hi=66.0):
    """Cómo va el mango con el filo en `X` para que su final quede encima de (gx, gy): (el final, cuánto está vencido, hacia dónde)."""
    L, pu, th, a = H["largo"], filo(H), 45.0, 0.0
    for _ in range(8): P = X - FA.ejes(th, a, 0.0) @ pu; d = np.array([gx, gy]) - P[:2]; th = float(np.degrees(np.arcsin(np.clip(np.hypot(*d) / L, np.sin(np.radians(lo)), np.sin(np.radians(hi)))))); a = float(np.degrees(np.arctan2(-d[0], d[1])))
    return X - FA.ejes(th, a, 0.0) @ pu + L * FA.mango(th, a), th, a


def _da(X, o, t, H):
    """La postura del mango al dar el golpe: lo más vencido que cabe por delante de los muslos sin que las manos bajen de la rodilla."""
    for y in (-0.14, -0.20, -0.26, -0.32, -0.38, -0.44):
        r = llega(X, o[0] - 0.07 * t.k, o[1] + y * t.k, H, 18.0, 58.0)
        if r[0][2] > 0.40 * t.alto: break
    return r


def _camino(A, B, suelo, n=24, hunde=0.0):
    """De un punto a otro por encima del suelo, sin cortar los bordes: la cuerda de lo más alto. Devuelve f(s de 0 a 1) -> puntos."""
    s = np.linspace(0, 1, n); xy = A[:2] + (B[:2] - A[:2]) * s[:, None]; z = np.array([float(suelo(*q)) for q in xy]); z[0], z[-1] = max(A[2], z[0] - 0.02), max(B[2], z[-1]); h = z.copy()
    for i in range(n):                                         # la envolvente por arriba, entre cada par de puntos
        for j in range(i + 2, n): h[i:j + 1] = np.maximum(h[i:j + 1], z[i] + (z[j] - z[i]) * (s[i:j + 1] - s[i]) / (s[j] - s[i]))
    h[0] = A[2]; h[1:] = alisa(h, 1.2)[1:] - hunde; return lambda v: np.stack([np.interp(v, s, q) for q in (xy[:, 0], xy[:, 1], h)], -1)


class _Va:
    """La herramienta a lo largo del plano: la empuñadura (o el final del mango), cuánto va vencido y hacia dónde, y lo que separan las dos manos. Se escribe por tramos."""
    def __init__(s, T, H, sep): n = len(T); s.T, s.H, s.G, s.th, s.a, s.sep, s.seco = T, H, np.zeros((n, 3)), np.zeros(n), np.zeros(n), np.full(n, float(sep)), np.zeros(n, bool); s.ya = None
    def m(s, a, b): return (s.T >= a - 1e-9) & (s.T < b - 1e-9)
    def quieta(s, a, b, mueve=None): q = s.m(a, b); s.G[q] = s.ya[0] + (0 if mueve is None else mueve(s.T[q])); s.th[q], s.a[q] = s.ya[1:]
    def aire(s, a, b, fin, p=1.0, pg=None):
        """De donde esté a `fin` por el aire. `p`: 1, suave; más, cada vez más deprisa (un golpe). `pg`: lo mismo para las manos, que van por delante."""
        q = s.m(a, b); x = np.clip((s.T[q] - a) / max(1e-6, b - a), 0, 1); u = x * x * (3 - 2 * x) if p == 1.0 else x ** p; v = u if pg is None else x ** pg; G, th, az = s.ya; s.G[q] = G + (fin[0] - G) * v[:, None]; s.th[q], s.a[q] = th + (fin[1] - th) * u, az + (fin[2] - az) * u; s.ya = fin
    def suelo(s, a, b, X, th1, a1, x=None):
        """Con el filo por donde diga `X(s)`, y el mango de como esté a esos grados."""
        q = s.m(a, b); x = suave(a, b, s.T[q]) if x is None else x(s.T[q]); th, az = s.ya[1] + (th1 - s.ya[1]) * x, s.ya[2] + (a1 - s.ya[2]) * x; pu, L = filo(s.H), s.H["largo"]; f = lambda P, t_, a_: P - FA.ejes(t_, a_, 0.0) @ pu + L * FA.mango(t_, a_)
        s.G[q], s.th[q], s.a[q] = f(X(x), th, az) if q.any() else s.G[q], th, az; s.ya = (f(X(1.0), th1, a1), th1, a1)


def _une_todo(V, A, t, W, H, n, x0, acaba, ult, planta, alto, **mas):
    """Lo que falta para que sea un recorrido como el de la pala: al acabar se apoya en ella; y todo, suave, menos los golpes."""
    T, k, L = V.T, t.k, H["largo"]; S = None; suelo = alto or (lambda x, y: 0.0)
    if acaba and n / FPS > ult + 0.5:
        x, y, th, a, ab = FA.apoyo(t, H); x, y = np.array([x, y]) + (FA._donde_esta(A[-1]["p"]) if A else 0.0); z = float(suelo(x, y)) + 0.004; S = ult + 1.25 / W["ritmo"]; atras = max(0.0, V.ya[0][1] - y - 0.10 * k) if V.ya else 0.0; V.aire(ult, S, (np.array([x, y, z]) + L * FA.mango(th, a), th, a)); m = V.m(ult, S); V.G[m, 1] -= 0.75 * atras * np.sin(np.pi * np.clip((T[m] - ult) / (S - ult), 0, 1)) ** 1.5; V.quieta(S, 1e9); V.sep += (L - H.get("sobra", 0.05) * H["escala"] - ab * H["escala"] - V.sep) * suave(ult, S, T); x0 += (np.array([0, 0.03 * k, -0.03 * k, 8, 0, 0, 7, 0, 0]) - x0) * suave(ult + 0.1, S + 0.1, T)[:, None]
    lisa = lambda v: np.where(V.seco if v.ndim == 1 else V.seco[:, None], v, alisa(v, 0.9)); G, th, a = lisa(V.G), lisa(V.th), lisa(V.a); u = FA.mango(th, a)
    return SimpleNamespace(H=H, n=n, T=T, P=G - L * u, th=th, az=a, ro=np.zeros(n), u=u, R=FA.ejes(th, a, 0.0), abajo=L - H.get("sobra", 0.05) * H["escala"] - alisa(V.sep, 1.0), entra=np.zeros(n), pesa=np.zeros(n), lleva=np.zeros(n), descansa=S, corre=FA.corre(A, T), x0=x0, planta=planta, **mas)


# ---- el golpe
def agenda(ps, W, H, segundos, semilla, desde=0.0, cansado=0.0, acaba=True, k=1.0):
    """Los golpes que caben, con sus momentos: `cerca`, empieza a alzar; `alto`, arriba; `toca` y `dentro`, el golpe; `suelta`, acaba la palanca; `lanza`, deja la tierra. Segundos."""
    az = np.random.default_rng(int(semilla) + 21); r, t = [], desde
    for p in ps:
        F = {q: v / W["ritmo"] * az.uniform(0.93, 1.08) for q, v in H["fases"].items()}; F["golpea"] = max(0.19, H["fases"]["golpea"] / W["ritmo"] ** 0.3 / (0.85 + 0.15 * W["fuerza"])); F["alza"] *= 1 + 0.35 * cansado; a = dict(p=p)
        if r and (m := FA.se_mueve(r[-1]["p"], p, k, W["ritmo"]))[0]: a["anda"] = (r[-1]["fin"] + 0.05, r[-1]["fin"] + 0.05 + m[1]); t = max(t, a["anda"][1])
        a["cerca"] = t + 0.45 * cansado * az.random(); a["alto"] = a["cerca"] + F["alza"]; a["baja"] = a["alto"] + 0.05; a["dentro"] = a["baja"] + F["golpea"]; a["toca"] = a["dentro"] - 0.035; a["suelta"] = a["dentro"] + 0.06 + F["palanca"]; a["arriba"] = a["suelta"]; a["lanza"] = a["suelta"] + F.get("arrastra", 0.0); a["boca"] = a["lanza"]; a["fin"] = a["lanza"] + 0.12; a["cae"] = a["lanza"] + 0.10; t = a["vuelve"] = a["lanza"] + F["vuelve"]
        if a["fin"] > segundos - (0.15 if acaba else 0.0) and r: break
        r.append(a)
    return r


def recorrido(A, W, t, H, F, n, semilla, cansado=0.0, alto=None, acaba=True):
    """Por dónde va: como `faena.recorrido`, y además `x0`, cómo está el cuerpo antes de buscar la postura exacta."""
    T = np.arange(n) / FPS; k, az = t.k, np.random.default_rng(int(semilla) + 31); s0, s1 = (v * k for v in H["separa"]); V = _Va(T, H, s1); suelo = alto or (lambda x, y: 0.0); arr, da, tra, vi = (np.zeros(n) for _ in range(4)); fo = 0.80 + 0.20 * W["fuerza"]
    for i, q in enumerate(A):
        p = q["p"]; o = FA._donde_esta(p); E = np.array(p["E"], float); h, th = np.radians(p["az"]), np.radians(p["th"]); d = q["d"] = p["d"]; X = E + d * np.array([np.sin(h) * np.sin(th), -np.cos(h) * np.sin(th), -np.cos(th)]); q["az"] = p["az"]      # hasta dónde se clava, como en el corte
        gol = _da(X, o, t, H); tope = (np.array([*(o + [-0.06 * k, -0.24 * k]), (H["sube"] + 0.012 * az.normal()) * t.alto * (1 - 0.08 * cansado)]), H["alza"] * (0.90 + 0.10 * fo) - 16 * cansado + 3 * az.normal(), 2 * az.normal())
        if V.ya is None: V.ya = llega(E + [0, 0.02, 0.02], o[0] - 0.05 * k, o[1] - 0.22 * k, H)
        ant = A[i - 1]["lanza"] if i else -9.0
        if "anda" in q: v = np.array([*(o - FA._donde_esta(A[i - 1]["p"])), 0.0]); V.quieta(ant, q["cerca"], lambda x: v * suave(*q["anda"], x)[:, None] + [0, 0, 0.05] * suave(q["anda"][0], q["anda"][0] + 0.2, x)[:, None]); V.ya = (V.ya[0] + v + [0, 0, 0.05], *V.ya[1:])
        else: V.quieta(ant, q["cerca"])
        V.aire(q["cerca"], q["alto"], tope); V.quieta(q["alto"], q["baja"]); V.aire(q["baja"], q["dentro"], gol, 2.1, 1.5); arr += suave(q["cerca"], q["alto"], T) * suave(q["dentro"], q["baja"] + 0.02, T); V.seco |= np.abs(T - q["dentro"]) < 2.4 / FPS
        V.sep += (s0 - s1) * suave(q["cerca"], q["cerca"] + 0.7 * (q["alto"] - q["cerca"]), T) * suave(q["dentro"] - 0.02, q["baja"], T); da += suave(q["baja"] + 0.02, q["dentro"], T) * suave(q["lanza"] + 0.45, q["lanza"], T)
        # clavada: se queda, tiembla y hace palanca. La punta sube hacia él y arranca lo de encima
        m = V.m(q["dentro"], q["dentro"] + 0.06); V.quieta(q["dentro"], q["dentro"] + 0.06); V.th[m] += 1.6 * W["_M"]["dureza"] * np.cos(95 * (T[m] - q["dentro"])) * np.exp(-(T[m] - q["dentro"]) / 0.03); sale = X + [0, 0.35 * d + 0.02, 0.55 * d]; V.suelo(q["dentro"] + 0.06, q["suelta"], lambda x: X + (sale - X) * np.asarray(x)[..., None], gol[1] - H["palanca"], gol[2])
        if H.get("arrastra"):                                  # y la trae hasta el montón, por encima del borde
            L = np.array([*q["blanco"], 0.0]); de = L[:2] - sale[:2]; L[:2] -= de / max(1e-6, np.hypot(*de)) * min(0.07, 0.3 * np.hypot(*de)); L[2] = float(q["suelo"][1](*L[:2])) + 0.005; g, th1, a1 = llega(L, o[0] - 0.07 * k + 0.30 * (L[0] - o[0]), max(o[1] - 0.30 * k, L[1] + 0.30) if L[1] > o[1] - 0.55 * k else o[1] - 0.18 * k, H, 16.0, 60.0); V.suelo(q["suelta"], q["lanza"], _camino(sale, L, q["suelo"][1]), th1, a1); y = suave(q["suelta"], q["lanza"], T) * suave(q["lanza"] + 0.45, q["lanza"], T); tra += y; vi += y * float(np.clip(np.degrees(np.arctan2(L[0] - o[0], -(L[1] - o[1]))) * 0.42, -6, 26)); q["mira"] = [L[0], L[1], 0.1]
        else: q["mira"] = [E[0], E[1], E[2]]
        q["deja"] = V.ya
    ult = A[-1]["lanza"] if A else 0.0
    if A and not (acaba and n / FPS > A[-1]["fin"] + 0.5):      # el plano se corta aquí: iba a por el siguiente
        o = FA._donde_esta(A[-1]["p"]); e = A[-1]["alto"] - A[-1]["cerca"]; V.aire(ult + 0.05, ult + 0.05 + e, (np.array([*(o + [-0.06 * k, -0.24 * k]), H["sube"] * t.alto]), H["alza"] - 16 * cansado, 0.0)); V.quieta(ult + 0.05 + e, 1e9); arr += suave(ult + 0.05, ult + 0.05 + e, T); m = V.m(ult, ult + 0.05); V.G[m], V.th[m], V.a[m] = A[-1]["deja"]
    c = cansado; ba = alisa(np.clip(0.60 * t.alto - V.G[:, 2], 0, 0.55), 4); x0 = np.zeros((n, 9)); x0[:, 1] = 0.02 * k + 0.05 * k * da; x0[:, 2] = -0.030 * k - 0.045 * k * da - 0.40 * ba; x0[:, 3] = 15 + 5 * c - 12 * arr + 15 * da + 30 * ba; x0[:, 5] = -3 + vi; x0[:, 6] = 8 + 5 * c - 12 * arr + 8 * da; x0[:, 8] = -9 * arr + 0.5 * vi; return _une_todo(V, A, t, W, H, n, x0, acaba, ult, PLANTA["golpe"], alto, liso=1.0)


def trozos(V, a, Q, U, M, semilla, tope, dentro=None):
    """Lo que hace la tierra con un golpe: lo de encima salta y, si se arrastra, lo demás va delante de la hoja hasta el montón y ahí se queda. Lo mismo que devuelve `tierra.trozos`."""
    p, az = a["p"], np.random.default_rng(int(semilla) + 77); f, D = np.clip(Q.Za - Q.Zb, 0, None).ravel(), np.clip(Q.Mb - Q.Ma, 0, None).ravel(); r = TI._tamanos(p["sale"] * M["esponja"] * 0.86, M, az, tope); n = len(r); lleva = bool(U.H.get("arrastra"))
    if not n or f.sum() < 1e-9 or D.sum() < 1e-9: return None
    e = lambda k, z: np.stack([V.X.ravel()[k] + az.uniform(-1, 1, n) * V.paso / 2, V.Y.ravel()[k] + az.uniform(-1, 1, n) * V.paso / 2, z], 1); k = az.choice(len(D), n, p=D / D.sum()); nu = az.random(n) ** 0.55; R = e(k, Q.Ma.ravel()[k] + nu * D[k] + np.where(nu > 0.6, 0.30, -0.35) * r); f, techo = TI.de_donde(V, Q.Za, f); k = az.choice(len(f), n, p=f / f.sum()); P0 = e(k, np.minimum(Q.Zb.ravel()[k] + az.random(n) * f[k], techo[k] - r * 1.15 - 0.004)); giro = az.normal(0, 1, (n, 4)); giro /= np.linalg.norm(giro, axis=1)[:, None]
    F = lambda s: s * FPS + 1; i0 = int(np.clip(round(a["tira"] * FPS), 0, U.n - 1)); va = az.random(n) > (0.16 if lleva else 1.1); Rs = np.tile(U.R[i0], (n, 1, 1)); pu, an = filo(U.H), U.H["ancho"]; q0 = (P0 - U.P[i0]) @ U.R[i0]; t0 = F(a["tira"]) + az.uniform(0, 2.0, n); t1, t2 = t0 + 1e-3, t0 + 2e-3; q1, sale = q0.copy(), P0.copy(); L = R.copy()
    if va.any():                                               # delante de la hoja, amontonado contra ella
        m = int(va.sum()); q1[va] = np.stack([az.uniform(-0.46, 0.46, m) * an, pu[1] * az.uniform(0.25, 0.98, m), pu[2] + 0.012 + 0.10 * az.random(m) ** 1.6], 1); t1[va] = F(a["suelta"]) + (a["lanza"] - a["suelta"]) * FPS * az.uniform(0.05, 0.40, m); t2[va] = F(a["lanza"]) + az.uniform(-1.5, 2.5, m); j = t2[va] - 1; ja = np.clip(np.round(j).astype(int), 0, U.n - 1); Rs[va] = U.R[ja]; sale[va] = np.stack([np.interp(j, np.arange(U.n), U.P[:, x]) for x in range(3)], 1) + np.einsum("nij,nj->ni", U.R[ja], q1[va]); L[va, :2] = sale[va, :2] + 0.25 * np.clip(R[va, :2] - sale[va, :2], -0.12, 0.12)
    sa = ~va; w = az.uniform(0, 2 * np.pi, n); lejos = np.where(lleva, 0.05 + 0.14 * az.random(n), 0.02 + 0.10 * az.random(n) ** 2); L[sa, :2] = (P0[:, :2] + np.stack([np.cos(w), np.sin(w) + 0.5], 1) * lejos[:, None])[sa]; R[sa & lleva] = L[sa & lleva]; L[:, 2] = V.alto(L[:, 0], L[:, 1], Q.Mb) + 0.35 * r; R[sa & lleva, 2] = L[sa & lleva, 2]
    tv = np.where(va, az.uniform(0.03, 0.09, n), np.where(r < 0.014, az.uniform(0.18, 0.42, n), az.uniform(0.08, 0.22, n))); t3 = t2 + tv * FPS; t4 = t3 + FPS * np.clip(np.linalg.norm(R - L, axis=1) / 0.40, 0.06, 0.70) * az.uniform(0.8, 1.3, n); eje = az.normal(0, 1, (n, 3)); eje /= np.linalg.norm(eje, axis=1)[:, None]
    return dict(n=n, r=r, fin=R, giro=giro, cual=az.integers(0, TI.FORMAS, n), aplasta=np.ones(n), p0=P0, q0=q0, q1=q1, t0=t0, t1=t1, t2=t2, t3=t3, t4=t4, sale=sale, toca=L, eje=eje, vel=az.uniform(1.0, 5.0, n) * np.clip(0.016 / r, 0.5, 1.6), Rs=Rs, R0=U.R[i0])


def suena(a, M): fu = a["p"]["sale"] / 3; return [(a["toca"], "golpea", 0.6 + 0.5 * M["dureza"]), (a["dentro"] + 0.10, "arranca", fu)] + ([(a["suelta"] + 0.05, "arrastra", fu)] if a["lanza"] > a["suelta"] + 0.1 else [])


# ---- el arrastre
def tiras(V, F, Zt, M, H, W, t, semilla, donde):
    """Las pasadas que igualan ese trozo: a tiras que se pisan un poco, de un lado a otro y vuelta."""
    az = np.random.default_rng(int(semilla) + 55); cx, cy = F["centro"]; m = max(1, int(np.ceil(F["largo"] / (0.86 * H["ancho"])))); xs = cx + (np.arange(m) - (m - 1) / 2) * F["largo"] / m; r = []
    for v in range(1 if M.get("suelto") else 2):               # las hojas, de una vez: lo que se queda atrás es poco
        for x in xs[::1 if v == 0 else -1]: x = float(x + az.normal(0, 0.012)); y0, y1 = cy - F["ancho"] / 2 - 0.03 + az.normal(0, 0.015), cy + F["ancho"] / 2 + 0.03 + az.normal(0, 0.015); r.append(dict(E=(x, float(y0), float(V.alto(x, y0))), y0=float(y0), y1=float(y1), az=0.0, th=0.0, d=0.02, litros=0.0, sale=0.0, vuelta=v))
    return r


def agenda_tiras(ps, W, H, segundos, semilla, desde=0.0, cansado=0.0, acaba=True, k=1.0):
    az = np.random.default_rng(int(semilla) + 21); r, t = [], desde
    for p in ps:
        F = {q: v / W["ritmo"] * az.uniform(0.92, 1.09) for q, v in H["fases"].items()}; a = dict(p=p, cerca=t + 0.35 * cansado * az.random())
        if r and (m := FA.se_mueve(r[-1]["p"], p, k, W["ritmo"]))[0]: a["anda"] = (r[-1]["fin"], r[-1]["fin"] + m[1]); a["cerca"] = max(a["cerca"], a["anda"][1] - 0.5 * F["alarga"])
        a["toca"] = a["cerca"] + F["alarga"]; a["dentro"] = a["tira"] = a["toca"] + F["posa"]; a["lanza"] = a["dentro"] + F["tira"]; a["suelta"] = a["arriba"] = a["boca"] = a["lanza"]; a["fin"] = a["lanza"] + 0.10; a["cae"] = a["lanza"]; t = a["vuelve"] = a["lanza"] + F["levanta"]
        if a["fin"] > segundos - (0.15 if acaba else 0.0) and r: break
        r.append(a)
    return r


def recorrido_tiras(A, W, t, H, F, n, semilla, cansado=0.0, alto=None, acaba=True):
    T = np.arange(n) / FPS; k, az = t.k, np.random.default_rng(int(semilla) + 31); sep = 0.38 * k * min(1.0, H["largo"] / 1.35); V = _Va(T, H, sep); trae, sale = np.zeros(n), np.zeros(n); vi = np.zeros(n); suelo = alto or (lambda x, y: 0.0)
    for i, q in enumerate(A):
        p = q["p"]; o = FA._donde_esta(p); x = p["E"][0]; gx = o[0] - 0.32 * k + 0.35 * (x - o[0]); X0, X1 = np.array([x, p["y0"], float(suelo(x, p["y0"])) + 0.002]), np.array([x, p["y1"], float(suelo(x, p["y1"])) + 0.002]); lejos, cerca = llega(X0, gx, o[1] - 0.32 * k, H), llega(X1, gx - 0.04 * k, o[1] - 0.10 * k, H); q["d"], q["az"] = 0.02, 0.0; q["mira"] = [x, 0.5 * (p["y0"] + p["y1"]), 0.0]
        if V.ya is None: V.ya = llega(0.5 * (X0 + X1) + [0, 0, 0.07], gx, o[1] - 0.28 * k, H)
        V.quieta(A[i - 1]["fin"] if i else -9.0, q["cerca"]); alza = lambda P, z: (P[0] + [0, 0, z], *P[1:]); m = V.m(q["cerca"], q["toca"]); V.aire(q["cerca"], q["toca"], lejos); V.G[m, 2] += 0.13 * k * np.sin(np.pi * np.clip((T[m] - q["cerca"]) / (q["toca"] - q["cerca"]), 0, 1)) ** 0.8; V.quieta(q["toca"], q["dentro"]); camino = _camino(X0, X1, suelo, 16, 0.006); V.suelo(q["dentro"], q["lanza"], camino, cerca[1], cerca[2], lambda s: 0.25 * (s - q["dentro"]) / (q["lanza"] - q["dentro"]) + 0.75 * suave(q["dentro"], q["lanza"], s)); V.aire(q["lanza"], q["fin"], alza(cerca, 0.05))
        trae += suave(q["dentro"], q["lanza"], T) * suave(q["lanza"] + 0.5, q["lanza"], T); sale += suave(q["cerca"], q["toca"], T) * suave(q["lanza"], q["dentro"], T); vi += suave(q["cerca"], q["toca"], T) * suave(q["lanza"] + 0.4, q["lanza"], T) * float(np.clip(0.4 * np.degrees(np.arctan2(x - o[0], 1.0 * k)), -14, 14))
    ult = A[-1]["fin"] if A else 0.0
    if A and not (acaba and n / FPS > ult + 0.5): V.quieta(ult, 1e9)
    x0 = np.zeros((n, 9)); x0[:, 1] = 0.02 * k - 0.05 * k * sale + 0.04 * k * trae; x0[:, 2] = -0.035 * k - 0.015 * k * sale; x0[:, 3] = 11 + 4 * cansado + 13 * sale - 3 * trae; x0[:, 5] = vi - 4; x0[:, 6] = 7 + 5 * cansado + 6 * sale; x0[:, 8] = 0.5 * vi - 16 * trae; return _une_todo(V, A, t, W, H, n, x0, acaba, ult, PLANTA["arrastre"], alto)


def trozos_tiras(V, a, Q, U, M, semilla, tope, dentro=None):
    """Los terrones que hay en esa tira van delante de las púas según los alcanza, y se quedan donde las levanta."""
    p, az = a["p"], np.random.default_rng(int(semilla) + 77); an = U.H["ancho"]; r = TI._tamanos(0.5 + 1.6 * M["terrones"], M, az, tope); r = r[r < 0.021]; n = len(r)
    if not n: return None
    y0, y1 = p["y0"], p["y1"]; x = p["E"][0] + az.uniform(-0.48, 0.48, n) * an; y = y0 + (y1 - y0) * az.uniform(0.05, 0.92, n); P0 = np.stack([x, y, V.alto(x, y, Q.Za) + 0.3 * r], 1); F = lambda s: s * FPS + 1; T = np.arange(U.n); pu = filo(U.H); fi = U.P + np.einsum("nij,j->ni", U.R, pu); w = (U.T >= a["dentro"]) & (U.T <= a["lanza"]); s = np.interp(y - 0.02, np.maximum.accumulate(fi[w, 1]), T[w]) if w.sum() > 2 else np.full(n, a["dentro"] * FPS); i0 = np.clip(np.round(s).astype(int), 0, U.n - 1); q0 = np.einsum("nji,nj->ni", U.R[i0], P0 - U.P[i0])
    fin = np.stack([x + az.normal(0, 0.02, n), y1 + 0.02 + 0.07 * az.random(n), 0 * x], 1); fin[:, 2] = V.alto(fin[:, 0], fin[:, 1], Q.Zb) + 0.3 * r; t2 = F(a["lanza"]) + az.uniform(-1, 1, n); j = np.clip(np.round(t2 - 1).astype(int), 0, U.n - 1); sale = U.P[j] + np.einsum("nij,nj->ni", U.R[j], q0); giro = az.normal(0, 1, (n, 4)); giro /= np.linalg.norm(giro, axis=1)[:, None]; eje = np.tile([1.0, 0, 0], (n, 1)); t0 = s + 1
    return dict(n=n, r=r, fin=fin, giro=giro, cual=az.integers(0, TI.FORMAS, n), aplasta=np.ones(n), asoma=0.3, p0=P0, q0=q0, q1=q0, t0=t0, t1=t0 + 1, t2=t2, t3=t2 + 2, t4=t2 + 2 + az.uniform(3, 9, n), sale=sale, toca=0.5 * (sale + fin) * [1, 1, 0] + fin * [0, 0, 1], eje=eje, vel=np.full(n, 2.0), Rs=np.tile(U.R[int(np.median(i0))], (n, 1, 1)), R0=U.R[int(np.median(i0))])


# ---- lo suelto que hay encima del suelo: las púas se lo llevan, y el suelo se queda como estaba
def _plano(az, n, ladea):
    """Un giro casi plano: hacia cualquier lado, algo ladeada, y boca arriba o boca abajo."""
    a, u, t, b = az.uniform(0, np.pi, n), az.uniform(0, 2 * np.pi, n), az.normal(0, np.radians(ladea) / 2, n), (az.random(n) < 0.5) * np.pi / 2; q = lambda *e: np.stack(e, 1); return TI._por(q(np.cos(t), np.sin(t) * np.cos(u), np.sin(t) * np.sin(u), 0 * t), TI._por(q(np.cos(a), 0 * a, 0 * a, np.sin(a)), q(np.cos(b), 0 * b, np.sin(b), 0 * b)))


def caidas(V, F, semilla, caja=None, tantas=640):
    """Las hojas que hay antes de que pase nadie: muchas en el trozo que le toca a quien rastrilla y, con `caja` (x0, x1, y0, y1), cada vez menos alrededor. `P`, dónde está cada una; `r`, la mitad de lo que mide; `ya`, si se la han llevado; `alto`, lo que sube el montón en cada sitio."""
    az = np.random.default_rng(int(semilla) + 91); (cx, cy), a, b = F["centro"], F["largo"] / 2 + 0.04, F["ancho"] / 2 + 0.05; x0, x1, y0, y1 = caja or (cx - a, cx + a, cy - b, cy + b); n = int((x1 - x0) * (y1 - y0) * tantas); x, y = az.uniform(x0, x1, n), az.uniform(y0, y1, n); d = np.hypot(np.clip(np.abs(x - cx) - a, 0, None), np.clip(np.abs(y - cy) - b, 0, None)); s = az.random(n) < np.where(d > 0, 0.40 * np.exp(-d / 0.45), 1.0) * (np.clip((np.minimum.reduce([x - x0, x1 - x, y - y0, y1 - y]) - 0.03) / 0.30, 0, 1) if caja else 1.0)
    x, y, n = x[s], y[s], int(s.sum()); return SimpleNamespace(P=np.stack([x, y, V.alto(x, y) + az.uniform(0.010, 0.034, n)], 1), r=az.uniform(0.019, 0.037, n), giro=_plano(az, n, 15), cual=az.integers(0, TI.FORMAS, n), ya=np.zeros(n, bool), alto={}, V=V)


def _al_monton(ho, x, y, r, az):
    """Dónde se queda cada una en el cordón: encima de las que ya hay y, si ahí sube mucho, un poco al lado."""
    z = np.zeros(len(x)); x, y = x.copy(), y.copy(); c = 0.032
    for i in az.permutation(len(x)):
        k = min(((int(np.floor(x[i] / c)) + u, int(np.floor(y[i] / c)) + v) for u in (0, 1, -1) for v in (0, 1, -1)), key=lambda q: ho.alto.get(q, 0.0) + 0.004 * ((q[0] + 0.5 - x[i] / c) ** 2 + (q[1] + 0.5 - y[i] / c) ** 2)); x[i], y[i] = ((k[j] + az.random()) * c for j in (0, 1)); z[i] = ho.alto.get(k, 0.0); ho.alto[k] = z[i] + 0.44 * r[i]
    return np.stack([x, y, ho.V.alto(x, y) + z + 0.010], 1)


def hojas(V, p, ho, semilla, a=None, U=None, cuando=None):
    """Las que se lleva esa pasada, desde que las alcanzan las púas hasta que las levanta: van delante, apretadas contra ellas, y se quedan en un cordón. Lo mismo que `tierra.trozos`. Sin `U` es una pasada que no se ve: ya están juntas desde el principio o, con `cuando`, desde ese corte."""
    az = np.random.default_rng(int(semilla) + 77); an = 0.38 if U is None else U.H["ancho"]; k = np.flatnonzero(~ho.ya & (np.abs(ho.P[:, 0] - p["E"][0]) < an / 2 + 0.012) & (ho.P[:, 1] > p["y0"] - 0.03) & (ho.P[:, 1] < p["y1"] - 0.03)); k = k[az.random(len(k)) > (0.03 if p.get("vuelta") else 0.10)]; n = len(k)
    if not n: return None
    ho.ya[k] = True; P0, r, giro, y1 = ho.P[k], ho.r[k], ho.giro[k], p["y1"]; R = _al_monton(ho, P0[:, 0] + az.normal(0, 0.03, n), y1 + 0.015 + np.abs(az.normal(0, 0.055, n)), r, az); d = dict(n=n, r=r, cual=ho.cual[k], aplasta=np.ones(n))
    if U is None:
        if cuando is None: return {**d, "fin": R, "giro": _plano(az, n, 34)}
        ya = np.full(n, float(cuando)); return {**d, "fin": R, "giro": giro, "p0": P0, "q0": R, "q1": R, "sale": R, "toca": R, **{x: ya for x in ("t0", "t1", "t2", "t3", "t4")}, "eje": np.tile([0, 0, 1.0], (n, 1)), "vel": np.zeros(n), "Rs": np.tile(np.eye(3), (n, 1, 1)), "R0": np.eye(3)}
    T = np.arange(U.n); fi = U.P + np.einsum("nij,j->ni", U.R, filo(U.H)); w = (U.T >= a["dentro"]) & (U.T <= a["lanza"]); s = np.interp(P0[:, 1] - 0.015, np.maximum.accumulate(fi[w, 1]), T[w]) if w.sum() > 2 else np.full(n, a["dentro"] * FPS); ult = a["lanza"] * FPS; i0, i1 = (np.clip(np.round(x).astype(int), 0, U.n - 1) for x in (s, np.minimum(s + 6, ult))); a_ella = lambda i, P: np.einsum("nji,nj->ni", U.R[i], P - U.P[i])
    q0 = a_ella(i0, P0); lleno = np.argsort(np.argsort(s)) / max(1, n - 1); q1 = a_ella(i1, np.stack([np.clip(P0[:, 0], p["E"][0] - an / 2, p["E"][0] + an / 2), fi[i1, 1] + 0.010 + 0.095 * az.random(n) ** 1.2 * (0.4 + 0.6 * lleno), fi[i1, 2] + 0.006 + 0.080 * az.random(n) ** 1.4 * lleno ** 0.6], 1))      # las primeras, abajo; las demás se suben encima
    t0 = s + 1; t1 = t0 + az.uniform(4, 9, n); t2 = np.maximum(t1 + 0.5, ult + 1 + az.uniform(-1, 1.5, n)); j = np.clip(np.round(t2 - 1).astype(int), 0, U.n - 1); sale = U.P[j] + np.einsum("nij,nj->ni", U.R[j], q1); eje = az.normal(0, 1, (n, 3)); eje /= np.linalg.norm(eje, axis=1)[:, None]; R0 = U.R[int(np.median(i0))]; t3 = t2 + az.uniform(2, 5, n)
    return {**d, "fin": R, "giro": giro, "p0": P0, "q0": q0, "q1": q1, "t0": t0, "t1": t1, "t2": t2, "t3": t3, "t4": t3 + az.uniform(3, 9, n), "sale": sale, "toca": 0.5 * (sale + R) * [1, 1, 0] + (R + [0, 0, 0.012]) * [0, 0, 1], "eje": eje, "vel": az.uniform(0.5, 3.0, n), "Rs": U.R[j], "R0": R0}


def quedan(ho): k = np.flatnonzero(~ho.ya); return dict(n=len(k), r=ho.r[k], fin=ho.P[k], giro=ho.giro[k], cual=ho.cual[k], aplasta=np.ones(len(k))) if len(k) else None      # las que nadie se ha llevado


GOLPE = SimpleNamespace(agenda=agenda, recorrido=recorrido, resuelve=FA.resuelve, trozos=trozos, suena=suena, corta=lambda V, F, Zt, M, H, W, t, semilla, donde: TI.golpes(V, F, Zt, M, H, semilla))
ARRASTRE = SimpleNamespace(agenda=agenda_tiras, recorrido=recorrido_tiras, resuelve=FA.resuelve, trozos=trozos_tiras, corta=tiras, caidas=caidas, hojas=hojas, quedan=quedan)
