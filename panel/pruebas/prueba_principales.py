"""    python panel/pruebas/prueba_principales.py

Los personajes principales (Key, Regi y los que se guarden): que vienen de serie con la cara y el cuerpo congelados; que uno nuevo
espera la pregunta «¿guardar como personaje principal?» y qué pasa con cada respuesta; renombrar, editar, deshacer, eliminar y
recuperar; que un vídeo se lleva su copia y el director la lee en su estilo; y todo eso desde el panel (la pantalla Personajes,
el Estudio y el perfil del canal). Los retratos, con un Blender de mentira. Sin red, sin máquinas, sin Claude y sin Blender."""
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
sys.stdout.reconfigure(encoding="utf-8")
fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


def falla(hace, *a) -> str:
    """Lo que dice el ValueError de una llamada que tiene que fallar («» si no falla)."""
    try:
        hace(*a)
    except ValueError as e:
        return str(e)
    return ""


T = Path(tempfile.mkdtemp(prefix="fabrica-principales-"))
R = T / "fabrica"
shutil.copytree(ORIGEN, R, ignore=shutil.ignore_patterns(".git", "videos", "node_modules", "datos", "__pycache__", "sonidos", "biblioteca"))
os.environ.update(NOCTURNO_DATOS=str(T / "sueltos"), HOME=str(T / "home"), USERPROFILE=str(T / "home"), FABRICA_SIN_MAQUINAS="1", FABRICA_CACHE=str(T / "cache"))
(T / "home").mkdir()
sys.path.insert(0, str(R / "herramientas"))
import principales as P  # noqa: E402

panel = None
try:
    # -- la galería, sin panel
    comprueba("Key y Regi vienen de serie", [x["id"] for x in P.lista()] == ["key", "regi"], P.lista())
    a_la_vez = [subprocess.Popen([sys.executable, "-c", "import sys; sys.path.insert(0, 'herramientas'); import principales as P; print(len(P.lista()))"], cwd=R, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                 env={**os.environ, "NOCTURNO_DATOS": str(T / "a-la-vez")}) for _ in range(10)]
    salen = [p.communicate(timeout=60) for p in a_la_vez]
    comprueba("diez encargos a la vez que estrenan la galería no se pisan al escribirla", all(o.strip() == "2" for o, _ in salen), [e[-200:] for o, e in salen if o.strip() != "2"][:2])
    comprueba("se encuentran por su nombre, como se escriba", P.maestro(P.busca("KEY")) == "key_v1" and P.busca("nadie") is None)
    P.renombra("key", "Kéyla")
    comprueba("con otro nombre, las escenas que dicen el de antes siguen valiendo", P.busca("Key")["nombre"] == "Kéyla" and P.busca("kéyla")["id"] == "key")
    comprueba("dos no se llaman igual", "ya hay" in falla(P.renombra, "regi", "Kéyla"))
    comprueba("una palabra corriente («mujer», «vendedora») no es un nombre", all("corriente" in falla(P.renombra, "regi", n) for n in ("mujer", "Vendedora", "personaje_2")))
    cuerpo = P.busca("regi")["cuerpo"]
    r = P.edita("regi", {"maestro": "pelo corto rubio"})
    comprueba("cambiarle el pelo no toca su cara ni su cuerpo", r["ficha"]["maestro"] == "regi_v1" and P.busca("regi")["cuerpo"] == cuerpo)
    comprueba("cambiarle el cuerpo hace otro maestro", P.edita("regi", {"maestro": "corpulento"})["ficha"]["maestro"] == "regi_v2")
    P.deshace("regi")
    f = P.deshace("regi")
    comprueba("y se deshace, un paso cada vez, hasta como vino", P.maestro(f) == "regi_v1" and f["cuerpo"] == cuerpo and "no tiene ningún cambio" in falla(P.deshace, "regi"))
    r = P.edita("regi", {"vestuario": {"playa": "pantalón corto azul, camiseta blanca y sandalias"}, "ropa": "playa"})
    comprueba("se le añade ropa a su vestuario con una frase", r["ficha"]["ropa"] == "playa" and r["ficha"]["vestuario"]["playa"].get("calzado") == "sandalias", r)
    P.elimina("regi")
    comprueba("eliminado no vuelve solo, y se puede recuperar", P.busca("regi") is None and P.quitados() == [{"id": "regi", "nombre": "Regi"}]
              and P.restaura() == ["Regi"] and P.busca("regi")["cuerpo"] == cuerpo)

    # -- la decisión
    n = P.de_indicaciones("mujer mayor, piel morena, pelo rizado blanco, abrigo verde")["nuevo"]
    comprueba("uno nuevo espera la respuesta, con un nombre sugerido", [x["id"] for x in P.nuevos_publico()] == [n["id"]] and n["nombre_sugerido"] and len(P.lista()) == 2, n)
    cuerpo = P.nuevos()[0]["cuerpo"]
    P.decide(n["id"], True, "Doña Lía")
    comprueba("sí: su maestro queda congelado en la galería, con su nombre", P.busca("doña lía")["cuerpo"] == cuerpo and not P.nuevos())
    n = P.de_indicaciones("niña de 8 años, rubia")["nuevo"]
    x = P.nuevos()[0]
    P.decide(n["id"], False)
    comprueba("no: no entra, y no se vuelve a preguntar por la misma persona", not P.nuevos() and len(P.lista()) == 3
              and P.propone({"id": "otra", "cuerpo": x["cuerpo"], "capa": x["capa"]}) is None)
    comprueba("de una frase que no dice nada no sale nadie", "descríbelo" in falla(P.de_indicaciones, "  "))
    comprueba("un nombre que no vale no deja a nadie a medias", "ya hay" in falla(P.de_indicaciones, "hombre alto", "Regi", True) and not P.nuevos())

    # -- la copia de un vídeo y la carta del director
    v = P.para_video(["regi"], "Doña Lía y la luna")
    comprueba("un vídeo se lleva a los elegidos y a los que nombra la idea", [(x["id"], x["por"]) for x in v] == [("regi", "elegido"), ("dona_lia", "idea")], v)
    comprueba("«luna», en minúscula, no es el nombre de nadie", not P.nombrados("la luna y el regidor"))
    comprueba("sin la malla dentro", "cuerpo" not in v[0] and len(json.dumps(v[0])) < 3000, len(json.dumps(v[0])))
    comprueba("pedir a quien no está lo dice", "nadie" in falla(P.para_video, ["nadie"]))
    dos, tres = "\n".join(P.para_carta(v, "2d")), "\n".join(P.para_carta(v, "3d"))
    comprueba("la carta dice qué cambia y qué no, y su reparto en 2D", "**No** les cambies la cara" in dos and '"pelo": "corto"' in dos and "Regi" in dos and "La idea nombra a Doña Lía" in dos, dos)
    comprueba("y en 3D, el mismo reparto: hoy el dibujo y el volumen se piden igual", '"pelo": "corto"' in tres and '"modelo"' not in tres, tres)
    nadie = "\n".join(P.para_carta([], "2d"))
    comprueba("si no eligieron a ninguno, que no los saque y se los invente de la idea", "no lleva personajes principales" in nadie and all(x["nombre"] in nadie for x in P.todos()) and "a partir de la idea" in nadie, nadie)
    comprueba("a un encargo de antes, que no lo dice, nada", P.para_carta(None, "2d") == [])

    # -- desde el panel
    DATOS = T / "datos"
    DATOS.mkdir()
    falso = T / "blender-falso"
    falso.write_text(f"#!{sys.executable}\n" + '''import os, sys
from pathlib import Path
p = Path(os.environ["NOCTURNO_DATOS"]) / "principales"
if "--nuevos" in sys.argv:
    [f.with_suffix(".jpg").write_bytes(b"\\xff\\xd8retrato") for f in (p / "nuevos").glob("*.json")]
''', encoding="utf-8")
    falso.chmod(0o755)
    (T / "piezas").mkdir()
    env = {**os.environ, "PYTHONUTF8": "1", "NOCTURNO_DATOS": str(DATOS), "FABRICA_BLENDER": str(falso), "FABRICA_PIEZAS": str(T / "piezas")}
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerto = s.getsockname()[1]
    panel = subprocess.Popen([sys.executable, str(R / "panel" / "servidor.py"), "--puerto", str(puerto), "--datos", str(DATOS)], env=env,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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

    def encargo(nombre: str) -> dict:
        return json.loads((R / "videos" / nombre / "encargo.json").read_text(encoding="utf-8"))

    for _ in range(150):
        try:
            pide("/api/sesion")
            break
        except Exception:
            time.sleep(0.2)
    comprueba("la galería no se enseña sin entrar", pide("/api/principales")[0] == 401 and pide("/api/principales/foto/key")[0] == 401)
    pide("/api/alta", {"clave": "clave-de-prueba-local"})
    c, d = pide("/api/principales")
    comprueba("la pantalla Personajes trae a los de serie", c == 200 and [x["nombre"] for x in d["principales"]] == ["Key", "Regi"] and d["nuevos"] == [], d)
    c, d = pide("/api/principales", {"accion": "crea", "texto": "hombre mayor, barba blanca, camisa azul"})
    nuevo = (d.get("nuevos") or [{}])[0]
    comprueba("crear uno con una frase lo deja a la espera de la pregunta", c == 200 and len(d["nuevos"]) == 1 and len(d["principales"]) == 2, d)
    for _ in range(50):
        c, d = pide("/api/principales")
        if d["nuevos"][0]["foto"] and not d["retratos"]["haciendo"]:
            break
        time.sleep(0.1)
    comprueba("y Blender le hace su retrato", d["nuevos"][0]["foto"] and pide(f"/api/principales/foto/{nuevo['id']}")[1] == b"\xff\xd8retrato", d["retratos"])
    c, d = pide("/api/principales", {"accion": "guarda", "id": nuevo["id"], "nombre": "Regi"})
    comprueba("con un nombre que ya está, no se guarda y dice por qué", c == 400 and "ya hay" in d["error"], d)
    c, d = pide("/api/principales", {"accion": "guarda", "id": nuevo["id"], "nombre": "Ernesto"})
    comprueba("con uno libre, a la galería y con su retrato", c == 200 and d["principales"][-1]["nombre"] == "Ernesto" and d["principales"][-1]["foto"] and not d["nuevos"], d)
    comprueba("una acción que no existe, o a alguien que no está, no rompe nada", pide("/api/principales", {"accion": "vuela", "id": "key"})[0] == 400
              and pide("/api/principales", {"accion": "elimina", "id": "nadie"})[0] == 400)
    c, d = pide("/api/principales/foto/..%2F..%2Fajustes")
    comprueba("las fotos no dejan salir de su carpeta", c == 404, c)

    # -- el perfil y el Estudio
    c, d = pide("/api/perfiles")
    pr = d["perfiles"][0]
    pr["contenido"]["principales"] = ["regi", "nadie"]
    c, d = pide("/api/perfiles/principal", {"perfil": pr})
    comprueba("el perfil guarda a sus principales, y solo a los que existen", c == 200 and d["perfil"]["contenido"]["principales"] == ["regi"], d)
    base = {"modo": "nada", "nicho": "pruebas"}
    c, d = pide("/api/videos", {"ideas": [{**base, "texto": "Un vídeo del canal"}]})
    comprueba("un vídeo lleva los del perfil", c == 200 and [x["nombre"] for x in encargo(d["nombres"][0])["principales"]] == ["Regi"], d)
    c, d = pide("/api/videos", {"ideas": [{**base, "texto": "Otro con otra gente", "principales": ["key", "ernesto"]}]})
    comprueba("o los que se elijan en el Estudio", [x["nombre"] for x in encargo(d["nombres"][0])["principales"]] == ["Key", "Ernesto"], d)
    c, d = pide("/api/videos", {"ideas": [{**base, "texto": "Uno sin nadie fijo", "principales": []}]})
    comprueba("o ninguno", encargo(d["nombres"][0])["principales"] == [], d)
    a = pide("/api/principales", {"accion": "crea", "texto": "mujer joven, pelo corto rojo"})[1]["nuevos"][0]
    b = next(x for x in pide("/api/principales", {"accion": "crea", "texto": "hombre calvo con gafas"})[1]["nuevos"] if x["id"] != a["id"])
    c, d = pide("/api/videos", {"ideas": [{**base, "texto": f"Dos nuevos {i}", "principales": [a["id"], b["id"]], "guardar": {a["id"]: "Rita"}} for i in (1, 2)]})
    es = [encargo(n)["principales"] for n in d.get("nombres") or []]
    comprueba("de dos nuevos, el marcado se guarda y los dos salen en todos los vídeos de la tanda", c == 200 and len(es) == 2
              and all([x["fijo"] for x in e] == [True, False] and e[0]["nombre"] == "Rita" for e in es), d if c != 200 else es)
    c, d = pide("/api/principales")
    comprueba("el que no se marcó era solo para esos vídeos: ni en la galería ni esperando", [x["nombre"] for x in d["principales"]] == ["Key", "Regi", "Ernesto", "Rita"] and not d["nuevos"], d)
    c, d = pide("/api/videos", {"ideas": [{**base, "texto": "Con uno que ya no está", "principales": ["fantasma"]}]})
    comprueba("si uno elegido ya no está, no se crea y lo dice", c == 400 and "ya no está" in d["error"], d)
    pide("/api/principales", {"accion": "elimina", "id": "regi"})
    c, d = pide("/api/videos", {"ideas": [{**base, "texto": "Después de borrar a Regi del canal"}]})
    comprueba("si se elimina de la galería, el perfil que lo tenía sigue encargando vídeos", c == 200 and encargo(d["nombres"][0])["principales"] == [], d)
    c, d = pide("/api/inicio")
    comprueba("el Estudio recibe la galería al abrirse", [x["nombre"] for x in d["personajes"]["principales"]] == ["Key", "Ernesto", "Rita"] and d["perfiles"][0]["principales"] == [], d.get("personajes"))
finally:
    if panel:
        panel.terminate()
        panel.wait(10)
    shutil.rmtree(T, ignore_errors=True)
print("\nTODO BIEN" if not fallos else f"\n{len(fallos)} FALLOS")
sys.exit(1 if fallos else 0)
