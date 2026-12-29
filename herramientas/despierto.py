"""Que el ordenador no se suspenda mientras la fábrica trabaja.

Un portátil enchufado se duerme solo al rato de no tocarlo, y con él se para lo que esté haciendo: un render de horas, o quien vigila unas máquinas alquiladas
que siguen cobrando (medido el 28-12-2026: a los 45 minutos, en mitad de un vídeo «3D realista»).

    import despierto
    with despierto.mientras("pintar un vídeo"):
        …

Solo evita la suspensión por no usarlo: la pantalla se apaga como siempre, y cerrar la tapa o suspenderlo a mano sigue valiendo. No cambia ningún ajuste: es una
petición que dura lo que dura el trabajo, y se suelta al acabar, también si lo matan. Donde no se puede (o no hace falta: un servidor no se duerme) no hace nada.

    python herramientas/despierto.py        dice cómo se haría aquí y si funciona
"""
from __future__ import annotations

import base64
import contextlib
import os
import select
import shutil
import subprocess
import sys
from pathlib import Path

YA = "FABRICA_DESPIERTO"               # lo pone quien ya lo está pidiendo, para que lo que lance no lo pida otra vez; a 1, no se pide
SIN_VENTANA = {"creationflags": 0x08000000} if os.name == "nt" else {}
NO_TE_DUERMAS, COMO_SIEMPRE = 0x80000001, 0x80000000      # SetThreadExecutionState: ES_CONTINUOUS | ES_SYSTEM_REQUIRED, y ES_CONTINUOUS a secas
# desde WSL, a Windows: lo pide y espera a que se le cierre la entrada
WINDOWS = f"""$ProgressPreference = 'SilentlyContinue'
$e = Add-Type -PassThru -Name Energia -Namespace Fabrica -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);'
if ($e::SetThreadExecutionState([uint32]{NO_TE_DUERMAS}) -eq 0) {{ exit 1 }}
[Console]::Out.WriteLine('despierto')
[void][Console]::In.ReadToEnd()"""
ESPERA = "echo despierto; exec cat > /dev/null"


def _powershell() -> str | None:
    f = Path("/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe")      # un servicio no lleva las carpetas de Windows en su PATH
    return shutil.which("powershell.exe") or (str(f) if f.exists() else None)


def en_wsl() -> bool:
    try:
        return "microsoft" in Path("/proc/version").read_text(encoding="utf-8").lower()
    except OSError:
        return False


def orden(por: str) -> list[str] | None:
    """El programa que lo pide aquí mientras tenga la entrada abierta. None si no hay ninguno (en Windows a secas no hace falta: lo pide este proceso)."""
    if en_wsl():
        p = _powershell()
        return [p, "-NoProfile", "-NonInteractive", "-EncodedCommand", base64.b64encode(WINDOWS.encode("utf-16-le")).decode()] if p else None
    if sys.platform == "darwin" and (c := shutil.which("caffeinate")):
        return [c, "-i", "sh", "-c", ESPERA]
    if sys.platform.startswith("linux") and (c := shutil.which("systemd-inhibit")):
        return [c, "--what=idle:sleep", "--mode=block", "--who=La Fábrica de Contenido", f"--why={por}", "sh", "-c", ESPERA]
    return None


@contextlib.contextmanager
def mientras(por: str = "trabajar"):
    """Da True si se ha podido pedir. Nunca falla: si no se puede, el trabajo sigue igual."""
    if os.environ.get(YA):
        yield True
        return
    p, si = None, False
    try:
        if os.name == "nt":
            import ctypes
            si = bool(ctypes.windll.kernel32.SetThreadExecutionState(NO_TE_DUERMAS))      # type: ignore[attr-defined]
        elif o := orden(por):
            p = subprocess.Popen(o, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
            lee, _, _ = select.select([p.stdout], [], [], 20)      # lo dice en cuanto está pedido; si no vale, se va sin decir nada
            si = bool(lee) and b"despierto" in p.stdout.readline()      # type: ignore[union-attr]
    except (OSError, AttributeError):
        pass
    if si:
        os.environ[YA] = "1"
    try:
        yield si
    finally:
        if si:
            os.environ.pop(YA, None)
        if os.name == "nt" and si:
            import ctypes
            ctypes.windll.kernel32.SetThreadExecutionState(COMO_SIEMPRE)                  # type: ignore[attr-defined]
        if p:
            for t in (p.stdin, p.stdout):
                with contextlib.suppress(OSError):
                    t.close()                                  # type: ignore[union-attr]
            try:
                p.wait(5)
            except subprocess.TimeoutExpired:
                p.kill()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    o = orden("probar")
    if os.name != "nt" and not o:
        print("aquí no hay forma de pedirlo: si este ordenador se suspende solo, quítaselo en sus ajustes de energía")
        return 1
    with mientras("probar") as si:
        print(("sí" if si else "no") + f" se puede: {'se lo pide a Windows' if os.name == 'nt' or en_wsl() else Path(o[0]).name}")
    return 0 if si else 1


if __name__ == "__main__":
    sys.exit(main())
