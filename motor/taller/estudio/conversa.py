"""Los gestos de una conversación: lo que hacen las manos de quien habla o escucha, de pie o sentado a una mesa.

Es una familia como las otras (andar, trabajar, coger cosas): una tabla, y a cada gesto se le puede decir cómo. Añadir uno es una línea en `CONVERSA` y su función; los mandos, las frases (indicacion.py), el JSON (`gestos`)
y las obras (`el.gesto("gesticula", 1.0, 2.5, fuerza=0.6, mano="izquierda")`) salen solos de ahí. Los de siempre (saluda, explica, piensa, señala…) están en movimiento.py y admiten los mismos campos:

    mano       "derecha", "izquierda" o "las dos". Si la que toca está ocupada, lo hace la otra
    fuerza     de 0,2 (apenas) a 1,5 (muy expresivo); 1, lo normal
    ritmo      golpes por segundo. Sin él, van con lo que dice: en las palabras que pesan
    en         `apoya`: a qué altura, en metros, o el nombre de la mesa

Cada función da, por brazo, hacia dónde van el brazo y el antebrazo respecto al pecho (x, a su izquierda; −y, delante; z, arriba) y cuánto gira este; y si quiere, los dedos, del índice al pulgar (0, estirado; 1, sueltos; 4, cerrados).
Que ninguna mano atraviese nada lo mira después revisor.py, con las mismas reglas que a cualquier otra escena."""
import numpy as np

ESPERA = 0.55      # lo menos que hay entre un golpe de mano y el siguiente, en segundos


def _fijo(t, *v): return np.stack([np.broadcast_to(np.asarray(x, float), t.shape) for x in v], 1)


def golpes(palabras, desde=0.0, hasta=1e9):
    """Cuándo cae la mano, de lo que dice (`actuacion.palabras_de`): en las palabras que pesan, las largas y las que vienen tras una pausa, y no en todas."""
    r, fin = [], -9.0
    for w in palabras or ():
        t = float(w["ini"]); pesa = len(str(w.get("texto") or w.get("palabra") or "").strip(".,;:¿?¡!…")) >= 6 or t - fin > 0.25; fin = float(w["fin"])
        if desde <= t < hasta and pesa and (not r or t - r[-1] >= ESPERA): r.append(t)
    return r


def _late(t, d, como, tarde=0.0):
    """El compás de la mano: sube un poco antes del golpe, cae en él y se queda. De −1 a 1."""
    g = como.get("golpes"); hz = float(como.get("ritmo") or 0)
    if hz or not g: hz = hz or 1.15; n = np.arange(0.35, max(d, 0.4), 1 / hz); g = n + 0.10 * np.sin(5.1 * n)      # a ojo de buen cubero, y no como un reloj
    return sum((0.8 * np.exp(-((t - x - tarde + 0.17) / 0.10) ** 2) - np.exp(-((t - x - tarde - 0.03) / 0.09) ** 2) for x in g), 0 * t)


def _gesticula(t, d, c):
    f = c["fuerza"]; a, b = _late(t, d, c), _late(t, d, c, 0.05); o = np.sin(2 * np.pi * 0.31 * t)
    return {"R": (_fijo(t, -0.26, -0.18 - 0.05 * f * a, -1), _fijo(t, -0.10 - 0.10 * f * o, -0.95, 0.16 + 0.26 * f * a), 60, (0.5, 0.7, 0.9, 1.0, 0.6)), "L": (_fijo(t, 0.26, -0.16 - 0.04 * f * b, -1), _fijo(t, 0.12 - 0.09 * f * o, -0.95, 0.10 + 0.20 * f * b), -60, (0.6, 0.8, 0.9, 1.0, 0.6))}


def _abre(t, d, c): o = 0.05 * np.sin(2 * np.pi * 0.4 * t); return {"R": (_fijo(t, -0.34, -0.12, -1), _fijo(t, -0.52 - o, -0.80, 0.14 + o), 88, (0.1, 0.2, 0.35, 0.5, 0.2)), "L": (_fijo(t, 0.34, -0.12, -1), _fijo(t, 0.52 + o, -0.80, 0.14 + o), -88, (0.1, 0.2, 0.35, 0.5, 0.2))}


def _encoge(t, d, c): s = np.exp(-((t - 0.5 * d) / (0.28 * d)) ** 4); return {"R": (_fijo(t, -0.40, -0.10, -1), _fijo(t, -0.62, -0.62, 0.34), 92, (0.1, 0.2, 0.3, 0.45, 0.2)), "L": (_fijo(t, 0.40, -0.10, -1), _fijo(t, 0.62, -0.62, 0.34), -92, (0.1, 0.2, 0.3, 0.45, 0.2)), "hombros": 11.0 * c["fuerza"] * s}


def _pecho(t, d, c): return {"R": (_fijo(t, -0.42, -0.46, -1), _fijo(t, 0.80, -0.40, 0.52), -8, (0.45, 0.45, 0.5, 0.6, 0.4))}      # si no se sabe cómo es su cuerpo; si se sabe, `al_pecho`


def al_pecho(a, l, k, malla=None):
    """La palma en el pecho, tocándolo: dónde va la muñeca, hacia dónde los dedos, a dónde mira la palma y hacia dónde el codo. En reposo y en metros. `a`: `Cuerpo.arriba`; `malla`: los puntos del cuerpo con su ropa, para no hundirse en ella ni quedarse en el aire."""
    s = 1 if l == "L" else -1; h = np.array(a["hombro"], float); z = h[2] - 0.115 * k; x0, x1 = s * 0.075 * k, -s * 0.085 * k; alza = 0.055 * k; y0 = y1 = h[1] - 0.135 * k
    if malla is not None:
        hay = lambda x, z: (lambda q: float(np.percentile(q, 4)) if len(q) > 3 else None)(malla[(np.abs(malla[:, 0] - x) < 0.020 * k) & (np.abs(malla[:, 2] - z) < 0.035 * k)][:, 1]); X = np.linspace(x0, x1, 7); Y = [hay(x, z + alza * i / 6) for i, x in enumerate(X)]; ok = [i for i, y in enumerate(Y) if y is not None]
        if len(ok) > 2: m, b = np.polyfit(X[ok], np.array([Y[i] for i in ok]), 1); m = float(np.clip(m, -0.5, 0.5)); b = min(Y[i] - m * X[i] for i in ok); y0, y1 = m * x0 + b, m * x1 + b      # una tabla apoyada en él
    F = np.array([x1 - x0, y1 - y0, alza]); F /= np.linalg.norm(F); N = np.array([0, 1.0, 0]) - F[1] * F; N /= np.linalg.norm(N); return np.array([x0, y0, z]) - 0.026 * k * N, F, N, (0.80, -0.25, -0.75)


def _cuenta(t, d, c):
    n = 1 + np.clip(np.floor(3 * t / max(d - 0.4, 0.3)), 0, 2); s = lambda i: np.convolve(np.pad(np.where(n >= i, 0.05, 3.9), 2, "edge"), np.ones(5) / 5, "valid")      # el índice, el corazón y el anular; el pulgar sujeta lo que queda
    return {"R": (_fijo(t, -0.24, -0.34, -1), _fijo(t, -0.16, -0.60, 0.88), 4, (s(1), s(2), s(3), 3.9, 3.2))}


def _niega(t, d, c): o = np.sin(2 * np.pi * (c.get("ritmo") or 1.9) * t); return {"R": (_fijo(t, -0.26, -0.40, -1), _fijo(t, -0.12 + 0.17 * c["fuerza"] * o, -0.52, 0.95), 4, (0.05, 3.9, 3.9, 3.9, 3.2))}


def _para(t, d, c): return {"R": (_fijo(t, -0.26, -0.72, -0.62), _fijo(t, -0.04, -0.72, 0.72), 4, (0.05, 0.05, 0.1, 0.15, 0.2))}


# `dicen`: en una frase, qué lo pide (indicacion.py); las formas de un verbo se escriben enteras. `cosa`: lo hace con lo que lleva en la mano (agarrado.py)
CONVERSA = {
    "gesticula": dict(f=_gesticula, dicen=("gesticular",), otras="mueven? las manos"),
    "abre_las_manos": dict(f=_abre, otras="abren? las manos|abren? los brazos|ensenan? las palmas"),
    "encoge_los_hombros": dict(f=_encoge, otras="se encogen? de hombros|encogen? los hombros|encogiendose de hombros"),
    "mano_al_pecho": dict(f=_pecho, otras="se llevan? (?:la|una) mano al (?:pecho|corazon)|con la mano en el (?:pecho|corazon)"),
    "cuenta_con_los_dedos": dict(f=_cuenta, otras="cuentan? con los dedos|enumeran?|enumerando"),
    "niega": dict(f=_niega, otras="niegan? con (?:el dedo|la mano)|dicen? que no con (?:el dedo|la mano)"),
    "para": dict(f=_para, otras="hacen? (?:la )?senal de (?:alto|parar)|piden? calma|levantan? la palma"),
    "apoya": dict(f=None, otras="apoyan? las manos|se apoyan? en (?:la mesa|el mostrador|la barra)|con las manos (?:apoyadas )?(?:en|sobre) la mesa"),
    "muestra": dict(f=None, cosa=True, otras="")}
DEL_JSON = {"gesticular": "gesticula", "gesticulando": "gesticula", "encogerse_de_hombros": "encoge_los_hombros", "abrir_las_manos": "abre_las_manos", "contar_con_los_dedos": "cuenta_con_los_dedos", "negar": "niega", "apoyar_las_manos": "apoya", "manos_apoyadas": "apoya", "mostrar": "muestra", "sostener_y_hablar": "muestra"}      # como acción del JSON


# ---- las manos en la mesa
# Cómo las tiene quien está sentado a una y no hace otra cosa. Medidas sobre la piel de verdad, para que ni la mesa ni una mano atraviesen a la otra (el dueño pasó fotos de cada una el 30-12-2026: planas y estiradas, iguales en todos, no las tiene nadie).
# De cada mano, con 1,70 m de alto: la muñeca (a su izquierda, −delante, sobre la mesa), hacia dónde van los dedos, a dónde mira la palma y, del índice al pulgar, los grados de cada dedo: (nudillo, separado, el de en medio, el de la punta)
EN_LA_MESA = {
    "juntas": {"R": ((-0.0649, 0.0001, 0.0355), (0.715, -0.687, 0.113), (0.589, 0.06, -0.798), ((44.8, 0.8, 55.1, 28), (49.1, 0.2, 58.5, 28.9), (55.4, -0.2, 64.9, 31.6), (65.3, -0.8, 68.5, 32.5), (8.2, 0, 22.1, 22.1))), "L": ((0.0831, -0.0341, 0.0749), (-0.888, -0.428, 0.142), (-0.518, 0.04, -0.853), ((24.2, 1.5, 32.4, 17.1), (28.7, 0.5, 35.5, 17.1), (29.1, -0.5, 36.4, 15.8), (35.5, -1.5, 42, 17.4), (8.2, 0, 15.7, 15.8)))},      # una sobre la otra
    "entrelazadas": {"R": ((-0.0831, 0.0039, 0.0356), (0.406, -0.842, 0.354), (0.908, 0.414, -0.057), ((8.7, -1.9, 10.8, 29.8), (6.5, -0.1, 9.7, 29.8), (0.8, -1.7, 13.9, 29.8), (-0.3, 3.9, 17.9, 29.8), (-0.4, 12.3, 9.6, 10))), "L": ((0.0831, -0.0026, 0.022), (-0.406, -0.842, 0.354), (-0.908, 0.414, -0.057), ((8.7, -1.9, 10.8, 29.8), (6.5, -0.1, 9.7, 29.8), (0.8, -1.7, 13.9, 29.8), (-0.3, 3.9, 17.9, 29.8), (-0.4, 12.3, 9.6, 10)))},
    "sueltas": {"R": ((-0.1159, -0.0004, 0.0374), (0.5, -0.857, 0.072), (0.565, -0.06, -0.818), ((46.5, 0.8, 58.3, 31.8), (53.1, 0.2, 65.2, 33.5), (58.3, -0.2, 69.8, 33.9), (71.3, -0.8, 75.1, 34.7), (8.7, 0, 20.4, 22.2))), "L": ((0.1252, -0.0205, 0.0322), (-0.543, -0.794, 0.258), (-0.363, -0.219, -0.907), ((22.6, 3, 33.5, 19.7), (20.6, 1, 35.1, 19.5), (15.8, -1, 30.8, 15.7), (29.3, -3, 46.9, 24.1), (5.8, 6, 6.9, 11.7)))},      # curvadas, cada una por su lado
    "planas": {l: ((s * 0.125, 0.0, 0.0275), (-0.55 * s, -0.83, 0.0), (0, 0, -1.0), ((0, 0, -17, -15), (0, 0, -17, -15), (0, 0, -8, -16), (0, 0, -13, -15), (35, -10, 0, 0))) for l, s in (("R", -1), ("L", 1))}}      # las palmas puestas: quien se inclina, o se dispone a levantarse
SE_DICE = {"cruzadas": "juntas", "una sobre otra": "juntas", "recogidas": "juntas", "entrecruzadas": "entrelazadas", "relajadas": "sueltas", "apoyadas": "sueltas", "abiertas": "planas", "palmas": "planas"}
LEJOS = 0.40      # de la cadera a las muñecas, hacia delante


def en_la_mesa(pide=None, semilla=0, ocupadas=False):
    """Cómo pone las manos en la mesa esa persona: {lado: (muñeca, dedos, palma, {dedo: nudillos (3, 2), en grados})}. Lo que se pida, o la suya: cada uno tiene su manera. `ocupadas`: coge algo o gesticula, y entonces no las tiene cogidas una con otra."""
    az = np.random.default_rng(int(semilla) + 877); n = SE_DICE.get(str(pide or "").strip().lower(), pide)
    if pide and n not in EN_LA_MESA: raise ValueError(f"no sé poner las manos «{pide}»; hay: {', '.join(EN_LA_MESA)}")
    n = n or str(az.choice(["sueltas", "planas"], p=[0.85, 0.15]) if ocupadas else az.choice(["juntas", "entrelazadas", "sueltas", "planas"], p=[0.34, 0.24, 0.34, 0.08])); zurda = az.random() < 0.4; r = {}      # la que queda encima, la una o la otra
    for l, s in (("L", 1), ("R", -1)):
        W, F, N, D = EN_LA_MESA[n]["LR"["RL".index(l)] if zurda else l]; e = np.array([-1.0 if zurda else 1.0, 1, 1]); r[l] = (np.array(W) * e, np.array(F) * e, np.array(N) * e, {d: np.array([(a, s * b), (p, 0), (q, 0)], float) for d, (a, b, p, q) in zip(("f_index", "f_middle", "f_ring", "f_pinky", "thumb"), D)})
    return n, r


def como(resto):
    """Lo que acompaña a un gesto en su lista: nada, un punto al que señalar, o sus campos. Devuelve siempre los campos."""
    x = resto[0] if resto else None; r = dict(x) if isinstance(x, dict) else {"a": x} if x is not None else {}; r["fuerza"] = float(np.clip(r.get("fuerza", 1.0), 0.2, 1.5)); m = str(r.get("mano") or "").lower(); r["mano"] = "L" if m.startswith(("izq", "l")) and not m.startswith("las") else "R" if m.startswith(("der", "r")) else "LR" if m else None; return r


def espejo(x): a, b, tw, *de = x; return (a * [-1, 1, 1], b * [-1, 1, 1], -tw, *de)


def que_mano(G, c, ocupadas=()):
    """Con qué manos lo hace: las que pida, y si están ocupadas, la que quede libre. `G`: lo que da el gesto, por brazo."""
    manos = {l: x for l, x in G.items() if l in ("L", "R")}; resto = {k: x for k, x in G.items() if k not in manos}; una = manos.get("R") or espejo(manos["L"]); quiere = c.get("mano") or ("LR" if len(manos) > 1 else next(iter(manos))); libres = [l for l in quiere if l not in ocupadas] or [l for l in "RL" if l not in ocupadas][:1]
    return {**{l: manos[l] if l in manos else una if l == "R" else espejo(una) for l in libres}, **resto}


def lleva_al_hablar(t, gestos, palabras=()):
    """Lo que se mueve la cosa que tiene en la mano quien la enseña mientras habla (`muestra`): (metros (n, 3), en los ejes de quien la lleva; grados que se ladea). Sube un poco, se adelanta y marca lo que dice."""
    P, g = np.zeros((len(t), 3)), np.zeros(len(t)); suave = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))
    for nom, t0, dur, *res in gestos:
        if nom != "muestra": continue
        c = como(res); c.setdefault("golpes", [x - t0 for x in golpes(palabras, t0, t0 + dur)]); en = suave(t0, t0 + 0.45, t) * suave(t0 + dur, t0 + dur - 0.45, t); z = _late(t - t0, dur, c); P += (en * min(c["fuerza"], 1.2))[:, None] * np.stack([0 * t, -0.02 - 0.008 * z, 0.17 + 0.016 * z], 1); g += en * c["fuerza"] * (4.0 * z)
    return P, g
