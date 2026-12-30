"""La gente que está: dónde se pone y qué hace quien viene en grupo y no tiene nada que hacer.

«Cinco mujeres en la playa» o `"cantidad": 5` no es una fila mirando a la cámara. Se juntan en corros de dos o de tres y charlan: uno habla con las manos, los demás le miran, y luego le toca a otro. Si son bastantes, alguien
pasa paseando y alguien mira lo que haya que mirar (el mar, a quien surfea, a quien trabaja). Vale en cualquier sitio: aquí no se sabe dónde están, solo qué suelo se puede pisar y hacia dónde queda lo que se mira.
Sale de la semilla: el mismo JSON, los mismos corros. A quien se le dice algo (dónde, qué hace, un gesto, a quién mira) no se le toca.

    reparte(["ana", "eva", "luz", "sol"], az, segundos=8, que=(0, 26, 0.6))
    → {"ana": {"papel": "charla", "corro": 0, "sitio": (-0.5, 0.1), "giro": 61.0, "gestos": [("explica", 0.1, 2.2)], "mira": [(0.0, "eva", 0.55), …]}, "sol": {"papel": "pasea", …}, …}

Sin Blender. La persona mira a -y (giro 0), y su izquierda es +x. Metros, segundos y grados."""
import numpy as np

import actuacion as AT
import movimiento as MV

# cómo se pone un corro, visto desde arriba y abierto hacia la cámara: dónde está cada uno, y hacia dónde tiene el cuerpo si mirara justo al centro (se queda en `ABRE`, para que se les vea la cara)
CORRO = {2: ((-0.54, 0.0, 90), (0.54, 0.07, -90)), 3: ((-0.66, -0.12, 78), (0.04, 0.50, 0), (0.67, -0.06, -80))}
ABRE = 0.74
SITIO = {1: 0.55, 2: 0.98, 3: 1.18}      # el radio de suelo que pide cada corro
HUECO = 0.85, 1.35                 # metros entre uno y otro
POSTURAS = (("en_jarras", 0.20), ("cruza_los_brazos", 0.22), (None, 0.58))      # con qué se está mientras se escucha, y cada cuánto
PASO = MV.VELOCIDAD["pasea"]
JUNTO, DETRAS = 0.80, 1.20          # los que andan juntos: metros de uno a otro, hombro con hombro, y de una fila a la de detrás
ABIERTO = 9.5, 28                  # el plano que enseña el sitio: los metros que se ven de arriba abajo, y la lente
LADOS = 0, 20, -20, 40, -40, 55, -55, 70, -70, 82, -82, 94, -94, 106, -106, 116, -116      # desde dónde se prueba a mirarlo, en grados


def papeles(n, az, se_mira=True, pasa=True):
    """En qué se reparten `n`: ([cuántos en cada corro], cuántos pasean, cuántos miran)."""
    if n < 2: return [], 0, n
    if n < 4 or n == 4 and az.random() < 0.35: anda = ve = 0
    else: anda, ve = (1 + (n >= 9)) * pasa, int(bool(se_mira))
    q = n - anda - ve; r = []
    while q > 0: t = q if q in (2, 3) else 2 if q == 4 else int(az.integers(2, 4)); r.append(t); q -= t
    return r, anda, ve


def _filas(anchos, tope, az):
    """Los corros, en una fila si caben a lo ancho; si no, en varias, y las de delante frente a los huecos de las de detrás: [(x, y)…]."""
    filas = [[]]
    for i, a in enumerate(anchos):
        g = float(az.uniform(*HUECO)); lleva = sum(2 * anchos[j] + s for j, s in filas[-1])
        if filas[-1] and lleva + 2 * a > tope: filas.append([])
        filas[-1].append((i, g))
    r = [None] * len(anchos)
    for f, q in enumerate(filas):
        L = sum(2 * anchos[j] for j, _ in q) + sum(g for _, g in q[:-1]); x = -L / 2 + 0.17 * tope * (len(filas) > 1) * (-1) ** f
        for j, g in q: r[j] = (x + anchos[j], -2.15 * f + float(az.uniform(-0.45, 0.30))); x += 2 * anchos[j] + g
    return r


def _habla(ids, az, T):
    """Quién habla y desde cuándo, uno detrás de otro: [(segundo, quién)…]."""
    t, r, antes = 0.0, [], None
    while t < T: k = ids[int(az.integers(len(ids)))]; k = k if k != antes else ids[(ids.index(k) + 1) % len(ids)]; r.append((round(t, 2), k)); antes = k; t += float(az.uniform(1.9, 3.6))
    return r


def reparte(ids, az, segundos=8.0, ancho=7.5, centro=(0.0, 0.0), busca=None, libre=None, que=None, charlan=False):
    """A cada uno, su papel y su sitio. `ancho`: los metros que caben en el cuadro. `busca(x, y, radio)`: el sitio bueno más cerca de ahí (o None); `libre(x, y, radio)`: ¿se puede pasar por ahí? `que`: lo que se mira, un punto o el nombre de alguien
    con su punto (nombre, x, y, z). `charlan`: se ha dicho que eso es lo que hacen, y lo hacen todos: nadie pasea ni mira."""
    busca, libre = busca or (lambda x, y, r: (x, y)), libre or (lambda x, y, r: True); ids = [ids[i] for i in az.permutation(len(ids))]; quien, donde = (que[0], que[1:3]) if que and isinstance(que[0], str) else (tuple(map(float, que)), que[:2]) if que else (None, None)
    corros, anda, ve = papeles(len(ids), az, que is not None and not charlan, not charlan); r, T = {}, float(segundos); c = np.array(centro, float)
    grupos = corros + [1] * ve; en = _filas([SITIO[n] for n in grupos], ancho, az); orden = az.permutation(len(grupos)); en = [en[i] for i in orden] if len({*grupos}) == 1 else en; van = iter(ids)      # quien mira, en una punta
    for g, (n, (x, y)) in enumerate(zip(grupos, en)):
        p = busca(c[0] + x, c[1] + y, SITIO[n]); suyos = [next(van) for _ in range(n)]
        if p is None: anda += n; van = iter([*suyos, *van]); continue      # aquí no caben: que paseen
        if n == 1 and g >= len(corros):
            a = float(np.clip(MV._grados(np.subtract(donde, p)), -132, 132)); r[suyos[0]] = dict(papel="mira", corro=None, sitio=tuple(map(float, p)), giro=a + float(az.uniform(-8, 8)), gestos=[("en_jarras", -1.0, T + 2)] if az.random() < 0.45 else [], mira=[(0.0, quien, 0.7)]); continue
        gi, es = np.radians(float(az.uniform(-16, 16))), -1 if az.random() < 0.5 else 1; R = np.array([[np.cos(gi), -np.sin(gi)], [np.sin(gi), np.cos(gi)]]); pos = {k: np.array(p) + R @ [es * u, v] for k, (u, v, _) in zip(suyos, CORRO[n])}; tu = _habla(suyos, az, T); fin = [t for t, _ in tu[1:]] + [T + 1]
        for k, (_, _, h) in zip(suyos, CORRO[n]):
            base = az.choice(len(POSTURAS), p=[w for _, w in POSTURAS]); ge = [(POSTURAS[base][0], -1.0, T + 2)] if POSTURAS[base][0] else []      # la postura de escuchar; lo que dice, encima
            ge += [("explica", round(t + 0.05, 2), round(min(f, T + 1) - t - 0.1, 2)) for (t, q), f in zip(tu, fin) if q == k and f - t > 1.0]; r[k] = dict(papel="charla", corro=g, sitio=tuple(float(v) for v in pos[k]), giro=es * h * ABRE + float(np.degrees(gi)) + float(az.uniform(-7, 7)), gestos=ge, mira=AT.se_miran(k, tu, {q: tuple(v) for q, v in pos.items()}))
    quedan = list(van); y = [v["sitio"][1] for v in r.values()] or [c[1]]; x = [v["sitio"][0] for v in r.values()] or [c[0]]
    for i, k in enumerate(quedan):                             # por detrás de los demás; si por ahí no se puede, por delante
        s, L = (-1 if az.random() < 0.5 else 1) if i % 2 == 0 else s, PASO * T / 2 + 0.4; xm = float(np.mean(x) + az.uniform(-0.5, 0.5) + 1.8 * (i // 2)); cabe = lambda v: all(libre(xm + u, v, 0.34) for u in np.arange(-L, L + 0.01, 0.4))
        v = next((v for v in (max(y) + 1.05 + 0.62 * (i % 2), max(y) + 1.6, min(y) - 1.25 - 0.62 * (i % 2), min(y) - 2.2) if cabe(v)), None)
        if v is None: p = busca(xm, min(y) - 1.6 - 1.2 * i, SITIO[1]) or (xm, min(y) - 1.6 - 1.2 * i); r[k] = dict(papel="mira", corro=None, sitio=tuple(map(float, p)), giro=float(az.uniform(-40, 40)), gestos=[], mira=[(0.0, quien, 0.6)] if quien else []); continue
        r[k] = dict(papel="pasea", corro=None, sitio=(xm, float(v)), giro=float(s * 90 - s * 5), gestos=[], mira=[(0.0, None), (round(0.35 * T, 2), quien, 0.5), (round(0.72 * T, 2), None)] if quien and i % 2 == 0 else [])
    return r


def juntos(n, giro, az, largo=0.0):
    """Dónde va cada uno de `n` que andan juntos hacia `giro`, contado desde el centro del grupo: dos o tres a la par, los demás detrás, y nadie clavado en la fila. `largo`: los metros de lo más largo que lleva alguno (una tabla de surf, un tablón), que separa a todos para que no se crucen."""
    junto, detras = (JUNTO, DETRAS) if largo < 1.2 else (1.30, DETRAS + largo)
    filas = [n] if n < 4 else [2, 2] if n == 4 else [3] * (n // 3) + [n % 3] * (n % 3 > 0); d = np.array(MV._hacia(giro), float); l = np.array([-d[1], d[0]]); r = []
    for f, m in enumerate(filas): r += [l * ((i - (m - 1) / 2) * junto + float(az.uniform(-0.04, 0.04))) - d * (detras * f + float(az.uniform(-0.10, 0.10))) for i in range(m)]
    c = np.mean(r, 0); return [tuple(float(v) for v in p - c) for p in r]


def se_ojean(ids, az, segundos):
    """Los que andan juntos miran por dónde van y, de vez en cuando, uno mira a otro de los suyos, que le devuelve la mirada: {quién: [(segundo, a quién, cuánto)…]}."""
    r, t = {k: [(0.0, None)] for k in ids}, float(az.uniform(0.7, 1.8))
    while t < segundos - 0.8 and len(ids) > 1:
        i = int(az.integers(len(ids))); j = i + 1 if i + 1 < len(ids) else i - 1; d = float(az.uniform(1.0, 1.7)); r[ids[i]] += [(round(t, 2), ids[j], 0.5), (round(t + d, 2), None)]
        if az.random() < 0.75: r[ids[j]] += [(round(t + 0.35, 2), ids[i], 0.5), (round(t + d + 0.3, 2), None)]
        t += d + float(az.uniform(1.0, 2.4))
    return r


def planos_andando(ids, segundos):
    """Sin que nadie pida cámara, a quien solo anda: primero, él y por dónde va; luego, más cerca, y siempre con él."""
    van = list(ids); r = [{"de": 0.0, "plano": "general", "a": van if len(van) > 1 else van[0]}]
    if segundos >= 4.5: r.append({"de": round(0.46 * segundos, 2), "plano": "conjunto", "a": van} if len(van) > 1 else {"de": round(0.46 * segundos, 2), "plano": "americano", "a": van[0]})
    return r


def planos(D, desde=0.0, hasta=8.0):
    """Sin que nadie pida cámara: primero todos, y luego un corro: el que esté más en medio y con más gente, y mejor de los de delante, que a los de detrás se les cruzan los otros."""
    ids = [k for k, v in D.items() if v["papel"] != "pasea"] or list(D); r = [{"de": round(desde, 2), "plano": "general", "a": ids}]; cs = [[k for k, v in D.items() if v["corro"] == c] for c in sorted({v["corro"] for v in D.values() if v["corro"] is not None})]
    if hasta - desde >= 4.5 and cs and len(ids) > max(map(len, cs)): y0 = min(D[k]["sitio"][1] for k in ids); c = min(cs, key=lambda q: abs(np.mean([D[k]["sitio"][0] for k in q])) - 0.6 * len(q) + 0.55 * (np.mean([D[k]["sitio"][1] for k in q]) - y0)); r.append({"de": round(desde + 0.54 * (hasta - desde), 2), "plano": "conjunto", "a": c})
    return r


def lado_de(rum):
    """Desde qué lado se mira a uno que va o que mira hacia `rum`, si nadie lo dice: de tres cuartos; y si se aleja, de lado, que por detrás no se le ve la cara ni lo que hace."""
    t = float(np.clip(rum * 0.55, -52, 52)) if abs(rum) <= 125 else 70.0 if rum >= 0 else -70.0; return t if abs(t) >= 10 else 12.0 if rum >= 0 else -12.0


def se_ve(lado, cosas, lejos, c, asp, alto=5.5, focal=32):
    """Qué se ve de un sitio con la cámara a ese lado de la gente, que está en `c`: ({nombre: cuántos}, si algo se pone en medio). `cosas`: [(nombre, x, y, alto, radio)…]. `lejos`: [(nombre, desde, hasta)…], el arco del horizonte que ocupa, en grados desde +x."""
    t = np.radians(lado); d = np.array([np.sin(t), -np.cos(t)]); D = alto * focal / 36 * max(1.0, asp); p = np.asarray(c, float)[:2] + d * D; an = 18 / focal * min(1.0, asp); r, tapa = {}, False
    for n, x, y, h, m in cosas:
        v = np.array([x, y]) - p; z, l = -float(v @ d), abs(float(v[0] * d[1] - v[1] * d[0]))
        if 0 < z < D + 1.5 and l < 0.12 * z + m + 0.12 * h: tapa = True
        elif 3 < z < 90 and l < 0.92 * an * z and h > 0.05 * z: r[n] = r.get(n, 0) + 1
    g, w = np.degrees(np.arctan2(-d[1], -d[0])), np.degrees(np.arctan(an)); r |= {n: 1 for n, a, b in lejos if max(min(g + w + k, b) - max(g - w + k, a) for k in (-360, 0, 360)) > 0.7 * w}; return r, tapa


def situa(pl, cosas, lejos, giros, c, asp, T, atado=False, luz=(0.643, 0.766)):
    """Los planos, con uno delante que enseña el sitio, si en los que hay no llega a verse algo de lo que se ha descrito: a la orilla del mar se mira al agua, y las palmeras y las chozas quedan a la espalda. Va desde el lado en que más se ve, y mejor con el sol detrás de la cámara que de cara.
    `giros`: {quién: hacia dónde mira}. `atado`: los planos van al compás de lo que pasa y no se corren: solo cabe si el primero es largo. `luz`: hacia dónde va."""
    if not pl or T < 5.5 or not (cosas or lejos): return pl
    hay = {}; [hay.__setitem__(q[0], hay.get(q[0], 0) + 1) for q in cosas]; hay |= {q[0]: 1 for q in lejos}; bien = lambda r: {n for n, k in r.items() if k >= min(3, hay[n])}; ya, mejor = set(), None
    for q in pl:
        if q.get("plano") in (None, "entero", "conjunto", "general", "gran_general"): ya |= bien(se_ve(q["lado"] if q.get("lado") is not None else lado_de(giros[q["a"]]) if isinstance(q.get("a"), str) and q["a"] in giros else 0.0, cosas, lejos, c, asp)[0])
    for l in LADOS:
        r, tapa = se_ve(l, cosas, lejos, c, asp, *ABIERTO); t = np.radians(l); mas = len(bien(r) - ya); nota = mas + 0.35 * len(bien(r)) + 0.25 * float(np.cos(t) * luz[1] - np.sin(t) * luz[0]) - 0.002 * abs(l)
        if mas and not tapa and (mejor is None or nota > mejor[0]): mejor = nota, l
    if not mejor: return pl
    ids = list(giros); dura = pl[1]["de"] if len(pl) > 1 else T; uno = {"de": 0.0, "plano": "general", "a": ids if len(ids) != 1 else ids[0], "lado": mejor[1], "altura": 12 if asp < 1 else 6, "alto": ABIERTO[0], "focal": ABIERTO[1], "empuje": 0.03}
    if atado: return [uno, {**pl[0], "de": round(min(2.6, 0.45 * dura), 2)}, *pl[1:]] if dura >= 4.6 else pl
    t1 = float(np.clip(0.28 * T, 2.0, 3.2)); r = [uno] + [{**q, "de": round(t1 + q["de"] * (T - t1) / T, 2)} for q in pl]
    while len(r) > 2 and T - r[-1]["de"] < 1.7: r.pop()
    return r


def dicho(D):
    """Para el informe: quiénes charlan entre ellos, quién pasea y quién mira."""
    cs = sorted({v["corro"] for v in D.values() if v["corro"] is not None}); return {"charlan": [[k for k, v in D.items() if v["corro"] == c] for c in cs], **{n: q for p, n in (("pasea", "pasean"), ("mira", "miran")) if (q := [k for k, v in D.items() if v["papel"] == p])}}
