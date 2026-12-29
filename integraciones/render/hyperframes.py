"""El render de siempre: la escena del motor (three.js sobre HyperFrames), pintada en una máquina de vast.ai.

Es el primer proveedor del registro y solo delega en `herramientas/manos.py` (que es quien alquila, sube, renderiza, baja,
apunta el gasto y apaga). La skill lo sigue llamando directamente; esta clase existe para que el panel o un proveedor
nuevo tengan con qué compararse, y para que el contrato se pruebe con uno real.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from .base import Capacidades, Estimacion, ProveedorRender, Trabajo

RAIZ = Path(__file__).resolve().parents[2]


class HyperFrames(ProveedorRender):
    clave = "hyperframes"
    nombre = "HyperFrames en vast.ai"
    claves = ("VAST_API_KEY",)
    estilos = ("2d", "3d", "detallado")
    # lo que admite hoy herramientas/formatos.py (LIMITES): el lado más largo, 1920, hasta que se mida más grande
    capacidades = Capacidades(lado_min=320, lado_max=1920, duracion_max=180.0, genera="escena", fps=(30,), previa=True)

    def listo(self) -> tuple[bool, str]:
        sys.path.insert(0, str(RAIZ / "herramientas"))
        import claves                                     # mira si está; nunca la enseña
        return (True, "") if claves.clave("VAST_API_KEY", obligatoria=False) else (False, "falta la clave de Vast.ai")

    def estima(self, video: Path) -> Estimacion:
        # Una cota alta, con lo medido: el render final de un short (58 s, 1080x1920) tardó unos 120 s con 4 procesos en una
        # RTX 3060 Ti (herramientas/recetas/render.sh, 20-11-2026); manos.py no alquila máquinas de más de PERFIL["dph"]
        # (0,60 $/h); y la factura sale REAL_SOBRE_LIBRO (1,6) veces lo apuntado. Crece con la duración y los píxeles. No
        # cuenta arrancar la máquina, subir la escena y bajar el vídeo, ni la máquina de guardia de las fotos.
        sys.path.insert(0, str(RAIZ / "herramientas"))
        import formatos
        import manos
        r = formatos.reglas(video)
        factor = (r["duracion_objetivo"] / 58) * (r["ancho"] * r["alto"] / (1080 * 1920))
        minutos = 2.0 * factor
        dph = float(manos.PERFIL["dph"])
        return Estimacion(dolares=round(dph * minutos / 60 * manos.REAL_SOBRE_LIBRO, 3), minutos=round(minutos, 1),
                          nota="cota alta del render final; sin arrancar la máquina, sin subir ni bajar, sin la máquina de guardia")

    def render(self, video: Path, previa: bool = False) -> Trabajo:
        orden = [sys.executable, str(RAIZ / "herramientas" / "manos.py"), "render", str(video)] + (["--previa"] if previa else [])
        r = subprocess.run(orden, cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", errors="replace")
        salida = video / "renders" / ("previa.mp4" if previa else "render.mp4")
        return Trabajo(id=f"{'previa' if previa else 'render'}-{video.name}", estado="hecho" if r.returncode == 0 else "fallo",
                       salida=salida if salida.is_file() else None, error=(r.stdout + r.stderr)[-500:] if r.returncode else "")

    def estado(self, trabajo: Trabajo) -> Trabajo:
        return trabajo                                     # manos.py trabaja en primer plano: al volver, ya está
