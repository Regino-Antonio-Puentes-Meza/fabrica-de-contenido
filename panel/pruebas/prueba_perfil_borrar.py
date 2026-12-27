"""    python panel/pruebas/prueba_perfil_borrar.py

Eliminar un perfil (la acción nueva del panel) y la carpeta donde se guardan los vídeos: que se borra de verdad, que el
principal no se puede borrar, que uno que no existe da error, que los vídeos que ese perfil ya hizo no se tocan, y que el
panel dice en qué carpeta están. Sin red y sin Claude."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ORIGEN = Path(__file__).resolve().parents[2]
sys.stdout.reconfigure(encoding="utf-8")
fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


T = Path(tempfile.mkdtemp(prefix="fabrica-perfil-"))
R = T / "fabrica"
shutil.copytree(ORIGEN, R, ignore=shutil.ignore_patterns(".git", "videos", "node_modules", "datos", "__pycache__", "sonidos", "biblioteca"))
HOME = T / "home"
HOME.mkdir()
ENV = {**os.environ, "HOME": str(HOME), "USERPROFILE": str(HOME), "PYTHONUTF8": "1", "FABRICA_SIN_MAQUINAS": "1",
       "NOCTURNO_DATOS": str(T / "datos")}


def en_panel(codigo: str) -> str:
    r = subprocess.run([sys.executable, "-c", "import sys, json; sys.path.insert(0, 'panel'); sys.path.insert(0, 'herramientas')\n" + codigo],
                       cwd=R, env=ENV, capture_output=True, text=True, encoding="utf-8", timeout=120)
    return ("ERROR " + r.stderr[-900:]) if r.returncode else r.stdout.strip()


try:
    r = en_panel("""import perfiles
P = perfiles.Perfiles()
uno = P.guarda(None, {"nombre": "Canal de pruebas"})
dos = P.duplica(uno["id"])
P.elimina(uno["id"])
quedan = [p["id"] for p in P.lista(con_archivados=True)]
fuera = [x.name for x in (P._ruta(uno["id"]).parent).glob("*.json")]
def falla(fn):
    try:
        fn(); return ""
    except perfiles.ErrorPerfil as e:
        return str(e)
print(json.dumps({"borrado": uno["id"] not in quedan, "el_otro_sigue": dos["id"] in quedan, "ficheros": sorted(fuera),
                  "principal": falla(lambda: P.elimina("principal")), "inventado": falla(lambda: P.elimina("no-existe"))}))""")
    d = json.loads(r) if r.startswith("{") else {}
    comprueba("un perfil se elimina de verdad: desaparece de la lista y su fichero se borra",
              d.get("borrado") and len(d.get("ficheros") or []) == 2, d)
    comprueba("los demás perfiles siguen ahí", d.get("el_otro_sigue"), d)
    comprueba("el principal no se puede eliminar", "principal" in (d.get("principal") or "").lower(), d.get("principal"))
    comprueba("uno que no existe da un error claro, no una traza", "no existe" in (d.get("inventado") or "").lower(), d.get("inventado"))

    # los vídeos que hizo ese perfil no se tocan: cada uno guarda su propia copia de lo que el perfil decía
    r = en_panel("""import perfiles
P = perfiles.Perfiles()
uno = P.guarda(None, {"nombre": "Para un vídeo"})
foto = perfiles.instantanea(uno)
P.elimina(uno["id"])
print(json.dumps({"nombre_en_la_foto": (foto.get("perfil") or {}).get("nombre") or foto.get("nombre"), "claves": sorted(foto)[:6]}))""")
    d = json.loads(r) if r.startswith("{") else {}
    comprueba("la copia que se guarda con cada vídeo sigue valiendo después de borrar el perfil", bool(d.get("claves")), d)

    # la carpeta de los vídeos, la que el panel enseña en Ajustes
    r = en_panel("""import nucleo
print(json.dumps({"ruta": str(nucleo.VIDEOS.resolve()), "acaba_en_videos": nucleo.VIDEOS.name == "videos"}))""")
    d = json.loads(r) if r.startswith("{") else {}
    comprueba("la carpeta de los vídeos es `videos/` junto al código (en la VPS, un enlace a datos/videos)",
              d.get("acaba_en_videos") and str(R) in (d.get("ruta") or ""), d)

    ins = (R / "panel" / "instalar.sh").read_text(encoding="utf-8")
    comprueba("el instalador deja elegir esa carpeta con NOCTURNO_VIDEOS y la enlaza",
              "NOCTURNO_VIDEOS" in ins and '${VIDEOS_DIR:-$RAIZ/datos/videos}" "$RAIZ/app/videos"' in ins)
    comprueba("y una ruta que no sea absoluta se rechaza", 'tiene que ser una ruta absoluta' in ins)
finally:
    shutil.rmtree(T, ignore_errors=True)

print("\n" + ("TODO BIEN" if not fallos else f"{len(fallos)} FALLOS: " + "; ".join(fallos)))
sys.exit(1 if fallos else 0)
