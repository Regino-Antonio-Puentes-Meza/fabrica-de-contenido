"""De una frase a la ficha de un muñeco: «un zorro curioso, naranja y blanco, con ojos ámbar y un pañuelo verde».

    ficha, avisos = de_frase("un zorro curioso, naranja y blanco, con ojos ámbar", semilla=4)
    ficha, avisos = corrige(ficha, "las orejas más largas; sin pañuelo; los ojos verdes")     # cambiar uno ya hecho

Aquí no hay personajes, hay palabras: `ESPECIES` dice con qué piezas de piezas.py se hace cada animal (varias opciones: elige la semilla), y lo demás de la
frase manda sobre eso: colores (del cuerpo o de una parte), tamaños, prendas, orejas, ojos y carácter. Lo que no se entiende se dice en `avisos`; lo que no
se pide se completa con la paleta de la casa. Un animal nuevo es una línea en `ESPECIES`; no hace falta tocar nada más.

Las piezas que cuentan quién es uno de los de la fábrica (el catalejo, la exclamación, las comillas, el edredón, la cola de vestido, el abanico) no
salen nunca aquí: son su firma (docs/PLAN-PERSONAJES.md § 4). La gente, los robots y los animales con ropa son de los de «Semillas» y los lee frase_semillas.py; quién es de cuáles lo decide `de_que`.
No pide numpy: solo escribe la ficha; el volumen lo hace modela.py.
"""
from __future__ import annotations

import random
import re
import unicodedata

# el fieltro de la casa: saturado, y nada de negro ni blanco puros, que en tela no existen
COLORES = {"rojo": "#d8402f", "granate": "#8e2340", "fucsia": "#c42f6b", "rosa": "#ee8fb0", "salmon": "#f0665a", "naranja": "#ee7524", "ambar": "#f2a22b", "amarillo": "#f4c93a", "lima": "#b2c044", "verde": "#5da046",
           "oliva": "#7d8a35", "menta": "#6fcdb4", "turquesa": "#2fae93", "petroleo": "#177e86", "celeste": "#58a8e4", "azul": "#3f72c4", "marino": "#2b3566", "violeta": "#7458ab", "lila": "#b39adf", "uva": "#4b3579", "ciruela": "#4a2536",
           "marron": "#8a5a3c", "canela": "#c98a4b", "crema": "#fbecd0", "blanco": "#f7f1e6", "gris": "#928d99", "negro": "#35304a"}
_DICHO = {"coral": "salmon", "carmesi": "granate", "vino": "granate", "burdeos": "granate", "magenta": "fucsia", "rosado": "rosa", "mostaza": "ambar", "dorado": "ambar", "miel": "ambar", "limon": "lima", "aguamarina": "turquesa", "cian": "celeste",
          "morado": "violeta", "purpura": "violeta", "lavanda": "lila", "cafe": "marron", "castano": "marron", "chocolate": "marron", "pardo": "marron", "beige": "crema", "marfil": "crema", "plateado": "gris"}
_TIRA = {"azulad": "azul", "verdos": "verde", "rojiz": "rojo", "amarillent": "amarillo", "anaranjad": "naranja", "grisace": "gris", "violace": "violeta", "rosace": "rosa", "parduzc": "marron"}
OSCUROS, CLAROS = ("ciruela", "uva", "marino", "granate", "petroleo"), ("crema", "blanco")
VIVOS = ("rojo", "fucsia", "naranja", "ambar", "lima", "turquesa", "celeste", "violeta", "salmon", "menta", "amarillo", "petroleo")

# de qué se hace cada animal. Una tupla son opciones: elige la semilla. `dice`: cómo se le puede llamar (en masculino y en femenino, si cambia)
_MAMIFERO = {"brazos": "dedos", "pies": "pata", "cuerpo": "gota", "copete": "ninguno"}
_CASCO = {"brazos": "dedos", "pies": "pezuna", "cuerpo": "barril", "cabeza": "pera", "hocico": "largo", "cola": "mechon", "talla": 1.18}
_AVE = {"brazos": "pluma", "pies": "garra", "cuerpo": ("ese", "barril"), "orejas": "ninguna", "cola": "plumitas", "copete": "penacho", "cabeza": "semilla", "hocico": "gancho"}
ESPECIES = {
    "gato": {**_MAMIFERO, "dice": "gato/gata gatito/gatita felino/felina michi", "cabeza": "guijarro", "hocico": "corto", "orejas": "punta", "cola": "larga"},
    "perro": {**_MAMIFERO, "dice": "perro/perra perrito/perrita cachorro/cachorra", "cabeza": "semilla", "hocico": "medio", "orejas": ("caidas", "dispares"), "cola": "corta", "cuerpo": ("compacto", "gota")},
    "zorro": {**_MAMIFERO, "dice": "zorro/zorra zorrito/zorrita", "cabeza": "guijarro", "hocico": "punta", "orejas": "punta", "cola": ("corta", 1.45), "marcas": ("antifaz",)},
    "lobo": {**_MAMIFERO, "dice": "lobo/loba lobito/lobita coyote", "cabeza": "semilla", "hocico": "punta", "orejas": "punta", "cola": ("corta", 1.25), "marcas": ("antifaz",), "talla": 1.12},
    "mapache": {**_MAMIFERO, "dice": "mapache", "cabeza": "guijarro", "hocico": "punta", "orejas": "redondas", "cola": ("corta", 1.4), "marcas": ("antifaz",), "cuerpo": ("compacto", "gota")},
    "oso": {**_MAMIFERO, "dice": "oso/osa osito/osita panda", "cabeza": "semilla", "hocico": "medio", "orejas": "redondas", "cola": ("corta", 0.5), "cuerpo": "barril", "talla": 1.22},
    "cerdo": {**_MAMIFERO, "dice": "cerdo/cerda cerdito/cerdita chancho/chancha puerco/puerca cochino/cochina jabali", "cabeza": "semilla", "hocico": "largo", "orejas": ("punta", 0.55), "cola": ("corta", 0.4), "cuerpo": "barril", "pies": "pezuna", "talla": 1.05},
    "ardilla": {**_MAMIFERO, "dice": "ardilla ardillita", "cabeza": "huevo", "hocico": "corto", "orejas": ("punta", 0.6), "cola": ("corta", 1.6), "talla": 0.82},
    "raton": {**_MAMIFERO, "dice": "raton/ratona ratoncito/ratoncita rata", "cabeza": "huevo", "hocico": "punta", "orejas": ("redondas", 1.6), "cola": "larga", "talla": 0.76},
    "conejo": {**_MAMIFERO, "dice": "conejo/coneja conejito/conejita liebre", "cabeza": "semilla", "hocico": "corto", "orejas": ("largas", 1.0, 0.35), "cola": ("corta", 0.45)},
    "mono": {**_MAMIFERO, "dice": "mono/mona monito/monita chango/changa simio", "cabeza": "semilla", "hocico": "medio", "orejas": "redondas", "cola": "larga", "marcas": ("mejillas",), "brazo_largo": 1.2},
    "leon": {**_MAMIFERO, "dice": "leon/leona leoncito", "cabeza": "semilla", "hocico": "medio", "orejas": "redondas", "copete": "tupe", "cola": "mechon", "cuerpo": "barril", "talla": 1.2},
    "burro": {**_CASCO, "dice": "burro/burra burrito/burrita asno/asna mula", "orejas": "largas", "copete": "tupe"},
    "caballo": {**_CASCO, "dice": "caballo/yegua caballito potro/potra poni", "orejas": ("punta", 0.75), "copete": "tupe", "talla": 1.28},
    "vaca": {**_CASCO, "dice": "vaca vaquita ternero/ternera toro torito buey", "orejas": ("caidas", 0.75), "copete": "tupe", "marcas": ("remiendo",)},
    "oveja": {**_CASCO, "dice": "oveja ovejita cordero/cordera borrego/borrega llama alpaca", "cabeza": "huevo", "orejas": ("caidas", 0.7), "copete": "tupe", "cola": ("corta", 0.5), "talla": 1.0},
    "loro": {**_AVE, "dice": "loro/lora lorito/lorita perico/perica guacamayo/guacamaya papagayo cotorra tucan", "cabeza": "huevo", "marcas": ("mejillas",)},
    "buho": {**_AVE, "dice": "buho lechuza tecolote mochuelo", "marcas": ("mejillas",), "cuerpo": "barril", "talla": 0.95},
    "gallina": {**_AVE, "dice": "gallo/gallina pollo pollito/pollita pavo/pava", "cabeza": "huevo", "cuerpo": ("barril", "ese")},
    "pato": {**_AVE, "dice": "pato patito ganso/gansa oca cisne", "hocico": "ancho", "copete": ("penacho", "ninguno"), "cuerpo": ("barril", "compacto")},
    "pinguino": {**_AVE, "dice": "pinguino/pinguina", "cabeza": "huevo", "hocico": "ancho", "copete": "ninguno", "cuerpo": "barril", "panza": 1.24},
    "pajaro": {**_AVE, "dice": "pajaro/pajara pajarito/pajarita ave gorrion colibri canario", "hocico": ("gancho", "ancho"), "cuerpo": ("gota", "ese"), "talla": 0.85},
    "avegrande": {**_AVE, "dice": "avestruz emu nandu dodo pajarraco/pajarraca", "hocico": "ancho", "cuerpo": "bola", "talla": 1.16},
    "criatura": {**_MAMIFERO, "dice": "criatura monstruo/monstrua monstruito bicho bichito ser duende", "cabeza": ("semilla", "guijarro", "huevo"), "hocico": ("ninguno", "corto"), "orejas": ("redondas", "largas", "caidas"),
                 "copete": ("tupe", "penacho"), "cola": ("corta", "larga", "ninguna"), "cuerpo": ("gota", "compacto", "barril")},
}
# los que todavía no se saben hacer, con lo más parecido que sí: se hace eso, y se dice
_CASI = {"tigre": "gato", "tigresa": "gato", "pantera": "gato", "leopardo": "gato", "puma": "gato", "lince": "gato", "jaguar": "gato", "hiena": "lobo", "koala": "oso", "hipopotamo": "oso", "nutria": "raton", "castor": "raton", "topo": "raton", "hamster": "raton", "erizo": "raton",
         "canguro": "conejo", "cabra": "oveja", "cabrito": "oveja", "cebra": "caballo", "ciervo": "caballo", "alce": "caballo", "jirafa": "caballo", "camello": "burro", "aguila": "loro", "halcon": "loro", "flamenco": "pato", "pavo real": "loro",
         **dict.fromkeys(("dragon", "dragona", "dinosaurio", "elefante", "rinoceronte", "rana", "sapo", "tortuga", "cocodrilo", "serpiente", "lagarto", "iguana", "pez", "pulpo", "ballena", "delfin", "tiburon", "abeja", "mariposa", "hormiga", "arana", "caracol", "murcielago", "unicornio"), "criatura")}
_CON_TILDE = {"raton": "ratón", "leon": "león", "buho": "búho", "pinguino": "pingüino", "pajaro": "pájaro"}
# partes del cuerpo y prendas, como se dicen; el color o el tamaño que venga detrás es suyo
_PARTES = {"ojos": "ojos ojo iris mirada", "orejas": "orejas oreja", "nariz": "nariz", "pico": "pico", "hocico": "hocico morro trompa", "barriga": "barriga panza tripa pecho vientre", "manos": "manos mano guantes guante mitones alas ala",
           "pies": "patas pies pie calcetines botas medias pezunas garras", "cola": "cola rabo", "copete": "flequillo tupe melena crin cresta penacho copete pelo mechon lana", "cejas": "cejas ceja", "cuerpo": "cuerpo pelaje plumaje piel", "cabeza": "cabeza cara",
           "panuelo": "panuelo bufanda paliacate", "pajarita": "pajarita corbatin", "cuentas": "collar cuentas abalorios", "bandolera": "bandolera mochila bolso morral zurron", "volantes": "falda tutu volantes", "remiendo": "remiendo parche retal",
           "mejillas": "mejillas mofletes", "antifaz": "antifaz mascara"}
PRENDAS, MARCAS = ("panuelo", "pajarita", "cuentas", "bandolera", "volantes"), ("remiendo", "mejillas", "antifaz")
_MAS, _MENOS = "grande grandes enorme enormes grandote largo larga largos largas gordo gorda gordos gordas grueso gruesa gruesos gruesas ancho ancha alto alta", "pequeno pequena pequenos pequenas chico chica chicos chicas chiquito chiquita corto corta cortos cortas fino fina finos finas bajito bajita bajo baja diminuto diminuta"
_CARACTER = {"rapido": "energic entusiast nervios inquiet activ travies impuls alocad veloz aventur", "lento": "tranquil calmad perezos lent torpe ingenu soñolient sonolient tiern dulce timid pausad", "agudo": "timid tiern infantil chiquit nervios", "grave": "gruñon grunon serio seria fuerte rud imponente"}
NOMBRES = {"hombre": ("Retazo", "Hilván", "Pespunte", "Ovillo", "Carrete", "Dedal", "Pompón", "Corchete", "Dobladillo", "Festón", "Jaretón", "Zurcido"), "mujer": ("Madeja", "Borla", "Presilla", "Vainica", "Bastilla", "Puntada", "Hebra", "Entretela", "Jareta", "Costura")}


# ---------------------------------------------------------------- colores
def _rgb(h: str) -> list[int]: return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def mezcla(a: str, b: str, t: float) -> str: return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(_rgb(a), _rgb(b)))


def claridad(h: str) -> float: return sum(k * (x / 255) ** 2.2 for k, x in zip((0.2126, 0.7152, 0.0722), _rgb(h)))


def lejos(a: str, b: str) -> float:
    """A ojo, cuánto se distinguen dos fieltros (0, nada). La medida buena, la de comparar con otros personajes, es la de herramientas/parecido.py."""
    (r1, g1, b1), (r2, g2, b2) = _rgb(a), _rgb(b); m = (r1 + r2) / 2; return ((2 + m / 256) * (r1 - r2) ** 2 + 4 * (g1 - g2) ** 2 + (2 + (255 - m) / 256) * (b1 - b2) ** 2) ** 0.5 / 7.65


def pelajes(especie: str, semilla: int) -> list[str]:
    import frase_semillas
    return frase_semillas.pelajes(especie, semilla)


def cercanos(h: str, cuantos: int = 3) -> list[str]:
    """Los colores de la casa más parecidos a uno, sin ser el mismo a la vista."""
    return sorted((c for c in COLORES.values() if lejos(h, c) > 13), key=lambda c: lejos(h, c))[:cuantos]


# ---------------------------------------------------------------- leer
def llano(s) -> str:
    """Sin tildes ni mayúsculas, y «larguísimas» como «muy largas». El «moño» de medio continente es una pajarita, y sin su eñe sería un mono."""
    t = unicodedata.normalize("NFD", re.sub("moñ(o|ito)", "corbatin", str(s or "").lower()).replace("ñ", "n")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\bgrand[oa](s?)\b", r"grande\1", re.sub(r"\b([a-z]+?)u?isim([oa]s?)\b", r"muy \1\2", t))


def _color(p: str) -> str:
    """La palabra de un color, en cualquier género y número («rojas» → rojo), o «»."""
    for x in (p, p[:-1] if p.endswith("s") else p, p[:-2] if p.endswith("es") else p):
        for y in (x, x[:-1] + "o" if x.endswith("a") else x):
            if y in COLORES or y in _DICHO: return _DICHO.get(y, y)
    return ""


_ESPECIE = {}
for _k, _e in ESPECIES.items():
    for _p in _e["dice"].split():
        _m, _, _f = _p.partition("/"); _ESPECIE[_m] = (_k, "" if not _f else "hombre")
        if _f: _ESPECIE[_f] = (_k, "mujer")
_PARTE = {p: k for k, ps in _PARTES.items() for p in ps.split()}


def especie_de(frase: str) -> tuple[str, str, str]:
    """(la especie, su sexo si la palabra lo dice, la palabra tal como se dijo)."""
    t = llano(frase)
    if re.search(r"\b(ave|pajaro|pajara)\s+(muy\s+)?(grande|enorme|gigante|redond\w+)", t): return "avegrande", "mujer" if {"ave", "pajara"} & set(re.findall(r"[a-z]+", t)) else "", "ave grande"
    if re.match(r"\s*(una|la|esta)\s+(\w+\s+)?pata\b", t): return "pato", "mujer", "pata"                    # sola y al principio, es el animal y no lo de andar
    if re.search(r"\bpavo real\b", t): return "", "", ""
    for i, p in enumerate(ps := re.findall(r"[a-z]+", t)):
        if p in _CASI: return "", "", ""                                                                 # «un cocodrilo con pajarita» es un cocodrilo: se dice que no se sabe hacer
        q = p if p in _ESPECIE else p[:-1] if p.endswith("s") and p[:-1] in _ESPECIE else ""
        if q == "pajarita" and i > 1: continue                                                           # la del cuello, y no la hembra del pájaro
        if q: return *_ESPECIE[q], q
    return "", "", ""


def _tal_cual(frase: str, palabra: str) -> str:
    """La palabra con sus tildes, como se escribió («ratón», y no «raton»)."""
    return next((p.lower() for p in re.findall(r"\w+", frase) if llano(p).strip() == palabra), palabra)


def _trozos(frase: str):
    """La frase, en (parte, palabras): lo que se dice antes de nombrar ninguna parte es del cuerpo entero. Una coma o un punto y coma devuelve al cuerpo."""
    for clausula in re.split(r"[,;.:]|\bcon\b", llano(frase)):
        parte, dichas = "", []
        for p in re.findall(r"[a-z]+|\d+", clausula):
            if p in _PARTE and not (dichas and dichas[-1] == "de"): yield parte, dichas; parte, dichas = _PARTE[p], [p] + (["sin"] if {"sin", "ni"} & set(dichas[-2:]) else [])
            else: dichas.append(p)
        yield parte, dichas


def _colores_en(ps: list[str]) -> list[str]:
    """Los colores de unas palabras, con su «claro» u «oscuro». Dos seguidos son uno: en «verde lima» o «azul marino» manda el apellido."""
    r, justo = [], False
    for i, p in enumerate(ps):
        c = "" if p == "vino" and not justo else _color(p); t = next((v for k, v in _TIRA.items() if p.startswith(k)), "")      # «un gato que vino de lejos» no es granate
        if c and justo: r[-1] = COLORES[c]
        elif c: r.append(COLORES[c])
        elif t: r[-1:] = [mezcla(r[-1], COLORES[t], 0.40)] if justo else [*r[-1:], mezcla(COLORES[t], COLORES["gris"], 0.30)]
        justo = bool(c or t)
        if c or t: continue
        if r and p in ("claro", "clara", "claros", "claras", "pastel", "palido", "palida"): r[-1] = mezcla(r[-1], COLORES["crema"], 0.38)
        elif r and p in ("oscuro", "oscura", "oscuros", "oscuras"): r[-1] = mezcla(r[-1], "#241a34", 0.38)
    return r


# lo que más se pide y todavía no tiene pieza: se dice aunque no lleve un «con» delante
_SIN_PIEZA = set("""sombrero sombreros gorra gorro casco corona tiara diadema gafas lentes anteojos antifaz mascara capa camisa camiseta sudadera pantalon pantalones chaqueta abrigo chaleco
    vestido traje delantal zapatos zapatillas cinturon reloj baston espada varita paraguas guitarra cuernos antenas alas manchas rayas lunares pecas barba bigote bigotes escamas puas dientes colmillos caparazon joroba tatuaje""".split())


def _lo_que_no_hay(frase: str) -> list[str]:
    """Las cosas que se piden («con sombrero», «y unas gafas») y para las que no hay pieza: se dicen, que callarse es peor."""
    r, dicho, cuenta = [], {llano(p): p for p in re.findall(r"\w+", str(frase).lower())}, set(_MAS.split()) | set(_MENOS.split()) | {"muy", "mucho", "mucha", "muchos", "muchas", "poco", "un", "una", "unos", "unas", "el", "la", "los", "las", "su", "sus", "de", "y", "mas", "dos", "tres", "cara", "aire", "aspecto", "cierto", "cierta", "voz", "caracter", "humor", "ganas", "prisa", "miedo", "genio"}
    for trozo in re.split(r"[,;.:]", llano(frase)):
        for m in re.finditer(r"\bcon\s+((?:(?:un|una|unos|unas|el|la|los|las|su|sus|mucho|mucha|muchos|muchas)\s+)?)([a-z]+)|\by\s+(?:un|una|unos|unas)\s+([a-z]+)", trozo):
            p = m[2] or m[3]
            if p not in cuenta and p not in _PARTE and p not in _ESPECIE and not _color(p) and dicho.get(p, p) not in r: r.append(dicho.get(p, p))
        ps = re.findall(r"[a-z]+", trozo)
        r += [dicho.get(p, p) for k, p in enumerate(ps) if p in _SIN_PIEZA and p not in _PARTE and "sin" not in ps[max(0, k - 2):k] and dicho.get(p, p) not in r]
    return r


def _cuanto(ps: list[str]) -> float:
    """1 si no dice nada de tamaño; más o menos si lo dice («muy», «un poco» y «más» lo gradúan)."""
    s = 1 if any(p in _MAS.split() for p in ps) else -1 if any(p in _MENOS.split() for p in ps) else 0
    if not s: return 1.0
    if "menos" in ps: s = -s
    k = 0.5 if "poco" in ps else 1.6 if {"muy", "mucho", "enorme", "enormes", "diminuto", "diminuta"} & set(ps) else 1.0
    return 1 + 0.24 * s * k if s > 0 else max(0.5, 1 - 0.20 * k)


# ---------------------------------------------------------------- escribir
def _elige(R: random.Random, x):
    """Una pieza de las posibles, y su largo y su separación si los trae: `("corta", 1.45)`."""
    if isinstance(x, tuple) and len(x) > 1 and not isinstance(x[1], str): return x
    return (R.choice(x) if isinstance(x, tuple) else x,)


def _aclarado(h: str) -> str:
    """El claro de la casa, para la barriga y el hocico: su propio color, aclarado. Blancos o crema los llevan casi todos los personajes conocidos."""
    return mezcla(h, "#fffaf0", 0.66)


def _paleta(R: random.Random, pedidos: list[str], especie: str) -> dict:
    """La paleta entera a partir de lo que se pide: uno principal, un segundo que se le distinga, un acento y un claro para barriga y hocico."""
    blancos = [c for c in pedidos if min(lejos(c, COLORES[k]) for k in CLAROS) < 9]; resto = [c for c in pedidos if c not in blancos]
    if not resto and blancos: resto, blancos = blancos[:1], []                                       # «una oveja blanca»: el claro es ella
    pri = resto[0] if resto else COLORES[R.choice(VIVOS)]; claro = blancos[0] if blancos else _aclarado(pri)
    if lejos(pri, claro) < 22: claro = mezcla(pri, COLORES["marron"], 0.22)
    def otro(de, lejos_de, minimo):
        c = [COLORES[k] for k in de if all(lejos(COLORES[k], x) > minimo for x in lejos_de)]; return R.choice(c) if c else max((COLORES[k] for k in de), key=lambda h: min(lejos(h, x) for x in lejos_de))
    seg = resto[1] if len(resto) > 1 else otro(OSCUROS if claridad(pri) > 0.10 else VIVOS, [pri], 34)
    ace = resto[2] if len(resto) > 2 else otro(VIVOS, [pri, seg, claro], 30); ac2 = resto[3] if len(resto) > 3 else otro(VIVOS, [pri, seg, ace], 26)
    osc = min((pri, seg, COLORES["ciruela"]), key=claridad); osc = osc if claridad(osc) < 0.06 else COLORES["ciruela"]
    return {"principal": pri, "segundo": seg, "claro": claro, "acento": ace, "acento2": ac2, "oscuro": osc, "nariz": COLORES["ciruela"] if claridad(pri) > 0.05 else COLORES["salmon"],
            "iris": otro(("ambar", "celeste", "turquesa", "violeta", "marron", "lima"), [pri, claro], 30), "rubor": COLORES["salmon"] if lejos(pri, COLORES["salmon"]) > 18 else COLORES["rojo"], "ceja": osc if lejos(osc, pri) > 14 else mezcla(pri, "#241a34", 0.5),
            "hilo": "#ffe3ae", "hilo2": mezcla(pri, claro, 0.32)}


def _de_base(especie: str, R: random.Random, colores: dict, cosas: set[str]) -> dict:
    """El animal, sin nada de lo que la frase pida además. Lo torcido va siempre a la derecha de quien mira, en una oreja o en lo que lleve puesto."""
    e = ESPECIES[especie]; ala = e["brazos"] == "pluma"; o, *mas = _elige(R, e["orejas"]); q, *lq = _elige(R, e["cola"]); extremo = "segundo" if not ala else "acento"
    orejas = {"tipo": o, **({"largo": mas[0]} if mas else {}), **({"abre": mas[1]} if len(mas) > 1 else {}), **({"dentro": "claro"} if o in ("punta", "largas", "redondas") else {}), **({"color": "segundo"} if o in ("caidas", "dispares") else {})}
    if o == "punta": orejas["firma"] = "doblada"                                                     # la girada es de Catalejo
    hocico = {"tipo": _elige(R, e["hocico"])[0], "color": "acento" if ala else "claro"}
    if hocico["tipo"] == "gancho": hocico["punta"] = "segundo"
    copete = {"tipo": _elige(R, e["copete"])[0]}
    if copete["tipo"] == "tupe": copete |= {"color": "segundo", **({"crin": True} if especie in ("burro", "caballo", "leon") else {})}
    if copete["tipo"] == "penacho": copete["colores"] = ["segundo", "acento", "acento2"]
    cola = {"tipo": q, **({"largo": lq[0]} if lq else {}), **({"punta": "claro" if especie in ("zorro", "lobo", "conejo") else "segundo"} if q in ("larga", "corta", "mechon") and especie not in ("raton", "mono", "oso") else {}), **({"colores": ["segundo", "acento", "principal"]} if q == "plumitas" else {})}
    brazos = {"tipo": e["brazos"], "largo": e.get("brazo_largo", 1.0), "mano": round(R.uniform(1.0, 1.18), 2)}; brazos |= {"volante": "acento", "colores": ["segundo", "acento", "segundo"]} if ala else {"guante": round(R.uniform(0.58, 0.74), 2), "colores": [extremo, extremo]}
    piernas = {"pie": e["pies"], "colores": ["acento", "acento"] if ala else ["segundo", "segundo"], **({} if ala else {"calcetin": round(R.uniform(0.42, 0.64), 2)}), "pie_tamano": round(R.uniform(1.0, 1.2), 2)}
    barriga = [] if especie in ("loro", "avegrande") else [{"tipo": "barriga", **({"ancho": e["panza"], "alto": 1.12} if e.get("panza") else {})}]
    marcas = barriga + [{"tipo": m, "color": "acento" if m == "remiendo" else "claro"} for m in e.get("marcas", ()) if m != "barriga"]
    return {"especie": especie, "talla": e.get("talla", 1.0), "cabeza": {"forma": _elige(R, e["cabeza"])[0], "tamano": round(R.uniform(0.98, 1.07), 2)}, "hocico": hocico, "orejas": orejas, "copete": copete, "cuerpo": {"forma": _elige(R, e["cuerpo"])[0]}, "brazos": brazos, "piernas": piernas,
            "cola": cola, "marcas": marcas, "prendas": [], "ojos": {"forma": R.choice(("canica", "almendra", "gajo")), "tamano": 1.0}, "cejas": {}, "colores": colores}


def aplica(f: dict, frase: str, avisos: list[str] | None = None) -> dict:
    """Lo que la frase dice de cada parte, puesto en la ficha (la cambia y la devuelve)."""
    avisos = [] if avisos is None else avisos; C = f["colores"]; ala = f["brazos"]["tipo"] == "pluma"; hizo = False
    def propio(parte: str, hexa: str) -> str: C[parte] = hexa; return parte
    for parte, ps in _trozos(frase):
        cs, k, sin = _colores_en(ps), _cuanto(ps), "sin" in ps; w = " ".join(ps); hizo = hizo or bool(parte)
        if not parte: continue
        if parte == "ojos":
            if cs: C["iris"] = cs[0]
            if k != 1: f["ojos"]["tamano"] = round(min(1.16, max(0.84, f["ojos"].get("tamano", 1) * (1 + (k - 1) * 0.45))), 2)
            for q, r in (("almendra", r"almendr|rasgad"), ("gajo", r"caid|dormid|sonolient|cansad"), ("canica", r"redond")):
                if re.search(r, w): f["ojos"]["forma"] = q
            if "pestanas" in llano(frase): f["ojos"]["pestanas"] = True
        elif parte == "orejas":
            if ala: avisos.append("las aves no llevan orejas"); continue
            if sin: f["orejas"] = {"tipo": "ninguna"}; continue
            o = f["orejas"]
            for q, r in (("caidas", r"caid"), ("redondas", r"redond"), ("largas", r"\blarg[oa]s? de (burro|conejo)"), ("punta", r"punta|puntiagud"), ("dispares", r"distint|dispar|desigual")):
                if re.search(r, w): o = f["orejas"] = {**o, "tipo": q}; o.pop("abre", None)
            if re.search(r"doblad", w) and o["tipo"] == "punta": o["firma"] = "doblada"
            if k != 1: o["largo"] = round(min(1.9, max(0.5, o.get("largo", 1) * k)), 2)
            if cs: o["color"] = propio("oreja", cs[0])
        elif parte == "nariz" and cs: C["nariz"] = cs[0]
        elif parte in ("pico", "hocico"):
            if cs: f["hocico"]["color"] = propio("hocico", cs[0])
            if parte == "hocico" and re.search(r"larg|punt", w) and not ala: f["hocico"]["tipo"] = "punta"
            if parte == "pico" and not ala: avisos.append("el pico es de las aves")
            if ala and k != 1: f["hocico"]["tamano"] = round(min(1.25, max(0.68, 1 + (k - 1) * 1.4)), 2)
        elif parte == "barriga":
            if cs: C["barriga"] = cs[0]
            f["marcas"] = [m for m in f["marcas"] if m["tipo"] != "barriga"] + ([] if sin else [{"tipo": "barriga", **({"color": "barriga"} if cs else {})}])
        elif parte == "manos" and cs: f["brazos"]["colores"] = [propio("mano", cs[0]), propio("mano2", cs[1]) if len(cs) > 1 else "mano"] + (["mano"] if ala else [])
        elif parte == "pies":
            if sin: f["piernas"]["calcetin"] = 0.0; f["piernas"]["colores"] = ["principal", "principal"]
            if cs: f["piernas"]["colores"] = [propio("pie", cs[0]), propio("pie2", cs[1]) if len(cs) > 1 else "pie"]
            if k != 1: f["piernas"]["pie_tamano"] = round(min(1.7, max(0.8, f["piernas"].get("pie_tamano", 1) * k)), 2)
        elif parte == "cola":
            if sin: f["cola"] = {"tipo": "ninguna"}; continue
            if k != 1: f["cola"]["largo"] = round(min(1.7, max(0.4, f["cola"].get("largo", 1) * k)), 2)
            if cs: f["cola"] |= {"colores": [propio("cola", cs[0])]} if "colores" in f["cola"] else {"punta": propio("cola", cs[0])} if f["cola"].get("punta") else {"color": propio("cola", cs[0])}
        elif parte == "copete":
            if sin: f["copete"] = {"tipo": "ninguno"}; continue
            if f["copete"]["tipo"] == "ninguno" or re.search(r"flequillo|tupe|melena|crin|cresta|penacho", ps[0]): f["copete"] = {**({"tipo": "penacho", "colores": ["segundo", "acento", "acento2"]} if ala else {"tipo": "tupe", "color": "segundo"}), **{q: v for q, v in f["copete"].items() if q in ("largo", "crin")}}
            if k != 1: f["copete"]["largo"] = round(min(1.6, max(0.5, f["copete"].get("largo", 1) * k)), 2)
            if cs: f["copete"] |= {"colores": [propio(f"copete{i}", c) for i, c in enumerate(cs[:3])]} if f["copete"]["tipo"] == "penacho" else {"color": propio("copete0", cs[0])}
        elif parte == "cejas": f["cejas"] |= {**({"grueso": 1.7} if re.search(r"gruesa|poblada|grande", w) else {})}; C["ceja"] = cs[0] if cs else C["ceja"]
        elif parte in ("cuerpo", "cabeza"):
            if cs and parte == "cuerpo": C["principal"] = cs[0]
            elif cs: f["cabeza"]["color"] = propio("cabeza", cs[0])
            if k != 1 and parte == "cabeza": f["cabeza"]["tamano"] = round(min(1.16, max(0.92, f["cabeza"]["tamano"] * (1 + (k - 1) * 0.4))), 2)
        elif parte in PRENDAS:
            f["prendas"] = [p for p in f["prendas"] if p["tipo"] != parte]
            if not sin: f["prendas"].append({"tipo": parte, **({"colores": [propio(f"{parte}{i}", c) for i, c in enumerate(cs[:3])]} if parte in ("cuentas", "volantes") and cs else {"color": propio(parte, cs[0]) if cs else "acento"} if parte not in ("cuentas", "volantes") else {})})
        elif parte in MARCAS: f["marcas"] = [m for m in f["marcas"] if m["tipo"] != parte] + ([] if sin else [{"tipo": parte, "color": propio(parte, cs[0]) if cs else "acento" if parte == "remiendo" else "claro"}])
    # lo que se dice del animal entero
    suelto = " ".join(p for parte, ps in _trozos(frase) if not parte for p in ps); b = f["cuerpo"]
    if re.search(r"\b(gord|redond|rechonch|regordet|barrigon)", suelto): b["forma"] = "bola" if ala and f["especie"] in ("avegrande", "gallina", "pato", "buho") else "barril"; hizo = True
    if re.search(r"\b(flac|delgad|esbelt|larguiruch)", suelto): b["forma"] = "ese" if ala else "gota"; b["ancho"] = 0.86; hizo = True
    if re.search(r"\b(bajit|compact|chaparr|retac)", suelto): b["forma"] = "compacto"; hizo = True
    k = _cuanto([p for p in suelto.split() if p not in ("largo", "larga", "gordo", "gorda", "ancho", "ancha", "fino", "fina")])
    if k != 1: f["talla"] = round(min(1.5, max(0.6, f["talla"] * (1 + (k - 1) * 0.75))), 2); hizo = True
    if re.search(r"\bcejon|cejud", suelto): f["cejas"]["grueso"] = 1.7
    no_hay = _lo_que_no_hay(frase)
    if no_hay: avisos.append(f"no sé ponerle: {', '.join(no_hay)}. Lo que sí: pañuelo, pajarita, collar de cuentas, bandolera, falda de volantes, un remiendo, flequillo o cresta")
    f["_hizo"] = hizo
    return f


def _caracter(frase: str) -> dict:
    """De cómo es, con qué brío se mueve y cómo habla."""
    t = llano(frase); hay = lambda k: any(re.search(rf"\b{llano(p)}", t) for p in _CARACTER[k].split()); r, l = hay("rapido"), hay("lento")
    return {"brio": 1.12 if r and not l else 0.8 if l and not r else 0.95, "habla": {"velocidad": 1.18 if r and not l else 1.0 if l and not r else 1.08, "tono": 2.0 if hay("agudo") else -1.5 if hay("grave") else 0.0, "espera": 0.0}}


def _de_otro_modo(f: dict, otra: dict) -> None:
    """Lo que `herramientas/munecos.py` le cambia a uno que salía demasiado parecido a un personaje conocido: {iris, cabeza: otra forma, sin: [guantes,
    botas, crin, copete, caidas, barriga, pico, antifaz]}. Va antes que la frase, así que lo que ella pide manda."""
    sin = otra.get("sin") or ()
    if otra.get("iris"): f["colores"]["iris"] = otra["iris"]
    if otra.get("cabeza"): f["cabeza"]["forma"] = otra["cabeza"]
    if "guantes" in sin and f["brazos"].pop("guante", None): f["brazos"]["colores"] = ["principal", "principal"]
    if "botas" in sin and "calcetin" in f["piernas"]: f["piernas"] |= {"calcetin": 0.0, "colores": ["principal", "principal"]}
    if "crin" in sin: f["copete"].pop("crin", None)
    if "copete" in sin: f["copete"] = {"tipo": "ninguno"}
    if "pico" in sin: f["hocico"]["tamano"] = 0.72
    if "caidas" in sin: f["orejas"] = {"tipo": "punta", "largo": 0.9, "dentro": "claro", "firma": "doblada"}
    if "barriga" in sin or "antifaz" in sin: f["marcas"] = [m for m in f["marcas"] if m["tipo"] not in sin]


def de_que(frase: str, estilo: str = "") -> tuple[bool, str]:
    """(si sale liso, lo que haya que avisar). La gente, los robots y quien lleva ropa de quitar y poner son siempre de los de «Semillas»; un animal, de
    fieltro, si no se pide lo contrario: con `estilo` ("semillas" o "fieltro") o en la misma frase."""
    import frase_semillas as S
    especie, _, dicha = especie_de(frase); t = llano(frase)
    if S.que_es(frase, dicha)[0]: return True, "de fieltro solo hay animales y criaturas: sale liso, de los de «Semillas»" if estilo == "fieltro" else ""
    if not especie: return False, ""
    if estilo: return estilo == "semillas", ""
    if re.search(r"\bsemillas\b|\blis[oa]\b", t): return True, ""
    return (True, "lleva ropa de quitar y poner, así que sale liso, de los de «Semillas»: en fieltro no la hay") if S.lleva_ropa(frase) else (False, "")


def de_frase(frase: str, semilla: int = 1, nombre: str = "", otra: dict | None = None, estilo: str = "") -> tuple[dict, list[str]]:
    """La ficha entera de un muñeco nuevo. La misma frase con la misma semilla da siempre el mismo; con otra, otro de su especie. `estilo`: `de_que`."""
    liso, por_que = de_que(frase, estilo)
    if liso:
        import frase_semillas
        f, avisos = frase_semillas.de_frase(frase, semilla, nombre, otra, especie_de(frase)); return f, ([por_que] if por_que else []) + avisos
    avisos: list[str] = []; t = llano(frase); especie, sexo, dicha = especie_de(frase)
    if not especie:
        casi = next((p for p in _CASI if re.search(rf"\b{p}s?\b", t)), ""); especie = _CASI.get(casi, "criatura"); sale = f"lo más parecido, {_CON_TILDE.get(especie, especie)}" if especie != "criatura" else "una criatura inventada"
        avisos.append((f"todavía no sé hacer «{_tal_cual(frase, casi)}»" if casi else "no dice qué animal es, o no lo conozco") + f": sale {sale}" + ("" if casi and especie != "criatura" else " (sé hacer: " + ", ".join(_CON_TILDE.get(k, k) for k in ESPECIES if k not in ("criatura", "avegrande")) + ")")); dicha = casi and especie != "criatura" and especie or ""
    R = random.Random(f"{semilla}:{especie}"); cuerpo = [c for parte, ps in _trozos(frase) if not parte for c in _colores_en(ps)]
    f = _de_base(especie, R, _paleta(R, cuerpo, especie), set()); sexo = "mujer" if re.search(r"\b(ella|hembra|chica|nina|mujer|senora|abuela)\b", t) else "hombre" if re.search(r"\b(el es|macho|chico|nino|senor|abuelo)\b", t) else sexo or ("mujer" if (a := re.search(r"\b(un|una|el|la)\b", t)) and a[1] in ("una", "la") else "hombre")
    edad = "mayor" if re.search(r"\b(viej|ancian|abuel|mayor)", t) else "nino" if re.search(r"it[oa]$", dicha) or re.search(r"\b(cachorr\w*|bebe|nin[oa]|cria)\b", t) else "joven" if re.search(r"\bjoven", t) else "adulto"
    f = {"id": "", "nombre": nombre or R.choice(NOMBRES[sexo]), "sexo": sexo, "edad": edad, "signo": "", "semilla": semilla, "dicho": _CON_TILDE.get(_tal_cual(frase, dicha), _tal_cual(frase, dicha)) or "criatura", **f, "descripcion": (d := " ".join(frase.split())[:400])[:1].upper() + d[1:], "caracter": "", "humor": "", "nunca": "", "frases": [], **_caracter(frase), "voces": {}}
    if edad == "nino": f["talla"] = round(f["talla"] * 0.86, 2); f["cabeza"]["tamano"] = min(1.12, round(f["cabeza"]["tamano"] + 0.05, 2))      # un cachorro es bajito y cabezón
    _de_otro_modo(f, otra or {}); aplica(f, frase, avisos); f.pop("_hizo", None)
    if not f["prendas"] and not any(m["tipo"] == "remiendo" for m in f["marcas"]) and f["orejas"]["tipo"] != "punta": f["marcas"].append({"tipo": "remiendo", "color": "acento", "en": [0.07, -0.06]})      # algo cosido y torcido lleva siempre
    return f, avisos


def corrige(ficha: dict, frase: str) -> tuple[dict, list[str]]:
    """Un cambio dicho con palabras. ValueError si no se entiende nada."""
    if ficha.get("acabado") == "liso":
        import frase_semillas; return frase_semillas.corrige(ficha, frase)
    import copy
    f, avisos = copy.deepcopy(ficha), []; cuerpo = [c for parte, ps in _trozos(frase) if not parte for c in _colores_en(ps)]
    if cuerpo:
        c = f["colores"]
        if c["claro"] == _aclarado(c["principal"]): c["claro"] = _aclarado(cuerpo[0])                 # el claro sigue a su color, si no se pidió otro
        c["principal"] = cuerpo[0]; c["hilo2"] = mezcla(cuerpo[0], c["claro"], 0.32)
    if len(cuerpo) > 1: f["colores"]["segundo"] = cuerpo[1]
    aplica(f, frase, avisos)
    if not f.pop("_hizo") and not cuerpo: raise ValueError("no entiendo qué cambiarle: di una parte (ojos, orejas, cola, manos, pañuelo…), un color o un tamaño")
    return f, avisos
