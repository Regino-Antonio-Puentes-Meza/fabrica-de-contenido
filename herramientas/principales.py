"""Los personajes principales: los que se quedan fijos, como Key y Regi. Cada uno tiene la cara y el cuerpo congelados, su vestuario, su voz y su
miniatura, y sale igual en todas las escenas y vídeos: solo cambian la ropa, lo menor del pelo, la expresión, la actuación y el estado.
Son opcionales: salen en un vídeo si se eligen en el perfil o en el Estudio, o si la idea los nombra. Si no, a la gente se la inventa el director.

    python herramientas/principales.py                          la galería: quién hay y cómo se le llama en una escena
    python herramientas/principales.py ver <quien>              todo lo de uno, en JSON
    python herramientas/principales.py nuevos                   los personajes nuevos que esperan la pregunta «¿guardar como principal?»
    python herramientas/principales.py guarda <nuevo> [--nombre "Lía"]      sí: pasa a la galería
    python herramientas/principales.py descarta <nuevo>         no: solo vale para la escena en la que salió
    python herramientas/principales.py crea "mujer mayor, pelo rizado blanco, abrigo verde" [--nombre "Lía"] [--principal] [--origen imagen]
    python herramientas/principales.py renombra <quien> "Nombre nuevo"
    python herramientas/principales.py edita <quien> "pelo más corto"          cambia su maestro (y `deshace <quien>` lo devuelve)
    python herramientas/principales.py corrige <nuevo> "la nariz más ancha"     lo mismo con uno nuevo que aún no se ha guardado (y `deshace <nuevo>`)
    python herramientas/principales.py elimina <quien>  ·  restaura [<quien>]   los de serie (Key y Regi) se pueden recuperar
    python herramientas/principales.py voz <quien> es-MX                propone voces para él en ese idioma (no gasta) y dice la que tiene
    python herramientas/principales.py voz <quien> es-MX ximena         esa es la suya desde ahora («auto»: la que mejor le va; «quita»: ninguna)
    python herramientas/principales.py carta <quien>[,<quien>…] [--estilo 2d|3d|detallado]   lo que lee de ellos el director de un vídeo

Con `--json`, para leerlo desde otro programa. La miniatura y el maestro de Blender los hace `motor/taller/estudio/maestro.py`.

Todo vive en `<datos del panel>/principales/` (NOCTURNO_DATOS, o panel/datos): es de esta instalación, no del repositorio.
    <id>/ficha.json       nombre, cuerpo (la malla: cara, complexión, altura) y capa (piel, pelo, ojos, ropa) congelados, vestuario, versión y voces
    <id>/foto.jpg         la miniatura: un render del personaje, nunca la foto de una persona
    nuevos/<id>.json      los que se acaban de crear y nadie ha decidido todavía (con su <id>.jpg)
    decididos.json        lo que ya se contestó que no, y los de serie que se han quitado, para no volver a preguntar

Los de serie salen de `motor/taller/estudio/fichas/*.json` que tengan un bloque `principal`. Mientras nadie los toque aquí, siguen a su ficha; en
cuanto se edita uno, manda lo de esta instalación.

**La voz** va por idioma, `voces: {"es-MX": {nombre, id, genero, ficha, por}}`: la de un acento no vale para todos. En un idioma nuevo se le elige otra
parecida y se añade (`asegura_voz`, con las reglas de `herramientas/voces.py`): queda como propuesta (`por: "automatica"`) hasta que alguien la confirma o
la cambia (`"elegida"`). No es parte del maestro: cambiarla no rehace nada en Blender ni deja vieja la miniatura.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import shutil
import sys
import time
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import idiomas  # noqa: E402
import voces  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
ESTUDIO = RAIZ / "motor" / "taller" / "estudio"
ORIGENES = ("serie", "imagen", "escena", "indicaciones")
MAX_NUEVOS = 60            # los que esperan respuesta: si se juntan más, se van los más viejos
MAX_ANTERIORES = 5         # cuántos maestros de antes se guardan para poder deshacer
NOMBRES = {"mujer": ("Lía", "Nora", "Vera", "Alma", "Inés", "Zoe", "Mara", "Elsa", "Iris", "Luna", "Olivia", "Carmen", "Julia", "Rita", "Sara"),
           "hombre": ("Leo", "Bruno", "Hugo", "Dani", "Nico", "Teo", "Iván", "Saúl", "Gael", "Marco", "Óscar", "Pablo", "Raúl", "Simón", "Tomás")}
# nombres que en una escena dicen un papel, no una persona: no sirven para sugerir ni para guardar
GENERICOS = {"personaje", "persona", "hombre", "mujer", "extra", "chico", "chica", "nino", "nina", "senor", "senora", "alguien", "protagonista",
             "secundario", "actor", "actriz", "ref_hombre", "ref_mujer", "fijo", "dinamico", "nuevos", "principal", "bebe", "guardia", "cliente", "clienta", "jefe", "jefa",
             "turista", "taxista", "deportista", "ciclista", "estudiante", "detective", "testigo", "bailarina", "bailarin", "ladron", "ladrona", "fotografo", "fotografa",
             *(p + g for p in ("vendedor", "camarer", "cociner", "bomber", "pintor", "panader", "pescador", "enfermer", "carter", "vecin", "amig", "jardiner", "repartidor",
                               "conductor", "corredor", "alumn", "maestr", "presentador", "music", "cantante", "escritor", "mariner", "piloto", "astronauta", "portera", "porter")
               for g in ("", "o", "a"))}


# ------------------------------------------------------------------------------------------------ dónde y cómo se guarda

def carpeta() -> Path:
    base = Path(os.environ.get("NOCTURNO_DATOS") or RAIZ / "panel" / "datos")
    c = base / "principales"
    c.mkdir(parents=True, exist_ok=True)
    return c


def _lee(ruta: Path, defecto):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defecto


def _escribe(ruta: Path, datos) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(f"{ruta.suffix}.{os.getpid()}.tmp")            # el suyo: dos encargos a la vez guardan la misma ficha
    tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, ruta)


def _ahora() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def slug(s) -> str:
    s = unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def _taller():
    """`variacion` y `reparto` del taller: leen lo que se pide de un personaje, y no necesitan Blender."""
    if str(ESTUDIO) not in sys.path:
        sys.path.append(str(ESTUDIO))          # al final: aquí mandan los módulos de la fábrica
    import reparto
    import variacion
    return variacion, reparto


def _huella(*cosas) -> str:
    return hashlib.sha1(json.dumps(cosas, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


def identidad(cuerpo: dict, capa: dict) -> str:
    """Quién es, sin lo que lleva puesto: la misma persona con otra ropa es la misma."""
    pelo = {k: capa["pelo"].get(k) for k in ("peinado", "corte", "color", "canas")}
    return _huella({k: v for k, v in cuerpo.items() if k != "maestro"}, capa["piel"], pelo, capa["ojos"], capa.get("rasgos"), capa.get("altura"), *([capa["vello"]] if capa.get("vello") else []))


# ------------------------------------------------------------------------------------------------ la galería

def _decididos() -> dict:
    d = _lee(carpeta() / "decididos.json", {})
    return {"descartados": list(d.get("descartados") or []), "quitados": list(d.get("quitados") or [])}


def _de_serie() -> dict:
    """Los que trae la fábrica: {id: ficha del taller}."""
    r = {}
    for f in sorted((ESTUDIO / "fichas").glob("*.json")):
        x = _lee(f, {})
        if isinstance(x.get("principal"), dict):
            r[f.stem] = x
    return r


def _nace_de_serie(pid: str, f: dict) -> dict:
    V, _ = _taller()
    P = f["principal"]
    cuerpo, capa = V.separa(f)
    ficha = {"id": pid, "nombre": P["nombre"], "alias": [], "sexo": P.get("sexo") or "mujer", "origen": P.get("origen", "serie"), "de_serie": True,
             "descripcion": P.get("descripcion", ""), "nota": "", "vestuario": P.get("vestuario") or {}, "ropa": P.get("ropa") or next(iter(P.get("vestuario") or {}), None),
             "en_2d": P.get("en_2d"), "de": _huella(f), "version": 1, "creado": _ahora(), "cambiado": _ahora(), "cuerpo": cuerpo, "capa": capa, "anteriores": [],
             "voces": P.get("voces") or {}}
    _escribe(carpeta() / pid / "ficha.json", ficha)
    foto = ESTUDIO / "fichas" / f"{pid}.jpg"
    if foto.is_file():
        shutil.copyfile(foto, carpeta() / pid / "foto.jpg")
        _escribe(carpeta() / pid / "foto.json", {"de": _huella(cuerpo, capa)})
    return ficha


def _renace(pid: str, f: dict, ya: dict | None) -> dict:
    """Uno de serie, como dice su ficha de hoy. Si ya estaba y su cuerpo es otro, su maestro cambia de nombre: así la librería hace el bueno."""
    n = _nace_de_serie(pid, f)
    if ya:
        n["version"] = ya.get("version", 1) + (_huella(ya["cuerpo"]) != _huella(n["cuerpo"]))
        n["alias"], n["creado"] = ya.get("alias", []), ya.get("creado", n["creado"])
        n["voces"] = {**n["voces"], **(ya.get("voces") or {})}         # la voz se eligió aquí: no la cambia una ficha nueva
        _guarda(n)
    return n


def todos() -> list[dict]:
    """Las fichas enteras, los de serie primero. La primera vez, Key y Regi se congelan aquí."""
    quitados = _decididos()["quitados"]
    for pid, f in _de_serie().items():
        ya = _lee(carpeta() / pid / "ficha.json", None)
        if pid not in quitados and (ya is None or ya.get("de") and ya["de"] != _huella(f)):
            _renace(pid, f, ya)
    r = [x for p in carpeta().glob("*/ficha.json") if isinstance(x := _lee(p, None), dict) and x.get("cuerpo") and x.get("capa")]
    return sorted(r, key=lambda x: (not x.get("de_serie"), x.get("creado", ""), x["id"]))


def busca(nombre) -> dict | None:
    """El principal que se llama así: por su id, su nombre o uno que tuvo antes."""
    q = slug(nombre)
    if not q:
        return None
    for x in todos():
        if q == x["id"] or q == slug(x["nombre"]) or q in x.get("alias", []):
            return x
    return None


def _uno(nombre) -> dict:
    f = busca(nombre)
    if not f:
        raise ValueError(f"no hay ningún personaje principal «{nombre}»; hay: {', '.join(x['nombre'] for x in todos()) or 'ninguno'}")
    return f


def maestro(f: dict) -> str:
    """El nombre de su fichero en la librería de Blender. Cambia solo si se edita su cuerpo: lo que haga el código nuevo no lo toca."""
    return f"{f['id']}_v{f.get('version', 1)}"


def foto(pid: str) -> Path | None:
    for r in (carpeta() / slug(pid) / "foto.jpg", carpeta() / "nuevos" / f"{slug(pid)}.jpg"):
        if r.is_file():
            return r
    return None


def _foto_al_dia(f: dict) -> bool:
    return bool(foto(f["id"])) and _lee(carpeta() / f["id"] / "foto.json", {}).get("de") == _huella(f["cuerpo"], f["capa"])


def retrato_al_dia(x: dict) -> bool:
    """Lo mismo de uno nuevo: si su retrato es de como es ahora. De qué es cada retrato se apunta al lado, en `<id>.de`; uno de antes de que se apuntara
    vale si a ese personaje no se le ha corregido nada."""
    r = carpeta() / "nuevos" / x["id"]
    if not r.with_suffix(".jpg").is_file():
        return False
    try:
        return r.with_suffix(".de").read_text(encoding="utf-8").strip() == _huella(x["cuerpo"], x["capa"])
    except OSError:
        return not x.get("anteriores")


def sin_retrato() -> list[dict]:
    """Los nuevos a los que Blender les debe el retrato: no lo tienen, o es de antes de una corrección."""
    return [x for x in nuevos() if not retrato_al_dia(x)]


def sin_maestro(libreria: Path) -> list[dict]:
    """Los de la galería a los que Blender les debe algo: su maestro en esa librería, o la miniatura."""
    return [f for f in todos() if not _foto_al_dia(f) or not (Path(libreria) / "principales" / maestro(f) / "maestro.json").is_file()]


def retratado(x: dict) -> None:
    """Acaba de salir el retrato de uno nuevo (lo llama maestro.py): `x` es como era al pintarlo, que mientras tanto se le puede haber corregido algo."""
    if (carpeta() / "nuevos" / f"{x['id']}.json").is_file():
        (carpeta() / "nuevos" / f"{x['id']}.de").write_text(_huella(x["cuerpo"], x["capa"]) + "\n", encoding="utf-8")
    else:                                      # ya se decidió, y se llevó el que hubiera: este sobra
        _quita_nuevo(carpeta() / "nuevos" / f"{x['id']}.json")


def _quita_nuevo(r: Path) -> None:
    for fin in (".json", ".jpg", ".de"):
        r.with_suffix(fin).unlink(missing_ok=True)


def publico(f: dict) -> dict:
    """Lo que enseñan el panel y el director: sin la malla ni los números."""
    return {**{k: f.get(k) for k in ("id", "nombre", "sexo", "origen", "descripcion", "nota", "ropa", "vestuario", "version", "creado", "cambiado")},
            "de_serie": bool(f.get("de_serie")), "maestro": maestro(f), "foto": bool(foto(f["id"])), "foto_al_dia": _foto_al_dia(f),
            "edad": edad(f), "voces": f.get("voces") or {},
            "se_puede_deshacer": bool(f.get("anteriores")), "en_2d": en_2d(f), "colores": colores(f)}


def edad(f: dict) -> str:
    """nino, joven, adulto o mayor, por la edad de su cuerpo."""
    V, _ = _taller()
    return voces.edad_de_anos(V.anos_de(float(f["cuerpo"]["cuerpo"].get("age", 0.5))))


def colores(f: dict) -> dict:
    """Para dibujarlo en pequeño mientras no tiene retrato: piel, pelo y ropa."""
    k = f["capa"]
    arriba, abajo = _colores({"vestuario": {}, **f})
    d = en_2d({"vestuario": {}, **f})
    return {"piel": d["piel"], "pelo": k["pelo"]["color"], "peinado": d["pelo"], "ropa": arriba, "abajo": abajo, "gafas": bool(k.get("gafas"))}


def lista() -> list[dict]:
    return [publico(f) for f in todos()]


def _nombre_libre(nombre: str, menos: str | None = None) -> str:
    n = " ".join(str(nombre or "").split())[:40]
    q = slug(n)
    if not q or not re.search(r"[a-z]", q):
        raise ValueError("el nombre tiene que llevar alguna letra")
    if q in GENERICOS or re.fullmatch(r"(personaje|extra|persona)_?\d*", q):
        raise ValueError(f"«{n}» no sirve de nombre: en una escena es una palabra corriente")
    for x in todos():
        if x["id"] != menos and q in (x["id"], slug(x["nombre"]), *x.get("alias", [])):
            raise ValueError(f"ya hay un personaje principal que se llama «{x['nombre']}»")
    return n


def _guarda(f: dict) -> dict:
    f["cambiado"] = _ahora()
    _escribe(carpeta() / f["id"] / "ficha.json", f)
    return f


# ------------------------------------------------------------------------------------------------ su voz

def como_habla(f: dict) -> dict:
    """Lo que se mira de él para elegirle una voz (voces.candidatas): sexo, edad y carácter."""
    return {"sexo": f["sexo"], "edad": edad(f), "papel": "", "caracter": f.get("nota") or ""}


def _las_de_otros(f: dict, idioma: str) -> set[str]:
    """Las voces que ya llevan los demás principales en ese idioma: dos personajes fijos no suenan igual."""
    return {v["id"] for x in todos() if x["id"] != f.get("id") for k, v in (x.get("voces") or {}).items() if k == idioma and v.get("id")}


def _pon_voz(f: dict, idioma: str, voz: dict | None) -> dict:
    """Solo toca `voces`: ni la versión, ni la fecha de sus cambios, ni si sigue a su ficha de serie."""
    f["voces"] = {k: v for k, v in {**(f.get("voces") or {}), idioma: voz}.items() if v}
    _escribe(carpeta() / f["id"] / "ficha.json", f)
    return f


def _idioma(idioma: str) -> str:
    if idioma not in idiomas.IDIOMAS:
        raise ValueError(f"no conozco el idioma «{idioma}» (python herramientas/idiomas.py)")
    return idioma


def propone_voces(quien: str, idioma: str, cuantas: int = 4) -> dict:
    """Voces que le irían, para oírlas y elegir: {voz (la que tiene, o None), propuestas, aviso}. Vale también para uno nuevo sin decidir."""
    f = busca(quien) or _lee(carpeta() / "nuevos" / f"{slug(quien)}.json", None) or _uno(quien)
    voz, parecida, aviso = voces.guardada(f.get("voces") or {}, _idioma(idioma), f["sexo"], f.get("nombre") or "ese personaje")
    q = como_habla(f)
    ps = voces.propuestas(idioma, q, cuantas, _las_de_otros(f, idioma) | ({voz["id"]} if voz else set()), parecida)
    return {"voz": voz, "propuestas": [{k: x[k] for k in ("nombre", "id", "genero", "edad", "ficha", "motivo")} for x in ps],
            "aviso": aviso or ("" if ps or voz else voces.automatica(idioma, q)[1])}


def elige_voz(quien: str, idioma: str, voz: str, a_proposito: bool = False) -> tuple[dict, str]:
    """La voz de uno en un idioma: su nombre o su id («auto», la que mejor le va; «», ninguna). Devuelve (la ficha, lo que haya que avisar). Una de otro
    género no se guarda sin `a_proposito`."""
    f = _uno(quien)
    if not voz:
        return _pon_voz(f, _idioma(idioma), None), ""
    if voz == "auto":
        return _elige_sola(f, _idioma(idioma))
    x = voces.busca(_idioma(idioma), voz)
    if x["existe"] is not True and not (x["existe"] is None and x["habla"]):      # sin catálogo solo se sabe de las de la casa
        raise ValueError(f"no hay ninguna voz «{voz}» para {idioma}" if x["existe"] is False else
                         f"no se puede leer el catálogo de voces de Cartesia ({idiomas.ULTIMO_ERROR or 'está vacío'})")
    if not x["habla"]:
        raise ValueError(f"«{x['nombre']}» no es una voz de {idiomas.IDIOMAS[idioma]['idioma'].lower()}")
    if x["genero"] in voces.SEXOS and f["sexo"] in voces.SEXOS and x["genero"] != f["sexo"] and not a_proposito:
        raise ValueError(f"«{x['nombre']}» es una voz de {x['genero']} y {f['nombre']} es {f['sexo']}")
    aviso = f"«{x['nombre']}» es una voz neutra" if x["genero"] == "neutra" else ""
    if x["id"] in _las_de_otros(f, idioma):
        aviso = f"{next(o['nombre'] for o in todos() if o['id'] != f['id'] and (o.get('voces') or {}).get(idioma, {}).get('id') == x['id'])} ya habla con «{x['nombre']}»"
    return _pon_voz(f, idioma, voces.para_guardar(x, "elegida")), aviso


def _elige_sola(f: dict, idioma: str) -> tuple[dict, str]:
    _, parecida, _ = voces.guardada({k: v for k, v in (f.get("voces") or {}).items() if k != idioma}, idioma, f["sexo"], f["nombre"])
    x, aviso = voces.automatica(idioma, como_habla(f), _las_de_otros(f, idioma), parecida)
    if not x:
        raise ValueError(f"{f['nombre']} se queda sin voz en {idioma}: {aviso}")
    return _pon_voz(f, idioma, voces.para_guardar(x, "automatica")), aviso


def asegura_voz(quien: str, idioma: str) -> tuple[dict | None, str]:
    """La voz de uno en un idioma, para un vídeo: la suya; si no la tiene, la que ya lleva en otro acento de ese idioma y también habla este; y si no,
    otra parecida. Las dos últimas se quedan en su ficha, como propuesta. (None, por qué) si no hay forma de elegirla ahora."""
    f = _uno(quien)
    voz, _, aviso = voces.guardada(f.get("voces") or {}, _idioma(idioma), f["sexo"], f["nombre"])
    if voz and voz["de"] == idioma:
        return voz, aviso
    if voz:
        _pon_voz(f, idioma, voces.para_guardar(voz, "automatica"))
        return voz, aviso
    try:
        f, mas = _elige_sola(f, idioma)
    except ValueError as e:
        return None, aviso or str(e)
    return f["voces"][idioma], (f"{aviso}: ahora lleva «{f['voces'][idioma]['nombre']}»" if aviso else mas)


# ------------------------------------------------------------------------------------------------ crear, cambiar y quitar

def crea(nombre: str, cuerpo: dict, capa: dict, sexo: str, origen: str = "indicaciones", descripcion: str = "", con_foto: Path | None = None,
         con_voces: dict | None = None) -> dict:
    """Uno nuevo en la galería, con su cuerpo y su capa congelados tal como están."""
    n = _nombre_libre(nombre)
    cuerpo = {k: v for k, v in cuerpo.items() if k != "maestro"}
    f = _guarda({"id": slug(n), "nombre": n, "alias": [], "sexo": sexo, "origen": origen if origen in ORIGENES else "indicaciones", "de_serie": False,
                 "descripcion": str(descripcion or "")[:400], "nota": "", "vestuario": {}, "ropa": None, "en_2d": None, "version": 1, "creado": _ahora(),
                 "cuerpo": copy.deepcopy(cuerpo), "capa": copy.deepcopy(capa), "anteriores": [], "voces": dict(con_voces or {})})
    if con_foto and con_foto.is_file():
        pon_foto(f["id"], con_foto)
    return f


def pon_foto(quien: str, ruta: Path) -> None:
    """La miniatura de uno: un render suyo en JPEG. Apunta de qué maestro es, para saber si se queda vieja."""
    f = _uno(quien)
    if ruta.resolve() != (carpeta() / f["id"] / "foto.jpg").resolve():
        shutil.copyfile(ruta, carpeta() / f["id"] / "foto.jpg")
    _escribe(carpeta() / f["id"] / "foto.json", {"de": _huella(f["cuerpo"], f["capa"])})


def renombra(quien: str, nombre: str) -> dict:
    """Otro nombre. Las escenas de antes siguen valiendo: el nombre viejo se queda como alias."""
    f = _uno(quien)
    n = _nombre_libre(nombre, f["id"])
    viejo = slug(f["nombre"])
    f["alias"] = [a for a in dict.fromkeys([*f.get("alias", []), viejo]) if a not in (f["id"], slug(n))]
    f["nombre"], f["de"] = n, None             # ya es cosa de esta instalación: no vuelve a seguir a su ficha de serie
    return _guarda(f)


def elimina(quien: str) -> str:
    """Fuera de la galería. Si es de serie, se apunta para que no vuelva solo (`restaura` lo trae)."""
    f = _uno(quien)
    d = _decididos()
    if f.get("de_serie") and f["id"] not in d["quitados"]:
        d["quitados"].append(f["id"])
    d["descartados"] = list(dict.fromkeys([*d["descartados"], identidad(f["cuerpo"], f["capa"])]))[-400:]
    _escribe(carpeta() / "decididos.json", d)
    shutil.rmtree(carpeta() / f["id"])
    return f["nombre"]


def quitados() -> list[dict]:
    """Los de serie que se han eliminado y se pueden recuperar."""
    q = _decididos()["quitados"]
    return [{"id": pid, "nombre": f["principal"]["nombre"]} for pid, f in _de_serie().items() if pid in q]


def restaura(quien: str | None = None) -> list[str]:
    """Devuelve a la galería los de serie que se quitaron; y si `quien` sigue en ella, lo deja como vino de fábrica."""
    serie = _de_serie()
    ids = [slug(quien)] if quien else _decididos()["quitados"]
    r = []
    for pid in ids:
        pid = pid if pid in serie else (busca(pid) or {}).get("id")
        if pid not in serie:
            raise ValueError(f"«{quien}» no es de los de serie: {', '.join(serie)}")
        r.append(_renace(pid, serie[pid], _lee(carpeta() / pid / "ficha.json", None))["nombre"])
        d = _decididos()
        d["quitados"] = [x for x in d["quitados"] if x != pid]
        _escribe(carpeta() / "decididos.json", d)
    return r


def _retoca(cuerpo: dict, capa: dict, pide, quien: str) -> tuple[dict, dict, list[str]]:
    """Un cambio pedido con palabras o con campos, aplicado a un maestro. Devuelve también lo que no se entendió."""
    V, R = _taller()
    avisos: list[str] = []
    p = R.campos({"descripcion": pide} if isinstance(pide, str) else pide, avisos, quien)
    if not p.get("rasgos") and not p.get("ropa") and not p.get("cabello"):
        raise ValueError("no entiendo qué hay que cambiarle: " + ("; ".join(avisos) or "di qué rasgo, pelo o ropa"))
    c, k = V.retoca({"personaje_id": quien, "seed": 0, "rasgos": p.get("rasgos") or {}, "ropa": p.get("ropa") or {}, "cabello": p.get("cabello"),
                     "accesorios": p.get("accesorios")}, cuerpo, capa, avisos)
    return c, k, avisos


def edita(quien: str, cambios: dict) -> dict:
    """Cambia su ficha: `nombre`, `descripcion`, `nota`, `ropa` (con qué sale si no se dice), `vestuario` ({nombre: ropa, o null para quitarlo}) y
    `maestro` (cómo es: una frase o los campos de una escena). Devuelve {"ficha", "avisos"}."""
    f = _uno(quien)
    f["de"] = None                             # tocado aquí: desde ahora no sigue a su ficha de serie
    avisos: list[str] = []
    if cambios.get("nombre") and slug(cambios["nombre"]) != slug(f["nombre"]):
        f = renombra(f["id"], cambios["nombre"])
    for k, tope in (("descripcion", 400), ("nota", 400)):
        if k in cambios:
            f[k] = str(cambios[k] or "").strip()[:tope]
    if isinstance(cambios.get("vestuario"), dict):
        _, R = _taller()
        for n, ropa in cambios["vestuario"].items():
            n = slug(n)
            if ropa is None:
                f["vestuario"].pop(n, None)
            elif n:
                f["vestuario"][n] = R.campos({"ropa": ropa}, avisos, f["nombre"])["ropa"]
                if not f["vestuario"][n]:
                    raise ValueError(f"no entiendo la ropa de «{n}»")
    if "ropa" in cambios:
        n = slug(cambios["ropa"]) or None
        if n and n not in f["vestuario"]:
            raise ValueError(f"«{cambios['ropa']}» no está en su vestuario: {', '.join(f['vestuario']) or 'vacío'}")
        f["ropa"] = n
    if f["ropa"] and f["ropa"] not in f["vestuario"]:
        f["ropa"] = next(iter(f["vestuario"]), None)
    if cambios.get("maestro"):
        c, k, av = _retoca(f["cuerpo"], f["capa"], cambios["maestro"], f["nombre"])
        avisos += av
        f["anteriores"] = [*f.get("anteriores", []), {"version": f["version"], "cuerpo": f["cuerpo"], "capa": f["capa"]}][-MAX_ANTERIORES:]
        if _huella(c) != _huella(f["cuerpo"]):
            f["version"] = 1 + max([f["version"], *(x["version"] for x in f["anteriores"])])
        f["cuerpo"], f["capa"], f["en_2d"] = c, k, None if f.get("en_2d") and k["piel"] != f["capa"]["piel"] else f.get("en_2d")
    return {"ficha": publico(_guarda(f)), "avisos": avisos}


def corrige(nuevo: str, pide) -> dict:
    """Cambia a uno nuevo que aún no se ha guardado, con una frase («la nariz un poco más ancha, sin gafas») o con campos. Devuelve {"nuevo", "avisos"}."""
    r = carpeta() / "nuevos" / f"{slug(nuevo)}.json"
    x = _lee(r, None)
    if not isinstance(x, dict):
        raise ValueError(f"no hay ningún personaje nuevo «{nuevo}» esperando respuesta")
    c, k, avisos = _retoca(x["cuerpo"], x["capa"], pide, x["nombre_sugerido"])
    if _huella(c, k) == _huella(x["cuerpo"], x["capa"]):
        raise ValueError("; ".join(avisos) or "eso no le cambia nada: ya es así, o no puede ir a más")
    x["anteriores"] = [*x.get("anteriores", []), {"cuerpo": x["cuerpo"], "capa": x["capa"]}][-MAX_ANTERIORES:]
    x.update(cuerpo=c, capa=k, identidad=identidad(c, k))
    _escribe(r, x)
    return {"nuevo": _nuevo_publico(x), "avisos": avisos}


def deshace(quien: str) -> dict:
    """El maestro de antes del último cambio; o cómo era uno nuevo antes de la última corrección."""
    r = carpeta() / "nuevos" / f"{slug(quien)}.json"
    x = _lee(r, None)
    if isinstance(x, dict) and x.get("anteriores"):
        x.update(x["anteriores"].pop())
        x["identidad"] = identidad(x["cuerpo"], x["capa"])
        _escribe(r, x)
        return {**x, "nombre": x["nombre_sugerido"]}
    f = _uno(quien)
    if not f.get("anteriores"):
        raise ValueError(f"{f['nombre']} no tiene ningún cambio que deshacer")
    x = f["anteriores"].pop()
    f["version"], f["cuerpo"], f["capa"] = x["version"], x["cuerpo"], x["capa"]
    return _guarda(f)


# ------------------------------------------------------------------------------------------------ «¿guardar como personaje principal?»

def sugiere(sexo: str, de: str = "") -> str:
    """Un nombre para uno nuevo: el que ya lleva en la escena, si es un nombre; si no, uno que no use nadie."""
    q = slug(de)
    _, R = _taller()
    corriente = q in GENERICOS or not q or any(p in GENERICOS or p.isdigit() or p in R.HOMBRE or p in R.MUJER or p in R.OFICIO for p in q.split("_"))
    usados = {slug(n) for x in todos() for n in (x["nombre"], x["id"], *x.get("alias", []))}
    if not corriente and q not in usados:
        return str(de).replace("_", " ").strip().title()[:40]
    libres = [n for n in NOMBRES["hombre" if sexo == "hombre" else "mujer"] if slug(n) not in usados]
    return libres[int(_huella(q), 16) % len(libres)] if libres else f"Personaje {len(usados) + 1}"


def _sexo(cuerpo: dict) -> str:
    return "hombre" if cuerpo["cuerpo"].get("gender", 1) > 0.5 else "mujer"


def propone(q: dict, origen: str = "escena", escena: str = "", descripcion: str = "", con_voces: dict | None = None) -> dict | None:
    """Uno recién creado, a la espera de que alguien diga si se guarda. Si ya es un principal, o ya se dijo que no, no se vuelve a preguntar.
    `q`: lo que da `reparto.Reparto.quien` (id, cuerpo y capa). `con_voces`: la que tuvo donde salió, por idioma, para que se la quede."""
    quien = identidad(q["cuerpo"], q["capa"])
    if quien in _decididos()["descartados"] or any(identidad(f["cuerpo"], f["capa"]) == quien for f in todos()):
        return None
    d = carpeta() / "nuevos"
    for r in d.glob("*.json"):
        x = _lee(r, {})
        if x.get("identidad") == quien:
            if escena and escena not in x["escenas"]:
                x["escenas"].append(escena)
                _escribe(r, x)
            return x
    sexo = _sexo(q["cuerpo"])
    x = {"id": f"{slug(q.get('id')) or 'personaje'}_{quien[:6]}", "identidad": quien, "nombre_sugerido": sugiere(sexo, q.get("id", "")), "sexo": sexo,
         "origen": origen if origen in ORIGENES else "escena", "escenas": [escena] if escena else [], "descripcion": str(descripcion or q.get("frase") or "")[:400],
         "creado": _ahora(), "cuerpo": {k: v for k, v in q["cuerpo"].items() if k != "maestro"}, "capa": q["capa"], "voces": con_voces or {}}
    _escribe(d / f"{x['id']}.json", x)
    for r in sorted(d.glob("*.json"), key=lambda r: r.stat().st_mtime)[:-MAX_NUEVOS]:
        _quita_nuevo(r)
    return x


def nuevos() -> list[dict]:
    """Los que esperan la pregunta, el más reciente primero."""
    r = [x for f in (carpeta() / "nuevos").glob("*.json") if isinstance(x := _lee(f, None), dict) and x.get("cuerpo")]
    return sorted(r, key=lambda x: x.get("creado", ""), reverse=True)


def _nuevo_publico(x: dict) -> dict:
    return {**{k: x.get(k) for k in ("id", "nombre_sugerido", "sexo", "origen", "escenas", "descripcion", "creado")}, "edad": edad(x), "foto": bool(foto(x["id"])),
            "foto_al_dia": retrato_al_dia(x), "se_puede_deshacer": bool(x.get("anteriores")), "colores": colores(x)}


def nuevos_publico() -> list[dict]:
    return [_nuevo_publico(x) for x in nuevos()]


def decide(nuevo: str, principal: bool, nombre: str | None = None) -> dict | None:
    """La respuesta a «¿guardar como personaje principal?». Sí: su maestro queda congelado en la galería. No: se queda en su escena y no se vuelve a preguntar."""
    r = carpeta() / "nuevos" / f"{slug(nuevo)}.json"
    x = _lee(r, None)
    if not isinstance(x, dict):
        raise ValueError(f"no hay ningún personaje nuevo «{nuevo}» esperando respuesta")
    f = None
    if principal:
        al_dia = retrato_al_dia(x)
        f = crea(nombre or x["nombre_sugerido"], x["cuerpo"], x["capa"], x["sexo"], x["origen"], x["descripcion"], r.with_suffix(".jpg"), x.get("voces"))
        if not al_dia:                         # se queda con el que haya, pero se sabe que es viejo
            (carpeta() / f["id"] / "foto.json").unlink(missing_ok=True)
    else:
        d = _decididos()
        d["descartados"] = list(dict.fromkeys([*d["descartados"], x["identidad"]]))[-400:]
        _escribe(carpeta() / "decididos.json", d)
    _quita_nuevo(r)
    return f


def de_indicaciones(texto, nombre: str = "", principal: bool = False, origen: str = "indicaciones", semilla=None, dice: str = "") -> dict:
    """Uno nuevo a partir de una frase (o de los campos de una escena), sin pasar por ninguna. Devuelve {"nuevo"|"ficha", "avisos"}. `dice`: cómo se describe en
    su ficha, si no es con esa frase."""
    _, R = _taller()
    avisos: list[str] = []
    p = {"descripcion": texto} if isinstance(texto, str) else dict(texto)
    if not str(p.get("descripcion") or "").strip() and not p.get("rasgos"):
        raise ValueError("descríbelo: hombre o mujer, edad, piel, pelo y ropa")
    if principal and nombre:
        _nombre_libre(nombre)                  # antes de crear nada: un nombre que no vale no deja un personaje a medias
    if semilla is not None:
        p["seed"] = semilla
    q = R.Reparto(R.ficha, None, f"galeria-{time.time_ns()}").quien({**p, "tipo_personaje": "dinamico"}, avisos, slug(nombre) or "personaje")
    x = propone(q, origen, "", dice or p.get("descripcion") or "")
    if x is None:
        raise ValueError("ese personaje ya está en la galería, o ya se dijo que no se guardaba")
    if principal:
        return {"ficha": publico(decide(x["id"], True, nombre or None)), "avisos": avisos}
    return {"nuevo": next(n for n in nuevos_publico() if n["id"] == x["id"]), "avisos": avisos}


# ------------------------------------------------------------------------------------------------ para quien monta la escena

def _colores(f: dict, ropa: dict | None = None) -> tuple[str, str]:
    """Los colores de una ropa suya (o de la que lleva de serie) en los estilos de dibujo: arriba y piernas. Con vestido, las piernas son su piel."""
    V, _ = _taller()
    k, r = f["capa"], ropa or f["vestuario"].get(f.get("ropa") or "", {})
    prenda = V.busca(r["prenda"], V.PRENDA, V.IGUAL_PRENDA) if r.get("prenda") else k["ropa"].get("entero")
    arriba = r.get("color") or k["colores"].get("arriba") or "#5b6b82"
    abajo = r.get("color_abajo") or (None if r.get("prenda") else k["colores"].get("abajo"))
    if not abajo:
        abajo = {"vestido": V.mueve(k["piel"], 0.22), "overol_industrial": arriba, "toga": arriba, "traje": arriba}.get(prenda, "#26344f")
    return arriba, abajo


def en_2d(f: dict) -> dict:
    """El mismo personaje en los estilos de dibujo (2D y 3D): su entrada de `reparto` (motor/API.md § 5)."""
    V, _ = _taller()
    k = f["capa"]
    pelo = {"rizos_sueltos": "rizado", "rizado_largo": "rizado", "afro": "rizado", "largo": "largo", "melena": "largo", "coleta": "coleta", "trenza": "coleta",
            "trenzas": "coleta", "corto": "corto", "degradado": "corto", "ondulado_corto": "corto", "rapado": "corto", None: "calvo"}.get(k["pelo"]["peinado"], "corto")
    arriba, abajo = _colores(f)
    d = {"cuerpo": "tubo", "piel": V.mueve(k["piel"], 0.22), "pelo": pelo, "colorPelo": k["pelo"]["color"], "ojos": k["ojos"], "labios": V.mueve(k["labios"], 0.15),
         "pestanas": f["sexo"] == "mujer", "ropa": {"color": arriba}, "piernas": abajo}
    if isinstance(k["pelo"].get("recogido"), str) or k["pelo"]["peinado"] and V.peinado(k["pelo"]).startswith("mono_"):
        d["pelo"] = "mono"                     # el moño del dibujo; la coleta de quien la lleva solo a ratos no es su peinado
    if k.get("gafas"):
        d["gafas"] = "cuadradas"
    v = k.get("vello") or {}
    if v.get("barba") and v["barba"][0] != "patillas":
        d["barba"] = "perilla" if v["barba"][0] in ("perilla", "candado") else "larga" if v["barba"][1] >= 0.6 else "corta"
    if v.get("bigote"):
        d["bigote"] = "fino" if v["bigote"][0] in ("fino", "corriente") else "grande"
    if v:
        color, canas = V.vello(k)
        d["colorBarba"] = V._hex([a + (b - a) * canas for a, b in zip(V._rgb(color), V._rgb("#cfcac2"))])
    return {**d, **(f.get("en_2d") or {})}


def en_detallado(f: dict) -> dict:
    """El que más se le parece de los modelos del «3D detallado» (motor/API.md § 5c), con sus colores. Es una aproximación: la cara es la del modelo."""
    V, _ = _taller()
    k, c = f["capa"], f["cuerpo"]["cuerpo"]
    edad, peinado = float(c.get("age", 0.5)), k["pelo"]["peinado"]      # la edad de MakeHuman: 0,19 son 10 años; 0,5, 25; 1, 90
    vestuario = f["vestuario"].get(f.get("ropa") or "", {})
    prenda = V.busca(vestuario["prenda"], V.PRENDA, V.IGUAL_PRENDA) if vestuario.get("prenda") else None
    if f["sexo"] == "hombre":
        modelo = "leo" if edad < 0.3 else "ramon" if edad > 0.72 else "bruno" if prenda == "traje" else "mateo"
    else:
        modelo = "lucia" if edad < 0.3 else "rosa" if edad > 0.72 else "amara" if peinado == "afro" else "lola"
    arriba, abajo = _colores(f)
    return {"modelo": modelo, "piel": V.mueve(k["piel"], 0.12), "colorPelo": k["pelo"]["color"], "colorCejas": k["pelo"].get("cejas") or k["pelo"]["color"], "ojos": k["ojos"],
            "labios": k["labios"], "ropa": {"color": arriba}, "piernas": "#26344f" if prenda == "vestido" or not prenda and k["ropa"].get("entero") == "vestido" else abajo}


def _copia(f: dict, fijo: bool, por: str) -> dict:
    """Lo que se lleva un vídeo de un personaje: lo que hace falta para sacarlo, sin la malla. Si luego se edita o se borra, el vídeo no cambia."""
    ropas = {n: dict(zip(("ropa", "piernas"), _colores(f, r))) for n, r in f["vestuario"].items()}
    return {**{k: f.get(k) for k in ("id", "nombre", "sexo", "descripcion", "nota", "ropa")}, "edad": edad(f), "voces": f.get("voces") or {}, "fijo": fijo,
            "por": por, "vestuario": ropas, "en_2d": en_2d(f), "en_detallado": en_detallado(f)}


def nombrados(texto: str) -> list[dict]:
    """Los principales que salen por su nombre en un texto (con su mayúscula: «Luna» puede ser ella, «luna» no)."""
    return [f for f in todos() if re.search(rf"(?<!\w){re.escape(f['nombre'])}(?!\w)", str(texto or ""))]


def para_video(ids: list[str] | None, idea: str = "", idioma: str = "") -> list[dict]:
    """La copia que se lleva un vídeo en su encargo: los elegidos en el Estudio (un principal, o uno nuevo sin guardar, que solo vale para él) y los
    principales que la idea nombra sin que nadie los eligiera (`por: "idea"`: el director decide si habla de ellos). Con `idioma`, cada principal va con su
    voz en él; si aún no la tiene, se le elige y se queda en su ficha."""
    r = []
    con_voz = lambda f: _uno(f["id"]) if idioma and asegura_voz(f["id"], idioma)[0] else f      # noqa: E731
    for i in dict.fromkeys(str(x).strip() for x in ids or [] if str(x).strip()):
        f = busca(i)
        x = None if f else _lee(carpeta() / "nuevos" / f"{slug(i)}.json", None)
        if f:
            r.append(_copia(con_voz(f), True, "elegido"))
        elif isinstance(x, dict):
            r.append(_copia({**x, "nombre": x["nombre_sugerido"], "vestuario": {}, "ropa": None}, False, "elegido"))
        else:
            _uno(i)                            # no está en ningún sitio: lo dice con los que hay
    ya = {x["id"] for x in r}
    return r + [_copia(con_voz(f), True, "idea") for f in nombrados(idea) if f["id"] not in ya]


def pon_voces(encargo: dict) -> bool:
    """Las voces que le faltan a un encargo ya creado (uno de antes, o hecho sin poder leer el catálogo de Cartesia): las de la ficha de cada principal en
    su idioma, para que hable como en los demás vídeos. Lo que ya lleva no se toca. True si cambió algo."""
    idioma, cambio = encargo.get("idioma"), False
    for p in encargo.get("principales") or []:
        if idioma in idiomas.IDIOMAS and p.get("fijo") and not (p.get("voces") or {}).get(idioma) and (f := busca(p.get("id"))) and f["sexo"] == p.get("sexo"):
            voz, _ = asegura_voz(f["id"], idioma)
            if voz:
                p["voces"], cambio = {**(p.get("voces") or {}), idioma: {k: v for k, v in voz.items() if k != "de"}}, True
    return cambio


def para_carta(personajes: list[dict] | None, estilo: str = "2d") -> list[str]:
    """Lo que lee el director de los personajes de su encargo (`para_video`): quiénes son, qué puede cambiarles y cómo se ponen en su estilo. Si no eligieron a
    ninguno, que se los invente a partir de la idea. A un encargo de antes, que no lo dice (None), nada."""
    if personajes is None:
        return []
    ps = [p for p in personajes if isinstance(p, dict) and p.get("nombre")]
    if not ps:
        return [f"**Este vídeo no lleva personajes principales**: quien lo encarga no ha elegido a ninguno, así que no saques a nadie de la galería ({', '.join(f['nombre'] for f in todos()) or 'vacía'}), "
                "aunque salga en algún ejemplo. A la gente te la inventas tú a partir de la idea: los que haga falta, y de cada uno su oficio o su papel, su edad, si es hombre o mujer, "
                "su ropa y algo que lo distinga de lejos. Que sean variados, como en la vida; y con nombre, solo si la historia lo usa.", ""]
    fijos, sueltos, idea = ([p["nombre"] for p in ps if c(p)] for c in (lambda p: p["por"] != "idea" and p["fijo"], lambda p: p["por"] != "idea" and not p["fijo"],
                                                                      lambda p: p["por"] == "idea"))
    r = []
    if fijos:
        r += [f"**Personajes principales de este vídeo: {', '.join(fijos)}.** Los eligió quien lo encarga: salen en la historia, con su nombre, y en todos los vídeos son los "
              "mismos."]
    if sueltos:
        r += [f"**{'Personajes ya creados' if len(sueltos) > 1 else 'Un personaje ya creado'} para este vídeo: {', '.join(sueltos)}.** Sale{'n' if len(sueltos) > 1 else ''} "
              "en la historia; el nombre se puede cambiar si la idea pide otro."]
    if idea:
        r += [f"La idea nombra a {', '.join(idea)}, que en la fábrica {'son personajes principales' if len(idea) > 1 else 'es un personaje principal'}: si habla de "
              f"{'ellos' if len(idea) > 1 else 'ese personaje'} y no de otra cosa que se llame igual, sácalo tal como está aquí."]
    r += ["Puedes cambiarles la ropa, la expresión, la actuación y el estado (barro, mojado, polvo). **No** les cambies la cara, la piel, la complexión, la altura ni el corte "
          "o el color del pelo, salvo que la idea lo pida con todas las letras. Los demás personajes los inventas tú, como siempre."]
    for p in ps:
        frases = [s.strip().rstrip(".") + "." for s in (p.get("descripcion") or "sin descripción", p.get("nota") or "") if s.strip()]
        x = f"- **{p['nombre']}** ({p['sexo']}): {' '.join(frases)}"
        if estilo == "realista":               # aquí es él mismo, no uno que se le parece: basta con su id
            es = json.dumps({"principal" if p.get("fijo") else "creado": p["id"]}, ensure_ascii=False)
            x += f" En `escena/reparto.json`: `\"{slug(p['nombre'])}\": {es}`, y sale con su cara exacta."
            r.append(x + (f" Su vestuario, para `ropa`: {', '.join(p['vestuario'])}." if p.get("vestuario") else ""))
            continue
        como = p.get("en_detallado") if estilo == "detallado" else p.get("en_2d")
        if como:
            x += f" En el `reparto` de la escena: `{slug(p['nombre'])}: {json.dumps(como, ensure_ascii=False)}`"
            x += " (el modelo que más se le parece, con sus colores)." if estilo == "detallado" else "."
        if p.get("vestuario"):
            x += " Su vestuario, para cambiar `ropa.color` y `piernas`: " + ", ".join(f"{n} ({v['ropa']}, {v['piernas']})" for n, v in p["vestuario"].items()) + "."
        r.append(x)
    return [*r, ""]


# ------------------------------------------------------------------------------------------------ la orden

def _arg(a: list[str], n: str) -> str | None:
    if n not in a:
        return None
    i = a.index(n)
    v = a[i + 1] if i + 1 < len(a) else ""
    del a[i:i + 2]
    return v


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    en_json = "--json" in a
    a = [x for x in a if x != "--json"]
    principal, sueltas = "--principal" in a, {x for x in a if x == "--a-proposito"}
    a = [x for x in a if x not in ("--principal", "--a-proposito")]
    nombre, origen, estilo = _arg(a, "--nombre"), _arg(a, "--origen") or "indicaciones", _arg(a, "--estilo") or "2d"
    que = a[0] if a else "lista"
    di = lambda x, texto: print(json.dumps(x, ensure_ascii=False, indent=1) if en_json else texto)      # noqa: E731
    try:
        if que in ("-h", "--help"):
            print(__doc__)
        elif que == "lista":
            fs = lista()
            di(fs, "\n".join(f"{f['nombre']:14} {f['sexo']:7} {f['descripcion'] or '-'}\n{'':14} «personaje_id»: \"{f['nombre']}\", «tipo_personaje»: \"fijo\""
                             + (f" · ropa: {', '.join(f['vestuario'])}" if f["vestuario"] else "") for f in fs) or "no hay ningún personaje principal todavía")
        elif que == "ver" and len(a) == 2:
            print(json.dumps(_uno(a[1]), ensure_ascii=False, indent=1))
        elif que == "nuevos":
            ns = nuevos_publico()
            di(ns, "\n".join(f"{n['id']:24} «{n['nombre_sugerido']}» · {n['sexo']} · {n['origen']} · {n['descripcion'] or ', '.join(n['escenas']) or '-'}" for n in ns)
               or "nadie espera respuesta")
        elif que == "guarda" and len(a) == 2:
            f = publico(decide(a[1], True, nombre))
            di(f, f"{f['nombre']} ya es un personaje principal: «personaje_id»: \"{f['nombre']}\", «tipo_personaje»: \"fijo\"")
        elif que == "descarta" and len(a) == 2:
            decide(a[1], False)
            di({"ok": True}, "se queda solo en su escena")
        elif que == "crea" and len(a) == 2:
            r = de_indicaciones(a[1], nombre or "", principal, origen)
            q = r.get("ficha") or r["nuevo"]
            di(r, "\n".join([*(f"  aviso: {x}" for x in r["avisos"]), f"{q['nombre']} ya es un personaje principal" if "ficha" in r else
                             f"{q['id']} espera respuesta: `guarda {q['id']} --nombre \"{q['nombre_sugerido']}\"` o `descarta {q['id']}`"]))
        elif que == "renombra" and len(a) == 3:
            f = renombra(a[1], a[2])
            di(publico(f), f"ahora se llama {f['nombre']}")
        elif que == "edita" and len(a) == 3:
            r = edita(a[1], {"maestro": a[2]})
            di(r, "\n".join([*(f"  aviso: {x}" for x in r["avisos"]), f"{r['ficha']['nombre']}: maestro {r['ficha']['maestro']}"]))
        elif que == "corrige" and len(a) == 3:
            r = corrige(a[1], a[2])
            di(r, "\n".join([*(f"  aviso: {x}" for x in r["avisos"]), f"{r['nuevo']['id']}: corregido"]))
        elif que == "deshace" and len(a) == 2:
            f = deshace(a[1])
            di(_nuevo_publico(f) if f.get("nombre_sugerido") else publico(f), f"{f['nombre']} vuelve a {'como estaba' if f.get('nombre_sugerido') else 'su maestro ' + maestro(f)}")
        elif que == "voz" and len(a) == 3:
            r = propone_voces(a[1], a[2])
            v = r["voz"]
            di(r, "\n".join([f"lleva «{v['nombre']}»" + ("" if v.get("por") == "elegida" else ", propuesta por la fábrica: sin confirmar") if v else "todavía no tiene voz",
                             *([f"  aviso: {r['aviso']}"] if r["aviso"] else []), *(f"  {x['nombre']:16} {x['motivo']}" for x in r["propuestas"])]))
        elif que == "voz" and len(a) == 4:
            f, aviso = elige_voz(a[1], a[2], {"quita": ""}.get(a[3], a[3]), "--a-proposito" in sueltas)
            v = f["voces"].get(a[2])
            di(publico(f), (f"  aviso: {aviso}\n" if aviso else "") + (f"{f['nombre']} habla en {a[2]} con «{v['nombre']}»" if v else f"{f['nombre']} se queda sin voz en {a[2]}"))
        elif que == "elimina" and len(a) == 2:
            n = elimina(a[1])
            di({"ok": True}, f"{n} ya no está en la galería")
        elif que == "carta" and len(a) == 2:
            v = para_video(a[1].split(","))
            di(v, "\n".join(para_carta(v, estilo)))
        elif que == "restaura" and len(a) <= 2:
            r = restaura(a[1] if len(a) == 2 else None)
            di(r, f"de vuelta: {', '.join(r)}" if r else "no faltaba ninguno de los de serie")
        else:
            print(__doc__)
            return 2
    except (ValueError, KeyError) as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False) if en_json else str(e))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
