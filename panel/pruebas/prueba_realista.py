"""    python panel/pruebas/prueba_realista.py

El «3D realista» de punta a punta: de la voz grabada al vídeo mudo con sus subtítulos (`herramientas/realista.py`), el render que se deja pedido entre dos
sesiones del director (`fabrica.py`), el permiso para alquilar que se da en el panel, y varias máquinas pintando a la vez (`cuadrilla.py`, `manos.py pinta`
y la receta `blender.sh`), con una que se apaga a mitad, otra que pinta mal y otra sin tarjeta; y el proveedor `blender` de integraciones/. Corre todo de verdad menos lo de fuera: Blender
(blender_falso.py), vast.ai (vast_falso.py), Claude (director_falso.py) y el Chrome de los subtítulos. No gasta, no alquila y no usa la red.

Cada fotograma de mentira es de un color que dice de qué acto es y cuál, así que en el vídeo acabado se ve si está cada uno en su sitio."""
from __future__ import annotations

import itertools
import json
import math
import os
import re
import runpy
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import time
import types
import urllib.error
import urllib.request
import wave
from pathlib import Path

ORIGEN = Path(__file__).resolve().parents[2]
sys.stdout.reconfigure(encoding="utf-8")
T = Path(tempfile.mkdtemp(prefix="fabrica-realista-"))
R = T / "fabrica"
shutil.copytree(ORIGEN, R, ignore=shutil.ignore_patterns(".git", "videos", "node_modules", "datos", "__pycache__", "sonidos", "biblioteca", "claves.env"))
sys.path[:0] = [str(R / "panel" / "pruebas"), str(R / "panel"), str(R / "herramientas")]
import blender_falso  # noqa: E402
import director_falso  # noqa: E402
from vast_falso import OFERTA, Vast  # noqa: E402

for c in ("home", "piezas", "libreria", "libreria-2", "cuenta", "bin"):
    (T / c).mkdir()
# el Chrome de los subtítulos: una imagen por grupo de palabras, transparente y con una raya blanca donde iría el texto
(T / "bin" / "npx").write_text(f"""#!{sys.executable}
import json, pathlib, sys
sys.path.insert(0, {str(R / "panel" / "pruebas")!r}); import blender_falso
d, n = json.load(open("datos.json")), len(json.load(open("grupos.json"))); pathlib.Path("sale").mkdir()
for i in range(n): pathlib.Path(f"sale/{{i:04d}}.png").write_bytes(blender_falso.png(d["ancho"], d["alto"], (0, 0, 0, 0), (int(d["alto"] * .67), int(d["alto"] * .73))))
""", encoding="utf-8")
(T / "bin" / "npx").chmod(0o755)
ENV = {**os.environ, "HOME": str(T / "home"), "USERPROFILE": str(T / "home"), "NOCTURNO_DATOS": str(T / "datos"), "FABRICA_CACHE": str(T / "cache"),
       "FABRICA_BLENDER": str(blender_falso.pon(T / "blender")), "FABRICA_PIEZAS": str(T / "piezas"), "FABRICA_LIBRERIA": str(T / "libreria"),
       "FABRICA_CLAUDE_BIN": str(director_falso.pon(T / "claude")), "FABRICA_SIN_MAQUINAS": "1", "FABRICA_SIN_ANALISTA": "1", "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1",
       "PATH": f"{T / 'bin'}{os.pathsep}{os.environ['PATH']}"}
for k in ("VAST_API_KEY", "FABRICA_PINTA_LUEGO"):
    ENV.pop(k, None)
fallos: list[str] = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""), flush=True)
    if not ok:
        fallos.append(que)


def lee(f: Path, defecto=None):
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defecto


def escribe(f: Path, d) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(d if isinstance(d, str) else json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


# ---- un vídeo de cuatro segundos y medio: Key y Regi, dos actos
DICE = [("¡Regi!", 0.0, 0.4, "key"), ("¿Vienes?", 0.5, 1.1, "key"), ("Ya", 1.3, 1.5, "regi"), ("voy.", 1.5, 1.9, "regi"), ("Corre,", 2.3, 2.6, "key"), ("que", 2.6, 2.7, "key"),
        ("cierran.", 2.7, 3.3, "key"), ("¡Espera!", 3.5, 4.1, "regi")]
TIENDA = """from platos import esquina


def haz(ob):
    esquina.haz(ob)
    key, regi = ob.persona("key"), ob.persona("regi")
    key.mueve([("espera", {})], (-0.4, 0), 30)
    ob.planos((0, "conjunto"), ("p2", "medio", regi))
"""
CALLE = {"escenario": {"tipo": "via"}, "personajes": [{"personaje_id": "key", "posicion": [-0.5, 0, 0], "gestos": [["señala", "p6", 0.6]]}, {"personaje_id": "regi", "posicion": [0.5, 0, 0]}],
         "camara": {"planos": [{"de": 0, "plano": "conjunto"}, {"de": "p7-0.1", "plano": "medio", "a": "regi"}]}}


def video(n: str, **encargo) -> Path:
    v = R / "videos" / n
    escribe(v / "encargo.json", {"esquema": 2, "nombre": n, "idioma": "es-MX", "idioma_nombre": "español de México", "nicho": "prueba", "idea": "una prueba", "fuente_url": "",
                                 "fuente_fichero": "", "formato": {"clave": "libre", "ancho": 360, "alto": 640}, "duracion_objetivo": 5, "duracion_max": 8,
                                 "contenido": {"tipo": "historia"}, "tono": {"clave": "jugueton"}, "voz": "", "estilo": "realista", "modelo": "claude-opus-5-5", "plataformas": [],
                                 "voces": {"modo": "dialogo", "narrador": "", "reparto": [{"personaje": "Key", "voz": ""}, {"personaje": "Regi", "voz": ""}]}, "creado": "2026-12-28 12:00", **encargo})
    pon_voz(v, DICE)
    escribe(v / "guion.txt", "[KEY · sorpresa] ¡Regi! ¿Vienes? [REGI] Ya voy. [KEY] Corre, que cierran. [REGI] ¡Espera!")
    for f in ("investigacion.md", "guion.md", "planos.md"):
        escribe(v / f, "# hecho\n")
    escribe(v / "escena" / "historia.json", {"actos": [{"acto": "tienda", "de": 0}, {"acto": "calle", "de": "p4-0.1"}]})
    escribe(v / "escena" / "reparto.json", {"key": {"principal": "key"}, "regi": {"principal": "regi"}})
    escribe(v / "escena" / "platos" / "esquina.py", "def haz(ob):\n    pass\n")
    escribe(v / "escena" / "actos" / "tienda.py", TIENDA)
    escribe(v / "escena" / "actos" / "calle.json", CALLE)
    return v


def pon_voz(v: Path, dice: list) -> None:
    escribe(v / "voz" / "palabras.json", [{"i": i, "texto": t, "ini": a, "fin": b, "quien": q} for i, (t, a, b, q) in enumerate(dice)])
    turnos = [(q, l[0][0], l[-1][0]) for q, g in itertools.groupby(enumerate(dice), lambda x: x[1][3]) for l in [list(g)]]
    escribe(v / "voz" / "turnos.json", {"personajes": {}, "turnos": [{"personaje": q, "desde": a, "hasta": b, "ini": dice[a][1], "fin": dice[b][2]} for q, a, b in turnos],
                                        "emociones": [{"personaje": "key", "emocion": "sorpresa", "t": "p0", "hasta": "p1f", "cara": "sorpresa"}]})
    escribe(v / "voz" / "voz.json", {"duracion": dice[-1][2], "idioma": "es-MX"})
    with wave.open(str(v / "voz" / "voz.wav"), "wb") as w:
        w.setparams((1, 2, 8000, 0, "NONE", ""))
        w.writeframes(b"\0\0" * int(8000 * dice[-1][2]))


OIIO = '''"""El OpenImageIO que trae Blender, de mentira y con ffmpeg: lo justo para recetas/envia.py."""
import os, subprocess
UINT8 = "uint8"


class ImageBuf:
    nchannels = 3

    def __init__(self, f):
        self.f = f

    def specmod(self):
        return self

    def attribute(self, que, cual):
        self.como = cual

    def write(self, sale, tipo):
        with open(os.environ["TRABAJO"] + "/../webp.txt", "a") as g:
            g.write(self.como + "\\n")
        return subprocess.run(["ffmpeg", "-v", "error", "-i", self.f, "-c:v", "libwebp", "-lossless", "1", "-compression_level", "0", sale]).returncode == 0
'''


def corre(*a, espera: float = 120, **env) -> subprocess.CompletedProcess:
    r = subprocess.run([sys.executable, *map(str, a)], cwd=R, env={**ENV, **{k: str(x) for k, x in env.items()}}, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=espera)
    r.dice = r.stdout + r.stderr                                             # type: ignore[attr-defined]
    return r


def realista(*a, **k) -> subprocess.CompletedProcess:
    if "--rehacer" in a:                                       # el sello de un montaje lleva el segundo en que se hizo. Blender tarda minutos; el de mentira, una décima: dos
        time.sleep(1.05 - time.time() % 1)                     # montajes en el mismo segundo parecían el mismo, y valía la revisión del de antes (31-12-2026: fallaba a ratos)
    return corre("herramientas/realista.py", *a, **k)


def pintados(v: Path, cual: str) -> dict[str, list[int]]:
    """Los fotogramas que ha pintado Blender aquí, según su registro: {acto: [los números, por orden]}."""
    r = {}
    for a in ("tienda", "calle"):
        f = v / "renders" / "realista" / a / f"{cual}.log"
        r[a] = [int(x) for x in re.findall(r"^RUEDA (\d+) ", f.read_text(encoding="utf-8"), re.M)] if f.is_file() else []
    return r


F0 = round((DICE[4][1] - 0.1) * 30)                                          # el primer fotograma de la calle (p4-0.1)
TOTAL = round((DICE[-1][2] + 0.35) * 30)                                     # la voz y su cola, como en mezcla.py


def en_su_sitio(mp4: Path, cada: int, de: str = "") -> str:
    """¿Es cada fotograma del vídeo el que toca, y lleva el subtítulo cuando suena algo? «» si sí."""
    grupos = lee(mp4.parent / "realista" / "subtitulos" / "grupos.json") or []
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-vf", "scale=36:64:flags=neighbor", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    ancho = 36 * 64 * 3
    if len(r.stdout) != ancho * TOTAL:
        return f"{len(r.stdout) / ancho} fotogramas en vez de {TOTAL}"
    for i in range(TOTAL):
        b, (acto, n) = r.stdout[i * ancho:(i + 1) * ancho], ("tienda", i + 1) if i < F0 else ("calle", i - F0 + 1)
        quiere = blender_falso.color(acto, n - (n - 1) % cada)
        if max(abs(x - y) for x, y in zip(b[:3], quiere)) > 4:
            return f"el fotograma {i} es {tuple(b[:3])} y tenía que ser {quiere} ({acto} {n})"
        medio, t = b[(45 * 36 + 18) * 3], i / 30
        if (medio > 200) != any(g["ini"] <= t < g["hasta"] for g in grupos):
            return f"el subtítulo del fotograma {i} ({t:.2f} s) {'sobra' if medio > 200 else 'falta'}"
    return ""


def hasta_que(que, segundos: float = 60):
    fin = time.time() + segundos
    while time.time() < fin:
        if x := que():
            return x
        time.sleep(0.1)
    return None


procesos: list[subprocess.Popen] = []
try:
    print("1. Del plan de planos a los actos, antes de abrir Blender")
    v = video("charla")
    r = realista("plan", "charla")
    comprueba("los fotogramas de los actos suman los de la voz", r.returncode == 0 and f"{TOTAL} fotogramas" in r.dice and f"{F0} fotogramas" in r.dice and f"{TOTAL - F0} fotogramas" in r.dice, r.dice)
    historia, reparto = lee(v / "escena" / "historia.json"), lee(v / "escena" / "reparto.json")
    for que, f, d, dicho in (
            ("un acto sin fichero", "historia.json", {"actos": [{"acto": "tienda", "de": 0}, {"acto": "puerto", "de": "p4"}]}, "no tiene su fichero"),
            ("actos desordenados", "historia.json", {"actos": [{"acto": "tienda", "de": 0}, {"acto": "calle", "de": 0}]}, "van por orden"),
            ("una palabra que no existe", "historia.json", {"actos": [{"acto": "tienda", "de": 0}, {"acto": "calle", "de": "p40"}]}, "de p0 a p7"),
            ("un principal que no hay", "reparto.json", {**reparto, "lola": {"principal": "lola"}}, "no hay ningún personaje principal"),
            ("un historia.json roto", "historia.json", "{actos: ", "no se puede leer")):
        escribe(v / "escena" / f, d)
        r = realista("plan", "charla")
        comprueba(f"se dice y se para: {que}", r.returncode == 1 and dicho in r.dice and "Traceback" not in r.dice, r.dice[-300:])
        escribe(v / "escena" / f, historia if f == "historia.json" else reparto)

    # si la gente va en un vehículo, tiene que verse entero y en marcha
    guion, tienda = (v / "guion.txt").read_text(encoding="utf-8"), v / "escena" / "actos" / "tienda.py"
    sin = realista("plan", "charla")
    escribe(v / "guion.txt", guion + " [KEY] Corre, sube, que vamos en el tren.")
    con = realista("plan", "charla")
    escribe(tienda, TIENDA.replace('ob.planos((0, "conjunto")', 'ob.planos({"de": 0, "plano": "aerea", "a": ob.marcha("tren"), "llega": [key]}, ("p1", "conjunto")'))
    ya = realista("plan", "charla")
    comprueba("si van en un tren y ningún plano lo enseña entero, se avisa; con su toma aérea, o si no van en nada, no", "(tren)" in con.dice and con.returncode == 0 and "toma aérea" not in sin.dice + ya.dice and ya.returncode == 0, (sin.dice, con.dice, ya.dice))
    escribe(v / "guion.txt", guion)
    escribe(tienda, TIENDA)
    import vehiculos  # noqa: E402
    dice = {"unos trabajadores en el tren y se los coge la lluvia": "tren", "subidos a un vagón de carga": "tren", "viajan en autobús": "autobus", "se suben al barco": "barco", "va en coche": "carro", "ve pasar un coche": "", "hay un tren de lavado": "", "en la calle": ""}
    comprueba("se distingue ir en un vehículo de nombrarlo de paso", {t: vehiculos.van_en(t) for t in dice} == dice, {t: vehiculos.van_en(t) for t in dice})
    comprueba("de cada vehículo se sabe por dónde va y a qué velocidad, y se le encuentra por cualquiera de sus nombres", all(x["por"] in vehiculos.POR and 0 < x["vel"] < 300 and all(vehiculos.busca(p) == k for p in x["dice"].split()) for k, x in vehiculos.VEHICULOS.items()))

    # los principales son de quien los elige: en un vídeo sin ninguno, «key» es un nombre como otro cualquiera
    encargo = lee(v / "encargo.json")
    escribe(v / "encargo.json", {**encargo, "principales": []})
    r = realista("plan", "charla")
    comprueba("si no eligieron principales, pedir uno se dice y se para", r.returncode == 1 and "este vídeo no lo lleva" in r.dice, r.dice[-300:])
    escribe(v / "escena" / "reparto.json", {"key": {"descripcion": "mujer de 40 años, pelo corto gris"}, "regi": {"descripcion": "hombre de 60 años, calvo"}})
    r = realista("plan", "charla")
    comprueba("y descritos con palabras, valen aunque se llamen igual", r.returncode == 0, r.dice[-300:])
    escribe(v / "escena" / "reparto.json", reparto)
    escribe(v / "encargo.json", encargo)

    # los ejemplos de la guía, tal como están escritos: quien los copie tiene que poder empezar con ellos
    guia, w = (R / ".claude" / "skills" / "estilo-realista" / "SKILL.md").read_text(encoding="utf-8"), video("guia")
    shutil.rmtree(w / "escena")
    for leng, c in re.findall(r"```(python|json)\n(.*?)```", guia, re.S):
        escribe(w / "escena" / (re.match(r'"""(\S+)', c).group(1) if leng == "python" else "historia.json" if '"actos"' in c else "actos/calle.json" if '"escenario"' in c else "reparto.json"), c)
    pon_voz(w, [(f"palabra{i}", i * 0.3, i * 0.3 + 0.25, "key" if i // 5 % 2 == 0 else "regi") for i in range(30)])
    r = realista("plan", "guia")
    comprueba("los ejemplos de la guía cuadran, tal como están escritos", r.returncode == 0 and "plaza (py)" in r.dice and "calle (json)" in r.dice, r.dice[-600:])
    r = realista("valida", "Una niña coge un cubo con asa y se lo da a su padre")
    comprueba("una frase suelta se valida antes de montar nada, y sale con lo que pide", r.returncode == 0 and "cubo" in r.dice and "padre" in r.dice, r.dice[-600:])
    r = realista("valida", "Un hombre vuela en alfombra por el laberinto de cristal")
    comprueba("si algo no se entiende, se dice qué, y se sabe por la salida", r.returncode == 1 and "alfombra" in r.dice, r.dice[-600:])
    r = realista("valida", "guia")
    comprueba("y de un vídeo, cada acto que sea un JSON", r.returncode == 0 and "calle" in r.dice, r.dice[-600:])
    hecha = lambda n: corre("-c", "import sys; sys.path.insert(0, 'herramientas'); import formatos; from pathlib import Path; print(formatos.escena_hecha(Path('videos') / sys.argv[1]))", n).stdout.strip()      # noqa: E731
    comprueba("se sabe si un vídeo tiene ya su escena, también en Python y JSON", hecha("guia").endswith("reparto.json") and hecha("no-hay") == "None", (hecha("guia"), hecha("no-hay")))
    que = "import sys, json; sys.path.insert(0, 'herramientas'); import formatos; formatos.ESTILOS['realista']['disponible'] = True; print(json.dumps(formatos.estilos()))"
    con, sin = json.loads(corre("-c", que).stdout), json.loads(corre("-c", que, FABRICA_BLENDER=T / "no-hay").stdout)
    comprueba("el estilo solo se puede elegir donde hay Blender, y donde no, se dice", con["realista"]["disponible"] and not con["realista"]["falta"] and not sin["realista"]["disponible"] and "Blender" in sin["realista"]["falta"]
              and all(sin[x]["disponible"] and not sin[x]["falta"] for x in ("2d", "3d")), (con["realista"], sin["realista"]))

    print("2. Montar solo lo que cambia")
    r = realista("monta", "charla", FALSO_NO_MONTA="calle")
    comprueba("un acto que falla no tapa a los demás, y se dice por qué", r.returncode == 1 and "tienda: montado" in r.dice and "calle: no se ha montado" in r.dice and "de mentira" in r.dice, r.dice)
    r = realista("monta", "charla")
    comprueba("a la segunda, solo el que faltaba", r.returncode == 0 and "tienda: ya estaba montado" in r.dice and "calle: montado" in r.dice, r.dice)
    e = lee(v / "renders" / "realista" / "calle" / "escena.json")
    comprueba("a cada uno le llegan sus palabras, en el tiempo del acto, y sus gestos en segundos", [w["texto"] for w in e["personajes"][0]["dice"]][-3:] == ["Corre,", "que", "cierran."]
              and abs(e["personajes"][0]["gestos"][0][1] - (2.7 - F0 / 30)) < 0.001 and e["camara"]["planos"][1]["de"] > 0.5, e["personajes"][0])
    pon_voz(v, [*DICE[:7], ("¡Espérame!", 3.5, 4.1, "regi")])
    r = realista("monta", "charla")
    comprueba("si cambia una palabra, solo el acto donde suena", "tienda: ya estaba montado" in r.dice and "calle: montado" in r.dice, r.dice)
    r = realista("monta", "charla", FABRICA_LIBRERIA=T / "libreria-2")
    comprueba("si la librería cambia de sitio, todos: enlazan a su gente por la ruta", r.dice.count("montado en") == 2, r.dice)
    r = realista("suena", "charla")
    comprueba("si nadie trabaja con las manos, el sonidista lo sabe", r.returncode == 0 and "nadie trabaja" in r.dice, r.dice)
    f = v / "renders" / "realista" / "calle" / "informe.json"
    inf = lee(f) or {}
    escribe(f, {**inf, "trabajos": {"regi": {"herramienta": "pala", "material": "tierra_humeda", "sucesos": [{"s": 1.0, "que": "cae", "fuerza": 0.4}, {"s": 0.5, "que": "clava", "fuerza": 0.8}, {"s": 99.0, "que": "cae", "fuerza": 1.0}]}}})
    x = json.loads(realista("suena", "charla", "--json").stdout)
    comprueba("y si alguien cava, a qué segundo del vídeo suena cada cosa, por orden y sin pasarse del acto", [(q["que"], q["t"]) for q in x] == [("clava", round(F0 / 30 + 0.5, 2)), ("cae", round(F0 / 30 + 1.0, 2))], x)
    comprueba("dicho también para leerlo", "pala en tierra humeda (calle)" in realista("suena", "charla").dice)
    escribe(f, inf)
    r = realista("fotos", "charla")
    comprueba("una foto por plano, y su hoja", r.returncode == 0 and len(list((v / "fotos" / "actos").glob("*.jpg"))) == 4 and (v / "fotos" / "hoja-actos.jpg").is_file(), r.dice[-600:])
    r = realista("fotos", "charla", "--at", "p1,p5+0.1", "--nombre", "dudas")
    comprueba("o en las palabras que se digan", r.returncode == 0 and [f.name for f in sorted((v / "fotos" / "dudas").glob("*.jpg"))] == ["t000.50.jpg", "t002.70.jpg"], r.dice[-400:])
    r = corre("herramientas/fotos.py", "videos/charla", "--comprobar")
    comprueba("las herramientas de fotos de siempre también valen: se lo piden a Blender", r.returncode == 0 and "ya estaba montado" in r.dice, r.dice[-400:])

    print("2b. El revisor: lo que flota o se atraviesa no llega al render final")
    rr = v / "renders" / "realista"
    comprueba("al montar un acto se revisa, y su registro va con ese montaje", all(lee(rr / k / "revision.json")["estado"] == "aprobada" and lee(rr / k / "revision.json")["sello"] == lee(rr / k / "montado.json")["sello"] for k in ("tienda", "calle")))
    r = realista("revisa", "charla", "calle", FALSO_FLOTA="calle")
    f = lee(rr / "calle" / "revision.json")["fallas"]["objeto_flotante"][0]
    comprueba("si algo flota, el acto «requiere corrección», con el fotograma, el objeto y a cuánto le queda la mano", r.returncode == 1 and "calle: requiere corrección, 1 fallo" in r.dice and (f["frame"], f["objeto_id"], f["distancia_mano"]) == (12, "Botella", 4.2), r.dice[-500:])
    r = realista("render", "charla", FALSO_FLOTA="calle")
    comprueba("y el render final no empieza: ni un fotograma", r.returncode == 1 and "no se pinta en final" in r.dice and "«calle» requiere corrección" in r.dice and "Botella" in r.dice and not pintados(v, "final")["calle"] and not pintados(v, "final")["tienda"] and not (v / "renders" / "render.mp4").exists(), r.dice[-600:])
    r = realista("render", "charla", FALSO_FLOTA="calle", FABRICA_PINTA_LUEGO="1", FABRICA_AHORA_S="0")
    comprueba("en una sesión de la fábrica, ni queda pedido", r.returncode == 1 and not (rr / "pedido.json").exists() and "requiere corrección" in r.dice, r.dice[-400:])
    est = lambda: corre("-c", "import sys; sys.path.insert(0, 'herramientas'); import entrega; from pathlib import Path; print(entrega.por_corregir(Path('videos/charla')))").stdout.strip()      # noqa: E731
    comprueba("y consta en el vídeo, para el panel", est() == "['calle']", est())
    r = realista("acepta", "charla", "calle", "flota: es un globo", FABRICA_PINTA_LUEGO="1")
    comprueba("quien hace el vídeo no puede darlo por bueno", r.returncode == 1 and "quien encarga el vídeo" in r.dice and not (rr / "calle" / "aceptado.json").exists(), r.dice[-300:])
    r = realista("acepta", "charla", "calle", "la botella flota a propósito")
    comprueba("quien lo encarga, sí, diciendo por qué, y solo para ese montaje", r.returncode == 0 and lee(rr / "calle" / "aceptado.json")["por_que"] == "la botella flota a propósito" and est() == "[]", r.dice[-300:])
    r = realista("monta", "charla", "calle", "--rehacer", FALSO_FLOTA="calle")
    comprueba("montado otra vez, se revisa otra vez", r.returncode == 0 and "requiere corrección" in r.dice and est() == "['calle']", r.dice[-300:])
    r = realista("revisa", "charla", "calle", "--primeros-planos", "--cuadros", "5,9")
    comprueba("de cada mano, sus fotos de cerca", r.returncode == 0 and len(list((rr / "calle" / "cerca").glob("*.png"))) == 2, r.dice[-300:])
    r = realista("monta", "charla", "calle", "--rehacer", FALSO_AGARRE="calle")
    sabe = json.loads(corre("herramientas/memoria.py", "agarres", "--json").stdout)
    comprueba("si lo que falla es cómo se coge algo y se sabe corregir, se corrige, se monta otra vez y pasa", r.returncode == 0 and "corrijo cómo se coge «frasco»" in r.dice and r.dice.count("calle: montando") == 2 and lee(rr / "calle" / "revision.json")["estado"] == "aprobada" and est() == "[]", r.dice[-600:])
    comprueba("y se aprende para las siguientes escenas", sabe["objetos"].get("frasco", {}).get("cilindrico", {}).get("palma_mm") == 12.0 and sabe["detalle"]["frasco"]["cilindrico"]["estado"] == "probado", sabe)
    r = realista("monta", "charla", "tienda", "--rehacer", FALSO_AGARRE="tienda")
    comprueba("que ya salen bien a la primera", r.dice.count("tienda: montando") == 1 and lee(rr / "tienda" / "revision.json")["estado"] == "aprobada", r.dice[-400:])
    r = realista("render", "charla", FALSO_NO_REVISA="calle") if (rr / "calle" / "revision.json").unlink() is None else None
    comprueba("si el revisor se cae, tampoco se pinta: sin revisar no es aprobado", r.returncode == 1 and "no se ha podido revisar" in r.dice and not pintados(v, "final")["calle"], r.dice[-400:])
    r = realista("render", "charla", "--previa", FALSO_NO_REVISA="calle")
    comprueba("la previa sí se puede pintar", r.returncode == 0 and (v / "renders" / "previa.mp4").is_file(), r.dice[-400:])
    shutil.rmtree(rr / "calle" / "previa", ignore_errors=True)
    shutil.rmtree(rr / "tienda" / "previa", ignore_errors=True)
    (v / "renders" / "previa.mp4").unlink()

    print("3. Pintar aquí: se corta, sigue por donde iba, y cada fotograma acaba en su sitio")
    r = realista("render", "charla", FALSO_MUERE="calle:31!", FABRICA_RESPIRO_S="0")
    comprueba("si Blender se cae siempre en el mismo sitio, lo intenta tres veces, lo dice y no une nada a medias", r.returncode == 1 and r.dice.count("Lo abro otra vez y sigo") == 2 and "vuelve a lanzarlo y sigue" in r.dice
              and not (v / "renders" / "render.mp4").exists() and 30 in pintados(v, "final")["calle"] and 31 not in pintados(v, "final")["calle"], r.dice[-600:])
    r = realista("render", "charla", FALSO_MUERE="calle:40", FABRICA_RESPIRO_S="0")
    p = pintados(v, "final")
    comprueba("y si es un tropiezo, sigue solo; ninguno se pinta dos veces", "Lo abro otra vez y sigo" in r.dice and r.returncode == 0 and {k: sorted(l) for k, l in p.items()} == {"tienda": list(range(1, F0 + 1)), "calle": list(range(1, TOTAL - F0 + 1))}, (r.dice[-300:], p))
    comprueba("el vídeo: cada fotograma en su sitio, con su subtítulo", not (m := en_su_sitio(v / "renders" / "render.mp4", 1)), m)
    r = realista("render", "charla", "--previa")
    comprueba("la previa: uno de cada dos, a la mitad de tamaño y con la misma duración", r.returncode == 0 and all(n % 2 for n in pintados(v, "previa")["calle"]) and not en_su_sitio(v / "renders" / "previa.mp4", 2),
              (r.dice[-300:], en_su_sitio(v / "renders" / "previa.mp4", 2)))
    # alguien pide algo corto (un retrato, unas fotos) a mitad de un render largo
    v2 = video("cede")
    realista("monta", "cede")
    with (T / "cede.log").open("w") as f:
        procesos.append(p := subprocess.Popen([sys.executable, "herramientas/realista.py", "render", "cede"], cwd=R, env={**ENV, "FALSO_TARDA": "0.12"}, stdout=f, stderr=subprocess.STDOUT))
        hasta_que(lambda: len(pintados(v2, "final").get("tienda", [])) > 3)
        r = corre("-c", "import sys, time; sys.path.insert(0, 'herramientas'); import taller; t = time.time()\nwith taller.turno(): print(round(time.time() - t, 1)); time.sleep(0.8)\nprint(taller.hay_cola())")
        van = sum(map(len, pintados(v2, "final").values()))
        comprueba("lo corto pasa delante entre dos fotogramas, sin esperar a que acabe el tramo", r.returncode == 0 and float(r.stdout.split()[0]) < 3 and van < TOTAL and p.poll() is None, (r.dice, van))
        comprueba("y el render sigue por donde iba, sin repetir ninguno", p.wait(100) == 0 and all(len(l) == len(set(l)) for l in pintados(v2, "final").values()) and not (m := en_su_sitio(v2 / "renders" / "render.mp4", 1))
                  and "False" in r.stdout, (T / "cede.log").read_text()[-400:])
    pon_voz(v, DICE)
    r = realista("estima", "charla")
    d = lee(v / "renders" / "realista" / "estima.json") or {}
    comprueba("lo pintado de un montaje que ya no vale no cuenta", d.get("fotogramas", 0) >= TOTAL - F0 - 2 and f"tienda: faltan 0 de {F0}" in r.dice, r.dice)
    comprueba("se estima aquí y en máquinas, y sin clave de vast.ai se dice que es sin comprobar", d.get("aqui_s") is not None and d.get("dolares") and d["puede"] is False and "clave" in d["por_que"], d)

    ofertas = [{**OFERTA, "id": 100 + i, "machine_id": 10 + i, "host_id": 20 + i, "dph_total": 0.40 + i / 1000} for i in range(24)]
    with Vast(T / "vast", ofertas) as nube:                                  # (desde aquí hay clave: el panel lee sus carpetas al cargarse)
        # ---- el panel, de verdad, con su registro y sus estados
        os.environ.update({**ENV, **nube.entorno(), "PATH": f"{nube.dir / 'bin'}{os.pathsep}{ENV['PATH']}"})
        os.environ.pop("FABRICA_PINTA_LUEGO", None)
        import costes  # noqa: E402
        import trabajos  # noqa: E402
        import videos  # noqa: E402

        class Cuentas:
            def carpeta_claude(self) -> Path:
                return T / "cuenta"

        P = trabajos.Trabajos(Cuentas(), costes.Costes(Cuentas()))
        P._cupo_lleno, P._plan_claude = lambda modelo: (False, "", None), lambda: None      # type: ignore[method-assign]
        P.estados = videos.Estados(P, P.costes)
        ficha = lambda n: P.estados.resumen(R / "videos" / n)      # noqa: E731

        def sigue(n: str, segundos: float = 120) -> set[str]:
            """El bucle del panel hasta que ese vídeo deje de trabajar. Devuelve lo que ha ido diciendo que hace."""
            dicho, fin = set(), time.time() + segundos
            while time.time() < fin:
                P.paso()
                if P.d[n]["estado"] not in ("en_cola", "corriendo"):
                    break
                if a := ficha(n).get("ahora"):
                    dicho.add(re.sub(r"\d+", "N", a))
                time.sleep(0.15)
            return dicho

        def dirige(n: str, *tandas: list[str]) -> Path:
            f = T / f"director-{n}.json"
            escribe(f, list(tandas))
            os.environ["FALSO_DIRECTOR"] = str(f)
            return f

        ACABA = "cp videos/{0}/renders/render.mp4 videos/{0}/renders/{0}.mp4 && echo hecho > videos/{0}/INFORME.md"

        print("4. Un vídeo desde el panel: el director pide el render y acaba, la fábrica lo pinta y le vuelve a llamar")
        n = "aqui"
        v = video(n)
        os.environ.update(FABRICA_AHORA_S="0", FALSO_TARDA="0.05")
        libro = dirige(n, [f"python3 herramientas/realista.py render {n} --previa"], [f"test -s videos/{n}/renders/previa.mp4", f"python3 herramientas/realista.py render {n}"], [ACABA.format(n)])
        P.encola(n, 8)
        dicho = sigue(n)
        ll = director_falso.libro(libro)
        comprueba("en su sesión el render solo queda pedido", len(ll) == 3 and all("QUEDA PEDIDO" in ll[i]["ordenes"][-1]["sale"] for i in (0, 1)), [x["ordenes"] for x in ll])
        comprueba("le vuelve a llamar en la misma conversación, con lo que ha salido", "--resume" in ll[1]["args"] and "ya ha pintado la previa" in ll[1]["entrada"] and "renders/previa.mp4" in ll[1]["entrada"]
                  and ll[1]["ordenes"][0]["rc"] == 0 and "ya ha pintado el vídeo final" in ll[-1]["entrada"], [x["entrada"][:160] for x in ll[1:]])
        comprueba("y el vídeo se termina", ficha(n)["estado"] == "terminado" and not (v / "renders" / "realista" / "pedido.json").exists() and not en_su_sitio(v / "renders" / f"{n}.mp4", 1), ficha(n)["estado"])
        comprueba("mientras, el panel dice por dónde va", {"Pinta la previa en Blender: N de N fotogramas", "Pinta el vídeo final en Blender: N de N fotogramas"} <= dicho, dicho)
        comprueba("y avisa al acabar, sin haber pedido permiso para nada", any("terminado" in a["texto"] for a in P.avisos) and not any("permiso" in a["texto"] for a in P.avisos), P.avisos)

        print("5. La receta de la máquina alquilada: cuántos Blender abre, y la tarjeta compartida entre todos donde se puede")

        def receta(maquina: str, cola: str = "calle " + ",".join(map(str, range(1, 21))) + "\ncalle 21,22,23,24\nfin\n", **env) -> tuple[int, list[str], str, int]:
            """La receta entera en una carpeta. Cómo sale, lo que ha hecho con MPS, sus tiempos y cuántos fotogramas ha pintado. Si a la `cola` le falta el «fin», se le dice
            cuando ha pintado los 24, como hace el cerebro, y antes la va recibiendo poco a poco."""
            t = T / "receta" / maquina / "trabajo"
            (t / "kit").mkdir(parents=True)
            shutil.copyfile(R / "motor/taller/estudio/rueda.py", t / "kit" / "rueda.py")
            escribe(t / "actos" / "calle.blend", {"acto": "calle", "fotogramas": 24, "tam": [54, 96], "movidos": [[3, 5]]})
            (t / "tareas.txt").write_text("calle --huella x\nplaza --huella x\n", encoding="utf-8")
            (t / "cola.txt").write_text(cola, encoding="utf-8")
            e = {**os.environ, "TRABAJO": str(t), "MAQUINA": maquina, "HOME": str(t.parent), "BLENDER": ENV["FABRICA_BLENDER"], "BLENDERS": "3", "FALSO_TARDA": "0.03", **env}
            pintados = lambda: len(list((t / "pintado" / "calle").glob("f*.png")))      # noqa: E731
            for que in (["prepara", "estela", "nada"], []):
                p = subprocess.Popen(["bash", str(R / "herramientas/recetas/blender.sh"), *que], env=e, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if not que and "fin" not in cola:
                    for sigue, hay in ((cola + "calle 9,10,11,12,13,14,15,16\n", 5), (cola + "calle 9,10,11,12,13,14,15,16\ncalle 17,18,19,20,21,22,23,24\n", 12), ("fin\n", 24)):
                        hasta_que(lambda: pintados() >= hay or p.poll() is not None, 40)
                        (t / "cola.medio").write_text(sigue, encoding="utf-8")
                        (t / "cola.medio").replace(t / "cola.txt")
                rc = p.wait(timeout=90)
            mps = t.parent / "mps.txt"
            return rc, mps.read_text().split() if mps.is_file() else [], (t / "salida" / "tiempos.txt").read_text(encoding="utf-8"), pintados()

        rc, mps, tiempos, n = receta("todo-bien")
        comprueba("pinta lo que dice su cola, con la tarjeta compartida", (rc, mps, n) == (0, ["junta"], 24) and "sin MPS" not in tiempos, (rc, mps, n, tiempos))
        dicho = "".join(f.read_text(encoding="utf-8") for f in sorted((T / "receta" / "todo-bien" / "trabajo" / "salida").glob("calle-*.log")))
        hechos = [sorted(int(x) for x in re.findall(rf"^{que} (\d+)", dicho, re.M)) for que in ("RUEDA", "ESTELA")]
        comprueba("entre los tres Blender no se repite ninguno, y solo llevan desenfoque los que se mueven deprisa", hechos == [list(range(1, 25)), [3, 4, 5]], hechos)
        rc, mps, tiempos, n = receta("no-comparte", FALSO_SIN_MPS="no-comparte")
        comprueba("donde no se puede compartir se ve al prepararla, y pinta por turnos", (rc, mps, n) == (0, ["junta", "suelta"], 24) and "sin MPS" in tiempos, (rc, mps, n, tiempos))
        rc, mps, tiempos, n = receta("falla-luego", FALSO_SIN_MPS="falla-luego!")
        comprueba("y si falla al pintar, lo que falta se hace por turnos", (rc, mps, n) == (0, ["junta", "suelta"], 24) and "por turnos" in tiempos, (rc, mps, n, tiempos))
        rc, mps, tiempos, n = receta("sin-tarjeta", FALSO_CIEGAS="sin-tarjeta")
        comprueba("sin tarjeta, ni compartida ni sola: sale con 6", (rc, n) == (6, 0), (rc, mps, n, tiempos))
        rc, mps, tiempos, n = receta("cae-una-vez", FALSO_MUERE="calle:7")
        comprueba("si un Blender se cae, los demás siguen, y lo que tenía a medias se repasa", (rc, n) == (0, 24), (rc, mps, n, tiempos))
        rc, mps, tiempos, n = receta("de-poco-en-poco", cola="calle 1,2,3,4,5,6,7,8\n", FALSO_MUERE="calle:7")
        comprueba("si la cola le llega poco a poco, espera a que le digan que no hay más; y lo del que se cayó lo coge otro, sin que nadie se lo diga",
                  (rc, n) == (0, 24) and "repaso" not in tiempos and "por turnos" not in tiempos, (rc, mps, n, tiempos))
        rc, mps, tiempos, n = receta("cae-siempre", FALSO_MUERE="calle:7!")
        comprueba("con uno que se cae siempre no se queda dando vueltas: pinta los demás y lo dice", (rc, n) == (5, 23), (rc, mps, n, tiempos))

        # y de cada persona, en cada fotograma, solo lo que se ve
        N, sabido = type("Cosa", (types.SimpleNamespace,), {"__hash__": object.__hash__, "__eq__": object.__eq__}), {}
        with_bpy = {"bpy": types.ModuleType("bpy"), "numpy": sys.modules.get("numpy") or __import__("numpy")}
        sys.modules["bpy"] = with_bpy["bpy"]
        rueda = runpy.run_path(str(R / "motor/taller/estudio/rueda.py"), run_name="rueda")
        del sys.modules["bpy"]

        def cosa(tipo: str, padre=None, curvas: int = 0) -> types.SimpleNamespace:
            o = N(type=tipo, name="ana_rig" if tipo == "ARMATURE" else tipo, parent=padre, hide_render=False, data=N(curves=[0] * curvas, k=1), cycles=N(use_motion_blur=True))
            o.update_tag = lambda: sabido.update({o.name: sabido.get(o.name, 0) + 1})
            return o

        rig = cosa("ARMATURE")
        cuerpo, pelo, cejas, mesa = cosa("MESH", rig), cosa("CURVES", rig, 9000), cosa("CURVES", rig, 300), cosa("MESH")
        hebras = []
        with_bpy["bpy"].data = N(objects=[rig, cuerpo, pelo, cejas, mesa], hair_curves=[N(library=de, curves=[0] * n, set_types=lambda type, q=q: hebras.append((q, type))) for q, de, n in (("suyo", None, 9), ("enlazado", "otro.blend", 9), ("calvo", None, 0))])
        rueda["la_gente"].__globals__["ralo"] = lambda d, k: N(curves=d.curves[::k], k=k)
        dice = {"ana_rig": {"pelo": [[5, 6]], "cuerpo": [[3, 8]], "cabeza": [[1, 10, 600], [11, 20, 300], [21, 30, 80], [31, 40, 0]]}}
        esc = lambda w, h, d=dice: N(render=N(resolution_x=w, resolution_y=h), get={"gente": json.dumps(d)}.get)      # noqa: E731
        pon, ve = rueda["la_gente"](esc(1080, 1920)), []
        comprueba("el pelo que está en la escena se pinta como líneas de puntos, que da la misma imagen y ocupa la mitad", hebras == [("suyo", "POLY")], hebras)
        for f in (1, 4, 5, 12, 25, 35, 2):
            pon(f)
            ve.append((f, pelo.data.k, cejas.data.k, pelo.cycles.use_motion_blur, cuerpo.cycles.use_motion_blur, mesa.cycles.use_motion_blur))
        comprueba("de cada persona, el pelo que se distingue: entero de cerca, la mitad en un plano medio, un cuarto de lejos y un octavo si no sale; y las cejas, siempre",
                  [x[1] for x in ve] == [1, 1, 1, 2, 4, 8, 1] and {x[2] for x in ve} == {1}, ve)
        comprueba("y el desenfoque, en lo que se le mueve: ni en el pelo de quien no mueve la cabeza, ni en el cuerpo de quien está quieto; en las cosas, siempre",
                  [x[3:5] for x in ve] == [(False, False), (False, True), (True, True), *[(False, False)] * 4] and all(x[5] for x in ve) and sabido.get("MESH") == 3, (ve, sabido))
        rueda["la_gente"](esc(540, 960))(1)
        comprueba("en la previa, que es la mitad de grande, con la mitad del pelo basta", pelo.data.k == 2, pelo.data.k)
        cuerpo.cycles.use_motion_blur = True
        rueda["la_gente"](esc(1080, 1920, None))(1)
        comprueba("un montaje de antes, que no dice nada de su gente, se pinta como se pintaba", cuerpo.cycles.use_motion_blur, cuerpo.cycles)
        (T / "smi").mkdir()
        (T / "smi" / "nvidia-smi").write_text("#!/bin/sh\necho $FALSA_VRAM\n", encoding="utf-8")
        (T / "smi" / "nvidia-smi").chmod(0o755)
        import manos  # noqa: E402
        malas = []
        for i, (vram, ram, hilos) in enumerate(((6144, 64, 16), (8188, 64, 16), (12282, 32, 12), (12282, 16, 12), (24564, 128, 6), (24564, 128, 32))):
            _, _, tiempos, _ = receta(f"tamaño-{i}", BLENDERS="0", FALSA_VRAM=str(vram), MAQ_RAM_GB=str(ram), MAQ_HILOS=str(hilos), PATH=f"{T / 'smi'}{os.pathsep}{os.environ['PATH']}")
            abre, espera = int((re.search(r"^(\d) Blender a la vez", tiempos, re.M) or [0, -1])[1]), manos.cuantos_blender({"gpu_ram": vram, "cpu_ram": ram * 1024, "cpu_cores_effective": hilos})
            if abre != espera:
                malas.append((vram, ram, hilos, abre, espera))
        comprueba("abre tantos Blender como cuenta manos.py al elegirla", not malas, malas)

        # cuántas máquinas y qué pinta cada una
        import cuadrilla  # noqa: E402
        nada = types.SimpleNamespace(dir=R / "videos" / "nada", sale=T / "nada", tam=(1080, 1920))
        cuesta = [cuadrilla.presupuesto(nada, [types.SimpleNamespace(nombre="acto", n=s * 30, carpeta=T / "nada", montado=dict)], False, 1) for s in (5, 15, 30, 58)]
        maq, mins = [q["maquinas"] for q in cuesta], [q["minutos"] for q in cuesta]
        comprueba("cuántas máquinas lo decide lo que dura el vídeo: de dos a cuatro para cinco segundos, y más cuanto más dura", 2 <= maq[0] <= 4 < maq[1] < maq[2] < maq[3] <= cuadrilla.MAXIMO, (maq, mins))
        comprueba("y así uno de 58 s, que son doce veces más, no tarda ni el triple que uno de cinco", mins[3] <= 3 * mins[0], (maq, mins))
        tr = {"fotogramas": 1740, "puntos_s": 1800.0, "fijo_s": 1.0, "cpu": 100, "sube_gb": 0.1}
        tarda = lambda k, n=1740, ll=99.0: max(cuadrilla.acaba_en([manos.TIPICA] * k, n, tr, ll)[0])      # noqa: E731
        k = cuadrilla.cuantas_para([manos.TIPICA] * 30, 1740, tr, 99.0)
        comprueba("cada máquina de más adelanta al menos medio minuto, y con una más ya no", tarda(k - 1) - tarda(k) >= cuadrilla.AHORRA_S > tarda(k) - tarda(k + 1), [round(tarda(x)) for x in range(1, k + 2)])
        comprueba("con cuatro veces más vídeo, alrededor del doble de máquinas; y nunca más de las que hay ni que fotogramas", 1.6 <= cuadrilla.cuantas_para([manos.TIPICA] * 30, 1740, tr, 99.0) / cuadrilla.cuantas_para([manos.TIPICA] * 30, 435, tr, 99.0) <= 2.4
                  and cuadrilla.cuantas_para([manos.TIPICA] * 4, 1740, tr, 99.0) == 4 and cuadrilla.cuantas_para([manos.TIPICA] * 30, 1, tr, 99.0) == 1)
        import memoria  # noqa: E402
        for cual, cada in (("previa", 2), ("final", 1)):
            sale = [cuadrilla.presupuesto(nada, [types.SimpleNamespace(nombre="acto", n=s * 30, carpeta=T / "nada", montado=dict)], cual == "previa", cada, [manos.TIPICA] * 30) for s in (5, 15, 30, 58)]
            ojo = [(memoria.maquinas_para(s), round(memoria.minutos_pintando(s, "maquinas")[cual], 1)) for s in (5, 15, 30, 58)]
            comprueba(f"lo que dice el Estudio a ojo, antes de que haya escena, se parece a lo que luego sale de la cuenta ({cual})",
                      all(abs(m - q["minutos"]) <= 3 and (cual == "previa" or abs(n - q["maquinas"]) <= 2) for (n, m), q in zip(ojo, sale)), (ojo, [(q["maquinas"], q["minutos"]) for q in sale]))
        ofertas, permiso = cuadrilla._ofertas, manos.permiso_video

        def cuenta(precio: float, hay: float) -> dict:
            cuadrilla._ofertas, manos.permiso_video = lambda t: ([{**manos.TIPICA, "dph_total": precio}] * 8, ""), lambda v: hay
            return cuadrilla.presupuesto(nada, [types.SimpleNamespace(nombre="acto", n=1740, carpeta=T / "nada", montado=dict)], False, 1)

        antes, algo, mucho = cuenta(0.30, 0), cuenta(0.40, cuenta(0.30, 0)["hasta"]), cuenta(1.50, cuenta(0.30, 0)["hasta"])
        cuadrilla._ofertas, manos.permiso_video = ofertas, permiso
        comprueba("si los precios suben algo después de dar el permiso, no se vuelve a preguntar: se aprieta el límite de tiempo, y no se gasta más de lo dicho",
                  algo["peor"] <= antes["hasta"] and algo["minutos"] * cuadrilla.HOLGURA <= algo["limite_min"] + 1 < antes["limite_min"] + 1, (antes, algo))
        comprueba("si suben mucho, sí se pregunta", mucho["peor"] > antes["hasta"], mucho)
        baja, cuadrilla.BAJADA_MBS = cuadrilla.BAJADA_MBS, 2.0
        lenta, cuadrilla.BAJADA_MBS = cuenta(0.30, 0), baja
        comprueba("con una conexión lenta, menos máquinas y más rato: los fotogramas no llegarían aquí más deprisa", lenta["maquinas"] < antes["maquinas"] and lenta["minutos"] > antes["minutos"], (antes, lenta))
        faltan = [("a", n, 1.0) for n in range(1, 21)] + [("b", n, 3.0) for n in range(1, 21)]
        partes = cuadrilla.reparte(faltan, 4)
        pesa = [sum(len(l) * {"a": 1, "b": 3}[x] for x, l in p) for p in partes]
        comprueba("a cada una, un trozo seguido que cuesta lo mismo", len(partes) == 4 and max(pesa) - min(pesa) <= 3 and [(x, n) for p in partes for x, l in p for n in l] == [q[:2] for q in faltan], (pesa, partes))

        # y mientras pintan, a quién le toca qué
        def pinta_de_mentira(tarda: list, empieza: list, apaga: dict | None = None, calla: dict | None = None, fotogramas: int = 1200, cree: float = 3.0) -> tuple[float, int]:
            """Un vídeo de dos actos entre varias máquinas, con el reloj inventado: `tarda`, los segundos de cada una por fotograma; `empieza`, a los cuántos segundos pinta
            (None: no llega nunca). Cada una sabe cómo está su cola cada diez segundos, y aquí se sabe otro rato después lo que ha hecho. A los cuántos segundos está
            todo, y cuántos fotogramas se han pintado dos veces."""
            n, apaga, calla = len(tarda), apaga or {}, calla or {}
            todo = [("a", x) for x in range(1, fotogramas // 2 + 1)] + [("b", x) for x in range(1, fotogramas // 2 + 1)]
            q = cuadrilla.Reparto(cuadrilla.reparte([(*x, 1.0) for x in todo], n), [(cree, 3, 120.0)] * n)
            aqui, trajo, cola, pintado, debe, medias, viaja = set(), [0] * n, [[] for _ in tarda], [[] for _ in tarda], [0.0] * n, {}, []
            for t in range(1, 6000):
                viva = {k for k in range(n) if empieza[k] is not None and t < apaga.get(k, 1e9) or empieza[k] is None and t < 300}
                for k in range(n):
                    if empieza[k] is None or t < empieza[k] or t >= apaga.get(k, 1e9):
                        continue
                    libres = [x for x in cola[k] if x not in pintado[k]]
                    debe[k] = debe[k] + 1 / tarda[k] if libres else 0.0
                    while debe[k] >= 1 and libres:
                        pintado[k].append(libres.pop(0))
                        debe[k] -= 1
                    if (t - empieza[k]) % 14 == 0 and t < calla.get(k, 1e9):       # el viaje: lleva la cola, y lo pintado llega cuatro segundos después
                        cola[k] = [(l.split(" ")[0], int(x)) for l in q.dice(k, aqui).splitlines() if " " in l for x in l.split(" ")[1].split(",")]
                        viaja.append((t + 4, k, list(pintado[k]), set(cola[k][:3]) - set(pintado[k])))
                for _, k, l, m in [x for x in viaja if x[0] == t]:
                    trajo[k] += len(set(l) - aqui)
                    aqui |= set(l)
                    medias[k] = m
                if len(aqui) == len(todo):
                    return t, sum(map(len, pintado)) - len(todo)
                if t % 3 == 0:
                    q.mira(float(t), aqui, dict(medias), viva, list(trajo))
            return math.inf, 0

        justo = lambda tarda, empieza, n=1200: (n + sum(e / t for t, e in zip(tarda, empieza) if e is not None)) / sum(1 / t for t, e in zip(tarda, empieza) if e is not None)      # noqa: E731
        iguales, distintas, ya = [3.0] * 6, [2.0, 2.5, 3.0, 3.0, 4.0, 9.0], [120.0] * 6
        for que, tarda, empieza, extra, de_mas, repite in (
                ("acaban todas a la vez, sin repetir nada", iguales, ya, {}, 1.12, 4), ("también si unas corren cuatro veces más que otras", distintas, ya, {}, 1.15, 12),
                ("si una no llega nunca, lo suyo lo hacen las demás", iguales, [None, *ya[1:]], {}, 1.15, 12), ("y si otra llega muy tarde", iguales, [400.0, *ya[1:]], {}, 1.15, 12),
                ("si una se apaga, solo se repite lo que no había mandado", iguales, ya, {"apaga": {2: 400}}, 1.3, 25), ("si una se queda callada, no se la espera", iguales, ya, {"calla": {2: 500}}, 1.4, 90),
                ("con muy poco que pintar, tampoco se quedan esperando", iguales, ya, {"fotogramas": 60}, 1.35, 20), ("aunque se crea que tardan la tercera parte", iguales, ya, {"cree": 1.0}, 1.12, 12)):
            t, rep = pinta_de_mentira(tarda, empieza, **extra)
            ideal = justo(tarda, empieza, extra.get("fotogramas", 1200))
            comprueba(f"el reparto, sobre la marcha: {que}", t <= ideal * de_mas and rep <= repite, (t, round(ideal), rep))

        print("5b. En máquinas alquiladas: primero el permiso, y luego tres a la vez, con una que pinta mal, otra que se apaga y otra sin tarjeta")
        os.environ["FABRICA_CUADRILLA_ABRE_S"] = "0.3"
        n = "fuera"
        v = video(n, pintar="maquinas")
        os.environ.update(FABRICA_CUADRILLA_PASO_S="0.4", MANOS_CADA_TRAE_S="0.4", BLENDER=ENV["FABRICA_BLENDER"], BLENDERS="2", FABRICA_CUADRILLA_MAX="3", FALSO_TARDA="0.08", FALSO_RARAS="10.0.0.1", FALSO_CIEGAS="10.0.0.3")
        realista("monta", n)
        # lo que tarda aquí cada fotograma: de ahí sale cuántas máquinas hacen falta
        lento = {"tienda": {"final": 500.0}, "calle": {"final": 500.0}, "·con": f"CUDA · {blender_falso.TARJETA}", "·fijo": 4.5}
        escribe(v / "renders" / "realista" / "tiempos.json", lento)
        libro = dirige(n, [f"python3 herramientas/realista.py render {n}"], [ACABA.format(n)])
        P.encola(n, 8)
        sigue(n)
        f = ficha(n)
        q = f.get("presupuesto") or {}
        comprueba("sin permiso no se alquila nada: el vídeo se para y lo dice", f["estado"] == "permiso" and not nube.creadas and (v / "renders" / "realista" / "pedido.json").is_file(), (f["estado"], len(nube.creadas)))
        comprueba("con lo que costaría y lo que tardaría, aquí y fuera", q.get("pide") and q["maquinas"] == 3 and 0 < q["dolares"] < q["hasta"] <= 6 and 0 < q["minutos"] < q["aqui_s"] / 60 and q["fotogramas"] == TOTAL, q)
        comprueba("y avisa al móvil", any("permiso" in a["texto"] for a in P.avisos), P.avisos[-2:])
        for mal in (0, -1, 51, True, "3", None):
            try:
                P.pinta_en(n, "maquinas", mal)
                comprueba(f"un permiso de {mal!r} no vale", False)
            except trabajos.ErrorTrabajo:
                pass
        comprueba("un permiso raro no vale, y no cambia nada", ficha(n)["estado"] == "permiso" and "permiso_vast" not in lee(v / "encargo.json"))
        P.pinta_en(n, "maquinas", q["hasta"])
        comprueba("al darlo, el vídeo vuelve a la cola, en la misma conversación", P.d[n]["estado"] == "en_cola" and P.d[n]["retomar"] == "conv-director-1" and not (ficha(n).get("presupuesto") or {}).get("pide"), P.d[n])
        P.paso()
        cayo = hasta_que(lambda: len(list((nube.dir / "maquinas" / "10.0.0.2" / "trabajo" / "pintado").glob("*/f*.png"))) > 6 or P.d[n]["estado"] == "fin", 60)
        nube.mata("10.0.0.2")
        dicho = sigue(n, 180)
        registro = (v / "progreso.log").read_text(encoding="utf-8")
        comprueba("la que pinta distinto se detecta y se para", "pinta «" in registro and "distinto que aquí" in registro, registro[-1500:])
        # lo suyo lo hace otra máquina: una nueva, o la que acaba antes y se lo queda (según cuál llegue primero, en esta ronda o en la siguiente)
        comprueba("a la que se apaga a mitad y a la que no ve la tarjeta las cubren otras", bool(cayo) and len(nube.creadas) >= 4, (len(nube.creadas), registro[-900:]))
        comprueba("y el vídeo sale entero, cada fotograma en su sitio", ficha(n)["estado"] == "terminado" and not (m := en_su_sitio(v / "renders" / f"{n}.mp4", 1)), (ficha(n)["estado"], m))
        comprueba("ninguna máquina se queda encendida", not nube.vivas, list(nube.vivas))
        comprueba("el panel dice en cuántas va", any(re.fullmatch(r"Pinta el vídeo final en (N máquinas alquiladas|una máquina alquilada): N de N fotogramas", x) for x in dicho), dicho)
        libro_gasto = nube.dir / "casa" / "manos-gasto.jsonl"
        gasto = [json.loads(x) for x in libro_gasto.read_text(encoding="utf-8").splitlines()]
        comprueba("lo gastado queda apuntado a su vídeo", {g["trabajo"] for g in gasto} == {f"render-{n}"} and sum(g.get("coste") or 0 for g in gasto) > 0, gasto[-1:])
        with libro_gasto.open("a", encoding="utf-8") as h:                   # (las de mentira duran segundos: menos de una milésima, que el panel redondea a cero)
            h.write(json.dumps({**gasto[-1], "coste": 0.5}) + "\n")
        P.costes._vv_t = 0                                                   # (el panel lo recuerda unos segundos)
        comprueba("y se ve en su ficha", ficha(n)["coste"]["vast"] >= 0.5, ficha(n)["coste"])
        malas = lee(nube.dir / "casa" / "manos-malas.json", {}) or {}
        comprueba("y las dos que no valían, apuntadas para no volver a ellas", len([k for k in malas if k.isdigit()]) >= 2, malas)

        print("5c. Un permiso para todo el vídeo: lo que se deja gastar al ir a pintar la previa vale también para el final")
        os.environ.update(FALSO_RARAS="", FALSO_CIEGAS="")
        # en estas máquinas, además, el Python de Blender funciona: los fotogramas viajan en WebP (recetas/envia.py)
        suyo = Path(ENV["FABRICA_BLENDER"]).parent / "4.5"
        (suyo / "python" / "bin").mkdir(parents=True)
        (suyo / "OpenImageIO.py").write_text(OIIO, encoding="utf-8")
        (suyo / "python" / "bin" / "python3.11").write_text(f'#!/bin/sh\nPYTHONPATH="{suyo}" exec "{sys.executable}" "$@"\n', encoding="utf-8")
        (suyo / "python" / "bin" / "python3.11").chmod(0o755)
        s = "seguido"
        w = video(s, pintar="maquinas")
        realista("monta", s)
        escribe(w / "renders" / "realista" / "tiempos.json", {**lento, "tienda": {"final": 100.0}, "calle": {"final": 100.0}})
        dirige(s, [f"python3 herramientas/realista.py render {s} --previa"], [f"python3 herramientas/realista.py render {s}"], [ACABA.format(s)])
        P.encola(s, 8)
        sigue(s)
        q = ficha(s).get("presupuesto") or {}
        l = q.get("luego") or {}
        comprueba("al preguntar por la previa ya dice lo que costará el final, y hasta cuánto hay que dejarle para los dos", q.get("pide") and q["cual"] == "previa" and l.get("dolares", 0) > 0 and l["minutos"] > 0
                  and l["maquinas"] >= 1 and q["hasta"] < l["hasta"] <= 12, q)
        antes = len(P.avisos)
        P.pinta_en(s, "maquinas", l.get("hasta") or 6)
        sigue(s, 180)
        comprueba("y con eso se pintan los dos en las máquinas, sin preguntar otra vez", ficha(s)["estado"] == "terminado" and not any("permiso" in a["texto"] for a in P.avisos[antes:]) and not nube.vivas
                  and not (m := en_su_sitio(w / "renders" / "previa.mp4", 2) or en_su_sitio(w / "renders" / f"{s}.mp4", 1)) and not pintados(w, "final")["tienda"], (ficha(s)["estado"], P.avisos[antes:], m))
        viajes = [x for f in (nube.dir / "maquinas").glob("*/webp.txt") for x in f.read_text(encoding="utf-8").splitlines()]
        comprueba("y viajan en WebP sin pérdida, que pesa un tercio menos", len(viajes) >= TOTAL * 1.4 and set(viajes) == {"lossless:20"}, (len(viajes), set(viajes)))
        shutil.rmtree(suyo)

        print("5d. Lo del 30-12-2026: la previa pintada en el momento, mezclada, el informe escrito y el render final sin permiso. No está terminado")
        k = "huellas"
        w = video(k, pintar="maquinas")
        with wave.open(str(w / "voz" / "voz.wav"), "wb") as h:                # algo que suene, para poder mezclar
            h.setparams((1, 2, 8000, 0, "NONE", ""))
            h.writeframes(b"".join(int(9000 * math.sin(i / 6)).to_bytes(2, "little", signed=True) for i in range(int(8000 * DICE[-1][2]))))
        realista("monta", k)
        escribe(w / "renders" / "realista" / "tiempos.json", lento)
        sobra, mezcla = f"python3 herramientas/realista.py render {k}", f"python3 herramientas/mezcla.py videos/{k}"
        libro = dirige(k, [f"{sobra} --previa", f"{sobra} --previa", f"FABRICA_AHORA_S=9999999 {sobra} --previa --ya", f"test ! -e videos/{k}/renders/realista/pedido.json",
                           f"{mezcla} --render videos/{k}/renders/previa.mp4", f"echo '{{}}' > videos/{k}/critica.json; echo '# Estado' > videos/{k}/ESTADO.md; echo hecho > videos/{k}/INFORME.md", f"{sobra} --ya", mezcla],
                       [mezcla])
        antes, creadas = len(P.avisos), len(nube.creadas)
        P.encola(k, 8)
        sigue(k)
        f, d = ficha(k), P.estados.detalle(k)
        o = [x for y in director_falso.libro(libro) for x in y["ordenes"]]
        comprueba("pedir dos veces el mismo render es pedirlo una", "no se pide dos veces" in o[1]["sale"] and "no se pide dos veces" not in o[0]["sale"], o[1])
        comprueba("lo que se pinta en el momento deja de estar pedido", o[2]["rc"] == 0 and o[3]["rc"] == 0, o[2:4])
        comprueba("la previa se mezcla sin tomar el nombre del máster", o[4]["rc"] == 0 and (w / "renders" / "previa-con-sonido.mp4").is_file() and not (w / "renders" / f"{k}.mp4").exists(), o[4])
        comprueba("sin permiso, el render final queda pedido", o[6]["rc"] == 4 and "QUEDA PEDIDO" in o[6]["sale"] and (lee(w / "renders" / "realista" / "pedido.json") or {}).get("previa") is False, o[6])
        comprueba("y no hay máster que hacer", o[7]["rc"] == 0 and "sin render todavía" in o[7]["sale"], o[7])
        comprueba("el vídeo espera, y el panel lo llama por su nombre", f["estado"] == "permiso" and f["estado_txt"] == "Pendiente de render final" and 8 not in f["hitos"] and "master" not in d["archivos"] and d["archivos"].get("previa"),
                  (f["estado"], f["estado_txt"], f["hitos"], d["archivos"]))
        comprueba("nadie avisa de que esté terminado, ni se alquila nada", not any("terminado" in a["texto"] for a in P.avisos[antes:]) and len(nube.creadas) == creadas, P.avisos[antes:])
        comprueba("la previa no se pinta otra vez", all(len(x) == len(set(x)) for x in pintados(w, "previa").values()) and "pinta la previa" not in (w / "progreso.log").read_text(encoding="utf-8"), pintados(w, "previa"))
        comprueba("ESTADO.md dice que está pendiente", "PENDIENTE DE RENDER FINAL" in (w / "ESTADO.md").read_text(encoding="utf-8"), (w / "ESTADO.md").read_text(encoding="utf-8"))
        r = corre("fabrica.py", "estado", **os.environ)
        comprueba("y `fabrica.py estado` también", f"PENDIENTE DE RENDER FINAL: faltan {TOTAL} fotogramas" in r.dice, r.dice[-600:])
        P.pinta_en(k, "aqui")
        sigue(k)
        f = ficha(k)
        comprueba("pintado el final entero y mezclado, ahora sí", f["estado"] == "terminado" and not (m := en_su_sitio(w / "renders" / f"{k}.mp4", 1)) and "hecho y mezclado" in (w / "ESTADO.md").read_text(encoding="utf-8"),
                  (f["estado"], m if f["estado"] == "terminado" else "", (w / "progreso.log").read_text(encoding="utf-8")[-900:]))
        comprueba("con un solo render final", {a: len(x) for a, x in pintados(w, "final").items()} == {"tienda": F0, "calle": TOTAL - F0}, {a: len(x) for a, x in pintados(w, "final").items()})

        print("6. Un cambio pedido sobre un vídeo terminado también puede necesitar permiso")
        e = lee(v / "encargo.json")
        escribe(v / "encargo.json", {**e, "permiso_vast": 0})
        libro = dirige(n + "-2", [f"echo >> videos/{n}/escena/actos/tienda.py", f"python3 herramientas/realista.py render {n}"])
        antes = len(nube.creadas)
        escribe(v / "renders" / "realista" / "tiempos.json", lento)
        P.feedback(n, "Que la tienda se vea más de cerca")
        sigue(n)
        f = ficha(n)
        comprueba("se queda esperando el permiso, con el cambio abierto y sin darlo por fallado", f["estado"] == "permiso" and f["feedback"]["activo"] and "detener" in f["acciones"] and len(nube.creadas) == antes, (f["estado"], f["feedback"], f["acciones"]))
        P.accion(n, "detener")
        comprueba("si se deja, el vídeo sigue como estaba", hasta_que(lambda: ficha(n)["estado"] == "terminado", 10), ficha(n)["estado"])

        print("7. Cambiar de idea con el render en marcha, en los dos sentidos, y cortarlo")
        n = "cambia"
        v = video(n)
        realista("monta", n)
        escribe(v / "renders" / "realista" / "tiempos.json", {**lento, "tienda": {"final": 900.0}})
        hay = lambda: len(list((v / "renders" / "realista").glob("*/final/f*.png")))      # noqa: E731
        elige = lambda **k: escribe(v / "encargo.json", {**lee(v / "encargo.json"), **k})      # noqa: E731
        antes = len(nube.creadas)

        def pinta(tarda: str) -> tuple[subprocess.Popen, Path]:
            f = T / f"pinta-{len(procesos)}.log"
            procesos.append(subprocess.Popen([sys.executable, "herramientas/realista.py", "render", n], cwd=R, env={**os.environ, "FALSO_TARDA": tarda}, stdout=f.open("w"), stderr=subprocess.STDOUT))
            return procesos[-1], f

        p, f = pinta("0.25")
        hasta_que(lambda: hay() > 4)
        aqui = hay()
        comprueba("aquí, el panel enseña lo que costaría fuera", (videos._presupuesto(v) or {}).get("maquinas", 0) >= 1 and not videos._presupuesto(v)["pide"], videos._presupuesto(v))
        elige(pintar="maquinas", permiso_vast=6)
        hasta_que(lambda: nube.vivas and hay() > aqui + 12)
        comprueba("de aquí a las máquinas: siguen por donde iba", len(nube.creadas) > antes and aqui < 30 and p.poll() is None, (len(nube.creadas), aqui, f.read_text()[-500:]))
        elige(pintar="aqui")
        hasta_que(lambda: "se sigue pintando aquí" in f.read_text())
        comprueba("y de las máquinas aquí: se destruyen todas y sigue", not nube.vivas and p.poll() is None, (list(nube.vivas), f.read_text()[-500:]))
        elige(pintar="maquinas")
        hasta_que(lambda: nube.vivas)
        p.send_signal(signal.SIGTERM)
        rc = p.wait(100)
        comprueba("si lo cortan con máquinas en marcha, las suelta antes de irse", rc == 143 and not nube.vivas and not (v / "renders" / "realista" / "marcha.json").exists(), (rc, list(nube.vivas)))
        elige(pintar="aqui")
        p, f = pinta("0.01")
        comprueba("y al volver a lanzarlo acaba, con lo de todos en su sitio", p.wait(100) == 0 and not (m := en_su_sitio(v / "renders" / "render.mp4", 1)), f.read_text()[-500:])

        print("8. El proveedor de render de integraciones/, que lo deja todo en manos de realista.py")

        def proveedor(que: str, *a: object) -> dict:
            r = corre("-c", "import json, sys; sys.path.insert(0, '.')\nfrom pathlib import Path\nfrom integraciones.render.blender import Blender\n"
                      "print(json.dumps(vars(getattr(Blender(), sys.argv[1])(Path('videos/proveedor'), *map(bool, sys.argv[2:]))), default=str))", que, *a, **os.environ)
            try:
                return json.loads(r.stdout.strip().splitlines()[-1])
            except (ValueError, IndexError):
                return {"roto": r.dice[-500:]}

        v = video("proveedor")
        d = proveedor("estima")
        comprueba("estima con fotogramas medidos: aquí es gratis, y dice lo que sería fuera", d.get("dolares") == 0 and d["minutos"] > 0 and "fotogramas medidos" in d["nota"] and "alquilada" in d["nota"], d)
        d = proveedor("render", 1)
        comprueba("pinta la previa y dice dónde está", d.get("estado") == "hecho" and Path(d["salida"]) == v / "renders" / "previa.mp4" and not en_su_sitio(v / "renders" / "previa.mp4", 2) and d["coste"] == 0, d)
        escribe(v / "encargo.json", {**lee(v / "encargo.json"), "pintar": "maquinas"})
        escribe(v / "renders" / "realista" / "tiempos.json", lento)
        antes = len(nube.creadas)
        d = proveedor("render")
        comprueba("si hay que alquilar y falta el permiso, vuelve «pendiente» con el precio, sin alquilar", d.get("estado") == "pendiente" and d["detalle"].get("dolares", 0) > 0 and "PERMISO" in d["error"] and len(nube.creadas) == antes, d)
        escribe(v / "escena" / "actos" / "tienda.py", "def haz(ob:\n    pass\n")
        d = proveedor("render")
        comprueba("y si la escena está mal, dice qué falla", d.get("estado") == "fallo" and "tienda" in d["error"] and d["salida"] is None, d)

    print("9. Lo mismo, por la puerta del panel")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerto = s.getsockname()[1]
    procesos.append(subprocess.Popen([sys.executable, str(R / "panel" / "servidor.py"), "--puerto", str(puerto), "--datos", str(T / "datos-panel")], cwd=R, env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))

    galleta = {}

    def llama(ruta: str, cuerpo: dict | None = None, cabeceras: dict | None = None) -> tuple[int, dict]:
        q = urllib.request.Request(f"http://127.0.0.1:{puerto}{ruta}", data=json.dumps(cuerpo).encode() if cuerpo is not None else None,
                                   headers={"Content-Type": "application/json", **galleta, **({"X-Nocturno": "1"} if cabeceras is None else cabeceras)})
        try:
            with urllib.request.urlopen(q, timeout=20) as r:
                if g := r.headers.get("Set-Cookie"):
                    galleta["Cookie"] = g.split(";")[0]
                return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")
        except OSError:
            return 0, {}

    comprueba("arranca", bool(hasta_que(lambda: llama("/api/sesion")[0] == 200, 30)))
    comprueba("sin entrar no se puede dar permiso para gastar", llama("/api/videos/cambia/pintar", {"donde": "maquinas", "hasta": 2})[0] == 401)
    llama("/api/alta", {"clave": "clave-de-prueba-local"})
    video("dibujos", estilo="3d")
    casos = {"sin decir dónde": ("cambia", {}), "un sitio que no existe": ("cambia", {"donde": "luna"}), "más de lo que se admite": ("cambia", {"donde": "maquinas", "hasta": 500}),
             "un vídeo de otro estilo": ("dibujos", {"donde": "aqui"}), "un vídeo que no hay": ("nadie", {"donde": "aqui"})}
    for que, (x, d) in casos.items():
        c, r = llama(f"/api/videos/{x}/pintar", d)
        comprueba(f"no pasa, y dice por qué: {que}", 400 <= c < 500 and bool(r.get("error")), (c, r))
    comprueba("ni sin la cabecera del panel", llama("/api/videos/cambia/pintar", {"donde": "aqui"}, {})[0] == 403)
    c, r = llama("/api/videos/cambia/pintar", {"donde": "maquinas", "hasta": 2.5})
    e = lee(R / "videos" / "cambia" / "encargo.json")
    comprueba("lo bueno queda en su encargo", c == 200 and e["pintar"] == "maquinas" and e["permiso_vast"] == 2.5, (c, r))
except Exception:                                                            # noqa: BLE001
    import traceback
    traceback.print_exc()
    fallos.append("la prueba se ha roto")
finally:
    for p in procesos:
        if p.poll() is None:
            p.kill()
    for t in (getattr(globals().get("P"), "d", None) or {}).values():
        if t.get("pid"):
            try:
                os.killpg(int(t["pid"]), signal.SIGKILL)
            except (OSError, ValueError):
                pass
    if os.environ.get("DEJA_RESTOS") != "1":
        shutil.rmtree(T, ignore_errors=True)
    else:
        print("restos en", T)

print()
if fallos:
    print(f"✗ {len(fallos)} MAL:")
    for f in fallos:
        print("   -", f)
    sys.exit(1)
print("TODO BIEN")
