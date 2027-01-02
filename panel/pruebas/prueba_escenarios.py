"""    python panel/pruebas/prueba_escenarios.py

Los escenarios guardados del estilo «3D» (herramientas/escenarios_guardados.py) y su galería en el panel:

  - guardar un plató de un vídeo con lo suyo, y lo que no se puede guardar; sus etiquetas, sus piezas y si es del estilo nuevo o del antiguo;
  - usarlo en otro vídeo: su copia, su sitio para los cambios de ese vídeo, los usos contados, y que sin elegir ninguno todo sigue como siempre;
  - el revisor rechaza uno y queda bloqueado; recuperarlo; y eliminarlo para siempre sin tocar los vídeos que lo usan;
  - de dónde viene cada pieza del kit, y que está dicho de todas las rehechas;
  - el panel: la galería, las fotos, el Estudio y lo que no se admite.

Sin red, sin gastar y sin abrir ningún navegador (el que hace las fotos es de mentira)."""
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

ORIGEN = Path(__file__).resolve().parents[2]
sys.stdout.reconfigure(encoding="utf-8")
fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


def falla(fn, *a, **k) -> str:
    try:
        fn(*a, **k)
    except ValueError as e:
        return str(e) or "sin motivo"
    return ""


T = Path(tempfile.mkdtemp(prefix="fabrica-escenarios-"))
R, DATOS = T / "fabrica", T / "datos"
shutil.copytree(ORIGEN, R, ignore=shutil.ignore_patterns(".git", "videos", "node_modules", "datos", "__pycache__", "sonidos", "biblioteca", "claves.env"))
(T / "home").mkdir()
DATOS.mkdir()
NODO = shutil.which("node")
# el navegador que hace las fotos, de mentira: dice que está y deja una foto por cada segundo que se le pide
falso = T / "bin" / "node"
falso.parent.mkdir()
falso.write_text(f"#!{sys.executable}\n" + r'''import json, os, re, sys
a = sys.argv[2:]
if a[0] == "--navegador":
    print("/usr/bin/de-mentira"); sys.exit(0)
t = open(a[0], encoding="utf-8").read()
os.makedirs(a[2], exist_ok=True)
for s in json.loads(re.search(r"ts: (\[.*?\])", t).group(1)):
    open(a[2] + "/e-" + str(s).replace(".", "_") + ".jpg", "wb").write(b"\xff\xd8foto")
''', encoding="utf-8")
falso.chmod(0o755)
# y el que fotografía los platós de un vídeo, también: deja la página que le mandan pintar
npx = falso.with_name("npx")
npx.write_text(f"#!{sys.executable}\n" + "import os, shutil, sys\no = sys.argv[sys.argv.index('-o') + 1]\nos.makedirs(o, exist_ok=True)\nshutil.copyfile('index.html', o + '/pagina.html')\n", encoding="utf-8")
npx.chmod(0o755)
os.environ.update(NOCTURNO_DATOS=str(DATOS), HOME=str(T / "home"), USERPROFILE=str(T / "home"), FABRICA_SIN_MAQUINAS="1", PYTHONUTF8="1", PATH=f"{falso.parent}{os.pathsep}{os.environ['PATH']}")
sys.path.insert(0, str(R / "herramientas"))
import aprendizaje as A  # noqa: E402
import escenarios_guardados as E  # noqa: E402

VI = R / "videos"
lee = lambda f: json.loads(Path(f).read_text(encoding="utf-8"))      # noqa: E731


def nuevo(nombre: str, *mas: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(R / "fabrica.py"), "nuevo", nombre, "--idioma", "es-MX", "--idea", "Una prueba", *mas], capture_output=True, text=True, encoding="utf-8", cwd=R)


def plato(video: str, nombre: str, texto: str) -> Path:
    f = VI / video / "escena" / "platos" / f"{nombre}.js"
    f.write_text(texto, encoding="utf-8")
    return f


panel = None
try:
    print("guardar")
    r = nuevo("uno", "--estilo", "3d")
    comprueba("un vídeo en 3D se crea como siempre, sin escenarios en su encargo", r.returncode == 0 and "escenarios" not in lee(VI / "uno/encargo.json"), r.stderr[-300:])
    pag = VI / "uno/escena/index.html"
    comprueba("y nace en fieltro, el material que eligió el dueño", 'data-decorado="fieltro"' in pag.read_text(encoding="utf-8"))
    pag.write_text(pag.read_text(encoding="utf-8").replace('data-decorado="fieltro" ', ""), encoding="utf-8")      # desde aquí hace de vídeo de antes de elegirlo, que no dice nada
    (VI / "uno/escena/piezas").mkdir()
    (VI / "uno/escena/piezas/horno.js").write_text("import { registrar } from '../motor/src/registro.js';\nimport { Pieza } from '../motor/src/ayudas.js';\nregistrar('cocina_horno', { mundo: 'comun', op: { alto: 1 } }, (o) => new Pieza('h').fin());\n"
                                                   "registrar('cocina_mesa', { mundo: 'comun', origen: 'realista:mesa', op: {} }, (o) => new Pieza('m').fin());\n", encoding="utf-8")
    plato("uno", "cocina", "import '../piezas/horno.js';\nexport default {\n  luz: 'interior_calido',\n  sala: { ancho: 6, fondo: 5, alto: 3 },\n  piezas: [['mesa', { en: [0, 0, 0] }], ['silla', { en: [1, 0, 0] }], ['silla', { en: [-1, 0, 0] }], ['cocina_horno', {}]],\n};\n")
    comprueba("se ofrece como plató por guardar, y el de ejemplo no", [(c["video"], c["plato"]) for c in E.candidatos()] == [("uno", "cocina")], E.candidatos())
    b = VI / "uno/escena/fotos-banco/cocina"                     # como las deja el banco de verdad: un PNG grande por cámara y su hoja de contacto
    b.mkdir(parents=True)
    (b / "contact-sheet.jpg").write_bytes(b"\xff\xd8hoja")
    comprueba("sin otra cosa, su foto es la hoja de contacto", E.foto_candidato("uno", "cocina") == b / "contact-sheet.jpg")
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=1080x1920", "-frames:v", "1", str(b / "frame-00-at-0.5s.png")], check=True)
    chica = E.foto_candidato("uno", "cocina")
    hecha = chica.stat().st_mtime_ns
    ancho = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(chica)], capture_output=True, text=True).stdout.strip()
    comprueba("si están, la de la primera cámara, en pequeño y hecha una sola vez", ancho == "540,960" and E.foto_candidato("uno", "cocina").stat().st_mtime_ns == hecha and len(list(chica.parent.glob("*plato.uno*"))) == 1, ancho)
    x = E.guarda("uno", "cocina", "La cocina de la abuela", "interior, no-existe")
    comprueba("se guarda con su nombre, su etiqueta (las que existen) y sus piezas contadas", (x["id"], x["categorias"], x["piezas"], x["interior"]) == ("la_cocina_de_la_abuela", ["interior"], {"silla": 2, "mesa": 1}, True), x)
    comprueba("mientras no tenga sus fotos, lleva la del banco", x["provisional"] and not x["fotos"] and (E.carpeta() / x["id"] / "banco.jpg").read_bytes() == chica.read_bytes(), x)
    comprueba("sin decorado dicho, es del estilo antiguo", x["visual"] == "antiguo" and x["decorado"] == "clasico")
    c = E.carpeta() / x["id"]
    horno = (c / "piezas/horno.js").read_text(encoding="utf-8")
    comprueba("se lleva lo que importa, y las rutas al motor cuentan desde donde va a vivir", "'../../../motor/src/registro.js'" in horno and "'../piezas/horno.js'" in (c / "platos/cocina.js").read_text(encoding="utf-8"), horno)
    comprueba("el motor no se guarda con él", not (c / "motor").exists())
    comprueba("dice de dónde viene cada pieza suya", {p["pieza"]: p["como"] for p in x["piezas_propias"]} == {"cocina_horno": "desde_cero", "cocina_mesa": "heredada"}, x["piezas_propias"])
    comprueba("ya guardado, deja de ofrecerse", not E.candidatos())
    comprueba("dos con el mismo nombre, no", "ya hay" in falla(E.guarda, "uno", "cocina", "la cocina de la Abuela"))
    comprueba("sin nombre, no", bool(falla(E.guarda, "uno", "cocina", "  ")))
    (VI / "uno/fuera.js").write_text("export const x = 1;\n", encoding="utf-8")
    plato("uno", "fuera", "import { x } from '../../fuera.js';\nexport default { piezas: [] };\n")
    comprueba("uno que importa algo de fuera de su escena, no", "no es suyo" in falla(E.guarda, "uno", "fuera", "Fuera"))
    (VI / "uno/escena/cartel.png").write_bytes(b"x")
    plato("uno", "suelto", "export default { piezas: [['cuadro', { imagen: './cartel.png' }]] };\n")
    comprueba("ni uno que usa una imagen del vídeo, y dice cuál", "cartel.png" in falla(E.guarda, "uno", "suelto", "Suelto"))
    comprueba("ni nada con una ruta por nombre", all(falla(E.guarda, v, p, "Malo") for v, p in (("../uno", "../cocina"), ("uno", "../../encargo"), ("no-esta", "cocina"))))
    comprueba("y de lo que no se guardó no queda nada", sorted(d.name for d in E.carpeta().iterdir() if d.is_dir()) == [x["id"]])
    nuevo("plano", "--estilo", "2d")
    plato("plano", "calle", "export default { piezas: [] };\n")
    comprueba("los de un vídeo en 2D no van a esta galería", "3D" in falla(E.guarda, "plano", "calle", "Calle"))
    plato("uno", "calle", "export default {\n  decorado: 'fieltro', luz: 'dia',\n  piezas: [['farola', {}], ['buzon', {}], ['edificio', {}]],\n};\n")
    y = E.guarda("uno", "calle", "Calle mayor")
    comprueba("uno de fieltro es del estilo nuevo, y sin etiquetas se le proponen", y["visual"] == "nuevo" and y["categorias"] == ["urbano"] and y["luz"] == "dia", y)

    print("\nusarlo en otro vídeo")
    r = nuevo("dos", "--estilo", "3d", "--escenarios", "la_cocina_de_la_abuela,plaza_fieltro")
    comprueba("dos de distinto material en un vídeo, no: dice cuáles y cómo arreglarlo", r.returncode != 0 and not (VI / "dos").exists() and all(q in r.stderr for q in ("La cocina de la abuela", "La plaza de fieltro", "mismo material")), r.stderr[-300:])
    r = nuevo("par", "--estilo", "3d", "--escenarios", "calle_mayor,plaza_fieltro")
    comprueba("el encargo dice cuáles lleva", r.returncode == 0 and [q["id"] for q in lee(VI / "par/encargo.json").get("escenarios", [])] == ["calle_mayor", "plaza_fieltro"], r.stderr[-300:])
    comprueba("los demás platós de ese vídeo van del mismo material", 'data-decorado="fieltro"' in (VI / "par/escena/index.html").read_text(encoding="utf-8"))
    banco = subprocess.run([NODO, "banco.mjs", "platos/ejemplo.js"], cwd=VI / "par/escena", capture_output=True, text=True, encoding="utf-8", env={k: x for k, x in os.environ.items() if k != "FABRICA_RAIZ"}) if NODO else None
    comprueba("y el banco de pruebas los fotografía de ese material", banco and 'data-decorado="fieltro"' in (VI / "par/escena/fotos-banco/ejemplo/pagina.html").read_text(encoding="utf-8"), banco and banco.stderr[-300:])
    comprueba("a uno ya empezado tampoco se le trae uno de otro material", "mismo material" in falla(E.trae, "uno", ["plaza_liso"]) and "mismo material" in falla(E.trae, "par", ["la_cocina_de_la_abuela"]) and not (VI / "uno/escena/escenarios").exists())
    r = nuevo("dos", "--estilo", "3d", "--escenarios", "la_cocina_de_la_abuela")
    e = lee(VI / "dos/encargo.json") if r.returncode == 0 else {}
    esc = VI / "dos/escena"
    suyo = esc / "platos/la_cocina_de_la_abuela.js"
    comprueba("van en su escena: la base y su fichero para los cambios", suyo.is_file() and "...base" in suyo.read_text(encoding="utf-8") and (esc / "escenarios/la_cocina_de_la_abuela/piezas/horno.js").is_file())
    rotas = [f"{f.name}: {m}" for f in [suyo, *(esc / "escenarios").rglob("*.js")] for m in re.findall(r"(?:from|import)\s*'(\.[^']+)'", f.read_text(encoding="utf-8")) if not (f.parent / m).resolve().is_file()]
    comprueba("y todo lo que importan existe", not rotas, rotas)
    comprueba("sin sus fotos ni su ficha, que no hacen falta para pintar", not [f for f in (esc / "escenarios").rglob("*") if f.suffix in (".jpg", ".json")])
    comprueba("se cuenta el uso, con su fecha", (E.busca("la_cocina_de_la_abuela")["veces"], E.busca("la_cocina_de_la_abuela")["ultimo"][:4]) == (1, time.strftime("%Y")))
    suyo.write_text(suyo.read_text(encoding="utf-8").replace("...base,", "...base, luz: 'noche',"), encoding="utf-8")
    E.trae("dos", ["la_cocina_de_la_abuela"])
    comprueba("traerlo otra vez no pisa los cambios de ese vídeo ni cuenta dos veces", "luz: 'noche'" in suyo.read_text(encoding="utf-8") and E.busca("la_cocina_de_la_abuela")["veces"] == 1)
    comprueba("lo que vino de la galería no se ofrece para guardar", not [c for c in E.candidatos() if c["video"] in ("dos", "par")], E.candidatos())
    r = nuevo("tres", "--estilo", "2d", "--escenarios", "plaza_liso")
    comprueba("en otro estilo no se admiten, y lo dice", r.returncode != 0 and not (VI / "tres").exists() and "3D" in r.stderr + r.stdout, r.stderr[-200:])
    r = nuevo("tres", "--estilo", "3d", "--escenarios", "no_esta")
    comprueba("uno que no existe, tampoco", r.returncode != 0 and not (VI / "tres").exists())
    carta = "\n".join(E.para_carta(e, "videos/dos"))
    comprueba("la carta del director dice dónde están y que la base no se toca", "platos/la_cocina_de_la_abuela.js" in carta and "ni toques su base" in carta)
    carta = E.para_carta(lee(VI / "uno/encargo.json"), "videos/uno")
    comprueba("sin ninguno elegido no se le nombra ninguno, aunque lo haya de su mismo material: el sitio sale del guion", not carta and E.busca("la_cocina_de_la_abuela")["decorado"] == "clasico", carta)
    comprueba("a los de 2D y a los realistas no se les dice nada", not E.para_carta({"estilo": "2d"}, "v") and not E.para_carta({"estilo": "realista"}, "v"))

    print("\nrechazar, recuperar y eliminar")
    critica = VI / "dos/critica-imagen.json"
    critica.write_text(json.dumps({"vuelta": 1, "veredicto": "mejorar", "escenarios": [{"plato": "la_cocina_de_la_abuela", "motivo": "No se reconoce la cocina"}]}), encoding="utf-8")
    x = E.busca("la_cocina_de_la_abuela")
    comprueba("lo que rechaza el revisor queda marcado, con su motivo y en qué vídeo", x["rechazado"] and (x["rechazado"]["por"], x["rechazado"]["video"]) == ("revisor", "dos") and "No se reconoce" in x["rechazado"]["motivo"], x["rechazado"])
    comprueba("y no se puede usar en otro vídeo", nuevo("cuatro", "--estilo", "3d", "--escenarios", "la_cocina_de_la_abuela").returncode != 0 and not (VI / "cuatro").exists())
    (VI / "dos/critica-imagen.json").write_text(json.dumps({"vuelta": 2, "veredicto": "sale"}), encoding="utf-8")
    comprueba("si en la vuelta siguiente ya no lo rechaza, vuelve a valer", not E.busca("la_cocina_de_la_abuela")["rechazado"])
    critica.write_text(json.dumps({"vuelta": 3, "escenarios": [{"plato": "la_cocina_de_la_abuela", "motivo": "Otra vez"}]}), encoding="utf-8")
    comprueba("una persona puede decir que sí vale", not E.recupera("la_cocina_de_la_abuela")["rechazado"])
    E.rechaza("la_cocina_de_la_abuela", "Se ve vacía")
    (A.carpeta() / "biblioteca/plato-cocina").mkdir(parents=True)
    (A.carpeta() / "biblioteca/plato-cocina/ficha.json").write_text(json.dumps({"id": "plato-cocina", "tipo": "plato", "nombre": "cocina", "video": "uno", "nicho": "recetas"}), encoding="utf-8")
    comprueba("(antes, la biblioteca lo ofrecía)", len(A.buscar("cocina")) == 1)
    E.elimina("la_cocina_de_la_abuela")
    comprueba("eliminado, sus ficheros no están", not c.exists() and bool(falla(E.busca, "la_cocina_de_la_abuela")))
    comprueba("el vídeo que lo usaba conserva su copia", suyo.is_file() and (esc / "escenarios/la_cocina_de_la_abuela/platos/cocina.js").is_file())
    fila = json.loads((E.carpeta() / "eliminados.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    comprueba("queda el rastro: cuál era, por qué y qué vídeos lo usaron", (fila["nombre"], fila["motivo"], fila["videos"]) == ("La cocina de la abuela", "Se ve vacía", ["dos"]), fila)
    comprueba("y por malo, la biblioteca de aprendizaje tampoco lo ofrece, ni se propone guardarlo otra vez", not A.buscar("cocina") and not [q for q in E.candidatos() if q["plato"] == "cocina"])
    E.elimina("plaza_liso")
    comprueba("uno de la fábrica se quita sin borrar nada del código, y se recupera", (R / "motor/escenarios/plaza_liso/ficha.json").is_file() and bool(falla(E.busca, "plaza_liso")) and E.recupera("plaza_liso")["id"] == "plaza_liso")
    comprueba("nada se borra con una ruta por id", all(falla(E.elimina, i) for i in ("..", "../aprendizaje", "", "a/b", ".")) and A.carpeta().is_dir())

    print("\nlas fotos y el cambio de estilo")
    comprueba("se fotografía con sus cuatro luces", E.retrata(["calle_mayor"]) == ["calle_mayor"] and set(E.busca("calle_mayor")["fotos"]) == set(E.VISTAS))
    comprueba("pasarlo a otro decorado quita las fotos de antes", E.migra("calle_mayor", "liso")["fotos"] == {} and E.busca("calle_mayor")["decorado"] == "liso")
    comprueba("los de la fábrica ya traen las suyas", all(set(q["fotos"]) == set(E.VISTAS) for q in E.todos() if q["de_serie"]))

    # el material de serie: solo lo notan los vídeos en 3D que se crean desde que se eligió
    plato("uno", "sotano", "export default { piezas: [['barril', {}]] };\n")
    E.guarda("uno", "sotano", "El sótano")
    nuevo("serie-tres", "--estilo", "3d"), nuevo("serie-dos", "--estilo", "2d"), nuevo("serie-viejo", "--estilo", "3d", "--escenarios", "el_sotano")
    E.elimina("el_sotano")
    pagina = lambda v: (VI / v / "escena/index.html").read_text(encoding="utf-8")      # noqa: E731
    comprueba("el fieltro de serie solo vale para los vídeos nuevos en 3D", 'data-decorado="fieltro"' in pagina("serie-tres") and not any("data-decorado" in pagina(v) for v in ("serie-dos", "uno")))
    comprueba("y uno que pasa en un escenario del decorado de antes sigue entero en el de antes", 'data-decorado="clasico"' in pagina("serie-viejo"))
    print("\nde dónde viene cada pieza")
    kit, o = E.del_kit(), {q["pieza"]: q for q in A.origenes()}
    rehechas = set(re.findall(r"^rehacer\('([a-z_]+)'", (R / "motor/kit/blandas.js").read_text(encoding="utf-8"), re.M))
    comprueba("las del kit están todas", set(kit) <= set(o) and len(kit) == 168, len(kit))
    nuevas = {k for k, f in kit.items() if f == "pueblo.js"}      # las del pueblo paisa: no había otra antes
    comprueba("de cada pieza rehecha o nueva está dicho su origen, y de ninguna más", len(nuevas) == 15 and rehechas | nuevas == {k for k in kit if o[k]["como"] != "material"}, rehechas | nuevas)
    objetos = (R / "motor/taller/estudio/objetos.py").read_text(encoding="utf-8")
    se_lee = {"banco_calle": "banco de calle", "caja_fuerte": "caja fuerte", "camara_seguridad": "cámara de seguridad", "arbol": "árbol", "hilera_casas": "hilera de casas", "kiosco_parque": "kiosco de parque", "balcon_paisa": "balcón paisa"}
    comprueba("y se leen como se dicen", all(o[k]["dice"] == d for k, d in se_lee.items()), {k: o[k]["dice"] for k in se_lee})
    repetidos = {f.name for f in (R / "herramientas").glob("*.py")} & {f.name for f in (R / "motor/taller/estudio").glob("*.py")}
    comprueba("ninguna herramienta se llama como un módulo de «3D realista», que podría cargar la que no es", not repetidos, repetidos)
    comprueba("las heredadas nombran un objeto de «3D realista» que existe", all(f'"{q["de"]}"' in objetos or f"def {q['de']}" in objetos for q in o.values() if q["como"] == "heredada"))

    print("\nen el panel")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerto = s.getsockname()[1]
    panel = subprocess.Popen([sys.executable, str(R / "panel/servidor.py"), "--puerto", str(puerto), "--datos", str(DATOS)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={**os.environ, "FABRICA_CLAUDE_BIN": str(T / "no-hay-claude")})
    galleta = ""

    def pide(ruta: str, cuerpo: dict | None = None) -> tuple[int, object]:
        global galleta
        cab = {"X-Nocturno": "1", "Content-Type": "application/json", **({"Cookie": galleta} if galleta else {})}
        q = urllib.request.Request(f"http://127.0.0.1:{puerto}{ruta}", data=json.dumps(cuerpo).encode() if cuerpo is not None else None, headers=cab)
        try:
            with urllib.request.urlopen(q, timeout=60) as x:
                galleta = (x.headers.get("Set-Cookie") or "").split(";")[0] or galleta
                b = x.read()
                return x.status, json.loads(b.decode() or "{}") if "json" in x.headers.get("Content-Type", "") else b
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode() or "{}")

    for _ in range(100):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{puerto}/", timeout=2)
            break
        except OSError:
            time.sleep(0.1)
    comprueba("sin haber entrado no se enseña ni se toca", pide("/api/escenarios")[0] == 401 and pide("/api/escenarios", {"accion": "elimina", "id": "calle_mayor"})[0] == 401)
    cod, d = pide("/api/alta", {"clave": "una-clave-larga-1", "nombre": "Prueba"})
    if cod != 200:
        cod, d = pide("/api/crear-clave", {"clave": "una-clave-larga-1"})
    cod, d = pide("/api/escenarios")
    comprueba("la galería trae los guardados, con sus fotos, y los que se pueden guardar", cod == 200 and {q["id"] for q in d["escenarios"]} == {"calle_mayor", "plaza_fieltro", "plaza_liso", "plaza_paisa"} and {"fuera", "suelto"} <= {q["plato"] for q in d["candidatos"]}, d)
    plato("uno", "patio", "export default { piezas: [['pozo', {}]] };\n")
    cod, d = pide("/api/escenarios", {"accion": "guarda", "video": "uno", "plato": "patio", "nombre": "El patio", "categorias": ["medieval"]})
    comprueba("se guarda uno desde la pantalla", cod == 200 and d["id"] == "el_patio", d)
    for _ in range(60):
        d = pide("/api/escenarios")[1]
        if not d["fotos"]["haciendo"]:
            break
        time.sleep(0.1)
    comprueba("y sus fotos se hacen solas, sin esperar", all(len(q["fotos"]) == 4 for q in d["escenarios"]) and not d["fotos"]["ultimo"], d["fotos"])
    comprueba("una foto se sirve, y una ruta rara no", pide("/api/escenarios/foto/el_patio/noche")[0] == 200 and pide("/api/escenarios/foto/el_patio/ficha")[0] == 404 and pide("/api/escenarios/foto/../general")[0] in (400, 404))
    comprueba("lo que no se puede, lo dice", all(pide("/api/escenarios", q)[0] == 400 for q in ({"accion": "elimina", "id": "../x"}, {"accion": "migra", "id": "el_patio", "decorado": "otro"}, {"accion": "nada"}, {"accion": "guarda", "video": "uno", "plato": "patio", "nombre": ""})))
    comprueba("el Estudio los tiene para elegir", "el_patio" in [q["id"] for q in pide("/api/inicio")[1]["escenarios"]])
    cod, d = pide("/api/videos", {"ideas": [{"texto": "Dos vecinos y un pozo", "idioma": "es-MX", "estilo": "3d", "modo": "nada", "escenarios": ["el_patio", "../x"]}]})
    enc = lee(VI / d["nombres"][0] / "encargo.json") if cod == 200 else {}
    comprueba("un vídeo encargado con uno lo lleva en su escena", [q["id"] for q in enc.get("escenarios", [])] == ["el_patio"] and (VI / d["nombres"][0] / "escena/platos/el_patio.js").is_file(), d)
    cod, d = pide("/api/videos", {"ideas": [{"texto": "Dos vecinos en plano", "idioma": "es-MX", "estilo": "2d", "modo": "nada", "escenarios": ["el_patio"]}]})
    comprueba("en otro estilo no va, y el vídeo se crea igual", cod == 200 and "escenarios" not in lee(VI / d["nombres"][0] / "encargo.json"), d)
    cod, d = pide("/api/escenarios", {"accion": "elimina", "id": "el_patio"})
    comprueba("se elimina desde la pantalla", cod == 200 and "el_patio" not in [q["id"] for q in d["escenarios"]] and not (E.carpeta() / "el_patio").exists())
    comprueba("Aprendizaje enseña de dónde sale cada pieza", len(pide("/api/aprendizaje")[1]["origenes"]) >= 168)
finally:
    if panel:
        panel.terminate()
        panel.wait(timeout=10)
    shutil.rmtree(T, ignore_errors=True)

print("\n" + ("TODO BIEN" if not fallos else f"{len(fallos)} FALLOS: " + "; ".join(fallos)))
sys.exit(1 if fallos else 0)
