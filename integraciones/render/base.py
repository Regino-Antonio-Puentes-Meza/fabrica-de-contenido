"""El contrato de un proveedor de render: lo que tiene que saber hacer para que la fábrica le pida un vídeo.

Un proveedor nuevo es un fichero de esta carpeta con una clase que hereda de ProveedorRender, rellena lo de OBLIGATORIOS
y escribe los métodos. Junto a él, su `GUIA.md` (`<clave>.GUIA.md`): lo que el agente tiene que hacer distinto con este
proveedor (qué deja en la escena, qué le pide). Ver integraciones/LEEME.md.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Capacidades:
    lado_min: int = 320
    lado_max: int = 1920                   # píxeles del lado más largo
    duracion_max: float = 180.0            # segundos
    genera: str = "escena"                 # «escena» (pinta la escena del motor) · «clips» (genera tomas que se montan) · «video» (todo)
    fps: tuple[int, ...] = (30,)
    previa: bool = True                    # si sabe hacer un render rápido de prueba


@dataclass
class Estimacion:
    dolares: float
    minutos: float
    nota: str = ""


@dataclass
class Trabajo:
    """Un render pedido. `estado`: pendiente (falta algo de quien lo encargó, como un permiso: lo dice `error`) · trabajando · hecho · fallo. `salida`: el mp4 al acabar."""
    id: str
    estado: str
    salida: Path | None = None
    coste: float = 0.0
    error: str = ""
    detalle: dict = field(default_factory=dict)


class ProveedorRender:
    OBLIGATORIOS = ("clave", "nombre")
    clave: str = ""
    nombre: str = ""
    claves: tuple[str, ...] = ()            # las de herramientas/claves.py que necesita (no se leen aquí: se comprueba que estén)
    estilos: tuple[str, ...] = ()           # los de formatos.ESTILOS que pinta: el estilo del encargo dice con qué proveedor se hace el vídeo
    capacidades = Capacidades()

    def admite(self, ancho: int, alto: int, duracion: float) -> str:
        """'' si puede hacer ese vídeo; si no, por qué."""
        c = self.capacidades
        if max(ancho, alto) > c.lado_max or min(ancho, alto) < c.lado_min:
            return f"{self.nombre} hace de {c.lado_min} a {c.lado_max} px por lado"
        if duracion > c.duracion_max:
            return f"{self.nombre} hace vídeos de {c.duracion_max:g} s como mucho"
        return ""

    def listo(self) -> tuple[bool, str]:
        """(si tiene lo que necesita para trabajar, qué falta). Sin red: solo mira que estén sus claves."""
        raise NotImplementedError

    def estima(self, video: Path) -> Estimacion:
        """Lo que costaría y tardaría el render final de ese vídeo, antes de pedirlo."""
        raise NotImplementedError

    def render(self, video: Path, previa: bool = False) -> Trabajo:
        """Pide el render. Puede volver enseguida (estado «trabajando») si el proveedor trabaja por solicitudes."""
        raise NotImplementedError

    def estado(self, trabajo: Trabajo) -> Trabajo:
        """Cómo va un render pedido; al acabar, descarga el resultado a `salida`."""
        raise NotImplementedError
