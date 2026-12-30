"""El sitio que describe `lugares.py`, montado: su relieve, lo que crece, lo que hay construido y lo que asoma en el horizonte.

No sabe de playas ni de desiertos: sabe hacer crecer una planta (los árboles y los arbustos, en `arboles.py`), levantar unos muros con un tejado, un terreno que ondula y unas cumbres a lo lejos, con las medidas que traiga cada pieza. `piensa` elige dónde va cada
cosa (nunca en el agua, ni encima de nadie, ni delante de la cámara) antes de que haya suelo, para que se allane donde toca; `monta` las pone cuando ya se sabe a qué altura está. Todo sale de la semilla de la escena, y cada planta es una
copia de unas pocas mallas: se mueven y se cambian una a una en el .blend."""
import bpy
import numpy as np

import arboles as AB
import generadores as GE
import lugares as LU
from clima import LADO, rejilla
from comun import coords, lineal, malla, nodos, objeto
from formas import bulto, caja, cilindro, material, perfil, tubo

VARIANTES = 3           # de cada planta: las demás son copias suyas, giradas y con otro tamaño
CERCA = 18.0            # hasta estos metros de la cámara, una planta lleva todas sus hojas; más allá, la mitad y algo más grandes, que no se nota
TOPE = 170              # copias de una planta grande, como mucho; las matas y las flores van con Geometry Nodes y no cuentan
MENUDAS = {"mata", "flor", "hojarasca"}


def suave(a, b, x): u = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)


# ---- el terreno
def camino(D, S, gente=(), dura=8.0):
    """El camino de un sitio, si lo tiene: pasa por donde va la gente y en su dirección, recto mientras se la ve andar, y más allá serpentea. `gente`: [(x, y, hacia dónde anda, en grados, o None si no anda, y a cuánto)…]. Devuelve cuánto camino hay en cada punto,
    f(X, Y) de 0 a 1, y de qué es; y apunta su sitio como ocupado, que no crezca ni se construya nada en él. El JSON puede decir `hacia` (grados), `por` ([x, y]) y `ancho` (metros)."""
    q = (D or {}).get("camino")
    if not q: return None
    van = [g for g in gente if g[2] is not None]; h = np.radians(float(q["hacia"]) if q.get("hacia") is not None else van[0][2] if van else 62.0); d = np.array([np.sin(h), -np.cos(h)]); u = np.array([-d[1], d[0]]); en = np.array([g[:2] for g in van or gente] or [(0.0, 0.0)], float); c = np.array(q["por"], float) if q.get("por") else en.mean(0); lado = (en - c) @ u
    an = max(float(q.get("ancho") or LU.CAMINOS[q["que"]]["ancho"]), 0.9 + float(np.ptp(lado)) if len(van) > 1 else 0.0); recto = max([3.5, *(0.5 * dura * g[3] + 1.0 for g in van)]); f1, f2 = np.random.default_rng(int(1000 * getattr(S, "sol", 30)) + len(gente)).uniform(0, 6.28, 2)
    if q.get("aparte") and not van: c = c + u * (0.5 * an + 1.3) * (1.0 if u[1] >= 0 else -1.0)      # «junto al camino»: por detrás de ellos
    va = lambda s: suave(recto, recto + 11.0, np.abs(s)) * (2.7 * np.sin(s / 11.0 + f1) + 1.1 * np.sin(s / 5.1 + f2))
    def f(X, Y): X, Y = np.asarray(X, float) - c[0], np.asarray(Y, float) - c[1]; s = X * d[0] + Y * d[1]; a = 0.5 * an * (1 + 0.10 * np.sin(s / 1.9 + f2) + 0.07 * np.sin(s / 0.83 + f1)); return suave(a + 0.16, a - 0.12, np.abs(X * u[0] + Y * u[1] - va(s)))
    s = np.arange(-40.0, 40.1, 0.8); S.sitios.c += [(float(x), float(y), 0.5 * an + 0.30) for x, y in c + s[:, None] * d + va(s)[:, None] * u]; return f, q.get("de") or "tierra_batida"


def relieve(D, semilla):
    """Cuánto sube el suelo en cada punto de un sitio descrito: sus dunas o sus lomas, si las tiene, y a lo lejos unas lomas muy tendidas, para que el horizonte no sea una raya. Alrededor de la acción no sube nada: ahí se pisa.
    Lo devuelto se llama con (X, Y, natural): en una plaza o en una calle el suelo no ondula."""
    q = (D or {}).get("relieve"); d = {**LU.RELIEVES[q["que"]], **{k: float(v) for k, v in q.items() if k in ("alto", "ancho", "cresta")}} if q else None
    tendidas = lambda X, Y: 2.2 * suave(16.0, 46.0, np.hypot(X, Y)) * (0.5 + 0.5 * GE.fractal(np.asarray(X, float), np.asarray(Y, float), 40.0, 3, semilla + 9))
    if not d: return lambda X, Y, natural=True: tendidas(X, Y) if natural else np.zeros_like(np.asarray(X, float))
    if not d["alto"]: return lambda X, Y, natural=True: np.zeros_like(np.asarray(X, float))      # ha pedido un llano
    az = np.random.default_rng(semilla + 11); a, H, L, c = az.uniform(-0.5, 0.5), d["alto"] * q.get("talla", 1.0), d["ancho"], d["cresta"]
    def f(X, Y, natural=True):
        X, Y = np.asarray(X, float), np.asarray(Y, float); u = (X * np.sin(a) + Y * np.cos(a)) / L + 0.55 * GE.ruido2(X / (1.7 * L), Y / (1.7 * L), semilla + 3); s = u - np.floor(u); filo = np.where(s < 0.68, suave(0, 0.68, s), suave(1.0, 0.68, s)); loma = 0.5 + 0.5 * GE.fractal(X, Y, L, 4, semilla + 5)
        return H * (c * filo * (0.45 + 0.55 * suave(-0.6, 0.6, GE.ruido2(X / (1.3 * L) + 9.0, Y / (2.6 * L), semilla + 7))) + (1 - c) * loma) * suave(7.0, 0.55 * L + 12.0, np.hypot(X, Y))
    return f


def _bruma(nombre, color, cuanto, nieve=None, piedra=0.0):
    """Lo que está lejos se ve más claro y más azul: el color, mezclado con el del aire. `nieve`: desde qué altura. `piedra`: metros de relieve menudo, que la malla no tiene."""
    m = bpy.data.materials.get(nombre)
    if m: return m
    m = material(nombre, color, 1.0); t = m.node_tree; n = nodos(t); b = t.nodes["Principled BSDF"]; g = n("ShaderNodeNewGeometry").outputs; r = n("ShaderNodeTexNoise", _ent={"Vector": g["Position"], "Scale": 0.02, "Detail": 7.0}).outputs[0]; mez = lambda f, x, y: n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": f, 6: x, 7: y}).outputs[2]; ram = lambda x, p, q: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": x, "From Min": p, "From Max": q}).outputs[0]
    c = mez(ram(r, 0.35, 0.65), lineal(color), tuple(0.62 * v for v in lineal(color)[:3]) + (1.0,)); z = n("ShaderNodeSeparateXYZ", _ent={"Vector": g["Position"]}).outputs["Z"]; pend = n("ShaderNodeSeparateXYZ", _ent={"Vector": g["Normal"]}).outputs["Z"]
    if nieve is not None: c = mez(n("ShaderNodeMath", operation="MULTIPLY", _ent={0: ram(n("ShaderNodeMath", operation="MULTIPLY_ADD", _ent={0: r, 1: 0.5 * nieve, 2: z}).outputs[0], nieve * 1.10, nieve * 1.32), 1: ram(pend, 0.35, 0.60)}).outputs[0], c, lineal("#eef2f6"))
    if piedra: ru = lambda e, d: n("ShaderNodeTexNoise", _ent={"Vector": g["Position"], "Scale": e, "Detail": d, "Roughness": 0.68}).outputs[0]; t.links.new(n("ShaderNodeBump", _ent={"Strength": 0.9, "Distance": piedra, "Height": n("ShaderNodeMath", operation="ADD", _ent={0: ru(0.018, 9.0), 1: ru(0.006, 5.0)}).outputs[0]}).outputs[0], b.inputs["Normal"])
    t.links.new(mez(cuanto, c, lineal("#a9bfd0")), b.inputs["Base Color"]); b.inputs["Specular IOR Level"].default_value = 0.0; return m


ARCO = {"fondo": (25, 155), "izquierda": (95, 205), "derecha": (-25, 85), "lados": (-35, 45), "alrededor": (0, 360), "cerca": (25, 155)}      # hacia dónde cae cada sitio, en grados: 0, a la derecha; 90, al fondo


def _arco(q, mar):
    """Hacia dónde cae lo que asoma a lo lejos. Con el mar delante va por la costa, a los lados y a la espalda; las islas, no."""
    return {"derecha": (-75, 22), "izquierda": (158, 255)}.get(q.get("donde"), (158, 382)) if mar and q["que"] != "islas" else ARCO.get(q.get("donde"), ARCO["fondo"])


def _horizonte(q, i, D, col, S, semilla, mar):
    """Unas cumbres (o lomas, islas, una fila de árboles, una ciudad) a su distancia: un trozo de corona con su perfil. Con el mar delante van por la costa, a los lados y a la espalda."""
    d = LU.FONDOS[q["que"]]; a, b = _arco(q, mar); az = np.random.default_rng(semilla + 31 * i + 5); R, H = float(q.get("lejos", d["lejos"])), float(q.get("alto", d["alto"])) * q.get("talla", 1.0); isla = q["que"] == "islas"; otra = _otra(S)
    if otra is not None: R = max(R, 1.15 * otra.lejos + 30.0)      # detrás del lago, no dentro
    if q["que"] == "ciudad": n = int(34 * q.get("mas", 1.0)); an = np.radians(az.uniform(a, b, n)); r = R * az.uniform(0.8, 1.5, n); return _ciudad(col, r * np.cos(an), r * np.sin(an), H, az)
    sierra = d["pico"] > 0.6; N, K = (int(abs(b - a) * 4.4) + 8, 64) if sierra else (int(abs(b - a) * 2.2) + 8, 22); th, u = np.radians(np.linspace(a, b, N)), np.linspace(0, 1, K); T, U = np.meshgrid(th, u); ra = R * (1 + 0.75 * U); X, Y = ra * np.cos(T), ra * np.sin(T); s0 = semilla + 17 * i
    if sierra: w = 0.075 * R; Xt, Yt = X + w * GE.fractal(X, Y, 0.30 * R, 4, s0 + 51), Y + w * GE.fractal(X, Y, 0.30 * R, 4, s0 + 52); f = GE.fractal(Xt, Yt, 0.46 * R, 7, s0, True); f = np.clip((f - np.quantile(f, 0.02)) / np.ptp(f), 0, 1); f = f * (0.86 + 0.14 * GE.fractal(Xt, Yt, 0.085 * R, 5, s0 + 53, True))      # crestas que se tuercen y se parten, y barrancos que bajan de ellas
    else: f = GE.fractal(X, Y, 0.42 * R, 6, s0); f = (f - f.min()) / np.ptp(f)
    borde = suave(0, 0.10, np.linspace(0, 1, N)) * suave(1.0, 0.90, np.linspace(0, 1, N)) if b - a < 359 else np.ones(N); Z = H * (0.25 + 0.75 * f ** (1 + d["pico"])) * np.sin(np.pi * np.clip(U * 0.85 + 0.02, 0, 1)) ** 0.8 * borde
    if isla: ce = np.linspace(a, b, 5)[1:-1] + az.uniform(-9, 9, 3); an = az.uniform(4, 9, 3); Z = Z * np.max([np.exp(-((np.degrees(T) - c) / w) ** 2) * v for c, w, v in zip(ce, an, az.uniform(0.5, 1.0, 3))], axis=0) - 1.5
    Z[0] = np.minimum(Z[0], -6.0)                                # el pie, bajo tierra: si no, entre el suelo y las lomas se ve lo que no hay
    nv = getattr(S, "que_suelo", None) == "nieve"; base = min(0.0, S.alto(0.0, -40.0)) - 2.0 if not mar else S.parajes[0].nv - 2.0 if S.parajes else -2.0; o = malla(q["que"].capitalize(), np.stack([X, Y, Z + base], -1).reshape(-1, 3), [(j * N + k, j * N + k + 1, (j + 1) * N + k + 1, (j + 1) * N + k) for j in range(K - 1) for k in range(N - 1)], col, mats=[_bruma(f"A lo lejos: {q['que']}{' en un campo de nieve' if nv else ' con nieve' if q.get('nevada') else ''}", q.get("color") or (d["color"] if not nv or sierra else "#93a09b" if q["que"] == "arboles" else "#e3eaf1"), float(np.clip((0.12 if sierra else 0.22) + R / 2400, 0.2, 0.62)), 0.08 * H if nv and sierra else 0.36 * H if q.get("nevada") and not nv else None, 0.05 * H if sierra else 0.0)]); return o


def _ciudad(col, xs, ys, H, az):
    """Edificios lejanos: cajas de alturas distintas, con sus ventanas en el material."""
    m = [GE._fachada(f"Fachada lejana {i}", c, 0.35) for i, c in enumerate(("#8d979c", "#a39c8e", "#76838b", "#9aa3a8"))]
    for i, (x, y) in enumerate(zip(xs, ys)): h = H * az.uniform(0.25, 1.0) ** 1.4; w = az.uniform(14, 30); caja(f"Edificio lejano {i}", col, (w, w * az.uniform(0.7, 1.1), h), (x, y, h / 2 - 1), m[i % 4], (0, 0, az.uniform(-20, 20)), 0)


CUESTA = 45.0, 75.0     # desde dónde y hasta dónde baja el suelo que se detalla (`clima.LADO`) a la altura de la llanura


def _lejos(S, x=None, y=None):
    """A qué altura sigue el suelo más allá de lo que se detalla: la de la llanura; o, en un punto, la que tiene ahí la cuesta que lleva a ella."""
    z0 = float(min(S.alto(0.0, -44.0), S.alto(20.0, -40.0), S.alto(-20.0, -40.0))) - 0.25; m = 0.0 if x is None else float(max(abs(x), abs(y)))
    if x is None or not getattr(S, "cuesta", False): return z0
    k = min(1.0, CUESTA[0] / max(m, 1e-6)); s = float(suave(*CUESTA, m)); return float(S.alto(x * k, y * k)) * (1 - s) + z0 * s


def _terreno(col): return next((o for o in reversed(col.objects[:]) if o.name.startswith("Suelo") and o.type == "MESH" and len(o.data.vertices) == len(rejilla()) ** 2), None)      # el de `clima.suelo`; donde el agua trae el suyo, no hay


def _llanura(col, S, color, mar):
    """El suelo, más allá de lo que se detalla: hasta el horizonte. `color`: los dos que tiene."""
    if mar: return _tierra_adentro(col, S, color[0])
    z0 = _lejos(S); N = len(rejilla()); o = _terreno(col)
    if o is not None:                                          # sale del borde mismo del terreno, punto con punto: si empezara por su cuenta, donde una duna baja más que ella se le vería el canto, negro
        i = np.arange(N); en = np.r_[i[:-1], i[:-1] * N + N - 1, (N - 1) * N + i[:0:-1], i[:0:-1] * N, 0]; B = coords(o.data.vertices)[en]; r = np.r_[45, 47, 50, 54, 59, 65, 70, CUESTA[1], 90, 160, 320, 700, 1500, 3200] / LADO; s = suave(*CUESTA, r * LADO); P = [(x * k, y * k, z * (1 - w) + z0 * w) for k, w in zip(r, s) for x, y, z in B]; n = len(B)
    else: r = np.array([40.0, 58.0, 90, 160, 320, 700, 1500, 3200]); A = np.radians(np.linspace(0, 360, 97)); P = [(x * np.cos(a), x * np.sin(a), z0 if x > 40 else z0 - 0.3) for x in r for a in A]; n = len(A)
    return malla("Llanura", P, [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(len(r) - 1) for i in range(n - 1)], col, mats=[_campo_lejano(*color)])


def _campo_lejano(uno, otro):
    """El color de un campo visto de lejos: a manchas de los dos que tiene de cerca, y más del color del aire cuanto más allá."""
    m = material("Lejos", uno, 1.0); t = m.node_tree; n = nodos(t); b = t.nodes["Principled BSDF"]; b.inputs["Specular IOR Level"].default_value = 0.0; p = n("ShaderNodeNewGeometry").outputs["Position"]; mez = lambda f, x, y: n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": f, 6: x, 7: y}).outputs[2]
    ram = lambda x, a, c, h: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": x, "From Min": a, "From Max": c, "To Max": h}).outputs[0]; r = n("ShaderNodeTexNoise", _ent={"Vector": p, "Scale": 0.09, "Detail": 7.0}).outputs[0]; lejos = n("ShaderNodeVectorMath", operation="LENGTH", _ent={0: p}).outputs["Value"]
    t.links.new(mez(ram(lejos, 40.0, 1500.0, 0.62), mez(ram(r, 0.36, 0.66, 0.75), lineal(uno), lineal(otro)), lineal("#a9bfd0")), b.inputs["Base Color"]); return m


def _tierra_adentro(col, S, color):
    """Detrás de una playa: la arena se va acabando a manchas y empieza la hierba, hasta el horizonte. La costa sigue recta a los lados."""
    lejos = lambda a, b, p: np.r_[np.arange(a, b, p), b + np.geomspace(6, 2600, 16)]; xs = lejos(0, 96, 3.0); xs = np.r_[-xs[:0:-1], xs]; ys = np.r_[np.arange(34, -70, -3.0), -70 - np.geomspace(6, 2600, 16)]; X, Y = np.meshgrid(xs, ys); A_ = S.parajes[0]; v = suave(-15.0, -34.0, Y + 9.0 * GE.fractal(X, Y, 26.0, 4, A_.semilla + 5)); Z = np.asarray(A_.suelo(X, np.maximum(Y, -95.0)), float) - 0.30 + 0.62 * v + 1.4 * suave(-60, -240, Y) * (1 + GE.fractal(X, Y, 90.0, 3, A_.semilla + 6)); n = len(xs)
    o = malla("Tierra adentro", np.stack([X, Y, Z], -1).reshape(-1, 3), [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(len(ys) - 1) for i in range(n - 1)], col); a = o.data.attributes.new("verde", "FLOAT", "POINT"); a.data.foreach_set("value", v.astype(np.float32).ravel()); m = material("Tierra adentro", color, 1.0); t = m.node_tree; k = nodos(t); b = t.nodes["Principled BSDF"]; b.inputs["Specular IOR Level"].default_value = 0.0; co = k("ShaderNodeNewGeometry").outputs["Position"]; r = lambda e: k("ShaderNodeTexNoise", _ent={"Vector": co, "Scale": e, "Detail": 6.0}).outputs[0]; mez = lambda f, x, y: k("ShaderNodeMix", data_type="RGBA", _ent={"Factor": f, 6: x, 7: y}).outputs[2]
    ve = k("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": k("ShaderNodeMath", operation="ADD", _ent={0: k("ShaderNodeAttribute", attribute_name="verde").outputs["Fac"], 1: k("ShaderNodeMath", operation="MULTIPLY_ADD", _ent={0: r(0.35), 1: 0.9, 2: -0.45}).outputs[0]}).outputs[0], "From Min": 0.42, "From Max": 0.62}).outputs[0]; t.links.new(mez(ve, lineal(color), mez(r(0.12), lineal("#59683a"), lineal("#8a8a52"))), b.inputs["Base Color"]); o.data.materials.append(m); return o


CESPED = ((0.065, 13, ("#6a8c3a", "#7f9c46"), 150.0, (0.7, 1.25)),)      # alto, briznas de cada mata, colores, matas por metro cuadrado y cuánto cambian de tamaño
BAJA = (0.045, 13, ("#6a8c3a", "#7f9c46"), 230.0, (0.7, 1.2))      # la de donde se trabaja: se ve lo que se hace, y no es un corro pelado
PRADO = ((0.15, 16, ("#6f8f3c", "#8a9a4a"), 52.0, (0.6, 1.4)), (0.36, 22, ("#7f9a45", "#a39a55"), 5.0, (0.6, 1.3)))


def hierba(col, az, alto, caja, donde=None, S=None, cuanto=1.0, corta=False):
    """La hierba de un suelo verde, brizna a brizna, en `caja` (x0, x1, y0, y1). Hacia los bordes se va aclarando hasta que solo queda el color del suelo, y no se ve dónde acaba. `alto(X, Y)`: el suelo; `donde(X, Y)`: de 0 a 1, cuánta hay en cada punto.
    Donde hay algo puesto (`S.sin_hierba`), ninguna; y donde se cava (`S.hierba_baja`), corta, que la tierra al moverse se la va llevando (tierra.siega)."""
    from ribera import _emisor
    x0, x1, y0, y1 = caja; p = 0.16; x, y = np.arange(x0, x1, p), np.arange(y0, y1, p); X, Y = np.meshgrid(x, y); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; m = max(abs(x1 - x0), 1) / 2, max(abs(y1 - y0), 1) / 2; e = np.maximum(np.abs(X - cx) / m[0], np.abs(Y - cy) / m[1]) + 0.22 * GE.fractal(X, Y, 3.4, 3, 41); hay = suave(0.98, 0.50, e) * (1.0 if donde is None else np.asarray(donde(X, Y), float)); Z = np.asarray(alto(X, Y), float); van = []
    for a, b, r in getattr(S, "sin_hierba", ()): hay = hay * suave(0.85 * r, 1.10 * r, np.hypot(X - a, Y - b))
    baja = 1.0 - np.prod([suave(0.85 * r, 1.10 * r, np.hypot(X - a, Y - b)) for a, b, r in getattr(S, "hierba_baja", ())], axis=0); todas = hay
    for i, (h, br, cual, d, es) in enumerate((*(CESPED if corta else PRADO), *([BAJA] if np.any(baja) else []))):
        q_ = (h, br) == BAJA[:2]; hay = todas * (baja if q_ else 1.0 - baja)
        if not (o := _emisor(f"Donde hay hierba {i + 1}", x, y, Z - 0.004, hay > 0.03, col)): continue
        q = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", q); a = o.data.attributes.new("cuanto", "FLOAT", "POINT"); a.data.foreach_set("value", hay[np.round((q[1::3] - y0) / p).astype(int).clip(0, len(y) - 1), np.round((q[::3] - x0) / p).astype(int).clip(0, len(x) - 1)].astype(np.float32)); GE.reparte(o, GE.mata(col, f"Mata de hierba {i + 1}", h, br, cual, az), d * cuanto, es, junto=False, semilla=20 + i); o.name = "Hierba baja" if q_ else f"Hierba {i + 1}"; van.append(o)
    return van


# ---- lo que crece: cada forma, una malla con el origen en el suelo
def _corteza(nombre, color, escala=20): return material(nombre, color, 0.95, relieve=0.8, escala=escala)


def _hoja(nombre, color, rugosa=0.5):
    """Una hoja deja pasar la luz: por detrás del sol se ve más clara, no negra."""
    m = bpy.data.materials.get(nombre)
    if m: return m
    m = material(nombre, color, rugosa); t = m.node_tree; n = nodos(t); b = t.nodes["Principled BSDF"]; c = n("ShaderNodeHueSaturation", _ent={"Value": n("ShaderNodeMapRange", _ent={"Value": n("ShaderNodeObjectInfo").outputs["Random"], "To Min": 0.75, "To Max": 1.25}).outputs[0], "Color": lineal(color)}).outputs[0]; t.links.new(c, b.inputs["Base Color"]); tr = n("ShaderNodeBsdfTranslucent", _ent={"Color": c}); mx = n("ShaderNodeMixShader", _ent={0: 0.32, 1: b.outputs[0], 2: tr.outputs[0]}); t.links.new(mx.outputs[0], t.nodes["Material Output"].inputs["Surface"]); m["hoja"] = True; return m


def _frondas(c, hojas, foliolo, M, az):
    """Hojas largas que salen de `c`: un nervio que se arquea por su peso y foliolos a los dos lados. `hojas`: [(hacia dónde, cuánto se levanta, cuánto se vence, su largo)…], en radianes; `foliolo(s)`: lo que mide el de cada altura."""
    vs, fs = [], []
    for a, e, cae, L in hojas:
        s = np.linspace(0, 1, M + 1); el = e - cae * s ** 1.5; dr = L / M; ho, z = np.cumsum(np.cos(el)) * dr, np.cumsum(np.sin(el)) * dr; d = np.array([np.cos(a), np.sin(a)]); la = np.array([-d[1], d[0], 0.0]); q = np.stack([c[0] + ho * d[0], c[1] + ho * d[1], c[2] + z], 1); T = np.stack([np.cos(el) * d[0], np.cos(el) * d[1], np.sin(el)], 1); up = np.cross(T, la); k_ = L / 2.5
        for j in range(2, M + 1):
            w = foliolo(s[j]) * L
            for k in (-1, 1):
                dd = la * k * 0.80 + T[j] * 0.52 - np.array([0, 0, 0.30]) + up[j] * 0.10 * az.normal(); dd /= np.linalg.norm(dd); m = q[j] + dd * w * 0.55 + [0, 0, -0.02 * w]; f = q[j] + dd * w + [0, 0, -0.22 * w]; an = T[j] * 0.021 * k_ * 24 / M; b = len(vs); vs += [q[j] - an, q[j] + an, m - an * 1.1, m + an * 1.1, f]; fs += [(b, b + 1, b + 3, b + 2), (b + 2, b + 3, b + 4)]
        b = len(vs); gr = np.linspace(0.026, 0.005, M + 1)[:, None] * k_; vs += list(q + la * gr) + list(q - la * gr) + list(q - up * gr); k = M + 1; fs += [(b + x, b + x + 1, b + k + x + 1, b + k + x) for x in range(M)] + [(b + x, b + 2 * k + x, b + 2 * k + x + 1, b + x + 1) for x in range(M)] + [(b + k + x, b + k + x + 1, b + 2 * k + x + 1, b + 2 * k + x) for x in range(M)]
    return vs, fs


def palma(col, alto, color, az):
    """Un tronco fino que se tuerce, y arriba un penacho de hojas largas."""
    t = np.linspace(0, 1, 15); g = az.uniform(0, 6.28); inc = az.uniform(0.04, 0.20) * alto; p = np.stack([inc * t ** 1.7 * np.cos(g), inc * t ** 1.7 * np.sin(g), alto * t - 0.15], 1); r = 0.018 * alto * (1 - 0.42 * t) + 0.07 * np.exp(-t * 14) + 0.030 * np.exp(-((t - 1) * 12) ** 2); tr = tubo("t", col, p, r, _corteza("Corteza de palma", "#8b7a62", 9), 12); c = p[-1]; n = int(az.integers(19, 26)); M = 26
    h = malla("h", *_frondas(c, [(i * 2.399 + az.uniform(-0.2, 0.2), np.radians(np.interp(i / n, [0, 1], [74, -28]) + az.uniform(-8, 8)), np.radians(78), az.uniform(2.1, 2.9) * (0.75 + 0.05 * min(alto, 8))) for i in range(n)], lambda s: 0.248 * np.sin(np.pi * min(1.0, 0.10 + 0.86 * s)) ** 0.7, M, az), col, mats=[_hoja("Hoja de palma " + color, color, 0.42)]); os = [tr, h]
    for i in range(int(az.integers(0, 6))): a = az.uniform(0, 6.28); os.append(bulto("coco", col, 0.12, (c[0] + 0.20 * np.cos(a), c[1] + 0.20 * np.sin(a), c[2] - 0.12 - 0.08 * az.random()), material("Coco", "#6b5a32", 0.7), az, 0.03, sub=2))
    return GE.junta("Palma", col, os)


def helecho(col, alto, color, az):
    """Un corro de hojas que salen del suelo y se arquean."""
    n = int(az.integers(10, 16)); return malla("Helecho", *_frondas((0, 0, -0.02), [(i * 2.399 + az.uniform(-0.3, 0.3), np.radians(az.uniform(52, 80)), np.radians(az.uniform(70, 115)), alto * az.uniform(1.0, 1.45)) for i in range(n)], lambda s: 0.26 * min(1.0, 0.25 + 4.2 * s) * (1.02 - s) ** 0.85, 30, az), col, mats=[_hoja("Hoja de helecho " + color, color, 0.55)])


def hojarasca(col, alto, color, az):
    """Un puñado de hojas caídas, cada una como ha quedado."""
    c = lineal(color)[:3]; vs, fs, ix = [], [], []; tonos = [_hoja(f"Hoja caída {k}", "#%02x%02x%02x" % tuple(int(255 * min(1.0, max(0.0, v * q) ** (1 / 2.2))) for v, q in zip(c, m)), 0.8) for k, m in enumerate(((1, 1, 1), (1.7, 1.45, 0.8), (0.55, 0.5, 0.5)))]
    for i in range(16):
        a, r, g = az.uniform(0, 6.28), 0.30 * np.sqrt(az.random()), az.uniform(0, 6.28); L = az.uniform(0.045, 0.085); d = np.array([np.cos(g), np.sin(g), az.uniform(-0.15, 0.30)]); u = np.array([-np.sin(g), np.cos(g), az.uniform(-0.35, 0.35)]); p = np.array([r * np.cos(a), r * np.sin(a), alto * az.random() + 0.004]); b = len(vs); vs += [p, p + d * 0.4 * L + u * 0.32 * L + [0, 0, 0.18 * L], p + d * L, p + d * 0.4 * L - u * 0.32 * L + [0, 0, 0.18 * L]]; fs.append((b, b + 1, b + 2, b + 3)); ix.append(int(az.integers(0, 3)))
    o = malla("Hojarasca", vs, fs, col, mats=tonos, ix=ix); o.location = (0, 0, -900); return o


def columna(col, alto, color, az):
    """Un tallo gordo con costillas y, a veces, brazos: un cactus."""
    m = material("Cactus " + color, color, 0.7, relieve=0.3, escala=40)
    def tallo(p, r):
        p = np.array(p, float); n = len(p); K = 44; an = np.linspace(0, 2 * np.pi, K, endpoint=False); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); u = np.cross(T, [0.31, 0.95, 0.05]); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(T, u); s = np.linspace(0, 1, n); g = r * (1 - 0.13 * (0.5 + 0.5 * np.cos(11 * an)))[None] * np.sqrt(np.clip(1 - np.clip((s - 0.90) / 0.10, 0, 1) ** 2, 0.0004, 1))[:, None] * (0.86 + 0.14 * np.sin(np.pi * np.clip(s * 1.1, 0, 1)))[:, None]
        q = p[:, None] + u[:, None] * (g * np.cos(an))[..., None] + v[:, None] * (g * np.sin(an))[..., None]; return malla("t", q.reshape(-1, 3), [(i * K + j, i * K + (j + 1) % K, (i + 1) * K + (j + 1) % K, (i + 1) * K + j) for i in range(n - 1) for j in range(K)] + [tuple(range((n - 1) * K, n * K))], col, mats=[m])
    R = 0.075 * alto ** 0.75 + 0.03; os = [tallo([(0, 0, z) for z in np.linspace(-0.1, alto, 26)], R)]
    for i in range(int(az.integers(1, 4)) if alto > 1.7 else 0): a = az.uniform(0, 6.28); d = np.array([np.cos(a), np.sin(a), 0]); z = alto * az.uniform(0.34, 0.58); L = R * az.uniform(2.6, 3.6); s = np.linspace(0, np.pi / 2, 9); q = [np.array([0, 0, z]) + d * L * np.sin(x) + np.array([0, 0, 0.7 * L * (1 - np.cos(x))]) for x in s]; os.append(tallo(q + [q[-1] + np.array([0, 0, h]) for h in np.linspace(0.12, alto * az.uniform(0.18, 0.36), 10)], 0.66 * R))
    return GE.junta("Cactus", col, os)


def piedra(col, alto, color, az):
    """Una roca: partida por unos cuantos planos, que le dejan caras y aristas, y gastada por el tiempo."""
    import bmesh
    from mathutils import Vector
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0); P = np.array([v.co[:] for v in bm.verts]); F = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free(); n = az.normal(size=(15, 3)); n /= np.linalg.norm(n, axis=1, keepdims=True); d = az.uniform(0.50, 0.88, 15); Q = P.copy()
    for a, b in zip(n, d): s = np.maximum(0, Q @ a - b); Q -= a * (s * 0.94)[:, None]      # lo que asoma de cada plano, cortado
    f = GE.fractal(P[:, 0] * 1.7 + 9.0 * P[:, 2], P[:, 1] * 1.7 - 7.0 * P[:, 2], 1.0, 5, int(az.integers(1 << 20))); Q += P * (0.05 * f)[:, None]; e = np.array([az.uniform(0.85, 1.35), az.uniform(0.75, 1.1), 0.72]) * 0.72 * alto; Q = Q * e; Q[:, 2] += 0.46 * alto - 0.16 * alto; return malla("Piedra", Q, F, col, mats=[_roca(color)])


def _roca(color):
    """Piedra al aire libre: su grano, sus grietas, el liquen por arriba y la humedad de la tierra al pie."""
    nombre = "Piedra " + color; m = bpy.data.materials.get(nombre)
    if m: return m
    m = material(nombre, color, 0.93); t = m.node_tree; n = nodos(t); b = t.nodes["Principled BSDF"]; ba = np.array(lineal(color)[:3]); tono = lambda k: (*np.clip(ba * k, 0, 1), 1.0); co = n("ShaderNodeTexCoord").outputs["Object"]; ru = lambda e, d=7.0: n("ShaderNodeTexNoise", _ent={"Vector": co, "Scale": e, "Detail": d, "Roughness": 0.66}).outputs[0]; ram = lambda x, p, q: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": x, "From Min": p, "From Max": q}).outputs[0]; mez = lambda f, x, y: n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": f, 6: x, 7: y}).outputs[2]; ma = lambda op, x, y: n("ShaderNodeMath", operation=op, _ent={0: x, 1: y}).outputs[0]
    g = n("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", _ent={"Vector": n("ShaderNodeVectorMath", operation="ADD", _ent={0: co, 1: n("ShaderNodeTexNoise", _ent={"Vector": co, "Scale": 2.2, "Detail": 4.0}).outputs[1]}).outputs[0], "Scale": 1.6}).outputs[0]; gr = ram(g, 0.0, 0.05); ge = n("ShaderNodeNewGeometry").outputs; z = n("ShaderNodeSeparateXYZ", _ent={"Vector": ge["Normal"]}).outputs["Z"]; al = n("ShaderNodeSeparateXYZ", _ent={"Vector": co}).outputs["Z"]
    c = mez(ram(ru(1.6), 0.36, 0.66), tono(0.66), tono(1.20)); c = mez(ma("MULTIPLY", ram(ru(26.0), 0.50, 0.70), 0.35), c, tono(1.55)); c = mez(ma("MULTIPLY", ma("SUBTRACT", 1.0, gr), 0.55), c, tono(0.30)); c = mez(ma("MULTIPLY", ma("MULTIPLY", ram(ru(5.0), 0.54, 0.66), ram(z, 0.25, 0.75)), 0.55), c, lineal("#7f8a5c")); c = mez(ma("MULTIPLY", ram(al, 0.20, 0.0), 0.45), c, tono(0.42))
    t.links.new(c, b.inputs["Base Color"]); b.inputs["Specular IOR Level"].default_value = 0.3; t.links.new(n("ShaderNodeBump", _ent={"Strength": 0.75, "Distance": 0.03, "Height": ma("ADD", ma("MULTIPLY", ru(7.0, 9.0), 0.8), ma("MULTIPLY", gr, 0.35))}).outputs[0], b.inputs["Normal"]); return m


def mata(col, alto, color, az): c = lineal(color); return GE.mata(col, "Mata " + color + f" {alto:.2f}", alto, 34, (color, "#%02x%02x%02x" % tuple(int(255 * min(1, (0.72 * v) ** (1 / 2.2))) for v in c[:3])), az)


def flor(col, alto, color, az):
    """Un ramillete de tallos, cada uno con su flor."""
    vs, fs, ix = [], [], []
    for _ in range(9):
        a, r = az.uniform(0, 6.28), az.uniform(0, 0.16); h = alto * az.uniform(0.6, 1.0); p = np.array([r * np.cos(a), r * np.sin(a), 0]); f = p + [0.10 * h * az.normal(), 0.10 * h * az.normal(), h]; b = len(vs); la = np.array([0.0035, 0, 0]); vs += [p - la, p + la, f + la, f - la]; fs.append((b, b + 1, b + 2, b + 3)); ix.append(0); g = np.array([-np.sin(a) * 0.5, np.cos(a) * 0.5, 0.8]); g /= np.linalg.norm(g); u = np.cross(g, [1, 0, 0]); u /= np.linalg.norm(u); v = np.cross(g, u); R = 0.030 * az.uniform(0.8, 1.3) * (alto / 0.4) ** 0.6
        for k in range(8): t = k * np.pi / 4; d = u * np.cos(t) + v * np.sin(t); e = u * np.cos(t + 1.57) + v * np.sin(t + 1.57); b = len(vs); vs += [f + d * 0.2 * R, f + d * 0.7 * R + e * 0.3 * R + g * 0.002, f + d * R - g * 0.004, f + d * 0.7 * R - e * 0.3 * R + g * 0.002]; fs.append((b, b + 1, b + 2, b + 3)); ix.append(1)
        b = len(vs); vs += [f + g * 0.004 + (u * np.cos(t) + v * np.sin(t)) * 0.26 * R for t in np.linspace(0, 6.28, 7)[:-1]]; fs.append(tuple(range(b, b + 6))); ix.append(2)
        for s in (-1, 1): q = p + (f - p) * az.uniform(0.2, 0.6); d = np.array([np.cos(a + s), np.sin(a + s), 0.6]); b = len(vs); vs += [q, q + d * 0.05 + [0.012, 0, 0], q + d * 0.11, q + d * 0.05 - [0.012, 0, 0]]; fs.append((b, b + 1, b + 2, b + 3)); ix.append(0)
    o = malla("Flores " + color, vs, fs, col, mats=[_hoja("Tallo", "#5d7a37"), _hoja("Pétalo " + color, color), material("Corazón de flor", "#8a5a1e", 0.8)], ix=ix); o.location = (0, 0, -900); return o


FORMAS = {"palma": palma, "helecho": helecho, "columna": columna, "piedra": piedra, "mata": mata, "flor": flor, "hojarasca": hojarasca}
CRECE = {"copa": "roble", "aguja": "abeto", "bola": "arbusto", "seco": "seco"}      # las que crecen rama a rama (arboles.py), y de qué especie son si no se dice


def brota(col, q, alto, semilla, v=0, lejos=False, estacion=None):
    """Una planta de esa pieza (`lugares.PLANTAS` o la que venga en el JSON), con el pie en el origen. Si la pieza mezcla varias especies, la número `v`."""
    if q["forma"] not in CRECE: return FORMAS[q["forma"]](col, alto, q["color"], np.random.default_rng(semilla))
    e = q.get("especie") or CRECE[q["forma"]]; return AB.planta(col, e if isinstance(e, str) else e[v % len(e)], alto, semilla, lejos, q.get("pinta"), estacion)


class Vivero:
    """Las plantas de una escena. De cada clase se hacen unas pocas, y las demás son copias giradas y de otro tamaño, que no pesan; lo que está lejos de la cámara, con menos hojas. Solo se hacen las que se piden."""
    def __init__(s, col, semilla, estacion=None): s.col, s.semilla, s.estacion, s.hechas = col, semilla, estacion, {}; s.az = np.random.default_rng(semilla + 203); s.guarda = bpy.data.collections.new("Moldes de plantas"); col.children.link(s.guarda)

    def molde(s, q, v, lejos=False):
        """(lo que mide de alto, su objeto): la variante `v` de esa pieza, escondida bajo tierra."""
        lejos = lejos and q["forma"] in CRECE; k = (q["forma"], str(q.get("especie")), q.get("pinta"), q["color"], v, lejos)
        if k not in s.hechas: a, b = q["alto"]; u = a + (b - a) * (v + 0.5) / VARIANTES; o = brota(s.guarda, q, u, s.semilla + 977 * v + 31 * (len({x[:4] for x in s.hechas} | {k[:4]}) - 1), v, lejos, s.estacion); o.location = (0, 0, -900); o.hide_render = True; s.hechas[k] = u, o
        return s.hechas[k]

    def planta(s, que, x, y, z, alto=None, giro=None, nombre=None, col=None):
        """Una, en su sitio. `que`: su nombre en `lugares.PLANTAS`, o la pieza entera."""
        q = LU.PLANTAS[que] if isinstance(que, str) else que; h = float(alto or s.az.uniform(*q["alto"])); u, o = s.molde(q, int(s.az.integers(VARIANTES)), np.hypot(x, y + 8.0) > CERCA); c = GE.copia(o, col or s.col, (x, y, z - 0.04), float(s.az.uniform(0, 6.283) if giro is None else np.radians(giro)), (h / u,) * 3); c.hide_render = False; c.name = nombre or (que if isinstance(que, str) else q.get("que", "Planta")).capitalize(); return c


def suelta(que, semilla, alto=None, color=None):
    """Una planta que se pide como una cosa («objetos»: ["palmera"]): su colección, para ponerla como las de la librería, y la caja que ocupa."""
    q = {**LU.PLANTAS[que], "pinta": color}; q["color"] = color or q["color"]; h = float(alto or np.mean(q["alto"])); c = bpy.data.collections.new(f"{que} {h:.1f} {semilla}"); o = brota(c, q, h, int(semilla), int(semilla) % 3); p = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", p); p = p.reshape(-1, 3); o.location = (0, 0, 0); return c, np.array([[*p[:, :2].min(0), 0.0], [*p[:, :2].max(0), float(p[:, 2].max())]])


# ---- lo construido: muros, tejado y huecos, con las medidas que traiga
def _sillares(color, alto):
    """Un muro de piedra: hiladas de bloques, cada uno de su tono, con la junta hundida."""
    nombre = f"Sillares {color} {alto:g}"; m = bpy.data.materials.get(nombre)
    if m: return m
    m = material(nombre, color, 0.92); t = m.node_tree; n = nodos(t); b = t.nodes["Principled BSDF"]; c = np.array(lineal(color)[:3]); o = n("ShaderNodeTexCoord").outputs["Object"]; s = n("ShaderNodeSeparateXYZ", _ent={"Vector": o}).outputs; ma = lambda op, x, y: n("ShaderNodeMath", operation=op, _ent={0: x, 1: y}).outputs[0]; r = lambda e: n("ShaderNodeTexNoise", _ent={"Vector": o, "Scale": e, "Detail": 7.0, "Roughness": 0.62}).outputs[0]; tono = lambda k: (*(k * c), 1.0)
    br = n("ShaderNodeTexBrick", offset=0.5, _ent={"Vector": n("ShaderNodeCombineXYZ", _ent={"X": ma("ADD", s["X"], s["Y"]), "Y": s["Z"]}).outputs[0], "Color1": tono(1.08), "Color2": tono(0.74), "Mortar": tono(0.42), "Scale": 1.0, "Mortar Size": 0.025 * alto, "Mortar Smooth": 0.35, "Bias": 0.0, "Brick Width": 1.9 * alto, "Row Height": alto}).outputs
    t.links.new(n("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", _ent={"Factor": 0.55, 6: br["Color"], 7: n("ShaderNodeValToRGB", _ent={"Fac": r(1.1 / alto)}).outputs[0]}).outputs[2], b.inputs["Base Color"]); t.links.new(n("ShaderNodeBump", _ent={"Strength": 0.7, "Distance": 0.05 * alto, "Height": ma("SUBTRACT", ma("MULTIPLY", r(5.0 / alto), 0.5), br["Fac"])}).outputs[0], b.inputs["Normal"]); return m


FRUTA = "#b8322a", "#e08a1f", "#7f9a38", "#e2c23a", "#6d2f45", "#c95f3a"


def _genero(col, W, F, az):
    """Lo que se vende en un puesto: cajas de fruta en el mostrador, inclinadas hacia quien mira, y alguna en el suelo, delante."""
    la, lo = np.meshgrid(np.linspace(0.25, np.pi - 0.25, 5), np.linspace(0, 2 * np.pi, 8, endpoint=False), indexing="ij"); b = np.stack([np.sin(la) * np.cos(lo), np.sin(la) * np.sin(lo), np.cos(la)], -1).reshape(-1, 3); ca = [(i * 8 + j, (i + 1) * 8 + j, (i + 1) * 8 + (j + 1) % 8, i * 8 + (j + 1) % 8) for i in range(4) for j in range(8)] + [tuple(range(8)), tuple(range(39, 31, -1))]
    os, ma = [], material("Caja de fruta", "#b08a58", 0.85, relieve=0.4, escala=20); n = max(2, int(W / 0.52)); y0 = -F / 2; k = int(az.integers(0, len(FRUTA)))
    for i, (x, y, z, g) in enumerate([((j - (n - 1) / 2) * (W - 0.1) / n, y0 - 0.02, 1.09, 14.0) for j in range(n)] + [((j - 1) * 0.56 + 0.2 * az.uniform(-1, 1), y0 - 0.34, 0.02, 24.0) for j in range(3) if az.random() < 0.75]):
        a, f, h = 0.46, 0.34, 0.13; r = float(az.uniform(0.032, 0.048)); G = np.radians(g); R = np.array([[1, 0, 0], [0, np.cos(G), -np.sin(G)], [0, np.sin(G), np.cos(G)]]); o = np.array([x, y, z]); pon_ = lambda p: o + R @ (np.asarray(p, float) + [0, f / 2, 0]) - [0, f / 2, 0]
        for t, p in (((a, f, 0.012), (0, 0, 0.006)), ((a, 0.012, h), (0, -f / 2, h / 2)), ((a, 0.012, h), (0, f / 2, h / 2)), ((0.012, f, h), (-a / 2, 0, h / 2)), ((0.012, f, h), (a / 2, 0, h / 2))): os.append(caja("p", col, t, tuple(pon_(p)), ma, (g, 0, 0), 0))
        nx, ny = int((a - 0.03) / (2 * r)), int((f - 0.03) / (2 * r)); C_ = [pon_(((u - (nx - 1) / 2) * 2 * r + az.uniform(-0.1, 0.1) * r, (v - (ny - 1) / 2) * 2 * r + az.uniform(-0.1, 0.1) * r, h - 0.4 * r + az.uniform(-0.2, 0.35) * r)) for u in range(nx) for v in range(ny)] + [pon_(((u - (nx - 2) / 2) * 2 * r, (v - (ny - 2) / 2) * 2 * r, h + 1.05 * r)) for u in range(nx - 1) for v in range(ny - 1) if az.random() < 0.8]
        c = FRUTA[(k + i) % len(FRUTA)]; os.append(malla("p", np.concatenate([b * r * az.uniform(0.9, 1.08) + q for q in C_]), [tuple(m + 40 * j for m in t) for j in range(len(C_)) for t in ca], col, mats=[material("Fruta " + c, c, 0.42, desgaste=0.25, relieve=0.1, escala=30)]))
    return os


TEJAS = {"barro": (0.21, 0.32, 0.030, 0.62, 0.35), "tablillas": (0.16, 0.24, 0.010, 0.55, 0.0), "chapa": (0.13, 9.0, 0.022, 0.10, 0.9)}      # el tejado: lo ancha y larga que es cada pieza, lo que levanta, cuánto cambia de tono una de otra y lo redonda que es


def _tejado(color, clase):
    """Un tejado de dos aguas: filas de tejas que bajan, cada una algo distinta de la de al lado, y el canto de cada hilada."""
    nombre = f"Tejado de {clase} {color}"; m = bpy.data.materials.get(nombre)
    if m: return m
    a, l, al, va, re = TEJAS[clase]; m = material(nombre, color, 0.88 if clase != "chapa" else 0.45, 0.0 if clase != "chapa" else 0.6); t = m.node_tree; n = nodos(t); b = t.nodes["Principled BSDF"]; c = np.array(lineal(color)[:3]); o = n("ShaderNodeTexCoord").outputs["Object"]; s = n("ShaderNodeSeparateXYZ", _ent={"Vector": o}).outputs; ma = lambda op, x, y=0.0: n("ShaderNodeMath", operation=op, _ent={0: x, 1: y}).outputs[0]; tono = lambda k: (*(k * c), 1.0)
    lar = ma("MULTIPLY", ma("ABSOLUTE", s["Y"]), 1.12); br = n("ShaderNodeTexBrick", offset=0.0, _ent={"Vector": n("ShaderNodeCombineXYZ", _ent={"X": s["X"], "Y": lar}).outputs[0], "Color1": tono(1 + 0.45 * va), "Color2": tono(1 - 0.55 * va), "Mortar": tono(0.40), "Scale": 1.0, "Mortar Size": 0.006, "Mortar Smooth": 0.6, "Bias": 0.0, "Brick Width": a, "Row Height": l}).outputs
    curva = ma("ABSOLUTE", ma("SINE", ma("MULTIPLY", s["X"], np.pi / a))); fila = ma("FRACT", ma("DIVIDE", lar, l)); musgo = n("ShaderNodeValToRGB", _ent={"Fac": n("ShaderNodeTexNoise", _ent={"Vector": o, "Scale": 1.3, "Detail": 7.0, "Roughness": 0.65}).outputs[0]}); musgo.color_ramp.elements[0].position, musgo.color_ramp.elements[1].position = 0.30, 0.62; musgo.color_ramp.elements[0].color = (0.62, 0.60, 0.55, 1)
    t.links.new(n("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", _ent={"Factor": 0.8, 6: n("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", _ent={"Factor": 1.0, 6: br["Color"], 7: n("ShaderNodeMapRange", _ent={"Value": curva, "From Min": 0.0, "From Max": 0.5, "To Min": 1 - 0.55 * re, "To Max": 1.0}).outputs[0]}).outputs[2], 7: musgo.outputs[0]}).outputs[2], b.inputs["Base Color"])
    t.links.new(n("ShaderNodeBump", _ent={"Strength": 0.9, "Distance": al, "Height": ma("ADD", ma("MULTIPLY", curva, 0.35 + 0.65 * re), ma("MULTIPLY", fila, 0.55 if l < 2 else 0.0))}).outputs[0], b.inputs["Normal"]); return m


def edifica(d, nombre, col, az):
    """Una construcción con el origen en el suelo y la fachada hacia -y."""
    W, F, H = d["ancho"], d["fondo"], d["piso"] * d["pisos"]; g = min(0.28, 0.3 * F); mu = _sillares(d["muro"], d["sillar"]) if d.get("sillar") else material("Muro " + d["muro"], d["muro"], 0.92, desgaste=0.22, relieve=0.25, escala=5); cu = _tejado(d["cubierta"], d["tejas"]) if d["tejado"] == "aguas" and d.get("tejas") in TEJAS else material("Cubierta " + d["cubierta"], d["cubierta"], 0.85, relieve=0.5, escala=16, desgaste=0.3); ma = material("Carpintería", "#5f4632", 0.7, relieve=0.3, escala=22); vi = material("Vidrio de ventana", "#1f2c33", 0.08); os = []; h = d["hueco"]; re = d.get("redonda"); p = lambda *a, **k: os.append(caja("p", col, *a, **k))
    if h == "tablas":                                          # una cerca: postes y travesaños
        n = max(2, int(W / 1.8)); [p((0.10, 0.10, H), (x, 0, H / 2), ma) for x in np.linspace(-W / 2, W / 2, n + 1)]; [p((W, 0.035, 0.11), (0, -0.06, z * H), material("Tabla " + d["muro"], d["muro"], 0.85, relieve=0.4, escala=18)) for z in (0.34, 0.78)]; return GE.junta(nombre, col, os)
    if h == "sin muros": [os.append(cilindro("p", col, 0.14, H, (x, y, H / 2), mu)) for x in (-W / 2 + 0.4, W / 2 - 0.4) for y in (-F / 2 + 0.4, F / 2 - 0.4)]
    elif d["tejado"] == "escalones": n = max(3, d["pisos"]); [p((W * (1 - k / (n + 1)) + az.uniform(-0.08, 0.08), F * (1 - k / (n + 1)) + az.uniform(-0.08, 0.08), H / n + 0.02), (az.uniform(-0.05, 0.05), az.uniform(-0.05, 0.05), (k + 0.5) * H / n), mu, canto=0.05) for k in range(n)]      # una hilada sobre otra, cada vez más chica
    elif h == "columnas":                                      # sobre unas gradas, una fila de columnas todo alrededor; las rotas, cada una a su altura
        R = 0.055 * H; b = 0.055 * H; [p((W + 1.2 - 0.8 * k, F + 1.2 - 0.8 * k, b), (0, 0, (k + 0.5) * b), mu) for k in range(3)]; nx, ny = max(2, round(W / (5.6 * R)) + 1), max(2, round(F / (5.6 * R)) + 1); xs, ys = np.linspace(-W / 2 + 1.5 * R, W / 2 - 1.5 * R, nx), np.linspace(-F / 2 + 1.5 * R, F / 2 - 1.5 * R, ny)
        for x, y in [(x, y) for i, x in enumerate(xs) for j, y in enumerate(ys) if i in (0, nx - 1) or j in (0, ny - 1)]:
            q = 1.0 if az.random() >= d.get("roto", 0) else az.uniform(0.10, 0.80); al = (H - 3 * b) * q; p((2.6 * R, 2.6 * R, 0.6 * R), (x, y, 3 * b + 0.3 * R), mu); os.append(tubo("p", col, [(x, y, 3 * b), (x + az.uniform(-0.02, 0.02), y, 3 * b + 0.5 * al), (x, y, 3 * b + al)], [R, 0.96 * R, 0.82 * R], mu, 20)); q == 1.0 and p((2.5 * R, 2.5 * R, 0.55 * R), (x, y, H - 0.2 * R), mu)
        if not d.get("roto"): p((W, F, 1.7 * R), (0, 0, H + 0.9 * R), mu); p((W - 5 * R, F - 7 * R, H - 3 * b), (0, 0, (H + 3 * b) / 2), mu); H += 1.7 * R
    elif d["tejado"] == "punta": os.append(tubo("p", col, [(0, 0, -0.1), (0, 0, H), (0, 0, H + 0.85 * W)], [0.70 * W, 0.48 * W, 0.02], mu, 4)); os[-1].rotation_euler.z = np.pi / 4; p((1.7 * W, 1.7 * F, 0.5), (0, 0, 0.25), mu); p((1.35 * W, 1.35 * F, 0.4), (0, 0, 0.7), mu)
    elif re: os.append(tubo("p", col, [(0, 0, -0.1), (0, 0, H * 0.5), (0, 0, H)], [W / 2, W * 0.42, W * 0.35], mu, 40))
    elif h == "abierto":                                       # un puesto: mostrador delante, y por detrás y a los lados cerrado
        p((W, 0.10, H), (0, F / 2 - 0.05, H / 2), mu); [p((0.10, F, H), (s * (W / 2 - 0.05), 0, H / 2), mu) for s in (-1, 1)]; p((W, 0.12, 1.02), (0, -F / 2 + 0.06, 0.51), mu); p((W + 0.2, 0.46, 0.06), (0, -F / 2 + 0.02, 1.05), ma); p((W - 0.3, 0.3, 0.05), (0, F / 2 - 0.25, 1.5), ma); os += _genero(col, W, F, az) if d.get("genero") else []
    else: p((W, F, H + 0.3), (0, 0, H / 2 - 0.15), GE._fachada("Muro cortina " + d["muro"], d["muro"], 0.12) if h == "cristal" else mu, canto=0.02)
    if h in ("ventanas", "porton") and not re:
        pu = 0.95 if d["pisos"] < 3 else 1.7; al = min(2.1, 0.85 * d["piso"]); n = max(1, int(W / 3.0)); m = max(1, int(F / 3.0))
        if h == "porton": al = min(3.6, 0.72 * H); pu = min(3.6, 0.36 * W)
        p((pu + 0.16, 0.10, al + 0.08), (0, -F / 2, al / 2 + 0.04), ma); p((pu, 0.06, al), (0, -F / 2 - 0.045, al / 2), material("Puerta", ("#5d7486", "#7a4a35", "#6d7a55")[int(az.integers(0, 3))], 0.6, relieve=0.2, escala=20))
        def ventana(x, y, z, de_lado): a, b = min(1.05, 0.30 * W), min(1.15, 0.42 * d["piso"]); t = lambda u, v, w: (v, u, w) if de_lado else (u, v, w); p(t(a + 0.18, 0.09, b + 0.18), (x, y, z), ma); p(t(a, 0.12, b), (x, y, z), vi, canto=0); p(t(0.05, 0.14, b), (x, y, z), ma, canto=0); p(t(a, 0.14, 0.05), (x, y, z), ma, canto=0); p(t(a + 0.34, 0.24, 0.06), (x, y, z - b / 2 - 0.10), mu)
        for q in range(d["pisos"]):
            z = d["piso"] * (q + 0.56)
            for i in range(n): x = (i - (n - 1) / 2) * W / n; (q or abs(x) > pu / 2 + 0.75 or n == 1 and False) and ventana(x if abs(x) > 0.2 or q else x, -F / 2, z, False); ventana(x, F / 2, z, False)
            for i in range(m) if h == "ventanas" else (): y = (i - (m - 1) / 2) * F / m; ventana(W / 2, y, z, True); ventana(-W / 2, y, z, True)
        if h == "ventanas" and (n == 1 or n == 2 and W / 4 <= pu / 2 + 0.75): [ventana(s * W * 0.33, -F / 2, d["piso"] * 0.56, False) for s in (-1, 1)]
    if re: [os.append(caja("p", col, (0.5, 0.3, 0.8), (0, -np.interp(z / H, [0, 0.5, 1], [W / 2, W * 0.42, W * 0.35]) + 0.08, z), vi)) for z in np.arange(1.2, H, d["piso"])]
    T = d["tejado"]; v = 0.45
    if T == "aguas": al = 0.30 * F + 0.3; e = 0.10; c = [(-F / 2 - v, -0.55 * v), (0, al), (F / 2 + v, -0.55 * v), (F / 2 + v, -0.55 * v + e), (0, al + e * 1.4), (-F / 2 - v, -0.55 * v + e)]; os.append(perfil("p", col, c, W + 2 * v, (0, 0, H), cu, canto=0.01)); os.append(perfil("p", col, [(-F / 2 + 0.02, -0.02), (F / 2 - 0.02, -0.02), (0, al - 0.05)], W - 0.02, (0, 0, H), mu, canto=0))
    elif T == "paja":                                          # a cuatro aguas, alto, y con el borde deshilachado
        N, K = 88, 9; vs = []; al = 0.62 * min(W, F) + 0.5
        for k in range(K):
            u = k / (K - 1); a, b = (W / 2 + 0.7) * (1 - u) + 0.18 * W * u, (F / 2 + 0.7) * (1 - u) + 0.05 * u; t = np.linspace(0, 2 * np.pi, N, endpoint=False); s = np.maximum(np.abs(np.cos(t)), np.abs(np.sin(t))) ** -0.75; vs += list(np.stack([a * np.cos(t) * s, b * np.sin(t) * s, H - 0.35 + al * u ** 0.92 + az.uniform(-0.06, 0.05, N) * (1 + 1.3 * (k == 0))], 1))
        os.append(malla("p", vs, [(k * N + i, k * N + (i + 1) % N, (k + 1) * N + (i + 1) % N, (k + 1) * N + i) for k in range(K - 1) for i in range(N)] + [tuple(range((K - 1) * N, K * N))], col, mats=[material("Paja " + d["cubierta"], d["cubierta"], 1.0, relieve=1.0, escala=34)])); [os.append(cilindro("p", col, 0.07, H, (x, -F / 2 - 0.45, H / 2 - 0.1), ma)) for x in (-W / 2, W / 2)]
    elif T == "toldo":                                         # a rayas, con vuelo por delante
        n = max(4, int(W / 0.42)); k = np.linspace(-W / 2 - 0.15, W / 2 + 0.15, n + 1); bl = material("Lona clara", "#ece5d6", 0.9); [os.append(perfil("p", col, [(-F / 2 - 0.95, H - 0.32), (-F / 2 - 0.95, H - 0.06), (F / 2 + 0.05, H + 0.42), (F / 2 + 0.05, H + 0.38), (-F / 2 - 0.92, H - 0.10), (-F / 2 - 0.92, H - 0.32)], k[i + 1] - k[i], ((k[i] + k[i + 1]) / 2, 0, 0), cu if i % 2 else bl, canto=0)) for i in range(n)]
    elif T == "cono": r = W * 0.35 if re else W * 0.6; os.append(tubo("p", col, [(0, 0, H), (0, 0, H + 0.25)], [r * 1.25, r * 1.25], cu, 40)); os.append(tubo("p", col, [(0, 0, H + 0.2), (0, 0, H + 1.7)], [r * 0.72, r * 0.72], material("Linterna", "#fff0c8", 0.2, luz=2.5), 32)); os.append(tubo("p", col, [(0, 0, H + 1.7), (0, 0, H + 1.75), (0, 0, H + 3.0)], [r * 0.95, r * 0.9, 0.05], cu, 40))
    elif T == "almenas":
        for x0, y0, x1, y1 in ((-W / 2, -F / 2, W / 2, -F / 2), (-W / 2, F / 2, W / 2, F / 2), (-W / 2, -F / 2, -W / 2, F / 2), (W / 2, -F / 2, W / 2, F / 2)): L = np.hypot(x1 - x0, y1 - y0); [p((0.8, 0.8, 1.1), (x0 + (x1 - x0) * s, y0 + (y1 - y0) * s, H + 0.5), mu) for s in np.linspace(0, 1, int(L / 1.8) + 1)]
        for x in (-W / 2, W / 2): os.append(cilindro("p", col, 2.6, d["torre"], (x, -F / 2, d["torre"] / 2 - 0.2), mu)); [p((0.7, 0.7, 1.0), (x + 2.3 * np.cos(a), -F / 2 + 2.3 * np.sin(a), d["torre"] + 0.2), mu) for a in np.linspace(0, 6.28, 9)[:-1]]
    elif T == "plano": p((W + 0.24, F + 0.24, 0.22 if h != "sin muros" else 0.45), (0, 0, H + 0.10), cu)
    if d["torre"] and T != "almenas": a = 0.42 * W; z = d["torre"]; p((a, a, z), (0, -F / 2 - 0.2, z / 2), mu); os.append(tubo("p", col, [(0, 0, z - 0.05), (0, 0, z + 1.1 * a)], [0.80 * a, 0.03], cu, 4)); os[-1].location.y = -F / 2 - 0.2; os[-1].rotation_euler.z = np.pi / 4; [p((0.4 * a, 0.10, 0.75 * a), (0, -F / 2 - 0.2 - a / 2, z - 0.9 * a), vi)]
    return GE.junta(nombre, col, os)


# ---- dónde va cada cosa
def _otra(S): return getattr(S.parajes[0], "otra", None) if getattr(S, "parajes", None) else None      # la orilla de enfrente, si el agua es un lago


def _en(donde, az, r, mar, otra=None, ante=0.0):
    """Un sitio al azar en esa parte del cuadro, para algo que ocupa `r` metros a la redonda. La cámara está en -y; con el mar al fondo, la tierra es lo de este lado y lo de los costados. `otra`: en un lago, la orilla de enfrente, que es donde
    va lo del fondo y casi todo lo de alrededor. Con agua a la espalda, lo que iría justo detrás de la gente va a su lado. `ante`: qué parte de lo que va alrededor cae delante de la cámara, que ve una cuña estrecha: en un bosque, si no, no se verían árboles."""
    if donde == "detras" and (mar or otra is not None): donde = "cerca"
    if otra is not None and (donde == "fondo" or donde not in ("izquierda", "derecha", "lados", "cerca", "centro") and az.random() < 0.8): x, y = otra.punto(az.uniform(*((64, 116) if donde == "fondo" else (4, 176))), 2.0 + r + 38 * az.random() ** 1.7); return float(x), float(y)
    lado = {"izquierda": -1.0, "derecha": 1.0}.get(donde) or (az.choice([-1.0, 1.0]) if donde == "lados" else 0.0)
    if lado and otra is not None:                              # en la otra orilla, a ese lado de lo que se ve
        c = [otra.punto(g, 2.0 + r + 16 * az.random()) for g in np.linspace(60, 120, 25)]; t = lado * az.uniform(0.07, 0.17); x, y = min(c, key=lambda p: abs(p[0] / (p[1] + 8.0) - t)); return float(x), float(y)
    if donde == "arco": a = np.radians(az.uniform(30, 78)) * az.choice([-1.0, 1.0]); R = az.uniform(15, 36); return float(R * np.sin(a)), float(R * np.cos(a) - 3.0)      # a los costados, más allá de lo que ve una cámara de frente: a quien trabaja se le mira en diagonal
    if not mar and otra is None:
        if lado and r: y = az.uniform(6.0 + 1.3 * r, 17.0 + 2.0 * r); return float(lado * max(0.07 * (y + 8.0), az.uniform(0.22, 0.26) * (y + 8.0) - 0.8 * r)), float(y)      # algo construido: a ese lado, pero entero en el cuadro
        if lado: y = az.uniform(3.0, 21.0); return float(lado * az.uniform(0.15, 0.32) * (y + 8.0)), float(y)
        if donde == "fondo": y = az.uniform(13, 40); return float(az.uniform(-1, 1) * (3.0 + 0.42 * (y + 8.0))), float(y + 0.4 * r)
        if donde in (None, "alrededor") and az.random() < ante: y = 2.0 + 40.0 * az.random() ** 0.8; return float(az.uniform(-1, 1) * (3.5 + 0.46 * (y + 8.0))), float(y + 0.4 * r)
    if mar or otra is not None: (x0, x1), (y0, y1) = {"izquierda": ((-26, -6), (-12, -1)), "derecha": ((6, 26), (-12, -1)), "lados": ((6, 30), (-11, -1)), "cerca": ((4, 10), (-6, -1)), "fondo": ((-55, 55), (-46, -16))}.get(donde, ((-46, 46), (-34, -3)))
    else: (x0, x1), (y0, y1) = {"izquierda": ((-26, -5), (1, 22)), "derecha": ((5, 26), (1, 22)), "lados": ((5, 24), (-5, 20)), "cerca": ((3, 8), (0, 6)), "detras": ((-1.3, 1.3), (1.7, 5.5)), "centro": ((-2, 2), (4, 9)), "fondo": ((-30, 30), (13, 38))}.get(donde, ((-38, 38), (-30, 40)))
    x, y = az.uniform(x0, x1), az.uniform(y0, y1); return (x * az.choice([-1, 1]) if donde in ("lados", "cerca") else x) + np.sign(x) * r * 0.4, y - r * 0.4 if mar else y + r * 0.4 * (y > 0)


def _filas(W, F, juntas, hueco):
    """Lo construido alrededor de un sitio, como en una plaza o una calle: en filas y de cara a lo que pasa. (x, y, giro) de cada sitio: el fondo, los dos lados y, por último, detrás de la cámara; y cuando se llena, otra manzana por fuera. Cuanto más ancho, más lejos."""
    p = W + (0.12 if juntas else hueco)
    for v in range(4):
        a, b = 4.0 + W + v * (F + 8.0), 5.5 + W + v * (F + 8.0); n = max(1, int((2 * a + F) / p)); xs = sorted(((k - (n - 1) / 2) * p for k in range(n)), key=abs); m = max(1, int((b + 7.0) / p))
        yield from [(x, b + F / 2, 0.0) for x in xs] + [(s * (a + F / 2), b - 0.4 - W / 2 - k * p, s * -90.0) for k in range(m) for s in (-1, 1)] + [(x, -(b + 3.0 + F / 2), 180.0) for x in xs]


def _hileras(az, calle, pie):
    """Los pies de lo que se ha plantado, en hileras que se van hacia el fondo, con la gente en la calle de en medio: del más cerca de la cámara al más lejos."""
    x, y = np.meshgrid((np.arange(-6, 6) + 0.5) * calle, np.arange(-9.0, 46.0, pie)); p = np.stack([x.ravel(), y.ravel()], 1) + az.uniform(-0.22, 0.22, (x.size, 2)); return p[np.argsort(np.hypot(p[:, 0], p[:, 1] + 8.0))]


def piensa(D, S, semilla, mar=False):
    """Qué va y dónde: [(clase, pieza, x, y, giro, tamaño, radio)…]. Lo apunta como ocupado, y donde se construye se allana."""
    from clima import al_sol as CL_al_sol
    r, az, otra = [], np.random.default_rng(semilla + 101), _otra(S); seco = lambda x, y, m: S.honda is None or all(S.honda(x + a, y + b) < 0.005 for a, b in ((0, 0), (m, 0), (-m, 0), (0, m), (0, -m)))
    sol = getattr(S, "sol", None); tapa = lambda x, y, h, m: sol is not None and sol < 25 and (q := CL_al_sol(x, y, sol, 3.0 + m, getattr(S, "giro_sol", None))) and q[1] > 0.3 and h > q[0] + 1.0      # con el sol bajo, nada entre él y la gente
    visto = lambda x, y, m: not (abs(x) < 3.4 + m + 0.10 * max(0.0, -y) and -13 < y < 1.5) and all(np.hypot(x - a, y - b) >= m + c for a, b, c in getattr(S, "mirada", ()))      # por delante de la acción pasa la mirada: ahí, nada; ni por donde va andando alguien con la cámara delante
    nombrado = []                                              # la cabaña o la iglesia que se pide: entre ella y la cámara no se pone un árbol, que la taparía. Una cerca o una tapia, sí: se ve igual
    def delante(x, y, copa):
        for a, b, ro in nombrado:
            L = np.hypot(a, b + 8.0); u = (a / L, (b + 8.0) / L); t = x * u[0] + (y + 8.0) * u[1]
            if 0 < t < L and abs(x * u[1] - (y + 8.0) * u[0]) < 0.62 * ro * t / L + copa: return True
        return False
    def en_filas(q, d, n):
        """Lo que se pide `alrededor`: cada cosa en su sitio de la fila, algo distinta de las demás, y ninguna encima de lo que ya hay."""
        juntas = (D["suelo"] or {}).get("que") in ("losas", "adoquines", "asfalto", "hormigon"); antes, W, F, p = list(S.sitios.c), d["ancho"], d["fondo"], []; to = d.get("tonos") if not {"muro", "color"} & q.keys() else None; k = int(az.integers(0, 7))
        for x, y, gi in _filas(W, F, juntas, float(az.uniform(1.6, 4.0))):
            if len(p) >= n: break
            c, s = np.cos(np.radians(gi)), np.sin(np.radians(gi)); ra = 0.5 * np.hypot(W, F); e = {**d, "ancho": W * float(az.uniform(0.93, 1.0)), "fondo": F * float(az.uniform(0.94, 1.06)), "piso": d["piso"] * float(az.uniform(0.95, 1.10)), "pisos": d["pisos"] + int(juntas and d["pisos"] == 1 and to is not None and az.random() < 0.45), **({"muro": to[(k + len(p) * 3) % len(to)]} if to else {})}; al = max(e["torre"], e["piso"] * e["pisos"] + 2.0)
            if tapa(x, y, al, ra) or not visto(x, y, 0.5 * F) or not all(seco(x + u * W * c, y + u * W * s, 0.5 * F) for u in (-0.5, 0, 0.5)) or any(np.hypot(max(0.0, abs((a - x) * c + (b - y) * s) - W / 2), max(0.0, abs((b - y) * c - (a - x) * s) - F / 2)) < m for a, b, m in antes): continue
            p.append((e, x, y, gi, ra))
        for e, x, y, gi, ra in p: S.sitios.c.append((x, y, 1.05 * ra)); S.llano.append((x, y, 1.05 * ra)); r.append(("obra", {**q, **e}, float(x), float(y), gi, 1.0, ra))
    def en_calle(lotes):
        """Una calle: lo construido a los dos lados y de cara a ella, desde detrás de la cámara hasta donde ya no se distingue; pegado lo uno a lo otro si está pavimentada. Si hay de varias clases, se van turnando."""
        borde = calle["medio"] + calle["acera"]
        for s in (-1, 1):
            y = -17.0 + float(az.uniform(-2.0, 0.0)); k = int(az.integers(0, 7)); van = 0
            while y < 64.0:
                q, d = lotes[int(az.integers(len(lotes)))]; to = d.get("tonos") if not {"muro", "color"} & q.keys() else None; W, F = d["ancho"] * float(az.uniform(0.86, 1.16)), d["fondo"] * float(az.uniform(0.94, 1.06)); x, yc = s * (borde + F / 2), y + W / 2; ra = 0.5 * np.hypot(W, F); y += W + (0.0 if calle["alta"] else float(az.uniform(1.2, 3.6))); van += 1
                e = {**d, "ancho": W, "fondo": F, "piso": d["piso"] * float(az.uniform(0.95, 1.10)), "pisos": d["pisos"] + (int(az.random() < 0.45) if d["pisos"] == 1 and to is not None else int(az.integers(-1, 2)) if d["pisos"] > 3 else 0), **({"muro": to[(k + van * 3) % len(to)]} if to else {})}; al = max(e["torre"], e["piso"] * e["pisos"] + 2.0)
                if tapa(x, yc, al, ra) or not seco(x, yc, 0.4 * F) or any(np.hypot(max(0.0, abs(b - yc) - W / 2), max(0.0, abs(a - x) - F / 2)) < m for a, b, m in puestas): continue
                S.sitios.c.append((x, yc, 0.5 * F)); r.append(("obra", {**q, **e}, float(x), float(yc), s * -90.0, 1.0, ra))
    def pegada(q, d, al_lado):
        """Una, de cara a la cámara y todo lo cerca de la gente que deja lo que ya hay: a su espalda («delante de su cabaña») o asomando por un costado («junto a la iglesia»)."""
        W, F = d["ancho"], d["fondo"]; ra = 0.5 * np.hypot(W, F); x = float(az.uniform(-0.12, 0.12)) * min(W, 8.0) if not al_lado else float(az.choice([-1, 1]) * (W / 2 + az.uniform(0.2, 0.7)))
        y = next((float(y) for y in np.arange(2.4, 16.0, 0.3) + F / 2 if all(np.hypot(max(0.0, abs(a - x) - W / 2), max(0.0, abs(b - y) - F / 2)) >= m for a, b, m in S.sitios.c) and all(seco(x + u * W, y, 0.5 * F) for u in (-0.5, 0.0, 0.5))), None)
        if y is None: return False
        S.sitios.c.append((x, y, 1.05 * ra)); S.llano.append((x, y, 1.05 * ra)); nombrado.append((x, y, ra)); r.append(("obra", {**q, **d}, x, y, 0.0, 1.0, ra)); return True
    calle = LU.calle(D) if not mar and otra is None else None; lotes = []; puestas = list(S.sitios.c)
    solas = D["obras"] and not D["plantas"] and not mar and otra is None and getattr(S, "que_suelo", None) in (None, "hierba", "tierra", "nieve", "barro") and (D["suelo"] or {}).get("que") in (None, "hierba", "tierra", "nieve", "barro"); acompana = [{"clase": "planta", "que": "abeto" if getattr(S, "nevado", False) else "arbol", "donde": d, "cuantas": n} for d, n in (("lados", 3), ("fondo", 7), ("arco", 8))] if solas else []; solas and not D["fondos"] and D["fondos"].append({"clase": "fondo", "que": "arboles", "flojo": True})      # si solo se nombra una casa en el campo, unos árboles detrás: sin nada, parece un decorado
    for clase, lista in (("obra", sorted(D["obras"], key=lambda q: (q.get("donde") != "detras", q.get("donde") in ("alrededor", "calle")))), ("planta", [*D["plantas"], *acompana])):      # lo que tiene un sitio propio, antes que lo que lo rodea
        for q in lista:
            if clase == "obra": d = {**LU.OBRAS[q["que"]], **{k: v for k, v in q.items() if k in LU.CASA or k == "alto"}}; t = q.get("talla", 1.0); d = {**d, "ancho": float(d["ancho"]) * t, "fondo": float(d["fondo"]) * t, **({"pisos": max(1, round(d["pisos"] * t))} if d["pisos"] > 1 else {})}; n = int(q.get("cuantas") or max(1, round(d["cuantas"] * q.get("mas", 1.0) * (2.4 if q.get("donde") == "alrededor" else 1)))); ra = 0.5 * np.hypot(d["ancho"], d["fondo"])
            else: d = {**LU.PLANTAS[q["que"]], **{k: v for k, v in q.items() if k in ("alto", "color", "forma", "especie", "cada", "cerca")}, "pinta": q.get("color")}; d["alto"] = tuple(d["alto"]) if isinstance(d["alto"], (list, tuple)) else (0.85 * float(d["alto"]), 1.15 * float(d["alto"])); d["forma"] = d["forma"] if d["forma"] in {*FORMAS, *CRECE} else "copa"
            if clase == "planta" and "especie" in q and q["especie"] not in AB.ESPECIES: d["especie"] = LU.PLANTAS[q["que"]].get("especie")
            if clase == "planta" and d["forma"] in MENUDAS: r.append(("menuda", {**q, **d}, 0.0, 0.0, 0.0, 1.0, 0.0)); continue
            if clase == "planta": zona = {"lados": 500, "izquierda": 330, "derecha": 330, "cerca": 90, "detras": 60, "fondo": 1100}.get(q.get("donde"), 2600 if not mar else 1500); lago = otra is not None and zona > 1000; n = int(q.get("cuantas") or np.clip(round(zona * (1 + 4 * lago) / d["cada"] * q.get("mas", 1.0)), 2, TOPE * (1 + lago))); ra = 0.0      # alrededor de un lago caben más
            al = max(d["torre"], d["piso"] * d["pisos"] + 2.0) if clase == "obra" else 0.0; lej = max(13.0, 2.1 * al) + 0.5 * d["fondo"] if clase == "obra" else 0.0; dn = q.get("donde") or d.get("donde"); al_fondo = clase == "obra" and dn == "fondo"; isla = al_fondo and mar and n == 1      # lo que se construye al fondo, entero en el cuadro: cuanto más alto, más lejos; y con el mar al fondo, en un islote
            if clase == "obra" and dn == "calle" and calle: lotes.append((q, d)); continue
            if clase == "obra" and dn == "alrededor" and n > 2 and not mar and otra is None: en_filas(q, d, min(n, 2 * TOPE)); continue
            if clase == "obra" and dn in ("detras", "cerca") and n == 1 and not mar and otra is None and pegada(q, d, dn == "cerca"): continue
            if clase == "planta" and calle and dn in (None, "lados", "alrededor"):      # los árboles de una calle, en fila junto al bordillo
                for s in (-1, 1):
                    for y in np.arange(-1.0 + 3.0 * (s > 0), 58.0, 8.5):
                        x, y = float(s * (calle["medio"] + 0.24 * calle["acera"])), float(y + az.uniform(-0.8, 0.8)); h = float(az.uniform(*d["alto"])) * 0.72 * q.get("talla", 1.0); m = max(0.35, 0.09 * h)
                        if not tapa(x, y, h, m) and visto(x, y, m) and all(np.hypot(x - a, y - b) >= m + c for a, b, c in puestas): S.sitios.c.append((x, y, m)); puestas.append((x, y, m)); r.append((clase, {**q, **d}, x, y, float(az.uniform(0, 360)), h, m))
                continue
            fila = _hileras(az, *d["hileras"]) if clase == "planta" and d.get("hileras") and n > 2 and q.get("donde") in (None, "alrededor") and not mar and otra is None else None
            for i in range(min(n, 2 * TOPE) if fila is None else len(fila)):
                h = float(az.uniform(*d["alto"])) * q.get("talla", 1.0) if clase == "planta" else 1.0; m = ra or max(0.35, 0.11 * h)
                for v in range(90 if fila is None else 1):
                    lejos = "alrededor" if v > 45 and q.get("donde") in (None, "lados") else q.get("donde") or ("fondo" if clase == "obra" else "alrededor"); x, y = _en(lejos, az, ra, mar, otra, min(0.66, 0.30 * q.get("mas", 1.0)) if clase == "planta" else 0.0)
                    if fila is not None: x, y = map(float, fila[i])
                    elif clase == "planta" and n < 4 and q.get("donde") is None and not mar and otra is None and v < 60: y = az.uniform(3.5, 11.5); x = (1 if (i + semilla) % 2 else -1) * az.uniform(0.13, 0.25) * (y + 8.0)      # uno o dos que se nombran: que se vean
                    if isla or al_fondo and not mar and otra is None: y = az.uniform(lej, 1.4 * lej + 6) + 45.0 * isla; x = az.uniform(-1, 1) * (0.13 if n == 1 else 0.45) * (y + 8)
                    if isla: break
                    if clase == "obra" and lejos != "cerca" and np.hypot(x, y) < 7 + 1.1 * ra or clase == "planta" and np.hypot(x, y) < (d["cerca"] if lejos != "detras" else 1.6): continue
                    if tapa(x, y, al or h, m) or clase == "planta" and h > 1.3 and v < 75 and delante(x, y, 0.2 * h): continue
                    if visto(x, y, m) and S.sitios.libre(x, y, 1.15 * m) and seco(x, y, m): break
                else: continue
                gi = float(np.degrees(np.arctan2(x, -y)) * -1 + 180 + az.uniform(-14, 14)) if clase == "obra" else float(az.uniform(0, 360))      # las casas, de cara a lo que pasa
                S.sitios.c.append((x, y, 1.1 * m)); r.append((clase, {**q, **d, **({"islote": True} if isla else {})}, float(x), float(y), gi, h, m)); clase == "obra" and (S.llano.append((x, y, 1.05 * m)), n < 3 and d["fondo"] > 0.6 and nombrado.append((x, y, ra)))
        if clase == "obra" and lotes: puestas += [(x, y, m) for c, _, x, y, _, _, m in r if c == "obra"]; en_calle(lotes)      # antes que los árboles
    return r


def aceras(D, col, S, lluvia=0.0):
    """Las aceras de una calle, con su bordillo y sus farolas, y el suelo que se pisa, más alto en ellas. Va con el suelo ya puesto."""
    c = S.calle = LU.calle(D)
    if not c or not c["alta"]: return
    from clima import material_suelo
    m, a, z, alto = c["medio"], c["acera"], c["alta"], S.alto; losa = material_suelo("losas", 0.0, 0.0, lluvia); losa.name = "Suelo de la acera"; bor = material("Bordillo", "#a7a298", 0.85, relieve=0.4, escala=14, desgaste=0.3)
    for s in (-1, 1):
        caja("Acera", col, (a + 0.3, 84.0, 0.30), (s * (m + 0.18 + (a + 0.3) / 2), 24.0, z - 0.15), losa, canto=0.0)
        for y in np.arange(-18.0, 66.0, 1.0): caja("Bordillo", col, (0.18, 0.988, 0.32), (s * (m + 0.09), y + 0.5, z - 0.155), bor, canto=0.012)
    S.alto = lambda x, y: float(alto(x, y)) + (z if abs(x) > m else 0.0)


def en_la_calle(S, nombre, desde, metros=None):
    """Dónde cae un sitio de una calle para quien está en `desde`: «la otra acera» (hasta ella, y luego por ella, hacia la cámara, hasta andar `metros`), la suya, o el medio. None si no es una calle, o si eso no es de una calle."""
    c = getattr(S, "calle", None); q = LU.llano(str(nombre)).replace("_", " "); hay = lambda *w: any(x in q for x in w)
    if not c: return None
    m = c["medio"] - 0.35; x, y = float(desde[0]), float(desde[1])
    if hay("otr", "enfrente", "opuest"): sg = -np.copysign(1.0, x or -1.0); u = sg * (c["medio"] + max(0.95, 0.5 * c["acera"])); L = max(1.2, float(metros or 0.0) - abs(u - x)); return np.array([[u, y], [u, y - L]])
    return np.array([np.copysign(m, x or -1.0), y]) if hay("acera", "anden", "vereda", "bordillo") else np.array([0.0, y]) if hay("calle", "calzada", "medio", "centro") else None


def _de_libreria(S, que, col, enlaza):
    """La planta de la librería, si hay una con ese nombre: su colección y lo que mide de alto."""
    n = {"arbol": "arbol", "pino": "pino", "piedras": "roca"}.get(que); d = S.ind.get(n) if n and enlaza and not getattr(S, "nevado", False) else None; return (enlaza(d["blend"], n), float(d["caja"][1][2])) if d and d.get("caja") and d.get("propio") else None      # solo la que alguien haya modelado o dejado ahí


def monta(D, plan, col, S, semilla, mar=False, enlaza=None, verde=False):
    """Lo pensado, puesto en su sitio y a su altura; y lo de lejos. `verde`: el suelo de la escena es de hierba, y hay que ponérsela. Devuelve lo que la cámara no tiene por qué esquivar."""
    az = np.random.default_rng(semilla + 203); quita = []; V = Vivero(col, semilla, D.get("estacion")); S.cuesta = _terreno(col) is not None
    for i, (clase, q, x, y, gi, h, m) in enumerate(plan):
        z = S.alto(x, y)
        if clase == "obra" and (q.get("islote") or np.hypot(x, y) > 42 and _otra(S) is None):      # más allá del suelo que se detalla: sobre su islote, o en la llanura
            o = edifica(q, f"{(q.get('nombre') or q['que']).capitalize()} {i + 1}", col, az); R = 0.40 * np.hypot(q["ancho"], q["fondo"]) + 4.5; zb = min(_lejos(S, x + a * m * 0.7, y + b * m * 0.7) for a in (-1, 1) for b in (-1, 1)) if not q.get("islote") else S.parajes[0].nv + 0.20 * R; o.location = (x, y, zb); o.rotation_euler.z = np.radians(gi)
            if q.get("islote"): quita.append(bulto("Islote", col, R, (x, y, S.parajes[0].nv - 0.16 * R), _corteza("Piedra del islote", "#7d766a", 3), az, 0.09, (1.25, 1.0, 0.42), 5, 0.5))
            continue
        if clase == "obra": o = edifica(q, f"{(q.get('nombre') or q['que']).capitalize()} {i + 1}", col, az); o.location = (x, y, min([z] + [S.alto(x + a * m * 0.7, y + b * m * 0.7) for a in (-1, 1) for b in (-1, 1)])); o.rotation_euler.z = np.radians(gi); continue
        if clase == "menuda": quita += _menudas(q, col, S, az, semilla + i, mar); continue
        li = _de_libreria(S, q["que"], col, enlaza) if not q.get("pinta") else None
        if li: e = objeto(f"{q['que'].capitalize()} {i + 1}", None, col); e.instance_type = "COLLECTION"; e.instance_collection = li[0]; e.location = (x, y, z - 0.03); e.rotation_euler.z = np.radians(gi); e.scale = (h / max(0.2, li[1]),) * 3; continue
        V.planta(q, x, y, z, h, gi, f"{q['que'].capitalize()} {i + 1}")
    D["suelo"] and D["suelo"].get("color") and _tine(D["suelo"]["color"])
    if _otra(S) is not None: pass                              # la tierra que rodea un lago ya llega al horizonte (ribera.py)
    elif not mar or D["fondos"] or D["relieve"] or any(p[0] != "menuda" for p in plan): from clima import SUELOS; su = D["suelo"] or {}; c = su.get("color"); quita.append(_llanura(col, S, (c, c) if c else ("#d2bb93",) * 2 if mar else SUELOS.get(su.get("que") or (q if (q := getattr(S, "que_suelo", None)) in ("nieve", "arena") else None) if not getattr(S, "calle", None) else None, ("#7d8458", "#6d6a48"))[:2], mar))
    for i, q in enumerate(D["fondos"]):
        if q["que"] == "arboles": quita += [] if mar else _arboleda(q, D, V, S, az); continue
        o = _horizonte(q, i, D, col, S, semilla, mar); o and quita.append(o)
    if verde: quita += hierba(col, az, np.vectorize(S.alto, otypes=[float]), (-13.0, 13.0, -9.0, 19.0), (lambda X, Y: 1.0 - suave(0.05, 0.55, S.camino[0](X, Y))) if getattr(S, "camino", None) else None, S, 1.0, D.get("corta"))
    return quita


CAMPO = {"suelo": None, "relieve": None, "plantas": [], "obras": [], "fondos": [{"clase": "fondo", "que": "arboles"}], "estacion": None}      # lo que rodea a lo que está en medio del campo sin que nadie lo describa (el huerto de modulos.py)
MATORRAL = dict(que="matorral", forma="copa", especie="arbusto", alto=(2.0, 3.6), color="#5b7038")


def _arboleda(q, D, V, S, az):
    """Una fila de árboles a lo lejos: los mismos del sitio, copiados con menos hojas, donde acaba lo que se detalla."""
    de = [p for p in D["plantas"] if LU.PLANTAS[p["que"]]["forma"] in ("copa", "aguja")]; de = [{**LU.PLANTAS[p["que"]], "que": p["que"], "pinta": p.get("color")} for p in de] or [{**LU.PLANTAS["abeto" if getattr(S, "nevado", False) else "arbol"], "que": "arbol"}]; otra = _otra(S); r = []
    hacia = lambda: az.normal(90, 26) if az.random() < 0.45 else az.uniform(12, 168)      # más donde mira una cámara de frente, y bastantes donde mira la que ve en diagonal a quien trabaja
    for i in range(int(165 * q.get("mas", 1.0))):
        if otra is not None: x, y = otra.punto(az.uniform(35, 145), 30 + 55 * az.random()); z = float(otra.alto(x, y))
        else: g, R = np.radians(hacia()), 48 + 62 * az.random(); x, y = R * np.cos(g), R * np.sin(g); z = _lejos(S, x, y)
        p = de[int(az.integers(len(de)))]; r.append(V.planta(p, float(x), float(y), z, float(az.uniform(*p["alto"])) * 1.15, None, f"Arbol lejano {i + 1}"))
        if otra is None and i % 2 == 0: g, R = np.radians(hacia()), 46 + 26 * az.random(); x, y = float(R * np.cos(g)), float(R * np.sin(g)); r.append(V.planta(MATORRAL, x, y, _lejos(S, x, y), float(az.uniform(*MATORRAL["alto"])), None, f"Matorral lejano {i // 2 + 1}"))      # al pie, matorral: entre los troncos no se ve el cielo
    return r


def a_la_vista(D, plan, mar):
    """Lo que se ha descrito y tendría que verse, para elegir desde dónde se enseña el sitio (`corros.situa`): cada cosa con su sitio, su alto y su radio, y lo que asoma a lo lejos, con su arco."""
    alto = lambda clase, q, h: max(q["torre"], q["piso"] * q["pisos"] + 2.0) if clase == "obra" else h
    return [(q.get("nombre") or q["que"], x, y, float(alto(clase, q, h)), m) for clase, q, x, y, _, h, m in plan if clase != "menuda"], [(q["que"], *_arco(q, mar)) for q in D["fondos"] if not (mar and q["que"] == "arboles")]


def dicho(D, plan, avisos):
    """Lo que ha salido del sitio, para el informe: cuántas de cada cosa. Avisa de lo que no ha cabido."""
    r = {}; [r.__setitem__(p[1].get("nombre") or p[1]["que"], r.get(p[1].get("nombre") or p[1]["que"], 0) + 1) for p in plan if p[0] != "menuda"]; [r.__setitem__(p[1]["que"], "a manchas") for p in plan if p[0] == "menuda"]; [r.__setitem__(q["que"], "al fondo") for q in D["fondos"]]; D["relieve"] and r.__setitem__(D["relieve"]["que"], "el terreno"); D.get("camino") and r.__setitem__(D["camino"]["que"], "por donde se anda")
    for q in (*D["obras"], *D["plantas"]):
        n, pide = r.get(q.get("nombre") or q["que"], 0), int(q.get("cuantas") or 1)
        if isinstance(n, int) and n < min(pide, TOPE): avisos.append(f"escenario: {q.get('nombre') or q['que']}: " + (f"solo caben {n} de {pide}" if n else "no cabe sin tapar a la gente ni caer al agua; se queda fuera"))
    return r


def _tine(color):
    """El color que se pide para el suelo («arena blanca»), sobre el que tiene: se queda su grano y sus manchas."""
    for m in bpy.data.materials:
        if not m.node_tree or not m.name.startswith(("Suelo", "Arena de la playa")): continue
        b = m.node_tree.nodes.get("Principled BSDF"); s = b.inputs["Base Color"]
        if not s.is_linked: continue
        n = nodos(m.node_tree); de = s.links[0].from_socket; gris = n("ShaderNodeHueSaturation", _ent={"Saturation": 0.25, "Value": 1.35, "Color": de}).outputs[0]; m.node_tree.links.new(n("ShaderNodeMix", data_type="RGBA", blend_type="SOFT_LIGHT", _ent={"Factor": 0.85, 6: gris, 7: lineal(color)}).outputs[2], s)


def _menudas(q, col, S, az, semilla, mar):
    """Hierba alta y flores: miles, repartidas a manchas con Geometry Nodes por el suelo seco, y ninguna donde se pisa."""
    a = q["alto"]; moldes = bpy.data.collections.new("Moldes de " + q["que"]); col.children.link(moldes); [FORMAS[q["forma"]](moldes, float(h) * q.get("talla", 1.0), q["color"], np.random.default_rng(semilla + 7 * i)) for i, h in enumerate(np.linspace(*a, VARIANTES))]; zona = q.get("donde")
    n = int(np.clip(2400 / q["cada"] * q.get("mas", 1.0), 30, 2600)); P, E, G = [], [], []
    while n > 0:
        n -= 1; x, y = _en(zona or "alrededor", az, 0.0, mar or _otra(S) is not None, None, 0.6)
        if q["forma"] == "hojarasca": x, y = az.uniform(-10, 10), az.uniform(-7.5, 17)
        if np.hypot(x, y) < q["cerca"] or GE.ruido2(np.array([x / 5.0]), np.array([y / 5.0]), semilla)[0] < (-0.12 if q["forma"] != "hojarasca" else -0.6) or S.honda is not None and S.honda(x, y) > 0.005 or any(np.hypot(x - u, y - v) < w * 0.8 for u, v, w in S.sitios.c): continue
        P.append((x, y, S.alto(x, y) - 0.01)); E.append(az.uniform(0.7, 1.25)); G.append(az.uniform(0, 6.28))
    o = malla(q["que"].capitalize(), P, [], col); [o.data.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.array(v, np.float32)) for k, v in (("escala", E), ("giro", G))]; g = bpy.data.node_groups.new("Reparte " + q["que"], "GeometryNodeTree"); g.is_modifier = True; g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); n = nodos(g); at = lambda k: n("GeometryNodeInputNamedAttribute", data_type="FLOAT", _ent={"Name": k}).outputs[0]
    i = n("GeometryNodeInstanceOnPoints", _ent={"Points": n("GeometryNodeMeshToPoints", _ent={"Mesh": n("NodeGroupInput").outputs[0]}).outputs[0], "Instance": n("GeometryNodeCollectionInfo", _ent={"Collection": moldes, "Separate Children": True, "Reset Children": True}).outputs[0], "Pick Instance": True, "Instance Index": n("FunctionNodeRandomValue", data_type="INT", _ent={4: 0, 5: VARIANTES - 1, "Seed": 3}).outputs[2], "Rotation": n("ShaderNodeCombineXYZ", _ent={"Z": at("giro")}).outputs[0], "Scale": at("escala")}); g.links.new(i.outputs[0], n("NodeGroupOutput").inputs[0]); o.modifiers.new("Reparte", "NODES").node_group = g; return [o]
