"""Los muñecos: los personajes de dibujo de la casa, para el estilo «3D». Cada uno tiene su diseño, su carácter y su voz, y se le reconoce en todos los
vídeos. Los hay de dos acabados: de **fieltro** y costuras, animales con todo cosido, a los que no se les cambia nada (Catalejo, gato; Ocurrencio, burro;
Yavoy, perro; Farándula, guacamaya; Edredona, ave grande); y los de **«Semillas»**, lisos y mates, a los que se les cambia la ropa, el calzado y el pelo
(Tulipa, niña; Bellotti, abuelo; Hojarasco, zorro; Guisandra, robot).

    python herramientas/munecos.py                                quién hay y cómo se pone cada uno en una escena
    python herramientas/munecos.py ver <quien>                    todo lo de uno, en JSON
    python herramientas/munecos.py trae <vídeo> <quien>[,…]       lo mete en la escena de ese vídeo, con su voz de siempre
    python herramientas/munecos.py viste <vídeo> <quien> "<conjunto o frase>" [--como lluvia]      otro modelo suyo, vestido o peinado así, en esa escena
    python herramientas/munecos.py ropa <quien>                   su vestuario · `ropa <quien> Lluvia "impermeable menta y botas rojas"` lo guarda
    python herramientas/munecos.py ropa <quien> Lluvia --quita    ·  `--pon`: sale siempre con él  ·  `ropa <quien> --pon`: vuelve a lo suyo
    python herramientas/munecos.py crea "un zorro curioso, naranja y blanco, con ojos ámbar" [--nombre "Lino"] [--estilo fieltro|semillas] [--semilla 3] [--principal | --video <vídeo>]
    python herramientas/munecos.py corrige <nuevo> "las orejas más largas; sin pañuelo"            y `deshace <quien>`
    python herramientas/munecos.py nuevos  ·  guarda <nuevo> [--nombre "Lino"]  ·  descarta <nuevo>
    python herramientas/munecos.py renombra <quien> "Otro"  ·  elimina <quien>  ·  restaura [<quien>]      los de la fábrica se pueden recuperar
    python herramientas/munecos.py parecido [<quien>]             a qué personaje conocido se parece más, y en qué (falla si se parece demasiado)
    python herramientas/munecos.py voz <quien> es-MX              la que tiene, y otras que le irían (no gasta)
    python herramientas/munecos.py voz <quien> es-MX <voz|auto|quita> [--velocidad 1.15] [--tono 2] [--espera 0.4] [--a-proposito]
    python herramientas/munecos.py pais <quien> es-AR             su voz es de allí en todos los vídeos en español (`es-MX --quita`: la del acento de cada vídeo)
    python herramientas/munecos.py oye <quien> es-MX              deja una muestra de cómo suena, con su tono y su ritmo: su frase, si está grabada; si no, la gratuita de Cartesia
    python herramientas/munecos.py modela [<quien>…]              rehace el volumen de los de la fábrica (si cambian su ficha o las piezas)
    python herramientas/munecos.py retrata <quien>[:<conjunto>]…  su foto para la galería (con el navegador de este ordenador)
    python herramientas/munecos.py carta <quien>[,…]              lo que lee de ellos el director de un vídeo

**De qué está hecho uno**: su ficha (JSON) dice qué piezas lleva y de qué color; las piezas son de `motor/munecos/piezas.py`, el volumen lo hace
`modela.py` y lo mueve `motor/src/muneco3d.js`. Una frase se convierte en ficha en `motor/munecos/frase.py` (y, si es una persona, un robot o un animal con
ropa, en `frase_semillas.py`). Ningún muñeco tiene código propio.

**Dónde vive**: los de la fábrica, en `motor/munecos/` (`fichas/`, `modelos/`, `fotos/`). Lo de esta instalación, en `<datos del panel>/munecos/`: los que
se crean aquí, los que esperan la pregunta «¿guardar como personaje principal?» (`nuevos/`) y lo que se le cambie a uno de la fábrica (solo la diferencia).

**La voz es parte del personaje**, como su diseño: `voces: {"es-MX": {nombre, id, velocidad, tono, espera, modelo}}`. Es la misma voz de Cartesia, con el
mismo tono (en semitonos), a la misma velocidad y con la misma pausa antes de contestar en todos sus vídeos; `voz.py` lo aplica. Al guardarse uno como
principal queda congelada: cambiarla pide decirlo (`--a-proposito`), y se puede deshacer. En un idioma en el que aún no habla se le busca una parecida la
primera vez, y es la suya desde entonces. No imita a ningún actor. **Cada uno puede ser de un país** (`acentos: ["es-AR", "en-GB"]`): su voz es la de allí en
todos los vídeos de ese idioma, sea cual sea el acento del narrador.

**Que sea nuestro**: nadie entra en la galería si se parece demasiado a un personaje conocido (`parecido.py`) o a otro de los nuestros.

Solo existen en «3D»: en 2D y en «3D realista» no salen, y se dice.
"""
from __future__ import annotations

import copy
import hashlib
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import idiomas  # noqa: E402
import parecido  # noqa: E402
import principales  # noqa: E402
import voces  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
PIEZAS = RAIZ / "motor" / "munecos"
SERIE, MODELOS, FOTOS = PIEZAS / "fichas", PIEZAS / "modelos", PIEZAS / "fotos"
ESTILO = "3d"
MAX_NUEVOS, MAX_ANTERIORES, INTENTOS = 30, 5, 8         # los que esperan respuesta; lo que se puede deshacer; cuántas veces se prueba otra variante
LO_SUYO = "-"                                           # en vez de un conjunto: la ropa con la que se le conoce
MAX_CONJUNTOS, MAX_ROPAS = 12, 24                       # los conjuntos de cada uno; cuántos modelos suyos vestidos se guardan, para no hacerlos cada vez
VELOCIDAD, TONO, ESPERA = (0.8, 1.3), (-5.0, 5.0), (0.0, 1.2)      # hasta dónde: más, la voz se nota manipulada
PARTES = ("cabeza", "hocico", "orejas", "copete", "cuerpo", "brazos", "piernas", "cola", "ojos", "colores")
_lee, _escribe, _ahora, slug = principales._lee, principales._escribe, principales._ahora, principales.slug


def _frase():
    """`motor/munecos/frase.py`: lee frases, no pide numpy."""
    if str(PIEZAS) not in sys.path:
        sys.path.append(str(PIEZAS))                    # al final: aquí mandan los módulos de la fábrica
    import frase
    return frase


def carpeta() -> Path:
    c = Path(os.environ.get("NOCTURNO_DATOS") or RAIZ / "panel" / "datos") / "munecos"
    c.mkdir(parents=True, exist_ok=True)
    return c


# ------------------------------------------------------------------------------------------------ la galería

def _decididos() -> dict:
    return {"quitados": list(_lee(carpeta() / "decididos.json", {}).get("quitados") or [])}


def _de_serie() -> dict[str, dict]:
    r = {f.stem: x for f in SERIE.glob("*.json") if isinstance(x := _lee(f, None), dict)}
    return dict(sorted(r.items(), key=lambda kv: (kv[1].get("orden", 99), kv[0])))


def todos() -> list[dict]:
    """Las fichas enteras: los de la fábrica, con lo que se les haya cambiado aquí, y después los de esta instalación."""
    quitados, r = _decididos()["quitados"], []
    for pid, f in _de_serie().items():
        if pid not in quitados:
            suyo = _lee(carpeta() / pid / "ficha.json", {})
            r.append({**f, **{k: v for k, v in suyo.items() if k != "voces"}, "voces": {**(f.get("voces") or {}), **(suyo.get("voces") or {})}, "id": pid, "de_serie": True})
    suyos = [x for p in carpeta().glob("*/ficha.json") if p.parent.name != "nuevos" and isinstance(x := _lee(p, None), dict) and x.get("cuerpo") and p.parent.name not in _de_serie()]
    return r + sorted(suyos, key=lambda x: (x.get("creado", ""), x["id"]))


def busca(nombre) -> dict | None:
    """El que se llama así: por su id, su nombre o uno que tuvo antes."""
    q = slug(nombre)
    return next((x for x in todos() if q and q in (x["id"], slug(x["nombre"]), *x.get("alias", []))), None)


def _uno(nombre) -> dict:
    f = busca(nombre)
    if not f:
        raise ValueError(f"no hay ningún muñeco «{nombre}»; hay: {', '.join(x['nombre'] for x in todos()) or 'ninguno'}")
    return f


def _nuevo(nombre) -> dict | None:
    x = _lee(carpeta() / "nuevos" / slug(nombre) / "ficha.json", None) if slug(nombre) else None
    return x if isinstance(x, dict) else None


def nuevos() -> list[dict]:
    """Los que esperan la pregunta «¿guardar como personaje principal?», el más reciente primero."""
    r = [x for p in (carpeta() / "nuevos").glob("*/ficha.json") if isinstance(x := _lee(p, None), dict)]
    return sorted(r, key=lambda x: x.get("creado", ""), reverse=True)


def _sitio(f: dict) -> Path:
    """La carpeta donde están su modelo y su foto."""
    if f.get("de_serie"):
        return MODELOS
    return carpeta() / ("nuevos" if f.get("espera") else ".") / f["id"]


def foto(quien: str, ropa: str = "") -> Path | None:
    """Su foto, o la de uno de sus conjuntos. Sin decir cuál, la de la ropa con la que sale; y mientras esa no esté hecha, la de siempre."""
    q, f = slug(quien), busca(quien)
    lleva = "" if ropa == LO_SUYO else ropa or (f or {}).get("puesto") or ""
    ropa = "" if ropa == LO_SUYO else ropa
    suya = _foto_vestido(f, lleva) if f and lleva else None
    if ropa or suya and suya.is_file():
        return suya if suya and suya.is_file() else None
    for r in (carpeta() / q / "foto.jpg", FOTOS / f"{q}.jpg", carpeta() / "nuevos" / q / "foto.jpg"):
        if q and r.is_file():
            return r
    return None


def liso(f: dict) -> bool:
    """¿Es de los de «Semillas»? Lisos y mates, gente, animales o robots, y a estos sí se les cambia la ropa y el pelo. Los demás son de fieltro."""
    return f.get("acabado") == "liso"


def _diseno(f: dict) -> dict:
    return {k: f.get(k) for k in (*PARTES, "marcas", "prendas", "talla", "semilla")} | {k: f[k] for k in ("acabado", "pelo", "ropa") if f.get(k)}


def _base(f: dict) -> dict:
    """Sus tres colores de siempre: el principal, el segundo y el claro. Los de una persona son su piel y su pelo."""
    c = f["colores"]
    piel = c.get("principal") or c.get("piel")
    return {"principal": piel, "segundo": c.get("segundo") or c.get("pelo") or piel, "claro": c.get("claro") or piel}


def _huella(f: dict) -> str:
    return hashlib.sha1(json.dumps(_diseno(f), sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


def publico(f: dict) -> dict:
    """Lo que enseñan el panel y el director."""
    c = {**f["colores"], **_base(f)}
    return {**{k: f.get(k) for k in ("id", "nombre", "sexo", "edad", "signo", "descripcion", "caracter", "humor", "nunca", "frases", "suena", "creado", "cambiado", "avisos")}, "tipo": "muneco", "solo": ESTILO,
            "especie": f.get("dicho") or f["especie"], "de_serie": bool(f.get("de_serie")), "foto": bool(foto(f["id"])), "voces": perfil(f), "parecido": f.get("parecido"),
            "se_puede_deshacer": bool(f.get("anteriores")), "nombre_sugerido": f["nombre"], "origen": f.get("origen") or "", "tocado": bool(f.get("de_serie")) and (carpeta() / f["id"] / "ficha.json").is_file(), "habla": f.get("habla") or {}, "acentos": f.get("acentos") or [], "liso": liso(f),
            "puesto": f.get("puesto") or "", "vestuario": [{"nombre": n, "clave": slug(n), "ropa": x, "foto": bool(foto(f["id"], n))} for n, x in (f.get("vestuario") or {}).items()] if not f.get("espera") else [],
            "colores": {"muneco": f["hocico"]["tipo"], "orejas": f["orejas"]["tipo"], "copete": f["copete"]["tipo"], "piel": c["principal"], "pelo": c["segundo"], "ropa": c.get("encima") or c.get("arriba") or c.get("acento") or c["segundo"], "claro": c["claro"], "iris": c["iris"],
                        **({"persona": True, "peinado": {"largo": "largo", "petalos": "largo", "rizos": "rizado", "coletas": "coleta", "patillas": "calvo"}.get((f.get("pelo") or {}).get("tipo"), ""), "gafas": bool((f.get("ropa") or {}).get("cara"))} if f["especie"] == "persona" else {})}}


def lista() -> list[dict]:
    return [publico(f) for f in todos()]


def paleta(f: dict) -> list[str]:
    """Sus colores, del que más se ve al que menos, y al final el de sus ojos. Medido en su modelo: así no falta el de los guantes ni sobra uno que no se ve."""
    c, ve = f["colores"], _mira(f)["vista"]["colores"]
    return list(dict.fromkeys([c[k] for k in sorted(ve, key=lambda k: -ve[k]) if k in c] + [c["iris"]]))


def _nombre_libre(nombre: str, menos: str | None = None) -> str:
    """Las reglas de los principales (una palabra corriente no es un nombre), y que no lo lleve nadie: ni un muñeco ni una persona."""
    n = principales._nombre_libre(nombre)
    if _frase().especie_de(n)[0] or slug(n) in _frase().COLORES:      # «Perro» o «Canela»: la idea que empiece por esa palabra lo llamaría sin querer
        raise ValueError(f"«{n}» es una palabra corriente: con ese nombre saldría en vídeos que no van de él. Ponle uno propio")
    ya = next((x for x in todos() if x["id"] != menos and slug(n) in (x["id"], slug(x["nombre"]), *x.get("alias", []))), None)
    if ya or slug(n) in _de_serie() and slug(n) != menos:        # también el de uno de la fábrica que se haya quitado: puede volver
        raise ValueError(f"ya hay un muñeco que se llama «{ya['nombre'] if ya else n}»")
    return n


def _guarda(f: dict, antes: dict | None = None) -> dict:
    """Lo escribe; con `antes`, lo que había queda para poder deshacer. De uno de la fábrica solo se guarda lo que aquí es distinto."""
    if antes is not None:
        f["anteriores"] = [*f.get("anteriores", []), {k: copy.deepcopy(v) for k, v in antes.items() if k != "anteriores"}][-MAX_ANTERIORES:]
    f["cambiado"] = _ahora()
    if f.get("de_serie"):
        de = _de_serie()[f["id"]]
        _escribe(carpeta() / f["id"] / "ficha.json", {k: v for k, v in f.items() if k not in ("id", "de_serie") and v != de.get(k)})
    else:
        _escribe(_sitio(f) / "ficha.json", f)
    return f


# ------------------------------------------------------------------------------------------------ que valga y que sea nuestro

def valida(f: dict) -> None:
    """Que la ficha pide piezas que existen y colores que lo son. ValueError con todo lo que está mal."""
    if str(PIEZAS) not in sys.path:
        sys.path.append(str(PIEZAS))
    from piezas import REGISTROS                        # aquí, y no arriba: pide numpy, y para mirar la galería no hace falta
    mal = [f"falta {k}" for k in PARTES if not isinstance(f.get(k), dict)]
    if not mal:
        for parte, campo in (("cabeza", "forma"), ("cuerpo", "forma"), ("hocico", "tipo"), ("orejas", "tipo"), ("copete", "tipo"), ("cola", "tipo"), ("brazos", "tipo"), ("piernas", "pie")):
            if f[parte].get(campo) not in REGISTROS[parte]:
                mal.append(f"{parte}: no hay «{f[parte].get(campo)}» (hay {', '.join(REGISTROS[parte])})")
        mal += [f"{parte}: no hay «{x.get('tipo')}» (hay {', '.join(REGISTROS[parte])})" for parte in ("marcas", "prendas") for x in f.get(parte) or [] if x.get("tipo") not in REGISTROS[parte]]
        c, ropa = f["colores"], f.get("ropa") or {}
        if (f.get("pelo") or ropa) and not liso(f):
            mal.append("el pelo y la ropa son de los de «Semillas» (`acabado: liso`)")
        if f.get("pelo") and f["pelo"].get("tipo") not in REGISTROS["pelo"]:
            mal.append(f"pelo: no hay «{f['pelo'].get('tipo')}» (hay {', '.join(REGISTROS['pelo'])})")
        for q, x in ropa.items():
            if q not in REGISTROS["ropa"]:
                mal.append(f"ropa: no hay «{q}» (hay {', '.join(REGISTROS['ropa'])})")
            elif (x or {}).get("tipo") not in REGISTROS["ropa"][q]:
                mal.append(f"{q}: no hay «{(x or {}).get('tipo')}» (hay {', '.join(REGISTROS['ropa'][q])})")
        mal += [f"colores: falta {k}" for k in (("piel", "iris", "hilo") if f.get("especie") == "persona" else ("principal", "segundo", "claro", "iris", "hilo")) if k not in c] + [f"colores: «{v}» no es un color (como #d62f5d)" for v in c.values() if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(v))]
        usa = [f[p].get(k) for p in ("cabeza", "hocico", "orejas", "copete", "cuerpo", "cola", "brazos") for k in ("color", "color2", "dentro", "punta", "volante") if (p, k) != ("copete", "punta")] + [x.get(k) for p in ("marcas", "prendas") for x in f.get(p) or [] for k in ("color", "nudo", "ribete", "boton")]
        usa += [x.get(k) for x in (*ropa.values(), f.get("pelo") or {}) if x for k in ("color", "color2", "boton", "franja", "goma", "rabito")] + [(f["cuerpo"].get("vaina") or {}).get(k) for k in ("color", "color2", "dentro")]
        usa += [x for p in ("copete", "cola", "brazos", "piernas") for x in f[p].get("colores") or []] + [x for p in ("marcas", "prendas") for q in f.get(p) or [] for x in q.get("colores") or []]
        mal += [f"pide el color «{x}» y no está en `colores`" for x in dict.fromkeys(usa) if x and x not in c]
        mal += [f"{n} tiene que estar entre {a:g} y {b:g}" for n, v, (a, b) in (("talla", f.get("talla", 1), (0.5, 1.6)), ("cabeza.tamano", f["cabeza"].get("tamano", 1), (0.85, 1.25))) if not isinstance(v, (int, float)) or not a <= v <= b]
    if f.get("sexo") not in ("mujer", "hombre", "ninguno"):
        mal.append("sexo: mujer, hombre o ninguno (de él sale su voz)")
    if mal:
        raise ValueError(f"la ficha de {f.get('nombre') or f.get('id') or 'ese muñeco'} no vale: " + "; ".join(mal))


# Con qué palabras de la tabla de conocidos se dice lo nuestro. Donde cabe más de una lectura (el segundo color es el de los guantes o el de la barriga; el
# pelo, las orejas o la crin), se apuntan todas y cuenta la que más se parezca: la duda va siempre en contra nuestra.
_ESPECIE = {"loro": ["ave_tropical", "pajaro"], "avegrande": ["ave_grande"], "gallina": ["gallina", "gallo"], "pajaro": ["pajaro", "ave_tropical"], "buho": ["buho", "pajaro"], "pato": ["pato", "ave_grande"], "criatura": ["criatura", "monstruo", "muneco"], "caballo": ["caballo", "burro"]}
_PELO = {"punta": ["orejas_punta"], "largas": ["orejas_largas", "orejas_punta"], "dispares": ["orejas_caidas", "orejas_dispares"], "caidas": ["orejas_caidas"], "viento": ["orejas_al_viento"], "redondas": ["orejas_redondas"], "ninguna": [],
         "tupe": ["rizo", "tupe"], "abanico": ["cresta", "plumas"], "penacho": ["penacho", "plumas"], "ninguno": []}
_EMBLEMA = {"catalejo": ["catalejo", "gafas", "monoculo"], "exclamacion": ["exclamacion"], "comillas": ["comillas"], "edredon": ["edredon", "remiendos", "tres_botones"], "antifaz": ["cara_de_dos_colores"], "mejillas": ["mejillas_claras"], "remiendo": ["remiendos"], "barriga": [],
            "bandolera": ["bandolera", "bolso", "mochila"], "pajarita": ["pajarita", "lazo"], "cuentas": ["collar"], "panuelo": ["panuelo_cuello"], "volantes": ["falda"], "tupe": ["pelo_lana"], "abanico": ["cresta"], "vestido": ["cola_de_vestido"], "largas": ["orejas_largas"], "gancho": ["pico_grande"], "ancho": ["pico_grande"]}
_PELO |= {"hojas": ["orejas_punta"], "humanas": [], "cascos": [], "brote": ["brote"], "antena": ["antena"],
          "petalos": ["melena"], "largo": ["melena"], "corto": ["pelo_corto"], "patillas": ["pelo_corto"], "rizos": ["rizado"], "coletas": ["coleta", "trenza"], "rodete": ["coleta"]}
_EMBLEMA |= {"brote": ["brote"], "antena": ["antena"], "bigote": ["bigote"], "barba": ["barba"], "cascara": ["cara_de_dos_colores"], "gafas": ["gafas"], "capa": ["capa"], "corona": ["corona"], "boina": ["gorro", "boina"], "gorro": ["gorro"], "gorra": ["gorro", "gorra"],
             "casco": ["casco", "gorro"], "sombrero": ["sombrero"], "cocinero": ["gorro", "gorro_cocinero"], "bufanda": ["bufanda", "panuelo_cuello"], "lazo": ["lazo"], "flor": ["flor"], "mochila": ["mochila", "bolso"], "corbata": ["corbata"], "coletas": ["dos_coletas"], "narizota": ["nariz_grande"]}
_PRENDA_LISA = {"camiseta": "camiseta", "jersey": "jersey", "vestido": "vestido", "peto": "peto", "chaqueta": "chaqueta", "abrigo": "chubasquero", "uniforme": "uniforme", "delantal": "delantal", "capa": "capa", "falda": "falda", "panuelo": "panuelo"}
_PRENDA = {"bandolera": "bandolera", "pajarita": "pajarita", "cuentas": "collar", "panuelo": "panuelo", "volantes": "falda"}
_CASA = {"costuras", "guantes", "botas", "acabado", "borde", "nariz_grande"}        # lo que comparten todos los nuestros: entre ellos no es parecerse


_miradas: dict[str, dict] = {}


def _mira(f: dict) -> dict:
    """Lo que se mide en su modelo ({vista, medidas}; motor/munecos/muneco.py): en el que ya está hecho, si es el de esta ficha, o en uno a medias (un par de
    segundos, y pide numpy)."""
    h = _huella({**f, "colores": sorted(f["colores"])})  # la forma: lo que se ve de cada color no cambia porque el color sea otro
    if h not in _miradas:
        d = _lee(_sitio(f) / f"{f.get('id')}.json", {})
        if d.get("huella") != _huella(f) or not d.get("vista"):
            if str(PIEZAS) not in sys.path:
                sys.path.append(str(PIEZAS))
            import piezas
            d = piezas.haz({**f, "id": f.get("id") or "nuevo"}).mira()
        _miradas[h] = {"vista": d["vista"], "medidas": d["medidas"]}
    return _miradas[h]


def _los_mas_vistos(vista: dict, colores: dict) -> tuple[list[str], list[str]]:
    """El color que más se ve de frente y el segundo. Los que casi empatan (de 4 a 5) valen como si lo fueran."""
    cuanto: dict[str, float] = {}
    for k, x in vista["colores"].items():
        if k in colores:
            cuanto[colores[k]] = cuanto.get(colores[k], 0) + x
    o = sorted(cuanto, key=lambda h: -cuanto[h])
    primeros = [h for h in o if cuanto[h] >= 0.8 * cuanto[o[0]]]
    resto = [h for h in o if h not in primeros[:1]]
    return primeros, [h for h in resto if cuanto[h] >= 0.8 * cuanto[resto[0]]] or primeros


def _de_semillas(f: dict) -> tuple[list[str], list[str], list[str]]:
    """Lo que tienen de más los lisos, con las palabras de la tabla: (emblema, prenda, pelo). El gorro es un emblema y ya cuenta ahí: contarlo además como
    pelo hacía que dos con gorra se parecieran el doble."""
    r, c = f.get("ropa") or {}, f["colores"]
    prenda = [("chaleco" if q == "encima" and x["tipo"] == "chaqueta" and not x.get("manga", 1) else "bata" if x["tipo"] == "chaqueta" and x.get("largo", 1) > 1.2 else _PRENDA_LISA.get("uniforme" if x.get("franja") else x["tipo"], "")) for q in ("encima", "arriba", "abajo", "cuello") if (x := r.get(q)) and not (q == "arriba" and (r.get("encima") or {}).get("tipo") == "abrigo")]
    pelo = _PELO.get("pelo_en_punta" if (t := (f.get("pelo") or {}).get("tipo")) == "hojas" else t or "", ["pelo_en_punta"] if t == "hojas" else [])
    if t and min(_frase()._rgb(c.get("pelo", "#000000"))) > 200:
        pelo = [*pelo, "pelo_blanco"]
    emblema = [e for x in (*(y["tipo"] for q, y in r.items() if q in ("encima", "gorro", "cuello", "espalda", "cara")), f["copete"]["tipo"], f["hocico"]["tipo"], t) for e in _EMBLEMA.get(x, [])] + [p for p in prenda if p in ("chaleco", "chubasquero")]
    if t and parecido.distancia(c.get("pelo", "#000000"), "#3a6fc0") < 28:
        emblema.append("pelo_azul")
    emblema += (["camiseta_rayas"] if (r.get("arriba") or {}).get("tipo") == "camiseta" and r["arriba"].get("color2") else []) + (["vaina", "tres_botones"] if (f["cuerpo"].get("vaina") or {}).get("semillas") else [])
    return emblema, [p for p in prenda if p], pelo


def rasgos(f: dict, m: dict | None = None) -> dict:
    """Los diez rasgos de `parecido.py`, sacados de la ficha y medidos en el modelo: {rasgo: [lecturas]}. Nadie los escribe a mano: así no se olvida lo que
    perjudica (el 31-12-2026, a ojo, pasaban los cinco; medidos, tres no, y hubo que cambiarles el dibujo)."""
    c, marcas, prendas = f["colores"], [m["tipo"] for m in f.get("marcas") or []], [p["tipo"] for p in f.get("prendas") or []]
    m, ala = m or _mira(f), f["brazos"]["tipo"] == "pluma"
    ancha, altas = m["vista"]["cabeza"], 1 / m["medidas"]["cabeza"][0]                                        # lo ancha que es por lo alta, y cuántas cabezas mide él
    forma = (["pera"] if f["cabeza"]["forma"] == "pera" else ["ancha"] if ancha >= 1.12 else ["redonda"] if ancha > 1 else ["redonda", "ovalada"] if ancha > 0.9 else ["ovalada"]) + (["hocico"] if f["hocico"]["tipo"] in ("punta", "largo", "trufa") else [])
    suyos = ("piel", "nariz", "pelo", "bigote", "ceja") if f["especie"] == "persona" else ()               # el color de una persona, en la tabla, es el de lo que lleva; el de su pelo ya cuenta en `pelo`
    primeros, segundos = _los_mas_vistos(m["vista"], {k: v for k, v in c.items() if k not in suyos})
    guantes = list(dict.fromkeys(f["brazos"].get("colores") or [])) if f["brazos"].get("guante") else []
    pies = list(dict.fromkeys(f["piernas"].get("colores") or [])) if f["piernas"].get("calcetin") and not ala else []
    pico = f["hocico"]["tipo"] if f["hocico"].get("tamano", 1) > 0.8 else ""                                # uno pequeño no es lo que lo identifica
    emblema = ["costuras"] + [e for x in (*marcas, *prendas, pico, f["copete"]["tipo"], f["cola"]["tipo"], f["orejas"]["tipo"]) for e in _EMBLEMA.get(x, [])]
    emblema += (["guantes"] if guantes and guantes[0] != "principal" else []) + (["calcetines_dispares"] if len(pies) > 1 else ["botas"] if pies and pies[0] != "principal" else []) + ([f"oreja_{f['orejas']['firma']}"] if f["orejas"].get("firma") else [])
    orejas = ["oreja_doblada"] if f["orejas"].get("firma", "doblada" if f["orejas"]["tipo"] == "hojas" else "") == "doblada" else _PELO[f["orejas"]["tipo"]]      # una en punta y otra doblada no es la silueta de dos en punta
    pelo = orejas + _PELO[f["copete"]["tipo"]] + (["melena" if f["especie"] == "leon" else "crin"] if f["copete"].get("crin") else [])
    prenda, especie, de = [_PRENDA[p] for p in prendas], _ESPECIE.get(f["especie"], [f["especie"]]), "fieltro"
    if liso(f):
        mas, lleva, suyo = _de_semillas(f)
        if suyo:                                         # con pelo, el brote es un emblema (ya está ahí), y no su pelo
            pelo = orejas
        emblema, prenda, pelo, de = [e for e in emblema if e != "costuras"] + mas, prenda + lleva, pelo + suyo, "3d_liso"
        if f["especie"] == "persona":
            especie = [("nina" if f["sexo"] == "mujer" else "nino") if f.get("edad") == "nino" else "mayor" if f.get("edad") == "mayor" else "adulto"]
    return {"nombre": f["nombre"], "de": "la fábrica", "especie": especie, "color": primeros, "color2": segundos, "emblema": list(dict.fromkeys(emblema)),
            "prenda": prenda or (["calcetines"] if len(pies) > 1 else ["ninguna"]), "pelo": pelo or ["nada"], "ojos": [f"iris {c['iris']}"], "borde": ["sin"], "acabado": [de], "cabeza": [[x, round(altas, 1)] for x in forma]}


def _contra(r: dict, q: dict) -> dict:
    """Lo nuestro contra uno: de cada rasgo, la lectura que más se le parezca."""
    p = {k: (v if k == "emblema" else next((x for x in v if parecido.igual(k, x, q.get(k))), v[0])) if isinstance(v, list) else v for k, v in r.items()}
    return max((parecido.compara({**p, "color": x, "color2": y}, q) for x in r["color"] for y in r["color2"]), key=lambda c: (not c["pasa"], len(c["en"])))


def _los_nuestros() -> list[tuple[str, dict]]:
    return [(g["id"], rasgos(g)) for g in todos()]


def originalidad(f: dict, tabla: list[dict] | None = None, m: dict | None = None, nuestros: list[tuple] | None = None) -> dict:
    """A quién se parece más. {pasa, con, de, en, cuantos, por_que}; `por_que`, lo que hay que decir si no pasa. Para mirar muchos seguidos: `m`, lo medido en
    su modelo, y `nuestros`, los de `_los_nuestros`. Uno de los nuestros con otra ropa (`es`) ya ha pasado con la suya: solo se le puede confundir con alguien
    que sea lo mismo que él. Un abuelo con barba y bata coincide en cinco rasgos con la Doctora Juguetes, y nadie los confunde."""
    r = rasgos(f, m)
    cs = [_contra(r, q) for q in tabla or parecido.conocidos()]
    c = max(({**c, "pasa": c["pasa"] or "especie" not in c["en"]} for c in cs) if f.get("es") else cs, key=lambda c: (not c["pasa"], len(c["en"])))
    for quien, s in nuestros or _los_nuestros():         # y contra los nuestros, con la misma regla y sin contar lo que comparten todos
        if quien in (f.get("id"), f.get("es")):          # `es`: uno de los nuestros con otra ropa (viste)
            continue
        x = _contra({**r, "emblema": [e for e in r["emblema"] if e not in _CASA]}, {**{k: v[0] if isinstance(v, list) and k != "emblema" else v for k, v in s.items()}, "emblema": [e for e in s["emblema"] if e not in _CASA]})
        en = [k for k in x["en"] if k not in _CASA]      # uno de fieltro y uno liso ya se distinguen en eso, que aquí no se cuenta: se les pasa uno más
        if len(en) > parecido.TOPE + (r["acabado"] != s["acabado"]) or {"especie", "color", "emblema"} <= set(en):
            c = {**x, "en": en, "de": "la fábrica", "pasa": False}
            break
    dice = f"se parece demasiado a {c['con']} ({c['de']}): {', '.join(parecido.DICE[k] for k in c['en'])}"
    return {"pasa": c["pasa"], "con": c["con"], "de": c["de"], "en": c["en"], "cuantos": len(c["en"]), "por_que": "" if c["pasa"] else dice}


# ------------------------------------------------------------------------------------------------ hacer uno

def modela(f: dict, donde: Path) -> None:
    """Su volumen: <donde>/<id>.json y .bin. Unos segundos (motor/munecos/modela.py)."""
    donde.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="muneco-") as t:
        _escribe(Path(t) / f"{f['id']}.json", {**f, "huella": _huella(f)})      # el modelo lleva la de su ficha: se sabe si se ha quedado viejo
        r = subprocess.run([sys.executable, str(PIEZAS / "modela.py"), str(Path(t) / f"{f['id']}.json"), t + "/sale"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
        hechos = [Path(t) / "sale" / f"{f['id']}.{e}" for e in ("json", "bin")]
        if r.returncode or not all(x.is_file() for x in hechos):
            raise ValueError(f"no se pudo hacer el volumen de {f['nombre']}: {(r.stderr or r.stdout).strip().splitlines()[-1:] or ['sin explicación']}")
        for x in hechos:
            shutil.copyfile(x, donde / x.name)


def _aparta(f: dict, o: dict, otra: dict) -> dict | None:
    """Qué más cambiarle a uno que se parece a alguien: lo justo, solo de lo que coincide con él, y nunca lo que pide la frase (frase.de_frase la pone encima).
    None: no queda nada. Cambiar al azar no bastaba: el 31-12-2026, 7 frases de 23 no pasaban ni con 16 intentos, y una era «un zorro curioso, naranja y blanco»."""
    r, en, ya = rasgos(f), o["en"], otra.get("probado", [])
    q = next((q for q in parecido.conocidos() if q["nombre"] == o["con"] and q["de"] == o["de"]), None) or next((s for _, s in _los_nuestros() if s["nombre"] == o["con"]), {})
    comun, su_iris = set(r["emblema"]) & set(q.get("emblema") or []), (x[0] if isinstance(x := q.get("ojos") or "", list) else x).split()[1:]
    puede = []
    if "ojos" in en and su_iris:
        puede += [("iris", {"iris": c}) for c in (_frase().COLORES[k] for k in ("turquesa", "ambar", "violeta", "celeste", "lima", "marron")) if min(parecido.distancia(c, x) for x in (su_iris[0], f["colores"]["principal"])) > parecido.MISMO_IRIS][:1]
    sin = lambda *ks: [(k, {"sin": [*otra.get("sin", []), k]}) for k in ks]      # noqa: E731
    puede += sin(*(k for k, dichos in (("antifaz", {"cara_de_dos_colores"}), ("guantes", {"guantes"}), ("botas", {"botas", "calcetines_dispares"}), ("pico", {"pico_grande"})) if comun & dichos))
    puede += sin("crin") if "pelo" in en and f["copete"].get("crin") else []
    if "cabeza" in en:
        puede += [(k, {"cabeza": k}) for k in ("huevo", "semilla", "guijarro", "pera") if k != f["cabeza"]["forma"]]
    if "pelo" in en:                                     # el flequillo o la cresta; y a un perro se le levantan las orejas
        puede += sin(*["copete"] * (f["copete"]["tipo"] != "ninguno"), *["caidas"] * (f["especie"] == "perro" and f["orejas"]["tipo"] in ("caidas", "dispares")))
    if "color2" in en and f["colores"]["claro"] in r["color2"]:
        puede += sin("barriga")
    k, mas = next(((k, x) for k, x in puede if k not in ya), ("", None))
    return {**otra, **mas, "probado": [*ya, k, f["cabeza"]["forma"]]} if mas else None


def _aparta_liso(hace, n: int, f: dict) -> dict | None:
    """Lo mismo, para los de «Semillas»: qué cambiarle (los ojos, lo ancha que es la cara, el peinado, la ropa) para que no se parezca a nadie, y cuanto menos,
    mejor. Las combinaciones se prueban con lo ya medido en su modelo, que es lo que tarda; la que así pase se mide de verdad antes de darla por buena."""
    gente, chica, m, C, F = f["especie"] == "persona", f["sexo"] == "mujer", _mira(f), f["cabeza"], _frase()
    ojos = [{}, *({"iris": F.COLORES[k]} for k in ("violeta", "marron", "turquesa", "ambar"))]
    cara = [{}, *({"ancha": x} for x in (1.10, 0.86)), *([] if gente or C["forma"] in ("corazon", "guisante") else [{"cabeza": x} for x in ("huevo", "semilla")])]
    pelo = [{}, *({"pelo": k} for k in (("corto", "rizos", "largo", "rodete") if chica else ("corto", "rizos", "hojas")))] if gente else [{}]
    pelo += [{"tinte": "#b7a3cf"}] if gente and f.get("edad") == "mayor" else []
    vira = [{}, *({"vira": {q: c}} for q in ("encima", "arriba", "gorro") if (f.get("ropa") or {}).get(q) for c in F.cercanos(f["colores"][q]))]      # lo último: el color que se pidió, corrido a uno vecino
    pelo += [{"robot": "panel"}, {"robot": "sin antena"}] if f["especie"] == "robot" else [{"sin": ["antifaz"]}] if any(x["tipo"] == "antifaz" for x in f["marcas"]) else []
    ropa = [{}, *({"ropa": x} for x in ("jersey violeta, pantalon ciruela", "chaleco petroleo, camiseta crema, pantalon granate", "peto oliva con camiseta salmon"))] if gente else [{}, {"claro": 0.45}, *({"pelaje": k} for k in F.pelajes(f["especie"], int(f.get("semilla") or 1)))]
    ya = _los_nuestros()
    for o in sorted(({**a, **b, **c, **d, **e} for a in ojos for b in cara for c in pelo for d in ropa for e in vira if not (d and e)), key=lambda o: len(o) + 3 * ("vira" in o))[1:]:
        g = hace(n, o)
        k = (g["cabeza"].get("ancho", 1) / g["cabeza"].get("alto", 1)) / (C.get("ancho", 1) / C.get("alto", 1))
        alto = g["cabeza"].get("alto", 1) / C.get("alto", 1)
        ve = m["vista"]["colores"]
        if originalidad(g, None, {"vista": {"cabeza": m["vista"]["cabeza"] * k, "colores": {x: ve.get(x, 0.08) for x in g["colores"] if x in ve or x in ("arriba", "abajo", "encima", "arriba2")}}, "medidas": {"cabeza": [m["medidas"]["cabeza"][0] * alto]}}, ya)["pasa"] and originalidad(g, None, _mira(g), ya)["pasa"]:
            return o
    return None


def _distinto(hace, avisos: list[str], fijo: bool) -> tuple[dict, dict]:
    """Un muñeco que no se parezca a nadie: `hace(n, otra)` da la versión n, con lo que haya que cambiarle, hasta que una pase. Con `fijo`, solo hay una."""
    por_que, otra, n = "", {}, 0
    for i in range(1 if fijo else INTENTOS):
        f = hace(n, otra)
        ya = bool(otra)
        valida(f)
        o = originalidad(f)
        if o["pasa"]:
            if i:
                avisos.append(f"la primera versión {por_que}. Se ha cambiado hasta que deja de parecerse")
            return f, o
        por_que, otra = por_que or o["por_que"], (None if ya else _aparta_liso(hace, n, f)) if liso(f) else _aparta(f, o, otra)
        if otra is None:
            otra, n = {}, n + 1                          # a esta ya no se le puede cambiar nada más: otra desde el principio
    raise ValueError(f"{por_que}. Cámbiale el color o lo que lleve puesto" + (f", o usa a {o['con']}, que ya está hecho" if o["de"] == "la fábrica" else ""))


def crea(texto: str, nombre: str = "", semilla: int | None = None, principal: bool = False, video: Path | None = None, estilo: str = "") -> dict:
    """Uno nuevo a partir de una frase: un animal, una persona o un robot. `estilo`: «fieltro», «semillas» o, sin él, el que le toque (frase.de_que). Devuelve {"ficha", "avisos"}: queda a la espera de que alguien diga si se guarda, o ya en la galería (`principal`).
    Con `video`, además se mete en su escena."""
    F, avisos = _frase(), []
    texto = " ".join(str(texto or "").split())[:600]
    if len(texto) < 4:
        raise ValueError("descríbelo: quién es (un animal, una persona, un robot), de qué colores, cómo son sus ojos y qué lleva")
    if estilo not in ("", "fieltro", "semillas"):
        raise ValueError(f"no hay ningún acabado «{estilo}»: fieltro o semillas")
    if nombre:
        nombre = _nombre_libre(nombre)
    base = int(hashlib.sha1(texto.encode()).hexdigest()[:6], 16) % 9973 if semilla is None else int(semilla)
    dichos: list[str] = []

    def hace(i: int, otra: dict) -> dict:
        f, av = F.de_frase(texto, base + i * 101, nombre, otra, estilo)
        dichos[:] = av
        return {**f, "id": "nuevo"}
    f, o = _distinto(hace, avisos, semilla is not None)
    avisos = dichos + avisos
    if not nombre:
        usados = {slug(x["nombre"]) for x in (*todos(), *nuevos())}
        import frase_semillas
        f["nombre"] = next((n for n in (f["nombre"], *(frase_semillas if liso(f) else F).NOMBRES[f["sexo"]]) if slug(n) not in usados), f"Muñeco {len(usados) + 1}")
    f |= {"id": f"{slug(f['nombre'])}_{_huella(f)[:6]}", "espera": True, "creado": _ahora(), "parecido": o, "origen": "escena" if video else "indicaciones", "avisos": avisos}
    modela(f, carpeta() / "nuevos" / f["id"])
    _escribe(carpeta() / "nuevos" / f["id"] / "ficha.json", f)
    for p in sorted((carpeta() / "nuevos").glob("*/ficha.json"), key=lambda p: p.stat().st_mtime)[:-MAX_NUEVOS]:
        shutil.rmtree(p.parent)
    if principal:
        f = decide(f["id"], True, nombre or None)
    if video:
        trae(video, [f["id"]])
    return {"ficha": f, "avisos": avisos}


def corrige(quien: str, texto: str) -> dict:
    """Cambia con palabras a uno nuevo que aún no se ha guardado. Los de la galería están congelados: su diseño no se toca."""
    f = _nuevo(quien)
    if not f:
        raise ValueError(f"{busca(quien)['nombre']} ya es un personaje principal: su diseño está congelado" if busca(quien) else f"no hay ningún muñeco nuevo «{quien}» esperando respuesta")
    g, avisos = _frase().corrige(f, texto)
    if _huella(g) == _huella(f):
        raise ValueError("; ".join(avisos) or "eso no le cambia nada")
    valida(g)
    o = originalidad(g)
    if not o["pasa"]:
        raise ValueError(f"así {o['por_que']}")
    modela(g, _sitio(g))
    (_sitio(g) / "foto.jpg").unlink(missing_ok=True)
    return {"ficha": _guarda({**g, "parecido": o}, antes=f), "avisos": avisos}


def decide(nuevo: str, principal: bool, nombre: str | None = None) -> dict | None:
    """La respuesta a «¿guardar como personaje principal?». Sí: su diseño y su voz quedan congelados en la galería. No: se queda donde ya salió."""
    f = _nuevo(nuevo)
    if not f:
        raise ValueError(f"no hay ningún muñeco nuevo «{nuevo}» esperando respuesta")
    de = _sitio(f)
    if not principal:
        shutil.rmtree(de)
        return None
    n = _nombre_libre(nombre or f["nombre"])
    g = {k: v for k, v in f.items() if k not in ("espera", "anteriores", "avisos")} | {"id": slug(n), "nombre": n, "alias": [f["id"]], "creado": _ahora()}
    for v in f.get("videos") or []:                      # la voz que ya tuvo donde salió, para que siga siendo la suya
        ficha = _lee(Path(v) / "voz" / "voz.json", {})
        x = (ficha.get("reparto") or {}).get(voces.clave(f["nombre"]))
        if x and x.get("id") and ficha.get("idioma") and ficha["idioma"] not in g["voces"]:
            g["voces"][ficha["idioma"]] = {"nombre": x["voz"], "id": x["id"], "genero": x.get("genero", ""), "ficha": x.get("ficha", ""), "por": "escena", **{k: x[k] for k in voces.PERFIL if x.get(k)}}
    a = carpeta() / g["id"]
    shutil.rmtree(a, ignore_errors=True)
    a.mkdir(parents=True)
    d = _lee(de / f"{f['id']}.json", {})
    (a / f"{g['id']}.json").write_text(json.dumps({**d, "id": g["id"], "nombre": n}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    shutil.copyfile(de / f"{f['id']}.bin", a / f"{g['id']}.bin")
    if (de / "foto.jpg").is_file():
        shutil.copyfile(de / "foto.jpg", a / "foto.jpg")
    _guarda(g)
    shutil.rmtree(de)
    return g


def renombra(quien: str, nombre: str) -> dict:
    """Otro nombre. Las escenas de antes siguen valiendo: el viejo se queda como alias, y su id no cambia."""
    f = _uno(quien)
    n = _nombre_libre(nombre, f["id"])
    alias = [a for a in dict.fromkeys([*f.get("alias", []), slug(f["nombre"])]) if a not in (f["id"], slug(n))]
    return _guarda({**f, "nombre": n, "alias": alias}, antes=f)


def edita(quien: str, cambios: dict) -> dict:
    """Sus textos: cómo es, su carácter, su humor. Su diseño y su voz, no."""
    f = _uno(quien)
    c = {k: " ".join(str(cambios[k] or "").split())[:400] for k in ("descripcion", "caracter", "humor", "nunca") if k in cambios}
    if not c:
        raise ValueError("no hay nada que cambiar")
    return _guarda({**f, **c}, antes=f)


def deshace(quien: str) -> dict:
    """Como estaba antes del último cambio."""
    f = _nuevo(quien) or _uno(quien)
    if not f.get("anteriores"):
        raise ValueError(f"{f['nombre']} no tiene ningún cambio que deshacer")
    *resto, antes = f["anteriores"]
    g = {**antes, "anteriores": resto}
    if f.get("de_serie"):
        g |= {"id": f["id"], "de_serie": True}
    elif _huella(g) != _huella(f):
        modela(g, _sitio(g))
        (_sitio(g) / "foto.jpg").unlink(missing_ok=True)
    return _guarda(g)


def elimina(quien: str) -> str:
    """Fuera de la galería. Los vídeos ya hechos lo llevan dentro. Uno de la fábrica se puede recuperar (`restaura`)."""
    f = _uno(quien)
    if f.get("de_serie"):
        _escribe(carpeta() / "decididos.json", {"quitados": [*_decididos()["quitados"], f["id"]]})
    shutil.rmtree(carpeta() / f["id"], ignore_errors=True)
    return f["nombre"]


def quitados() -> list[dict]:
    q = _decididos()["quitados"]
    return [{"id": k, "nombre": f["nombre"]} for k, f in _de_serie().items() if k in q]


def restaura(quien: str | None = None) -> list[str]:
    """Devuelve a los de la fábrica que se quitaron; y a uno que siga, lo deja como vino (también su voz)."""
    serie, q = _de_serie(), _decididos()["quitados"]
    ids = [slug(quien) if slug(quien) in serie else (busca(quien) or {}).get("id")] if quien else q
    if any(i not in serie for i in ids):
        raise ValueError(f"«{quien}» no es de los de la fábrica: {', '.join(serie)}")
    for i in ids:
        shutil.rmtree(carpeta() / i, ignore_errors=True)
    _escribe(carpeta() / "decididos.json", {"quitados": [x for x in q if x not in ids]})
    return [serie[i]["nombre"] for i in ids]


# ------------------------------------------------------------------------------------------------ su ropa y su pelo (solo los de «Semillas»)

def _con(f: dict, que: str) -> tuple[dict, list[str]]:
    """Él vestido de otra manera: `que` es un conjunto de su vestuario («Lluvia») o una frase («de bombero», «el pelo azul y un jersey verde»). Lo que lo hace
    ser quien es no cambia, y sigue siendo él (`es`). Devuelve (la ficha, lo que haya que avisar)."""
    if not liso(f):
        raise ValueError(f"{f['nombre']} es de fieltro: es un muñeco cosido, con lo que lleva puesto, y no se le cambia nada. De ropa y de pelo se cambian los de «Semillas»: "
                         + ", ".join(x["nombre"] for x in todos() if liso(x)))
    _frase()
    import frase_semillas
    g, avisos = frase_semillas.viste(f, next((v for n, v in (f.get("vestuario") or {}).items() if slug(n) == slug(que)), str(que)))
    return {**g, "es": f["id"]}, avisos


_piezas: list[str] = []


def _de_que_piezas() -> str:
    """La versión de las piezas con que se hace un modelo: si cambian, los guardados ya no valen y se hacen otra vez."""
    if not _piezas:
        _piezas.append(hashlib.sha1(b"".join((PIEZAS / f"{n}.py").read_bytes() for n in ("volumen", "muneco", "piezas", "semillas"))).hexdigest()[:6])
    return _piezas[0]


def _armario(f: dict, g: dict) -> Path:
    """La carpeta donde se guarda el modelo de él vestido así."""
    return (_sitio(f) if f.get("espera") else carpeta() / f["id"]) / "ropa" / f"{_huella(g)}-{_de_que_piezas()}"


def _foto_vestido(f: dict, conjunto: str) -> Path | None:
    """Dónde está, o iría, la foto de uno de sus conjuntos: los que trae de la fábrica ya la tienen hecha."""
    n = next((n for n in f.get("vestuario") or {} if slug(n) == slug(conjunto)), None)
    if not n or not liso(f):
        return None
    if f.get("de_serie") and _de_serie()[f["id"]].get("vestuario", {}).get(n) == f["vestuario"][n] and _huella(f) == _huella(_de_serie()[f["id"]]) and (de := FOTOS / f"{f['id']}-{slug(n)}.jpg").is_file():
        return de
    try:
        return _armario(f, _con(f, n)[0]) / "foto.jpg"
    except ValueError:                                   # un conjunto que ya no se entiende
        return None


def _esta(d: Path, f: dict) -> bool:
    return all((d / f"{f['id']}.{x}").is_file() for x in ("json", "bin"))


def _se_pone(f: dict, que: str) -> tuple[dict, list[str], str]:
    """Como `_con`, comprobando que así no se parece a un personaje conocido: un impermeable amarillo en una niña de pelo azul es Coraline. Si se parece, se corre
    a un color vecino lo menos que haga falta, y se dice. Devuelve (la ficha, avisos, la frase que da justo eso)."""
    frase = next((v for n, v in (f.get("vestuario") or {}).items() if slug(n) == slug(que)), str(que))
    g, avisos = _con(f, frase)
    if _esta(_armario(f, g), f):
        return g, avisos, frase                          # ya se hizo una vez, y pasó
    valida(g)
    m, ya, F = _mira(g), _los_nuestros(), _frase()
    o = originalidad(g, None, m, ya)
    if o["pasa"]:
        return g, avisos, frase
    import frase_semillas
    # un traje de un solo color se corre entero, o deja de serlo: un astronauta acababa con el jersey rosa y el pantalón lila
    dos = [q for q in ("arriba", "abajo") if q in g["ropa"] and g["ropa"][q]["tipo"] in frase_semillas._DICHA]
    vivos = [F.COLORES[k] for k in ("naranja", "celeste", "ambar")]
    traje = [tuple((q, c) for q in dos) for c in (*vivos, *F.cercanos(g["colores"]["arriba"], 7))] if len(dos) == 2 and g["colores"]["arriba"] == g["colores"]["abajo"] else []
    traje += [t + (("gorro", c),) for t in traje[:3] for c in vivos if c != t[0][1] and "gorro" in g["ropa"] and g["ropa"]["gorro"]["tipo"] in frase_semillas._DICHA]
    uno = [((q, c),) for q in ("encima", "arriba", "gorro", "abajo") if q in g["ropa"] and g["ropa"][q]["tipo"] in frase_semillas._DICHA for c in F.cercanos(g["colores"][q], 7)]
    for cambio in (*traje, *uno, *(a + b for a in uno for b in uno if a[0][0] < b[0][0])):
        if originalidad({**g, "colores": {**g["colores"], **dict(cambio)}}, None, m, ya)["pasa"]:
            dicho = [frase_semillas.virado(g, q, c) for q, c in cambio]
            otra = ", ".join([frase, *(d for d, _ in dicho)])
            h, _ = _con(f, otra)
            if originalidad(h, None, m, ya)["pasa"]:
                return h, avisos + [d for _, d in dicho], otra
    raise ValueError(f"vestido así {o['por_que']}. Prueba con otra ropa o con otros colores")


def _hecho(f: dict, g: dict) -> Path:
    """Su modelo vestido así (`_se_pone` ya lo ha mirado): se hace la primera vez, unos segundos, y se guarda."""
    d = _armario(f, g)
    if not _esta(d, f):
        modela(g, d)
        for x in sorted((x for x in d.parent.iterdir() if x != d), key=lambda p: p.stat().st_mtime)[:-MAX_ROPAS]:
            shutil.rmtree(x, ignore_errors=True)
    return d


def como_sale(f: dict) -> tuple[dict, Path]:
    """Él tal como sale en un vídeo si no se dice otra cosa, y la carpeta de su modelo: con el conjunto que lleve siempre (`puesto`) o con lo suyo."""
    if not f.get("puesto") or f["puesto"] not in (f.get("vestuario") or {}):
        return f, _sitio(f)
    g = _se_pone(f, f["puesto"])[0]
    return g, _hecho(f, g)


def vestuario(quien: str, cambios: dict | None = None, puesto: str | None = None) -> tuple[dict, list[str]]:
    """Los conjuntos de uno de la galería: `cambios`, {nombre: frase, o None para quitarlo}; `puesto`, con cuál sale siempre («», con lo suyo). Se deshace.
    Devuelve (la ficha, avisos)."""
    f, avisos = _uno(quien), []
    suyo = dict(f.get("vestuario") or {})
    for n, x in (cambios or {}).items():
        n = " ".join(str(n).split())
        ya = next((k for k in suyo if slug(k) == slug(n)), n)
        if not x:
            if ya not in suyo:
                raise ValueError(f"{f['nombre']} no tiene ningún conjunto «{n}»: {', '.join(suyo) or 'su vestuario está vacío'}")
            del suyo[ya]
            continue
        if not slug(n) or len(n) > 30:
            raise ValueError("ponle un nombre corto al conjunto: «Lluvia», «Fiesta»")
        _, av, frase = _se_pone({**f, "vestuario": {}}, " ".join(str(x).split())[:300])
        avisos += av
        suyo[ya] = frase
    if len(suyo) > MAX_CONJUNTOS:
        raise ValueError(f"caben {MAX_CONJUNTOS} conjuntos: quita alguno antes")
    lleva = f.get("puesto") or ""
    if puesto is not None:
        lleva = next((k for k in suyo if puesto and slug(k) == slug(puesto)), "")
        if puesto and not lleva:
            raise ValueError(f"{f['nombre']} no tiene ningún conjunto «{puesto}»: {', '.join(suyo) or 'su vestuario está vacío'}")
    g = {**f, "vestuario": suyo, "puesto": lleva if lleva in suyo else ""}
    if cambios is None and puesto is None or (g["vestuario"], g["puesto"]) == (f.get("vestuario") or {}, f.get("puesto") or ""):
        return f, avisos
    como_sale(g)
    return _guarda(g, antes=f), avisos


# ------------------------------------------------------------------------------------------------ su voz

def _modelo_voz() -> str:
    import voz
    return voz.MODELO


def perfil(f: dict) -> dict[str, dict]:
    """Sus voces, cada una con todo lo que la hace suya: velocidad, tono, espera y el modelo de Cartesia. Lo que no diga la de un idioma, lo dice su `habla`."""
    h = f.get("habla") or {}
    return {i: {**v, "velocidad": v.get("velocidad", h.get("velocidad", 1.0)), "tono": v.get("tono", h.get("tono", 0.0)), "espera": v.get("espera", h.get("espera", 0.0)), "modelo": v.get("modelo") or _modelo_voz()}
            for i, v in (f.get("voces") or {}).items() if isinstance(v, dict) and v.get("id")}


def acento_de(f: dict, idioma: str) -> str:
    """Con qué acento habla en ese idioma. Quien es de otro país (`acentos: ["es-AR", "en-GB"]`) no cambia de voz porque el guion esté en español de México:
    suena siempre a su tierra. Los demás, con el del vídeo."""
    return next((a for a in f.get("acentos") or [] if a in idiomas.IDIOMAS and a.split("-")[0] == idioma.split("-")[0]), idioma)


def voz_de(f: dict, idioma: str) -> dict | None:
    """La suya en un vídeo en ese idioma, si ya la tiene."""
    return perfil(f).get(acento_de(f, idioma))


def como_habla(f: dict) -> dict:
    """Lo que se mira de él para buscarle una voz (voces.candidatas)."""
    return {"sexo": f["sexo"], "edad": f.get("edad") or "adulto", "papel": "", "caracter": f"{f.get('caracter') or ''} {f.get('descripcion') or ''}"}


def _las_de_otros(f: dict, idioma: str) -> dict[str, str]:
    """{id de la voz: de quién es}: las que ya llevan los demás, muñecos o personas. Dos personajes fijos no suenan igual."""
    return {v["id"]: x["nombre"] for x in (*todos(), *principales.todos()) if x["id"] != f.get("id") for k, v in (x.get("voces") or {}).items() if k.split("-")[0] == idioma.split("-")[0] and v.get("id")}


def propone_voces(quien: str, idioma: str, cuantas: int = 4) -> dict:
    """La que tiene en ese idioma y otras que le irían. Vale también para uno nuevo. No gasta."""
    f = _nuevo(quien) or _uno(quien)
    idioma = acento_de(f, principales._idioma(idioma))
    suya, q = perfil(f).get(idioma), como_habla(f)
    ps = voces.propuestas(idioma, q, cuantas, set(_las_de_otros(f, idioma)) | ({suya["id"]} if suya else set()))
    return {"voz": suya, "propuestas": [{k: x[k] for k in ("nombre", "id", "genero", "edad", "ficha", "motivo")} for x in ps], "aviso": "" if ps or suya else voces.automatica(idioma, q)[1]}


def _ajustes(d: dict) -> dict:
    """Velocidad, tono y espera, comprobados. Los que no vengan, no están."""
    r = {}
    for k, (a, b), que in (("velocidad", VELOCIDAD, ""), ("tono", TONO, " semitonos"), ("espera", ESPERA, " s")):
        if d.get(k) is None:
            continue
        v = d[k]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not a <= v <= b:
            raise ValueError(f"{k}: de {a:g} a {b:g}{que}")
        r[k] = round(float(v), 2)
    return r


def elige_voz(quien: str, idioma: str, voz: str = "", a_proposito: bool = False, **ajustes) -> tuple[dict, str]:
    """Su voz en un idioma: un nombre o un id, «auto» (la que mejor le va), «quita» (la olvida; uno de la fábrica vuelve a la suya) o nada, si solo cambian los
    `ajustes` (velocidad, tono, espera). Devuelve (la ficha, lo que haya que avisar). Si ya tiene una, está congelada: pide `a_proposito`."""
    f = _uno(quien)
    i = acento_de(f, principales._idioma(idioma))
    mas, ya = _ajustes(ajustes), (f.get("voces") or {}).get(i)
    if ya and not a_proposito:
        raise ValueError(f"la voz de {f['nombre']} en {i} está fija, como su diseño: con «{ya['nombre']}» suena en todos sus vídeos. Para cambiarla hay que decirlo a propósito")
    aviso, otras = "", _las_de_otros(f, i)
    if voz == "quita":
        suya = {k: v for k, v in (f.get("voces") or {}).items() if k != i} | ({i: _de_serie()[f["id"]]["voces"][i]} if f.get("de_serie") and i in (_de_serie()[f["id"]].get("voces") or {}) else {})
        return _guarda({**f, "voces": suya}, antes=f), ""
    if not voz:
        if not ya or not mas:
            raise ValueError(f"{f['nombre']} todavía no tiene voz en {i}" if not ya else "di qué cambia: velocidad, tono o espera")
        nueva = {**ya, **mas}
    else:
        if voz == "auto":
            x, aviso = voces.automatica(i, como_habla(f), set(otras) | ({ya["id"]} if ya else set()))
            if not x:
                raise ValueError(f"{f['nombre']} se queda sin voz en {i}: {aviso}")
        else:
            x = voces.busca(i, voz)
            if x["existe"] is not True:
                raise ValueError(f"no hay ninguna voz «{voz}» para {i}" if x["existe"] is False else f"no se puede leer el catálogo de voces de Cartesia ({idiomas.ULTIMO_ERROR or 'está vacío'})")
            if not x["habla"]:
                raise ValueError(f"«{x['nombre']}» no es una voz de {idiomas.IDIOMAS[i]['idioma'].lower()}")
            if x["id"] in otras:
                raise ValueError(f"{otras[x['id']]} ya habla con «{x['nombre']}»: dos personajes no suenan igual")
        nueva = {**voces.para_guardar(x, "automatica" if voz == "auto" else "elegida"), "modelo": _modelo_voz(), **{k: v for k, v in (f.get("habla") or {}).items() if k in voces.PERFIL}, **mas}
    return _guarda({**f, "voces": {**(f.get("voces") or {}), i: nueva}}, antes=f), aviso


def pais(quien: str, idioma: str, acento: str = "") -> tuple[dict, str]:
    """De dónde es su voz en ese idioma: `es-AR`, y suena a Argentina en todos los vídeos en español; «», la del acento de cada vídeo. La que ya tuviera en
    ese acento vuelve a ser la suya, y si no tenía se le busca una. Devuelve (la ficha, lo que haya que avisar)."""
    f, i, aviso = _uno(quien), principales._idioma(idioma), ""
    base = i.split("-")[0]
    if acento and (acento not in idiomas.IDIOMAS or acento.split("-")[0] != base):
        raise ValueError(f"«{acento}» no es un acento del {idiomas.IDIOMAS[i]['idioma'].lower()}: {', '.join(k for k in idiomas.IDIOMAS if k.split('-')[0] == base)}")
    suyos = list(f.get("acentos") or [])
    donde = next((n for n, a in enumerate(suyos) if a.split("-")[0] == base), len(suyos))
    suyos[donde:donde + 1] = [acento] if acento else []
    g = {**f, "acentos": suyos}
    if suyos == (f.get("acentos") or []):
        return f, ""
    if not voz_de(g, i):
        x, aviso = voces.automatica(acento or i, como_habla(f), set(_las_de_otros(f, i)))
        if not x:
            raise ValueError(f"{f['nombre']} se quedaría sin voz: {aviso}")
        g["voces"] = {**(f.get("voces") or {}), acento or i: {**voces.para_guardar(x, "automatica"), "modelo": _modelo_voz(), **{k: v for k, v in (f.get("habla") or {}).items() if k in voces.PERFIL}}}
    return _guarda(g, antes=f), aviso


def asegura_voz(quien: str, idioma: str) -> tuple[dict | None, str]:
    """La suya en ese idioma, para un vídeo. Si aún no la tiene se le busca una la primera vez, y es la suya desde entonces. (None, por qué) si no se puede."""
    f = _uno(quien)
    i = acento_de(f, principales._idioma(idioma))
    suya = perfil(f).get(i)
    if suya and voces.existe(suya["id"]) is not False:
        return suya, ""
    aviso = f"la voz «{suya['nombre']}» de {f['nombre']} ya no está en Cartesia" if suya else ""
    x, por_que = voces.automatica(i, como_habla(f), set(_las_de_otros(f, i)), (suya or {}).get("ficha") or "")
    if not x:
        return None, aviso or por_que
    nueva = {**voces.para_guardar(x, "automatica"), "modelo": _modelo_voz(), **{k: v for k, v in (suya or f.get("habla") or {}).items() if k in ("velocidad", "tono", "espera")}}
    f = _guarda({**f, "voces": {**(f.get("voces") or {}), i: nueva}}, antes=f)
    return perfil(f)[i], (f"{aviso}: ahora lleva «{x['nombre']}», la más parecida" if aviso else por_que)


def _grabada(f: dict, v: dict) -> Path | None:
    """La primera de sus frases, ya grabada con esa voz (motor/munecos/voces/, sin su tono ni su velocidad). La llevan los de la fábrica, con la suya: la muestra
    de Cartesia lee avisos de atención al cliente, y con ella todos parecían apagados (el dueño, 31-12-2026)."""
    # si empieza por su ruido (el «¡Miau!» de Catalejo), lo grabado va sin él: lo pone `muestra`, con el sonido de verdad
    g = PIEZAS / "voces" / f"{f['id']}-{v['id'][:8]}.mp3"
    return g if f.get("de_serie") and g.is_file() else None


def muestra(quien: str, idioma: str, voz: str = "", ruidos: bool = True, **ajustes) -> Path:
    """Cómo suena, con su tono y su velocidad: su propia frase, si está grabada con esa voz; si no, la muestra gratuita que da Cartesia, que no dice las suyas.
    No gasta caracteres. Con `voz`, `velocidad` o `tono`, cómo sonaría así, sin cambiarle nada. Sin `ruidos`, solo la voz: para medirla (docs/fichas/hacer/datos.py)."""
    f, mas = _nuevo(quien) or _uno(quien), _ajustes(ajustes)
    i = acento_de(f, principales._idioma(idioma))
    v = perfil(f).get(i)
    if voz:
        x = voces.busca(i, voz)
        if not voces.ID.fullmatch(x["id"]):
            raise ValueError(f"no hay ninguna voz «{voz}» para {i}")
        v = {"velocidad": 1.0, "tono": 0.0, **(v or f.get("habla") or {}), "id": x["id"]}
    if not v:
        raise ValueError(f"{f['nombre']} todavía no tiene voz en ese idioma")
    v = {**v, **mas}
    suya = _grabada(f, v)
    de = suya or voces.muestra(v["id"])
    if not de:
        raise ValueError("Cartesia no tiene muestra de esta voz")
    ruidos = list(itertools.takewhile(bool, (r for _, r in voces.por_ruidos(_de_serie()[f["id"]]["frases"][0], f.get("ruidos"))))) if suya and ruidos else []
    suena = [voces.RUIDOS / r["suena"] for r in ruidos]
    sello = hashlib.sha1(b"".join(x.read_bytes() for x in (suya, *suena)) + str([r.get("db", 0) for r in ruidos]).encode()).hexdigest()[:6] if suya else ""
    sale = idiomas.CACHE / "muestras" / f"{f'{suya.stem}-{sello}' if suya else v['id']}-v{v['velocidad']:g}-t{v['tono']:g}.wav"
    if not sale.is_file():
        sale.parent.mkdir(parents=True, exist_ok=True)
        tmp = sale.with_suffix(f".{os.getpid()}.tmp.wav")
        pasa = f"[0:a]aresample=44100,{voces.filtro(v['velocidad'], v['tono'])},aformat=channel_layouts=mono[voz]"
        for n, r in enumerate(ruidos, 1):                # el ruido, tal como se grabó: ni su tono ni su velocidad
            pasa += f";[{n}:a]aresample=44100,aformat=channel_layouts=mono,volume={r.get('db', 0)}dB,apad=pad_dur=0.07[r{n}]"
        if ruidos:
            pasa += ";" + "".join(f"[r{n}]" for n in range(1, len(ruidos) + 1)) + f"[voz]concat=n={len(ruidos) + 1}:v=0:a=1[todo]"
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(de), *(y for x in suena for y in ("-i", str(x))), "-filter_complex", pasa, "-map", "[todo]" if ruidos else "[voz]", "-ac", "1", str(tmp)],
                           capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if r.returncode:
            tmp.unlink(missing_ok=True)
            raise ValueError(f"ffmpeg no pudo con la muestra: {r.stderr[-160:]}")
        os.replace(tmp, sale)
    return sale


# ------------------------------------------------------------------------------------------------ para un vídeo

def _copia(f: dict, por: str) -> dict:
    """Lo que se lleva un vídeo de uno, con la misma forma que un principal (principales._copia): quien lee el encargo no tiene que saber de qué está hecho."""
    return {"id": f["id"], "nombre": f["nombre"], "sexo": f["sexo"], "descripcion": f.get("descripcion") or "", "nota": f.get("caracter") or "", "ropa": f.get("puesto") or None, "edad": f.get("edad") or "adulto", "voces": perfil(f), "fijo": not f.get("espera"),
            "por": por, "vestuario": dict(f.get("vestuario") or {}), "liso": liso(f), "muneco": f["id"], "especie": f.get("dicho") or f["especie"], "habla": f.get("habla") or {}, "acentos": f.get("acentos") or [], **({"ruidos": f["ruidos"]} if f.get("ruidos") else {}), **{k: f.get(k) or ([] if k == "frases" else "") for k in ("humor", "nunca", "frases")}}


def nombrados(texto: str) -> list[dict]:
    """Los que salen por su nombre en un texto, con su mayúscula: «Catalejo» puede ser él; «un catalejo», no."""
    return [f for f in todos() if re.search(rf"(?<!\w){re.escape(f['nombre'])}(?!\w)", str(texto or ""))]


def fuera_de_estilo(ids: list[str] | None, estilo: str) -> str:
    """Lo que hay que decir si entre los elegidos hay muñecos y el vídeo es de otro estilo («» si todo va bien)."""
    quien = [] if estilo == ESTILO else [f["nombre"] for x in dict.fromkeys(ids or []) if (f := busca(x) or _nuevo(x))]
    varios = len(quien) > 1
    return f"{' y '.join(quien)} {'son muñecos' if varios else 'es un muñeco'} de la casa y solo {'existen' if varios else 'existe'} en el estilo 3D: elige ese estilo, o a otros personajes" if quien else ""


def elenco(ids: list[str] | None, idea: str = "", idioma: str = "", estilo: str = "2d") -> list[dict]:
    """La copia de los personajes que se lleva un vídeo en su encargo, muñecos y personas: los elegidos en el Estudio y los que nombra la idea. Los muñecos
    solo en «3D»; en los demás estilos, exactamente lo de siempre (`principales.para_video`). Con `idioma`, cada uno va con su voz en él."""
    ids = [str(x).strip() for x in ids or [] if str(x).strip()]
    mios = [x for x in ids if busca(x) or _nuevo(x)]
    if estilo != ESTILO:
        if (no := fuera_de_estilo(mios, estilo)):
            raise ValueError(no)
        return principales.para_video(ids, idea, idioma)
    r = []
    for x in dict.fromkeys(mios):
        f = busca(x)
        if f and idioma:
            asegura_voz(f["id"], idioma)
            f = _uno(f["id"])
        r.append(_copia(f or _nuevo(x), "elegido"))
    ya = {x["id"] for x in r}
    for f in nombrados(idea):
        if f["id"] not in ya:
            if idioma:
                asegura_voz(f["id"], idioma)
            r.append(_copia(_uno(f["id"]), "idea"))
    return r + principales.para_video([x for x in ids if x not in mios], idea, idioma)


def pon_voces(encargo: dict) -> bool:
    """Las voces que le falten a un encargo ya creado, de muñecos y de personas. True si cambió algo."""
    idioma, cambio = encargo.get("idioma"), False
    for p in encargo.get("principales") or []:
        if p.get("muneco") and p.get("fijo") and idioma in idiomas.IDIOMAS and not voz_de(p, idioma) and busca(p["muneco"]):
            voz, _ = asegura_voz(p["muneco"], idioma)
            if voz:
                p["voces"], cambio = {**(p.get("voces") or {}), acento_de(p, idioma): voz}, True
    return principales.pon_voces(encargo) or cambio


def _escena(video: Path) -> tuple[dict, Path]:
    """El encargo de un vídeo y la carpeta de su escena donde van los muñecos. ValueError si no es un vídeo, o no es de «3D»."""
    if not (video / "escena").is_dir():
        raise ValueError(f"{video} no es un vídeo con su escena")
    e = _lee(video / "encargo.json", {})
    if e and e.get("estilo") != ESTILO:
        raise ValueError(f"este vídeo es de otro estilo ({e.get('estilo') or '2d'}): los muñecos solo existen en 3D")
    a = video / "escena" / "motor" / "munecos"
    a.mkdir(parents=True, exist_ok=True)
    return e, a


def _pon_modelo(f: dict, de: Path, a: Path, nid: str) -> None:
    """Su modelo, en la escena, con ese id."""
    shutil.copyfile(de / f"{f['id']}.bin", a / f"{nid}.bin")
    if nid == f["id"]:
        shutil.copyfile(de / f"{nid}.json", a / f"{nid}.json")
    else:
        (a / f"{nid}.json").write_text(json.dumps({**_lee(de / f"{f['id']}.json", {}), "id": nid}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def viste(video: Path, quien: str, que: str, como: str = "") -> dict:
    """Uno, con otra ropa u otro pelo, en la escena de un vídeo: `que`, uno de sus conjuntos o una frase. Queda como otro modelo (`tulipa_lluvia`), así que
    puede salir de las dos maneras en el mismo vídeo; la voz y los labios son los suyos. Devuelve {id, quien, nombre, avisos}."""
    video, f = Path(video), busca(quien) or _nuevo(quien) or _uno(quien)
    e, a = _escena(video)
    g, avisos, _ = _se_pone(f, que)
    corto = "_".join([p for p in slug(como or str(que).split(",")[0]).split("_") if como or p not in ("de", "para", "con", "la", "el", "lo", "los", "las", "un", "una", "vestida", "vestido", "y", "en", "a", "su")][:3])[:24].strip("_")
    if not corto:
        raise ValueError("di cómo se llama ese modelo, con --como: «lluvia»")
    nid = f"{f['id']}_{corto}"
    _pon_modelo(f, _hecho(f, g), a, nid)
    if f["id"] not in {p.get("muneco") for p in e.get("principales") or []} | set(_lee(video / "munecos.json", {})) or not (a / f"{f['id']}.json").is_file():
        trae(video, [f["id"]])                           # que su voz también esté
    return {"id": nid, "quien": f["id"], "nombre": f["nombre"], "avisos": avisos}


def trae(video: Path, quienes: list[str], apunta: bool = True) -> list[dict]:
    """Mete en la escena de un vídeo los modelos de esos muñecos (los lee `motor/src/muneco3d.js`). Con `apunta` deja además su copia en `munecos.json` del
    vídeo: de ahí saca `voces.py` su voz de siempre. Los que ya van en el encargo no la necesitan."""
    video, fs = Path(video), [busca(q) or _nuevo(q) or _uno(q) for q in quienes]
    e, a = _escena(video)
    hay = _lee(video / "munecos.json", {})
    for f in fs:
        _pon_modelo(f, como_sale(f)[1], a, f["id"])
        if f.get("espera"):                              # que se sepa dónde ha salido: si luego se guarda, se queda con la voz de aquí
            _guarda({**f, "videos": list(dict.fromkeys([*f.get("videos", []), str(video.resolve())]))})
        elif apunta and e.get("idioma"):
            asegura_voz(f["id"], e["idioma"])
            f = _uno(f["id"])
        hay[f["id"]] = _copia(f, "director")
    if apunta:
        _escribe(video / "munecos.json", hay)
    return fs


def _y(q: list[str]) -> str:
    return " y ".join([", ".join(q[:-1]), q[-1]] if len(q) > 1 else q)


def _pinta_a(p: dict) -> str:
    """Uno, contado al director."""
    x = f"- **{p['nombre']}** ({p['especie']}, {'ella' if p['sexo'] == 'mujer' else 'él'}): {p.get('nota') or p.get('descripcion') or 'sin descripción'}"
    x = x.rstrip(".") + "."
    if p.get("humor"):
        x += f" **Su humor:** {p['humor'].rstrip('.')}."
    if p.get("nunca"):
        x += f" Nunca: {p['nunca'].rstrip('.')}."
    if p.get("frases"):
        x += " Así suena (coge el tono, no las repitas): " + " ".join(f"«{y}»" for y in p["frases"][:3])
    for r in p.get("ruidos") or []:
        dice, dura, varios = r["dice"][0], max((b for _, _, b in r.get("boca") or []), default=1.0), not isinstance(r["suena"], str)
        x += (f" **Su «¡{dice.capitalize()}!» suena de verdad, no lo dice su voz**, escrito así y solo entre sus exclamaciones («¡{dice.capitalize()}{f', {dice}' if varios else ''}! ¡Cuidado!»), y solo cuando la escena lo pida: dura {f'{dura:.1f}'.replace('.', ',')} s"
              + (" cada uno, y caben dos o tres seguidos." if varios else ", así que uno y no varios seguidos."))
    if (de := [idiomas.IDIOMAS[a] for a in p.get("acentos") or [] if a in idiomas.IDIOMAS]):
        x += f" **Su voz es de {de[0]['acento']}** en cualquier vídeo en {de[0]['idioma'].lower()}" + (f" (en {de[1]['idioma'].lower()}, de {de[1]['acento']})" if len(de) > 1 else "") + ": puede decir alguna palabra de allí si se entiende en todas partes; nunca el tópico ni la burla del acento."
    if p.get("vestuario"):
        x += f" Tiene ropa de: {', '.join(p['vestuario'])}." + (f" Aquí sale con la de {p['ropa']}." if p.get("ropa") else "")
    return x + f" En el `reparto` de la escena: `{slug(p['nombre'])}: {{ muneco: '{p['muneco']}' }}`."


def para_carta(personajes: list[dict] | None, estilo: str = "2d") -> list[str]:
    """Lo que lee el director de los personajes de su encargo. De los muñecos lo cuenta esto; de las personas, `principales.para_carta`, como siempre. En «3D»,
    además, qué muñecos hay hechos por si la historia los pide."""
    if personajes is None:
        return []
    ms = [p for p in personajes if isinstance(p, dict) and p.get("muneco")]
    gente = [p for p in personajes if p not in ms]
    r = []
    if ms:
        fijos, idea = [p["nombre"] for p in ms if p["por"] != "idea"], [p["nombre"] for p in ms if p["por"] == "idea"]
        if fijos:
            r += [f"**Personajes de este vídeo: {', '.join(fijos)}.** Los eligió quien lo encarga: salen en la historia, con su nombre."]
        if idea:
            r += [f"La idea nombra a {', '.join(idea)}, que en la fábrica {'son muñecos con' if len(idea) > 1 else 'es un muñeco con'} su diseño y su voz: si habla de {'ellos' if len(idea) > 1 else 'ese personaje'} y no de otra cosa "
                  "que se llame igual, sácalo tal como está aquí."]
        lisos, tela = [p for p in ms if p.get("liso")], [p for p in ms if not p.get("liso")]
        r += ["Son muñecos de la casa (`motor/API.md` § 5c) y ya están en tu escena. **Ni la cara, ni el cuerpo, ni la voz se les cambian** (la voz ya la tienen: no se la elijas ni la pidas en `personajes.json`; ahí solo va su papel)"
              + (f". {_y([p['nombre'] for p in tela])} {'son' if len(tela) > 1 else 'es'} de fieltro: tampoco los colores ni lo que {'llevan' if len(tela) > 1 else 'lleva'}." if tela else ".") + " Lo que cambia es lo que les pasa, lo que hacen y lo que dicen." + (" **Cada uno hace gracia a su manera**: no les cruces el humor, que es lo que los hace un grupo." if len(ms) > 1 else "")]
        r += ["**Escribe lo que dicen como en los dibujos animados**: frases cortas, exclamaciones, preguntas, sustos, algo repetido («¡yo lo atrapo, yo lo atrapo!»). En español la voz saca la alegría de lo que está escrito: la misma, con un texto plano, suena a centralita. Y deja a uno tranquilo, que hace gracia porque los demás no lo están.",
              # el dueño, 31-12-2026: «esos sonidos no los deben hacer todas las veces, sino si la escena lo indica»
              "**Hablan; no se pasan la escena haciendo su ruido** (¡guau!, ¡miau!, ¡bip!): va solo cuando la escena lo pide (un susto, una alarma, una persecución, se le escapa al reírse, disimula). "
              "No es su saludo ni su muletilla: casi todo lo que dicen va sin él, y en muchos vídeos no sale ninguno."]
        if lisos:
            r += [f"**A {_y([p['nombre'] for p in lisos])} sí se {'les' if len(lisos) > 1 else 'le'} cambia la ropa, el calzado y el pelo** (corte y color) cuando la historia lo pide: llueve, hay una fiesta, es otro día, hace un oficio. "
                  "`python herramientas/munecos.py viste <este vídeo> " + lisos[0]["muneco"] + " \"para la lluvia\" --como lluvia`, con uno de sus conjuntos o con cualquier frase, y te dice cómo ponerlo en el `reparto`. "
                  "En una misma escena, siempre la misma ropa; y si no hace falta cambiarla, no la cambies: es como se le reconoce."]
        r += [_pinta_a(p) for p in ms] + [""]
    if gente or not ms:
        r += principales.para_carta(gente, estilo)
    if estilo == ESTILO:
        otros = [f for f in todos() if f["id"] not in {p["muneco"] for p in ms}]
        if otros:
            r += [("Si hace falta alguien más" if ms or gente else "**Si la historia pide un personaje, ya los hay hechos**") + ", con su carácter y su voz: " + "; ".join(f"{f['nombre']} ({f.get('dicho') or f['especie']}: {(f.get('caracter') or '').split(':')[0].split('.')[0].lower()})" for f in otros[:12])
                  + ". Se traen con `python herramientas/munecos.py trae <este vídeo> <su nombre>`. Y otro cualquiera (un animal, una persona, un robot) se hace con una frase, en unos segundos: `python herramientas/munecos.py crea \"una panadera pelirroja con delantal verde\" --video <este vídeo>`. "
                  "Su voz se la busca sola la fábrica.", ""]
    return r


# ------------------------------------------------------------------------------------------------ su foto

def _encargo_foto(fs: list[tuple[str, dict, Path]]) -> str:
    """Lo que se le pide al estudio (motor/munecos/estudio/pinta.mjs): uno por foto, a tres cuartos y de medio cuerpo, como las de los principales, y con los
    ojos abiertos: su color es parte del diseño."""
    fotos = []
    for nombre, f, de in fs:
        d = _lee(de / f"{f['id']}.json", {})
        tope = d["medidas"]["tope"] / d["medidas"]["alto"]   # con las orejas o la cresta, por cada unidad de su altura: todos llenan la foto igual
        viento = f["orejas"]["tipo"] == "viento"             # las orejas se le van a un lado: se le deja sitio
        mira, dist, lado, cara = 0.63 * tope, (2.42 if viento else 2.3) * max(1.0, 0.86 * tope), 0.07 if viento else 0.02, (f.get("actua") or {}).get("expresion", "contento")
        fotos.append({"nombre": f"{nombre}.jpg", "ancho": 720, "alto": 864, "fondo": "#ead9bd", "camara": {"pos": [lado - 0.02, round(mira + 0.10, 3), round(dist, 3)], "mira": [lado, round(mira, 3), 0], "fov": 25},
                      "quien": [{"id": nombre, "clave": nombre, "def": {"altura": 1}, "yaw": 18, "t": 1.0, "expresion": "contento" if cara in ("risa", "orgulloso", "dormido", "llorando", "dolor") else cara, "pose": (f.get("actua") or {}).get("pose", "abajo")}]})
    return "export const fotos = " + json.dumps(fotos, ensure_ascii=False) + ";\n"


_navegador: list[str] = []


def no_puede_retratar() -> str:
    """Por qué esta máquina no les puede hacer la foto («» si puede). Qué navegador hay lo dice el estudio, que es quien lo abre."""
    falta = next((x for x in ("node", "ffmpeg") if not shutil.which(x)), "")
    if falta:
        return f"Aquí falta {falta}"
    if not _navegador:                                   # lo encontrado se recuerda; si no hay, se vuelve a mirar: se puede instalar
        r = subprocess.run([shutil.which("node"), str(PIEZAS / "estudio" / "pinta.mjs"), "--navegador"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, stdin=subprocess.DEVNULL)
        _navegador.extend([r.stdout.strip()] if r.returncode == 0 and r.stdout.strip() else [])
    return "" if _navegador else "Aquí no hay ningún navegador (Chrome, Chromium o Edge)"


def retrata(quienes: list[str], a: Path | None = None) -> list[Path]:
    """Su foto para la galería, con el mismo motor de los vídeos: de cada uno, tal como sale, o de uno de sus conjuntos («tulipa:Lluvia»). Pide node y un
    navegador (Chrome, Chromium o Edge); ValueError si no se puede."""
    fs = []                                              # (cómo se llama su foto, quién es, qué conjunto, su ficha vestido así, dónde está su modelo)
    for q in quienes:
        quien, _, conjunto = str(q).partition(":")
        f = _nuevo(quien) or _uno(quien)
        conjunto = conjunto or f.get("puesto") or ""
        g = _se_pone(f, conjunto)[0] if conjunto else f
        fs.append((f["id"] + (f"-{slug(conjunto)}" if conjunto else ""), f, conjunto, g, _hecho(f, g) if conjunto else _sitio(f)))
    if (no := no_puede_retratar()):
        raise ValueError(f"no se puede hacer la foto. {no}")
    node = shutil.which("node")
    with tempfile.TemporaryDirectory(prefix="muneco-foto-") as t:
        T = Path(t)
        (T / "modelos").mkdir()
        for n, f, _, _, de in fs:
            _pon_modelo(f, de, T / "modelos", n)
        (T / "encargo.mjs").write_text(_encargo_foto([(n, g, de) for n, _, _, g, de in fs]), encoding="utf-8")
        r = subprocess.run([node, str(PIEZAS / "estudio" / "pinta.mjs"), str(T / "encargo.mjs"), str(T / "modelos"), str(T / "fotos")], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240, stdin=subprocess.DEVNULL)
        sale = []
        for n, f, conjunto, _, _ in fs:
            de = T / "fotos" / f"{n}.jpg"
            if not de.is_file():
                raise ValueError("no se pudo hacer la foto: " + ([x for x in (r.stdout + r.stderr).splitlines() if "FALLA" in x or "EXCEP" in x] or ["el navegador no terminó"])[-1][:200])
            y = f if a else _nuevo(f["id"]) or busca(f["id"]) or {}      # mientras se hacía la foto lo han podido guardar, corregir o quitar
            if not a and (not y or _huella(y) != _huella(f)):
                continue
            en = a / f"{n}.jpg" if a else _foto_vestido(y, conjunto) if conjunto else FOTOS / f"{n}.jpg" if f.get("de_serie") else _sitio(f) / "foto.jpg"
            if not en:                                   # ese conjunto ya no está
                continue
            en.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(de), "-vf", "scale=360:432:flags=lanczos", "-q:v", "3", str(en)], check=True, stdin=subprocess.DEVNULL)
            sale.append(en)
    return sale


def sin_foto() -> list[str]:
    """A quién le falta la foto («lino»), o la de uno de sus conjuntos («tulipa:Lluvia»)."""
    ns, ts = nuevos(), todos()
    return [f["id"] for f in ns if not foto(f["id"])] + [f["id"] for f in ts if not f.get("puesto") and not foto(f["id"])] + [f"{f['id']}:{n}" for f in ts for n in f.get("vestuario") or {} if liso(f) and not foto(f["id"], n)]


# ------------------------------------------------------------------------------------------------ la orden

def _dicho(f: dict) -> str:
    v = ", ".join(f"{i}: {x['nombre']} (×{x['velocidad']:g}, {x['tono']:+g} st)" for i, x in perfil(f).items())
    return f"{f['nombre']:12} {f.get('dicho') or f['especie']}, {'ella' if f['sexo'] == 'mujer' else 'él'} · {f.get('caracter') or f.get('descripcion') or '-'}\n{'':12} reparto: {f['id']}: {{ muneco: '{f['id']}' }}" + (f"\n{'':12} voz: {v}" if v else "")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    marcas = {x for x in a if x in ("--json", "--principal", "--a-proposito", "--quita", "--pon")}
    a = [x for x in a if x not in marcas]
    op = {n: principales._arg(a, f"--{n}") for n in ("nombre", "video", "semilla", "velocidad", "tono", "espera", "a", "estilo", "como")}
    que = a[0] if a else "lista"
    di = lambda x, texto: print(json.dumps(x, ensure_ascii=False, indent=1) if "--json" in marcas else texto)      # noqa: E731
    avisa = lambda l: "".join(f"  aviso: {x}\n" for x in l if x)      # noqa: E731
    try:
        num = {k: float(op[k]) for k in ("velocidad", "tono", "espera") if op[k] is not None}
        if que in ("-h", "--help"):
            print(__doc__)
        elif que == "lista":
            fs = todos()
            di([publico(f) for f in fs], "\n".join(map(_dicho, fs)) or "no hay ningún muñeco")
        elif que == "ver" and len(a) == 2:
            print(json.dumps(_nuevo(a[1]) or _uno(a[1]), ensure_ascii=False, indent=1))
        elif que == "nuevos":
            ns = nuevos()
            di([publico(f) for f in ns], "\n".join(f"{f['id']:24} «{f['nombre']}» · {f.get('dicho')} · {f['descripcion']}" for f in ns) or "nadie espera respuesta")
        elif que == "crea" and len(a) == 2:
            r = crea(a[1], op["nombre"] or "", int(op["semilla"]) if op["semilla"] else None, "--principal" in marcas, Path(op["video"]) if op["video"] else None, op["estilo"] or "")
            f, o = r["ficha"], r["ficha"]["parecido"]
            di({**publico(f), "avisos": r["avisos"]}, avisa(r["avisos"]) + _dicho(f) + f"\n{'':12} el conocido más cercano: {o['con']}, {o['cuantos']} rasgos de 10"
               + ("" if not f.get("espera") else f"\n{'':12} espera respuesta: `guarda {f['id']}` o `descarta {f['id']}`"))
        elif que == "corrige" and len(a) == 3:
            r = corrige(a[1], a[2])
            di(publico(r["ficha"]), avisa(r["avisos"]) + "corregido")
        elif que == "guarda" and len(a) == 2:
            f = decide(a[1], True, op["nombre"])
            di(publico(f), f"{f['nombre']} ya es un personaje principal\n{_dicho(f)}")
        elif que == "descarta" and len(a) == 2:
            decide(a[1], False)
            di({"ok": True}, "no se guarda: se queda donde ya salió")
        elif que == "renombra" and len(a) == 3:
            f = renombra(a[1], a[2])
            di(publico(f), f"ahora se llama {f['nombre']}")
        elif que == "deshace" and len(a) == 2:
            f = deshace(a[1])
            di(publico(f), f"{f['nombre']} vuelve a como estaba")
        elif que == "elimina" and len(a) == 2:
            di({"ok": True}, f"{elimina(a[1])} ya no está en la galería")
        elif que == "restaura" and len(a) <= 2:
            r = restaura(a[1] if len(a) == 2 else None)
            di(r, f"de vuelta: {', '.join(r)}" if r else "no faltaba ninguno")
        elif que == "trae" and len(a) == 3:
            fs = trae(Path(a[1]), [x for x in a[2].split(",") if x.strip()])
            di([publico(f) for f in fs], "\n".join(f"{f['nombre']}: en el `reparto`, {f['id']}: {{ muneco: '{f['id']}' }}" for f in fs))
        elif que == "viste" and len(a) == 4:
            r = viste(Path(a[1]), a[2], a[3], op["como"] or "")
            di(r, avisa(r["avisos"]) + f"{r['nombre']}, así vestido: en el `reparto`, {r['quien']}: {{ muneco: '{r['id']}' }}\n"
               f"  y si en el mismo vídeo sale también con su ropa de siempre, {r['id']}: {{ muneco: '{r['id']}', quien: '{r['quien']}' }}")
        elif que == "ropa" and len(a) in (2, 3, 4):
            f, avisos = vestuario(a[1], {a[2]: None} if "--quita" in marcas else {a[2]: a[3]} if len(a) == 4 else None, (a[2] if len(a) > 2 else "") if "--pon" in marcas else None)
            if not liso(f):
                raise ValueError(f"{f['nombre']} es de fieltro: no se le cambia la ropa")
            di(publico(f), avisa(avisos) + "\n".join(f"{'→' if n == f.get('puesto') else ' '} {n:14} {x}" for n, x in (f.get("vestuario") or {}).items()) + ("" if f.get("puesto") else f"\n→ {'lo suyo':14} con lo que se le conoce"))
        elif que == "parecido" and len(a) <= 2:
            fs = [_nuevo(a[1]) or _uno(a[1])] if len(a) == 2 else todos()
            os_ = {f["nombre"]: originalidad(f) for f in fs}
            di(os_, "\n".join(f"{'✓' if o['pasa'] else '✗'} {n:12} el más cercano, {o['con']} ({o['de']}): {o['cuantos']} de 10 — {', '.join(parecido.DICE[k] for k in o['en'])}" for n, o in os_.items()))
            return 0 if all(o["pasa"] for o in os_.values()) else 1
        elif que == "voz" and len(a) == 3 and not num:
            r = propone_voces(a[1], a[2])
            v = r["voz"]
            di(r, "\n".join([f"su voz, fija: «{v['nombre']}», a ×{v['velocidad']:g}, {v['tono']:+g} semitonos y {v['espera']:g} s antes de contestar" if v else "todavía no tiene voz en ese idioma: se le busca la primera vez que hable",
                             *([f"  aviso: {r['aviso']}"] if r["aviso"] else []), *(f"  {x['nombre']:16} {x['motivo']}" for x in r["propuestas"])]))
        elif que == "voz" and len(a) in (3, 4):
            f, aviso = elige_voz(a[1], a[2], a[3] if len(a) == 4 else "", "--a-proposito" in marcas, **num)
            di(publico(f), avisa([aviso]) + _dicho(f))
        elif que == "pais" and len(a) == 3:
            f, aviso = pais(a[1], a[2], "" if "--quita" in marcas else a[2])
            di(publico(f), avisa([aviso]) + _dicho(f))
        elif que == "oye" and len(a) == 3:
            di({"fichero": str(muestra(a[1], a[2]))}, str(muestra(a[1], a[2])))
        elif que == "modela":
            for f in [x for x in _de_serie().values() if len(a) == 1 or x["id"] in a[1:]]:
                valida(f)
                t = time.time()
                modela(f, MODELOS)
                print(f"{f['nombre']}: hecho en {time.time() - t:.0f} s", flush=True)
        elif que == "retrata" and len(a) > 1:
            print("\n".join(map(str, retrata(a[1:], Path(op["a"]) if op["a"] else None))))
        elif que == "carta" and len(a) == 2:
            print("\n".join(para_carta([_copia(_uno(x), "elegido") for x in a[1].split(",") if x], ESTILO)))
        else:
            print(__doc__)
            return 2
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False) if "--json" in marcas else str(e), file=sys.stderr if "--json" not in marcas else sys.stdout)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
