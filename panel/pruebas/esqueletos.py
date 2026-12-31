"""Los dos esqueletos de verdad con que se prueba, sin Blender, cómo trabaja y coge cosas la gente del «3D realista»: el de un hombre alto y
el de una mujer con vestido. De ellos solo hay aquí sus medidas (`talles.json`); sirven a la talla que se pida, también la de una niña."""
import json
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
EST = AQUI.parents[1] / "motor" / "taller" / "estudio"
sys.path.insert(0, str(EST))
import faena as FA  # noqa: E402
import movimiento as MV  # noqa: E402

TALLES = json.loads((AQUI / "talles.json").read_text(encoding="utf-8"))


def talle(cual: str, alto: float) -> FA.Talle:
    """Uno de los dos esqueletos (`alto`, `baja`), a la talla que se pida. El lado derecho es el espejo del izquierdo."""
    d = TALLES[cual]
    e, m = alto / d["alto"], np.diag([-1.0, 1, 1])

    def B(hueso, que):
        otro = hueso.endswith(".R")
        n = hueso[:-1] + "L" if otro else hueso
        if que == "ejes":
            a = np.array(d["ejes"][n]).reshape(3, 3)
            return m @ a @ m if otro else a
        p = np.array(d["huesos"][n][:3] if que == "cabeza" else d["huesos"][n][3:]) * e
        return p * [-1, 1, 1] if otro else p
    t = FA.Talle(B, alto)
    t.bulto = {q: np.array(v) * e if q != "falda" else v for q, v in d["bulto"].items()}      # lo que abulta, con lo que llevaba puesto
    return t


def piel(t: FA.Talle, l: str, lados: int = 12):
    """Una mano de mentira con su piel: un tubo por falange, lo que abulta un dedo, y la palma. Como la que saca agarrado.piel_de de la de verdad."""
    from types import SimpleNamespace

    import agarres as AG
    import solidos as SO
    m, V, C, w, dedo, nudo, b = t.mano[l], [], [], [], [], [], 0

    def mete(v, c, hueso, d, j):
        nonlocal b
        V.append(v)
        C.append(np.asarray(SO.triangulos(c)) + b)
        w.append(np.tile(np.eye(16)[hueso], (len(v), 1)))
        dedo.extend([d] * len(v))
        nudo.extend([j] * len(v))
        b += len(v)
    for i, n in enumerate(AG.DEDOS):
        for j in range(3):
            a, z = np.array(m.dedos[n][j]), np.array(m.dedos[n][j + 1])
            largo, r = float(np.linalg.norm(z - a)), AG.YEMA[n] * t.k
            v, c = SO.torno([(0.0, 0.0), (0.8 * r, 0.02 * largo), (r, 0.2 * largo), (r, largo - 0.45 * r), (0.6 * r, largo - 0.1 * r), (0.0, largo)], lados)
            u = MV._une(z - a)
            x = MV._une(np.cross(u, [0.3, 0.9, 0.1]))
            mete(np.asarray(v) @ np.stack([x, np.cross(u, x), u]) + a, c, 1 + 3 * i + j, i, j)
    v, c = SO.caja((0.078 * t.k, m.largo * 0.92, 0.024 * t.k))      # la palma: entre la muñeca y los nudillos
    z = np.cross(m.f, m.n)
    mete(np.asarray(v) @ np.stack([z, m.f, m.n]) + t.muneca[l] + m.f * m.largo * 0.46, c, 0, -1, -1)
    dedo, nudo = np.array(dedo), np.array(nudo)
    return SimpleNamespace(V=np.concatenate(V), C=np.concatenate(C), w=np.concatenate(w), dedo=dedo, partes={"palma": np.flatnonzero(dedo < 0), **{n: np.flatnonzero((dedo == i) & (nudo > 0)) for i, n in enumerate(AG.DEDOS)}})


def cuerpo(t: FA.Talle) -> MV.Cuerpo:
    """El mismo, como lo quiere quien anda."""
    c = MV.Cuerpo(t.alto, t.cadera["L"], t.rodilla["L"], t.tobillo["L"], t.bola["L"], t.tobillo["L"] * [1, 1, 0] + [0, 0.045 * t.k, 0], (0, t.torso[1], t.torso[2] + 0.096 * t.k))
    m = t.mano["L"]
    c.arriba = dict(torso=t.torso, pecho=t.pecho, esp=t.esp, hombro=t.hombro["L"], codo=t.codo["L"], muneca=t.muneca["L"], dedos=m.f, palma=m.n)
    c.falda, c.grueso = t.con_falda, float(np.interp(0.55, np.linspace(0, 2, 13), t.bulto["r"]))
    return c
