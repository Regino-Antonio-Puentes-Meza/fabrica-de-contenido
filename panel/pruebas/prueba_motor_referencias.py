"""    python panel/pruebas/prueba_motor_referencias.py

El motor pinta igual el mismo fotograma dos veces (el render se reparte entre máquinas: si no, se nota el corte), y las
imágenes de referencia del motor están guardadas (`herramientas/referencias.py`, plan de trabajo F0). Pinta por software y
sin alquilar nada. Necesita node y ffmpeg: sin ellos (Windows sin WSL) se salta."""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

R = Path(__file__).resolve().parents[2]
sys.stdout.reconfigure(encoding="utf-8")
fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


refs = {a: len(list((R / "motor" / "referencias" / a).glob("t*.jpg"))) for a in ("clasico", "pulido", "3d")}
comprueba("las 12 fotos de referencia del clásico, del pulido y del 3D están guardadas", set(refs.values()) == {12}, refs)

calzados = re.search(r"const CALZADO = \{([^}]*)\}", (R / "motor/src/personaje.js").read_text(encoding="utf-8")).group(1)
manos = (R / "motor/src/manos3d.js").read_text(encoding="utf-8")
poses = re.search(r"const POSE = \{(.*?)\n\};", (R / "motor/src/personaje.js").read_text(encoding="utf-8"), re.S).group(1)
sin = [x for x in re.findall(r"^  (\w+): \{", poses, re.M) if x != "abajo" and f" {x}: [" not in manos]
comprueba("cada calzado del reparto tiene su forma en 3D, y cada pose su gesto de mano", not sin and all(f"  {x}: () =>" in manos for x in re.findall(r"(\w+):", calzados)), sin)

if not (shutil.which("npx") and shutil.which("ffmpeg")):
    print("  (sin node o ffmpeg: no se pinta nada)")
else:
    # el HOME de verdad: ahí están la copia de HyperFrames y su navegador (todas.py da a cada prueba un HOME vacío)
    entorno = dict(os.environ)
    try:
        import pwd
        entorno["HOME"] = pwd.getpwuid(os.getuid()).pw_dir
    except (ImportError, KeyError):
        pass
    entorno["FOTOS_EN_GPU"] = "0"
    r = subprocess.run([sys.executable, str(R / "herramientas" / "referencias.py"), "repetir"], cwd=R, env=entorno,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=280)
    comprueba("el mismo fotograma, pintado dos veces, sale idéntico byte a byte", r.returncode == 0 and "iguales" in r.stdout,
              (r.stdout + r.stderr)[-600:])

print("\n" + ("TODO BIEN" if not fallos else f"{len(fallos)} FALLOS: " + "; ".join(fallos)))
sys.exit(1 if fallos else 0)
