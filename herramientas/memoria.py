"""La memoria del «3D realista»: qué se ha generado, cuánto tardó, qué salió bien y qué se puede volver a usar. No se entrena ningún
modelo: es un registro de esta instalación y unas cuentas sobre él, que `escena.py` mira antes de ponerse a generar.

    python herramientas/memoria.py                              el resumen: cuánto se reutiliza y qué hay por decidir
    python herramientas/memoria.py lista [tipo] [--limite 20]   lo último generado: personaje, escena, objeto, animacion, trabajo o render
    python herramientas/memoria.py aprueba <id> ["por qué"]     salió bien: se vuelve a usar; de una escena, además, su gente, su clima y sus trabajos
    python herramientas/memoria.py rechaza <id> ["por qué"]     salió mal: ese personaje no vuelve a salir, o esa escena se coloca de otra manera
    python herramientas/memoria.py elimina <id> [<id>…]         una o varias escenas, para siempre: como si no se hubieran montado (sus ficheros de Blender no se tocan)
    python herramientas/memoria.py pendientes                   los objetos que se piden y no existen, por prioridad, y lo que aún no se sabe hacer
    python herramientas/memoria.py encargo <objeto>             lo que hay que saber para modelar uno
    python herramientas/memoria.py plantillas                   los climas, los suelos y los trabajos validados
    python herramientas/memoria.py plantilla <id de escena> <nombre>  ·  olvida <plantilla>
    python herramientas/memoria.py agarres                      lo aprendido de cómo se coge cada cosa: lo que el revisor encontró mal, y ya salió bien
    python herramientas/memoria.py olvida-agarre <objeto>       que ese objeto se vuelva a coger como al principio

Con `--json`, para leerlo desde otro programa. Vive en `<datos del panel>/aprendizaje/generaciones/` (NOCTURNO_DATOS, o panel/datos):
    registro.jsonl        una línea por generación (lo pedido, segundos, qué se reutilizó y qué se hizo) y otra por medida u opinión
    personas/<id>.json    cuerpo y capa de cada persona dinámica que ha salido, para poder repetirla
    plantillas.json       combinaciones de clima, suelo y suciedad de escenas aprobadas, y cómo se describió su sitio (una playa, un bosque…)
    trabajos.json         cómo se hizo cada trabajo aprobado (cavar un hoyo en barro…): sus medidas, su ritmo y su fuerza
    muestras.json         con cuántas muestras basta en cada clase de escena, medido contra el render completo
    agarres.json          cuánto hubo que corregir la mano para coger bien cada objeto (separarla, girarla, cerrar los dedos), y de qué manera se cogía
    fotos/<id>.jpg        un fotograma de cada escena renderizada, para poder opinar sin abrir nada
    objetos/<objeto>/     los que se han modelado desde aquí: su código, sus fotos y en qué están (`modelar.py`)

Qué cuenta como «salió bien»: que alguien lo apruebe; o, si nadie dice nada, que sus medidas estén en su sitio (pies que no resbalan,
nadie atraviesa nada, la piel no asoma por la ropa). Lo rechazado no se repite nunca. A otras escenas solo pasa lo aprobado a mano: la gente y
las plantillas de clima. Rechazar una escena no cambia a su gente; para eso se rechaza al personaje.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import math
import os
import platform
import re
import secrets
import shutil
import sys
import time
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
TIPOS = ("personaje", "escena", "objeto", "animacion", "trabajo", "render")
UMBRAL = 3                 # escenas distintas que piden un objeto que no existe para que pase a «toca modelarlo»
ESPECIFICA = 3             # campos que tiene que decir una petición para repetir entera a la persona que ya se aprobó
MAX_MB = 16                # el registro: si pasa de aquí se queda con lo opinado y con lo más reciente
DEJA = 3000                # cuántas generaciones quedan entonces
CERCA = 0.25               # dos climas aprobados con números a menos de esto son la misma plantilla
SEPARADOR = "§"


# ------------------------------------------------------------------------------------------------ dónde y cómo se guarda

def carpeta() -> Path:
    base = Path(os.environ.get("NOCTURNO_DATOS") or RAIZ / "panel" / "datos")
    c = base / "aprendizaje" / "generaciones"
    c.mkdir(parents=True, exist_ok=True)
    return c


def _lee(ruta: Path, defecto):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defecto


def _escribe(ruta: Path, datos) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(f"{ruta.suffix}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, ruta)


def _ahora() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def slug(s) -> str:
    s = unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def huella(*cosas) -> str:
    return hashlib.sha1(json.dumps(cosas, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def _abandonado(ruta: Path, viejo: float) -> bool:
    """El cerrojo de un proceso que ya no existe (en esta misma máquina), o demasiado viejo para ser de alguien."""
    try:
        de, _, pid = ruta.read_text(encoding="utf-8").partition(" ")
        if os.name == "posix" and de == platform.node() and pid.isdigit():
            try:
                os.kill(int(pid), 0)
            except ProcessLookupError:
                return True
            except PermissionError:
                pass
        return time.time() - ruta.stat().st_mtime > viejo
    except OSError:
        return False


@contextlib.contextmanager
def candado(ruta: Path, espera: float = 1800, viejo: float = 3600, avisa=None):
    """Uno a la vez, también entre procesos: si dos escenas necesitan al mismo personaje, la segunda espera a que la primera lo haga. `avisa`: a
    quién llamar mientras se espera, al empezar y cada diez minutos."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    toca = t0 + 2
    while True:
        try:
            fd = os.open(ruta, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f"{platform.node()} {os.getpid()}".encode())
            os.close(fd)
            break
        except FileExistsError:
            if _abandonado(ruta, viejo):
                ruta.unlink(missing_ok=True)
                continue
            if time.time() - t0 > espera:
                raise TimeoutError(f"otro proceso lleva demasiado con {ruta.parent.name}; si no hay ninguno, borra {ruta}") from None
            if avisa and time.time() > toca:
                avisa()
                toca = time.time() + 600
            time.sleep(0.25)
    try:
        yield
    finally:
        ruta.unlink(missing_ok=True)


# ------------------------------------------------------------------------------------------------ el registro

_CACHE: dict = {"sello": None, "r": {}}


def _apunta(fila: dict) -> None:
    ruta = carpeta() / "registro.jsonl"
    with candado(carpeta() / "registro.cerrojo", 20, 60):
        with ruta.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(fila, ensure_ascii=False) + "\n")
        if ruta.stat().st_size > MAX_MB * 1e6:
            _recorta(ruta)


def _recorta(ruta: Path) -> None:
    """Se queda con lo que alguien ha opinado, los objetos que faltan y las generaciones más recientes; cada una con sus medidas."""
    r = list(todas().values())
    vale = {x["id"] for x in r[-DEJA:]} | {x["id"] for x in r if x.get("opinion") or x["tipo"] == "objeto"}
    _reescribe(ruta, lambda x: x["id"] in vale)


def _reescribe(ruta: Path, vale) -> None:
    """El registro, solo con lo que vale. Con su cerrojo echado: mientras, otra escena puede estar apuntando lo suyo."""
    tmp = ruta.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in todas().values() if vale(x)), encoding="utf-8", newline="\n")
    os.replace(tmp, ruta)


def _quita(va) -> None:
    with candado(carpeta() / "registro.cerrojo", 20, 60):
        _reescribe(carpeta() / "registro.jsonl", lambda x: not va(x))


def todas() -> dict[str, dict]:
    """{id: generación}, en orden, cada una con sus últimas medidas y su última opinión. Es la copia de la memoria: no se toca."""
    ruta = carpeta() / "registro.jsonl"
    try:
        s = ruta.stat()
    except OSError:
        return {}
    sello = (str(ruta), s.st_mtime_ns, s.st_size)
    if _CACHE["sello"] != sello:
        r: dict[str, dict] = {}
        for linea in ruta.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                f = json.loads(linea)
            except ValueError:
                continue
            if not isinstance(f, dict):
                continue
            if f.get("de") in r:
                r[f["de"]].update({k: v for k, v in f.items() if k not in ("de", "cuando")})
            elif f.get("id") and f.get("tipo") in TIPOS:
                r[f["id"]] = f
        _CACHE.update(sello=sello, r=r)
    return _CACHE["r"]


def apunta(tipo: str, nombre: str, pide, segundos: float | None = None, reutiliza=(), genera=(), **mas) -> str:
    """Una generación. `pide`: el JSON que la pidió; `reutiliza` y `genera`: qué ya estaba y qué hubo que hacer. Devuelve su id."""
    if tipo not in TIPOS:
        raise ValueError(f"tipo «{tipo}»: tiene que ser {', '.join(TIPOS)}")
    gid = f"{tipo[0]}-{time.strftime('%y%m%d%H%M%S')}-{secrets.token_hex(3)}"
    _apunta({"id": gid, "cuando": _ahora(), "tipo": tipo, "nombre": str(nombre)[:80], "pide": pide,
             "segundos": None if segundos is None else round(float(segundos), 1), "reutiliza": list(reutiliza), "genera": list(genera), **mas})
    return gid


def anade(gid: str, **mas) -> None:
    """Algo que se sabe después de generarla."""
    _apunta({"de": gid, "cuando": _ahora(), **mas})


def mide(gid: str, medidas: dict, fallos=()) -> None:
    """Las medidas automáticas de una generación, y qué está fuera de su sitio."""
    anade(gid, medidas=medidas, fallos=list(fallos))


def una(gid: str) -> dict:
    r = todas().get(str(gid))
    if not r:
        raise ValueError(f"no hay ninguna generación «{gid}» en la memoria")
    return r


def estado(r: dict) -> str:
    """«aprobada» o «rechazada» si alguien lo dijo, de ella o de su escena (de una escena rechazada, lo suyo queda «en duda»). Si no, según
    sus medidas: «bien», «mal» o «sin medir». Una escena que se recuperó de otra está como aquella."""
    if r.get("copia_de") in todas():
        return estado(todas()[r["copia_de"]])
    if r.get("opinion") in ("aprobada", "rechazada"):
        return r["opinion"]
    de = todas().get(r.get("escena") or "", {}).get("opinion") if r["tipo"] != "escena" else None
    if de:
        return "aprobada" if de == "aprobada" else "en duda"
    return "sin medir" if r.get("medidas") is None else "mal" if r.get("fallos") else "bien"


def opina(gid: str, bien: bool, nota: str = "") -> dict:
    """Lo que dice una persona de una generación. Manda sobre las medidas. De una escena aprobada se quedan como plantilla su clima y sus trabajos."""
    r = una(gid)
    r = todas().get(r.get("copia_de") or "", r)
    antes = r.get("opinion")
    anade(r["id"], opinion="aprobada" if bien else "rechazada", nota=str(nota or "")[:300], opinado=_ahora())
    if r["tipo"] == "render" and not bien and r.get("clase"):
        olvida_muestras(r["clase"])            # con esas muestras no quedó bien: la próxima vez se vuelve a medir
    if r["tipo"] == "escena":
        if bien and antes != "aprobada":
            if r.get("ambiente"):
                _aprende_plantilla(r)
            _aprende_trabajos(r)
        elif not bien:
            _desaprende(r["id"])
    return una(r["id"])


def elimina(ids) -> int:
    """Escenas que alguien no quiere ver más: se borra lo apuntado de ellas, su fotograma y lo que se aprendió de ellas (su clima, sus trabajos, los objetos que
    pedían). Como si no se hubieran montado. Queda lo que alguien aprobó aparte (un personaje) y lo que tardó en pintar esta máquina. Lo que hay en
    Blender y en los vídeos no se toca. Todo o nada: si una no está, no se borra ninguna."""
    r, ids = todas(), {str(i) for i in ids}
    if not ids or any(r.get(i, {}).get("tipo") != "escena" for i in ids):
        raise ValueError("Esa escena ya no está" if ids else "No has elegido ninguna")
    todas_ = ids | {x["id"] for x in r.values() if x.get("copia_de") in ids}      # una escena recuperada de otra es la misma
    for i in todas_:
        _desaprende(i)
    _quita(lambda x: x["id"] in todas_ or x.get("escena") in todas_ and not x.get("opinion") and x["tipo"] != "render")
    for i in todas_:
        (carpeta() / "fotos" / f"{i}.jpg").unlink(missing_ok=True)
    return len(ids)


def cuesta(tipo: str, clave: str | None = None, genera: str | None = None) -> float | None:
    """Lo que suele tardar (mediana de las últimas 25): de ese tipo; con `clave`, de esa misma; con `genera`, de las que hicieron algo que empieza así."""
    s = sorted([float(r["segundos"]) for r in todas().values() if r["tipo"] == tipo and r.get("segundos") and (clave is None or r.get("clave") == clave)
                and (genera is None or any(q.startswith(genera) for q in r["genera"]))][-25:])
    return s[len(s) // 2] if s else None


# ------------------------------------------------------------------------------------------------ la caché de escenas

def _igual(ruta, t) -> bool:
    try:
        return Path(ruta).stat().st_mtime_ns == t
    except OSError:
        return False


def escena_igual(clave: str) -> dict | None:
    """La última escena con esa clave (el mismo JSON, la misma gente y el mismo código) que nadie ha rechazado y que sigue como se dejó: su
    .blend sin tocar, sus personajes en la librería y sus objetos sin cambiar."""
    for r in reversed(list(todas().values())):
        if r["tipo"] != "escena" or r.get("clave") != clave or r.get("copia_de"):
            continue
        if r.get("opinion") == "rechazada":
            return None
        if _igual(r.get("blend") or "-", r.get("blend_t")) and all(Path(p).is_file() for p in r.get("usa") or []) and \
           all(_igual(p, t) for p, t in (r.get("objetos") or {}).items()):
            return r
    return None


# ------------------------------------------------------------------------------------------------ la caché de personas

def dicho(campos: dict) -> dict:
    """Lo que una petición dice de alguien, sin frase ni huecos: sirve para saber si dos piden lo mismo."""
    r = {}
    for k in ("sexo", "rasgos", "ropa", "cabello", "accesorios"):
        v = campos.get(k)
        if isinstance(v, dict):
            v = {a: b for a, b in v.items() if a != "estado" and b not in (None, "", [])}
        if v:
            r[k] = v
    return r


def cuantos(d: dict) -> int:
    return sum(len(v) if isinstance(v, (dict, list)) else 1 for k, v in d.items() if k != "sexo")


class DeEscena:
    """Lo que la memoria sabe mientras se monta una escena. `lib`: la librería de Blender, donde están las piezas ya hechas."""

    def __init__(s, nombre: str, lib: Path | None = None):
        s.nombre, s.lib, s.usadas, s.de = nombre, Path(lib) if lib else None, set(), {}

    def _personas(s, clave: str):
        return [r for r in reversed(list(todas().values())) if r["tipo"] == "personaje" and r.get("clave") == clave and r.get("persona")]

    def persona(s, pid: str, campos: dict):
        """Quien ya salió con esa petición: en esta misma escena (repetirla da la misma gente), o en otra si alguien la aprobó y se pidió con
        bastante detalle. (cuerpo, capa) o None. Nunca dos veces la misma cara en una escena."""
        d = dicho(campos)
        for r in s._personas(huella(d)):
            misma = r.get("en") == s.nombre and r["nombre"] == pid
            if misma and (r.get("opinion") == "rechazada" or estado(r) == "mal"):
                return None                    # aquí ya salió, y no gustó o le asomaba la piel por la ropa: que se elija otra vez
            if r["persona"] in s.usadas or not (misma or estado(r) == "aprobada" and cuantos(d) >= ESPECIFICA):
                continue
            x = _lee(carpeta() / "personas" / f"{r['persona']}.json", None)
            if isinstance(x, dict) and x.get("cuerpo") and x.get("capa"):
                s.usadas.add(r["persona"])
                s.de[pid] = r["id"]
                return x["cuerpo"], x["capa"]
        return None

    def vuelta(s, pid: str, campos: dict) -> int:
        """Cuántas veces se ha rechazado a esa persona en esta escena: cambia su semilla, para que no salga la misma."""
        return sum(r.get("en") == s.nombre and r["nombre"] == pid and r.get("opinion") == "rechazada" for r in s._personas(huella(dicho(campos))))

    def otra_vez(s) -> int:
        """Cuántas veces se ha rechazado esta escena: lo que nadie ha dicho dónde va, la próxima se coloca de otra manera."""
        return sum(r["tipo"] == "escena" and r["nombre"] == s.nombre and r.get("opinion") == "rechazada" for r in todas().values())

    def hechas(s, sitio: Path) -> list[set[str]] | None:
        """[las piezas de ropa y pelo que ese cuerpo ya tiene en su armario, las combinaciones que salieron mal…]; None si el cuerpo no está hecho."""
        ya = _lee(Path(sitio) / "armario.json", None)
        if not isinstance(ya, list):
            return None
        mal = [set(r["lleva"]) for r in todas().values() if r["tipo"] == "personaje" and r.get("lleva") and (r.get("opinion") == "rechazada" or estado(r) == "mal")]
        return [set(ya), *mal]


def guarda_persona(cuerpo: dict, capa: dict) -> str:
    p = huella(cuerpo, capa)
    f = carpeta() / "personas" / f"{p}.json"
    if not f.is_file():
        _escribe(f, {"cuerpo": cuerpo, "capa": capa})
    return p


# ------------------------------------------------------------------------------------------------ los objetos que faltan

def raiz_de(objeto: str) -> str:
    """«semaforo_01» y «Semáforo» son el mismo."""
    return re.sub(r"(_\d+)+$", "", re.sub(r"^objeto_", "", slug(objeto))) or slug(objeto)


def falta(objeto: str, escena: str, categoria: str = "", tamano=None, escena_id: str | None = None) -> dict:
    """Una escena ha pedido algo que no está modelado y sale como un bulto. Devuelve cómo va su cuenta."""
    n = raiz_de(objeto)
    apunta("objeto", n, {"objeto": str(objeto), "categoria": categoria, "tamano": list(tamano) if tamano else None}, genera=["bulto"], en=escena,
           **({"escena": escena_id} if escena_id else {}))
    return next(x for x in _cuentas() if x["objeto"] == n)


def modelado(objeto: str, como: str = "", segundos: float | None = None) -> None:
    """Ese objeto ya está en la librería: deja de contar como pendiente."""
    apunta("objeto", raiz_de(objeto), {"objeto": str(objeto), "como": como}, segundos, genera=["modelo"])


def modelados() -> dict[str, Path]:
    """Los objetos hechos con `modelar.py` que alguien ha aprobado: {nombre: su código}. De aquí se rehacen si se borra la librería (libreria.py)."""
    return {f.parent.name: f.parent / "pieza.py" for f in sorted((carpeta() / "objetos").glob("*/estado.json"))
            if _lee(f, {}).get("estado") == "aprobado" and (f.parent / "pieza.py").is_file()}


def _cuentas() -> list[dict]:
    d: dict[str, dict] = {}
    for r in todas().values():
        if r["tipo"] == "escena":
            for q in r["reutiliza"]:
                if q.startswith("objeto" + SEPARADOR):
                    d.pop(raiz_de(q.split(SEPARADOR)[1]), None)      # una escena posterior ya lo encontró hecho
        elif r["tipo"] == "objeto" and "modelo" in r["genera"]:
            d.pop(r["nombre"], None)
        elif r["tipo"] == "objeto":
            x = d.setdefault(r["nombre"], {"objeto": r["nombre"], "escenas": [], "categoria": "", "tamano": None, "ultima": ""})
            x["escenas"] += [r["en"]] if r.get("en") and r["en"] not in x["escenas"] else []
            x["categoria"], x["tamano"], x["ultima"] = r["pide"].get("categoria") or x["categoria"], r["pide"].get("tamano") or x["tamano"], r["cuando"]
    r = [{**x, "veces": len(x["escenas"]), "toca": len(x["escenas"]) >= UMBRAL} for x in d.values()]
    return sorted(r, key=lambda x: (-x["veces"], x["objeto"]))


def por_modelar(hay=()) -> list[dict]:
    """Los objetos que se piden y no existen, el más pedido primero. `toca`: pasa el umbral. `hay`: los que la librería tiene hoy."""
    return [x for x in _cuentas() if x["objeto"] not in set(hay)]


def olvida_falta(objeto: str) -> None:
    """Ese objeto no interesa: deja de salir entre los que faltan. Si otra escena lo pide, empieza a contar de cero."""
    n = raiz_de(objeto)
    if not any(x["objeto"] == n for x in _cuentas()):
        raise ValueError("Ese objeto ya no está en la lista")
    _quita(lambda x: x["tipo"] == "objeto" and x["nombre"] == n and "bulto" in x["genera"])


def encargo(objeto: str) -> str:
    """Lo que necesita quien lo vaya a modelar."""
    n = raiz_de(objeto)
    x = next((x for x in _cuentas() if x["objeto"] == n), None)
    if not x:
        raise ValueError(f"nadie ha pedido «{objeto}»; hay: {', '.join(x['objeto'] for x in _cuentas()) or 'nada pendiente'}")
    t = " × ".join(f"{v:g}" for v in x["tamano"]) + " m (ancho, fondo, alto)" if x["tamano"] else "sin medida: la de verdad"
    return "\n".join([f"Modelar «{n}» para la librería del 3D realista.",
                      f"- Lo han pedido {x['veces']} escenas: {', '.join(x['escenas'][:8])}.",
                      f"- Categoría: {x['categoria'] or 'sin decir'}. Tamaño del bulto: {t}.",
                      "- Suelo en z = 0, centro en el origen, frente hacia -y, en metros, y con los nombres de colección y fichero iguales al objeto.",
                      f"- Que lo modele Claude: `python herramientas/modelar.py {n}`, o el botón «Modelar» de Aprendizaje. Gasta cupo.",
                      f"- Con código: una función en motor/taller/estudio/objetos.py con `@objeto_de(\"{n}\", \"{x['categoria'] or 'urbano'}\", …sinónimos)`, y después",
                      f"  `blender -b --python motor/taller/estudio/libreria.py -- <librería> {n}`. A mano: `<librería>/objetos/{n}.blend`.",
                      "- En las escenas que ya están montadas, `reemplaza.py` cambia el bulto por el modelo sin tocar nada más."])


# ------------------------------------------------------------------------------------------------ las plantillas de clima y suelo

def plantillas() -> dict[str, dict]:
    d = _lee(carpeta() / "plantillas.json", {})
    return d if isinstance(d, dict) else {}


def _aprende_plantilla(r: dict, nombre: str = "") -> str:
    """El clima, el suelo, la suciedad y el sitio de una escena aprobada. Si ya había una igual con números parecidos, cuenta una vez más y se promedia."""
    a = r["ambiente"]
    si = {k: a.get(k) for k in ("condicion", "hora_dia", "escenario", "superficie")}
    pon = {k: a[k] for k in ("intensidad", "charcos", "barro_en_piso", "barro", "mojado", "polvo") if isinstance(a.get(k), (int, float))}
    d = plantillas()
    base = slug(nombre) or slug("_".join(str(v) for v in (si["condicion"], si["hora_dia"], si["escenario"]) if v)) or "clima"
    igual = None if nombre else next((n for n, p in d.items() if p["si"] == si and all(abs(p["pon"].get(k, 0) - v) < CERCA for k, v in pon.items())), None)
    if igual:
        p = d[igual]
        n = len(p["escenas"])
        if r["id"] not in p["escenas"]:
            p["pon"] = {k: round((p["pon"].get(k, v) * n + v) / (n + 1), 3) for k, v in pon.items()}
            p["escenas"].append(r["id"])
        p["cuando"] = _ahora()
    else:
        igual = base
        i = 2
        while igual in d and not nombre:
            igual, i = f"{base}_{i}", i + 1
        d[igual] = {"si": si, "pon": pon, "hdri": a.get("hdri"), "escenas": [r["id"]], "de": r["nombre"], "usada": 0, "cuando": _ahora()}
    if a.get("sitio"):
        d[igual]["sitio"] = a["sitio"]
    _escribe(carpeta() / "plantillas.json", d)
    return igual


def sitio_aprobado(nombre: str) -> dict | None:
    """Cómo se describió el sitio de una plantilla: {"escenario", "agua", "mar"}, lo que tuviera. Es para el guion que la pide por su nombre y no dice dónde pasa."""
    x = plantillas().get(slug(nombre), {}).get("sitio")
    return x if isinstance(x, dict) else None


def _desaprende(gid: str) -> None:
    for fichero, d in (("plantillas.json", plantillas()), ("trabajos.json", trabajos())):
        antes = json.dumps(d)
        for n in list(d):
            d[n]["escenas"] = [x for x in d[n]["escenas"] if x != gid]
            if not d[n]["escenas"]:
                del d[n]
        if json.dumps(d) != antes:
            _escribe(carpeta() / fichero, d)


def olvida(nombre: str) -> None:
    for fichero, d in (("plantillas.json", plantillas()), ("trabajos.json", trabajos())):
        if slug(nombre) in d:
            del d[slug(nombre)]
            _escribe(carpeta() / fichero, d)
            return
    raise ValueError(f"no hay ninguna plantilla «{nombre}»; hay: {', '.join([*plantillas(), *trabajos()]) or 'ninguna'}")


def plantilla_de(gid: str, nombre: str) -> str:
    """Una escena, con un nombre puesto por alguien. Darle nombre es aprobarla."""
    r = una(gid)
    if r["tipo"] != "escena" or not r.get("ambiente"):
        raise ValueError("una plantilla sale de una escena")
    if not slug(nombre):
        raise ValueError("ponle un nombre a la plantilla")
    if r.get("opinion") != "aprobada":
        anade(gid, opinion="aprobada", opinado=_ahora())
    return _aprende_plantilla(una(gid), nombre)


def plantilla_para(es: dict) -> str | None:
    """La mejor para lo que pide un guion. `es`: condicion, hora_dia, escenario, superficie, intensidad, charcos y barro_en_piso, solo lo que
    haya dicho. Lo dicho tiene que coincidir (los números, de cerca); entre las que quedan, la más veces aprobada y la más reciente."""
    if not es.get("condicion"):
        return None
    vale = [(n, p) for n, p in plantillas().items() if all(p["si"].get(k) == es[k] for k in ("condicion", "hora_dia", "escenario", "superficie") if es.get(k))
            and all(abs(p["pon"].get(k, es[k]) - es[k]) < CERCA for k in ("intensidad", "charcos", "barro_en_piso") if isinstance(es.get(k), (int, float)))]
    return max(vale, key=lambda x: (len(x[1]["escenas"]), x[1]["cuando"]))[0] if vale else None


def completa(J: dict, es: dict) -> dict | None:
    """Rellena lo que el JSON de una escena no dice del clima y del suelo con una plantilla validada. Lo dicho no se toca. `"plantilla"` elige
    una por su nombre, y `"plantilla": false`, ninguna. Devuelve {"nombre", "puso", "estado"}: cuál, qué ha puesto, y cómo de sucia y mojada va
    la gente que no diga otra cosa."""
    pide = J.get("plantilla")
    if pide is False or (n := slug(pide) if isinstance(pide, str) else plantilla_para(es)) is None:
        return None
    d = plantillas()
    if n not in d:
        raise KeyError(n)
    p, puso = d[n], []
    cl = J["escenario"].setdefault("clima", {}) or {}
    J["escenario"]["clima"], su = cl, J["superficie"]
    for donde, k, v in ((cl, "condicion", p["si"].get("condicion")), (cl, "hora_dia", p["si"].get("hora_dia")), (cl, "intensidad", p["pon"].get("intensidad")),
                        (cl, "hdri", p.get("hdri")), (su, "tipo", p["si"].get("superficie")), (su, "charcos", p["pon"].get("charcos")),
                        (su, "barro_en_piso", p["pon"].get("barro_en_piso"))):
        if v is not None and donde.get(k) is None:
            donde[k] = v
            puso.append(f"{k} {v}")
    if puso:
        d[n]["usada"] = d[n].get("usada", 0) + 1
        _escribe(carpeta() / "plantillas.json", d)
    return {"nombre": n, "puso": puso, "estado": {k: p["pon"][k] for k in ("barro", "mojado", "polvo") if k in p["pon"]}}


# ------------------------------------------------------------------------------------------------ los trabajos: cavar, abrir una zanja…

MEDIDAS_TRABAJO = ("largo", "ancho", "hondo", "ritmo", "fuerza")      # lo que se copia de uno aprobado; lo demás lo dice la frase o la semilla


def trabajos() -> dict[str, dict]:
    """Los aprobados: {nombre: {"si": qué trabajo es, "pon": con qué números, "escenas", "dice", "usada"}}."""
    d = _lee(carpeta() / "trabajos.json", {})
    return d if isinstance(d, dict) else {}


def _aprende_trabajos(r: dict) -> list[str]:
    """Cómo se hizo cada trabajo de una escena aprobada. Uno igual con números parecidos cuenta una vez más, y se promedia."""
    d, r_ = trabajos(), []
    for t in (r.get("trabajos") or {}).values():
        si = {k: t.get(k) for k in ("verbo", "herramienta", "material", "forma")}
        pon = {k: t[k] for k in MEDIDAS_TRABAJO if isinstance(t.get(k), (int, float))}
        if not si["verbo"]:
            continue
        n = next((n for n, p in d.items() if p["si"] == si and all(abs(p["pon"].get(k, v) - v) <= CERCA * abs(v) for k, v in pon.items())), None)
        if n and r["id"] not in d[n]["escenas"]:
            m = len(d[n]["escenas"])
            d[n]["pon"] = {k: round((d[n]["pon"].get(k, v) * m + v) / (m + 1), 3) for k, v in pon.items()}
            d[n]["escenas"].append(r["id"])
        elif not n:
            base = n = slug("_".join(str(si[k]) for k in ("verbo", "forma", "material") if si[k]))
            i = 2
            while n in d:
                n, i = f"{base}_{i}", i + 1
            d[n] = {"si": si, "pon": pon, "escenas": [r["id"]], "dice": str(t.get("indicacion") or "")[:200], "usada": 0}
        d[n]["cuando"] = _ahora()
        r_.append(n)
    if r_:
        _escribe(carpeta() / "trabajos.json", d)
    return r_


def trabajo_aprobado(si: dict | None, nombre: str | None = None) -> dict | None:
    """Uno que ya gustó: por su nombre, o el más veces aprobado de los que son ese mismo trabajo. Devuelve {"nombre", "si", "pon"}, y cuenta que se ha usado."""
    d = trabajos()
    if nombre:
        if slug(nombre) not in d:
            raise KeyError(f"no hay ningún trabajo aprobado «{nombre}»; hay: {', '.join(d) or 'ninguno todavía'}")
        n = slug(nombre)
    else:
        vale = [(n, p) for n, p in d.items() if p["si"] == si]
        if not vale:
            return None
        n = max(vale, key=lambda x: (len(x[1]["escenas"]), x[1]["cuando"]))[0]
    d[n]["usada"] = d[n].get("usada", 0) + 1
    _escribe(carpeta() / "trabajos.json", d)
    return {"nombre": n, "si": d[n]["si"], "pon": d[n]["pon"]}


def no_sabe(que: str, nombre: str, escena: str, escena_id: str | None = None) -> None:
    """Una indicación pide un trabajo, una herramienta, un material o una forma que aún no está, y ha salido lo más parecido."""
    apunta("trabajo", slug(nombre)[:60] or "sin_nombre", {"que": que, "dice": str(nombre)[:200]}, genera=["parecido"], en=escena, **({"escena": escena_id} if escena_id else {}))


def por_aprender() -> list[dict]:
    """Lo que las indicaciones piden y aún no se sabe hacer, lo más pedido primero. Deja de contar cuando una escena posterior ya lo hace."""
    d: dict[tuple, dict] = {}
    for r in todas().values():
        if r["tipo"] == "escena":
            for t in (r.get("trabajos") or {}).values():
                for que, k in (("trabajo", "verbo"), ("herramienta", "herramienta"), ("material", "material"), ("forma", "forma")):
                    d.pop((que, slug(t.get(k) or "")), None)
        elif r["tipo"] == "trabajo" and "parecido" in r["genera"]:
            x = d.setdefault((r["pide"]["que"], r["nombre"]), {"que": r["pide"]["que"], "nombre": r["nombre"], "dice": r["pide"]["dice"], "escenas": []})
            x["escenas"] += [r["en"]] if r.get("en") and r["en"] not in x["escenas"] else []
    return sorted(({**x, "veces": len(x["escenas"]), "toca": len(x["escenas"]) >= UMBRAL} for x in d.values()), key=lambda x: (-x["veces"], x["nombre"]))


def olvida_por_aprender(que: str, nombre: str) -> None:
    """Algo que no hace falta que aprenda. Si otra escena lo pide, vuelve a salir."""
    if not any((x["que"], x["nombre"]) == (que, nombre) for x in por_aprender()):
        raise ValueError("Eso ya no está en la lista")
    _quita(lambda x: x["tipo"] == "trabajo" and "parecido" in x["genera"] and (x["pide"]["que"], x["nombre"]) == (que, nombre))


# ------------------------------------------------------------------------------------------------ con cuántas muestras basta

# Segundos por fotograma de la previa (True) y del final, en vertical, medidos el 29-12-2026 en una RTX 3050 de portátil con un vídeo entero de tres personas en
# un tren en marcha: de 6 a 8 en un plano abierto y de 8 a 13 en los cerrados
POR_FOTOGRAMA = {True: 4.0, False: 12.0}


def por_fotograma(previa: bool) -> float:
    """Lo que tarda esta máquina en pintar un fotograma: la mediana de sus últimos renders. Mientras no haya ninguno, lo que midió la fábrica."""
    x = sorted([r["por_fotograma"] for r in todas().values() if r.get("tipo") == "render" and r.get("por_fotograma") and bool(r.get("previa")) == previa][-9:])
    return x[len(x) // 2] if x else POR_FOTOGRAMA[previa]


def minutos_pintando(segundos: float, donde: str = "aqui") -> dict:
    """Lo que se tarda en pintar en Blender un vídeo de esos segundos, en minutos: la previa (un fotograma de cada dos, más pequeño) y el final. Aquí, con lo
    medido en esta máquina. En máquinas alquiladas («maquinas»), a ojo, lo que sale de cuadrilla.py: cuanto más dura, entre más se reparte, y por eso crece despacio."""
    if donde == "maquinas":
        return {"previa": 2.7 + segundos * 0.045, "final": 3.2 + segundos * 0.1}
    return {"previa": segundos * 15 * por_fotograma(True) / 60, "final": segundos * 30 * por_fotograma(False) / 60}


def maquinas_para(segundos: float) -> int:
    """Entre cuántas máquinas alquiladas se reparte el final de un vídeo de esos segundos, a ojo: crece con la raíz de lo que dura (3 para 5 s, 5 para 15 s, 10 para 58 s)
    hasta donde da una conexión normal. La cuenta buena, con las que hay en ese momento, es la de cuadrilla.py."""
    return max(1, min(11, round(1.35 * math.sqrt(segundos))))


def muestras(clase: str) -> dict | None:
    """Lo medido en esa clase de escena: {"muestras", "umbral", …}, o None si aún no se ha medido."""
    d = _lee(carpeta() / "muestras.json", {})
    return d.get(clase) if isinstance(d, dict) else None


def aprende_muestras(clase: str, dato: dict) -> None:
    d = _lee(carpeta() / "muestras.json", {})
    _escribe(carpeta() / "muestras.json", {**(d if isinstance(d, dict) else {}), clase: {**dato, "cuando": _ahora()}})


def olvida_muestras(clase: str) -> None:
    d = _lee(carpeta() / "muestras.json", {})
    if isinstance(d, dict) and d.pop(clase, None):
        _escribe(carpeta() / "muestras.json", d)


# ------------------------------------------------------------------------------------------------ cómo se coge cada cosa
#
# El revisor (motor/taller/estudio/revisor.py) mide cada mano contra lo que sostiene. Lo que salía mal y se corrigió, si la escena corregida pasa la
# revisión, se queda aquí: la próxima vez que salga ese objeto se coge así desde el principio, y con lo de varios objetos se corrige su manera de
# coger (con asa, en pinza, rodeándolo), que vale para uno que nadie ha cogido aún. Quien lo usa es motor/taller/estudio/agarres.py (`AJUSTES`).

MANERAS = ("asa", "pinza", "cilindrico", "palma")
DEDOS = ("f_index", "f_middle", "f_ring", "f_pinky", "thumb")
HACEN = 2                   # objetos distintos corregidos hacia el mismo lado para que la corrección valga para todos los que se cogen así
TOPE_AGARRE = {"palma_mm": 45.0, "cierre": 50.0, "mueve": (25.0, 30.0)}      # más que esto no es corregir un agarre: es otro, y no se guarda


def objeto_de(nombre) -> str:
    """«Botella.001» y «botella 2» son la misma cosa: el nombre con que se aprende (el mismo de agarres.py, `nombre_de`)."""
    return re.sub(r"_\d+$", "", slug(re.sub(r"\.\d+$", "", str(nombre or ""))))


def _correccion(c) -> dict | None:
    """Solo lo que se sabe usar, y dentro de lo razonable. None si no dice nada, o si dice un disparate."""
    if not isinstance(c, dict):
        return None
    num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)      # noqa: E731
    p, ci, mu = c.get("palma_mm") or 0.0, c.get("cierre") or {}, c.get("mueve") or []
    if not num(p) or abs(p) > TOPE_AGARRE["palma_mm"] or not isinstance(ci, dict) or not all(k in DEDOS and num(v) and abs(v) <= TOPE_AGARRE["cierre"] for k, v in ci.items()):
        return None
    if mu and (not isinstance(mu, list) or len(mu) != 6 or not all(num(x) for x in mu) or max(map(abs, mu[:3])) > TOPE_AGARRE["mueve"][0] or max(map(abs, mu[3:])) > TOPE_AGARRE["mueve"][1]):
        return None
    r = {**({"palma_mm": round(p, 1)} if p else {}), **({"cierre": {k: round(v, 1) for k, v in ci.items() if v}} if any(ci.values()) else {}), **({"mueve": [round(x, 1) for x in mu]} if any(mu) else {})}
    return r or None


def _agarres() -> dict[str, dict]:
    d = _lee(carpeta() / "agarres.json", {})
    return {n: m for n, m in d.items() if isinstance(m, dict)} if isinstance(d, dict) else {}


def _a_medias(v: list) -> float:
    """Lo que tienen en común varias correcciones: la del medio si van todas hacia el mismo lado; si unas dicen una cosa y otras la contraria, nada."""
    v = sorted(v)
    return 0.0 if v[0] <= 0 <= v[-1] else (v[len(v) // 2] + v[(len(v) - 1) // 2]) / 2


def agarres() -> dict:
    """Lo aprendido, como lo quiere agarres.py: {"objetos": {nombre: {manera: corrección}}, "categorias": {manera: corrección}}."""
    d = _agarres()
    ob = {n: {c: y for c, x in m.items() if (y := _correccion(x))} for n, m in d.items()}
    ca = {}
    for c in MANERAS:
        l = [y for m in d.values() if (x := m.get(c)) and x.get("estado") == "probado" and (y := _correccion(x))]
        if len(l) < HACEN:
            continue
        x = {"palma_mm": _a_medias([y.get("palma_mm", 0.0) for y in l]), "cierre": {k: _a_medias([(y.get("cierre") or {}).get(k, 0.0) for y in l]) for k in DEDOS}, "mueve": [_a_medias([(y.get("mueve") or [0.0] * 6)[i] for y in l]) for i in range(6)]}
        if y := _correccion(x):
            ca[c] = y
    return {"objetos": {n: m for n, m in ob.items() if m}, "categorias": ca}


def aprende_agarres(rev: dict, escena: str = "") -> dict[str, list[str]]:
    """Lo que enseña el registro de una escena revisada: lo que se corrigió y ha salido bien, `probado`; lo que se propone corregir, `a prueba`, para que se vuelva a
    montar con ello; y lo que estaba a prueba y sigue mal, fuera. Devuelve {"aprende": […], "prueba": […], "olvida": […]}, por nombre de objeto."""
    malos = {(x.get("objeto_id"), x.get("personaje_id")) for t in ("objeto_flotante", "objeto_incrustado", "orientacion_incoherente") for z in ("fallas", "avisos") for x in (rev.get(z) or {}).get(t) or []}
    cogidos = [x for x in rev.get("sostenidos") or [] if isinstance(x, dict)]
    r: dict[str, list[str]] = {"aprende": [], "prueba": [], "olvida": []}
    if not rev.get("agarres") and not any(x.get("estado") == "a prueba" for m in _agarres().values() for x in m.values()):
        return r
    with candado(carpeta() / "agarres.cerrojo", espera=30, viejo=60):
        d = _agarres()
        quien = {objeto_de(x.get("que") or x.get("objeto_id")): (x.get("objeto_id"), x.get("personaje_id")) for x in cogidos}
        for n, m in list(d.items()):                           # lo que se estaba probando, y sale en esta escena
            for c, x in list(m.items()):
                if x.get("estado") != "a prueba" or n not in quien or x.get("escena") != escena:
                    continue
                if quien[n] in malos:
                    del m[c]
                    r["olvida"].append(n)
                else:
                    x.update(estado="probado", veces=1, cuando=_ahora())
                    r["aprende"].append(n)
            if not m:
                del d[n]
        for x in rev.get("agarres") or []:
            n, c, y = objeto_de(x.get("objeto")), x.get("agarre"), _correccion(x.get("corrige"))
            if not n or c not in MANERAS or n in r["olvida"]:
                continue
            ya = d.get(n, {}).get(c)
            mal = (x.get("objeto_id"), x.get("personaje_id")) in malos
            if x.get("sabido"):                                # se cogió con lo aprendido: cuenta si ha vuelto a valer
                if ya and not mal:
                    ya["veces"] = ya.get("veces", 0) + 1
                continue
            if not y or (mal and not x.get("a_prueba")):
                continue
            d.setdefault(n, {})[c] = {**y, "estado": "a prueba" if x.get("a_prueba") else "probado", "tipo": x.get("tipo"), "antes": x.get("antes"), "despues": x.get("despues"), "veces": 0 if x.get("a_prueba") else 1, "escena": escena, "cuando": _ahora()}
            r["prueba" if x.get("a_prueba") else "aprende"].append(n)
        _escribe(carpeta() / "agarres.json", d)
    return {k: list(dict.fromkeys(v)) for k, v in r.items()}


def olvida_agarre(objeto: str) -> None:
    with candado(carpeta() / "agarres.cerrojo", espera=30, viejo=60):
        d = _agarres()
        if objeto_de(objeto) not in d:
            raise KeyError(f"no hay nada aprendido de «{objeto}»; hay: {', '.join(d) or 'nada todavía'}")
        del d[objeto_de(objeto)]
        _escribe(carpeta() / "agarres.json", d)


def _dice_agarre(x: dict) -> str:
    """Una corrección, dicha para leerla."""
    p, ci, mu, a = x.get("palma_mm"), x.get("cierre") or {}, x.get("mueve"), x.get("antes") or {}
    r = [f"la palma, {abs(p):g} mm más {'lejos' if p > 0 else 'cerca'}"] if p else []
    r += [f"la mano corrida {max(map(abs, mu[:3])):g} mm y girada {max(map(abs, mu[3:])):g}°"] if mu else []
    r += [f"dedos {'más cerrados' if sum(ci.values()) > 0 else 'más abiertos'} (hasta {max(map(abs, ci.values())):.0f}°)"] if ci else []
    return ", ".join(r) + (f" · fallaba: {a['falta']:g} cm sin tocar y {a['hondo']:g} cm clavados" if {"falta", "hondo"} <= set(a) else "")


# ------------------------------------------------------------------------------------------------ para enseñarlo

def foto(gid: str) -> Path | None:
    f = carpeta() / "fotos" / f"{gid}.jpg"
    return f if re.fullmatch(r"[a-z]-\d{12}-[0-9a-f]{6}", str(gid)) and f.is_file() else None


def pon_foto(gid: str, ruta: Path) -> None:
    f = carpeta() / "fotos"
    f.mkdir(exist_ok=True)
    shutil.copyfile(ruta, f / f"{gid}.jpg")


def _dice(r: dict) -> str:
    """Lo pedido, en una línea."""
    p = r.get("pide") or {}
    if not isinstance(p, dict):
        return str(p)[:160]
    if p.get("obra"):
        return p.get("dice") or f"obra «{p['obra']}»"
    if r["tipo"] == "escena":
        c = (p.get("escenario") or {}).get("clima") or {}
        q = [(p.get("escenario") or {}).get("tipo"), c.get("condicion"), c.get("hora_dia"), f"{len(p.get('personajes') or [])} personajes"]
        return " · ".join(str(x) for x in q if x)
    if p.get("descripcion"):
        return str(p["descripcion"])[:160]
    if r["tipo"] == "render":
        return f"fotogramas {p.get('de')} a {p.get('a')}" + (", en pequeño" if p.get("previa") else "")
    d = {k: v for k, v in p.items() if k not in ("personaje_id", "posicion", "rotacion_z", "rotacion_y", "tipo_personaje") and v not in (None, "", [], {})}
    return re.sub(r'["{}]', "", json.dumps(d, ensure_ascii=False))[:160]


def publica(r: dict) -> dict:
    """Una generación como la enseña el panel."""
    return {**{k: r.get(k) for k in ("id", "cuando", "tipo", "nombre", "segundos", "medidas", "nota", "en")}, "fallos": r.get("fallos") or [], "estado": estado(r),
            "opinion": r.get("opinion"), "dice": _dice(r), "foto": bool(foto(r["id"])), "reutiliza": len(r["reutiliza"]), "genera": len(r["genera"]),
            "hecho": [q.split(SEPARADOR)[-1] for q in r["genera"]][:12], "de_memoria": bool(r.get("copia_de") or r.get("de_memoria"))}


def lista(tipo: str | None = None, limite: int = 40) -> list[dict]:
    return [publica(r) for r in reversed(list(todas().values())) if tipo in (None, r["tipo"])][:limite]


def resumen() -> dict:
    """Las cuentas: cuánto se ha hecho, cuánto se reutiliza, y si las escenas de ahora se montan más deprisa que las primeras."""
    rs = list(todas().values())
    med = lambda x: sorted(x)[len(x) // 2] if x else None      # noqa: E731
    tipos = {}
    for t in TIPOS:
        x = [r for r in rs if r["tipo"] == t]
        e = [estado(r) for r in x]
        tipos[t] = {"veces": len(x), "aprobadas": e.count("aprobada"), "rechazadas": e.count("rechazada"), "mal": e.count("mal")}
    esc = [r for r in rs if r["tipo"] == "escena" and r.get("segundos")]
    n = 5 if len(esc) >= 10 else 0                 # con menos, la comparación depende de qué escenas tocaron
    por_cosa = lambda x: med([r["segundos"] / max(1, len(r["reutiliza"]) + len(r["genera"])) for r in x])      # noqa: E731 — una escena con más gente tarda más
    parte = lambda x: round(100 * sum(len(r["reutiliza"]) for r in x) / max(1, sum(len(r["reutiliza"]) + len(r["genera"]) for r in x)))      # noqa: E731
    ten = {"escenas": len(esc)}
    if n:
        a, b = esc[:n], esc[-n:]
        ten |= {"antes_s": round(por_cosa(a), 1), "ahora_s": round(por_cosa(b), 1), "reutilizaba": parte(a), "reutiliza": parte(b)}
    p = por_modelar()
    return {"generaciones": len(rs), "tipos": tipos, "reutilizado": parte(esc) if esc else None, "ahorrado_s": round(sum(float(r.get("ahorra") or 0) for r in rs)),
            "tendencia": ten, "por_modelar": len(p), "tocan": [x["objeto"] for x in p if x["toca"]], "umbral": UMBRAL, "plantillas": len(plantillas()), "trabajos": len(trabajos()), "por_aprender": len(por_aprender()),
            "sin_opinar": sum(r["tipo"] == "escena" and not r.get("opinion") and not r.get("copia_de") for r in rs)}


def _tiempo(s: float) -> str:
    return f"{s:.0f} s" if s < 90 else f"{s / 60:.0f} min" if s < 5400 else f"{s / 3600:.1f} h".replace(".", ",")


# ------------------------------------------------------------------------------------------------ la orden

def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    en_json = "--json" in a
    a = [x for x in a if x != "--json"]
    limite = 20
    if "--limite" in a:
        i = a.index("--limite")
        limite = int(a[i + 1]) if i + 1 < len(a) and a[i + 1].isdigit() else limite
        del a[i:i + 2]
    que = a[0] if a else "resumen"
    di = lambda x, texto: print(json.dumps(x, ensure_ascii=False, indent=1) if en_json else texto)      # noqa: E731
    try:
        if que in ("-h", "--help"):
            print(__doc__)
        elif que == "resumen":
            r = resumen()
            t = r["tendencia"]
            di(r, "\n".join([f"{r['generaciones']} generaciones: " + ", ".join(f"{v['veces']} de {k}" for k, v in r["tipos"].items() if v["veces"]) if r["generaciones"] else "todavía no hay nada apuntado",
                             *([f"de lo que piden las escenas, el {r['reutilizado']} % ya estaba hecho; unos {_tiempo(r['ahorrado_s'])} ahorrados"] if r["reutilizado"] is not None else []),
                             *([f"montar cada cosa que pide una escena: {t['antes_s']:g} s al principio, {t['ahora_s']:g} s ahora"] if t.get("antes_s") is not None else []),
                             *([f"toca modelar: {', '.join(r['tocan'])} (`encargo <objeto>`)"] if r["tocan"] else []),
                             f"{r['por_modelar']} objetos pendientes · {r['por_aprender']} cosas que aún no sabe hacer · {r['plantillas']} plantillas de clima y {r['trabajos']} de trabajo · {r['sin_opinar']} escenas sin opinión (`lista escena`)"]))
        elif que == "lista" and len(a) <= 2 and (len(a) == 1 or a[1] in TIPOS):
            x = lista(a[1] if len(a) == 2 else None, limite)
            di(x, "\n".join(f"{r['id']}  {r['tipo']:9} {r['nombre'][:28]:28} {r['estado']:9} " + (f"{r['segundos']:.0f} s  " if r["segundos"] is not None else "") + r["dice"][:90]
                            + (f"  ← {'; '.join(r['fallos'])}" if r["fallos"] else "") for r in x) or "nada todavía")
        elif que in ("aprueba", "rechaza") and len(a) in (2, 3):
            r = publica(opina(a[1], que == "aprueba", a[2] if len(a) == 3 else ""))
            di(r, f"{r['tipo']} «{r['nombre']}»: {r['estado']}")
        elif que == "elimina" and len(a) > 1:
            n = elimina(a[1:])
            di({"eliminadas": n}, f"{n} {'escena eliminada' if n == 1 else 'escenas eliminadas'}")
        elif que == "pendientes":
            x, y = por_modelar(), por_aprender()
            di({"objetos": x, "trabajos": y}, "\n".join([f"{'TOCA  ' if p['toca'] else '      '}{p['objeto']:28} {p['veces']} escenas · {p['categoria'] or '-'} · {', '.join(p['escenas'][:4])}" for p in x] or ["no falta ningún objeto"])
               + "".join(f"\naún no sabe: {p['que']} «{p['dice'][:60]}» · {p['veces']} escenas · {', '.join(p['escenas'][:4])}" for p in y))
        elif que == "encargo" and len(a) == 2:
            di({"encargo": encargo(a[1])}, encargo(a[1]))
        elif que == "plantillas":
            d = {**plantillas(), **trabajos()}
            di(d, "\n".join(f"{n:34} {', '.join(f'{k} {v:g}' for k, v in p['pon'].items())} · {len(p['escenas'])} aprobadas · usada {p.get('usada', 0)}" for n, p in d.items()) or "ninguna todavía: salen de las escenas aprobadas")
        elif que == "plantilla" and len(a) == 3:
            n = plantilla_de(a[1], a[2])
            di({"plantilla": n}, f"guardada: `\"plantilla\": \"{n}\"` en el JSON de una escena")
        elif que == "agarres" and len(a) == 1:
            d, sabe = _agarres(), agarres()
            di({**sabe, "detalle": d}, "\n".join([f"{n:24} {c:11} {x.get('estado', ''):9} {x.get('veces', 0)} veces · {_dice_agarre(x)}" for n, m in d.items() for c, x in m.items()]
                                                + [f"{'(todos)':24} {c:11} {_dice_agarre(x)}" for c, x in sabe["categorias"].items()]) or "nada todavía: se aprende cuando el revisor encuentra un agarre mal y la escena corregida pasa")
        elif que == "olvida-agarre" and len(a) == 2:
            olvida_agarre(a[1])
            di({"ok": True}, "olvidado")
        elif que == "olvida" and len(a) == 2:
            olvida(a[1])
            di({"ok": True}, "olvidada")
        else:
            print(__doc__)
            return 2
    except (ValueError, KeyError) as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False) if en_json else str(e))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
