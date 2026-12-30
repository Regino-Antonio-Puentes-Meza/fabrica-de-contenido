"""Un arreglo de cómo se cosen los vestidos (`prendas.vestido`), sin tocar ese fichero: es de los que dan nombre a cada cuerpo (`variacion.CODIGO`), y cambiarlo obligaría a rehacerlos todos. Blender lo carga antes que `armario.py`.

La falda toma, a cada altura, el contorno de las piernas. Cerca del tobillo hay cuerpos sin un solo punto de la pantorrilla a esa altura, y a ellos un vestido largo no les salía (30-12-2026). Ahí vale el corte de justo encima."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import prendas      # noqa: E402

_de_siempre, _ultimo = prendas._contorno, [None]


def _contorno(q, an, centro):
    if len(q) or _ultimo[0] is None or len(_ultimo[0]) != len(an): _ultimo[0] = _de_siempre(q, an, centro)
    return _ultimo[0]


prendas._contorno = _contorno
