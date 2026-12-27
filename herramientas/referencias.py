"""Las imágenes de referencia del motor: cómo se ve hoy, para saber qué cambia un cambio del motor (no es para los vídeos).

    python herramientas/referencias.py hacer [--acabado clasico]          las 12 fotos de la demo del motor, guardadas como
                                                                          referencia en motor/referencias/<acabado>/
    python herramientas/referencias.py comparar <acabado-a> <acabado-b>   cuánto cambia cada foto (PSNR) y una hoja con las dos
                                                                          lado a lado (motor/referencias/comparaciones/)
    python herramientas/referencias.py comparar <acabado> --ahora         la referencia guardada contra el motor de ahora
    python herramientas/referencias.py repetir                            el mismo fotograma dos veces: tiene que salir igual

Las fotos son las de la demo (`motor/demo/`: tres platós, día y noche, multitud, efectos, once expresiones), pintadas por
software y sin alquilar nada (FOTOS_EN_GPU=0, `--sin-tarjeta`), para que salgan igual en cualquier ordenador. La demo se copia
a una carpeta temporal, con el motor de ahora (la demo guarda una copia suya, vieja): ni la demo ni `motor/` se tocan. La
copia lleva `acabado: '<acabado>'` en su `crearCorto` («clasico» si no se dice), para comparar acabados; `--acabado 3d` es el
estilo 3D (`estilo: '3d'`) y `--acabado detallado`, el «3D detallado», con un modelo para cada uno del reparto de la demo.

Por qué «repetir»: el render se reparte entre varias máquinas; si el motor pintara distinto el mismo fotograma (ruido sin
semilla, el reloj), se notaría un salto donde se juntan los trozos. Lo usa la prueba `prueba_motor_referencias`.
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
REFS = RAIZ / "motor" / "referencias"
SEGUNDOS = [0.8, 2.5, 4.0, 5.5, 7.0, 8.5, 10.0, 11.5, 13.0, 14.5, 16.5, 19.0]
NO_COPIAR = {"fotos", "fotos-banco", "renders", "fotos-sin-gpu", "node_modules", "snapshots"}


def _demo(acabado: str) -> Path:
    destino = Path(tempfile.mkdtemp(prefix="fabrica-referencias-")) / "demo"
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


def _fotos(acabado: str, segundos: list[float], nombre: str = "ref") -> list[Path]:
    carpeta = _demo(acabado)
    entorno = {**os.environ, "FOTOS_EN_GPU": "0"}
    orden = [sys.executable, str(RAIZ / "herramientas" / "fotos.py"), str(carpeta), "--at",
             ",".join(f"{s:g}" for s in segundos), "--nombre", nombre, "--sin-tarjeta"]
    r = subprocess.run(orden, env=entorno, capture_output=True, text=True, encoding="utf-8", errors="replace")
    salida = sorted((carpeta / "fotos" / nombre).glob("t*.jpg"))
    if r.returncode != 0 or len(salida) != len(segundos):
        raise SystemExit(f"fotos.py no dejó las {len(segundos)} fotos:\n{(r.stdout + r.stderr)[-1500:]}")
    return salida


def _hoja(fotos: list[Path], destino: Path, columnas: int) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    entradas = []
    for f in fotos:
        entradas += ["-i", str(f)]
    # xstack con posiciones en múltiplos del ancho y alto de la primera foto (todas miden lo mismo)
    disposicion = "|".join(f"{'+'.join(['w0'] * (i % columnas)) or '0'}_{'+'.join(['h0'] * (i // columnas)) or '0'}"
                           for i in range(len(fotos)))
    filtro = f"xstack=inputs={len(fotos)}:layout={disposicion}:fill=black,scale=iw/2:-1"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *entradas, "-filter_complex", filtro, "-frames:v", "1",
                    "-q:v", "3", str(destino)], check=True)


def _psnr(a: Path, b: Path) -> float:
    r = subprocess.run(["ffmpeg", "-loglevel", "info", "-i", str(a), "-i", str(b), "-lavfi", "psnr", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"average:(inf|[\d.]+)", r.stderr)
    return float("inf") if not m or m.group(1) == "inf" else float(m.group(1))


def hacer(acabado: str) -> int:
    fotos = _fotos(acabado, SEGUNDOS)
    destino = REFS / acabado
    shutil.rmtree(destino, ignore_errors=True)
    destino.mkdir(parents=True)
    for f in fotos:
        shutil.copyfile(f, destino / f.name)
    _hoja(sorted(destino.glob("t*.jpg")), destino / "hoja.jpg", 6)
    print(f"{len(fotos)} fotos de referencia en {destino.relative_to(RAIZ)} (y su hoja, hoja.jpg)")
    return 0


def comparar(a: str, b: str | None) -> int:
    fa = sorted((REFS / a).glob("t*.jpg"))
    if not fa:
        raise SystemExit(f"no hay referencia «{a}»: python herramientas/referencias.py hacer --acabado {a}")
    if b:
        fb = sorted((REFS / b).glob("t*.jpg"))
        if not fb:
            raise SystemExit(f"no hay referencia «{b}»: python herramientas/referencias.py hacer --acabado {b}")
    else:
        fb, b = _fotos(a, SEGUNDOS, "ahora"), "ahora"
    print(f"{'foto':<12} PSNR (dB; inf = igual, más de 40 = no se nota, menos de 30 = cambio visible)")
    pares = []
    for x, y in zip(fa, fb):
        p = _psnr(x, y)
        pares += [x, y]
        print(f"{x.name:<12} {'igual' if p == float('inf') else f'{p:.1f}'}")
    _hoja(pares, REFS / "comparaciones" / f"{a}-contra-{b}.jpg", 4)
    print(f"hoja lado a lado (izquierda {a}, derecha {b}): motor/referencias/comparaciones/{a}-contra-{b}.jpg")
    return 0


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


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0
    orden = sys.argv[1]
    acabado = sys.argv[sys.argv.index("--acabado") + 1] if "--acabado" in sys.argv else "clasico"
    if not re.fullmatch(r"[a-z0-9_-]{1,30}", acabado):
        raise SystemExit("el acabado es un nombre corto: letras, números, - y _")
    if orden == "hacer":
        return hacer(acabado)
    if orden == "comparar":
        resto = [x for x in sys.argv[2:] if not x.startswith("--")]
        if not resto:
            raise SystemExit("comparar <acabado-a> <acabado-b>  o  comparar <acabado> --ahora")
        return comparar(resto[0], None if "--ahora" in sys.argv else (resto[1] if len(resto) > 1 else None))
    if orden == "repetir":
        return repetir()
    raise SystemExit(f"orden desconocida: {orden} (hacer, comparar, repetir)")


if __name__ == "__main__":
    sys.exit(main())
