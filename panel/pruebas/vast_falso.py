"""Un vast.ai de mentira y sus máquinas, para probar lo que alquila la fábrica sin alquilar nada.

    with Vast(carpeta) as v:
        env = {**os.environ, **v.entorno()}     # FABRICA_VAST_API, una clave inventada, su propia CASA y un `ssh` de mentira delante en el PATH

La cuenta es un servidor en 127.0.0.1 (ofertas, alquilar, mirar, listar y destruir). Cada máquina es una carpeta: el `ssh` de mentira corre de verdad la
orden que le mandan, con `/trabajo` y `/root` cambiados por los de esa carpeta. Así la receta que correría en la máquina alquilada es la que se prueba. También
hay un `nvidia-cuda-mps-control` de mentira, que apunta en `mps.txt` cuándo lo encienden y cuándo lo apagan.

`v.vivas` son las que no se han destruido; `v.creadas`, todas las que se alquilaron; `v.rotas`, las que no contestan (ids de oferta). `v.mata(ip)`: esa máquina
se apaga de golpe, con lo que tuviera a medias (al destruirla, también)."""
from __future__ import annotations

import json
import os
import re
import stat
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

OFERTA = {"rentable": True, "machine_id": 1, "host_id": 1, "gpu_name": "RTX 4090", "gpu_ram": 24564, "cpu_name": "AMD EPYC", "cpu_cores_effective": 16.0, "cpu_ram": 64000,
          "geolocation": "Spain, ES", "dph_total": 0.40, "inet_down_cost": 0.005, "inet_up_cost": 0.005}

SSH = """#!{python}
import os, subprocess, sys
orden, quien = sys.argv[-1], sys.argv[-2].split("@")[-1]
casa = os.path.join({maquinas!r}, quien)
os.makedirs(os.path.join(casa, "root"), exist_ok=True)
if os.path.exists(os.path.join(casa, "muerta")): sys.exit(255)
if "libEGL_nvidia" in orden: sys.exit(0)
orden = orden.replace("/trabajo", casa + "/trabajo").replace("/root", casa + "/root")
env = {{**os.environ, "TRABAJO": casa + "/trabajo", "MAQUINA": quien, "HOME": casa + "/root"}}
p = subprocess.Popen(["bash", "-c", orden], env=env)
while True:
    try: sys.exit(p.wait(timeout=0.2))
    except subprocess.TimeoutExpired:
        if os.path.exists(os.path.join(casa, "muerta")): p.kill(); sys.exit(255)
"""

MPS = """#!/bin/sh
if [ "$1" = -d ]; then echo junta >> "$TRABAJO/../mps.txt"; else cat > /dev/null; echo suelta >> "$TRABAJO/../mps.txt"; fi
"""


class Vast:
    def __init__(self, carpeta: Path, ofertas: list[dict] | None = None) -> None:
        self.dir = Path(carpeta)
        self.ofertas = ofertas if ofertas is not None else [{**OFERTA, "id": 100 + i, "machine_id": 10 + i, "host_id": 20 + i, "dph_total": round(0.40 + i / 100, 3)} for i in range(8)]
        self.vivas: dict[int, dict] = {}
        self.creadas: list[dict] = []
        self.rotas: set[int] = set()
        self.pedidas = 0
        self.cerrojo = threading.Lock()

    def __enter__(self) -> "Vast":
        yo = self

        class M(BaseHTTPRequestHandler):
            def log_message(self, *a) -> None:
                pass

            def _todo(self) -> None:
                n = int(self.headers.get("Content-Length") or 0)
                cuerpo = json.loads(self.rfile.read(n) or b"{}") if n else {}
                c, d = yo.contesta(self.command, self.path, cuerpo)
                b = json.dumps(d).encode()
                self.send_response(c)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                try:
                    self.wfile.write(b)
                except BrokenPipeError:                      # quien preguntaba ya no está
                    pass

            do_GET = do_POST = do_PUT = do_DELETE = _todo

        self.sirve = ThreadingHTTPServer(("127.0.0.1", 0), M)
        threading.Thread(target=self.sirve.serve_forever, daemon=True).start()
        bin_ = self.dir / "bin"
        bin_.mkdir(parents=True, exist_ok=True)
        for nombre, texto in (("ssh", SSH.format(python=sys.executable, maquinas=str(self.dir / "maquinas"))), ("nvidia-cuda-mps-control", MPS)):
            f = bin_ / nombre
            f.write_text(texto, encoding="utf-8", newline="\n")
            f.chmod(f.stat().st_mode | stat.S_IXUSR)
        return self

    def __exit__(self, *a) -> None:
        self.sirve.shutdown()
        self.sirve.server_close()

    def mata(self, ip: str) -> None:
        casa = self.dir / "maquinas" / ip
        if casa.is_dir():
            (casa / "muerta").touch()

    def entorno(self) -> dict[str, str]:
        return {"FABRICA_VAST_API": f"http://127.0.0.1:{self.sirve.server_port}", "VAST_API_KEY": "de-mentira", "MANOS_CASA": str(self.dir / "casa"), "MANOS_CADA_TRAE_S": "1",
                "MANOS_RED_MIN_MBS": "0.01", "PATH": f"{self.dir / 'bin'}{os.pathsep}{os.environ['PATH']}"}

    def contesta(self, metodo: str, ruta: str, cuerpo: dict) -> tuple[int, dict]:
        with self.cerrojo:
            if ruta.startswith("/v0/bundles"):
                self.pedidas += 1
                return 200, {"offers": self.ofertas}
            if ruta.startswith("/v1/instances"):
                return 200, {"instances": list(self.vivas.values()), "next_token": None}
            m = re.search(r"/(\d+)/", ruta)
            n = int(m.group(1)) if m else 0
            if metodo == "PUT":
                o = next((x for x in self.ofertas if x["id"] == n), None)
                if not o or any(x["oferta"] == n for x in self.vivas.values()):
                    return 400, {"success": False, "msg": "no such ask"}
                iid = 9000 + len(self.creadas)
                self.vivas[iid] = {"id": iid, "oferta": n, "label": cuerpo.get("label"), "disk": cuerpo.get("disk"), "image": cuerpo.get("image"), "dph_total": o["dph_total"], "gpu_name": o["gpu_name"],
                                   "start_date": time.time(), "actual_status": "exited" if n in self.rotas else "running", "public_ipaddr": f"10.0.0.{len(self.creadas) + 1}",
                                   "ports": {"22/tcp": [{"HostPort": "22"}]}}
                self.creadas.append(self.vivas[iid])
                return 200, {"success": True, "new_contract": iid}
            if n not in self.vivas:
                return 404, {"success": False, "error": "no_such_instance"}
            if metodo == "DELETE":
                self.mata(self.vivas.pop(n)["public_ipaddr"])
                return 200, {"success": True}
            return 200, {"instances": self.vivas[n]}
