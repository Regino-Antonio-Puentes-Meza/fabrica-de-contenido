"""    python panel/pruebas/prueba_modelar.py

Los objetos del «3D realista» que modela la fábrica (`herramientas/modelar.py`, `panel/modelos.py`): que el código que escribe Claude se lee antes de correrlo y solo
puede usar lo de la casa; que lo que falla en Blender o se mide mal vuelve a Claude; que nada entra en la librería sin que alguien lo apruebe, ni gasta cupo
sin que alguien lo pida; y las órdenes del panel. Claude y Blender, de mentira: ni red, ni cupo, ni tarjeta."""
from __future__ import annotations

import json
import os
import shutil
import signal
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
T = Path(tempfile.mkdtemp(prefix="fabrica-modelar-"))
R = T / "fabrica"
shutil.copytree(ORIGEN, R, ignore=shutil.ignore_patterns(".git", "videos", "node_modules", "datos", "__pycache__", "sonidos", "biblioteca", "claves.env"))
sys.path[:0] = [str(R / "panel" / "pruebas"), str(R / "herramientas")]
import blender_falso  # noqa: E402
import claude_pregunta_falso as CF  # noqa: E402

for c in ("home", "piezas", "libreria", "datos"):
    (T / c).mkdir()
CLAUDE = T / "claude"
contesta = lambda *turnos, **q: CF.pon(CLAUDE, {"turnos": list(turnos), **q})      # noqa: E731
ENV = dict(HOME=str(T / "home"), USERPROFILE=str(T / "home"), NOCTURNO_DATOS=str(T / "datos"), FABRICA_CACHE=str(T / "cache"), FABRICA_BLENDER=str(blender_falso.pon(T / "blender")),
           FABRICA_PIEZAS=str(T / "piezas"), FABRICA_LIBRERIA=str(T / "libreria"), FABRICA_CLAUDE_BIN=str(contesta("nada")), FABRICA_SIN_MAQUINAS="1", PYTHONUTF8="1")
os.environ.update(ENV)
import memoria  # noqa: E402
import modelar as M  # noqa: E402

fallos: list[str] = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""), flush=True)
    if not ok:
        fallos.append(que)


def falla(hace, *a) -> str:
    """Lo que dice el ValueError de una llamada que tiene que fallar («» si no falla)."""
    try:
        hace(*a)
    except ValueError as e:
        return str(e)
    return ""


def cubo(cuerpo: str = "", falso: dict | None = None, dec: str = '@objeto_de("cubo", "cocina", "balde", "cubeta")') -> str:
    return f'''{dec}
def cubo(c):
    H = material("Chapa del cubo", "#8d959b", 0.4, 0.9, 0.3); torno("Cuba", c, [(0, 0), (0.11, 0), (0.15, 0.30), (0.145, 0.30), (0.105, 0.01), (0, 0.01)], (0, 0, 0), H)
    tubo("Asa", c, [(0.15 * np.cos(a), 0, 0.28 + 0.14 * np.sin(a)) for a in np.linspace(0, np.pi, 15)], 0.004, ac())
{cuerpo}''' + (f"    # FALSO: {json.dumps(falso, ensure_ascii=False)}\n" if falso else "")


bloque = lambda c, antes="Aquí va.": f"{antes}\n```python\n{c}```"      # noqa: E731
pide = lambda n, veces=3, cat="cocina", tam=(0.35, 0.35, 0.4): [memoria.falta(f"{n}_01", f"escena_{i}", cat, tam) for i in range(veces)]      # noqa: E731
procesos: list[subprocess.Popen] = []
try:
    print("1. Lo que puede usar un código: se lee antes de correrlo")
    hay = M._casa()[0]
    comprueba("los objetos de la casa pasan la revisión", len(hay) > 20 and not [n for n, d in hay.items() if M.revisa(d["codigo"], n)[1]], [(n, M.revisa(d["codigo"], n)[1]) for n, d in hay.items() if M.revisa(d["codigo"], n)[1]][:2])
    comprueba("uno escrito como ellos, también", not M.revisa(cubo(), "cubo")[1], M.revisa(cubo(), "cubo")[1])
    comprueba("sobra repetir los import de la casa", not M.revisa("import numpy as np\nfrom formas import caja, tubo\n" + cubo("    from comun import malla\n"), "cubo")[1])
    malos = {"import os": "    import os\n", "abrir un fichero": '    open("/etc/passwd")\n', "ejecutar texto": '    exec("1")\n', "bpy": "    bpy.ops.wm.quit_blender()\n", "leer con numpy": '    np.load("x")\n',
             "llegar a las clases de Python": "    ().__class__.__bases__\n", "llegar a Blender por un objeto": '    caja("a", c, (1, 1, 1), (0, 0, 0), ac()).id_data\n', "getattr": '    getattr(np, "load")\n',
             "format": '    "{0.x}".format(c)\n', "un bucle sin fin": "    while True: pass\n", "tapar un fallo": "    try: ac()\n    except Exception: pass\n", "un nombre que no existe": "    esfera(c)\n", "globales": "    global np\n",
             "los de dentro": "    __builtins__\n"}
    comprueba("nada de ficheros, de módulos ni de bucles sin fin", all(M.revisa(cubo(x), "cubo")[1] for x in malos.values()), [k for k, x in malos.items() if not M.revisa(cubo(x), "cubo")[1]])
    comprueba("ni órdenes fuera de la función", M.revisa(cubo() + "cubo(1)\n", "cubo")[1] and M.revisa("print(1)\n" + cubo(), "cubo")[1])
    comprueba("lo que no es Python se dice con su línea", "línea" in M.revisa("def (:\n", "cubo")[1][0])
    otro = M.revisa(cubo(dec='@objeto_de("Cubo de fregar", "Cocina", "Balde", "cubo", "mesa", "balde", "barreño",\n           agarre={"largo": 0.3, "arriba": [0, 0, 0.4], "abajo": [0, 0, 0.3]})'), "cubo", lambda p: p == "mesa")
    comprueba("el nombre lo pone la escena que lo pidió, y no se le quitan palabras a otro objeto", not otro[1] and otro[0].startswith('@objeto_de("cubo", "cocina", "balde", "barreno", agarre={'), otro[0].splitlines()[0])
    comprueba("a Claude se le explican todas las piezas, con lo que dice el código de cada una", all(f"{p}(" in M._oficio("cubo") for p in ("caja", "torno", "cilindro", "hueco", "tubo", "perfil", "bulto", "espejo", "malla"))
              and "Suelo" not in M._piezas() and M._piezas().count("\n    ") >= 7)

    print("2. De encargarlo a tenerlo en la librería")
    corre = lambda *a: subprocess.run([sys.executable, "herramientas/modelar.py", *a], cwd=R, capture_output=True, text=True, encoding="utf-8", timeout=100)      # noqa: E731
    pide("cubo")
    contesta(bloque(cubo("    import os\n")), bloque(cubo("    x = 1 / 0\n")), bloque(cubo(falso={"sueltas": [["Asa", 0.023]], "suelo": 0.04})), bloque(cubo(), "Bajo el asa hasta el borde."), "BIEN: un cubo de chapa con su asa.")
    r = corre("haz", "cubo_01", "de chapa, con asa")
    l, e = CF.recibido(CLAUDE), M.estado("cubo")
    comprueba("sale, y espera el visto bueno", r.returncode == 0 and e["estado"] == "espera" and e["consultas"] == 5 and e["version"] == 2 and not e["avisos"], (r.stdout[-500:], r.stderr[-300:], e))
    comprueba("lo que pide quien lo encarga y lo que miden las escenas le llegan a Claude", "de chapa, con asa" in l[0]["textos"][0] and "0.35 × 0.35 × 0.4" in l[0]["textos"][0] and "```python" in l[0]["textos"][0])
    comprueba("sin herramientas, sin carpeta y sin dejar la conversación", all(x["args"][x["args"].index("--tools") + 1] == "" and "--no-session-persistence" in x["args"] and x["aqui"] == [] for x in l))
    comprueba("lo que no se puede usar vuelve sin abrir Blender", "import" in l[1]["textos"][0] and not l[1]["fotos"] and "1 / 0" not in l[1]["textos"][0])
    comprueba("si Blender no lo monta, le llega el fallo, sin rutas de esta máquina", "ZeroDivisionError" in l[2]["textos"][0] and "/un/sitio" not in l[2]["textos"][0], l[2]["textos"][0][:400])
    comprueba("mira las cuatro fotos y lo que se ha medido mal", len(l[3]["fotos"]) == 4 and "«Asa» no toca nada: queda a 2,3 cm" in l[3]["textos"][-1] and "flota 4,0 cm" in l[3]["textos"][-1] and "lata de refresco" in l[3]["textos"][-1], l[3]["textos"][-1][:600])
    comprueba("y las nuevas, cuando lo corrige", l[4]["fotos"] != l[3]["fotos"] and "Las medidas están bien" in l[4]["textos"][-1])
    comprueba("queda lo que dice de él", e["nota"] == "Un cubo de chapa con su asa.", e["nota"])
    comprueba("hasta que no se aprueba, no está en la librería y sigue pendiente", not (T / "libreria" / "objetos").exists() and [x["objeto"] for x in memoria.por_modelar()] == ["cubo"])
    contesta(bloque(cubo("    # el asa, de alambre\n"), "El asa es ahora de alambre."))
    e = M.corrige("cubo", "el asa, de alambre")
    x = CF.recibido(CLAUDE)[-1]
    comprueba("corregirlo con palabras: la frase, el código y las fotos, y una sola consulta", e["version"] == 3 and e["consultas"] == 6 and "«el asa, de alambre»" in x["textos"][-1] and "Chapa del cubo" in x["textos"][-1] and len(x["fotos"]) == 4
              and "de alambre" in (M.sitio("cubo") / "pieza.py").read_text(encoding="utf-8") and e["pide"] == "de chapa, con asa", (e, x["textos"][-1][:300]))
    contesta({"falla": "You've hit your usage limit"})
    e = M.corrige("cubo", "más alto")
    comprueba("si se acaba el cupo a mitad, no se pierde lo que había", e["estado"] == "espera" and e["version"] == 3 and "cupo" in " ".join(e["avisos"]) and M.foto("cubo", "frente"), e)
    e = M.aprueba("cubo")
    j = json.loads((T / "libreria" / "libreria.json").read_text(encoding="utf-8"))
    comprueba("aprobado: en la librería, con sus sinónimos, y las escenas lo encuentran", (T / "libreria" / "objetos" / "cubo.blend").is_file() and j["cubo"]["palabras"] == ["balde", "cubeta"]
              and M.LB.busca("balde_02", M.LB.indice(T / "libreria")) == "cubo", j)
    comprueba("deja de estar pendiente, y su código queda guardado por si se rehace la librería", not memoria.por_modelar() and list(memoria.modelados()) == ["cubo"])
    comprueba("no se hace dos veces, ni con otro nombre", "ya está aprobado" in falla(M.haz, "cubo") and "ya lo tiene" in falla(M.haz, "balde"), (falla(M.haz, "cubo"), falla(M.haz, "balde")))
    M.quita("cubo")
    comprueba("y se puede quitar", not (T / "libreria" / "objetos" / "cubo.blend").exists() and "cubo" not in json.loads((T / "libreria" / "libreria.json").read_text(encoding="utf-8")) and not M.lista())

    print("3. Cuando no sale")
    pide("jarra")
    contesta(bloque(cubo("    import os\n", dec='@objeto_de("jarra", "cocina")')))
    e = M.haz("jarra")
    comprueba("seis consultas como mucho, y se dice por qué no ha salido", e["estado"] == "fallo" and e["consultas"] == M.CONSULTAS and "import" in e["dice"] and not e.get("version"), e)
    comprueba("lo que no ha salido no se aprueba", "no está esperando" in falla(M.aprueba, "jarra"))
    contesta(bloque(cubo(falso={"sueltas": [["Asa", 0.02]]}, dec='@objeto_de("jarra", "cocina")')))
    e = M.haz("jarra")
    comprueba("tres veces en Blender como mucho; lo que siga mal se le dice a quien lo aprueba", e["estado"] == "espera" and e["version"] == 3 and e["avisos"] == ["«Asa» no toca nada: queda a 2,0 cm de la pieza más cercana"], e)
    M.descarta("jarra")
    comprueba("descartar no deja nada, y sigue pendiente", not M.sitio("jarra").exists() and [x["objeto"] for x in memoria.por_modelar()] == ["jarra"])
    M.LIMITE, limite = 1.5, M.LIMITE
    contesta(bloque(cubo("    # CUELGA\n", dec='@objeto_de("jarra", "cocina")')), {"falla": "ya está"})
    t0 = time.time()
    e = M.haz("jarra")
    M.LIMITE = limite
    comprueba("un código que no acaba nunca se corta, y se le dice a Claude", time.time() - t0 < 20 and "tarda demasiado" in CF.recibido(CLAUDE)[-1]["textos"][0], (time.time() - t0, e))
    contesta("nada", tarda=30)
    procesos.append(p := subprocess.Popen([sys.executable, "herramientas/modelar.py", "haz", "jarra"], cwd=R, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True))
    while memoria._lee(M.sitio("jarra") / "estado.json", {}).get("estado") != "trabajando":      # apuntado, y no solo con el cerrojo cogido
        time.sleep(0.05)
    comprueba("dos a la vez, no", M.estado("jarra")["estado"] == "trabajando" and "ya se está modelando" in falla(M.haz, "jarra"), M.estado("jarra"))
    os.killpg(p.pid, signal.SIGKILL)
    p.wait()
    comprueba("si se corta a medias, se nota y se puede volver a pedir", M.estado("jarra")["estado"] == "fallo" and "cortó" in M.estado("jarra")["dice"], M.estado("jarra"))
    M.descarta("jarra")

    print("4. Desde el panel")
    pide("farol", 2)
    (T / "datos" / "claude").mkdir(exist_ok=True)
    (T / "datos" / "claude" / ".credentials.json").write_text(json.dumps({"claudeAiOauth": {"accessToken": "mentira", "refreshToken": "mentira", "expiresAt": 32503680000000, "subscriptionType": "max"}}), encoding="utf-8")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerto = s.getsockname()[1]
    registro = (T / "panel.log").open("w")
    panel = subprocess.Popen([sys.executable, str(R / "panel" / "servidor.py"), "--puerto", str(puerto), "--datos", str(T / "datos")], stdout=registro, stderr=subprocess.STDOUT, cwd=R,
                             env={**os.environ, "HTTPS_PROXY": "http://127.0.0.1:9", "no_proxy": "127.0.0.1"})
    procesos.append(panel)
    galleta = ""

    def llama(ruta: str, cuerpo: dict | None = None, cabeceras: dict | None = None):
        global galleta
        q = urllib.request.Request(f"http://127.0.0.1:{puerto}{ruta}", data=None if cuerpo is None else json.dumps(cuerpo).encode(),
                                   headers={"Content-Type": "application/json", "Cookie": galleta, **({"X-Nocturno": "1"} if cabeceras is None else cabeceras)})
        try:
            with urllib.request.urlopen(q, timeout=30) as r:
                if c := r.headers.get("Set-Cookie"):
                    galleta = c.split(";")[0]
                b = r.read()
                return r.status, json.loads(b) if "json" in r.headers.get("Content-Type", "") else b
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")
        except OSError:
            return 0, {}

    fin = time.time() + 30
    while time.time() < fin and llama("/api/sesion")[0] != 200:
        time.sleep(0.2)
    comprueba("sin entrar no se puede gastar cupo", llama("/api/objetos", {"accion": "modelar", "objeto": "jarra"})[0] == 401)
    llama("/api/alta", {"clave": "clave-de-prueba-local"})
    c, d = llama("/api/generaciones")
    comprueba("Aprendizaje dice a cuál le toca", c == 200 and {x["objeto"]: x["toca"] for x in d["por_modelar"]} == {"jarra": True, "farol": False} and d["modelos"] == [] and d["no_modela"] == "", d)
    comprueba("ni sin la cabecera del panel", llama("/api/objetos", {"accion": "modelar", "objeto": "jarra"}, {})[0] == 403)
    antes = len(CF.recibido(CLAUDE))
    malas = {"uno que aún no toca": {"accion": "modelar", "objeto": "farol"}, "uno que nadie pide": {"accion": "modelar", "objeto": "../../claves"}, "aprobar lo que no está": {"accion": "aprobar", "objeto": "jarra"},
             "otra cosa": {"accion": "borra", "objeto": "jarra"}}
    comprueba("no se puede pedir, y dice por qué", all(r[0] == 400 and r[1].get("error") for r in (llama("/api/objetos", x) for x in malas.values())), [llama("/api/objetos", x) for x in malas.values()])
    comprueba("y ahí no se ha gastado nada", len(CF.recibido(CLAUDE)) == antes)
    contesta(bloque(cubo(dec='@objeto_de("jarra", "cocina", "jarron")')), "BIEN: una jarra.", tarda=1.0)
    c, d = llama("/api/objetos", {"accion": "modelar", "objeto": "jarra", "texto": "de cristal"})
    comprueba("al pulsar «Modelar» empieza, y se ve", c == 200 and [(x["objeto"], x["estado"]) for x in d["modelos"]] == [("jarra", "trabajando")], d)
    comprueba("de uno en uno", llama("/api/objetos", {"accion": "modelar", "objeto": "jarra"})[0] == 400)
    fin = time.time() + 60
    while time.time() < fin and (x := llama("/api/generaciones")[1]["modelos"][0])["estado"] == "trabajando":
        time.sleep(0.2)
    comprueba("acaba esperando el visto bueno", x["estado"] == "espera" and x["version"] == 1 and x["consultas"] == 2 and x["pide"] == "de cristal", x)
    comprueba("sus fotos se ven, y solo esas", all(llama(f"/api/objetos/jarra/{f}")[0] == 200 for f in M.FOTOS) and llama("/api/objetos/jarra/pieza")[0] == 404 and llama("/api/objetos/..%2f..%2fclaves/frente")[0] == 404)
    c, d = llama("/api/objetos", {"accion": "aprobar", "objeto": "jarra"})
    comprueba("aprobarlo lo mete en la librería", c == 200 and d["modelos"][0]["estado"] == "aprobado" and [x["objeto"] for x in d["por_modelar"]] == ["farol"] and (T / "libreria" / "objetos" / "jarra.blend").is_file(), d["modelos"])
    c, d = llama("/api/objetos", {"accion": "quitar", "objeto": "jarra"})
    comprueba("y quitarlo lo saca", c == 200 and d["modelos"] == [] and not (T / "libreria" / "objetos" / "jarra.blend").exists(), d)
finally:
    for p in procesos:
        if p.poll() is None:
            p.kill()
            p.wait()
    if not fallos:
        shutil.rmtree(T, ignore_errors=True)

print("\nTODO BIEN" if not fallos else f"\n{len(fallos)} FALLOS: {fallos}\n{T}")
sys.exit(1 if fallos else 0)
