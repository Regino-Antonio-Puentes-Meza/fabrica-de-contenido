"""El taller de Blender en esta máquina: dónde está, dónde guarda lo que fabrica y cómo se le encarga algo. Lo usan los vídeos en «3D realista»
(`realista.py`) y los retratos de la galería (`panel/personajes.py`).

    FABRICA_BLENDER     el ejecutable (si no, el más nuevo de ~/taller-3d/blender-*/)
    FABRICA_PIEZAS      lo bajado de MakeHuman (~/taller-3d/bajadas), CC0: con eso se hace un cuerpo nuevo
    FABRICA_LIBRERIA    la librería: los cuerpos, los principales y los objetos ya hechos (~/estudio3d/libreria)

Los trabajos van de uno en uno en toda la máquina: dos Blender a la vez no caben en la tarjeta ni en la memoria. Un render tarda horas, así que
los cortos (montar un acto, unas fotos, un retrato) pasan delante: el que está pintando les cede el sitio entre un fotograma y otro y luego sigue.

    python herramientas/taller.py        qué hay aquí y qué falta
"""
from __future__ import annotations

import contextlib
import os
import platform
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import memoria  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
ESTUDIO = RAIZ / "motor" / "taller" / "estudio"
SIN_VENTANA = {"creationflags": 0x08000000} if os.name == "nt" else {}


def blender() -> Path | None:
    dicho = os.environ.get("FABRICA_BLENDER")
    try:
        hay = [Path(dicho)] if dicho else sorted((Path.home() / "taller-3d").glob("blender-*/blender"), reverse=True)
        return next((b for b in hay if b.is_file() and os.access(b, os.X_OK)), None)
    except (OSError, RuntimeError):
        return None


def piezas() -> Path:
    return Path(os.environ.get("FABRICA_PIEZAS") or Path.home() / "taller-3d" / "bajadas")


def libreria() -> Path:
    return Path(os.environ.get("FABRICA_LIBRERIA") or Path.home() / "estudio3d" / "libreria")


def falta() -> str:
    """Por qué esta máquina no puede hacer nada con Blender («» si puede)."""
    if not blender():
        return "Este servidor no tiene Blender"
    if not piezas().is_dir():
        return "Faltan las piezas de MakeHuman (motor/taller/estudio/LEEME.md)"
    return ""


def orden(guion: Path | str, *args: object, blend: Path | str | None = None) -> list[str]:
    """La orden que corre un guion del estudio, con la escena `blend` ya abierta si se da. Si el guion falla, Blender sale con 3."""
    f = Path(guion)
    return [str(blender()), "-b", *([str(blend)] if blend else []), "--python-exit-code", "3", "--python", str(f if f.is_absolute() else ESTUDIO / f), "--",
            *map(str, args)]


def _cola() -> Path:
    return Path(os.environ.get("FABRICA_CACHE") or Path.home() / ".cache" / "fabrica-shorts")


def hay_cola() -> bool:
    """¿Espera alguien con algo corto? Cada uno deja su papel mientras espera; el de un proceso que ya no existe no cuenta."""
    return any(not memoria._abandonado(f, 7200) for f in _cola().glob("blender.espera-*"))


@contextlib.contextmanager
def turno(largo: bool = False, avisa=None):
    """El turno de Blender en esta máquina. Uno `largo` (un tramo de render) deja pasar antes a los cortos que esperen. `avisa`: a quién se llama mientras se
    espera; si no se da, lo dice por pantalla, y así quien mira desde el panel sabe que no está colgado."""
    avisa = avisa or (lambda: print("  (hay otro trabajo de Blender en esta máquina: espero mi turno)", flush=True))
    mio = _cola() / f"blender.espera-{os.getpid()}-{threading.get_ident()}"
    if largo:
        while hay_cola():
            time.sleep(0.5)
    else:
        mio.parent.mkdir(parents=True, exist_ok=True)
        mio.write_text(f"{platform.node()} {os.getpid()}", encoding="utf-8")
    try:
        with memoria.candado(_cola() / "blender.cerrojo", espera=86400, viejo=86400, avisa=avisa):
            mio.unlink(missing_ok=True)
            yield
    finally:
        mio.unlink(missing_ok=True)


def corre(guion: Path | str, *args: object, blend: Path | str | None = None, registro: Path | None = None, limite: float | None = None,
          linea=None, largo: bool = False) -> int:
    """Corre un guion cuando le toque y espera. Lo que dice Blender va entero a `registro`; a `linea`, cada línea según sale (para contar cómo va). A los `limite`
    segundos de empezar se corta, y sale con un código negativo."""
    with turno(largo):
        return _corre(guion, *args, blend=blend, registro=registro, limite=limite, linea=linea)


def _corre(guion, *args, blend, registro, limite, linea) -> int:
    f = registro.open("a", encoding="utf-8") if registro else None
    p = subprocess.Popen(orden(guion, *args, blend=blend), cwd=RAIZ, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"}, **SIN_VENTANA)
    corta = threading.Timer(limite, p.kill) if limite else None      # leyendo lo que dice no se mira el reloj, y un guion colgado no dice nada
    if corta:
        corta.daemon = True
        corta.start()
    try:
        for x in p.stdout:                                   # type: ignore[union-attr]
            if f:
                f.write(x)
                f.flush()
            if linea:
                linea(x.rstrip("\n"))
        return p.wait()
    except BaseException:                                    # si a quien espera lo paran, Blender no se queda suelto
        p.kill()
        p.wait()
        raise
    finally:
        if corta:
            corta.cancel()
        if f:
            f.close()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"Blender:   {blender() or 'no está (FABRICA_BLENDER)'}")
    print(f"piezas:    {piezas()}{'' if piezas().is_dir() else '  ✗ no están (motor/taller/estudio/LEEME.md)'}")
    print(f"librería:  {libreria()}{'' if libreria().is_dir() else '  (vacía: la llena la primera escena)'}")
    return 1 if falta() else 0


if __name__ == "__main__":
    sys.exit(main())
