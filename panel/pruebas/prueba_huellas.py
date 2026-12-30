"""    python panel/pruebas/prueba_huellas.py

Las huellas del «3D realista» (motor/taller/estudio/huellas.py, sin Blender): solo se marcan los suelos blandos; cada una sale donde está el
pie y cuando lo apoya, nunca antes; una niña se hunde menos que un adulto; quien ya venía andando trae su rastro; el descalzo deja los dedos;
la ola se las lleva; quien trabaja deja las suyas donde se queda quieto; y la malla solo se parte donde se pisa, sin abrir rendijas."""
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
try:
    import numpy as np
except ImportError:
    print("SIN NUMPY: no se puede probar (viene con Blender; aquí, python3-numpy)")
    sys.exit(0)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from esqueletos import cuerpo, talle  # noqa: E402
import huellas as HU  # noqa: E402
import movimiento as MV  # noqa: E402

fallos = []
TALLES = {n: talle(*q) for n, q in {"adulto": ("alto", 1.80), "nina": ("baja", 1.17)}.items()}
ADULTO, NINA = (cuerpo(t) for t in TALLES.values())
NIEVE = HU.que_se_pisa("nieve")


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


def anda(cual, ordenes, que=NIEVE, **k):
    """El plan de quien anda por ese suelo, sus pisadas y por dónde va cada tobillo en el mundo, fotograma a fotograma."""
    t = TALLES[cual]
    c = cuerpo(t)
    Q = MV.plan(ordenes, c, **k)
    R, info = MV.cuerpo_entero(Q, c, suelo=HU.Blando(lambda x, y: 0.0, que, c))
    a = np.radians(info["h"])
    pies = {}
    for l in "LR":
        p = R["foot_ik." + l][1] + t.tobillo[l]
        pies[l] = np.stack([info["raiz"][:, 0] + np.cos(a) * p[:, 0] - np.sin(a) * p[:, 1], info["raiz"][:, 1] + np.sin(a) * p[:, 0] + np.cos(a) * p[:, 1], info["raiz"][:, 2] + p[:, 2]], 1)
    return Q, HU.de(Q, c), pies


def hondo(H, x, y, f) -> np.ndarray:
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
    return HU.en(*HU.pinta(H, x, y), f)


print("Solo se marca lo blando")
duros = [s for s in ("losas", "asfalto", "adoquines", "hierba", "tierra", "roca") if HU.blando(s)]
comprueba("las losas, el asfalto, la hierba y la tierra seca se quedan como están", not duros, duros)
comprueba("la nieve, la arena y el barro ceden, y la nieve más que la arena", HU.SUELOS["nieve"]["hondo"] > HU.SUELOS["arena"]["hondo"] > HU.SUELOS["arena_humeda"]["hondo"] > 0 and HU.blando("barro") == "barro")
comprueba("con lluvia, la tierra se ablanda y la arena se pone dura", (HU.blando("tierra", 0.8), HU.blando("arena", 0.8)) == ("tierra_mojada", "arena_humeda"), (HU.blando("tierra", 0.8), HU.blando("arena", 0.8)))
S = HU.Blando(lambda x, y: 0.2, HU.que_se_pisa("losas"), ADULTO)
comprueba("en lo duro el pie queda encima, y en la nieve se mete", S(0, 1, 1) == 0.2 and abs(HU.Blando(lambda x, y: 0.2, NIEVE, ADULTO)(0, 1, 1) - (0.2 - HU.SUELOS["nieve"]["hondo"] * HU.pesa(ADULTO.k))) < 1e-9)

print("Cada huella, donde pisa y cuando pisa")
Q, H, pies = anda("adulto", [("camina", {"metros": 4.0})])
dentro = [h for h in H if h["f"] > 1]
lejos, antes, luego = [], [], []
for h in dentro:
    P = pies["L" if h["lado"] == 1 else "R"]
    f = int(round(h["f"]))
    if f + 6 >= len(P):
        continue
    lejos.append(float(np.hypot(P[f + 4, 0] - h["x"], P[f + 4, 1] - h["y"])))
    q = np.array([h["x"], h["y"]]) + 0.5 * (h["atras"] + h["delante"]) * np.array(MV._hacia(h["yaw"]))
    una = HU.se_marcan([h], NIEVE)
    antes.append(float(hondo(una, *q, h["f"] - 4)[0]))
    luego.append(float(hondo(una, *q, h["f"] + 9)[0]))
comprueba("al andar cuatro metros quedan por lo menos cinco pisadas, una de cada pie", len(dentro) >= 5 and all(a["lado"] != b["lado"] for a, b in zip(dentro, dentro[1:])), [(round(h["f"]), h["lado"]) for h in dentro])
comprueba("cada una, donde está el pie (menos de dos centímetros)", lejos and max(lejos) < 0.02, [round(x, 3) for x in lejos])
comprueba("el suelo no baja antes de que el pie llegue", max(np.abs(antes)) < 0.0015, [round(x, 4) for x in antes])
comprueba("y a los pocos fotogramas ya está toda la marca", min(luego) > 0.6 * HU.SUELOS["nieve"]["hondo"], [round(x, 3) for x in luego])
comprueba("la suela va hacia donde se anda", all(abs((h["yaw"] + 180) % 360 - 180) < 25 for h in dentro), [round(h["yaw"]) for h in dentro])
comprueba("lo que suena, en su momento y con su suelo", (s := HU.suceden(HU.se_marcan(H, NIEVE), "Ana", Q["N"])) and all(x["que"] == "pisada en nieve" for x in s) and len(s) == len([h for h in dentro if h["f"] <= Q["N"]]), s[:2])

print("De quién es")
_, Hn, _ = anda("nina", [("camina", {"metros": 4.0})])
ha, hn = (max(h["hondo"] for h in HU.se_marcan(x, NIEVE)) for x in (H, Hn))
comprueba("una niña se hunde menos que un adulto, y su pie es más corto", hn < 0.9 * ha and Hn[0]["delante"] - Hn[0]["atras"] < 0.8 * (H[0]["delante"] - H[0]["atras"]), (round(ha, 3), round(hn, 3)))
base = dict(HU._una(20, (0, 0), 0.0, 1, HU._pie(0.10, -0.05, 1.0), 1.0, 0.0, False), que="arena_humeda", hondo=0.012, borra=HU.NUNCA)
W, d = base["ancho"], base["delante"]
u, v = (np.interp(np.linspace(0, 4, 90), range(5), q) for q in zip(*((x * W, d + y - r * W) for x, y, r in HU._DEDOS)))      # la fila que pasa por el medio de los cinco dedos
con, sin = (HU.marca({**base, "descalzo": k}, u, -v)[0] for k in (True, False))


def altos(z) -> int:
    """Cuántos hoyitos sueltos hay en fila, contando solo los que se distinguen: entre uno y otro, el suelo sube a menos de la tercera parte."""
    n, dentro_ = 0, False
    for x in z / z.max():
        n, dentro_ = (n + 1, True) if x > 0.6 and not dentro_ else (n, False) if x < 0.35 else (n, dentro_)
    return n


comprueba("descalzo, se ven los dedos; con zapatos, no", altos(con) >= 4 and altos(sin) == 1, (altos(con), altos(sin)))

print("El rastro de antes")
_, Hm, _ = anda("adulto", [("camina", {"metros": 4.0})], en_marcha=True)
_, Hq, _ = anda("adulto", [("espera", {"seg": 3})])
viejas = [h for h in Hm if h["f"] < 1]
comprueba("quien ya venía andando trae el suyo, por detrás", len(viejas) > 8 and min(h["y"] for h in viejas) > -0.6 and max(h["y"] for h in viejas) > 5, (len(viejas), round(max(h["y"] for h in viejas), 1)))
comprueba("quien está quieto, solo las dos en las que está", len(Hq) == 2 and {h["lado"] for h in Hq} == {1, -1}, len(Hq))
comprueba("lo mismo dos veces sale igual", all(a == b for a, b in zip(HU.de(Q, ADULTO, semilla=5), HU.de(Q, ADULTO, semilla=5))))

print("La ola se las lleva")
mojada = HU.que_se_pisa("arena", 1.0)
uno = [next(h for h in dentro)]
f0 = uno[0]["f"]
sube = lambda x, y, f: 0.05 if f > f0 + 40 else 0.0
m = HU.se_marcan(uno, mojada, sube)
q = np.array([m[0]["x"], m[0]["y"]]) + 0.5 * (m[0]["atras"] + m[0]["delante"]) * np.array(MV._hacia(m[0]["yaw"]))
va = [float(hondo(m, *q, f)[0]) for f in (f0 + 20, f0 + 38, m[0]["borra"] + HU.SE_LLEVA + 2)]
comprueba("la de la orilla dura hasta que llega el agua, y después casi no se ve", m[0]["borra"] > f0 + 38 and va[0] > 0.006 and abs(va[1] - va[0]) < 1e-6 and va[2] < 0.12 * va[0], [round(x, 4) for x in va])
comprueba("bajo el agua no se marca", not HU.se_marcan(uno, mojada, lambda x, y, f: 0.10))
comprueba("y la de la arena seca se queda", HU.se_marcan(uno, HU.que_se_pisa("arena"), sube)[0]["borra"] >= HU.NUNCA)

print("Quien trabaja")
t = talle("alto", 1.80)
n = 200
yo = {}
for l, x in (("L", 0.15), ("R", -0.15)):
    P = np.tile([x, 0.0, 0.08], (n, 1))
    if l == "R":                                               # a mitad, da un paso atrás
        k = np.clip((np.arange(n) - 90) / 14, 0, 1)
        P[:, 1] += 0.30 * k
        P[:, 2] += 0.09 * np.sin(np.pi * k)
    yo[l] = type("Pie", (), {"P": P, "ya": np.zeros(n)})()
Hp = HU.de_pies(yo, t)
comprueba("una por cada sitio en el que se queda quieto", len(Hp) == 3 and sorted(h["lado"] for h in Hp) == [-1, -1, 1], [(round(h["f"]), h["lado"], round(h["y"], 2)) for h in Hp])
comprueba("la del paso, cuando lo acaba", 100 <= max(h["f"] for h in Hp) <= 108, max(h["f"] for h in Hp))

print("Más puntos, solo donde se pisa")
xs, ys = np.linspace(-3, 3, 61), np.linspace(-6, 2, 81)
cu = HU.cuadros(HU.se_marcan(H, NIEVE), xs, ys)
comprueba("se parte menos de la sexta parte del suelo", 0 < cu.mean() < 1 / 6, round(float(cu.mean()), 3))
kx, ky = np.full(len(xs) - 1, 7), np.full(len(ys) - 1, 7)
D, P, C, bo = HU.refina(cu, kx, ky)
X, Y = np.meshgrid(xs, ys)
viejos = np.stack([X.ravel(), Y.ravel()], 1)
nuevos = np.einsum("nk,nkd->nd", P, viejos[D])
V = np.vstack([viejos, nuevos])
comprueba("ningún punto repetido: los de al lado son los mismos", len(np.unique(np.round(V, 6), axis=0)) == len(V), len(V))
lados = Counter(tuple(sorted((int(a), int(b)))) for c in C for a, b in zip(c, np.roll(c, -1)))
sueltos = {i for e, k in lados.items() if k == 1 for i in e if i >= len(viejos)}
borde = {len(viejos) + int(i) for i in np.flatnonzero(bo)}
comprueba("cada canto, entre dos caras; y los del borde de lo partido, marcados para que no se muevan", max(lados.values()) == 2 and sueltos == borde, (max(lados.values()), len(sueltos), len(borde)))
area = lambda q: 0.5 * abs(sum(q[i][0] * q[(i + 1) % 4][1] - q[(i + 1) % 4][0] * q[i][1] for i in range(4)))
comprueba("entre todas tapan justo lo que había", abs(sum(area(V[c]) for c in C) - float(cu.sum()) * 0.1 * 0.1) < 1e-6)
B, Ci, F = HU.pinta(HU.se_marcan(H, NIEVE), V[:, 0], V[:, 1])
b = HU.en(B, Ci, F, 1e5)
comprueba("pisar dos veces en el mismo sitio no hace un pozo", float(b.max()) < 1.45 * ha, (round(float(b.max()), 3), round(ha, 3)))
comprueba("y alrededor se levanta un poco de nieve", -0.35 * ha < float(b.min()) < -0.02 * ha, round(float(b.min()), 4))
g = np.arange(-0.3, 0.3, 0.008)
X, Y = (a.ravel() for a in np.meshgrid(g, g))
az = np.random.default_rng(3)
se_mueve = [HU._una(10 + 60 * i, az.normal(0, 0.022, 2), az.normal(0, 5), 1, HU._pie(0.11, -0.045, 1.0), 1.0, 0.0, True) for i in range(9)]
borde = {n: -float(HU.pinta(HU.se_marcan(se_mueve[:n], lambda x, y: "arena"), X, Y)[0].sum(0).min()) for n in (1, 9)}
comprueba("quien se recoloca nueve veces en el mismo sitio no acaba con una corona de picos alrededor del pie", borde[9] < 1.3 * borde[1] < 0.025, {k: round(v, 4) for k, v in borde.items()})

print()
print(f"FALLOS: {len(fallos)}: {fallos}" if fallos else "TODO BIEN")
sys.exit(1 if fallos else 0)
