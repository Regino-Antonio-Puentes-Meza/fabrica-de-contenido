"""Los objetos que modela la fábrica para el «3D realista», en el panel (Aprendizaje → Objetos por modelar): encargarlo, ver cómo va, mirar sus fotos y darles el
visto bueno. El trabajo es de `herramientas/modelar.py`, en su propio proceso.

Gasta cupo de Claude, así que solo empieza cuando alguien pulsa «Modelar», y solo con un objeto que ya hayan pedido bastantes escenas (`memoria.UMBRAL`). Van de uno
en uno: Blender también."""
from __future__ import annotations

import subprocess
import sys
import threading
from pathlib import Path

from nucleo import DATOS, MODELOS, RAIZ, SIN_VENTANA
import memoria  # noqa: E402   (de herramientas/, que nucleo pone en la ruta)
import modelar  # noqa: E402
import taller  # noqa: E402

_procesos: dict[str, subprocess.Popen] = {}
_cerrojo = threading.Lock()
SE_VE = ("objeto", "estado", "dice", "version", "consultas", "nota", "avisos", "tamano", "piezas", "junto_a", "pide", "ronda")


def _en_marcha(objeto: str) -> bool:
    p = _procesos.get(objeto)
    return bool(p and p.poll() is None) or modelar.trabajando(objeto)


def publico() -> list[dict]:
    """Los que se están haciendo, los que esperan el visto bueno y los aprobados."""
    r = []
    for x in modelar.lista():
        if x.get("estado") != "trabajando" and _en_marcha(x["objeto"]):      # el proceso acaba de arrancar y aún no lo ha apuntado
            x = {**x, "estado": "trabajando", "dice": "Empezando"}
        r.append({k: x[k] for k in SE_VE if k in x})
    ya = {x["objeto"] for x in r}
    return [*({"objeto": n, "estado": "trabajando", "dice": "Empezando", "version": 0} for n, p in _procesos.items() if n not in ya and p.poll() is None), *r]


def no_puede() -> str:
    return taller.falta()


def foto(objeto: str, cual: str) -> Path | None:
    return modelar.foto(objeto, cual)


def _lanza(objeto: str, orden: list[str], claude: str | None, cuenta: Path | None, entorno: dict, modelo: str) -> None:
    if por := no_puede():
        raise ValueError(por)
    if not claude:
        raise ValueError("No encuentro el CLI de Claude en esta máquina")
    if cuenta is None:
        raise ValueError("Conecta Claude primero")
    if otro := next((n for n in {*_procesos, *(x["objeto"] for x in modelar.lista())} if _en_marcha(n)), None):
        raise ValueError("Ya se está modelando" if otro == objeto else f"Ahora se está modelando «{otro.replace('_', ' ')}»: espera a que acabe")
    d = modelar.sitio(objeto)
    d.mkdir(parents=True, exist_ok=True)
    with (d / "trabajo.log").open("w", encoding="utf-8") as f:
        _procesos[objeto] = subprocess.Popen([sys.executable, str(RAIZ / "herramientas" / "modelar.py"), *orden, "--modelo", modelo if modelo in MODELOS else next(iter(MODELOS))], cwd=RAIZ,
                                             stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, start_new_session=True,
                                             env={**entorno, "NOCTURNO_DATOS": str(DATOS), "FABRICA_CLAUDE_BIN": claude, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"}, **SIN_VENTANA)


def haz(d: dict, claude: str | None, cuenta: Path | None, entorno: dict, modelo: str = "") -> None:
    """Lo que se puede pedir de un objeto. ValueError si no se puede, y por qué."""
    que, objeto, texto = str(d.get("accion") or ""), memoria.raiz_de(str(d.get("objeto") or "")[:60]), " ".join(str(d.get("texto") or "").split())[:400]
    with _cerrojo:
        if que == "modelar":
            x = next((x for x in memoria.por_modelar() if x["objeto"] == objeto), None)
            if not x or not x["toca"]:
                raise ValueError(f"A «{objeto.replace('_', ' ')}» aún no le toca: hacen falta {memoria.UMBRAL} escenas que lo pidan")
            _lanza(objeto, ["haz", objeto, *([texto] if texto else [])], claude, cuenta, entorno, modelo)
        elif modelar.estado(objeto).get("objeto") != objeto:
            raise ValueError("Ese objeto ya no está")
        elif _en_marcha(objeto):
            raise ValueError("Espera a que acabe")
        elif que == "corregir":
            if not texto:
                raise ValueError("Di qué hay que cambiar")
            _lanza(objeto, ["corrige", objeto, texto], claude, cuenta, entorno, modelo)
        elif que in ("aprobar", "descartar", "quitar"):
            {"aprobar": modelar.aprueba, "descartar": modelar.descarta, "quitar": modelar.quita}[que](objeto)
        else:
            raise ValueError("acción desconocida")
