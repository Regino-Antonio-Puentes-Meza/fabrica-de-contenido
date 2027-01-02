"""Los escenarios guardados del estilo «3D»: platós ya montados y aprobados, con su nombre, su foto y sus etiquetas, para usarlos en otro vídeo sin
volver a levantarlos. Solo salen si los elige quien encarga el vídeo; los demás sitios se montan como siempre, pieza a pieza, según la historia. «3D realista» no pasa por aquí: tiene sus escenarios en
`motor/taller/estudio/escenarios.py`, y por eso este fichero no puede llamarse igual (allí también se mira en `herramientas/`).

    python herramientas/escenarios_guardados.py [lista]                               los que hay, con sus usos y si son del estilo visual nuevo o del antiguo
    python herramientas/escenarios_guardados.py ver <id>                              todo lo de uno, en JSON
    python herramientas/escenarios_guardados.py candidatos                            los platós de los vídeos en 3D que aún no están guardados
    python herramientas/escenarios_guardados.py guarda <vídeo> <plató> "<nombre>" [--categorias urbano,naturaleza] [--nota "…"]
    python herramientas/escenarios_guardados.py trae <vídeo> <id>[,…]                 lo mete en la escena de ese vídeo, con su sitio para los cambios de ese vídeo
    python herramientas/escenarios_guardados.py retrata [<id>…]                       sus fotos (sin decir cuáles, las que falten)
    python herramientas/escenarios_guardados.py migra <id> fieltro|liso|clasico       lo pasa a otro decorado y le rehace las fotos
    python herramientas/escenarios_guardados.py rechaza <id> "<motivo>"               no se puede usar hasta que se elimine o se recupere
    python herramientas/escenarios_guardados.py recupera <id>                         vuelve a valer (uno rechazado, o uno de la fábrica que se quitó)
    python herramientas/escenarios_guardados.py elimina <id>                          para siempre (los de la fábrica solo se quitan de la galería)
    python herramientas/escenarios_guardados.py piezas                                cuántas veces sale cada pieza del kit en los vídeos de esta instalación

Dónde: `<datos del panel>/escenarios/` (NOCTURNO_DATOS, o panel/datos). Los de la fábrica, en `motor/escenarios/`, no se escriben.
    <id>/ficha.json        quién es: nombre, categorías, decorado, luz, piezas, de qué vídeo y plató salió
    <id>/platos/<x>.js     el plató y los ficheros suyos que importa; el motor no, que es el de cada vídeo
    <id>/<vista>.jpg       sus fotos: general, cerca, tarde y noche (un interior, solo las dos primeras)
    usos.jsonl             {escenario, video, fecha}, una fila por vídeo que lo usa
    eliminados.jsonl       lo que se borró y por qué: el rastro, sin sus ficheros
    estado.json            los rechazados a mano, los que se recuperaron y los de la fábrica que se quitaron

El crítico rechaza uno poniendo `"escenarios": [{"plato": "…", "motivo": "…"}]` en su crítica. Eso lo bloquea; borrarlo lo decide una persona.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import entrega
import formatos
from principales import _ahora, _arg, _escribe, _lee, slug

RAIZ = Path(__file__).resolve().parents[1]
VIDEOS = RAIZ / "videos"
SERIE = RAIZ / "motor" / "escenarios"
KIT = RAIZ / "motor" / "kit"
ESTILO = "3d"
MAX_POR_VIDEO = 4
CATEGORIAS = {"urbano": "Urbano", "naturaleza": "Naturaleza", "interior": "Interior", "medieval": "Medieval", "fantasia": "Fantasía", "trabajo": "Trabajo", "otros": "Otros"}
DECORADOS = {"clasico": "El de antes", "fieltro": "Fieltro", "liso": "Liso y mate"}
DE_SERIE = "fieltro"      # de qué nace hecho el decorado de un vídeo nuevo en 3D (lo eligió el dueño el 1-1-2027, docs/PLAN-ESCENARIOS.md). Los ya creados no se enteran
VISTAS = {"general": "General", "cerca": "De cerca", "tarde": "Atardecer", "noche": "Noche"}
ID = re.compile(r"[a-z0-9_]{1,60}")
_IMPORTA = re.compile(r"""(\bfrom\s*|\bimport\s*\(?\s*)(['"])(\.{1,2}/[^'"]+)\2""")
_SUELTO = re.compile(r"""['"]([^'"\s]+\.(?:png|jpe?g|webp|svg|glb|gltf|json))['"]""", re.I)
_TILDES = {"anden": "andén", "arbol": "árbol", "balcon": "balcón", "buzon": "buzón", "camara": "cámara", "canon": "cañón", "estanteria": "estantería", "grafica": "gráfica", "jarron": "jarrón", "lampara": "lámpara", "maletin": "maletín", "maquina": "máquina",
           "montana": "montaña", "nenufar": "nenúfar", "piramide": "pirámide", "portatil": "portátil", "rio": "río", "semaforo": "semáforo", "senal": "señal", "sofa": "sofá", "tablon": "tablón", "telefono": "teléfono", "tocon": "tocón"}
_DE = {"asalto", "barras", "calle", "casas", "cebra", "cotizaciones", "dinero", "madera", "mano", "oficina", "oro", "pared", "parque", "precio", "reuniones", "seguridad", "tesoro", "vending"}
_navegador: list[str] = []


def dice(pieza: str) -> str:
    """El nombre de una pieza, para leerlo: «banco de calle», «caja fuerte», «árbol»."""
    return " ".join(("de " if n and p in _DE else "") + _TILDES.get(p, p) for n, p in enumerate(pieza.split("_")))


# ------------------------------------------------------------------------------------------------ dónde está cada cosa

def carpeta() -> Path:
    c = Path(os.environ.get("NOCTURNO_DATOS") or RAIZ / "panel" / "datos") / "escenarios"
    c.mkdir(parents=True, exist_ok=True)
    return c


def _estado() -> dict:
    d = _lee(carpeta() / "estado.json", {})
    d = d if isinstance(d, dict) else {}
    return {"rechazados": dict(d.get("rechazados") or {}), "perdona": dict(d.get("perdona") or {}), "quitados": list(d.get("quitados") or [])}


def _filas(nombre: str) -> list[dict]:
    try:
        lineas = (carpeta() / nombre).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    salida = []
    for x in lineas:
        try:
            salida.append(json.loads(x))
        except ValueError:
            pass
    return [x for x in salida if isinstance(x, dict)]


def _apunta(nombre: str, fila: dict) -> None:
    with (carpeta() / nombre).open("a", encoding="utf-8") as f:
        f.write(json.dumps(fila, ensure_ascii=False) + "\n")


def _sitio(i: str) -> Path:
    """La carpeta de uno. El id es una palabra (`ID`): nunca sale de las dos galerías."""
    if not ID.fullmatch(str(i or "")):
        raise ValueError("ese escenario no existe")
    suyo = carpeta() / i
    return suyo if (suyo / "ficha.json").is_file() else SERIE / i


def _video(v) -> Path:
    n = str(v).replace("\\", "/").rstrip("/").split("/")[-1]
    d = VIDEOS / n
    if not re.fullmatch(r"[a-z0-9-]{1,80}", n) or not (d / "encargo.json").is_file():
        raise ValueError(f"no hay ningún vídeo «{n}»")
    return d


# ------------------------------------------------------------------------------------------------ lo que dicen los críticos

def _rechazos(video: Path) -> dict[str, str]:
    """{plató: motivo} de la última vuelta de la crítica de un vídeo: lo que se rechazó en la primera y se arregló ya no cuenta."""
    hojas = [c for c in (_lee(f, None) for f in sorted(video.glob("critica*.json"))) if isinstance(c, dict)]
    vuelta = lambda c: c["vuelta"] if isinstance(c.get("vuelta"), int) else 1      # noqa: E731
    ultima = max((vuelta(c) for c in hojas), default=1)
    return {str(e["plato"]): str(e.get("motivo") or "No pasó la crítica")[:300] for c in hojas if vuelta(c) == ultima
            for e in (c.get("escenarios") if isinstance(c.get("escenarios"), list) else []) if isinstance(e, dict) and e.get("plato")}


def _rechazo(f: dict, usos: list[dict], estado: dict) -> dict | None:
    """Por qué no vale un escenario, si no vale: lo rechazó una persona, o el crítico en el vídeo del que salió o en uno que lo usa."""
    if (r := estado["rechazados"].get(f["id"])):
        return r
    perdona = estado["perdona"].get(f["id"]) or []
    o = f.get("origen") or {}
    for video, plato in [(o.get("video"), o.get("plato")), *((u["video"], f["id"]) for u in usos)]:
        if video and video not in perdona and (m := _rechazos(VIDEOS / video).get(str(plato))):
            return {"motivo": m, "por": "revisor", "video": video}
    return None


def vetados() -> set[tuple[str, str]]:
    """(vídeo, plató) de lo que se eliminó por malo: la biblioteca de aprendizaje tampoco lo ofrece."""
    return {(x["origen"]["video"], x["origen"]["plato"]) for x in _filas("eliminados.jsonl") if x.get("rechazado") and (x.get("origen") or {}).get("video")}


# ------------------------------------------------------------------------------------------------ la galería

def _publico(f: dict, d: Path, usos: list[dict], estado: dict) -> dict:
    suyos = [u for u in usos if u.get("escenario") == f["id"]]
    fotos = {v: int((d / f"{v}.jpg").stat().st_mtime) for v in VISTAS if (d / f"{v}.jpg").is_file()}
    return {**f, "de_serie": d.parent == SERIE, "visual": "antiguo" if f["decorado"] == "clasico" else "nuevo", "decorado_nombre": DECORADOS[f["decorado"]],
            "piezas_dichas": [dice(p) for p in f.get("piezas") or {}],
            "fotos": fotos, "provisional": int((d / "banco.jpg").stat().st_mtime) if not fotos and (d / "banco.jpg").is_file() else 0,
            "veces": len(suyos), "ultimo": max((u["fecha"] for u in suyos), default=""), "videos": [u["video"] for u in suyos][-20:], "rechazado": _rechazo(f, suyos, estado)}


def _fichas() -> list[tuple[dict, Path]]:
    estado, salida = _estado(), {}
    for base in (SERIE, carpeta()):
        for r in sorted(base.glob("*/ficha.json")):
            f = _lee(r, None)
            if isinstance(f, dict) and ID.fullmatch(r.parent.name) and f.get("decorado") in DECORADOS and not (base == SERIE and r.parent.name in estado["quitados"]):
                salida[r.parent.name] = ({**f, "id": r.parent.name}, r.parent)
    return list(salida.values())


def todos() -> list[dict]:
    """La galería entera, lo último usado o guardado primero."""
    usos, estado = _filas("usos.jsonl"), _estado()
    return sorted((_publico(f, d, usos, estado) for f, d in _fichas()), key=lambda x: max(x["ultimo"], x.get("creado") or ""), reverse=True)


def quitados() -> list[dict]:
    """Los de la fábrica que se quitaron de la galería: se pueden recuperar."""
    return [{"id": i, "nombre": f["nombre"]} for i in _estado()["quitados"] if isinstance(f := _lee(SERIE / i / "ficha.json", None), dict)]


def busca(i: str) -> dict:
    x = next((x for x in todos() if x["id"] == i), None)
    if not x:
        raise ValueError(f"no hay ningún escenario guardado «{i}»")
    return x


def foto(i: str, vista: str = "general") -> Path | None:
    if vista not in VISTAS and vista != "banco":
        return None
    try:
        f = _sitio(i) / f"{vista}.jpg"
    except ValueError:
        return None
    return f if f.is_file() else None


# ------------------------------------------------------------------------------------------------ guardar uno

def del_kit() -> dict[str, str]:
    """{pieza: en qué fichero del kit está}."""
    return {n: f.name for f in sorted(KIT.glob("*.js")) for n in re.findall(r"""\bregistrar\(\s*['"]([a-z0-9_]+)""", f.read_text(encoding="utf-8"))}


def _usadas(texto: str, kit) -> dict[str, int]:
    r: dict[str, int] = {}
    for n in re.findall(r"""\[\s*['"]([a-z0-9_]+)['"]\s*,""", texto):
        if n in kit:
            r[n] = r.get(n, 0) + 1
    return dict(sorted(r.items(), key=lambda x: (-x[1], x[0])))


def propias(texto: str) -> list[dict]:
    """Las piezas hechas para ese plató, y de dónde viene su forma: `origen: 'realista:<objeto>'` en su ficha (motor/API.md § 12) o, sin decirlo, desde cero."""
    r = []
    for m in re.finditer(r"""\bregistrar\(\s*['"]([a-z0-9_]+)['"]\s*,""", texto):
        de = re.search(r"""\borigen:\s*['"]realista:([a-z0-9_]+)['"]""", texto[m.end():m.end() + 500].split("=>")[0])
        r.append({"pieza": m.group(1), "como": "heredada" if de else "desde_cero", **({"de": de.group(1)} if de else {})})
    return r


def _ficheros(escena: Path, plato: Path) -> dict[str, str]:
    """El plató y lo suyo que importa: {ruta dentro de la escena: texto}, con las rutas al motor contadas desde donde va a vivir (escenarios/<id>/…).
    ValueError si usa algo que no se puede llevar: fuera de la escena, o un fichero que no es código."""
    salida: dict[str, str] = {}
    escena = escena.resolve()
    pendientes = [plato.resolve()]
    while pendientes:
        f = pendientes.pop()
        if escena not in f.parents or f.suffix not in (".js", ".mjs") or not f.is_file():
            raise ValueError(f"este plató importa algo que no es suyo ni del motor ({f.name}): no se puede guardar solo")
        rel = f.relative_to(escena).as_posix()
        if rel in salida:
            continue
        texto = f.read_text(encoding="utf-8")
        nuevo = (escena / "escenarios" / "x" / rel).parent

        def cambia(m: re.Match) -> str:
            destino = Path(os.path.normpath(f.parent / m.group(3)))
            if escena / "motor" in destino.parents:
                return f"{m.group(1)}{m.group(2)}{Path(os.path.relpath(destino, nuevo)).as_posix()}{m.group(2)}"
            pendientes.append(destino)
            return m.group(0)
        salida[rel] = _IMPORTA.sub(cambia, texto)
        if (s := next((x for x in _SUELTO.findall(texto) if (escena / x).is_file() or (f.parent / x).is_file()), None)):
            raise ValueError(f"este plató usa el fichero {s}, que es de ese vídeo: no se puede guardar solo")
        if len(salida) > 40:
            raise ValueError("este plató importa demasiados ficheros")
    return salida


def _decorado_de(video: Path, texto: str) -> str:
    """De qué está hecho: lo dice el plató o, si no, su vídeo (la historia o la página)."""
    escena = video / "escena"
    leidos = [texto, *((escena / n).read_text(encoding="utf-8") if (escena / n).is_file() else "" for n in ("historia.js", "index.html"))]
    for t, r in zip(leidos, (r"(?:^|[{,\s])decorado:\s*['\"](\w+)", r"\bdecorado:\s*['\"](\w+)", r"data-decorado=\"(\w+)")):
        if (m := re.search(r, t, re.M)) and m.group(1) in DECORADOS:
            return m.group(1)
    return "clasico"


def limpia_categorias(l) -> list[str]:
    l = l.split(",") if isinstance(l, str) else l if isinstance(l, list) else []
    return [c for c in CATEGORIAS if c in {slug(x) for x in l}]


def _propone(texto: str, interior: bool, usadas: dict) -> list[str]:
    """Las etiquetas de quien no las pone: por lo que hay en el plató."""
    mundo = {n: f.removesuffix(".js") for n, f in del_kit().items()}
    hay = {m: sum(k for n, k in usadas.items() if mundo.get(n) == m) for m in ("medieval", "actual", "naturaleza", "pueblo")}
    r = ["interior"] if interior else []
    r += [c for m, c in (("medieval", "medieval"), ("naturaleza", "naturaleza")) if hay[m] >= 3]
    return r + (["urbano"] if hay["actual"] + hay["pueblo"] >= 2 and not interior else []) or ["otros"]


def _plato(video: Path, plato: str) -> Path:
    f = video / "escena" / "platos" / f"{plato}.js"
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", str(plato or "")) or not f.is_file():
        raise ValueError(f"ese vídeo no tiene ningún plató «{plato}»")
    return f


def guarda(video, plato: str, nombre: str, categorias=None, nota: str = "") -> dict:
    """Guarda un plató de un vídeo en 3D, con su nombre. Es una copia: lo que le pase después al vídeo no la toca."""
    v = _video(video)
    if formatos.reglas(v)["estilo"] != ESTILO:
        raise ValueError("solo se guardan escenarios de vídeos en 3D")
    f = _plato(v, plato)
    nombre = " ".join(str(nombre or "").split())[:60]
    if not slug(nombre):
        raise ValueError("ponle un nombre")
    hay = todos()
    if any(x["nombre"].lower() == nombre.lower() for x in hay):
        raise ValueError(f"ya hay un escenario que se llama «{nombre}»")
    if (m := _rechazos(v).get(plato)):
        raise ValueError(f"el crítico rechazó este plató: {m}")
    piezas = _ficheros(v / "escena", f)
    todo = "\n".join(piezas.values())
    principal = f"platos/{f.name}"
    if not re.search(r"\bexport\s+default\b", piezas[principal]):
        raise ValueError("ese plató no es un fichero suelto (le falta su «export default»): no se puede guardar")
    interior, usadas = bool(re.search(r"(?:^|[{,\s])sala\s*:\s*\{", todo, re.M)), _usadas(todo, del_kit())
    i = base = slug(nombre)[:50]
    ocupados = {x["id"] for x in hay} | {r.name for r in SERIE.glob("*")} | {r.name for r in carpeta().iterdir()}
    k = 2
    while i in ocupados:
        i, k = f"{base}_{k}", k + 1
    luz = re.search(r"(?:^|[{,\s])luz:\s*['\"](\w+)", piezas[principal], re.M)
    ficha = {"id": i, "nombre": nombre, "categorias": limpia_categorias(categorias) or _propone(todo, interior, usadas), "nota": " ".join(str(nota or "").split())[:300],
             "decorado": _decorado_de(v, piezas[principal]), "luz": luz.group(1) if luz else "propia", "interior": interior, "plato": principal,
             "piezas": usadas, "piezas_propias": propias(todo), "origen": {"video": v.name, "plato": plato}, "creado": _ahora()}
    tmp = Path(tempfile.mkdtemp(prefix=".nuevo-", dir=carpeta()))      # entero o nada: a medias no aparece en la galería
    try:
        for rel, texto in piezas.items():
            (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            (tmp / rel).write_text(texto, encoding="utf-8", newline="\n")
        if (b := foto_candidato(v.name, plato)):
            shutil.copyfile(b, tmp / "banco.jpg")
        _escribe(tmp / "ficha.json", ficha)
        tmp.chmod(0o755)
        os.replace(tmp, carpeta() / i)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return busca(i)


def _foto_banco(video: str, plato: str) -> Path | None:
    """La foto que le hizo el banco de pruebas: la de su primera cámara o, si no está, lo que haya (la hoja de contacto)."""
    if not re.fullmatch(r"[a-z0-9-]{1,80}", str(video)) or not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", str(plato)):
        return None
    d = VIDEOS / video / "escena" / "fotos-banco" / plato
    return next((f for p in ("frame-*.png", "*.jpg") for f in sorted(d.glob(p))), None)


def foto_candidato(video: str, plato: str) -> Path | None:
    """Esa foto, en pequeño: el banco las deja en PNG de 1080 × 1920, y pesan dos megas. Se hace una vez."""
    f = _foto_banco(video, plato)
    if not f or f.suffix != ".png":
        return f
    chica = carpeta().parent / "miniaturas" / f"plato.{video}.{plato}.{int(f.stat().st_mtime)}.jpg"      # con las de los vídeos del panel
    if chica.is_file():
        return chica
    chica.parent.mkdir(exist_ok=True)
    for vieja in chica.parent.glob(f"plato.{video}.{plato}.*.jpg"):
        vieja.unlink(missing_ok=True)
    tmp = chica.with_name(f".{os.getpid()}-{threading.get_ident()}-{chica.name}")      # el panel la puede pedir dos veces a la vez
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-vf", "scale=540:-2", "-q:v", "4", str(tmp)], capture_output=True, timeout=60, stdin=subprocess.DEVNULL)
        os.replace(tmp, chica)
    except (OSError, subprocess.TimeoutExpired):      # sin ffmpeg, la hoja de contacto
        tmp.unlink(missing_ok=True)
        return next(iter(sorted(f.parent.glob("*.jpg"))), None)
    return chica


def candidatos(limite: int = 40) -> list[dict]:
    """Los platós de los vídeos en 3D que se podrían guardar: los de los vídeos más nuevos primero."""
    ya = {(o.get("video"), o.get("plato")) for f, _ in _fichas() for o in [f.get("origen") or {}]} | vetados()
    salida = []
    vs = sorted((v for v in (VIDEOS.iterdir() if VIDEOS.is_dir() else []) if (v / "encargo.json").is_file()), key=lambda v: (v / "encargo.json").stat().st_mtime, reverse=True)
    for v in vs:
        e = _lee(v / "encargo.json", {}) or {}
        if e.get("estilo") != ESTILO:
            continue
        suyos = {x.get("id") for x in e.get("escenarios") or [] if isinstance(x, dict)}      # los que vinieron de la galería
        malos, acabado = _rechazos(v), None
        for f in sorted((v / "escena" / "platos").glob("*.js")):
            if f.stem == "ejemplo" or f.stem in suyos or (v.name, f.stem) in ya or f.stem in malos or (v / "escena" / "escenarios" / f.stem).is_dir():
                continue
            acabado = bool(entrega.final(v)) if acabado is None else acabado      # mirar el vídeo cuesta: una vez, no por plató
            salida.append({"video": v.name, "titulo": e.get("idea") or v.name, "plato": f.stem, "foto": bool(_foto_banco(v.name, f.stem)), "terminado": acabado})
            if len(salida) >= limite:
                return salida
    return salida


def edita(i: str, nombre: str | None = None, categorias=None, nota: str | None = None) -> dict:
    x = busca(i)
    if x["de_serie"]:
        raise ValueError("los de la fábrica no se cambian: guárdate uno tuyo desde un vídeo")
    f = _lee(_sitio(i) / "ficha.json", {})
    if nombre is not None:
        nombre = " ".join(str(nombre).split())[:60]
        if not slug(nombre):
            raise ValueError("ponle un nombre")
        if any(y["nombre"].lower() == nombre.lower() and y["id"] != i for y in todos()):
            raise ValueError(f"ya hay un escenario que se llama «{nombre}»")
        f["nombre"] = nombre
    if categorias is not None:
        f["categorias"] = limpia_categorias(categorias) or ["otros"]
    if nota is not None:
        f["nota"] = " ".join(str(nota).split())[:300]
    _escribe(_sitio(i) / "ficha.json", f)
    return busca(i)


# ------------------------------------------------------------------------------------------------ rechazar y eliminar

def rechaza(i: str, motivo: str = "") -> dict:
    busca(i)
    e = _estado()
    e["rechazados"][i] = {"motivo": " ".join(str(motivo or "").split())[:300] or "Rechazado a mano", "por": "persona", "fecha": _ahora()}
    _escribe(carpeta() / "estado.json", e)
    return busca(i)


def recupera(i: str) -> dict:
    """Vuelve a valer uno rechazado (y las críticas que lo rechazaron hasta hoy dejan de contar), o uno de la fábrica que se había quitado."""
    e = _estado()
    if i in e["quitados"]:
        e["quitados"].remove(i)
    else:
        x = busca(i)
        if x["rechazado"]:
            suyos = [v for v in [(x.get("origen") or {}).get("video"), *(u["video"] for u in _filas("usos.jsonl") if u.get("escenario") == i)] if v]
            e["perdona"][i] = sorted({*(e["perdona"].get(i) or []), *(v for v in suyos if _rechazos(VIDEOS / v))})
            e["rechazados"].pop(i, None)
    _escribe(carpeta() / "estado.json", e)
    return busca(i)


def elimina(i: str) -> dict:
    """Lo borra para siempre, con sus ficheros y sus fotos. Queda una línea de que existió. Los vídeos que lo usan llevan su copia: no cambian.
    Los de la fábrica vienen con el código: solo dejan de salir en la galería."""
    x = busca(i)
    e = _estado()
    if x["de_serie"]:
        e["quitados"] = sorted({*e["quitados"], i})
    _apunta("eliminados.jsonl", {"id": i, "nombre": x["nombre"], "fecha": _ahora(), "rechazado": bool(x["rechazado"]), "motivo": (x["rechazado"] or {}).get("motivo") or "",
                                 "origen": x.get("origen") or {}, "de_serie": x["de_serie"], "videos": x["videos"]})
    if not x["de_serie"]:
        shutil.rmtree(carpeta() / i)
        _quita_usos(i)                                   # otro con el mismo nombre empieza de cero
    e["rechazados"].pop(i, None)
    e["perdona"].pop(i, None)
    _escribe(carpeta() / "estado.json", e)
    return x


def _quita_usos(i: str) -> None:
    quedan = [u for u in _filas("usos.jsonl") if u.get("escenario") != i]
    (carpeta() / "usos.jsonl").write_text("".join(json.dumps(u, ensure_ascii=False) + "\n" for u in quedan), encoding="utf-8")


# ------------------------------------------------------------------------------------------------ en un vídeo

def _vale(i: str) -> dict:
    x = busca(i)
    if x["rechazado"]:
        raise ValueError(f"«{x['nombre']}» está rechazado ({x['rechazado']['motivo'].rstrip('.')}): no se puede usar")
    return x


def _casan(uno: str, de_uno: str, otro: dict) -> None:
    """En un vídeo, un solo material: una plaza de fieltro y un castillo del decorado de antes parecen de dos vídeos, y la línea de tinta se pone o se quita para toda la historia."""
    if otro["decorado"] != de_uno:
        raise ValueError(f"{uno} y «{otro['nombre']}» no son del mismo material ({DECORADOS[de_uno].lower()} y {otro['decorado_nombre'].lower()}), y en un vídeo van todos del mismo. "
                         "En la pantalla Escenarios se pasan de uno a otro")


def elegidos(ids, estilo: str) -> list[dict]:
    """Los de un encargo, comprobados: lo que se copia en su encargo.json. ValueError si alguno no vale."""
    ids = list(dict.fromkeys(i.strip() for i in ids or [] if str(i).strip()))
    if not ids:
        return []
    if estilo != ESTILO:
        raise ValueError("los escenarios guardados son del estilo 3D")
    if len(ids) > MAX_POR_VIDEO:
        raise ValueError(f"como mucho {MAX_POR_VIDEO} escenarios guardados por vídeo")
    xs = [_vale(i) for i in ids]
    for x in xs[1:]:
        _casan(f"«{xs[0]['nombre']}»", xs[0]["decorado"], x)
    return [{k: x[k] for k in ("id", "nombre", "decorado", "luz", "interior", "categorias", "nota")} for x in xs]


_ENVOLTORIO = """// Escenario guardado «{nombre}». La base está en ../escenarios/{id}/ y no se toca: lo de este vídeo se cambia aquí.
//   luz: 'atardecer'                                   otra hora (motor/API.md § 4)
//   luz: {{ base: 'dia', niebla: {{ color: '#dfe6ea', cerca: 5, lejos: 40 }}, fondo: {{ bruma: 0.95 }}, cielo: {{ arriba: '#b9c9d6', medio: '#d3dde4', horizonte: '#dfe6ea' }} }}      un día de niebla
//   piezas: [...base.piezas, ['farola', {{ … }}]]        algo más, solo en este vídeo
//   piezas: base.piezas.filter(([n]) => n !== 'valla')  algo menos
import base from '../escenarios/{id}/{plato}';
export default {{
  ...base,
  decorado: '{decorado}',
  piezas: [...(base.piezas || [])],
}};
"""


def trae(video, ids, apunta: bool = True) -> list[dict]:
    """Copia escenarios a la escena de un vídeo: la base en `escenarios/<id>/` y `platos/<id>.js`, donde van los cambios de ese vídeo. Lo que ya esté no se pisa."""
    v = _video(video)
    if formatos.reglas(v)["estilo"] != ESTILO:
        raise ValueError("los escenarios guardados son del estilo 3D, y este vídeo es de otro")
    escena, salida = v / "escena", []
    for i in ids:
        destino, envoltorio = escena / "escenarios" / i, escena / "platos" / f"{i}.js"
        if destino.is_dir() and envoltorio.is_file():
            salida.append({"id": i})
            continue
        x = _vale(i)
        if apunta:                                       # a mitad de camino: el vídeo ya es de algo
            _casan("Este vídeo", _decorado_de(v, ""), x)
        mias = {p["pieza"] for p in x.get("piezas_propias") or []}
        otras = {p["pieza"] for f in escena.rglob("*.js") if "motor" not in f.relative_to(escena).parts and destino not in f.parents for p in propias(f.read_text(encoding="utf-8"))}
        if (dos := mias & otras):
            raise ValueError(f"«{x['nombre']}» trae la pieza «{sorted(dos)[0]}», y en esta escena ya hay otra que se llama igual")
        if envoltorio.exists():
            raise ValueError(f"este vídeo ya tiene un plató que se llama «{i}»")
        shutil.copytree(_sitio(i), destino, ignore=shutil.ignore_patterns("*.jpg", "ficha.json"), dirs_exist_ok=True)
        envoltorio.parent.mkdir(parents=True, exist_ok=True)
        envoltorio.write_text(_ENVOLTORIO.format(**{k: x[k] for k in ("id", "plato", "decorado")}, nombre=x["nombre"].replace("\n", " ")), encoding="utf-8", newline="\n")
        pon_decorado(escena / "index.html", x["decorado"])
        if not any(u.get("escenario") == i and u.get("video") == v.name for u in _filas("usos.jsonl")):
            _apunta("usos.jsonl", {"escenario": i, "video": v.name, "fecha": _ahora()})
        salida.append(x)
    if apunta:                                           # traído a mitad de camino: que su encargo también lo diga
        e = _lee(v / "encargo.json", {})
        van = {x["id"] for x in e.get("escenarios") or []}
        if (mas := [i for i in ids if i not in van]):
            e["escenarios"] = [*(e.get("escenarios") or []), *({k: x[k] for k in ("id", "nombre", "decorado", "luz", "interior", "categorias", "nota")} for x in map(busca, mas))]
            _escribe(v / "encargo.json", e)
    return salida


def pon_decorado(pagina: Path, decorado: str) -> None:
    """De qué están hechos los platós de un vídeo que no lo digan: de lo mismo que los escenarios que trae o, si no trae, de lo de serie. Manda lo primero que se
    pone. Que es «clasico» solo se escribe cuando lo de serie es otra cosa: sin decir nada, el motor ya lo hace así."""
    if decorado == DE_SERIE == "clasico" or not pagina.is_file():
        return
    t = pagina.read_text(encoding="utf-8")
    if "data-decorado=" not in t:
        pagina.write_text(t.replace("data-composition-id=", f'data-decorado="{decorado}" data-composition-id=', 1), encoding="utf-8")


def para_carta(e: dict, rel: str) -> list[str]:
    """Lo que lee el director de los escenarios que eligieron para su vídeo. Si no eligieron ninguno, nada: el sitio sale del guion aunque haya uno guardado que
    encaje. El decorado no es fijo, y cuál se usa lo confirma una persona viéndolo (el dueño, 1-1-2027)."""
    es = [x for x in e.get("escenarios") or [] if isinstance(x, dict)]
    if e.get("estilo") != ESTILO or not es:
        return []
    return [f"**Escenarios de este vídeo: {', '.join('«' + x['nombre'] + '»' for x in es)}.** Los eligió quien lo encarga, ya están montados y aprobados: la historia pasa ahí.",
            *(f"- «{x['nombre']}»: `{rel}/escena/platos/{x['id']}.js`" + (f". {x['nota']}" if x.get("nota") else "") for x in es),
            "No los levantes otra vez ni toques su base (`escena/escenarios/`). Lo de este vídeo (otra hora, niebla, algo más o algo menos) se cambia en su fichero de `platos/`, que lo explica arriba. "
            "Fotografíalos igual que los demás. Si la historia pide otros sitios, esos sí se montan como siempre.", ""]


# ------------------------------------------------------------------------------------------------ sus fotos

def no_puede_retratar() -> str:
    """Por qué esta máquina no puede hacer las fotos («» si puede). El navegador lo busca quien lo abre, pinta.mjs."""
    if not shutil.which("node"):
        return "Aquí falta node"
    if not _navegador:
        r = subprocess.run([shutil.which("node"), str(RAIZ / "motor/munecos/estudio/pinta.mjs"), "--navegador"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, stdin=subprocess.DEVNULL)
        _navegador.extend([r.stdout.strip()] if r.returncode == 0 and r.stdout.strip() else [])
    return "" if _navegador else "Aquí no hay ningún navegador (Chrome, Chromium o Edge)"


# sin nadie dentro: es la foto del sitio. Un interior se mira desde fuera de su cuarta pared, que no tiene
_PAGINA = """import { crearCorto } from './motor/src/motor.js';
import base from './escenarios/%(id)s/%(plato)s';
const b = base.banco || {}, s = base.sala, c = b.centro || (s ? [0, 0, 0] : base.marcas?.centro || [0, 0, -3]), amp = b.amplitud ?? (s ? s.alto * 1.12 : 9);
const suyas = (b.camaras || []).filter((k) => typeof k.a !== 'string' && !(Array.isArray(k.a) && typeof k.a[0] === 'string'));
const cam = [suyas[0] || { a: [c[0], c[1] + amp * (s ? 0.44 : 0.3), c[2]], alto: amp, apunta: 0, lado: 0, altura: 5, focal: 30 },
  suyas[1] || { a: [c[0], c[1] + amp * (s ? 0.36 : 0.2), c[2]], alto: amp * 0.58, apunta: 0, lado: s ? 16 : 30, altura: 4, focal: 36 }];
const de = [[null, cam[0]], [null, cam[1]], ['atardecer', cam[0]], ['noche', cam[0]]].slice(0, %(n)d), platos = {};
de.forEach(([luz], i) => { platos['v' + i] = { ...base, decorado: '%(decorado)s', ...(luz ? { luz } : {}) }; });
crearCorto({ duracion: de.length, palabras: [], subtitulos: false, reparto: {}, platos, planos: de.map(([, k], i) => ({ plato: 'v' + i, de: i, camara: { ...k, empuje: 0 }, actores: {}, desenfoque: 0 })) });
"""


def retrata(ids: list[str] | None = None) -> list[str]:
    """Sus fotos, con el motor de ahora y el navegador de esta máquina. Sin ids, las de los que no tienen."""
    xs = [busca(i) for i in ids] if ids else sin_foto()
    if not xs:
        return []
    if (no := no_puede_retratar()):
        raise ValueError(f"no se pueden hacer las fotos. {no}")
    hechas = []
    for x in xs:
        vistas = list(VISTAS)[:2 if x["interior"] else 4]
        with tempfile.TemporaryDirectory(prefix="escenario-") as t:
            T = Path(t)
            shutil.copytree(_sitio(x["id"]), T / "escenarios" / x["id"], ignore=shutil.ignore_patterns("*.jpg"))
            (T / "escena.js").write_text(_PAGINA % {"id": x["id"], "plato": x["plato"], "decorado": x["decorado"], "n": len(vistas)}, encoding="utf-8")
            (T / "index.html").write_text('<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="./motor/fuentes/fuentes.css"><style>html,body{margin:0;background:#000}#root{position:relative;overflow:hidden}</style>'
                                          f'<div id="root" data-composition-id="main" data-start="0" data-width="1600" data-height="1000" data-duration="{len(vistas)}" data-estilo="3d" data-fps="30" data-no-timeline></div>'
                                          '<script type="module" src="./escena.js"></script>', encoding="utf-8")
            (T / "encargo.mjs").write_text("import { dirname } from 'node:path'; import { fileURLToPath } from 'node:url';\nexport const raiz = dirname(fileURLToPath(import.meta.url));\n"
                                           f"export const escenas = [{{ nombre: 'e', pagina: '/paginas/index.html', ancho: 960, alto: 600, ts: {json.dumps([k + 0.5 for k in range(len(vistas))])} }}];\n", encoding="utf-8")
            r = subprocess.run([shutil.which("node"), str(RAIZ / "motor/munecos/estudio/pinta.mjs"), str(T / "encargo.mjs"), str(RAIZ / "motor/munecos/modelos"), str(T / "fotos")],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300, stdin=subprocess.DEVNULL)
            malas = [l for l in (r.stdout + r.stderr).splitlines() if re.match(r"error|FALLA|EXCEP", l)]
            salen = [T / "fotos" / f"e-{k}_5.jpg" for k in range(len(vistas))]
            if r.returncode or malas or not all(f.is_file() for f in salen):
                raise ValueError(f"no se pudo fotografiar «{x['nombre']}»: {(malas or ['el navegador no terminó'])[0][:200]}")
            d = _sitio(x["id"])
            if not (d / "ficha.json").is_file() or _lee(d / "ficha.json", {}).get("decorado") != x["decorado"]:
                continue                                 # mientras se hacían, lo han borrado o pasado a otro decorado
            for v, f in zip(vistas, salen):
                shutil.copyfile(f, d / f"{v}.jpg")
            hechas.append(x["id"])
    return hechas


def sin_foto() -> list[dict]:
    return [x for x in todos() if not x["fotos"]]


def migra(i: str, decorado: str) -> dict:
    """Lo pasa a otro decorado. Las piezas son las mismas y en el mismo sitio; las fotos de antes se quitan, que ya no son las suyas."""
    x = busca(i)
    if decorado not in DECORADOS:
        raise ValueError("el decorado es " + ", ".join(DECORADOS))
    if x["de_serie"]:
        raise ValueError("los de la fábrica no se cambian")
    if decorado != x["decorado"]:
        d = _sitio(i)
        _escribe(d / "ficha.json", {**_lee(d / "ficha.json", {}), "decorado": decorado})
        for f in d.glob("*.jpg"):
            f.unlink()
    return busca(i)


# ------------------------------------------------------------------------------------------------ qué piezas salen más

def piezas_usadas() -> tuple[dict[str, int], int]:
    """({pieza: en cuántos vídeos sale}, cuántos vídeos se miraron): con qué seguir adaptando el kit (docs/PLAN-ESCENARIOS.md)."""
    kit, r, n = del_kit(), {}, 0
    for v in sorted(VIDEOS.iterdir()) if VIDEOS.is_dir() else []:
        if (_lee(v / "encargo.json", {}) or {}).get("estilo") not in (ESTILO, "2d", None) or not (v / "escena" / "platos").is_dir():
            continue
        n += 1
        texto = "\n".join(f.read_text(encoding="utf-8", errors="replace") for c in ("platos", "actos", "escenarios") for f in (v / "escena" / c).rglob("*.js"))
        for p in _usadas(texto, kit):
            r[p] = r.get(p, 0) + 1
    return dict(sorted(r.items(), key=lambda x: (-x[1], x[0]))), n


# ------------------------------------------------------------------------------------------------ la orden

def _dicho(x: dict) -> str:
    uso = f"usado {x['veces']} {'vez' if x['veces'] == 1 else 'veces'}, la última el {x['ultimo'][:10]}" if x["veces"] else "sin usar"
    return (f"{x['id']:24} «{x['nombre']}» · {', '.join(CATEGORIAS[c] for c in x['categorias'])} · {x['decorado_nombre']} (estilo {x['visual']}) · {uso}"
            + (f"\n{'':24} RECHAZADO: {x['rechazado']['motivo']}" if x["rechazado"] else ""))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    op = {n: _arg(a, f"--{n}") for n in ("categorias", "nota")}
    que, resto = (a[0] if a else "lista"), a[1:]
    lista = lambda s: [x for x in s.split(",") if x]      # noqa: E731
    try:
        if que in ("-h", "--help"):
            print(__doc__)
        elif que == "lista":
            print("\n".join(map(_dicho, todos())) or "ningún escenario guardado todavía")
        elif que == "ver" and len(resto) == 1:
            x = busca(resto[0])
            print(json.dumps({**x, "carpeta": str(_sitio(x["id"]))}, ensure_ascii=False, indent=1))
        elif que == "candidatos":
            print("\n".join(f"{c['video']}  {c['plato']}{'' if c['terminado'] else '  (vídeo sin terminar)'}" for c in candidatos()) or "ningún plató de un vídeo en 3D por guardar")
        elif que == "guarda" and len(resto) == 3:
            x = guarda(*resto, op["categorias"], op["nota"] or "")
            print(f"guardado: {_dicho(x)}\n  sus fotos: python herramientas/escenarios_guardados.py retrata {x['id']}")
        elif que == "trae" and len(resto) == 2:
            ids = lista(resto[1])
            trae(resto[0], ids)
            print("\n".join(f"en la escena: platos/{i}.js (ahí van los cambios de este vídeo)" for i in ids))
        elif que == "retrata":
            hechas = retrata(resto)
            print(f"fotografiados: {', '.join(hechas)}" if hechas else "ninguno sin fotos")
        elif que == "migra" and len(resto) == 2:
            print(_dicho(migra(*resto)))
            retrata([resto[0]])
        elif que == "rechaza" and resto:
            print(_dicho(rechaza(resto[0], " ".join(resto[1:]))))
        elif que == "recupera" and len(resto) == 1:
            print(_dicho(recupera(resto[0])))
        elif que == "elimina" and len(resto) == 1:
            x = elimina(resto[0])
            print(f"«{x['nombre']}» " + ("ya no sale en la galería (viene con la fábrica: `recupera` lo devuelve)" if x["de_serie"] else "eliminado para siempre"))
        elif que == "piezas":
            r, n = piezas_usadas()
            print(f"{n} vídeos mirados\n" + "\n".join(f"{k:4}  {p}" for p, k in r.items()) if n else "no hay vídeos en esta instalación: nada que contar")
        else:
            print(__doc__)
            return 2
    except ValueError as e:
        print(str(e))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
