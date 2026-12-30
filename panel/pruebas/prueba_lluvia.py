"""    python panel/pruebas/prueba_lluvia.py

La lluvia del estilo «3D realista» (motor/taller/estudio: gotas.py, clima.py, nube.py), lo que se puede comprobar sin Blender: que una gota baja por la tela y no sube, que en llano se la bebe la tela y
en el borde gotea, que el agua llega antes al centro de la mancha que a su borde, que cada trozo de tela tiene su trozo de mapa y ninguno lo comparte, que el mapa se lee igual que se escribió, qué
materiales son de madera, cuánta luz da cada cielo, y que la misma semilla da la misma nube y las mismas gotas (sin eso no se podría repartir un vídeo entre máquinas)."""
import struct
import sys
import tempfile
import types
import zlib
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "motor" / "taller" / "estudio"))
sys.stdout.reconfigure(encoding="utf-8")


class Vector:
    """Lo justo del de Blender."""
    def __init__(s, q): s.v = np.array(list(q), float)
    x, y, z = (property(lambda s, i=i: float(s.v[i])) for i in range(3))
    length = property(lambda s: float(np.linalg.norm(s.v)))
    def __iter__(s): return iter(s.v)
    def __add__(s, o): return Vector(s.v + o.v)
    def __sub__(s, o): return Vector(s.v - o.v)
    def __mul__(s, k): return Vector(s.v * k)
    def __truediv__(s, k): return Vector(s.v / k)
    def dot(s, o): return float(s.v @ o.v)
    def cross(s, o): return Vector(np.cross(s.v, o.v))
    def normalized(s): return Vector(s.v / max(1e-12, np.linalg.norm(s.v)))
    def copy(s): return Vector(s.v)


class Tabla:
    """Una tela plana, inclinada `grados` hacia la cámara, de 1 m de largo: lo que hace un BVHTree."""
    def __init__(s, grados): a = np.radians(grados); s.n = np.array([0, -np.sin(a), np.cos(a)]); s.baja = np.array([0, -np.cos(a), -np.sin(a)])
    def find_nearest(s, p): q = np.array(list(p)); q = q - s.n * (q @ s.n); t = q @ s.baja; q = q + s.baja * (np.clip(t, 0, 1) - t); return Vector(q), Vector(s.n), 0, 0.0


for n, d in (("bpy", {}), ("mathutils", {"Vector": Vector}), ("mathutils.bvhtree", {"BVHTree": object})): sys.modules[n] = types.ModuleType(n); sys.modules[n].__dict__.update(d)
import cambios as CA      # noqa: E402
import clima as CL      # noqa: E402
import gotas as GO      # noqa: E402
import nube as NU      # noqa: E402

fallos: list[str] = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


print("una gota")
def rueda(grados, semilla=1, desde=0.1, largo=0.4, v0=0.15): A = Tabla(grados); return GO._rueda(A, Vector(A.baja * desde), Vector(A.n), np.random.default_rng(semilla), (0.0, 0.0), 0.0025, largo, v0)      # noqa: E704
de_pie, cae = rueda(80); z = [p.z for _, p, _ in de_pie]; r = [x for *_, x in de_pie]
comprueba("por una tela de pie baja, y nunca sube", len(z) > 10 and max(np.diff(z)) < 1e-6 and z[0] - z[-1] > 0.05, z[:4])
comprueba("va a tirones: unas veces corre y otras se para", np.ptp(np.diff(z)) > 0.004)
comprueba("y pierde agua por el camino", r[-1] < 0.95 * r[0] and all(b <= a + 1e-9 for a, b in zip(r, r[1:])))
comprueba("cuanto más de pie, más corre", z[0] - z[-1] > 1.5 * (lambda q: q[0][1].z - q[-1][1].z)(rueda(20)[0]))
comprueba("en llano no rueda: se la bebe la tela", len(rueda(3)[0]) == 1 and not rueda(3)[1])
borde, cae = rueda(85, desde=0.93, largo=0.6)
comprueba("al llegar al dobladillo gotea", cae and abs(borde[-1][1].z + np.sin(np.radians(85))) < 0.01, (cae, borde[-1][1].z))
comprueba("misma semilla, mismo camino; otra, otro", [tuple(p) for _, p, _ in rueda(80)[0]] == [tuple(p) for _, p, _ in de_pie] != [tuple(p) for _, p, _ in rueda(80, 2)[0]])
ve, w = GO._pesos(np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], float), np.array([(0, 1, 2, 3)]), 0, np.array([0.3, 0.6, 0.0])); C = np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], float)
comprueba("cuelga de tres puntos de la tela, y vuelve a salir donde estaba", np.allclose((C[ve] * w[:, None]).sum(0), [0.3, 0.6, 0]) and abs(w.sum() - 1) < 1e-9, (ve, w))

print("el mapa de lo mojado")
F = np.arange(4 * 50).reshape(-1, 4); n, col, S, uv = GO._losetas(F, 0.012); lo, hi = uv.min(1) * S, uv.max(1) * S
comprueba("cada cara tiene su trozo, y ninguno se pisa", len({tuple(np.floor(a).astype(int) // n) for a in lo}) == 50 and (np.floor(lo) // n == np.floor(hi) // n).all() and (hi < S).all(), (n, col, S))
comprueba("una prenda con muchísimas caras no pide un mapa enorme", GO._losetas(np.zeros((60000, 4)), 0.006)[2] <= 2048)
g = np.linspace(-0.03, 0.03, 61); P = np.array([(x, y, 0.0) for x in g for y in g]); d = np.hypot(P[:, 0], P[:, 1]); T, Q = GO._llegadas(P, [(0, 0, 0, 2.0, 0.003, 0.010)])
comprueba("el agua llega al centro cuando cae la gota", abs(T[d.argmin()] - 2.0) < 1e-3, T[d.argmin()])
comprueba("y al borde, más tarde: la mancha crece", T[(d > 0.0075) & (d < 0.0082)].min() > 2.4, T[(d > 0.0075) & (d < 0.0082)].min())
comprueba("más allá no llega nunca", (Q[d > 0.0125] == 0).all() and not np.isfinite(T[d > 0.02]).any())
comprueba("el borde no es un corte", ((Q > 0.05) & (Q < 0.95)).sum() > 20)
T2 = GO._llegadas(P, [(0, 0, 0, 2.0, 0.003, 0.010), (0.004, 0, 0, 5.0, 0.003, 0.020)])[0]
comprueba("donde ya estaba mojado, la segunda gota no cambia nada", np.allclose(T2[d < 0.008], T[d < 0.008]))
F2 = np.array([(i, i + 1, i + 12, i + 11) for i in range(10)]); T3, Q3 = np.full(10 * 25, 9.0), np.ones(10 * 25); T3[:75] = -1; H = GO._humedad(T3, Q3, F2, 5, 22).reshape(10, 5, 5)
comprueba("la zona que ya venía mojada está húmeda, y se va secando hacia la que no", 0.6 < H[0].mean() <= 1 and H[0].mean() > H[4].mean() > H[9].mean() and np.allclose(H[3][:, -1], H[4][:, 0]) and not GO._humedad(T3 + 5, Q3, F2, 5, 22).any(), [round(float(x.mean()), 2) for x in H])
im = Path(tempfile.mkdtemp()) / "m.png"; G = np.random.default_rng(0).integers(0, 65536, (7, 5, 3)).astype(np.uint16); GO._png16(im, G); b = im.read_bytes(); w, h, bits, tipo = struct.unpack(">IIBB", b[16:26]); i = b.index(b"IDAT"); q = np.frombuffer(zlib.decompress(b[i + 4:i + 4 + struct.unpack(">I", b[i - 4:i])[0]]), np.uint8).reshape(h, -1); im.unlink(); im.parent.rmdir()
comprueba("se guarda con 16 bits, sin perder nada", (w, h, bits, tipo) == (5, 7, 16, 2) and (q[:, 0] == 0).all() and (np.frombuffer(q[:, 1:].tobytes(), ">u2").reshape(h, w, 3)[::-1] == G).all())

print("la madera y la luz")
class Material(dict):      # noqa: E701
    def __init__(s, name, **mas): super().__init__(mas); s.name = name
si, no = ("Tablón 0", "Madera de cerca", "Traviesa", "Tabla 2", "Parquet", "Muelle viejo", "Tronco"), ("Losa", "Asfalto", "Hierba", "Tela roja", "Verde de vagón", "Acero", "Pintura")
comprueba("la madera se reconoce por su nombre", all(CL.es_madera(Material(x)) for x in si) and not any(CL.es_madera(Material(x)) for x in no), [x for x in si if not CL.es_madera(Material(x))] + [x for x in no if CL.es_madera(Material(x))])
comprueba("y si el material lo dice, manda lo que dice", CL.es_madera(Material("Suelo del salón", superficie="madera")) and not CL.es_madera(Material("Tablón de plástico", superficie="plastico")))
quita = {k: round(CA._azul_de_mas(CA.de_cielo(k)), 2) for k in ("tarde", "mediodia", "mañana andina", "tarde nublada", "noche despejada", "noche clara")}
comprueba("la luz de un cielo despejado no deja azul lo blanco a la sombra; la de uno nublado y la de la noche se quedan como estaban", all(0.25 < quita[k] < 0.75 for k in ("tarde", "mediodia", "mañana andina")) and not quita["tarde nublada"] and not quita["noche despejada"] and not quita["noche clara"], quita)
luz = {k: CA._claridad(CA.de_cielo(k)) for k in ("mediodia", "mañana andina", "tarde lluviosa", "tarde de tormenta", "noche despejada")}
comprueba("un cielo de lluvia da menos luz que uno de sol, y uno de tormenta, menos que uno de lluvia", luz["tarde de tormenta"] < luz["tarde lluviosa"] < 0.65 * luz["mediodia"] and luz["noche despejada"] < 0.1, {k: round(v, 3) for k, v in luz.items()})
comprueba("con lluvia también baja el sol", CL.CONDICION["tormenta"][0] < CL.CONDICION["lluvia"][0] < 0.25 * CL.CONDICION["soleado"][0])

print("la nieve que cae")
comprueba("nevada está en todas las tablas del tiempo, como las demás", all("nevada" in t for t in (CL.CONDICION, CL.NUBES)) and all(CL.SINONIMO[k] == "nevada" for k in ("nieve", "nevando", "ventisca")) and set(CL.CONDICION) - {"despejado"} == set(CL.NUBES))
comprueba("bajo la nieve hay menos sol que en un día claro, y más luz que bajo la lluvia", CL.CONDICION["nevada"][0] < 0.25 * CL.CONDICION["soleado"][0] and luz["tarde lluviosa"] < CA._claridad(CA.de_cielo("tarde nevada")) < 1.2 * CA._claridad(CA.de_cielo("tarde nublada")), (CA._claridad(CA.de_cielo("tarde nevada")), CA._claridad(CA.de_cielo("tarde nublada"))))

print("la nube")
for k, c in NU.CLASES.items():
    B = NU._bultos(np.random.default_rng(4), c, k); otra = NU._bultos(np.random.default_rng(4), c, k)
    comprueba(f"{k}: la misma semilla, la misma forma, y cabe en su caja", B == otra and all(abs(a[0]) < 0.5 and abs(a[1]) < 0.5 and 0 < a[2] < 0.95 for a, _ in B) and all(x > 0 for _, r in B for x in r), B[:2])
comprueba("la de tormenta es la más densa y la de panza más oscura", max(NU.CLASES, key=lambda k: NU.CLASES[k]["densa"]) == "tormenta" and min(NU.CLASES, key=lambda k: int(NU.CLASES[k]["gris"][1:3], 16)) == "tormenta")
fuente = {n: (RAIZ / "motor" / "taller" / "estudio" / f"{n}.py").read_text(encoding="utf-8") for n in ("gotas", "nube", "clima")}
comprueba("nada de cachés: todo sale del fotograma", not any(x in t for t in fuente.values() for x in ("ptcache", "FLUID", "particle_systems", "bake(")))

print(f"\n{'todo bien' if not fallos else f'{len(fallos)} fallos: ' + '; '.join(fallos)}")
sys.exit(1 if fallos else 0)
