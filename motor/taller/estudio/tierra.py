"""La tierra que se saca y la que se amontona. El terreno es una malla de alturas: cada palada le quita una cuña donde entra la hoja y, un momento después, lo que
ha salido, algo más por ir suelto, cae en el montón y corre hasta quedarse con su pendiente. Nada aparece ni desaparece: los terrones que vuelan estaban en el hoyo
y se quedan en el montón.

La primera mitad son las cuentas, sin Blender: `Terreno`, `perfil`, `muerde`, `paladas`, `echa` y `asienta`. La segunda lo monta: la malla con una Shape Key por palada
(el hoyo) y otra por montón, y los terrones con Geometry Nodes. Cada fotograma sale solo de su número: el render se puede repartir y no hay simulación que guardar.

Metros, en el sistema de quien cava: él está en el origen y mira a -y; su izquierda es +x."""
import numpy as np

from movimiento import FPS

PASO = 0.0125            # lo que mide cada cuadro de la malla
BORDE = 0.08             # a esta distancia de su borde, el terreno de la obra toma el relevo del suelo de la escena
G = 9.81
FORMAS = 8               # terrones distintos: se repiten girados y de otro tamaño


def ruido(X, Y, escala, semilla, octavas=4):
    """Ruido suave, de media 0 y de más o menos -1 a 1, según el sitio: el mismo punto da siempre lo mismo."""
    az = np.random.default_rng(int(semilla)); T = az.normal(0, 1, (64, 64)); r = np.zeros(np.shape(X)); a, tot = 1.0, 0.0
    for o in range(octavas):
        f = 2.0 ** o / escala; u, v = X * f + 17.3 * o + 100, Y * f + 9.1 * o + 100; i, j = np.floor(u).astype(int), np.floor(v).astype(int); p, q = u - i, v - j; p, q = p * p * (3 - 2 * p), q * q * (3 - 2 * q); t = lambda b, c: T[(j + c) % 64, (i + b) % 64]
        r = r + a * ((t(0, 0) * (1 - p) + t(1, 0) * p) * (1 - q) + (t(0, 1) * (1 - p) + t(1, 1) * p) * q); tot += a; a *= 0.5
    return r / tot * 1.25


class Terreno:
    """Las alturas de un trozo de suelo, en cuadros de `paso` metros. `base(x, y)`: cómo estaba antes."""
    def __init__(s, x0, x1, y0, y1, base=None, paso=PASO):
        s.paso = paso; s.x = np.arange(x0, x1 + paso / 2, paso); s.y = np.arange(y0, y1 + paso / 2, paso); s.X, s.Y = np.meshgrid(s.x, s.y); s.Z0 = np.zeros(s.X.shape) if base is None else np.asarray(base(s.X, s.Y), float); s.Z = s.Z0.copy(); s.grano = np.zeros(s.X.shape); s.cede = 1 + 0.13 * ruido(s.X, s.Y, 0.20, 71, 5)      # `grano`: lo menudo, aparte de la altura. `cede`: la pendiente que aguanta no es la misma en todas partes, y así el montón no sale con caras

    def alto(s, x, y, Z=None):
        """La altura en ese punto (o en muchos)."""
        Z = s.Z if Z is None else Z; u = np.clip((np.asarray(x, float) - s.x[0]) / s.paso, 0, len(s.x) - 1.001); v = np.clip((np.asarray(y, float) - s.y[0]) / s.paso, 0, len(s.y) - 1.001); i, j = u.astype(int), v.astype(int); p, q = u - i, v - j
        return (Z[j, i] * (1 - p) + Z[j, i + 1] * p) * (1 - q) + (Z[j + 1, i] * (1 - p) + Z[j + 1, i + 1] * p) * q

    def litros(s, D): return float(D.sum()) * s.paso ** 2 * 1000


def asienta(Z, grados, paso, vueltas=60, firme=None, cede=1.0):
    """Lo que está más empinado de lo que aguanta corre hacia abajo, sin crear ni perder tierra. `firme`: lo que hay debajo y no se mueve. `cede`: por cuánto cambia esa pendiente en cada punto."""
    T0 = np.tan(np.radians(grados)) * paso * np.broadcast_to(cede, Z.shape); Z = Z.copy(); F = np.full(Z.shape, -1e9) if firme is None else firme
    pares = [((slice(None), slice(None, -1)), (slice(None), slice(1, None)), 1.0), ((slice(None, -1), slice(None)), (slice(1, None), slice(None)), 1.0), ((slice(None, -1), slice(None, -1)), (slice(1, None), slice(1, None)), 2 ** 0.5), ((slice(None, -1), slice(1, None)), (slice(1, None), slice(None, -1)), 2 ** 0.5)]
    for _ in range(vueltas):
        mas = 0.0
        for a, b, k in pares:
            t = T0[a]; d = Z[a] - Z[b]; f = np.clip(d - t * k, 0, None) - np.clip(-d - t * k, 0, None); f = np.where(f > 0, np.minimum(0.30 * f, 0.5 * np.maximum(0, Z[a] - F[a])), -np.minimum(-0.30 * f, 0.5 * np.maximum(0, Z[b] - F[b]))); Z[a] -= f; Z[b] += f; mas = max(mas, float(np.abs(f).max(initial=0)))
        if mas < 2e-5: break
    return Z


def dentro(F, X, Y):
    """Lo lejos que está cada punto del borde de la forma, en metros, por dentro (fuera, negativo). `F`: planta, largo, ancho, centro."""
    x, y = X - F["centro"][0], Y - F["centro"][1]; a, b = F["largo"] / 2, F["ancho"] / 2
    if F["planta"] == "elipse": r = np.hypot(x / a, y / b); return (1 - r) * r / np.maximum(1e-6, np.hypot(x / a ** 2, y / b ** 2)) * (r > 1e-3) + (r <= 1e-3) * min(a, b)
    c = min(0.06, a / 3, b / 3); qx, qy = np.abs(x) - a + c, np.abs(y) - b + c; return c - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)


def perfil(T, F, M, semilla):
    """A dónde tiene que llegar el hoyo: las paredes, con lo que aguanta esa tierra; el fondo, algo más hondo en el centro; y nada del todo recto."""
    d = dentro(F, T.X, T.Y) + 0.022 * ruido(T.X, T.Y, 0.16, semilla); m = min(F["largo"], F["ancho"]) / 2; h = np.minimum(np.clip(d, 0, None) * np.tan(np.radians(M["pared"])), F["hondo"] * (0.86 + 0.14 * np.clip(d / m, 0, 1))); return T.Z0 - np.clip(h + 0.012 * ruido(T.X, T.Y, 0.07, semilla + 1) * (h > 0.02), 0, None)


def punta(q, ancho):
    """Lo que se queda corta la hoja de una pala de punta a `q` metros de su centro."""
    return 0.30 * np.clip((np.abs(q) / (ancho * 0.535)) ** 1.82 / 2.6 - 0.02, 0, 0.6)


def muerde(X, Y, E, az, th, d, ancho, rompe=50.0):
    """El corte de una palada: la hoja entra por `E` (x, y, z), mirando a `az` grados (0, al frente; positivo, a su izquierda), con el mango `th` grados vencido hacia él, y se hunde `d` metros.
    Delante de la hoja la tierra se rompe a `rompe` grados. Devuelve la altura del corte (inf donde no llega)."""
    a, t = np.radians(az), np.radians(th); h = (np.sin(a), -np.cos(a)); s = (X - E[0]) * h[0] + (Y - E[1]) * h[1]; q = (X - E[0]) * -h[1] + (Y - E[1]) * h[0]; D = np.clip(d - punta(q, ancho), 0, None); sp, zp = D * np.sin(t), D * np.cos(t)
    baja = np.where(s <= sp, s / max(1e-3, np.tan(t)), zp - (s - sp) * np.tan(np.radians(rompe))); return np.where((np.abs(q) < ancho / 2) & (s > 0) & (baja > 0), E[2] - baja, np.inf)


def paladas(T, F, Zt, M, H, fuerza=1.0, semilla=3, tope=400, pie=None, gira=None):
    """Por dónde entra cada palada hasta llegar a la medida: la que más saca en cada momento, sin pasarse del perfil ni meter el mango por la pared. De arriba abajo, y las del
    centro antes que las de los bordes. Devuelve [{E, az, th, d, litros}…] y deja `T.Z` como estaba. `pie(E, th)`: 1 si la pisadera queda a mano del pie; `gira(x)`: los grados
    que tiene que volverse el mango en ese sitio para pasar por fuera del cuerpo."""
    az = np.random.default_rng(int(semilla) + 55); c = 0.025; an = H["ancho"]; cx, cy = F["centro"]; L, A = F["largo"] / 2 + 0.03, F["ancho"] / 2 + 0.03; gx, gy = np.arange(cx - L, cx + L + c / 2, c), np.arange(cy - A - 0.02, cy + A + 0.02 + c / 2, c); X, Y = np.meshgrid(gx, gy); Z = T.alto(X, Y, T.Z).astype(np.float32); Zf = T.alto(X, Y, Zt).astype(np.float32); hay = float(np.clip(Z - Zf, 0, None).sum()); r = []; tope_l = H["litros"] / M["esponja"] * (0.85 + 0.15 * fuerza)
    ex = np.linspace(cx - L + an * 0.40, cx + L - an * 0.40, max(1, int(np.ceil((2 * L - an * 0.8) / 0.06)))) if 2 * L > an * 0.9 else np.array([cx]); ey = np.arange(cy - A + 0.02, cy + A, 0.05); th = np.array([11.0, 19.0]); ds = H["clava"] * (1.08 - 0.30 * M["dureza"]) * np.array([0.55, 0.78, 1.0]); az0 = np.array([-14.0, 0.0, 14.0])
    C = np.array(np.meshgrid(ex, ey, th, ds, az0, indexing="ij"), np.float32).reshape(5, -1).T; C[:, 4] += 0 if gira is None else 5 + gira(C[:, 0]); cerca = cy + A - 0.01; antes = None
    P = np.stack([X.ravel(), Y.ravel()], 1).astype(np.float32); a = np.radians(C[:, 4]); hx, hy = np.sin(a), -np.cos(a); t = np.radians(C[:, 2]); s = (P[None, :, 0] - C[:, None, 0]) * hx[:, None] + (P[None, :, 1] - C[:, None, 1]) * hy[:, None]; q = (P[None, :, 0] - C[:, None, 0]) * -hy[:, None] + (P[None, :, 1] - C[:, None, 1]) * hx[:, None]
    D = np.clip(C[:, None, 3] - punta(q, an), 0, None); sp, zp = D * np.sin(t)[:, None], D * np.cos(t)[:, None]; baja = np.where(s <= sp, s / np.tan(t)[:, None], zp - (s - sp) * np.tan(np.radians(50))); baja = np.where((np.abs(q) < an / 2) & (s > 0), np.clip(baja, 0, None), 0.0).astype(np.float32); toca = baja > 0; i0 = np.abs(gx[None] - C[:, None, 0]).argmin(1); j0 = np.abs(gy[None] - C[:, None, 1]).argmin(1)
    for _ in range(tope):
        ze = Z[j0, i0]; corte = np.maximum(ze[:, None] - baja, Zf.ravel()[None]); q = np.where(toca, np.clip(Z.ravel()[None] - corte, 0, None), 0); V = q.sum(1) * c * c * 1000
        pasa = np.where(toca, np.clip(Zf.ravel()[None] - (ze[:, None] - baja), 0, None), 0).max(1); hondo = T.alto(C[:, 0], C[:, 1], T.Z0) - ze; roza = C[:, 1] + np.clip(hondo, 0, None) * np.tan(t) > cerca      # que no corte de más, y que el mango quepa por la boca del hoyo
        nota = np.minimum(V, tope_l) - 1.4 * np.clip(V - tope_l, 0, None) - 34 * np.clip(pasa - 0.015, 0, None) - 5.0 * roza - 5.5 * hondo - 0.9 * np.hypot((C[:, 0] - cx) / L, (C[:, 1] - cy) / A) + az.normal(0, 0.14, len(C)) + (0 if antes is None else 0.5 * np.clip(np.hypot(C[:, 0] - antes[0], C[:, 1] - antes[1]) / 0.2, 0, 1))
        if pie is not None: nota = nota + 0.6 * pie(C[:, 0], C[:, 1], ze, C[:, 2])
        nota = np.where(V < 0.30 * tope_l, -99, nota); k = int(np.argmax(nota))      # menos de un tercio de lo que cabe no es una palada: eso se repasa con las últimas
        if nota[k] <= -90: break
        Z = np.where(toca[k].reshape(Z.shape), np.minimum(Z, corte[k].reshape(Z.shape)), Z); Z = asienta(Z, M["pared"], c, 4, firme=Zf); antes = C[k]; r.append(dict(E=(float(C[k, 0]), float(C[k, 1]), float(ze[k])), az=float(C[k, 4]), th=float(C[k, 2]), d=float(C[k, 3]), litros=float(V[k])))
        if np.clip(Z - Zf, 0, None).sum() < 0.06 * hay: break
    for p in r[-max(2, len(r) // 5):]: p["repasa"] = True      # las últimas, además, limpian las paredes y el fondo
    return r


def saca(T, p, Zt, M, H, semilla):
    """Quita esa palada del terreno. Devuelve cuánto ha bajado cada punto; `p["sale"]`, los litros que se van en la hoja, y `p["queda"]`, los que se desmenuzan y caen al fondo."""
    Z = T.Z; E = p["E"]; E = (E[0], E[1], float(T.alto(E[0], E[1]))); co = muerde(T.X, T.Y, E, p["az"], p["th"], p["d"], H["ancho"]); co = co + (0.006 + 0.008 * M["terrones"]) * ruido(T.X, T.Y, 0.045, semilla) * np.isfinite(co); N = np.where(np.isfinite(co), np.minimum(Z, np.maximum(co, Zt)), Z)
    if p.get("repasa"): N = N - np.clip(N - Zt, 0, 0.09) * np.exp(-0.5 * (np.hypot(T.X - E[0], T.Y - E[1]) / 0.15) ** 2) * 0.62
    fuera = Z - N; V = T.litros(fuera)
    mig = 0.05 + 0.05 * (1 - M["terrones"]); w = np.where(fuera > 0.02, fuera, 0) * (0.6 + 0.4 * ruido(T.X, T.Y, 0.05, semilla + 5)).clip(0.05); N = N + (w / max(1e-9, w.sum()) * mig * V * M["esponja"] / 1000 / T.paso ** 2 if w.any() else 0); N = np.minimum(N, Z)
    j, i = np.nonzero(fuera > 1e-4)
    if len(i): m = int(0.12 / T.paso); a = (slice(max(0, j.min() - m), j.max() + m), slice(max(0, i.min() - m), i.max() + m)); N[a] = asienta(N[a], M["pared"], T.paso, 14)
    p["E"], p["fuera"] = E, fuera; p["sale"] = T.litros(Z - N); T.Z = N; _menudo(T, Z - N, (0.0015 + 0.004 * M["terrones"]), 0.04, semilla + 7); return Z - N


def _menudo(T, capa, cuanto, escala, semilla):
    """El grano de la tierra recién movida, donde se ha movido: no pesa en las cuentas ni se alisa cuando corre lo de encima."""
    w = np.clip(np.abs(capa) / 0.014, 0, 1); T.grano = T.grano * (1 - w) + w * cuanto * ruido(T.X, T.Y, escala, semilla, 3)


def echa(T, centro, litros, M, semilla, largo=0.15, ancho=0.11, hacia=0.0):
    """Esos litros, ya sueltos, caen alrededor de `centro` y corren hasta quedarse. Devuelve cuánto ha subido cada punto."""
    a = np.radians(hacia); u = (T.X - centro[0]) * np.sin(a) - (T.Y - centro[1]) * np.cos(a); v = (T.X - centro[0]) * np.cos(a) + (T.Y - centro[1]) * np.sin(a); w = np.exp(-0.5 * ((u / largo) ** 2 + (v / ancho) ** 2)) * (1 + 0.55 * ruido(T.X, T.Y, 0.06, semilla)).clip(0.1); w[np.hypot(u / largo, v / ancho) > 3] = 0; Z = T.Z; N = Z + w / w.sum() * litros / 1000 / T.paso ** 2
    j, i = np.nonzero(w); m = int(0.30 / T.paso); s = (slice(max(0, j.min() - m), j.max() + m), slice(max(0, i.min() - m), i.max() + m))
    cima = 1 - 0.60 * np.exp(-((T.X[s] - centro[0]) ** 2 + (T.Y[s] - centro[1]) ** 2) / 0.15 ** 2)      # donde da el golpe se aplasta: la cima queda roma, y no en punta
    N[s] = asienta(N[s], M["pendiente"], T.paso, 90, firme=T.Z0[s], cede=T.cede[s] * cima); T.Z = N; _menudo(T, N - Z, 0.004 + 0.008 * M["terrones"], 0.05, semilla + 9); return N - Z


# ---- los terrones: de dónde sale cada uno, dónde va en la hoja, cómo vuela y dónde se queda
def _tamanos(litros, M, az, tope=420):
    """Los radios de los trozos en que se rompe esa tierra: unos pocos grandes y muchos pequeños, hasta llenar esos litros."""
    r0, r1 = 0.0045, 0.013 + 0.027 * M["terrones"]; r, v = [], 0.0
    while v < litros / 1000 and len(r) < tope: x = r0 + (r1 - r0) * az.random() ** (3.4 - 1.5 * M["terrones"]); r.append(x); v += 0.62 * 4 / 3 * np.pi * x ** 3 / 0.62
    return np.array(r)


def _hoja(x, z):
    """Lo que se levanta la cara de la hoja en ese punto (x, a lo ancho; z, desde la punta): la forma que tiene en objetos.py."""
    t = np.clip(z / 0.30, 0, 1); return 0.030 * (x / 0.115) ** 2 * (0.4 + t) - 0.030 * np.sin(np.pi * t * 0.9)


def _apila(x, z, r, orden, az):
    """Los trozos, uno encima de otro sobre la hoja, como caen: a qué altura queda cada uno. La hoja es cóncava, y el que cae en lo alto rueda hasta donde el montón ya lo sujeta: la tierra no hace torres."""
    c = 0.008; gx, gz = np.arange(-0.14, 0.14 + c, c), np.arange(-0.02, 0.34 + c, c); Xg, Zg = np.meshgrid(gx, gz); H = _hoja(Xg, Zg); h = np.zeros(len(r))
    for i in orden:
        gordo = max(c, 0.8 * r[i])
        def cae(a, b): a, b = float(np.clip(a, -0.095, 0.095)), float(np.clip(b, 0.025, 0.285)); m = (Xg - a) ** 2 + (Zg - b) ** 2 < gordo ** 2; return float(H[m].max()) if m.any() else 0.0, a, b, m
        ya = cae(x[i], z[i]); lejos = lambda q: q[0] + 0.45 * np.hypot(q[1] - ya[1], q[2] - ya[2])
        for _ in range(8):
            w = az.uniform(0, 2 * np.pi); q = min((cae(ya[1] + p * np.cos(w + e), ya[2] + p * np.sin(w + e)) for p in (1.2 * gordo, 2.6 * gordo + 0.01, 4 * gordo + 0.03) for e in np.arange(6) * np.pi / 3), key=lejos)
            if lejos(q) > ya[0] - 1e-3: break
            ya = q
        y, x[i], z[i], m = ya; h[i] = y + 0.72 * r[i]; H[m] = np.maximum(H[m], y + 1.25 * r[i])
    return h


def trozos(T, p, q, Za, Zb, Ma, Mb, U, M, semilla, tope=420, cuando=None):
    """Los de una palada. `Za`, `Zb`: el terreno antes y después de sacarla; `Ma`, `Mb`: antes y después de echarla. Sin `U` son paladas que no se ven: están en el montón desde el principio o, si se dice `cuando`, desde
    ese fotograma, que es un corte (antes, bajo tierra). Los tiempos, en fotogramas."""
    az = np.random.default_rng(int(semilla) + 77); r = _tamanos(p["sale"] * M["esponja"] * 0.86, M, az, tope); n = len(r); f = np.clip(Za - Zb, 0, None).ravel(); D = np.clip(Mb - Ma, 0, None).ravel()
    if not n or f.sum() < 1e-9 or D.sum() < 1e-9: return None
    k = az.choice(len(D), n, p=D / D.sum()); nu = az.random(n) ** (0.55 if U is not None else 0.12); R = np.stack([T.X.ravel()[k] + az.uniform(-1, 1, n) * T.paso / 2, T.Y.ravel()[k] + az.uniform(-1, 1, n) * T.paso / 2, Ma.ravel()[k] + nu * D[k]], 1); R[:, 2] += np.where(nu > 0.6, 0.30, -0.35) * r
    giro = az.normal(0, 1, (n, 4)); giro /= np.linalg.norm(giro, axis=1)[:, None]; d = dict(n=n, r=r, fin=R, giro=giro, cual=az.integers(0, FORMAS, n), aplasta=az.uniform(0.62, 1.0, n))
    if U is None and cuando is None: return d
    k = az.choice(len(f), n, p=f / f.sum()); P0 = np.stack([T.X.ravel()[k] + az.uniform(-1, 1, n) * T.paso / 2, T.Y.ravel()[k] + az.uniform(-1, 1, n) * T.paso / 2, np.zeros(n)], 1); P0[:, 2] = np.minimum(Zb.ravel()[k] + az.random(n) * f[k], Za.ravel()[k] - r * 1.15 - 0.004)
    if U is None: ya = np.full(n, float(cuando)); d.update(p0=P0, q0=R, q1=R, sale=R, toca=R, t0=ya, t1=ya, t2=ya, t3=ya, t4=ya, eje=np.tile([0, 0, 1.0], (n, 1)), vel=np.zeros(n), Rs=np.tile(np.eye(3), (n, 1, 1)), R0=np.eye(3)); return d
    F = lambda s: s * FPS + 1; i0 = int(np.clip(round(q["tira"] * FPS), 0, U.n - 1)); q0 = (P0 - U.P[i0]) @ U.R[i0]; e = U.H["escala"]; x1, z1 = np.clip(q0[:, 0] / e, -0.10, 0.10) * 0.94, 0.03 + 0.25 * np.clip(q0[:, 2] / max(0.05, p["d"]), 0, 1) ** 0.8 + az.normal(0, 0.012, n); h = _apila(x1, z1, r / e, np.argsort(-q0[:, 1]), az); q1 = np.stack([x1, -h, z1], 1) * e      # los que arranca a los lados de la hoja van a ella mientras hace palanca, no de golpe
    t0 = np.full(n, F(q["tira"])); t1 = t0 + (q["suelta"] - q["tira"]) * FPS * az.uniform(0.7, 1.15, n); t2 = F(q["lanza"]) + FPS * (0.085 * np.clip(z1 / 0.29, 0, 1) + 0.03 * az.random(n) - 0.015); cae = az.random(n) < 0.05 * (1.4 - M["terrones"]) * np.clip(0.02 / r, 0.3, 2.0); t2 = np.where(cae, F(q["suelta"]) + FPS * (q["lanza"] - q["suelta"]) * az.uniform(0.15, 0.85, n), t2)
    j = t2 - 1; ip = lambda A: np.stack([np.interp(j, np.arange(U.n), A[:, e]) for e in range(3)], 1); ja = np.clip(np.round(j).astype(int), 0, U.n - 1); Rj = U.R[ja]; PR = ip(U.P) + np.einsum("nij,nj->ni", Rj, q1)
    # la primera vez que toca el suelo: en el montón, un poco más arriba de donde se queda; los que se caen por el camino, justo debajo
    va = _une3(q["v"]); u = az.random(n); L = R - np.stack([va[0] * 0.10 * u, va[1] * 0.10 * u, 0 * u], 1) + np.stack([az.normal(0, 0.03, n), az.normal(0, 0.03, n), 0 * u], 1); L[cae] = PR[cae] + np.stack([az.normal(0, 0.04, cae.sum()), az.normal(0, 0.04, cae.sum()), np.zeros(cae.sum())], 1); R = np.where(cae[:, None], L, R); L[:, 2] = T.alto(L[:, 0], L[:, 1], Mb) + 0.35 * r; R[cae, 2] = L[cae, 2]
    vz = np.where(cae, 0.0, q["v"][2] + az.normal(0, 0.16, n)); alto = np.maximum(0.02, PR[:, 2] - L[:, 2]); tv = (vz + np.sqrt(vz ** 2 + 2 * G * alto)) / G; t3 = t2 + tv * FPS; rueda = np.linalg.norm(R - L, axis=1); t4 = t3 + FPS * np.clip(rueda / 0.35, 0.06, 0.75) * az.uniform(0.8, 1.4, n); eje = az.normal(0, 1, (n, 3)); eje /= np.linalg.norm(eje, axis=1)[:, None]
    pega = (az.random(n) < 0.16 * M["pega"]) & ~cae & (r < 0.012 + 0.010 * M["pega"]); q1[pega, 1] = -(_hoja(x1[pega], z1[pega]) * e + 0.45 * r[pega]); t2, t3, t4 = (np.where(pega, 1e6 + k, x) for k, x in enumerate((t2, t3, t4)))
    d.update(p0=P0, q0=q0, q1=q1, t0=t0, t1=t1, t2=t2, t3=t3, t4=t4, sale=PR, toca=L, fin=R, eje=eje, vel=az.uniform(1.5, 6.5, n) * np.clip(0.016 / r, 0.5, 1.6), Rs=Rj, R0=U.R[i0]); return d


def _une3(v): return np.asarray(v, float) / max(1e-9, float(np.linalg.norm(v)))


# ---- en Blender
def material_tierra(nombre, M, base=None, suelo=None):
    """El suelo de antes donde nadie ha cavado y, donde se ha movido la tierra, la de dentro: más oscura y húmeda, con la primera capa distinta y grano de verdad. Lo decide lo que ha bajado o subido cada
    punto (`z0`: su altura de antes), así que cambia solo, a la vez que la malla. Sin `base`, es el de los terrones. `suelo`: el objeto que lo lleva, para que el dibujo no se corte en la junta."""
    import bpy
    from comun import coloca, lineal, nodos
    m = base.copy() if base else bpy.data.materials.new(nombre); m.name = nombre; m.use_nodes = True; t = m.node_tree; n = nodos(t); L = t.links.new; mat = lambda op, x, y=0.0: n("ShaderNodeMath", operation=op, _ent={0: x, 1: y}).outputs[0]; ram = lambda v, x, y: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": v, "From Min": x, "From Max": y}).outputs[0]; mez = lambda f, x, y: n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": f, 6: x, 7: y}).outputs[2]
    for x in [x for x in t.nodes if x.type == "TEX_COORD"] if suelo else (): x.object = suelo
    if base: co = n("ShaderNodeNewGeometry").outputs["Position"]
    else: co = n("ShaderNodeVectorMath", operation="ADD", _ent={0: n("ShaderNodeTexCoord").outputs["Object"], 1: n("ShaderNodeVectorMath", operation="SCALE", _ent={0: (7.0, 5.0, 3.0), "Scale": n("ShaderNodeObjectInfo").outputs["Random"]}).outputs[0]}).outputs[0]
    e = 1.0 if base else 0.06; r = lambda s, d=5.0: n("ShaderNodeTexNoise", _ent={"Vector": co, "Scale": s * e, "Detail": d, "Roughness": 0.62}).outputs[0]; r1, r2, r3 = r(7.0), r(34.0, 6.0), r(150.0, 3.0); a, b = (np.array(lineal(c)) for c in M["colores"]); osc = lambda c, k: tuple(c[:3] * k) + (1.0,); c = mez(ram(r2, 0.34, 0.66), osc(a, 0.72), osc(a, 1.28)); c = mez(mat("MULTIPLY", ram(r3, 0.52, 0.74), 0.35), c, osc(b, 1.55)); P = n("ShaderNodeBsdfPrincipled")
    if base:
        z0 = n("ShaderNodeAttribute", attribute_name="z0").outputs["Fac"]; z = n("ShaderNodeSeparateXYZ", _ent={"Vector": n("ShaderNodeTexCoord").outputs["Object"]}).outputs["Z"]; baja = mat("SUBTRACT", z0, z); on = mat("ADD", baja, mat("MULTIPLY", mat("SUBTRACT", r1, 0.5), 0.05)); c = mez(ram(on, 0.18, 0.42), c, mez(ram(r2, 0.3, 0.7), osc(b, 0.75), osc(b, 1.2))); capa = mat("MULTIPLY", ram(on, 0.075, 0.03), ram(baja, 0.004, 0.012)); c = mez(mat("MULTIPLY", capa, 0.6), c, osc(a, 0.42))      # arriba del todo, la capa negra de raíces y hojas
    L(c, P.inputs["Base Color"]); hu = M["humedad"]; L(n("ShaderNodeMapRange", _ent={"Value": r2, "To Min": 0.98 - 0.30 * hu, "To Max": 0.94 - 0.42 * hu}).outputs[0], P.inputs["Roughness"]); P.inputs["Specular IOR Level"].default_value = 0.10 + 0.28 * hu; al = mat("ADD", mat("MULTIPLY", r2, 0.6), mat("MULTIPLY", r3, 0.4)); L(n("ShaderNodeBump", _ent={"Strength": 0.75, "Distance": 0.012 if base else 0.004, "Height": al}).outputs[0], P.inputs["Normal"])
    sal = next(x for x in t.nodes if x.type == "OUTPUT_MATERIAL")
    if not base: L(P.outputs[0], sal.inputs[0]); coloca(t); return m
    viejo = next(x for x in t.nodes if x.type == "BSDF_PRINCIPLED" and x != P); f = ram(mat("ADD", mat("ABSOLUTE", baja), mat("MULTIPLY", mat("SUBTRACT", r2, 0.5), 0.006)), 0.003, 0.011); L(n("ShaderNodeMixShader", _ent={0: f, 1: viejo.outputs[0], 2: P.outputs[0]}).outputs[0], sal.inputs[0]); coloca(t); return m


def monta(T, Z0, claves, col, padre, mat, nombre, espejo=1, saltos=()):
    """El terreno en Blender: la malla como está al empezar el plano y una Shape Key por cada cosa que le pasa. Va medio milímetro por encima del suelo de la escena, y su borde se mete por debajo: ni rendija ni dos superficies a la misma altura; con más, al atardecer se veía el escalón. `claves`: (nombre, cuánto cambia cada punto, primer fotograma, último)."""
    import bpy
    from comun import malla
    from movimiento import canal, curva
    h, w = Z0.shape; bo = np.minimum(np.minimum(np.arange(w)[None], np.arange(w)[None, ::-1]), np.minimum(np.arange(h)[:, None], np.arange(h)[::-1, None])) * T.paso; bo = np.interp(bo, [0, BORDE], [-0.0005, 0.0005]); Z0 = Z0 + bo; I = np.arange(h * w).reshape(h, w); c = [I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]]; c = c if espejo > 0 else c[::-1]; Q = np.stack([x.ravel() for x in c], 1); V = np.stack([espejo * T.X, T.Y, Z0], -1).reshape(-1, 3); o = malla(nombre, V, [tuple(int(x) for x in q) for q in Q], col, padre, [mat]); at = o.data.attributes.new("z0", "FLOAT", "POINT"); at.data.foreach_set("value", (T.Z0 + bo).astype(np.float32).ravel())
    if not claves: return o
    o.shape_key_add(name="Como estaba", from_mix=False); K = o.data.shape_keys; ac = bpy.data.actions.new(f"{nombre} · se mueve"); ra, bolsa = canal(ac, K); total = bpy.context.scene.frame_end; f = np.arange(1, total + 1)
    for n, D, a, b in claves: k = o.shape_key_add(name=n, from_mix=False); q = V.copy(); q[:, 2] += D.ravel(); k.data.foreach_set("co", q.astype(np.float32).ravel()); x = np.clip((f - a) / max(1e-6, b - a), 0, 1); curva(bolsa, f'key_blocks["{n}"].value', 0, x * x * (3 - 2 * x), None, 1, saltos)
    ad = K.animation_data_create(); ad.action = ac; ad.action_slot = ra; return o


def de_siempre(m):
    """El material de un suelo, tal como era antes de que se cavara en él."""
    import bpy
    return bpy.data.materials.get(m.get("obra_de", "")) or m


def esconde(suelo, obra, x0, x1, y0, y1):
    """El suelo de la escena se vuelve transparente en el rectángulo que ocupa el terreno de la obra (`obra`: el Empty del que cuelga). Con el material y no con la malla, vale para cualquier suelo, tenga los
    cuadros del tamaño que tenga; y no se borra nada: sin el nodo «Obra» está como antes."""
    import bpy
    from comun import coloca, nodos
    for r in suelo.material_slots:
        if not r.material or not r.material.use_nodes: continue
        m = r.material
        if not m.get("obra_de"): de = m; de.use_fake_user = True; m = de.copy(); m.name = f"{de.name} · con obra"; m["obra_de"] = de.name; r.material = m
        t = m.node_tree; n = nodos(t); sal = next(x for x in t.nodes if x.type == "OUTPUT_MATERIAL"); antes = sal.inputs[0].links[0].from_socket; co = n("ShaderNodeTexCoord"); co.object = obra; e = n("ShaderNodeSeparateXYZ", _ent={"Vector": co.outputs["Object"]}).outputs; en = lambda v, a, b: n("ShaderNodeMath", operation="COMPARE", _ent={0: v, 1: (a + b) / 2, 2: abs(b - a) / 2}).outputs[0]; mu = lambda a, b: n("ShaderNodeMath", operation="MULTIPLY", _ent={0: a, 1: b}).outputs[0]
        f = mu(mu(en(e["X"], x0, x1), en(e["Y"], y0, y1)), en(e["Z"], -1.5, 1.5)); x = n("ShaderNodeMixShader", _ent={0: f, 1: antes, 2: n("ShaderNodeBsdfTransparent").outputs[0]}); x.label = x.name = "Obra"; t.links.new(x.outputs[0], sal.inputs[0]); coloca(t)


def siega(suelo, hoyo):
    """La hierba (o lo que haya repartido por ese suelo) desaparece donde la tierra se ha movido, y no antes: cada mata mira, en cada fotograma, si el terreno sigue como estaba debajo de ella."""
    from comun import coloca, nodos
    for d in [m for m in suelo.modifiers if m.type == "NODES" and m.node_group]:
        t = d.node_group; n = nodos(t); L = t.links.new
        for r in [x for x in t.nodes if x.type == "DISTRIBUTE_POINTS_ON_FACES"]:
            van = [l.to_socket for l in r.outputs["Points"].links]; de = n("GeometryNodeObjectInfo", transform_space="RELATIVE", _ent={"Object": hoyo}).outputs["Transform"]; p = n("FunctionNodeTransformPoint", _ent={"Vector": n("GeometryNodeInputPosition").outputs[0], "Transform": n("FunctionNodeInvertMatrix", _ent={"Matrix": de}).outputs[0]}).outputs[0]; z = n("ShaderNodeSeparateXYZ", _ent={"Vector": n("GeometryNodeInputPosition").outputs[0]}).outputs["Z"]
            ha = n("ShaderNodeMath", operation="ABSOLUTE", _ent={0: n("ShaderNodeMath", operation="SUBTRACT", _ent={0: n("GeometryNodeInputNamedAttribute", data_type="FLOAT", _ent={"Name": "z0"}).outputs[0], 1: z}).outputs[0]}).outputs[0]; y = n("GeometryNodeRaycast", data_type="FLOAT", _ent={"Target Geometry": n("GeometryNodeObjectInfo", transform_space="ORIGINAL", _ent={"Object": hoyo}).outputs["Geometry"], "Attribute": ha, "Source Position": n("ShaderNodeVectorMath", operation="ADD", _ent={0: p, 1: (0, 0, 3.0)}).outputs[0], "Ray Direction": (0, 0, -1.0), "Ray Length": 8.0})
            si = n("FunctionNodeBooleanMath", operation="AND", _ent={0: y.outputs["Is Hit"], 1: n("FunctionNodeCompare", data_type="FLOAT", operation="GREATER_THAN", _ent={0: y.outputs["Attribute"], 1: 0.012}).outputs[0]}).outputs[0]; q = n("GeometryNodeDeleteGeometry", domain="POINT", _ent={"Geometry": r.outputs["Points"], "Selection": si}); [L(q.outputs[0], s) for s in van]
        coloca(t)


def altura_de(suelo, matriz):
    """La altura de ese objeto (el suelo de la escena) debajo de cada punto, vista desde quien trabaja: `matriz`, su sitio y su giro. Devuelve f(X, Y)."""
    from mathutils import Vector
    de, a = np.array(suelo.matrix_world.inverted() @ matriz), np.array(matriz.inverted() @ suelo.matrix_world); abajo = Vector(de[:3, :3] @ [0, 0, -1.0]).normalized()
    def f(X, Y):
        X, Y = np.broadcast_arrays(np.asarray(X, float), np.asarray(Y, float)); p = np.stack([X.ravel(), Y.ravel(), np.full(X.size, 5.0)], 1) @ de[:3, :3].T + de[:3, 3]; r = np.zeros(X.size)
        for i, q in enumerate(p):
            si, donde, *_ = suelo.ray_cast(Vector(q), abajo)
            if si: r[i] = a[2, :3] @ np.array(donde) + a[2, 3]
        return r.reshape(X.shape)
    return f


def _cuat(R):
    from movimiento import _cuat as c
    return np.array([c(x[None])[0] for x in R])


def _por(a, b):
    """El producto de cuaterniones (w, x, y, z), uno a uno."""
    w, x, y, z = np.moveaxis(a, -1, 0); W, X, Y, Z_ = np.moveaxis(b, -1, 0); return np.stack([w * W - x * X - y * Y - z * Z_, w * X + x * W + y * Z_ - z * Y, w * Y - x * Z_ + y * W + z * X, w * Z_ + x * Y - y * X + z * W], -1)


def terrones(lista, col, padre, herramienta, mat, nombre, espejo=1, escala=1.0):
    """Todos los trozos de tierra en un solo objeto: un punto cada uno, con lo que le pasa escrito en él, y Geometry Nodes los coloca en cada fotograma. En el suelo, en la hoja (va con ella), por el aire y rodando. `escala`: la de la herramienta."""
    import bpy
    from comun import coloca, coords, malla, nodos, objeto
    from formas import bulto
    lista = [d for d in lista if d]; N = sum(d["n"] for d in lista)
    if not N: return None
    az = np.random.default_rng(12); va = bpy.data.collections.get("Formas de " + mat.name)
    if not va:
        va = bpy.data.collections.new("Formas de " + mat.name)
        for i in range(FORMAS):                                # una bola rota por unas pocas caras y con migas por todas partes
            b = bulto(f"Terrón {i}", va, 1.0, (0, 0, 0), mat, az, 0.20, (1, az.uniform(0.75, 1.0), az.uniform(0.6, 0.9)), 4, az.uniform(0.35, 0.75)); p = coords(b.data.vertices); s = lambda e, k: ruido(p[:, 0] + 1.7 * p[:, 2], p[:, 1] - 0.9 * p[:, 2], e, 40 * i + k, 3); b.data.vertices.foreach_set("co", (p * (1 + 0.13 * s(0.55, 1) + 0.09 * s(0.2, 2))[:, None]).astype(np.float32).ravel()); b.data.update()
    S = np.array([espejo, 1, 1.0]); gir = lambda q: q * np.array([1, 1, espejo, espejo]) if espejo < 0 else q; nunca = 1e6; J = lambda f: np.concatenate([np.asarray(f(d), float).reshape(d["n"], -1) for d in lista]); vuela = lambda d: "t0" in d; ini = J(lambda d: d["p0"] if vuela(d) else d["fin"]) * S
    A = {"t0": J(lambda d: d["t0"] if vuela(d) else np.full(d["n"], nunca)), "t1": J(lambda d: d["t1"] if vuela(d) else np.full(d["n"], nunca + 1)), "t2": J(lambda d: d["t2"] if vuela(d) else np.full(d["n"], nunca + 2)), "t3": J(lambda d: d["t3"] if vuela(d) else np.full(d["n"], nunca + 3)), "t4": J(lambda d: d["t4"] if vuela(d) else np.full(d["n"], nunca + 4)), "talla": J(lambda d: d["r"]), "cual": J(lambda d: d["cual"]), "gira": J(lambda d: d["vel"] if vuela(d) else np.zeros(d["n"])) * espejo}
    Vv = {"en_hoja": J(lambda d: d["q0"] if vuela(d) else d["fin"]) * S / escala, "en_pila": J(lambda d: d["q1"] if vuela(d) else d["fin"]) * S / escala, "suelta": J(lambda d: d["sale"] if vuela(d) else d["fin"]) * S, "toca": J(lambda d: d["toca"] if vuela(d) else d["fin"]) * S, "queda": J(lambda d: d["fin"]) * S, "eje": J(lambda d: d["eje"] if vuela(d) else np.tile([0, 0, 1.0], (d["n"], 1))) * S}
    inv = lambda q: q * np.array([1, -1, -1, -1]); Qv = {"giro_suelo": gir(J(lambda d: d["giro"])), "giro_hoja": gir(J(lambda d: _por(inv(np.tile(_cuat(d["R0"][None]), (d["n"], 1))), d["giro"]) if vuela(d) else d["giro"])), "giro_aire": gir(J(lambda d: _por(_cuat(d["Rs"]), _por(inv(np.tile(_cuat(d["R0"][None]), (d["n"], 1))), d["giro"])) if vuela(d) else d["giro"]))}
    o = malla(nombre, ini, [], col, padre)
    for k, v in A.items(): o.data.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", v.astype(np.float32).ravel())
    for k, v in Vv.items(): o.data.attributes.new(k, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v.astype(np.float32).ravel())
    for k, v in Qv.items(): o.data.attributes.new(k, "QUATERNION", "POINT").data.foreach_set("value", v.astype(np.float32).ravel())
    g = bpy.data.node_groups.new(nombre, "GeometryNodeTree"); g.is_modifier = True; g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); n = nodos(g); m = lambda op, a, b=0.0: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]
    at = lambda k, t="FLOAT": n("GeometryNodeInputNamedAttribute", data_type=t, _ent={"Name": k}).outputs[0]; F = n("GeometryNodeInputSceneTime").outputs["Frame"]; t0, t1, t2, t3, t4 = (at(k) for k in ("t0", "t1", "t2", "t3", "t4")); par = lambda a, b, liso=True: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP" if liso else "LINEAR", _ent={"Value": F, "From Min": a, "From Max": b}).outputs[0]; mv = lambda f, a, b: n("ShaderNodeMix", data_type="VECTOR", _ent={"Factor": f, 4: a, 5: b}).outputs[1]
    hoja = n("GeometryNodeObjectInfo", transform_space="RELATIVE", _ent={"Object": herramienta}); en = n("FunctionNodeTransformPoint", _ent={"Vector": mv(par(t0, t1), at("en_hoja", "FLOAT_VECTOR"), at("en_pila", "FLOAT_VECTOR")), "Transform": hoja.outputs["Transform"]}).outputs[0]
    u = par(t2, t3, False); sube = m("MULTIPLY", m("MULTIPLY", m("MAXIMUM", m("SUBTRACT", F, t2), 0.0), m("MAXIMUM", m("SUBTRACT", t3, F), 0.0)), 0.5 * G / FPS ** 2); vol = n("ShaderNodeVectorMath", operation="ADD", _ent={0: mv(u, at("suelta", "FLOAT_VECTOR"), at("toca", "FLOAT_VECTOR")), 1: n("ShaderNodeCombineXYZ", _ent={"Z": sube}).outputs[0]}).outputs[0]
    w = par(t3, t4, False); w = m("SUBTRACT", 1.0, m("POWER", m("SUBTRACT", 1.0, w), 2.2)); bota = m("MULTIPLY", m("MULTIPLY", w, m("SUBTRACT", 1.0, w)), m("MULTIPLY", at("talla"), 1.6)); rod = n("ShaderNodeVectorMath", operation="ADD", _ent={0: mv(w, at("toca", "FLOAT_VECTOR"), at("queda", "FLOAT_VECTOR")), 1: n("ShaderNodeCombineXYZ", _ent={"Z": bota}).outputs[0]}).outputs[0]
    ya = lambda a: n("FunctionNodeCompare", data_type="FLOAT", operation="GREATER_EQUAL", _ent={0: F, 1: a}).outputs[0]; el = lambda c, a, b, t: n("GeometryNodeSwitch", input_type=t, _ent={0: c, 1: a, 2: b}).outputs[0]; pos = el(ya(t0), n("GeometryNodeInputPosition").outputs[0], el(ya(t2), en, el(ya(t3), vol, rod, "VECTOR"), "VECTOR"), "VECTOR")
    ang = m("MULTIPLY", at("gira"), m("DIVIDE", m("ADD", m("SUBTRACT", n("ShaderNodeMath", operation="MINIMUM", _ent={0: F, 1: t3}).outputs[0], t2), m("MULTIPLY", w, 4.0)), float(FPS))); gx = n("FunctionNodeAxisAngleToRotation", _ent={"Axis": at("eje", "FLOAT_VECTOR"), "Angle": ang}).outputs[0]; gh = n("FunctionNodeRotateRotation", _ent={0: at("giro_hoja", "QUATERNION"), 1: hoja.outputs["Rotation"]}).outputs[0]; ga = n("FunctionNodeRotateRotation", _ent={0: at("giro_aire", "QUATERNION"), 1: gx}).outputs[0]; rot = el(ya(t0), at("giro_suelo", "QUATERNION"), el(ya(t2), gh, ga, "ROTATION"), "ROTATION")
    p = n("GeometryNodeSetPosition", _ent={"Geometry": n("GeometryNodeMeshToPoints", _ent={"Mesh": n("NodeGroupInput").outputs[0]}).outputs[0], "Position": pos}).outputs[0]; i = n("GeometryNodeInstanceOnPoints", _ent={"Points": p, "Instance": n("GeometryNodeCollectionInfo", _ent={"Collection": va, "Separate Children": True, "Reset Children": True}).outputs[0], "Pick Instance": True, "Instance Index": n("FunctionNodeFloatToInt", _ent={0: at("cual")}).outputs[0], "Rotation": rot, "Scale": at("talla")}); g.links.new(i.outputs[0], n("NodeGroupOutput").inputs[0]); coloca(g); o.modifiers.new("Terrones", "NODES").node_group = g; return o
