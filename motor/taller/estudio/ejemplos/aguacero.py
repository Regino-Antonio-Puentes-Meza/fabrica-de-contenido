"""Rompe a llover: se ve venir la nube, se va la luz, y el agua cae en una tarima de madera y en la ropa de dos personas, gota a gota."""
import numpy as np

import generadores as GE

SEGUNDOS, SEMILLA = 8, 3


def haz(ob):
    col, az = ob.col("Tarima"), np.random.default_rng(5)
    M = [GE.material(f"Tablón {i}", c, 0.82, relieve=0.5, escala=7, desgaste=0.35) for i, c in enumerate(("#8b6b49", "#7a5c3e", "#96774f"))]      # por su nombre se sabe que es madera
    GE.junta("Tarima", col, [GE.caja("t", col, (0.192, 5.0, 0.05), (x, 0.6, -0.026), M[int(az.integers(3))], canto=0.006) for x in np.arange(-3.4, 3.41, 0.2)])
    GE.caja("Prado", col, (900, 900, 0.1), (0, 350, -0.5), GE.material("Prado", "#6f7a3c", 0.95), canto=0)
    ana, luis = ob.persona("mujer joven, camisa verde y vaqueros", "ana"), ob.persona("hombre joven, overol amarillo", "luis")
    ana.mueve([("espera", {})], (0.45, 0.3), -18); luis.mueve([("espera", {})], (-0.45, 0.3), 18)
    ob.cielo((0, "mediodia")); ob.nube((30, 330, 58), ancho=250, llueve=0.9, viaja=((10, 300, 58), SEGUNDOS))
    ob.llueve((0, 0.0), (2.0, 0.0), (2.6, 0.9), viento=(-0.25, 0.10))      # con la lluvia va lo demás: la luz, la madera y la ropa
    for q in (ana, luis): q.siente((0, "neutro"), (2.2, "sorpresa"))
    ob.planos({"de": 0, "plano": "general"}, {"de": 4.0, "plano": "medio", "a": luis, "relleno": 1.5}, {"de": 6.0, "alto": 0.62, "a": luis, "apunta": 0.70, "focal": 60})
