"""Modela los personajes de la muestra: python modela.py <dirección[,otra]> <carpeta de salida> [personajes...]"""
import importlib
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")      # el reparto lo hacen los procesos


def uno(d, n, sale):
    t = time.time(); v, c, l, h = importlib.import_module(d).TODOS[n]().guarda(Path(sale) / d); print(f"{d}/{n}: {v} puntos, {c} caras, {l} costuras, {h} hebras, {time.time() - t:.1f} s", flush=True)


if __name__ == "__main__":
    ps = [mp.get_context("fork").Process(target=uno, args=(d, n, sys.argv[2])) for d in sys.argv[1].split(",") for n in (sys.argv[3:] or importlib.import_module(d).TODOS)]
    for i in range(0, len(ps), 4):
        for p in ps[i:i + 4]: p.start()
        for p in ps[i:i + 4]: p.join()
    sys.exit(any(p.exitcode for p in ps))
