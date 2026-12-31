"""El panel de la Fábrica de Contenido: lo común a todo el panel (rutas, ajustes, procesos y ficheros).

El panel no hace vídeos: los hace `fabrica.py` (el agente de Claude con su skill, el motor y las herramientas). El panel los
encarga, los sigue, enseña lo que cuestan y guarda las cuentas. Todo lo suyo vive en `panel/datos/` (o NOCTURNO_DATOS), fuera
de la fábrica, y no toca nada de lo que leen los agentes.
"""
from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

MARCA = "Fábrica de Contenido"           # se llamó Nocturno hasta el 20-11-2026
LEMA = "Vídeos cortos con IA mientras duermes"
VERSION = "0.1.0"

PANEL = Path(__file__).resolve().parent
RAIZ = PANEL.parent                                   # la fábrica (la carpeta del repositorio)
VIDEOS = RAIZ / "videos"
HERRAMIENTAS = RAIZ / "herramientas"
WEB = PANEL / "web"
FUENTES = RAIZ / "motor" / "fuentes"
DATOS = Path(os.environ.get("NOCTURNO_DATOS") or PANEL / "datos")
WINDOWS = os.name == "nt"
PYTHON = sys.executable
# El PC del dueño: hay cuentas de la rotación y no se entra con `claude auth login` (tocaría la cuenta rotada). Solo existe en
# Windows: fuera, esa ruta sería relativa a la carpeta en curso, y sin permiso para leerla (/root) mirarla da un error.
ROTACION = Path(r"C:\Servidor\cuentas-claude") if WINDOWS else Path("/nonexistent/cuentas-claude")
# NOCTURNO_COMO_VPS=1: comportarse como en una VPS aunque esté en el PC del dueño (para probar la entrada a Claude)
PC_DUENO = WINDOWS and ROTACION.is_dir() and os.environ.get("NOCTURNO_COMO_VPS") != "1"

if str(HERRAMIENTAS) not in sys.path:
    sys.path.insert(0, str(HERRAMIENTAS))

DATOS.mkdir(parents=True, exist_ok=True)
for _d in ("miniaturas", "papelera", "registros"):
    (DATOS / _d).mkdir(exist_ok=True)

# ------------------------------------------------------------------------------------------------ catálogos

MODELOS = {
    # Fable no entra en el plan Pro: ahí solo se usa pagando aparte con créditos de uso (support.claude.com, «Claude Fable
    # models on your plan», 25-12-2026; la oferta de lanzamiento para Pro acabó el 16-11-2026). Con Pro, un vídeo con Fable
    # chocaría con su límite y esperaría un cupo que no llega: el panel no lo deja encargar ni lanzar (modelo_en_plan)
    "claude-fable-5-2": {"nombre": "Fable 5.2", "cupo": "fable", "lema": "La mejor calidad que hemos medido",
                         "detalle": "Gasta su propio cupo (el de Fable), aparte del semanal.", "no_en_planes": ["pro"]},
    "claude-opus-5-5": {"nombre": "Opus 5.5", "cupo": "semanal", "lema": "Muchos más vídeos con el mismo plan",
                        "detalle": "Gasta del cupo semanal general."},
    # el Opus más reciente (25-12-2026): el mismo cupo semanal que el 5.5. Lo que gasta un vídeo se mide con los que se hagan
    "claude-opus-5-6": {"nombre": "Opus 5.6", "cupo": "semanal", "lema": "El Opus más reciente, del mismo cupo semanal",
                        "detalle": "Gasta del cupo semanal general (el mismo que Opus 5.5)."},
    # Sonnet 5.6 (el dueño, 26-12-2026): la mitad de precio por token que Opus ($2/$10 contra $4/$20, platform.claude.com
    # 26-12-2026), del mismo cupo semanal. Nadie ha medido todavía si saca vídeos a la altura, así que va marcado «a probar»
    # y no es el de por defecto. Los Opus anteriores (5, 4.8, 4.7, 4.6) no están: cuestan MÁS ($5/$25) y son de antes.
    "claude-sonnet-5-6": {"nombre": "Sonnet 5.6", "cupo": "semanal", "lema": "La mitad de gasto; aún sin medir aquí",
                          "detalle": "Gasta del cupo semanal general, y por token cuesta la mitad que Opus. No sabemos aún "
                                     "qué tal hace vídeos: pruébalo con uno antes de dejarlo puesto.",
                          "probar": True},
}

# Cuánto razona el director en cada paso (`--effort` del CLI de Claude). Más esfuerzo gasta más cupo y suele dar mejor guion y
# mejores planos. `factor` es lo que se estima que gasta respecto a «alto» hasta que haya vídeos medidos con ese nivel (es una
# estimación de la casa, no una medida: costes.py lo sustituye por la mediana real en cuanto hay un vídeo terminado así).
ESFUERZOS = {
    "low": {"nombre": "Bajo", "lema": "El que menos gasta: razona lo justo", "factor": 0.5},
    "medium": {"nombre": "Medio", "lema": "Equilibrado: gasta menos que alto", "factor": 0.75},
    "high": {"nombre": "Alto", "lema": "El de siempre: razona más y gasta más", "factor": 1.0},
}
ESFUERZO_DEFECTO = "high"


def modelo_en_plan(modelo: str, plan: str | None) -> str:
    """'' si ese modelo entra en ese plan de Claude (la clave de PLANES_CLAUDE); si no, por qué. Sin plan conocido, ''."""
    m = MODELOS.get(modelo) or {}
    if plan and plan in (m.get("no_en_planes") or []):
        return (f"{m.get('nombre', modelo)} no entra en el plan {PLANES_CLAUDE.get(plan, {}).get('nombre', plan)} de Claude "
                "(solo se puede usar pagando aparte con créditos de uso). Elige Opus 5.5, o usa una cuenta Max.")
    return ""


# todos los idiomas y acentos: los de herramientas/idiomas.py (el panel enseña su bandera y su nombre)
sys.path.insert(0, str(HERRAMIENTAS))
import idiomas as _idiomas  # noqa: E402
IDIOMAS = {k: {"nombre": i["nombre"], "corto": i["corto"], "idioma": i["idioma"], "nativo": i["nativo"], "acento": i["acento"],
               "bandera": i["bandera"], "guion": i["guion"]} for k, i in _idiomas.IDIOMAS.items()}
# Los planes de Claude por su `rateLimitTier`: el que dice Claude en cada lectura del uso (costes.lee_plan) o, si no
# contesta, el que guardó el CLI en .credentials.json al iniciar sesión.
PLANES_CLAUDE = {
    "pro": {"nombre": "Pro", "precio": 20.0},
    "max_5x": {"nombre": "Max 5x", "precio": 100.0},
    "max_20x": {"nombre": "Max 20x", "precio": 200.0},
    "otro": {"nombre": "Otro plan", "precio": 0.0},
}
# Cartesia: 1 crédito por carácter con Sonic. Las cifras de su web (noviembre de 2026); editables en Ajustes.
PLANES_CARTESIA = {
    "pro": {"nombre": "Pro", "precio": 5.0, "creditos": 100_000},
    "startup": {"nombre": "Startup", "precio": 49.0, "creditos": 1_250_000},
    "scale": {"nombre": "Scale", "precio": 299.0, "creditos": 8_000_000},
}

AJUSTES_DEFECTO = {
    "claude": {"cuenta": "", "plan": "auto", "precio_mes": None, "semanas_mes": 4},
    # El plan de Cartesia. «auto»: se deduce del saldo que da su API (no hay forma de preguntar el plan) y, mientras no se
    # pueda, se cuenta el de 5 $. Su uso se cuenta en los últimos 30 días.
    "cartesia": {"plan": "auto"},
    "vast": {"aviso_saldo": 1.0},
    "produccion": {"paralelo": 3, "tope_cupo": 92, "modelo": "claude-opus-5-5", "esfuerzo": "high", "idioma": "es-ES", "voces": {}, "revisar": False,
                   "revisar_voz": True,                # al revisar el guion: con la voz grabada, o solo el texto (no gasta en Cartesia)
                   "reanudar_solo": True, "max_min": 300},
    "onboarding": {"hecho": False},
}

# ------------------------------------------------------------------------------------------------ ficheros

_CERROJO_FICHEROS = threading.Lock()


def lee_json(ruta: Path, defecto=None):
    try:
        return json.loads(Path(ruta).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return defecto


def escribe_json(ruta: Path, dato, privado: bool = False) -> None:
    """Escritura atómica: nunca queda un fichero a medias si el proceso muere escribiendo."""
    ruta = Path(ruta)
    tmp = ruta.with_name(ruta.name + f".{os.getpid()}.tmp")
    with _CERROJO_FICHEROS:
        tmp.write_text(json.dumps(dato, ensure_ascii=False, indent=1), encoding="utf-8")
        if privado and not WINDOWS:
            os.chmod(tmp, 0o600)
        os.replace(tmp, ruta)


def apunta_linea(ruta: Path, dato: dict) -> None:
    with _CERROJO_FICHEROS, Path(ruta).open("a", encoding="utf-8") as f:
        f.write(json.dumps(dato, ensure_ascii=False) + "\n")


def lineas_json(ruta: Path) -> list[dict]:
    salida = []
    try:
        for linea in Path(ruta).read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                salida.append(json.loads(linea))
            except ValueError:
                pass
    except OSError:
        pass
    return salida


def cola(ruta: Path, n: int = 32768) -> str:
    """El final de un fichero de texto (los registros crecen a decenas de MB: nunca se leen enteros)."""
    try:
        with Path(ruta).open("rb") as f:
            f.seek(0, 2)
            tam = f.tell()
            f.seek(max(0, tam - n))
            texto = f.read().decode("utf-8", errors="replace")
        if tam > n:
            texto = texto.split("\n", 1)[-1]
        return texto
    except OSError:
        return ""


def mtime(ruta: Path) -> float:
    try:
        return Path(ruta).stat().st_mtime
    except OSError:
        return 0.0


# ------------------------------------------------------------------------------------------------ ajustes

class Ajustes:
    def __init__(self):
        self.ruta = DATOS / "ajustes.json"
        self._cerrojo = threading.Lock()
        self.d = self._mezcla(AJUSTES_DEFECTO, lee_json(self.ruta, {}) or {})

    @staticmethod
    def _mezcla(base: dict, encima: dict) -> dict:
        salida = json.loads(json.dumps(base))
        for k, v in (encima or {}).items():
            if isinstance(v, dict) and isinstance(salida.get(k), dict):
                salida[k] = Ajustes._mezcla(salida[k], v)
            else:
                salida[k] = v
        return salida

    def get(self, seccion: str, clave: str | None = None, defecto=None):
        s = self.d.get(seccion) or {}
        return s if clave is None else s.get(clave, defecto)

    def cambia(self, cambios: dict) -> dict:
        with self._cerrojo:
            self.d = self._mezcla(self.d, cambios)
            escribe_json(self.ruta, self.d)
            return self.d


AJUSTES = Ajustes()

# ------------------------------------------------------------------------------------------------ procesos

if WINDOWS:
    import ctypes

    def vivo(pid) -> bool:
        try:
            pid = int(pid)
        except (TypeError, ValueError):
            return False
        if pid <= 0:
            return False
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(0x1000, False, pid)            # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        codigo = ctypes.c_ulong()
        ok = k32.GetExitCodeProcess(h, ctypes.byref(codigo))
        k32.CloseHandle(h)
        return bool(ok) and codigo.value == 259             # STILL_ACTIVE
else:
    def vivo(pid) -> bool:
        try:
            pid = int(pid)
            os.kill(pid, 0)
        except (TypeError, ValueError, OSError):
            return False
        try:                                                # un zombi no es un proceso vivo
            with open(f"/proc/{pid}/stat") as f:
                return f.read().split(") ", 1)[1][:1] != "Z"
        except OSError:
            return True


def mata_arbol(pid) -> bool:
    """El proceso y todo lo que lanzó (el orquestador, el CLI de Claude, sus subagentes y sus órdenes)."""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if not vivo(pid):
        return False
    if WINDOWS:
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
    else:
        try:
            os.killpg(os.getpgid(pid), signal.SIGTERM)
            for _ in range(20):
                if not vivo(pid):
                    break
                time.sleep(0.25)
            if vivo(pid):
                os.killpg(os.getpgid(pid), signal.SIGKILL)
        except OSError:
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
    return True


SIN_VENTANA: dict = {"creationflags": 0x08000000} if WINDOWS else {}


def corre(args: list, timeout: float = 120, entorno: dict | None = None, cwd: Path | None = None) -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONUTF8": "1", **(entorno or {})}
    return subprocess.run([str(a) for a in args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout, cwd=str(cwd or RAIZ), env=env, **SIN_VENTANA)


def slug(texto: str, n: int = 5) -> str:
    import unicodedata
    t = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode().lower()
    t = re.sub(r"https?://(www\.)?", "", t)
    vacias = {"de", "la", "el", "los", "las", "un", "una", "y", "en", "a", "que", "del", "por", "con", "the", "of", "and", "an",
              "to", "in", "on", "for", "com", "es", "org", "html", "www", "wiki"}
    palabras = [p for p in re.split(r"[^a-z0-9]+", t) if p and p not in vacias][:n]
    return "-".join(palabras)[:48].strip("-") or "video"
