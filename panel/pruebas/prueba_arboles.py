"""    python panel/pruebas/prueba_arboles.py

Los árboles del «3D realista» crecen (motor/taller/estudio/arboles.py, sin Blender): cada especie mide lo que se le pide, tiene el pie en
el suelo y cada hoja sale de su ramilla; entre las hojas se ve el cielo, que no son bolas verdes; el mismo árbol con la misma semilla;
el de lejos pesa bastante menos y tiene la misma silueta; en invierno se quedan sin hoja los que la pierden; y ningún sitio de los que ponen
plantas vuelve a hacer una copa con un bulto."""
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
try:
    import numpy as np
except ImportError:
    print("SIN NUMPY: no se puede probar (viene con Blender; aquí, python3-numpy)")
    sys.exit(0)

EST = Path(__file__).resolve().parents[2] / "motor" / "taller" / "estudio"
sys.path.insert(0, str(EST))
import arboles as AB  # noqa: E402
import lugares as LU  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


def talla(e: str) -> float:
    """Una altura corriente para esa especie."""
    return {"arbusto": 1.3, "rosal": 0.9, "abeto": 9.0, "pino": 10.0, "alerce": 9.0}.get(e, 7.0)


def puntos(q: dict) -> np.ndarray:
    return np.concatenate([q[k][0] for k in ("rama", "hoja", "flor", "fruto") if k in q])


def lejos_de_la_rama(q: dict, n: int = 160) -> float:
    """Lo más que se separa de la rama más cercana el arranque de una hoja, en una muestra."""
    V, F = q["hoja"][:2]
    pies = V[np.unique(F.min(1))]                              # el primer punto de cada una es por donde sale, lleve las caras que lleve: un abeto mezcla agujas y haces
    pies = pies[np.random.default_rng(1).permutation(len(pies))[:n]]
    R = q["rama"][0]
    return float(max(np.sqrt(((R - p) ** 2).sum(1)).min() for p in pies))


def silueta(V: np.ndarray, paso: float = 0.04) -> tuple[float, float]:
    """La copa mirada de frente: (qué parte de ella tapa de verdad, lo roto que tiene el contorno, contado en partes de su media anchura). Una bola lo tapa todo y tiene el borde liso."""
    z = V[:, 2]
    V = V[(z > np.quantile(z, 0.10)) & (z < np.quantile(z, 0.95))]
    i, j = ((V[:, 0] - V[:, 0].min()) / paso).astype(int), ((V[:, 2] - V[:, 2].min()) / paso).astype(int)
    m = np.zeros((j.max() + 1, i.max() + 1), bool)
    m[j, i] = True
    f = [np.nonzero(x)[0] for x in m if x.any()]
    a, b = np.array([x[0] for x in f], float), np.array([x[-1] for x in f], float)
    roto = [float(np.std(x - np.convolve(np.pad(x, 6, "edge"), np.ones(13) / 13, "valid"))) for x in (a, b)]
    return float(m.sum() / (b - a + 1).sum()), float(np.mean(roto) / (0.5 * (b - a).mean()))


print("Cada especie, de cerca y de lejos")
hechos, bola = {}, {}
for e in AB.ESPECIES:
    h = talla(e)
    c, l = AB.crece(e, h, 3), AB.crece(e, h, 3, lejos=True)
    hechos[e] = c, l
mide = {e: (AB.cuenta(c), AB.cuenta(l), talla(e)) for e, (c, l) in hechos.items()}
comprueba("mide lo que se le pide, un quince por ciento arriba o abajo", all(abs(c["alto"] / h - 1) < 0.15 and abs(l["alto"] / h - 1) < 0.15 for c, l, h in mide.values()), {e: (c["alto"], h) for e, (c, _, h) in mide.items() if abs(c["alto"] / h - 1) >= 0.15})
comprueba("tiene el pie en el suelo, y las raíces algo por debajo", all(-0.10 * h - 0.25 < c["bajo"] <= 0.0 for c, _, h in mide.values()), {e: c["bajo"] for e, (c, _, h) in mide.items() if not -0.10 * h - 0.25 < c["bajo"] <= 0})
comprueba("ningún punto se va al infinito", all(np.isfinite(puntos(q)).all() for par in hechos.values() for q in par))
comprueba("las caras apuntan a puntos que existen", all(q[k][1].min() >= 0 and q[k][1].max() < len(q[k][0]) for par in hechos.values() for q in par for k in ("rama", "hoja") if k in q))
con = {e: c for e, (c, _) in hechos.items() if "hoja" in c}
comprueba("todas tienen hojas, menos el árbol seco", set(AB.ESPECIES) - set(con) == {"seco"}, set(AB.ESPECIES) - set(con))
separa = {e: round(lejos_de_la_rama(c), 3) for e, c in con.items()}
comprueba("cada hoja sale de una ramilla: a menos de un palmo", all(v < 0.19 for v in separa.values()), {e: v for e, v in separa.items() if v >= 0.19})
comprueba("el de lejos pesa bastante menos", all(l["caras"] < 0.66 * c["caras"] for e, (c, l, _) in mide.items() if e != "seco"), {e: (c["caras"], l["caras"]) for e, (c, l, _) in mide.items() if l["caras"] >= 0.66 * c["caras"]})
comprueba("y ocupa lo mismo: la misma altura y el mismo ancho, poco más o menos", all(abs(l["alto"] / c["alto"] - 1) < 0.12 and abs(l["ancho"] / c["ancho"] - 1) < 0.25 for c, l, _ in mide.values()), {e: (c["ancho"], l["ancho"]) for e, (c, l, _) in mide.items() if abs(l["ancho"] / c["ancho"] - 1) >= 0.25})
comprueba("la edad del abeto no dispara las caras: el de dieciséis metros no llega al doble del de seis", (g := AB.cuenta(AB.crece("abeto", 16, 3))["caras"]) < 2 * (p := AB.cuenta(AB.crece("abeto", 6, 3))["caras"]), (p, g))
comprueba("y ninguna, de cerca, pasa de trescientas mil", max(c["caras"] for c, _, _ in mide.values()) < 300000 and g < 300000, {e: c["caras"] for e, (c, _, _) in mide.items() if c["caras"] >= 300000})

print("No son bolas verdes")
for e in ("roble", "encina", "arce", "frutal", "abedul", "pino", "abeto", "acacia", "olivo"):
    bola[e] = tuple(round(v, 3) for v in silueta(con[e]["hoja"][0]))
az = np.random.default_rng(1)
lisa = az.normal(size=(120000, 3))
lisa = silueta(2.4 * lisa / np.linalg.norm(lisa, axis=1, keepdims=True) * az.uniform(0, 1, (120000, 1)) ** (1 / 3))
comprueba("el contorno está roto, hoja a hoja: el de una bola es liso", all(v[1] > 3 * lisa[1] for v in bola.values()), (bola, "la bola", lisa))
comprueba("y entre las hojas se ve algo de cielo", all(v[0] < 0.96 for v in bola.values()) and lisa[0] > 0.97, (bola, "la bola", lisa))
comprueba("pero tienen copa: no son cuatro ramas peladas", all(v[0] > 0.35 for v in bola.values()), bola)
P, pad, orden, r, _ = AB.esqueleto(AB.ESPECIES["roble"], 7.0, np.random.default_rng(3))
comprueba("la rama que sostiene más es más gruesa, y ninguna engorda al alejarse del tronco", bool((r[1:] <= r[pad[1:]] + 1e-9).all()) and r[0] > 12 * r.min(), (float(r[0]), float(r.min())))
comprueba("cada trozo de rama sale de otro anterior: no hay ramas sueltas en el aire", bool((pad[1:] < np.arange(1, len(P))).all()) and pad[0] == -1)
culpables = [f"{f}:{i}" for f in ("paisaje.py", "modulos.py", "ribera.py", "marcha.py", "generadores.py", "objetos.py", "escena.py", "obra.py") for i, x in enumerate((EST / f).read_text(encoding="utf-8").splitlines(), 1) if re.search(r'bulto\([^)]*(Copa|Follaje|Fronda)|"Copa"', x)]
comprueba("nadie hace una copa con un bulto", not culpables, culpables)
comprueba("las plantas de los sitios son de especies que existen", all(x in AB.ESPECIES for q in LU.PLANTAS.values() for x in ([q["especie"]] if isinstance(q.get("especie"), str) else q.get("especie") or ())))

print("La semilla y las estaciones")
a, b, d = (puntos(AB.crece("roble", 7, s)) for s in (5, 5, 6))
comprueba("la misma semilla, el mismo árbol", a.shape == b.shape and bool((a == b).all()))
comprueba("otra semilla, otro árbol", a.shape != d.shape or not bool((a == d).all()))
comprueba("en invierno pierden la hoja los que la pierden", all("hoja" not in AB.crece(e, talla(e), 3, True, "invierno") for e in ("roble", "arce", "abedul", "manzano")))
comprueba("y la conservan los que no: encinas, olivos, pinos y abetos", all("hoja" in AB.crece(e, talla(e), 3, True, "invierno") for e in ("encina", "olivo", "pino", "abeto")))
comprueba("las que no pierden la hoja son especies que existen", AB.PERENNES <= set(AB.ESPECIES), AB.PERENNES - set(AB.ESPECIES))
comprueba("los que dan flor, en primavera; en otoño, no", "flor" in AB.crece("cerezo", 5, 3, True, "primavera") and "flor" not in AB.crece("cerezo", 5, 3, True, "otono"))
comprueba("los que dan fruta la llevan: naranjas, manzanas, limones y mangos", all("fruto" in con[e] for e in ("naranjo", "manzano", "limonero", "mango")))

print("De las palabras al árbol")
for dicho, que in (("roble", "roble"), ("robles", "roble"), ("encina", "encina"), ("pinos", "pino"), ("palmera", "palmera"), ("sauce", "sauce"), ("naranjos", "naranjo")):
    comprueba(f"«{dicho}» es una planta que crece aquí", LU.planta(dicho) == que, LU.planta(dicho))
comprueba("«maceta», «mesa» o «barco» no lo son", not any(LU.planta(x) for x in ("maceta", "mesa", "barco", "arbolito")), [LU.planta(x) for x in ("maceta", "mesa", "barco", "arbolito")])

print(f"\n{'TODO BIEN' if not fallos else 'FALLAN ' + str(len(fallos)) + ': ' + '; '.join(fallos)}")
sys.exit(1 if fallos else 0)
