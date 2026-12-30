"""La excavadora, trabajando: la pluma, el balancín y el cazo se doblan para que los dientes vayan por donde tienen que ir, y la máquina gira para vaciar en el montón. La tierra es la de siempre (`tierra.py`): cada
cazada se lleva una rebanada del suelo, y lo que sale de la zanja aparece en el montón, que crece y se asienta.

    prepara(trabajo, segundos)     todo lo que pasa, en números, sin Blender
    monta(D, col, nombre)          y a Blender: la máquina por partes (`objetos.EXCAVA`), el terreno y los terrones
    planos(D, asp)                 desde dónde se ve

La máquina mira a -y y abre delante de ella, a lo largo: si le piden más de lo que alcanza, lo de más allá ya está abierto y se la ve acabar. Metros y grados, en su sistema."""
import json
from types import SimpleNamespace

import numpy as np

import faena as FA
import tierra as TI
import trabajos as TR
from movimiento import FPS, alisa, suave

ALCANCE = dict(cerca=1.75, lejos=4.15, hondo=1.45)      # desde el centro de la máquina, con los dientes en el suelo; y lo más hondo
ABIERTO = -52.0          # la boca del cazo hacia abajo, vaciándose: hacia dónde apuntan los dientes desde su bulón (0, al frente; -90, abajo; -180, hacia la máquina)


def geometria():
    from objetos import EXCAVA as E
    p = {k: np.array(E[k], float) for k in ("pluma", "balancin", "cazo", "dientes")}; d = lambda a, b: float(np.linalg.norm(p[b] - p[a])); return SimpleNamespace(x=float(E["x"]), gatos=E["gatos"], L=(d("pluma", "balancin"), d("balancin", "cazo"), d("cazo", "dientes")), **p)


# ---- la tierra
def lugar(W):
    """La zanja, delante de la máquina y a lo largo; y el montón, a un lado, en caballón."""
    M = TR.MATERIALES[W["material"]]; g = geometria(); H = TR.HERRAMIENTAS["excavadora"]; largo = max(W["largo"], W["ancho"]); an = float(np.clip(min(W["largo"], W["ancho"]), H["ancho"] + 0.04, 0.80)); hondo = min(W["hondo"], ALCANCE["hondo"]); ve = min(largo, ALCANCE["lejos"] - ALCANCE["cerca"]); y1 = -ALCANCE["cerca"]; F = dict(planta="rectangulo", largo=an, ancho=largo, hondo=hondo, centro=(g.x, y1 - largo / 2)); w = (an * hondo * 0.85 * M["esponja"] / np.tan(np.radians(M["pendiente"]))) ** 0.5
    es = -1 if W["lado"] == "derecha" else 1; mx = g.x + es * (an / 2 + 0.30 + w); return SimpleNamespace(F=F, ve=ve, w=w, es=es, mx=float(mx), y=(y1 - largo, y1), caja=(min(g.x - an / 2, mx - w) - 0.55, max(g.x + an / 2, mx + w) + 0.55, y1 - largo - 0.55, y1 + 0.45))


def cazadas(T, F, Zt, y0, y1, litros, semilla):
    """Por dónde pasa el cazo hasta llegar a la medida: a capas, de lejos a cerca. [{"y0", "y1", "z" (a qué altura van los dientes)}…]"""
    az = np.random.default_rng(int(semilla) + 55); cx, an = F["centro"][0], F["largo"]; en = np.abs(T.x - cx) < 0.30 * an; Z = T.Z[:, en].mean(1); M = Zt[:, en].mean(1); r = []; paso = min(1.15, y1 - y0); m = max(1, int(np.ceil((y1 - y0) / paso - 1e-6))); capa = litros / 1000 / (0.92 * paso * an); n = max(1, int(np.ceil(F["hondo"] / capa)))
    for c in range(n):
        for j in range(m):
            a = y0 + (y1 - y0) * j / m; b = a + (y1 - y0) / m + (0.06 if j < m - 1 else 0.0); s = (T.y >= a) & (T.y <= b)
            if (Z[s] - M[s]).mean() > 0.04: z = float((T.Z0[:, en].mean(1)[s]).mean() - F["hondo"] * (c + 1) / n + az.normal(0, 0.012)); r.append(dict(y0=float(a), y1=float(b), z=z, d=0.6, gordos=1.9)); Z[s] = np.minimum(Z[s], np.maximum(z, M[s]))
    return r


def _rebana(T, p, F, Zt, M, semilla):
    """Quita esa rebanada: baja al entrar, va a nivel y sube al salir. Devuelve los litros que se lleva."""
    s = np.clip((T.Y - p["y0"]) / (p["y1"] - p["y0"]), 0, 1); en = (np.abs(T.X - F["centro"][0]) < F["largo"] / 2 + 0.05) & (T.Y > p["y0"] - 0.02) & (T.Y < p["y1"] + 0.02); arr = T.Z.copy(); f = np.interp(s, [0, 0.16, 0.82, 1.0], [0.35, 1.0, 1.0, 0.55]); ru = 0.018 * TI.ruido(T.X, T.Y, 0.09, semilla) * (0.5 + M["terrones"]); co = np.maximum(T.Z0 - (T.Z0 - p["z"]) * f + ru, Zt); N = np.where(en, np.minimum(arr, co), arr); j, i = np.nonzero(arr - N > 1e-4)
    if len(i): m = int(0.2 / T.paso); a = (slice(max(0, j.min() - m), j.max() + m), slice(max(0, i.min() - m), i.max() + m)); N[a] = TI.asienta(N[a], M["pared"], T.paso, 16)
    T.Z = N; TI._menudo(T, arr - N, 0.004 + 0.008 * M["terrones"], 0.07, semilla + 7); return T.litros(arr - N)


# ---- la máquina
def dobla(G, y, z, fi):
    """Con los dientes en (y, z) y el cazo apuntando a `fi` (N,): los giros de la pluma, el balancín y el cazo respecto a como están en el catálogo, y dónde queda cada bulón. Todo en el plano del brazo. Si no alcanza, se queda en su tope, y llega a él frenando."""
    L1, L2, L3 = G.L; f = np.radians(fi); T = np.stack([y, z], -1); P3 = T - L3 * np.stack([-np.cos(f), np.sin(f)], -1); d = P3 - G.pluma; D = np.maximum(np.linalg.norm(d, axis=-1), abs(L1 - L2) + 0.02); to, m = 0.998 * (L1 + L2), 0.16; D = np.where(D > to - m, to - m * np.exp(-(D - to + m) / m), D); u = d / np.linalg.norm(d, axis=-1, keepdims=True); P3 = G.pluma + u * D[..., None]; x = (L1 ** 2 - L2 ** 2 + D ** 2) / (2 * D); h = np.sqrt(np.maximum(0, L1 ** 2 - x ** 2)); n = np.stack([u[..., 1], -u[..., 0]], -1); P2 = G.pluma + u * x[..., None] + n * h[..., None]; an = lambda v: np.arctan2(v[..., 1], v[..., 0])
    T = P3 + L3 * np.stack([-np.cos(f), np.sin(f)], -1); g = lambda a, b, p, q: np.degrees((an(b - a) - an(q - p) + np.pi) % (2 * np.pi) - np.pi); return SimpleNamespace(pluma=g(np.broadcast_to(G.pluma, P2.shape), P2, G.pluma, G.balancin), balancin=g(P2, P3, G.balancin, G.cazo), cazo=g(P3, T, G.cazo, G.dientes), P2=P2, P3=P3, T=T)


def agenda(ps, W, segundos, semilla, desde=0.0, acaba=True):
    H = TR.HERRAMIENTAS["excavadora"]; az = np.random.default_rng(int(semilla) + 21); r, t = [], desde
    for p in ps:
        F = {k: v / W["ritmo"] * az.uniform(0.94, 1.07) for k, v in H["fases"].items()}; a = dict(p=p, cerca=t); a["toca"] = t + F["apunta"]; a["dentro"] = a["tira"] = a["toca"] + 0.45 * F["clava"]; a["suelta"] = a["dentro"] + F["palanca"] + 0.55 * F["clava"]; a["arriba"] = a["suelta"] + F["levanta"]; a["lanza"] = a["arriba"] + 0.25; a["vacia"] = 0.55 * F["echa"]; a["fin"] = a["lanza"] + F["echa"]; a["cae"] = a["lanza"] + 0.6; t = a["fin"] + 0.1
        if a["fin"] > segundos - (0.3 if acaba else 0.0) and r: break
        r.append(a)
    return r


def recorrido(A, G, L, n, alto, acaba):
    """Los dientes (y, z), hacia dónde apunta el cazo y cuánto ha girado la máquina, en cada fotograma."""
    T = np.arange(n) / FPS; K = []; clave = lambda s, y, z, f, g: K.append((s, (y, z, f, g)))
    for q in A:
        p, b = q["p"], q["blanco"]; ze = float(alto(G.x, p["y0"])); R = float(np.hypot(*b)); yb = -float(np.sqrt(max(0.5, R * R - G.x ** 2))); gi = float(np.degrees(np.arctan2(b[1], b[0]) - np.arctan2(yb, G.x))); zb = float(q["alto_monton"]) + 0.95; sube = max(1.15, zb - 0.1); hon = p["z"]
        clave(q["cerca"], 0.35 * yb + 0.65 * p["y0"], sube, -100, 0.55 * gi); clave(q["toca"] - 0.35, p["y0"] - 0.02, max(ze, hon) + 0.40, -82, 0.0); clave(q["toca"], p["y0"], max(ze, hon) + 0.03, -86, 0.0); clave(q["dentro"], p["y0"] + 0.14, hon, -102, 0.0); m = 0.5 * (q["dentro"] + q["suelta"]); clave(m, p["y0"] + 0.62 * (p["y1"] - p["y0"]), hon + 0.02, -128, 0.0); clave(q["suelta"], p["y1"] - 0.02, max(hon + 0.24, ze + 0.02 if hon > ze - 0.3 else hon + 0.34), -166, 0.0); clave(0.55 * q["suelta"] + 0.45 * q["arriba"], p["y1"] - 0.15, ze + 0.75, -178, 0.12 * gi); clave(q["arriba"], 0.25 * p["y1"] + 0.75 * yb + 0.15, sube + 0.30, -178, 0.94 * gi); clave(q["lanza"], yb + 0.20, zb + 0.25, -170, gi); clave(q["lanza"] + 0.6 * (q["fin"] - q["lanza"]), yb, zb, ABIERTO - 10, gi); clave(q["fin"], yb, zb + 0.05, ABIERTO, gi)
    ult = A[-1]; b = ult["blanco"]
    if acaba: clave(ult["fin"] + 1.7, -2.55, 0.85, -100, 0.25 * K[-1][1][3]); clave(ult["fin"] + 60, -2.55, 0.85, -100, 0.25 * K[-1][1][3])
    else: clave(ult["fin"] + 1.6, ult["p"]["y0"], 0.45, -84, 0.0)
    K.sort(key=lambda q: q[0]); v = FA._hermite([q[0] for q in K], [q[1] for q in K], [None] * len(K), T); v = alisa(v, 1.6); J = dobla(G, v[:, 0], v[:, 1], v[:, 2]); return SimpleNamespace(T=T, y=v[:, 0], z=v[:, 1], fi=v[:, 2], gira=v[:, 3], J=J, n=n)


def _marco(G, Q):
    """El cazo como una pala: el origen en los dientes, z hacia su bulón y -y hacia la boca. Para que la tierra vaya en él."""
    a = np.radians(Q.gira); giro = lambda v: np.stack([v[:, 0] * np.cos(a) - v[:, 1] * np.sin(a), v[:, 0] * np.sin(a) + v[:, 1] * np.cos(a), v[:, 2]], 1); t, w = Q.J.T, Q.J.P3 - Q.J.T; w = w / np.linalg.norm(w, axis=1)[:, None]; z = np.stack([0 * a, w[:, 0], w[:, 1]], 1); y = np.stack([0 * a, -w[:, 1], w[:, 0]], 1); z, y = giro(z), giro(y); return giro(np.stack([0 * a + G.x, t[:, 0], t[:, 1]], 1)), np.stack([np.cross(y, z), y, z], -1)


# ---- todo junto
def prepara(W, segundos, altura=None, cortes=None, calidad="normal"):
    """Como `faena.obra`, con una máquina: el terreno, lo que le pasa y cuándo, y cómo se mueve ella."""
    G, L, M, H = geometria(), lugar(W), TR.MATERIALES[W["material"]], dict(TR.HERRAMIENTAS["excavadora"], escala=2.26); n = int(round(segundos * FPS)); sem = int(W["semilla"]); av = []; paso, tope = {"previa": (0.040, 160), "primer_plano": (0.018, 640)}.get(calidad, (0.026, 420)); T = TI.Terreno(*L.caja, altura, paso); Zt = TI.perfil(T, L.F, {**M, "pared": max(M["pared"], 70)}, sem); y0, y1 = L.y; ini = y1 - L.ve; hay = T.litros(T.Z - Zt); az = np.random.default_rng(sem + 61)
    if W["largo"] > L.ve + 0.05: av.append(f"{W['forma']} de {W['largo']:.1f} m: desde donde está, la excavadora alcanza {L.ve:.1f}; lo demás ya está abierto")
    if min(W["largo"], W["ancho"]) > 0.80 + 0.02: av.append(f"ancho de {min(W['largo'], W['ancho']):.1f} m: la excavadora abre {L.F['largo']:.1f}, lo de su cazo y un poco más")
    ve, sale = lambda: T.Z + T.grano, 0.0
    def echa(litros, y, s, largo=0.34): b = np.array([L.mx + az.normal(0, 0.10), y]); TI.echa(T, b, litros, M, s, largo, 0.26, 90.0 * L.es); return b
    if ini > y0 + 0.02:                                        # lo de más allá, abierto de antes, con su montón al lado
        m = np.clip((ini - T.Y) / 0.10, 0, 1); N = T.Z * (1 - m) + np.minimum(T.Z, Zt) * m; V = T.litros(T.Z - N); T.Z = N; TI._menudo(T, T.Z0 - N, 0.004 + 0.006 * M["terrones"], 0.07, sem + 3); sale += V; k = max(2, int(np.ceil((ini - y0) / 0.35))); [echa(V * M["esponja"] / k, y0 + (ini - y0) * (i + 0.5) / k, sem + 400 + i) for i in range(k)]
    ps = cazadas(T, L.F, Zt, ini, y1, H["litros"] / M["esponja"], sem); N_ = len(ps); una = sum(H["fases"].values()); w = dict(W); caben = lambda s: max(1, int(round((s - 1.8) * W["ritmo"] / una))); w["ritmo"] = float(np.clip(caben(segundos) * una / max(1.0, segundos - 1.8), 0.8 * W["ritmo"], 1.45 * W["ritmo"])); W = w      # las que quepan enteras, un poco más deprisa o más despacio: nada de quedarse parada
    plan = FA.reparte(N_, W, H, segundos, W.get("elipsis"), W.get("empezado"), cortes); hecho, claves, trozos, partes, saltos, suceso, vistas = 0, [], [], [], [], [], 0
    def cazada(i): nonlocal sale; p = ps[i]; q = SimpleNamespace(Za=T.Z.copy(), va=ve()); p["sale"] = _rebana(T, p, L.F, Zt, M, sem + 100 + i); q.Zb, q.vb = T.Z.copy(), ve(); sale += p["sale"]; y = float(np.clip(0.5 * (p["y0"] + p["y1"]) + az.normal(0, 0.15), -3.05, -1.95)); q.alto = float(T.alto(L.mx, y)); q.b = echa(p["sale"] * M["esponja"], y, sem + 700 + i); q.Zc, q.vc = T.Z.copy(), ve(); return q
    def deuna(b, cuando):                                      # las que no se ven
        nonlocal hecho
        if b <= hecho: return
        va, Za = ve(), T.Z.copy(); s0 = sale; [cazada(i) for i in range(hecho, b)]; hecho = b; D = T.Z - Za; d = TI.trozos(T, {"sale": min(sale - s0, 400.0), "gordos": 1.9}, None, Za, Za + np.minimum(D, 0), Za, Za + np.maximum(D, 0), None, M, sem + 40 * b, 40 * b + 80, cuando); d and trozos.append(d)
        if cuando is not None: claves.append((f"Entre medias {len(saltos)}", ve() - va, cuando - 1e-3, cuando + 1e-3))
    deuna(plan[0][2], None); Z0, T.visto = ve(), T.Z.copy(); cortes_ = []
    for j, (s0, s1, i0) in enumerate(plan):
        f0, f1 = int(round(s0 * FPS)), min(n, int(round(s1 * FPS))); ult = j == len(plan) - 1
        if j: saltos.append(f0); deuna(i0, f0 + 0.5)
        A = agenda(ps[i0:], W, (f1 - f0) / FPS, sem + 5 * j, -0.6, ult); cortes_.append(i0)
        for m, a in enumerate(A): a["i"] = i0 + m; a["Q"] = cazada(i0 + m); a["blanco"], a["alto_monton"] = a["Q"].b, a["Q"].alto
        hecho = A[-1]["i"] + 1; Q = recorrido(A, G, L, f1 - f0, lambda x, y: float(T.alto(x, y, T.Z0)), ult); P, R = _marco(G, Q); U = SimpleNamespace(n=Q.n, P=P, R=R, H=H, T=Q.T); vistas += len(A); partes.append((f0, f1, SimpleNamespace(A=A, Q=Q, U=U)))
        for a in A:
            q = a["Q"]; a["v"] = np.array([0.15 * L.es, 0.0, 0.0]); de, x = f0 + 1 + a["tira"] * FPS, (a["suelta"] - a["tira"]) * FPS; d = TI.trozos(T, a["p"], a, q.Za, q.Zb, q.Za * 0 + q.Zb, q.Zc, U, M, sem + 100 + a["i"], tope); D = q.vb - q.va; w = np.clip((T.Y - a["p"]["y0"]) / (a["p"]["y1"] - a["p"]["y0"]) * 4, 0, 3.999)
            for b in range(4): p_ = np.clip(1 - np.abs(w - b), 0, 1) if b < 3 else np.clip(w - 2, 0, 1); claves.append((f"Hoyo {a['i'] + 1:02d} {b + 1}", D * p_, de + x * (b + 0.0) / 4.6, de + x * (b + 1.3) / 4.6))      # la zanja se abre por donde va pasando el cazo
            c0, c1 = (np.percentile(d["t3"], 10), np.percentile(d["t4"], 80)) if d else (a["cae"] * FPS, a["cae"] * FPS + 20); claves.append((f"Montón {a['i'] + 1:02d}", q.vc - q.vb, f0 + c0, f0 + c1)); d and trozos.append({**d, **{e: d[e] + f0 for e in ("t0", "t1", "t2", "t3", "t4")}}); fu = a["p"]["sale"] / 100
            suceso += [dict(s=round(f0 / FPS + s, 3), que=que, en=[round(float(v), 2) for v in en], fuerza=round(float(f), 2)) for s, que, en, f in ((a["toca"] - 0.3, "motor de excavadora", (0, 0), 0.6), (a["dentro"], "clava el cazo", (G.x, a["p"]["y0"]), 0.8), (a["dentro"] + 0.5, "arranca", (G.x, a["p"]["y1"]), 0.6 * fu + 0.4), (a["suelta"] + 0.4, "gira la máquina", (0, 0), 0.5), (a["lanza"], "vacía el cazo", q.b, fu), ((c0 - 1) / FPS, "cae", q.b, fu)) if s >= 0]
    suceso.sort(key=lambda c: c["s"]); a0 = cortes_[0]
    if len(plan) > 1 or hecho - a0 < N_: av.append(f"la {W['forma']} pide {N_} cazadas y en {segundos:.0f} s se ven {vistas}: " + (f"hay {len(plan) - 1} saltos de tiempo" if len(plan) > 1 else f"empieza con {a0} ya dadas"))
    sube = T.litros(np.clip(T.Z - T.Z0, 0, None)); return SimpleNamespace(W=W, M=M, H=H, G=G, L=L, F=L.F, T=T, Z0=Z0, claves=claves, trozos=trozos, partes=partes, saltos=saltos, n=n, sucesos=suceso, avisos=av, cuentas=dict(paladas=N_, se_ven=vistas, litros_pedidos=round(hay, 1), litros_sacados=round(sale, 1), litros_del_monton=round(sube, 1), esponja=round(sube / max(1e-6, sale), 3), hondo=round(float((T.Z0 - T.Z).max()), 3), alto_del_monton=round(float((T.Z - T.Z0).max()), 3)))


def zona(W): """El suelo que ocupa, en círculos (x, y, radio) y en su sistema."""; L = lugar(W); x0, x1, y0, y1 = L.caja; a = (x1 - x0) / 2; return [(0.0, 0.2, 2.0)] + [((x0 + x1) / 2, y, a) for y in np.arange(y1 - a, y0 + 0.3, -1.0)]


def dicho(D): return FA.dicho(D)


# ---- en Blender
def monta(D, col, nombre="Excavadora", sitio=(0, 0, 0), giro=0.0, suelo=None):
    """La máquina por partes, cada una con su Empty y su giro en cada fotograma; el terreno que se abre en `suelo`; y los terrones. Todo cuelga de «Obra · nombre»."""
    import bpy
    from comun import objeto
    from objetos import excavadora_por_partes
    j = lambda f: np.concatenate([f(S.Q) for *_, S in D.partes]); G, sa = D.G, D.saltos; ob = objeto(f"Obra · {nombre}", None, col); ob.empty_display_size = 1.0; ob.location = sitio; ob.rotation_euler.z = np.radians(giro); C = {}
    for q in ("base", "casa", "pluma", "balancin", "cazo", "gatos"): C[q] = bpy.data.collections.new(f"{nombre} · {q}")
    excavadora_por_partes(C); ps, J = j(lambda Q: Q.gira), {k: j(lambda Q, k=k: getattr(Q.J, k)) for k in ("pluma", "balancin", "cazo", "P2", "P3")}; n = D.n; cero = np.zeros(n); r = np.radians
    ro = lambda a, v: np.stack([v[..., 0] * np.cos(r(a)) - v[..., 1] * np.sin(r(a)), v[..., 0] * np.sin(r(a)) + v[..., 1] * np.cos(r(a))], -1); va = {"casa": (cero, np.zeros((n, 2))), **{k: (J[k], np.broadcast_to(p, (n, 2)) - ro(J[k], np.broadcast_to(p0, (n, 2)))) for k, p, p0 in (("pluma", G.pluma, G.pluma), ("balancin", J["P2"], G.balancin), ("cazo", J["P3"], G.cazo))}}      # cada parte: cuánto gira en el plano del brazo, y cuánto se corre
    def pon(nom, co, a, t):
        o = objeto(f"{nom} · {nombre}", None, col, ob); o.empty_display_size = 0.3; o.instance_type = "COLLECTION"; o.instance_collection = co; y, z = t[:, 0], t[:, 1]; s, c = np.sin(r(ps)), np.cos(r(ps)); FA._claves(o, f"obra · {o.name}", sa, location=np.stack([-s * y, c * y, z], 1), rotation_euler=np.stack([r(a), cero, r(ps)], 1)); return o
    b = objeto(f"Base · {nombre}", None, col, ob); b.instance_type = "COLLECTION"; b.instance_collection = C["base"]; partes = {k: pon(k.capitalize(), C[k], *va[k]) for k in ("casa", "pluma", "balancin", "cazo")}
    for i, (de, a_, p, q, _) in enumerate(G.gatos):            # los gatos: cada uno mira a donde va su otro extremo, y el vástago sale lo que haga falta
        p, q = np.array(p, float), np.array(q, float); A, B = (ro(va[k][0], np.broadcast_to(v, (n, 2))) + va[k][1] for k, v in ((de, p), (a_, q))); d0, d = q - p, B - A; g = np.degrees(np.unwrap(np.arctan2(d[:, 1], d[:, 0])) - np.arctan2(d0[1], d0[0])); g = (g + 180) % 360 - 180
        for que, ancla, t in (("Cilindro", p, A), ("Vástago", q, B)): co = bpy.data.collections.new(f"{nombre} · {que} {i}"); o = next(x for x in C["gatos"].objects if x.name.startswith(f"{que} {i}")); C["gatos"].objects.unlink(o); co.objects.link(o); pon(f"{que} {i}", co, g, t - ro(g, np.broadcast_to(ancla, (n, 2))))
    m = TI.material_tierra(f"Tierra abierta · {nombre}", D.M, TI.de_siempre(suelo.data.materials[0]) if suelo and suelo.data.materials else None, suelo); te = TI.monta(D.T, D.Z0, D.claves, col, ob, m, f"Hoyo · {nombre}", 1, sa); T = D.T
    if suelo: x = TI.BORDE; TI.esconde(suelo, ob, T.x[0] + x, T.x[-1] - x, T.y[0] + x, T.y[-1] - x); TI.siega(suelo, te)
    P, R = (np.concatenate([getattr(S.U, k) for *_, S in D.partes]) for k in "PR"); from movimiento import _cuat; lleva = objeto(f"Carga · {nombre}", None, col, ob); lleva.empty_display_size = 0.2; lleva.rotation_mode = "QUATERNION"; e = D.H["escala"]; lleva.scale = (e,) * 3; FA._claves(lleva, f"obra · {lleva.name}", sa, location=P, rotation_quaternion=_cuat(R)); to = TI.terrones(D.trozos, col, ob, lleva, TI.material_tierra("Terrones · " + D.W["material"], D.M), f"Terrones · {nombre}", 1, e, te); esc = bpy.context.scene
    esc["maquinas"] = json.dumps({**json.loads(esc.get("maquinas", "{}")), nombre: {"herramienta": lleva.name, "gesto": "cazo", "hoyo": te.name, "terrones": to.name if to else None, "cuentas": D.cuentas, "esponja": D.M["esponja"], "saltos": sa, "filo": [0, 0, 0.08], "paladas": [(k, round(float(a), 1)) for k, _, a, _ in D.claves if k.startswith("Hoyo") and a > 1]}}, ensure_ascii=False)      # para medidas.py
    return SimpleNamespace(obra=ob, partes=partes, hoyo=te, terrones=to)


def planos(D, quien, asp=9 / 16, sitio=(0, 0, 0), giro=0.0):
    """Los planos, si nadie los pide: la máquina entera con la zanja y el montón; el cazo de cerca mientras entra; y desde más arriba, lo que ha hecho."""
    s = [round(a / FPS, 3) for a, _, _ in D.partes]; L, G = D.L, D.G; a = np.radians(giro); M = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1.0]]); y0, y1 = max(L.y[0], -4.3), L.y[1]; mo = np.array([(L.mx + x * L.w, y, z) for y in (max(y0, -3.6), y1) for x, z in ((-1, 0), (0, 0.6 * L.w), (1, 0))]); zan = np.array([(G.x + x, y, 0) for x in (-0.4, 0.4) for y in (y0, y1)]); maq = np.array([(x, y, z) for x in (-0.75, 0.75) for y in (-0.9, 1.2) for z in (0, 2.15)])
    def ve(P, lado, altura, focal, empuje):
        H, c = FA._cuadro(np.array(P), lado, altura, focal, asp); return dict(a=[round(float(v), 3) for v in M @ (c + [0, 0, 0.05 * H]) + np.array(sitio)], alto=round(H, 2), altura=altura, lado=round((giro + lado + 180) % 360 - 180, 1), focal=focal, con=quien, empuje=empuje)
    r = []
    for j, t in enumerate(s):
        f0, _, S = D.partes[j]; pasa = np.concatenate([S.U.P[::6], np.stack([0 * S.Q.J.P2[::6, 0] + G.x, S.Q.J.P2[::6, 0], S.Q.J.P2[::6, 1] + 0.2], 1)])
        if j == len(s) - 1 and j: r.append(ve(np.concatenate([maq, zan, mo, pasa]), -30 * L.es, 30, 35, 0.008))
        elif j % 2: r.append(ve(np.concatenate([zan, S.U.P[(S.Q.T > S.A[0]["toca"]) & (S.Q.T < S.A[0]["suelta"])][::3] if len(S.A) else zan, [(G.x, y1 - 0.5, 1.2)]]), -52 * L.es, 30, 45, 0.02))
        else: r.append(ve(np.concatenate([maq, zan, mo, pasa]), -42 * L.es, 17, 35, 0.010))      # por el lado de la zanja: el montón queda detrás y no la tapa
    return [{"de": q, **p} for q, p in zip(s, r)]
