"""Cavar con las manos, de rodillas: las dos juntas, como una pala pequeña que entra con los dedos por delante, se cierra, sale cargada y se vacía a un lado. La tierra, la agenda y las cuentas son las de `faena.py`; aquí
está lo que cambia: por dónde van las manos, cómo se pone el cuerpo de rodillas y cómo se cierran los dedos. Vale para cavar, para tapar y para llenar algo.

La pala que hacen las manos tiene su sistema, como la de verdad: la punta de los dedos en el origen, los dedos hacia -z y las palmas mirando a -y. Metros y grados, en el sistema de quien trabaja."""
from types import SimpleNamespace

import numpy as np

import agarres as AG
import faena as FA
import tierra as TI
from faena import agenda, trozos  # noqa: F401  (se cava a la misma cadencia que con la pala, y la tierra se carga y se cae igual)
from movimiento import FPS, _rot, _une, alisa, suave

RODILLA = dict(x=0.135, y=-0.075, z=0.056)      # dónde se apoya cada rodilla, para quien mide 1,70
DEDO = {"f_index": [(9, -3), (17, 0), (12, 0)], "f_middle": [(10, 0), (19, 0), (13, 0)], "f_ring": [(12, 1), (20, 0), (14, 0)], "f_pinky": [(13, 3), (22, 0), (15, 0)], "thumb": [(8, 14), (12, 0), (10, 0)]}      # las manos ahuecadas: grados de cada nudillo
SUELTO = {"f_index": [(6, 0), (14, 0), (9, 0)], "f_middle": [(7, 0), (16, 0), (10, 0)], "f_ring": [(9, 0), (18, 0), (11, 0)], "f_pinky": [(11, 0), (20, 0), (12, 0)], "thumb": [(2, 8), (8, 0), (6, 0)]}      # y puestas en los muslos


def corta(V, F, Zt, M, H, W, t, semilla, donde): return TI.golpes(V, F, Zt, M, H, semilla, hacia=0.0, th=(36, 50))


def suena(a, M): fu = a["p"]["sale"] / 2; return [(a["toca"] + 0.4 * (a["dentro"] - a["toca"]), "escarba", 0.35 + 0.4 * M["dureza"]), (a["dentro"] + 0.10, "arranca", 0.5 * fu)]


def largo_de(t): return max(float(np.linalg.norm(t.mano[l].dedos["f_middle"][3] - t.muneca[l])) for l in "LR") * 0.97      # de la muñeca a la yema, con la mano algo cerrada


def recorrido(A, W, t, H, F, n, semilla, cansado=0.0, alto=None, acaba=True):
    """Por dónde van las manos juntas: como `faena.recorrido`, con la muñeca en lugar de la empuñadura."""
    T = np.arange(n) / FPS; k, Lg = t.k, largo_de(t); az = np.random.default_rng(int(semilla) + 31); K = []; suelo = alto or (lambda x, y: 0.0); mango = FA.mango
    def clave(s, P, th, a, ro=0.0, v=None): K.append((s, np.asarray(P, float) + Lg * mango(th, a), None if v is None else np.asarray(v, float), th, a, ro))
    for i, q in enumerate(A):
        p = q["p"]; o = np.array([*FA._donde_esta(p), 0.0]); E = np.array(p["E"], float); th, a = p["th"], p["az"] + 8 * float(np.clip((E[0] - o[0]) / 0.3, -1, 1)); d = q["d"] = p["d"]; q["az"], u = a, mango(th, a); fin = E - d * np.array([-np.sin(np.radians(p["az"])) * np.sin(np.radians(th)), np.cos(np.radians(p["az"])) * np.sin(np.radians(th)), np.cos(np.radians(th))])
        clave(q["cerca"], E + [0, 0.03 * k, 0.085 * k], th - 6, a); clave(q["toca"], E, th, a, v=-u * 0.45); clave(q["dentro"], fin, th + 5, a, v=(0, 0, 0)); clave(q["suelta"], fin + [0, -0.03 * k, 0.55 * d], 73, a * 0.6, v=(0, 0.05, 0.25))
        so = float(suelo(E[0], E[1])); alza = so + (0.17 + 0.02 * az.normal()) * k * (1 - 0.15 * cansado); clave(q["arriba"], [o[0] + 0.45 * (E[0] - o[0]) + 0.03 * k, max(E[1], o[1] - 0.52 * k) + 0.05 * k, alza], 80 + 3 * az.normal(), 10 + 3 * az.normal())
        L = np.array([*q["blanco"], 0.0]); de = L[:2] - o[:2] - [0.05 * k, -0.18 * k]; lejos = np.hypot(*de); de = de / max(1e-6, lejos); q["vira"] = float(np.clip(np.degrees(np.arctan2(L[0] - o[0], -(L[1] - o[1]))) * 0.55, 6, 40)); a5 = float(np.clip(np.degrees(np.arctan2(de[0], -de[1])), 14, 100)); z = max(float(q["suelo"][0](*L[:2])) + 0.10 * k, alza - 0.03 * k); P5 = np.array([L[0] - de[0] * 0.10 * k, L[1] - de[1] * 0.10 * k, z])
        q["v"] = np.array([de[0] * 0.8, de[1] * 0.8, 0.25]); clave(q["lanza"], P5, 74, a5, -14, v=[de[0] * 0.55, de[1] * 0.55, 0.0]); clave(q["fin"], P5 + [de[0] * 0.06, de[1] * 0.06, 0.0], 78, a5 + 5, -74 - 8 * az.random(), v=(0, 0, 0))
    ult = A[-1]["fin"] if A else 0.0; S = None
    if acaba and n / FPS > ult + 0.6: S = ult + 0.95 / W["ritmo"]
    elif A: q = A[-1]; clave(ult + 0.7 / W["ritmo"], np.array(q["p"]["E"]) + [0, 0.03 * k, 0.085 * k], q["p"]["th"] - 6, q["az"])
    if not K: clave(0.0, [0, -0.45 * k, 0.15 * k], 50, 0)
    if S: clave(S + 60, K[-1][1] - Lg * mango(K[-1][3], K[-1][4]), *K[-1][3:6], v=(0, 0, 0))
    if len(K) < 2: K.append((K[0][0] + 60, *K[0][1:]))
    K.sort(key=lambda q: q[0]); ts = [q[0] for q in K]; no = [None] * len(K); th, a, ro = (alisa(FA._hermite(ts, [q[i] for q in K], no, T)[:, 0], 1.0) for i in (3, 4, 5)); G = alisa(FA._hermite(ts, [q[1] for q in K], [q[2] for q in K], T), 1.0); u = mango(th, a); entra, lleva, gira, hunde = (np.zeros(n) for _ in range(4)); vi = np.zeros(n)
    for q in A: lleva += suave(q["dentro"], q["suelta"], T) * suave(q["lanza"] + 0.10, q["lanza"] - 0.02, T); y = suave(q["arriba"] - 0.20, q["lanza"], T) * suave(q["fin"] + 0.40, q["fin"], T); gira += y; vi += y * q["vira"]; hunde += suave(q["cerca"], q["toca"], T) * suave(q["arriba"], q["suelta"], T)
    re = np.zeros(n) if S is None else suave(ult + 0.10, S, T); U = SimpleNamespace(H=H, n=n, T=T, P=G - Lg * u, th=th, az=a, ro=ro, u=u, R=FA.ejes(th, a, ro), abajo=np.full(n, Lg), entra=entra, pesa=0 * T, lleva=np.clip(lleva, 0, 1), descansa=S, corre=FA.corre(A, T), reposa=re, centro=F["centro"])
    # de rodillas: el muslo se echa hacia atrás al agacharse sobre el hoyo, y al acabar se sienta en los talones
    be = np.radians(13 + 13 * hunde * (1 - re) + 34 * re); z = float(suelo(0.0, RODILLA["y"] * k)) + RODILLA["z"] * k; ca = np.stack([0 * T, RODILLA["y"] * k + t.muslo * np.sin(be), z + t.muslo * np.cos(be)], 1); x0 = np.zeros((n, 9)); c = cansado; x0[:, 3] = (26 + 5 * c + 16 * hunde - 7 * gira) * (1 - re) + (12 + 8 * c) * re; x0[:, 5] = 0.40 * vi; x0[:, 6] = (12 + 4 * c + 8 * hunde) * (1 - re) + (10 + 5 * c) * re; x0[:, 8] = 0.75 * vi; m0 = 0.5 * (t.cadera["L"] + t.cadera["R"]); Rt, _ = FA._lleva_torso(x0); x0[:, :3] = ca - t.torso - np.einsum("nij,j->ni", Rt, m0 - t.torso)
    co = np.c_[U.corre, 0 * T]; U.x0 = x0; U.hinca = {l: np.array([s * RODILLA["x"] * k, RODILLA["y"] * k, z]) + co for l, s in (("L", 1), ("R", -1))}; U.apoyo = np.stack([0 * T, (0.04 - 0.16 * np.clip(hunde, 0, 1) + 0.13 * re) * k], 1) + U.corre; return U      # con las manos en la tierra, parte del peso va en ellas


def pies(U, t, alto=None):
    """Las piernas de quien está de rodillas: la espinilla en el suelo, hacia atrás, y el empeine también."""
    r = {}; suelo = alto or (lambda x, y: 0.0)
    for l, s in (("L", 1), ("R", -1)):
        ro = U.hinca[l]; x, y = 0.115 * s * t.k, RODILLA["y"] * t.k + 0.985 * t.espinilla; z = float(suelo(x, y)) + 0.062 * t.k; dy = np.sqrt(max(1e-6, t.espinilla ** 2 - (z - ro[0, 2]) ** 2 - (x - s * RODILLA["x"] * t.k) ** 2)); P = np.stack([U.corre[:, 0] + x, ro[:, 1] + dy, np.full(U.n, z)], 1); v = t.punta[l] - t.tobillo[l]; g = np.arange(100, 176, 1.0); zs = v[1] * np.sin(np.radians(g)) + v[2] * np.cos(np.radians(g)); gi = float(g[np.abs(z + zs - (z - 0.062 * t.k) - 0.022 * t.k).argmin()]); un = np.ones(U.n)      # lo que gira el pie para que los dedos toquen el suelo por el empeine
        r[l] = SimpleNamespace(P=P, ya=-4.0 * s * un, rod=6.0 * s * un, sube=gi * un, peso=0.5 * un, pisa=np.ones(U.n, bool), dedos=0 * un, en=0 * un)
    return r


def _manos(U, t, q, pi):
    """La muñeca y el giro de cada mano: las dos juntas y ahuecadas, o puestas en los muslos cuando descansa."""
    r = {}; re = U.reposa; W0 = largo_de(t); K = FA._rodillas(t, q, {l: pi[l].P for l in "LR"}, {l: pi[l].rod for l in "LR"})
    for l, s in (("L", 1), ("R", -1)):
        m = t.mano[l]; F, N = _une(np.array([-0.10 * s, 0.0, -1.0])), np.array([-0.42 * s, -1.0, 0.0]); N = _une(N - F * (N @ F)); B = AG.tri(F, N) @ AG.tri(m.f, m.n).T; A = U.R @ B; W = U.P + np.einsum("nij,j->ni", U.R, np.array([0.047 * s * t.k, 0.026 * t.k, W0]))
        mu = _une(K[l] - q["cadera"][l]); ar = _une(np.array([0.0, 0.0, 1.0]) - mu * mu[:, 2:]); Wr = q["cadera"][l] + mu * (0.60 * t.muslo) + ar * 0.100 * t.k; Fr = _une(mu + np.array([-0.22 * s, 0, -0.05])); Nr = _une(-ar - Fr * (-ar * Fr).sum(1, keepdims=True)); Ar = np.stack([Fr, Nr, np.cross(Fr, Nr)], -1) @ AG.tri(m.f, m.n).T
        import manejo as MJ
        w = re[:, None]; A = MJ._mezcla(A, Ar, re); W = W * (1 - w) + Wr * w + np.stack([0 * re, -0.05 * t.k * np.sin(np.pi * re), 0.05 * t.k * np.sin(np.pi * re)], 1); r[l] = SimpleNamespace(W=W, A=A, cogida=np.ones(U.n))
    return r


def resuelve(U, A, t, W, cansado=0.0, alto=None):
    """El cuerpo, de rodillas, se inclina y gira lo justo para que las manos lleguen; los codos, donde menos doblen las muñecas."""
    import manejo as MJ
    pi = pies(U, t, alto); C = SimpleNamespace(x=U.x0 + np.c_[U.corre, np.zeros((U.n, 7))])
    for v in range(3): m = _manos(U, t, FA._huesos(t, C.x), pi); C = FA.cuerpo(U, A, t, W, pi, {l: m[l].W for l in "LR"}, cansado, 24 if v == 0 else 12, False)
    q = FA._huesos(t, C.x); m = _manos(U, t, q, pi); s = SimpleNamespace(g=SimpleNamespace(t=t), q=q, suelta={l: (None, None, np.tile([0.5 * e, 0.8, -0.3], (U.n, 1))) for l, e in (("L", 1), ("R", -1))}); ma, de = {}, {}; r = U.H["radio"][0]
    for l, e in (("L", 1), ("R", -1)):
        g = MJ._codo(s, l, m[l]); f = t.mano[l]; F, N = g.A @ f.f, g.A @ f.n; M = AG.guia(l, F, N); ma[l] = SimpleNamespace(guia=M, lejos=np.zeros((U.n, 3)), F=F, N=N, Z=e * -np.cross(F, N), muneca=g.W, centro=g.W - FA._sitio(t, l, M, r)[3], codo=g.codo, hacia=g.hacia, dobla=g.dobla, lado=g.lado, gira=g.gira, largo=g.largo, suelta=np.zeros(U.n), como=[], mal=0.0)
        a, b = ({d: np.array([(x, e * z) for x, z in v], float) for d, v in Q.items()} for Q in (DEDO, SUELTO)); de[l] = {d: a[d] + (b[d] - a[d]) * U.reposa[:, None, None] for d in FA.DEDOS}
    c = U.centro; return SimpleNamespace(U=U, A=A, pies=pi, x=C.x, manos=ma, huesos=q, mira=FA.mirada(U, A, t, q, (c[0], c[1], -0.10)), dedos=de)
