"""De una frase a un trabajo: quién lo hace, con qué, sobre qué y qué deja. Sin Blender.

    lee("Regi cava un hoyo hondo en tierra húmeda, cansado, y deja el montón a su izquierda")
    lee({"verbo": "cavar", "forma": "zanja", "largo": 2, "material": "barro", "ritmo": "rápido"})
    lee("cava una zanja", {"material": "arena"})                  los campos mandan sobre la frase
    python motor/taller/estudio/trabajos.py "cava una zanja de dos metros en barro"      cómo se entiende esa frase, y lo que no se entiende

Un trabajo sale de combinar cuatro registros. Para añadir algo se añade una línea a uno de ellos; el movimiento, el hoyo y el montón no se tocan:

    VERBOS         qué se hace, y con qué palabras se dice
    HERRAMIENTAS   con qué: cuánto coge cada vez, a qué ritmo, qué objeto de la librería es
    MATERIALES     sobre qué: lo que abulta suelto, la pendiente con que se queda, si se pega, si hace polvo, de qué color es por dentro
    FORMAS         qué deja: su planta, sus medidas de serie y a cuál se refiere «de dos metros»

Lo que falta sale de lo demás (llueve: la tierra está húmeda; en la playa: arena) y de la semilla. Lo que no se entiende se avisa. Lo que se entiende y todavía
no se sabe hacer se cambia por lo más parecido, se avisa y queda en `pendientes`, que la escena apunta en la memoria de la fábrica."""
import re
import unicodedata

import numpy as np

import movimiento as MV

# Lo que abulta la tierra al sacarla y la pendiente con que se queda son de tablas publicadas: tierra común, 20–30 % más; arcilla, 20–40 %; arena y grava, 5–20 % (Engineering ToolBox y
# el Servicio Geológico Británico). Pendientes: arena seca 34°, mojada 45°, nieve 38°, grava machacada 45°, arcilla mojada 15° (las mismas tablas). Lo demás se ha ajustado mirando.
#   suelo     la superficie de clima.py que se ve antes de cavar        colores   recién abierta, y a medio metro de hondo
#   esponja   cuánto más abulta suelta                                  pendiente  grados con que se queda el montón · pared  los que aguanta un corte
#   dureza    0 a 1: lo que cuesta clavar                               pega  0 a 1: lo que se queda en la hoja y en las botas · polvo  0 a 1
#   terrones  0 a 1: de granos sueltos a bloques                        ensucia   lo que deja en quien cava (estados.py)
MATERIALES = {
    "tierra": dict(suelo="tierra", esponja=1.25, pendiente=36, pared=76, densidad=1250, dureza=0.62, pega=0.08, polvo=0.65, terrones=0.55, humedad=0.12, colores=("#6b4a31", "#7d5a3c"), ensucia={"polvo": 0.55, "barro": 0.12}),
    "tierra_humeda": dict(suelo="tierra", esponja=1.25, pendiente=39, pared=80, densidad=1400, dureza=0.48, pega=0.30, polvo=0.0, terrones=0.72, humedad=0.55, colores=("#4b3423", "#5d442e"), ensucia={"barro": 0.55}),
    "barro": dict(suelo="barro", esponja=1.18, pendiente=20, pared=52, densidad=1700, dureza=0.26, pega=0.90, polvo=0.0, terrones=0.80, humedad=0.95, colores=("#3e2b20", "#4a3427"), ensucia={"barro": 0.95, "mojado": 0.35}),
    "arena": dict(suelo="arena", esponja=1.12, pendiente=34, pared=36, densidad=1550, dureza=0.20, pega=0.0, polvo=0.22, terrones=0.04, humedad=0.05, colores=("#c2a071", "#a98a5e"), ensucia={"polvo": 0.35}),
    "arena_humeda": dict(suelo="arena", esponja=1.15, pendiente=43, pared=68, densidad=1800, dureza=0.28, pega=0.12, polvo=0.0, terrones=0.35, humedad=0.60, colores=("#8f7350", "#7d6444"), ensucia={"barro": 0.12, "mojado": 0.15}),
    "grava": dict(suelo="tierra", esponja=1.14, pendiente=40, pared=44, densidad=1600, dureza=0.80, pega=0.0, polvo=0.30, terrones=0.25, humedad=0.05, colores=("#8b8478", "#77706a"), ensucia={"polvo": 0.45}),
    "nieve": dict(suelo="nieve", esponja=1.15, pendiente=38, pared=84, densidad=350, dureza=0.14, pega=0.15, polvo=0.12, terrones=0.65, humedad=0.30, colores=("#eef3f8", "#dbe6f1"), ensucia={"mojado": 0.30}),
    "cesped": dict(suelo="hierba", esponja=1.25, pendiente=39, pared=82, densidad=1350, dureza=0.58, pega=0.22, polvo=0.05, terrones=0.75, humedad=0.45, colores=("#4e3724", "#60442d"), ensucia={"barro": 0.40}, tepe=0.05),
}
MATERIALES["roca"] = {**MATERIALES["grava"], "hecho": False, "parecido": "grava"}      # lo que no se abre con una pala
DICEN_MATERIAL = {"tierra": ("tierra seca", "tierra dura", "tierra", "suelo seco", "terreno"), "tierra_humeda": ("tierra humeda", "tierra mojada", "tierra fresca", "tierra negra", "tierra blanda", "mantillo", "suelo humedo"),
                  "barro": ("barro", "lodo", "fango", "cieno", "arcilla", "tierra embarrada", "barrizal", "lodazal"), "arena": ("arena seca", "arena", "duna", "dunas"), "arena_humeda": ("arena mojada", "arena humeda"),
                  "grava": ("grava", "gravilla", "cascajo", "piedras", "guijarros", "escombros", "escombro", "pedregal"), "nieve": ("nieve",), "cesped": ("cesped", "hierba", "prado", "pradera"),
                  "roca": ("roca", "rocas", "piedra", "asfalto", "cemento", "hormigon", "hielo", "acera", "calle", "carretera")}

# ancho y clava: lo que mide el corte y lo que entra la hoja, en metros · litros: lo que sale en cada una · gesto: cómo se mueve (faena.py). Sin gesto, aún no se sabe hacer
# largo, pisa y lado: de la punta a la empuñadura, a la pisadera, y de su centro a donde va el pie · radio: el del mango y el de la empuñadura. Son las del objeto (objetos.py); cada cual la lleva de su talla (faena.util)
# fases: lo que dura cada parte de una palada a ritmo normal, en segundos
HERRAMIENTAS = {
    "pala": dict(objeto="pala", gesto="palada", ancho=0.215, clava=0.24, litros=4.6, largo=1.165, pisa=0.306, lado=0.066, radio=(0.0175, 0.0155), fases=dict(apunta=0.50, clava=0.62, palanca=0.46, levanta=0.56, echa=0.52, vuelve=0.62)),
    "manos": dict(objeto=None, gesto=None, parecido="pala", ancho=0.20, clava=0.08, litros=1.1),
    "pico": dict(objeto="pico", gesto=None, parecido="pala", ancho=0.10, clava=0.12, litros=0.0),
    "azada": dict(objeto="azada", gesto=None, parecido="pala", ancho=0.18, clava=0.12, litros=2.0),
    "rastrillo": dict(objeto="rastrillo", gesto=None, parecido="pala", ancho=0.40, clava=0.04, litros=0.0),
    "excavadora": dict(objeto="excavadora", gesto=None, parecido="pala", ancho=0.60, clava=0.45, litros=120.0),
}
DICEN_HERRAMIENTA = {"pala": ("pala", "palas", "palin"), "manos": ("manos", "las manos", "mano", "sus manos"), "pico": ("pico", "picos", "zapapico"), "azada": ("azada", "azadon", "azadas"), "rastrillo": ("rastrillo", "rastrillos"), "excavadora": ("excavadora", "retroexcavadora")}

# planta: elipse o rectangulo · medida: a cuál se refiere «de dos metros» sin más. El largo va hacia los lados de quien cava; el ancho, hacia delante
FORMAS = {
    "hoyo": dict(planta="elipse", largo=0.62, ancho=0.50, hondo=0.32, medida="largo"),
    "zanja": dict(planta="rectangulo", largo=2.0, ancho=0.42, hondo=0.42, medida="largo"),
    "cimiento": dict(planta="rectangulo", largo=3.0, ancho=0.50, hondo=0.50, medida="largo"),
    "tumba": dict(planta="rectangulo", largo=2.0, ancho=0.80, hondo=0.90, medida="largo"),
    "pozo": dict(planta="elipse", largo=1.00, ancho=1.00, hondo=1.10, medida="hondo"),
    "surco": dict(planta="rectangulo", largo=2.0, ancho=0.22, hondo=0.14, medida="largo"),
    "charca": dict(planta="elipse", largo=1.40, ancho=1.00, hondo=0.30, medida="largo"),
}
DICEN_FORMA = {"hoyo": ("hoyo", "hoyos", "agujero", "agujeros", "hueco", "socavon", "foso", "fosa", "hoyito"), "zanja": ("zanja", "zanjas", "trinchera", "canal", "acequia", "cuneta"), "cimiento": ("cimiento", "cimientos", "cimentacion"),
               "tumba": ("tumba", "sepultura", "fosa comun"), "pozo": ("pozo", "pozos"), "surco": ("surco", "surcos"), "charca": ("charca", "estanque", "laguna")}
PLANTA = {**dict.fromkeys(("redondo", "redonda", "circular"), ("elipse", True)), **dict.fromkeys(("cuadrado", "cuadrada"), ("rectangulo", True)), "rectangular": ("rectangulo", False), "ovalado": ("elipse", False), "ovalada": ("elipse", False)}      # su planta, y si va igual de largo que de ancho

# hecho: ya se sabe hacer. Los que no, se cambian por `parecido`
VERBOS = {
    "cavar": dict(dice=("cavar", "excavar", "ahondar", "escarbar"), hecho=True, forma="hoyo", herramienta="pala"),
    "tapar": dict(dice=("tapar", "rellenar", "cubrir"), hecho=False, parecido="cavar", forma="hoyo", herramienta="pala"),
    "plantar": dict(dice=("plantar",), hecho=False, parecido="cavar", forma="hoyo", herramienta="pala"),
    "nivelar": dict(dice=("nivelar", "allanar", "aplanar", "alisar"), hecho=False, parecido="cavar", forma="hoyo", herramienta="pala"),
    "picar": dict(dice=("picar",), hecho=False, parecido="cavar", forma="hoyo", herramienta="pico"),
    "rastrillar": dict(dice=("rastrillar",), hecho=False, parecido="cavar", forma="hoyo", herramienta="rastrillo"),
    "llenar": dict(dice=("llenar",), hecho=False, parecido="cavar", forma="hoyo", herramienta="pala"),
    "desenterrar": dict(dice=("desenterrar",), otras="desentierran?", hecho=False, parecido="cavar", forma="hoyo", herramienta="pala"),
    "palear": dict(dice=("palear",), hecho=False, parecido="cavar", forma="hoyo", herramienta="pala"),
}
ABRIR = ("hacer", "abrir"); ABRIR_OTRAS = "hizo|hicieron|haz|hagan?"      # «hace un hoyo», «abren una zanja»: cavar, si lo que sigue es una forma
QUITAR = ("quitar", "retirar", "apartar", "despejar")                      # «quita la nieve»: palear, si lo que sigue es un material
ECHAR = ("dejar", "echar", "tirar", "amontonar", "apilar", "lanzar", "acumular"); AUXILIAR = r"(?:(?:esta|estan) (?:empezando a|comenzando a|terminando de)|esta|estan|sigue|siguen|empieza a|empiezan a|comienza a|comienzan a|se pone a|se ponen a|va a|van a|vuelve a|vuelven a|termina de|terminan de|acaba de|acaban de)"
YA = {"sigue": 0.4, "siguen": 0.4, "vuelve": 0.4, "vuelven": 0.4, "termina": 0.75, "terminan": 0.75, "terminando": 0.75, "acaba": 0.75, "acaban": 0.75}      # «termina de cavar»: lo que ya estaba hecho

LUGARES = {"playa": dict(dicen=("playa", "orilla", "orilla del mar", "costa", "mar"), material="arena", escenario="vacio"), "bosque": dict(dicen=("bosque", "monte", "selva", "campo", "claro del bosque"), escenario="bosque"),
           "jardin": dict(dicen=("jardin", "patio", "parque"), material="cesped", escenario="bosque"), "huerto": dict(dicen=("huerto", "huerta", "invernadero"), material="tierra_humeda", escenario="huerto"),
           "obra": dict(dicen=("obra", "solar", "construccion"), escenario="obra"), "cementerio": dict(dicen=("cementerio",), escenario="bosque"), "desierto": dict(dicen=("desierto",), material="arena", escenario="vacio")}
TIEMPO = {"condicion": {"lluvia": ("bajo la lluvia", "lloviendo", "llueve", "lluvia", "mientras llueve"), "tormenta": ("tormenta", "bajo la tormenta", "temporal"), "niebla": ("niebla", "bruma"), "nublado": ("nublado", "dia gris"), "soleado": ("al sol", "sol", "pleno sol", "bajo el sol")},
          "hora_dia": {"amanecer": ("amanecer", "alba"), "manana": ("por la manana", "de manana"), "mediodia": ("mediodia", "medio dia"), "tarde": ("por la tarde", "tarde"), "atardecer": ("atardecer", "ocaso", "puesta de sol", "anochecer"), "noche": ("noche",)}}
RITMO = {"a toda prisa": 1.45, "a toda velocidad": 1.45, "rapidamente": 1.3, "rapido": 1.3, "rapida": 1.3, "rapidos": 1.3, "deprisa": 1.3, "de prisa": 1.3, "con prisa": 1.3, "sin parar": 1.1, "lentamente": 0.75, "lento": 0.75, "lenta": 0.75, "despacio": 0.75, "despacito": 0.7, "con paciencia": 0.8, "poco a poco": 0.8, "con calma": 0.8, "sin prisa": 0.8, "normal": 1.0}
FUERZA = {"con todas sus fuerzas": (1.4, None), "con fuerza": (1.25, None), "con rabia": (1.35, "enfadado"), "con furia": (1.35, "enfadado"), "con cuidado": (0.75, None), "suavemente": (0.75, None), "con esfuerzo": (1.0, "un poco cansado"), "a duras penas": (0.85, "muy cansado"), "con ganas": (1.15, "alegre"), "sin ganas": (0.8, "cansado")}
# el tamaño dicho con palabras: a qué medida y por cuánto
TALLA = {"hondo": {"hondo": 1.75}, "honda": {"hondo": 1.75}, "profundo": {"hondo": 1.75}, "profunda": {"hondo": 1.75}, "superficial": {"hondo": 0.5}, "grande": dict(largo=1.4, ancho=1.4, hondo=1.25), "enorme": dict(largo=1.9, ancho=1.9, hondo=1.6), "pequeno": dict(largo=0.65, ancho=0.7, hondo=0.7), "pequena": dict(largo=0.65, ancho=0.7, hondo=0.7),
         "ancho": {"ancho": 1.45}, "ancha": {"ancho": 1.45}, "estrecho": {"ancho": 0.7, "largo": 0.8}, "estrecha": {"ancho": 0.65}, "largo": {"largo": 1.5}, "larga": {"largo": 1.5}, "corto": {"largo": 0.65}, "corta": {"largo": 0.65}}
CUANTO = {"muy": 1.35, "bastante": 1.1, "poco": -0.5, "algo": 0.5}      # «muy hondo», «poco hondo» (al revés)
HASTA = {"tobillo": 0.045, "espinilla": 0.15, "rodilla": 0.275, "muslo": 0.42, "cadera": 0.52, "cintura": 0.60, "pecho": 0.73, "hombro": 0.82, "cuello": 0.86}      # «hasta la cintura»: parte de lo que mide
NUMERO = {"un": 1, "uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14, "quince": 15, "veinte": 20, "treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "setenta": 70, "ochenta": 80, "noventa": 90, "cien": 100, "ciento": 100, "doscientos": 200, "trescientos": 300, "medio": 0.5, "media": 0.5}
UNIDAD = {"m": 1.0, "metro": 1.0, "metros": 1.0, "cm": 0.01, "centimetro": 0.01, "centimetros": 0.01, "palmo": 0.21, "palmos": 0.21, "cuarta": 0.21, "cuartas": 0.21}
MEDIDA = {"hondo": "hondo", "profundo": "hondo", "profundidad": "hondo", "fondo": "hondo", "ancho": "ancho", "anchura": "ancho", "largo": "largo", "longitud": "largo", "diametro": "largo"}
LADOS = {"izquierda": "izquierda", "derecha": "derecha", "delante": "delante", "enfrente": "delante", "frente": "delante", "detras": "detras", "atras": "detras", "espalda": "detras", "espaldas": "detras"}
VACIAS = set("a al ante con de del desde e el ella ellas ellos en entre es esa ese eso esta este esto hasta la las le les lo los mas mientras muy ni no o para pero por porque que se si sin sobre son su sus suya suyo tan tanto todo toda tu un una unas uno unos y ya monton tierra trabajo ayuda bien solo sola propio propia mismo misma nuevo nueva otro otra cada".split())
# quién, dentro de lo que va antes del verbo. Con qué se empieza a decir dónde, cuándo o cómo; con qué se empieza a decir quién; cómo se presenta una escena; y los que no dicen cuántos son
DELANTE = set("a al ante bajo con contra de del desde durante en entre hacia hasta junto cerca frente mientras para por sin sobre tras cuando".split())
EMPIEZA = set("un una unos unas el la los las mi mis su sus dos tres cuatro cinco seis siete ocho nueve diez varios varias algunos algunas".split())
CUANDO = set("tarde manana noche dia mediodia madrugada amanecer anochecer atardecer invierno verano otono primavera vez rato hora".split())
GENTE = set("hombre mujer nino nina chico chica muchacho muchacha joven anciano anciana viejo vieja abuelo abuela senor senora padre madre hijo hija hermano hermana amigo amiga vecino vecina obrero obrera trabajador trabajadora soldado granjero granjera campesino campesina jardinero jardinera minero minera pirata persona alguien".split())      # con mayúscula al empezar, no son un nombre
PRESENTA = r"(?:(?:y|se ven?|vemos|veo|aparecen?|sale|salen|hay|estan?|mira|pon|haz|quiero|ver|que|como|(?:una? )?(?:plano|escena|toma|video|imagen|secuencia) (?:de|con|en (?:el|la) que)) )+(?:al? )?"
GRUPO = {"un par de": 2, "una pareja de": 2, "los": 2, "las": 2, "unos": 2, "unas": 2, "un grupo de": 3, "una cuadrilla de": 3, "un equipo de": 3, "varios": 3, "varias": 3, "algunos": 3, "algunas": 3, "muchos": 4, "muchas": 4}
ANIMALES = set("perro perra perros cachorro gato gata gatos topo conejo zorro raton rata caballo burro oso lobo cerdo gallina pajaro tortuga castor tejon".split())
CAMPOS = ("verbo", "quien", "herramienta", "material", "forma", "planta", "largo", "ancho", "hondo", "lado", "ritmo", "fuerza", "animo", "mano", "segundos", "clima", "lugar", "empezado", "elipsis", "plantilla")


def llano(t):
    """Sin tildes ni mayúsculas, con los decimales a punto y lo que separa, en « | »."""
    t = re.sub(r"[\u0300-\u036f]", "", unicodedata.normalize("NFD", str(t).lower())); t = re.sub(r"(\d)[,.](\d)", r"\1.\2", t); t = re.sub(r"(?<!\d)\.|\.(?!\d)|[,;:()¡!¿?\"«»\n]", " | ", t); return " " + re.sub(r"\s+", " ", re.sub(r"[^a-z0-9.| ]", " ", t)).strip() + " "


def conjuga(*infinitivos, otras=""):
    """Una expresión que reconoce esos verbos en cualquier persona: «cava», «cavan», «cavando», «cavarlo»."""
    f = {"ar": "ar|a|an|ando|o|as|amos|aba|aban|aron|ado|e|en|ara|aran", "er": "er|e|en|iendo|o|es|emos|ia|ian|ieron|io|a|an|ido", "ir": "ir|e|en|iendo|o|es|imos|ia|ian|ieron|io|a|an|ido"}
    return "(?:" + "|".join([f"{i[:-2]}(?:{f[i[-2:]]})" for i in infinitivos] + ([otras] if otras else [])) + ")(?:se|lo|la|los|las|le|les)*"


def _opciones(tabla):
    """[(palabras, clave)…], primero las expresiones más largas: «tierra húmeda» antes que «tierra»."""
    return sorted(((p, k) for k, ps in tabla.items() for p in ps), key=lambda q: -len(q[0]))


def _saca(t, patron, cambia=" "):
    """La primera vez que sale, y el texto sin ella."""
    m = re.search(patron, t); return (m, t[:m.start()] + cambia + t[m.end():]) if m else (None, t)


def _elige(t, tabla, delante=""):
    for p, k in _opciones(tabla):
        m, q = _saca(t, rf"(?<= ){delante}{p}(?= )")
        if m: return k, q
    return None, t


def _numero(q): return float(q) if re.fullmatch(r"\d+(?:\.\d+)?", q) else NUMERO.get(q)


def _cifras(t):
    """«treinta y cinco», «ciento veinte», «veinticinco»: 35, 120, 25."""
    uno, diez = ("|".join(k for k, v in NUMERO.items() if a <= v <= b) for a, b in ((1, 9), (20, 90)))
    t = re.sub(rf"(?<= )(veinti|dieci)({uno})(?= )", lambda m: str({"veinti": 20, "dieci": 10}[m[1]] + NUMERO[m[2]]), t); t = re.sub(rf"(?<= )({diez}) y ({uno})(?= )", lambda m: str(NUMERO[m[1]] + NUMERO[m[2]]), t)
    return re.sub(rf"(?<= )(ciento|doscientos|trescientos) (\d\d?|{uno}|{diez}|diez|quince)(?= )", lambda m: str(int(NUMERO[m[1]] + _numero(m[2]))), t)


def _medidas(t):
    """Los metros que dice, a su medida: {"largo": 2.0} y, en "", el que no dice de qué es. La unidad que falta es la de al lado: «80 cm de ancho y 40 de hondo», «3 x 2 m»."""
    t = _cifras(t); n, u, c = ("|".join(sorted(x, key=len, reverse=True)) for x in (NUMERO, UNIDAD, MEDIDA)); n = r"\d+(?:\.\d+)?|" + n; y = "(?: y (medio|media|cuarto))?"; por = "(?:x|por)"; dichas = []

    def busca(patron, como):
        nonlocal t
        for m in list(re.finditer(rf"(?<= )(?:{patron})(?= )", t)):
            dichas.extend((m.start(), i, *x) for i, x in enumerate(como(m))); t = t[:m.start()] + " " * (m.end() - m.start()) + t[m.end():]

    def lados(m):
        us = [m[i] for i in (2, 4, 6)]; return [(q, m[i], m[i + 1] or next((x for x in us[j:] + us[:j][::-1] if x), None), None) for j, (q, i) in enumerate(zip(("largo", "ancho", "hondo"), (1, 3, 5))) if m[i]]
    busca(rf"(?:de )?({n}) ?({u})? ?{por} ?({n}) ?({u})?(?: ?{por} ?({n}) ?({u})?)?", lados)                                                       # «dos metros por ochenta centímetros»
    busca(rf"(?:(?:de|a|con|unos|unas) )*(?:({n}) ?({u})?|({u})){y} de ({c})", lambda m: [(MEDIDA[m[5]], m[1], m[2] or m[3], m[4])])                 # «80 cm de ancho», «y 40 de hondo»
    busca(rf"(?:(?:con|de|un|una|su|y|tiene|mide) )*({c}) (?:(?:de|a|es) )?(?:({n}) ?({u})|(\d+(?:\.\d+)?)){y}", lambda m: [(MEDIDA[m[1]], m[2] or m[4], m[3], m[5])])      # «una profundidad de medio metro»
    busca(rf"(?:(?:de|a|unos|unas) )*(?:({n}) ?)?({u}){y}", lambda m: [("", m[1], m[2], m[3])])                                                        # «de metro y medio»
    r = {}; dichas.sort(key=lambda q: q[:2]); us = [q[4] for q in dichas]
    for i, (_, _, k, x, un, mas) in enumerate(dichas):
        v = (_numero(x) if x else 1.0) + {"medio": 0.5, "media": 0.5, "cuarto": 0.25}.get(mas, 0); un = un or next((q for q in us[:i][::-1] + us[i:] if q), "cm" if v > 12 else "m"); r[k] = v * UNIDAD[un]
    m, t = _saca(re.sub(" +", " ", t), rf"(?<= )(?:(?:que|le|les|se|llega|llegan|llegue|cubre|cubra) )*(?:hasta|por|a la altura de) (?:el |la |los |las |su |sus )*({'|'.join(HASTA)})s?(?= )")
    if m: r["hasta"] = HASTA[m[1]]
    return r, t


def singular(w): return w[:-2] if re.search(r"[aeiou][rnlds]es$", w) else w[:-1] if w.endswith("s") and len(w) > 3 else w


def quienes(texto, varios=False):
    """«Regi», «Key y Regi», «dos hombres mayores», «un grupo de obreros»: [{"dice": …, "cuantos": n}]. Se queda como se ha escrito, que `reparto.py` lee la ropa y la cara. `varios`: el verbo va en plural."""
    r = []; texto = re.sub(r"[\s,;:]+$", "", texto.strip()); otro = rf"(?=(?:{'|'.join(sorted(EMPIEZA))})\s|[A-ZÁÉÍÓÚÑ])"
    if m := re.match(r"(?i)(?:l[oa]s\s+)?dos\s+(\w+)(.*?),?\s+un[oa]?\s+(.+?)\s+y\s+(?:el\s+|la\s+)?otr[oa]\s+(.+)$", texto): return [{"dice": f"{singular(m[1])}{m[2]} {x}", "cuantos": 1} for x in (m[3], m[4])]      # «dos mujeres, una mayor y otra joven»
    for q in re.split(rf"\s+y\s+{otro}" + (rf"|,\s*{otro}" if varios else ""), texto):
        m = re.match(rf"(?i)(?:l[oa]s\s+)?({'|'.join(k for k, v in NUMERO.items() if v >= 2)})\s+(?=\w)", q) or re.match(rf"(?i)({'|'.join(sorted(GRUPO, key=len, reverse=True))})\s+(?=\w)", q)
        if m: r.append({"dice": " ".join(singular(x) for x in q[m.end():].split()), "cuantos": int(NUMERO.get(m[1].lower()) or GRUPO[m[1].lower()])})
        elif q.strip(): r.append({"dice": re.sub(r"^(?:el|la)\s+", "", q, flags=re.I), "cuantos": 1})
    if varios and len(r) == 1 and r[0]["cuantos"] == 1 and (w := r[0]["dice"].split())[0].endswith("s"): r = [{"dice": " ".join(singular(x) for x in w), "cuantos": 2}]      # «soldados agotados cavan»
    return r


def _sujeto(antes, varios=False):
    """Lo que va antes del verbo, partido en quién y lo demás: «En la playa, Key» · «De noche un hombre mayor» · «Regi, cansado» · «Vemos a dos hombres». (como se ha escrito, llano)."""
    trozos, resto, quien = [[]], [], []; sitios = {w for T in (DICEN_MATERIAL, *TIEMPO.values(), {k: L["dicen"] for k, L in LUGARES.items()}) for ps in T.values() for p in ps for w in p.split() if len(w) > 3}
    for x in re.sub(r"([,;:()¡!¿?])", r" \1 ", antes).split():
        q = llano(x).replace("|", " ").split()
        if q: trozos[-1].append((x, q[0]))
        elif trozos[-1]: trozos.append([])
    nombre = lambda q: q[0][:1].isupper() and q[1] not in DELANTE | EMPIEZA and singular(q[1]) not in GENTE and not MV.estilo(q[1])
    animo = lambda c: any(MV.estilo(q[1]) for q in c) and all(MV.estilo(q[1]) or q[1] in MV.CUANTO or q[1] in ("y", "e", "que", "esta", "estan", "va", "van", "ya", "casi") for q in c)
    for c in trozos:
        if m := re.match(PRESENTA, " ".join(q[1] for q in c) + " "): c = c[len(m[0].split()):]
        if c and (c[0][1] in DELANTE or any(q[1] in CUANDO for q in c[1:3])):      # dónde, cuándo o con qué; y quién, si viene detrás sin coma
            i = next((i for i in range(1, len(c)) if (c[i][1] in EMPIEZA or nombre(c[i])) and c[i - 1][1] not in DELANTE | EMPIEZA | {"y", "e", "o", "muy", "todo", "toda"}), len(c)); resto += [("|", "|"), *c[:i]]; c = c[i:]
        if not c: continue
        i = next((i for i in range(1, len(c)) if c[i][1] in ("en", "bajo", "sobre", "junto", "cerca", "entre", "al", "frente") and any(q[1] in sitios for q in c[i + 1:])), len(c)); resto += [("|", "|"), *c[i:]]; c = c[:i]      # «un hombre en la playa cava»
        if animo(c) or " ".join(q[1] for q in c) in RITMO: resto += [("|", "|"), *c]; continue
        if nombre(c[0]):                                       # de alguien con nombre, su nombre: «Regi llega y cava»
            i = 1
            while i < len(c) and (nombre(c[i]) or c[i][1] in ("y", "e") and i + 1 < len(c) and (nombre(c[i + 1]) or c[i + 1][1] in EMPIEZA)): i = len(c) if c[i][1] in ("y", "e") and c[i + 1][1] in EMPIEZA else i + 1
            resto += [("|", "|"), *c[i:]]; c = c[:i]
        quien.append(c)
    claros = [c for c in quien if nombre(c[0]) or c[0][1] in EMPIEZA or singular(c[0][1]) in GENTE] or quien
    if not varios and sum(nombre(c[0]) for c in claros) > 1: claros = claros[max(i for i, c in enumerate(claros) if nombre(c[0])):]
    resto += [q for c in quien if c not in claros for q in (("|", "|"), *c)]; return ", ".join(" ".join(q[0] for q in c) for c in claros), " ".join(q[1] for q in resto)


def frase(texto, avisos=None):
    """Lo que dice una frase, en campos. No rellena nada: eso lo hace `lee`."""
    avisos = [] if avisos is None else avisos; T = {}; crudo = re.sub(r"\s+", " ", str(texto).strip()); formas, materiales = ("|".join(p for p, _ in _opciones(x)) for x in (DICEN_FORMA, DICEN_MATERIAL))
    fuera = re.sub(r":?\s*[«\"“][^«»\"“”]*\s[^«»\"“”]*[»\"”]|:\s*[«\"“][^»\"”]*[»\"”]", " ", crudo)
    if fuera != crudo and len(llano(fuera).replace("|", " ").split()) > 1: avisos.append("lo que va entre comillas es lo que se dice, no lo que se hace: eso va en `dice`"); crudo = fuera.strip()
    if m := re.match(r"(?i)(.+?)[\s,]+(?:(cavad|excavad|abiert|hech)|(tapad|plantad|nivelad|picad))[oa]s?\s+por\s+(.+)$", crudo): crudo = f"{m[4]} {m[3][:-1] if m[3] else 'cava'} {m[1]}"      # «un hoyo cavado por Regi»
    t = llano(crudo)
    t = re.sub(rf"(?<= )(\w+)it([oa])(s?)(?= )", lambda m: f"{b} pequen{m[2]}" if (b := next((x for x in (m[1] + m[2], m[1]) if x in formas.split("|")), None)) else m[0], t)      # «un agujerito»
    q, t = _saca(t, r"(?<= )(?:y )?(?:hasta que )?(?:se )?(?:le |les )?llen\w+ de agua(?= )")
    if q: T["agua"] = True
    # el verbo, y quién: lo que va antes. «Regi está cavando», «abren una zanja»
    donde = []
    for v, d in VERBOS.items(): donde += [(m.start(), m.end(), v) for m in re.finditer(rf"(?<= )(?:{AUXILIAR} )?(?:se )?{conjuga(*d['dice'], otras=d.get('otras', ''))}(?= )", t)]
    donde += [(m.start(), m.end(), "cavar") for m in re.finditer(rf"(?<= )(?:{AUXILIAR} )?{conjuga(*ABRIR, otras=ABRIR_OTRAS)}(?= (?:\w+ ){{0,3}}?(?:{formas}) )", t)]
    donde += [(m.start(), m.end(), "palear") for m in re.finditer(rf"(?<= )(?:{AUXILIAR} )?{conjuga(*QUITAR)}(?= (?:(?:la|el|las|los|toda|todo) )*(?:{materiales}) )", t)]; donde.sort()
    if donde:
        a, b, T["verbo"] = donde[0]; T.update({"empezado": YA[x] for x in t[a:b].split() if x in YA}); n = len(t[:a].replace("|", " ").split())
        # lo mismo, en el texto como se escribió: las primeras `n` palabras
        q = []; [q.append(w) for w in crudo.split() if len([x for x in q if llano(x).replace("|", " ").strip()]) < n]; antes = " ".join(q); varios = any(x.endswith("n") for x in t[a:b].split())
        if m := re.search(r"(?i)\s*\b(?:(zurd[oa]s?)|diestr[oa]s?)\b", antes): T["mano"] = "izquierda" if m[1] else "derecha"; antes = antes[:m.start()] + antes[m.end():]
        antes, resto = _sujeto(re.sub(r"(?i)(?:[\s,]+(?:que|se|a|y))+$", "", antes), varios); T["quien"] = quienes(antes, varios) if antes else []
        for q in list(T["quien"]):
            m = re.match(r"(?i)(?:(?:el|la|los|las|una?|sus?)\s+)?(\w+)(?:\s+de\s+(.+)|.*)$", q["dice"]); k = m and next((k for p, k in _opciones(DICEN_HERRAMIENTA) if p == llano(m[1]).strip()), None)
            if k: T["herramienta"] = k; T["quien"].remove(q); m[2] and T["quien"].append({"dice": m[2], "cuantos": 1})      # «una excavadora abre…», «las manos de Regi cavan…»: con qué, no quién
            elif ANIMALES & set(llano(q["dice"]).split()[:3]): T["animal"] = q["dice"]; q["dice"] = "persona"
            if m := MV.entiende(" ".join(singular(x) for x in llano(q["dice"]).replace("|", " ").split()))[1]: q["animo"] = m      # «una mujer cansada cava…»
        if len(T["quien"]) == 1 and (m := T["quien"][0].get("animo")): T["animo"] = m
        for x, y, v in reversed(donde[1:]):
            if v != T["verbo"]: avisos.append(f"«{t[x:y].strip()}»: de momento, una frase es un trabajo; hago lo primero ({T['verbo']})"); T.setdefault("ademas", []).insert(0, v)
            t = t[:x] + " " + t[y:]
        t = f" {t[b:].strip()} | {resto} "
    # lo que se dice con más de una palabra va primero, para que nadie se lleve un trozo
    for p, (f, an) in sorted(FUERZA.items(), key=lambda q: -len(q[0])):
        m, t = _saca(t, rf"(?<= ){p}(?= )")
        if m: T["fuerza"] = f; T.setdefault("animo", an) if an else None
    for p, v in sorted(RITMO.items(), key=lambda q: -len(q[0])):
        m, t = _saca(t, rf"(?<= )(?:(muy|bastante|mas) )?{p}(?= )")
        if m: T["ritmo"] = v + ((v - 1) * 0.35 if m[1] == "muy" else 0); t = re.sub(rf"(?<= ){p}(?= )", "", t)
    for campo, tabla in TIEMPO.items():
        q, t = _elige(t, tabla, "(?:a |al |de |con |en |por |el |la |las |una |plena |pleno |mitad de |medio de )*")
        if q: T.setdefault("clima", {})[campo] = q
    # a qué lado va lo que sale: «deja el montón a su izquierda», «echando la tierra detrás»
    m, t = _saca(t, rf"(?<= )(?:y )?{conjuga(*ECHAR)}(?: (?!{'|'.join(LADOS)})\w+){{0,5}}?(?: (?:a|al|hacia|por|en))?(?: (?:su|la|el|un))? ({'|'.join(LADOS)}|lado)(?= )")
    if not m: m, t = _saca(t, rf"(?<= )(?:a|hacia|por) (?:su|la) ({'|'.join(LADOS)})(?= )")
    if m and m[1] in LADOS: T["lado"] = LADOS[m[1]]
    q, t = _elige(t, DICEN_HERRAMIENTA, r"(?:con|usando) (?:una |la |las |sus |su |un |el )?")
    if q: T["herramienta"] = q
    m, t = _saca(_cifras(t), rf"(?<= )(?:durante |en |unos |dura )*({'|'.join([r'[0-9]+(?:[.][0-9]+)?', *NUMERO])}) segundos?(?= )")
    if m: T["segundos"] = _numero(m[1])
    d, t = _medidas(t); q, t = _elige(t, DICEN_FORMA, "(?:un |una |unos |unas |el |la |los |las |su )?")
    if q: T["forma"] = q
    q, t = _elige(t, DICEN_MATERIAL, "(?:en |entre |sobre |de )?(?:la |el |las |los )?")
    if q: T["material"] = q
    for k, L in LUGARES.items():
        q, t = _elige(t, {k: L["dicen"]}, "(?:en |junto al? |cerca del? |al lado del? |al borde del? |frente al? |en mitad del? |en medio del? |dentro del? |por )*(?:el |la |un |una |su )?")
        if q: T["lugar"] = k; T["junto"] = bool(re.search(r" (?:orilla|(?:junto al|al borde del|al lado del|frente al) (?:mar|agua)) ", llano(crudo)))
    q, t = _saca(t, r"(?<= )(zurdo|zurda|diestro|diestra)(?= )")
    if q: T["mano"] = "izquierda" if q[1][0] == "z" else "derecha"
    # el tamaño y el ánimo, palabra a palabra; lo que quede no se ha entendido
    cu, igual = 1.0, False; talla, animos, raro = {}, [], []; w = t.replace("|", " ").split(); antes = ""
    for x in w:
        if x in TALLA:
            for k, v in TALLA[x].items(): talla[k] = talla.get(k, 1.0) * (1 + (v - 1) * abs(cu) if cu > 0 else 1 / (1 + (v - 1) * abs(cu) * 1.6))
            cu, antes = 1.0, ""
        elif MV.estilo(x): animos.append((antes + " " if antes else "") + x); cu, antes = 1.0, ""
        elif x in PLANTA: T["planta"], igual = PLANTA[x]
        elif x in CUANTO: cu, antes = CUANTO[x], x
        else: x not in VACIAS and len(x) > 2 and raro.append(x)
    if animos: T["animo"] = " y ".join(dict.fromkeys(([T["animo"]] if T.get("animo") else []) + animos))
    if d or talla or igual: T["_talla"] = {"dice": d, "por": talla, "igual": igual}
    if raro: avisos.append(f"de la indicación no entiendo «{'», «'.join(dict.fromkeys(raro))}»; sale sin eso")
    return T


def _sabe(que, nombre, tabla, dicen, avisos, pend):
    """El nombre de la casa de eso. Si no está, o aún no se sabe hacer, lo más parecido; con su aviso y apuntado."""
    q = llano(nombre).strip().replace(" ", "_"); k = q if q in tabla else next((c for p, c in _opciones(dicen) if re.search(rf"(?:^| ){p}(?: |$)", q.replace("_", " "))), None)
    if k is None: k = next(iter(tabla)); pend.append((que, str(nombre))); avisos.append(f"{que} «{nombre}»: no está; hago lo más parecido, «{k.replace('_', ' ')}»"); return k
    if tabla[k].get("hecho", True) and tabla[k].get("gesto", True): return k
    p = tabla[k]["parecido"]; pend.append((que, k)); avisos.append(f"{que} «{k.replace('_', ' ')}»: todavía no se sabe hacer; hago lo más parecido, «{p.replace('_', ' ')}»"); return p


def lee(que, campos=None, semilla=3, alto=1.7, aprobado=None):
    """La descripción completa de un trabajo. `que`: la frase, o los campos; `campos` mandan sobre la frase. `alto`: lo que mide quien lo hace, para «hasta la cintura». `aprobado(qué trabajo es, nombre)`: uno
    igual que ya gustó (memoria.trabajo_aprobado); de él salen las medidas y el ritmo que ni la frase ni los campos dicen. El campo `plantilla` elige uno por su nombre, o ninguno si es false."""
    avisos, pend = [], []; C = dict(que) if isinstance(que, dict) else {}; dice = C.pop("indicacion", None) or C.pop("frase", None) or ("" if isinstance(que, dict) else str(que or "")); C = {**C, **(campos or {})}
    for k in [k for k in C if k not in CAMPOS]: avisos.append(f"«{k}»: un trabajo no tiene ese campo; no se usa"); C.pop(k)
    T = frase(dice, avisos) if dice.strip() else {}; ta = T.pop("_talla", {"dice": {}, "por": {}}); C = {k: v for k, v in C.items() if v is not None}; az = np.random.default_rng(int(semilla) + 911)
    if isinstance(C.get("ritmo"), str): q = llano(C["ritmo"]).strip(); C["ritmo"] = RITMO.get(q) or avisos.append(f"ritmo «{C['ritmo']}»: no lo conozco; va normal") or 1.0
    if isinstance(C.get("quien"), str): C["quien"] = quienes(C["quien"])
    pl = C.pop("plantilla", None); T.update(C); ya = None
    if isinstance(pl, str) and aprobado:
        try: ya = aprobado(None, pl); [T.setdefault(k, x) for k, x in ya["si"].items() if x]
        except KeyError as e: avisos.append(str(e.args[0]))
    if dice.strip() and "verbo" not in T: return {"verbo": None, "dice": dice, "quien": [], "avisos": [f"«{dice}»: no veo ningún trabajo que sepa hacer. Sé: {', '.join(k for k, q in VERBOS.items() if q['hecho'])}. Entiendo, pero salen como lo más parecido: {', '.join(k for k, q in VERBOS.items() if not q['hecho'])}"], "pendientes": [("trabajo", dice)]}
    if T.get("animal"): avisos.append(f"«{T['animal']}»: un animal todavía no sabe trabajar; lo hace una persona"); pend.append(("trabajo", f"{T.get('verbo', 'cavar')}, un animal"))
    v = _sabe("trabajo", T.get("verbo", "cavar"), VERBOS, {k: d["dice"] for k, d in VERBOS.items()}, avisos, pend); T["verbo"] = v; cl = T.setdefault("clima", {}); L = LUGARES.get(T.get("lugar"), {})
    m = _sabe("material", T.get("material") or L.get("material") or "tierra_humeda", MATERIALES, DICEN_MATERIAL, avisos, pend)
    if cl.get("condicion") in ("lluvia", "tormenta"): m = {"tierra": "tierra_humeda", "arena": "arena_humeda"}.get(m, m)      # llueve: seca no está
    if m == "arena" and T.get("junto"): m = "arena_humeda"      # junto al agua
    T["material"] = m; T["herramienta"] = _sabe("herramienta", T.get("herramienta") or VERBOS[v]["herramienta"], HERRAMIENTAS, DICEN_HERRAMIENTA, avisos, pend); f = T["forma"] = _sabe("forma", T.get("forma") or VERBOS[v]["forma"], FORMAS, DICEN_FORMA, avisos, pend); F = dict(FORMAS[f]); igual = ta.get("igual")
    if (p := T.get("planta")) and p not in ("elipse", "rectangulo"): p, igual = PLANTA.get(llano(p).strip(), (None, igual)); p or avisos.append(f"planta «{T['planta']}»: aquí, elipse o rectangulo")
    F["planta"] = T["planta"] = p or F["planta"]
    if aprobado and ya is None and pl is not False: ya = aprobado(dict(verbo=v, herramienta=T["herramienta"], material=m, forma=f), None)
    pon = (ya or {}).get("pon", {}); T["plantilla"] = ya and ya["nombre"]; med = {k: (F[k] if k in ta["por"] else pon.get(k, F[k])) * ta["por"].get(k, 1.0) for k in ("largo", "ancho", "hondo")}; d = dict(ta["dice"])
    if "" in d: d.setdefault(F["medida"], d.pop(""))
    if igual: x = max([d[k] for k in ("largo", "ancho") if k in d], default=(med["largo"] + med["ancho"]) / 2); d["largo"] = d["ancho"] = x
    if F["planta"] == "elipse" and ("largo" in d) != ("ancho" in d): x = d.get("largo") or d["ancho"]; d["largo"], d["ancho"] = x, x * F["ancho"] / F["largo"]      # «un hoyo de un metro», «de 80 cm de ancho»: de lado a lado
    if "hasta" in d: d["hondo"] = d.pop("hasta") * alto
    med.update({k: float(x) for k, x in d.items() if k in med}); med.update({k: float(C[k]) for k in med if isinstance(C.get(k), (int, float))})
    for k, (a, b) in dict(largo=(0.24, 12.0), ancho=(0.20, 4.0), hondo=(0.08, 2.0)).items():
        if not a <= med[k] <= b: avisos.append(f"{k} de {med[k]:.2f} m: aquí va de {a} a {b}"); med[k] = float(np.clip(med[k], a, b))
    T.update({k: round(x, 3) for k, x in med.items()}); T["mano"] = "izquierda" if str(T.get("mano", "")).startswith(("i", "z")) else "derecha" if T.get("mano") else None; T["lado"] = LADOS.get(llano(T.get("lado") or "").strip()) or {"izquierda": "derecha", "derecha": "izquierda"}.get(T["mano"]) or ("izquierda" if az.random() < 0.7 else "derecha")      # quien es diestro echa la tierra a su izquierda
    if T.get("agua"): avisos.append("que se llene de agua: todavía no se sabe hacer; el hoyo sale seco"); pend.append(("trabajo", "llenarse de agua"))
    T["animo"] = T.get("animo") or None; T["ritmo"] = round(float(T.get("ritmo", 1.0)) * ritmo_de(T["animo"]) if T["animo"] or "ritmo" in T else pon.get("ritmo", 1.0), 3); T["fuerza"] = float(T.get("fuerza", pon.get("fuerza", 1.0))); T["semilla"] = int(semilla); T.setdefault("quien", []); T["avisos"], T["pendientes"], T["dice"] = avisos, pend, dice; return T


def ritmo_de(animo):
    """Lo que el ánimo cambia el ritmo: cansado, más despacio; con prisa o con miedo, más deprisa."""
    if not animo: return 1.0
    try: q = MV.actuacion(animo)
    except ValueError: return 1.0
    por = {"cansado": 0.82, "mayor": 0.80, "triste": 0.85, "relajado": 0.92, "prisa": 1.18, "miedo": 1.15, "enfadado": 1.12, "alegre": 1.05, "nervioso": 1.08}; return float(np.prod([1 + (por.get(k, 1.0) - 1) * min(1.35, w) for k, w in q.items()])) if q else 1.0


def cansancio(animo):
    """De 0 a 1: cuánto se nota que no puede más (pausas, tronco vencido, menos altura)."""
    try: q = MV.actuacion(animo) if animo else {}
    except ValueError: q = {}
    return float(np.clip(q.get("cansado", 0) + 0.7 * q.get("mayor", 0) + 0.4 * q.get("triste", 0), 0, 1.35))


def escena(J, avisos, nombres=()):
    """Un JSON de `escena.py` que solo trae `"indicacion"`, con lo que falta para montarlo. Lo que el JSON ya dice se queda como está. `nombres`: los de quienes ya existen, por si la frase no deja claro quién."""
    dice = J.get("indicacion")
    if not dice: return J
    T = frase(str(dice), []); J.setdefault("escenario", {}); J.setdefault("superficie", {}); J.setdefault("salida", {}); cl = J["escenario"].setdefault("clima", {}) if isinstance(J["escenario"], dict) else {}; L = LUGARES.get(T.get("lugar"), {}); lleno = lee(dice, J.get("trabajo") if isinstance(J.get("trabajo"), dict) else None); M = MATERIALES[lleno.get("material") or "tierra"]
    for k, x in (T.get("clima") or {}).items(): cl.setdefault(k, x)
    J["escenario"].setdefault("tipo", L.get("escenario") or {"hierba": "bosque", "arena": "vacio", "nieve": "vacio"}.get(M["suelo"], "huerto")); J["superficie"].setdefault("tipo", M["suelo"]); J["salida"].setdefault("resolucion", "1080x1920"); J["salida"].setdefault("duracion_segundos", lleno.get("segundos") or 14)
    if not J.get("personajes"):
        for q in lleno["quien"]:
            de, _, mas = q["dice"].partition(","); n = next((n for n in nombres if llano(n) == llano(de)), None)
            if n: q["dice"] = n; mas and avisos.append(f"{n} ya es quien es: «{mas.strip()}» no le cambia nada")      # «Regi, el granjero»
        J["personajes"] = [{"personaje_id": (re.sub(r"\W+", "_", q["dice"].strip()) or "persona") + (f"_{i + 1}" if q["cuantos"] > 1 else ""), "descripcion": q["dice"], **({"trabajo": {"animo": " y ".join(x for x in (q["animo"], T.get("animo")) if x)}} if len(lleno["quien"]) > 1 and q.get("animo") else {})}
                           for q in lleno["quien"] for i in range(q["cuantos"])]
        if not J["personajes"] and (n := next((n for n in nombres if f" {llano(n).strip()} " in llano(dice)), None)): J["personajes"] = [{"personaje_id": n, "descripcion": n}]
        if not J["personajes"]: avisos.append("la indicación no dice quién lo hace: sale una persona cualquiera"); J["personajes"] = [{"personaje_id": "persona"}]
    if not any(isinstance(p, dict) and (p.get("trabajo") or {}) and (not isinstance(p["trabajo"], dict) or p["trabajo"].keys() - {"animo"}) for p in J["personajes"]):
        n = len(J["personajes"]); fuera = n > 1 and not T.get("lado") and not T.get("mano")      # si son varios y no lo dice, cada uno hacia fuera: en medio quedan los hoyos, y no los montones
        for i, p in enumerate(J["personajes"]): p["trabajo"] = {"indicacion": str(dice), **({"lado": "derecha" if 2 * i < n - 1 else "izquierda"} if fuera else {}), **(p.get("trabajo") or {}), **(J["trabajo"] if isinstance(J.get("trabajo"), dict) else {})}
    for p in J["personajes"]:                                  # llega limpio: lo que se ensucie, que sea trabajando
        if isinstance(p, dict) and p.get("trabajo") and not p.get("estado"): p["estado"] = {"barro": 0.0, "polvo": round(0.25 * M["polvo"], 2)}
    return J


if __name__ == "__main__":
    import json
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2: sys.exit(__doc__)
    T = lee(" ".join(sys.argv[1:])); avisos = T.pop("avisos"); T.pop("pendientes"); print(json.dumps(T, ensure_ascii=False, indent=1)); [print("aviso:", x) for x in avisos]
