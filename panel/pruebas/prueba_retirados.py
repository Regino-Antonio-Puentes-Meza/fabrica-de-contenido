"""    python panel/pruebas/prueba_retirados.py

Un estilo que ya no se hace («3D detallado», quitado el 31-12-2026) desaparece sin romper lo de antes (`formatos.RETIRADOS`):

  - no se ofrece, ni queda rastro suyo fuera de donde se cuenta que se quitó;
  - lo que lo pide (el Estudio, un perfil de antes, su programación, un encargo a medias) va en el estilo que lo sustituye **y se dice**: sin
    eso pasaba a 2D y nadie se enteraba;
  - un vídeo con la escena ya escrita sigue en el suyo, que lleva dentro su motor y sus personajes, y al director se le cuenta;
  - y lo que compartía con el «3D realista» sigue en su sitio.

El orquestador y el panel corren de verdad, con un director de mentira (`director_falso.py`). Sin red, sin Claude y sin máquinas."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ORIGEN = AQUI.parents[1]
sys.path.insert(0, str(AQUI))
sys.stdout.reconfigure(encoding="utf-8")
import director_falso  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


T = Path(tempfile.mkdtemp(prefix="fabrica-retirados-"))
R = T / "fabrica"
shutil.copytree(ORIGEN, R, ignore=shutil.ignore_patterns(".git", "videos", "node_modules", "datos", "__pycache__", "sonidos", "biblioteca", "claves.env"))
HOME, CUENTA = T / "home", T / "cuenta"                  # la cuenta, sin sesión: su uso no se puede leer, y no se pregunta a nadie
HOME.mkdir()
CUENTA.mkdir()
ENV = {**os.environ, "HOME": str(HOME), "USERPROFILE": str(HOME), "PYTHONUTF8": "1", "FABRICA_SIN_MAQUINAS": "1",
       "NOCTURNO_DATOS": str(T / "datos"), "FABRICA_CACHE": str(T / "cache"), "FABRICA_CLAUDE_BIN": str(director_falso.pon(T / "bin"))}
AVISO = "El estilo «3D detallado» ya no se hace: va en 3D"


def corre(*args: object, **mas: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *map(str, args)], cwd=R, env={**ENV, **mas}, capture_output=True, text=True, encoding="utf-8", timeout=120)


def json_de(codigo: str) -> dict:
    r = corre("-c", codigo)
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"error": (r.stdout + r.stderr)[-900:]}


def nuevo(nombre: str, estilo: str) -> subprocess.CompletedProcess:
    return corre("fabrica.py", "nuevo", nombre, "--idioma", "es-MX", "--nicho", "historia", "--estilo", estilo)


def encargo(nombre: str) -> dict:
    return json.loads((R / "videos" / nombre / "encargo.json").read_text(encoding="utf-8"))


def pagina(nombre: str) -> str:
    m = re.search(r'data-estilo="(\w+)"', (R / "videos" / nombre / "escena" / "index.html").read_text(encoding="utf-8"))
    return m.group(1) if m else "2d"


def de_antes(nombre: str, con_escena: bool) -> Path:
    """Un vídeo como los que se encargaron cuando el estilo existía, con su escena escrita o sin ella."""
    nuevo(nombre, "2d")
    v = R / "videos" / nombre
    (v / "encargo.json").write_text(json.dumps({**encargo(nombre), "estilo": "detallado"}, ensure_ascii=False), encoding="utf-8")
    f = v / "escena" / "index.html"
    f.write_text(f.read_text(encoding="utf-8").replace(' data-width="', ' data-estilo="detallado" data-width="', 1), encoding="utf-8")
    if con_escena:
        (v / "escena" / "actos").mkdir(exist_ok=True)
        for x in ("historia.js", "reparto.js", "actos/uno.js"):
            (v / "escena" / x).write_text("export default { ana: { modelo: 'lola' } };\n", encoding="utf-8")
    return v


def produce(nombre: str, *extra: str) -> tuple[str, str]:
    """(lo que dice la fábrica, lo que le llega al director) en una sesión de verdad."""
    ordenes = T / f"{nombre}.json"
    ordenes.write_text("[]", encoding="utf-8")
    r = corre("fabrica.py", "producir", nombre, "--hasta", "1", "--max-sesiones", "1", "--cuenta", str(CUENTA), *extra, FALSO_DIRECTOR=str(ordenes))
    dicho = director_falso.libro(ordenes)
    return r.stdout + r.stderr, dicho[-1]["entrada"] if dicho else ""


try:
    print("1. No se ofrece")
    d = json_de("""import sys, json; sys.path[:0] = ['herramientas', 'panel']; import formatos as f, esquema
print(json.dumps({'hay': list(f.estilos()), 'panel': list(esquema.esquema()['catalogos']['estilos']), 'retirados': f.RETIRADOS,
  'reglas': [f.reglas({'estilo': x})['estilo'] for x in ('detallado', '2d', '3d', 'realista', 'otro', None)] + [f.reglas({})['estilo']],
  'de': [f.estilo_de(x) for x in ('detallado', '2d', 'realista', 'otro', None)]}))""")
    comprueba("los estilos son 2D, 3D y 3D realista, en la fábrica y en el panel", d.get("hay") == ["2d", "3d", "realista"] == d.get("panel"), d)
    comprueba("cada estilo retirado lleva a uno que sí se hace", all(hoy in d.get("hay", []) and x not in d["hay"] for x, (_, hoy) in d.get("retirados", {"": ("", "")}).items()), d)
    comprueba("un encargo suyo se lee como 3D; los demás, como siempre", d.get("reglas") == ["3d", "2d", "3d", "realista", "2d", "2d", "2d"], d.get("reglas"))
    comprueba("y solo hay algo que decir del que ya no se hace", d.get("de") == [["3d", AVISO], ["2d", ""], ["realista", ""], ["otro", ""], [None, ""]], d.get("de"))

    print("2. Un encargo")
    r = nuevo("pedido", "detallado")
    comprueba("pedirlo encarga el vídeo en 3D, y lo dice", r.returncode == 0 and AVISO in r.stdout and encargo("pedido")["estilo"] == "3d" and pagina("pedido") == "3d", r.stdout + r.stderr)
    comprueba("sin los modelos que llevaba aquel estilo", not (R / "videos/pedido/escena/motor/modelos").exists())
    r = nuevo("de-siempre", "3d")
    comprueba("y con los demás no se dice nada", r.returncode == 0 and "ya no se hace" not in r.stdout, r.stdout)

    v = de_antes("a-medias", con_escena=False)
    comprueba("(el vídeo de antes está como estaban)", encargo("a-medias")["estilo"] == "detallado" == pagina("a-medias"))
    dice, carta = produce("a-medias")
    comprueba("uno de antes, sin la escena escrita, pasa a 3D al seguir con él, y se dice", encargo("a-medias")["estilo"] == "3d" == pagina("a-medias") and AVISO in dice, dice[-600:])
    comprueba("al director se le pide en 3D, y que pase lo que hubiera escrito para los personajes de antes", "**El estilo es 3D**" in carta and AVISO in carta
              and "pásalo a los de este estilo" in carta and "estilo-detallado" not in carta, carta[-900:])
    dice, carta = produce("a-medias")
    comprueba("la segunda vez ya es un vídeo en 3D como otro cualquiera", "ya no se hace" not in dice + carta and "**El estilo es 3D**" in carta, dice[-300:])
    de_antes("cortado", con_escena=False)
    dice, carta = produce("cortado", "--retomar", "conv-vieja")
    comprueba("y si retoma una conversación donde se le pidió el otro, también se entera", "se cortó desde fuera" in carta and AVISO in carta and "`estilo-3d`" in carta, carta[-600:])

    v = de_antes("hecho", con_escena=True)
    antes = (v / "encargo.json").read_bytes(), (v / "escena/index.html").read_bytes()
    dice, carta = produce("hecho")
    comprueba("con la escena escrita, sigue en el suyo: no se le toca ni el encargo ni la página", ((v / "encargo.json").read_bytes(), (v / "escena/index.html").read_bytes()) == antes
              and "ya no se hace" not in dice, dice[-300:])
    comprueba("y al director se le dice que no lo pase a otro, y dónde mirar", "sigue en el suyo" in carta and "`escena/motor/`" in carta and "**El estilo es 3D**" not in carta, carta[-900:])
    d = json_de("""import sys, json; sys.argv = ['fabrica.py']; sys.path.insert(0, '.'); import fabrica
print(json.dumps({x: 'sigue en el suyo' in fabrica._carta_cambio(fabrica.VIDEOS / x, 'más luz') for x in ('hecho', 'pedido')}))""")
    comprueba("igual al pedirle un cambio; y a los demás vídeos no se les dice nada", d == {"hecho": True, "pedido": False}, d)

    print("3. El panel")
    d = json_de("""import sys, json; sys.path.insert(0, 'panel')
from datetime import datetime; from types import SimpleNamespace; import esquema, nucleo, perfiles, trabajos
P = perfiles.Perfiles(); D = esquema.defectos()
D.update(nombre='De antes', programacion={**D['programacion'], 'activa': True, 'dias': ['lun'], 'hora': '09:00', 'por_dia': 1, 'modo': 'texto'})
D['contenido']['estilo'] = 'detallado'; D['canal']['categorias'] = ['historia']; nucleo.escribe_json(perfiles.CARPETA / 'de-antes.json', D)
class Cuentas:
    def carpeta_claude(self): return nucleo.Path(sys.argv[0] or '.').resolve()
t = trabajos.Trabajos(Cuentas(), None); t.perfiles = P; t._plan_claude = lambda: None
def avisos():
    x = [(a['video'], a['tono']) for a in t.avisos if 'ya no se hace' in a['texto']]; t.avisos.clear(); return x
def estilo(n): return nucleo.lee_json(nucleo.VIDEOS / n / 'encargo.json')['estilo']
s = {}
p = P.lee('de-antes'); s['perfil'] = [p['contenido']['estilo'], p.get('aviso_estilo')]
s['errores'] = esquema.valida(D)[1]
n = perfiles.Programador(P, t.crea, ruta=perfiles.DATOS / 'prog-prueba.json').paso(datetime(2026, 12, 28, 9, 30))
s['programado'] = [n, [estilo(x) for x in n], avisos()]
n = t.crea([{'texto': 'la peste negra', 'perfil': 'de-antes', 'modo': 'nada'}]); s['con_perfil'] = [n, estilo(n[0]), avisos()]
n = t.crea(trabajos.limpia_ideas([{'texto': 'el gran incendio', 'estilo': 'detallado', 'modo': 'nada'}])); s['estudio'] = [n, estilo(n[0]), avisos()]
n = t.crea(trabajos.limpia_ideas([{'texto': 'la gran muralla', 'perfil': 'de-antes', 'estilo': '2d', 'modo': 'nada'}])); s['otro'] = [n, estilo(n[0]), avisos()]
copia = P.duplica('de-antes'); s['copia'] = [copia['contenido']['estilo'], 'aviso_estilo' in copia]
p = P.guarda('de-antes', p); f = nucleo.lee_json(perfiles.CARPETA / 'de-antes.json')
s['guardado'] = [p['contenido']['estilo'], 'aviso_estilo' in p, f['contenido']['estilo'], 'aviso_estilo' in f]
trabajos.corre = lambda *a, **k: SimpleNamespace(returncode=0, stdout='proceso 4242', stderr='')
def lanza(n): t.lanza(n, 3); return avisos()
for n in ('hecho', 'pedido', 'empieza'):
    if n == 'empieza':
        e = nucleo.VIDEOS / n; e.mkdir(); nucleo.escribe_json(e / 'encargo.json', {**nucleo.lee_json(nucleo.VIDEOS / 'hecho' / 'encargo.json'), 'nombre': n})
    s['lanza_' + n] = lanza(n)
print(json.dumps(s))""")
    comprueba("un perfil de antes se abre en 3D y sin errores, y lo dice hasta que se guarda", d.get("perfil") == ["3d", AVISO] and not d.get("errores")
              and d.get("guardado") == ["3d", False, "3d", False] and d.get("copia") == ["3d", False], d)
    uno = lambda x: bool(x) and len(x[0]) == 1 and x[2] == [[x[0][0], "warn"]]      # noqa: E731
    comprueba("lo que encarga solo su programación va en 3D, y el panel avisa", uno(d.get("programado")) and d["programado"][1] == ["3d"], d.get("programado", d))
    comprueba("lo que se encarga con él en el Estudio, igual", uno(d.get("con_perfil")) and d["con_perfil"][1] == "3d", d.get("con_perfil", d))
    comprueba("y lo que llega de un Estudio abierto desde antes", uno(d.get("estudio")) and d["estudio"][1] == "3d", d.get("estudio", d))
    comprueba("si se elige otro estilo a mano, ese, y no se avisa de nada", (d.get("otro") or [0, 0, 0])[1:] == ["2d", []], d.get("otro", d))
    comprueba("al lanzar uno de antes se avisa si va a cambiar; si tiene la escena escrita, no", d.get("lanza_empieza") == [["empieza", "warn"]] and d.get("lanza_hecho") == [] == d.get("lanza_pedido"), d)

    print("4. No queda rastro, y lo compartido sigue")
    # dónde se puede nombrar: donde se cuenta que se quitó, en su prueba y en los ficheros del «3D realista», que no se tocaron
    PUEDEN = ("herramientas/formatos.py", "panel/pruebas/prueba_retirados.py", "panel/ayuda/02-un-video.md", "docs/", "motor/VERSIONES.md", "motor/taller/")
    SUYO = re.compile(r"3D detallado|estilo-detallado|personaje_detallado|referencias/detallado|motor/modelos|['\"|]detallado\b", re.I)
    rastro = []
    for f in R.rglob("*"):
        rel = f.relative_to(R).as_posix()
        if f.suffix in (".py", ".js", ".mjs", ".md", ".json", ".html", ".css", ".sh", ".txt") and f.is_file() and not rel.startswith(("videos/", "formato/referencias/", *PUEDEN)):
            rastro += [f"{rel}: {m.group(0)}" for m in [SUYO.search(f.read_text(encoding="utf-8", errors="replace"))] if m]
    comprueba("nadie más lo nombra ni usa sus ficheros", not rastro, rastro[:12])
    quedan = [x for x in ("motor/modelos", "motor/src/personaje_detallado.js", "motor/taller/animal.py", ".claude/skills/estilo-detallado") if (R / x).exists()]
    comprueba("ni quedan sus personajes, su material, sus fotos ni su skill", not quedan, quedan)
    faltan = [x for x in ("motor/taller/persona.py", *(f"motor/taller/fichas/{n}.json" for n in ("lola", "mateo", "amara", "bruno", "rosa", "ramon", "lucia", "leo"))) if not (R / x).is_file()]
    comprueba("el «3D realista» sigue teniendo el taller y las ocho fichas de las que salen sus cuerpos", not faltan, faltan)
finally:
    shutil.rmtree(T, ignore_errors=True)

print("\n" + ("TODO BIEN" if not fallos else f"{len(fallos)} FALLOS: " + "; ".join(fallos)))
sys.exit(1 if fallos else 0)
