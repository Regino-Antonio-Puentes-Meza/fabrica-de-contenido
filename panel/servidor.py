"""El panel web de la Fábrica de Contenido. Sin dependencias: solo la biblioteca de Python.

    python panel/servidor.py                       en este ordenador: http://127.0.0.1:8420
    python panel/servidor.py --host 0.0.0.0        para entrar desde otra máquina (detrás de HTTPS, en la VPS)
    python panel/servidor.py --puerto 8500

La primera vez pide crear una contraseña: mientras no la hay, entrar por la dirección de siempre lleva a crearla (el dueño,
21-11-2026: sin enlace especial; el instalador da la dirección normal). Hasta el 21-11-2026 un servidor abierto pedía además
un enlace de alta con una clave de un solo uso; esos enlaces siguen abriendo (la clave ya no se mira). Lo que se pierde:
entre instalar y crear la contraseña, quien llegue antes a esa dirección puede crearla él.

Las páginas viven en `panel/web/` (HTML, CSS y JS sin compilar). Los cambios de estado llegan al navegador por eventos del
servidor (/api/eventos), así la pantalla se mueve sola sin recargar.
"""
from __future__ import annotations

import argparse
import gzip
import json
import mimetypes
import os
import re
import subprocess
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
# --datos <carpeta>: otra carpeta de datos (una prueba sin tocar la de verdad). Va antes de importar nada del panel.
if "--datos" in sys.argv:
    os.environ["NOCTURNO_DATOS"] = sys.argv[sys.argv.index("--datos") + 1]

import nucleo  # noqa: E402
from nucleo import (AJUSTES, DATOS, FUENTES, ESFUERZOS, IDIOMAS, LEMA, MARCA, MODELOS, PC_DUENO, PLANES_CARTESIA, PLANES_CLAUDE,  # noqa: E402
                    RAIZ, VERSION, VIDEOS, WEB, lee_json, mtime)
from cuentas import (Cuentas, SERVICIOS, _claude_bin, _entorno_cli, estado_claves, guarda_clave, prueba_clave,  # noqa: E402
                     registra_llave_vast)
import ideas as generador  # noqa: E402
import empuje  # noqa: E402
import escenarios_panel  # noqa: E402
from costes import Costes  # noqa: E402
from trabajos import ErrorTrabajo, Trabajos, limpia_ideas, maquina  # noqa: E402
from videos import Estados, foto_de, mp4_previa, ultima_foto  # noqa: E402
import entrega  # noqa: E402   (de herramientas/: si un vídeo está de verdad para entregar)
import esquema  # noqa: E402
import formatos  # noqa: E402
import aprendizaje  # noqa: E402   (de herramientas/: lo que aprende la fábrica)
import ayuda  # noqa: E402
import memoria  # noqa: E402   (de herramientas/: lo generado en «3D realista»)
import desde_foto  # noqa: E402
import modelos  # noqa: E402
import munecos  # noqa: E402   (de herramientas/: los personajes de dibujo del estilo «3D»)
import personajes  # noqa: E402
import principales  # noqa: E402   (de herramientas/: la galería de personajes)
import voz  # noqa: E402   (de herramientas/: cómo se lee un guion con personajes)
from perfiles import ErrorPerfil, Perfiles, Programador, proximos  # noqa: E402

CUENTAS = Cuentas()
COSTES = Costes(CUENTAS)
TRABAJOS = Trabajos(CUENTAS, COSTES)
ESTADOS = Estados(TRABAJOS, COSTES)
TRABAJOS.estados = ESTADOS
PERFILES = Perfiles()
TRABAJOS.perfiles = PERFILES
TRABAJOS.programador = Programador(PERFILES, TRABAJOS.crea)
COSTES.estados = ESTADOS
GALLETA = "nocturno"
_CACHE_LISTA = {"t": 0.0, "v": []}
_CERROJO_LISTA = threading.Lock()
_ESTATICOS: dict[str, tuple] = {}
ESCUCHA_FUERA = False


def lista() -> list[dict]:
    with _CERROJO_LISTA:
        if time.time() - _CACHE_LISTA["t"] > 1.5:
            _CACHE_LISTA["v"] = ESTADOS.lista()
            _CACHE_LISTA["t"] = time.time()
        return _CACHE_LISTA["v"]


_VOCES: tuple[float, dict] = (0.0, {})


def voces_todas() -> dict:
    """{"voces": {acento: [nombres]}, "info": {acento: {nombre: {g: F|M|N, n: nativa}}}, "aviso": str}. Las voces de cada acento:
    las de la casa (voz.py) y las del catálogo de Cartesia (guardado una semana), de cualquier género. Sin clave o sin red no
    hay catálogo: `aviso` dice por qué, y se vuelve a intentar a los 20 s (con catálogo, a los 10 min)."""
    global _VOCES
    ahora = time.time()
    if _VOCES[1] and ahora - _VOCES[0] < (600 if _VOCES[1]["voces"].get("es-ES") and not _VOCES[1]["aviso"] else 20):
        return _VOCES[1]
    try:
        import voz
        import idiomas
        nombres, info = {}, {}
        hay_catalogo = bool(idiomas.catalogo())          # una vez, antes del bucle: sin clave o sin red falla una sola vez
        for idi in IDIOMAS:
            casa = list((voz.VOCES.get(idi) or {}).keys())
            extra = idiomas.lista_panel(idi) if hay_catalogo else []
            nombres[idi] = casa + [e["nombre"] for e in extra if e["nombre"] not in casa]
            info[idi] = {**{n: {"g": "M", "n": True} for n in casa}, **{e["nombre"]: {"g": e["genero"], "n": e["nativa"]} for e in extra if e["nombre"] not in casa}}
        aviso = ""
        if not hay_catalogo:
            aviso = ("No se pudo leer el catálogo de Cartesia" + (f": {idiomas.ULTIMO_ERROR}" if idiomas.ULTIMO_ERROR else "")
                     + ". Comprueba la clave en Ajustes; mientras, se usa la voz de la casa.")
        d = {"voces": nombres, "info": info, "aviso": aviso}
        _VOCES = (ahora, d)
        return d
    except Exception as e:
        return {"voces": {idi: [] for idi in IDIOMAS}, "info": {}, "aviso": f"No se pudo leer las voces: {str(e)[:120]}"}


def voces() -> dict:
    return voces_todas()["voces"]


def sonidos() -> str | None:
    """Lo que trae la biblioteca de sonido (sonidos/VERSION: «1023 temas · 8442 efectos · fecha»), o None si no está."""
    v = RAIZ / "sonidos" / "VERSION"
    try:
        partes = v.read_text(encoding="utf-8").split("·") if (RAIZ / "sonidos" / "sonido.db").is_file() else []
    except OSError:
        partes = []
    texto = " · ".join(p.strip() for p in partes[:2])
    return re.sub(r"\d{4,}", lambda m: f"{int(m.group()):,}".replace(",", "."), texto) or None


def onboarding() -> dict:
    claves = estado_claves()
    return {"claude": CUENTAS.carpeta_claude() is not None, "cartesia": claves["CARTESIA_API_KEY"]["puesta"],
            "vast": claves["VAST_API_KEY"]["puesta"],
            "hecho": bool(AJUSTES.get("onboarding", "hecho"))}


def codigo() -> str:
    """Qué código sirve el panel: el VERSION del paquete instalado («bc17a86 · 21-11-2026») o, en una copia de trabajo,
    cuándo cambió la web por última vez. La pantalla lo compara con el que cargó y, si cambió, se recarga sola."""
    v = RAIZ / "VERSION"
    if v.is_file():
        return v.read_text(encoding="utf-8").strip()
    # las vistas en módulos y sus librerías cuentan también: cambiar cualquiera recarga las pantallas abiertas
    modulos = max((mtime(f) for d in ("vistas", "vendor") for f in (WEB / d).glob("*.mjs")), default=0)
    return "-".join(str(int(mtime(WEB / f))) for f in ("index.html", "app.js", "app.css", "tema.js")) + f"-{int(modulos)}"


def pintar_un_video() -> dict:
    """Los minutos de pintar en Blender un vídeo en «3D realista», [fijos, por segundo de vídeo]: aquí y en máquinas alquiladas."""
    def recta(donde: str) -> list[float]:
        cero, uno = (sum(memoria.minutos_pintando(s, donde).values()) for s in (0, 1))
        return [round(cero, 2), round(uno - cero, 3)]
    return {"pinta": recta("aqui"), "pinta_fuera": recta("maquinas")}


def inicio() -> dict:
    v = lista()
    return {"marca": MARCA, "lema": LEMA, "version": VERSION, "codigo": codigo(), "pc_dueno": PC_DUENO, "modelos": MODELOS, "esfuerzos": ESFUERZOS, "carpeta_videos": str(VIDEOS.resolve()), "idiomas": IDIOMAS,
            "planes_claude": PLANES_CLAUDE, "planes_cartesia": PLANES_CARTESIA, "ajustes": AJUSTES.d, "voces": voces(), "voces_info": voces_todas()["info"], "voces_aviso": voces_todas()["aviso"],
            "claves": estado_claves(), "claude": CUENTAS.estado_claude(), "videos": v, "costes": COSTES.resumen(v),
            "onboarding": onboarding(), "avisos": TRABAJOS.avisos[-10:], "ahora": time.time(), "nichos": generador.lista(), "sonidos": sonidos(),
            "a_la_vez": {m: TRABAJOS.a_la_vez(m) for m in MODELOS}, "maquina": maquina(), "tiempos": ESTADOS.tiempos(), "empuje": empuje.clave_publica(),
            "perfiles": [resumen_perfil(p) for p in PERFILES.lista()], "personajes": personajes.elenco(), "escenarios": escenarios_panel.breve(),
            "modos_voces": formatos.MODOS_VOCES, "no_verbales": list(voz.NO_VERBALES),
            "estilos": {k: {**x, "medido": aprendizaje.por_estilo().get(k), **(pintar_un_video() if k == "realista" else {"pinta": [0, 0], "pinta_fuera": [0, 0]})}
                        for k, x in formatos.estilos().items()}}


def ajustes_malos(cambios: dict) -> str:
    """Qué está mal en unos cambios de ajustes ( si nada): lo que se guarda tiene que ser del tipo y el rango que se usa."""
    prod, vast = cambios.get("produccion") or {}, cambios.get("vast") or {}
    num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)          # noqa: E731
    if "tope_cupo" in prod and not (num(prod["tope_cupo"]) and 40 <= prod["tope_cupo"] <= 100):
        return "El tope del cupo va del 40 al 100 %"
    if "max_min" in prod and not (num(prod["max_min"]) and 10 <= prod["max_min"] <= 1440):
        return "El tiempo máximo de un vídeo va de 10 a 1440 minutos"
    if "modelo" in prod and prod["modelo"] not in MODELOS:
        return "Ese modelo no está disponible"
    if "esfuerzo" in prod and prod["esfuerzo"] not in ESFUERZOS:
        return "Ese nivel de esfuerzo no existe"
    if "idioma" in prod and prod["idioma"] not in IDIOMAS:
        return "Ese idioma no está disponible"
    for k in ("revisar", "revisar_voz", "reanudar_solo"):
        if k in prod and not isinstance(prod[k], bool):
            return "Ese ajuste es sí o no"
    if "voces" in prod and not (isinstance(prod["voces"], dict) and all(isinstance(v, str) for v in prod["voces"].values())):
        return "Las voces no valen"
    if "perfil" in prod and not (isinstance(prod["perfil"], str) and len(prod["perfil"]) <= 48):
        return "Ese perfil no vale"
    if "aviso_saldo" in vast and not (num(vast["aviso_saldo"]) and 0 <= vast["aviso_saldo"] <= 1000):
        return "El aviso de saldo va de 0 a 1000 $"
    return ""


def _fijo_de(p: dict) -> list[list[str]]:
    """Lo que el perfil pone en cada vídeo y el Estudio no deja cambiar, ya en palabras: [[qué, valor], ...]. Para que se vea
    desde el Estudio con qué se va a hacer el vídeo, sin ir a Configuración."""
    import plataformas as _plataformas
    f = p["formato"]
    forma = (formatos.FORMATOS.get(f["clave"]) or {}).get("nombre") or f["clave"]
    if f["clave"] == "libre":
        forma = f"{int(f['ancho'])}×{int(f['alto'])}"
    dur = (f"unos {f['duracion']:g} s" + (f", nunca más de {f['duracion_max']:g} s" if f.get("duracion_max") else "")).replace(".", ",")
    activas = p["plataformas"]["activas"]
    plat = ", ".join((_plataformas.PLATAFORMAS.get(k) or {}).get("nombre", k) for k in activas) or "Ninguna (vídeo suelto)"
    cont = (formatos.CONTENIDOS.get(p["contenido"]["tipo"]) or {}).get("nombre") or p["contenido"]["tipo"]
    tono = (formatos.TONOS.get(p["tono"]["clave"]) or {}).get("nombre") or p["tono"]["clave"]
    salida = [["Formato", forma], ["Duración", dur], ["Plataformas", plat], ["Contenido", cont], ["Tono", tono]]
    tope = p["costes"].get("tope_vast") or 0
    salida.append(["Tope en máquinas", f"{tope:g} $ por vídeo" if tope else "El del día (sin tope propio)"])
    salida.append(["Programación", "Encendida" if p["programacion"]["activa"] else "Apagada"])
    return salida


def resumen_perfil(p: dict) -> dict:
    """Lo que el Estudio necesita de un perfil para encargar con él (el perfil entero, en /api/perfiles)."""
    return {"id": p["id"], "nombre": p["nombre"], "idioma": p["canal"]["idioma"], "voz": p["canal"]["voz"], "nicho": p["canal"]["nicho"], "esfuerzo": p["costes"].get("esfuerzo") or "high",
            "modo_voces": p["canal"].get("modo_voces") or "narrador", "personajes": list(p["canal"].get("personajes") or []),
            "estilo": p["contenido"].get("estilo") or "2d", "principales": personajes.vivos(p["contenido"].get("principales")),
            "modelo": p["costes"]["modelo"], "pintar": p["costes"].get("pintar") or "aqui", "formato": p["formato"], "plataformas": p["plataformas"]["activas"],
            "contenido": p["contenido"]["tipo"], "programacion": p["programacion"]["activa"], "fijo": _fijo_de(p),
            "categorias": list(p["canal"].get("categorias") or [])}


_ANALIZA = {"video": None, "desde": 0.0, "ultimo": None}


def analiza_en_marcha(n: str) -> bool:
    """Lanza `fabrica.py analizar` para un vídeo terminado (uno a la vez), con la cuenta de Claude conectada. False si ya
    hay uno en marcha."""
    if _ANALIZA["video"]:
        return False
    _ANALIZA.update(video=n, desde=time.time())
    p = AJUSTES.get("produccion") or {}

    def corre_analista():
        try:
            r = subprocess.run([str(nucleo.PYTHON), str(RAIZ / "fabrica.py"), "analizar", n, "--cuenta", str(CUENTAS.carpeta_claude()),
                                "--tope-cupo", str(p.get("tope_cupo") or 92)], cwd=RAIZ, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=1500, env={**os.environ, "PYTHONUTF8": "1"})
            _ANALIZA["ultimo"] = {"video": n, "ok": r.returncode == 0, "dice": (r.stdout or r.stderr or "").strip()[-300:]}
        except subprocess.TimeoutExpired:
            _ANALIZA["ultimo"] = {"video": n, "ok": False, "dice": "cortado a los 25 min"}
        finally:
            _ANALIZA.update(video=None)
    threading.Thread(target=corre_analista, name="analista", daemon=True).start()
    return True


def _portadas() -> dict:
    """La foto que lleva cada estilo en Aprendizaje: en «3D», un escenario de la fábrica; en «3D realista», la última escena aprobada (o la última), y
    mientras no haya ninguna, alguien de la galería."""
    r = {}
    if f := next((x for x in ("plaza_paisa", "plaza_fieltro") if escenarios_panel.escenarios.foto(x)), None):
        r["3d"] = f"/api/escenarios/foto/{f}/general"
    con = [x for x in memoria.lista("escena", 60) if x["foto"]]
    if e := next((x for x in con if x["opinion"] == "aprobada"), con[0] if con else None):
        r["realista"] = f"/api/generaciones/foto/{e['id']}"
    elif p := next((x["id"] for x in principales.todos() if principales.foto(x["id"])), None):
        r["realista"] = f"/api/principales/foto/{p}"
    return r


def aprendido() -> dict:
    """Lo que enseña la pantalla Aprendizaje: lecciones, medidas, tendencia, biblioteca, lo que se pide al motor y qué vídeos
    terminados están sin analizar. La pantalla va por estilos: `estilos` dice el de cada vídeo, y `para`, a cuál le sirve cada lección, cada pieza y
    cada cosa que se pide al motor (vacío, a todos)."""
    hoy = lambda e: formatos.estilo_de(e)[0] if e else ""      # noqa: E731 — uno que ya no se hace cuenta en el que lo sustituye
    d = aprendizaje.lecciones()
    filas = aprendizaje.metricas()
    terminados = [v.name for v in (VIDEOS.iterdir() if VIDEOS.is_dir() else [])
                  if (v / "encargo.json").is_file() and entrega.final(v)]
    sin = sorted(set(terminados) - set(d["videos"]))
    filas = [{**f, "estilo": hoy(f.get("estilo") or "2d")} for f in filas]
    estilos = {f["video"]: f["estilo"] for f in filas} | {n: hoy(aprendizaje._encargo(VIDEOS / n).get("estilo") or "2d") for n in sin}
    return {"analizados": d["analizados"], "manual": aprendizaje.manual(d), "manual_hasta": aprendizaje.MANUAL_HASTA,
            "confirma": aprendizaje.CONFIRMA, "lecciones": sorted(({**x, "para": hoy((x.get("cuando") or {}).get("estilo"))} for x in d["lecciones"]), key=lambda x: (aprendizaje.ESTADOS.index(x["estado"]), -x["veces"])),
            "metricas": filas[-120:], "tendencia": aprendizaje.tendencia(filas), "tendencias": {e: aprendizaje.tendencia([f for f in filas if f["estilo"] == e]) for e in {f["estilo"] for f in filas}},
            "estilos": estilos, "portadas": _portadas(), "escenas": {"hay": (r := memoria.resumen())["tipos"]["escena"]["veces"], "sin_opinar": r["sin_opinar"]},
            "biblioteca": [{**x, "para": hoy(x.get("estilo") or "2d")} for x in aprendizaje.biblioteca()[:500]], "motor": [{**x, "para": sorted({hoy(e) for e in x.get("estilos") or []})} for x in aprendizaje.motor()[:300]], "origenes": aprendizaje.origenes(), "origenes_como": aprendizaje.COMO, "sin_analizar": sin,
            "analizando": _ANALIZA["video"], "ultimo": _ANALIZA["ultimo"],
            "modelos": {k: m["nombre"] for k, m in MODELOS.items()}}


def perfiles_y_turnos() -> dict:
    todos = PERFILES.lista(con_archivados=True)
    return {"perfiles": todos, "programacion": {p["id"]: {"proximos": proximos(p), "hechos": dict(sorted(
        (TRABAJOS.programador.estado(p["id"]).get("hechos") or {}).items())[-10:])} for p in todos}}


# ------------------------------------------------------------------------------------------------ HTTP

class Panel(BaseHTTPRequestHandler):
    server_version = "FabricaDeContenido"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        if os.environ.get("NOCTURNO_REGISTRO"):
            sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))

    # -- respuestas --
    def _cabeceras_seguridad(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data: blob:; media-src 'self' blob:; "
                         "style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; font-src 'self'; "
                         "frame-ancestors 'none'; base-uri 'none'; form-action 'self'")

    def json(self, dato, codigo: int = 200, galleta: str | None = None):
        cuerpo = json.dumps(dato, ensure_ascii=False, default=str).encode("utf-8")
        gz = "gzip" in (self.headers.get("Accept-Encoding") or "") and len(cuerpo) > 1400
        if gz:
            cuerpo = gzip.compress(cuerpo, 5)
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        if gz:
            self.send_header("Content-Encoding", "gzip")
        if galleta is not None:
            seguro = "; Secure" if (self.headers.get("X-Forwarded-Proto") == "https") else ""
            edad = 0 if galleta == "" else 30 * 86400
            self.send_header("Set-Cookie", f"{GALLETA}={galleta}; Path=/; HttpOnly; SameSite=Lax; Max-Age={edad}{seguro}")
        self.send_header("Content-Length", str(len(cuerpo)))
        self._cabeceras_seguridad()
        self.end_headers()
        self.wfile.write(cuerpo)

    def error(self, texto: str, codigo: int = 400):
        self.json({"ok": False, "error": texto}, codigo)

    def _galleta(self) -> str | None:
        for trozo in (self.headers.get("Cookie") or "").split(";"):
            k, _, v = trozo.strip().partition("=")
            if k == GALLETA:
                return v
        return None

    def _dentro(self) -> bool:
        return CUENTAS.acceso.valida(self._galleta())

    def _ip(self) -> str:
        return (self.headers.get("X-Forwarded-For") or self.client_address[0]).split(",")[0].strip()

    def _cuerpo(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        if n > (desde_foto.TOPE_PETICION if self.path == "/api/principales/desde-foto" else 2_000_000):
            sobra = min(n, 40_000_000)         # se lee y se tira: si se corta a medias, el navegador dice que no hay conexión y no por qué
            while sobra > 0 and (x := self.rfile.read(min(sobra, 65536))):
                sobra -= len(x)
            self.close_connection = True
            raise ErrorTrabajo("Eso pesa demasiado")
        try:
            return json.loads(self.rfile.read(n).decode("utf-8") or "{}") if n else {}
        except ValueError:
            return {}

    # -- estáticos --
    def estatico(self, ruta: Path, cache: str = "no-cache"):
        if not ruta.is_file():
            return self.error("no existe", 404)
        tipo = mimetypes.guess_type(str(ruta))[0] or "application/octet-stream"
        if ruta.suffix in (".js", ".mjs"):
            tipo = "text/javascript"
        if ruta.suffix == ".webmanifest":
            tipo = "application/manifest+json"
        clave = str(ruta)
        t = mtime(ruta)
        if clave not in _ESTATICOS or _ESTATICOS[clave][0] != t:
            datos = ruta.read_bytes()
            comprimido = gzip.compress(datos, 7) if tipo.startswith("text") or tipo in ("image/svg+xml", "application/json") else None
            _ESTATICOS[clave] = (t, datos, comprimido, f'"{int(t)}-{len(datos)}"')
        _, datos, comprimido, etiqueta = _ESTATICOS[clave]
        if self.headers.get("If-None-Match") == etiqueta:
            self.send_response(304)
            self.send_header("ETag", etiqueta)
            self.end_headers()
            return
        usa_gz = comprimido is not None and "gzip" in (self.headers.get("Accept-Encoding") or "")
        cuerpo = comprimido if usa_gz else datos
        self.send_response(200)
        self.send_header("Content-Type", tipo + ("; charset=utf-8" if tipo.startswith("text") else ""))
        self.send_header("Cache-Control", cache)
        self.send_header("ETag", etiqueta)
        if usa_gz:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(cuerpo)))
        self._cabeceras_seguridad()
        self.end_headers()
        self.wfile.write(cuerpo)

    def fichero(self, ruta: Path, tipo: str | None = None, descarga: str | None = None):
        """Un fichero grande (vídeo, audio) con Range: los navegadores lo piden a trozos para poder saltar."""
        if not ruta or not ruta.is_file():
            return self.error("no existe", 404)
        tam = ruta.stat().st_size
        tipo = tipo or mimetypes.guess_type(str(ruta))[0] or "application/octet-stream"
        rango = self.headers.get("Range")
        ini, fin = 0, tam - 1
        codigo = 200
        if rango:
            m = re.match(r"bytes=(\d*)-(\d*)", rango)
            if m:
                if m.group(1):
                    ini = int(m.group(1))
                    fin = int(m.group(2)) if m.group(2) else tam - 1
                elif m.group(2):
                    ini = max(0, tam - int(m.group(2)))
                fin = min(fin, tam - 1)
                if ini > fin:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{tam}")
                    self.end_headers()
                    return
                codigo = 206
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "private, max-age=60")
        if codigo == 206:
            self.send_header("Content-Range", f"bytes {ini}-{fin}/{tam}")
        if descarga:
            self.send_header("Content-Disposition", f'attachment; filename="{descarga}"')
        self.send_header("Content-Length", str(fin - ini + 1))
        self._cabeceras_seguridad()
        self.end_headers()
        if self.command == "HEAD":
            return
        with ruta.open("rb") as f:
            f.seek(ini)
            quedan = fin - ini + 1
            while quedan > 0:
                trozo = f.read(min(262144, quedan))
                if not trozo:
                    break
                try:
                    self.wfile.write(trozo)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    return
                quedan -= len(trozo)

    # -- rutas --
    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        try:
            self._get()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        except Exception:
            traceback.print_exc()
            try:
                self.error("Algo ha fallado en el servidor", 500)
            except Exception:
                pass

    def do_POST(self):
        try:
            if self.headers.get("X-Nocturno") != "1":
                return self.error("petición no permitida", 403)
            self._post()
        except ErrorTrabajo as e:
            self.error(str(e), 400)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        except Exception:
            traceback.print_exc()
            self.error("Algo ha fallado en el servidor", 500)

    def _get(self):
        u = urlparse(self.path)
        p = unquote(u.path)
        q = parse_qs(u.query)
        uno = lambda k: (q.get(k) or [""])[0][:80]          # noqa: E731 — un parámetro de la dirección
        if p in ("/", "/index.html"):
            return self.estatico(WEB / "index.html", "no-cache")
        if re.fullmatch(r"/[a-z0-9_-]+\.(css|js|svg|png|webmanifest|ico)", p):
            return self.estatico(WEB / p.lstrip("/"), "no-cache")
        # las vistas hechas con Preact y sus librerías (panel/librerias.py): módulos ES del propio panel, nada de fuera
        if re.fullmatch(r"/(vistas|vendor)/[a-z0-9_-]+\.mjs", p):
            return self.estatico(WEB / p.lstrip("/"), "no-cache")
        if re.fullmatch(r"/banderas/[a-z]{2}\.svg", p):
            return self.estatico(WEB / "banderas" / p.split("/")[-1], "public, max-age=604800")
        if re.fullmatch(r"/marcas/[a-z0-9-]+\.(svg|png)", p):
            return self.estatico(WEB / "marcas" / p.split("/")[-1], "public, max-age=86400")
        if re.fullmatch(r"/fuentes/[a-z0-9-]+\.woff2", p):
            return self.estatico(FUENTES / p.split("/")[-1], "public, max-age=31536000, immutable")
        if p == "/api/sesion":
            # sin contraseña creada, quien entra la crea: no hace falta enlace de alta (`alta_libre` y `alta_ok` se quedan
            # por las páginas ya abiertas con la versión anterior)
            return self.json({"marca": MARCA, "lema": LEMA, "configurado": CUENTAS.acceso.configurado, "dentro": self._dentro(),
                              "alta_libre": True, "alta_ok": not CUENTAS.acceso.configurado})
        # la cola de avisos de un dispositivo: la pide su servicio en segundo plano al recibir un toque. Va sin sesión (el
        # móvil puede llevar días sin abrir el panel): el identificador, que solo conoce ese dispositivo, hace de llave
        m = re.fullmatch(r"/api/empuje/cola/([0-9a-f]{64})", p)
        if m:
            pendientes = empuje.cola(m.group(1))
            return self.json({"avisos": pendientes}) if pendientes is not None else self.error("no existe", 404)
        if not self._dentro():
            return self.error("Hace falta entrar", 401)
        if p == "/api/inicio":
            return self.json(inicio())
        if p == "/api/eventos":
            return self.eventos()
        if p == "/api/costes":
            v = lista()
            return self.json({"costes": COSTES.resumen(v), "videos": [{k: x.get(k) for k in (
                "nombre", "titulo", "modelo_txt", "idioma_txt", "estado", "estado_txt", "tono", "coste", "minutos", "actividad", "creado")}
                for x in v]})
        if p == "/api/claude/cuentas":
            return self.json({"cuentas": CUENTAS.cuentas_locales(), "actual": CUENTAS.estado_claude()})
        if p == "/api/config/esquema":
            return self.json(esquema.esquema())
        if p == "/api/perfiles":
            return self.json(perfiles_y_turnos())
        if p == "/api/aprendizaje":
            return self.json(aprendido())
        m = re.fullmatch(r"/api/aprendizaje/foto/([a-z0-9-]{3,60})", p)
        if m:
            return self.fichero(aprendizaje.carpeta() / "biblioteca" / m.group(1) / "foto.jpg", "image/jpeg")
        if p == "/api/principales":
            return self.json(personajes.datos())
        m = re.fullmatch(r"/api/principales/foto/([a-z0-9_]{1,80})", p)
        if m:
            return self.fichero(principales.foto(m.group(1)), "image/jpeg")
        if p == "/api/escenarios":
            return self.json(escenarios_panel.datos())
        m = re.fullmatch(r"/api/escenarios/foto/([a-z0-9_]{1,60})/([a-z]{1,12})", p)
        if m:
            return self.fichero(escenarios_panel.escenarios.foto(m.group(1), m.group(2)), "image/jpeg")
        m = re.fullmatch(r"/api/escenarios/candidato/([a-z0-9-]{1,80})/([A-Za-z0-9_-]{1,60})", p)      # un plató de un vídeo, aún sin guardar
        if m:
            return self.fichero(escenarios_panel.escenarios.foto_candidato(m.group(1), m.group(2)), "image/jpeg")
        if p == "/api/munecos":
            return self.json(personajes.datos_munecos())
        m = re.fullmatch(r"/api/munecos/foto/([a-z0-9_]{1,80})(?:/([a-z0-9_]{1,60}|-))?", p)      # y la de uno de sus conjuntos; «-», la de su ropa de siempre
        if m:
            return self.fichero(munecos.foto(m.group(1), m.group(2) or ""), "image/jpeg")
        if p == "/api/munecos/voces":
            try:
                return self.json(personajes.propone_voces_muneco(uno("id"), uno("idioma")))
            except ValueError as e:
                return self.error(str(e), 400)
        if p == "/api/munecos/muestra":            # cómo suena: la muestra gratuita de su voz, con su tono y su velocidad (o con otros, para probar)
            f, por_que = personajes.muestra_muneco(uno("id"), uno("idioma"), uno("voz"), uno("velocidad"), uno("tono"))
            return self.fichero(f, "audio/wav") if f else self.error(por_que, 404)
        if p == "/api/voces/propone":              # voces para un personaje de la galería (o uno nuevo) en un idioma
            try:
                return self.json(personajes.propone_voces(uno("id"), uno("idioma")))
            except ValueError as e:
                return self.error(str(e), 400)
        if p == "/api/voces/muestra":              # oír una voz: la muestra de Cartesia, que no gasta caracteres
            f, tipo, por_que = personajes.muestra(uno("idioma"), uno("voz"))
            return self.fichero(f, tipo) if f else self.error(por_que, 404)
        if p == "/api/generaciones":
            return self.json(personajes.generaciones())
        m = re.fullmatch(r"/api/generaciones/foto/([a-z]-[0-9]{12}-[0-9a-f]{6})", p)
        if m:
            return self.fichero(memoria.foto(m.group(1)), "image/jpeg")
        m = re.fullmatch(r"/api/objetos/([a-z0-9_]{1,60})/([a-z]{4,8})", p)      # las fotos de uno que ha modelado la fábrica
        if m:
            return self.fichero(modelos.foto(*m.groups()), "image/jpeg")
        if p == "/api/ayuda":
            busca = (q.get("q") or [""])[0][:80]
            return self.json({"paginas": ayuda.paginas(), "resultados": ayuda.busca(busca) if busca else []})
        m = re.fullmatch(r"/api/ayuda/([a-z0-9-]+)", p)
        if m:
            pg = ayuda.pagina(m.group(1))
            return self.json(pg) if pg else self.error("Esa página de ayuda no existe", 404)
        m = re.fullmatch(r"/api/videos/([a-z0-9-]+)", p)
        if m:
            d = ESTADOS.detalle(m.group(1))
            return self.json(d) if d else self.error("Ese vídeo no existe", 404)
        m = re.fullmatch(r"/api/videos/([a-z0-9-]+)/archivo/([a-z0-9-]+)", p)
        if m:
            return self.archivo(m.group(1), m.group(2), "descargar" in q, q)
        return self.error("no existe", 404)

    def archivo(self, n: str, tipo: str, descargar: bool, q: dict | None = None):
        v = VIDEOS / n
        if not (v / "encargo.json").is_file():
            return self.error("no existe", 404)
        if tipo == "voz":
            return self.fichero(v / "voz" / "voz.wav", "audio/wav", f"{n}-voz.wav" if descargar else None)
        if tipo == "master":                                  # nunca otra cosa en su lugar: lo que se baja de aquí se publica
            if malo := entrega.falta(v):
                return self.error(f"Este vídeo no está terminado: {malo[0]}", 404)
            return self.fichero(entrega.master(v), "video/mp4", f"{n}.mp4" if descargar else None)
        if tipo == "previa":
            return self.fichero(mp4_previa(v), "video/mp4", f"{n}-previa.mp4" if descargar else None)
        if tipo == "descripcion":
            return self.fichero(v / "renders" / "descripcion.txt", "text/plain; charset=utf-8", f"{n}-descripcion.txt" if descargar else None)
        if tipo == "foto":
            return self.fichero(ultima_foto(v), "image/jpeg")
        if tipo == "fotov":                                   # una foto concreta de las últimas (videos.fotos_recientes)
            return self.fichero(foto_de(v, ((q or {}).get("f") or [""])[0]), "image/jpeg")
        m = re.fullmatch(r"hoja-(\d+)", tipo)
        if m:
            hojas = sorted((v / "renders" / "hojas").glob("*.jpg")) if (v / "renders" / "hojas").is_dir() else []
            i = int(m.group(1))
            return self.fichero(hojas[i] if i < len(hojas) else None, "image/jpeg")
        if tipo == "miniatura":
            return self.fichero(miniatura(v), "image/jpeg")
        return self.error("no existe", 404)

    def eventos(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Accel-Buffering", "no")
        self.send_header("Connection", "keep-alive")
        self.end_headers()
        self.close_connection = True
        enviado_v, enviado_c, ultimo_latido, n_avisos = "", "", time.time(), len(TRABAJOS.avisos)
        t_costes = 0.0

        def manda(evento: str, dato: str):
            self.wfile.write(f"event: {evento}\ndata: {dato}\n\n".encode("utf-8"))
            self.wfile.flush()

        try:
            self.wfile.write(b"retry: 3000\n\n")
            while True:
                v = lista()
                carga = json.dumps(v, ensure_ascii=False, default=str)
                if carga != enviado_v:
                    manda("videos", carga)
                    enviado_v = carga
                if time.time() - t_costes > 10:
                    c = json.dumps(COSTES.resumen(v), ensure_ascii=False, default=str)
                    if c != enviado_c:
                        manda("costes", c)
                        enviado_c = c
                    t_costes = time.time()
                if len(TRABAJOS.avisos) != n_avisos:
                    nuevos = TRABAJOS.avisos[n_avisos:] if len(TRABAJOS.avisos) > n_avisos else TRABAJOS.avisos[-1:]
                    n_avisos = len(TRABAJOS.avisos)
                    for a in nuevos:
                        manda("aviso", json.dumps(a, ensure_ascii=False))
                if time.time() - ultimo_latido > 15:
                    self.wfile.write(b": latido\n\n")
                    self.wfile.flush()
                    ultimo_latido = time.time()
                time.sleep(1.5)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            return

    def _post(self):
        p = urlparse(self.path).path
        d = self._cuerpo()
        if p == "/api/alta":
            if CUENTAS.acceso.configurado:
                return self.error("La contraseña ya está creada", 409)
            clave = str(d.get("clave") or "")
            if len(clave) < 8:
                return self.error("La contraseña tiene que tener 8 caracteres o más")
            CUENTAS.acceso.crea(clave)
            return self.json({"ok": True}, galleta=CUENTAS.acceso.galleta())
        if p == "/api/entrar":
            if CUENTAS.acceso.comprueba(str(d.get("clave") or ""), self._ip()):
                return self.json({"ok": True}, galleta=CUENTAS.acceso.galleta())
            return self.error("Contraseña incorrecta", 401)
        if p == "/api/salir":
            return self.json({"ok": True}, galleta="")
        if not self._dentro():
            return self.error("Hace falta entrar", 401)
        if p == "/api/videos":
            ideas = d.get("ideas") or []
            if not ideas or not isinstance(ideas, list) or len(ideas) > 30:
                return self.error("Escribe al menos una idea")
            nombres = TRABAJOS.crea(limpia_ideas(ideas))
            _CACHE_LISTA["t"] = 0
            return self.json({"ok": True, "nombres": nombres})
        m = re.fullmatch(r"/api/videos/([a-z0-9-]+)/accion", p)
        if m:
            r = TRABAJOS.accion(m.group(1), str(d.get("accion") or ""))
            _CACHE_LISTA["t"] = 0
            return self.json(r)
        m = re.fullmatch(r"/api/videos/([a-z0-9-]+)/tope", p)
        if m:
            r = TRABAJOS.sube_tope(m.group(1), d.get("tope"))
            _CACHE_LISTA["t"] = 0
            return self.json(r)
        m = re.fullmatch(r"/api/videos/([a-z0-9-]+)/pintar", p)
        if m:
            r = TRABAJOS.pinta_en(m.group(1), d.get("donde"), d.get("hasta"))
            _CACHE_LISTA["t"] = 0
            return self.json(r)
        m = re.fullmatch(r"/api/videos/([a-z0-9-]+)/feedback", p)
        if m:
            TRABAJOS.feedback(m.group(1), str(d.get("texto") or ""))
            _CACHE_LISTA["t"] = 0
            return self.json({"ok": True})
        m = re.fullmatch(r"/api/videos/([a-z0-9-]+)/guion", p)
        if m:
            quienes = d.get("voces") if isinstance(d.get("voces"), dict) else {}          # en un diálogo, la voz nueva de cada uno
            TRABAJOS.guarda_guion(m.group(1), str(d.get("texto") or ""), str(d.get("voz") or "") or None,
                                  {str(k)[:40]: str(v)[:80] for k, v in list(quienes.items())[:12] if v}, grabar=d.get("grabar") is not False)
            _CACHE_LISTA["t"] = 0
            return self.json({"ok": True})
        if p == "/api/aprendizaje":
            if d.get("analizar") is not None:
                n = str(d.get("analizar") or "")
                if not re.fullmatch(r"[a-z0-9-]{1,80}", n) or not (VIDEOS / n / "encargo.json").is_file() or not entrega.final(VIDEOS / n):
                    return self.error("Ese vídeo no está terminado")
                if not CUENTAS.carpeta_claude():
                    return self.error("Conecta una cuenta de Claude antes (Ajustes → Cuentas)")
                if not analiza_en_marcha(n):
                    return self.error("Ya se está analizando un vídeo: espera a que acabe")
                return self.json({"ok": True})
            # una lección, o varias a la vez; `que` dice de qué se elimina: una lección, una pieza de la biblioteca o algo que se pide al motor
            ids, accion = [str(x) for x in (d["ids"] if isinstance(d.get("ids"), list) else [d.get("leccion") or ""])], str(d.get("accion") or "")
            if len(ids) > 500:
                return self.error("Como mucho 500 de una vez")
            if accion not in ("aprobar", "retirar", "proponer", "eliminar") or (accion != "eliminar" and not (ids and all(re.fullmatch(r"l-[0-9a-f]{8}", x) for x in ids))):
                return self.error("Lección o acción desconocida")
            try:
                if accion == "eliminar":
                    aprendizaje.elimina(str(d.get("que") or ""), ids)
                else:
                    if not {*ids} <= {x["id"] for x in aprendizaje.lecciones()["lecciones"]}:      # todas o ninguna
                        raise KeyError("Esa lección ya no está")
                    for x in ids:
                        aprendizaje.decide(x, accion)
            except (KeyError, ValueError) as e:
                return self.error(str(e).strip("'"))
            return self.json(aprendido())
        if p == "/api/escenarios":
            try:
                return self.json(escenarios_panel.haz(d))
            except (KeyError, ValueError) as e:
                return self.error(str(e).strip("'"))
        if p in ("/api/principales", "/api/munecos", "/api/generaciones"):
            try:
                return self.json({"/api/principales": personajes.haz, "/api/munecos": personajes.haz_muneco, "/api/generaciones": personajes.opina}[p](d))
            except (KeyError, ValueError) as e:
                return self.error(str(e).strip("'"))
        if p == "/api/objetos":                        # modelar uno que piden las escenas, corregirlo, y el visto bueno (modelos.py)
            cuenta = CUENTAS.carpeta_claude()
            try:
                modelos.haz(d, _claude_bin(), cuenta, _entorno_cli(cuenta) if cuenta else {}, str(d.get("modelo") or ""))
                return self.json({"ok": True, **personajes.generaciones()})
            except (KeyError, ValueError, OSError) as e:
                return self.error(str(e).strip("'"))
        if p == "/api/principales/desde-foto":         # las fotos van en la petición y no se guardan (desde_foto.py)
            cuenta = CUENTAS.carpeta_claude()
            try:
                return self.json(personajes.desde_foto(d, claude=_claude_bin(), cuenta=cuenta, entorno=_entorno_cli(cuenta) if cuenta else {}, modelo=str(d.get("modelo") or "")))
            except (KeyError, ValueError, RuntimeError) as e:
                return self.error(str(e).strip("'"))
        if p == "/api/costes/actualizar":
            threading.Thread(target=COSTES.refresca, kwargs={"forzar": True}, daemon=True).start()
            return self.json({"ok": True})
        if p in ("/api/empuje/alta", "/api/empuje/baja", "/api/empuje/prueba"):
            destino = str(d.get("endpoint") or "")
            try:
                if p.endswith("baja"):
                    empuje.baja(destino)
                    return self.json({"ok": True})
                quien = empuje.alta(destino, str(d.get("aparato") or self.headers.get("User-Agent") or ""))
            except ValueError as e:
                return self.error(str(e))
            if p.endswith("prueba"):
                empuje.avisa(MARCA, "Así te avisaré cuando un vídeo esté listo", "", "done", solo=quien)
            return self.json({"ok": True})
        if p == "/api/ajustes":
            cambios = d.get("cambios") or {}
            permitidas = {"claude", "cartesia", "vast", "vps", "produccion", "onboarding"}
            cambios = {k: v for k, v in cambios.items() if k in permitidas and isinstance(v, dict)}
            malo = ajustes_malos(cambios)
            if malo:
                return self.error(malo)
            AJUSTES.cambia(cambios)
            # el tope del cupo cambia cuántos caben a la vez: Ajustes rehace sus números con esto
            return self.json({"ok": True, "ajustes": AJUSTES.d, "a_la_vez": {m: TRABAJOS.a_la_vez(m) for m in MODELOS}})
        if p == "/api/perfiles" or re.fullmatch(r"/api/perfiles/[a-z0-9-]+", p):
            try:
                pid = p.rsplit("/", 1)[1] if p != "/api/perfiles" else None
                perfil = PERFILES.guarda(pid, d.get("perfil") if isinstance(d.get("perfil"), dict) else {})
            except ErrorPerfil as e:
                return self.json({"ok": False, "error": str(e), "errores": e.errores}, 400)
            return self.json({"ok": True, "perfil": perfil, **perfiles_y_turnos()})
        m = re.fullmatch(r"/api/perfiles/([a-z0-9-]+)/accion", p)
        if m:
            accion = str(d.get("accion") or "")
            try:
                if accion == "duplicar":
                    perfil = PERFILES.duplica(m.group(1))
                elif accion in ("archivar", "restaurar"):
                    perfil = PERFILES.archiva(m.group(1), accion == "archivar")
                elif accion == "eliminar":
                    PERFILES.elimina(m.group(1))
                    return self.json({"ok": True, "eliminado": m.group(1), **perfiles_y_turnos()})
                else:
                    return self.error("Acción desconocida")
            except ErrorPerfil as e:
                return self.error(str(e))
            return self.json({"ok": True, "perfil": perfil, **perfiles_y_turnos()})
        if p == "/api/claves":
            nombre, valor = str(d.get("nombre") or ""), str(d.get("valor") or "").strip()
            if nombre not in SERVICIOS:
                return self.error("Servicio desconocido")
            if not valor:
                guarda_clave(nombre, "")
                return self.json({"ok": True, "claves": estado_claves()})
            ok, texto = prueba_clave(nombre, valor)
            if not ok:
                return self.error(texto)
            guarda_clave(nombre, valor)
            if nombre == "VAST_API_KEY":
                threading.Thread(target=COSTES.refresca, kwargs={"forzar": True}, daemon=True).start()
                if not PC_DUENO:                  # en la VPS: la llave SSH de las máquinas, a la cuenta de vast.ai
                    ok_ssh, txt_ssh = registra_llave_vast()
                    texto += f". {txt_ssh}"
            return self.json({"ok": True, "mensaje": texto, "claves": estado_claves(), "onboarding": onboarding()})
        if p == "/api/claude/usar":
            r = CUENTAS.usa_carpeta(str(d.get("carpeta") or ""))
            threading.Thread(target=COSTES.refresca, kwargs={"forzar": True}, daemon=True).start()
            return self.json({**r, "claude": CUENTAS.estado_claude(), "onboarding": onboarding()})
        if p == "/api/claude/login":
            return self.json(CUENTAS.login_empieza())
        if p == "/api/idea":
            carpeta = CUENTAS.carpeta_claude()
            # lo que ya cuentan los vídeos de aquí (y los borrados) y las ideas a medio escribir en el navegador; las que
            # dio antes el generador las recuerda él solo (datos/ideas.jsonl)
            hechas = generador.de_videos() + [str(x) for x in (d.get("evitar") or [])][:20]
            try:
                r = generador.genera(carpeta, _claude_bin(), _entorno_cli(carpeta) if carpeta else {},
                                 str(d.get("nicho") or "sorpresa"), str(d.get("idioma") or "es-ES"),
                                 str(d.get("modelo") or ""), hechas, str(d.get("texto") or ""))
            except RuntimeError as e:
                return self.error(str(e))
            return self.json({"ok": True, **r})
        if p == "/api/claude/codigo":
            r = CUENTAS.login_codigo(str(d.get("codigo") or ""))
            threading.Thread(target=COSTES.refresca, kwargs={"forzar": True}, daemon=True).start()
            return self.json({**r, "claude": CUENTAS.estado_claude(), "onboarding": onboarding()})
        if p == "/api/contrasena":
            if not CUENTAS.acceso.comprueba(str(d.get("actual") or ""), self._ip()):
                return self.error("La contraseña actual no es esa", 401)
            nueva = str(d.get("nueva") or "")
            if len(nueva) < 8:
                return self.error("La nueva tiene que tener 8 caracteres o más")
            CUENTAS.acceso.crea(nueva)
            return self.json({"ok": True}, galleta=CUENTAS.acceso.galleta())
        return self.error("no existe", 404)


# ------------------------------------------------------------------------------------------------ miniaturas

_CERROJO_MINI = threading.Lock()


def miniatura(v: Path) -> Path | None:
    origen = entrega.master(v) if entrega.final(v) else mp4_previa(v)
    if not origen:
        return None
    destino = DATOS / "miniaturas" / f"{v.name}-{int(mtime(origen))}.jpg"
    if destino.is_file():
        return destino
    with _CERROJO_MINI:
        if not destino.is_file():
            for viejo in (DATOS / "miniaturas").glob(f"{v.name}-*.jpg"):
                viejo.unlink(missing_ok=True)
            try:
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1.2", "-i", str(origen), "-frames:v", "1", "-vf", "scale=360:-2",
                                "-q:v", "4", str(destino)], capture_output=True, timeout=60, **nucleo.SIN_VENTANA)
            except (OSError, subprocess.TimeoutExpired):
                return None
    return destino if destino.is_file() else None


# ------------------------------------------------------------------------------------------------ arranque

def main() -> int:
    global ESCUCHA_FUERA
    a = argparse.ArgumentParser(description="El panel de la Fábrica de Contenido")
    a.add_argument("--host", default=os.environ.get("NOCTURNO_HOST", "127.0.0.1"))
    a.add_argument("--puerto", type=int, default=int(os.environ.get("NOCTURNO_PUERTO", "8420")))
    a.add_argument("--datos", help="la carpeta de datos del panel (por defecto panel/datos)")
    args = a.parse_args()
    ESCUCHA_FUERA = args.host not in ("127.0.0.1", "localhost", "::1") or os.environ.get("NOCTURNO_DETRAS_DE_PROXY") == "1"
    sys.stdout.reconfigure(encoding="utf-8")
    COSTES.arranca()
    TRABAJOS.bucle()
    servidor = ThreadingHTTPServer((args.host, args.puerto), Panel)
    servidor.daemon_threads = True
    url = f"http://{'127.0.0.1' if args.host in ('0.0.0.0', '::') else args.host}:{args.puerto}"
    print(f"{MARCA} {VERSION} · {url}", flush=True)
    if not CUENTAS.acceso.configurado and ESCUCHA_FUERA:
        print(f"Para crear la contraseña, abre: {os.environ.get('NOCTURNO_URL_PUBLICA', url)}", flush=True)
    try:
        servidor.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
