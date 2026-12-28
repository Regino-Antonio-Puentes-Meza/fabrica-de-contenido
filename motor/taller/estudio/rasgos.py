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


def objetivos(n):
    """Los objetivos de MakeHuman de un rasgo: [(nombre, signo)]. Con dos sentidos, la media de los dos: así vale también en negativo."""
    if n in FORMAS: return [(FORMAS[n], 1.0)]
    c, lados = DE_MALLA[n]; car, nom = c.split("/"); return [(f"{car}/{l}{nom}-{s}", v) for l in (("l-", "r-") if lados else ("",)) for s, v in (("incr", 0.5), ("decr", -0.5))]
