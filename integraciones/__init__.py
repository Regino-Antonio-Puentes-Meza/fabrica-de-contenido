"""Las integraciones de la fábrica: proveedores de render y publicadores (léase integraciones/LEEME.md).

    from integraciones import registro
    registro("render")        # {clave: clase} de integraciones/render/*.py
    registro("publicadores")  # {clave: clase} de integraciones/publicadores/*.py

Cada fichero de esas carpetas (menos los que empiezan por _ y base.py) define una clase que hereda de su base y tiene
`clave`. El registro las encuentra solas, como el de herramientas/plataformas/: añadir una es añadir un fichero.
"""
from __future__ import annotations

import importlib
import pkgutil
from pathlib import Path

AQUI = Path(__file__).resolve().parent
TIPOS = {"render": ("integraciones.render", "ProveedorRender"), "publicadores": ("integraciones.publicadores", "Publicador")}


def registro(tipo: str) -> dict[str, type]:
    if tipo not in TIPOS:
        raise ValueError(f"tipo de integración: {', '.join(TIPOS)}")
    paquete, base_nombre = TIPOS[tipo]
    base = getattr(importlib.import_module(f"{paquete}.base"), base_nombre)
    salida: dict[str, type] = {}
    for m in pkgutil.iter_modules([str(AQUI / tipo)]):
        if m.name.startswith("_") or m.name == "base":
            continue
        mod = importlib.import_module(f"{paquete}.{m.name}")
        for x in vars(mod).values():
            if isinstance(x, type) and issubclass(x, base) and x is not base and getattr(x, "clave", ""):
                if x.clave in salida:
                    raise ValueError(f"{tipo}: dos integraciones con la clave «{x.clave}»")
                faltan = [k for k in base.OBLIGATORIOS if not getattr(x, k, None)]
                if faltan:
                    raise ValueError(f"{tipo}/{m.name}.py: a {x.__name__} le falta {', '.join(faltan)}")
                salida[x.clave] = x
    return salida
