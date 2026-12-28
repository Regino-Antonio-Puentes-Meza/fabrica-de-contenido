"""Dos personas que actúan: ella viene andando, él la saluda, se hablan y salen corriendo. Solo indicaciones: ninguna animación a mano."""
import numpy as np

import generadores as GE

SEGUNDOS, TAMANO, SEMILLA = 8.0, (1080, 1920), 21
CALLE = -6.0


def haz(ob):
    # el lugar: una pasarela sobre el barrio, por la tarde
    az = ob.az; ciu, pu = ob.col("Ciudad"), ob.col("Pasarela"); GE.pasarela(pu, -26, 30)
    GE.barrio(ciu, [(s * (15 + 11 * i + az.uniform(-1, 1)), y + az.uniform(-2, 2)) for s in (-1, 1) for i in range(3) for y in range(-20, 80, 13)] + [(x, 88 + az.uniform(-4, 4)) for x in range(-40, 41, 12)], CALLE, az, 0.12)
    GE.caja("Calle", ciu, (260, 260, 0.1), (0, 20, CALLE - 0.05), GE.material("Asfalto", "#55565a")); [GE.arbol(ciu, (s * az.uniform(4.5, 7.5), y, CALLE), az.uniform(6.5, 9), az) for s, y in ((-1, 3), (1, 8), (-1, 13), (1, 18), (-1, 24), (1, -7), (-1, -5))]
    # la gente y lo que hace
    ella, el = ob.persona("ref_mujer"), ob.persona("ref_hombre")
    ella.mueve([("camina", {"a": (0.36, 0.42)}), ("espera", {"seg": 1.2}), ("corre", {"a": (0.42, -14), "animo": "alegre"})], (0.42, 4.2), 0, en_marcha=True, sigue=True)
    el.mueve([("espera", {"seg": 4.5}), ("corre", {"a": (-0.42, -14), "animo": "alegre"})], (-0.36, 0.12), 48, sigue=True)
    el.mira((0, ella), (2.2, ella), (4.4, None)); el.gesto("saluda", 0.3, 1.7); el.siente((0.4, "contento"), (3.4, "sonrisa")); el.dice(1.5, "¡Hola! ¿Vienes?")
    ella.mira((0.8, el), (4.7, None)); ella.siente((1.7, "contento"), (3.0, "sonrisa"), (5.0, "risa", 0.6)); ella.dice(3.1, "¡Vamos, corre!")
    ob.cielo((0, "mediodia")); ob.luz(ella, (0.9, -1.6, 0.5), 1.0, "#fff0dc", (0, 14.0)); ob.luz(el, (0.7, -1.6, 0.4), 1.0, "#fff0dc", (0, 12.0))
    juntos = lambda *d: (lambda t: (ella.camino(t) + el.camino(t)) / 2 + d)
    ob.camara([(0, (0.55, -3.5, 1.50), (-0.02, 0.4, 1.12), 48), (2.2, (0.35, -2.75, 1.50), (0.06, 0.3, 1.28), 49), (4.3, (0.25, -2.55, 1.48), (0.06, 0.3, 1.30), 49), (5.6, juntos(0.35, -4.1, 1.05), juntos(0, 0, 0.88), 50), (SEGUNDOS, juntos(0.9, -4.0, 0.80), juntos(0, 0, 0.90), 50)], ella.foco)
