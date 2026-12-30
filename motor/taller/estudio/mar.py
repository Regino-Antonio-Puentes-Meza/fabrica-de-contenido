"""El mar, en números: el oleaje abierto, la orilla y la costa de rocas.

En mar abierto la superficie es una suma de olas de verdad: cada una con su largo, su rumbo y la velocidad que le toca por su largo, repartidas como en el mar (más energía en las que tocan al viento que hace), y
con la cresta más afilada que el valle. La misma cuenta la hacen aquí los números y en Blender los nodos, así que una barca, un pilar o una gota saben en cada fotograma dónde está el agua sin preguntárselo a nadie.
Cerca de tierra el fondo manda, y lo lleva `agua.Cuenca`: la ola que viene de fuera entra por el borde, se empina, rompe, sube por la arena y se va, o choca con las rocas y salta.

  ESTADOS      calma, rizada, marejadilla, marejada, fuerte marejada, temporal: lo alta que es la ola y cómo está el mar con ella.
  Oleaje       las olas de un estado, un rumbo y una semilla. `altura`, `normal`: en cualquier punto y segundo.
  PLAYAS, playa, rocas     la forma del fondo: por dónde entra el mar y por dónde se sale.
  flota        lo que hace una barca con esas olas: sube, cabecea y se balancea, a lo que da su tamaño.
  salpicones   las gotas que levanta la ola donde choca.

Sin Blender. Metros y segundos; el mar está en +y (al fondo, como lo ve la cámara) y la tierra en -y, si no se dice otra cosa."""
import numpy as np

import agua as A
from agua import G, suave

# `ola`: la altura de las olas grandes, de valle a cresta (m). `borrego`: cuánta cresta blanca. `espuma`: cuánta queda flotando. `viento`, m/s
ESTADOS = {
    "calma": dict(dicen=("calma", "en calma", "mar en calma", "calmado", "tranquilo", "mar tranquilo", "mar llana", "plato"), ola=0.10, viento=1.5, borrego=0.0, espuma=0.15, color="#1f5560"),
    "rizada": dict(dicen=("rizada", "mar rizada", "rizado", "brisa", "suave"), ola=0.28, viento=4.0, borrego=0.0, espuma=0.30, color="#1d4f5c"),
    "marejadilla": dict(dicen=("marejadilla",), ola=0.50, viento=6.5, borrego=0.10, espuma=0.40, color="#1c4a57"),
    "marejada": dict(dicen=("marejada", "movido", "mar movido", "picado", "mar picado", "oleaje", "olas"), ola=1.0, viento=9.5, borrego=0.35, espuma=0.55, color="#1b4450"),
    "fuerte_marejada": dict(dicen=("fuerte marejada", "bravo", "mar bravo", "embravecido", "mar gruesa", "olas grandes", "oleaje fuerte"), ola=1.9, viento=13.5, borrego=0.65, espuma=0.75, color="#1c3f49"),
    "temporal": dict(dicen=("temporal", "tempestad", "galerna", "mar embravecido", "olas enormes", "olas gigantes"), ola=3.4, viento=20.0, borrego=1.0, espuma=1.0, color="#22403f"),
}
MAREAS = {"baja": -1.0, "bajamar": -1.0, "media": 0.0, "alta": 1.0, "pleamar": 1.0}      # cuánto sube o baja la orilla, en partes de lo que dé la playa


def periodo_de(ola): return float(np.clip(3.9 * np.sqrt(max(0.02, ola)) + 1.0, 1.8, 11.0))      # las olas altas vienen más separadas


class Oleaje:
    """`ola`: de valle a cresta, las grandes. `rumbo`: hacia dónde van, en grados desde +x (270: hacia -y, a la orilla). `periodo`: cada cuántos segundos pasa una. `abre`: cuánto se reparten alrededor de ese rumbo."""
    def __init__(s, ola=1.0, rumbo=270.0, periodo=None, semilla=7, n=44, abre=26.0, afila=0.75, nivel=0.0, viento=None):
        s.ola, s.rumbo, s.nivel = float(ola), float(rumbo), float(nivel); s.T = float(periodo or periodo_de(ola)); s.semilla = int(semilla); az = np.random.default_rng(s.semilla + 900); wp = 2 * np.pi / s.T
        u = (np.arange(n) + az.uniform(0.15, 0.85, n)) / n; w = np.linspace(0.62 * wp, 5.5 * wp, 4000); sg = np.where(w <= wp, 0.07, 0.09); S = w ** -5.0 * np.exp(-1.25 * (wp / w) ** 4) * 2.4 ** np.exp(-0.5 * ((w - wp) / (sg * wp)) ** 2); c = np.cumsum(S); c /= c[-1]
        q = 0.60 * np.interp(u, c, w) + 0.40 * wp * np.exp(np.interp(u, [0, 1], np.log([0.8, 5.5]))); s.w = np.sort(q); s.k = s.w ** 2 / G; E = np.interp(s.w, w, S) * np.gradient(s.w); s.a = np.sqrt(E / E.sum() * 2) * s.ola / 4.0      # la ola «grande» del parte es cuatro veces la desviación de la superficie
        an = np.radians(s.rumbo + az.normal(0, 1, n) * abre * np.clip(0.55 + 0.35 * s.w / wp, 0.5, 1.9)); s.d = np.stack([np.cos(an), np.sin(an)], 1); s.f = az.uniform(0, 2 * np.pi, n); s.K = s.d * s.k[:, None]
        st = (s.a * s.k).sum(); s.q = float(np.clip(afila, 0, 0.95 / max(1e-6, st) if st > 0.95 else afila)) if ola > 0 else 0.0      # más afiladas y se cruzarían consigo mismas
        s.viento = float(viento if viento is not None else np.interp(s.ola, [0.1, 0.5, 1.0, 1.9, 3.4], [1.5, 6.5, 9.5, 13.5, 20.0]))

    def _suma(s, x, y, t, cuales=slice(None)):
        x, y, t = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(t, float)); z, dx, dy, ap = (np.zeros(x.shape) for _ in range(4))
        for (kx, ky), w, a, f, (ux, uy), k in zip(s.K[cuales], s.w[cuales], s.a[cuales], s.f[cuales], s.d[cuales], s.k[cuales]): th = kx * x + ky * y - w * t + f; c, q = np.cos(th), np.sin(th); z += a * c; dx -= s.q * a * ux * q; dy -= s.q * a * uy * q; ap += s.q * a * k * c
        return z, dx, dy, ap

    def altura(s, x, y, t, vueltas=3):
        """La superficie encima de ese punto. Las crestas se echan a un lado al afilarse: se busca qué agua ha ido a parar ahí."""
        x, y = np.asarray(x, float), np.asarray(y, float); X, Y = x, y
        for _ in range(vueltas): _, dx, dy, _ = s._suma(X, Y, t); X, Y = x - dx, y - dy
        return s.nivel + s._suma(X, Y, t)[0]

    def larga(s, honda):
        """Las olas que siente un fondo así de hondo: las otras son rizo, y a una cuenta de aguas poco hondas no se le dan."""
        return np.flatnonzero(2 * np.pi / s.k > 5.0 * honda)

    def entrada(s, x, y, honda, desde=0.0, arranca=4.0, t0=0.0, tope=0.42):
        """La ola que entra en una `Cuenca` por el borde que pasa por esos puntos: una función del segundo. `t0`: qué segundo del mar es el cero de la cuenca. Ninguna pasa de `tope` veces lo que hay de agua: habría roto antes."""
        i = s.larga(honda); K, w, a, f = s.K[i], s.w[i], s.a[i], s.f[i]; H = 4 * np.sqrt((a ** 2).sum() / 2) if len(i) else 0.0; k = min(1.0, tope * honda / max(1e-6, H)) if H > 0 else 0.0; th = (np.asarray(x)[:, None] * K[:, 0] + np.asarray(y).reshape(-1, 1) * K[:, 1] + f); m = tope * honda
        return lambda t: (m * np.tanh(k * (np.cos(th - w * (t + t0)) * a).sum(1) / m) * min(1.0, max(0.0, (t - desde)) / arranca)).astype(np.float32)


# ---- la tierra
PLAYAS = {"playa": dict(cae=0.070, barra=0.10), "playa_tendida": dict(cae=0.045, barra=0.14), "cala": dict(cae=0.10, barra=0.06)}      # `cae`: metros que baja la arena por cada metro hacia el mar


def rampa(cae=0.07, barra=0.1, semilla=3, seca=2.6, cortado=None):
    """La arena: baja hacia el mar con lomas largas y unos hoyos suaves, y por arriba se tumba en la playa seca. La orilla en calma pasa por y = 0. Devuelve la función de las alturas."""
    from tierra import ruido
    def f(X, Y):
        X, Y = np.asarray(X, float), np.asarray(Y, float); z = -cae * Y + barra * 0.35 * ruido(X, Y * 0.6, 5.5, semilla, 3) * suave(-3.5, 1.0, Y); z = z - barra * np.exp(-((Y - 5.0) / 2.2) ** 2) * (0.6 + 0.5 * ruido(X, 0 * Y, 7.0, semilla + 1, 2))      # un surco delante de la rompiente
        s = suave(-seca, -seca - 3.0, Y); z = z * (1 - s) + (cae * seca + 0.02 * np.abs(Y + seca) + 0.05 * ruido(X, Y, 2.2, semilla + 2, 4)) * s; return np.maximum(z, -6.0 if cortado is None else cortado)
    return f


def rocas(tam=1.0, semilla=5, honda=3.2, pasillo=None):
    """Una costa de rocas: bloques de todos los tamaños que suben desde el fondo, con grietas entre ellos. La orilla media pasa por y = 0. `tam`: lo grandes que son (1, de uno a tres metros). `pasillo`: (x, ancho), por donde va un muelle, más hondo."""
    az = np.random.default_rng(semilla + 40); n = 150; y = az.uniform(-9, 7, n) * tam; x = az.uniform(-22, 22, n) * tam; r = tam * np.exp(az.normal(0.05, 0.42, n)).clip(0.45, 2.6); al = az.uniform(0.55, 1.1, n); gi = az.uniform(0, np.pi, n); es = az.uniform(0.62, 1.0, n); inc = az.normal(0, 0.22, (n, 2))
    base = lambda X, Y: np.interp(Y / tam, [-14, -7, -3.0, 0.0, 3.5, 8.0, 16.0], np.array([3.6, 2.6, 1.15, -0.30, -1.5, -honda / tam * 0.85, -honda / tam]) * 1.0) * tam
    from tierra import ruido
    def f(X, Y, fino=True):
        X, Y = np.asarray(X, float), np.asarray(Y, float); z = base(X, Y) + 0.35 * tam * ruido(X, Y, 4.5 * tam, semilla, 3); wx, wy = X + 0.30 * tam * ruido(X, Y, 1.6 * tam, semilla + 3, 3), Y + 0.30 * tam * ruido(X, Y, 1.6 * tam, semilla + 4, 3)
        for i in range(n):
            if pasillo and abs(x[i] - pasillo[0]) < pasillo[1] / 2 + 0.6 * r[i] and y[i] > -1.0 * tam: continue
            cx, cy = np.cos(gi[i]), np.sin(gi[i]); u, v = ((wx - x[i]) * cx + (wy - y[i]) * cy) / r[i], ((wy - y[i]) * cx - (wx - x[i]) * cy) / (r[i] * es[i]); q = (np.abs(u) ** 2.7 + np.abs(v) ** 2.7) ** (1 / 2.7); m = q < 1.15
            if not m.any(): continue
            cima = base(np.array(x[i]), np.array(y[i])) + r[i] * al[i] * 0.80; h = cima + r[i] * (u * inc[i, 0] + v * inc[i, 1]) - r[i] * 1.9 * np.clip(q - 0.62, 0, None) ** 1.35; z = np.where(m, np.maximum(z, h), z)      # bloques con la cara de arriba casi plana y los cantos rotos
        if fino: z = z + tam * (0.075 * ruido(X, Y, 0.75 * tam, semilla + 6, 5) - 0.05 * np.abs(ruido(X, Y, 1.3 * tam, semilla + 7, 4)))
        return z
    return f


# ---- lo que flota
def flota(altura, x, y, rumbo, eslora=4.6, manga=1.7, calado=0.25, dt=1 / 30, antes=6.0):
    """Una barca en ese mar, por fotograma: cuánto sube, cuánto cabecea (proa arriba, +) y cuánto se balancea (a su izquierda, +), en grados. `altura(x, y, t)`: el agua. `x`, `y`, `rumbo` (grados desde +x), de cada fotograma.
    No copia la ola: promedia la que tiene debajo, y responde a lo que da su tamaño (una barca pequeña, enseguida; un pesquero, despacio)."""
    x, y, r = (np.atleast_1d(np.asarray(q, float)) for q in (x, y, rumbo)); n = max(len(x), len(y), len(r)); x, y, r = (np.broadcast_to(q, n) for q in (x, y, r)); m = int(antes / dt); vx, vy = (np.r_[np.repeat(q[:1], m), q] for q in (x, y)); if_ = np.r_[np.repeat(r[:1], m), r]; t = (np.arange(n + m) - m) * dt; a = np.radians(if_); f = np.stack([np.cos(a), np.sin(a)], 1); l = np.stack([-np.sin(a), np.cos(a)], 1)
    if n > 1: vx[:m] = x[0] + (x[1] - x[0]) / dt * t[:m]; vy[:m] = y[0] + (y[1] - y[0]) / dt * t[:m]
    us = np.linspace(-0.42, 0.42, 5) * eslora; vs = np.linspace(-0.4, 0.4, 3) * manga; Z = np.stack([[altura(vx + f[:, 0] * u + l[:, 0] * v, vy + f[:, 1] * u + l[:, 1] * v, t) for v in vs] for u in us]); z = Z.mean((0, 1)); ca = np.degrees(np.arctan((Z.mean(1) * us[:, None]).sum(0) / (us ** 2).sum())); ba = np.degrees(np.arctan((Z.mean(0) * vs[:, None]).sum(0) / (vs ** 2).sum()))
    def sigue(q, T, zeta):                                     # un muelle con freno: la inercia del casco
        w = 2 * np.pi / T; p, v = q[0], 0.0; s = np.empty_like(q)
        for i in range(len(q)):
            for _ in range(4): v += (w * w * (q[i] - p) - 2 * zeta * w * v) * dt / 4; p += v * dt / 4
            s[i] = p
        return s
    k = np.sqrt(eslora / 4.6); return dict(z=sigue(z, 0.85 * k, 0.55)[m:] - 0.0 * calado, cabecea=sigue(ca, 1.0 * k, 0.40)[m:], balancea=sigue(ba, 1.15 * k, 0.28)[m:])


# ---- donde choca
def choque(C, dt=1 / 30):
    """Con qué fuerza da el agua en cada cuadro contra lo que tiene delante (m/s de los que se frenan), hacia dónde sale, y si está llegando ahora mismo (de 0 a 1): lo que salta es el golpe, no el agua que ya empuja."""
    u, v = C.corriente(); d = C.paso; gx, gy = np.gradient(C.b, d)[::-1]; e = np.hypot(gx, gy); hx, hy = gx / np.maximum(e, 1e-6), gy / np.maximum(e, 1e-6); da = np.maximum(0, u * hx + v * hy) * suave(0.45, 1.4, e) * (C.h > 0.03); an = getattr(C, "_antes", None); C._antes = C.h.copy(); llega = np.ones_like(da) if an is None else suave(0.25, 1.4, (C.h - an) / dt); return da, hx, hy, llega


def choque_ya(C):
    """Lo mismo que ya se ha mirado en este fotograma, sin dar por visto el siguiente."""
    an = getattr(C, "_antes", None); r = choque(C); C._antes = an; return r


def salpicones(C, t, az, cuantas=1.0, umbral=1.2, alto=1.0, radio=0.014, junta=0.0):
    """Las gotas que salen este fotograma de donde la ola choca: hacia arriba y de vuelta, más altas cuanto más deprisa venía. No salen en cortina lisa sino en dedos, y son muchas menudas y unas pocas gordas. `junta`: de 0 a 1, lo grande que es el golpe: tanta agua a la vez se lleva el aire con ella,
    y no la frena."""
    da, hx, hy, llega = choque(C); q = np.clip(da - umbral, 0, None) * np.minimum(C.h, 1.5) * C.paso ** 2 * (0.08 + 0.92 * llega); n = az.poisson(np.minimum(q * cuantas * 260, 140)); j, i = np.nonzero(n)
    if not len(j): return None
    dedo = np.random.default_rng(int(t / 0.13) + 5000).gamma(1.7, 0.60, C.h.shape); k = n[j, i]; j, i = np.repeat(j, k), np.repeat(i, k); m = len(j); f = da[j, i]; an = az.normal(0, 0.45, m); hu, hv = hx[j, i] * np.cos(an) - hy[j, i] * np.sin(an), hy[j, i] * np.cos(an) + hx[j, i] * np.sin(an); sube = alto * f * (0.35 + 1.35 * dedo[j, i] * llega[j, i]) * az.beta(3.0, 1.6, m); fu = f * az.normal(-0.10, 0.30, m)
    p = np.stack([C.x[i] + az.uniform(-0.6, 0.6, m) * C.paso, C.y[j] + az.uniform(-0.6, 0.6, m) * C.paso, C.b[j, i] + C.h[j, i] * az.uniform(0.3, 1.0, m)], 1); v = np.stack([hu * fu, hv * fu, np.minimum(sube, 17.0)], 1); g = A.gotas(m, p, v, t + az.uniform(0, 1 / 30, m), radio, az); r = az.uniform(0, 1, m); g["r"] = radio * (0.45 + 2.2 * r ** 7) * az.uniform(0.7, 1.3, m); g["T"] = np.clip((0.30 + g["r"] / radio * 0.55) * (1 + 1.3 * junta), 0.3, 1.8 + 1.4 * junta); return g
