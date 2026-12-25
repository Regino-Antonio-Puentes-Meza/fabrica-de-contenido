"""    python panel/pruebas/prueba_ayuda.py

La ayuda del panel (panel/ayuda.py y panel/ayuda/*.md): que cada página sale entera, que cada marca encuentra lo que cita
(si alguien renombra una sección de la biblia o del motor, esta prueba falla y dice cuál), que cada opción de
Configuración tiene su sitio en la ayuda, que el HTML de un markdown no pasa tal cual, que no se puede citar un fichero
de fuera, y que el servidor la sirve. Sin red."""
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
sys.stdout.reconfigure(encoding="utf-8")
DATOS = Path(tempfile.mkdtemp(prefix="fabrica-ayuda-"))
os.environ["NOCTURNO_DATOS"] = str(DATOS)              # importar el panel no escribe en sus datos de verdad
sys.path.insert(0, str(PANEL))
import ayuda  # noqa: E402
import esquema  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


try:
    paginas = ayuda.paginas()
    comprueba("hay páginas, en su orden, cada una con su título", len(paginas) >= 8 and paginas[0]["id"] == "empezar"
              and all(p["titulo"] for p in paginas), [p["id"] for p in paginas])
    todas = {}
    for p in paginas:
        pg = ayuda.pagina(p["id"])
        todas[p["id"]] = pg
        comprueba(f"«{p['titulo']}»: todas sus marcas encuentran lo que citan", pg and not pg["fallos"], pg and pg["fallos"])
        comprueba(f"«{p['titulo']}»: no queda ninguna marca sin poner", pg and "{{" not in pg["html"] and "}}" not in pg["html"])
    conf = todas.get("configuracion", {}).get("html", "")
    faltan = [c["ruta"] for c in esquema.campos() if f'id="campo-{ayuda.ancla(c["ruta"])}"' not in conf]
    comprueba("cada opción de Configuración tiene su sitio en la ayuda (los «?» llevan ahí)", not faltan, faltan)
    comprueba("y con la ayuda que da el propio campo (sin escribirla dos veces)",
              all(c["ayuda"].split(".")[0][:40] in conf.replace("&#x27;", "'") for c in esquema.campos()[:5]))
    fmt = todas.get("formatos", {}).get("html", "")
    comprueba("la página de formatos trae los cinco formatos y la sección de la biblia que cita",
              all(f["nombre"] in fmt for f in esquema._catalogos()["formatos"].values()) and "De <code>formato/BIBLIA.md</code>" in fmt)

    # -- lo que no se cuela
    h, _ = ayuda.a_html("# Título\n\nUn <script>alert(1)</script> y [un enlace](javascript:alert(1)) y [otro](https://ejemplo.org).\n")
    comprueba("el HTML de un markdown sale escapado", "<script>" not in h and "&lt;script&gt;" in h, h)
    comprueba("un enlace que no es https ni del panel no sale como enlace", 'href="javascript' not in h, h)
    comprueba("uno https se abre aparte, sin pasar quién lo abre", 'href="https://ejemplo.org" target="_blank" rel="noopener noreferrer"' in h, h)
    f = []
    ayuda.expande("{{../../etc/passwd.md § x}}\n{{panel/servidor.md § x}}\n{{formato/BIBLIA.md § Una sección que no existe}}\n{{cosa rara}}", f)
    comprueba("no se cita un fichero de fuera, ni uno que no existe, ni una sección que no está; y se dice", len(f) == 4, f)
    md = ayuda.expande("{{formato/BIBLIA.md § 5.5}}", [])
    comprueba("una sección citada baja de nivel para encajar (### en la página)", md.startswith("### 5.5"), md[:60])
    h, s = ayuda.a_html("## Uno\n\n## Uno\n\n|no es tabla\n\n- a{#mi-ancla}: b\n")
    comprueba("dos títulos iguales, dos anclas distintas; una línea con «|» suelta no se cuelga", [x["id"] for x in s] == ["uno", "uno-2"]
              and "<p>|no es tabla</p>" in h and 'id="mi-ancla"' in h, (s, h))
    r = ayuda.busca("tope")
    comprueba("el buscador encuentra «tope» y dice en qué sección", r and all(x["id"] and x["seccion"] for x in r), r[:2])
    comprueba("y sin tildes también («programacion»)", any(x["id"] == "configuracion" for x in ayuda.busca("programacion")))
    comprueba("ids raros no abren nada", ayuda.pagina("../ajustes") is None and ayuda.pagina("") is None)

    # -- el servidor
    with socket.socket() as so:
        so.bind(("127.0.0.1", 0))
        puerto = so.getsockname()[1]
    p = subprocess.Popen([sys.executable, str(PANEL / "servidor.py"), "--puerto", str(puerto), "--datos", str(DATOS / "panel")],
                         env={**os.environ, "PYTHONUTF8": "1"}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    base, galleta = f"http://127.0.0.1:{puerto}", ""

    def pide(ruta, cuerpo=None):
        global galleta
        cab = {"X-Nocturno": "1", "Content-Type": "application/json", "Cookie": galleta}
        r = urllib.request.Request(base + ruta, data=json.dumps(cuerpo).encode() if cuerpo is not None else None, headers=cab,
                                   method="POST" if cuerpo is not None else "GET")
        try:
            with urllib.request.urlopen(r, timeout=30) as x:
                galleta = (x.headers.get("Set-Cookie") or "").split(";")[0] or galleta
                return x.status, json.loads(x.read().decode() or "{}")
        except urllib.error.HTTPError as e:
            return e.code, {}
    try:
        for _ in range(100):
            try:
                pide("/api/sesion")
                break
            except Exception:
                time.sleep(0.2)
        c, _ = pide("/api/ayuda")
        comprueba("sin sesión, la ayuda no se sirve", c == 401, c)
        pide("/api/alta", {"clave": "clave-de-prueba-local"})
        c, d = pide("/api/ayuda")
        comprueba("con sesión, el índice", c == 200 and len(d.get("paginas") or []) == len(paginas), c)
        c, d = pide("/api/ayuda/configuracion")
        comprueba("una página, en HTML y con sus secciones", c == 200 and "<h2" in d.get("html", "") and d.get("secciones"), c)
        c, d = pide("/api/ayuda?q=" + urllib.parse.quote("máquinas"))
        comprueba("la búsqueda, por el servidor", c == 200 and d.get("resultados"), d)
        c, _ = pide("/api/ayuda/no-existe")
        comprueba("una página que no existe, 404", c == 404, c)
    finally:
        p.terminate()
        try:
            p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            p.kill()
finally:
    shutil.rmtree(DATOS, ignore_errors=True)

print("\n" + ("TODO BIEN" if not fallos else f"{len(fallos)} FALLOS: " + "; ".join(fallos)))
sys.exit(1 if fallos else 0)
