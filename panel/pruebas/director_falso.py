"""Un CLI de Claude de mentira que hace de director: en vez de pensar, corre las órdenes que se le han dejado escritas, una tanda por llamada.

    env["FABRICA_CLAUDE_BIN"] = str(director_falso.pon(carpeta))
    env["FALSO_DIRECTOR"] = <fichero.json>: [["orden", "orden"], ["orden"], …]     si le llaman más veces, no hace nada

Habla como `claude -p --output-format stream-json`, así que la fábrica y el panel ven a alguien trabajando, y las órdenes corren con el entorno que le da
la fábrica al director de verdad. En `<fichero>.libro` apunta de cada llamada lo que se le dijo, con qué argumentos y cómo acabó cada orden."""
from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
from pathlib import Path


def pon(carpeta: Path) -> Path:
    """El ejecutable, en esa carpeta."""
    f = Path(carpeta) / "claude"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{Path(__file__).resolve()}" "$@"\n', encoding="utf-8", newline="\n")
    f.chmod(f.stat().st_mode | stat.S_IXUSR)
    return f


def libro(fichero: Path) -> list[dict]:
    f = Path(str(fichero) + ".libro")
    return [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()] if f.is_file() else []


def di(evento: dict) -> None:
    print(json.dumps(evento, ensure_ascii=False), flush=True)


def main() -> int:
    args, fichero = sys.argv[1:], Path(os.environ["FALSO_DIRECTOR"])
    if "-p" not in args:
        print("claude (de mentira) 0.0.0")
        return 0
    entrada, tandas, van = sys.stdin.read(), json.loads(fichero.read_text(encoding="utf-8")), len(libro(fichero))
    conv = args[args.index("--resume") + 1] if "--resume" in args else f"conv-director-{van + 1}"
    di({"type": "system", "subtype": "init", "session_id": conv, "model": "claude-opus-5-5"})
    hechas = []
    for orden in tandas[van] if van < len(tandas) else []:
        di({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": orden}}]}})
        r = subprocess.run(["bash", "-c", orden], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace")
        hechas.append({"orden": orden, "rc": r.returncode, "sale": (r.stdout + r.stderr)[-3000:]})
    with Path(str(fichero) + ".libro").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"args": args, "entrada": entrada, "ordenes": hechas}, ensure_ascii=False) + "\n")
    di({"type": "result", "subtype": "success", "is_error": False, "num_turns": len(hechas) + 1, "duration_ms": 1000, "total_cost_usd": 0.1 * (van + 1), "session_id": conv, "result": "Hecho lo de esta vez."})
    return 0


if __name__ == "__main__":
    sys.exit(main())
