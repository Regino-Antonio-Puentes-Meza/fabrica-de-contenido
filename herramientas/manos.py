"""Las manos de la fábrica de contenido: máquinas de vast.ai por minutos que renderizan lo que el cerebro (una VPS sin tarjeta)
no puede. Hecho orden de consola: aquí no hay servicio, cada orden alquila o reutiliza, trabaja y se va.

    python manos.py render <carpeta del vídeo> [--previa] [--workers N]   el render de <carpeta>/escena en una máquina alquilada;
                                                                          deja <carpeta>/renders/render.mp4 (o previa.mp4). Si la escena es la
                                                                          misma que la del que hay, no alquila nada (--rehacer: lo repite)
    python manos.py fotos <carpeta del vídeo> --at 1.2,8,15.5             fotogramas sueltos pintados con tarjeta, en renders/fotos/
    python manos.py pinta <tanda.json>                                    los fotogramas de «3D realista» que le tocan a una máquina: la
                                                                          lanza cuadrilla.py, una vez por máquina, y solo con permiso
    python manos.py guardia <vídeo>                                       la máquina de guardia de un vídeo (la lanza fotos.py sola)
    python manos.py guardia-fin <vídeo>                                   la apaga ya (al acabar o parar el vídeo)
    python manos.py ofertas                                               las máquinas que servirían ahora, sin alquilar nada
    python manos.py gasto [--dias 7] [--libro]                            lo cobrado de verdad, por día y por vídeo (las
                                                                          facturas de vast.ai); --libro: lo que apunta el libro
    python manos.py estado                                                las máquinas guardadas ahora mismo
    python manos.py limpiar [--todas]                                     destruye las máquinas de esta instalación que no esté
                                                                          usando ahora mismo un trabajo ni una guardia vivos
                                                                          (--todas: también esas); la fábrica lo llama al acabar
    python manos.py repaso                                                lo que el panel corre cada 5 min: destruye solo lo que
                                                                          se ha quedado sin dueño (abajo)

Cómo funciona (lo aprendido en la fábrica de Reels, tal cual):
- La máquina se pide por la API de vast.ai con la imagen `nvidia/cuda:12.6.3-base-ubuntu24.04` y
  `NVIDIA_DRIVER_CAPABILITIES=all` (sin eso Chrome no llega a la tarjeta y cae a software sin decir nada), en modo SSH directo.
  Primero las de Europa, y entre ellas las que ya hicieron bien un trabajo. La que no contesta en 2 minutos o no trae la parte
  de gráficos del driver se destruye, se apunta (un día fuera, con su anfitrión) y se prueba la siguiente.
- El trabajo viaja como un tar por SSH a /trabajo, corre una receta (recetas/*.sh) y vuelve /trabajo/salida. Nada de lo que
  viaja lleva claves: la máquina es de un desconocido.
- La máquina que acaba bien se guarda GUARDAR_S (10 minutos) para el siguiente trabajo: alquilar, esperar y preparar son 2 o 3
  minutos, y un vídeo pide varios renders seguidos. Como aquí no hay servicio, la guarda un vigía (un proceso suelto que la
  destruye si nadie la toma), y `limpiar` las destruye por su etiqueta: la fábrica lo llama al acabar cada sesión. Las que
  un trabajo tiene cogidas en ese momento (en-uso.json, con el proceso que las usa) no se tocan: con varios vídeos a la vez,
  el que acaba primero no le quita la máquina al que está renderizando (pasó el 19-11-2026, sin render en marcha por suerte).
- El libro (~/.fabrica-shorts/manos-gasto.jsonl) apunta cada máquina nada más alquilarla (con su trabajo) y lo que costó
  cada trabajo, y el tope del día (MANOS_TOPE_DIA, 6 $) impide alquilar si lo gastado hoy más lo peor que puede costar la
  nueva lo pasa. Cada vídeo puede llevar además su propio tope (`tope_vast` en su encargo.json; `tope_video`): si no deja,
  apunta `videos/<vídeo>/tope-vast.json` y el trabajo falla diciendo que se pare ahí. **El libro solo cuenta la tarjeta** (precio por hora × segundos): vast.ai cobra además el disco, la bajada
  y la subida, y la factura sale un 40-60 % más cara. Por eso el tope cuenta el libro por REAL_SOBRE_LIBRO (1,6), y lo
  que se dice gastado sale de las facturas (`gasto`): van por máquina y por día, y se cruzan con el libro por el número de
  máquina. Una máquina que hizo varios trabajos (guardada entre uno y otro) se reparte entre ellos por sus segundos.

- **La guardia** (20-11-2026): en una máquina sin tarjeta (una VPS) las fotos de comprobación de la escena se pintan con el
  procesador y un vídeo tarda el triple. Así que cada vídeo tiene una máquina de guardia: la pide `fotos.py` en su primera
  foto (un proceso suelto que la alquila y la prepara en un par de minutos; mientras, las fotos se pintan allí mismo), y
  desde entonces todas las fotos del vídeo (decorados y actos, varias tandas a la vez) se pintan en ella, y sus renders la
  usan ya caliente, sin alquilar ni preparar otra. Se apaga sola: al acabar el vídeo (`guardia-fin`), tras
  MANOS_GUARDIA_OCIO_S sin uso (14 min) o a los MANOS_GUARDIA_MAX_S (90 min). Lo que cuesta va al libro como
  `fotos-<vídeo>` (los renders que corren en ella apuntan 0: su tiempo ya está en la guardia). Si su vigía muere, `limpiar`
  la destruye por su etiqueta. `limpiar` no toca la guardia de un vídeo que sigue vivo.

- **Ninguna máquina se queda alquilada sin dueño** (24-11-2026). El 23-11-2026, en la fábrica de ARGOS (de la que esta es
  copia, y con la misma cuenta de vast.ai), el tope del día dijo que no a un trabajo que ya había sacado de la lista su
  máquina guardada, y siete se quedaron encendidas sin trabajo unas 30 horas: 80 $ de los 156 de la cuenta. Aquí pasaba igual.
  Cada máquina está siempre cogida por un proceso vivo (en-uso.json), guardada con su vigía (guardadas.json) o de guardia
  (guardias/), y la que sale de una sin llegar a otra se destruye en ese momento: la guardada que toma un trabajo, o la usa o
  se destruye, pase lo que pase antes (el tope, vast.ai sin contestar a la búsqueda); la que se preparaba para guardia, también
  si a la guardia la matan. Debajo, el repaso (`repaso`: el panel lo corre cada 5 minutos, haya vídeos en marcha o no) destruye
  lo que se quedó sin dueño: la guardada que pasó su tiempo (su vigía murió), la cogida por un proceso que ya no vive, la
  guardia sin vigía, y lo que vast.ai tiene con la etiqueta de esta instalación sin que ningún fichero la conozca durante
  MANOS_GRACIA_S (10 min: un alquiler cuya respuesta no llegó, un destruir que no se pudo confirmar; sin-dueno.json). Cada
  destrucción se comprueba releyendo la máquina, y lo que costó va al libro, donde lo ve el tope. Y por debajo de todo, el
  vigilante de vast.ai de Talos destruye la `fabrica-shorts-*` que lleve 30 minutos sin hacer nada.

- **La cuadrilla** (28-12-2026): un vídeo en «3D realista» lo pinta Blender, y son horas en vez de minutos. `cuadrilla.py` lo
  reparte entre varias máquinas, y cada una es una orden `pinta`: su proceso, su máquina y su parte. Cambian cuatro cosas.
  Se elige por lo que cuesta el trabajo entero (lo que pinta cada tarjeta, PUNTOS, y lo que corre su procesador, `ritmo_cpu`),
  no por hora. Se prepara mientras suben los actos. Los fotogramas vuelven según se pintan, y de vuelta se le lleva su cola, que
  cambia: si una se cae solo se pierde lo que tenía a medias, y la que acaba sigue con lo de otra. Y no se alquila nada sin el
  permiso de quien encarga el vídeo (`permiso_vast` en su encargo.json, en dólares), que se comprueba aquí, contando lo
  peor que pueden costar todas las de esa tanda a la vez.

La clave de vast.ai: VAST_API_KEY, claves.env o ~/.config/vastai/vast_api_key (claves.py). La llave SSH, MANOS_SSH_KEY (por
defecto ~/.ssh/vast_ed25519): una que la cuenta de vast.ai tiene dada de alta, y vast.ai la pone en cada máquina nueva.
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import platform
import re
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import despierto  # noqa: E402
import entrega  # noqa: E402
from claves import clave  # noqa: E402

AQUI = Path(__file__).resolve().parent
RECETAS = AQUI / "recetas"
API = os.environ.get("FABRICA_VAST_API") or "https://console.vast.ai/api"        # la variable, para las pruebas: un vast.ai de mentira
IMAGEN = os.environ.get("MANOS_IMAGEN", "nvidia/cuda:12.6.3-base-ubuntu24.04")
ETIQUETA = "fabrica-shorts"
# Cada instalación marca sus máquinas: con la misma cuenta de vast.ai en dos sitios (el PC y una VPS), `limpiar` en uno
# destruía las del otro en plena producción, porque solo miraba la etiqueta común (visto el 21-11-2026, antes de que pasara).
DE_AQUI = f"{ETIQUETA}-i" + hashlib.sha1(f"{platform.node()}|{Path(__file__).resolve()}".encode()).hexdigest()[:6]
_CON_MARCA = re.compile(re.escape(ETIQUETA) + r"-i[0-9a-f]{6}-")       # la etiqueta de una instalación, la que sea
CASA = Path(os.environ.get("MANOS_CASA") or Path.home() / ".fabrica-shorts")
LLAVE = Path(os.environ.get("MANOS_SSH_KEY") or Path.home() / ".ssh" / "vast_ed25519")
LIBRO = CASA / "manos-gasto.jsonl"
GUARDADAS = CASA / "guardadas.json"
EN_USO = CASA / "en-uso.json"                # [{iid, pid, trabajo, desde}]: las que un trabajo tiene cogidas ahora mismo
# {iid: {visto, ya}}: las de esta instalación que vast.ai tiene y ningún fichero conoce, desde cuándo se ven así; «ya»: una
# que se quiso destruir y vast.ai no lo confirmó, que el repaso destruye sin esperar la gracia
SIN_DUENO = CASA / "sin-dueno.json"
# el repaso (24-11-2026): lo que lleva GRACIA_S sin dueño se destruye. La gracia cubre lo que tarda un alquiler en contestar
# (hasta 40 s, _api): la máquina recién alquilada existe en vast.ai antes de que su proceso la apunte. Lo peor que cuesta
# una perdida: la gracia más los 5 minutos entre repasos, unos 15 céntimos a 0,6 $/h (el 23-11-2026 fueron 30 horas)
GRACIA_S = int(os.environ.get("MANOS_GRACIA_S", "600"))
ALQUILER_S = 120        # `limpiar` deja para el repaso la que no conoce nadie y tiene menos: puede ser un alquiler en curso
CADUCA_S = 120          # una guardada que pasa GUARDAR_S y esto sigue ahí: su vigía (que la destruye a los GUARDAR_S) murió
MALAS = CASA / "manos-malas.json"          # {clave: hasta_cuándo}: máquinas y anfitriones que no arrancaron o no traían gráficos
CONOCIDOS = CASA / "known_hosts"
# el tope del día: una red contra un gasto desbocado, no un presupuesto. Con la máquina de guardia un vídeo son de 0,2 a
# 0,4 $ de vast.ai (antes, 0,07 $), y con 3 $ no cabían ni los vídeos que deja hacer en un día el cupo de Claude
TOPE_DIA = float(os.environ.get("MANOS_TOPE_DIA", "6"))
GUARDIA_DPH = float(os.environ.get("MANOS_GUARDIA_DPH", "0.40"))     # la de guardia vive casi una hora: aquí el precio sí cuenta
# lo que se espera a que una máquina recién alquilada conteste. Medido en 25 alquileres (20-11-2026): las que arrancan lo
# hacen en 38 s de mediana y 47 s el 90 %; una de cada seis no arranca nunca, y con 120 s se perdían dos minutos con cada una
ARRANQUE_S = int(os.environ.get("MANOS_ARRANQUE_S", "80"))
CADA_MIRA_S = float(os.environ.get("MANOS_CADA_MIRA_S", "3"))        # cada cuánto se mira si ya ha arrancado
ARRANQUE_CUADRILLA_S = 120     # las de Blender, varias a la vez: de 46 a 82 s las que contestaron de las ocho del 29-12-2026; con 80 se tiraron tres a las que ya les faltaba poco
GUARDAR_S = int(os.environ.get("MANOS_GUARDAR_S", "600"))
GUARDIAS = CASA / "guardias"               # <vídeo>.json: la máquina de guardia de cada vídeo (estado, pid de su vigía, destino)
# el ocio que aguanta: lo que tardan los tres críticos (de 5 a 14 min), para que el render final la encuentre caliente
GUARDIA_OCIO_S = int(os.environ.get("MANOS_GUARDIA_OCIO_S", "840"))
GUARDIA_MAX_S = int(os.environ.get("MANOS_GUARDIA_MAX_S", "5400"))
# La red de la máquina: el trabajo de un short pesa unos MB (las fotos, medio), así que basta con que no sea un goteo. Con
# 2 MB/s se descartaba la mitad de las máquinas desde una VPS (20-11-2026: la de Hostinger en Boston sube a 2-2,5 MB/s a
# Europa, y ese día se tiraron por «lentas» dos máquinas, una de ellas la que acababa de renderizar bien): lo que medía era
# la subida del servidor, no la máquina
RED_MIN_MBS = float(os.environ.get("MANOS_RED_MIN_MBS", "0.6"))
LENTA_S = float(os.environ.get("MANOS_LENTA_S", "30"))      # los segundos seguidos que puede ir casi parada una subida grande antes de dejar esa máquina
# el render de un short es WebGL: manda la tarjeta (cualquiera de 8 GB sobra) y que Chrome llegue a ella; los hilos, para
# repartir los fotogramas entre varios Chrome a la vez. La más rápida antes que la más barata: son minutos y céntimos
PERFIL = {"hilos": 8, "ram": 16000, "dph": 0.60, "disco": 24, "gpu_ram": 7500}
# Las de la cuadrilla: Blender quiere una tarjeta con núcleos de rayos y memoria para tener varias escenas abiertas a la vez
PERFIL_BLENDER = {"hilos": 8, "ram": 24000, "dph": 1.00, "disco": 24, "gpu_ram": 10000}
TIPICA = {"gpu_name": "RTX 4070 Ti", "dph_total": 0.20, "gpu_ram": 12000, "cpu_ram": 32000, "cpu_cores_effective": 12,       # para estimar sin clave: lo normal (29-12-2026)
          "cpu_name": "AMD Ryzen 7 5700X", "cpu_ghz": 4.6}
# Lo que pinta cada tarjeta con Blender: puntos de Blender Open Data, la mediana con OptiX en Blender 4.5.0
# (opendata.blender.org, 28-12-2026). El doble de puntos, la mitad de tiempo de tarjeta. Con CUDA, unos dos tercios (de 0,58 a
# 0,73 en las once que tienen las dos medidas)
PUNTOS_DE = {
    "RTX 5090": 14966, "RTX 4090": 11061, "RTX 4090 D": 10724, "RTX 6000 Ada": 10655, "L40": 9278, "RTX 5080": 9140, "RTX 4080 SUPER": 8419,
    "RTX 4080": 8388, "RTX 5090 Laptop": 7880, "L40S": 7848, "RTX 5070 Ti": 7589, "RTX 4070 Ti SUPER": 7116, "RTX 4090 Laptop": 6919,
    "RTX 4070 Ti": 6369, "RTX 4070 SUPER": 6251, "RTX 5070": 6174, "RTX 5000 Ada": 5677, "RTX 3090 Ti": 5553, "RTX 3090": 5412,
    "RTX 3080 Ti": 5323, "RTX 4070": 5216, "RTX A6000": 5145, "RTX 3080": 4529, "RTX A5000": 4390, "RTX 5060 Ti": 4309, "A40": 4077,
    "RTX 4060 Ti": 3941, "RTX 5060": 3680, "RTX 4070 Laptop": 3558, "RTX 3070 Ti": 3494, "RTX 4060 Laptop": 3276, "RTX 3070": 3190,
    "RTX 4060": 3182, "RTX A4000": 2960, "RTX 3080 Laptop": 2857, "RTX 3060 Ti": 2764, "RTX 3070 Laptop": 2704, "RTX 3060": 2155,
    "RTX 3060 Laptop": 2134, "RTX 3050": 1338, "RTX 3050 Laptop": 1144, "RTX 3050 6GB Laptop": 1036}
CON_CUDA = 0.65
# Lo que corre un hilo de cada familia de procesadores: puntos por GHz, a ojo y del orden de los de PassMark, y los GHz a los que llega.
# Preparar un fotograma es casi todo de un hilo. Un servidor hace menos de la mitad de lo que dice su ficha: baja de vueltas y sus núcleos
# se los reparten muchos inquilinos (SERVIDOR). Medido el 29-12-2026 con la misma escena y tarjetas parecidas: con un Threadripper PRO
# 5945WX, 1,5 s por fotograma; con un Xeon E5-2698 v3, 4,3. Por fotograma cuestan lo mismo
PROCESADORES = (
    (r"ULTRA [579] 2\d\d", 880, 5.4), (r"I[3579]-1[234]\d\d\d|14TH GEN|13TH GEN|12TH GEN", 780, 4.8), (r"I[3579]-11\d\d\d|11TH GEN", 690, 4.7),
    (r"XEON.*(W[579]-|[468]4\d\d[A-Z+]*\b|[68]5\d\d[A-Z+]*\b)", 720, 3.8), (r"XEON.*([68]3\d\d|[45]3\d\d)", 650, 3.5), (r"XEON.*E[35]-\d+.*V[34]", 380, 3.3),
    (r"XEON.*E[35]-", 320, 3.3), (r"XEON|I[3579]-\d{4,5}", 580, 3.8),
    (r"RYZEN(?! T).* 9\d{3}|EPYC 9\w\d5", 830, 5.4), (r"RYZEN(?! T).* [78]\d{3}|THREADRIPPER.* 79\d\d|EPYC [489]\w\d4", 780, 5.0),
    (r"RYZEN(?! T).* 5\d{3}|THREADRIPPER.* 59\d\d|EPYC 7\w\d3", 710, 4.5), (r"RYZEN(?! T).* [34]\d{3}|THREADRIPPER.* 39\d\d|EPYC 7\w\d2", 610, 4.0),
    (r"RYZEN|THREADRIPPER|EPYC", 540, 3.6))
SERVIDOR = r"XEON(?!.*W[579]?-)|EPYC(?! 4)", 0.45
# Un fotograma son tres cosas: lo que cualquier tarjeta tarda en cargarlo y limpiarle el grano (BASE_S), lo que pinta, que va con sus
# PUNTOS, y lo que lo prepara el procesador. Y ponerla en marcha: lo que tarda en encender (de una en una, de 28 a 55 s; varias a la vez,
# de 46 a 82) y en bajar y abrir Blender (de 22 a 40 s; 82 el Xeon), que es de un hilo: puntos de procesador por segundo
BASE_S = 1.0
ENCIENDE_S = 70
PREPARA = 75000
BLENDERS = 3
CADA_TRAE_S = float(os.environ.get("MANOS_CADA_TRAE_S", "10"))      # cada cuánto se trae lo que una máquina va pintando, y se le lleva su cola
CERCA = {"AT", "BE", "BG", "CH", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "GB", "GR", "HR", "HU", "IE", "IS", "IT", "LT",
         "LU", "LV", "MT", "NL", "NO", "PL", "PT", "RO", "RS", "SE", "SI", "SK", "UK"}
HILOS_UTILES = 24
NO_VIAJA = {"node_modules", "renders", ".git", "__pycache__", "fotos", "snapshots", ".cache"}


class Fallo(Exception):
    """Algo que se le dice a quien lo pidió tal cual."""


class Otra(Exception):
    """Esta máquina no sirve: se destruye y se prueba con otra oferta."""


def _di(texto: str) -> None:
    print(f"[manos {datetime.now(timezone.utc):%H:%M:%S}] {texto}", flush=True)


def _ahora() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# --- la API de vast.ai ---

def _api(metodo: str, ruta: str, cuerpo: dict | None = None, timeout: int = 40) -> dict:
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    txt = b""
    for intento in range(4):
        req = urllib.request.Request(API + ruta, method=metodo, data=datos, headers={
            "Authorization": "Bearer " + (clave("VAST_API_KEY") or ""), "Content-Type": "application/json", "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                txt = r.read()
            break
        except urllib.error.HTTPError as e:
            # vast.ai deja más o menos una petición por segundo, y un 429 no ha hecho nada: se espera y se repite (destruir y
            # comprobarlo son varias seguidas)
            if e.code == 429 and intento < 3:
                time.sleep(1.5 * (intento + 1))
                continue
            raise Fallo(f"vast.ai {metodo} {ruta.split('?')[0]}: {e.code} {e.read()[:300].decode('utf-8', 'replace')}") from None
        except (urllib.error.URLError, TimeoutError) as e:
            raise Fallo(f"vast.ai no contesta ({metodo} {ruta.split('?')[0]}): {e}") from None
    try:
        d = json.loads(txt or b"{}")
    except ValueError:
        raise Fallo(f"vast.ai contestó algo que no es JSON a {metodo} {ruta}") from None
    return d if isinstance(d, dict) else {"lista": d}


def _lee(f: Path, defecto):
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defecto


def _escribe(f: Path, d) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_name(f".{f.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, f)


class _Cerrojo:
    """Uno para el estado de las guardadas: varias órdenes a la vez (tres vídeos, o una orden y un vigía)."""

    def __enter__(self):
        CASA.mkdir(parents=True, exist_ok=True)
        self.f = CASA / "cerrojo"
        t0 = time.time()
        while True:
            try:
                self.fd = os.open(self.f, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                return self
            # (en Windows, el que se está borrando en ese momento da PermissionError en vez de FileExistsError: también es
            # que está cogido; visto el 24-11-2026 con varios trabajos a la vez en la prueba de las manos)
            except (FileExistsError, PermissionError):
                try:
                    if time.time() - self.f.stat().st_mtime > 30:       # uno que se quedó de un proceso muerto
                        self.f.unlink(missing_ok=True)
                except OSError:
                    pass
                if time.time() - t0 > 40:
                    raise Fallo("no pude tomar el cerrojo del estado de las manos") from None
                time.sleep(0.2)

    def __exit__(self, *a):
        os.close(self.fd)
        self.f.unlink(missing_ok=True)


def _malas() -> dict:
    return {k: v for k, v in _lee(MALAS, {}).items() if float(v) > time.time()}


def _apunta_mala(oferta: dict, horas: float, anfitrion: bool = True) -> None:
    with _Cerrojo():
        d = _malas()
        d[str(oferta.get("machine_id"))] = time.time() + horas * 3600
        if anfitrion and oferta.get("host_id") not in (None, ""):
            d[f"anfitrion:{oferta['host_id']}"] = time.time() + horas * 3600
        _escribe(MALAS, d)


def libro(dias: int = 1) -> list[dict]:
    if not LIBRO.exists():
        return []
    desde = (datetime.now(timezone.utc) - timedelta(days=dias - 1)).strftime("%Y-%m-%d")
    filas = []
    for linea in LIBRO.read_text(encoding="utf-8").splitlines():
        try:
            f = json.loads(linea)
        except ValueError:
            continue
        if str(f.get("fecha", ""))[:10] >= desde:
            filas.append(f)
    return filas


def _apunta(fila: dict) -> None:
    LIBRO.parent.mkdir(parents=True, exist_ok=True)
    with LIBRO.open("a", encoding="utf-8") as f:
        f.write(json.dumps(fila, ensure_ascii=False) + "\n")


def _piezas_de(tarjeta: str) -> frozenset:
    """«RTX 4070S Ti» (vast.ai) y «NVIDIA GeForce RTX 4070 Ti SUPER» (Blender) son la misma: su número y sus apellidos, sin orden."""
    t = re.sub(r"[^A-Z0-9]+", " ", str(tarjeta or "").upper().replace("SUPER", " S "))
    t = re.sub(r"(\d)([A-Z])", r"\1 \2", t)
    return frozenset(x for x in t.split() if x not in {"NVIDIA", "GEFORCE", "RTX", "GPU", "GENERATION", "PCIE", "SXM"})


PUNTOS = {_piezas_de(k): v for k, v in PUNTOS_DE.items()}


def puntos(tarjeta: str, api: str = "OPTIX") -> float:
    """Lo que pinta esa tarjeta con Blender (PUNTOS_DE), se llame como se llame. 0: no la conozco."""
    return PUNTOS.get(_piezas_de(tarjeta), 0) * (1.0 if api == "OPTIX" else CON_CUDA)


def ritmo_cpu(nombre: object, ghz: object = None) -> float:
    """Lo que corre un hilo de ese procesador, en puntos (PROCESADORES por sus GHz). De uno que no conozco, algo corriente."""
    t, (_, por_ghz, tope) = _cpu(nombre), _familia(nombre)
    return por_ghz * min(tope * 1.05, float(ghz or 0) or tope) * (SERVIDOR[1] if re.search(SERVIDOR[0], t) else 1.0)      # vast.ai da hasta 7 GHz a uno que llega a 4,5


def _cpu(nombre: object) -> str:
    return re.sub(r"\((R|TM)\)|[®™]", "", str(nombre or "")).upper()


def _familia(nombre: object) -> tuple[str, float, float]:
    """La fila de PROCESADORES de ese procesador."""
    return next((x for x in PROCESADORES if re.search(x[0], _cpu(nombre))), ("", 600, 4.0))


def cpu_de_aqui() -> float:
    try:
        return ritmo_cpu(re.search(r"^model name\s*: *(.+)$", Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="replace"), re.M)[1])      # type: ignore[index]
    except (OSError, TypeError):
        return ritmo_cpu("")


def ofertas(n: int = 10, perfil: dict | None = None, valora=None) -> list[dict]:
    """Las máquinas que servirían ahora, por orden. `valora(oferta)` da lo que costaría el trabajo en cada una (None: no sirve); sin él,
    primero las de cerca, las conocidas y las más rápidas."""
    p = perfil or PERFIL
    q = {"rentable": {"eq": True}, "verified": {"eq": True}, "num_gpus": {"eq": 1}, "reliability": {"gte": 0.98},
         "dph_total": {"lte": p["dph"]}, "inet_down": {"gte": 100}, "direct_port_count": {"gte": 1},
         "disk_space": {"gte": p["disco"]}, "cuda_max_good": {"gte": 12.6}, "cpu_ram": {"gte": p["ram"]},
         "type": "ondemand", "limit": 400, "order": [["dph_total", "asc"]]}
    if valora:
        q["allocated_storage"] = p["disco"]                    # que el precio por hora lleve ya el disco que se va a pedir
    lista = _api("POST", "/v0/bundles/", q).get("offers") or []
    malas = _malas()
    buenas = {str((f.get("maquina") or {}).get("machine_id")) for f in libro(7) if f.get("estado") == "hecho"}
    sirven = [o for o in lista
              if str(o.get("machine_id")) not in malas and f"anfitrion:{o.get('host_id')}" not in malas
              and float(o.get("cpu_cores_effective") or 0) >= p["hilos"] and float(o.get("gpu_ram") or 0) >= p["gpu_ram"]]
    if valora:
        con_precio = [(c, i, o) for i, o in enumerate(sirven) if (c := valora(o)) is not None]
        return [o for _, _, o in sorted(con_precio)][:n]

    def cerca(o: dict) -> bool:
        return str(o.get("geolocation") or "").rsplit(",", 1)[-1].strip().upper() in CERCA
    sirven.sort(key=lambda o: (not cerca(o), str(o.get("machine_id")) not in buenas,
                               -min(float(o.get("cpu_cores_effective") or 0), HILOS_UTILES), float(o.get("dph_total") or 99)))
    return sirven[:n]


def _instancia(iid: int) -> dict:
    d = _api("GET", f"/v0/instances/{iid}/")
    m = d.get("instances", d)
    if isinstance(m, list):
        m = m[0] if m else {}
    return m or {}


def _instancias() -> list[dict]:
    """Todas las máquinas de la cuenta. La lista de vast.ai va por páginas (/v1/instances/ da next_token, y se pide con
    after_token): hasta el 24-11-2026 `limpiar` leía solo la primera y no veía las demás, en una cuenta que comparten la
    fábrica de ARGOS, el oído de Baldur y esta."""
    vistas: list[dict] = []
    q = {"select_filters": json.dumps({}), "order_by": json.dumps([{"col": "id", "dir": "asc"}]), "limit": 25}
    for _ in range(40):                  # 1.000 máquinas: muchas más de las que tendrá la cuenta; nunca un bucle sin fin
        d = _api("GET", "/v1/instances/?" + urllib.parse.urlencode(q), timeout=30)
        vistas += [m for m in d.get("instances") or [] if isinstance(m, dict)]
        token = d.get("next_token")
        if not token or token == q.get("after_token"):
            return vistas
        q["after_token"] = token
    raise Fallo("vast.ai no deja de dar páginas de máquinas: no sé cuáles hay")


def _arrancando(iid: int) -> dict:
    """Cómo va una recién alquilada: {} si aún no sale. Una sola pregunta a vast.ai, la lista de la cuenta, para todas las que arrancan a la vez, que vale unos
    segundos: deja una petición por segundo, y ocho preguntando cada una por la suya se enteraban tarde (29-12-2026: contestaban en 72 s; de una en una, en 43)."""
    f = CASA / "arrancando.json"
    d = _lee(f, {})
    if not 0 <= time.time() - float(d.get("cuando") or 0) < CADA_MIRA_S:
        _escribe(f, {**d, "cuando": time.time()})          # las demás, con lo de antes hasta que llegue lo nuevo
        d = {"cuando": time.time(), "hay": {str(m.get("id")): {k: m.get(k) for k in ("actual_status", "status_msg", "ports", "public_ipaddr", "ssh_host", "ssh_port")} for m in _instancias()}}
        _escribe(f, d)
    return (d.get("hay") or {}).get(str(iid)) or {}


def _mia(etiqueta: object) -> bool:
    """Si una máquina es de esta instalación: su marca, o la etiqueta de antes de que llevaran marca. Las de otra instalación
    con la misma cuenta, las de la fábrica de ARGOS (fabrica-manos-…) y el oído de Baldur no se tocan nunca."""
    e = str(etiqueta or "")
    return e.startswith(DE_AQUI + "-") or (e.startswith(ETIQUETA + "-") and not _CON_MARCA.match(e))


@contextlib.contextmanager
def _sin_cortes():
    """Un kill (SIGTERM) que llega aquí dentro espera a que acabe el bloque. Entre pedir una máquina y apuntar que es nuestra no se puede cortar:
    vast.ai la crea igual, y no la soltaría nadie hasta el repaso (28-12-2026, parando una cuadrilla mientras alquilaba)."""
    if os.name == "nt" or threading.current_thread() is not threading.main_thread():
        yield
        return
    import signal
    llego: list = []
    antes = signal.signal(signal.SIGTERM, lambda *a: llego.append(a))
    try:
        yield
    finally:
        signal.signal(signal.SIGTERM, antes)
        if llego:
            os.kill(os.getpid(), signal.SIGTERM)


def crear(oferta: dict, etiqueta: str, disco: int | None = None) -> int:
    # si el alquiler no contesta (se corta a los 40 s), vast.ai puede haberla creado igual: aquí se prueba otra oferta, y esa,
    # que no conoce ningún fichero, la destruye el repaso pasada la gracia
    try:
        d = _api("PUT", f"/v0/asks/{oferta['id']}/", {"image": IMAGEN, "disk": disco or PERFIL["disco"], "runtype": "ssh_direct",
                                                     "label": etiqueta, "env": {"NVIDIA_DRIVER_CAPABILITIES": "all"},
                                                     "cancel_unavail": True})
    except Fallo as e:
        raise Otra(f"la oferta {oferta['id']} no se pudo alquilar: {str(e)[:200]}") from None
    if not d.get("success") or not d.get("new_contract"):
        raise Otra(f"la oferta {oferta['id']} no se pudo alquilar: {str(d)[:200]}")
    return int(d["new_contract"])


def _ya_no_esta(iid: int) -> bool | None:
    """Si vast.ai ya no tiene esa máquina (True), si la tiene (False) o si no lo sé porque no contesta (None)."""
    try:
        m = _instancia(iid)
    except Fallo as e:
        return True if re.search(r": 404\b|no_such_instance", str(e)) else None
    return not (isinstance(m, dict) and m.get("id") is not None)


def destruir(iid: int) -> bool:
    """La destruye y lo comprueba releyéndola (24-11-2026): True solo cuando vast.ai ya no la tiene. Que conteste bien no
    basta (puede decir que no con un 200, «success: false»), y que conteste mal no quiere decir que siga (ya no estaba: la
    destruyó a la vez otro `limpiar`, o el vigilante de Talos). Tres intentos; si sigue ahí, False, y quien la soltaba la deja
    al repaso (_al_repaso), que lo vuelve a intentar en su siguiente pasada. Hasta el 24-11-2026 se rendía y aun así la
    fábrica la daba por destruida."""
    por, leida = "", None
    for intento in range(3):
        try:
            d = _api("DELETE", f"/v0/instances/{iid}/")
            por = f"vast.ai dijo que no: {str(d.get('msg') or d.get('error') or d)[:150]}" if d.get("success") is False else ""
        except Fallo as e:
            por = str(e)
        for espera in (0, 2, 4):            # quitarla de su lista le puede costar unos segundos
            time.sleep(espera)
            leida = _ya_no_esta(iid)
            if leida:
                return True
        por = por or "vast.ai dijo que la destruía y sigue ahí"
    if leida is None:                       # (puede que ya no esté, pero no se ha podido ver)
        por = f"vast.ai no contesta al releerla ({por[:150]})"
    print(f"⚠ no pude comprobar que la máquina {iid} esté destruida: {por[:220]}. La recoge el repaso (`python manos.py repaso`)",
          file=sys.stderr, flush=True)
    return False


def _ssh(destino: list) -> list[str]:
    CASA.mkdir(parents=True, exist_ok=True)
    return ["ssh", "-i", LLAVE.as_posix(), "-p", str(destino[1]), "-o", "StrictHostKeyChecking=no",
            "-o", f"UserKnownHostsFile={CONOCIDOS.as_posix()}", "-o", "LogLevel=ERROR", "-o", "ServerAliveInterval=30",
            "-o", "ServerAliveCountMax=6", "-o", "ConnectTimeout=20", "-o", "BatchMode=yes", f"root@{destino[0]}"]


def esperar(iid: int, limite: int = ARRANQUE_S) -> list:
    t0, estado = time.time(), None
    while time.time() - t0 < limite:
        try:
            m = _arrancando(iid)
        except Fallo:
            m = {}                                             # que vast.ai no conteste una vez no es que la máquina no arranque
        estado = m.get("actual_status") or estado
        if estado in ("exited", "unknown", "offline"):
            raise Otra(f"la máquina {iid} quedó en «{estado}»: {m.get('status_msg') or ''}"[:300])
        destino = None
        if estado == "running":
            puertos = (m.get("ports") or {}).get("22/tcp") or []
            if m.get("public_ipaddr") and puertos:
                destino = [str(m["public_ipaddr"]).strip(), int(puertos[0]["HostPort"])]
            elif m.get("ssh_host") and m.get("ssh_port"):
                destino = [str(m["ssh_host"]), int(m["ssh_port"])]
        if destino:
            r = subprocess.run(_ssh(destino) + ["true"], stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
            if r.returncode == 0:
                return destino
        time.sleep(CADA_MIRA_S)
    raise Otra(f"la máquina {iid} no contestó en {limite} s (seguía en «{estado}»)")


def prueba_red(destino: list, mb: int = 8) -> float:
    datos = os.urandom(mb << 20)
    t = time.time()
    p = subprocess.Popen(_ssh(destino) + ["cat > /dev/null"], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def escribe() -> None:
        try:
            p.stdin.write(datos)        # type: ignore[union-attr]
            p.stdin.close()             # type: ignore[union-attr]
        except OSError:
            pass
    threading.Thread(target=escribe, daemon=True).start()
    try:
        rc = p.wait(timeout=mb / RED_MIN_MBS + 8)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait()
        return 0.0
    return mb / max(time.time() - t, 0.001) if rc == 0 else 0.0


def subir(destino: list, paquete: Path, mas: bool = False, minimo: float = 0.0) -> None:
    """El trabajo, a la máquina. `mas`: al lado de lo que ya se subió. `minimo`: los MB/s que tiene que recibir; si pasa LENTA_S segundos por
    debajo, se deja esa máquina (Otra). Una que al probarla recibía a 1 MB/s se quedó luego en 13 KB/s, y nadie lo miraba (29-12-2026)."""
    p = subprocess.Popen(_ssh(destino) + [("" if mas else "rm -rf /trabajo && ") + "mkdir -p /trabajo && tar -xf - -C /trabajo"], stdin=subprocess.PIPE)
    van, lenta, fin, todo = [0], [], threading.Event(), paquete.stat().st_size

    def mira() -> None:
        marcas = [(time.monotonic(), 0)]
        while not fin.wait(min(2.0, LENTA_S / 4)):
            t = time.monotonic()
            marcas.append((t, van[0]))
            while len(marcas) > 2 and t - marcas[1][0] >= LENTA_S:
                marcas.pop(0)
            # lo último que se escribe se queda un rato por el camino (un par de megas): eso no es ir lenta
            espera = LENTA_S if van[0] < todo else max(LENTA_S, 2.5 / minimo)
            if t - marcas[0][0] >= espera and (van[0] - marcas[0][1]) / 1e6 < minimo * (t - marcas[0][0]) * (van[0] < todo or 1e-9):
                lenta.append((van[0] - marcas[0][1]) / 1e3 / (t - marcas[0][0]))
                p.kill()
                return
    if minimo > 0:
        threading.Thread(target=mira, daemon=True).start()
    try:
        with paquete.open("rb") as f:
            while trozo := f.read(1 << 16):
                p.stdin.write(trozo)            # type: ignore[union-attr]
                van[0] += len(trozo)
        p.stdin.close()                          # type: ignore[union-attr]
    except OSError:
        pass
    finally:
        with contextlib.suppress(OSError):
            p.stdin.close()                      # type: ignore[union-attr]
        rc = p.wait()
        fin.set()
    if lenta:
        raise Otra(f"la subida se ha quedado en {lenta[0]:.0f} KB/s")
    if rc != 0:
        raise Fallo("no se pudo subir el trabajo a la máquina")


def bajar(destino: list, salida: Path) -> None:
    salida.mkdir(parents=True, exist_ok=True)
    p = subprocess.Popen(_ssh(destino) + ["tar -cf - -C /trabajo/salida ."], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
    with tarfile.open(fileobj=p.stdout, mode="r|") as t:
        t.extractall(salida, filter="data")
    # lo que tar manda después del final del archivo (su relleno hasta 10 KB) se lee hasta el final: si no, en Windows la
    # tubería se llena, el ssh no acaba nunca y la orden se queda colgada con la máquina alquilada (19-11-2026)
    while p.stdout.read(1 << 16):           # type: ignore[union-attr]
        pass
    if p.wait(timeout=120) != 0:
        raise Fallo("no se pudo traer /trabajo/salida")


# --- las guardadas: una máquina caliente espera GUARDAR_S al siguiente trabajo, con su vigía ---

def _vivo(pid: int) -> bool:
    if pid <= 0:            # nadie: en Linux os.kill(0, 0) pregunta por todo el grupo, y en Windows el 0 es el proceso inactivo
        return False
    if os.name == "nt":                         # en Windows os.kill(pid, 0) no pregunta: mata
        r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH", "/FO", "CSV"], capture_output=True, text=True)
        return f'"{pid}"' in r.stdout
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    try:                    # un zombi (acabó y su padre aún no lo ha recogido) no es un proceso vivo
        with open(f"/proc/{pid}/stat") as f:
            return f.read().split(") ", 1)[1][:1] != "Z"
    except (OSError, IndexError):
        return True


def _uso(iid: int, trabajo: str | None, desde: float | None = None, pid: int | None = None) -> None:
    """Apunta que este proceso tiene cogida la máquina (o, con trabajo None, que la suelta). Dentro de un _Cerrojo."""
    resto = [x for x in _lee(EN_USO, []) if x["iid"] != iid]
    _escribe(EN_USO, resto + ([{"iid": iid, "pid": pid or os.getpid(), "trabajo": trabajo, "desde": desde or time.time()}]
                              if trabajo else []))


def _toma(trabajo: str = "?") -> dict | None:
    """La última guardada que sigue en su tiempo, que pasa de guardadas.json a en-uso.json (de este proceso) de una vez. Desde
    ese momento es de quien la toma: o se la da al trabajo, que al acabar la guarda o la destruye, o la destruye él (_suelta);
    su vigía ya no la mira."""
    with _Cerrojo():
        lista = _lee(GUARDADAS, [])
        vivas = [g for g in lista if time.time() - g["libre"] < GUARDAR_S]
        if not vivas:
            return None
        g = vivas[-1]
        _escribe(GUARDADAS, [x for x in lista if x["iid"] != g["iid"]])
        _uso(g["iid"], trabajo)                 # en el mismo cerrojo: entre soltarla de las guardadas y cogerla no hay hueco
        return g


def _guarda(g: dict) -> None:
    """La deja guardada GUARDAR_S con su vigía: un proceso suelto que la destruye si en ese tiempo nadie la tomó. El vigía se
    lanza antes de apuntarla: si no se puede lanzar, no queda en guardadas.json una máquina sin vigía (quien guardaba la
    destruye)."""
    g["libre"] = time.time()
    args = [sys.executable, str(Path(__file__).resolve()), "vigia", str(g["iid"]), repr(g["libre"])]
    opciones: dict = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "close_fds": True}
    if os.name == "nt":
        opciones["creationflags"] = 0x00000008 | 0x00000200 | 0x08000000      # DETACHED_PROCESS | NEW_PROCESS_GROUP | NO_WINDOW
    else:
        opciones["start_new_session"] = True
    subprocess.Popen(args, **opciones)
    with _Cerrojo():
        _escribe(GUARDADAS, [x for x in _lee(GUARDADAS, []) if x["iid"] != g["iid"]] + [g])


def _sin_dueno() -> dict:
    """sin-dueno.json, sin lo que no tenga forma de lo suyo (un fichero roto no para el repaso)."""
    d = _lee(SIN_DUENO, {})
    return {str(k): v for k, v in d.items() if str(k).isdigit() and isinstance(v, dict)} if isinstance(d, dict) else {}


def _al_repaso(iid: int) -> None:
    """(Dentro de un _Cerrojo.) Una que se quiso destruir y vast.ai no lo confirmó: el siguiente repaso la destruye sin esperar
    la gracia, y lo que cueste desde ahora va al libro con ella."""
    d = _sin_dueno()
    d[str(iid)] = {"visto": time.time(), "ya": True}
    _escribe(SIN_DUENO, d)


def _porque(e: BaseException) -> str:
    if isinstance(e, (SystemExit, KeyboardInterrupt)):
        return "pararon el proceso"
    return str(e)[:200] or type(e).__name__


def _suelta(g: dict, motivo: str) -> None:
    """Una guardada que un trabajo tomó (_toma: está en en-uso.json a su nombre) y no va a usar: se destruye en el momento, y
    lo que esperó va al libro a nombre de su último trabajo («guardada, <motivo>»)."""
    iid = int(g["iid"])
    destruida = destruir(iid)
    with _Cerrojo():
        _uso(iid, None)
        if not destruida:
            _al_repaso(iid)
    s = round(time.time() - float(g["libre"]))
    _apunta({"fecha": _ahora(), "trabajo": g.get("trabajo"), "maquina": g.get("maquina"), "instancia": iid,
             "estado": f"guardada, {motivo}" + ("" if destruida else " (⚠ sin destruir: la recoge el repaso)"), "segundos": s,
             "coste": round(float(g.get("dph") or 0) * s / 3600, 4)})
    _di(f"máquina {iid} {'destruida' if destruida else '⚠ SIN DESTRUIR (la recoge el repaso)'}: {s} s guardada, {motivo}")


def vigia(iid: int, libre: float) -> None:
    time.sleep(GUARDAR_S + 3)
    with _Cerrojo():
        lista = _lee(GUARDADAS, [])
        g = next((x for x in lista if x["iid"] == iid and abs(x["libre"] - libre) < 0.01), None)
        if g is None:
            return                              # alguien la tomó (y es suya: la usa o la destruye), o la guardó otra vez con otro vigía
        _escribe(GUARDADAS, [x for x in lista if x["iid"] != iid])
    destruida = destruir(iid)
    if not destruida:
        with _Cerrojo():
            _al_repaso(iid)
    s = round(time.time() - libre)
    _apunta({"fecha": _ahora(), "trabajo": g.get("trabajo"), "maquina": g.get("maquina"), "instancia": iid,
             "estado": "guardada, sin otro trabajo" + ("" if destruida else " (⚠ sin destruir: la recoge el repaso)"),
             "segundos": s, "coste": round(float(g["dph"]) * s / 3600, 4)})


def _conocidas() -> set[int]:
    """(Dentro de un _Cerrojo.) Las máquinas que tienen dueño ahora mismo: cogidas por un proceso vivo, guardadas, o de una
    guardia viva."""
    ahora = time.time()
    s = {int(x["iid"]) for x in _lee(EN_USO, [])
         if ahora - float(x.get("desde") or 0) < GUARDIA_MAX_S + 600 and _vivo(int(x.get("pid") or 0))}
    s |= {int(g["iid"]) for g in _lee(GUARDADAS, [])}
    for gf in (GUARDIAS.glob("*.json") if GUARDIAS.is_dir() else []):
        g = _lee(gf, {})
        if isinstance(g, dict) and g.get("iid") and _vivo(int(g.get("pid") or 0)):
            s.add(int(g["iid"]))
    return s


def _ficha(m: dict | None) -> dict | None:
    return {k: m.get(k) for k in ("machine_id", "host_id", "gpu_name", "cpu_name", "geolocation", "dph_total")} if m else None


def _dph(iid: int, m: dict | None) -> float:
    """Lo que cuesta a la hora: lo que dice vast.ai, o lo que apuntó el libro al alquilarla."""
    try:
        if m and m.get("dph_total") is not None:
            return float(m["dph_total"])
    except (TypeError, ValueError):
        pass
    for f in reversed(libro(7)):
        if f.get("instancia") == iid and (f.get("maquina") or {}).get("dph_total") is not None:
            return float(f["maquina"]["dph_total"])
    return 0.0


def _trabajo_de(etiqueta: str) -> str:
    for p in (DE_AQUI + "-", ETIQUETA + "-"):
        if etiqueta.startswith(p):
            return etiqueta[len(p):]
    return etiqueta


def _barrer(modo: str) -> int:
    """Destruye lo que sobra de esta instalación. `modo`:
      · «repaso» (el panel, cada 5 minutos, haya vídeos en marcha o no): solo lo que se ha quedado sin dueño. La guardada que
        pasó su tiempo (su vigía murió: un reinicio, un kill), la cogida por un proceso que ya no vive, la guardia cuyo vigía
        murió, y lo que vast.ai tiene con la etiqueta de esta instalación sin que ningún fichero la conozca durante GRACIA_S.
      · «limpiar» (al acabar una sesión, al parar un vídeo, o a mano): además, todas las guardadas, y lo que no conoce nadie
        sin esperar la gracia, menos lo de menos de ALQUILER_S (puede ser el alquiler en curso de otro vídeo).
      · «todas» (`limpiar --todas`): todo lo de esta instalación, también lo que usan un trabajo o una guardia vivos.
    Lo de otra instalación, la fábrica de ARGOS y el oído de Baldur, nunca (_mia). Cada destrucción se comprueba releyendo la
    máquina, y la que no se confirma queda apuntada para el repaso siguiente. Lo que costó cada una va al libro. Devuelve
    cuántas destruyó."""
    ahora = time.time()
    vivas: dict[int, dict] | None
    try:                    # la lista antes que los ficheros: lo que se alquile después de leerla no está en ella
        vivas = {int(m["id"]): m for m in _instancias() if m.get("id") is not None and _mia(m.get("label"))}
    except Fallo as e:      # sin ella, al menos lo que dicen los ficheros, que llevan el número de cada máquina
        vivas = None
        _di(f"⚠ no veo las máquinas de la cuenta de vast.ai: {e}"[:300])
    fuera: dict[int, dict] = {}       # las que tenían dueño y ya no: {número: su fila para el libro}
    nadie: list[int] = []             # las que no conoce nadie y ya toca destruir
    se_quedan: dict[int, str] = {}
    with _Cerrojo():
        guardadas = _lee(GUARDADAS, [])
        caducadas = [g for g in guardadas if modo != "repaso" or ahora - float(g.get("libre") or 0) > GUARDAR_S + CADUCA_S]
        _escribe(GUARDADAS, [g for g in guardadas if g not in caducadas])
        cogidas, muertas = [], []
        for x in _lee(EN_USO, []):
            vivo = modo != "todas" and ahora - float(x.get("desde") or 0) < GUARDIA_MAX_S + 600 and _vivo(int(x.get("pid") or 0))
            (cogidas if vivo else muertas).append(x)
        _escribe(EN_USO, cogidas)
        de_guardia: dict[int, str] = {}
        sin_vigia: list[tuple[str, dict, bool]] = []
        for gf in (sorted(GUARDIAS.glob("*.json")) if GUARDIAS.is_dir() else []):
            g = _lee(gf, {})
            if not isinstance(g, dict):
                continue
            con_vigia = _vivo(int(g.get("pid") or 0))
            # (las que se quedaron en «no» no tienen máquina ni proceso: guardia_pide las mira para no pedir otra enseguida)
            if modo == "todas" or (g.get("estado") in ("arrancando", "lista") and not con_vigia):
                gf.unlink(missing_ok=True)
                if g.get("iid"):
                    sin_vigia.append((gf.stem, g, con_vigia))
            elif g.get("iid"):
                de_guardia[int(g["iid"])] = gf.stem
        conocidas = ({int(x["iid"]) for x in cogidas} | {int(g["iid"]) for g in guardadas if g not in caducadas}
                     | set(de_guardia))
        se_quedan = {**{int(x["iid"]): str(x.get("trabajo")) for x in cogidas}, **{k: f"la guardia de {v}" for k, v in de_guardia.items()}}
        for g in caducadas:
            s = round(ahora - float(g.get("libre") or ahora))
            fuera[int(g["iid"])] = {"trabajo": g.get("trabajo"), "maquina": g.get("maquina"), "segundos": s,
                                    "coste": round(float(g.get("dph") or 0) * s / 3600, 4),
                                    "estado": "guardada, " + ("su vigía no la destruyó" if modo == "repaso" else "destruida al limpiar")}
        for video, g, con_vigia in sin_vigia:
            iid = int(g["iid"])
            if iid not in conocidas and iid not in fuera:
                s = round(ahora - float(g.get("desde") or ahora))
                fuera[iid] = {"trabajo": f"fotos-{video}", "maquina": g.get("maquina"), "segundos": s,
                              "coste": round(float(g.get("dph") or 0) * s / 3600, 4),
                              "estado": "guardia, destruida con --todas" if con_vigia else "guardia (su vigía había muerto)"}
        for x in muertas:
            iid = int(x["iid"])
            if iid not in conocidas and iid not in fuera:       # (el coste, fuera del cerrojo: hay que mirar su precio)
                fuera[iid] = {"trabajo": x.get("trabajo"), "desde": float(x.get("desde") or ahora),
                              "estado": "en uso, destruida con --todas" if modo == "todas" else "cogida por un proceso que ya no vive"}
        sd = _sin_dueno()
        if vivas is not None:
            for k in list(sd):                                  # fuera lo que ya no está o ya tiene dueño
                if int(k) not in vivas or int(k) in conocidas or int(k) in fuera:
                    del sd[k]
            for iid, m in vivas.items():
                if iid in conocidas or iid in fuera:
                    continue
                e = sd.setdefault(str(iid), {"visto": ahora})
                try:
                    edad = ahora - float(m["start_date"])
                except (KeyError, TypeError, ValueError):
                    edad = float("inf")
                sin_dueno_s = ahora - float(e.get("visto") or ahora)
                if (modo == "todas" or e.get("ya") or (modo == "repaso" and sin_dueno_s >= GRACIA_S)
                        or (modo == "limpiar" and max(edad, sin_dueno_s) >= ALQUILER_S)):
                    nadie.append(iid)
        else:                                                   # sin la lista, al menos las que ya se sabe que hay que destruir
            nadie = [int(k) for k, e in sd.items() if e.get("ya") and int(k) not in conocidas and int(k) not in fuera]
        _escribe(SIN_DUENO, sd)
    if modo == "limpiar":
        for iid, quien in se_quedan.items():
            if vivas is None or iid in vivas:
                _di(f"la máquina {iid} la tiene cogida {quien}: se queda")
    n = 0
    for iid, f in fuera.items():
        m = (vivas or {}).get(iid)
        if vivas is not None and m is None and _ya_no_esta(iid):
            _di(f"la máquina {iid} ({f['estado']}) ya no estaba en vast.ai")
            continue
        if "desde" in f:
            s = round(time.time() - f.pop("desde"))
            f.update(segundos=s, coste=round(_dph(iid, m) * s / 3600, 4), maquina=_ficha(m))
        destruida = destruir(iid)
        if not destruida:
            with _Cerrojo():
                _al_repaso(iid)
        _apunta({"fecha": _ahora(), "instancia": iid, **f,
                 "estado": f["estado"] + ("" if destruida else " (⚠ sin destruir: la recoge el repaso)")})
        n += destruida
        _di(f"{'destruida' if destruida else '⚠ SIN DESTRUIR'} la máquina {iid}: {f['estado']} ({f['segundos']} s, unos "
            f"{f['coste']:.3f} $)")
    for iid in nadie:
        m = (vivas or {}).get(iid) or {}
        with _Cerrojo():    # otra vez, justo antes de destruirla: que no la haya apuntado nadie mientras tanto
            if iid in _conocidas():
                sd = _sin_dueno()
                sd.pop(str(iid), None)
                _escribe(SIN_DUENO, sd)
                continue
            visto = float((_sin_dueno().get(str(iid)) or {}).get("visto") or ahora)
        destruida = destruir(iid)
        with _Cerrojo():
            sd = _sin_dueno()
            if destruida:
                sd.pop(str(iid), None)
            else:
                sd[str(iid)] = {"visto": visto, "ya": True}     # sigue sin dueño: el repaso siguiente lo intenta otra vez
            _escribe(SIN_DUENO, sd)
        if not destruida:
            continue
        n += 1
        s = round(time.time() - visto)
        coste = round(_dph(iid, m) * s / 3600, 4)
        etiqueta = str(m.get("label") or "")
        _apunta({"fecha": _ahora(), "trabajo": _trabajo_de(etiqueta) or None, "maquina": _ficha(m), "instancia": iid,
                 "estado": "sin dueño, destruida " + ("en el repaso" if modo == "repaso" else "al limpiar"), "segundos": s,
                 "coste": coste})
        _di(f"⚠ destruida la máquina {iid} ({etiqueta or 'sin etiqueta'}, {m.get('actual_status') or '?'}), que seguía viva sin "
            f"dueño ({s} s desde que se vio así, unos {coste:.3f} $)")
    return n


def limpiar(todas: bool = False) -> int:
    """Las máquinas de esta instalación, fuera: las guardadas y cualquiera que lleve su etiqueta en la cuenta, menos las que
    un trabajo o una guardia vivos tienen ahora mismo (`todas`: también esas). Lo llaman la fábrica al acabar cada sesión y
    el panel al parar un vídeo."""
    return _barrer("todas" if todas else "limpiar")


def repaso() -> int:
    """La red de cada 5 minutos (la corre el panel): destruye solo lo que se ha quedado sin dueño (_barrer, «repaso»)."""
    return _barrer("repaso")


# --- el trabajo ---

REAL_SOBRE_LIBRO = float(os.environ.get("MANOS_REAL_SOBRE_LIBRO", "1.6"))   # factura / libro, medido el 19-11-2026
MARGEN_CUADRILLA = 1.2         # lo mismo en las de la cuadrilla: su precio ya lleva el disco, y falta la red (29-12-2026: la factura fue 1,10 y 1,18 veces el libro)
CONCEPTOS = {"GPU": "tarjeta", "storage": "disco", "download": "bajada", "upload": "subida"}


def _video_de(trabajo: str | None) -> str:
    return re.sub(r"^(previa|render|fotos)-", "", trabajo or "?")


def facturado(dias: int = 7) -> dict:
    """Lo que vast.ai ha cobrado de verdad por las máquinas del libro en los últimos `dias` días (UTC): por día y vídeo, por
    concepto, y lo que el libro apuntaba para esas mismas máquinas."""
    filas = []
    if LIBRO.exists():
        for linea in LIBRO.read_text(encoding="utf-8").splitlines():
            try:
                filas.append(json.loads(linea))
            except ValueError:
                pass
    por_maquina: dict[int, list[dict]] = {}
    for f in filas:
        if f.get("instancia"):
            por_maquina.setdefault(int(f["instancia"]), []).append(f)
    hoy = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    desde = (hoy - timedelta(days=dias - 1)).timestamp()
    d = _api("GET", "/v0/users/me/invoices/?owner=me&inc_charges=true", timeout=90)
    res = {"dias": {}, "conceptos": {}, "libro": {}, "facturadas": set(), "sin_factura": []}
    for c in d.get("invoices") or []:
        iid = c.get("instance_id")
        if c.get("type") != "charge" or iid not in por_maquina or float(c.get("timestamp") or 0) < desde:
            continue
        importe = float(c.get("amount") or 0)
        dia = datetime.fromtimestamp(float(c["timestamp"]), timezone.utc).strftime("%Y-%m-%d")
        palabras = str(c.get("description", "")).split()          # «Instance 61517187 GPU  charge: hours * $/hr»
        concepto = CONCEPTOS.get(palabras[2] if len(palabras) > 2 else "", "otro")
        res["conceptos"][concepto] = res["conceptos"].get(concepto, 0) + importe
        res["facturadas"].add(iid)
        suyas = por_maquina[iid]
        total_s = sum(float(f.get("segundos") or 0) for f in suyas)
        for f in suyas:
            parte = float(f.get("segundos") or 0) / total_s if total_s else 1 / len(suyas)
            v = _video_de(f.get("trabajo"))
            res["dias"].setdefault(dia, {})[v] = res["dias"].get(dia, {}).get(v, 0) + importe * parte
    for iid, suyas in por_maquina.items():
        if iid in res["facturadas"]:
            for f in suyas:
                v = _video_de(f.get("trabajo"))
                res["libro"][v] = res["libro"].get(v, 0) + float(f.get("coste") or 0)
        elif str(suyas[0].get("fecha", "")) >= datetime.fromtimestamp(desde, timezone.utc).strftime("%Y-%m-%d"):
            res["sin_factura"].append(iid)
    return res


def _de_factura(f: dict) -> float:
    """Lo que habrá costado de verdad lo que apunta una fila del libro."""
    return float(f.get("coste") or 0) * float(f.get("margen") or REAL_SOBRE_LIBRO)


def _reservado_hoy() -> float:
    """Lo gastado hoy, en dólares de factura: el libro solo cuenta la tarjeta, y vast.ai cobra más."""
    hoy = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return sum(_de_factura(f) for f in libro(1) if str(f.get("fecha", ""))[:10] == hoy)


# --- el tope de cada vídeo ---
# Además del tope del día (de toda la instalación), cada vídeo puede llevar el suyo: `tope_vast` en su encargo.json, en
# dólares (lo pone el panel desde el perfil del canal; 0 o sin él: sin tope propio). Cuenta todo lo de ese vídeo en el
# libro, de cualquier día (fotos, previa, render, la máquina de guardia), con el mismo factor de la factura que el del día.
# Si no deja alquilar, deja `videos/<vídeo>/tope-vast.json` (lo enseña el panel, que deja subirlo) y el trabajo falla con
# un mensaje que dice qué hacer: la skill manda parar ahí, no buscar otra forma de alquilar.
TOPE_VIDEO = "tope-vast.json"


def _carpeta_video(video: str) -> Path:
    return AQUI.parent / "videos" / video


def tope_video(video: str) -> float:
    try:
        e = json.loads((_carpeta_video(video) / "encargo.json").read_text(encoding="utf-8"))
        return max(0.0, float(e.get("tope_vast") or 0))
    except (OSError, ValueError, TypeError):
        return 0.0


def gastado_video(video: str) -> float:
    """Lo que lleva gastado un vídeo en máquinas, en dólares de factura."""
    return sum(_de_factura(f) for f in libro(3650) if _video_de(f.get("trabajo")) == video)


def _cabe_en_su_tope(trabajo: str, peor: float) -> str:
    """'' si el vídeo de ese trabajo puede gastar `peor` dólares más; si no, por qué (y lo deja apuntado en su carpeta)."""
    video = _video_de(trabajo)
    tope = tope_video(video)
    if not tope:
        return ""
    gastado = gastado_video(video)
    if gastado + peor <= tope:
        (_carpeta_video(video) / TOPE_VIDEO).unlink(missing_ok=True)
        return ""
    motivo = (f"el tope de gasto de este vídeo ({tope:.2f} $) no deja: lleva unos {gastado:.2f} $ y esta máquina podría costar "
              f"{peor:.2f} $. PARA AQUÍ: deja ESTADO.md al día y termina; quien lo encargó lo sube en el panel y el vídeo sigue")
    try:
        if _carpeta_video(video).is_dir():
            _escribe(_carpeta_video(video) / TOPE_VIDEO, {"tope": tope, "gastado": round(gastado, 3), "pide": round(peor, 3),
                                                           "trabajo": trabajo, "fecha": _ahora()})
    except OSError:
        pass
    return motivo


@contextlib.contextmanager
def _a_la_vez(destino: list, mientras):
    """Corre `mientras(destino)` cada CADA_TRAE_S en lo que dura el bloque, y una última vez al acabar (también si lo que acabó fue el
    tiempo: lo pintado hasta ahí ya está pagado). Que falle una vez no para el trabajo: se repite a la siguiente."""
    if not mientras:
        yield
        return
    para = threading.Event()

    def una() -> None:
        try:
            mientras(destino)
        except (Fallo, OSError, ValueError, subprocess.SubprocessError, tarfile.TarError) as e:
            _di(f"no se pudo traer lo pintado (se vuelve a intentar): {str(e)[:160]}")

    def bucle() -> None:
        una()                            # la primera, ya: le lleva lo que tiene que pintar
        while not para.wait(CADA_TRAE_S):
            una()

    hilo = threading.Thread(target=bucle, daemon=True)
    hilo.start()
    try:
        yield
    except subprocess.TimeoutExpired:
        para.set()
        hilo.join(timeout=300)
        una()
        raise
    finally:
        para.set()                       # (si lo paran, no se trae nada más: lo primero es soltar la máquina)
    hilo.join(timeout=300)
    una()


def permiso_video(video: str) -> float:
    """Hasta cuánto deja quien lo encargó que gaste un vídeo en máquinas para pintarlo con Blender (`permiso_vast`, lo pone el panel)."""
    try:
        e = json.loads((_carpeta_video(video) / "encargo.json").read_text(encoding="utf-8"))
        return max(0.0, float(e.get("permiso_vast") or 0)) if e.get("pintar") == "maquinas" else 0.0
    except (OSError, ValueError, TypeError, AttributeError):
        return 0.0


def _sin_permiso(trabajo: str, peor: float) -> str:
    """'' si ese vídeo tiene permiso para gastar `peor` dólares más en pintar; si no, por qué no."""
    video = _video_de(trabajo)
    permiso, gastado = permiso_video(video), gastado_video(video)
    if permiso and gastado + peor <= permiso + 0.005:
        return ""
    return (f"no hay permiso para alquilar: hay {permiso:.2f} $, lleva unos {gastado:.2f} $ y esto podría costar {peor:.2f} $. Lo da quien "
            "encargó el vídeo, en su ficha del panel")


def _prepara_y_corre(destino: list, paquete: Path, orden: str, salida: Path, max_s: int, oferta: dict, fila: dict, mientras=None, previo=None, a_la_vez=1) -> int:
    """Sube el paquete, corre la orden y trae la salida. `previo` (paquete, orden): lo que la máquina puede ir haciendo mientras sube lo grande.
    `a_la_vez`: entre cuántas se reparte la conexión de aquí."""
    minimo = min(0.25, float(fila.get("red_mb_s") or 0) / 8 / a_la_vez)      # la octava parte de lo que daba al probarla: menos, es que se ha quedado sin red
    maq = (f"export MAQ_HILOS={int(float(oferta.get('cpu_cores_effective') or 0))} "
           f"MAQ_RAM_GB={int(float(oferta.get('cpu_ram') or 0) // 1024)} && ")
    t = time.time()
    if previo:
        subir(destino, previo[0], minimo=minimo)
        aparte = subprocess.Popen(_ssh(destino) + [f"cd /trabajo && {maq}{previo[1]}"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            subir(destino, paquete, mas=True, minimo=minimo)
        except BaseException:
            aparte.kill()
            raise
        threading.Thread(target=aparte.wait, daemon=True).start()      # (la orden de después le espera allí)
    else:
        subir(destino, paquete, minimo=minimo)
    fila["subir_s"], fila["sube_mb"] = round(time.time() - t), round(paquete.stat().st_size / 1e6)
    t = time.time()
    salida.mkdir(parents=True, exist_ok=True)
    with (salida / "manos.log").open("ab") as f, _a_la_vez(destino, mientras):
        rc = subprocess.run(_ssh(destino) + [f"cd /trabajo && {maq}{orden}"], stdin=subprocess.DEVNULL, stdout=f,
                            stderr=subprocess.STDOUT, timeout=max_s).returncode
    fila["rc"], fila["orden_s"] = rc, round(time.time() - t)
    t = time.time()
    try:
        bajar(destino, salida)
    except (Fallo, OSError, tarfile.TarError) as e:
        fila["traer"] = f"no se pudo traer: {e}"[:300]
        if rc == 0:
            raise Fallo(f"el trabajo salió, pero no se pudo traer: {e}") from e
    fila["bajar_s"] = round(time.time() - t)
    return rc


def _candidatas(g: dict | None, nombre: str, tanda: dict | None = None):
    """Dónde probar el trabajo, por orden: la guardada que ya tomó (o, sin ella, la de guardia de su vídeo: ya alquilada,
    preparada y caliente) y después las ofertas, que se piden solo si llega hasta ellas: con la búsqueda de vast.ai sin
    contestar, el trabajo sale igual en la guardada. Las de una tanda (la cuadrilla) buscan a la vez: cada una mira sus
    ofertas, salteadas, para no ir todas a por la misma. Las trae ya elegidas de cuadrilla.py; si se le acaban, busca más."""
    if tanda:
        n, vistas = int(tanda["a_la_vez"]), set()
        for o in tanda.get("ofertas") or []:
            vistas.add(o.get("machine_id"))
            yield o, None
        for o in ofertas(6 * n, PERFIL_BLENDER, tanda["valora"])[int(tanda["cual"])::n]:
            if o.get("machine_id") not in vistas:
                yield o, None
        return
    if g:
        yield g["oferta"], g
    else:
        gd = guardia_lista(_video_de(nombre))
        if gd:
            yield gd["oferta"], {**gd, "guardia": True, "libre": time.time()}
    for o in ofertas(6):
        yield o, None


def correr(paquete: Path, orden: str, salida: Path, nombre: str, max_min: float = 30, mientras=None, tanda: dict | None = None) -> dict:
    """El trabajo, en una máquina guardada si la hay y contesta; si no, en la de guardia de su vídeo, y si no, en la primera
    oferta que arranque (hasta cinco). Devuelve la fila del libro. La máquina que acaba bien (o cuyo fallo es del vídeo: rc 4)
    se guarda; la demás, se destruye.

    La guardada que toma, o la recibe el try de abajo, cuyo finally la guarda o la destruye, o se destruye aquí mismo, pase lo
    que pase antes (24-11-2026, como _con_guardada en la fábrica de ARGOS): hasta ese día el tope del día y la búsqueda de
    ofertas podían fallar con la máquina ya fuera de guardadas.json, y su vigía, al no encontrarla, la daba por tomada. Así
    perdió siete la fábrica de ARGOS el 23-11-2026 (30 horas, 80 $).

    `mientras(destino)` se corre cada poco en lo que dura el trabajo. `tanda` ({"a_la_vez", "cual", "valora"}) es una de las de la
    cuadrilla: ni toma una guardada (son para HyperFrames, con otra tarjeta) ni se guarda al acabar, y los topes cuentan lo peor de
    todas las que van a la vez, porque las demás aún no han apuntado nada."""
    max_s = int(max_min * 60)
    a_la_vez = int(tanda["a_la_vez"]) if tanda else 1
    g = None if tanda else _toma(nombre)
    recibida = False
    try:
        probadas, cara = 0, ""
        for oferta, guardada in _candidatas(g, nombre, tanda):
            if probadas >= 5:
                break
            dph = float(oferta["dph_total"])
            gastado = _reservado_hoy()
            peor = dph * max_min / 60 * (MARGEN_CUADRILLA if tanda else REAL_SOBRE_LIBRO) * a_la_vez
            if tanda and (motivo := _sin_permiso(nombre, peor)):
                cara = motivo                                      # esta se sale del permiso: la siguiente puede ser más barata
                continue
            probadas += 1
            if gastado + peor > TOPE_DIA:
                raise Fallo(f"el tope del día ({TOPE_DIA:.2f} $) no deja: hoy van unos {gastado:.2f} $ y esta podría costar "
                            f"{peor:.2f} $ (MANOS_TOPE_DIA lo sube)")
            if (motivo := _cabe_en_su_tope(nombre, peor)):   # también con una guardada: mientras trabaja, cuesta
                raise Fallo(motivo)
            maquina = {k: oferta.get(k) for k in ("id", "machine_id", "host_id", "gpu_name", "gpu_ram", "cpu_name", "cpu_ghz", "cpu_cores_effective",
                                                  "cpu_ram", "geolocation", "dph_total")}
            if tanda:
                tanda["maquina"] = maquina                         # para que quien la lanzó sepa cuál fue, también si la para a mitad
            fila = {"fecha": _ahora(), "trabajo": nombre, "maquina": maquina, "estado": "?"}
            t0 = time.time()
            iid, destino, guardar = 0, [], False
            if g is not None and guardada is g:
                recibida = True                                    # desde aquí, la guarda o la destruye el finally
            try:
                if guardada:
                    iid, destino, t0 = guardada["iid"], guardada["destino"], guardada["libre"]
                    fila["guardada_s"] = round(time.time() - t0)
                    _di(f"la máquina {iid} de antes ({maquina['gpu_name']}, {fila['guardada_s']} s guardada)")
                    r = subprocess.run(_ssh(destino) + ["pkill -9 -f '[c]hrome' ; pkill -9 -f '[h]yperframes' ; true"],
                                       stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
                    if r.returncode != 0:
                        raise Otra(f"la máquina {iid} de antes ya no contesta")
                    if guardada.get("guardia"):                # mientras dura el trabajo la tarjeta es suya: las fotos no entran
                        with _Cerrojo():
                            _uso(iid, nombre, desde=guardada.get("desde"))
                else:
                    _di(f"alquilo {maquina['gpu_name']} · {maquina['cpu_name']} · {int(float(maquina['cpu_cores_effective'] or 0))} hilos · "
                        f"{maquina['geolocation']} · {dph:.3f} $/h")
                    with _sin_cortes():
                        iid = crear(oferta, f"{DE_AQUI}-{nombre}"[:60], PERFIL_BLENDER["disco"] if tanda else None)
                        with _Cerrojo():
                            _uso(iid, nombre)
                    # al libro ya: si este proceso muere (la sesión se corta), la factura de esta máquina sigue sabiendo de quién es
                    _apunta({"fecha": _ahora(), "trabajo": nombre, "maquina": maquina, "instancia": iid, "estado": "alquilada", "coste": 0})
                    fila["instancia"] = iid
                    try:
                        destino = esperar(iid, max(ARRANQUE_S, ARRANQUE_CUADRILLA_S) if tanda else ARRANQUE_S)
                    except Otra:
                        _apunta_mala(oferta, 24)
                        raise
                    fila["arranque_s"] = round(time.time() - t0)
                    fila["red_mb_s"] = round(prueba_red(destino), 1)
                    _di(f"la máquina {iid} contesta en {fila['arranque_s']} s y recibe a {fila['red_mb_s']} MB/s")
                    if fila["red_mb_s"] < RED_MIN_MBS:
                        _apunta_mala(oferta, 24)
                        raise Otra(f"recibe a {fila['red_mb_s']} MB/s: demasiado lenta")
                    r = subprocess.run(_ssh(destino) + ["ls /usr/lib/x86_64-linux-gnu/libEGL_nvidia.so.* >/dev/null 2>&1"],
                                       stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
                    if r.returncode != 0:
                        _apunta_mala(oferta, 24 * 30, anfitrion=False)
                        raise Otra("da la tarjeta sin la parte de gráficos del driver (libEGL_nvidia)")
                fila["instancia"] = iid
                try:
                    rc = _prepara_y_corre(destino, paquete, orden, salida, max_s, oferta, fila,
                                          **{k: x for k, x in (("mientras", mientras), *((k, (tanda or {}).get(k)) for k in ("previo", "a_la_vez"))) if x})
                except Otra:                                       # se ha quedado sin red a mitad de la subida
                    _apunta_mala(oferta, 24)
                    raise
                if tanda and rc in (3, 6):                         # la receta no pudo con Blender, o no ve la tarjeta: es de la máquina
                    _apunta_mala(oferta, 24 * 7, anfitrion=False)
                    raise Otra("no sirve para Blender (no arranca, o no ve la tarjeta)")
                _di(f"subir {fila['subir_s']} s · la orden {fila['orden_s']} s · bajar {fila.get('bajar_s', '?')} s · rc {rc}")
                fila["estado"] = "hecho" if rc == 0 else "falló"
                guardar = rc in (0, 4) and GUARDAR_S > 0 and not tanda
                return fila
            except Otra as e:
                fila["estado"] = f"no arrancó: {e}"
                _di(f"{e}: pruebo otra")
                continue
            except subprocess.TimeoutExpired:
                fila["estado"] = f"cortado a los {max_min} min"
                return fila
            finally:
                if iid and guardada and guardada.get("guardia"):
                    # la máquina es de la guardia del vídeo: ni se guarda ni se destruye aquí, y su tiempo lo apunta la guardia
                    _guardia_devuelve(_video_de(nombre), guardada, sirve=fila["estado"] in ("hecho", "falló"))
                    fila["segundos"], fila["coste"], fila["en_guardia"] = round(time.time() - t0), 0.0, True
                    _apunta(fila)
                    _di(f"máquina {iid} (la de guardia): {fila['segundos']} s ({fila['estado']})")
                elif iid:
                    if guardar:
                        try:
                            _guarda({"iid": iid, "destino": destino, "oferta": oferta, "maquina": maquina, "dph": dph, "trabajo": nombre})
                        except Exception as e:    # (sin cerrojo, o sin poder lanzar su vigía): nada se queda guardado sin vigilar
                            _di(f"no pude dejar guardada la máquina {iid} ({type(e).__name__}: {e}): la destruyo")
                            guardar = False
                    destruida = False if guardar else destruir(iid)
                    with _Cerrojo():
                        _uso(iid, None)
                        if not guardar and not destruida:
                            _al_repaso(iid)
                    fila["segundos"] = round(time.time() - t0)
                    fila["coste"] = round(dph * fila["segundos"] / 3600, 4)
                    if tanda:
                        fila["margen"] = MARGEN_CUADRILLA
                    _apunta(fila)
                    hecho = (f"guardada {GUARDAR_S // 60} min" if guardar else "destruida" if destruida
                             else "⚠ SIN DESTRUIR (la recoge el repaso)")
                    _di(f"máquina {iid} {hecho}: {fila['segundos']} s, unos {fila['coste']:.3f} $ ({fila['estado']})")
        if not probadas:
            raise Fallo(cara or "ahora no hay ninguna máquina de vast.ai que sirva")
        raise Fallo(f"ninguna de las {probadas} máquinas que se probaron arrancó")
    except BaseException as e:
        if g is not None and not recibida:     # la guardada que tomó y no llegó al trabajo: fuera ya, no a esperar a nadie
            _suelta(g, f"sin usar: {_porque(e)[:160]}")
        raise


# --- la guardia: una máquina por vídeo, que pinta sus fotos y hace sus renders ---

def _guardia_f(video: str) -> Path:
    return GUARDIAS / (re.sub(r"[^A-Za-z0-9_.-]", "_", video)[:120] + ".json")


def _hf_de(video: str) -> str:
    f = AQUI.parent / "videos" / video / "escena" / "version-hyperframes.txt"
    try:
        v = f.read_text(encoding="utf-8").strip()
    except OSError:
        v = ""
    return "hyperframes@" + (v if re.fullmatch(r"[0-9A-Za-z.\-]+", v) else "0.8.61")


def guardia_lista(video: str) -> dict | None:
    """La máquina de guardia de ese vídeo, si está lista y su vigía sigue vivo."""
    g = _lee(_guardia_f(video), None)
    if isinstance(g, dict) and g.get("estado") == "lista" and not g.get("fin") and _vivo(int(g.get("pid") or 0)):
        return g
    return None


def guardia_pide(video: str) -> bool:
    """Pide la guardia de un vídeo sin esperar: si no la hay ni está arrancando, lanza el proceso suelto que la alquila.
    Devuelve si quedó pedida (no se pide otra vez hasta pasados 4 min de un intento que no encontró máquina)."""
    g = _lee(_guardia_f(video), None)
    if isinstance(g, dict):
        if g.get("estado") in ("arrancando", "lista") and _vivo(int(g.get("pid") or 0)):
            return True
        if g.get("estado") == "no" and time.time() - float(g.get("ts") or 0) < 240:
            return False
    args = [sys.executable, str(Path(__file__).resolve()), "guardia", video]
    opciones: dict = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "close_fds": True}
    if os.name == "nt":
        opciones["creationflags"] = 0x00000008 | 0x00000200 | 0x08000000      # DETACHED_PROCESS | NEW_PROCESS_GROUP | NO_WINDOW
    else:
        opciones["start_new_session"] = True
    subprocess.Popen(args, **opciones)
    return True


def guardia_fin(video: str) -> None:
    """Que la guardia de ese vídeo se apague ya (su vigía lo ve en unos segundos). Si el vigía murió, la apaga esta orden."""
    f = _guardia_f(video)
    with _Cerrojo():
        g = _lee(f, None)
        if not isinstance(g, dict):
            return
        if _vivo(int(g.get("pid") or 0)):
            _escribe(f, {**g, "fin": True})
            return
        f.unlink(missing_ok=True)
        if g.get("iid"):
            _uso(int(g["iid"]), None)
    if g.get("iid"):
        destruida = destruir(int(g["iid"]))
        if not destruida:
            with _Cerrojo():
                _al_repaso(int(g["iid"]))
        s = round(time.time() - float(g.get("desde") or time.time()))
        _apunta({"fecha": _ahora(), "trabajo": f"fotos-{video}", "maquina": g.get("maquina"), "instancia": g["iid"],
                 "estado": "guardia (su vigía había muerto)" + ("" if destruida else " (⚠ sin destruir: la recoge el repaso)"),
                 "segundos": s, "coste": round(float(g.get("dph") or 0) * s / 3600, 4)})


def _guardia_toca(video: str, tandas: int = 0) -> None:
    f = _guardia_f(video)
    with _Cerrojo():
        g = _lee(f, None)
        if isinstance(g, dict) and g.get("estado") == "lista":
            _escribe(f, {**g, "uso": time.time(), "tandas": int(g.get("tandas") or 0) + tandas})


def _guardia_devuelve(video: str, g: dict, sirve: bool) -> None:
    """Un trabajo (un render) que usó la máquina de guardia se la devuelve: vuelve a ser de su vigía. Si no sirvió (dejó de
    contestar), se le dice al vigía que la apague."""
    with _Cerrojo():
        _uso(int(g["iid"]), f"fotos-{video}", desde=g.get("desde"), pid=int(g.get("pid") or 0) or None)
    if sirve:
        _guardia_toca(video)
    else:
        guardia_fin(video)


def _prepara_guardia(destino: list, hf: str) -> bool:
    """Lo que un trabajo haría al llegar, hecho ya: Chrome, Node, ffmpeg, el navegador de HyperFrames (o la marca de que esta
    máquina no puede bajarlo) y el propio HyperFrames en la caché de npx. Así la primera foto y el primer render no esperan.
    Devuelve si tiene el navegador de HyperFrames. Sin él trabaja con el Chrome del sistema, que arranca más despacio: el
    20-11-2026, en una máquina así, una hoja de 22 fotos y la puerta de un render murieron con «Navigation timeout of 10000
    ms» (HyperFrames da 10 s a la página para cargar), y en otra igual con su navegador, la misma hoja tardó 17 s y la
    puerta 24 s. Por eso la de guardia tiene que tenerlo."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as t:
        _mete_lf(t, RECETAS / "preparar.sh", "kit/preparar.sh")
    orden = ("rm -rf /trabajo && mkdir -p /trabajo /trabajos && tar -xf - -C /trabajo && bash /trabajo/kit/preparar.sh > /trabajo/preparar.log 2>&1; "
             f"cd /trabajo && {{ [ -f /root/.fabrica-sin-navegador ] || timeout 100 npx --yes {hf} browser ensure > /trabajo/navegador.log 2>&1 "
             "|| touch /root/.fabrica-sin-navegador; }; "
             f"npx --yes {hf} --version > /trabajo/hf.log 2>&1; "
             # dónde ha dejado npx el HyperFrames de esa versión: las fotos lo llaman directo (cada `npx` tarda en resolverse)
             "for b in $(ls -t /root/.npm/_npx/*/node_modules/.bin/hyperframes 2>/dev/null); do "
             f"[ \"$($b --version 2>/dev/null | tail -1)\" = \"{hf.split('@')[-1]}\" ] && {{ echo $b > /root/.fabrica-hf-{hf.split('@')[-1]}; break; }}; done; "
             "command -v google-chrome-stable > /dev/null && command -v ffmpeg > /dev/null && node --version | grep -q '^v24' || exit 9; "
             "[ -f /root/.fabrica-sin-navegador ] && exit 7; exit 0")
    p = subprocess.run(_ssh(destino) + [orden], input=buf.getvalue(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
    if p.returncode not in (0, 7):
        raise Otra("la máquina no se dejó preparar (Chrome, Node o ffmpeg)")
    return p.returncode == 0


def guardia(video: str) -> None:
    """El proceso de la guardia de un vídeo: la alquila, la prepara y la vigila hasta apagarla. Suelto: no depende de quién lo
    lanzó. Todo lo que falle aquí solo quiere decir que las fotos se siguen pintando donde siempre."""
    f = _guardia_f(video)
    GUARDIAS.mkdir(parents=True, exist_ok=True)
    yo = os.getpid()
    with _Cerrojo():
        g = _lee(f, None)
        if isinstance(g, dict) and g.get("estado") in ("arrancando", "lista") and _vivo(int(g.get("pid") or 0)):
            return                                             # ya hay una (o está en ello)
        _escribe(f, {"estado": "arrancando", "pid": yo, "ts": time.time()})
    if os.name != "nt":
        import signal
        signal.signal(signal.SIGTERM, lambda *a: sys.exit(0))  # que un kill pase por el `finally` y apague la máquina
    nombre, hf = f"fotos-{video}", _hf_de(video)
    iid, destino, oferta, maquina, dph, t0, motivo = 0, [], {}, {}, 0.0, time.time(), ""
    try:
        probadas: set = set()
        for k in range(6):                                     # hasta seis máquinas, pidiendo las ofertas otra vez cada vez:
            if time.time() - t0 > 480:                         # las de hace dos minutos ya se las ha llevado otro
                break
            try:
                lista = [o for o in ofertas(12) if o.get("id") not in probadas]
                lista = [o for o in lista if float(o["dph_total"]) <= GUARDIA_DPH] or lista
            except Fallo as e:
                lista, motivo = [], str(e)[:200]
            if not lista:
                break
            o = lista[0]
            probadas.add(o.get("id"))
            precio = float(o["dph_total"])
            if _reservado_hoy() + precio * 0.75 * REAL_SOBRE_LIBRO > TOPE_DIA:
                motivo = f"el tope del día ({TOPE_DIA:.2f} $) no deja alquilarla"
                break
            if (motivo := _cabe_en_su_tope(nombre, precio * 0.75 * REAL_SOBRE_LIBRO)):
                break
            m = {k: o.get(k) for k in ("id", "machine_id", "host_id", "gpu_name", "cpu_name", "cpu_cores_effective", "cpu_ram",
                                       "geolocation", "dph_total")}
            n, t1 = 0, time.time()
            try:
                with _sin_cortes():
                    n = crear(o, f"{DE_AQUI}-{nombre}"[:60])
                    with _Cerrojo():
                        _uso(n, nombre)
                _apunta({"fecha": _ahora(), "trabajo": nombre, "maquina": m, "instancia": n, "estado": "alquilada", "coste": 0})
                try:
                    d = esperar(n)
                except Otra:
                    _apunta_mala(o, 24)
                    raise
                red = prueba_red(d)
                if red < RED_MIN_MBS:
                    _apunta_mala(o, 24)
                    raise Otra(f"recibe a {red:.1f} MB/s: demasiado lenta")
                r = subprocess.run(_ssh(d) + ["ls /usr/lib/x86_64-linux-gnu/libEGL_nvidia.so.* >/dev/null 2>&1"],
                                   stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
                if r.returncode != 0:
                    _apunta_mala(o, 24 * 30, anfitrion=False)
                    raise Otra("da la tarjeta sin la parte de gráficos del driver (libEGL_nvidia)")
                if not _prepara_guardia(d, hf):
                    _apunta_mala(o, 24 * 7)                    # (y tampoco vale para un render: una semana fuera)
                    raise Otra("no puede bajar el navegador de HyperFrames")
                iid, destino, oferta, maquina, dph, t0 = n, d, o, m, precio, t1
                break
            except BaseException as e:
                # la que se estaba preparando, fuera, sea cual sea el fallo: hasta el 24-11-2026 solo cuatro tipos la destruían,
                # y matar la guardia a media preparación (SIGTERM: sys.exit) la dejaba alquilada (el finally de abajo solo
                # conoce la que ya está lista)
                motivo = _porque(e)
                if n:
                    destruida = destruir(n)
                    with _Cerrojo():
                        _uso(n, None)
                        if not destruida:
                            _al_repaso(n)
                    s = round(time.time() - t1)
                    _apunta({"fecha": _ahora(), "trabajo": nombre, "maquina": m, "instancia": n, "estado": f"no arrancó: {motivo}"
                             + ("" if destruida else " (⚠ sin destruir: la recoge el repaso)"),
                             "segundos": s, "coste": round(precio * s / 3600, 4)})
                if not isinstance(e, (Otra, Fallo, subprocess.TimeoutExpired, OSError)):
                    raise                                      # (un kill, o un fallo de aquí: la guardia acaba)
        if not iid:
            with _Cerrojo():
                _escribe(f, {"estado": "no", "ts": time.time(), "motivo": motivo or "ahora no hay ninguna máquina que sirva"})
            return
        with _Cerrojo():
            _uso(iid, nombre, desde=t0)
            _escribe(f, {"estado": "lista", "pid": yo, "iid": iid, "destino": destino, "oferta": oferta, "maquina": maquina, "dph": dph,
                         "desde": t0, "uso": time.time(), "tandas": 0, "hf": hf, "arranque_s": round(time.time() - t0)})
        motivo = "sin uso"
        while True:
            time.sleep(8)
            g = _lee(f, None)
            if not isinstance(g, dict) or g.get("pid") != yo or g.get("fin"):
                motivo = "el vídeo acabó"
                break
            cogida = [x for x in _lee(EN_USO, []) if x["iid"] == iid]
            if not cogida:                                     # la soltó un trabajo o la barrió un `limpiar`: sigue siendo de la guardia
                with _Cerrojo():
                    if not [x for x in _lee(EN_USO, []) if x["iid"] == iid]:
                        _uso(iid, nombre, desde=t0)
            elif int(cogida[0]["pid"]) != yo and _vivo(int(cogida[0]["pid"])):
                continue                                       # un render la está usando: no cuenta como ocio
            if time.time() - t0 > GUARDIA_MAX_S:
                motivo = f"llegó a su tope de {GUARDIA_MAX_S // 60} min"
                break
            if time.time() - float(g.get("uso") or 0) > GUARDIA_OCIO_S:
                break
    finally:
        if iid:
            destruida = destruir(iid)
            g = _lee(f, None) or {}
            with _Cerrojo():
                _uso(iid, None)
                if not destruida:
                    _al_repaso(iid)
                if (_lee(f, None) or {}).get("pid") == yo:
                    f.unlink(missing_ok=True)
            s = round(time.time() - t0)
            _apunta({"fecha": _ahora(), "trabajo": nombre, "maquina": maquina, "instancia": iid, "estado": f"guardia ({motivo})"
                     + ("" if destruida else " (⚠ sin destruir: la recoge el repaso)"),
                     "segundos": s, "coste": round(dph * s / 3600, 4), "tandas": g.get("tandas"), "arranque_s": g.get("arranque_s")})


def guardia_fotos(video: str, proyecto: Path, args: list[str], salida: Path, limite: int = 420) -> tuple[bool, str]:
    """`hyperframes snapshot` de un proyecto, pintado con la tarjeta de la máquina de guardia de ese vídeo: sube el proyecto,
    lo fotografía y trae lo que deja (las imágenes, con los nombres de siempre), todo en una sola conexión. Varias tandas a
    la vez no se estorban (cada una en su carpeta). Devuelve (salieron, por qué no): si no, quien llama las pinta donde
    siempre."""
    g = guardia_lista(video)
    if not g:
        return False, "no hay máquina de guardia"
    iid, destino = int(g["iid"]), g["destino"]
    if any(x["iid"] == iid and re.match(r"(previa|render)-", str(x.get("trabajo") or "")) and _vivo(int(x["pid"]))
           for x in _lee(EN_USO, [])):
        return False, "la máquina está renderizando"
    if not all(re.fullmatch(r"[-A-Za-z0-9.,_=]+", a) for a in args):
        return False, "argumentos raros"
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz", compresslevel=3) as t:
        _empaqueta(t, proyecto, "p")
    # Una carpeta solo para esta tanda. El proceso y el milisegundo no bastan: las partes de una tanda repartida salen del
    # mismo proceso a la vez, dos cayeron en la misma carpeta y la primera en acabar la borró con las fotos de la otra dentro
    # (21-11-2026, en el primer vídeo de verdad: la parte «salió con ?» y el reparto se apagó para todo el vídeo)
    d = f"/trabajos/{os.getpid()}-{int(time.time() * 1000) % 100_000_000}-{os.urandom(4).hex()}"
    hf = g.get("hf") or "hyperframes@0.8.61"
    # HyperFrames, directo si la guardia apuntó dónde está (al prepararla); si no, por npx como siempre. MANOS_HF_DIRECTO=0
    # lo apaga.
    busca, lanza = "", f"npx --yes {hf}"
    if os.environ.get("MANOS_HF_DIRECTO", "1").strip() != "0":
        busca = f"HFB=$(cat /root/.fabrica-hf-{hf.split('@')[-1]} 2>/dev/null); [ -x \"$HFB\" ] || HFB=; "
        lanza = "${HFB:-" + lanza + "}"
    orden = (f"mkdir -p {d} && tar -xzf - -C {d} && cd {d}/p && "
             "{ [ -f /root/.fabrica-sin-navegador ] && export HYPERFRAMES_BROWSER_PATH=\"$(command -v google-chrome-stable)\"; "
             f"{busca}timeout {max(60, limite - 40)} {lanza} snapshot . {' '.join(args)} --browser-gpu -o {d}/s > {d}/log 2>&1; echo $? > {d}/rc; "
             f"tar -czf - -C {d} s rc log 2>/dev/null; rm -rf {d}; }}")
    t0 = time.time()
    try:
        p = subprocess.run(_ssh(destino) + [orden], input=buf.getvalue(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=limite)
    except (subprocess.TimeoutExpired, OSError) as e:
        return False, f"la máquina de guardia no contestó: {e}"[:200]
    if not p.stdout:
        return False, ("la máquina de guardia no devolvió nada: " + p.stderr.decode("utf-8", "replace")[-300:]).strip()
    rc, registro, n = "?", "", 0
    try:
        salida.mkdir(parents=True, exist_ok=True)
        with tarfile.open(fileobj=io.BytesIO(p.stdout), mode="r:gz") as t:
            for m in t:
                if not m.isfile():
                    continue
                datos = t.extractfile(m).read()                 # type: ignore[union-attr]
                if m.name == "rc":
                    rc = datos.decode("utf-8", "replace").strip()
                elif m.name == "log":
                    registro = datos.decode("utf-8", "replace")
                elif m.name.startswith("s/") and "/" not in m.name[2:] and not m.name[2:].startswith("."):
                    (salida / m.name[2:]).write_bytes(datos)
                    n += 1
    except (tarfile.TarError, OSError, EOFError) as e:
        return False, f"no se pudo traer lo pintado: {e}"[:200]
    if rc != "0" or not n:
        return False, re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", registro)[-1500:] or f"la orden salió con {rc}"
    _guardia_toca(video, 1)
    return True, f"{round(time.time() - t0)} s"


def _mete_lf(t: tarfile.TarFile, origen: Path, nombre: str) -> None:
    """Un guion al tar con finales de línea de Linux y permiso de ejecución: escrito en Windows, con CRLF no corre."""
    datos = origen.read_bytes().replace(b"\r\n", b"\n")
    info = tarfile.TarInfo(nombre)
    info.size, info.mode, info.mtime = len(datos), 0o755, int(time.time())
    t.addfile(info, io.BytesIO(datos))


def _modelos_que_sobran(escena: Path) -> set[Path]:
    """Los personajes del estilo «3D detallado» (`motor/modelos/*.glb`, unos 4 MB cada uno) que la historia no nombra: no viajan.
    Los dos figurantes del banco de platós (motor.js), siempre."""
    modelos = list((escena / "motor" / "modelos").glob("*.glb"))
    if not modelos:
        return set()
    texto = "\n".join(f.read_text(encoding="utf-8", errors="replace") for f in escena.rglob("*")
                      if f.suffix in (".js", ".mjs", ".json", ".html") and f.relative_to(escena).parts[0] not in ("motor", *NO_VIAJA))
    return {m.resolve() for m in modelos if m.stem not in ("lola", "mateo") and not re.search(rf"\b{re.escape(m.stem)}\b", texto)}


def _viajan(carpeta: Path, fuera: set[Path]) -> list[tuple[str, Path]]:
    return [(f.name, f.resolve()) for f in sorted(carpeta.iterdir()) if f.name not in NO_VIAJA and not f.name.startswith(".") and f.resolve() not in fuera]


def _empaqueta(t: tarfile.TarFile, carpeta: Path, prefijo: str, fuera: set[Path] | None = None) -> None:
    fuera = _modelos_que_sobran(carpeta) if fuera is None else fuera
    for nombre, real in _viajan(carpeta, fuera):
        if real.is_dir():
            _empaqueta(t, real, f"{prefijo}/{nombre}", fuera)
        elif real.is_file():
            t.add(str(real), f"{prefijo}/{nombre}", recursive=False)


def _paquete(escena: Path, receta: str, destino: Path) -> float:
    with tarfile.open(destino, "w") as t:
        _mete_lf(t, RECETAS / "preparar.sh", "kit/preparar.sh")
        _mete_lf(t, RECETAS / receta, "receta.sh")
        _empaqueta(t, escena, "video")
    return destino.stat().st_size / 1e6


def _version(escena: Path) -> str:
    """La huella de lo que viaja a la máquina para pintar un vídeo: con la misma, sale el mismo render."""
    h, fuera = hashlib.sha1((RECETAS / "render.sh").read_bytes()), _modelos_que_sobran(escena)

    def mira(carpeta: Path, prefijo: str) -> None:
        for nombre, real in _viajan(carpeta, fuera):
            if real.is_dir():
                mira(real, f"{prefijo}/{nombre}")
            elif real.is_file():
                h.update(f"{prefijo}/{nombre}:{real.stat().st_size}:".encode())
                h.update(real.read_bytes())

    mira(escena, "video")
    return h.hexdigest()


def render(video: Path, previa: bool = False, workers: int = 0, rehacer: bool = False) -> Path:
    if not (video / "escena").is_dir():
        raise Fallo(f"{video} no tiene su carpeta escena/")
    with entrega.uno_a_la_vez(video):
        return _render(video, previa, workers, rehacer)


def _render(video: Path, previa: bool, workers: int, rehacer: bool) -> Path:
    escena = video / "escena"
    if (escena / "historia.json").is_file():
        raise Fallo(f"{video.name} es de «3D realista»: python herramientas/realista.py render {video.name}{' --previa' if previa else ''}")
    if not (escena / "index.html").is_file():
        raise Fallo(f"{escena} no tiene index.html")
    destino, version = video / "renders" / ("previa.mp4" if previa else "render.mp4"), _version(escena)
    if not rehacer and entrega.ficha(destino).get("version") == version:
        _di(f"✓ {destino} ya es el render de esta escena, que no ha cambiado: no alquilo nada (--rehacer para repetirlo)")
        return destino
    salida = video / "renders" / ("manos-previa" if previa else "manos-render")
    if salida.exists():
        for f in salida.iterdir():
            if f.is_file():
                f.unlink()
    with tempfile.TemporaryDirectory(prefix="manos-") as tmp:
        paquete = Path(tmp) / "trabajo.tar"
        mb = _paquete(escena, "render.sh", paquete)
        _di(f"el paquete: {mb:.1f} MB")
        fila = correr(paquete, f"HF_WORKERS={int(workers)} HF_PREVIA={1 if previa else 0} bash receta.sh", salida,
                      f"{'previa' if previa else 'render'}-{video.name}", max_min=25 if previa else 40)
    mp4 = salida / "render.mp4"
    if fila.get("estado") != "hecho" or not mp4.is_file():
        cola = ""
        if (salida / "manos.log").exists():
            cola = "\n" + "\n".join((salida / "manos.log").read_text(encoding="utf-8", errors="replace").splitlines()[-25:])
        raise Fallo(f"el render de {video.name} no salió ({fila.get('estado')}, rc {fila.get('rc')}): {salida / 'manos.log'}{cola}")
    entrega.pon(mp4, destino, version=version, previa=previa)
    tiempos = (salida / "tiempos.txt").read_text(encoding="utf-8", errors="replace").strip().replace("\n", " · ") if (salida / "tiempos.txt").exists() else ""
    _di(f"✓ {destino} ({destino.stat().st_size / 1e6:.1f} MB) · {tiempos} · {fila.get('coste', 0):.3f} $ hasta ahora")
    return destino


def fotos(video: Path, instantes: str) -> Path:
    escena = video / "escena"
    if not re.fullmatch(r"[0-9.,]+", instantes):
        raise Fallo("--at lleva segundos separados por comas: 1.2,8,15.5")
    salida = video / "renders" / "manos-fotos"
    with tempfile.TemporaryDirectory(prefix="manos-") as tmp:
        paquete = Path(tmp) / "trabajo.tar"
        _paquete(escena, "fotos.sh", paquete)
        fila = correr(paquete, f"HF_AT={instantes} bash receta.sh", salida, f"fotos-{video.name}", max_min=15)
    if fila.get("estado") != "hecho":
        raise Fallo(f"las fotos de {video.name} no salieron ({fila.get('estado')}): {salida / 'manos.log'}")
    destino = video / "renders" / "fotos"
    destino.mkdir(parents=True, exist_ok=True)
    n = 0
    for f in sorted(salida.glob("*.png")) + sorted(salida.glob("*.jpg")):
        os.replace(f, destino / f.name)
        n += 1
    _di(f"✓ {n} fotos en {destino}")
    return destino


# --- la cuadrilla: una máquina, su parte de un vídeo de «3D realista» (la reparte cuadrilla.py) ---

def _entero(datos: bytes, tam: list) -> bool:
    """¿Es un PNG escrito hasta el final y del tamaño que toca?"""
    return (datos[:8] == b"\x89PNG\r\n\x1a\n" and datos[-8:-4] == b"IEND"
            and [int.from_bytes(datos[16:20], "big"), int.from_bytes(datos[20:24], "big")] == [int(x) for x in tam])


def _es_de(datos: bytes, huella: str | None) -> bool:
    try:
        d = json.loads(datos)
    except ValueError:
        return False
    return isinstance(d, dict) and bool(huella) and d.get("huella") == huella


def _de_webp(datos: bytes, tam: list) -> bytes:
    """El PNG de un fotograma que ha viajado en WebP sin pérdida: la misma imagen. Vacío si no es eso o no es de su tamaño, que se mira antes de abrirlo."""
    mide = int.from_bytes(datos[21:25], "little")
    if datos[:4] != b"RIFF" or datos[8:16] != b"WEBPVP8L" or [1 + (mide & 0x3FFF), 1 + (mide >> 14 & 0x3FFF)] != [int(x) for x in tam]:
        return b""
    try:
        return subprocess.run(["ffmpeg", "-v", "error", "-f", "webp_pipe", "-i", "-", "-f", "image2pipe", "-c:v", "png", "-pred", "mixed", "-compression_level", "1",
                               "-pix_fmt", "rgb24", "-"], input=datos, capture_output=True, timeout=60).stdout
    except (OSError, subprocess.TimeoutExpired):
        return b""


def _coge(destino: list, nombres: list[str], tam: list, en_webp: bool) -> list[tuple[str, bytes]]:
    """Esos ficheros de la máquina («acto/f0001.png»), con sus datos. `en_webp`: los fotogramas, convertidos allí para el viaje (recetas/envia.py), si la receta
    ha podido prepararlo."""
    orden = "if [ -x ../envia ]; then ../envia; else tar -cf - -T -; fi" if en_webp else "tar -cf - -T -"
    p = subprocess.run(_ssh(destino) + [f"cd /trabajo/pintado && {orden}"], input=("\n".join(nombres) + "\n").encode(), capture_output=True,
                       timeout=120 if en_webp else 600)
    if p.returncode != 0:
        raise Fallo(f"tar salió con {p.returncode}: {p.stderr.decode('utf-8', 'replace')[-200:]}")
    pedidos, vienen = set(nombres), []
    with tarfile.open(fileobj=io.BytesIO(p.stdout), mode="r:") as t:
        for m in t:
            viaja = m.name.removeprefix("./")
            nombre = viaja.removesuffix(".webp") + ".png" if viaja.endswith(".webp") else viaja
            if nombre in pedidos and m.isfile() and m.size <= 64 << 20:
                vienen.append((nombre, viaja != nombre, t.extractfile(m).read()))      # type: ignore[union-attr]
    with ThreadPoolExecutor(4) as hilos:
        vienen = list(hilos.map(lambda x: (x[0], _de_webp(x[2], tam) if x[1] else x[2]), vienen))
    if not all(datos for _, datos in vienen):
        raise Fallo("un fotograma en WebP no se ha podido abrir")
    return vienen


_en_webp = True                 # mientras funcione: cada máquina tiene su proceso


def _trae_pintados(destino: list, adonde: dict[str, Path], tam: list, huellas: dict[str, str], cola: str | None = None) -> tuple[list[str], list[str]]:
    """Los fotogramas acabados que aún no están aquí, cada uno a la carpeta de su acto, con su `de.json` (de qué montaje son y con qué
    calidad: lo escribe rueda.py antes que ninguno, y sin él aquí no cuentan). La máquina es de un desconocido: solo se cogen los que se
    esperan, por su nombre, y si son lo que dicen ser. Devuelve los que ha traído («acto/f0001.png») y los que tiene a medias.

    `cola`: lo que le toca pintar desde ahora (la que lee la receta). Va en el mismo viaje, y antes de mirar: cuanto antes lo sepa, menos
    repite de lo que hace otra."""
    global _en_webp
    lleva = "cat > /trabajo/.cola && mv -f /trabajo/.cola /trabajo/cola.txt; " if cola is not None else ""
    r = subprocess.run(_ssh(destino) + [lleva + "cd /trabajo/pintado 2>/dev/null && find . -name de.json && find . -name 'va*' && find . -name 'f*.png' || true"],
                       input=(cola or "").encode(), capture_output=True, timeout=60)
    if r.returncode != 0:
        raise Fallo("la máquina no contesta")
    faltan, alli, medias = [], set(), []
    for x in r.stdout.decode("utf-8", "replace").split("\n"):
        m = re.fullmatch(r"\./([\w-]{1,40})/(f\d{4,6}\.png|de\.json|va\d{4,6})", x.strip())
        if m and m.group(1) in adonde:
            a, f = m.groups()
            if f.startswith("va"):
                medias.append(f"{a}/f{f[2:]}.png")
                continue
            alli.add(f"{a}/{f}")
            if not (adonde[a] / f).is_file():
                faltan.append((a, f))
    n = []
    for i in range(0, len(faltan), 20):
        lote = {f"{a}/{f}": adonde[a] / f for a, f in faltan[i:i + 20]}
        try:
            vienen = _coge(destino, list(lote), tam, _en_webp)
        except (Fallo, subprocess.TimeoutExpired, tarfile.TarError) as e:
            if not _en_webp:
                raise
            vienen = _coge(destino, list(lote), tam, False)    # (si tampoco así, no era el WebP: es la conexión)
            _en_webp = False
            _di(f"los fotogramas no llegan bien en WebP, y desde ahora vienen como están: {str(e)[:120]}")
        for nombre, datos in vienen:
            f = lote[nombre]
            if not (_es_de(datos, huellas.get(nombre.split("/")[0])) if f.name == "de.json" else _entero(datos, tam)):
                continue
            f.parent.mkdir(parents=True, exist_ok=True)
            medio = f.with_name(f".{f.name}.traido")
            medio.write_bytes(datos)
            os.replace(medio, f)
            if f.suffix == ".png":
                n.append(nombre)
    return n, [x for x in medias if x not in alli]


def valora_blender(trabajo: dict):
    """Lo que costaría una parte del vídeo en una máquina: su tiempo (prepararla, y la tarjeta y el procesador de cada fotograma) por su
    precio, y lo que cobra por los gigas. Con un poco de más por la espera, para que entre dos parecidas gane la rápida."""
    def valora(o: dict) -> float | None:
        s = segundos_en(o, trabajo)
        if s is None:
            return None
        horas = (prepara_en(o) + trabajo["fotogramas"] * s) / 3600
        gigas = trabajo.get("sube_gb", 0) * float(o.get("inet_down_cost") or 0) + trabajo.get("baja_gb", 0) * float(o.get("inet_up_cost") or 0)
        return horas * (float(o.get("dph_total") or 99) + 0.10) + gigas
    return valora


def cuantos_blender(o: dict) -> int:
    """Los Blender que se abren a la vez en esa máquina: la misma cuenta que hace allí recetas/blender.sh."""
    return max(1, min(BLENDERS, int(float(o.get("gpu_ram") or 0) / 4000), int(float(o.get("cpu_ram") or 0) / 1024 / 6), int(float(o.get("cpu_cores_effective") or 0) / 4)))


def segundos_en(o: dict, trabajo: dict, aprendido: bool = True) -> float | None:
    """Los segundos por fotograma en esa máquina: `trabajo["puntos_s"]` es lo que un fotograma pide a la tarjeta (puntos por segundo) y
    `trabajo["fijo_s"]`, lo que cuesta prepararlo con un procesador que corre `trabajo["cpu"]` (el de aquí). Abriendo varios Blender
    (recetas/blender.sh) se solapan, pero se estorban: tres hacen lo de uno y tres cuartos. Con lo que las máquinas con esa clase de
    procesador tardaron de más o de menos las otras veces, o todas si es la primera vez que sale (procesadores.json). None: no se sabe, o
    es demasiado lenta."""
    p = puntos(str(o.get("gpu_name")))
    if p < 3000:
        return None
    w = cuantos_blender(o)
    tarjeta, fijo = BASE_S + trabajo["puntos_s"] / p, trabajo["fijo_s"] * float(trabajo.get("cpu") or 3700) / ritmo_cpu(o.get("cpu_name"), o.get("cpu_ghz"))
    return max(tarjeta, (tarjeta + fijo) / w ** 0.5) * 1.1 * (_factor(o.get("cpu_name")) if aprendido else 1.0)


def prepara_en(o: dict) -> float:
    """Segundos desde que se alquila hasta que pinta: arrancar, bajar Blender y dejar lista la tarjeta, que es cosa del procesador."""
    return ENCIENDE_S + PREPARA / ritmo_cpu(o.get("cpu_name"), o.get("cpu_ghz"))


def _factor(procesador: object) -> float:
    d = _lee(CASA / "procesadores.json", {}) or {}
    bien = lambda x: [float(v) for v in x if isinstance(v, (int, float)) and 0.2 < v < 8] if isinstance(x, list) else []      # noqa: E731
    veces = bien(d.get(_familia(procesador)[0])) or [v for x in d.values() for v in bien(x)]
    return sorted(veces)[len(veces) // 2] if veces else 1.0


def aprende_maquina(procesador: object, real_s: float, esperado_s: float) -> None:
    """Lo que de verdad tardó una máquina por cada segundo que se esperaba (sin contar lo aprendido antes): para la próxima estimación. Se
    apunta a su clase de procesador, que es lo que se calcula a ojo: lo que pinta cada tarjeta está medido (PUNTOS)."""
    if real_s <= 0 or esperado_s <= 0:
        return
    with _Cerrojo():
        d = _lee(CASA / "procesadores.json", {}) or {}
        k = _familia(procesador)[0]
        d[k] = [*(d.get(k) or []), round(real_s / esperado_s, 3)][-9:]
        _escribe(CASA / "procesadores.json", d)


def pinta(tanda: Path) -> int:
    """La parte de un vídeo de «3D realista» que le toca a una máquina. `tanda`: {video, previa, salida, max_min, a_la_vez, cual, tam,
    huellas {acto: la de su montaje}, trabajo (valora_blender), ofertas (las que le tocan), viajan {ruta en la máquina: fichero de aquí},
    tareas [[acto, [lo de rueda.py]]], calienta [clases de escena], adonde {acto: carpeta}}. Lo que tiene que pintar está en `cola.txt`, en
    su salida: lo escribe cuadrilla.py, que lo cambia sobre la marcha, y aquí se le lleva a la máquina. Deja en su salida `resultado.json`
    (lo que hizo, dónde y lo que costó) y, mientras pinta, `traidos.txt` y `medias.json` (los que tiene empezados)."""
    d = json.loads(tanda.read_text(encoding="utf-8"))
    salida, adonde, traidos = Path(d["salida"]), {a: Path(c) for a, c in d["adonde"].items()}, []
    salida.mkdir(parents=True, exist_ok=True)
    r, t_ = {"estado": "falló"}, {"a_la_vez": d["a_la_vez"], "cual": d["cual"], "valora": valora_blender(d["trabajo"]), "ofertas": d.get("ofertas")}

    def trae(destino: list) -> None:
        l, medias = _trae_pintados(destino, adonde, d["tam"], d["huellas"], (salida / "cola.txt").read_text(encoding="utf-8"))
        _escribe(salida / "medias.json", medias)
        traidos.extend(l)
        if l:
            with (salida / "traidos.txt").open("a", encoding="utf-8") as g:
                g.write("".join(f"{x}\n" for x in l))
    try:
        with tempfile.TemporaryDirectory(prefix="manos-") as tmp:
            paquete, previo, tareas = Path(tmp) / "trabajo.tar", Path(tmp) / "previo.tar", Path(tmp) / "tareas.txt"
            tareas.write_text("".join(f"{a} {' '.join(map(str, args))}\n" for a, args in d["tareas"]), encoding="utf-8", newline="\n")
            with tarfile.open(paquete, "w") as t, tarfile.open(previo, "w") as t0:
                _mete_lf(t0, RECETAS / "blender.sh", "receta.sh")
                _mete_lf(t0, RECETAS / "envia.py", "envia.py")
                _mete_lf(t, tareas, "tareas.txt")
                for donde, f in d["viajan"].items():           # lo pequeño va delante: con eso la máquina ya se prepara
                    en = t0 if donde.startswith("kit/") else t
                    info = en.gettarinfo(str(f), donde)
                    info.uid = info.gid = 0                    # ni de quién son
                    info.uname = info.gname = "root"
                    with open(f, "rb") as g:
                        en.addfile(info, g)
            _di(f"el paquete: {paquete.stat().st_size / 1e6:.0f} MB; para empezar, {d['trabajo']['fotogramas']} fotogramas")
            t_["previo"] = (previo, "bash receta.sh prepara " + " ".join(d.get("calienta") or []))
            f = correr(paquete, "bash receta.sh", salida, f"{'previa' if d.get('previa') else 'render'}-{d['video']}", max_min=float(d["max_min"]), mientras=trae, tanda=t_)
        r = {k: f.get(k) for k in ("estado", "rc", "maquina", "segundos", "coste", "orden_s", "arranque_s", "subir_s", "sube_mb")}
    except Fallo as e:
        r["error"] = str(e)
        raise
    finally:
        r["pintados"] = len(traidos)
        r.setdefault("maquina", t_.get("maquina"))
        _escribe(salida / "resultado.json", r)
    return 0 if r["estado"] == "hecho" else 1


def _arg(nombre: str, defecto: str | None = None) -> str | None:
    return sys.argv[sys.argv.index(nombre) + 1] if nombre in sys.argv else defecto


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    if "--help" in sys.argv or "-h" in sys.argv:
        # pedir ayuda no alquila nada: `guardia <vídeo> --help` alquiló una máquina y se quedó cinco minutos esperándola
        # (21-11-2026, al acabar un vídeo)
        print(__doc__)
        return 0
    orden = sys.argv[1]
    if os.name != "nt":
        import signal
        # que un kill (el panel al parar un vídeo: SIGTERM al grupo, y SIGKILL a los 5 s) pase por los `finally` y suelte la
        # máquina en ese momento; lo que no le dé tiempo, lo recoge el repaso
        signal.signal(signal.SIGTERM, lambda *a: sys.exit(143))
    try:
        if orden == "vigia":
            vigia(int(sys.argv[2]), float(sys.argv[3]))
        elif orden == "guardia":
            guardia(sys.argv[2])
        elif orden == "guardia-fin":
            guardia_fin(sys.argv[2])
        elif orden == "ofertas":
            for o in ofertas(12):
                print(f"{o['dph_total']:.3f} $/h  {o.get('gpu_name'):16} {str(o.get('cpu_name'))[:34]:34} {int(float(o.get('cpu_cores_effective') or 0)):3} hilos "
                      f"{int(float(o.get('cpu_ram') or 0) // 1024):3} GB  {o.get('geolocation')}")
        elif orden == "render":
            with despierto.mientras("cuidar las máquinas alquiladas"):
                render(Path(sys.argv[2]).resolve(), previa="--previa" in sys.argv, workers=int(_arg("--workers", "0") or 0), rehacer="--rehacer" in sys.argv)
        elif orden == "pinta":
            return pinta(Path(sys.argv[2]).resolve())
        elif orden == "fotos":
            fotos(Path(sys.argv[2]).resolve(), _arg("--at") or "")
        elif orden == "gasto" and "--libro" not in sys.argv:
            dias = int(_arg("--dias", "7") or 7)
            r = facturado(dias)
            print(f"lo cobrado por vast.ai (facturas: tarjeta, disco, bajada y subida) por las máquinas de la fábrica, {dias} días:")
            for dia in sorted(r["dias"]):
                print(f"{dia}: {sum(r['dias'][dia].values()):.3f} $")
                for v, c in sorted(r["dias"][dia].items(), key=lambda x: -x[1]):
                    print(f"    {c:.3f} $  {v}")
            real, apuntado = sum(sum(x.values()) for x in r["dias"].values()), sum(r["libro"].values())
            por_video: dict = {}
            for x in r["dias"].values():
                for v, c in x.items():
                    por_video[v] = por_video.get(v, 0) + c
            if por_video:
                print("por vídeo (lo cobrado · lo que apuntaba el libro):")
                for v, c in sorted(por_video.items(), key=lambda x: -x[1]):
                    print(f"    {c:.3f} $ · {r['libro'].get(v, 0):.3f} $  {v}")
            print(f"total: {real:.3f} $ (" + ", ".join(f"{k} {c:.3f} $" for k, c in sorted(r["conceptos"].items(), key=lambda x: -x[1]))
                  + f"); el libro apuntaba {apuntado:.3f} $" + (f", la factura es un {(real / apuntado - 1) * 100:.0f} % más" if apuntado else ""))
            if r["sin_factura"]:
                print(f"{len(r['sin_factura'])} máquina(s) del libro sin factura todavía (vast.ai factura por días): "
                      + ", ".join(map(str, r["sin_factura"])))
        elif orden == "gasto":
            dias = int(_arg("--dias", "7") or 7)
            por_dia: dict = {}
            for f in libro(dias):
                d = por_dia.setdefault(str(f.get("fecha"))[:10], {})
                d[f.get("trabajo") or "?"] = d.get(f.get("trabajo") or "?", 0) + float(f.get("coste") or 0)
            for dia in sorted(por_dia):
                print(f"{dia}: {sum(por_dia[dia].values()):.3f} $")
                for trabajo, c in sorted(por_dia[dia].items(), key=lambda x: -x[1]):
                    print(f"    {c:.3f} $  {trabajo}")
            print(f"total de {dias} días: {sum(sum(d.values()) for d in por_dia.values()):.3f} $")
        elif orden == "estado":
            for gf in sorted(GUARDIAS.glob("*.json")) if GUARDIAS.is_dir() else []:
                g = _lee(gf, {}) or {}
                if g.get("estado") == "lista":
                    print(f"guardia de {gf.stem}: máquina {g.get('iid')} ({(g.get('maquina') or {}).get('gpu_name')}, {float(g.get('dph') or 0):.3f} $/h), "
                          f"{round((time.time() - float(g.get('desde') or time.time())) / 60)} min, {g.get('tandas') or 0} tandas de fotos"
                          + ("" if _vivo(int(g.get("pid") or 0)) else " · ⚠ su vigía ha muerto: `limpiar`"))
                else:
                    print(f"guardia de {gf.stem}: {g.get('estado')} {g.get('motivo') or ''}")
            for g in _lee(GUARDADAS, []):
                print(f"máquina {g['iid']} ({g['maquina'].get('gpu_name')}, {g['dph']:.3f} $/h): {round(time.time() - g['libre'])} s guardada, de {g.get('trabajo')}")
            for k, e in sorted(_sin_dueno().items()):
                print(f"máquina {k}: sin dueño desde hace {round(time.time() - float(e.get('visto') or time.time()))} s"
                      + (" · ⚠ no se pudo destruir: la vuelve a intentar el repaso" if e.get("ya") else " · la destruye el repaso a los "
                         f"{GRACIA_S // 60} min"))
            todas = [m for m in _instancias() if str(m.get("label") or "").startswith(ETIQUETA)]
            mias = [m for m in todas if _mia(m.get("label"))]
            print(f"{len(mias)} máquinas de esta instalación vivas en la cuenta de vast.ai"
                  + (f" (y {len(todas) - len(mias)} de otra instalación de la fábrica)" if len(todas) > len(mias) else ""))
        elif orden == "limpiar":
            print(f"{limpiar('--todas' in sys.argv)} máquinas destruidas")
        elif orden == "repaso":
            n = repaso()
            if n:
                print(f"{n} máquinas sin dueño destruidas")
        else:
            print(__doc__)
            return 2
    except Fallo as e:
        print(f"✗ {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
