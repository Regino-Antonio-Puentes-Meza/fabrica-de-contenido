"""Que el motor pinte igual el mismo fotograma dos veces (no es para los vídeos).

    python herramientas/repetible.py

Las fotos son de la demo (`motor/demo/`), pintadas por software y sin alquilar nada (FOTOS_EN_GPU=0, `--sin-tarjeta`). La demo
se copia a una carpeta temporal, con el motor de ahora (la demo guarda una copia suya, vieja): ni la demo ni `motor/` se tocan.

Por qué: el render se reparte entre varias máquinas; si el motor pintara distinto el mismo fotograma (ruido sin semilla, el
reloj), se notaría un salto donde se juntan los trozos. Lo usa la prueba `prueba_motor_repetible`.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DEMO = RAIZ / "motor" / "demo"
NO_COPIAR = {"fotos", "fotos-banco", "renders", "fotos-sin-gpu", "node_modules", "snapshots"}


def _demo(acabado: str) -> Path:
    destino = Path(tempfile.mkdtemp(prefix="fabrica-repetible-")) / "demo"
    shutil.copytree(DEMO, destino, ignore=lambda d, n: [x for x in n if x in NO_COPIAR or (d == str(DEMO) and x == "motor")])
    # el motor de AHORA (la demo guarda una copia suya, que puede ser vieja: con ella no se probaba nada nuevo)
    for parte in ("src", "kit", "vendor", "fuentes", *(["modelos"] if acabado == "detallado" else [])):
        shutil.copytree(RAIZ / "motor" / parte, destino / "motor" / parte)
    if True:                                     # siempre explícito: el motor puede cambiar de acabado por defecto
        h = destino / "historia.js"
        texto = h.read_text(encoding="utf-8")
        # «3d» y «detallado» no son acabados: son estilos (con el acabado por defecto)
        if acabado == "detallado":
            for quien, modelo in (("rey", "ramon"), ("guardia", "mateo"), ("progra", "lola"), ("banquero", "bruno")):
                texto, n = re.subn(rf"(\n    {quien}: {{) (?=cuerpo|ropa)", rf"\1 modelo: '{modelo}', ", texto, count=1)
                if not n:
                    raise SystemExit(f"la demo no tiene a «{quien}» en su reparto: no sé qué modelo darle")
        opcion = f"estilo: '{acabado}'" if acabado in ("3d", "detallado") else f"acabado: '{acabado}'"
        texto, n = re.subn(r"crearCorto\(\{", f"crearCorto({{ {opcion},", texto, count=1)
        if not n:
            raise SystemExit("la demo no tiene crearCorto({ ...: no sé dónde poner el acabado")
        h.write_text(texto, encoding="utf-8")
    return destino


def _fotos(acabado: str, segundos: list[float], nombre: str) -> list[Path]:
    carpeta = _demo(acabado)
    entorno = {**os.environ, "FOTOS_EN_GPU": "0"}
    orden = [sys.executable, str(RAIZ / "herramientas" / "fotos.py"), str(carpeta), "--at",
             ",".join(f"{s:g}" for s in segundos), "--nombre", nombre, "--sin-tarjeta"]
    r = subprocess.run(orden, env=entorno, capture_output=True, text=True, encoding="utf-8", errors="replace")
    salida = sorted((carpeta / "fotos" / nombre).glob("t*.jpg"))
    if r.returncode != 0 or len(salida) != len(segundos):
        raise SystemExit(f"fotos.py no dejó las {len(segundos)} fotos:\n{(r.stdout + r.stderr)[-1500:]}")
    return salida


def repetir() -> int:
    segundos = [4.0, 13.0]
    distintas = []
    acabados = ("clasico", "pulido", "3d", "detallado")         # el pulido, con su oclusión, y los personajes 3D: tampoco pueden llevar ruido
    with ThreadPoolExecutor(3) as grupo:            # tandas independientes (cada una con su copia): de tres en tres
        tandas = {(a, n): grupo.submit(_fotos, a, segundos, n) for a in acabados for n in ("uno", "dos")}
    for acabado in acabados:
        uno, dos = tandas[acabado, "uno"].result(), tandas[acabado, "dos"].result()
        distintas += [f"{acabado}/{x.name}" for x, y in zip(uno, dos)
                      if hashlib.sha256(x.read_bytes()).digest() != hashlib.sha256(y.read_bytes()).digest()]
    if distintas:
        print("DISTINTAS: " + ", ".join(distintas) + " (el motor no pinta igual el mismo fotograma)")
        return 1
    print(f"iguales: {len(segundos)} fotogramas (clásico, pulido, 3D y 3D detallado) pintados dos veces, idénticos byte a byte")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(__doc__)
        sys.exit(0 if sys.argv[1] in ("-h", "--help") else 2)
    sys.exit(repetir())
