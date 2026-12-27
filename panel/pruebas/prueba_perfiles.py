"""    python panel/pruebas/prueba_perfiles.py

Los perfiles de canal y la programación, con el panel de verdad sobre una copia de la fábrica (encargar un vídeo escribe
en videos/): que el primer perfil se hace solo con los ajustes de antes; que el esquema sale entero; que lo que no vale no
se guarda y dice dónde está mal; crear, cambiar, duplicar y archivar; que un vídeo encargado con un perfil lleva en su
encargo lo de ese perfil; que /api/ajustes ya no guarda cualquier cosa; y que la programación encarga cada turno una vez,
dentro de su ventana, turnando las categorías. Sin red, sin máquinas y sin Claude."""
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


T = Path(tempfile.mkdtemp(prefix="fabrica-perfiles-"))
R = T / "fabrica"
shutil.copytree(ORIGEN, R, ignore=shutil.ignore_patterns(".git", "videos", "node_modules", "datos", "__pycache__", "sonidos", "biblioteca"))
DATOS = T / "datos"
DATOS.mkdir()
HOME = T / "home"
HOME.mkdir()
# unos ajustes de antes de los perfiles: el perfil principal tiene que salir con esto
(DATOS / "ajustes.json").write_text(json.dumps({"produccion": {"idioma": "es-MX", "modelo": "claude-fable-5-2", "voces": {"es-MX": "mateo"}}}),
                                    encoding="utf-8")
ENV = {**os.environ, "HOME": str(HOME), "USERPROFILE": str(HOME), "PYTHONUTF8": "1", "FABRICA_SIN_MAQUINAS": "1",
       "NOCTURNO_DATOS": str(DATOS)}

with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    puerto = s.getsockname()[1]
p = subprocess.Popen([sys.executable, str(R / "panel" / "servidor.py"), "--puerto", str(puerto), "--datos", str(DATOS)], env=ENV,
                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
base = f"http://127.0.0.1:{puerto}"
galleta = ""


def pide(ruta: str, cuerpo: dict | None = None) -> tuple[int, dict]:
    global galleta
    cab = {"X-Nocturno": "1", "Content-Type": "application/json"}
    if galleta:
        cab["Cookie"] = galleta
    r = urllib.request.Request(base + ruta, data=json.dumps(cuerpo).encode() if cuerpo is not None else None, headers=cab,
                               method="POST" if cuerpo is not None else "GET")
    try:
        with urllib.request.urlopen(r, timeout=200) as x:
            g = (x.headers.get("Set-Cookie") or "").split(";")[0]
            galleta = g or galleta
            return x.status, json.loads(x.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or "{}")


def encargo(nombre: str) -> dict:
    try:
        return json.loads((R / "videos" / nombre / "encargo.json").read_text(encoding="utf-8"))
    except OSError:
        return {}


try:
    for _ in range(150):
        try:
            pide("/api/sesion")
            break
        except Exception:
            time.sleep(0.2)
    c, _ = pide("/api/alta", {"clave": "clave-de-prueba-local"})
    comprueba("se entra al panel de prueba", c == 200 and galleta, c)

    # -- el perfil de antes
    c, d = pide("/api/perfiles")
    pr = (d.get("perfiles") or [{}])[0]
    comprueba("hay un perfil, «Principal», hecho solo", c == 200 and len(d.get("perfiles") or []) == 1 and pr.get("id") == "principal"
              and pr.get("nombre") == "Principal", d)
    comprueba("con el idioma, la voz y el modelo de los ajustes de antes", pr.get("canal", {}).get("idioma") == "es-MX"
              and pr["canal"].get("voz") == "mateo" and pr.get("costes", {}).get("modelo") == "claude-fable-5-2", pr)
    comprueba("y lo de siempre en lo demás: vertical, las cuatro plataformas (YouTube primero), historia, sin programar",
              pr.get("formato", {}).get("clave") == "vertical" and pr.get("plataformas", {}).get("activas", [""])[0] == "youtube"
              and len(pr["plataformas"]["activas"]) == 4 and pr["contenido"]["tipo"] == "historia" and not pr["programacion"]["activa"], pr)
    c, ini = pide("/api/inicio")
    comprueba("/api/inicio trae los perfiles para el Estudio", [x["id"] for x in ini.get("perfiles") or []] == ["principal"], ini.get("perfiles"))

    # -- el esquema
    c, e = pide("/api/config/esquema")
    rutas = {x["ruta"] for x in e.get("campos") or []}
    comprueba("el esquema: seis secciones, sus campos y los de cada plataforma",
              [s["clave"] for s in e.get("secciones") or []] == ["canal", "contenido", "formato", "plataformas", "costes", "programacion"]
              and {"canal.idioma", "formato.clave", "costes.tope_vast", "programacion.modo", "plataformas.opciones.youtube.hashtags",
                   "plataformas.opciones.facebook.firma"} <= rutas, sorted(rutas))
    comprueba("y sus catálogos (57 acentos, los nichos, los formatos, las plataformas)", len(e.get("catalogos", {}).get("idiomas") or {}) == 57
              and "historia" in (e["catalogos"].get("nichos") or {}) and "libre" in e["catalogos"]["formatos"]
              and e["catalogos"]["plataformas"]["youtube"]["principal"], list((e.get("catalogos") or {}).keys()))
    comprueba("cada campo con su título y su ayuda", all(x.get("titulo") and x.get("ayuda") for x in e.get("campos") or []))

    # -- lo que no vale
    malo = {**pr, "nombre": "Malo", "formato": {**pr["formato"], "clave": "horizontal"}}
    c, d = pide("/api/perfiles", {"perfil": malo})
    comprueba("horizontal con plataformas no se guarda, y dice dónde", c == 400 and "formato.clave" in (d.get("errores") or {}), d)
    c, d = pide("/api/perfiles", {"perfil": {**pr, "nombre": "x" * 61, "canal": {**pr["canal"], "idioma": "klingon"},
                                             "costes": {**pr["costes"], "tope_vast": -3},
                                             "plataformas": {**pr["plataformas"], "opciones": {**pr["plataformas"]["opciones"], "youtube": {
                                                 "hashtags": ["uno", "dos", "tres", "cuatro"], "firma": ""}}}}})
    er = d.get("errores") or {}
    comprueba("ni un nombre largo, un idioma que no existe, un tope negativo o más hashtags fijos de los que caben",
              c == 400 and {"nombre", "canal.idioma", "costes.tope_vast", "plataformas.opciones.youtube.hashtags"} <= set(er), er)
    c, d = pide("/api/perfiles")
    comprueba("y no queda nada a medias", len(d.get("perfiles") or []) == 1)

    # -- crear, cambiar, duplicar, archivar
    nuevo = json.loads(json.dumps(pr))
    nuevo.update(nombre="La panadería de Ana", inventado={"no": "se guarda"})
    nuevo["canal"].update(nicho="pan artesano", idioma="es-ES", voz="")
    nuevo["contenido"] = {"tipo": "anuncio", "descripcion": "Panadería de barrio con masa madre; abre a las 7."}
    nuevo["tono"] = {"clave": "cercano", "nota": "tutea"}
    nuevo["formato"] = {"clave": "cuadrado", "ancho": 1920, "alto": 1080, "duracion": 25, "duracion_max": 28}
    nuevo["plataformas"]["activas"] = []
    nuevo["costes"]["tope_vast"] = 1.25
    c, d = pide("/api/perfiles", {"perfil": nuevo})
    pn = d.get("perfil") or {}
    comprueba("se crea un perfil (cuadrado, sin plataformas, un anuncio)", c == 200 and pn.get("id") == "panaderia-ana", (c, d.get("errores"), pn.get("id")))
    comprueba("y lo que no es del esquema se queda fuera", "inventado" not in pn and pn.get("contenido", {}).get("tipo") == "anuncio")
    pn["canal"]["categorias"] = ["historia", "ciencia"]
    pn["programacion"] = {"activa": True, "dias": ["sab", "lun"], "hora": "07:30", "por_dia": 1, "modo": "guion"}
    c, d = pide("/api/perfiles/panaderia-ana", {"perfil": pn})
    comprueba("se cambia, con su programación (los días en orden)", c == 200 and d["perfil"]["programacion"]["dias"] == ["lun", "sab"], d.get("errores"))
    comprueba("y el panel dice sus próximos turnos", len(d.get("programacion", {}).get("panaderia-ana", {}).get("proximos") or []) == 5, d.get("programacion"))
    c, d = pide("/api/perfiles/panaderia-ana/accion", {"accion": "duplicar"})
    comprueba("duplicar hace una copia sin programación", c == 200 and d["perfil"]["nombre"] == "La panadería de Ana (copia)"
              and not d["perfil"]["programacion"]["activa"] and d["perfil"]["id"] != "panaderia-ana", d.get("perfil", {}).get("id"))
    copia = d.get("perfil", {}).get("id", "")
    c, d = pide("/api/perfiles/principal/accion", {"accion": "archivar"})
    comprueba("el principal no se archiva", c == 400, d)
    c, d = pide(f"/api/perfiles/{copia}/accion", {"accion": "archivar"})
    comprueba("la copia sí, y sale como archivada", c == 200 and d["perfil"]["archivado"])
    c, ini = pide("/api/inicio")
    comprueba("y el Estudio ya no la ofrece", copia not in [x["id"] for x in ini.get("perfiles") or []], ini.get("perfiles"))
    c, d = pide("/api/perfiles/no-existe", {"perfil": pn})
    comprueba("cambiar uno que no existe, no", c == 400)
    c, d = pide("/api/perfiles/..%2Fajustes/accion", {"accion": "duplicar"})
    comprueba("ni con una ruta rara", c in (400, 404))

    # -- encargar con un perfil
    c, d = pide("/api/videos", {"ideas": [{"texto": "el pan de masa madre", "perfil": "panaderia-ana", "modo": "nada", "programado": "x"}]})
    n = (d.get("nombres") or [""])[0]
    e = encargo(n)
    comprueba("un vídeo con el perfil de la panadería se crea", c == 200 and e, d)
    comprueba("y lleva su formato, su contenido, su tono, su tope, sin plataformas, y quién lo encargó",
              e.get("formato") == {"clave": "cuadrado", "ancho": 1080, "alto": 1080} and e.get("plataformas") == []
              and e.get("contenido", {}).get("tipo") == "anuncio" and "masa madre" in e["contenido"]["descripcion"]
              and e.get("tono") == {"clave": "cercano", "nota": "tutea"} and e.get("tope_vast") == 1.25
              and e.get("duracion_max") == 28 and e.get("perfil", {}).get("id") == "panaderia-ana" and e.get("nicho") == "pan artesano", e)
    comprueba("el fichero del perfil de usar y tirar no se queda en datos/", not list(DATOS.glob("perfil-*.json")))
    t = json.loads((DATOS / "trabajos.json").read_text(encoding="utf-8")).get(n, {})
    comprueba("y el panel apunta de qué perfil es (lo de «programado» no lo pone quien encarga)", t.get("perfil") == "panaderia-ana"
              and not t.get("programado"), t)
    c, d = pide("/api/videos", {"ideas": [{"texto": "un herrero y su yunque", "modo": "nada"}]})
    e = encargo((d.get("nombres") or [""])[0])
    comprueba("sin perfil, el principal (con su voz y su modelo)", e.get("idioma") == "es-MX" and e.get("voz") == "mateo"
              and e.get("modelo") == "claude-fable-5-2" and len(e.get("plataformas") or []) == 4, e)
    c, d = pide("/api/videos", {"ideas": [{"texto": "otra", "perfil": "no-existe", "modo": "nada"}]})
    comprueba("con un perfil que no existe, no se crea", c == 400, d)

    # -- los ajustes de siempre ya no guardan cualquier cosa
    c, d = pide("/api/ajustes", {"cambios": {"produccion": {"tope_cupo": 500}}})
    comprueba("/api/ajustes: un tope del cupo de 500 no se guarda", c == 400, d)
    c, d = pide("/api/ajustes", {"cambios": {"produccion": {"tope_cupo": 80}}})
    comprueba("uno de 80, sí", c == 200 and d.get("ajustes", {}).get("produccion", {}).get("tope_cupo") == 80, d)
finally:
    p.terminate()
    try:
        p.wait(timeout=10)
    except subprocess.TimeoutExpired:
        p.kill()

# -- la programación, con el reloj en la mano (otro proceso, sin servidor)
prog = r"""
import sys, json
from datetime import datetime
sys.path.insert(0, sys.argv[1])
import perfiles, esquema
P = perfiles.Perfiles()
d = esquema.defectos(); d["nombre"] = "Programado"
d["canal"]["categorias"] = ["historia", "ciencia"]
d["programacion"] = {"activa": True, "dias": ["lun"], "hora": "09:00", "por_dia": 2, "modo": "guion"}
pid = P.guarda(None, d)["id"]
pedidos = []
def encarga(ideas):
    pedidos.append(ideas[0]); return [f"v{len(pedidos)}"]
g = perfiles.Programador(P, encarga, ruta=perfiles.DATOS / "prog-prueba.json")
lunes = datetime(2026, 12, 28, 9, 30)                      # un lunes, media hora después del turno
r1 = g.paso(lunes)
r2 = g.paso(datetime(2026, 12, 28, 10, 45))                 # el mismo turno, otra vez: nada
r3 = g.paso(datetime(2027, 1, 4, 11, 30))                   # el lunes siguiente, dos horas y media tarde: se salta
r4 = g.paso(datetime(2026, 12, 29, 9, 30))                  # un martes: no toca
g2 = perfiles.Programador(P, encarga, ruta=perfiles.DATOS / "prog-prueba.json")   # el panel se reinicia
r5 = g2.paso(datetime(2026, 12, 28, 10, 0))                 # ya hecho: no se repite
r6 = g2.paso(datetime(2027, 1, 11, 9, 0))                   # el otro lunes, a su hora en punto
print(json.dumps({"r": [r1, r2, r3, r4, r5, r6], "nichos": [x["nicho"] for x in pedidos], "modos": [x["modo"] for x in pedidos],
                  "perfil": [x["perfil"] for x in pedidos], "prox": perfiles.proximos(P.lee(pid), 3, datetime(2026, 12, 28, 9, 30))}))
"""
dp = T / "datos-prog"
dp.mkdir()
r = subprocess.run([sys.executable, "-c", prog, str(R / "panel")], env={**ENV, "NOCTURNO_DATOS": str(dp)}, capture_output=True,
                   text=True, encoding="utf-8", timeout=120)
try:
    g = json.loads(r.stdout.strip().splitlines()[-1])
except (ValueError, IndexError):
    g = {"error": r.stderr[-800:]}
rr = g.get("r") or [[]] * 6
comprueba("un turno encarga los vídeos que dice (2), una sola vez", rr[0] == ["v1", "v2"] and rr[1] == [], g)
comprueba("dos horas y media tarde, ese turno se salta (no se acumulan atrasados)", rr[2] == [], g)
comprueba("un día que no es suyo, nada", rr[3] == [], g)
comprueba("tras reiniciar el panel, lo hecho no se repite", rr[4] == [], g)
comprueba("y el turno siguiente, a su hora en punto, sí", rr[5] == ["v3", "v4"], g)
cats = [x.split(":")[0] for x in g.get("nichos") or []]
comprueba("las categorías van por turnos (una, la otra, la una…)", len(cats) == 4 and set(cats) == {"Historia", "Ciencia"}
          and cats[0] != cats[1] and cats[0] == cats[2] and cats[1] == cats[3], cats)
comprueba("cada uno con el modo del perfil (guion) y su perfil", set(g.get("modos") or []) == {"guion"} and len(set(g.get("perfil") or [])) == 1, g)
comprueba("los próximos turnos, los lunes a las 09:00", g.get("prox") == ["2027-01-04 09:00", "2027-01-11 09:00", "2027-01-18 09:00"], g.get("prox"))
# -- Fable no entra en el plan Pro (con Pro, solo pagando aparte): con una cuenta Pro no se encarga ni se lanza con él
plan = r"""
import sys, json
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import nucleo, trabajos
carpeta = Path(sys.argv[2])
class Cuentas:
    def carpeta_claude(self): return carpeta
t = trabajos.Trabajos(Cuentas(), None)
salida = {}
for tipo in ("pro", "max"):
    (carpeta / ".credentials.json").write_text(json.dumps({"claudeAiOauth": {"subscriptionType": tipo, "rateLimitTier": "default_claude_max_5x" if tipo == "max" else ""}}))
    salida[tipo] = t._plan_claude()
    try:
        if tipo == "pro":
            t.crea([{"texto": "una idea", "modelo": "claude-fable-5-2", "idioma": "es-ES"}])
        salida[tipo + "_crea"] = "creado"
    except trabajos.ErrorTrabajo as e:
        salida[tipo + "_crea"] = str(e)
    if tipo == "pro":                      # un vídeo de la copia que ya llevaba Fable: no se lanza (y si se lanzara, en la copia)
        v = nucleo.VIDEOS / "con-fable"; v.mkdir(parents=True, exist_ok=True)
        (v / "encargo.json").write_text(json.dumps({"nombre": "con-fable", "modelo": "claude-fable-5-2"}))
        try:
            t.lanza("con-fable", 3); salida["pro_lanza"] = "lanzado"
        except trabajos.ErrorTrabajo as e:
            salida["pro_lanza"] = str(e)
# una cuenta que acaba de pasar de Pro a Max: su sesión aún dice «pro», pero lo que dice Claude ahora manda
import costes
(carpeta / ".credentials.json").write_text(json.dumps({"claudeAiOauth": {"subscriptionType": "pro", "rateLimitTier": "default_claude_pro"}}))
costes._PLAN_VIVO[carpeta.resolve().name] = {"tipo": "max", "tier": "default_claude_max_20x"}
salida["vivo"] = t._plan_claude()
salida["vivo_precio"] = costes.plan_actual(carpeta)["precio"]
costes._PLAN_VIVO.clear()
salida["fable_max"] = nucleo.modelo_en_plan("claude-fable-5-2", "max_5x")
salida["opus_pro"] = nucleo.modelo_en_plan("claude-opus-5-5", "pro")
salida["sin_plan"] = nucleo.modelo_en_plan("claude-fable-5-2", None)
print(json.dumps(salida))
"""
dpl = Path(tempfile.mkdtemp(prefix="fabrica-plan-"))
(dpl / "cuenta").mkdir()
r = subprocess.run([sys.executable, "-c", plan, str(R / "panel"), str(dpl / "cuenta")], env={**ENV, "NOCTURNO_DATOS": str(dpl / "datos")},
                   capture_output=True, text=True, encoding="utf-8", timeout=120)
try:
    pl = json.loads(r.stdout.strip().splitlines()[-1])
except (ValueError, IndexError):
    pl = {"error": r.stderr[-800:]}
comprueba("el plan de la cuenta se lee de su sesión (pro, max_5x)", pl.get("pro") == "pro" and pl.get("max") == "max_5x", pl)
comprueba("un cambio de plan (Pro a Max) se ve sin volver a iniciar sesión: manda lo que dice Claude ahora",
          pl.get("vivo") == "max_20x" and pl.get("vivo_precio") == 200.0, pl)
comprueba("con Pro, un vídeo con Fable no se encarga, y dice por qué y qué hacer", "no entra en el plan Pro" in str(pl.get("pro_crea"))
          and "Opus 5.5" in str(pl.get("pro_crea")), pl)
comprueba("ni se lanza uno que ya lo llevara (antes de gastar nada)", "no entra en el plan Pro" in str(pl.get("pro_lanza")), pl)
comprueba("con Max, Fable sí; con Pro, Opus sí; sin plan conocido, no se bloquea", pl.get("fable_max") == "" and pl.get("opus_pro") == ""
          and pl.get("sin_plan") == "", pl)
shutil.rmtree(dpl, ignore_errors=True)
shutil.rmtree(T, ignore_errors=True)

print("\n" + ("TODO BIEN" if not fallos else f"{len(fallos)} FALLOS: " + "; ".join(fallos)))
sys.exit(1 if fallos else 0)
