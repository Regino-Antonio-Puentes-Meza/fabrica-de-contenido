"""    python panel/pruebas/prueba_librerias.py

Las librerías de JavaScript del panel (Preact y htm, en panel/web/vendor/) y las vistas en módulos: que lo que hay es lo
apuntado en VERSIONES.json, que el arreglo de imports de librerias.py hace lo que dice (sin red: con paquetes de mentira), y
que el panel de verdad sirve los módulos como JavaScript, con su política de seguridad, y nada fuera de sus dos carpetas."""
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

PANEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PANEL))
sys.stdout.reconfigure(encoding="utf-8")

import librerias  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


# -- lo commiteado
comprueba("las librerías son las apuntadas en VERSIONES.json", not librerias.comprueba(), librerias.comprueba())
apunte = json.loads(librerias.APUNTE.read_text(encoding="utf-8"))
comprueba("están Preact y htm, con su versión y la huella del registro",
          set(apunte["paquetes"]) == {"preact", "htm"} and all(i["integridad"].startswith("sha512-") for i in apunte["paquetes"].values()))
comprueba("cada fichero lleva su licencia entera al principio, y ya no hay ficheros LICENCIA aparte",
          all((librerias.VENDOR / f).read_text(encoding="utf-8").startswith(f"/*! {p} ") and "Permission is hereby granted" in
              (librerias.VENDOR / f).read_text(encoding="utf-8") or "Apache License" in (librerias.VENDOR / f).read_text(encoding="utf-8")
              for p, i in apunte["paquetes"].items() for f in i["ficheros"]) and not list(librerias.VENDOR.glob("LICENCIA-*")))
for f in sorted(librerias.VENDOR.glob("*.mjs")):
    t = f.read_text(encoding="utf-8")
    comprueba(f"{f.name}: sin imports por nombre de paquete ni mapa de fuentes",
              not re.search(r"""\b(from|import)\s*["'](?![./])""", t) and "sourceMappingURL" not in t)

# -- comprueba() se da cuenta de un cambio a mano (en una copia)
copia = Path(tempfile.mkdtemp(prefix="fabrica-vendor-"))
try:
    shutil.copytree(librerias.VENDOR, copia / "vendor")
    real, librerias.VENDOR, librerias.APUNTE = (librerias.VENDOR, librerias.APUNTE), copia / "vendor", copia / "vendor" / "VERSIONES.json"
    (copia / "vendor" / "htm.mjs").write_text("export default 1;\n", encoding="utf-8")
    m = librerias.comprueba()
    comprueba("un fichero cambiado a mano se dice", len(m) == 1 and "htm.mjs" in m[0], m)
    (copia / "vendor" / "hooks.mjs").unlink()
    comprueba("y uno que falta, también", any("falta hooks.mjs" in x for x in librerias.comprueba()), librerias.comprueba())
    librerias.APUNTE.unlink()
    comprueba("sin VERSIONES.json no se da nada por bueno", librerias.comprueba() != [])
finally:
    librerias.VENDOR, librerias.APUNTE = real
    shutil.rmtree(copia, ignore_errors=True)

# -- el arreglo de imports y la búsqueda del módulo ES (sin red)
t = librerias._limpia('import{options as n}from"preact";import x from \'preact\';export{a};\n//# sourceMappingURL=hooks.mjs.map\n')
comprueba("los imports de «preact» pasan a ./preact.mjs, con comillas dobles y simples",
          'from"./preact.mjs"' in t and "from './preact.mjs'" in t, t)
comprueba("y se va el mapa de fuentes", "sourceMappingURL" not in t, t)
comprueba("lo que no es «preact» no se toca", librerias._limpia('import a from"preact-x";') == 'import a from"preact-x";')
ficha = {"name": "p", "version": "11.0.0", "exports": {".": {"types": "x.d.ts", "browser": "./dist/p.module.js", "default": "./dist/p.mjs"},
                                                        "./hooks": {"import": {"types": "t", "default": "./hooks/dist/h.mjs"}}}}
comprueba("el módulo ES se lee del exports del paquete (el del navegador primero)",
          librerias._modulo_es(ficha, ".") == "package/dist/p.module.js", librerias._modulo_es(ficha, "."))
comprueba("también con condiciones anidadas", librerias._modulo_es(ficha, "./hooks") == "package/hooks/dist/h.mjs")
comprueba("sin exports, del campo module", librerias._modulo_es({"name": "q", "version": "1.0.0", "module": "dist/q.js"}, ".") == "package/dist/q.js")
try:
    librerias._modulo_es({"name": "q", "version": "1.0.0", "exports": {}}, "./hooks")
    comprueba("sin módulo ES, para y lo dice", False)
except SystemExit as e:
    comprueba("sin módulo ES, para y lo dice", "./hooks" in str(e), e)

# -- el panel de verdad
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    puerto = s.getsockname()[1]
datos = tempfile.mkdtemp(prefix="fabrica-librerias-")
p = subprocess.Popen([sys.executable, str(PANEL / "servidor.py"), "--puerto", str(puerto), "--datos", datos],
                     env={**os.environ, "PYTHONUTF8": "1"}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                     encoding="utf-8", errors="replace")
base = f"http://127.0.0.1:{puerto}"


def pide(ruta: str) -> tuple[int, dict, bytes]:
    try:
        with urllib.request.urlopen(base + ruta, timeout=20) as x:
            return x.status, dict(x.headers), x.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), b""


try:
    for _ in range(100):
        try:
            pide("/api/sesion")
            break
        except Exception:
            time.sleep(0.2)
    for ruta in ("/vendor/preact.mjs", "/vendor/hooks.mjs", "/vendor/htm.mjs", "/vistas/base.mjs"):
        c, cab, cuerpo = pide(ruta)
        comprueba(f"{ruta}: se sirve como JavaScript, con la política de seguridad y sin caché vieja",
                  c == 200 and cab.get("Content-Type", "").startswith("text/javascript") and "script-src 'self'" in cab.get("Content-Security-Policy", "")
                  and cab.get("Cache-Control") == "no-cache" and len(cuerpo) > 100, (c, cab.get("Content-Type"), cab.get("Cache-Control")))
    c, _, cuerpo = pide("/vendor/preact.mjs")
    comprueba("y es el fichero commiteado, byte a byte", cuerpo == (librerias.VENDOR / "preact.mjs").read_bytes())
    for ruta in ("/vendor/../servidor.py", "/vendor/%2e%2e/servidor.py", "/vendor/VERSIONES.json", "/vendor/htm.txt",
                 "/vistas/nada.mjs", "/vistas/sub/base.mjs", "/vendor/Preact.mjs"):
        c, _, cuerpo = pide(ruta)                   # sin sesión, lo que no es un estático pide entrar (401); con ella, no existe
        comprueba(f"{ruta}: no se sirve", c in (401, 404) and b"import" not in cuerpo and b"Apache" not in cuerpo, c)
    c, _, cuerpo = pide("/app.js")
    comprueba("app.js sigue saliendo y conoce las vistas en módulos", c == 200 and b"const MODULOS" in cuerpo and b"/vistas/" in cuerpo)
finally:
    p.terminate()
    try:
        p.wait(timeout=10)
    except subprocess.TimeoutExpired:
        p.kill()
    shutil.rmtree(datos, ignore_errors=True)

# -- la versión del código cuenta los módulos: cambiar uno recarga las pantallas abiertas
# (en otro proceso y con datos de usar y tirar: importar el servidor monta sus objetos)
def codigo() -> str:
    d = tempfile.mkdtemp(prefix="fabrica-codigo-")
    try:
        return subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import servidor; print(servidor.codigo())",
                               str(PANEL)], env={**os.environ, "NOCTURNO_DATOS": d, "PYTHONUTF8": "1"}, capture_output=True,
                              text=True, timeout=60).stdout.strip().splitlines()[-1]
    finally:
        shutil.rmtree(d, ignore_errors=True)


if not (PANEL.parent / "VERSION").is_file():
    b = max((f for d in ("vistas", "vendor") for f in (PANEL / "web" / d).glob("*.mjs")), key=lambda f: f.stat().st_mtime)   # el más nuevo
    st = b.stat()
    antes = codigo()
    try:
        os.utime(b, (st.st_atime, st.st_mtime + 5))
        despues = codigo()
        comprueba("cambiar un módulo cambia la versión del código", despues != antes, (antes, despues))
    finally:
        os.utime(b, (st.st_atime, st.st_mtime))
    comprueba("y al dejarlo como estaba, vuelve", codigo() == antes)

print("\n" + ("TODO BIEN" if not fallos else f"{len(fallos)} FALLOS: " + "; ".join(fallos)))
sys.exit(1 if fallos else 0)
