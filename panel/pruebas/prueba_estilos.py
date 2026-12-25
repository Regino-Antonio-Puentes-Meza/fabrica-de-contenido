"""    python panel/pruebas/prueba_estilos.py

Los colores del panel (panel/web/app.css y lo que pinta app.js): que todos salen de los tokens de :root, que el modo
claro define cada color que define el oscuro, que cada var(--x) usada existe, que no ha vuelto la identidad de antes (el
rojo y los grises de YouTube, el logo de botón de play), y que tema.js se carga antes que app.js (sin parpadeo). Sin red."""
import re
import sys
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "web"
sys.stdout.reconfigure(encoding="utf-8")
fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


css = (WEB / "app.css").read_text(encoding="utf-8")
js = (WEB / "app.js").read_text(encoding="utf-8") + "".join(f.read_text(encoding="utf-8") for f in (WEB / "vistas").glob("*.mjs"))
oscuro = re.search(r":root \{(.*?)\n\}", css, re.S)
claro = re.search(r':root\[data-tema="claro"\] \{(.*?)\n\}', css, re.S)
comprueba("hay un bloque de tokens del modo oscuro y otro del claro", bool(oscuro and claro))
if oscuro and claro:
    def nombres(bloque: str) -> set[str]:
        return set(re.findall(r"(--[a-z0-9-]+)\s*:", bloque))
    no, nc = nombres(oscuro.group(1)), nombres(claro.group(1))
    # lo que no cambia entre modos (medidas, letras, los nombres de antes que apuntan a otros tokens) no hace falta repetirlo
    iguales = {"--r", "--r2", "--sans", "--display", "--nav", "--amber", "--amber2", "--coral", "--violet", "--blue", "--green",
               "--yellow", "--red"}
    faltan = sorted(no - nc - iguales)
    comprueba("el modo claro define cada color del oscuro", not faltan, faltan)
    # también las que se definen dentro de una regla o desde el JS (las de las animaciones: --ang, --mx…)
    definidos = no | nc | set(re.findall(r"(--[a-z0-9-]+)\s*:", css)) | set(re.findall(r"[\"'`](--[a-z0-9-]+)[\"'`:]", js))
    usados = set(re.findall(r"var\((--[a-z0-9-]+)", css + js))
    sin = sorted(usados - definidos - {"--alto-top", "--i", "--k", "--col"})
    comprueba("cada var(--…) que se usa está definida", not sin, sin)
fuera = css[css.index('}', claro.end()) if claro else 0:] if claro else css
viejos = [c for c in ("#ff0033", "#ff2d78", "#ff3355", "255,51,85", "255,0,51", "#0f0f0f", "#181818", "#212121", "#a855f7", "155,107,255")
          if c in fuera or c in js]
comprueba("no queda el rojo ni los grises de YouTube, ni el violeta de antes (en app.css ni en app.js)", not viejos, viejos)
sueltos = []
for sel, cuerpo in re.findall(r"([^{}]+)\{([^{}]*)\}", fuera):
    if re.search(r"\.reproductor|\.rep-|\.pantalla|\.miniatura|\.hojas|\.puntos|\.capa\b|\.vacia|\bvideo\b", sel):
        continue                                    # va sobre el negro del vídeo en los dos modos
    for decl in cuerpo.split(";"):
        prop = decl.split(":", 1)[0].strip()
        if prop in ("box-shadow", "text-shadow", "filter") or "mask" in prop:
            continue
        for c in re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(\s*\d", decl):
            if c.lower() not in ("#000", "#fff"):     # #000 en las máscaras; #fff, sobre el vídeo
                sueltos.append(f"{sel.strip()[:40]} · {decl.strip()[:60]}")
comprueba("fuera de los tokens, ningún color escrito a mano (salvo sombras, máscaras y lo del vídeo)", not sueltos, sueltos[:8])
html = (WEB / "index.html").read_text(encoding="utf-8")
comprueba("tema.js se carga en <head>, sin defer y antes que app.js", '<script src="/tema.js"></script>' in html
          and html.index("/tema.js") < html.index("/app.js") < html.index("</head>"))
logo = (WEB / "logo.svg").read_text(encoding="utf-8")
comprueba("el logo es el engranaje con la chispa, con el degradado ámbar", "#f5a524" in logo and "evenodd" in logo and "#ff0033" not in logo)
comprueba("y el símbolo del sprite usa el color del texto sobre el acento (currentColor)",
          bool(re.search(r'<symbol id="i-logo"[^>]*>.*?currentColor.*?</symbol>', html, re.S)))
comprueba("los iconos de la app están (192, 512, Apple, el recortable y el de las notificaciones)",
          all((WEB / f).is_file() and (WEB / f).stat().st_size > 500 for f in
              ("icono-192.png", "icono-512.png", "icono-apple.png", "icono-mascara-512.png", "insignia.png")))
for f, que in (("vendor/preact.mjs", "Permission is hereby granted"), ("vendor/hooks.mjs", "Permission is hereby granted"),
               ("vendor/htm.mjs", "Apache License")):
    comprueba(f"{f} lleva su licencia dentro (la de lo que se usa no se quita)", que in (WEB / f).read_text(encoding="utf-8")[:12000])

print("\n" + ("TODO BIEN" if not fallos else f"{len(fallos)} FALLOS: " + "; ".join(fallos)))
sys.exit(1 if fallos else 0)
