"""En qué va la gente: los vehículos que nombra una historia, por dónde van y a qué velocidad. Son datos, sin Blender: los usa `motor/taller/estudio/marcha.py` para
ponerlos en marcha, y `realista.py plan` para avisar si la historia va en uno y ningún plano lo enseña entero.

Añadir un vehículo es añadir una línea. `por`: vía, carretera, camino, agua o aire. `vel`: metros por segundo, los de un viaje normal."""
from __future__ import annotations

import re
import unicodedata

POR = ("via", "carretera", "camino", "agua", "aire")
VEHICULOS = {
    "tren": {"por": "via", "vel": 16, "dice": "tren trenes ferrocarril locomotora vagon vagones metro"},
    "tranvia": {"por": "via", "vel": 9, "dice": "tranvia tranvias"},
    "carro": {"por": "carretera", "vel": 18, "dice": "carro carros coche coches auto autos automovil taxi patrulla"},
    "camioneta": {"por": "carretera", "vel": 18, "dice": "camioneta camionetas furgoneta furgon todoterreno pickup ambulancia"},
    "camion": {"por": "carretera", "vel": 16, "dice": "camion camiones trailer volqueta"},
    "autobus": {"por": "carretera", "vel": 16, "dice": "autobus autobuses bus buses guagua colectivo"},
    "moto": {"por": "carretera", "vel": 18, "dice": "moto motos motocicleta motocicletas scooter"},
    "bicicleta": {"por": "camino", "vel": 5, "dice": "bicicleta bicicletas bici bicis"},
    "tractor": {"por": "camino", "vel": 6, "dice": "tractor tractores"},
    "carreta": {"por": "camino", "vel": 2.5, "dice": "carreta carretas diligencia carruaje"},
    "barco": {"por": "agua", "vel": 8, "dice": "barco barcos buque navio velero crucero ferri ferry yate"},
    "lancha": {"por": "agua", "vel": 10, "dice": "lancha lanchas barca barcas bote botes canoa"},
    "avion": {"por": "aire", "vel": 90, "dice": "avion aviones avioneta jet"},
    "helicoptero": {"por": "aire", "vel": 45, "dice": "helicoptero helicopteros"},
}


def _limpio(x: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(x).lower()) if unicodedata.category(c) != "Mn")


def busca(que: str) -> str:
    """El vehículo que se llama así («coche» es «carro»), o vacío."""
    q = _limpio(que).strip()
    return q if q in VEHICULOS else next((k for k, v in VEHICULOS.items() if q in v["dice"].split()), "")


def van_en(texto: str) -> str:
    """El vehículo en el que va la gente, según el texto: el que se nombra con «en un», «subidos al», «a bordo de»… Vacío si solo se nombra de paso («ve un coche», «mucho tren») o no hay."""
    for m in re.finditer(r"\b(?:en|(?:a bordo|dentro|encima) de|(?:sub\w+|mont\w+|viaj\w+) (?:a|en))\s+(?:(?:un|una|el|la|los|las|su|sus)\s+)?(\w+)|\b(?:sub\w+|mont\w+) al\s+(\w+)|\b(?:del|al)\s+(\w+)\s+en marcha", _limpio(texto)):
        if k := busca(next(x for x in m.groups() if x)):
            return k
    return ""
