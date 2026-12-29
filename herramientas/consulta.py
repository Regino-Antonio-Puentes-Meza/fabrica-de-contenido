"""Una pregunta a Claude desde una herramienta: un mensaje, con imágenes si hacen falta, y su respuesta. Sin darle herramientas, sin que cargue ningún CLAUDE.md y
sin que quede la conversación. La usan `panel/desde_foto.py` (los rasgos de una foto) y `modelar.py` (los objetos del 3D realista).

Las imágenes van dentro del mensaje, por la entrada del CLI: no pisan el disco.
"""
from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import tempfile

SIN_VENTANA = {"creationflags": 0x08000000} if os.name == "nt" else {}


def claude() -> str | None:
    return os.environ.get("FABRICA_CLAUDE_BIN") or shutil.which("claude")


def pregunta(trozos: list, sistema: str, modelo: str, *, bin: str | None = None, entorno: dict | None = None, segundos: float = 300, esfuerzo: str = "",
             para: str = "contestar") -> tuple[str, dict]:
    """`trozos`: textos, o imágenes (nombre, tipo, bytes), en el orden en que las tiene que leer. Devuelve (lo que contesta, lo que dice el CLI de la llamada:
    lo que costó…). RuntimeError, con un motivo que se puede enseñar, si no ha podido «`para`»."""
    bin = bin or claude()
    if not bin:
        raise RuntimeError("No encuentro el CLI de Claude en esta máquina")
    contenido: list[dict] = []
    for t in trozos:
        if isinstance(t, str):
            contenido.append({"type": "text", "text": t})
        else:
            contenido += [{"type": "text", "text": f"{t[0]}:"}, {"type": "image", "source": {"type": "base64", "media_type": t[1], "data": base64.b64encode(t[2]).decode()}}]
    entrada = json.dumps({"type": "user", "message": {"role": "user", "content": contenido}}) + "\n"
    try:
        with tempfile.TemporaryDirectory(prefix="fabrica-pregunta-") as vacia:      # para que no cargue ningún CLAUDE.md
            r = subprocess.run([bin, "-p", "--model", modelo, *(["--effort", esfuerzo] if esfuerzo else []), "--tools", "", "--strict-mcp-config", "--no-session-persistence",
                                "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--system-prompt", sistema], input=entrada,
                               capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=vacia, env=entorno, timeout=segundos, **SIN_VENTANA)
    except subprocess.TimeoutExpired:
        raise RuntimeError("Claude ha tardado demasiado: prueba otra vez") from None
    except OSError:
        raise RuntimeError("No se puede abrir el CLI de Claude en esta máquina") from None
    fin: dict = {}
    for linea in r.stdout.splitlines():
        if '"result"' in linea:
            try:
                x = json.loads(linea)
            except ValueError:
                continue
            fin = x if isinstance(x, dict) and x.get("type") == "result" else fin
    texto = str(fin.get("result") or "").strip()
    if r.returncode or fin.get("is_error") or not texto:
        dice = texto or ((r.stderr or "").strip().splitlines() or ["sin respuesta"])[-1]
        if re.search(r"(?i)limit|quota|usage", dice):
            raise RuntimeError("Tu cupo de Claude está agotado ahora")
        raise RuntimeError(f"Claude no ha podido {para}: {dice[:160]}")
    return texto, fin


def json_de(texto: str) -> dict | None:
    """El objeto JSON que venga en la respuesta, con lo que le haya puesto alrededor; o None."""
    try:
        d = json.loads(texto[texto.index("{"):texto.rindex("}") + 1])
    except ValueError:
        return None
    return d if isinstance(d, dict) else None
