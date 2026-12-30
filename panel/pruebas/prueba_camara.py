"""    python panel/pruebas/prueba_camara.py

La cámara del estilo «3D realista» (motor/taller/estudio/encuadre.py), lo que se puede comprobar sin Blender: que a un menor se le saca de cuerpo entero y nunca por detrás, aunque se pida; que dos que están frente a
frente se ven los dos de perfil; que a quien se agacha se le ve entero todo el plano, sin medio cuadro vacío; y que a un adulto se le encuadra como se diga. La gente es de números: dónde tiene los ojos, la cadera y los pies."""
import json
import sys
import tempfile
import types
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace as N

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "motor" / "taller" / "estudio"))
sys.stdout.reconfigure(encoding="utf-8")


class Vector:
    """Lo justo del de Blender."""
    def __init__(s, q): s.v = np.array(list(q), float)
    length = property(lambda s: float(np.linalg.norm(s.v)))
    def __iter__(s): return iter(s.v)
    def __add__(s, o): return Vector(s.v + np.array(list(o)))
    def __sub__(s, o): return Vector(s.v - np.array(list(o)))
    def __mul__(s, k): return Vector(s.v * k)
    __rmul__ = __mul__
    def cross(s, o): return Vector(np.cross(s.v, o.v))
    def normalize(s): s.v = s.v / max(1e-12, s.length)
    def normalized(s): return Vector(s.v / max(1e-12, s.length))


class Objetos(list):
    def get(s, n, d=None): return next((o for o in s if o.name == n), d)


class Objeto: ...


bpy = types.ModuleType("bpy"); bpy.data = N(objects=Objetos()); bpy.types = N(Object=Objeto, NodeSocket=object); bpy.context = N(evaluated_depsgraph_get=lambda: None); bpy.path = N(abspath=str)
mu = types.ModuleType("mathutils"); mu.Vector, mu.Matrix, mu.Quaternion, mu.Euler = Vector, object, object, object; bv = types.ModuleType("mathutils.bvhtree"); bv.BVHTree = object; kd = types.ModuleType("mathutils.kdtree"); kd.KDTree = object
sys.modules.update({"bpy": bpy, "mathutils": mu, "mathutils.bvhtree": bv, "mathutils.kdtree": kd, "bmesh": types.ModuleType("bmesh")})
import encuadre as EN      # noqa: E402
import variacion as V      # noqa: E402
from movimiento import _hacia      # noqa: E402

fallos = 0
def comprueba(que, ok, detalle=""):
    global fallos; fallos += not ok; print(f"  {'✓' if ok else '✗'} {que}{'' if ok else f'  ({detalle})'}")


class Escena(dict):
    render = N(resolution_x=1080, resolution_y=1920)
    def __init__(s): s.timeline_markers = Marcas()
    def frame_set(s, f): ...
    def ray_cast(s, *a, **k): return False, None


class Marcas(list):
    def new(s, n, frame): m = N(name=n, frame=frame, camera=None); s.append(m); return m


TOTAL = 90
def quien(x=0.0, y=0.0, giro=0.0, alto=1.7, agacha=None, anda=None):
    """Lo que da `pistas` de una persona: ojos, boca, coronilla, barbilla, cara, pecho, cadera y pies. `agacha`: cuánto baja (metros) y cuánto echa la cabeza hacia delante, a mitad de plano. `anda`: hacia dónde va, en m."""
    t = np.linspace(0, 1, TOTAL); w = np.sin(np.pi * t) ** 2; f = _hacia(giro); R = np.zeros((TOTAL, 8, 3)); b, d = agacha or (0, 0); o = np.array([x, y, 0.0]) + (np.outer(t, [*anda, 0.0]) if anda else 0)
    for i, z in enumerate((alto - 0.095, alto - 0.155, alto, alto - 0.2)): R[:, i] = o + np.outer(w * d, [*f, 0]) + np.outer(np.ones(TOTAL), [0, 0, z]) - np.outer(w * b, [0, 0, 1])
    R[:, 4] = R[:, 5] = [*f, 0]; R[:, 6] = o + [0, 0, 0.53 * alto] - np.outer(w * 0.6 * b, [0, 0, 1]); R[:, 7] = o; return R


def rueda(gente, lista, menores=()):
    """`planos` de verdad, con esa gente: por cada plano, {plano, lado, alto, CP, lente}, y lo que avisa."""
    P = []; EN.pistas = lambda *a, **k: gente; EN._a_solas = lambda *a: nullcontext(); EN._esta = lambda f: None; EN._rellena = lambda *a: None; EN._menores = lambda g: set(menores)
    def graba(col, nombre, CP, lente, f0): P.append((CP, lente)); return N(name=nombre, data=N(dof=N(keyframe_insert=lambda *a, **k: True)), animation_data=N(action=None))
    EN._graba = graba; hechos, avisos = EN.planos(Escena(), None, lista, {k: N(rig=N(), alto=float(r[0, 2, 2])) for k, r in gente.items()}, TOTAL); return [{**h, "CP": c, "lente": l} for h, (c, l) in zip(hechos, P)], avisos


def cuadro(p, j, q, asp=1080 / 1920):
    """Dónde cae un punto en el fotograma `j` del plano: (x, y) de 0 a 1, desde la esquina de arriba a la izquierda."""
    c, o = p["CP"][j]; F = (c - o) / np.linalg.norm(c - o); r = np.cross(F, (0, 0, 1.0)); r /= np.linalg.norm(r); u = np.cross(r, F); v = np.array(q) - o; z = v @ F; h = 18 / p["lente"]; return 0.5 + (v @ r) / z / (2 * h * asp), 0.5 - (v @ u) / z / (2 * h)


def detras(p, r, j=0): c, o = p["CP"][j]; d = (o - r[j, 0])[:2]; f = r[j, 5, :2]; return float(np.degrees(np.arccos(np.clip(d @ f / np.linalg.norm(d), -1, 1))))


print("A un menor")
nina = quien(giro=180, alto=1.36, anda=(0.0, 1.5)); p, av = rueda({"niña": nina}, [{"plano": "entero", "a": "niña"}], {"niña"})
comprueba("si se aleja, no se le mira por detrás", detras(p[0], nina) <= 101, f"{detras(p[0], nina):.0f}°")
p, av = rueda({"niña": nina}, [{"plano": "entero", "a": "niña", "lado": 0}], {"niña"}); comprueba("ni aunque lo pida el plano, y se avisa", detras(p[0], nina) <= 101 and any("por detrás" in a for a in av), (round(detras(p[0], nina)), av))
de = quien(giro=-152, alto=1.24); p, av = rueda({"niña": de}, [{"plano": "entero", "a": "niña", "lado": 100}], {"niña"}); comprueba("pedido un poco por detrás, la cámara se queda lo más cerca de donde se pidió", 100 < p[0]["lado"] <= 120 and detras(p[0], de) <= 101 and any("por detrás" in a for a in av), (p[0]["lado"], round(detras(p[0], de)), av))
de = quien(giro=20, alto=1.36)
for que, q in {"un detalle": {"plano": "detalle"}, "un plano que apunta a media altura": {"plano": "primer", "apunta": 0.45}, "uno pegado y desplazado": {"plano": "medio", "apunta": 0.5, "alto": 0.5}}.items():
    p, av = rueda({"niña": de}, [{**q, "a": "niña"}], {"niña"}); pies, cab = (cuadro(p[0], 0, de[0, i])[1] for i in (7, 2)); comprueba(f"{que} pasa a ser de cuerpo entero, y se avisa", p[0]["plano"] == "entero" and 0 < cab < pies < 1 and any("cuerpo entero" in a for a in av), (p[0]["plano"], round(cab, 2), round(pies, 2), av))
p, _ = rueda({"niña": de}, [{"plano": "primer", "a": "niña"}], {"niña"}); y = cuadro(p[0], 0, de[0, 0])[1]; comprueba("su cara, de cerca, sí", p[0]["plano"] == "primer" and 0.2 < y < 0.5 and detras(p[0], de) < 60, (p[0]["plano"], y))
for x in (0.55, -0.55):
    papa = quien(x, 0.0, 180, 1.8, anda=(0.0, 1.5)); p, av = rueda({"niña": nina, "padre": papa}, [{"plano": "conjunto", "lado": 10}], {"niña"}); o = p[0]["CP"][0][1]
    comprueba(f"yendo con su padre, {'a su izquierda' if x < 0 else 'a su derecha'}, tampoco por detrás, y ella va delante", detras(p[0], nina) <= 101 and np.linalg.norm(o - nina[0, 0]) < np.linalg.norm(o - papa[0, 0]), (round(detras(p[0], nina)), p[0]["lado"]))
p, av = rueda({"niña": nina}, [{"plano": "gran_general", "a": "niña", "lado": 0}], {"niña"}); comprueba("en un plano muy abierto, como a cualquiera", detras(p[0], nina) > 150, f"{detras(p[0], nina):.0f}°")

print("A un adulto")
ana = quien(giro=20); p, av = rueda({"ana": ana}, [{"plano": "detalle", "a": "ana", "apunta": 0.55, "lado": 30}]); comprueba("se le encuadra como se diga", p[0]["plano"] == "detalle" and p[0]["lado"] == 30 and not av, (p[0]["plano"], p[0]["lado"], av))
lejos = quien(giro=180, anda=(0.0, 1.5)); p, av = rueda({"ana": lejos}, [{"plano": "entero", "a": "ana"}]); comprueba("y a quien se aleja se le acompaña de lado", detras(p[0], lejos) <= EN.ESPALDA + 1, f"{detras(p[0], lejos):.0f}°")

print("Dos frente a frente")
for g in (0, 35, -50, 90):
    a, b = _hacia(g + 90) * 0.45, _hacia(g - 90) * 0.45; A, B = quien(*a, giro=g - 90), quien(*b, giro=g + 90, alto=1.8); p, _ = rueda({"ana": A, "leo": B}, [{"plano": "conjunto"}]); d = [detras(p[0], x) for x in (A, B)]
    comprueba(f"la cámara va a un lado de los dos, y se ven de perfil (la línea, a {g}°)", all(45 <= x <= 130 for x in d), [round(x) for x in d])
A, B = quien(-0.4), quien(0.4, alto=1.8); p, _ = rueda({"ana": A, "leo": B}, [{"plano": "conjunto"}]); comprueba("dos que miran al mismo lado, de frente", abs(p[0]["lado"]) < 1, p[0]["lado"])

print("Quien se agacha")
for alto, ag in ((1.36, (0.55, 0.40)), (1.75, (0.75, 0.55)), (1.62, (0.95, 0.30))):
    r = quien(giro=30, alto=alto, agacha=ag); p, _ = rueda({"ana": r}, [{"plano": "entero", "a": "ana"}]); q = [[cuadro(p[0], j, r[j, i]) for i in (2, 6, 7)] for j in range(0, TOTAL, 6)]; X = [x for f in q for x, _ in f]; Y = [y for f in q for _, y in f]
    comprueba(f"se le ve entero todo el plano, de la coronilla a los pies ({alto} m, baja {ag[0]} m)", min(X) > 0.04 and max(X) < 0.96 and min(Y) > 0.0 and max(Y) < 0.98, [round(v, 2) for v in (min(X), max(X), min(Y), max(Y))]); m = q[len(q) // 2]; comprueba("y agachado no deja medio cuadro vacío", m[0][1] < 0.62, round(m[0][1], 2))

print("Quien anda mucho en un plano entero")
for que, g, va in (("hacia la cámara", 0, (0.0, -6.0)), ("de lado", 90, (6.0, 0.0)), ("alejándose", 180, (0.0, 6.0)), ("en diagonal", 40, (3.8, -4.6))):
    r = quien(giro=g, anda=va); p, _ = rueda({"ana": r}, [{"plano": "entero", "a": "ana"}]); q = [[cuadro(p[0], j, r[j, i]) for i in (2, 7)] for j in range(0, TOTAL, 5)]; X = [x for f in q for x, _ in f]; Y = [y for f in q for _, y in f]
    comprueba(f"{que}: se le ve de la coronilla a los pies de principio a fin", min(X) > 0.03 and max(X) < 0.97 and min(Y) > 0.0 and max(Y) < 0.99, [round(v, 2) for v in (min(X), max(X), min(Y), max(Y))])

print("La luz de una cara que entra y sale de la sombra")
anda = lambda n, v=1.35: np.c_[np.arange(n) * v / 30, np.zeros(n), np.full(n, 1.6)]
TL = lambda da, n=240, de=1, v=1.35: EN.tramos_de_luz(da, anda(n, v), de)
comprueba("al sol todo el plano, un trozo: se mide una vez, como siempre", TL([1.0] * 60) == [(1, 240)], TL([1.0] * 60))
q = TL([1.0] * 35 + [0.0] * 25); comprueba("del sol a la sombra, dos, y el corte donde entra", len(q) == 2 and abs(q[0][1] - 140) <= 8 and q[1][0] == q[0][1] + 1 and q[1][1] == 240, q)
q = TL([1.0] * 20 + [0.25] + [1.0] * 39); comprueba("la sombra de una rama que pasa no cuenta", len(q) == 1, q)
q = TL([1, 0] * 30, de=31); comprueba("ni aunque sean muchas: como mucho, cinco trozos, seguidos y del principio al final", 1 <= len(q) <= 4 and q[0][0] == 31 and q[-1][1] == 270 and all(b[0] == a[1] + 1 for a, b in zip(q, q[1:])), q)
q = TL([0, 0, 0, 1, 1, 1, 1, 1] * 8, n=256); comprueba("a franjas largas, también", 2 <= len(q) <= 5 and q[0][0] == 1 and q[-1][1] == 256 and all(b[0] == a[1] + 1 and a[1] - a[0] >= 8 for a, b in zip(q, q[1:])), q)
q = TL(None); comprueba("sin sol, de noche: uno por cada tres metros que anda", len(q) == 3 and q[0][0] == 1 and q[-1][1] == 240, q)
comprueba("y quien está quieto, uno", TL(None, v=0.0) == [(1, 240)], TL(None, v=0.0))

print("Quién es menor lo dice la ficha de su cuerpo")
with tempfile.TemporaryDirectory() as d:
    for n, e, si in (("nino", 0.1875, True), ("casi", 0.33, True), ("adulta", 0.5, False), ("mayor", 0.95, False)): (Path(d) / f"{n}.json").write_text(json.dumps({"cuerpo": {"age": e}}), encoding="utf-8"); comprueba(f"{n}: {'sí' if si else 'no'}", V.es_menor(f"{d}/{n}.blend") is si, V.es_menor(f"{d}/{n}.blend"))
    comprueba("sin ficha, no se sabe, y no falla", V.es_menor(f"{d}/nadie.blend") in (False, None))

print("\n" + ("TODO BIEN" if not fallos else f"{fallos} FALLOS")); sys.exit(bool(fallos))
