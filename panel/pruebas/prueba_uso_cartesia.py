"""    python panel/pruebas/prueba_uso_cartesia.py

El camino bueno del uso de Cartesia con clave de administración, contra un servidor local que contesta lo que dice su
documentación (GET /usage/credits → {"data": [{start_ts, end_ts, credits}]}). Comprueba la petición (cabeceras, parámetros)
y lo que sale en el resumen del panel."""
import json
import os
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

SP = Path(__file__).resolve().parent
os.environ["NOCTURNO_DATOS"] = tempfile.mkdtemp(prefix="nocturno-cartesia-")
os.environ["CARTESIA_ADMIN_KEY"] = "sk_car_admin_prueba_local"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding="utf-8")

vista = {}
saldo = {}
fallos = []


class Cartesia(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        u = urlparse(self.path)
        antes = dict(vista)
        vista.update({"ruta": u.path, "q": parse_qs(u.query), "auth": self.headers.get("Authorization"),
                      "version": self.headers.get("Cartesia-Version")})
        if u.path == "/balance":
            saldo.update({"ruta": u.path, "auth_bearer": (self.headers.get("Authorization") or "").startswith("Bearer sk_car_admin")})
        if self.headers.get("Authorization") != "Bearer sk_car_admin_prueba_local":
            self.send_response(401); self.end_headers(); return
        if u.path == "/balance":        # GET /balance: el saldo que queda, con el que se deduce el plan
            vista.clear(); vista.update(antes)          # la comprobación de abajo mira la petición del uso, no esta
            cuerpo = json.dumps({"remaining_credits": 86000, "remaining_agent_cents": 0, "as_of": "2026-11-20T00:00:00Z"}).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(cuerpo); return
        cuerpo = json.dumps({"data": [{"start_ts": "2026-11-01T00:00:00.000Z", "end_ts": "2026-11-02T00:00:00.000Z", "credits": 4200},
                                      {"start_ts": "2026-11-02T00:00:00.000Z", "end_ts": "2026-11-20T00:00:00.000Z", "credits": 9800}]}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(cuerpo)


srv = HTTPServer(("127.0.0.1", 0), Cartesia)
threading.Thread(target=srv.serve_forever, daemon=True).start()

import costes  # noqa: E402

costes.URL_CARTESIA_USO = f"http://127.0.0.1:{srv.server_port}/usage/credits"
costes.URL_CARTESIA_SALDO = f"http://127.0.0.1:{srv.server_port}/balance"


class SinClaude:
    def carpeta_claude(self):
        return None


co = costes.Costes(SinClaude())
co._lee_cartesia()
print("lo leído:", co.cartesia_admin)
print("la petición:", {"ruta": vista["ruta"], "start_ts": vista["q"].get("start_ts"), "end_ts": vista["q"].get("end_ts"),
                       "auth_bearer": (vista["auth"] or "").startswith("Bearer sk_car_admin"), "version": vista["version"]})
videos = [{"nombre": "x", "coste": {"caracteres": 2600, "claude": 1.0, "vast": 0.1, "voz": 0.13}, "actividad": 0}]
costes.mtime = lambda p: 9e12                 # que las voces de prueba caigan dentro del ciclo
r = co.resumen(videos)["cartesia"]
print("en el resumen:", {k: r.get(k) for k in ("creditos", "usados", "total_cuenta", "otros", "pct", "pct_fabrica", "videos_restantes", "admin_error")})

print("\nEl plan, deducido del saldo (Cartesia no tiene forma de decir cuál es)")
print("  la petición del saldo:", saldo, "· créditos que quedan:", co.cartesia_admin.get("quedan"))
print("  14.000 gastados + 86.000 que quedan = 100.000 →", json.dumps({k: r.get(k) for k in ("plan", "nombre", "auto", "detectado", "quedan")}, ensure_ascii=False))
casos = [("un plan Pro recién empezado", 20_000, 80_000, "pro"), ("un Pro casi gastado", 95_000, 5_000, "pro"),
         ("un Startup", 250_000, 1_000_000, "startup"), ("un Scale", 1_000_000, 7_000_000, "scale"),
         ("una suma que no se parece a ningún plan", 300_000, 300_000, None), ("sin saldo (no se pudo leer)", 50_000, None, None),
         ("sin clave de administración", None, None, None)]
for nombre, gastado, quedan, espera in casos:
    sale = costes.deduce_plan_cartesia(gastado, quedan)
    print(("  ✓ " if sale == espera else "  ✗ ") + f"{nombre}: → {sale}" + ("" if sale == espera else f"  (se esperaba {espera})"))
    if sale != espera:
        fallos.append(nombre)
costes.AJUSTES.d["cartesia"] = {"plan": "startup"}      # elegido a mano: manda sobre lo deducido
elegido = co.plan_cartesia()
print(("  ✓ " if elegido["clave"] == "startup" and not elegido["auto"] else "  ✗ ") + "si lo eliges a mano, manda eso: " + elegido["clave"])
if elegido["clave"] != "startup":
    fallos.append("el plan elegido a mano manda")
costes.AJUSTES.d["cartesia"] = {"plan": "auto"}
os.environ["CARTESIA_ADMIN_KEY"] = "sk_car_admin_mala"
co._lee_cartesia()
print("con una clave que Cartesia no acepta:", co.cartesia_admin)
srv.shutdown()
print("\n" + ("TODO BIEN" if not fallos else f"{len(fallos)} FALLOS: " + "; ".join(fallos)))
sys.exit(1 if fallos else 0)
