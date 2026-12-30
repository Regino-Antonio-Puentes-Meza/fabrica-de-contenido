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


def cuerpo(t: FA.Talle) -> MV.Cuerpo:
    """El mismo, como lo quiere quien anda."""
    c = MV.Cuerpo(t.alto, t.cadera["L"], t.rodilla["L"], t.tobillo["L"], t.bola["L"], t.tobillo["L"] * [1, 1, 0] + [0, 0.045 * t.k, 0], (0, t.torso[1], t.torso[2] + 0.096 * t.k))
    m = t.mano["L"]
    c.arriba = dict(torso=t.torso, pecho=t.pecho, esp=t.esp, hombro=t.hombro["L"], codo=t.codo["L"], muneca=t.muneca["L"], dedos=m.f, palma=m.n)
    c.falda, c.grueso = t.con_falda, float(np.interp(0.55, np.linspace(0, 2, 13), t.bulto["r"]))
    return c
