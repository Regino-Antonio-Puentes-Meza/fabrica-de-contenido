"""De la ficha al muñeco: hace los modelos que lleva el motor. Solo pide numpy (en Windows, desde WSL).

    python motor/munecos/modela.py <ficha.json | carpeta de fichas> <carpeta de salida> [ids…] [--basto 1.6]

`--basto`: la malla, más gruesa, para mirar deprisa. Lo normal es no llamarlo a mano: lo llama `herramientas/munecos.py modela`, que antes comprueba la
ficha. Cada personaje deja <id>.json y <id>.bin (muneco.py dice qué llevan) y tarda unos segundos.
"""
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")      # el reparto lo hacen los procesos
sys.path.insert(0, str(Path(__file__).resolve().parent))
import piezas  # noqa: E402


def main(a: list[str]) -> int:
    basto = 1.0
    if "--basto" in a: i = a.index("--basto"); basto = float(a[i + 1]); del a[i:i + 2]
    if len(a) < 2: print(__doc__); return 2
    de, sale, ids = Path(a[0]), Path(a[1]), a[2:]; fs = sorted(de.glob("*.json")) if de.is_dir() else [de]
    for f in fs:
        if ids and f.stem not in ids: continue
        t = time.time(); r = piezas.haz(json.loads(f.read_text(encoding="utf-8"))).guarda(sale, procesos=min(6, os.cpu_count() or 1), basto=basto); print(f"{f.stem}: {r['puntos']} puntos, {r['piezas']} piezas, {r['costuras']} costuras, {r['hebras']} hebras, {r['bytes'] / 1e6:.2f} MB, {time.time() - t:.0f} s", flush=True)
    return 0


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
