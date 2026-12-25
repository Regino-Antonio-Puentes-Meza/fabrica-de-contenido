"""Las plataformas donde se publica: una por fichero de esta carpeta, y este registro las junta.

    from plataformas import PLATAFORMAS, PRINCIPAL      # {clave: ficha}, en su orden; la clave de la principal

Añadir una red es añadir un fichero `<clave>.py` con un diccionario PLATAFORMA (lo que pide `CAMPOS`): el panel, la
validación de los textos (publicacion.py), la carta al agente y la página de ayuda la encuentran solas. Nada más se toca.
Cómo se hace paso a paso: `.claude/skills/dev-integracion/SKILL.md`.

Lo que una ficha dice:
    clave, nombre          «youtube», «YouTube Shorts»
    orden                  dónde sale en las listas (la principal, la primera)
    principal              True en una sola: la que va marcada por defecto y se publica primero
    texto                  caracteres del texto entero (con hashtags y créditos), contados en UTF-16 como ellas
    hashtags               (mínimo, máximo)
    titulo                 cuánto puede medir un título (0: no lleva título)
    vertical               True si el vídeo tiene que ser vertical 9:16 para salir como vídeo corto
    publicar               cómo se le llega a publicar: «api» (hay API oficial), «borrador» (la API solo deja un borrador
                           que se publica desde la app), «manual» (copiar y pegar); lo usará integraciones/publicadores/
    nota                   una línea para quien configura (sale en el panel y en la ayuda)

Los topes son prudentes (revisados el 25-12-2026 en guías de terceros que no siempre coinciden): si una plataforma los
cambia, se cambian en su fichero y en ningún sitio más.
"""
from __future__ import annotations

import importlib
import pkgutil
from pathlib import Path

CAMPOS = {"clave": str, "nombre": str, "orden": int, "principal": bool, "texto": int, "hashtags": tuple, "titulo": int,
          "vertical": bool, "publicar": str, "nota": str}
FORMAS_DE_PUBLICAR = ("api", "borrador", "manual")


def _valida(ficha: dict, fichero: str) -> dict:
    faltan = [c for c in CAMPOS if c not in ficha]
    if faltan:
        raise ValueError(f"plataformas/{fichero}: le falta {', '.join(faltan)}")
    malos = [c for c, t in CAMPOS.items() if not isinstance(ficha[c], t) or (t is int and isinstance(ficha[c], bool))]
    if malos:
        raise ValueError(f"plataformas/{fichero}: tipo equivocado en {', '.join(malos)}")
    de, a = ficha["hashtags"]
    if not (0 <= de <= a) or ficha["texto"] <= 0 or ficha["titulo"] < 0 or ficha["publicar"] not in FORMAS_DE_PUBLICAR:
        raise ValueError(f"plataformas/{fichero}: valores imposibles")
    if ficha["clave"] != fichero:
        raise ValueError(f"plataformas/{fichero}.py dice que su clave es «{ficha['clave']}»: tienen que coincidir")
    return ficha


def _carga() -> dict[str, dict]:
    fichas = []
    for m in pkgutil.iter_modules([str(Path(__file__).parent)]):
        if m.name.startswith("_"):
            continue
        ficha = getattr(importlib.import_module(f"{__name__}.{m.name}"), "PLATAFORMA", None)
        if ficha is None:
            raise ValueError(f"plataformas/{m.name}.py no tiene PLATAFORMA")
        fichas.append(_valida(dict(ficha), m.name))
    principales = [f["clave"] for f in fichas if f["principal"]]
    if len(principales) != 1:
        raise ValueError(f"tiene que haber una plataforma principal y solo una (hay: {principales or 'ninguna'})")
    return {f["clave"]: f for f in sorted(fichas, key=lambda f: (not f["principal"], f["orden"], f["clave"]))}


PLATAFORMAS = _carga()
PRINCIPAL = next(k for k, f in PLATAFORMAS.items() if f["principal"])


def publicas() -> list[dict]:
    """Las fichas tal como las ve el panel (las tuplas, como listas)."""
    return [{**f, "hashtags": list(f["hashtags"])} for f in PLATAFORMAS.values()]
