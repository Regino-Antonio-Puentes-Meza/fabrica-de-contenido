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
# el color de la piel sin luz ninguna, no el que se ve en una foto: la piel clara y la oscura de una carta de color son #c29682 y #735244. Más claras que esto salían de porcelana
PIEL = {"muy_claro": "#d9b09a", "claro": "#cf9f85", "medio_claro": "#c39072", "medio": "#b07e5e", "moreno": "#98674f", "oscuro": "#7a503c", "muy_oscuro": "#553729"}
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
    "deportivo": dict(el=[("camiseta", "corto", "zapatillas"), ("camiseta", "mallas", "zapatillas")], ella=[("camiseta", "mallas", "zapatillas")], arriba=["rojo", "azul", "amarillo", "turquesa", "negro"], abajo=["negro", "azul_marino"]),
    "epoca": dict(el=[("tunica", "mallas", "botas")], ella=[("vestido_epoca", None, "bailarinas")], arriba=["terracota", "verde_oliva", "burdeos", "azul_marino", "mostaza"], abajo=["marron", "gris_oscuro"]),
}
IGUAL_ESTILO = {"informal": "casual", "moderno": "casual", "diario": "casual", "elegante": "formal", "gala": "formal", "fiesta": "formal", "oficina": "formal", "ejecutivo": "formal", "negocios": "formal", "uniformado": "uniforme", "policia": "uniforme", "militar": "uniforme", "obrero": "trabajo", "obra": "trabajo", "mecanico": "trabajo", "industrial": "trabajo", "deporte": "deportivo", "medieval": "epoca", "antiguo": "epoca", "antigua": "epoca", "victoriano": "epoca", "victoriana": "epoca", "romano": "epoca", "renacentista": "epoca", "colonial": "epoca", "historico": "epoca", "de_epoca": "epoca"}
COSIDO_DE = {"vestido_epoca": ("vestido", dict(largo=0.95, manga=1.85, escote=0.16, vuelo=1.5, cierre="cinturon", tela="lana"))}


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
def rubor_de(piel): return round(min(0.75, max(0.2, (sum(_rgb(piel)) / 765 - 0.35) * 1.5)), 2)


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


def edad_cerca(m): return min(EDADES, key=lambda x: abs(x - anos_de(m)))
def canas_de(e): return round(min(1.0, max(0.0, (e - 42) / 36)), 2)
ALTO = {6: (1.17, 1.16), 9: (1.33, 1.32), 13: (1.56, 1.55)}      # lo que mide cada uno sin decir nada; de mayor, 1,76 y 1,65


def _viste(pide, capa, hombre, quien, avisos, az, nino=False):
    """La ropa: por prendas sueltas, por una prenda que trae su conjunto, o por un estilo. A una niña, las prendas de corte recto: las de mujer van entalladas."""
    i = 0 if hombre or nino else 1; R, K = capa["ropa"], capa["colores"]; est = limpio(pide.get("estilo") or ""); est = busca(est, ESTILO, IGUAL_ESTILO) if est else None; pr = limpio(pide.get("prenda") or ""); suelto = {}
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
    elif est: de_estilo = ESTILO[est]; suelto = dict(zip(("arriba", "abajo", "calzado"), az("conjunto").choice(de_estilo["el" if hombre else "ella"])))
    if suelto:                                                 # conjunto nuevo: los colores de antes ya no valen
        a = suelto["arriba"]; K.update(arriba=None, abajo=None, calzado=None, segundo=None); R.update(arriba=None, abajo=None, entero=None, cosido=None, tira=None, cuello=None); capa["rayas"] = False
        if a in COSIDO_DE: a, extra = COSIDO_DE[a]; cos = {**extra, **(cos or {})}
        if a in COSIDO: R["entero"] = a; R["cosido"] = {**COSIDO[a], **(cos or {})}
        elif a in ENTERO: R["entero"] = ENTERO[a][i]
        else: R["arriba"] = ARRIBA[a][i]
        R["abajo"] = ABAJO[suelto["abajo"]][i] if suelto["abajo"] else None; R["calzado"] = CALZADO[suelto["calzado"]][i]
        if pr in ("henley", "polo"): R["tira"] = "igual"; R["cuello"] = "polo" if pr == "polo" else None; K["arriba"] = COLOR["azul_marino"]      # la tapeta, de la misma tela
        if de_estilo:
            K["arriba"] = COLOR[az("arriba").choice(de_estilo["arriba"])]; c = K["arriba"] if de_estilo["abajo"] == "igual" else az("abajo").choice(de_estilo["abajo"]); K["abajo"] = COLOR.get(c, c)
        elif a in COSIDO: K["arriba"] = "#b3121d" if a == "vestido" else COLOR["terracota"]; K["abajo"] = COLOR["marron"] if R["abajo"] else None
        elif a == "overol_industrial": K["arriba"] = "#2f6fb5"; K["calzado"] = "#5a4030"
        if a == "overol_industrial": K["segundo"] = "#d9d4c9"      # la camiseta de debajo
    for parte, tabla, iguales, clave in (("abajo", ABAJO, IGUAL_ABAJO, "abajo"), ("calzado", CALZADO, IGUAL_CALZADO, "calzado")):      # y lo que se pida suelto, por encima
        if not pide.get(clave): continue
        q = busca(pide[clave], tabla, iguales)
        if not q: avisos.append(f"{quien}: «{pide[clave]}» no está; hay: {', '.join(tabla)}"); continue
        if parte == "abajo" and R["entero"] and not R["cosido"]: avisos.append(f"{quien}: con un overol no se ve «{pide[clave]}»"); continue
        if parte == "abajo" and R["entero"] and R["entero"] != "tunica": R.update(entero=None, cosido=None, arriba=ARRIBA["camisa" if q in ("falda", "pantalon") else "camiseta"][i]); K["arriba"] = K["segundo"] = None      # pantalón o falda en vez del vestido
        R[parte] = tabla[q][i]; K[parte] = None
    if R["cosido"]:
        for k in ("largo", "manga", "escote", "vuelo"):
            if isinstance(pide.get(k), (int, float)): R["cosido"][k] = round(float(pide[k]), 2)
    for clave, a in (("color", "arriba"), ("color_abajo", "abajo"), ("color_calzado", "calzado"), ("color2", "segundo")):
        if pide.get(clave): K[a] = hexa(pide[clave], K[a], avisos, quien)
    if pide.get("color") and limpio(pide.get("prenda") or "") in ("traje", "americana", "saco", "esmoquin") and not pide.get("color_abajo"): K["abajo"] = K["arriba"]      # un traje es de un color
    pa = limpio(pide.get("patron") or "")
    if pa in ("rayas", "franjas"): capa["rayas"] = True
    elif pa and pa not in ("liso", "traje", "peto", "botones"): avisos.append(f"{quien}: el dibujo de tela «{pa}» no está en 3D realista; queda liso")
    if capa["rayas"] and K["segundo"] is None: K["segundo"] = COLOR["azul_marino"] if K["arriba"] and sum(_rgb(K["arriba"])) > 560 else COLOR["blanco"]      # la otra raya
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
        _viste({"estilo": "casual"}, capa, hombre, quien, avisos, az, nino)
    if nuevo or r.get("tono_piel"): capa["labios"], capa["rubor"] = labios_de(capa["piel"]), rubor_de(capa["piel"])
    for n, tabla in (("labios", None), ("ojos", OJOS)):
        if (x := cambio(r.get(n))) is not None: capa[n] = mueve(capa[n], x)
        elif r.get(n) and not isinstance(r[n], (int, float)): capa[n] = hexa(r[n], capa[n], avisos, quien, tabla)
    _peina(r, capa, quien, avisos); pide.get("cabello") and _menor(menor(pide["cabello"], avisos, quien), capa, quien, avisos, bool(cuerpo.get("maestro"))); _viste(pide.get("ropa") or {}, capa, hombre, quien, avisos, az, nino)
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


def parejas(capa: dict) -> list[str]:
    """Qué tapa a qué: «par§lo de dentro§lo de fuera». El pantalón no asoma por la prenda de encima; unas botas altas van por fuera de él, y
    cualquier otro calzado (con su calcetín), por dentro del pantalón o del overol."""
    p = piezas(capa); de = lambda *q: next((x for x in p if x.startswith(q)), None); ab, za = de("abajo|"), de("calzado|"); ar = de("arriba|"); falda = bool(ab) and ab[6:] in ABAJO["falda"]
    if falda and ar and ar[7:] != ab[6:]: r = [f"par§{ar}§{ab}"]      # la camisa que no nació con esa falda, metida por dentro
    else: r = [f"par§{ab}§{x}" for x in p if x.startswith(("arriba|", "cosido|"))] if ab else []
    largo = ab if ab and not ab.endswith("+corto") and not falda else de("entero|")
    return r + ([f"par§{largo}§{za}" if za[8:] in ALTAS and largo == ab else f"par§{za}§{largo}"] if za and largo else [])


ARQUETIPOS = 8


def arquetipo(n: int) -> dict:
    """Uno de los cuerpos de los extras: sexo, complexión, edad, pelo, ropa y colores, todo de su número."""
    r = random.Random(f"extra-{n}"); ella = n % 2 == 1; tono = list(PIEL)[1:]
    return {"personaje_id": f"extra_{n}", "seed": 9000 + n, "libre": True, "libreria_base": "ref_mujer" if ella else "ref_hombre", "rasgos": {"rostro_variacion": 0.6, "cuerpo_complexion": ["normal", "delgado", "robusto", "atletico", "corpulento"][(n * 3) % 5], "edad": r.choice([23, 32, 42, 52, 62, 72]), "tono_piel": tono[(n * 2 + 1) % len(tono)]}, "ropa": {"estilo": ["casual", "casual", "formal", "casual"][(n // 2) % 4]}}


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
