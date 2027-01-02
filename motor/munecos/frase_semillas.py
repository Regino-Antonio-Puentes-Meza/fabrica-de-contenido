"""De una frase a los de «Semillas» (lisos y mates): gente, robots, animales con ropa, y cambiarle a uno la ropa, el pelo y los zapatos.

    ficha, avisos = de_frase("una niña pelirroja con coletas, impermeable amarillo y botas rojas", semilla=4)
    ficha, avisos = viste(ficha, "de bombero, con el casco azul")            # solo ropa, pelo y calzado: su cara, su cuerpo y su voz no se tocan
    ficha, avisos = corrige(ficha, "más bajita, con gafas y los ojos verdes")

Como en frase.py, aquí no hay personajes, hay palabras. `_ROPA` dice qué pieza de semillas.py es cada prenda y en qué sitio va; `_CONJUNTOS`, qué se pone un
bombero o qué se lleva cuando llueve, y está escrito como una frase más: añadir un oficio es una línea. Cada prenda se tiñe sola: su color está en `colores`
con el nombre de su sitio (`arriba`, `gorro`…). Lo que no se entiende se dice en `avisos`. No pide numpy.
"""
from __future__ import annotations

import copy
import random
import re

from frase import COLORES, VIVOS, _MAS, _MENOS, _caracter, _colores_en, _de_base, _paleta, claridad, lejos, llano, mezcla

# ---------------------------------------------------------------- las palabras
SITIOS = ("arriba", "encima", "abajo", "gorro", "cuello", "espalda", "cara")
# (sitio, pieza, lo que lleva de más): cómo se le puede llamar, aquí y en América
_ROPA = {p: (sitio, tipo, mas) for sitio, tipo, mas, ps in (
    ("arriba", "camiseta", {}, "camiseta remera playera polera franela camisa blusa top"), ("arriba", "jersey", {}, "jersey sueter sudadera buzo pulover chompa"), ("arriba", "vestido", {}, "vestido tunica"),
    ("arriba", "peto", {}, "peto overol enterizo jardinera"), ("abajo", "pantalon", {}, "pantalon pantalones vaquero vaqueros jean jeans tejanos"), ("abajo", "pantalon", {"largo": 0.5}, "short shorts bermuda bermudas"),
    ("abajo", "medias", {}, "medias leotardos mallas leggings leggins calzas"), ("abajo", "falda", {}, "falda pollera minifalda saya"), ("encima", "chaqueta", {}, "chaqueta americana cazadora campera chamarra blazer cardigan rebeca saco"),
    ("encima", "chaqueta", {"manga": 0}, "chaleco"), ("encima", "chaqueta", {"largo": 1.6, "botones": 0}, "bata"), ("encima", "abrigo", {}, "abrigo gabardina impermeable chubasquero parka anorak uniforme"), ("encima", "delantal", {}, "delantal mandil"),
    ("encima", "capa", {}, "capa"), ("encima", "chaqueta", {}, "traje smoking esmoquin"), ("gorro", "gorro", {}, "gorro chullo"), ("gorro", "gorra", {}, "gorra visera cachucha"), ("gorro", "casco", {}, "casco"), ("gorro", "sombrero", {}, "sombrero"), ("gorro", "corona", {}, "corona tiara"),
    ("gorro", "cocinero", {}, "gorrodecocina"), ("gorro", "boina", {}, "boina"), ("gorro", "flor", {}, "flor"), ("gorro", "lazo", {}, "lazo corbatin"), ("cuello", "panuelo", {}, "panuelo paliacate"), ("cuello", "bufanda", {}, "bufanda"),
    ("cuello", "hojas", {}, "cuello"), ("cuello", "corbata", {}, "corbata"), ("cuello", "pajarita", {}, "pajarita"), ("espalda", "mochila", {}, "mochila morral macuto"), ("cara", "gafas", {}, "gafas lentes anteojos")) for p in ps.split()}
_PELO = {p: t for t, ps in {"corto": "corto cortito", "largo": "largo larguisimo", "petalos": "melena media", "rizos": "rizado rizada rizos crespo crespa afro rulos chino chinos colocho ondulado", "coletas": "coletas trenzas colitas chapecas", "rodete": "rodete recogido chongo",
                            "hojas": "punta despeinado alborotado revuelto", "patillas": "calvo calva pelon pelona"}.items() for p in ps.split()}
_PARTES = {p: k for k, ps in {"pelo": "pelo cabello cabellera", "piel": "piel tez", "ojos": "ojos ojo iris mirada", "pies": "zapato zapatos zapatilla zapatillas tenis deportivas sandalias calzado", "botas": "bota botas", "guantes": "guante guantes mitones manos",
                              "barba": "barba", "bigote": "bigote bigotes mostacho", "nariz": "nariz", "cejas": "cejas", "mejillas": "mejillas mofletes", "cola": "cola rabo", "orejas": "orejas", "antena": "antena antenas", "cuerpo": "cuerpo carcasa pelaje", "semillas": "luz luces semilla semillas guisante guisantes boton botones"}.items() for p in ps.split()}
_DETALLE = set("franja franjas raya rayas banda bandas borla borlas cinta cintas ribete ribetes adorno adornos detalle detalles escudo mangas".split())      # el segundo color de lo que se acaba de nombrar
_TINTES = {"rubi": "#e9b949", "pelirroj": "#c8502a", "castan": "#6b4028", "canos": "#e9e4f2", "canas": "#e9e4f2", "moren": "#3a2430", "azabach": "#2a2236", "negr": "#2a2236", "blanc": "#f3eefa", "platead": "#cfcbd8"}
_PIELES = {"clar": "#f3c7a0", "blanc": "#f3c7a0", "palid": "#f6d3b4", "rosad": "#f0b796", "trigu": "#d99a66", "dorad": "#d99a66", "bronce": "#c4824e", "moren": "#b8733f", "canela": "#b8733f", "marron": "#8a5233", "oscur": "#7c4a2d", "negr": "#5d3724"}
_TONOS = ("#f3c7a0", "#eeb48c", "#d99a66", "#b8733f", "#8a5233", "#5d3724")
_SUYO = {"bata": "blanco", "gorrodecocina": "blanco", "delantal": "crema", "impermeable": "menta", "chubasquero": "menta", "vaquero": "azul", "vaqueros": "azul", "jean": "azul", "jeans": "azul", "tejanos": "azul", "gabardina": "ambar", "corona": "ambar", "tiara": "ambar", "casco": "amarillo", "sombrero": "canela", "gafas": "marino", "lentes": "marino", "anteojos": "marino", "overol": "petroleo", "peto": "petroleo"}

# lo que se pone cada uno, y lo que se lleva en cada ocasión: una frase como cualquier otra. Lo que la frase del encargo diga además, manda
_CONJUNTOS = {
    "bomber": "casco amarillo con escudo rojo, abrigo marino con franja ambar, pantalon marino, botas granates",
    "medic|doctor|enfermer|veterinari|dentista": "bata blanca, camiseta turquesa, pantalon petroleo, zapatos blancos", "cientific|quimic|inventor": "bata blanca, jersey violeta, pantalon marino, gafas marinas",
    "cociner|chef|paneader|panader|pasteler|repostera?": "gorrodecocina blanco, delantal crema, camiseta roja de manga larga, pantalon marino", "granjer|agricultor|campesin|jardiner|hortelan|vaquer[oa]\b": "peto petroleo con camiseta salmon, sombrero canela con cinta roja, botas marrones",
    "reina": "corona ambar, capa granate, vestido violeta largo de manga larga", "rey|monarca": "corona ambar, capa granate, tunica violeta, pantalon uva", "princesa": "tiara ambar, vestido rosa largo de manga larga", "principe": "corona ambar, capa azul, camiseta crema de manga larga, pantalon marino, botas marrones",
    "obrer|albanil|constructor|ingenier|arquitect|carpinter|miner[oa]\b": "casco amarillo, chaleco naranja, camiseta marina, pantalon azul, botas marrones", "mecanic|electricist|fontaner|plomer": "peto marino con camiseta gris, gorra roja",
    "explorador|aventurer|arqueolog|guardabosque": "sombrero canela, camiseta oliva, pantalon marron corto, panuelo rojo, botas marrones", "pintor|artista": "boina roja, delantal crema, camiseta celeste con rayas blancas, pantalon marino",
    "superhero|heroina|heroe": "capa ambar, camiseta petroleo de manga larga, mallas petroleo, botas fucsias", "mag[oa]\b|hechicer": "sombrero violeta con cinta ambar, capa violeta, tunica marina, pantalon marino", "pirata": "sombrero negro, chaleco granate, camiseta crema con rayas rojas, pantalon corto marron, botas negras",
    "detective|investigador": "sombrero marron, gabardina ambar, pantalon marron", "maestr|profesor|bibliotecari": "cardigan granate, camiseta crema, pantalon marino, gafas marrones", "polici|guardia": "gorra marina, chaqueta marina, camiseta celeste, pantalon marino, zapatos negros",
    "carter|repartidor|mensajer": "gorra azul, chaqueta azul, camiseta amarilla, pantalon marino", "pilot|capitan|conductor|taxista|marinero|marinera": "gorra blanca, chaqueta marina, camiseta blanca, pantalon marino", "pescador": "sombrero oliva, impermeable amarillo, botas verdes",
    "futbolist|deportist|atleta|corredor": "camiseta roja con franja blanca, pantalon blanco corto, zapatos blancos", "bailarin": "camiseta rosa, falda rosa, medias crema", "oficinist|abogad|empresari|presentador|periodista": "traje marino, corbata granate, zapatos negros",
    "bruj": "sombrero violeta con cinta verde, capa uva, tunica violeta, medias verdes", "astronaut|cosmonaut": "casco blanco con escudo azul, jersey blanco, pantalon blanco, botas grises",
    "camarer|meser|mozo\\b": "chaleco negro, camiseta blanca de manga larga, pajarita granate, pantalon negro", "music|cantante|rocker": "chaqueta granate, camiseta negra, pantalon uva, botas negras"}
_OCASIONES = {
    "invierno|nieve|frio": "abrigo granate, gorro petroleo con borla crema, bufanda ambar, pantalon marino, botas marrones", "lluvi|llueve|tormenta": "impermeable menta, botas fucsias, pantalon uva",
    "verano|playa|calor|piscina": "camiseta celeste con rayas blancas, pantalon crema corto, sombrero ambar", "fiesta|cumpleanos|gala": "camiseta fucsia, chaleco violeta, pantalon uva, lazo ambar", "otono": "jersey naranja, pantalon marron, bufanda granate", "primavera": "camiseta lima, pantalon celeste, flor rosa"}
_DE_CONJUNTO = re.compile(r"\b(?:" + "|".join(_CONJUNTOS) + r")\w*")
_PARA = r"\b(?:para|de|del|en|por|bajo|contra)\s+(?:(?:el|la|un|una|dias?|ropa)\s+)*(?:de\s+)?(?:"        # «un hombre frío» no va abrigado; «para el frío», sí
_GENTE = {"nina": "mujer nino", "nino": "hombre nino", "bebe": " nino", "chica": "mujer joven", "chico": "hombre joven", "muchacha": "mujer joven", "muchacho": "hombre joven", "adolescente": " joven", "joven": " joven", "mujer": "mujer adulto", "hombre": "hombre adulto", "senora": "mujer adulto", "senor": "hombre adulto",
          "abuela": "mujer mayor", "abuelo": "hombre mayor", "anciana": "mujer mayor", "anciano": "hombre mayor", "viejo": "hombre mayor", "vieja": "mujer mayor", "viejito": "hombre mayor", "viejita": "mujer mayor", "madre": "mujer adulto", "mama": "mujer adulto", "padre": "hombre adulto", "papa": "hombre adulto", "tia": "mujer adulto",
          "tio": "hombre adulto", "alumno": "hombre nino", "alumna": "mujer nino", "estudiante": " joven", "escolar": " nino", "hermana": "mujer joven", "hermano": "hombre joven", "persona": " adulto", "vecina": "mujer adulto", "vecino": "hombre adulto", "nena": "mujer nino", "nene": "hombre nino", "bebita": "mujer nino", "bebito": "hombre nino", "ninita": "mujer nino", "ninito": "hombre nino", "gente": " adulto"}
_SIN_PIEZA = set("bolso cinturon reloj baston espada varita paraguas guitarra alas cuernos lunares pecas tatuaje tatuajes pendientes aretes collar diadema antifaz mascara maquillaje escoba medalla".split())
_ROBOTS = set("robot robots robotica androide autómata automata maquina robotito robotita".split())
_OFICIO_F = re.compile(r"\b(?:una|la)\s+(?:\w+\s+)?(\w+)")
NOMBRES = {"hombre": ("Brezo", "Trébol", "Hinojo", "Níspero", "Junco", "Endrino", "Tomillo", "Perejil", "Cedrón", "Quinoto", "Acebo", "Lúpulo"), "mujer": ("Amapola", "Albahaca", "Mejorana", "Verbena", "Retama", "Zarzamora", "Lavanda", "Guayaba", "Cayena", "Caléndula", "Mimosa", "Achira")}


# ---------------------------------------------------------------- leer
def _llano(frase: str) -> str:
    """La frase sin tildes, y con lo que son dos palabras pero una sola cosa, junto."""
    t = re.sub(r"\bvestid[oa]s?\s+(?=(?:de|para|con|como)\b)", "vestido_ ", llano(re.sub(r"(?i)corbat[ií]n", "pajarita", frase)));      # llano() llama «corbatin» al moño
    t = re.sub(r"\b(chaquetas?|cazadora|chamarra|campera|falda|peto|overol|camisa|gorra|pantalon(?:es)?|shorts?|jardinera|vestido|chaleco)\s+(?:de\s+)?(?:vaquer[oa]s?|tejan[oa]s?|mezclilla|jean|denim)\b", r"\1 azul", t)
    t = re.sub(r"\b(?:gorro|sombrero)\s+(?:alto\s+)?de\s+(?:cocin\w*|chef|panader\w*|pasteler\w*)", "gorrodecocina", t)
    t = re.sub(r"\b(casco|gorra|gorro|sombrero|boina|chaqueta|abrigo|uniforme|capa|bata|botas|camiseta)\s+de\s+(?=" + _DE_CONJUNTO.pattern + r")(\w+)", lambda m: "vestido_ de " + m[2] if m[1] == "uniforme" else m[1], t)
    t = re.sub(r"\bcorbatin\b(?=\s*(?:$|[,;.]|y\b|alto|bajo|en\b))", "rodete", t)                    # «con un moño» es del pelo; «un moño rojo», un lazo
    return re.sub(r"\bcon\s+(?:(?:la|el|las|los|una|un|unas|unos|su|sus)\s+)?(?=(?:" + "|".join(_DETALLE) + r")\b)", "", t)


def _trozos(frase: str):
    """(parte, palabras, la palabra que la nombró): «» es el personaje entero; `ropa:<palabra>`, una prenda."""
    for clausula in re.split(r"[,;.:]|\bcon\b", _llano(frase)):
        parte, dichas, como = "", [], ""
        for p in re.findall(r"[a-z_]+|\d+", clausula):
            nueva = "ropa" if p in _ROPA else "detalle" if p in _DETALLE else _PARTES.get(p, "") or ("pelo" if _PELO.get(p) in ("coletas", "rodete", "rizos", "patillas") else "")
            if nueva and not (dichas and dichas[-1] == "de" and nueva != "detalle" and (parte or p not in _PARTES)) and not (nueva == "pelo" and parte == "pelo"):
                yield parte, dichas, como; parte, como, dichas = nueva, p, [p] + (["sin"] if {"sin", "ni"} & set(dichas[-2:]) else [])
            else: dichas.append(p)
        yield parte, dichas, como


_DICHA = {"abrigo": "el abrigo", "chaqueta": "la chaqueta", "camiseta": "la camiseta", "jersey": "el jersey", "vestido": "el vestido", "peto": "el peto", "delantal": "el delantal", "capa": "la capa", "gorro": "el gorro", "gorra": "la gorra", "casco": "el casco", "sombrero": "el sombrero", "corona": "la corona", "boina": "la boina", "flor": "la flor", "lazo": "el lazo", "pantalon": "el pantalón", "falda": "la falda", "medias": "las medias", "mochila": "la mochila", "corbata": "la corbata", "pajarita": "la pajarita"}


def nombre_de(h: str) -> str:
    """Cómo se llama un color: el de la casa que más se le parezca."""
    return {"ambar": "ámbar", "petroleo": "petróleo", "salmon": "salmón", "marron": "marrón"}.get(k := min(COLORES, key=lambda k: lejos(h, COLORES[k])), k)


def virado(f: dict, sitio: str, color: str) -> tuple[str, str]:
    """Una prenda en otro color, porque en el suyo quien la lleva recordaba a alguien: (cómo se pide, cómo se dice)."""
    n = _DICHA.get(t := f["ropa"][sitio]["tipo"], t)
    return f"{n.split()[-1]} {nombre_de(color)}", f"{n}: va en {nombre_de(color)}, y no en {nombre_de(f['colores'][sitio])}, para que no se parezca a un personaje conocido"


def _tinte(ps: list[str], tabla: dict[str, str], colores=True) -> str:
    """El color de un pelo o de una piel: primero con sus palabras («rubio», «trigueña»), y si no, un color cualquiera."""
    h = next((v for p in ps for k, v in tabla.items() if p.startswith(k)), "")
    if not h and colores: h = next(iter(_colores_en(ps)), "")
    if h and {"oscuro", "oscura"} & set(ps) and tabla is _TINTES: h = mezcla(h, "#241a34", 0.35)
    return h


def _conjunto(t: str) -> str:
    """Lo que se pone uno de ese oficio, o para esa ocasión."""
    return next((v for k, v in _CONJUNTOS.items() if re.search(rf"\b(?:{k})", t)), "") or next((v for k, v in _OCASIONES.items() if re.search(_PARA + k + ")", t)), "")


def que_es(frase: str, animal: str = "") -> tuple[str, str]:
    """(persona o robot, la palabra que lo dice), o («», «») si es un animal. `animal`: la palabra que lo nombra, si la hay (frase.especie_de): «un viejo zorro» y
    «mamá gallina» son animales; «una niña con un perro», una niña."""
    ps = re.findall(r"[a-z]+", llano(frase)); de = next((i for i, p in enumerate(ps) if animal and p in (animal, animal + "s")), 0 if animal else 99)
    for i, p in enumerate(ps):
        if p in _ROBOTS and (not animal or i <= de + 1): return "robot", p                             # «un perro robot» es un robot
        if p in _GENTE and i < de and (de - i > 2 or {"con", "y", "de"} & set(ps[i:de])): return "persona", p
    m = _DE_CONJUNTO.search(t := " ".join(ps[:6]))
    if not m and not animal and (o := re.match(r"\s*(?:un|una|el|la|mi|su)\s+(?:\w+\s+)?(\w{4,}(?:ista|ero|era|dor|dora|sor|sora|ante|ogo|oga))\b", " ".join(ps))) and o[1] not in _ROPA: return "persona", o[1]      # «un trapecista»: no se sabe cómo viste, pero es alguien
    return ("persona", m[0]) if m and not re.search(r"\b(?:de|vestid[oa]) " + m[0], t) and (not animal or re.search(m[0] + r"\s+(?:de|con|y)\b.*\b" + animal, t)) else ("", "")      # «la reina de los gatos», y no «un oso panadero»


def lleva_ropa(frase: str) -> bool:
    """¿Pide ropa de quitar y poner, que en fieltro no existe? Un pañuelo, un moño o una bandolera, sí que los hay en fieltro."""
    t = _llano(frase); return any(p in _ROPA and _ROPA[p][:2] not in (("cuello", "panuelo"), ("cuello", "pajarita"), ("gorro", "lazo"), ("abajo", "falda"), ("cuello", "hojas"), ("espalda", "mochila")) for p in re.findall(r"[a-z]+", t)) or bool(re.search(r"\b(?:vestido_|disfrazad[oa]|uniforme)\s*(?:de|para)\b", t)) or bool(_conjunto(t))


# ---------------------------------------------------------------- vestir
def _elige_color(f: dict, sitio: str, palabra: str) -> str:
    """El de una prenda de la que no se dijo: el que suele ser suyo, o uno de la casa que se distinga de lo que tiene al lado. Siempre el mismo para el mismo."""
    if palabra in _SUYO: return COLORES[_SUYO[palabra]]
    C = f["colores"]; r = f.get("ropa") or {}; al_lado = [C[k] for k in ("piel", "principal", "pelo") if k in C] + [C[k] for k in ("arriba", "encima", "abajo") if k != sitio and k in C and r.get(k)]
    vale = [c for k in VIVOS if all(lejos(c := COLORES[k], x) > 26 for x in al_lado)] or [max((COLORES[k] for k in VIVOS), key=lambda c: min((lejos(c, x) for x in al_lado), default=0))]
    return random.Random(f"{f.get('semilla', 1)}:{sitio}:{palabra}").choice(vale)


def _pon(f: dict, palabra: str, ps: list[str], recien: set[str]) -> str:
    """Una prenda, en su sitio y con su color. Devuelve el sitio. `recien`: los que ya ha llenado esta misma frase."""
    sitio, tipo, mas = _ROPA[palabra]; r, C, w = f["ropa"], f["colores"], " ".join(ps); mas = dict(mas); cs = _colores_en(ps); antes = (r.get(sitio) or {}).get("tipo")
    if sitio == "arriba" and "arriba" in recien and antes == "peto" and tipo in ("camiseta", "jersey"): C["arriba2"] = cs[0] if cs else C["arriba2"]; return sitio      # «un peto azul con camiseta rosa»: la de debajo
    if tipo == "peto" and "arriba" in recien and antes in ("camiseta", "jersey"): C["arriba2"] = C["arriba"]
    if re.search(r"\bcort[oa]s?\b", w) and antes == tipo: r[sitio].pop("largo", None)
    if tipo == "pantalon" and re.search(r"\bcort[oa]s?\b", w): mas["largo"] = 0.5
    if tipo in ("vestido", "falda") and re.search(r"\blarg[oa]s?\b", re.sub(r"\bmangas? largas?", "", w)): mas["largo"] = 1.8 if tipo == "vestido" else 1.7
    if tipo in ("camiseta", "vestido", "jersey"):
        if re.search(r"sin mangas|tirantes", w): mas["manga"] = 0
        elif re.search(r"mangas? larga", w): mas["manga"] = 0.92
        elif re.search(r"mangas? corta", w): mas["manga"] = 0.4
    if tipo == "camiseta" and re.search(r"\ba rayas|rayad", w): mas["color2"] = "arriba2"; C["arriba2"] = cs[1] if len(cs) > 1 else COLORES["crema"] if not cs or lejos(cs[0], COLORES["crema"]) > 25 else COLORES["azul"]
    if tipo == "peto": C.setdefault("arriba2", COLORES["crema"])
    if tipo == "chaqueta" and palabra != "bata" and mas.get("manga", 1) and re.search(r"\blarg[oa]\b", w): mas["largo"] = 1.5
    if tipo == "sombrero": mas["color2"] = "gorro2"; C["gorro2"] = cs[1] if len(cs) > 1 else mezcla(cs[0] if cs else COLORES["canela"], "#241a34", 0.45)
    if tipo in ("corona", "flor"): mas["color2"] = "gorro2"; C["gorro2"] = COLORES["turquesa" if tipo == "corona" else "ambar"]
    if tipo == "boina": C.setdefault("tallo", COLORES["marron"])
    r[sitio] = {**(r[sitio] if antes == tipo else {}), "tipo": tipo, **mas}; C.setdefault("boton", COLORES["crema"])
    if palabra in ("traje", "smoking", "esmoquin"): r["arriba"], r["abajo"] = {"tipo": "camiseta"}, {"tipo": "pantalon"}; C[sitio] = C["abajo"] = cs[0] if cs else COLORES["marino"]; C["arriba"] = COLORES["blanco"]; return sitio
    if cs: C[sitio] = cs[0]
    elif antes != tipo or sitio not in C: C[sitio] = _elige_color(f, sitio, palabra)
    if sitio == "abajo" and tipo != "medias" and (r.get("arriba") or {}).get("tipo") in ("vestido", "peto"): r["arriba"] = {"tipo": "camiseta"}
    if sitio == "arriba" and (tipo == "peto" or tipo == "vestido" and (r.get("abajo") or {}).get("tipo") != "medias"): r.pop("abajo", None)
    return sitio


def _detalle(f: dict, sitio: str, ps: list[str]) -> None:
    """El segundo color de lo que se acaba de nombrar: la franja de un abrigo, la borla de un gorro, las rayas de una camiseta."""
    x, cs = f["ropa"].get(sitio), _colores_en(ps)
    if x and ps and ps[0] == "mangas" and not cs and x["tipo"] in ("vestido", "camiseta"): x["manga"] = 0.4 if {"cortas", "corta"} & set(ps) else 0.92; return      # «un vestido con mangas»
    if not x or not cs and x["tipo"] not in ("camiseta", "abrigo"): return
    k = {"arriba": "arriba2", "gorro": "gorro2", "encima": "franja"}.get(sitio)
    if not k or sitio == "encima" and x["tipo"] != "abrigo": return
    f["colores"][k] = cs[0] if cs else COLORES["crema"]; x["franja" if sitio == "encima" else "color2"] = k


def _decente(f: dict) -> None:
    """A una persona no le falta nada de ropa, y lo que ya no lleva no se queda en la paleta."""
    r, C = f["ropa"], f["colores"]
    if f["especie"] == "persona":
        cerrado = (r.get("encima") or {}).get("tipo") == "abrigo"
        if not r.get("arriba") and not cerrado: r["arriba"] = {"tipo": "camiseta"}; C["arriba"] = C.get("arriba") or _elige_color(f, "arriba", "camiseta")
        if not r.get("abajo") and (r.get("arriba") or {}).get("tipo") not in ("vestido", "peto"): r["abajo"] = {"tipo": "pantalon"}; C["abajo"] = C.get("abajo") or _elige_color(f, "abajo", "pantalon")
    for k in SITIOS:
        if not r.get(k): C.pop(k, None); r.pop(k, None)
    usa = {v for x in r.values() for v in x.values() if isinstance(v, str)}; [C.pop(k, None) for k in ("arriba2", "gorro2", "franja") if k not in usa and not (k == "arriba2" and (r.get("arriba") or {}).get("tipo") == "peto")]


def _pelo(f: dict, ps: list[str], avisos: list[str]) -> None:
    w, C = " ".join(ps), f["colores"]
    if f["especie"] != "persona":
        cs = _tinte(ps, _TINTES)
        if cs and "principal" in C: C["principal"] = cs                                             # a un animal, el pelo es todo él
        elif not cs: avisos.append("peinados solo tiene la gente")
        return
    if "sin" in ps: f["pelo"] = {"tipo": "patillas"}; return
    t = next((_PELO[p] for p in ps if _PELO.get(p) in ("coletas", "rodete", "rizos", "patillas")), "") or next((_PELO[p] for p in ps if p in _PELO), "")
    if re.search(r"\b(?:rizad|crespo|ondulad)\w*", w): t = "rizos"
    if t: f["pelo"] = {"tipo": t, **({"goma": "goma"} if t == "coletas" else {})}; f.setdefault("copete", {"tipo": "ninguno"})
    if t == "coletas": C["goma"] = C.get("arriba") or COLORES["turquesa"]
    if t in ("largo", "petalos", "rizos"): f["orejas"] = {"tipo": "ninguna"}
    elif t and t != "patillas": f["orejas"] = {"tipo": "humanas"}
    h = _tinte(ps, _TINTES)
    if h:
        if C.get("bigote") == C.get("pelo"): C["bigote"] = h
        C["pelo"] = h; C["ceja"] = h if claridad(h) < 0.35 else mezcla(h, "#4a2536", 0.45) if claridad(h) < 0.75 else h


def _ropero(f: dict, frase: str, avisos: list[str]) -> bool:
    """La ropa, el pelo y el calzado de una frase, puestos. True si había algo que poner."""
    f.setdefault("ropa", {}); hizo = False; conjunto = _conjunto(_llano(frase))
    if conjunto:
        f["ropa"] = {}; [f["colores"].pop(k, None) for k in SITIOS]; f["piernas"].pop("calcetin", None); hizo = _ropero_de(f, conjunto, avisos)
    return _ropero_de(f, frase, avisos) or hizo


def _ropero_de(f: dict, frase: str, avisos: list[str]) -> bool:
    hizo, ultimo, C, recien = False, "", f["colores"], set()
    for parte, ps, como in _trozos(frase):
        if parte == "ropa":
            sitio, tipo, _ = _ROPA[como]
            if "sin" in ps: f["ropa"].pop(sitio, None) if (f["ropa"].get(sitio) or {}).get("tipo") == tipo or sitio in ("gorro", "cuello", "espalda", "cara") else None; hizo = True; continue
            ultimo = _pon(f, como, ps, recien); hizo = True; recien.add(ultimo)
        elif parte == "detalle" and ultimo: _detalle(f, ultimo, ps)
        elif parte in ("pies", "botas"):
            cs = _colores_en(ps); hizo = True; f["piernas"]["colores"] = ["pies", "pies"]
            if "sin" in ps: C["pies"] = C.get("piel") or C.get("principal"); f["piernas"].pop("calcetin", None); continue
            C["pies"] = cs[0] if cs else C.get("pies") or COLORES["marron"]; f["piernas"] = {**f["piernas"], "calcetin": 0.55} if parte == "botas" else {k: v for k, v in f["piernas"].items() if k != "calcetin"}
        elif parte == "guantes":
            cs = _colores_en(ps)
            if cs or como not in ("manos",): C["guantes"] = cs[0] if cs else _elige_color(f, "guantes", "guantes"); f["brazos"]["colores"] = ["guantes", "guantes"]; hizo = True
            if "sin" in ps and f["especie"] == "persona": f["brazos"]["colores"] = ["piel", "piel"]; C.pop("guantes", None)
        elif parte == "pelo": _pelo(f, ps, avisos); hizo = True
        elif parte in ("barba", "bigote") and f["especie"] == "persona":
            f["marcas"] = [m for m in f.get("marcas") or [] if m["tipo"] != parte] + ([] if "sin" in ps else [{"tipo": parte, **({"mejilla": True} if parte == "barba" else {})}]); h = _tinte(ps, _TINTES); C["bigote"] = h or C.get("bigote") or C.get("pelo", "#3a2430"); hizo = True
    if re.search(r"\bdescalz", _llano(frase)): C["pies"] = C.get("piel") or C.get("principal"); f["piernas"].pop("calcetin", None); hizo = True
    return hizo


def viste(ficha: dict, frase: str) -> tuple[dict, list[str]]:
    """La misma ficha con otra ropa, otro pelo u otro calzado. Lo que la hace ser quien es (la cara, los ojos, la piel, el cuerpo) no se toca, y si se pide se
    dice. ValueError si no se entiende nada."""
    f, avisos = copy.deepcopy(ficha), []; antes = {k: f["colores"].get(k) for k in ("goma",)}
    fijo = [como for parte, ps, como in _trozos(frase) if parte in ("piel", "ojos", "nariz", "orejas", "cola", "cuerpo", "antena", "cejas")]
    pinta = [c for p, ps, _ in _trozos(frase) if p in ("", "cuerpo") for c in _colores_en(ps)]; robot = f["especie"] == "robot" and bool(pinta)
    if robot: f["colores"]["principal"] = pinta[0]; fijo = [x for x in fijo if _PARTES.get(x) != "cuerpo"]      # a un robot se le puede dar otra mano de pintura
    if not _ropero(f, frase, avisos) and not robot: raise ValueError("no entiendo qué ponerle: di una prenda (camiseta, jersey, vestido, peto, pantalón, falda, chaqueta, chaleco, abrigo, impermeable, bata, delantal, capa, gorro, gorra, casco, sombrero, corona, boina, lazo, flor, pañuelo, bufanda, corbata, pajarita, mochila, gafas), los zapatos, el pelo, un oficio («de bombero») o el tiempo que hace («para la lluvia»)")
    _decente(f)
    if fijo: avisos.append(f"{', '.join(dict.fromkeys(fijo))}: eso no es ropa, y no se cambia: es lo que hace que sea {ficha.get('nombre') or 'quien es'}")
    return f, avisos


# ---------------------------------------------------------------- hacer uno
# la cara redonda del todo la tienen casi todos los personajes conocidos: aquí o es más ancha que alta o más alta que ancha (medido el 31-12-2026 con parecido.py)
_CARA_DE = {"tulipan": lambda R: {"ancho": round(R.uniform(1.05, 1.10), 2), "alto": round(R.uniform(0.93, 0.98), 2)}, "almendra": lambda R: {"ancho": round(R.uniform(0.88, 0.94), 2), "alto": round(R.uniform(1.02, 1.07), 2)},
            "bellota": lambda R: {"ancho": round(R.uniform(0.92, 0.96), 2), "alto": round(R.uniform(1.02, 1.06), 2)}}


def _persona(R: random.Random, sexo: str, edad: str, frase: str) -> dict:
    """Alguien, antes de lo que pida la frase: su cuerpo, su cara, su pelo y ropa de diario. Con la misma semilla, siempre el mismo."""
    t = _llano(frase); crio = edad == "nino"; gordo, flaco = bool(re.search(r"\b(?:gord|rechonch|regordet|barrigon|robust|redond)", t)), bool(re.search(r"\b(?:flac|delgad|esbelt|larguiruch)", t))
    piel = R.choice(_TONOS); oscuro = claridad(piel) < 0.12
    pelo = R.choice(("#e9e4f2", "#e9e4f2", "#b7a3cf", "#aaa4b4")) if edad == "mayor" else R.choice(("#2a2236", "#3a2430", "#4a2f22") if oscuro else ("#2a2236", "#6b4028", "#c8502a", "#e9b949", "#3a2430", "#8a4a2a"))
    corte = {"mujer": ("largo", "coletas", "rizos", "rodete", "petalos", "corto"), "hombre": ("corto", "hojas", "rizos", "corto")}[sexo]; corte = ("patillas", "corto") if edad == "mayor" and sexo == "hombre" else ("rodete", "corto", "rizos") if edad == "mayor" else corte
    tipo = R.choice(corte); cab = R.choice(("tulipan", "almendra")) if crio else "bellota" if gordo else R.choice(("almendra", "almendra", "tulipan", "bellota")); cue = "brote" if crio else "bellota" if gordo or edad == "mayor" and R.random() < 0.4 else "tallo"
    f = {"especie": "persona", "talla": round({"nino": 1.12, "joven": 1.34, "mayor": 1.36}.get(edad, 1.42) * R.uniform(0.96, 1.04), 2), "cabeza": {"forma": cab, "tamano": round(R.uniform(0.97, 1.05), 2), **_CARA_DE[cab](R), "color": "piel"},
         "hocico": {"tipo": "narizota" if cab == "bellota" and sexo == "hombre" else "naricilla"}, "orejas": {"tipo": "ninguna" if tipo in ("largo", "petalos", "rizos") else "humanas"}, "pelo": {"tipo": tipo, **({"goma": "goma"} if tipo == "coletas" else {})}, "copete": {"tipo": "ninguno"},
         "cuerpo": {"forma": cue, "color": "piel", "ancho": 1.12 if gordo and cue == "brote" else 0.88 if flaco else round(R.uniform(0.96, 1.05), 2)}, "brazos": {"tipo": "manopla", "colores": ["piel", "piel"]}, "piernas": {"pie": "zapato", "colores": ["pies", "pies"], "largo": round(R.uniform(0.94, 1.08), 2)}, "cola": {"tipo": "ninguna"},
         "marcas": [], "prendas": [], "ropa": {}, "ojos": {"forma": R.choice(("canica", "canica", "almendra", "gajo")), "tamano": 1.0, **({"pestanas": True} if sexo == "mujer" else {})}, "cejas": {"grueso": 1.5} if sexo == "hombre" and not crio else {}}
    ojos = ("#6b4028", "#8a5a3c", "#4b3579") if oscuro else ("#6b4028", "#3f7fb0", "#4f8f5a", "#8a5a3c", "#7458ab")
    f["colores"] = {"piel": piel, "nariz": mezcla(piel, "#d8402f", 0.22 if f["hocico"]["tipo"] == "narizota" else 0.10), "rubor": mezcla(piel, "#e2402f", 0.42), "pelo": pelo, "bigote": pelo, "ceja": pelo if claridad(pelo) < 0.35 or edad == "mayor" else mezcla(pelo, "#4a2536", 0.45), "iris": R.choice(ojos), "pies": COLORES[R.choice(("ciruela", "marron", "granate", "ambar", "marino"))], "goma": COLORES["turquesa"], "boton": COLORES["crema"], "hilo": "#ffe3ae"}
    if edad == "mayor" and sexo == "hombre" and R.random() < 0.5: f["marcas"].append({"tipo": "bigote", "tamano": 0.8})
    diario = {"mujer": ("vestido", "peto", "camiseta, falda", "jersey, pantalon", "camiseta a rayas, pantalon", "cardigan, camiseta, pantalon"), "hombre": ("camiseta, pantalon", "peto", "jersey, pantalon", "camiseta a rayas, pantalon corto", "chaleco, camiseta de manga larga, pantalon", "chaqueta, camiseta, pantalon")}[sexo]
    f["semilla"] = R.randrange(10000); _ropero_de(f, R.choice(diario), []); return f


def _robot(R: random.Random, pedidos: list[str]) -> dict:
    """Una vaina con antena: cambian los colores, las luces del pecho, las orejas y la antena."""
    pri = pedidos[0] if pedidos else COLORES[R.choice(("celeste", "amarillo", "salmon", "lila", "naranja", "turquesa", "rosa"))]

    def otro(de, de_que, m):
        c = [COLORES[k] for k in de if all(lejos(COLORES[k], x) > m for x in de_que)]; return R.choice(c) if c else max((COLORES[k] for k in de), key=lambda h: min(lejos(h, x) for x in de_que))
    seg = pedidos[1] if len(pedidos) > 1 else otro(("uva", "ciruela", "petroleo", "marino"), [pri], 34); ace = pedidos[2] if len(pedidos) > 2 else otro(VIVOS, [pri, seg], 32); ac2 = otro(VIVOS, [pri, seg, ace], 28); cara = mezcla(pri, "#fffaf0", 0.78)
    return {"especie": "robot", "talla": round(R.uniform(0.95, 1.25), 2), "cabeza": {"forma": "guisante", "tamano": round(R.uniform(0.96, 1.06), 2), "ancho": round(R.uniform(0.90, 1.06), 2), "alto": round(R.uniform(0.95, 1.12), 2), "color": "claro"}, "hocico": {"tipo": "boca"}, "orejas": {"tipo": R.choice(("cascos", "cascos", "ninguna"))},
            "copete": {"tipo": "antena", "punta": R.choice(("bola", "flor")), "largo": round(R.uniform(0.8, 1.15), 2)}, "cuerpo": {"forma": "vaina", "color": "oscuro", "ancho": round(R.uniform(0.92, 1.1), 2), "vaina": R.choice(({"semillas": 2}, {"semillas": 1}, {"dentro": "claro", "ancho": 0.5}))},
            "brazos": {"tipo": "manopla", "colores": ["acento", "acento"], "mano": 1.1}, "piernas": {"pie": "zapato", "colores": ["pies", "pies"], "pie_tamano": round(R.uniform(1.0, 1.2), 2)}, "cola": {"tipo": "ninguna"}, "marcas": [{"tipo": "capucha"}], "prendas": [], "ropa": {}, "ojos": {"forma": R.choice(("gajo", "canica", "almendra")), "tamano": 1.0, "pieza": True, "sube": 0}, "cejas": {"largo": 0.52, "sube": 0.004},
            "colores": {"principal": pri, "segundo": seg, "claro": cara, "oscuro": seg, "acento": ace, "acento2": ac2, "pies": ace, "parpado": mezcla(pri, "#fffaf0", 0.25), "iris": otro(("violeta", "turquesa", "ambar", "celeste", "marron"), [cara, pri], 30), "rubor": COLORES["salmon"], "ceja": seg if claridad(seg) < 0.2 else COLORES["ciruela"], "boton": COLORES["crema"], "hilo": "#fff0cf"}}


# de qué color es un animal del que no se dice: con ropa puesta, uno menta no se sabía qué era
_NATURAL = {"gato": "gris ambar canela", "perro": "canela marron ambar", "zorro": "naranja", "lobo": "gris", "mapache": "gris", "oso": "marron canela", "cerdo": "rosa salmon", "ardilla": "canela naranja", "raton": "gris lila", "conejo": "canela gris rosa", "mono": "marron canela", "leon": "ambar",
            "burro": "gris", "caballo": "marron canela", "vaca": "crema marron", "oveja": "crema rosa gris", "buho": "marron canela", "gallina": "crema naranja rojo", "pato": "amarillo crema", "pinguino": "marino uva"}


def pelajes(especie: str, semilla: int) -> list[str]:
    """Los colores que se le pueden probar a un animal que sale parecido a alguien: primero los suyos, y luego los vivos de la casa, cada uno en su orden."""
    suyos = _NATURAL.get(especie, "").split(); return suyos + random.Random(semilla).sample([c for c in VIVOS if c not in suyos], 8)


def _animal(R: random.Random, especie: str, pedidos: list[str]) -> dict:
    """Uno de los de frase.py, liso: el mismo animal, con manoplas y zapatos, para que la ropa le caiga como a los demás. La cara de corazón y las orejas de hoja no
    salen en ningún otro: son de Hojarasco, y un zorro cualquiera se confundía con él."""
    f = _de_base(especie, R, _paleta(R, pedidos, especie), set()); C = f["colores"]; ala = f["brazos"]["tipo"] == "pluma"; C["pies"] = C["acento"] if ala else C["oscuro"]
    f["cuerpo"] = {"forma": "bellota" if especie in ("oso", "cerdo", "vaca", "leon", "burro", "caballo") else "cachorro", "color": "principal"}
    if not ala: f["brazos"] = {"tipo": "manopla", "colores": ["oscuro", "oscuro"]}; f["piernas"] = {"pie": "zapato", "colores": ["pies", "pies"], "pie_tamano": 0.95}
    f["marcas"] = [m for m in f["marcas"] if m["tipo"] not in ("barriga", "remiendo")]; f["cuerpo"]["vaina"] = {"dentro": "claro", "ancho": 0.56, "alto": 0.80}
    if especie == "zorro": f["cola"] = {"tipo": "brocha", "punta": "claro"}
    if especie == "oveja": f |= {"pelo": {"tipo": "rizos"}, "copete": {"tipo": "ninguno"}, "cabeza": {"forma": "huevo", "tamano": 1.0}, "hocico": {"tipo": "corto", "color": "claro"}, "orejas": {"tipo": "caidas", "largo": 0.6}, "cuerpo": {"forma": "bellota", "color": "pelo"}, "brazos": {"tipo": "manopla", "colores": ["pelo", "principal"]}, "cola": {"tipo": "corta", "largo": 0.5, "color": "pelo"}}; C |= {"pelo": C["principal"], "principal": COLORES["canela" if claridad(C["principal"]) > 0.45 else "crema"]}; C["claro"] = mezcla(C["principal"], "#fff3dc", 0.55)      # la lana es su pelo: la cara, de otro color
    f["ropa"] = {}; f["talla"] = round(f["talla"] * 1.02, 2); return f


def _de_otro_modo(f: dict, otra: dict) -> None:
    """Lo que `herramientas/munecos.py` le cambia a uno que salía parecido a alguien. Va antes que la frase: lo que ella pide manda."""
    if otra.get("iris"): f["colores"]["iris"] = otra["iris"]
    if otra.get("cabeza"): f["cabeza"]["forma"] = otra["cabeza"]
    if otra.get("claro") and "principal" in f["colores"]: f["colores"]["claro"] = mezcla(f["colores"]["principal"], "#ffe2b4", otra["claro"])
    if otra.get("ancha"): f["cabeza"]["ancho"], f["cabeza"]["alto"] = otra["ancha"], round(2.00 - otra["ancha"], 2)
    if otra.get("pelo") and f["especie"] == "persona": f["pelo"] = {"tipo": otra["pelo"], **({"goma": "goma"} if otra["pelo"] == "coletas" else {})}; f["orejas"] = {"tipo": "ninguna" if otra["pelo"] in ("largo", "petalos", "rizos") else "humanas"}
    if otra.get("ropa") and f["especie"] == "persona": _ropero_de(f, otra["ropa"], [])
    if "antifaz" in (otra.get("sin") or ()): f["marcas"] = [m for m in f["marcas"] if m["tipo"] != "antifaz"]
    if otra.get("robot") and f["especie"] == "robot":       # la vaina abierta con sus luces y la antena son de Guisandra
        f["cuerpo"]["vaina"] = {"dentro": "claro", "ancho": 0.5}
        if otra["robot"] == "sin antena": f["copete"] = {"tipo": "ninguno"}
    if otra.get("tinte"): f["colores"] |= {"pelo": otra["tinte"], "bigote": otra["tinte"], "ceja": mezcla(otra["tinte"], "#4a2536", 0.4)}


def _cuerpo(f: dict, frase: str, avisos: list[str]) -> bool:
    """La piel, los ojos, la cara y el tamaño que diga la frase. True si decía algo."""
    C, t, hizo, persona = f["colores"], _llano(frase), False, f["especie"] == "persona"
    for parte, ps, como in _trozos(frase):
        cs, w = _colores_en(ps), " ".join(ps)
        if parte == "piel" and persona and (h := _tinte(ps, _PIELES)): C |= {"piel": h, "nariz": mezcla(h, "#d8402f", 0.22 if f["hocico"]["tipo"] == "narizota" else 0.10), "rubor": mezcla(h, "#e2402f", 0.42)}; hizo = True
        elif parte == "ojos":
            if cs: C["iris"] = cs[0]; hizo = True
            for q, r in (("almendra", r"almendr|rasgad"), ("gajo", r"caid|dormid|sonolient|cansad"), ("canica", r"redond")):
                if re.search(r, w): f["ojos"]["forma"] = q; hizo = True
            if re.search(r"\b(?:grand|enorm)", w): f["ojos"]["tamano"] = 1.12; hizo = True
            elif re.search(r"\b(?:pequen|chic)", w): f["ojos"]["tamano"] = 0.90; hizo = True
        elif parte == "nariz":
            if persona and re.search(r"grand|gord|redond|enorm", w): f["hocico"] = {"tipo": "narizota"}; hizo = True
            elif persona and re.search(r"pequen|chic|chat", w): f["hocico"] = {"tipo": "naricilla"}; hizo = True
            if cs: C["nariz"] = cs[0]; hizo = True
        elif parte == "cejas": f["cejas"] |= {"grueso": 1.8} if re.search(r"gruesa|poblada|grande", w) else {}; C["ceja"] = _tinte(ps, _TINTES) or C["ceja"]; hizo = True
        elif parte == "mejillas" and cs: C["rubor"] = cs[0]; hizo = True
        elif parte == "cuerpo" and cs and not persona: C["principal"] = cs[0]; hizo = True
        elif parte == "antena" and f["especie"] == "robot": f["copete"] = {"tipo": "ninguno"} if "sin" in ps else {**f["copete"], "tipo": "antena"}; C["acento2"] = cs[0] if cs else C["acento2"]; hizo = True
        elif parte == "semillas" and f["especie"] == "robot": n = re.search(r"\b(una?|dos|tres|cuatro|[1-4])\s+" + como, t); f["cuerpo"]["vaina"] = {"semillas": {"un": 1, "una": 1, "1": 1, "dos": 2, "2": 2, "cuatro": 4, "4": 4}.get(n[1] if n else "", 3)}; C["acento2"] = cs[0] if cs else C["acento2"]; hizo = True
        elif parte == "orejas" and not persona and cs: C["oreja"] = cs[0]; f["orejas"]["color"] = "oreja"; hizo = True
        elif parte == "cola" and not persona and "sin" in ps: f["cola"] = {"tipo": "ninguna"}; hizo = True
        elif not parte and persona:                                                                  # «una niña rubia», «un hombre moreno»: aquí, el pelo o la piel
            for p in ps:
                if re.match(r"rubi|pelirroj|canos|castan", p): _pelo(f, [p], avisos); hizo = True
                elif re.match(r"moren|negr[oa]$|trigu|palid", p) and not (ps and ps[0] in _ROPA): h = next(v for k, v in _PIELES.items() if p.startswith(k)); C |= {"piel": h, "nariz": mezcla(h, "#d8402f", 0.12), "rubor": mezcla(h, "#e2402f", 0.42)}; hizo = True
                elif re.match(r"calv[oa]|pelon", p): _pelo(f, [p], avisos); hizo = True
    if "pestanas" in t: f["ojos"]["pestanas"] = "sin pestanas" not in t; hizo = True
    suelto = " ".join(p for parte, ps, _ in _trozos(frase) if not parte for p in ps); k = 1.0
    if re.search(r"\b(?:muy alt|altisim)", suelto): k = 1.14
    elif re.search(r"\balt[oa]\b", suelto): k = 1.08
    elif re.search(r"\b(?:bajit|bajo|baja|pequen|chiquit|diminut)", suelto): k = 0.90
    if k != 1: f["talla"] = round(min(1.6, max(0.6, f["talla"] * k)), 2); f["piernas"]["largo"] = round(min(1.2, max(0.8, f["piernas"].get("largo", 1) * (1 + (k - 1) * 0.6))), 2); hizo = True
    return hizo


def de_frase(frase: str, semilla: int = 1, nombre: str = "", otra: dict | None = None, animal: tuple[str, str, str] = ("", "", "")) -> tuple[dict, list[str]]:
    """La ficha entera de uno nuevo. `animal`: lo que ha leído frase.especie_de, si es uno. La misma frase con la misma semilla da siempre el mismo."""
    avisos: list[str] = []; t = _llano(frase); especie, sexo_a, dicha = animal; que, palabra = que_es(frase, dicha); que = que or "animal"
    R = random.Random(f"{semilla}:{que}:{especie}"); art = re.search(r"\b(un|una|el|la)\b", t); fem = bool(art and art[1] in ("una", "la"))
    s, edad = (_GENTE.get(palabra, " adulto").split(" ") + [""])[:2]; sexo = s or sexo_a or ("mujer" if fem else "hombre" if art or que != "persona" else R.choice(("mujer", "hombre")))
    if re.search(r"\b(?:ella|hembra)\b", t): sexo = "mujer"
    edad = "mayor" if re.search(r"\b(?:viej|ancian|abuel|mayor|jubilad)", t) else "nino" if re.search(r"\b(?:nin[oa]|bebe|cachorr\w*|nen[ea]|crio|cria)\b", t) else "joven" if re.search(r"\b(?:joven|adolescente|chic[oa]|muchach[oa])\b", t) else edad or "adulto"
    pedidos = [c for parte, ps, _ in _trozos(frase) if not parte for c in _colores_en([p for p in ps if p not in ("naranja",) or que != "persona"])]
    f = _persona(R, sexo, edad, frase) if que == "persona" else _robot(R, pedidos) if que == "robot" else _animal(R, especie or "zorro", pedidos or [COLORES[(otra or {}).get("pelaje") or R.choice(_NATURAL.get(especie, "ambar turquesa salmon violeta").split())]])
    f |= {"semilla": semilla, "acabado": "liso"}; _de_otro_modo(f, otra or {}); _cuerpo(f, frase, avisos)
    dichas = {_ROPA[como][0] for parte, _, como in _trozos(frase) if parte == "ropa"}; dichas |= {"arriba", "abajo"} if re.search(r"\b(?:traje|smoking|esmoquin)\b", t) else set()
    if dichas & {"arriba", "encima"}: f["ropa"].pop("encima", None)                                      # la chaqueta que llevaba por llevar algo no tapa la camiseta que se ha pedido
    _ropero(f, frase, avisos); _decente(f)
    if not _conjunto(t):                                                                                # y lo que nadie ha pedido no va del color de lo pedido
        for k in {"arriba", "abajo"} - dichas & set(f["ropa"]) if dichas else (): f["colores"][k] = _elige_color(f, k, f["ropa"][k]["tipo"])
    for q, c in (otra or {}).get("vira", {}).items():                                                    # el único cambio que toca lo pedido, y se dice
        if q in f["ropa"]: avisos.append(virado(f, q, c)[1]); f["colores"][q] = c
    dicho = next((p.lower() for p in re.findall(r"\w+", frase) if llano(p).strip() == (palabra if que != "animal" else dicha)), "") or {"persona": "persona", "robot": "robot"}.get(que, especie)
    if que == "persona" and palabra not in _GENTE and not _conjunto(t) and not dichas: avisos.append(f"no sé cómo va vestido un «{dicho}»: lleva ropa de diario. Dile qué ponerse")
    no_hay = [p for p in re.findall(r"\w+", frase.lower()) if llano(p).strip() in _SIN_PIEZA]
    if no_hay: avisos.append(f"no sé ponerle: {', '.join(dict.fromkeys(no_hay))}. Lo que se lleva en la mano es un objeto de la escena")
    d = " ".join(frase.split())[:400]
    return {"id": "", "nombre": nombre or R.choice(NOMBRES[sexo]), "sexo": sexo, "edad": edad, "signo": "", "dicho": dicho, "descripcion": d[:1].upper() + d[1:], "caracter": "", "humor": "", "nunca": "", "frases": [], **_caracter(frase), "voces": {}, "vestuario": {}, **f}, avisos


def corrige(ficha: dict, frase: str) -> tuple[dict, list[str]]:
    """Cualquier cambio, en uno que aún no se ha guardado: también la cara y el cuerpo. ValueError si no se entiende nada."""
    f, avisos = copy.deepcopy(ficha), []; hizo = _cuerpo(f, frase, avisos)
    suelto = [c for parte, ps, _ in _trozos(frase) if not parte for c in _colores_en(ps)]
    if suelto and f["especie"] != "persona": f["colores"]["principal"] = suelto[0]; hizo = True
    if not _ropero(f, frase, avisos) and not hizo: raise ValueError("no entiendo qué cambiarle: di una prenda, el pelo, la piel, los ojos, un color o un tamaño")
    _decente(f); return f, avisos
