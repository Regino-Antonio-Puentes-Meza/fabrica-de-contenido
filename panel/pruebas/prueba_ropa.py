"""    python panel/pruebas/prueba_ropa.py

Cada prenda en su sitio, en el «3D realista» (motor/taller/estudio/retoques.py), con un Blender de mentira que sabe de mallas: de dos prendas que
se montan se sabe cuál va por dentro; las dos piezas ceñidas de un bañador no se asoman una a través de la otra; y la piel que se sale de una
camisa se hunde, solo ella y la de alrededor que no se ve. Que el dibujo de una tela no se estire, en ninguna parte de la prenda; que quien no
dice de qué color va no salga siempre igual; y que un vestido largo se cosa en cualquier cuerpo."""
import json
import sys
import types
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
try:
    import numpy as np
except ImportError:
    print("SIN NUMPY: no se puede probar (viene con Blender; aquí, python3-numpy)")
    sys.exit(0)

AQUI = Path(__file__).resolve().parent
EST = AQUI.parents[1] / "motor" / "taller" / "estudio"
sys.path[:0] = [str(EST), str(AQUI)]
import bpy_falso  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if str(detalle) != "" and not ok else ""))
    if not ok:
        fallos.append(que)


class Vector(np.ndarray):
    """Lo justo del de Blender: tres números que se suman, se restan y se multiplican."""
    def __new__(cls, v): return np.array(list(v), float).view(cls)


class BVHTree:
    """Lo mismo que el de Blender, mirando todos los triángulos uno a uno."""
    def __init__(s, v, caras):
        s.T = np.array([[v[f[0]], v[f[i]], v[f[i + 1]]] for f in caras for i in range(1, len(f) - 1)], float)
        s.de = np.array([j for j, f in enumerate(caras) for _ in range(1, len(f) - 1)])
        n = np.cross(s.T[:, 1] - s.T[:, 0], s.T[:, 2] - s.T[:, 0])
        s.n = n / np.linalg.norm(n, axis=1, keepdims=True)

    @classmethod
    def FromPolygons(cls, v, caras): return cls([tuple(p) for p in v], caras)

    def ray_cast(s, o, d, hasta=1e9):
        o, d = np.asarray(o, float), np.asarray(d, float)
        a, e1, e2 = s.T[:, 0], s.T[:, 1] - s.T[:, 0], s.T[:, 2] - s.T[:, 0]
        h = np.cross(d, e2)
        det = (e1 * h).sum(1)
        inv = 1 / np.where(np.abs(det) < 1e-12, np.inf, det)
        w = o - a
        u, q = (w * h).sum(1) * inv, np.cross(w, e1)
        v, t = (q @ d) * inv, (e2 * q).sum(1) * inv
        ok = (np.abs(det) > 1e-12) & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 0) & (t <= hasta)
        if not ok.any():
            return None, None, None, None
        i = int(np.where(ok, t, np.inf).argmin())
        return Vector(o + d * t[i]), Vector(s.n[i]), int(s.de[i]), float(t[i])

    def find_nearest(s, p, hasta=1e9):
        p = np.asarray(p, float)
        x = p - (((p - s.T[:, 0]) * s.n).sum(1)[:, None] * s.n)      # sobre el plano de cada triángulo; si cae fuera de él, en el lado que esté más cerca
        L = [np.cross(s.T[:, (i + 1) % 3] - s.T[:, i], x - s.T[:, i]) for i in range(3)]
        den = np.all([(c * s.n).sum(1) >= -1e-12 for c in L], axis=0)
        c = [x]
        for i in range(3):
            a, e = s.T[:, i], s.T[:, (i + 1) % 3] - s.T[:, i]
            c.append(a + e * np.clip(((p - a) * e).sum(1) / (e * e).sum(1), 0, 1)[:, None])
        d = np.array([np.where(den, np.linalg.norm(c[0] - p, axis=1), np.inf), *(np.linalg.norm(q - p, axis=1) for q in c[1:])])
        j, i = np.unravel_index(int(d.argmin()), d.shape)
        return (None, None, None, None) if d[j, i] > hasta else (Vector(c[j][i]), Vector(s.n[i]), int(s.de[i]), float(d[j, i]))


bpy_falso.pon()
sys.modules["mathutils"].Vector, sys.modules["mathutils.bvhtree"].BVHTree = Vector, BVHTree
import reparto as RP  # noqa: E402
import retoques as RE  # noqa: E402
import variacion as V  # noqa: E402


class Lista(list):
    """Los puntos, las aristas o las caras de una malla, con sus `foreach_get` y `foreach_set`."""
    def foreach_get(s, que, a): a[:] = np.array([getattr(x, que) for x in s]).ravel()

    def foreach_set(s, que, a): [setattr(x, que, q) for x, q in zip(s, np.array(a, float).reshape(len(s), -1))]


class Capas(dict):
    """Las capas UV de una malla: un par de números por esquina de cada cara."""
    def __init__(s, n): s.n = n

    def new(s, name, do_init=True):
        s[name] = types.SimpleNamespace(data=types.SimpleNamespace(foreach_set=lambda _, v: setattr(s[name], "uv", np.array(v, float).reshape(-1, 2))))
        return s[name]


class Malla:
    def __init__(s, v, caras, grupos=None):
        B = BVHTree(v, caras)
        N = np.zeros((len(v), 3))
        for f, i in zip(caras, range(len(caras))):
            N[list(f)] += B.n[int(np.flatnonzero(B.de == i)[0])]
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        s.caras = caras
        s.vertices = Lista(types.SimpleNamespace(index=i, co=np.array(p, float), normal=n, groups=[types.SimpleNamespace(group=g, weight=1.0) for g in (grupos or {}).get(i, ())]) for i, (p, n) in enumerate(zip(v, N)))
        s.edges = Lista(types.SimpleNamespace(vertices=e) for e in sorted({tuple(sorted(x)) for f in caras for x in zip(f, (*f[1:], f[0]))}))
        s.polygons = Lista(types.SimpleNamespace(vertices=f, loop_total=len(f), normal=B.n[int(np.flatnonzero(B.de == i)[0])]) for i, f in enumerate(caras))
        s.loops = Lista(types.SimpleNamespace(vertex_index=i) for f in caras for i in f)
        s.materials, s.uv_layers = [], Capas(len(s.loops))

    def copy(s): return Malla([p.co for p in s.vertices], s.caras)

    def update(s): ...


class Cosa(dict):
    """Un objeto con su malla, sus modificadores y sus apuntes."""
    def __init__(s, malla, modificadores=(), **q): super().__init__(q); s.data, s.modifiers = malla, list(modificadores)


def tubo(r, z0, z1, alto=0.02, lados=48, sale=lambda a, z: 0.0, **q):
    """Un trozo de tronco: un cilindro abierto de radio `r`, mirando hacia fuera."""
    zs = np.linspace(z0, z1, int(round((z1 - z0) / alto)) + 1)
    an = np.linspace(0, 2 * np.pi, lados, endpoint=False)
    v = [((r + sale(a, z)) * np.cos(a), (r + sale(a, z)) * np.sin(a), z) for z in zs for a in an]
    return Malla(v, [(i * lados + j, i * lados + (j + 1) % lados, (i + 1) * lados + (j + 1) % lados, (i + 1) * lados + j) for i in range(len(zs) - 1) for j in range(lados)], **q)


radio = lambda o: np.hypot(*RE.coords(o.data.vertices)[:, :2].T)      # noqa: E731
alto = lambda o: RE.coords(o.data.vertices)[:, 2]      # noqa: E731
TELA = types.SimpleNamespace(type="SOLIDIFY", thickness=0.0012)

print("Cuál va por dentro")
camisa, pantalon = Cosa(tubo(0.170, 0.86, 1.40), pieza="arriba|a"), Cosa(tubo(0.155, 0.60, 1.02), pieza="abajo|b")
q = RE.cual_va_debajo(pantalon, camisa)
comprueba("el pantalón, bajo una camisa ancha", q[0] is pantalon and q[2] > 0.9, q)
q = RE.cual_va_debajo(Cosa(tubo(0.170, 0.60, 1.02)), metida := Cosa(tubo(0.158, 0.86, 1.40)))
comprueba("y una camisa metida, bajo el pantalón", q[0] is metida and q[2] > 0.9, q)
comprueba("si no se montan, ninguna", RE.cual_va_debajo(Cosa(tubo(0.155, 0.50, 0.80)), camisa) is None)

print("La falda de un bañador")
vuelta = lambda i, j: (i * RE.VUELTA + j) % (12 * RE.VUELTA)      # noqa: E731
falda = np.array([(vuelta(i, j), vuelta(i, (j + 1) % RE.VUELTA)) for i in range(12) for j in range(RE.VUELTA)] + [(vuelta(i, j), vuelta(i + 1, j)) for i in range(11) for j in range(RE.VUELTA)])
cuerpo = np.array([(i, i + 1) for i in range(2999)])
q = RE.de_la_falda(3000 + 12 * RE.VUELTA + 40, np.vstack([cuerpo, falda + 3000, cuerpo[:39] + 3000 + 12 * RE.VUELTA]))
comprueba("se sabe cuál es, entre el cuerpo del bañador y un lazo", q[3000:3000 + 12 * RE.VUELTA].all() and q.sum() == 12 * RE.VUELTA, int(q.sum()))
comprueba("y en uno que no lleva, ninguna", not RE.de_la_falda(3000, cuerpo).any())
comprueba("se corta con las mismas vueltas con que se la reconoce", f"M, F = {RE.VUELTA}, " in (EST / "cortes.py").read_text(encoding="utf-8"))

print("Las dos piezas de un bañador")
braga, top = Cosa(tubo(0.1508, 0.74, 1.10), [TELA], pieza="abajo|corte|x"), Cosa(tubo(0.1508, 0.94, 1.40), [TELA], pieza="arriba|corte|y")
antes = radio(top).copy()
comprueba("igual de ceñidas: se arreglan", RE._por_encima(top, braga, 1.0) is True)
r, z = radio(top), alto(top)
comprueba("donde se montan, la de arriba pasa por encima del grueso de la otra", r[z < 1.095].min() > 0.1508 + 0.0012 + 0.0004, r[z < 1.095].min())
comprueba("sin separarse más de lo justo", r.max() < 0.1508 + 0.0035, r.max())
comprueba("y poco a poco vuelve a su sitio: sin escalón, y arriba del todo como estaba", np.abs(np.diff([r[np.isclose(z, h)].mean() for h in np.unique(z)])).max() < 0.0012 and np.allclose(r[z > 1.36], antes[z > 1.36], atol=1.5e-4), np.round([r[np.isclose(z, h)].mean() for h in np.unique(z)], 4))
suelta = Cosa(tubo(0.165, 0.94, 1.40), [TELA], pieza="arriba|corte|y")
antes = radio(suelta).copy()
comprueba("una que va suelta no es cosa de esto, y no se toca", RE._por_encima(suelta, braga, 1.0) is False and np.array_equal(antes, radio(suelta)))
comprueba("ni las que no se montan", RE._por_encima(Cosa(tubo(0.1508, 1.20, 1.40), [TELA]), braga, 1.0) is False)

print("La piel que se sale de una camisa")
BULTO = lambda a, z: 0.012 * np.exp(-((a - np.pi) / 0.10) ** 2 - ((z - 1.20) / 0.018) ** 2)      # noqa: E731  un punto que sobresale más que la tela
hechas = {}


class Hecha:
    """La malla que se le da a los nodos: qué puntos de la piel, y cuánto se hunde cada uno."""
    def __init__(s, nombre):
        datos = types.SimpleNamespace(foreach_set=lambda _, v: setattr(s, "hunde", np.array(v)))
        hechas["malla"], s.name, s.attributes = s, nombre, types.SimpleNamespace(new=lambda *_: types.SimpleNamespace(data=datos))

    def from_pydata(s, v, _, caras): s.v, s.caras = np.array(v), caras


RE.bpy = types.SimpleNamespace(data=types.SimpleNamespace(meshes=types.SimpleNamespace(new=Hecha)))
RE.objeto, RE.coleccion = (lambda *_, **__: types.SimpleNamespace()), (lambda *_: None)
RE._nodos, RE._pon_nodos = (lambda *_: (None, None, None)), (lambda o, g, **k: hechas.update(puesto=k))


class Rig(dict):
    name = "ana_rig"


rig = Rig(alto=1.7)


def piel(sale=lambda a, z: 0.0, esconde=()):
    m = tubo(0.150, 0.80, 1.50, sale=sale, grupos={i: [0] for i in esconde})
    o = Cosa(m, [types.SimpleNamespace(type="MASK", show_render=True, vertex_group="Tapa x")] if len(esconde) else [])
    o.add_rest_position_attribute, o.vertex_groups = True, [types.SimpleNamespace(name="Tapa x", index=0)]
    return o


blusa = Cosa(tubo(0.156, 0.95, 1.40), pieza="arriba|a")
comprueba("si no se sale nada, no se pone nada", RE.piel_por_dentro(rig, piel(), [blusa]) == 0 and not hechas)
p = piel(BULTO)
fuera = int((radio(p) > 0.1562).sum())
n = RE.piel_por_dentro(rig, p, [blusa])
m = hechas["malla"]
r = np.hypot(m.v[:, 0], m.v[:, 1])
comprueba("lo que se sale, y nada más", 0 < fuera <= n <= fuera + 4, (fuera, n))
comprueba("se hunde hasta quedar por detrás de la tela", (r - m.hunde)[r > 0.156].max() < 0.1555, (r - m.hunde)[r > 0.156].max())
comprueba("y lo de alrededor, menos, para que no quede un pozo", 0 < m.hunde[(r < 0.156) & (m.hunde > 0)].max() < m.hunde.max(), m.hunde)
comprueba("solo por ahí", np.linalg.norm(m.v - [-0.156, 0, 1.20], axis=1).max() < 0.09, np.linalg.norm(m.v - [-0.156, 0, 1.20], axis=1).max())
hechas.clear()
comprueba("lo que ya está escondido no hace falta hundirlo", RE.piel_por_dentro(rig, piel(BULTO, esconde=range(len(p.data.vertices))), [blusa]) == 0 and not hechas)
corta = Cosa(tubo(0.156, 1.24, 1.40), pieza="arriba|a")
comprueba("ni la piel que está a la vista, por debajo del borde", RE.piel_por_dentro(rig, piel(BULTO), [corta]) == 0, hechas)

print("El dibujo de una tela")
HUESOS = json.dumps({f"{h}_{l}": [[s * x, 0, z], [0, 0, 0]] for l, s in (("l", 1), ("r", -1)) for h, x, z in (("upperarm", 0.18, 1.40), ("hand", 0.62, 1.05))})
rig2 = Rig(alto=1.7, huesos=HUESOS)


def estirado(o, donde):
    """Cuánto se estira el dibujo en las caras de `donde`: lo que mide cada lado sobre la tela extendida, entre lo que mide de verdad."""
    me, uv, k = o.data, o.data.uv_layers["dibujo"].uv, 0
    r = []
    for f in me.polygons:
        n, p = len(f.vertices), [me.vertices[i].co for i in f.vertices]
        if donde(np.mean(p, axis=0), f.normal):
            r += [np.linalg.norm(uv[k + i] - uv[k + (i + 1) % n]) / np.linalg.norm(p[i] - p[(i + 1) % n]) for i in range(n)]
        k += n
    return np.array(r)


vuelo = Cosa(tubo(0.15, 0.50, 1.00, sale=lambda a, z: 0.30 * (1.0 - z)), pieza="cosido|vestido")
vuelo.vertex_groups = []
RE._extendida(vuelo, rig2, "dibujo")
q = estirado(vuelo, lambda c, n: abs(n[1]) > 0.94 * np.hypot(n[0], n[1]))
comprueba("en el vuelo de una falda, por delante y por detrás, mide lo que tiene que medir", 0.80 < q.min() and q.max() < 1.01, (q.min(), q.max()))
q = estirado(vuelo, lambda c, n: True)
comprueba("y en ninguna parte se encoge a menos de dos tercios, ni se estira", 0.60 < q.min() and q.max() < 1.01, (q.min(), q.max()))
a, b = (np.array(json.loads(HUESOS)[x][0], float) for x in ("upperarm_l", "hand_l"))
e = (b - a) / np.linalg.norm(b - a)
x = np.cross(e, [0, 1.0, 0])
manga = tubo(0.055, 0.0, 0.50)
manga = Malla([a + e * p.co[2] + x * p.co[0] + np.array([0, 1.0, 0]) * p.co[1] for p in manga.vertices], [tuple(reversed(f)) for f in manga.caras], grupos={i: [0] for i in range(len(manga.vertices))})
manga = Cosa(manga, pieza="arriba|a")
manga.vertex_groups = [types.SimpleNamespace(name="DEF-upper_arm.L", index=0)]
Malla.copy = lambda s: Malla([p.co for p in s.vertices], s.caras, {i: [g.group for g in p.groups] for i, p in enumerate(s.vertices)})
RE._extendida(manga, rig2, "dibujo")
q = estirado(manga, lambda c, n: True)
comprueba("en la manga, que va en diagonal, tampoco", 0.60 < q.min() and q.max() < 1.01, (q.min(), q.max()))
comprueba("la tela de un traje no es la de la blusa de mujer, que se llama casi igual", RE.TRAJE in "arriba|" + V.ARRIBA["americana"][0] and RE.TRAJE not in "arriba|" + V.ARRIBA["camisa"][1])

print("De qué color, si nadie lo dice")


def sale(frase, n=12):
    return [RP.Reparto(RP.ficha, None, f"escena{i}").quien({"descripcion": frase}, [], "ana")["capa"] for i in range(n)]


for f in ("mujer con vestido", "hombre con camisa", "mujer con blusa y falda", "hombre con traje"):
    q = {c["colores"]["arriba"] for c in sale(f)}
    comprueba(f"«{f}»: de varios, y ninguno el de fábrica", len(q) >= 4 and None not in q, q)
c = sale("hombre con traje de rayas azul marino", 1)[0]
comprueba("un traje de rayas lo es entero, y del mismo color", c["dibujos"] == {"arriba": "rayas_finas", "abajo": "rayas_finas"} and c["colores"]["arriba"] == c["colores"]["abajo"], c)
c = sale("mujer con blusa blanca de flores y falda", 1)[0]
comprueba("las flores de una tela clara son oscuras, y la falda se queda lisa", c["dibujos"] == {"arriba": "flores"} and c["colores"]["segundo"] == V.COLOR["azul_marino"], c)
q = [V.piezas(c) for c in sale("mujer con vestido de verano")]
comprueba("un vestido de verano: sin mangas o de tirantes, y con sandalias", all(any(x.startswith(("cosido|vestido|largo=0.4|manga=0.16", "entero|corte|vestido_tirantes")) for x in p) and "calzado|sandalias" in p for p in q), q[0])
q = [c for e in (6, 9, 13) for c in sale(f"niña de {e} años con vestido de tirantes", 4) + sale(f"niña de {e} años con vestido de verano", 4)]
comprueba("a una niña, ni tirantes ni escote, y siempre con algo debajo", all(c["ropa"]["abajo"] and not str(c["ropa"]["entero"]).startswith("corte") and (not c["ropa"]["cosido"] or c["ropa"]["cosido"]["escote"] <= 0.06 and c["ropa"]["cosido"]["manga"] >= 0.4) for c in q), [c["ropa"] for c in q][:2])
comprueba("con falda o bermudas no van unos zapatos de vestir con calcetín", all("calzado|" + V.CALZADO["zapatos"][0] not in V.piezas(c) for f in ("mujer con blusa y falda", "hombre con camisa y bermudas") for c in sale(f, 6)))


def juntos(*frases, escena="e", **mas):
    J = {"escena_id": escena, "personajes": [{"personaje_id": f"p{i}", "descripcion": f, **mas} for i, f in enumerate(frases)]}
    RP.turnos(J)
    R = RP.Reparto(RP.ficha, None, escena)
    return [R.quien(p, [], p["personaje_id"])["capa"] for p in J["personajes"]]


q = [[c["colores"]["arriba"] for c in juntos(*["mujer con vestido"] * 5, escena=f"e{i}")] for i in range(12)]
comprueba("cinco con vestido en la misma escena, sin decir de qué color: cinco colores", all(len({*x}) == 5 for x in q) and len({tuple(x) for x in q}) > 6, q[:3])
q = [[c["colores"]["arriba"] for c in juntos("hombre con camisa", "hombre con camisa roja", "mujer con vestido", "hombre con camisa", escena=f"e{i}")] for i in range(12)]
comprueba("a quien se le dice el color se le respeta, y los otros dos no van iguales", all(x[1] == V.COLOR["rojo"] and x[0] != x[3] for x in q), q[:3])
q = [juntos(*["mujer con vestido de verano"] * 4, escena=f"e{i}") for i in range(12)]
comprueba("cuatro con vestido de verano: cada una el suyo", all(len({(str(c["ropa"]["entero"]), c["colores"]["arriba"]) for c in x}) == 4 for x in q))


print("La costura")
sys.modules["prendas"] = pr = types.ModuleType("prendas")
pr._contorno = lambda q, an, centro: np.full(len(an), float(np.abs(q).max()))
import costura  # noqa: E402, F401
an = np.zeros(8)
comprueba("a una altura sin un punto de la pierna vale el corte de encima, y el vestido largo sale", np.allclose(pr._contorno(np.ones((3, 2)) * 0.2, an, 0), 0.2) and np.allclose(pr._contorno(np.zeros((0, 2)), an, 0), 0.2))

print("La vuelta de una bota alta no hace campana")
an = np.linspace(0, 2 * np.pi, 24, endpoint=False); eje = [((0.13, 0.0, 0.46), (0.17, 0.02, 0.08)), ((-0.13, 0.0, 0.46), (-0.17, 0.02, 0.08))]; a0, b0 = np.array(eje[0][0]), np.array(eje[0][1])
aro = lambda z, r: (a0 + (b0 - a0) * ((z - a0[2]) / (b0[2] - a0[2]))) + np.stack([r * np.cos(an), r * np.sin(an), 0 * an], 1); r_de = lambda q, z: np.linalg.norm((q - aro(z, 0.0))[:, :2], axis=1)
bota = {(0.30, 0.058): None, (0.18, 0.110): None, (0.05, 0.110): None}; sale = {k: RE.cenida(aro(*k), eje, 1.0) for k in bota}
comprueba("la vuelta, que abría 22 cm, se queda en menos de 15", r_de(sale[(0.18, 0.110)], 0.18).max() < 0.075, r_de(sale[(0.18, 0.110)], 0.18).max())
comprueba("la caña que ya va ceñida y el pie, como estaban", np.allclose(sale[(0.30, 0.058)], aro(0.30, 0.058)) and np.allclose(sale[(0.05, 0.110)], aro(0.05, 0.110)))
print("\nTODO BIEN" if not fallos else f"\nFALLAN {len(fallos)}: " + "; ".join(fallos))
sys.exit(1 if fallos else 0)
