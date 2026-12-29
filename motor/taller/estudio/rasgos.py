"""Los rasgos de una cara que se mueven con un deslizador de -1 a 1 (Shape Keys `rasgo_*`): otra persona sin otra malla."""

# deformaciones del espacio, hechas en cara.py. A +1 hacen esto; a -1, lo contrario
DE_CAMPO = {
    "ojos_grandes": "Ojos más grandes", "ojos_separados": "Ojos más separados", "ojos_rasgados": "La punta de fuera del ojo, más alta",
    "nariz_ancha": "Nariz más ancha", "nariz_larga": "Nariz más larga y saliente", "nariz_respingona": "La punta de la nariz, hacia arriba",
    "boca_ancha": "Boca más ancha", "labios_gruesos": "Labios más gruesos", "mandibula_ancha": "Mandíbula más ancha", "menton_largo": "Mentón más largo",
    "mejillas_llenas": "Mejillas más llenas", "cara_ancha": "Cara más ancha", "cejas_altas": "Cejas más altas",
}
# objetivos de MakeHuman (carpeta/nombre, y si hay uno por lado); los pasa a Shape Keys persona.py, con la misma deformación de dibujo que la cara
DE_MALLA = {
    "menton_ancho": ("chin/chin-width", False), "menton_alto": ("chin/chin-height", False), "menton_saliente": ("chin/chin-prominent", False),
    "nariz_grande": ("nose/nose-scale-horiz", False), "nariz_alta": ("nose/nose-scale-vert", False), "nariz_puente": ("nose/nose-width1", False), "nariz_volumen": ("nose/nose-volume", False), "nariz_curva": ("nose/nose-hump", False), "nariz_aletas": ("nose/nose-flaring", False),
    "labio_arriba": ("mouth/mouth-upperlip-volume", False), "labio_abajo": ("mouth/mouth-lowerlip-volume", False), "frente_alta": ("forehead/forehead-scale-vert", False), "sienes": ("forehead/forehead-temple", False),
    "pomulos": ("cheek/cheek-bones", True), "carrillos": ("cheek/cheek-volume", True), "orejas_grandes": ("ears/ear-scale", True), "orejas_despegadas": ("ears/ear-wing", True),
}
BOCA = {"boca_ancha", "labios_gruesos", "labio_arriba", "labio_abajo"}      # los que enseguida cambian el gesto: al variar solos, la mitad
# la forma de la cabeza: de estas, una (de 0 a 1)
FORMAS = {"cara_ovalada": "head/head-oval", "cara_redonda": "head/head-round", "cara_cuadrada": "head/head-square", "cara_rectangular": "head/head-rectangular", "cara_triangular": "head/head-triangular", "cara_diamante": "head/head-diamond"}

# Los mismos, medidos: en las caras de partida de los personajes nuevos (fichas/base_*.json, `"estudio": {"rasgos": "medidos"}`). Los de arriba se pusieron a ojo y la mitad no se nota
# de frente: con ellos, todos los que salían de una foto tenían la misma cara. Aquí el número dice lo mismo en todos, en milímetros frente a lo que varía la gente: a 0,3 lo tiene así de
# marcado una persona de cada seis; a 0,6, una de cada cuarenta; a 1, casi nadie. Cada uno es cuántas veces el de cara.py, o de qué objetivos de MakeHuman se compone (el que lo crece, el
# que lo mengua, cuánto; con @, uno por lado). Los de arriba no se tocan: con ellos están hechos Key, Regi y los que ya salieron.
def _d(n, cuanto): return n + "-incr", n + "-decr", cuanto
MEDIDOS = {
    "cara_ancha": 1.6, "mandibula_ancha": 1.5, "ojos_grandes": 1.5, "ojos_separados": 1.7, "ojos_rasgados": 1.1, "cejas_altas": 1.3, "nariz_respingona": 1.5, "boca_ancha": 1.05,
    "sienes": [_d("forehead/forehead-temple", 1.3)], "pomulos": [_d("cheek/@cheek-bones", 1.7)], "mejillas_llenas": [_d("cheek/@cheek-volume", 1.3), _d("cheek/@cheek-inner", 0.6), _d("head/head-fat", 0.25)],
    "menton_largo": [_d("chin/chin-height", 0.9)], "menton_ancho": [_d("chin/chin-width", 1.1)], "menton_saliente": [_d("chin/chin-prominent", 1.1), _d("chin/chin-prognathism", 0.7)],
    "nariz_ancha": [_d("nose/nose-scale-horiz", 0.9), _d("nose/nose-flaring", 1.0), _d("nose/nose-width3", 0.2)], "nariz_puente": [_d("nose/nose-width1", 1.7), _d("nose/nose-width2", 1.5)],
    "nariz_larga": [("nose/nose-trans-down", "nose/nose-trans-up", 1.1), _d("nose/nose-scale-vert", 0.8)], "nariz_saliente": [_d("nose/nose-scale-depth", 0.9)],
    "nariz_grande": [_d("nose/nose-scale-horiz", 0.7), _d("nose/nose-scale-depth", 0.5), _d("nose/nose-scale-vert", 0.7), ("nose/nose-trans-down", "nose/nose-trans-up", 0.6), _d("nose/nose-width2", 0.7)],
    "nariz_curva": [_d("nose/nose-hump", 0.9), ("nose/nose-curve-convex", "nose/nose-curve-concave", 0.8)], "nariz_volumen": [_d("nose/nose-point-width", 2.4), _d("nose/nose-width3", 0.25)],
    "labio_arriba": [_d("mouth/mouth-upperlip-height", 1.5), _d("mouth/mouth-upperlip-volume", 0.6)], "labio_abajo": [_d("mouth/mouth-lowerlip-height", 1.2), _d("mouth/mouth-lowerlip-volume", 0.6)],
    "orejas_grandes": [_d("ears/@ear-scale", 0.7)], "papada": [_d("neck/neck-double", 1.0)],
}
NUEVOS = {"nariz_saliente": "nariz_larga", "papada": "carrillos"}      # los que solo tienen esas caras, y cuál hace sus veces en una de antes
TODOS = [*DE_CAMPO, *DE_MALLA, *NUEVOS, *FORMAS]


def son_medidos(ficha): return (ficha.get("estudio") or {}).get("rasgos") == "medidos"


def de_malla(medidos=False):
    """Los que hace persona.py, con objetivos de MakeHuman; los demás los hace cara.py."""
    return [*DE_MALLA, *(n for n, r in MEDIDOS.items() if medidos and n not in DE_MALLA and isinstance(r, list)), *FORMAS]


def veces(n, medidos=False):
    """Cuántas veces lo suyo mueve cara.py un rasgo de los que hace ella: 0 si en esta cara lo hace persona.py."""
    r = MEDIDOS.get(n, 1.0) if medidos else 1.0; return 0.0 if isinstance(r, list) else r


# lo que hacen los años en una cara, a los 75: bolsas, surcos, el párpado y la mejilla que caen, la comisura, el labio más fino y la papada. A los 35, nada
ANOS = {"head/head-age-incr": 0.75, "mouth/mouth-laugh-lines-in": 0.9, "mouth/mouth-angles-down": 0.18, "mouth/mouth-upperlip-height-decr": 0.35, "neck/neck-double-incr": 0.35, "nose/nose-point-down": 0.1, "chin/chin-jaw-drop-incr": 0.5,
        **{f"{a}/{l}{b}": v for a, b, v in (("eyes", "eye-bag-incr", 0.8), ("eyes", "eye-eyefold-down", 0.5), ("cheek", "cheek-trans-down", 0.45), ("cheek", "cheek-inner-decr", 0.5)) for l in ("l-", "r-")}}


def con_anos(rasgos, edad):
    """Los rasgos de MakeHuman de una cara medida, a esa edad (la de MakeHuman: 0,5 son 25 años, y 1, 90). La malla vieja de MakeHuman apenas envejece: con 62 años parecía de 25 con canas.
    Lo que hacía joven a la cara se va antes de los 45, y de los 35 en adelante llega lo de `ANOS`."""
    e = 25 + 130 * max(0.0, edad - 0.5); t = min(1.0, max(0.0, (e - 35) / 40)); joven = min(1.0, max(0.0, (45 - e) / 20)); r = {n: v * (joven if n.endswith(("age-decr", "bag-decr")) else 1) for n, v in rasgos.items()}
    for n, v in ANOS.items(): r[n] = r.get(n, 0.0) + v * t
    return {n: round(v, 4) for n, v in r.items() if v}


def objetivos(n, medidos=False):
    """Los objetivos de MakeHuman de un rasgo: [(nombre, cuánto)]. Con dos sentidos, la media de los dos: así vale también en negativo."""
    if n in FORMAS: return [(FORMAS[n], 1.0)]
    if medidos and n in MEDIDOS: return [(q.replace("@", l), v * cuanto) for a, b, cuanto in MEDIDOS[n] for q, v in ((a, 0.5), (b, -0.5)) for l in (("l-", "r-") if "@" in q else ("",))]
    c, lados = DE_MALLA[n]; car, nom = c.split("/"); return [(f"{car}/{l}{nom}-{s}", v) for l in (("l-", "r-") if lados else ("",)) for s, v in (("incr", 0.5), ("decr", -0.5))]
