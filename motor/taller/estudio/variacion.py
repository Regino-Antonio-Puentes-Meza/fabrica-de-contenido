"""De lo que pide el orquestador a un personaje, en dos partes. Sin Blender, y la misma petición da siempre lo mismo.

- El **cuerpo**: la malla y el esqueleto (sexo, complexión, edad y la cara de partida). Es genérico: se fabrica una vez, y lo comparten todos
  los personajes que lo tengan igual.
- La **capa**: todo lo demás, en números y nombres (piel, pelo, ojos, ropa, rasgos de la cara, altura). `capa.py` la aplica encima del cuerpo en
  la escena, con propiedades, drivers y Shape Keys; el pelo y las prendas que falten las añade `armario.py` al cuerpo, y ahí se quedan.

Lo que no se dice sale de la semilla, cada cosa por su lado: pedir otra ropa no le cambia la cara a nadie."""
import copy
import hashlib
import json
import math
import random
import re
from pathlib import Path

import rasgos as RG

COMPLEXION = {"delgado": (0.28, 0.40), "normal": (0.47, 0.50), "medio": (0.47, 0.50), "atletico": (0.45, 0.78), "robusto": (0.72, 0.68), "corpulento": (0.88, 0.58), "gordo": (1.0, 0.45), "embarazada": (0.55, 0.45)}      # peso, músculo
FLACO = {"flaco": "delgado", "esbelto": "delgado", "fino": "delgado", "grueso": "corpulento", "obeso": "gordo", "panzon": "gordo", "barrigon": "gordo", "fuerte": "atletico", "musculoso": "atletico", "fornido": "robusto", "rechoncho": "gordo", "mediano": "medio"}
# lo que el peso de MakeHuman no da: la barriga, el pecho hondo, la papada
VOLUMEN = {"corpulento": {"stomach/stomach-pregnant-incr": 0.22, "torso/torso-scale-depth-incr": 0.25}, "gordo": {"stomach/stomach-pregnant-incr": 0.5, "torso/torso-scale-depth-incr": 0.5, "torso/torso-scale-horiz-incr": 0.35, "hip/hip-scale-horiz-incr": 0.35, "hip/hip-scale-depth-incr": 0.3, "neck/neck-double-incr": 0.6, "neck/neck-scale-horiz-incr": 0.4, "cheek/l-cheek-volume-incr": 0.6, "cheek/r-cheek-volume-incr": 0.6}, "embarazada": {"stomach/stomach-pregnant-incr": 0.95}}
EDADES = (6, 9, 13, 17, 23, 32, 42, 52, 62, 72, 82)      # a la más cercana: cada una es un cuerpo que se fabrica una vez
# el color de la piel sin luz ninguna, no el que se ve en una foto: la piel clara y la oscura de una carta de color son #c29682 y #735244. Más claras que esto salían de porcelana, y las claras van con más color
# que en la carta: al sol, la foto (AgX) se lo quita, y con el justo la cara y las manos quedaban como de tiza, sin sangre (29-12-2026)
PIEL = {"muy_claro": "#d69f83", "claro": "#cc9576", "medio_claro": "#c08a69", "medio": "#b07e5e", "moreno": "#98674f", "oscuro": "#7a503c", "muy_oscuro": "#553729"}
IGUAL_PIEL = {"palido": "muy_claro", "muy_palido": "muy_claro", "blanco": "claro", "rosado": "claro", "trigueno": "medio_claro", "triguena": "medio_claro", "bronceado": "medio", "canela": "medio", "aceitunado": "medio_claro", "mestizo": "medio", "mulato": "moreno", "marron": "moreno", "morena_clara": "medio", "moreno_claro": "medio", "negro": "oscuro", "ebano": "muy_oscuro", "muy_moreno": "oscuro", "intermedio": "medio"}
PELO = {"negro": "#17110f", "oscuro": "#251b16", "castano": "#4b3427", "castano_claro": "#73523a", "castano_oscuro": "#33231b", "pelirrojo": "#8a4a2c", "cobrizo": "#9c5a34", "rubio": "#bf9c64", "rubio_oscuro": "#96784f", "rubio_platino": "#dbcba6", "platino": "#dcd3c0", "gris": "#9c9893", "canoso": "#c9c5bf", "blanco": "#eceae6", "moreno": "#251b16", "marron": "#4b3427", "rojo": "#8a4a2c"}      # apagados: el pelo sale del color que se le pide, y uno castaño con más color se ve naranja
OJOS = {"marron": "#5a3a22", "castano": "#5a3a22", "cafe": "#4a2c19", "oscuro": "#33200f", "negro": "#24160c", "miel": "#85603a", "avellana": "#74623f", "verde": "#6f7a56", "azul": "#5f7d95", "celeste": "#8aa5b8", "gris": "#80888b"}      # los claros, apagados: el material los aviva
COLOR = {"naranja": "#e06a1b", "rojo": "#b3121d", "azul": "#2f6fb5", "azul_marino": "#27345a", "azul_claro": "#8fb8dc", "celeste": "#8fc3e0", "turquesa": "#2f9c9a", "amarillo": "#e0b02a", "mostaza": "#c08a24", "verde": "#3f7a45", "verde_oliva": "#6b6b35", "verde_militar": "#565a38", "gris": "#7c8086", "gris_claro": "#b4b7ba", "gris_oscuro": "#45484e", "negro": "#1a1a1d", "blanco": "#e9e6df", "crema": "#ddd0b4", "marron": "#6b4a34", "cafe": "#5a3d2a", "rosa": "#dca0b0", "fucsia": "#b8307a", "morado": "#6d4a86", "lila": "#a48cc0", "violeta": "#6a4a9a", "caqui": "#a08a5c", "beige": "#cdb893", "burdeos": "#6a1c2a", "granate": "#6a1c2a", "vino": "#6a1c2a", "coral": "#dc6a58", "salmon": "#e09a84", "dorado": "#b8923c", "plateado": "#a8abb0", "vaquero": "#4a6488", "terracota": "#a85a3a"}
TINTE = {**COLOR, **PELO}                                       # el pelo, natural o teñido: «pelo azul»
# peinado: (el de pelo.py, hasta dónde llega si no se dice: metros desde los ojos; None, el suyo)
PEINADO = {"corto": ("corto", None), "degradado": ("degradado", None), "ondulado_corto": ("ondulado_corto", None), "corto_ondulado": ("ondulado_corto", None), "arreglado": ("degradado", None), "pincho": ("degradado", None), "tupe": ("corto", None), "rapado": ("rapado", None), "calvo": (None, None), "sin_pelo": (None, None), "melena": ("melena", None), "media_melena": ("melena", None), "flequillo": ("melena", None), "largo": ("largo", None), "liso": ("largo", None), "lacio": ("largo", None), "liso_largo": ("largo", -0.24), "largo_liso": ("largo", -0.24), "ondulado": ("rizado_largo", None), "rizado_largo": ("rizado_largo", None), "largo_rizado": ("rizado_largo", None), "rizos": ("rizos_sueltos", None), "rizos_sueltos": ("rizos_sueltos", None), "tirabuzones": ("rizos_sueltos", None), "afro": ("afro", None), "rizado": ("afro", None), "coleta": ("coleta", None), "mono": ("mono_bajo", None), "recogido": ("coleta", None)}
PEINADO.update({"mono_alto": ("mono_alto", None), "mono_bajo": ("mono_bajo", None), "trenza": ("trenza", None), "trenzas": ("trenzas", None), "trenzado": ("trenza", None)})
CORTOS = ("corto", "degradado", "ondulado_corto", "rapado", "afro")
# lo menor del pelo: no cambia el corte ni el color, así que vale también para un personaje fijo
RECOGIDO = {"rizos_sueltos": "coleta_rizada", "rizado_largo": "coleta_rizada", "largo": "coleta", "melena": "coleta"}
RIZADO = ("afro", "rizado_largo", "rizos_sueltos")
# el moño, alto o en la nuca: es otra forma de ir recogido (`recogido: "mono_alto"`), así que debajo sigue su pelo, y liso o rizado sale el suyo
MONO = {**{a + b: "mono_" + c for a, de in (("mono", "bajo"), ("rodete", "bajo"), ("chongo", "alto")) for b, c in (("", de), ("_alto", "alto"), ("_en_lo_alto", "alto"), ("_bajo", "bajo"), ("_en_la_nuca", "bajo"))}, "chonguito": "mono_alto"}
MENOR = {"recogido": ("recogido", True), "atado": ("recogido", True), "coleta": ("recogido", True), "mono": ("recogido", "mono_bajo"), "suelto": ("recogido", False), "mojado": ("mojado", 1.0), "empapado": ("mojado", 1.0), "humedo": ("mojado", 0.5), "seco": ("mojado", -1.0), "amotilado": ("lados", 0.0), "motilado": ("lados", 0.0), "rebajado": ("lados", 0.0), "peludo": ("lados", 0.75), "crecido": ("lados", 0.75)}
# la barba y el bigote con volumen (barba.py). De cada forma, el largo que lleva si no se dice, de 0 a 1 (`MIDE`: los metros de 0 y cuántas veces más es 1), y otras palabras con que se pide
BARBA = {"completa": 0.5, "collar": 0.3, "candado": 0.25, "perilla": 0.4, "patillas": 0.15}
IGUAL_BARBA = {"cerrada": "completa", "entera": "completa", "marinero": "collar", "chivo": "perilla"}
BIGOTE = {"corriente": 0.45, "fino": 0.1, "poblado": 0.6, "manillar": 0.9}
IGUAL_BIGOTE = {"normal": "corriente", "corto": "fino", "delgado": "fino", "recortado": "fino", "pequeno": "fino", "grande": "poblado", "grueso": "poblado", "espeso": "poblado", "tupido": "poblado", "frondoso": "poblado", "ancho": "poblado", "largo": "poblado", "morsa": "poblado", "retorcido": "manillar", "enroscado": "manillar", "curvado": "manillar", "manubrio": "manillar", "puntas_hacia_arriba": "manillar", "puntas_arriba": "manillar"}
LARGO_BARBA = {"muy_corto": 0.1, "recortado": 0.15, "arreglado": 0.2, "cuidado": 0.2, "corto": 0.25, "medio": 0.5, "mediano": 0.5, "poblado": 0.6, "espeso": 0.6, "tupido": 0.6, "frondoso": 0.65, "grande": 0.65, "largo": 0.75, "muy_largo": 1.0}
MIDE = {"barba": (0.0035, 27.1), "bigote": (0.003, 11.7)}
CANOSO = {"canoso": 0.75, "entrecano": 0.35, "salpicado_de_canas": 0.3}
# cómo se las nombra, y lo que ya dice el nombre
SE_LLAMAN = {"barba": ("barba", {}), "barbas": ("barba", {"largo": 0.75}), "barbita": ("barba", {"largo": 0.15}), "barbudo": ("barba", {"largo": 0.6}), "barbuda": ("barba", {"largo": 0.6}), "sotabarba": ("barba", {"forma": "collar"}), **{n: ("barba", {"forma": "perilla"}) for n in ("perilla", "perillita", "chiva", "piocha")}, "candado": ("barba", {"forma": "candado"}), "patillas": ("barba", {"forma": "patillas"}),
             "bigote": ("bigote", {}), "bigotes": ("bigote", {}), "bigotito": ("bigote", {"forma": "fino"}), "bigoton": ("bigote", {"forma": "poblado"}), "bigotudo": ("bigote", {"forma": "poblado"}), "mostacho": ("bigote", {"forma": "poblado"})}
LARGO = {"mandibula": -0.055, "nuca": -0.075, "medio": -0.13, "hombros": -0.13, "por_los_hombros": -0.13, "largo": -0.24, "pecho": -0.24, "espalda": -0.28, "muy_largo": -0.31, "cintura": -0.31}

# las prendas: qué pieza CC0 es, en él y en ella. Una parte de arriba, una de abajo y un calzado se combinan como se quiera
ARRIBA = {"camiseta": ("male_casualsuit04", "female_casualsuit01"), "camiseta_larga": ("male_casualsuit02", "male_casualsuit02"), "camisa": ("male_casualsuit03", "female_elegantsuit01"), "chaqueta": ("male_casualsuit05", "male_casualsuit05"), "americana": ("male_elegantsuit01", "male_elegantsuit01")}
ABAJO = {"vaquero": ("male_casualsuit04", "female_casualsuit01"), "pantalon": ("male_elegantsuit01", "male_elegantsuit01"), "mallas": ("female_sportsuit01", "female_sportsuit01"), "falda": ("female_elegantsuit01", "female_elegantsuit01"), "corto": ("male_casualsuit04+corto", "female_casualsuit01+corto")}      # «+corto»: ese pantalón, cortado por encima de la rodilla (armario.py)
ALTAS = {"culturalibre_hero_boots_2", "culturalibre_heroine_boots_2"}      # el pantalón va por dentro
ENTERO = {"overol_industrial": ("male_worksuit01", "male_worksuit01")}
CALZADO = {"zapatillas": ("shoes05", "shoes05"), "zapatos": ("shoes04", "shoes04"), "zapatos_marrones": ("shoes01", "shoes01"), "botines": ("toigo_ankle_boots_male", "toigo_ankle_boots_female"), "botas": ("culturalibre_hero_boots_2", "culturalibre_heroine_boots_2"), "bailarinas": ("toigo_ballet_flats", "toigo_ballet_flats"), "sandalias": ("sandalias", "sandalias"), "descalzo": (None, None)}
# las que se cosen sobre el cuerpo (prendas.vestido): cuánto de largo (0, medio muslo; 0,5, la rodilla; 1, el tobillo), la manga (1, el codo; 1,9, la muñeca)…
COSIDO = {"vestido": dict(largo=0.5, manga=0.52, escote=0.30, vuelo=1.0, cierre="lazo", tela="raso"), "tunica": dict(largo=0.42, manga=1.85, escote=0.10, vuelo=0.7, cierre="cinturon", tela="lana"), "toga": dict(largo=0.95, manga=1.2, escote=0.16, vuelo=1.2, cierre="cinturon", tela="lana")}
# lo que se pide con una palabra: (arriba o entero, abajo, calzado); None, lo que toque
PRENDA = {"camiseta": ("camiseta", "vaquero", "zapatillas"), "camiseta_larga": ("camiseta_larga", "vaquero", "zapatillas"), "camisa": ("camisa", "vaquero", "zapatos"), "chaqueta": ("chaqueta", "vaquero", "botines"), "traje": ("americana", "pantalon", "zapatos"), "overol_industrial": ("overol_industrial", None, "botines"), "vestido": ("vestido", None, "bailarinas"), "tunica": ("tunica", "mallas", "botas"), "toga": ("toga", None, "sandalias")}
IGUAL_PRENDA = {"overol": "overol_industrial", "mono": "overol_industrial", "peto": "overol_industrial", "mono_de_trabajo": "overol_industrial", "uniforme_obra": "overol_industrial", "vestido_cruzado": "vestido", "vestido_largo": "vestido", "vestido_corto": "vestido", "casual": "camiseta", "remera": "camiseta", "playera": "camiseta", "henley": "camiseta_larga", "polo": "camiseta", "sueter": "camiseta_larga", "jersey": "camiseta_larga", "sudadera": "camiseta_larga", "abrigo": "chaqueta", "cazadora": "chaqueta", "chamarra": "chaqueta", "blusa": "camisa", "americana": "traje", "saco": "traje", "esmoquin": "traje", "sotana": "toga", "habito": "toga"}
IGUAL_ABAJO = {"jeans": "vaquero", "vaqueros": "vaquero", "tejanos": "vaquero", "pantalon_vaquero": "vaquero", "pantalones": "pantalon", "pantalones_cortos": "corto", "pantalon_corto": "corto", "short": "corto", "shorts": "corto", "bermudas": "corto", "bermuda": "corto", "leggings": "mallas", "malla": "mallas", "calzas": "mallas", "falda_tubo": "falda", "minifalda": "falda"}
IGUAL_CALZADO = {"zapatilla": "zapatillas", "deportiva": "zapatillas", "deportivas": "zapatillas", "tenis": "zapatillas", "zapato": "zapatos", "botin": "botines", "bota": "botas", "sandalia": "sandalias", "planos": "bailarinas"}
# estilos: conjuntos entre los que elige la semilla (arriba o entero, abajo, calzado, colores de arriba, colores de abajo)
ESTILO = {
    "casual": dict(el=[("camiseta", "vaquero", "zapatillas"), ("camiseta_larga", "vaquero", "zapatillas"), ("camisa", "vaquero", "zapatos_marrones"), ("chaqueta", "vaquero", "botines")], ella=[("camiseta", "vaquero", "zapatillas"), ("camisa", "vaquero", "bailarinas"), ("camiseta_larga", "falda", "bailarinas"), ("vestido", None, "bailarinas"), ("chaqueta", "vaquero", "botines")], arriba=["azul", "verde", "mostaza", "burdeos", "gris_claro", "blanco", "terracota", "turquesa", "coral"], abajo=[None, None, "negro", "beige"]),
    "formal": dict(el=[("americana", "pantalon", "zapatos")], ella=[("camisa", "falda", "bailarinas"), ("americana", "pantalon", "zapatos"), ("vestido", None, "bailarinas")], arriba=["azul_marino", "gris_oscuro", "negro", "burdeos"], abajo="igual"),
    "uniforme": dict(el=[("camisa", "pantalon", "zapatos")], ella=[("camisa", "pantalon", "zapatos")], arriba=["azul_marino", "caqui", "celeste", "verde_militar"], abajo=["azul_marino", "gris_oscuro", "negro"]),
    "trabajo": dict(el=[("overol_industrial", None, "botines")], ella=[("overol_industrial", None, "botines")], arriba=["azul", "naranja", "verde_oliva", "gris"], abajo=[None]),
    "invierno": dict(el=[("chaqueta", "vaquero", "botas"), ("chaqueta", "pantalon", "botines"), ("chaqueta", "vaquero", "botines")], ella=[("chaqueta", "mallas", "botas"), ("chaqueta", "vaquero", "botas"), ("chaqueta", "vaquero", "botines")], arriba=["azul_marino", "rojo", "mostaza", "verde_oliva", "burdeos", "gris_oscuro", "terracota", "azul", "negro"], abajo=["vaquero", "gris_oscuro", "negro", "marron"]),
    "verano": dict(el=[("camiseta", "corto", "zapatillas"), ("camisa", "corto", "sandalias"), ("camiseta", "corto", "sandalias"), ("camisa", "pantalon", "sandalias")], ella=[("vestido", None, "sandalias"), ("camiseta", "corto", "sandalias"), ("vestido_tirantes", None, "sandalias"), ("camisa", "falda", "sandalias"), ("camiseta", "falda", "zapatillas")],
                   arriba=["blanco", "celeste", "amarillo", "coral", "turquesa", "crema", "mostaza", "lila", "verde"], abajo=["beige", "blanco", None, "caqui", "azul_claro"], segundo=["blanco", "azul_marino", "crema", "amarillo", "coral"], dibujo=["liso", "flores", "liso", "rayas", "lunares", "liso", "hojas", "cuadros"]),
    "deportivo": dict(el=[("camiseta", "corto", "zapatillas"), ("camiseta", "mallas", "zapatillas")], ella=[("camiseta", "mallas", "zapatillas")], arriba=["rojo", "azul", "amarillo", "turquesa", "negro"], abajo=["negro", "azul_marino"]),
    "epoca": dict(el=[("tunica", "mallas", "botas")], ella=[("vestido_epoca", None, "bailarinas")], arriba=["terracota", "verde_oliva", "burdeos", "azul_marino", "mostaza"], abajo=["marron", "gris_oscuro"]),
    "campo": dict(el=[("camisa", "vaquero", "botas"), ("camisa", "pantalon", "botas"), ("camiseta_larga", "vaquero", "botas")], ella=[("camisa", "vaquero", "botas"), ("camisa", "falda", "botas"), ("camiseta_larga", "vaquero", "botas")], arriba=["azul", "verde_oliva", "terracota", "caqui", "burdeos", "blanco", "mostaza"], abajo=[None, None, "marron"]),
    "pirata": dict(el=[("camisa", "pantalon", "botas")], ella=[("camisa", "pantalon", "botas"), ("camisa", "mallas", "botas")], arriba=["blanco", "burdeos", "crema", "azul_marino"], abajo=["negro", "marron", "gris_oscuro"]),
}
DE_CUERO = {"botines": "#4a3427", "botas": "#3f2c21"}      # el color de fábrica de unos es blanco, y parecen calcetines; el de las otras, azul
IGUAL_ESTILO = {"ropa_de_invierno": "invierno", "de_invierno": "invierno", "ropa_de_abrigo": "invierno", "de_abrigo": "invierno", **dict.fromkeys(("otono", "otonal", "de_otono", "ropa_de_otono"), "invierno"), **dict.fromkeys(("primavera", "primaveral", "de_primavera", "ropa_de_primavera"), "casual"), **dict.fromkeys(("de_verano", "ropa_de_verano", "veraniego", "veraniega", "veraniegos", "veraniegas", "ropa_veraniega", "ropa_ligera", "ropa_fresca"), "verano"), "abrigado": "invierno", "abrigada": "invierno", "abrigados": "invierno", "abrigadas": "invierno", "ropa_de_nieve": "invierno", "ropa_abrigada": "invierno", "informal": "casual", "moderno": "casual", "diario": "casual", "elegante": "formal", "gala": "formal", "fiesta": "formal", "oficina": "formal", "ejecutivo": "formal", "negocios": "formal", "uniformado": "uniforme", "policia": "uniforme", "militar": "uniforme", "obrero": "trabajo", "obra": "trabajo", "mecanico": "trabajo", "industrial": "trabajo", "deporte": "deportivo", "medieval": "epoca", "edad_media": "epoca", "medievo": "epoca", "antiguo": "epoca", "antigua": "epoca", "victoriano": "epoca", "victoriana": "epoca", "romano": "epoca", "renacentista": "epoca", "colonial": "epoca", "historico": "epoca", "de_epoca": "epoca", "ropa_de_campo": "campo", "de_campo": "campo", "campestre": "campo", "campesino": "campo", "granjero": "campo", "de_pirata": "pirata", "bucanero": "pirata", "corsario": "pirata"}
# cómo es un vestido según para cuándo sea: lo que cambia de sus medidas. Y de qué color sale una prenda de la que nadie lo dice: uno de los de ese estilo, por su semilla; el de fábrica es siempre el mismo, y tres con camisa iban los tres de rayas burdeos (30-12-2026)
VESTIDO_DE = {"verano": dict(largo=0.40, manga=0.16, escote=0.24, vuelo=1.1, tela="lana"), "invierno": dict(largo=0.62, manga=1.85, escote=0.08, vuelo=0.8, cierre="cinturon", tela="lana"), "formal": dict(manga=0.16, tela="raso")}
DE_SU_ESTILO = {"americana": "formal", "chaqueta": "invierno", "tunica": "epoca", "toga": "epoca"}
CALZA = {"falda": "bailarinas", "corto": "zapatillas"}      # con lo que va, si nadie dice otra cosa: unos zapatos de vestir llevan calcetín, y con las piernas al aire se ve
DE_ABAJO = {"falda": [None, "negro", "azul_marino", "beige", "burdeos"], "pantalon": [None, "gris_oscuro", "azul_marino", "beige", "marron"]}
NEUTROS = {"negro", "blanco", "gris", "gris_claro", "gris_oscuro", "azul_marino", "beige", "crema", "marron", "cafe", "caqui"}      # de los que se va entero: «vestido de negro»
COSIDO_DE = {"vestido_epoca": ("vestido", dict(largo=0.95, manga=1.85, escote=0.16, vuelo=1.5, cierre="cinturon", tela="lana"))}

# las que se cortan sobre el cuerpo (cortes.py): todo lo que va pegado o casi, de un bañador a un neopreno. Una prenda es estas medidas, contadas en partes del cuerpo: valen igual para cualquiera
MEDIDAS = {
    "sube": 5.0,          # hasta dónde llega por arriba: 0, la entrepierna; 1, la cadera; 2, la cintura; 3, bajo el pecho; 4, la axila; 5, los hombros
    "baja": 0.0,          # y por abajo, en la misma escala. Con 0, pasa entre las piernas
    "pierna": -0.4,       # si pasa entre las piernas: de 0 a 2, lo que baja por ellas (1, la rodilla; 1,9, el tobillo). En negativo va sin pernera, y es lo que sube a los lados (-1, hasta la cintura)
    "manga": -1.0,        # -1, de tirantes; 0, sin manga; 1, el codo; 1,9, la muñeca
    "tirante": 3.6,       # lo ancho que es en el hombro, en cm; con 0 no lleva, y acaba recto por encima del pecho
    "separa": 0.58,       # por dónde pasa el tirante: 0, pegado al cuello; 1, en la punta del hombro
    "escote": 0.35,       # lo que baja por delante: 0, el cuello; 1, bajo el pecho
    "espalda": 0.35,      # y por detrás: 1, la cintura
    "pico": 0.0,          # 0, el escote redondo; 1, en pico; -1, cuadrado
    "costado": 0.0,       # lo que baja la sisa: 0, la axila; 1, hasta que al costado solo le queda una tira
    "nadador": 0.0,       # 1: por detrás, los tirantes se juntan
    "halter": 0.0,        # 1: los tirantes van al cuello y se atan detrás
    "hombro": 0.0,        # 1 o -1: un tirante solo, en su hombro izquierdo o en el derecho
    "falda": -1.0,        # si lleva, hasta dónde: 0, la entrepierna; 1, la rodilla
    "vuelo": 0.6,         # lo que se abre la falda
    "holgura": 0.0,       # lo que se separa la tela del cuerpo, en cm
    "cinturilla": 0.0,    # cm del segundo color, arriba
    "ribete": 0.0,        # y en todos los bordes
    "lazos": 0.0,         # 1: se ata con lazos, a los lados o por detrás
    "cordon": 0.0,        # 1: y con un cordón delante, en la cintura
    "tela": "lycra",      # lycra, neopreno, punto o loneta
    "dibujo": "liso",     # los de DIBUJO, con el segundo color
}
DIBUJO = {"liso": (), "rayas": ("franjas", "a_rayas", "de_rayas", "rayado", "listas"), "rayas_finas": ("marinero", "marinera", "rayitas"), "lunares": ("puntos", "topos", "bolitas"), "flores": ("floreado", "floreada", "florecitas", "estampado", "estampada"), "hojas": ("tropical", "hawaiano", "hawaiana", "hojas_de_palma"), "cuadros": ("vichy", "a_cuadros", "de_cuadros", "cuadritos"), "bloques": ("bicolor", "dos_colores", "de_dos_colores"), "degradado": ("degradada", "difuminado")}
IGUAL_DIBUJO = {y: k for k, v in DIBUJO.items() for y in v}
# cada prenda: qué parte viste, con qué otras palabras se pide, sus medidas y con qué se pone (abajo o arriba, calzado); arriba, None es el torso al aire, y solo en ellos
CORTES = {
    "banador_entero": ("entero", ("traje_de_bano_entero", "vestido_de_bano_entero", "enterizo", "banador_de_una_pieza"), dict(pierna=-0.40, escote=0.42, espalda=0.45), (None, "descalzo")),
    "banador_deportivo": ("entero", ("banador_de_natacion", "banador_de_nadadora", "traje_de_natacion"), dict(pierna=-0.42, escote=0.20, espalda=0.10, tirante=4.0, nadador=1.0, ribete=0.8), (None, "descalzo")),
    "banador_falda": ("entero", ("banador_con_falda", "banador_con_faldita"), dict(pierna=-0.25, escote=0.36, espalda=0.36, tirante=4.4, falda=0.24, vuelo=0.8), (None, "descalzo")),
    "banador_manga": ("entero", ("banador_de_manga_larga", "banador_con_mangas"), dict(pierna=-0.36, manga=1.85, escote=0.05, espalda=0.03, ribete=0.6), (None, "descalzo")),
    "top_bano": ("arriba", ("top_de_bano", "top_de_playa", "top_de_bikini"), dict(baja=2.62, escote=0.38, espalda=0.42, tirante=4.2), ("braga_alta", "descalzo")),
    "bikini_triangulo": ("arriba", ("top_de_triangulo", "bikini_de_triangulo", "triangulo"), dict(baja=2.72, escote=0.86, espalda=1.0, tirante=1.7, costado=0.86, pico=1.0, lazos=1.0), ("braga_lazos", "descalzo")),
    "brasier_bano": ("arriba", ("brasier", "brasieres", "brasier_de_bano", "brassiere", "sosten", "sujetador", "sujetador_de_bano", "corpino", "bra"), dict(baja=2.72, escote=0.60, espalda=1.0, tirante=2.2, separa=0.70, costado=0.60, pico=-0.5), ("braga_bikini", "descalzo")),
    "bandeau_bano": ("arriba", ("bandeau", "top_sin_tirantes", "bikini_sin_tirantes", "strapless"), dict(baja=2.72, tirante=0.0), ("braga_alta", "descalzo")),
    "halter_bano": ("arriba", ("halter", "top_halter", "bikini_halter", "top_al_cuello"), dict(baja=2.62, escote=0.52, espalda=1.0, tirante=2.4, costado=0.62, pico=1.0, halter=1.0, lazos=1.0), ("braga_alta", "descalzo")),
    "top_un_hombro": ("arriba", ("top_de_un_hombro", "bikini_de_un_hombro", "asimetrico"), dict(baja=2.55, tirante=4.4, hombro=1.0), ("braga_alta", "descalzo")),
    "tankini": ("arriba", (), dict(baja=1.45, escote=0.38, espalda=0.40, tirante=3.8, holgura=0.7), ("braga_alta", "descalzo")),
    "camiseta_bano": ("arriba", ("camiseta_de_bano", "camiseta_de_surf", "camiseta_uv", "licra_de_bano"), dict(baja=1.05, manga=0.52, escote=0.04, espalda=0.02, holgura=0.5, ribete=0.9), ("bermuda_bano", "descalzo")),
    "neopreno": ("entero", ("traje_de_neopreno", "traje_de_buzo", "traje_de_surf", "neopreno_largo"), dict(pierna=1.88, manga=1.86, escote=0.0, espalda=0.0, tela="neopreno", dibujo="bloques"), (None, "descalzo")),
    "neopreno_corto": ("entero", ("traje_de_neopreno_corto", "shorty"), dict(pierna=0.55, manga=0.72, escote=0.0, espalda=0.0, tela="neopreno", dibujo="bloques"), (None, "descalzo")),
    "maillot": ("entero", ("leotardo", "malla_de_gimnasia", "malla_de_ballet"), dict(pierna=-0.45, manga=1.85, escote=0.22, espalda=0.30), (None, "bailarinas")),
    "vestido_tirantes": ("entero", ("vestido_de_tirantes", "vestido_playero", "vestido_de_playa", "solera"), dict(pierna=-0.2, escote=0.36, espalda=0.34, tirante=2.8, falda=0.86, vuelo=1.0, holgura=0.5, tela="punto"), (None, "sandalias")),
    "camiseta_tirantes": ("arriba", ("camiseta_de_tirantes", "musculosa", "esqueleto", "franelilla", "camiseta_sin_mangas"), dict(baja=0.75, escote=0.26, espalda=0.20, tirante=5.4, holgura=1.3, tela="punto"), ("corto", "zapatillas")),
    "top_corto": ("arriba", ("top", "tops", "crop_top", "croptop", "ombliguera", "top_de_calle"), dict(baja=2.05, escote=0.22, espalda=0.16, tirante=5.0, holgura=0.3, tela="punto"), ("vaquero", "zapatillas")),
    "top_deportivo": ("arriba", ("top_de_deporte", "sujetador_deportivo"), dict(baja=2.45, escote=0.24, espalda=0.45, tirante=4.8, nadador=0.8, ribete=0.8), ("mallas", "zapatillas")),
    "braga_alta": ("abajo", ("panti_alto", "pantis_altos", "braga_de_talle_alto", "calzon_alto"), dict(sube=1.95, pierna=-0.36), ("top_bano", "descalzo")),
    "braga_bikini": ("abajo", ("panti", "pantis", "panti_de_bano", "pantis_de_bano", "panty", "panties", "braga", "braguita", "braga_de_bano", "bombacha", "calzon_de_bano", "parte_de_abajo_del_bikini"), dict(sube=1.36, pierna=-0.40), ("brasier_bano", "descalzo")),
    "braga_lazos": ("abajo", ("panti_de_lazos", "pantis_de_lazos", "braga_de_lazos", "panti_de_amarrar"), dict(sube=1.30, pierna=-0.46, lazos=1.0), ("bikini_triangulo", "descalzo")),
    "culotte_bano": ("abajo", ("culotte", "cachetero", "culotte_de_bano"), dict(sube=1.36, pierna=-0.12), ("brasier_bano", "descalzo")),
    "pareo": ("abajo", ("pareo_de_playa", "falda_de_playa", "falda_pareo"), dict(sube=1.52, pierna=-0.2, falda=0.92, vuelo=0.42, lazos=1.0), ("top_bano", "descalzo")),
    "falda_bano": ("abajo", ("falda_de_bano", "faldita_de_bano"), dict(sube=1.75, pierna=-0.2, falda=0.30, vuelo=0.8), ("top_bano", "descalzo")),
    "short_bano": ("abajo", ("short_de_bano_corto", "short_de_bano_de_mujer"), dict(sube=1.75, pierna=0.10), ("top_bano", "descalzo")),
    "bermuda_bano": ("abajo", ("bermudas_de_bano", "bermuda_de_bano", "banador_de_hombre", "pantaloneta", "pantaloneta_de_bano", "short_de_bano", "bermudas_de_surf", "bermudas_de_playa", "pantaloneta_larga"), dict(sube=1.42, pierna=0.62, holgura=2.7, cinturilla=3.2, cordon=1.0, tela="loneta"), (None, "descalzo")),
    "pantaloneta_corta": ("abajo", ("pantaloneta_de_bano_corta", "short_de_natacion", "banador_corto", "pantaloneta_de_playa"), dict(sube=1.40, pierna=0.30, holgura=1.9, cinturilla=3.0, cordon=1.0, tela="loneta"), (None, "descalzo")),
    "boxer_bano": ("abajo", ("boxer_de_bano", "banador_boxer"), dict(sube=1.35, pierna=0.16, cinturilla=2.4), (None, "descalzo")),
    "slip_bano": ("abajo", ("slip", "slip_de_bano", "trusa_de_bano", "banador_slip"), dict(sube=1.22, pierna=-0.24, cordon=1.0, ribete=0.6), (None, "descalzo")),
    "jammer": ("abajo", ("banador_jammer", "malla_de_natacion", "licra_de_natacion", "banador_de_competicion"), dict(sube=1.42, pierna=0.84, dibujo="bloques"), (None, "descalzo")),
    "mallas_cortas": ("abajo", ("mallas_de_ciclista", "calzas_cortas", "short_deportivo"), dict(sube=1.9, pierna=0.62), ("camiseta", "zapatillas")),
}
# y las que se nombran por el conjunto entero, no por una prenda: el que toque lo elige la semilla, o se reparten entre los de un grupo
ESTILO.update({
    "bano": dict(el=[(None, "bermuda_bano", "descalzo"), (None, "pantaloneta_corta", "descalzo"), ("camiseta_bano", "bermuda_bano", "descalzo"), (None, "boxer_bano", "descalzo"), (None, "bermuda_bano", "descalzo"), ("camiseta_tirantes", "pantaloneta_corta", "descalzo"), (None, "slip_bano", "descalzo"), (None, "jammer", "descalzo")],
                 ella=[("banador_entero", None, "descalzo"), ("bikini_triangulo", "braga_lazos", "descalzo"), ("banador_falda", None, "descalzo"), ("brasier_bano", "braga_bikini", "descalzo"), ("tankini", "braga_alta", "descalzo"), ("bandeau_bano", "braga_alta", "descalzo"), ("banador_deportivo", None, "descalzo"), ("halter_bano", "culotte_bano", "descalzo"), ("top_bano", "falda_bano", "descalzo"), ("top_un_hombro", "braga_alta", "descalzo"), ("banador_manga", None, "descalzo"), ("top_bano", "pareo", "descalzo"), ("brasier_bano", "short_bano", "descalzo")],
                 arriba=["coral", "turquesa", "azul_marino", "amarillo", "burdeos", "verde", "fucsia", "celeste", "negro", "naranja", "morado", "blanco"], abajo="igual", segundo=["blanco", "azul_marino", "crema", "amarillo", "turquesa", "coral"], dibujo=["liso", "flores", "rayas", "liso", "lunares", "hojas", "bloques", "liso", "cuadros"]),
    "bikini": dict(el=[(None, "pantaloneta_corta", "descalzo"), (None, "bermuda_bano", "descalzo"), (None, "boxer_bano", "descalzo")], ella=[("bikini_triangulo", "braga_lazos", "descalzo"), ("brasier_bano", "braga_bikini", "descalzo"), ("bandeau_bano", "braga_alta", "descalzo"), ("halter_bano", "braga_bikini", "descalzo"), ("top_bano", "culotte_bano", "descalzo"), ("top_un_hombro", "braga_alta", "descalzo"), ("bikini_triangulo", "braga_alta", "descalzo"), ("brasier_bano", "culotte_bano", "descalzo")],
                   arriba=["turquesa", "coral", "negro", "amarillo", "azul_marino", "fucsia", "verde", "blanco", "burdeos", "naranja", "celeste", "morado"], abajo="igual", segundo=["blanco", "azul_marino", "crema", "amarillo", "turquesa", "coral"], dibujo=["liso", "flores", "liso", "rayas", "lunares", "liso", "hojas", "rayas_finas", "cuadros"]),
    "surf": dict(el=[(None, "bermuda_bano", "descalzo"), ("neopreno_corto", None, "descalzo"), ("camiseta_bano", "bermuda_bano", "descalzo"), ("neopreno", None, "descalzo")], ella=[("neopreno_corto", None, "descalzo"), ("banador_manga", None, "descalzo"), ("neopreno", None, "descalzo")], arriba=["negro", "azul_marino", "turquesa", "rojo", "naranja", "gris_oscuro", "verde"], abajo="igual", segundo=["celeste", "blanco", "amarillo", "naranja"], dibujo=[None]),
})
IGUAL_ESTILO.update({"vestido_de_bano": "bano", "traje_de_bano": "bano", "ropa_de_bano": "bano", "ropa_de_playa": "bano", "banador": "bano", "malla_de_bano": "bano", "banista": "bano", "ropa_de_surf": "surf", "surfista": "surf", "bikinis": "bikini", "biquini": "bikini", "biquinis": "bikini", "dos_piezas": "bikini", "de_dos_piezas": "bikini", "banador_de_dos_piezas": "bikini", "traje_de_bano_de_dos_piezas": "bikini", "vestido_de_bano_de_dos_piezas": "bikini"})
SE_VISTE = {"uniforme", "ropa_de_verano", "ropa_veraniega", "ropa_de_invierno", "ropa_de_abrigo", "vestido_de_bano", "traje_de_bano", "ropa_de_bano", "ropa_de_playa", "banador", "malla_de_bano", "bano", "ropa_de_surf", "bikini", "bikinis", "biquini", "biquinis", "dos_piezas", "de_dos_piezas", "banador_de_dos_piezas", "traje_de_bano_de_dos_piezas", "vestido_de_bano_de_dos_piezas"}      # de esas palabras, las que son ropa y no una manera de vestir: el color que las siga es el suyo
# cómo es la prenda, dicho con palabras: lo que cambia de sus medidas
COMO_ES = {"manga_larga": {"manga": 1.88}, "mangas_largas": {"manga": 1.88}, "manga_corta": {"manga": 0.5}, "mangas_cortas": {"manga": 0.5}, "sin_mangas": {"manga": 0.0}, "sin_manga": {"manga": 0.0}, "tirantes": {"manga": -1.0}, "tirantes_finos": {"manga": -1.0, "tirante": 2.2}, "hasta_la_rodilla": {"pierna": 1.0}, "por_la_rodilla": {"pierna": 1.0}, "hasta_el_tobillo": {"pierna": 1.9}, "hasta_los_tobillos": {"pierna": 1.9},
           "medio_muslo": {"pierna": 0.45}, "holgado": {"holgura": 2.2}, "holgada": {"holgura": 2.2}, "suelto": {"holgura": 1.8}, "suelta": {"holgura": 1.8}, "cenido": {"holgura": 0.0}, "cenida": {"holgura": 0.0}, "ajustado": {"holgura": 0.0}, "ajustada": {"holgura": 0.0}, "cuello_redondo": {"escote": 0.05}, "cuello_cerrado": {"escote": 0.0}, "escote_en_pico": {"escote": 0.4, "pico": 1.0}, "cuello_en_pico": {"escote": 0.3, "pico": 1.0}, "con_falda": {"falda": 0.3}, "con_faldita": {"falda": 0.24}, "sin_tirantes": {"tirante": 0.0}, "de_un_hombro": {"hombro": 1.0}, "un_hombro": {"hombro": 1.0}, "hombro": {"hombro": 1.0}, "asimetrico": {"hombro": 1.0}, "al_cuello": {"halter": 1.0}, "atado_al_cuello": {"halter": 1.0}, "con_lazos": {"lazos": 1.0}, "de_lazos": {"lazos": 1.0}, "de_amarrar": {"lazos": 1.0},
           "de_tiro_alto": {"sube": 1.95}, "tiro_alto": {"sube": 1.95}, "de_talle_alto": {"sube": 1.95}, "talle_alto": {"sube": 1.95}, "de_tiro_bajo": {"sube": 1.25}, "tiro_bajo": {"sube": 1.25}, "espalda_descubierta": {"espalda": 0.75}, "espalda_al_aire": {"espalda": 0.75}, "con_cordon": {"cordon": 1.0}, "con_ribete": {"ribete": 0.8}}
DE_QUE_PARTE = {"arriba": ("baja", "manga", "tirante", "separa", "escote", "espalda", "pico", "costado", "nadador", "halter", "hombro", "holgura", "ribete", "lazos", "tela", "dibujo"), "abajo": ("sube", "pierna", "falda", "vuelo", "holgura", "cinturilla", "ribete", "lazos", "cordon", "tela", "dibujo")}      # qué se puede cambiar de cada una; de una entera, todo
_f = Path(__file__).resolve().parent / "cortes.py"
COSTURA = hashlib.sha1(_f.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:4] if _f.exists() else "0000"      # cómo se corta: si cambia, las prendas se cortan otra vez
MAYOR = 18              # años: por debajo, nada de lo que se corta sobre el cuerpo. En la playa y en el agua, camiseta y pantalón corto de los de calle, sueltos y de corte recto, se pida lo que se pida
SOLO_MAYORES = "con menos de {} años, camiseta y pantalón corto"


def corte(nombre, cambia=None) -> str:
    """Una prenda cortada sobre el cuerpo, como la guarda el armario: su nombre y las medidas que se salen de lo corriente, siempre en el mismo orden."""
    m = {**MEDIDAS, **(CORTES[nombre][2] if nombre in CORTES else {}), **{k: v for k, v in (cambia or {}).items() if k in MEDIDAS}}
    return "|".join(["corte", nombre, *(f"{k}={m[k]}" if isinstance(m[k], str) else f"{k}={float(m[k]):g}" for k in MEDIDAS if m[k] != MEDIDAS[k]), COSTURA])


def de_corte(clave) -> tuple[str, dict]:
    """Al revés: de «corte|bermuda_bano|sube=1.42|…», su nombre y todas sus medidas."""
    _, nombre, *v = str(clave).split("|"); q = dict(x.split("=") for x in v if "=" in x); return nombre, {k: (q[k] if isinstance(d, str) else float(q[k])) if k in q else d for k, d in MEDIDAS.items()}


for _n, (_p, _dicen, _m, _con) in CORTES.items():               # una más de las de siempre: se pide, se combina y se nombra igual
    {"entero": ENTERO, "arriba": ARRIBA, "abajo": ABAJO}[_p][_n] = (corte(_n),) * 2
    PRENDA[_n] = (_con[0], _n, _con[1]) if _p == "abajo" else (_n, _con[0], _con[1]); IGUAL_PRENDA.update({x: _n for x in _dicen})


def cubre(parte, m, hombre, joven) -> dict:
    """Los topes de una prenda cortada, vengan de donde vengan sus medidas: aquí nadie va a medio vestir. A una mujer le tapa el pecho entero, cualquier parte de abajo tapa por delante y por detrás, y a un menor, además, hombros y muslos."""
    m = dict(m); num = lambda k, a, b: m.update({k: min(b, max(a, float(m[k])))})
    if parte != "abajo" and not hombre: num("baja", 0.0, 2.8); num("escote", 0.0, 0.9); num("costado", 0.0, 0.9)
    if parte == "abajo": num("sube", 1.12, 4.0)
    if parte != "arriba" and m["falda"] < 0: num("pierna", -0.24 if hombre else -0.5, 1.9)
    if joven and parte != "abajo": num("escote", 0.0, 0.12); num("espalda", 0.0, 0.12); num("manga", 0.3, 1.9); num("baja", 0.0, 1.2); num("sube", 5.0, 5.0); m.update(costado=0.0, halter=0.0, hombro=0.0, nadador=0.0, lazos=0.0)
    if joven and parte != "arriba": num("pierna", 0.3, 1.9)
    return m


def cambio(v):
    """Lo que cambia sobre lo que ya tiene («+0.25»: entre comillas y con su signo), en número; None si es un valor de los de siempre."""
    return float(v) if isinstance(v, str) and re.fullmatch(r"\s*[+-]\d*\.?\d+\s*", v) else None


def limpio(t):
    return re.sub(r"[^a-z0-9]+", "_", str(t).lower().translate(str.maketrans("áéíóúüñ", "aeiouun"))).strip("_")


def busca(n, *tablas):
    """La palabra en esas tablas, como venga: «negras», «delgada» y «Azul marino» valen. Devuelve la clave, o None."""
    q = limpio(n); r = [q]
    for x in list(r): r += [x[:-1]] if x.endswith("s") else []
    for x in list(r): r += [x[:-2]] if x.endswith("es") else []
    for x in list(r): r += [x[:-1] + "o"] if x.endswith("a") else []
    r += [re.sub(r"a(?=_|$)", "o", q), re.sub(r"as(?=_|$)", "o", q), re.sub(r"os(?=_|$)", "o", q)]
    for x in r:
        for i, t in enumerate(tablas):
            if x in t: return t[x] if i else x      # la primera tabla son las claves; las demás, sinónimos
    return None


def hexa(c, por_defecto, avisos, que, tabla=None):
    if not c: return por_defecto
    if re.fullmatch(r"#[0-9a-fA-F]{6}", str(c)): return str(c).lower()
    if re.fullmatch(r"#[0-9a-fA-F]{3}", str(c)): return "#" + "".join(2 * x for x in str(c)[1:].lower())
    n = busca(c, tabla or COLOR)
    if n: return (tabla or COLOR)[n]
    q = limpio(c)                                              # «verde claro», «rojo oscuro»: el color, movido
    for fin, k in (("_claro", 0.42), ("_clara", 0.42), ("_oscuro", -0.42), ("_oscura", -0.42)):
        if q.endswith(fin) and (n := busca(q[:-len(fin)], tabla or COLOR)): return mueve((tabla or COLOR)[n], k)
    avisos.append(f"{que}: no conozco el color «{c}»; queda el de serie"); return por_defecto


def de_cara(que, q):
    """Una palabra (o varias, con «_») de una barba o de un bigote: {"forma" | "largo" | "color" | "canas": …}, o None si no es de eso."""
    if x := busca(q, *((BARBA, IGUAL_BARBA) if que == "barba" else (BIGOTE, IGUAL_BIGOTE))): return {"forma": x}
    if que == "barba" and (x := busca(q, LARGO_BARBA)): return {"largo": LARGO_BARBA[x]}
    if x := busca(q, CANOSO): return {"canas": CANOSO[x]}
    c = hexa(q, None, [], "", PELO); return {"color": c} if c else None


def pelo_de_cara(que, v, avisos=None, quien="personaje"):
    """«Larga y canosa», «candado corto», «de 3 cm», o {"forma": "candado", "largo": 0.25, "color": "gris", "canas": 0.3} → esos mismos campos, los que se digan. {}: una
    cualquiera. None: que no lleve. `que`: `barba` o `bigote`. Una barba con `solo` va sin bigote."""
    avisos = [] if avisos is None else avisos; r, raro = {}, []
    if not v or isinstance(v, str) and limpio(v) in ("", "no", "ninguno", "ninguna", "sin", "afeitado"): return None
    def lee(t):
        t = str(t).lower()
        if m := re.search(r"(\d+(?:[.,]\d+)?)\s*(cm|cent[ií]metros?|mm|mil[ií]metros?)\b", t): a, b = MIDE[que]; r["largo"] = min(1.0, max(0.0, math.log(max(a, float(m[1].replace(",", ".")) * (0.001 if m[2].startswith("m") else 0.01)) / a) / math.log(b))); t = t.replace(m[0], " ")
        w = [x for x in limpio(t).split("_") if x]; i = 0
        while i < len(w):
            for n in (3, 2, 1):
                q = "_".join(w[i:i + n])
                if len(w) - i < n: continue
                if q == "sin_bigote": r["solo"] = True
                elif q in SE_LLAMAN and SE_LLAMAN[q][0] == que: r.update(SE_LLAMAN[q][1])
                elif x := de_cara(que, q): r.update(x)
                else: continue
                i += n; break
            else: len(w[i]) > 3 and w[i] not in ("bien", "algo", "poco", "bastante", "color", "estilo", "forma", "tipo", "pelo", "puntas") and raro.append(w[i]); i += 1
    if isinstance(v, str): lee(v)
    elif isinstance(v, dict):
        for k in ("forma", "largo", "color"):
            x = v.get(k)
            if isinstance(x, str) and k == "color": r["color"] = hexa(x, None, avisos, quien, TINTE)
            elif isinstance(x, str): lee(x)
            elif k == "largo" and isinstance(x, (int, float)) and not isinstance(x, bool): r["largo"] = min(1.0, max(0.0, float(x)))
        if isinstance(v.get("canas"), (int, float)): r["canas"] = min(1.0, max(0.0, float(v["canas"])))
        if v.get("solo"): r["solo"] = True
    if raro: avisos.append(f"{quien}: {'de la barba' if que == 'barba' else 'del bigote'} no entiendo «{'», «'.join(raro)}»; hay: {', '.join(BARBA if que == 'barba' else BIGOTE)}, con su largo y su color")
    return {k: x for k, x in r.items() if x is not None}


def vello(capa):
    """El color y las canas de la barba y el bigote: los suyos o, si nadie los ha dicho, los del pelo, con algo más de canas (ahí salen antes)."""
    P, v = capa["pelo"], capa.get("vello") or {}; c = v.get("canas"); return v.get("color") or P["color"], c if c is not None else round(min(1.0, P["canas"] * 1.2 + (0.06 if P["canas"] > 0.04 else 0.0)), 3)


def _rgb(h): return [int(h[i:i + 2], 16) for i in (1, 3, 5)]
def _hex(c): return "#" + "".join(f"{int(round(min(255, max(0, x)))):02x}" for x in c)
def mueve(h, k): return _hex([x + (255 - x) * k if k > 0 else x * (1 + k) for x in _rgb(h)])
def labios_de(piel): return _hex([a * b for a, b in zip(_rgb(piel), (0.84, 0.62, 0.68))])      # los labios van con la piel: el mismo tono, más rojo
def rubor_de(piel): return round(min(0.9, max(0.2, (sum(_rgb(piel)) / 765 - 0.35) * 2.8)), 2)      # cuanto más clara, más se le nota la sangre


# ---- el cuerpo y la capa de una ficha del taller
def separa(F: dict) -> tuple[dict, dict]:
    """Una ficha entera (motor/taller/fichas) partida en su cuerpo y su capa."""
    E, P, C = F.get("estudio", {}), F.get("pinta", {}), F.get("colores", {}); hombre = F["cuerpo"].get("gender", 1) > 0.5
    cuerpo = {"cuerpo": F["cuerpo"], "dibujo": F.get("dibujo", {}), "rasgos": F.get("rasgos", {}), "ceja": F.get("ceja", {}), "gafas": "#2a2430", "bigote": True, "estudio": {k: E[k] for k in ("iris", "pestanas", "sonrisa", "rasgos") if k in E}}
    ropa = dict(arriba=None, abajo=None, entero=None, calzado=F.get("calzado"), cosido=None, tira=E.get("botonadura"), cuello=None); col = dict(arriba=C.get("arriba"), abajo=C.get("abajo"), calzado=C.get("calzado"), segundo=None)
    for p in F.get("ropa", []):
        if p == "male_worksuit01": ropa["entero"] = p; col["arriba"] = E.get("mono") or col["arriba"]
        else: ropa["arriba"] = ropa["abajo"] = p
    if E.get("vestido"): v = E["vestido"]; ropa["entero"] = "vestido"; ropa["cosido"] = {**COSIDO["vestido"], **{k: v[k] for k in ("escote", "vuelo", "largo", "manga") if k in v}}; col["arriba"] = v.get("color", "#b3121d")
    if ropa["entero"] == "male_worksuit01": col["segundo"] = "#d9d4c9"
    piel = P.get("piel", "#f2c3a4"); n = F.get("pelo") or ""
    pe = E.get("peinado") or ("afro" if "afro" in n else "coleta" if "ponytail" in n else "melena" if "bob" in n else "largo" if "long" in n else "rapado" if n == "short01" else "corto" if n else None)
    return cuerpo, {"piel": piel, "labios": P.get("labios") or labios_de(piel), "rubor": P.get("rubor", rubor_de(piel)), "ojos": P.get("ojos", "#4f9a86"), "gorra": None, "pelo": {"peinado": pe, "corte": None, "color": P.get("pelo", "#6b3f26"), "canas": 0.0, "recogido": False, "mojado": 0.0, "lados": E.get("lados"), **{k: P[k] for k in ("puntas", "cejas") if P.get(k)}},
                    "gafas": F.get("gafas"), "bigote": bool(F.get("bigote")), "reloj": E.get("reloj"), "ropa": ropa, "colores": col, "rayas": bool(C.get("rayas")), "barba": float(E.get("barba", 0.0)), "raya": float(E.get("raya", 0.55)), "labial": float(E.get("labial", 0.52)), "rasgos": {k: float(v) for k, v in E.get("gestos", {}).items()}, "altura": None}


def edad_de(r, avisos, quien):
    """Años, de `edad` (un número) o de `edad_factor` (0, joven; 1, muy mayor)."""
    if r.get("edad") is not None:
        try: return float(r["edad"])
        except (TypeError, ValueError): avisos.append(f"{quien}: no entiendo la edad «{r['edad']}»"); return None
    return None if r.get("edad_factor") is None else 23 + 59 * min(1.0, max(0.0, float(r["edad_factor"])))


def _macro(a):                                                 # años a la edad de MakeHuman: 1, 10, 25 y 90 años son 0; 0,1875; 0,5 y 1
    for (x0, y0), (x1, y1) in (((1, 0.0), (10, 0.1875)), ((10, 0.1875), (25, 0.5)), ((25, 0.5), (90, 1.0))):
        if a <= x1: return round(y0 + (y1 - y0) * (max(x0, a) - x0) / (x1 - x0), 4)
    return 1.0


def anos_de(m):                                                 # la cuenta de `_macro`, al revés
    for (x0, y0), (x1, y1) in (((1, 0.0), (10, 0.1875)), ((10, 0.1875), (25, 0.5)), ((25, 0.5), (90, 1.0))):
        if m <= y1: return x0 + (x1 - x0) * (m - y0) / (y1 - y0)
    return 90.0


def es_menor(blend):
    """¿Ese cuerpo es el de alguien que aún no tiene dieciocho años? Lo dice la ficha con que se hizo, que está al lado de su .blend."""
    j = Path(blend).with_suffix(".json"); f = json.loads(j.read_text(encoding="utf-8")) if j.exists() else {}; a = (f.get("cuerpo") or {}).get("age") if isinstance(f, dict) else None; return a is not None and anos_de(float(a)) < MAYOR


def edad_cerca(m): return min(EDADES, key=lambda x: abs(x - anos_de(m)))
def canas_de(e): return round(min(1.0, max(0.0, (e - 42) / 36)), 2)
ALTO = {6: (1.17, 1.16), 9: (1.33, 1.32), 13: (1.56, 1.55)}      # lo que mide cada uno sin decir nada; de mayor, 1,76 y 1,65


def _viste(pide, capa, hombre, quien, avisos, az, nino=False, joven=False):
    """La ropa: por prendas sueltas, por una prenda que trae su conjunto, o por un estilo. A una niña, las prendas de corte recto: las de mujer van entalladas. Una prenda también puede ser sus medidas (MEDIDAS), sin
    nombre: {"arriba": {"manga": 0.5, "baja": 2.2, "color": "rojo"}}. `turno`, [cuál es, de qué grupo, y cuál entre los de su sexo]: cuando a varios se les pide lo mismo, los conjuntos y los colores se reparten y no se repiten."""
    i = 0 if hombre or nino else 1; R, K = capa["ropa"], capa["colores"]; est = limpio(pide.get("estilo") or ""); est = busca(est, ESTILO, IGUAL_ESTILO) if est else None; pr = limpio(pide.get("prenda") or ""); suelto = {}; tu = pide.get("turno"); dib = None
    sale = lambda que, lista: az(que).choice(lista) if not tu else random.Random(f"{tu[1]}-{que}").sample(lista, len(lista))[int(tu[2 if que == "conjunto" and len(tu) > 2 else 0]) % len(lista)]
    if pr and not busca(pr, PRENDA, IGUAL_PRENDA) and not busca(pr, ABAJO, IGUAL_ABAJO) and (q := busca(pr, ESTILO, IGUAL_ESTILO)): est, pr = q, ""      # «prenda: vestido de baño» no es una, sino todas las que sirven para eso
    if pide.get("estilo") and not est: avisos.append(f"{quien}: no conozco el estilo de ropa «{pide['estilo']}»; hay: {', '.join(ESTILO)}")
    cos = None; de_estilo = None
    if pr and not busca(pr, PRENDA, IGUAL_PRENDA) and busca(pr, ABAJO, IGUAL_ABAJO): pide = {"abajo": pr, "color_abajo": pide.get("color"), **{k: v for k, v in pide.items() if k not in ("prenda", "color")}}; pr = ""      # «prenda: falda» es la de abajo
    if pr:
        q = busca(pr, PRENDA, IGUAL_PRENDA)
        if not q: avisos.append(f"{quien}: la prenda «{pr}» no está; queda la ropa que tenía"); pr = ""
        else:
            suelto = dict(zip(("arriba", "abajo", "calzado"), PRENDA[q])); suelto["abajo"] = None if q == "tunica" and not hombre else suelto["abajo"]
            if q == "vestido" and pr != "vestido": cos = {"vestido_largo": {"largo": 0.95}, "vestido_corto": {"largo": 0.12}}.get(pr)
            if q == "vestido" and est == "epoca": suelto["arriba"] = "vestido_epoca"
            elif est and (con := [x for x in ESTILO[est]["el" if hombre else "ella"] if x[0] == suelto["arriba"] or x[0] == "vestido_tirantes" and pr == "vestido" and not joven]): de_estilo = ESTILO[est]; suelto = dict(zip(("arriba", "abajo", "calzado"), sale("conjunto", con)))      # «camisa de verano», «vestido de fiesta»: con lo que se pone para eso, y de sus colores
            elif est and q == "vestido": de_estilo = {k: ESTILO[est][k] for k in ("arriba", "abajo")}; suelto["calzado"] = next((x[2] for x in ESTILO[est]["ella"] if x[2] not in ("botas", "zapatos")), "bailarinas")
            if q == "vestido" and est in VESTIDO_DE: cos = {**VESTIDO_DE[est], **(cos or {})}
    elif est: de_estilo = ESTILO[est]; hay = de_estilo["el" if hombre else "ella"]; suelto = dict(zip(("arriba", "abajo", "calzado"), sale("conjunto", joven and [x for x in hay if x[1] and x[1] != "falda"] or hay)))      # a un menor, si nadie dice otra cosa, con pantalón: se agacha, corre y se sienta en el suelo
    if joven and suelto and (est in ("bano", "bikini", "surf") or {suelto["arriba"], suelto["abajo"]} & {*CORTES} or not suelto["arriba"]):
        if pr: avisos.append(f"{quien}: {SOLO_MAYORES.format(MAYOR)}")
        suelto = {"arriba": "camiseta", "abajo": "corto", "calzado": "descalzo"}; i = 0; de_estilo = {"arriba": ESTILO["bano"]["arriba"], "abajo": ["vaquero", "azul_marino", "caqui", "gris"]}
    if suelto:                                                 # conjunto nuevo: los colores de antes ya no valen
        a = suelto["arriba"]; K.update(arriba=None, abajo=None, calzado=None, segundo=None); R.update(arriba=None, abajo=None, entero=None, cosido=None, tira=None, cuello=None); capa["rayas"] = False; capa.pop("dibujos", None)
        if a in COSIDO_DE: a, extra = COSIDO_DE[a]; cos = {**extra, **(cos or {})}
        if a in COSIDO: R["entero"] = a; R["cosido"] = {**COSIDO[a], **(cos or {})}
        elif a in ENTERO: R["entero"] = ENTERO[a][i]
        else: R["arriba"] = ARRIBA[a][i] if a else None if hombre else ARRIBA["top_bano"][i]
        R["abajo"] = ABAJO[suelto["abajo"]][i] if suelto["abajo"] else None; R["calzado"] = CALZADO[suelto["calzado"]][i]
        if pr in ("henley", "polo"): R["tira"] = "igual"; R["cuello"] = "polo" if pr == "polo" else None; K["arriba"] = COLOR["azul_marino"]      # la tapeta, de la misma tela
        if de_estilo:
            K["arriba"] = COLOR[sale("arriba", de_estilo["arriba"])]; c = K["arriba"] if de_estilo["abajo"] == "igual" else sale("abajo", de_estilo["abajo"]); K["abajo"] = COLOR.get(c, c)
            if "segundo" in de_estilo: K["segundo"] = COLOR[az("segundo").choice([x for x in de_estilo["segundo"] if COLOR[x] != K["arriba"] and (est != "verano" or abs(sum(_rgb(COLOR[x])) - sum(_rgb(K["arriba"]))) > 150)] or ["azul_marino"])]; dib = sale("dibujo", de_estilo["dibujo"])
        elif a in CORTES or suelto["abajo"] in CORTES: q = ESTILO["surf" if "neopreno" in str(a) else "bano"]; K["arriba"] = K["abajo"] = COLOR[sale("arriba", q["arriba"])]; K["segundo"] = COLOR[az("segundo").choice([x for x in q["segundo"] if COLOR[x] != K["arriba"]])]
        elif a == "overol_industrial": K["arriba"] = "#2f6fb5"; K["calzado"] = "#5a4030"
        else: K["arriba"] = COLOR[sale("arriba", ESTILO[DE_SU_ESTILO.get(a, "casual")]["arriba"])]; K["abajo"] = K["arriba"] if a == "americana" else COLOR["marron"] if a in COSIDO and R["abajo"] else COLOR.get(sale("abajo", DE_ABAJO.get(suelto["abajo"], [None])))
        if a == "overol_industrial": K["segundo"] = "#d9d4c9"      # la camiseta de debajo
        elif suelto["calzado"] in DE_CUERO: K["calzado"] = DE_CUERO[suelto["calzado"]]
    for parte, tabla, iguales, clave in (("arriba", {**ARRIBA, **ENTERO}, {}, "arriba"), ("abajo", ABAJO, IGUAL_ABAJO, "abajo"), ("calzado", CALZADO, IGUAL_CALZADO, "calzado")):      # y lo que se pida suelto, por encima
        if not pide.get(clave) or isinstance(pide[clave], dict): continue
        q = busca(pide[clave], tabla, iguales) or parte == "arriba" and busca(pide[clave], {k: k for k in PRENDA if k in tabla}, IGUAL_PRENDA)
        if parte == "arriba" and q in PRENDA and not q in tabla: q = PRENDA[q][0]
        if not q or q not in tabla: avisos.append(f"{quien}: «{pide[clave]}» no está; hay: {', '.join(tabla)}"); continue
        if joven and q in CORTES: avisos.append(f"{quien}: {SOLO_MAYORES.format(MAYOR)}"); q = "camiseta" if parte == "arriba" else "corto"; i = 0
        if joven and q == "falda": avisos.append(f"{quien}: la falda que hay es de tubo, de mujer; con menos de {MAYOR} años sale con pantalón corto. Un vestido sí tiene"); q = "corto"; i = 0
        if parte == "arriba": R.update(entero=None, cosido=None, arriba=None, tira=None, cuello=None); R["entero" if q in ENTERO else "arriba"] = tabla[q][i]; R["abajo"] = None if q in ENTERO else R["abajo"] or ABAJO["vaquero"][i]; K["arriba"] = None if q in CORTES or q == "overol_industrial" else COLOR[sale("arriba", ESTILO[DE_SU_ESTILO.get(q, "casual")]["arriba"])]; capa.pop("dibujos", None); continue
        if parte == "abajo" and R["entero"] and not R["cosido"]: avisos.append(f"{quien}: con un overol no se ve «{pide[clave]}»"); continue
        if parte == "abajo" and R["entero"] and R["entero"] != "tunica": R.update(entero=None, cosido=None, arriba=ARRIBA["camisa" if q in ("falda", "pantalon") else "camiseta"][i]); K["arriba"] = K["segundo"] = None      # pantalón o falda en vez del vestido
        R[parte] = tabla[q][i]; K[parte] = DE_CUERO.get(q) if parte == "calzado" else COLOR.get(sale("abajo", DE_ABAJO.get(q, [None]))); parte == "abajo" and capa.get("dibujos", {}).pop("abajo", None)
        if parte == "abajo" and q in CALZA and not pide.get("calzado") and R["calzado"] == CALZADO["zapatos"][i]: R["calzado"] = CALZADO[CALZA[q]][i]; K["calzado"] = None
    if R["cosido"]:
        for k in ("largo", "manga", "escote", "vuelo"):
            if isinstance(pide.get(k), (int, float)): R["cosido"][k] = round(max(0.16 if k == "manga" else 0.0, float(pide[k])), 2)      # sin mangas, tapa el hombro: con menos no hay de dónde coserla
        if isinstance(pide.get("pierna"), (int, float)): R["cosido"]["largo"] = round(0.5 * float(pide["pierna"]) if pide["pierna"] <= 1 else min(1.0, 0.5 + (float(pide["pierna"]) - 1) / 1.8), 2)      # «hasta la rodilla», «hasta el tobillo»
        if pide.get("tela") in ("raso", "lana"): R["cosido"]["tela"] = pide["tela"]
        if joven: R["cosido"].update(escote=min(0.06, R["cosido"]["escote"]), largo=max(0.45, R["cosido"]["largo"]), manga=max(0.4, R["cosido"]["manga"])); (sin := not R["abajo"]) and R.update(abajo=ABAJO["mallas"][0]); K["abajo"] = COLOR["gris_oscuro"] if sin else K["abajo"]      # un vestido, siempre con mallas debajo
    for parte in ("entero", "arriba", "abajo"):                # la que no tiene nombre, solo medidas
        q = pide.get(parte)
        if not isinstance(q, dict): continue
        if joven: avisos.append(f"{quien}: {SOLO_MAYORES.format(MAYOR)}"); R.update(entero=None, cosido=None, tira=None, cuello=None, arriba=ARRIBA["camiseta"][0], abajo=ABAJO["corto"][0]); K["abajo" if parte == "abajo" else "arriba"] = hexa(q.get("color"), None, avisos, quien); continue
        n = busca(q.get("prenda") or "", CORTES, {x: k for k, v in CORTES.items() for x in v[1]}) or "a_medida"; m = {**(CORTES[n][2] if n in CORTES else {"sube": 1.9, "baja": 0.0} if parte == "abajo" else {"baja": 1.0} if parte == "arriba" else {}), **{k: v for k, v in q.items() if k in MEDIDAS}}
        m = cubre(parte, {**MEDIDAS, **m}, hombre, joven)
        raras = [k for k in q if k not in MEDIDAS and k not in ("prenda", "color", "color2")]; raras and avisos.append(f"{quien}: de esa prenda no entiendo «{'», «'.join(raras)}»; sus medidas: {', '.join(MEDIDAS)}")
        if parte == "entero": R.update(arriba=None, abajo=None, cosido=None, tira=None, cuello=None)
        elif R["entero"]: R.update(entero=None, cosido=None); R["arriba"] = R["arriba"] or (None if parte == "arriba" else ARRIBA["camiseta"][i])
        if parte == "arriba": R["tira"] = R["cuello"] = None
        R[parte] = corte(n, {k: (busca(v, DIBUJO, IGUAL_DIBUJO) or "liso") if k == "dibujo" else v for k, v in m.items()}); k = "abajo" if parte == "abajo" else "arriba"; K[k] = hexa(q.get("color"), K[k], avisos, quien); K["segundo"] = hexa(q.get("color2"), K["segundo"], avisos, quien)
    cortadas = [p for p in ("entero", "arriba", "abajo") if str(R[p] or "").startswith("corte|")]; pa, pb = (limpio(x or "") for x in (pide.get("patron") or pide.get("dibujo"), pide.get("patron_abajo"))); cual = lambda x: None if x in ("", "traje", "peto", "botones") else busca(x, DIBUJO, IGUAL_DIBUJO) or avisos.append(f"{quien}: no conozco el dibujo de tela «{x}»; hay: {', '.join(DIBUJO)}")
    pa, pb = cual(pa), cual(pb); suya = lambda p: (pb or (dib if R["arriba"] and "arriba" not in cortadas else pa or dib)) if p == "abajo" else pa or dib      # el dibujo es de la prenda de arriba o de la entera; de un conjunto, de las dos; y si arriba no hay nada o es de otra cosa, cada una el suyo
    if cortadas:                                               # lo que se diga de cómo es, en las que se cortan aquí
        for p in cortadas:
            n, m = de_corte(R[p]); m.update({k: pide[k] for k in MEDIDAS if (isinstance(pide.get(k), str) if k == "tela" else isinstance(pide.get(k), (int, float))) and (p == "entero" or k in DE_QUE_PARTE[p])}); m.update({"dibujo": suya(p)} if suya(p) and (n not in CORTES or CORTES[n][2].get("dibujo") is None) else {}); p == "entero" and m["falda"] > 0 and isinstance(pide.get("pierna"), (int, float)) and m.update(pierna=CORTES[n][2]["pierna"] if n in CORTES else -0.2, falda=min(1.0, max(0.2, float(pide["pierna"]))))
            R[p] = corte(n, cubre(p, m, hombre, joven))
    for clave, a in (("color", "arriba"), ("color_abajo", "abajo"), ("color_calzado", "calzado"), ("color2", "segundo")):
        if pide.get(clave): K[a] = hexa(pide[clave], K[a], avisos, quien)
    if pide.get("color") and not pide.get("color_abajo") and "abajo" in cortadas and (not R["arriba"] or "arriba" in cortadas): K["abajo"] = K["arriba"]      # un conjunto es de un color; y unas bermudas sin nada arriba, del suyo
    if pide.get("color") and limpio(pide.get("prenda") or "") in ("traje", "americana", "saco", "esmoquin") and not pide.get("color_abajo"): K["abajo"] = K["arriba"]      # un traje es de un color
    if R["arriba"] == ARRIBA["americana"][i] == R["abajo"] and pa: pa = "rayas_finas" if pa == "rayas" else pa; pb = pb or pa      # un traje, de lo mismo por arriba y por abajo
    for p, x in (("arriba", pa or dib), ("abajo", pb)):        # y en las que vienen hechas, encima de su tela (retoques.estampa)
        if x == "liso": capa.get("dibujos", {}).pop(p, None); p == "arriba" and capa.update(rayas=False)
        if not x or x == "liso" or (p in cortadas or p == "arriba" and "entero" in cortadas) or not (R[p] or p == "arriba" and R["entero"]): continue
        if x in ("bloques", "degradado"): avisos.append(f"{quien}: el dibujo de tela «{x}» solo lo hay en la ropa de baño y de deporte; queda liso")
        elif p == "arriba" and x == "rayas": capa["rayas"] = True
        else: capa["dibujos"] = {**(capa.get("dibujos") or {}), p: x}
    if (capa["rayas"] or capa.get("dibujos")) and K["segundo"] is None: K["segundo"] = COLOR["azul_marino"] if (c := K["arriba" if capa["rayas"] or "arriba" in capa.get("dibujos", {}) else "abajo"]) and sum(_rgb(c)) > 520 else COLOR["blanco"]      # la otra raya
    if K["segundo"] is None and cortadas: K["segundo"] = COLOR["azul_marino"] if sum(_rgb(K["abajo" if cortadas == ["abajo"] else "arriba"] or "#2f6fb5")) > 560 else COLOR["blanco"]
    if K["segundo"] is None and R["cosido"]: K["segundo"] = K["arriba"] if R["cosido"]["cierre"] == "lazo" else COLOR["marron"]


LLEGA = {"coleta_rizada": -0.2, "largo": -0.13, "rizado_largo": -0.165, "rizos_sueltos": -0.31, "trenza": -0.26, "trenzas": -0.24, "melena": -0.055, "coleta": -0.13}      # hasta dónde llega cada peinado de los que caen, si nadie dice otra cosa: metros desde los ojos (pelo.py)


def _peina(r, capa, quien, avisos):
    P = capa["pelo"]; k = limpio(r.get("cabello_estilo") or ""); color = r.get("cabello_color")
    if k:                                                      # «corto_oscuro», «largo rizado pelirrojo»: el estilo delante y el color detrás
        if not color:
            c = next((c for c in sorted(PELO, key=len, reverse=True) if re.search(rf"_{c[:-1] if c[-1] in 'oa' else c}[oa]?$", k)), None)
            if c: color = c; k = re.sub(r"_?[a-z]+$", "", k) if c.count("_") == 0 else k[:-len(c) - 1]
        m = next((n for n in sorted(MONO, key=len, reverse=True) if re.search(rf"(^|_){n}(_|$)", k)), None); q = busca(k, PEINADO) or next((n for n in sorted(PEINADO, key=len, reverse=True) if re.search(rf"(^|_){n}(_|$)", k)), None)
        if m: P.update(peinado="rizos_sueltos" if re.search(r"riz|ondul", k) or P["peinado"] in RIZADO else P["peinado"] if P["peinado"] in RECOGIDO else "largo", corte=None, recogido=MONO[m])      # por debajo, pelo largo: por si luego se lo suelta
        elif q: P["peinado"], P["corte"] = PEINADO[q]; P["recogido"] = False
        else: avisos.append(f"{quien}: no hay peinado para «{r['cabello_estilo']}»; queda el que tenía")
    if (x := cambio(r.get("cabello_largo"))) is not None:      # más o menos largo de lo que lo tiene, en metros
        riza = P["peinado"] in ("afro", "rizado_largo", "rizos_sueltos")
        if P["peinado"] in LLEGA: z = round(min(-0.055, max(-0.31, (P["corte"] if P["corte"] is not None else LLEGA[P["peinado"]]) - x)), 3); P["corte"] = z; P["peinado"] = P["peinado"] if P["peinado"] in ("coleta", "trenza", "trenzas") else ("rizos_sueltos" if z < -0.2 else "rizado_largo") if riza else "melena" if z > -0.10 else "largo"
        elif x > 0 and P["peinado"]: P["peinado"], P["corte"] = ("rizado_largo", None) if riza else ("corto", None) if P["peinado"] == "rapado" else ("melena", -0.055)
        elif x < 0 and P["peinado"] and P["peinado"] != "rapado": P["peinado"], P["corte"] = "rapado" if P["peinado"] == "degradado" else "degradado", None
        else: avisos.append(f"{quien}: su pelo no puede ir más {'corto' if x < 0 else 'largo'}")
    elif r.get("cabello_largo") is not None:
        v = r["cabello_largo"]; q = limpio(v); riza = P["peinado"] in ("afro", "rizado_largo", "rizos_sueltos")
        if isinstance(v, (int, float)): z = None if v < 0.2 else round(-0.055 - 0.255 * min(1.0, (v - 0.2) / 0.8), 2); corto = v < 0.2
        elif q in ("corto", "muy_corto", "rapado"): z, corto = None, True
        elif q in LARGO: z, corto = LARGO[q], False
        else: avisos.append(f"{quien}: no entiendo el largo de pelo «{v}»"); z = corto = None
        if corto: P["peinado"], P["corte"] = ("afro" if riza else "rapado" if q in ("rapado", "muy_corto") else "corto" if P["peinado"] != "degradado" else "degradado"), None
        elif z is not None and not (k and P["peinado"] in ("coleta", "trenza", "trenzas")): P["corte"] = z; P["peinado"] = ("rizos_sueltos" if z < -0.2 else "rizado_largo") if riza else "melena" if z > -0.10 else "largo"
    if (x := cambio(color)) is not None: P.update({k: mueve(P[k], x) for k in ("color", "puntas") if P.get(k)})
    elif color: P["color"] = hexa(color, P["color"], avisos, quien, TINTE)
    if r.get("cejas_color"): P["cejas"] = hexa(r["cejas_color"], P.get("cejas"), avisos, quien, TINTE)
    if r.get("canas") is not None: P["canas"] = min(1.0, max(0.0, float(r["canas"]) + (P["canas"] if cambio(r["canas"]) is not None else 0)))


def menor(v, avisos=None, quien="personaje") -> dict:
    """«recogido, con gorra roja», ["suelto", "mojado"] o {"gorra": "#b3121d", "mojado": 0.6} → {"recogido": …, "gorra": …, "mojado": …, "lados": …}, solo con lo que se diga."""
    avisos = [] if avisos is None else avisos; r = {}
    if isinstance(v, dict):
        for k, x in v.items():
            q = busca(k, MENOR); n = limpio(k)
            if n == "gorra": r["gorra"] = hexa(x if isinstance(x, str) else None, "#22304c", avisos, quien) if x else None
            elif n == "lados": r["lados"] = min(1.0, max(0.0, float(x))) if isinstance(x, (int, float)) else (MENOR.get(busca(x, MENOR) or "", (None, 0.25)))[1]
            elif q: c, y = MENOR[q]; r[c] = (MONO.get(limpio(x)) or MONO.get(f"{n}_{limpio(x)}", y) if isinstance(x, str) else y if x else not y) if c == "recogido" else (y * float(x) if x else 0.0) if c == "mojado" else y
            else: avisos.append(f"{quien}: del pelo no entiendo «{k}»; hay: recogido, suelto, gorra, mojado, seco y lados")
        return r
    w = limpio(" ".join(map(str, v)) if isinstance(v, (list, tuple)) else v).split("_"); i = 0; raro = []
    while i < len(w):
        x = w[i]; i += 1
        if x == "gorra":
            r["gorra"] = None if "sin" in w[max(0, i - 3):i - 1] else "#22304c"
            for n in (2, 1):
                c = "_".join(w[i:i + n])
                if r["gorra"] and len(w) >= i + n and (h := hexa(c, None, [], quien)): r["gorra"] = h; i += n; break
        elif m := next((n for n in (4, 2, 1) if "_".join(w[i - 1:i - 1 + n]) in MONO), 0): r["recogido"] = MONO["_".join(w[i - 1:i - 1 + m])]; i += m - 1
        elif q := busca(x, MENOR): r.setdefault("recogido", True) if q in ("recogido", "atado", "coleta") else r.update([MENOR[q]])      # «recogido en un moño alto»: el moño manda, vaya delante o detrás
        elif len(x) > 3 and x not in ("pelo", "cabello", "lados", "poco", "algo", "costados", "para", "está", "esta"): raro.append(x)
    if raro: avisos.append(f"{quien}: del pelo no entiendo «{'», «'.join(raro)}»; hay: recogido, suelto, gorra, mojado, seco, amotilado y crecido")
    return r


def _menor(d, capa, quien, avisos, fijo=False):
    """Lo menor del pelo, puesto en la capa. A quien no es `fijo` y no lo tiene para recogérselo, le crece."""
    P = capa["pelo"]
    if "gorra" in d: capa["gorra"] = d["gorra"]
    if "mojado" in d: P["mojado"] = round(float(d["mojado"]), 2)
    if (x := d.get("recogido")) and P["peinado"] not in RECOGIDO and not (x is True and P["peinado"] in ("coleta", "coleta_rizada", "trenza", "trenzas")):
        if fijo or not P["peinado"] or P["peinado"] in CORTOS and P["peinado"] != "afro" and x is True: avisos.append(f"{quien}: con el pelo así no se puede recoger; queda como está")
        else: P.update(peinado="rizos_sueltos" if P["peinado"] in ("afro", "coleta_rizada") else "largo", corte=None, recogido=x)
    elif "recogido" in d and P["peinado"] in RECOGIDO: P["recogido"] = x or False
    if d.get("lados") is not None:
        if P["peinado"] in CORTOS[:3]: P["lados"] = round(float(d["lados"]), 2)
        else: avisos.append(f"{quien}: los lados solo se amotilan o crecen con el pelo corto; queda como está")


def personaje(pide: dict, base: dict, avisos: list, hechas=None) -> tuple[dict, dict]:
    """(cuerpo, capa) de lo que pide el JSON (ya leído por reparto.py), a partir de la ficha `base`. `hechas(cuerpo)`: [lo que ese cuerpo ya tiene en su armario,
    *las combinaciones que salieron mal] (memoria.DeEscena.hechas). De la ropa y el pelo que nadie ha pedido, prefiere lo que ya está hecho y no salió mal; la
    cara y los colores siguen siendo los de su semilla. Uno de cada cuatro estrena, para que el armario siga creciendo; y con menos de tres conjuntos donde
    elegir, todos: si no, irían iguales."""
    sale = lambda i, av: retoca({**pide, "otra": i}, *separa(copy.deepcopy(base)), av); c, k = sale(0, avisos); ya, *mal = (hechas(c) if hechas else None) or [None]
    if ya is None: return c, k
    falta = lambda q: {*piezas(q), *parejas(q)} - ya - {"gafas", "bigote"}; mala = lambda q: set(piezas(q)) in mal
    if not falta(k) and not mala(k): return c, k
    otras = [q for i in range(1, 30) if not mala(q := sale(i, [])[1])]; listas = [q for q in otras if not falta(q)]
    if mala(k): return c, (listas or otras or [k])[0]
    return c, listas[0] if len({tuple(piezas(q)) for q in listas}) >= 3 and random.Random(f"{pide.get('seed', 0)}-estrena").random() > 0.25 else k


# lo que no es un deslizador, sino parte del cuerpo: el trazo de las cejas y el párpado
def _cejas(r, cuerpo):
    """`cejas_gruesas`, `cejas_largas` y `cejas_arqueadas`, de -1 a 1 (o lo que cambian): 0 es una ceja corriente; -1, la más fina; 1, la más poblada."""
    C = cuerpo["ceja"]; tope = lambda v: min(1.0, max(-1.0, v))
    for n, ahora, pon in (("cejas_gruesas", lambda: math.log2(C.get("grueso", 0.0042) / 0.0022) / 1.1, lambda v: {"grueso": round(0.0022 * 2 ** (1.1 * v), 5), "espesa": round(0.6 * 2 ** (0.75 * v), 2)}),
                          ("cejas_largas", lambda: (C.get("largo", 0.03) / 0.0325 - 1) / 0.15, lambda v: {"largo": round(0.0325 * (1 + 0.15 * v), 5)}),
                          ("cejas_arqueadas", lambda: (C.get("arco", 0.006) - 0.0055) / 0.003, lambda v: {"arco": round(0.0055 + 0.003 * v, 5)})):
        if r.get(n) is not None: C.update(pon(tope(float(r[n]) + (ahora() if cambio(r[n]) is not None else 0))))


def _a_juego(b):
    """El bigote que va con esa barba, si nadie dice otra cosa: más poblado cuanto más larga."""
    return None if not b or b[0] not in ("completa", "candado") else ["poblado", BIGOTE["poblado"]] if b[1] >= 0.6 else ["corriente", round((0.2 + 0.6 * b[1]) * 20) / 20]


def _vello(r, capa, avisos, quien, anos):
    """`barba` y `bigote`. En `barba`, un número es la sombra de no afeitarse, de 0 a 1: la pinta la piel. Con palabras o campos, los dos son pelo de verdad (barba.py) y van en
    `capa["vello"]`: {"barba": [forma, largo], "bigote": [forma, largo], "color", "canas"}, solo si lleva alguno."""
    if not {"barba", "bigote", "barba_color", "barba_canas"} & r.keys(): return
    if anos < 16 and (r.get("barba") or r.get("bigote")): avisos.append(f"{quien}: con {anos:.0f} años no lleva barba ni bigote"); return
    v = {"barba": None, "bigote": None, "color": None, "canas": None, **copy.deepcopy(capa.get("vello") or {})}; tope = lambda x: round(min(1.0, max(0.0, x)) * 20) / 20; numero = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool); pon = lambda q: v.update({k: q[k] for k in ("color", "canas") if k in q})
    if (b := r.get("barba")) is not None:
        juego = v["bigote"] == _a_juego(v["barba"]); q = {}; x = cambio(b)      # si el bigote es el de su barba, cambia con ella
        if x is not None and v["barba"]: t = v["barba"][1] + x; v["barba"] = [v["barba"][0], tope(t)] if t > -0.05 else None; capa["barba"] = 0.8 if t <= -0.05 else capa["barba"]
        elif x is not None: t = capa.get("barba", 0.0) + 1.5 * x; v["barba"] = ["completa", 0.1] if t > 1 else None; capa["barba"] = round(min(0.8 if t > 1 else 1.0, max(0.0, t)), 3)
        elif numero(b): v["barba"] = None; capa["barba"] = min(1.0, max(0.0, float(b)))
        elif (q := pelo_de_cara("barba", b, avisos, quien)) is None: v["barba"] = None; capa["barba"] = 0.0; q = {}
        else: f = q.get("forma") or (v["barba"] or ["completa"])[0]; v["barba"] = [f, tope(q.get("largo", BARBA[f]))]; capa["barba"] = 0.8 if f == "completa" else 0.0; pon(q)      # bajo una barba entera la piel se ve oscura; con las demás, lo de alrededor va afeitado
        if juego: v["bigote"] = None if q.get("solo") else _a_juego(v["barba"])
    if (b := r.get("bigote")) is not None:
        x = cambio(b); capa["bigote"] = False                  # el de antes era una tira que venía con el cuerpo
        if x is not None: t = (v["bigote"] or ["", 0.0])[1] + x; v["bigote"] = None if t < 0 else [v["bigote"][0] if v["bigote"] and v["bigote"][0] == "manillar" else "fino" if t < 0.2 else "poblado" if t > 0.55 else "corriente", tope(t)]
        elif (q := pelo_de_cara("bigote", {"largo": b} if numero(b) and b else b, avisos, quien)) is None: v["bigote"] = None
        elif q or not v["bigote"]: f = q.get("forma") or (v["bigote"] or ["corriente"])[0]; v["bigote"] = [f, tope(q.get("largo", BIGOTE[f]))]; pon(q)
    P = {**capa, "vello": v}
    if (c := r.get("barba_color")) is not None: v["color"] = mueve(vello(P)[0], x) if (x := cambio(c)) is not None else hexa(c, v["color"], avisos, quien, TINTE)
    if (c := r.get("barba_canas")) is not None: v["canas"] = round(min(1.0, max(0.0, float(c) + (vello(P)[1] if cambio(c) is not None else 0))), 3)
    if v["barba"] or v["bigote"]: capa["vello"] = v
    else: capa.pop("vello", None)


PARPADO = {"normal": {}, "marcado": {"eyefold-concave": 0.9}, "caido": {"eyefold-convex": 1.0, "eyefold-down": 1.0, "eyefold-angle-down": 0.5}, "sin_pliegue": {"eyefold-convex": 1.0, "epicanthus-in": 1.0}}


def _parpado(r, cuerpo, avisos, quien):
    """`parpado`: normal, marcado (el pliegue se ve bien), caido (tapa el pliegue) o sin_pliegue."""
    if not r.get("parpado"): return
    q = busca(r["parpado"], PARPADO)
    if not q: avisos.append(f"{quien}: no conozco el párpado «{r['parpado']}»; hay: {', '.join(PARPADO)}"); return
    cuerpo["rasgos"] = {**{n: v for n, v in cuerpo["rasgos"].items() if not re.search(r"eyefold|epicanthus", n)}, **{f"eyes/{l}-eye-{n}": v for n, v in PARPADO[q].items() for l in "lr"}}


def _con_arrugas(cuerpo):
    """La piel de una persona mayor, menos alisada, para que sus arrugas se vean. Nunca más de lo que ya venía: las caras de partida nuevas no traen nada, y con 8 se les borraban."""
    D = cuerpo["dibujo"]; D.update(alisa=min(8, D.get("alisa", 14)), luzSuave=min(0.6, D.get("luzSuave", 0.85)))


def retoca(pide: dict, cuerpo: dict, capa: dict, avisos: list) -> tuple[dict, dict]:
    """Lo mismo sobre alguien ya resuelto: cambia lo que se pide y nada más. Así cambia de ropa o envejece un personaje recurrente."""
    cuerpo, capa = copy.deepcopy((cuerpo, capa)); quien, sem = pide.get("personaje_id", "personaje"), pide.get("seed", 0); r = pide.get("rasgos") or {}; C = cuerpo["cuerpo"]; hombre = C.get("gender", 1) > 0.5; az = lambda que: random.Random(f"{sem}-{que}" + (f"-{pide['otra']}" if pide.get("otra") and que in ("conjunto", "peinado") else ""))
    if r.get("envejece"): r = {**r, "edad": anos_de(C["age"]) + float(r["envejece"])}
    for n, m in (("cuerpo_complexion", "weight"), ("musculo", "muscle")):      # un poco más o menos de lo que tiene
        if (x := cambio(r.get(n))) is not None: C[m] = round(min(1.0, max(0.15, C[m] + x)), 3); r = {a: b for a, b in r.items() if a != n}
    if (x := cambio(r.get("edad"))) is not None: C["age"] = _macro(min(90, max(5, anos_de(C["age"]) + x))); r = {a: b for a, b in r.items() if a != "edad"}; x > 0 and anos_de(C["age"]) >= 60 and _con_arrugas(cuerpo)
    q = None
    if k := r.get("cuerpo_complexion"):
        q = busca(k, COMPLEXION, FLACO)
        if q: C["weight"], C["muscle"] = COMPLEXION[q]; cuerpo["rasgos"] = {**{n: v for n, v in cuerpo["rasgos"].items() if n not in {x for t in VOLUMEN.values() for x in t}}, **VOLUMEN.get(q, {})}
        else: avisos.append(f"{quien}: no conozco la complexión «{k}»; hay: {', '.join(COMPLEXION)}")
    if (e := edad_de(r, avisos, quien)) is not None: e = min(EDADES, key=lambda x: abs(x - e)); C["age"] = _macro(e)
    if e and e >= 60: _con_arrugas(cuerpo)
    if nino := anos_de(C["age"]) <= 13.5: C["proportions"] = 0.5      # el cuerpo de un niño: sin el talle ni las formas de un adulto
    joven = anos_de(C["age"]) < MAYOR
    if "cupsize" in C: C["cupsize"] = 0.0 if nino else C["cupsize"] or 0.2
    if r.get("envejece") and e >= 45 and r.get("canas") is None: capa["pelo"]["canas"] = max(capa["pelo"]["canas"], canas_de(e))
    amp = min(1.0, max(0.0, float(r.get("rostro_variacion", 0.55 if pide.get("libre") else 0))))
    if e and e <= 13: amp *= 0.6                               # una cara de niño con mucho carácter es la de un adulto
    if amp:                                                    # otra cara, con deslizadores: la malla es la misma
        x = az("cara"); capa["rasgos"] = {k: round(max(-1, min(1, v * (1 - amp) + x.triangular(-1, 1, 0) * amp * (0.5 if k[6:] in RG.BOCA else 0.9 if k[6:] in RG.DE_CAMPO else 1.0))), 3) for k, v in {**{"rasgo_" + n: 0.0 for n in [*RG.DE_CAMPO, *RG.DE_MALLA]}, **capa["rasgos"]}.items()}; capa["rasgos"]["rasgo_" + x.choice(list(RG.FORMAS))] = round(x.uniform(0.4, 0.9) * amp, 3)
    medidos = RG.son_medidos(cuerpo)
    if k and q in ("gordo", "corpulento"):                      # la cara engorda con el cuerpo
        for n, v in (("mejillas_llenas", 0.5), ("papada", 0.6), ("cara_ancha", 0.2), ("mandibula_ancha", 0.25)) if medidos else (("mejillas_llenas", 0.7), ("carrillos", 0.7), ("cara_ancha", 0.35), ("mandibula_ancha", 0.45)): capa["rasgos"]["rasgo_" + n] = round(min(1.0, max(0.0, capa["rasgos"].get("rasgo_" + n, 0)) * 0.5 + v * (1 if q == "gordo" else 0.6)), 3)
    if (k_ := limpio(r.get("cara") or "")):                    # la forma de la cara es una: la nueva quita la de antes
        if "cara_" + k_ in RG.FORMAS: capa["rasgos"] = {**{a: b for a, b in capa["rasgos"].items() if a[6:] not in RG.FORMAS}, "rasgo_cara_" + k_: 0.7}
        else: avisos.append(f"{quien}: no conozco la cara «{r['cara']}»; hay: {', '.join(x[5:] for x in RG.FORMAS)}")
    for n, v in r.items():                                     # y los que se digan uno a uno: {"ojos_grandes": 0.4}, o {"ojos_grandes": "+0.2"} sobre lo que tenga
        if n in RG.NUEVOS and not medidos: n = RG.NUEVOS[n]    # esa cara no lo tiene: el que más se le parece
        if n in RG.TODOS: capa["rasgos"]["rasgo_" + n] = min(1.0, max(-1.0, float(v))) if cambio(v) is None else round(min(1.0, max(0.0 if n in RG.FORMAS else -1.0, capa["rasgos"].get("rasgo_" + n, 0.0) + cambio(v))), 3)
    _cejas(r, cuerpo); _parpado(r, cuerpo, avisos, quien)
    nuevo = pide.get("libre")                                  # nadie dijo de quién partir: lo que no se diga, lo elige la semilla
    clara = any((q := hexa(r.get(n), None, [], "", t)) and q in {t[x] for x in cl} for n, t, cl in (("cabello_color", PELO, ("rubio", "rubio_oscuro", "rubio_platino", "platino", "pelirrojo", "cobrizo")), ("ojos", OJOS, ("azul", "celeste", "verde", "gris"))) if isinstance(r.get(n), str))
    if nuevo: capa["piel"] = az("piel").choice(list(PIEL.values())[:3 if clara else None])      # «niña rubia», sin decir la piel: de las claras
    if (x := cambio(r.get("tono_piel"))) is not None: capa["piel"], capa["labios"] = mueve(capa["piel"], x), mueve(capa["labios"], x * 0.6); r = {a: b for a, b in r.items() if a != "tono_piel"}
    if k := r.get("tono_piel"):
        q = busca(k, PIEL, IGUAL_PIEL); h = PIEL[q] if q else hexa(k, None, [], quien) if str(k).startswith("#") else None
        if h: capa["piel"] = h
        else: avisos.append(f"{quien}: no conozco el tono de piel «{k}»; hay: {', '.join(PIEL)}, o #rrggbb")
    morena = sum(_rgb(capa["piel"])) < 430                     # sin decirlo, a una piel morena no le salen el pelo naranja ni los ojos azules
    if nuevo:
        capa["pelo"].update(color=PELO[az("color").choice(["negro", "negro", "oscuro", "castano_oscuro"] if morena else ["negro", "oscuro", "castano", "castano", "castano_claro", "pelirrojo", "rubio"])], corte=None, canas=0.0); capa["pelo"]["peinado"] = az("peinado").choice(["corto", "degradado", "corto", "rapado", "afro"] if hombre else ["melena", "largo", "rizado_largo", "rizos_sueltos", "coleta", "afro"]); capa["ojos"] = OJOS[az("ojos").choice(["marron", "cafe", "oscuro"] if morena else ["marron", "cafe", "oscuro", "avellana", "verde", "azul"])]
        capa["altura"] = round(az("altura").uniform(0.96, 1.04), 3); capa["gafas"] = None; capa["bigote"] = False; capa["reloj"] = None; capa.pop("vello", None)
        if e and e >= 45: capa["pelo"]["canas"] = canas_de(e)
        if hombre and (an := anos_de(C["age"])) >= 24: capa["barba"] = az("barba").choice([0.0, 0.2, 0.4, 0.6] if an < 36 else [0.45, 0.6, 0.75, 0.9])      # la sombra de la barba: con la cara lisa del todo, un padre parece un muchacho
        _viste({"estilo": "casual"}, capa, hombre, quien, avisos, az, nino, joven)
    if nuevo or r.get("tono_piel"): capa["labios"], capa["rubor"] = labios_de(capa["piel"]), rubor_de(capa["piel"])
    for n, tabla in (("labios", None), ("ojos", OJOS)):
        if (x := cambio(r.get(n))) is not None: capa[n] = mueve(capa[n], x)
        elif r.get(n) and not isinstance(r[n], (int, float)): capa[n] = hexa(r[n], capa[n], avisos, quien, tabla)
    _peina(r, capa, quien, avisos); pide.get("cabello") and _menor(menor(pide["cabello"], avisos, quien), capa, quien, avisos, bool(cuerpo.get("maestro"))); _viste(pide.get("ropa") or {}, capa, hombre, quien, avisos, az, nino, joven)
    if "gafas" in r: capa["gafas"] = None if not r["gafas"] else hexa(r["gafas"], "#2a2430", [], quien) if isinstance(r["gafas"], str) else "#2a2430"
    _vello(r, capa, avisos, quien, anos_de(C["age"]))
    if r.get("reloj") is False: capa["reloj"] = None
    if any(limpio(a).startswith("reloj") for a in pide.get("accesorios") or []): capa["reloj"] = "L"      # los demás accesorios son objetos de la librería: los pone la escena
    if r.get("altura"):                                        # metros, una proporción (1,05: un 5 % más alto) o lo que crece («+0.03»)
        try: a = float(r["altura"]) + ((capa["altura"] or 1.0) if cambio(r["altura"]) is not None else 0); a = a / ALTO.get(edad_cerca(C["age"]), (1.76, 1.65))[0 if hombre else 1] if a > 1.3 or a < 0.7 else a; capa["altura"] = round(min(1.15, max(0.85, a)), 3)
        except (TypeError, ValueError): avisos.append(f"{quien}: no entiendo la altura «{r['altura']}»")
    return cuerpo, capa


# ---- qué piezas hacen falta
def _cosido(c): return "|".join(f"{k}={c[k]}" for k in ("largo", "manga", "escote", "vuelo", "cierre", "tela"))


def peinado(P):
    """El que se ve: el suyo o, si lo lleva recogido, la coleta o el moño que le toca, liso o rizado."""
    x = P.get("recogido"); q = RECOGIDO.get(P["peinado"]) if x else None
    return P["peinado"] if not q else x + ("_rizado" if q == "coleta_rizada" else "") if isinstance(x, str) else q


def piezas(capa: dict) -> list[str]:
    """Las del armario que lleva puestas esta capa: las que se ven. Las demás, si están, se quedan ocultas."""
    R, P = capa["ropa"], capa["pelo"]; r = []
    if R["entero"]: r.append(f"cosido|{R['entero']}|{_cosido(R['cosido'])}" if R["cosido"] else f"entero|{R['entero']}")
    else: r += [f"arriba|{R['arriba']}"] if R["arriba"] else []
    if R["arriba"] and R["tira"]: r.append(f"tira|{R['arriba']}" + ("|polo" if R.get("cuello") else ""))
    if R["abajo"]: r.append(f"abajo|{R['abajo']}")
    if R["calzado"]: r.append(f"calzado|{R['calzado']}")
    if capa.get("gorra"): r.append("gorra")
    if P["peinado"]:
        est = peinado(P); corte = P["corte"] if est == P["peinado"] else None
        r.append("pelo|" + est + (f"|{corte}" if corte is not None else "") + (f"|lados={P['lados']:g}" if P.get("lados") is not None and est in CORTOS[:3] else "") + ("|gorra" if capa.get("gorra") else "") + (f"|sobre {r[0]}" if r and r[0] != "gorra" and (corte or (0 if est == "coleta" else LLEGA.get(est, 0))) < -0.1 else ""))      # el pelo largo cae por fuera de la ropa que haya
    for que in ("barba", "bigote"):
        if x := (capa.get("vello") or {}).get(que): r.append(f"{que}|{x[0]}|{x[1]:g}" + (f"|sobre {r[0]}" if que == "barba" and x[1] >= 0.8 and r[0].startswith(("arriba", "entero", "cosido")) else ""))      # una barba que llega al pecho, también por fuera
    return r + [x for x, si in (("gafas", capa["gafas"]), ("bigote", capa["bigote"]), (f"reloj|{capa['reloj']}", capa["reloj"])) if si]


def es_falda(pieza) -> bool:
    """Si esa pieza lleva las dos piernas bajo la misma tela: una falda, un vestido, una túnica, un pareo. Quien la lleva se agacha con las rodillas juntas."""
    p, _, q = str(pieza or "").partition("|"); return p == "cosido" or p == "abajo" and q in ABAJO["falda"] or q.startswith("corte|") and de_corte(q)[1]["falda"] > 0


def parejas(capa: dict) -> list[str]:
    """Qué tapa a qué: «par§lo de dentro§lo de fuera». El pantalón no asoma por la prenda de encima; unas botas altas van por fuera de él, y
    cualquier otro calzado (con su calcetín), por dentro del pantalón o del overol."""
    p = piezas(capa); de = lambda *q: next((x for x in p if x.startswith(q)), None); ab, za = de("abajo|"), de("calzado|"); ar = de("arriba|"); falda = bool(ab) and ab[6:] in ABAJO["falda"]
    if falda and ar and ar[7:] != ab[6:]: r = [f"par§{ar}§{ab}"]      # la camisa que no nació con esa falda, metida por dentro
    else: r = [f"par§{ab}§{x}" for x in p if x.startswith(("arriba|", "cosido|"))] if ab else []
    largo = ab if ab and not ab.endswith("+corto") and not falda else de("entero|")
    return r + ([f"par§{largo}§{za}" if za[8:] in ALTAS and largo == ab else f"par§{za}§{largo}"] if za and largo else [])


ARQUETIPOS = 8


def arquetipo(n: int, como: dict | None = None) -> dict:
    """Uno de los cuerpos de los extras: sexo, complexión, edad, pelo, ropa y colores, todo de su número. `como`: lo que se pide de la multitud (reparto.de_la_multitud); la ropa se reparte entre ellos para que no vayan iguales, salvo que sea un uniforme."""
    como = como or {}; r = random.Random(f"extra-{n}"); ella = como["sexo"] == "mujer" if como.get("sexo") else n % 2 == 1; tono = list(PIEL)[1:]; ropa = como.get("ropa"); R = {"rostro_variacion": 0.6, "cuerpo_complexion": ["normal", "delgado", "robusto", "atletico", "corpulento"][(n * 3) % 5], "edad": r.choice([23, 32, 42, 52, 62, 72]), "tono_piel": tono[(n * 2 + 1) % len(tono)], **(como.get("rasgos") or {})}
    if (e := (como.get("rasgos") or {}).get("edad")): R["edad"] = min(MAYOR - 1, max(5, round(e * (0.8 + 0.2 * (n // 2 % 3))))) if e < MAYOR else max(MAYOR, round(e * (0.9 + 0.1 * (n // 2 % 3))))      # de la edad que se dice, más o menos
    return {"personaje_id": f"extra_{n}", "seed": 9000 + n, "libre": True, "libreria_base": "ref_mujer" if ella else "ref_hombre", "rasgos": R, "cabello": como.get("cabello"), "ropa": {**ropa, "turno": [0, "multitud", 0] if ropa.get("estilo") == "uniforme" else [n, "multitud", n // 2]} if ropa else {"estilo": ["casual", "casual", "formal", "casual"][(n // 2) % 4]}}


def extra(semilla: int, posturas: int) -> dict:
    """Quién es el extra de esa semilla: siempre el mismo cuerpo, la misma postura, la misma altura y los mismos colores."""
    r = random.Random(f"multitud-{semilla}"); return {"cuerpo": r.randrange(ARQUETIPOS), "postura": r.randrange(posturas), "altura": r.uniform(0.90, 1.08), "giro": r.uniform(-1, 1), "tono": r.random(), "estado": r.uniform(0.6, 1.3)}


# el código que fabrica a un personaje: si cambia, el que estaba guardado ya no vale
CODIGO = ("../persona.py", "hazlo.py", "acciones.py", "agarre.py", "armario.py", "arrugas.py", "barba.py", "capa.py", "cara.py", "comun.py", "esqueleto.py", "estados.py", "extras.py", "materiales.py", "pelo.py", "prendas.py", "rasgos.py", "resto.py")
VERSION = hashlib.sha1(b"".join((Path(__file__).resolve().parent / f).read_bytes().replace(b"\r\n", b"\n") for f in CODIGO if (Path(__file__).resolve().parent / f).exists())).hexdigest()[:10]


def huella(f) -> str:
    """El nombre de lo fabricado: el de lo que se pidió y el del código que lo hizo. El de un personaje principal es el de su maestro, y no cambia con el código."""
    if isinstance(f, dict) and f.get("maestro"): return f["maestro"]
    return hashlib.sha1((VERSION + json.dumps(f, sort_keys=True)).encode()).hexdigest()[:10]


def sitio(lib, cuerpo) -> Path:
    """Su carpeta en la librería: los principales, aparte, que no se rehacen cuando cambia el código."""
    return Path(lib) / ("principales" if cuerpo.get("maestro") else "personajes") / huella(cuerpo)
