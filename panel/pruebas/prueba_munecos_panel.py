"""    python panel/pruebas/prueba_munecos_panel.py

Los muñecos de la casa (herramientas/munecos.py) en el panel:

  - la galería: los nueve de la fábrica, con su foto, su humor, su voz y a quién se parece más cada uno; aparte de las personas, que siguen como estaban;
  - uno nuevo a partir de una frase, su foto en segundo plano, corregirlo, guardarlo o no; y lo guardado, fijo;
  - la ropa de los de «Semillas»: guardarles un conjunto, elegir el que llevan siempre, y su foto; y de qué país es la voz de cada uno;
  - oírlos con su velocidad, y con otra antes de cambiársela;
  - el Estudio y el perfil del canal: en un vídeo en 3D van con su cuerpo y su voz; en otro estilo no salen, y se dice.

Con un Cartesia y un navegador de mentira: sin red, sin gastar, sin Claude y sin abrir ninguno. El resto, en prueba_munecos.py."""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ORIGEN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.stdout.reconfigure(encoding="utf-8")
from cartesia_falso import CartesiaFalso, catalogo, ficha  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


lee = lambda f: json.loads(Path(f).read_text(encoding="utf-8"))      # noqa: E731
T = Path(tempfile.mkdtemp(prefix="fabrica-munecos-panel-"))
R = T / "fabrica"
shutil.copytree(ORIGEN, R, ignore=shutil.ignore_patterns(".git", "videos", "node_modules", "datos", "__pycache__", "sonidos", "biblioteca", "claves.env"))
(T / "home").mkdir()
SERIE = {f.stem: lee(f) for f in (R / "motor/munecos/fichas").glob("*.json")}
LETRA = {"mujer": "F", "hombre": "M"}
C = CartesiaFalso(catalogo() + [ficha(v["nombre"].title(), LETRA[f["sexo"]], {"en": "en-US"}.get(i, i), "Voz de un muñeco", v["ficha"], v["id"]) for f in SERIE.values() for i, v in f["voces"].items()])
os.environ.update(NOCTURNO_DATOS=str(T / "sueltos"), HOME=str(T / "home"), USERPROFILE=str(T / "home"), FABRICA_SIN_MAQUINAS="1", PYTHONUTF8="1", **C.entorno(T / "cache"))
sys.path.insert(0, str(R / "herramientas"))
import voces as V  # noqa: E402
NUEVE = ["catalejo", "ocurrencio", "yavoy", "farandula", "edredona", "tulipa", "bellotti", "hojarasco", "guisandra"]
VI = R / "videos"

panel = None
try:
    DATOS = T / "datos"
    DATOS.mkdir()
    # el navegador que hace las fotos, de mentira: contesta que está y deja una foto de un color por cada muñeco que se le pide
    falso = T / "bin" / "node"
    falso.parent.mkdir()
    falso.write_text(f"#!{sys.executable}\n" + '''import os, re, subprocess, sys
a = sys.argv[2:]
if a[0] == "--navegador":
    print("/usr/bin/de-mentira"); sys.exit(0)
os.makedirs(a[2], exist_ok=True)
for n in re.findall(r\'"nombre": "([a-z0-9_-]+\\.jpg)"\', open(a[0], encoding="utf-8").read()):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=orange:s=72x86", "-frames:v", "1", a[2] + "/" + n], check=True)
''', encoding="utf-8")
    falso.chmod(0o755)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerto = s.getsockname()[1]
    panel = subprocess.Popen([sys.executable, str(R / "panel/servidor.py"), "--puerto", str(puerto), "--datos", str(DATOS)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             env={**os.environ, "NOCTURNO_DATOS": str(DATOS), "PATH": f"{falso.parent}{os.pathsep}{os.environ['PATH']}", "FABRICA_CLAUDE_BIN": str(T / "no-hay-claude")})
    galleta = ""

    def pide(ruta: str, cuerpo: dict | None = None) -> tuple[int, object]:
        global galleta
        cab = {"X-Nocturno": "1", "Content-Type": "application/json", **({"Cookie": galleta} if galleta else {})}
        q = urllib.request.Request(f"http://127.0.0.1:{puerto}{ruta}", data=json.dumps(cuerpo).encode() if cuerpo is not None else None, headers=cab)
        try:
            with urllib.request.urlopen(q, timeout=200) as x:
                galleta = (x.headers.get("Set-Cookie") or "").split(";")[0] or galleta
                b = x.read()
                return x.status, json.loads(b.decode() or "{}") if "json" in x.headers.get("Content-Type", "") else b
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode() or "{}")

    def con_foto() -> dict:
        """Los muñecos, cuando ya se han hecho las fotos que faltaran."""
        for _ in range(100):
            d = pide("/api/munecos")[1]
            if not d["retratos"]["haciendo"]:
                break
            time.sleep(0.1)
        return d
    de = lambda n: lee(VI / n / "encargo.json")["principales"]      # noqa: E731
    muneco = lambda **k: pide("/api/munecos", k)      # noqa: E731
    encarga = lambda **k: pide("/api/videos", {"ideas": [{"modo": "nada", "nicho": "pruebas", "idioma": "es-MX", "modo_voces": "dialogo", "voz": "", **k}]})      # noqa: E731
    for _ in range(150):
        try:
            pide("/api/sesion")
            break
        except OSError:
            time.sleep(0.2)
    comprueba("sin entrar no se enseñan", all(pide(x)[0] == 401 for x in ("/api/munecos", "/api/munecos/foto/catalejo", "/api/munecos/muestra?id=catalejo&idioma=es-MX")))
    pide("/api/alta", {"clave": "clave-de-prueba-local"})
    c, d = pide("/api/munecos")
    comprueba("la galería trae a los nueve con su foto, sus colores, su humor y su voz entera", c == 200 and [x["id"] for x in d["principales"]] == NUEVE
              and all(x["foto"] and len(x["paleta"]) >= 4 and x["humor"] and x["voces"] and all(set(V.PERFIL) <= set(v) for v in x["voces"].values()) for x in d["principales"]), [x["id"] for x in d.get("principales", [])])
    comprueba("dice a quién se le cambia la ropa, qué tiene y de qué país es", {x["id"]: len(x["vestuario"]) for x in d["principales"] if x["liso"]} == dict.fromkeys(NUEVE[5:], 3) and not any(x["vestuario"] for x in d["principales"] if not x["liso"])
              and [x["acentos"][0] for x in d["principales"] if x["acentos"]] == ["es-PR", "es-AR"])
    comprueba("y a qué personaje conocido se parece más cada uno, que nunca es demasiado", all(x["parecido"]["pasa"] and x["parecido"]["cuantos"] <= x["parecido"]["tope"] and x["parecido"]["con"] for x in d["principales"]))
    c, i = pide("/api/inicio")
    comprueba("en el Estudio van aparte de las personas, que siguen como estaban", [x["id"] for x in i["personajes"]["munecos"]["principales"]] == NUEVE and all(x["solo"] == "3d" for x in i["personajes"]["munecos"]["principales"])
              and [x["id"] for x in i["personajes"]["principales"]] == ["key", "regi"] and [x["id"] for x in pide("/api/principales")[1]["principales"]] == ["key", "regi"])
    comprueba("las fotos son fotos, y no dejan salir de su carpeta", pide("/api/munecos/foto/yavoy")[1][:2] == b"\xff\xd8" and pide("/api/munecos/foto/..%2F..%2Ffichas%2Fyavoy.json")[0] == 404 and pide("/api/munecos/foto/nadie")[0] == 404)
    comprueba("las de su ropa, también", pide("/api/munecos/foto/tulipa/lluvia")[1][:2] == b"\xff\xd8" and pide("/api/munecos/foto/tulipa/lluvia")[1] != pide("/api/munecos/foto/tulipa")[1] and [pide(f"/api/munecos/foto/tulipa/{x}")[0] for x in ("nada", "..%2F..%2Ffichas%2Fyavoy.json", "../yavoy")] == [404] * 3)
    dura = lambda q, i="edredona": len(pide(f"/api/munecos/muestra?id={i}&idioma=es-MX" + q)[1]) / 88200      # noqa: E731
    va = {i: SERIE[i]["voces"]["es-MX"].get("velocidad", SERIE[i]["habla"]["velocidad"]) for i in ("edredona", "catalejo")}
    comprueba("se oye con su velocidad, y con otra antes de cambiársela", dura("") > dura("&velocidad=1.3") > 0.1 and abs(dura("") / dura("&velocidad=1.3") - 1.3 / va["edredona"]) < 0.03)
    # el maullido de Catalejo (1,23 s y su pausa) no corre: lo que corre es lo que dice detrás
    a, b = (dura(q, "catalejo") - 1.3 for q in ("", "&velocidad=1.3"))
    comprueba("a quien hace su ruido de verdad le corre la voz, y no el ruido", a > b > 0.1 and abs(a / b - 1.3 / va["catalejo"]) < 0.03, (a, b, va))
    comprueba("si no se puede oír, dice por qué", [pide(f"/api/munecos/muestra?id={a}")[0] for a in ("catalejo&idioma=es-MX&velocidad=9", "catalejo&idioma=es-MX&tono=x", "nadie&idioma=es-MX", "catalejo&idioma=xx")] == [404] * 4
              and "0.8" in pide("/api/munecos/muestra?id=catalejo&idioma=es-MX&velocidad=9")[1]["error"])

    c, d = muneco(accion="crea", texto="un erizo verde con guantes rojos, muy tímido, y con sombrero", estilo="fieltro")
    n = d["nuevos"][0] if c == 200 else {}
    comprueba("de una frase sale uno que espera la pregunta, y lo que no se sabe hacer se dice", c == 200 and d["id"] == n["id"] and len(d["principales"]) == 9 and any("sombrero" in x for x in d["avisos"]), d.get("error") or d["avisos"])
    d = con_foto()
    comprueba("con su foto, hecha en segundo plano", d["nuevos"][0]["foto"] and pide(f"/api/munecos/foto/{n['id']}")[1][:2] == b"\xff\xd8", d["retratos"])
    c, d = muneco(accion="corrige", id=n["id"], texto="los guantes azules")
    comprueba("se corrige con palabras y se deshace", c == 200 and d["nuevos"][0]["paleta"] != n["paleta"] and muneco(accion="deshace", id=n["id"])[1]["nuevos"][0]["paleta"] == n["paleta"], d.get("error"))
    comprueba("no puede llamarse como otro, ni muñeco ni persona, ni una persona como un muñeco", [muneco(accion="guarda", id=n["id"], nombre=x)[0] for x in ("Yavoy", "Key", "Perro")] == [400] * 3
              and "muñeco" in pide("/api/principales", {"accion": "crea", "texto": "hombre mayor", "nombre": "Catalejo", "principal": True})[1]["error"])
    c, d = muneco(accion="guarda", id=n["id"], nombre="Púas", idioma="es-MX")
    puas = next((x for x in d.get("principales", []) if x["nombre"] == "Púas"), {})
    comprueba("guardado, está en la galería con su voz ya puesta", c == 200 and not d["nuevos"] and puas["voces"]["es-MX"]["id"] and "fijos" in d["dice"], d.get("error"))
    comprueba("y con su foto", all(x["foto"] for x in con_foto()["principales"]))
    c, d = muneco(accion="corrige", id="puas", texto="más alto")
    comprueba("su dibujo ya no se toca", c == 400 and "congelado" in d["error"], d)
    c, d = muneco(accion="voz", id="puas", idioma="es-MX", velocidad=1.05)
    c2, d2 = muneco(accion="voz", id="puas", idioma="es-MX", velocidad=1.05, a_proposito=True)
    comprueba("ni su voz, si no se dice a propósito", c == 400 and "fija" in d["error"] and c2 == 200 and d2["principales"][-1]["voces"]["es-MX"]["velocidad"] == 1.05, (d, d2.get("error")))
    c, d = muneco(accion="elimina", id="farandula")
    comprueba("se quita y se recupera a uno de la fábrica", c == 200 and d["quitados"] == [{"id": "farandula", "nombre": "Farándula"}] and [x["id"] for x in muneco(accion="restaura", id="farandula")[1]["principales"]] == [*NUEVE, "puas"])
    comprueba("una acción que no existe, o a alguien que no está, no rompe nada", muneco(accion="vuela", id="yavoy")[0] == 400 and muneco(accion="elimina", id="nadie")[0] == 400 and muneco(accion="edita", id="yavoy", cambios="x")[0] == 400)

    c, d = muneco(accion="ropa", id="tulipa", cambios={"Playa": "camiseta celeste, pantalón corto petróleo"}, puesto="Playa")
    t = next((x for x in con_foto()["principales"] if x["id"] == "tulipa"), {})
    comprueba("a uno de «Semillas» se le guarda un conjunto y se le deja puesto; la galería lo enseña con él", c == 200 and t["puesto"] == "Playa" and [x["nombre"] for x in t["vestuario"]] == ["Lluvia", "Fiesta", "Granja", "Playa"] and all(x["foto"] for x in t["vestuario"])
              and pide("/api/munecos/foto/tulipa")[1] == pide("/api/munecos/foto/tulipa/playa")[1] != pide("/api/munecos/foto/tulipa/-")[1], d.get("error") or t.get("vestuario"))
    c, d = encarga(texto="A la playa", principales=["tulipa", "bellotti"], estilo="3d")
    e = de(d["nombres"][0]) if c == 200 else []
    arriba = lambda i: lee(VI / d["nombres"][0] / f"escena/motor/munecos/{i}.json")["huella"]      # noqa: E731
    comprueba("y en un vídeo sale con esa ropa, y él con la suya", len(e) == 2 and e[0]["ropa"] == "Playa" and arriba("tulipa") != lee(R / "motor/munecos/modelos/tulipa.json")["huella"] and arriba("bellotti") == lee(R / "motor/munecos/modelos/bellotti.json")["huella"], d)
    comprueba("lo que no es ropa, o a quien no se le cambia, dice por qué", all(c == 400 and q in d["error"] for (c, d), q in ((muneco(accion="ropa", id="tulipa", cambios={"X": "zzz"}), "No entiendo"), (muneco(accion="ropa", id="yavoy", cambios={"X": "un gorro"}), "fieltro"),
              (muneco(accion="ropa", id="tulipa", cambios="x"), "Falta decir"), (muneco(accion="ropa", id="tulipa", puesto="Boda"), "Boda"))))
    c, d = muneco(accion="pais", id="tulipa", idioma="es-MX", pais="es-CO")
    t = next((x for x in d.get("principales", []) if x["id"] == "tulipa"), {})
    comprueba("se le cambia el país de la voz, y uno que no existe no vale", c == 200 and t["acentos"][0] == "es-CO" and t["voces"]["es-CO"]["id"] and [muneco(accion="pais", id="tulipa", idioma="es-MX", pais=a)[0] for a in ("en-GB", "xx", 3)] == [400] * 3, d.get("error"))
    c, d = muneco(accion="restaura", id="tulipa")
    comprueba("y vuelve a ser la de la fábrica", c == 200 and [(x["puesto"], len(x["vestuario"]), x["acentos"][0]) for x in d["principales"] if x["id"] == "tulipa"] == [("", 3, "es-PR")], d.get("error"))

    c, d = encarga(texto="El caso del ruido en el armario", principales=["catalejo", "key"], estilo="3d")
    e = de(d["nombres"][0]) if c == 200 else []
    comprueba("elegidos en el Estudio, un muñeco y una persona van juntos en un vídeo en 3D, él con su cuerpo y su voz", [x["nombre"] for x in e] == ["Catalejo", "Key"] and e[0]["voces"]["es-MX"]["velocidad"] and (VI / d["nombres"][0] / "escena/motor/munecos/catalejo.bin").is_file(), d)
    c, d = encarga(texto="Lo mismo", principales=["catalejo"], estilo="2d")
    comprueba("en otro estilo no se crea, y dice por qué", c == 400 and "solo existe en el estilo 3D" in d["error"], d)
    c, d = encarga(texto="Catalejo busca su queso", principales=[], estilo="2d")
    comprueba("si solo lo nombra la idea, se crea sin él y el panel lo avisa", c == 200 and de(d["nombres"][0]) == [] and any("solo sale en el estilo 3D" in x["texto"] for x in pide("/api/inicio")[1]["avisos"]), pide("/api/inicio")[1]["avisos"])
    c, d = encarga(texto="Catalejo busca su queso", principales=[], estilo="3d")
    comprueba("y en 3D, al nombrarlo sale él", c == 200 and [(x["nombre"], x["por"]) for x in de(d["nombres"][0])] == [("Catalejo", "idea")], d)
    a = muneco(accion="crea", texto="una rana morada con ojos amarillos")[1]["id"]
    b = muneco(accion="crea", texto="un oso celeste con pañuelo rojo")[1]["id"]
    c, d = encarga(texto="Dos nuevos en la charca", principales=[a, b], estilo="3d", guardar={a: "Croquis"})
    e, ahora = de(d["nombres"][0]) if c == 200 else [], pide("/api/munecos")[1]
    comprueba("de dos nuevos, el marcado queda en la galería y el otro solo en ese vídeo, los dos con su cuerpo dentro", [(x["nombre"] == "Croquis", x["fijo"]) for x in e] == [(True, True), (False, False)] and ahora["principales"][-1]["nombre"] == "Croquis" and not ahora["nuevos"]
              and all((VI / d["nombres"][0] / f"escena/motor/munecos/{x['muneco']}.bin").is_file() for x in e), d if c != 200 else e)

    pr = pide("/api/perfiles")[1]["perfiles"][0]
    guarda = lambda estilo: pide(f"/api/perfiles/{pr['id']}", {"perfil": {**pr, "contenido": {**pr["contenido"], "estilo": estilo, "principales": ["yavoy", "key", "nadie"]}}})      # noqa: E731
    salen = lambda: [x["id"] for x in de(pide("/api/videos", {"ideas": [{"texto": "Un vídeo del canal", "modo": "nada"}]})[1]["nombres"][0])]      # noqa: E731
    c, d = guarda("3d")
    comprueba("el perfil del canal los guarda, y sus vídeos en 3D los llevan", c == 200 and d["perfil"]["contenido"]["principales"] == ["yavoy", "key"] and salen() == ["yavoy", "key"], d)
    guarda("2d")
    comprueba("si el perfil es de otro estilo, sus vídeos salen sin ellos y sin fallar", salen() == ["key"])
finally:
    if panel:
        panel.terminate()
        panel.wait(10)
    C.apaga()
    shutil.rmtree(T, ignore_errors=True)
print("\nTODO BIEN" if not fallos else f"\n{len(fallos)} FALLOS: " + "; ".join(fallos))
sys.exit(1 if fallos else 0)
