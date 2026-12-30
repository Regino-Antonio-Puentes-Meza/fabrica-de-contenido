"""El agua que fluye, en números: un río, un arroyo, un canal, una inundación que sube, un charco, lo que mana de una tubería rota, la ola que sube por la arena y la que choca con
una roca son lo mismo, agua encima de un fondo. Aquí hay un solo cálculo para todo: el fondo es una malla de alturas, y el agua baja por él, rodea lo que asoma, corre más donde se
estrecha y hace espuma donde choca, porque eso es lo que hace el agua con ese fondo y no porque nadie se lo diga.

Sin Blender (lo monta `superficie.py`):
  AGUAS        cada clase de agua, con sus números de serie; añadir una es añadir una fila.
  Cuenca       el fondo, el agua que tiene encima y la corriente. `corre` la hace andar; quien se mete en ella la empuja (`cuerpos`), y se nota.
  Rizos        las ondas pequeñas, las que dejan un pie o una gota: cada largo de onda corre a lo suyo, y por eso se abren en anillos.
  graba        el agua fotograma a fotograma: lo que se guarda en la escena. Se calcula una vez; después cada fotograma sale solo de su número y el render se puede repartir.
  salpica      las gotas que saltan: dónde nace cada una, con qué velocidad, y dónde y cuándo cae.

Metros y segundos; x, y del mundo; z hacia arriba."""
import numpy as np

from movimiento import FPS

G = 9.81
SECO = 0.002             # con menos agua que esto, un cuadro está seco
TOPE = 7.0               # ninguna corriente de aquí pasa de esta velocidad

# Cada agua: de qué clase es (`corre`, entre dos orillas; `quieta`, en un hoyo; `sube`, se va llenando; `mana`, sale de un punto; `mar`, una orilla con sus olas, que en un lago son pocas y tiene otra enfrente), sus medidas y cómo se ve. `pendiente`, en metros que
# baja cada cien; `turbiedad`, de 0 (se ve el fondo) a 1 (barro); `espuma` y `turbulencia`, de 0 a 1; `lecho`, de qué es el fondo; `piedras`, cuántas asoman.
AGUAS = {
    "arroyo": dict(dicen=("arroyo", "arroyos", "riachuelo", "riachuelos", "regato", "regatos", "quebrada", "torrente"), clase="corre", ancho=2.6, profundidad=0.30, velocidad=0.80, pendiente=1.6, turbiedad=0.12, color="#5f6f5a", espuma=0.55, turbulencia=0.6, lecho="cantos", piedras=1.0, orilla="hierba", curva=0.35),
    "rio": dict(dicen=("rio", "rios"), clase="corre", ancho=8.0, profundidad=0.75, velocidad=0.95, pendiente=0.5, turbiedad=0.30, color="#52665a", espuma=0.35, turbulencia=0.45, lecho="cantos", piedras=0.5, orilla="hierba", curva=0.25),
    "canal": dict(dicen=("canal", "canales", "acequia", "acequias"), clase="corre", ancho=1.6, profundidad=0.55, velocidad=0.60, pendiente=0.10, turbiedad=0.25, color="#5d7067", espuma=0.10, turbulencia=0.20, lecho="hormigon", piedras=0.0, orilla="hormigon", curva=0.0),
    "cascada": dict(dicen=("cascada", "cascadas", "catarata", "cataratas", "salto de agua"), clase="corre", ancho=3.0, profundidad=0.35, velocidad=1.0, pendiente=1.5, turbiedad=0.10, color="#6b8580", espuma=1.0, turbulencia=1.0, lecho="cantos", piedras=1.0, orilla="hierba", curva=0.15, salto=2.4),
    "inundacion": dict(dicen=("inundacion", "inundaciones", "riada", "crecida", "el agua sube", "se inunda", "inundada", "inundado"), clase="sube", ancho=8.0, profundidad=0.35, velocidad=0.45, pendiente=0.0, turbiedad=0.85, color="#7a6248", espuma=0.22, turbulencia=0.5, lecho="", piedras=0.0, orilla="", curva=0.0, segundos=9.0),
    "charco": dict(dicen=("charco", "charcos"), clase="quieta", ancho=1.8, profundidad=0.05, velocidad=0.0, pendiente=0.0, turbiedad=0.55, color="#6d5a45", espuma=0.0, turbulencia=0.05, lecho="", piedras=0.0, orilla="", curva=0.0),
    "estanque": dict(dicen=("estanque", "estanques", "poza", "pozas", "charca", "charcas"), clase="quieta", ancho=6.0, profundidad=0.55, velocidad=0.0, pendiente=0.0, turbiedad=0.35, color="#4f6455", espuma=0.0, turbulencia=0.10, lecho="tierra", piedras=0.4, orilla="hierba", curva=0.0),
    "lago": dict(dicen=("lago", "lagos", "embalse", "embalses", "represa", "pantano"), clase="mar", situacion="orilla", ancho=130.0, ola=0.06, periodo=1.7, viento=2.5, borrego=0.0, espuma=0.0, turbulencia=0.3, turbiedad=0.30, color="#2f4f52", direccion=12.0, marea=0.0, cae=0.11, barra=0.02, lecho="cantos", orilla="hierba"),
    "laguna": dict(dicen=("laguna", "lagunas"), clase="mar", situacion="orilla", ancho=60.0, ola=0.04, periodo=1.5, viento=2.0, borrego=0.0, espuma=0.0, turbulencia=0.25, turbiedad=0.40, color="#3a5550", direccion=12.0, marea=0.0, cae=0.10, barra=0.02, lecho="tierra", orilla="hierba"),
    "tuberia": dict(dicen=("tuberia rota", "cañeria rota", "caneria rota", "fuga de agua", "fuga", "tubo roto", "tuberia", "cañeria", "caneria"), clase="mana", ancho=0.16, profundidad=0.05, velocidad=2.6, pendiente=0.0, turbiedad=0.10, color="#9fb4b5", espuma=0.45, turbulencia=0.7, lecho="", piedras=0.0, orilla="", curva=0.0, alto=0.55, sube=0.0),
    "chorro": dict(dicen=("chorro", "chorros", "surtidor", "boca de riego", "hidrante"), clase="mana", ancho=0.10, profundidad=0.04, velocidad=5.2, pendiente=0.0, turbiedad=0.05, color="#a9bcbf", espuma=0.6, turbulencia=0.8, lecho="", piedras=0.0, orilla="", curva=0.0, alto=0.45, sube=68.0),
}
ROZA = {"cantos": 0.045, "hormigon": 0.016, "tierra": 0.030, "arena": 0.022, "roca": 0.040, "asfalto": 0.018, "hierba": 0.050, "": 0.026}      # lo que frena cada fondo (el número de Manning)


def suave(a, b, x): u = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)


def difumina(Q, veces=1):
    """Cada cuadro, con algo de sus vecinos: para que el borde de una mancha no salga a escalones."""
    for _ in range(veces):
        for e in (0, 1): q = np.pad(Q, [(1, 1) if e == d else (0, 0) for d in (0, 1)], "edge"); Q = 0.5 * Q + 0.25 * (q[:-2] + q[2:] if e == 0 else q[:, :-2] + q[:, 2:])
    return Q


def lee_en(Q, u, v):
    """El valor de una malla (o de varias a la vez: la última dimensión) en el punto (columna u, fila v), con decimales."""
    ny, nx = Q.shape[:2]; u, v = np.clip(u, 0, nx - 1.001), np.clip(v, 0, ny - 1.001); i, j = u.astype(np.int32), v.astype(np.int32); p, q = u - i, v - j
    if Q.ndim == 3: p, q = p[..., None], q[..., None]
    return (Q[j, i] * (1 - p) + Q[j, i + 1] * p) * (1 - q) + (Q[j + 1, i] * (1 - p) + Q[j + 1, i + 1] * p) * q


class Cuenca:
    """Un trozo de mundo con agua, en cuadros de `paso` metros. `fondo(X, Y)`: la altura de lo que hay debajo, con lo que asome (piedras, pilares, paredes). `h`, lo honda que está en cada cuadro;
    `u` y `v`, a qué velocidad pasa de un cuadro al siguiente, hacia +x y hacia +y. Cada borde (`x0`, `x1`, `y0`, `y1`): `cierra`, una pared; `sale`, el agua se va; `entra` y `mar`, con `pon_entrada` y `pon_mar`."""
    def __init__(s, x0, x1, y0, y1, paso, fondo, roza=0.03, bordes=None):
        s.paso = float(paso); s.x = np.arange(x0, x1 + paso / 2, paso, dtype=np.float32); s.y = np.arange(y0, y1 + paso / 2, paso, dtype=np.float32); s.X, s.Y = np.meshgrid(s.x, s.y); ny, nx = s.X.shape; f4 = np.float32
        s.h = np.zeros((ny, nx), f4); s.u = np.zeros((ny, nx + 1), f4); s.v = np.zeros((ny + 1, nx), f4); s.qx = np.zeros_like(s.u); s.qy = np.zeros_like(s.v); s.F = np.zeros((ny, nx), f4); s.moja = np.zeros((ny, nx), f4); s.roza = np.broadcast_to(np.asarray(roza, f4), (ny, nx)).copy()
        s.bordes = {"x0": "cierra", "x1": "cierra", "y0": "cierra", "y1": "cierra", **(bordes or {})}; s.entra = {}; s.mar = {}; s.sale = {}; s.mana = []; s.cuerpos = None; s.t = 0.0; s.pasos = 0; s.mete = s.saca = 0.0; s.pon_fondo(np.asarray(fondo(s.X, s.Y) if callable(fondo) else fondo, f4))

    def pon_fondo(s, b):
        """El fondo, y lo que de él se usa a cada paso: el escalón entre cuadro y cuadro."""
        s.b = b.astype(np.float32); s.bx, s.by = np.maximum(b[:, :-1], b[:, 1:]).astype(np.float32), np.maximum(b[:-1], b[1:]).astype(np.float32); t = 0.35 * s.paso; s.ex, s.ey = np.abs(np.diff(b, axis=1)) > t, np.abs(np.diff(b, axis=0)) > t; m = 0.5 * G * (s.roza[:, 1:] ** 2 + s.roza[:, :-1] ** 2), 0.5 * G * (s.roza[1:] ** 2 + s.roza[:-1] ** 2); s.fx, s.fy = (x.astype(np.float32) for x in m)

    def llena(s, nivel): s.h = np.maximum(0, np.asarray(nivel, np.float32) - s.b).astype(np.float32); return s
    def litros(s): return float(s.h.sum()) * s.paso ** 2 * 1000
    def nivel(s): return s.b + s.h

    def pon_entrada(s, lado, q):
        """Por ese borde entra agua: `q`, los m³/s por metro de ancho, en cada cuadro del borde (o una función del segundo que los da)."""
        s.bordes[lado] = "entra"; s.entra[lado] = q if callable(q) else (lambda t, q=np.asarray(q, np.float32): q)

    def pon_mar(s, lado, nivel, ola):
        """Por ese borde está el mar: `nivel`, la altura del agua en calma (o una función del segundo, la marea); `ola(t)`, lo que la ola que llega sube o baja en cada cuadro del borde. Lo que vuelve de la playa sale sin rebotar."""
        s.bordes[lado] = "mar"; s.mar[lado] = (nivel if callable(nivel) else (lambda t: nivel), ola)

    # ---- un paso
    def _bordes(s, t):
        h, u, v = s.h, s.u, s.v
        for l, que in s.bordes.items():
            eje, fin, sg = l[0], l[1] == "1", 1 if l[1] == "1" else -1; V = u if eje == "x" else v; k, d = (-1, -2) if fin else (0, 1); al = (slice(None), k) if eje == "x" else (k, slice(None)); de = (slice(None), d) if eje == "x" else (d, slice(None)); H = h[al]
            if que == "cierra": V[al] = 0
            elif que == "sale": V[al] = np.where(H > SECO, sg * (s.sale[l] * np.cbrt(H * H) if l in s.sale else np.maximum(sg * V[de], 0.25 * np.sqrt(G * H))), 0)      # `sale[l]`: lo que corre con esa cuesta; así el nivel no se cae al llegar al borde
            elif que == "entra": V[al] = np.where(s.entra[l](t) > 0, -sg * np.clip(s.entra[l](t) / np.maximum(H, 0.02), 0, TOPE * 0.6), 0)
            else: n, ola = s.mar[l]; z0 = n(t); fon = s.b[al]; D = np.maximum(z0 - fon, 0.05); V[al] = np.where(D > 0.051, sg * np.sqrt(G / D) * ((fon + H - z0) - 2 * ola(t)), 0)

    def _paso(s, dt):
        b, h, u, v, d = s.b, s.h, s.u, s.v, s.paso; z = b + h; qx, qy = s.qx, s.qy; g = np.float32(G * dt / d); r = np.float32(dt / d)
        U, V = u[:, 1:-1], v[1:-1]; hm = 0.5 * (h[:, :-1] + h[:, 1:]); hn = 0.5 * (h[:-1] + h[1:])
        # donde el agua se echa encima de la que va delante hay un frente: el golpe lo reparte entre los cuadros de al lado. Sin eso, detrás de cada ola que rompe quedan dientes de cuadro en cuadro
        c = np.sqrt(G * h); px, py = (np.where(x < 0, h * x * (1.5 * x - 0.3 * c), 0) for x in (u[:, 1:] - u[:, :-1], v[1:] - v[:-1]))
        # hacia +x: lo que trae la corriente (con su cantidad de movimiento), la cuesta del agua (en un escalón, solo la de la que queda por encima de él) y lo que frena el fondo
        q = 0.5 * (qx[:, :-1] + qx[:, 1:]); f = np.where(q > 0, u[:, :-1], u[:, 1:]) * q; a = f[:, 1:] - f[:, :-1] - U * (q[:, 1:] - q[:, :-1]); k = 0.5 * (qy[:, :-1] + qy[:, 1:]); w = np.empty_like(k); w[1:-1] = np.where(k[1:-1] > 0, U[:-1], U[1:]); w[0], w[-1] = U[0], U[-1]; f = k * w; a += f[1:] - f[:-1] - U * (k[1:] - k[:-1])
        vc = 0.5 * (v[:-1] + v[1:]); uc = 0.5 * (u[:, :-1] + u[:, 1:]); dz = np.maximum(z[:, 1:], s.bx) - np.maximum(z[:, :-1], s.bx); hh = np.maximum(hm, SECO); un = U - r * (a + px[:, 1:] - px[:, :-1]) / hh - g * dz; vm = 0.5 * (vc[:, :-1] + vc[:, 1:]); un /= 1 + dt * s.fx * np.sqrt(U * U + vm * vm) / (hh * np.cbrt(hh)); un[np.maximum(z[:, :-1], z[:, 1:]) - s.bx <= SECO] = 0
        # y hacia +y, igual
        q = 0.5 * (qy[:-1] + qy[1:]); f = np.where(q > 0, v[:-1], v[1:]) * q; a = f[1:] - f[:-1] - V * (q[1:] - q[:-1]); k = 0.5 * (qx[:-1] + qx[1:]); w = np.empty_like(k); w[:, 1:-1] = np.where(k[:, 1:-1] > 0, V[:, :-1], V[:, 1:]); w[:, 0], w[:, -1] = V[:, 0], V[:, -1]; f = k * w; a += f[:, 1:] - f[:, :-1] - V * (k[:, 1:] - k[:, :-1])
        dz = np.maximum(z[1:], s.by) - np.maximum(z[:-1], s.by); hh = np.maximum(hn, SECO); vn = V - r * (a + py[1:] - py[:-1]) / hh - g * dz; um = 0.5 * (uc[:-1] + uc[1:]); vn /= 1 + dt * s.fy * np.sqrt(V * V + um * um) / (hh * np.cbrt(hh)); vn[np.maximum(z[:-1], z[1:]) - s.by <= SECO] = 0
        np.clip(un, -TOPE, TOPE, out=u[:, 1:-1]); np.clip(vn, -TOPE, TOPE, out=v[1:-1]); U, V = u[:, 1:-1], v[1:-1]; s._bordes(s.t)
        if s.cuerpos is not None: s._empuja(dt)
        # cuánta pasa: la honda es la de aguas arriba y, si hay un escalón, solo la que queda por encima de él
        up = U > 0; H = np.where(up, h[:, :-1], h[:, 1:]); H = np.where(s.ex, np.clip(np.where(up, z[:, :-1], z[:, 1:]) - s.bx, 0, H), H); qx[:, 1:-1] = U * H; qx[:, 0], qx[:, -1] = u[:, 0] * h[:, 0], u[:, -1] * h[:, -1]
        up = V > 0; H = np.where(up, h[:-1], h[1:]); H = np.where(s.ey, np.clip(np.where(up, z[:-1], z[1:]) - s.by, 0, H), H); qy[1:-1] = V * H; qy[0], qy[-1] = v[0] * h[0], v[-1] * h[-1]
        for l, f in s.entra.items(): sg = -1 if l[1] == "1" else 1; q = sg * f(s.t); al = (slice(None), -1 if l[1] == "1" else 0); (qx.__setitem__(al, q) if l[0] == "x" else qy.__setitem__(al[::-1], q))
        sale = r * (np.maximum(qx[:, 1:], 0) - np.minimum(qx[:, :-1], 0) + np.maximum(qy[1:], 0) - np.minimum(qy[:-1], 0))      # ningún cuadro da más agua de la que tiene
        if (sale > h).any(): f = np.where(sale > h, h / np.maximum(sale, 1e-9), 1).astype(np.float32); qx[:, 1:] = np.where(qx[:, 1:] > 0, qx[:, 1:] * f, qx[:, 1:]); qx[:, :-1] = np.where(qx[:, :-1] < 0, qx[:, :-1] * f, qx[:, :-1]); qy[1:] = np.where(qy[1:] > 0, qy[1:] * f, qy[1:]); qy[:-1] = np.where(qy[:-1] < 0, qy[:-1] * f, qy[:-1])
        h += r * (qx[:, :-1] - qx[:, 1:] + qy[:-1] - qy[1:]); np.maximum(h, 0, out=h); ar = d * dt; ent = ar * float(qx[:, 0].sum() - qx[:, -1].sum() + qy[0].sum() - qy[-1].sum()); s.mete += ent
        for m in s.mana: q = m["q"](s.t) if callable(m["q"]) else m["q"]; h += np.float32(q * dt / d ** 2) * m["donde"]; s.mete += q * dt
        s.t += dt; s.pasos += 1

    def _empuja(s, dt):
        """Quien está dentro arrastra el agua consigo, o la para si está quieto: por delante se levanta, por detrás deja estela."""
        for x, y, r, vx, vy, k in s.cuerpos(s.t):
            if k <= 0: continue
            m = r + 1.5 * s.paso; i0, i1 = np.searchsorted(s.x, (x - m, x + m)); j0, j1 = np.searchsorted(s.y, (y - m, y + m))
            if i1 - i0 < 1 or j1 - j0 < 1: continue
            c = np.float32(1 - np.exp(-dt / 0.012)) * k; de = lambda X, Y: np.clip((r + 0.5 * s.paso - np.hypot(X - x, Y - y)) / s.paso, 0, 1) * c; Y = s.y[j0:j1, None]; X = s.x[None, i0:i1]
            xx = np.arange(i0, i1 + 1); w = de(s.x[0] + (xx[None] - 0.5) * s.paso, Y); a = s.u[j0:j1, i0:i1 + 1]; a += w * (vx - a); yy = np.arange(j0, j1 + 1); w = de(X, s.y[0] + (yy[:, None] - 0.5) * s.paso); a = s.v[j0:j1 + 1, i0:i1]; a += w * (vy - a)

    def deprisa(s): uc, vc = s.corriente(); return float((np.hypot(uc, vc) + np.sqrt(G * s.h)).max(initial=0.0))
    def corriente(s): return 0.5 * (s.u[:, :-1] + s.u[:, 1:]), 0.5 * (s.v[:-1] + s.v[1:])

    def corre(s, segundos, cfl=0.55):
        """La hace andar ese tiempo, en los pasos que hagan falta para que ninguna ola cruce más de medio cuadro en cada uno. Todos iguales: uno largo y otro corto, una y otra vez, empujan a compás a las ondas de un cuadro, y el mar
        acaba en dientes que no son olas."""
        fin = s.t + segundos
        while s.t < fin - 1e-6: s._paso((fin - s.t) / np.ceil((fin - s.t) * max(0.6, s.deprisa()) / (cfl * s.paso) - 1e-6))
        return s

    def escurre(s, cauce, tope):
        """Quita la que no es del cauce: mientras se asentaba se ha salido, y ha dejado charcos en los hoyos de la hierba. Se queda la que está unida a la de `cauce` y sobre un fondo que no pasa de `tope`; lo demás, seco del todo."""
        m = (s.h > SECO) & (s.b < tope); q = m & cauce
        while True:
            z = q.copy(); z[1:] |= q[:-1]; z[:-1] |= q[1:]; z[:, 1:] |= q[:, :-1]; z[:, :-1] |= q[:, 1:]; z &= m
            if z.sum() == q.sum(): break
            q = z
        s.h[~q] = 0; s.F[~q] = 0; s.moja = q.astype(np.float32); return s

    def hace_espuma(s, dt, cuanta=1.0, dura=2.6, seca=5.0):
        """Donde la corriente se frena de golpe (choca, rompe o cae sobre agua lenta) se llena de aire: espuma, que se va con ella y se deshace. Lo que cuenta es el escalón que hace el agua, en partes de lo honda
        que está: así una ola pequeña rompe igual que una grande, y el tamaño de los cuadros da lo mismo. Y apunta qué está mojado: 1, con agua; al irse, `seca` segundos hasta quedarse en 0,5, húmedo."""
        u, v = s.corriente(); d = s.paso; ap = -(np.diff(s.u, axis=1) + np.diff(s.v, axis=0)) / d; vel = np.hypot(u, v); salto = ap * 3.6 * d / np.sqrt(G * np.maximum(s.h, 0.015))
        nace = suave(0.20, 0.75, salto) * suave(0.30, 1.1, np.maximum(vel, ap * 3.6 * d)) * (s.h > 0.008); F = lleva(s.F, u, v, dt, d) * np.exp(-dt / dura); s.F = np.clip(F + (1 - F) * (1 - np.exp(-cuanta * nace * dt * 11)), 0, 1).astype(np.float32) * (s.h > SECO)
        s.moja = np.where(s.h > SECO, 1, np.where(s.moja > 0.5, np.maximum(0.5, s.moja - 0.5 * dt / seca), s.moja)).astype(np.float32); return salto


def lleva(Q, u, v, dt, d):
    """Lo que la corriente arrastra: cada punto coge lo que había aguas arriba."""
    ny, nx = Q.shape[:2]; J, I = np.mgrid[0:ny, 0:nx].astype(np.float32); return lee_en(Q, I - u * dt / d, J - v * dt / d)


# ---- las ondas pequeñas
class Rizos:
    """Las ondas que deja lo que toca el agua: un pie, una gota, una barca. En el agua, cada largo de onda corre a su velocidad (las largas, más; las muy cortas, por la tensión de la superficie,
    también), y por eso un golpe se abre en anillos y lo que avanza deja una estela en uve. La cuenta es exacta para cada largo, así que no se frena ni se rompe con el paso del tiempo.
    `honda`, lo que hay de agua; `lleva`, la corriente media de esa zona, que las arrastra."""
    def __init__(s, C, honda=0.3, corriente=(0.0, 0.0), margen=24, frena=0.55):
        ny, nx = C.h.shape; s.C = C; s.m = margen; s.n = (_cabe(ny + 2 * margen), _cabe(nx + 2 * margen)); kx, ky = 2 * np.pi * np.fft.rfftfreq(s.n[1], C.paso), 2 * np.pi * np.fft.fftfreq(s.n[0], C.paso); s.kx, s.ky = np.meshgrid(kx, ky); k = np.hypot(s.kx, s.ky); s.k = k; s.w = np.sqrt((G * k + 7.3e-5 * k ** 3) * np.tanh(k * max(0.02, honda))); s.U = corriente; s.frena = frena * (0.25 + (k * C.paso / np.pi) ** 2 * 6); s.H = np.zeros(k.shape, complex); s.P = np.zeros(k.shape, complex)
        yy, xx = np.arange(s.n[0]) - margen, np.arange(s.n[1]) - margen; f = lambda a, n: suave(-margen, -margen * 0.2, a) * suave(n + margen, n + margen * 0.2, a); s.tapa = (f(yy, ny)[:, None] * f(xx, nx)[None]).astype(np.float32); s.Z = np.zeros((ny, nx), np.float32)

    def _mancha(s, x, y, r, a):
        C = s.C; i, j = (x - C.x[0]) / C.paso + s.m, (y - C.y[0]) / C.paso + s.m; q = max(1.1, r / C.paso); w = int(np.ceil(3 * q)); i0, i1, j0, j1 = max(0, int(i) - w), min(s.n[1], int(i) + w + 2), max(0, int(j) - w), min(s.n[0], int(j) + w + 2)
        if i1 <= i0 or j1 <= j0: return None
        return (slice(j0, j1), slice(i0, i1)), a * (r / (q * C.paso)) ** 2 * np.exp(-0.5 * ((np.arange(j0, j1)[:, None] - j) ** 2 + (np.arange(i0, i1)[None] - i) ** 2) / q ** 2)

    def anda(s, dt, golpes=(), aprieta=()):
        """`golpes`: (x, y, radio, altura), lo que sube o baja el agua de golpe en ese sitio. `aprieta`: (x, y, radio, metros de agua), lo que empuja hacia abajo mientras pasa por ahí."""
        for lista, donde, k in ((golpes, "H", 1.0), (aprieta, "P", -G * dt)):
            if not len(lista): continue
            Q = np.zeros(s.n)
            for x, y, r, a in lista:
                q = s._mancha(x, y, r, a)
                if q: Q[q[0]] += q[1]
            f = np.fft.rfft2(Q) * k; s.__dict__[donde] += f if donde == "H" else f * np.divide(s.k * np.tanh(s.k * 0.3), s.w, out=np.zeros_like(s.w), where=s.w > 0)
        c, q = np.cos(s.w * dt), np.sin(s.w * dt); e = np.exp(-s.frena * dt - 1j * (s.kx * s.U[0] + s.ky * s.U[1]) * dt); s.H, s.P = (s.H * c + s.P * q) * e, (s.P * c - s.H * q) * e; s.H[0, 0] = 0
        z = np.fft.irfft2(s.H, s.n); C = s.C; ny, nx = C.h.shape; a = (slice(s.m, s.m + ny), slice(s.m, s.m + nx)); moja = np.ones(s.n, np.float32); moja[a] = suave(0.0, 0.03, C.h); moja *= s.tapa      # donde no hay agua no hay onda: mueren en la orilla
        if (moja < 0.99).any(): s.H = np.fft.rfft2(z * moja); s.P = np.fft.rfft2(np.fft.irfft2(s.P, s.n) * moja)
        s.Z = (z * moja)[a].astype(np.float32); return s.Z


def _cabe(n):
    """El tamaño que la transformada hace deprisa más cercano por arriba."""
    while True:
        m = n
        for p in (2, 3, 5):
            while m % p == 0: m //= p
        if m == 1: return n
        n += 1


# ---- lo que se guarda
MENUDO = 2               # la espuma, lo que arrastra la corriente y lo mojado cambian despacio: se guardan en cuadros el doble de grandes
DESPACIO = 3             # y uno de cada tres fotogramas
RELEVO = 1.6             # cada tanto la textura del agua vuelve a su sitio, porque estirarla sin fin la deshace; son dos y se relevan, y no se ve


def tapa(C, z, ya, vueltas=3):
    """La lámina del agua, metida un poco por debajo del suelo donde está seco: así la orilla sale de cortarse las dos superficies, sin dientes."""
    z, m = tiende(C, z, ya); w = m.astype(np.float32); q = z * w; e = np.zeros_like(q); hay = w.copy()
    for k in range(vueltas):
        sw, sq = np.zeros_like(w), np.zeros_like(q)
        for a, b in (((slice(1, None), slice(None)), (slice(None, -1), slice(None))), ((slice(None), slice(1, None)), (slice(None), slice(None, -1)))): sw[a] += hay[b]; sw[b] += hay[a]; sq[a] += q[b]; sq[b] += q[a]
        nu = (hay == 0) & (sw > 0); e = np.where(nu, sq / np.maximum(sw, 1e-6), 0); q = np.where(nu, np.minimum(e, C.b - 0.004 - 0.01 * k), q); hay = np.where(nu, 1, hay)
    return np.where(hay > 0, q, C.b - 0.05).astype(np.float32)


def tiende(C, z, ya, vueltas=6):
    """El frente de una ola que rompe, o el agua que levanta una pierna, es para la cuenta un salto de un cuadro al de al lado; dibujado así sale en picos, como cristales rotos. Aquí se tiende sobre dos o tres cuadros: el agua que
    sobra pasa de un cuadro a otro, sin quitar ni poner, y solo donde la superficie se quiebra. Lo que hace cuesta poco a poco (la cara de una ola grande) se queda como está. `ya`: por dónde ha pasado ya el agua; a lo que nunca ha mojado, no llega."""
    m = C.h > SECO; hay = m | ya; z = np.where(m, z, C.b).astype(np.float32); fx, fy = hay[:, 1:] & hay[:, :-1] & ~C.ex, hay[1:] & hay[:-1] & ~C.ey; d = C.paso      # en un escalón del fondo, no: por ahí cae
    for _ in range(vueltas):
        gx, gy = np.where(fx, z[:, 1:] - z[:, :-1], 0), np.where(fy, z[1:] - z[:-1], 0); q = np.zeros_like(z); q[:, 1:-1] = np.abs(gx[:, 1:] - gx[:, :-1]); q[1:-1] = np.maximum(q[1:-1], np.abs(gy[1:] - gy[:-1])); w = suave(0.16, 0.42, q / d)
        if not w.any(): break
        gx *= 0.22 * np.maximum(w[:, 1:], w[:, :-1]); gy *= 0.22 * np.maximum(w[1:], w[:-1]); z[:, :-1] += gx; z[:, 1:] -= gx; z[:-1] += gy; z[1:] -= gy
    z = np.maximum(z, C.b + np.minimum(C.h, 0.004)); return z, m | (z > C.b + 0.004)


def graba(C, cuadros, cada=1, rizos=None, golpes=None, espuma=1.0, dura=2.6, seca=5.0, cada_vez=None):
    """Hace correr el agua `cuadros` fotogramas y se queda con lo que hay que saber de cada uno. `golpes(f)`: lo que toca el agua en ese fotograma, para los rizos: (golpes, aprieta). `cada_vez(f)`: se llama en cada uno,
    con la cuenca ya en él (para sacar las gotas de donde choca). Devuelve un dict:
    `alto` [fotograma, fila, columna], la superficie; `lento` [vez, fila, columna, 6], lo que la corriente arrastra (dos relevos, x e y), la espuma y lo mojado que está el fondo; `litros`, los que hay en cada uno."""
    M = MENUDO; ny, nx = C.h.shape; al, le, li, mm = [], [], [], []; co = lambda Q: Q[::M, ::M]; Lx = np.zeros((*co(C.h).shape, 4), np.float32); dt = 1 / FPS; dc = C.paso * M; alguna = np.zeros((ny, nx), bool); vel = np.zeros((ny, nx), np.float32); C.moja = np.maximum(C.moja, C.h > SECO).astype(np.float32)
    for f in range(cuadros):
        if f: C.corre(dt); C.hace_espuma(dt, espuma, dura, seca)
        t = f * dt; z = C.b + C.h
        if rizos is not None: g, a = golpes(f) if golpes else ((), ()); z = z + rizos.anda(dt, g, a) * suave(0, 0.05, C.h)
        u, v = C.corriente(); uv = np.stack([co(u), co(v)], -1)
        for q in (0, 1):                                       # cada relevo empieza de cero cuando su peso es cero
            p = (t / RELEVO + 0.5 * q) % 1
            if f and p < dt / RELEVO: Lx[..., 2 * q:2 * q + 2] = 0
        if f: Lx = lleva(Lx, uv[..., 0], uv[..., 1], dt, dc) + np.concatenate([uv, uv], -1) * dt
        alguna |= C.h > SECO; vel = np.maximum(vel, np.hypot(u, v)); li.append(C.litros())
        if f % cada == 0: al.append(tapa(C, z, alguna))
        if f % DESPACIO == 0: le.append(np.concatenate([Lx, co(C.F)[..., None], co(difumina(C.moja, 2))[..., None]], -1).astype(np.float32))
        if cada_vez: cada_vez(f)
    return dict(x=C.x, y=C.y, paso=C.paso, fondo=C.b, alto=np.stack(al), lento=np.stack(le), cada=cada, cuadros=cuadros, alguna=alguna, veloz=vel, litros=np.array(li))


def altura(A, x, y, f):
    """La superficie grabada en ese punto y fotograma (de 0 en adelante, con decimales); donde está seco, algo por debajo del suelo."""
    q = np.clip(np.asarray(f, float) / A["cada"], 0, len(A["alto"]) - 1); a = np.floor(q).astype(int); b = np.minimum(a + 1, len(A["alto"]) - 1); w = q - a; u, v = (np.asarray(x, float) - A["x"][0]) / A["paso"], (np.asarray(y, float) - A["y"][0]) / A["paso"]
    if np.ndim(a) == 0: return lee_en(A["alto"][a], u, v) * (1 - w) + lee_en(A["alto"][b], u, v) * w
    u, v = np.broadcast_to(u, a.shape), np.broadcast_to(v, a.shape); ny, nx = A["alto"].shape[1:]; u, v = np.clip(u, 0, nx - 1.001), np.clip(v, 0, ny - 1.001); i, j = u.astype(int), v.astype(int); p, r = u - i, v - j; de = lambda k: (A["alto"][k, j, i] * (1 - p) + A["alto"][k, j, i + 1] * p) * (1 - r) + (A["alto"][k, j + 1, i] * (1 - p) + A["alto"][k, j + 1, i + 1] * p) * r; return de(a) * (1 - w) + de(b) * w


# ---- las gotas que saltan
def gotas(n, p, v, t0, radio, az, abre=0.35, frena=0.9): return dict(p=np.broadcast_to(np.asarray(p, float), (n, 3)).copy(), v=np.asarray(v, float), t0=np.broadcast_to(np.asarray(t0, float), (n,)).copy(), r=radio * np.exp(az.normal(0, 0.45, n)).clip(0.35, 2.4), T=np.full(n, float(frena)))


def pisa(x, y, z, t, fuerza, hacia, az, radio=0.07, cuantas=60):
    """Un pie que entra en el agua: una corona de gotas a su alrededor, más hacia donde iba. `fuerza`: los m/s con que entra."""
    n = int(cuantas * np.clip(fuerza, 0.1, 2.5)); a = az.uniform(0, 2 * np.pi, n); q = np.sqrt(az.uniform(0.5, 1.0, n)) * radio; sube = fuerza * az.uniform(0.55, 1.55, n) * np.exp(-0.5 * (az.normal(0, 0.5, n)) ** 2); fu = fuerza * az.uniform(0.25, 0.85, n); d = np.stack([np.cos(a), np.sin(a)], 1); ha = np.asarray(hacia, float); k = 0.55 + 0.45 * (d @ ha / max(1e-6, np.linalg.norm(ha)))
    return gotas(n, np.stack([x + d[:, 0] * q, y + d[:, 1] * q, np.full(n, z - 0.012)], 1), np.stack([d[:, 0] * fu * k + ha[0] * 0.35 * az.uniform(0, 1, n), d[:, 1] * fu * k + ha[1] * 0.35 * az.uniform(0, 1, n), sube * (0.45 + 0.55 * k)], 1), t + az.uniform(0, 0.05, n), 0.0035, az)


def gotea(p, v, t, az, cuantas=8, dura=0.5, radio=0.0028):
    """Lo que chorrea algo que sale del agua. `p(t)`, `v(t)`: por dónde va en cada momento."""
    n = int(cuantas); t0 = t + dura * az.uniform(0, 1, n) ** 1.8; P = np.array([p(x) for x in t0]).reshape(n, 3); V = np.array([v(x) for x in t0]).reshape(n, 3); return gotas(n, P + az.normal(0, 0.03, (n, 3)) * [1, 1, 0.5], V * 0.8 + az.normal(0, 0.08, (n, 3)), t0, radio, az)


def donde(G_, t, viento=(0.0, 0.0)):
    """Dónde va cada gota a los `t` segundos de nacer: cae, y el aire la frena más cuanto más pequeña es."""
    T = G_["T"][:, None]; t = np.asarray(t, float).reshape(-1, 1); vi = np.concatenate([np.broadcast_to(np.asarray(viento, float), (len(T), 2)), -G * T], 1); return G_["p"] + vi * t + (G_["v"] - vi) * T * (1 - np.exp(-t / T))


def cae(G_, techo, viento=(0.0, 0.0), tope=2.6, pasos=52):
    """Cuándo llega cada una al agua o al suelo. `techo(x, y, t)`: la altura de lo primero que encuentra. Añade `t1` (a qué segundo) y `fin` (dónde)."""
    n = len(G_["t0"]); t1 = np.full(n, tope); ant = np.zeros(n); van = np.arange(n); g = {k: G_[k] for k in ("p", "v", "T", "t0")}; za = g["p"][:, 2]
    for i in range(1, pasos + 1):                              # la que ya ha caído no se sigue mirando
        t = tope * i / pasos; q = donde(g, np.full(len(van), t), viento); h = q[:, 2] - techo(q[:, 0], q[:, 1], g["t0"] + t); da = (h < 0) & (q[:, 2] < za) & (t > 0.06); a = ant[van]; t1[van[da]] = t - tope / pasos * (1 - np.clip(a[da] / np.maximum(1e-6, a[da] - h[da]), 0, 1)); ant[van] = np.where(h > 0, h, 1e-4); si = ~da; van, za = van[si], q[si, 2]; g = {k: x[si] for k, x in g.items()}
        if not len(van): break
    G_["t1"] = G_["t0"] + t1; G_["fin"] = donde(G_, t1, viento); return G_


def junta(lista):
    lista = [g for g in lista if g and len(g["t0"])]; return {k: np.concatenate([g[k] for g in lista]) for k in lista[0]} if lista else None
