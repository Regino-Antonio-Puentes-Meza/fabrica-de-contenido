"""    python panel/pruebas/todas.py [prueba_x prueba_y …] [--a-la-vez 4] [-v]

Todas las pruebas de la fábrica (panel/pruebas/prueba_*.py), a la vez y cada una aislada: su propia copia de la fábrica
(sin .git, vídeos, sonidos ni datos) y su propio HOME, en una carpeta temporal que se borra al acabar. El original no se
toca. Sale con 1 si alguna falla, y de las que fallan enseña sus ✗ y el final de su salida (con -v, la salida entera).

Como mucho 4 a la vez: varias miden tiempos o arrancan un panel, y no conviene ahogar la máquina. En Windows, `python`
de la tienda no ejecuta nada y faltan ffmpeg y node: se corre desde WSL (`wsl -e python3 panel/pruebas/todas.py`).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
FUERA = shutil.ignore_patterns(".git", "videos", "sonidos", "biblioteca", "datos", "node_modules", "__pycache__", "claves.env")
LIMITE = 300                                      # segundos por prueba


def una(i: int, nombre: str, base: Path, tmp: Path) -> tuple[str, int, str, float]:
    copia, home = tmp / nombre / "la fábrica", tmp / nombre / "mi casa"      # con espacio y tilde, como puede tenerlos la carpeta de cualquiera
    suyo = tmp / f"t{i}"                          # lo temporal que cree la prueba, aquí dentro: se borra con lo demás (corto: el socket de Chrome no admite rutas largas)
    shutil.copytree(base, copia)
    home.mkdir(parents=True)
    suyo.mkdir()
    env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home), "PYTHONUTF8": "1", "FABRICA_SIN_MAQUINAS": "1", "FABRICA_DESPIERTO": "1", **dict.fromkeys(("TMPDIR", "TEMP", "TMP"), str(suyo))}
    for k in ("NOCTURNO_DATOS", "FABRICA_CACHE", "FABRICA_BLENDER", "FABRICA_PIEZAS", "FABRICA_LIBRERIA"):      # los de verdad, si alguien los tiene puestos
        env.pop(k, None)
    t0 = time.time()
    try:
        r = subprocess.run([sys.executable, str(copia / "panel" / "pruebas" / f"{nombre}.py")], cwd=copia, env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=LIMITE)
        return nombre, r.returncode, r.stdout + r.stderr, time.time() - t0
    except subprocess.TimeoutExpired as e:
        return nombre, 124, f"{e.stdout or ''}\n… cortada a los {LIMITE} s", time.time() - t0


def main(args: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    a_la_vez = int(args[args.index("--a-la-vez") + 1]) if "--a-la-vez" in args else 4
    todo = "-v" in args
    pedidas = [a.removesuffix(".py") for a in args if a.startswith("prueba_")]
    nombres = sorted(p.stem for p in AQUI.glob("prueba_*.py"))
    if pedidas:
        faltan = [p for p in pedidas if p not in nombres]
        if faltan:
            print("no existe:", ", ".join(faltan))
            return 2
        nombres = pedidas
    tmp = Path(tempfile.mkdtemp(prefix="fabrica-todas-"))
    t0 = time.time()
    try:
        base = tmp / "base"
        shutil.copytree(RAIZ, base, ignore=FUERA)
        with ThreadPoolExecutor(max_workers=max(1, a_la_vez)) as ex:
            resultados = list(ex.map(lambda x: una(*x, base, tmp), enumerate(nombres)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    malas = 0
    for nombre, rc, salida, s in resultados:
        bien, mal = salida.count("✓"), salida.count("✗")
        print(f"{'✓' if rc == 0 else '✗'} {nombre:28} {bien:3} bien  {mal:2} mal  {s:5.0f} s" + ("" if rc == 0 else f"  (sale con {rc})"))
        if rc != 0:
            malas += 1
            lineas = salida.splitlines()
            print("\n".join("    " + l for l in (lineas if todo else [l for l in lineas if "✗" in l][:15] + lineas[-5:])))
    print(f"\n{len(resultados) - malas} de {len(resultados)} bien, en {time.time() - t0:.0f} s")
    return 1 if malas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
