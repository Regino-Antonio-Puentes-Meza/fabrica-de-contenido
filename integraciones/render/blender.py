"""El «3D realista»: la escena de un vídeo pintada en Blender. En este equipo, gratis y en horas; o en varias máquinas de vast.ai a la vez, en menos de una.

Solo delega en `herramientas/realista.py`, que monta la escena si ha cambiado, pinta los fotogramas que falten (si se corta, se vuelve a pedir y sigue por donde
iba) y los une con sus subtítulos. Dónde se pinta lo dice el encargo (`pintar`), y no se alquila nada sin el permiso de quien encargó el vídeo (`permiso_vast`, que
se da en el panel): `cuadrilla.py` reparte los tramos y comprueba lo que vuelve, y `manos.py` alquila las máquinas, apunta lo que cuestan y las apaga siempre.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from .base import Capacidades, Estimacion, ProveedorRender, Trabajo

RAIZ = Path(__file__).resolve().parents[2]
SIN_PERMISO = 4                                            # con lo que sale realista.py si falta el permiso para alquilar


def _lee(f: Path) -> dict:
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


class Blender(ProveedorRender):
    clave = "blender"
    nombre = "Blender"
    claves = ()                                            # para pintar aquí, ninguna. En máquinas alquiladas, la de Vast.ai: si falta, lo dice `estima`
    estilos = ("realista",)
    capacidades = Capacidades(lado_min=320, lado_max=1920, duracion_max=180.0, genera="escena", fps=(30,), previa=True)

    def listo(self) -> tuple[bool, str]:
        sys.path.insert(0, str(RAIZ / "herramientas"))
        import taller
        falta = taller.falta()
        return not falta, falta

    def estima(self, video: Path) -> Estimacion:
        """Con la escena ya escrita, lo que mide realista.py: si aún no hay ningún fotograma, pinta un par. Antes, a ojo: por la duración y los píxeles del encargo."""
        sys.path.insert(0, str(RAIZ / "herramientas"))
        import formatos
        import manos
        import memoria
        video = Path(video).resolve()
        fuera = _lee(video / "encargo.json").get("pintar") == "maquinas"
        if not formatos.escena_hecha(video):
            r = formatos.reglas(video)
            minutos = memoria.minutos_pintando(r["duracion_objetivo"], "maquinas" if fuera else "aqui")["final"] * r["ancho"] * r["alto"] / (1080 * 1920)
            n = memoria.maquinas_para(r["duracion_objetivo"]) if fuera else 0
            dolares = n * manos.TIPICA["dph_total"] * minutos / 60 * manos.MARGEN_CUADRILLA
            return Estimacion(round(dolares, 2), round(minutos, 1), "a ojo: el vídeo aún no tiene escena" + (f", y con {n} máquinas" if n > 1 else ", y con una máquina" if n else ""))
        r = self._corre("estima", video)
        if r.returncode:
            raise RuntimeError(self._dice(r))
        p = _lee(video / "renders" / "realista" / "estima.json")
        if not p.get("fotogramas"):
            return Estimacion(0.0, 0.0, "ya está pintado")
        en = f"{p['maquinas']} máquinas alquiladas ({p['tarjeta']})" if p["maquinas"] > 1 else f"una máquina alquilada ({p['tarjeta']})"
        if fuera:
            return Estimacion(p["dolares"], p["minutos"], f"en {en}, con fotogramas medidos; como mucho, {p['hasta']:.2f} $" + ("" if p["puede"] else f". Ahora no se puede: {p['por_que']}"))
        return Estimacion(0.0, round(p["aqui_s"] / 60, 1), "en este equipo, con fotogramas medidos" + (f"; en {en}, unos {p['minutos']} min y {p['dolares']:.2f} $" if p["puede"] else ""))

    def render(self, video: Path, previa: bool = False) -> Trabajo:
        """Vuelve cuando está hecho: horas, si se pinta aquí. Si el encargo dice que en máquinas alquiladas y falta el permiso, vuelve enseguida «pendiente», con el
        precio en `detalle` y sin haber alquilado nada; dado el permiso, se vuelve a pedir."""
        sys.path.insert(0, str(RAIZ / "herramientas"))
        import manos
        video = Path(video).resolve()
        antes = manos.gastado_video(video.name)
        r = self._corre("render", video, "--ya", *(["--previa"] if previa else []))
        estado = {0: "hecho", SIN_PERMISO: "pendiente"}.get(r.returncode, "fallo")
        return Trabajo(id=f"{'previa' if previa else 'render'}-{video.name}", estado=estado, coste=round(manos.gastado_video(video.name) - antes, 3),
                       salida=video / "renders" / ("previa.mp4" if previa else "render.mp4") if estado == "hecho" else None, error="" if estado == "hecho" else self._dice(r),
                       detalle=_lee(video / "renders" / "realista" / "presupuesto.json") if estado == "pendiente" else {})

    def estado(self, trabajo: Trabajo) -> Trabajo:
        return trabajo                                     # realista.py trabaja en primer plano: al volver, ya está

    def _corre(self, orden: str, video: Path, *resto: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(RAIZ / "herramientas" / "realista.py"), orden, str(video), *resto], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", stdin=subprocess.DEVNULL, env={**os.environ, "PYTHONUTF8": "1"})

    @staticmethod
    def _dice(r: subprocess.CompletedProcess) -> str:
        """Lo que ha dicho al parar, en sus líneas «✗» o «⏸» (la causa va antes que la última); si se ha roto de otra forma, el final de lo que haya soltado."""
        lineas = [x.strip()[2:] for x in r.stdout.splitlines() if x.strip()[:2] in ("✗ ", "⏸ ")]
        return " · ".join(lineas)[:900] or (r.stdout + r.stderr).strip()[-500:]
