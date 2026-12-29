"""En la máquina alquilada, cada vez que el cerebro viene a por fotogramas (manos.py: _trae_pintados). Lee sus nombres («acto/f0001.png», uno por línea) y los
manda en un tar, en WebP sin pérdida: es la misma imagen, punto por punto, y pesa un tercio menos (1,4 MB en vez de 2,2). Con diez máquinas pintando a la vez, lo
que se queda corto es la conexión de quien los recibe (29-12-2026: bajaba 8,9 MB por segundo, y le mandaban casi 11). El que no se deja convertir va tal cual.

    cd /trabajo/pintado && <el Python que trae Blender> ../envia.py < nombres > tar

No abre Blender: solo usa su Python y su OpenImageIO. La receta (blender.sh) deja /trabajo/envia si aquí funciona; si no, los fotogramas viajan como están."""
from __future__ import annotations

import io
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import OpenImageIO as oiio

HILOS = 4                       # los demás hacen falta para pintar
APRIETA = "lossless:20"         # al máximo pesaría un 5 % menos, por el doble de procesador (de 0,45 a 0,96 s por fotograma)


def convierte(f: str, carpeta: str) -> tuple[str, bytes]:
    """Cómo se llama en el viaje y sus datos."""
    if f.endswith(".png"):
        sale = Path(carpeta) / (f.replace("/", "-") + ".webp")
        try:
            imagen = oiio.ImageBuf(f)
            imagen.specmod().attribute("Compression", APRIETA)
            if imagen.nchannels == 3 and imagen.write(str(sale), oiio.UINT8):      # (con numpy por medio, dos hilos a la vez se quedaban esperándose para siempre)
                return f.removesuffix(".png") + ".webp", sale.read_bytes()
        except Exception as e:  # noqa: BLE001 (pase lo que pase, el fotograma tiene que llegar)
            print(f"{f}: {e}", file=sys.stderr)
        finally:
            sale.unlink(missing_ok=True)
    return f, Path(f).read_bytes()


def main() -> None:
    piden = sys.stdin.read().split()
    with tempfile.TemporaryDirectory() as carpeta, ThreadPoolExecutor(HILOS) as hilos, tarfile.open(fileobj=sys.stdout.buffer, mode="w|") as t:
        for nombre, datos in hilos.map(lambda f: convierte(f, carpeta), piden):
            info = tarfile.TarInfo(nombre)
            info.size = len(datos)
            t.addfile(info, io.BytesIO(datos))


if __name__ == "__main__":
    main()
