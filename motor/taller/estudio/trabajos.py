"""De una frase a un trabajo: quién lo hace, con qué, sobre qué y qué deja. Sin Blender.

    lee("Regi cava un hoyo hondo en tierra húmeda, cansado, y deja el montón a su izquierda")
    lee({"verbo": "cavar", "forma": "zanja", "largo": 2, "material": "barro", "ritmo": "rápido"})
    lee("cava una zanja", {"material": "arena"})                  los campos mandan sobre la frase
    python motor/taller/estudio/trabajos.py "cava una zanja de dos metros en barro"      cómo se entiende esa frase, y lo que no se entiende

Un trabajo sale de combinar cuatro registros. Para añadir algo se añade una línea a uno de ellos; el movimiento, el hoyo y el montón no se tocan:

    VERBOS         qué se hace, y con qué palabras se dice
    HERRAMIENTAS   con qué: cuánto coge cada vez, a qué ritmo, qué objeto de la librería es y con qué gesto se usa
    MATERIALES     sobre qué: lo que abulta suelto, la pendiente con que se queda, si se pega, si hace polvo, de qué color es por dentro
    FORMAS         qué deja: su planta, sus medidas de serie y a cuál se refiere «de dos metros»
    RECIPIENTES    dónde lo echa, si no es al suelo: un cubo, una carretilla

Lo que falta sale de lo demás (llueve: la tierra está húmeda; en la playa: arena) y de la semilla. Lo que no se entiende se avisa. Lo que se entiende y todavía
no se sabe hacer se cambia por lo más parecido, se avisa y queda en `pendientes`, que la escena apunta en la memoria de la fábrica."""
import re
import unicodedata

import numpy as np

import agarres as AG
import movimiento as MV
import tipos as TP

# Lo que abulta la tierra al sacarla y la pendiente con que se queda son de tablas publicadas: tierra común, 20–30 % más; arcilla, 20–40 %; arena y grava, 5–20 % (Engineering ToolBox y
# el Servicio Geológico Británico). Pendientes: arena seca 34°, mojada 45°, nieve 38°, grava machacada 45°, arcilla mojada 15° (las mismas tablas). Lo demás se ha ajustado mirando.
#   suelo     la superficie de clima.py que se ve antes de cavar        colores   recién abierta, y a medio metro de hondo
#   esponja   cuánto más abulta suelta                                  pendiente  grados con que se queda el montón · pared  los que aguanta un corte
#   dureza    0 a 1: lo que cuesta clavar                               pega  0 a 1: lo que se queda en la hoja y en las botas · polvo  0 a 1
#   terrones  0 a 1: de granos sueltos a bloques                        ensucia   lo que deja en quien cava (estados.py)
#   debajo    si está encima de otro suelo, los colores del que asoma al quitarla
MATERIALES = {
    "tierra": dict(suelo="tierra", esponja=1.25, pendiente=36, pared=76, densidad=1250, dureza=0.62, pega=0.08, polvo=0.65, terrones=0.55, humedad=0.12, colores=("#6b4a31", "#7d5a3c"), ensucia={"polvo": 0.55, "barro": 0.12}),
    "tierra_humeda": dict(suelo="tierra", esponja=1.25, pendiente=39, pared=80, densidad=1400, dureza=0.48, pega=0.30, polvo=0.0, terrones=0.72, humedad=0.55, colores=("#4b3423", "#5d442e"), ensucia={"barro": 0.55}),
    "barro": dict(suelo="barro", esponja=1.18, pendiente=20, pared=52, densidad=1700, dureza=0.26, pega=0.90, polvo=0.0, terrones=0.80, humedad=0.95, colores=("#3e2b20", "#4a3427"), ensucia={"barro": 0.95, "mojado": 0.35}),
    "arena": dict(suelo="arena", esponja=1.12, pendiente=34, pared=36, densidad=1550, dureza=0.20, pega=0.0, polvo=0.22, terrones=0.04, humedad=0.05, colores=("#c2a071", "#a98a5e"), ensucia={"polvo": 0.35}),
    "arena_humeda": dict(suelo="arena", esponja=1.15, pendiente=43, pared=68, densidad=1800, dureza=0.28, pega=0.12, polvo=0.0, terrones=0.35, humedad=0.60, colores=("#8f7350", "#7d6444"), ensucia={"barro": 0.12, "mojado": 0.15}),
    "grava": dict(suelo="tierra", esponja=1.14, pendiente=40, pared=44, densidad=1600, dureza=0.80, pega=0.0, polvo=0.30, terrones=0.25, humedad=0.05, colores=("#8b8478", "#77706a"), ensucia={"polvo": 0.45}),
    "nieve": dict(suelo="nieve", esponja=1.15, pendiente=38, pared=84, densidad=350, dureza=0.14, pega=0.15, polvo=0.12, terrones=0.65, humedad=0.30, colores=("#eef3f8", "#dbe6f1"), debajo=("#5a4a36", "#77704c"), ensucia={"mojado": 0.30}),
    "cesped": dict(suelo="hierba", esponja=1.25, pendiente=39, pared=82, densidad=1350, dureza=0.58, pega=0.22, polvo=0.05, terrones=0.75, humedad=0.45, colores=("#4e3724", "#60442d"), ensucia={"barro": 0.40}, tepe=0.05),
}
MATERIALES["roca"] = {**MATERIALES["grava"], "hecho": False, "parecido": "grava"}      # lo que no se abre con una pala
MATERIALES["hojas"] = {**{k: x for k, x in MATERIALES["cesped"].items() if k != "tepe"}, "suelto": True, "polvo": 0.0, "colores": ("#7a4a20", "#c08a3a"), "ensucia": {}}      # lo que está encima del suelo y no es de él: se junta, y debajo todo sigue como estaba
DICEN_MATERIAL = {"tierra": ("tierra seca", "tierra dura", "tierra compacta", "tierra batida", "tierra apisonada", "tierra", "suelo seco", "suelo duro", "suelo", "terreno"), "tierra_humeda": ("tierra humeda", "tierra mojada", "tierra fresca", "tierra negra", "tierra blanda", "mantillo", "suelo humedo"),
                  "barro": ("barro", "lodo", "fango", "cieno", "arcilla", "tierra embarrada", "barrizal", "lodazal"), "arena": ("arena seca", "arena", "duna", "dunas"), "arena_humeda": ("arena mojada", "arena humeda"),
                  "grava": ("grava", "gravilla", "cascajo", "piedras", "guijarros", "escombros", "escombro", "pedregal"), "nieve": ("nieve",), "cesped": ("cesped", "hierba", "prado", "pradera"), "hojas": ("hojas secas", "hojas caidas", "hojas muertas", "hojarasca", "hojas", "hierba cortada", "cesped cortado", "hierba seca", "heno", "paja"),
                  "roca": ("roca", "rocas", "piedra", "asfalto", "cemento", "hormigon", "hielo", "acera", "calle", "carretera", "losas", "baldosas", "adoquines")}

# ancho y clava: lo que mide el corte y lo que entra la hoja, en metros · litros: lo que sale en cada una · gesto: cómo se mueve: la palada (faena.py), el golpe y el arrastre (golpes.py), las manos (escarba.py) y el cazo (cazo.py)
# lejos: a cuánto de los pies empieza lo que trabaja, para quien mide 1,70 · punta: dónde está el filo, en los ejes de la herramienta · puno: las dos manos aprietan el mango, sin empuñadura · talla: de lo que hacen las dos manos juntas, respecto a una pala
# en los golpes: separa, las dos manos arriba y al dar · alza, los grados del mango arriba · sube, a qué altura del cuerpo · palanca, los grados que hace al arrancar · arrastra, si después trae la tierra
# sobra: lo que asoma del mango por encima de la mano de arriba, cuando no lo coge por el final (5 cm)
# largo, pisa y lado: de la punta a la empuñadura, a la pisadera, y de su centro a donde va el pie · radio: el del mango y el de la empuñadura. Son las del objeto (objetos.py); cada cual la lleva de su talla (faena.util)
# fases: lo que dura cada parte de una palada a ritmo normal, en segundos
HERRAMIENTAS = {
    "pala": dict(objeto="pala", gesto="palada", ancho=0.215, clava=0.24, litros=4.6, largo=1.165, pisa=0.306, lado=0.066, radio=(0.0175, 0.0155), fases=dict(apunta=0.50, clava=0.62, palanca=0.46, levanta=0.56, echa=0.52, vuelve=0.62)),
    "manos": dict(objeto=None, gesto="manos", talla=0.62, lejos=0.24, ancho=0.21, clava=0.125, litros=1.6, rompe=40, largo=0.30, pisa=0.0, lado=0.0, radio=(0.02, 0.02), fases=dict(apunta=0.40, clava=0.34, palanca=0.30, levanta=0.42, echa=0.40, vuelve=0.36)),
    "pico": dict(objeto="pico", gesto="golpe", lejos=0.52, ancho=0.13, clava=0.17, litros=1.9, rompe=32, largo=0.90, pisa=0.0, lado=0.0, radio=(0.0180, 0.0185), punta=(0.0, 0.268, 0.030), puno=True, separa=(0.40, 0.19), alza=158, sube=0.72, palanca=17, arrastra=True, fases=dict(alza=0.62, golpea=0.27, palanca=0.34, arrastra=0.48, vuelve=0.20)),
    "azada": dict(objeto="azada", gesto="golpe", lejos=0.74, ancho=0.19, clava=0.155, litros=2.9, rompe=34, largo=1.26, pisa=0.0, lado=0.0, radio=(0.0166, 0.0175), punta=(0.0, 0.232, 0.010), puno=True, separa=(0.42, 0.30), alza=126, sube=0.69, palanca=8, arrastra=True, fases=dict(alza=0.58, golpea=0.28, palanca=0.24, arrastra=0.52, vuelve=0.22)),
    "rastrillo": dict(objeto="rastrillo", gesto="arrastre", lejos=0.98, ancho=0.38, clava=0.03, litros=3.0, largo=1.50, pisa=0.0, lado=0.0, radio=(0.0146, 0.0150), punta=(0.0, 0.074, 0.008), puno=True, puas=0.028, sobra=0.14, fases=dict(alarga=0.55, posa=0.16, tira=0.85, levanta=0.24)),
    "excavadora": dict(objeto="excavadora", gesto="cazo", lejos=2.3, ancho=0.62, clava=0.30, litros=110.0, largo=2.0, pisa=0.0, lado=0.0, radio=(0.02, 0.02), fases=dict(apunta=1.7, clava=0.9, palanca=1.3, levanta=1.4, echa=1.0, vuelve=1.5)),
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
    "capa": dict(planta="rectangulo", largo=1.10, ancho=0.85, hondo=0.13, medida="largo"),
    "monton": dict(planta="elipse", largo=0.90, ancho=0.90, hondo=0.30, medida="largo"),
    "bancal": dict(planta="rectangulo", largo=1.50, ancho=0.70, hondo=0.08, medida="largo"),
    "trozo": dict(planta="elipse", largo=0.95, ancho=0.62, hondo=0.14, medida="largo"),
}
# lo que se llena. cabe: litros a rás · dentro: cómo es por dentro, (radio abajo, radio arriba, fondo, borde) si es redondo, o (medio ancho, [(y, altura del fondo)…], borde) si es una cuba
RECIPIENTES = {"cubo": dict(objeto="cubo", dentro=(0.116, 0.140, 0.030, 0.262), cabe=11.0, aparte=0.20), "carretilla": dict(objeto="carretilla_vacia", dentro=(0.268, [(-0.42, 0.615), (-0.24, 0.335), (0.26, 0.335), (0.46, 0.595)], 0.60), cabe=88.0, aparte=0.62)}
DICEN_RECIPIENTE = {"cubo": ("cubo", "cubos", "balde", "baldes", "cubeta", "tobo"), "carretilla": ("carretilla", "carretillas", "carreta")}
DICEN_FORMA = {"hoyo": ("hoyo", "hoyos", "agujero", "agujeros", "hueco", "socavon", "foso", "fosa", "hoyito"), "zanja": ("zanja", "zanjas", "trinchera", "canal", "acequia", "cuneta"), "cimiento": ("cimiento", "cimientos", "cimentacion"),
               "tumba": ("tumba", "sepultura", "fosa comun"), "pozo": ("pozo", "pozos"), "surco": ("surco", "surcos"), "charca": ("charca", "estanque", "laguna"), "monton": ("monton", "monticulo"), "bancal": ("bancal", "parcela", "huerto entero", "parterre")}
PLANTA = {**dict.fromkeys(("redondo", "redonda", "circular"), ("elipse", True)), **dict.fromkeys(("cuadrado", "cuadrada"), ("rectangulo", True)), "rectangular": ("rectangulo", False), "ovalado": ("elipse", False), "ovalada": ("elipse", False)}      # su planta, y si va igual de largo que de ancho

# hecho: ya se sabe hacer. Los que no, se cambian por `parecido`
VERBOS = {
    "cavar": dict(dice=("cavar", "excavar", "ahondar", "escarbar"), hecho=True, forma="hoyo", herramienta="pala"),
    "tapar": dict(dice=("tapar", "rellenar", "cubrir", "enterrar"), otras="entierran?", hecho=True, forma="hoyo", herramienta="pala"),
    "plantar": dict(dice=("plantar", "trasplantar"), otras="siembran?|sembrar|sembrando", hecho=True, forma="hoyo", herramienta="pala"),
    "nivelar": dict(dice=("nivelar", "allanar", "aplanar", "alisar", "igualar"), hecho=True, forma="bancal", herramienta="rastrillo"),
    "picar": dict(dice=("picar",), hecho=True, forma="trozo", herramienta="pico"),
    "labrar": dict(dice=("labrar", "mullir", "ahuecar"), hecho=True, forma="bancal", herramienta="azada"),
    "rastrillar": dict(dice=("rastrillar",), hecho=True, forma="bancal", herramienta="rastrillo"),
    "llenar": dict(dice=("llenar", "cargar"), hecho=True, forma="monton", herramienta="pala"),
    "desenterrar": dict(dice=("desenterrar",), otras="desentierran?", hecho=True, forma="hoyo", herramienta="pala"),
    "palear": dict(dice=("palear",), hecho=True, forma="capa", herramienta="pala"),
}
# con qué gesto se hace cada cosa, si no es el de la herramienta: con una azada o el revés de una pala también se iguala el suelo; con un rastrillo no se cava
# y en cuáles la tierra no se va a ningún sitio: se rompe, y se queda donde estaba, suelta y algo más alta
EN_SU_SITIO = {"picar", "labrar"}; REMOVER, REMOVER_OTRAS = ("remover", "voltear", "ablandar", "airear"), "remueven?|remuevo"      # «remueve la tierra»: labrar, si lo que sigue es un material
ROMPER, DURO = ("romper", "partir", "quebrar"), "|".join(sorted((p for k in ("roca", "tierra") for p in DICEN_MATERIAL[k]), key=len, reverse=True))      # «rompe el asfalto»: picar, si es lo que se pisa. Una piedra que se rompe con un martillo es otra cosa
A_RAS = {"nivelar", "rastrillar"}; ESCONDE = "cofre"      # y lo que hay debajo, si no lo dice
ABRIR = ("hacer", "abrir"); ABRIR_OTRAS = "hizo|hicieron|haz|hagan?"      # «hace un hoyo», «abren una zanja»: cavar, si lo que sigue es una forma
QUITAR = ("quitar", "retirar", "apartar", "despejar", "sacar")                      # «quita la nieve»: palear, si lo que sigue es un material
JUNTAR_OTRAS = "recojan?|recojo"; JUNTAR = ("juntar", "amontonar", "recoger", "barrer", *QUITAR); SUELTO = "|".join(p for k, q in DICEN_MATERIAL.items() if MATERIALES[k].get("suelto") for p in q)      # «junta las hojas»: con el rastrillo
ECHAR = ("dejar", "echar", "tirar", "botar", "amontonar", "apilar", "lanzar", "acumular"); AUXILIAR = r"(?:(?:esta|estan) (?:(?:empezando|comenzando|volviendo) a|(?:terminando|tratando|acabando) de|intentando)|esta|estan|siguen?|(?:(?:se )?(?:empiezan?|comienzan?|ponen?|van?|vuelven?|echan?|disponen?)|ayudan?) a|(?:terminan?|acaban?|tratan?) de|intentan?|consiguen?|logran?|quieren?|deciden?|pueden?|deben?|suelen?|(?:tiene|tienen) que|no (?:paran?|dejan?|cesan?) de)"
YA = {"sigue": 0.4, "siguen": 0.4, "vuelve": 0.4, "vuelven": 0.4, "termina": 0.75, "terminan": 0.75, "terminando": 0.75, "acaba": 0.75, "acaban": 0.75}      # «termina de cavar»: lo que ya estaba hecho

LUGARES = {"playa": dict(dicen=("playa", "orilla", "orilla del mar", "costa", "mar"), material="arena", escenario="vacio", agua="mar"), "bosque": dict(dicen=("bosque", "monte", "selva", "campo", "claro del bosque"), escenario="bosque"),
           "jardin": dict(dicen=("jardin", "patio", "parque"), material="cesped", escenario="jardin"), "huerto": dict(dicen=("huerto", "huerta", "invernadero"), material="tierra_humeda", escenario="huerto"),
           "obra": dict(dicen=("obra", "solar", "construccion"), escenario="obra"), "cementerio": dict(dicen=("cementerio",), escenario="cementerio"), "desierto": dict(dicen=("desierto",), material="arena", escenario="vacio")}
TIEMPO = {"hora_dia": {"amanecer": ("amanecer", "alba", "amanece", "sale el sol", "el sol sale", "salida del sol"), "manana": ("por la manana", "en la manana", "de manana", "esta manana"), "mediodia": ("mediodia", "medio dia"), "tarde": ("por la tarde", "en la tarde", "tarde"),
                       "atardecer": ("atardecer", "ocaso", "puesta de sol", "anochecer", "cae el sol", "se pone el sol", "el sol se pone", "el sol cae", "cae la tarde", "atardece", "anochece", "crepusculo"), "noche": ("noche", "madrugada", "medianoche", "nocturna", "nocturno", "luz de la luna", "la luna ilumina", "luna llena", "bajo la luna", "bajo las estrellas", "cielo estrellado")},      # antes la hora: en «se pone el sol», el sol no dice que haga bueno
          "condicion": {"nevada": ("bajo la nieve", "bajo una nevada", "bajo la nevada", "nevando", "nieva", "mientras nieva", "empieza a nevar", "comienza a nevar", "nevar", "cae la nieve", "la nieve cae", "cae nieve", "copos de nieve", "copos", "ventisca", "nevasca", "tormenta de nieve"),
                        "lluvia": ("bajo la lluvia", "lloviendo", "llueve", "lluvia", "mientras llueve", "empieza a llover", "comienza a llover", "llover", "llovizna", "diluvia", "diluvio", "aguacero", "chaparron", "chubasco"), "tormenta": ("tormenta", "bajo la tormenta", "temporal"), "niebla": ("niebla", "bruma"), "nublado": ("nublado", "dia gris"), "soleado": ("al sol", "sol", "pleno sol", "bajo el sol")}}
CUANTO_CAE = {"llovizna": 0.3, "chispea": 0.25, "lluvia fina": 0.35, "lluvia suave": 0.35, "lluvia ligera": 0.35, "lluvia fuerte": 0.9, "lluvia intensa": 0.95, "lluvia torrencial": 1.0, "llueve fuerte": 0.9, "llueve a cantaros": 1.0, "aguacero": 0.95, "chaparron": 0.9, "chubasco": 0.8, "diluvia": 1.0, "diluvio": 1.0, "nieva fuerte": 0.95, "ventisca": 1.0, "nevasca": 1.0, "tormenta de nieve": 1.0, "nevada fuerte": 0.95, "nevada suave": 0.35}      # cuánto llueve o nieva (la `intensidad` del clima), si lo dice
SIN_QUIEN = set("llueve llovizna diluvia chispea nieva graniza truena relampaguea amanece atardece anochece oscurece".split())      # lo que hace el tiempo no lo hace nadie: «Nieva sobre un pueblo»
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
CAMPOS = ("verbo", "quien", "herramienta", "material", "forma", "planta", "largo", "ancho", "hondo", "lado", "ritmo", "fuerza", "animo", "mano", "segundos", "clima", "lugar", "empezado", "elipsis", "plantilla", "que", "en", "agua", "junto", "desde", "con")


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


DE_A_DOS = set("gafas lentes anteojos botas zapatos zapatillas tenis sandalias guantes pantalones vaqueros jeans mallas rizos trenzas ojos rayas lunares cuadros flores años canas".split())      # se dicen en plural aunque sean de uno
YA_ES_UNO = set("autobus bus omnibus cactus paraguas rascacielos salvavidas parabrisas paracaidas oasis atlas virus gas res tres dos seis mas menos entonces jueves viernes lunes martes miercoles".split())      # acaban en «s» y son uno
def singular(w): return w if w.lower() in YA_ES_UNO or w.lower() == "autobús" else w[:-2] if re.search(r"[aeiou][rnlds]es$", w) else w[:-1] if w.endswith("s") and len(w) > 3 else w


SON = {"familia": ("padre de 38 años", "madre de 36 años", "hija", "hijo"), "pareja": ("hombre", "mujer"), "matrimonio": ("hombre de 50 años", "mujer de 48 años")}


def quienes(texto, varios=False):
    """«Regi», «Key y Regi», «dos hombres mayores», «un grupo de obreros»: [{"dice": …, "cuantos": n}]. Se queda como se ha escrito, que `reparto.py` lee la ropa y la cara. `varios`: el verbo va en plural."""
    r = []; texto = re.sub(r"[\s,;:]+$", "", texto.strip()); otro = rf"(?=(?:{'|'.join(sorted(EMPIEZA))})\s|[A-ZÁÉÍÓÚÑ])"
    if m := re.match(r"(?i)(?:l[oa]s\s+)?dos\s+(\w+)(.*?),?\s+un[oa]?\s+(.+?)\s+y\s+(?:el\s+|la\s+)?otr[oa]\s+(.+)$", texto): return [{"dice": f"{singular(m[1])}{m[2]} {x}", "cuantos": 1} for x in (m[3], m[4])]      # «dos mujeres, una mayor y otra joven»
    for q in re.split(rf"\s+y\s+{otro}" + (rf"|,\s*{otro}" if varios else ""), texto):
        m = re.match(rf"(?i)(?:l[oa]s\s+)?({'|'.join(k for k, v in NUMERO.items() if v >= 2)})\s+(?=\w)", q) or re.match(rf"(?i)({'|'.join(sorted(GRUPO, key=len, reverse=True))})\s+(?=\w)", q)
        if m: r.append({"dice": " ".join(singular(x) if x.lower() not in DE_A_DOS else x for x in q[m.end():].split()), "cuantos": int(NUMERO.get(m[1].lower()) or GRUPO[m[1].lower()])})
        elif q.strip(): r.append({"dice": re.sub(r"^(?:el|la)\s+", "", q, flags=re.I), "cuantos": 1})
    for x in list(r):                                          # «una familia» son cuatro
        k = next((k for k in SON if re.match(rf"(?i)(?:una?\s+)?{k}\b", x["dice"])), None)
        if k: i = r.index(x); r[i:i + 1] = [{"dice": y, "cuantos": 1} for _ in range(x["cuantos"]) for y in SON[k]]
    if varios and len(r) == 1 and r[0]["cuantos"] == 1 and (w := r[0]["dice"].split())[0].endswith("s"): r = [{"dice": " ".join(singular(x) for x in w), "cuantos": 2}]      # «soldados agotados cavan»
    return r


def _sujeto(antes, varios=False):
    """Lo que va antes del verbo, partido en quién y lo demás: «En la playa, Key» · «De noche un hombre mayor» · «Regi, cansado» · «Vemos a dos hombres». (como se ha escrito, llano)."""
    trozos, resto, quien = [[]], [], []; sitios = {w for T in (DICEN_MATERIAL, *TIEMPO.values(), {k: L["dicen"] for k, L in LUGARES.items()}) for ps in T.values() for p in ps for w in p.split() if len(w) > 3}
    for x in re.sub(r"([,;:()¡!¿?])", r" \1 ", antes).split():
        q = llano(x).replace("|", " ").split()
        if q: trozos[-1].append((x, q[0]))
        elif trozos[-1]: trozos.append([])
    nombre = lambda q: q[0][:1].isupper() and q[1] not in DELANTE | EMPIEZA | SIN_QUIEN and singular(q[1]) not in GENTE and not MV.estilo(q[1])
    animo = lambda c: any(MV.estilo(q[1]) for q in c) and all(MV.estilo(q[1]) or q[1] in MV.CUANTO or q[1] in ("y", "e", "que", "esta", "estan", "va", "van", "ya", "casi") for q in c)
    for c in trozos:
        if m := re.match(PRESENTA, " ".join(q[1] for q in c) + " "): c = c[len(m[0].split()):]
        if c and (c[0][1] in DELANTE | SIN_QUIEN or any(q[1] in CUANDO for q in c[1:3])):      # dónde, cuándo o con qué; y quién, si viene detrás sin coma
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
    for v, d in VERBOS.items(): donde += [(m.start(), m.end(), v) for m in re.finditer(rf"(?<= )(?<! un )(?<! una )(?<! el )(?<! con )(?<! su )(?:{AUXILIAR} )?(?:se )?{conjuga(*d['dice'], otras=d.get('otras', ''))}(?= )", t)]
    donde += [(m.start(), m.end(), "cavar") for m in re.finditer(rf"(?<= )(?:{AUXILIAR} )?{conjuga(*ABRIR, otras=ABRIR_OTRAS)}(?= (?:\w+ ){{0,3}}?(?:{formas}) )", t)]
    donde += [(m.start(), m.end(), "palear") for m in re.finditer(rf"(?<= )(?:{AUXILIAR} )?{conjuga(*QUITAR)}(?= (?:(?:la|el|las|los|toda|todo) )*(?:{materiales}) )", t)]
    donde += [(m.start(), m.end(), "rastrillar") for m in re.finditer(rf"(?<= )(?:{AUXILIAR} )?{conjuga(*JUNTAR, otras=JUNTAR_OTRAS)}(?= (?:(?:la|las|el|todas|toda|un|monton|de) )*(?:{SUELTO}) )", t)]
    donde += [(m.start(), m.end(), "labrar") for m in re.finditer(rf"(?<= )(?:{AUXILIAR} )?{conjuga(*REMOVER, otras=REMOVER_OTRAS)}(?= (?:(?:la|el|toda|todo|un|poco|de) )*(?:{materiales}|suelo|huert[oa]|parcela) )", t)]
    donde += [(m.start(), m.end(), "picar") for m in re.finditer(rf"(?<= )(?:{AUXILIAR} )?{conjuga(*ROMPER)}(?= (?:(?:la|el|las|los|un trozo de|trozos de) )+(?:{DURO}) )", t)]; donde.sort(key=lambda q: (q[0], q[2] != "rastrillar"))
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
            if v != T["verbo"] and (T["verbo"], v) != ("plantar", "tapar"): avisos.append(f"«{t[x:y].strip()}»: de momento, una frase es un trabajo; hago lo primero ({T['verbo']})"); T.setdefault("ademas", []).insert(0, v)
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
    if T.get("verbo") in ("llenar", "palear", "cavar"):        # dónde lo echa, si es a un recipiente
        q, t = _elige(t, DICEN_RECIPIENTE, r"(?:(?:en|dentro de|hasta llenar) )?(?:(?:un|una|el|la|los|las|su|sus|dos|tres|varios|varias) )?")
        if q: T["en"] = q
    if T.get("verbo") == "desenterrar": T["que"], t = _lo_de_debajo(t); T["que"] or T.pop("que")
    if T.get("verbo") in ("plantar", "desenterrar", "tapar", "cavar") and "que" not in T:      # lo que planta, lo que desentierra o lo que entierra
        for p, k in sorted([*COSA.items(), *((llano(p).strip(), k) for p, k in AG.DICEN.items())], key=lambda q: -len(q[0])):
            if k in HERRAMIENTAS or k == "piedra" or T["verbo"] == "cavar" and k not in SE_PLANTA: continue
            m, t = _saca(t, rf"(?<= )(?:(?:un|una|el|la|los|las|su|sus|unos|unas|dos|tres) )?{p}(?:s|es)?(?= )")
            if m: T["que"] = k; break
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
    if T.get("verbo") in ("tapar", "plantar"): raro = [x for x in raro if x not in ("raices", "raiz", "tronco", "base", "pie")]
    if raro: avisos.append(f"de la indicación no entiendo «{'», «'.join(dict.fromkeys(raro))}»; sale sin eso")
    return T


def _lo_de_debajo(t):
    """Lo que se desentierra: lo que va detrás del verbo, sea lo que sea («una estatua», «los huesos de un dinosaurio»). (su nombre o None, el texto sin él)."""
    m = re.match(r" (?:(?:un|una|unos|unas|el|la|los|las|su|sus|dos|tres|varios|varias) )?([a-z]+)( del tesoro| del tiempo| de (?:un |una )?[a-z]+)?(?= )", t); de = {p.split()[0] for q in (DICEN_MATERIAL, DICEN_FORMA) for p, _ in _opciones(q)} | VACIAS | {"con", "junto", "en"}
    if not m or m[1] in de or m[1] in TALLA: return None, t
    n = singular(m[1]); k = COSA.get(n) or COSA.get(m[1]) or next((k for p, k in AG.DICEN.items() if llano(p).strip() in (n, m[1])), None); fin = m.end() if not k or m[2] in (" del tesoro", " del tiempo") else m.end(1); return k or n + (m[2] or "").replace(" de un ", " de ").replace(" de una ", " de "), " " + t[fin:].lstrip() if fin < len(t) else " "


def enterrado(que):
    """Lo que hay debajo, sea lo que sea: cómo se llama en la librería, lo que mide como está en el hoyo y cómo se ha girado para tumbarlo, a lo largo. De lo que no se sabe coger, lo que suele medir (tipos.MIDEN); si aún no está modelado, sale con su bulto."""
    if que in AG.COSAS: q = AG.COSAS[que]; o, tam, forma = q["objeto"], q["tam"], "bola" if q.get("forma") == "bola" else None
    else: m = TP.mide_ella(que); o, tam, forma = que, m[:3] if m else (0.45, 0.32, 0.30), m and m[3]
    x, y, z = tam; gi = (0, 0)
    if z > 1.3 * max(x, y): x, z, gi = z, x, (90, 0)            # lo que se tiene de pie, tumbado
    if y > 1.05 * x: x, y, gi = y, x, (gi[0], 90)
    return dict(objeto=o, suyo=tuple(tam), forma=forma, tam=(x, y, z), gira=gi, redondo=forma in ("bola", "cilindro") or abs(x - y) < 0.06 * x and x < 0.6)


def raros(texto) -> list:
    """Las palabras de una frase que no son de un trabajo: las que puede entender otro (el sitio, las cosas)."""
    av = []; frase(texto, av); return [llano(x).strip() for a in av if "no entiendo" in a for x in re.findall(r"«([^»]+)»", a)]


COSA = {"tesoro": "cofre", "cofre del tesoro": "cofre", "arbol joven": "arbolito", "frutal": "arbolito", "rosal": "flor", "rosas": "flor", "flores": "flor", "planta": "arbolito", "arboles": "arbolito", "semilla": "flor", "semillas": "flor", **dict.fromkeys(("tomate", "tomatera", "lechuga", "maiz", "papa", "patata", "zanahoria", "cebolla", "calabaza", "verdura", "hortaliza", "legumbre", "hierbabuena", "girasol", "tulipan", "margarita", "clavel", "cafe", "fresa", "pimiento", "aji", "yuca", "frijol"), "flor")}      # con otros nombres
SE_PLANTA = ("arbolito", "flor")


def _alrededor(q, material, hondo):
    """El hoyo con que se ve algo enterrado: lo que mide, más lo que se abre la boca con esa hondura. La arena seca se queda tendida, y hay que abrir mucho más que en tierra."""
    p = MATERIALES[material]["pared"]; flojo = p < 50; ma = hondo / np.tan(np.radians(p)) + 0.04; e = 1.08 if flojo and not q["redondo"] else 1.0; return dict(largo=round(float(min(q["tam"][0] + 2 * ma, 2.4) * e), 2), ancho=round(float(min(q["tam"][1] + 2 * ma, 1.10) * e), 2), hondo=round(hondo, 3), planta="elipse" if flojo or q["redondo"] else "rectangulo")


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
    v = _sabe("trabajo", T.get("verbo", "cavar"), VERBOS, {k: d["dice"] for k, d in VERBOS.items()}, avisos, pend)
    if v in EN_SU_SITIO and (T.get("forma") not in (None, "trozo", "bancal", "capa") or T.get("herramienta") == "excavadora"): T.setdefault("herramienta", VERBOS[v]["herramienta"]); v = "cavar"      # «pica un hoyo», «abre un surco labrando»: eso es sacar la tierra
    T["verbo"] = v; cl = T.setdefault("clima", {}); L = LUGARES.get(T.get("lugar"), {})
    m = _sabe("material", T.get("material") or L.get("material") or "tierra_humeda", MATERIALES, DICEN_MATERIAL, avisos, pend)
    if cl.get("condicion") in ("lluvia", "tormenta"): m = {"tierra": "tierra_humeda", "arena": "arena_humeda"}.get(m, m)      # llueve: seca no está
    if m == "arena" and T.get("junto"): m = "arena_humeda"      # junto al agua
    if v == "rastrillar" and m == "cesped": m = "hojas"         # la hierba no se arranca: se junta lo que hay encima
    if m == "hojas" and v == "palear": v = T["verbo"] = "rastrillar"; T.pop("forma", None)
    elif m == "hojas" and v != "rastrillar": m = "cesped"
    h = T["herramienta"] = _sabe("herramienta", T.get("herramienta") or VERBOS[v]["herramienta"], HERRAMIENTAS, DICEN_HERRAMIENTA, avisos, pend); T["material"] = m
    if m == "hojas" and h != "rastrillo": avisos.append("las hojas se juntan con un rastrillo"); h = T["herramienta"] = "rastrillo"
    if h == "rastrillo" and v not in A_RAS: avisos.append(f"con un rastrillo no se puede {v}: lo que hace es igualar el suelo"); v = T["verbo"] = "rastrillar"; T.pop("forma", None)
    if h in ("pico", "azada") and v in ("tapar", "plantar", "llenar", "palear"): avisos.append(f"con {'un pico' if h == 'pico' else 'una azada'} no se carga la tierra: lo hace con la pala"); h = T["herramienta"] = "pala"
    if v in A_RAS and h in ("pico", "excavadora"): avisos.append("para igualar el suelo, un rastrillo"); h = T["herramienta"] = "rastrillo"
    T["gesto"] = "arrastre" if v in A_RAS and h != "manos" else HERRAMIENTAS[h]["gesto"]; de = VERBOS[v]["forma"] if v != "palear" or m in ("nieve", "arena", "arena_humeda", "grava") else "monton"; f = T["forma"] = _sabe("forma", T.get("forma") or de, FORMAS, DICEN_FORMA, avisos, pend); F = dict(FORMAS[f]); igual = ta.get("igual")
    if v in ("llenar", "palear") and T.get("en") or v == "llenar": T["en"] = _sabe("recipiente", T.get("en") or "cubo", RECIPIENTES, DICEN_RECIPIENTE, avisos, pend)
    if m == "hojas": F.update(largo=2.0, ancho=0.80)
    if h == "manos" and f in ("hoyo", "monton"): F.update({k: F[k] * x for k, x in dict(largo=0.76, ancho=0.80, hondo=0.64).items()})      # con las manos, más pequeño
    if v == "labrar": F.update(hondo=0.12)
    if v in EN_SU_SITIO and h == "manos": F.update(largo=0.60, ancho=0.42, hondo=0.08)
    if h == "excavadora" and v not in ("llenar", "palear"): F.update({k: max(F[k], x) for k, x in dict(largo=2.2, ancho=0.80, hondo=0.90).items()})
    if v in ("plantar", "desenterrar"):                        # tiene que caber lo que se planta, o lo que está debajo
        c = T.get("que"); T["que"] = c if c in AG.COSAS else (AG.busca(str(c)) or (str(c) if v == "desenterrar" else "arbolito")) if c else "arbolito" if v == "plantar" else ESCONDE
        if v == "plantar": F.update(largo=0.60, ancho=0.52, hondo=0.31)
        else: q = enterrado(T["que"]); tapa, T["asoma"] = (0.08, round(min(0.28 * q["tam"][2], 0.11), 3)) if MATERIALES[m]["pared"] < 50 else (0.15, round(min(0.55 * q["tam"][2], 0.28), 3)); x = _alrededor(q, m, tapa + T["asoma"]); F.update({k: max(F[k], w) if h == "excavadora" and k != "planta" else w for k, w in x.items()})
    if (p := T.get("planta")) and p not in ("elipse", "rectangulo"): p, igual = PLANTA.get(llano(p).strip(), (None, igual)); p or avisos.append(f"planta «{T['planta']}»: aquí, elipse o rectangulo")
    F["planta"] = T["planta"] = p or F["planta"]
    if aprobado and ya is None and pl is not False: ya = aprobado(dict(verbo=v, herramienta=T["herramienta"], material=m, forma=f), None)
    pon = (ya or {}).get("pon", {}); T["plantilla"] = ya and ya["nombre"]; med = {k: (F[k] if k in ta["por"] else pon.get(k, F[k])) * ta["por"].get(k, 1.0) for k in ("largo", "ancho", "hondo")}; d = dict(ta["dice"])
    if "" in d: d.setdefault(F["medida"], d.pop(""))
    if igual: x = max([d[k] for k in ("largo", "ancho") if k in d], default=(med["largo"] + med["ancho"]) / 2); d["largo"] = d["ancho"] = x
    if F["planta"] == "elipse" and ("largo" in d) != ("ancho" in d): x = d.get("largo") or d["ancho"]; d["largo"], d["ancho"] = x, x * F["ancho"] / F["largo"]      # «un hoyo de un metro», «de 80 cm de ancho»: de lado a lado
    if "hasta" in d: d["hondo"] = d.pop("hasta") * alto
    if v == "desenterrar" and "hondo" in d: med.update({k: w for k, w in _alrededor(enterrado(T["que"]), m, float(d["hondo"])).items() if k in ("largo", "ancho")})      # cuanto más abajo está, más ancha es la boca
    med.update({k: float(x) for k, x in d.items() if k in med}); med.update({k: float(C[k]) for k in med if isinstance(C.get(k), (int, float))})
    for k, (a, b) in dict(largo=(0.24, 12.0), ancho=(0.20, 4.0), hondo=(0.08, 2.0)).items():
        if not a <= med[k] <= b: avisos.append(f"{k} de {med[k]:.2f} m: aquí va de {a} a {b}"); med[k] = float(np.clip(med[k], a, b))
    T.update({k: round(x, 3) for k, x in med.items()}); T["mano"] = "izquierda" if str(T.get("mano", "")).startswith(("i", "z")) else "derecha" if T.get("mano") else None; T["lado"] = LADOS.get(llano(T.get("lado") or "").strip()) or {"izquierda": "derecha", "derecha": "izquierda"}.get(T["mano"]) or ("izquierda" if az.random() < 0.7 else "derecha")      # quien es diestro echa la tierra a su izquierda
    if T.get("agua") is None: T["agua"] = bool(T.get("junto")) or cl.get("condicion") in ("lluvia", "tormenta")      # junto al mar, el agua está ahí debajo; y si llueve, se junta en el fondo
    T["agua"] = "mana" if T["agua"] and (T.get("junto") or cl.get("condicion") not in ("lluvia", "tormenta")) else "llueve" if T["agua"] else None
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


def entre_todos(W, n):
    """Si caben los `n` abriendo lo mismo, uno al lado del otro: los campos que cambian (el largo, si no lo han dicho y así caben). None si cada uno tiene que abrir lo suyo."""
    if n < 2 or W.get("verbo") not in ("cavar", *EN_SU_SITIO) and not (W.get("verbo") == "palear" and W["forma"] != "monton") or W.get("gesto") == "cazo": return None
    if W["largo"] / n >= 0.80: return {}
    return {"largo": round(1.15 * n, 2)} if FORMAS[W["forma"]]["largo"] == W["largo"] and W["forma"] in ("zanja", "cimiento", "surco", "capa", "trozo", "bancal") else None


def escena(J, avisos, nombres=()):
    """Un JSON de `escena.py` que solo trae `"indicacion"`, con lo que falta para montarlo. Lo que el JSON ya dice se queda como está. `nombres`: los de quienes ya existen, por si la frase no deja claro quién."""
    dice = J.get("indicacion")
    if not dice: return J
    T = frase(str(dice), []); J.setdefault("escenario", {}); J.setdefault("superficie", {}); J.setdefault("salida", {}); cl = J["escenario"].setdefault("clima", {}) if isinstance(J["escenario"], dict) else {}; L = LUGARES.get(T.get("lugar"), {}); lleno = lee(dice, J.get("trabajo") if isinstance(J.get("trabajo"), dict) else None); M = MATERIALES[lleno.get("material") or "tierra"]
    for k, x in (T.get("clima") or {}).items(): cl.setdefault(k, x)
    if "descripcion" not in J["escenario"]: J["escenario"].setdefault("tipo", L.get("escenario") or ("calle" if re.search(r" (?:asfalto|acera|calle|calzada|carretera|pavimento|adoquines|baldosas) ", llano(dice)) else None) or {"hierba": "campo", "arena": "vacio", "nieve": "vacio"}.get(M["suelo"], "huerto"))
    fuera = lleno.get("verbo") == "llenar" or lleno.get("verbo") == "palear" and lleno.get("forma") == "monton"; J["superficie"].setdefault("tipo", MATERIALES[fuera and L.get("material") or lleno.get("material") or "tierra"]["suelo"])      # «llena una carretilla de tierra en el jardín»: la tierra está en su montón, y el suelo es el del jardín
    J["salida"].setdefault("resolucion", "1080x1920"); J["salida"].setdefault("duracion_segundos", lleno.get("segundos") or 14)
    if lleno.get("gesto") == "cazo" and not J.get("personajes"):      # una máquina trabaja sola: a quien la lleva no se le ve
        lleno["quien"] and avisos.append(f"{lleno['quien'][0]['dice']} va dentro de la cabina: se ve la excavadora"); J["maquinas"] = J.get("maquinas") or [{"que": "excavadora", "trabajo": {"indicacion": str(dice), **(J["trabajo"] if isinstance(J.get("trabajo"), dict) else {})}}]; J["personajes"] = []; return J
    if not J.get("personajes"):
        for q in lleno["quien"]:
            de, _, mas = q["dice"].partition(","); n = next((n for n in nombres if llano(n) == llano(de)), None)
            if n: q["dice"] = n; mas and avisos.append(f"{n} ya es quien es: «{mas.strip()}» no le cambia nada")      # «Regi, el granjero»
        J["personajes"] = [{"personaje_id": (re.sub(r"\W+", "_", q["dice"].strip()) or "persona") + (f"_{i + 1}" if q["cuantos"] > 1 else ""), "descripcion": q["dice"], **({"trabajo": {"animo": " y ".join(x for x in (q["animo"], T.get("animo")) if x)}} if len(lleno["quien"]) > 1 and q.get("animo") else {})}
                           for q in lleno["quien"] for i in range(q["cuantos"])]
        if not J["personajes"] and (n := next((n for n in nombres if f" {llano(n).strip()} " in llano(dice)), None)): J["personajes"] = [{"personaje_id": n, "descripcion": n}]
        if not J["personajes"]: avisos.append("la indicación no dice quién lo hace: sale una persona cualquiera"); J["personajes"] = [{"personaje_id": "persona"}]
    if not any(isinstance(p, dict) and (p.get("trabajo") or {}) and (not isinstance(p["trabajo"], dict) or p["trabajo"].keys() - {"animo"}) for p in J["personajes"]):
        n = len(J["personajes"]); x = entre_todos(lleno, n)
        if x is not None:                                      # la misma zanja, entre todos: el trabajo lo lleva el primero, y los demás van con él
            de = J["personajes"][0].setdefault("personaje_id", "persona_1"); suyo = lambda p: p.get("trabajo") if isinstance(p.get("trabajo"), dict) else {}
            for i, p in enumerate(J["personajes"]): p["trabajo"] = {"indicacion": str(dice), **x, **suyo(p), **(J["trabajo"] if isinstance(J.get("trabajo"), dict) else {})} if i == 0 else {"con": de, **suyo(p)}
        fuera = n > 1 and not T.get("lado") and not T.get("mano")      # si son varios y no lo dice, cada uno hacia fuera: en medio quedan los hoyos, y no los montones
        for i, p in enumerate(J["personajes"]): p["trabajo"] = {"indicacion": str(dice), **({"lado": "derecha" if 2 * i < n - 1 else "izquierda"} if fuera else {}), **(p.get("trabajo") or {}), **(J["trabajo"] if isinstance(J.get("trabajo"), dict) else {})} if x is None else p["trabajo"]
    for p in J["personajes"]:                                  # llega limpio: lo que se ensucie, que sea trabajando
        if isinstance(p, dict) and p.get("trabajo") and not p.get("estado"): p["estado"] = {"barro": 0.0, "polvo": round(0.25 * M["polvo"], 2)}
    return J


if __name__ == "__main__":
    import json
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2: sys.exit(__doc__)
    T = lee(" ".join(sys.argv[1:])); avisos = T.pop("avisos"); T.pop("pendientes"); print(json.dumps(T, ensure_ascii=False, indent=1)); [print("aviso:", x) for x in avisos]
