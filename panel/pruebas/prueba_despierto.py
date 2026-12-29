"""    python panel/pruebas/prueba_despierto.py

QUE EL ORDENADOR NO SE SUSPENDA MIENTRAS SE HACE UN VÍDEO (herramientas/despierto.py), sin pedírselo al de verdad: en vez del programa
del sistema se pone uno que solo espera. Se comprueba que se pide al empezar, que se suelta al acabar (también si el trabajo falla o si
lo matan), que no se pide dos veces y que, donde no se puede, el trabajo sigue igual."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "herramientas"))
os.environ.pop("FABRICA_DESPIERTO", None)                      # todas.py lo pone para que las demás no molesten al sistema
import despierto  # noqa: E402

fallos: list[str] = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("✓ " if ok else "✗ ") + que + ("" if ok else f"  → {detalle}"))
    if not ok:
        fallos.append(que)


def vivo(pid: int) -> bool:
    try:
        return "Z" not in Path(f"/proc/{pid}/stat").read_text().split(")")[1][:3]
    except OSError:
        return False


if os.name == "nt":                                            # allí lo pide este mismo proceso: basta con que entre y salga
    with despierto.mientras("probar") as si:
        comprueba("en Windows se pide", si)
else:
    lanzados: list[subprocess.Popen] = []
    popen = subprocess.Popen
    despierto.subprocess.Popen = lambda *a, **k: lanzados.append(popen(*a, **k)) or lanzados[-1]      # type: ignore[misc]
    despierto.orden = lambda por: ["sh", "-c", despierto.ESPERA]
    with despierto.mientras("probar") as si:
        comprueba("se pide, y dura mientras dura el trabajo", si and vivo(lanzados[0].pid))
        with despierto.mientras("otra vez") as si2:
            comprueba("lo de dentro no lo pide otra vez", si2 and len(lanzados) == 1, len(lanzados))
        comprueba("y al acabar lo de dentro sigue pedido", vivo(lanzados[0].pid) and os.environ.get("FABRICA_DESPIERTO") == "1")
    comprueba("se suelta al acabar", not vivo(lanzados[0].pid) and "FABRICA_DESPIERTO" not in os.environ)
    try:
        with despierto.mientras("probar"):
            raise RuntimeError("el trabajo falla")
    except RuntimeError as e:
        comprueba("si el trabajo falla, se suelta y el fallo llega a quien toca", not vivo(lanzados[-1].pid) and "falla" in str(e))
    tmp = tempfile.TemporaryDirectory(prefix="fabrica-despierto-")
    quien = Path(tmp.name) / "quien es.pid"                     # con un espacio, como puede tenerlo la carpeta de cualquiera
    h = popen([sys.executable, "-c", f"import sys, time; sys.path.insert(0, {str(RAIZ / 'herramientas')!r}); import despierto\n"
               "despierto.orden = lambda por: ['sh', '-c', 'echo $$ > \"$0\"; echo despierto; exec cat > /dev/null', sys.argv[1]]\n"
               "with despierto.mientras('x'):\n    print('ya', flush=True); time.sleep(60)", str(quien)], stdout=subprocess.PIPE, text=True)
    h.stdout.readline()                                        # type: ignore[union-attr]
    otro = int(quien.read_text())                              # está escrito antes de decir «despierto», y sin eso no se llega a «ya»
    antes = vivo(otro)
    h.kill()
    h.wait()
    time.sleep(0.5)
    comprueba("si matan a quien trabaja, también se suelta", antes and not vivo(otro))
    tmp.cleanup()
    for que, o in (("el programa falla", ["sh", "-c", "exit 1"]), ("el programa no está", ["/no/existe"]), ("no hay programa", None)):
        despierto.orden = lambda por, o=o: o
        with despierto.mientras("probar") as si:
            comprueba(f"si {que}, el trabajo sigue igual", si is False and "FABRICA_DESPIERTO" not in os.environ)

print("\n" + ("TODO BIEN" if not fallos else f"{len(fallos)} FALLOS: " + "; ".join(fallos)))
sys.exit(1 if fallos else 0)
