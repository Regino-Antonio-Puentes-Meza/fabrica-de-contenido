"""Con qué voz habla cada personaje: una mujer, con voz de mujer; un hombre, con voz de hombre; y de esas, la que mejor le va por su
acento, su edad, su papel y su carácter. Vale para todo el que habla y no es el narrador, en todos los estilos de imagen.

    python herramientas/voces.py propone es-MX --sexo mujer [--edad mayor] [--papel "la abuela"] [--caracter "gruñona"] [--cuantas 5]
                                                       las que mejor le irían a alguien así, y por qué
    python herramientas/voces.py muestra es-MX ximena  baja la muestra de esa voz que da Cartesia y dice dónde queda
    (el reparto de un vídeo, sin grabar:  python herramientas/voz.py <carpeta del vídeo> --solo-reparto)

Nada de esto gasta caracteres: el catálogo (`idiomas.catalogo`) y las muestras son gratis. Quien graba es `voz.py`.

**Quién es cada uno** se declara en un solo sitio, `personajes.json` en la carpeta del vídeo. Lo escribe el director con el guion
(puerta 2), con la etiqueta de cada personaje que habla:

    {"lucia":  {"sexo": "mujer",  "edad": "joven", "papel": "la hija que no se fía", "caracter": "curiosa y mandona"},
     "abuelo": {"sexo": "hombre", "edad": "mayor", "papel": "el que lo vio todo",    "caracter": "gruñón"}}

    sexo      mujer, hombre, o ninguno (un robot, un objeto: le vale cualquier voz). Si falta, se avisa: no se adivina por el nombre
    edad      niño, joven, adulto o mayor, o los años que tiene; si falta, adulto
    acento    de dónde es, si no habla como los demás: un acento del idioma del vídeo («es-MX», o su país, «México»). Si falta, el del vídeo
    papel, caracter   con sus palabras: se buscan en la ficha de cada voz («jefa» → «authoritative», «confident»…)

De un personaje principal (Key, Regi…) el sexo y la edad salen de su ficha, que viaja en el encargo; ahí solo hace falta su papel. De un muñeco de la
casa (`herramientas/munecos.py`: Catalejo, Yavoy…), también; y de los que trae el director, de `munecos.json` en la carpeta del vídeo.

**Qué voz le toca**, por este orden (`reparte`):

  1. la pedida para este vídeo: en el Estudio o en el perfil (el reparto del encargo), o con `voz.py --voces lucia=ximena`
  2. la suya, guardada en su ficha para ese idioma, si es un principal (`herramientas/principales.py`)
  3. la que ya tuvo en este vídeo (voz/voz.json)
  4. una automática, del catálogo de Cartesia: primero las nativas del acento, luego las que lo hablan y al final las del idioma; y dentro
     de cada grupo, por edad, papel y carácter (lo que dice la ficha de la voz, que no trae la edad en un campo) y por lo bien que dialoga
     (`idiomas.puntua`). No repite la del narrador ni la de otro mientras queden libres, y con el mismo catálogo sale siempre la misma

**La voz de un muñeco es fija**, como su dibujo (el dueño, 31-12-2026): además de cuál es, su ficha dice a qué velocidad, en qué tono y con qué pausa
antes de contestar (`PERFIL`), y suena igual en todos sus vídeos. Por eso manda la suya aunque para este vídeo se pida otra: se avisa, y se cambia en su ficha.
Si su ficha trae `ruidos`, los hace de verdad: su «¡Miau!» no lo lee la voz, suena un gato (`por_ruidos`; lo monta voz.py).

**Lo que se para antes de gastar** (`voz.py` sale con 5): una voz de otro género que no eligió una persona, un personaje sin sexo declarado al
que haya que elegirle voz, y un idioma sin voces de ese género. Si la voz la eligió quien encarga el vídeo, avisa y la respeta. Las neutras
valen para los dos, con aviso. Una voz guardada que ya no está en Cartesia se cambia por la más parecida, y se avisa.
"""
from __future__ import annotations

import difflib
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import formatos  # noqa: E402
import idiomas  # noqa: E402

# Las voces de la casa: narradores masculinos, de las que mejor ritmo dan sin apretar. La primera de cada idioma es la de por
# defecto. Se eligieron por su ficha y por lo medido (python voz.py medir); otra cualquiera vale con --voz <id>.
VOCES = {
    "es-ES": {"diego": "399002e9-7f7d-42d4-a6a8-9b91bd809b9d", "alvaro": "ca526927-b7c8-4a64-95d7-235d30b7771f",
              "octavio": "9aea78cb-ba89-4a82-aa15-31b55a89b75d", "manuel": "948196a7-fe02-417b-9b6d-c45ee0803565"},
    # santiago delante desde el 19-11-2026: en un guion entero matias lee a 2,6 pal/s y pedía un atempo de x1,3; santiago, 2,85
    "es-MX": {"santiago": "bef24f4f-adc9-4cef-acbf-cc1ceb98224b", "mateo": "2fc4f1ec-bfd0-46f1-8e6d-d4279eaaf838",
              "alonso": "4853bafa-52cc-48c8-86a1-1edf8c76e429", "matias": "60756a43-e015-4c84-927b-6a02ed32d0b4"},
    "en": {"daniel": "47c38ca4-5f35-497b-b1a3-415245fb35e1", "ronald": "5ee9feff-1265-424a-9d7f-8e4d431a12c7",
           "kiefer": "228fca29-3a0a-435c-8728-5cb483251068", "finn": "15070120-82ab-48e5-87e5-c4bf28fa4bf9"},
}
SEXOS = ("mujer", "hombre")
EDADES = ("nino", "joven", "adulto", "mayor")
PERFIL = ("modelo", "velocidad", "tono", "espera")      # lo que hace que una voz fija suene siempre igual, además de cuál es (herramientas/munecos.py)
GENERO = {"feminine": "mujer", "masculine": "hombre", "gender_neutral": "neutra"}      # como lo dice la ficha de Cartesia
LETRA = {"mujer": "F", "hombre": "M", "neutra": "N"}                                    # como lo enseña el panel
ID = re.compile(r"[0-9a-fA-F-]{32,40}")
_SEXO = {p: s for s, ps in {"mujer": "mujer femenino femenina f chica nina senora anciana hembra female woman girl",
                            "hombre": "hombre masculino masculina m chico nino senor anciano varon macho male man boy",
                            "ninguno": "ninguno ninguna neutro neutra sin robot objeto cosa none"}.items() for p in ps.split()}
_EDAD = {p: e for e, ps in {"nino": "nino nina infantil bebe child", "joven": "joven adolescente chico chica young",
                            "adulto": "adulto adulta maduro madura adult", "mayor": "mayor anciano anciana viejo vieja abuelo abuela elderly"}.items()
         for p in ps.split()}


# ------------------------------------------------------------------------------------------------ quién es cada uno

def _llano(s) -> str:
    """Sin tildes, en minúsculas y con un solo espacio: para comparar palabras."""
    return " ".join(unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode("ascii").lower().split())


def clave(nombre) -> str:
    """El nombre de un personaje como su etiqueta en voz.json, turnos.json y la escena: «Lucía» es `lucia`."""
    return formatos.clave_personaje(nombre).lower() or str(nombre or "").strip().lower()


def lee_sexo(x) -> str:
    """mujer, hombre, ninguno, o «» si no lo dice."""
    return _SEXO.get((_llano(x).split() or [""])[0], "")


def lee_acento(x, idioma: str) -> str:
    """El acento de la casa que dice `x` («es-MX», «México»), si es del mismo idioma que el vídeo; o «»: nadie habla en otro idioma que el del guion."""
    t, base = _llano(x), idioma.split("-")[0]
    suyos = {k: i for k, i in idiomas.IDIOMAS.items() if k.split("-")[0] == base}
    return next((k for k, i in suyos.items() if t and t in (k.lower(), _llano(i.get("acento")))), "")


def edad_de_anos(anos: float) -> str:
    return "nino" if anos < 13 else "joven" if anos < 30 else "adulto" if anos < 60 else "mayor"


def lee_edad(x) -> str:
    """nino, joven, adulto, mayor, o «» si no lo dice. Vale un número de años, o «unos 70 años»."""
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return edad_de_anos(x)
    t = _llano(x)
    if (m := re.search(r"\b(\d{1,3})\b", t)):
        return edad_de_anos(int(m.group(1)))
    return next((_EDAD[p] for p in re.findall(r"[a-z]+", t) if p in _EDAD), "")


def dicho(q: dict) -> str:
    """«mujer joven», «niño», «hombre mayor»: para contarlo."""
    s, e = q.get("sexo"), q.get("edad")
    if e == "nino":
        return {"mujer": "niña", "hombre": "niño"}.get(s, "alguien de voz infantil")
    if s not in SEXOS:
        return "alguien sin sexo" + (f", {e}" if e in ("joven", "mayor") else "")
    return f"{s} {e if e in ('joven', 'mayor') else 'adulta' if s == 'mujer' else 'adulto'}"


def declarados(video: Path) -> tuple[dict[str, dict], list[str]]:
    """Lo que dice `personajes.json` del vídeo: {etiqueta: {sexo, edad, papel, caracter}}, y lo que no se entiende."""
    f = Path(video) / "personajes.json"
    if not f.is_file():
        return {}, []
    try:
        d = json.loads(f.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        return {}, [f"personajes.json no se puede leer: {e}"]
    d = d.get("personajes") if isinstance(d, dict) and isinstance(d.get("personajes"), dict) else d
    if not isinstance(d, dict):
        return {}, ["personajes.json tiene que ser {\"<etiqueta>\": {\"sexo\", \"edad\", \"papel\", \"caracter\"}, …}"]
    r, dudas = {}, []
    for nombre, x in d.items():
        x = {"sexo": x} if isinstance(x, str) else x if isinstance(x, dict) else {}
        k = clave(nombre)
        r[k] = {"sexo": lee_sexo(x.get("sexo")), "edad": lee_edad(x.get("edad")), "papel": str(x.get("papel") or "")[:200],
                "caracter": str(x.get("caracter") or x.get("carácter") or "")[:200], "acento": str(x.get("acento") or "").strip()[:40]}
        for c, vale in (("sexo", "mujer, hombre o ninguno"), ("edad", "niño, joven, adulto, mayor o sus años")):
            if x.get(c) and not r[k][c]:
                dudas.append(f"personajes.json: no entiendo «{x[c]}» en `{c}` de {k} ({vale})")
    return r, dudas


def quienes(video: Path, encargo: dict, idioma: str) -> tuple[dict[str, dict], list[str]]:
    """Los que pueden hablar en un vídeo: {etiqueta: {sexo, edad, papel, caracter, voz, parecida, avisos}}. De los personajes principales manda su
    ficha, copiada en el encargo (con su voz guardada, `voz`); de los demás, `personajes.json`."""
    dichos, dudas = declarados(video)
    for k, x in dichos.items():
        pide, x["acento"] = x["acento"], lee_acento(x["acento"], idioma)
        if pide and not x["acento"]:
            hay = ", ".join(c for c in idiomas.IDIOMAS if c.split("-")[0] == idioma.split("-")[0])
            dudas.append(f"personajes.json: no hay voces con el acento «{pide}» de {k} en el idioma del vídeo (hay {hay}): habla con el del vídeo")
    r = {k: {**x, "voz": None, "parecida": "", "avisos": []} for k, x in dichos.items()}
    suyos = [p for p in encargo.get("principales") or [] if isinstance(p, dict) and p.get("nombre")]
    for p in suyos + [p for p in traidos(video) if clave(p["nombre"]) not in {clave(x["nombre"]) for x in suyos}]:
        k, avisos = clave(p["nombre"]), []
        x, sexo = dichos.get(k) or {}, lee_sexo(p.get("sexo"))
        if x.get("sexo") and sexo and x["sexo"] != sexo:
            avisos.append(f"personajes.json dice que {k} es {x['sexo']} y su ficha, {sexo}: manda su ficha")
        suyo = next((a for a in p.get("acentos") or [] if a in idiomas.IDIOMAS and a.split("-")[0] == idioma.split("-")[0]), "")      # un muñeco de otro país suena a su tierra en todos los vídeos (munecos.acento_de)
        voz, parecida, aviso = guardada(p.get("voces") or {}, suyo or idioma, sexo, p["nombre"])
        r[k] = {"sexo": sexo or x.get("sexo", ""), "edad": lee_edad(p.get("edad")) or x.get("edad", ""), "papel": x.get("papel", ""), "acento": suyo or x.get("acento", ""),
                "caracter": "; ".join(t for t in (x.get("caracter"), p.get("nota")) if t), "voz": voz, "parecida": parecida,
                "avisos": avisos + ([aviso] if aviso else [])}
        if p.get("muneco"):
            r[k] |= {"fija": bool(p.get("fijo")), "habla": {c: v for c, v in (p.get("habla") or {}).items() if c in PERFIL}, **({"ruidos": p["ruidos"]} if p.get("ruidos") else {})}
    return r, dudas


def traidos(video: Path) -> list[dict]:
    """Los muñecos que el director ha metido en el vídeo sin que los pidiera el encargo (`munecos.py trae` y `crea … --video`)."""
    try:
        d = json.loads((Path(video) / "munecos.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [p for p in (d.values() if isinstance(d, dict) else []) if isinstance(p, dict) and p.get("nombre")]


# ------------------------------------------------------------------------------------------------ lo que dice la ficha de una voz

# La ficha no trae la edad en un campo (documentación de Cartesia, 28-12-2026): se lee de su nombre y su descripción, en inglés. Antes se quita para
# qué sirve («perfect for kids' stories» no es una voz de niño).
_PARA = re.compile(r"\b(perfect|ideal|great|good|best|suited|suitable|designed|made|excellent|works?|fit|optimi[sz]ed)\s+(\w+\s+){0,2}?(for|to|as)\b[^.;]*", re.I)
_EDAD_VOZ = (("nino", r"child(ren|like|ish)?|kids?|toddlers?|preteens?|(little|young) (girl|boy)"),
             ("mayor", r"elder(ly)?|seniors?|older|old(?![- ](school|fashioned|time))|aged|grand(ma|pa|mother|father|parent)|sixties|seventies|[67]0s"),
             ("joven", r"young(er|ish)?|youth(ful)?|teen(s|ager|age)?|twenties|20s|student|girl|boy|gen[- ]?z|millennial"),
             ("adulto", r"adult|mature|thirties|forties|fifties|[345]0s|grown"))
# lo que vale cada edad de voz («» si su ficha no la dice) para cada edad de personaje
_ENCAJA = {"nino": {"nino": 4, "joven": 2, "": 0, "adulto": -1, "mayor": -3}, "joven": {"joven": 4, "": 2, "adulto": 1, "nino": -2, "mayor": -3},
           "adulto": {"adulto": 4, "": 3, "joven": 1, "mayor": 0, "nino": -4}, "mayor": {"mayor": 4, "adulto": 2, "": 1, "joven": -2, "nino": -4}}
# el papel y el carácter, dichos en español (raíces, sin tildes) → las palabras con las que lo dicen las fichas
_PAPEL = (
    (r"jef|director|empresari|ejecutiv|abogad|polic|militar|general\b|capitan|rey\b|reina|juez|president|mandon|autorit|sever|estrict|firme",
     r"authorit\w*|command\w*|confident|firm|power\w*|strong|assertive|leader\w*|bold"),
    (r"villan|malvad|mal[oa]\b|ladron|bruj|siniest|cruel|monstru|misterios", r"villain\w*|sinister|dark|menac\w*|gravel\w*|rasp\w*|intense|myster\w*|husky"),
    (r"abuel|ancian|sabi[oa]|maestr|profesor|medic|doctor|cientific|mentor|pacient", r"wise|calm\w*|patient|teach\w*|professor|instruct\w*|gentle|thoughtful|knowledg\w*|reassur\w*"),
    (r"heroe|heroi|aventur|explorador|deport|valiente|decidid|energ|activ|impuls|entusias", r"energ\w*|bold|brave|hero\w*|dynamic|adventur\w*|enthusias\w*|passionate"),
    (r"alegr|divertid|gracios|comic|jugueton|bromist|travies|risue|simpatic|payas", r"playful\w*|cheer\w*|fun|funny|upbeat|bubbly|happy|lively|comed\w*|humor\w*|joyful|vibrant|sassy"),
    (r"timid|dulce|tiern|carinos|amable|bondad|madre|maternal|enfermer|tranquil|calmad", r"soft\w*|gentle|sweet|kind\w*|tender|warm\w*|sooth\w*|nurtur\w*|caring|calm\w*"),
    (r"seri[oa]\b|fri[oa]\b|sec[oa]\b|grun|enfad|amargad|cascarrabias|rud[oa]\b", r"serious|stern|gruff|grump\w*|dry|blunt|deadpan|rough|raspy|gravel\w*"),
    (r"nervios|miedos|inquiet|insegur|ansios", r"nervous|anxious|hesitant|timid|shy"),
    (r"curios|list[oa]\b|inteligent|ingenios|despiert|avispad", r"curious|smart|intelligen\w*|clever|bright|inquisitive|witty|sharp"),
    (r"elegant|sofisticad|aristocrat|ric[oa]\b|refinad|creid|presumid", r"elegan\w*|sophisticat\w*|refined|polished|posh|classy"),
    (r"cansad|trist|melancol|solitari|nostalg", r"melanchol\w*|somber|tired|sad|wistful|nostalg\w*|weary"),
    (r"vended|presentad|anunci|comercial|locutor", r"sales|host|presenter|announcer|persuasive|charismatic|engaging"),
)
_RASGOS = re.compile(r"\b(?:" + "|".join([*(en for _, en in _PAPEL), idiomas.NATURAL.pattern, idiomas.CENTRALITA.pattern]) + r")\w*", re.I)


def _texto(v: dict) -> str:
    return " ".join(str(v.get(k) or "") for k in ("name", "tagline", "description"))


def edad_voz(v: dict) -> str:
    """La edad que aparenta una voz del catálogo, por su ficha: nino, joven, adulto, mayor, o «» si no lo dice."""
    t = _PARA.sub(" ", _texto(v)).lower()
    if (m := re.search(r"\b(\d{1,2})[- ]years?[- ]old", t)):
        return edad_de_anos(int(m.group(1)))
    t = re.sub(r"middle[- ]?aged?", "adult", t)
    return next((e for e, r in _EDAD_VOZ if re.search(rf"\b(?:{r})\b", t)), "")


def _del_papel(q: dict, texto: str) -> list[str]:
    """Las palabras de la ficha de una voz que van con el papel y el carácter de alguien."""
    dice = _llano(f"{q.get('papel') or ''} {q.get('caracter') or ''}")
    r = [m.group(0).lower() for es, en in _PAPEL if re.search(rf"\b(?:{es})", dice) for m in re.finditer(rf"\b(?:{en})\b", texto, re.I)]
    return list(dict.fromkeys(r))


def _rasgos(texto: str) -> set[str]:
    return {m.group(0).lower() for m in _RASGOS.finditer(texto or "")}


def _resumen(v: dict) -> str:
    """Su ficha en una línea: lo que se guarda de una voz, para encontrarle otra parecida si un día falta."""
    return " · ".join(" ".join(str(v.get(k) or "").split()) for k in ("tagline", "description") if v.get(k))[:160]


def _acento(v: dict, idioma: str) -> int:
    """3 si la voz es nativa de ese acento, 2 si lo habla, 1 si habla el idioma con otro, 0 si no lo habla."""
    n = idiomas._del_acento(v, (idiomas.IDIOMAS.get(idioma) or {}).get("voz_acento") or idioma)
    return n + 1 if n else int(bool(idiomas._del_acento(v, idioma.split("-")[0])))


def _de_ficha(v: dict) -> dict:
    return {"nombre": idiomas._nombre(v), "id": v["id"], "genero": GENERO.get(v.get("gender"), ""), "edad": edad_voz(v), "ficha": _resumen(v)}


# ------------------------------------------------------------------------------------------------ encontrar una voz

# El catálogo se guarda una semana, pero de una voz concreta hace falta saberlo mejor (pedirlo no gasta): no se da por perdida con uno de hace más de
# diez minutos, ni por buena con uno de hace más de un día (en segundos)
_VIEJO, _DIA = 600, 86400
_repedido = 0.0


def _al_dia(hace: int = _VIEJO) -> bool:
    """El catálogo, pedido otra vez si el guardado es de hace más. False si no se pudo: entonces vale lo que diga el que hay."""
    global _repedido
    try:
        if time.time() - idiomas.CATALOGO.stat().st_mtime < hace:
            return True
    except OSError:
        return False
    if time.time() - _repedido > _VIEJO:
        _repedido = time.time()
        idiomas.catalogo(forzar=True)
        return not idiomas.ULTIMO_ERROR
    return False


def _por_id(vid: str) -> dict | None:
    return next((v for v in idiomas.catalogo() if v.get("id") == vid), None)


def existe(vid: str) -> bool | None:
    """Si esa voz sigue en Cartesia; None si no se puede saber (sin clave, sin red)."""
    if _por_id(vid):
        _al_dia(_DIA)
        if _por_id(vid):
            return True
    return bool(_por_id(vid)) if idiomas.catalogo() and _al_dia() else None


def _con_nombre(idioma: str, nombre: str) -> dict | None:
    """La voz que se llama así: primero entre las del acento y luego entre las del idioma, como la lista del panel."""
    for cod in dict.fromkeys((idioma, idioma.split("-")[0])):
        for v in idiomas.buscar(cod):
            if idiomas._nombre(v) == nombre:
                return v
    return None


def busca(idioma: str, pedida: str) -> dict:
    """Una voz por su nombre (de la casa o del catálogo) o por su id: {nombre, id, genero, edad, ficha, existe, habla}. `existe` es False si no está en
    Cartesia y None si no se sabe; `habla`, False si no es una voz de ese idioma."""
    q = str(pedida or "").strip()
    casa = VOCES.get(idioma) or {}
    propia = next((n for c in VOCES.values() for n, i in c.items() if q == i), q.lower() if q.lower() in casa else None)
    vid = casa.get(propia) or q if propia else q if ID.fullmatch(q) else ""
    v = _por_id(vid or q) or (None if vid else _con_nombre(idioma, q.lower()))
    if not v and not vid and idiomas.catalogo() and _al_dia():
        v = _con_nombre(idioma, q.lower())
    if v:
        r = {**_de_ficha(v), "existe": True, "habla": bool(_acento(v, idioma))}
        return {**r, "nombre": propia} if propia else r
    nada = {"edad": "", "habla": None}
    if propia:
        return {**nada, "nombre": propia, "id": vid, "genero": "hombre", "ficha": "narrador de la casa", "habla": True, "existe": existe(vid)}
    return {**nada, "nombre": q, "id": q, "genero": "", "ficha": "", "existe": existe(vid) if vid else False if idiomas.catalogo() else None}


def candidatas(idioma: str, q: dict, genero: str = "", parecida: str = "") -> list[dict]:
    """Las voces que le valen a alguien así en ese idioma, la mejor primero y siempre en el mismo orden. `genero` cambia el suyo (para buscar entre las
    neutras); `parecida` es la ficha de otra voz a la que tiene que recordar."""
    s = genero or (q.get("sexo") if q.get("sexo") in SEXOS else "")
    edad, acento, suyos = q.get("edad") if q.get("edad") in EDADES else "adulto", (idiomas.IDIOMAS.get(idioma) or {}).get("voz_acento") or idioma, _rasgos(parecida)
    r = []
    for v in idiomas.catalogo():
        nivel = _acento(v, idioma)
        if not nivel or v.get("status") == "archived" or (s and GENERO.get(v.get("gender")) != s):
            continue
        x, t = _de_ficha(v), _texto(v)
        palabras = _del_papel(q, t)
        encaje = 3 * _ENCAJA[edad][x["edad"]] + 2 * min(3, len(palabras)) + 2 * min(4, len(suyos & _rasgos(t))) + idiomas.puntua(v, acento)
        r.append({**x, "acento": nivel, "palabras": palabras, "encaje": encaje})
    if not r and s == "hombre" and not idiomas.catalogo():       # sin catálogo quedan los narradores de la casa, que son hombres
        r = [{"nombre": n, "id": i, "genero": "hombre", "edad": "", "ficha": "narrador de la casa", "acento": 3, "palabras": [], "encaje": -k}
             for k, (n, i) in enumerate((VOCES.get(idioma) or {}).items())]
    return sorted(r, key=lambda x: (-x["acento"], -x["encaje"], x["nombre"], x["id"]))


def _de_donde(idioma: str) -> str:
    i = idiomas.IDIOMAS.get(idioma)
    return f"{i['idioma'].lower()} ({i['acento']})" if i else idioma


def _pais(idioma: str) -> str:
    return (idiomas.IDIOMAS.get(idioma) or {}).get("acento") or idioma


def rasgos(idioma: str, x: dict) -> str:
    """Lo que cuenta de una candidata: su acento, la edad que aparenta, lo que va con el papel y su ficha."""
    m = [{3: f"acento nativo de {_pais(idioma)}", 2: f"habla con acento de {_pais(idioma)}"}.get(x["acento"], "del mismo idioma, con otro acento")]
    suena = {"nino": "infantil", "joven": "joven", "adulto": "adulta", "mayor": "mayor"}.get(x["edad"])
    m.append(f"suena {suena}" if suena else "su ficha no dice la edad")
    if x["palabras"]:
        m.append("por su papel y su carácter: " + ", ".join(x["palabras"][:4]))
    return "; ".join(m) + (f" («{x['ficha'][:90]}»)" if x["ficha"] else "")


def motivo(idioma: str, q: dict, x: dict) -> str:
    """Por qué se eligió esa voz para alguien así, en una frase."""
    return f"{dicho(q)}; {rasgos(idioma, x)}"


def automatica(idioma: str, q: dict, usadas=frozenset(), parecida: str = "") -> tuple[dict | None, str]:
    """La voz para alguien así, que no sea de las `usadas` mientras queden libres, con su `motivo`; y lo que haya que avisar. None si no la hay: el aviso
    dice por qué. Nunca cambia de género sin decirlo: si no hay de la suya, una neutra; si tampoco, ninguna."""
    s = q.get("sexo")
    de = f"de {s}" if s in SEXOS else "libre"
    todas = candidatas(idioma, q, parecida=parecida)
    x, aviso = next((c for c in todas if c["id"] not in usadas), None), ""
    if x and x["acento"] == 1:
        aviso = f"no {'quedan' if any(c['acento'] > 1 for c in todas) else 'hay'} voces {de} con acento de {_pais(idioma)}: lleva «{x['nombre']}», del mismo idioma"
    if not x and s in SEXOS:
        x = next((c for c in candidatas(idioma, q, "neutra", parecida) if c["id"] not in usadas), None)
        if x:
            aviso = f"no {'queda otra' if todas else 'hay ninguna'} voz {de} en {_de_donde(idioma)}: lleva «{x['nombre']}», que es neutra"
    if not x and todas:
        x, aviso = todas[0], f"no quedan más voces {de} en {_de_donde(idioma)}: repite «{todas[0]['nombre']}»"
    if not x:
        if not idiomas.catalogo():
            return None, f"no se puede leer el catálogo de voces de Cartesia ({idiomas.ULTIMO_ERROR or 'está vacío'})"
        return None, f"Cartesia no tiene ninguna voz {de} en {_de_donde(idioma)}"
    return {**x, "motivo": motivo(idioma, q, x)}, aviso


def propuestas(idioma: str, q: dict, cuantas: int = 4, usadas=frozenset(), parecida: str = "") -> list[dict]:
    """Las primeras candidatas que no lleve otro, con su motivo: para que alguien las oiga y elija."""
    c = [x for x in candidatas(idioma, q, parecida=parecida) if x["id"] not in usadas]
    if not c and q.get("sexo") in SEXOS:
        c = [x for x in candidatas(idioma, q, "neutra", parecida) if x["id"] not in usadas]
    unicas = list({x["nombre"]: x for x in reversed(c)}.values())[::-1]            # dos que se llaman igual: la mejor
    return [{**x, "motivo": rasgos(idioma, x)} for x in unicas[:cuantas]]


# ------------------------------------------------------------------------------------------------ la voz guardada de un personaje

def para_guardar(x: dict, por: str) -> dict:
    """Una voz tal como queda en la ficha de un personaje. `por`: elegida (la quiso una persona) o automatica (una propuesta sin confirmar)."""
    return {"nombre": x["nombre"], "id": x["id"], "genero": x.get("genero") or "", "ficha": (x.get("ficha") or "")[:160], "por": por}


def filtro(velocidad: float = 1.0, tono: float = 0.0, hz: int = 44100) -> str:
    """El filtro de ffmpeg que le da a una voz su velocidad y su tono (en semitonos). El timbre sube o baja con el tono, como en una garganta más chica o más
    grande: para un animal de dibujos es justo lo que se busca. No es el `speed` de Cartesia, que sonic-3.6 casi ignora (voz.py)."""
    a = round(hz * 2 ** (tono / 12))
    return (f"asetrate={a},aresample={hz}," if a != hz else "") + f"atempo={velocidad * hz / a:.5f}"


RUIDOS = Path(__file__).resolve().parents[1] / "motor" / "munecos" / "ruidos"
_FRASE = re.compile(r"[^.!?…。！？]+(?:[.!?…。！？]+[\"»”')\]]*)?")


def _ruido(palabra: str) -> str:
    """Una palabra sin tildes, mayúsculas ni letras alargadas: «¡Miaaau!» es «miau»."""
    return re.sub(r"(\w)\1+", r"\1", "".join(c for c in unicodedata.normalize("NFD", palabra.lower()) if c.isalnum() or c == "ー"))


def por_ruidos(texto: str, ruidos: list[dict] | None) -> list[tuple[str, dict | None]]:
    """Lo que dice alguien, partido donde hace su ruido: [(texto, el ruido o None)]. «¡Miau! ¡Quietos todos!» son dos trozos. `ruidos`, los de su ficha
    (motor/munecos/fichas/): {dice: las palabras, suena: el sonido, o varios que se turnan, db: cuánto más flojo que su voz, boca: [[letra, desde, hasta]…]}. Solo cuenta si va solo en su
    frase: en «no digas miau», la palabra la dice la voz. Leída por la voz sonaba a palabra y no a gato (el dueño, 31-12-2026)."""
    suenan = lambda r: [r["suena"]] if isinstance(r.get("suena"), str) else r.get("suena") or []      # noqa: E731
    cuales = {_ruido(p): r for r in ruidos or [] if suenan(r) and all(re.fullmatch(r"[a-z0-9-]+\.mp3", str(s)) and (RUIDOS / s).is_file() for s in suenan(r)) for p in r.get("dice") or []}
    trozos: list[tuple[str, dict | None]] = []
    turno: dict[int, int] = {}                           # tres ladridos seguidos son tres distintos: el mismo repetido suena a máquina

    def toca(p: str) -> dict:
        r = cuales[_ruido(p)]
        turno[id(r)] = n = turno.get(id(r), -1) + 1
        return {**r, "suena": suenan(r)[n % len(suenan(r))]}
    desde = 0                                            # donde empieza lo que le toca a la voz: va entero, tal como se escribió
    for m in _FRASE.finditer(texto) if cuales else ():
        dichas = [p for p in m.group().split() if _ruido(p) and p[0] != "["]
        if dichas and all(_ruido(p) in cuales for p in dichas):
            trozos += [(texto[desde:m.start()], None), *((p, toca(p)) for p in dichas)]
            desde = m.end()
    trozos.append((texto[desde:], None))
    hay = [(t.strip(), r) for t, r in trozos if r or _ruido(re.sub(r"\[[^\]]*\]", "", t))]      # una risa suelta junto a un maullido no es nada que decir
    return hay if any(r for _, r in hay) else [(texto, None)]


def guardada(voces: dict, idioma: str, sexo: str = "", de: str = "") -> tuple[dict | None, str, str]:
    """De las voces de una ficha ({acento: {nombre, id, genero, ficha, por}}), la que le toca en ese idioma: la suya o, si no la tiene, la de otro acento del
    mismo idioma que también hable este. Devuelve (la voz o None, la ficha de la que tenía, para buscarle una parecida, lo que haya que avisar)."""
    base = idioma.split("-")[0]
    hay = [(k, v) for k, v in voces.items() if isinstance(v, dict) and v.get("id") and v.get("nombre")]
    parecida, aviso = "", ""
    for k, v in sorted(hay, key=lambda kv: (kv[0] != idioma, kv[0].split("-")[0] != base, kv[0])):
        parecida = parecida or str(v.get("ficha") or "")
        if k.split("-")[0] != base:
            continue
        if v.get("por") != "elegida" and sexo in SEXOS and v.get("genero") in SEXOS and v["genero"] != sexo:
            continue                                   # se la dio la fábrica cuando su ficha decía otro sexo
        if existe(v["id"]) is False:
            aviso = aviso or f"la voz «{v['nombre']}» de {de or 'ese personaje'} ya no está en Cartesia"
            continue
        ficha = _por_id(v["id"])
        if k == idioma or ficha and _acento(ficha, idioma) >= 2:
            return {**v, "de": k}, parecida, aviso
    return None, parecida, aviso


# ------------------------------------------------------------------------------------------------ el reparto de un vídeo

def _otras(idioma: str, q: dict, usadas: set) -> str:
    """Tres alternativas, para decirlas en un error."""
    n = [x["nombre"] for x in propuestas(idioma, q, 3, usadas)]
    return f"Voces de {q['sexo']} para {idioma}: {', '.join(n)}" if n else f"no encuentro ninguna voz de {q['sexo']} para {idioma}"


def reparte(idioma: str, personajes: list[str], quien: dict[str, dict] | None = None, pedidas: dict[str, str] | None = None,
            previas: dict[str, str] | None = None, grupo: list[str] | None = None, elegidas=frozenset()) -> dict:
    """La voz de cada uno de los que hablan, en el orden de la cabecera. `quien`: lo que da `quienes`. `pedidas`: {personaje: voz}; las que eligió quien
    encarga el vídeo van en `elegidas`. `grupo`: voces elegidas sin decir de quién (se reparten por género y por orden de aparición). `previas`: las de la vez
    anterior, por id.

    A quien es de otro sitio (`acento`) se le busca voz de allí, y su entrada lo dice en `acento`: así se le pide a Cartesia. Quien tiene su manera de hablar (un
    muñeco: `PERFIL`) la lleva en su entrada, y si su voz es `fija`, suena con ella aunque se pida otra.

    Devuelve {voces: {personaje: {voz, id, genero, por, motivo, ficha, acento?}}, avisos, problemas, sobran}. Con `problemas` no se graba. `sobran`: las elegidas
    que no pueden sonar, porque ya no están en Cartesia o porque su género no es el de nadie que quede sin voz."""
    quien, pedidas, previas = quien or {}, pedidas or {}, previas or {}
    voces: dict[str, dict] = {}
    avisos: list[str] = []
    problemas: list[str] = []
    sobran: list[str] = []
    usadas: set[str] = set()
    sexo = {p: (quien.get(p) or {}).get("sexo") or "" for p in personajes}
    suya = {p: (quien.get(p) or {}).get("voz") for p in personajes}
    choca = lambda p, g: sexo[p] in SEXOS and g in SEXOS and g != sexo[p]      # noqa: E731
    de_alli = {p: a for p in personajes if (a := (quien.get(p) or {}).get("acento")) and a != idioma}
    fijos = {p for p in personajes if suya[p] and (quien.get(p) or {}).get("fija")}

    def pon(p: str, x: dict, por: str, porque: str) -> None:
        voces[p] = {"voz": x["nombre"], "id": x["id"], "genero": x.get("genero") or "", "por": por, "motivo": porque, "ficha": x.get("ficha") or ""}
        if p in de_alli and (por in ("automatica", "previa") or por == "ficha" and p in fijos) and _acento(_por_id(x["id"]) or {}, de_alli[p]) >= 2:
            voces[p]["acento"] = de_alli[p]
        manera = suya[p] if (suya[p] or {}).get("id") == x["id"] else (quien.get(p) or {}).get("habla") if por in ("automatica", "previa") else None
        voces[p] |= {k: v for k, v in (manera or {}).items() if k in PERFIL} | ({"ruidos": quien[p]["ruidos"]} if (quien.get(p) or {}).get("ruidos") else {})
        usadas.add(x["id"])

    # 1. lo pedido para este vídeo, con su nombre…
    for p in personajes:
        if not pedidas.get(p):
            continue
        x = busca(idioma, pedidas[p])
        if p in fijos and x["id"] != suya[p]["id"]:
            avisos.append(f"la voz de {p} es fija, como su dibujo: suena con la suya («{suya[p]['nombre']}») y no con «{x['nombre']}». Se cambia en su ficha, para todos sus vídeos")
            sobran.append(pedidas[p])
            continue
        if x["existe"] is False and (p in elegidas or x["id"] in previas.values()) and p != "narrador":
            avisos.append(f"la voz «{x['nombre']}», elegida para {p}, ya no está en Cartesia: se le busca una equivalente")
            sobran.append(pedidas[p])
            continue
        if p != "narrador" and x["existe"] is not True and not ID.fullmatch(x["id"]):
            cerca = difflib.get_close_matches(x["nombre"].lower(), [e["nombre"] for e in idiomas.lista_panel(idioma)], 3)
            problemas.append(f"no hay ninguna voz «{x['nombre']}» para {idioma}" + (f": ¿{' o '.join(cerca)}?" if cerca else "")
                             + ("" if x["existe"] is False else f" (no se puede leer el catálogo de Cartesia: {idiomas.ULTIMO_ERROR or 'está vacío'})"))
        pon(p, x, "pedida", "pedida para este vídeo")
    # …y sin él: cada una para alguien de su género, primero para quien no tiene la suya
    libres = []
    for v in grupo or []:
        x = busca(idioma, v)
        if x["existe"] is False:
            avisos.append(f"la voz «{x['nombre']}», elegida para este vídeo, ya no está en Cartesia")
            sobran.append(v)
        elif x["id"] not in usadas:
            libres.append({**x, "pedida": v})
    for p in sorted((p for p in personajes if p not in voces and p not in fijos), key=lambda p: (bool(suya[p]), sexo[p] not in SEXOS)):
        van = [x for x in libres if not choca(p, x["genero"])]
        if van:
            x = min(van, key=lambda x: sexo[p] in SEXOS and x["genero"] != sexo[p])          # la de su género antes que una neutra
            libres.remove(x)
            pon(p, x, "pedida", "una de las elegidas para este vídeo")
    quedan = [p for p in personajes if p not in voces and p != "narrador" and not suya[p]]
    if quedan:
        sobran += [x["pedida"] for x in libres]
        avisos += [f"la voz «{x['nombre']}» no la lleva nadie: es de {x['genero']}, y quien queda sin voz ({', '.join(quedan)}) no" for x in libres]
    elif fijos:
        sobran += [x["pedida"] for x in libres]
        avisos += [f"la voz «{x['nombre']}» no la lleva nadie: todos los que hablan tienen ya la suya, y la de {' y '.join(sorted(fijos))} es fija" for x in libres]

    # 2. la suya, la de su ficha
    for p in personajes:
        avisos += (quien.get(p) or {}).get("avisos") or []
        if p not in voces and suya[p]:
            pon(p, suya[p], "ficha", "la suya, la de su ficha" + ("" if suya[p].get("de") in (None, idioma) else f" (es de {_pais(suya[p]['de'])}, y suena a su tierra)" if p in de_alli and p in fijos else f" (la de {suya[p]['de']}, que también habla {idioma})"))
            if choca(p, suya[p].get("genero")):
                avisos.append(f"{p} lleva una voz de {suya[p]['genero']}: se eligió así en su ficha")

    # 3. la que ya tuvo en este vídeo
    for p in personajes:
        if p in voces or not previas.get(p):
            continue
        x = busca(idioma, previas[p])
        if x["existe"] is False:
            if not pedidas.get(p):                     # si era la pedida, ya está dicho
                avisos.append(f"la voz que {p} tenía en este vídeo ya no está en Cartesia: se le busca una equivalente")
        elif choca(p, x["genero"]):
            avisos.append(f"{p} es {sexo[p]} y la voz que tenía en este vídeo («{x['nombre']}») es de {x['genero']}: se le busca otra")
        elif p in de_alli and x["existe"] and _acento(_por_id(x["id"]) or {}, de_alli[p]) < 2 and any(c["acento"] >= 2 for c in candidatas(de_alli[p], quien[p])):
            pass                                       # ahora se sabe que es de otro sitio, y allí hay voces: se le busca una
        else:
            pon(p, x, "previa", "la que ya tenía en este vídeo")

    # el narrador, sin nada pedido: el de la casa que no lleve otro
    casa = list((VOCES.get(idioma) or idiomas.voces_de(idioma) or VOCES["en"]).items())
    if "narrador" in personajes and "narrador" not in voces:
        n, i = next(((n, i) for n, i in casa if i not in usadas), casa[0])
        pon("narrador", {"nombre": n, "id": i, "genero": "hombre"}, "casa", "el narrador de la casa")

    # 4. una automática
    for p in personajes:
        if p in voces:
            continue
        q = quien.get(p) or {}
        if not sexo[p]:                                # no se adivina por el nombre: una provisional, y no se graba hasta que se diga
            n, i = next(((n, i) for n, i in casa if i not in usadas), casa[len(voces) % len(casa)])
            pon(p, {"nombre": n, "id": i, "genero": "hombre"}, "provisional", "falta saber quién es")
            problemas.append(f"no se sabe si {p} es hombre o mujer. Dilo en personajes.json: {{\"{p}\": {{\"sexo\": \"mujer\" o \"hombre\", \"edad\": …, \"papel\": …, "
                             f"\"caracter\": …}}}}, o elige su voz")
            continue
        x, aviso = automatica(de_alli.get(p, idioma), q, usadas, q.get("parecida") or "")
        if aviso:
            (avisos if x else problemas).append(f"{p}: {aviso}")
        if x:
            pon(p, x, "automatica", x["motivo"])

    # antes de gastar: que la voz pedida sea del género de quien la lleva
    for p, e in voces.items():
        if p == "narrador" or e["por"] != "pedida":
            continue
        if not sexo[p]:
            avisos.append(f"no está dicho si {p} es hombre o mujer (personajes.json): no se puede comprobar que «{e['voz']}» le vaya")
        elif choca(p, e["genero"]):
            que = f"{p} es {sexo[p]} y «{e['voz']}» es una voz de {e['genero']}"
            if p in elegidas:
                avisos.append(f"{que}; la eligió quien encarga el vídeo, así que se respeta")
            else:
                problemas.append(f"{que}. {_otras(idioma, quien[p], usadas)}")
        elif sexo[p] in SEXOS and e["genero"] == "neutra":
            avisos.append(f"{p} lleva «{e['voz']}», que es una voz neutra")
        elif sexo[p] in SEXOS and not e["genero"]:
            avisos.append(f"la ficha de «{e['voz']}» no dice su género: escúchala antes de dársela a {p}")
    de_quien: dict[str, list[str]] = {}
    for p, e in voces.items():
        de_quien.setdefault(e["id"], []).append(p)
    avisos += [f"{' y '.join(ps)} hablan con la misma voz («{voces[ps[0]]['voz']}»)" for ps in de_quien.values()
               if len(ps) > 1 and not any(voces[p]["por"] == "automatica" for p in ps)]
    return {"voces": voces, "avisos": list(dict.fromkeys(avisos)), "problemas": problemas, "sobran": sobran}


# ------------------------------------------------------------------------------------------------ oír una voz sin gastar

TIPOS = {".wav": "audio/wav", ".mp3": "audio/mpeg", ".ogg": "audio/ogg", ".m4a": "audio/mp4", ".flac": "audio/flac"}
MUESTRA_MAX = 6_000_000                # bytes


def _extension(d: bytes) -> str:
    """Qué audio es, por cómo empieza («» si no lo es): no se guarda ni se sirve lo que no sea sonido."""
    if d[:4] == b"RIFF" and d[8:12] == b"WAVE":
        return ".wav"
    if d[:3] == b"ID3" or len(d) > 1 and d[0] == 0xFF and d[1] & 0xE0 == 0xE0:
        return ".mp3"
    return {b"OggS": ".ogg", b"fLaC": ".flac"}.get(d[:4], ".m4a" if d[4:8] == b"ftyp" else "")


def _pide(url: str, con_clave: bool, tope: int) -> bytes:
    from claves import clave as de_claves
    r = urllib.request.Request(url, headers={"Cartesia-Version": idiomas.VERSION, "User-Agent": "fabrica-shorts/0.1"})
    if con_clave:                          # sin repetir en una redirección: si la muestra está en otro servidor, la clave no va con ella
        r.add_unredirected_header("Authorization", f"Bearer {de_claves('CARTESIA_API_KEY')}")
    with urllib.request.urlopen(r, timeout=30) as x:
        d = x.read(tope + 1)
    if len(d) > tope:
        raise ValueError("la muestra de esa voz es demasiado grande")
    return d


def muestra(vid: str) -> Path | None:
    """La muestra que Cartesia da de cada voz (`preview_file_url`; no gasta caracteres), guardada en la caché de la fábrica. None si no tiene."""
    if not ID.fullmatch(vid or ""):
        raise ValueError("esa voz no está en el catálogo de Cartesia")
    base = idiomas.CACHE / "muestras"
    if (ya := next((f for e in TIPOS if (f := base / f"{vid}{e}").is_file()), None)):
        return ya
    d = json.loads(_pide(f"{idiomas.API}/voices/{vid}?{urllib.parse.urlencode({'expand[]': 'preview_file_url'})}", True, 200_000))
    url = str((d if isinstance(d, dict) else {}).get("preview_file_url") or "")
    if not url:
        return None
    u, api = urllib.parse.urlsplit(url), urllib.parse.urlsplit(idiomas.API)
    if u.scheme != "https" and u.netloc != api.netloc:
        raise ValueError("la muestra de esa voz no viene por una dirección segura")
    audio = _pide(url, u.netloc == api.netloc or f".{u.hostname}".endswith(".cartesia.ai"), MUESTRA_MAX)
    if not (ext := _extension(audio)):
        raise ValueError("Cartesia no devolvió un audio")
    base.mkdir(parents=True, exist_ok=True)
    f = base / f"{vid}{ext}"
    tmp = base / f"{vid}.{os.getpid()}-{time.time_ns()}.tmp"
    tmp.write_bytes(audio)
    os.replace(tmp, f)
    return f


# ------------------------------------------------------------------------------------------------ la orden

def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    arg = lambda n, defecto="": a[a.index(n) + 1] if n in a and a.index(n) + 1 < len(a) else defecto      # noqa: E731
    if len(a) < 2 or a[1] not in idiomas.IDIOMAS:
        print(__doc__)
        return 0 if a[:1] in (["-h"], ["--help"]) else 2
    if a[0] == "propone":
        q = {"sexo": lee_sexo(arg("--sexo")), "edad": lee_edad(arg("--edad")), "papel": arg("--papel"), "caracter": arg("--caracter")}
        if not q["sexo"]:
            print("falta --sexo: mujer, hombre o ninguno")
            return 2
        ps = propuestas(a[1], q, int(arg("--cuantas", "5")))
        for x in ps:
            print(f"{x['nombre']:18} {x['genero']:7} {x['id']}  {x['motivo']}")
        if not ps:
            print(automatica(a[1], q)[1])
        return 0 if ps else 1
    if a[0] == "muestra" and len(a) > 2:
        x = busca(a[1], a[2])
        if not ID.fullmatch(x["id"]):
            print(f"no hay ninguna voz «{a[2]}» para {a[1]}")
            return 1
        try:
            f = muestra(x["id"])
        except Exception as e:                         # noqa: BLE001 — sin clave, sin red o sin esa voz: se dice y ya
            print(f"no se pudo bajar la muestra de {x['nombre']}: {e}")
            return 1
        print(f or f"Cartesia no tiene muestra de {x['nombre']}")
        return 0 if f else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
