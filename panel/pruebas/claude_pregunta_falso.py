"""Un CLI de Claude de mentira para las preguntas sueltas con imágenes (`herramientas/consulta.py`): los rasgos de una foto y los objetos que se modelan. Sin
gastar cupo ni mandar nada a nadie.

    env["FABRICA_CLAUDE_BIN"] = str(claude_pregunta_falso.pon(carpeta, {"lee": {...}, "compara": {...}}))
    env["FABRICA_CLAUDE_BIN"] = str(claude_pregunta_falso.pon(carpeta, {"turnos": ["```python …```", "BIEN: …"]}))

Contesta como `claude -p --output-format stream-json`. Con `turnos`, cada vez el siguiente (y el último, para siempre). Si no, con lo de `lee` o, si entre las
imágenes viene un «Retrato», con lo de `compara`. Una respuesta es un objeto (va como JSON), un texto tal cual o {"falla": "lo que dice"}; `tarda`, los segundos
que se lo piensa. Lo que recibe lo apunta en `<carpeta>/recibido.jsonl`: sus argumentos, los textos y, de cada imagen, el tipo y la huella. Nunca la imagen: la
prueba de las fotos comprueba que no queda en ningún sitio.
"""
from __future__ import annotations

import base64
import hashlib
import json
import stat
import sys
import time
from pathlib import Path


def pon(carpeta: Path, contesta: dict | None = None) -> Path:
    """El ejecutable, en esa carpeta, con lo que tiene que contestar."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    if contesta is not None:
        (carpeta / "contesta.json").write_text(json.dumps(contesta, ensure_ascii=False), encoding="utf-8")
        (carpeta / "va").unlink(missing_ok=True)
    f = carpeta / "claude"
    f.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{Path(__file__).resolve()}" "{carpeta}" "$@"\n', encoding="utf-8", newline="\n")
    f.chmod(f.stat().st_mode | stat.S_IXUSR)
    return f


def recibido(carpeta: Path) -> list[dict]:
    f = Path(carpeta) / "recibido.jsonl"
    return [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []


def main() -> int:
    carpeta, args = Path(sys.argv[1]), sys.argv[2:]
    trozos = json.loads(sys.stdin.readline())["message"]["content"]
    textos = [t["text"] for t in trozos if t["type"] == "text"]
    fotos = [(t["source"]["media_type"], hashlib.sha256(base64.b64decode(t["source"]["data"])).hexdigest()) for t in trozos if t["type"] == "image"]
    with (carpeta / "recibido.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"args": args, "textos": textos, "fotos": fotos, "aqui": sorted(p.name for p in Path.cwd().iterdir())}, ensure_ascii=False) + "\n")
    d = json.loads((carpeta / "contesta.json").read_text(encoding="utf-8"))
    if "turnos" in d:
        va = carpeta / "va"
        i = int(va.read_text()) if va.exists() else 0
        va.write_text(str(i + 1))
        que = d["turnos"][min(i, len(d["turnos"]) - 1)]
    else:
        que = d.get("compara" if "Retrato:" in textos else "lee")
    time.sleep(float(d.get("tarda") or 0))
    print(json.dumps({"type": "system", "subtype": "init", "tools": []}))
    if isinstance(que, dict) and "falla" in que:
        print(json.dumps({"type": "result", "subtype": "error", "is_error": True, "result": que["falla"]}, ensure_ascii=False))
        return 1
    texto = que if isinstance(que, str) else f"Aquí está:\n```json\n{json.dumps(que, ensure_ascii=False)}\n```"
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": texto, "total_cost_usd": 0.0312}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
