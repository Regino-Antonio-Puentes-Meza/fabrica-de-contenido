"""Los escenarios que se montan con módulos (modulos.py), por su nombre: qué módulos lleva cada uno y qué se pisa. Son datos, sin Blender: los lee también quien solo comprueba un JSON (lugares.py, valida.py). Cualquier otro sitio —un bosque,
una playa, un pueblo— sale de su descripción, sin estar aquí."""

TIPOS = {"tunel_construccion": (["tunel_base", "terreno_obra"], "tierra"), "obra": (["terreno_obra", "edificio_obra", "andamios"], "tierra"), "via": (["urbano"], "asfalto"), "urbano": (["urbano"], "asfalto"), "interior": (["interior"], "interior"),
         "huerto": (["huerto"], "tierra"), "industrial": (["industrial", "tubos_industriales"], "hormigon"), "vacio": ([], "hormigon")}
INTERIORES = ("cocina", "salon", "sala", "dormitorio", "cuarto", "aula", "escuela", "colegio", "hospital", "consultorio", "restaurante", "cafeteria", "museo", "biblioteca", "gimnasio", "teatro", "despacho", "taller", "laboratorio", "sotano", "carcel", "celda")      # por dentro, todos salen con la misma habitación: lo suyo se lo dan sus objetos
SINONIMOS = {**dict.fromkeys(INTERIORES, "interior"), "huerta": "huerto", "parcela": "huerto", "tunel": "tunel_construccion", "calle": "via", "ciudad": "via", "carretera": "via", "casa": "interior", "habitacion": "interior", "oficina": "interior", "fabrica": "industrial", "nave": "industrial", "zona_industrial": "industrial", "construccion": "obra", "zona_de_construccion": "obra", "zona_construccion": "obra"}

# lo que mide, más o menos, una cosa que aún no está modelada: ancho, largo y alto, en metros, y con qué forma se marca su sitio (su delante, hacia -y). No es un modelo ni lo sustituye: es para que nada salga de un metro
# cuando mide veinte. Lo que no esté aquí va con lo de su categoría (escena.TAMANOS), y el `tamano` del JSON manda siempre
MIDEN = {
    "tabla surf, longboard, tabla corta": (0.56, 2.10, 0.07, "tabla"), "tabla remo, paddle, paddle surf, sup": (0.80, 3.20, 0.13, "tabla"), "bodyboard, corcho, tabla bodyboard": (0.55, 1.05, 0.06, "tabla"), "monopatin, patineta, skate, skateboard": (0.21, 0.80, 0.11, "tabla"), "tabla nieve, snowboard": (0.29, 1.55, 0.03, "tabla"),
    "lancha, motora, fueraborda, zodiac, bote motor": (2.10, 5.60, 1.50, "casco"), "barco, pesquero, remolcador, barco pesquero, barco pequeno": (4.00, 12.0, 4.80, "casco"), "yate": (5.50, 22.0, 7.50, "casco"), "velero, catamaran": (3.20, 9.50, 11.0, "casco"), "ferri, ferry": (16.0, 80.0, 20.0, "casco"), "crucero, buque, navio, carguero, portaaviones": (24.0, 160.0, 36.0, "casco"),
    "canoa, kayak, piragua": (0.75, 4.60, 0.40, "casco"), "barca, bote, barca remos, balsa": (1.55, 4.20, 0.70, "casco"), "moto agua, moto acuatica, jet ski": (1.15, 3.10, 1.05, "casco"), "submarino": (9.00, 60.0, 11.0, "cilindro"),
    "carro, coche, auto, automovil, taxi, patrulla": (1.85, 4.40, 1.50, "caja"), "camioneta, furgoneta, todoterreno, ambulancia": (2.00, 5.20, 2.10, "caja"), "camion, volqueta, trailer": (2.50, 8.50, 3.40, "caja"), "autobus, bus, guagua": (2.55, 11.0, 3.20, "caja"), "moto, motocicleta, scooter": (0.80, 2.10, 1.20, "caja"), "bicicleta, bici": (0.60, 1.75, 1.05, "caja"),
    "tren, vagon, locomotora, tranvia": (3.00, 20.0, 4.00, "caja"), "tractor": (2.20, 4.00, 2.70, "caja"), "carreta, carruaje, diligencia": (1.90, 4.20, 2.20, "caja"), "avion": (30.0, 34.0, 10.0, "caja"), "avioneta": (11.0, 8.30, 2.60, "caja"), "helicoptero": (2.60, 12.0, 3.40, "caja"), "globo": (15.0, 15.0, 21.0, "caja"), "cohete": (4.00, 4.00, 40.0, "caja"), "nave espacial, ovni": (9.00, 9.00, 3.20, "caja"), "grua": (3.00, 12.0, 26.0, "caja"),
    "caballo, camello, vaca, toro, burro, cebra, ciervo, alce": (0.75, 2.40, 1.90, "caja"), "perro, cabra, oveja, cerdo, lobo": (0.32, 0.95, 0.70, "caja"), "gato, conejo, gallina, zorro": (0.20, 0.45, 0.35, "caja"), "elefante": (2.40, 5.50, 3.10, "caja"), "leon, tigre, oso": (0.80, 2.20, 1.15, "caja"), "delfin, tiburon": (0.70, 3.00, 0.80, "caja"), "ballena": (3.20, 14.0, 3.00, "caja"), "tortuga": (0.80, 1.00, 0.40, "caja"), "pato, ganso, gaviota, paloma, loro": (0.25, 0.45, 0.35, "caja"),
    "sombrilla, parasol": (2.10, 2.10, 2.20, "sombrilla"), "tumbona, hamaca, reposera": (0.70, 1.90, 0.75, "asiento"), "toalla, alfombra, esterilla": (0.85, 1.70, 0.02, "caja"), "castillo arena": (0.70, 0.70, 0.50, "caja"), "pelota, balon": (0.24, 0.24, 0.24, "caja"), "flotador, salvavidas": (0.80, 0.80, 0.20, "caja"), "nevera portatil, cava": (0.40, 0.60, 0.42, "caja"), "hoguera, fogata": (0.90, 0.90, 0.40, "caja"), "tienda campana, carpa": (2.20, 2.40, 1.60, "caja"),
    "silla, silla plastico": (0.50, 0.55, 0.92, "asiento"), "taburete, banqueta, butaco": (0.38, 0.38, 0.46, "asiento"), "sillon, butaca, poltrona, mecedora": (0.82, 0.86, 0.98, "asiento"), "gradas, escalones, escalinata": (2.60, 0.90, 0.76, "asiento"), "murete, tapia": (2.00, 0.32, 0.48, "caja"), "bloque, bloque concreto": (0.60, 0.50, 0.45, "caja"), "mesa, escritorio": (1.40, 0.80, 0.75, "caja"), "sofa, divan": (2.00, 0.90, 0.85, "asiento"), "cama, catre, colchon": (1.50, 2.00, 0.95, "asiento"), "armario, estanteria, vitrina": (1.20, 0.50, 2.00, "caja"), "nevera, refrigerador": (0.70, 0.70, 1.80, "caja"), "televisor, pantalla, monitor": (1.20, 0.12, 0.72, "caja"), "computador, ordenador": (0.50, 0.40, 0.45, "caja"), "piano": (1.50, 0.70, 1.25, "caja"), "guitarra": (0.38, 0.12, 1.00, "caja"), "puerta": (0.90, 0.10, 2.05, "caja"), "escalera": (0.45, 0.10, 3.00, "caja"),
    "banca, banco": (1.60, 0.60, 0.85, "asiento"), "farola, farol, poste, semaforo": (0.40, 0.40, 5.00, "caja"), "fuente": (4.00, 4.00, 2.40, "caja"), "estatua, monumento": (1.40, 1.40, 3.20, "caja"), "columpio": (3.00, 1.80, 2.30, "caja"), "tobogan": (0.90, 3.40, 2.00, "caja"), "noria": (14.0, 45.0, 48.0, "caja"), "buzon, papelera": (0.45, 0.45, 1.05, "caja"), "contenedor": (2.44, 6.06, 2.60, "caja"), "barril, tonel": (0.60, 0.60, 0.90, "caja"), "cofre, baul, tesoro": (0.80, 0.50, 0.55, "caja"), "caja, paquete": (0.45, 0.45, 0.40, "caja"), "pozo": (1.60, 1.60, 1.00, "caja"),
    "puente, pasarela": (3.00, 12.0, 2.60, "caja"), "molino": (7.00, 7.00, 12.0, "caja"), "carrusel, tiovivo": (9.00, 9.00, 6.00, "caja"), "tarima": (8.00, 5.00, 1.10, "caja"), "trineo": (0.70, 2.00, 0.80, "caja"), "carretilla, carrito": (0.70, 1.40, 0.95, "caja"), "andamio": (2.20, 1.10, 4.00, "caja"), "parrilla, barbacoa, asador": (0.90, 0.55, 1.05, "caja"), "sacos, saco, bulto": (0.45, 0.70, 0.30, "caja"), "maceta, planta": (0.35, 0.35, 0.80, "caja"),
    "zepelin, dirigible": (14.0, 75.0, 18.0, "cilindro"), "satelite": (3.00, 9.00, 3.00, "caja"), "telescopio": (0.60, 1.30, 1.60, "caja"), "canon, catapulta": (1.50, 3.00, 1.60, "caja"), "ancla": (0.80, 0.30, 1.20, "caja"), "trono": (0.90, 0.90, 1.70, "asiento"), "atril, podio, pulpito": (0.60, 0.50, 1.15, "caja"), "valla publicitaria": (6.00, 0.40, 6.00, "caja"), "bandera, mastil": (1.20, 0.12, 5.00, "caja"),
    "cruz": (1.00, 0.20, 2.00, "caja"), "lapida": (0.70, 0.18, 0.90, "caja"), "ataud, sarcofago": (0.75, 2.05, 0.60, "caja"), "campana": (0.80, 0.80, 1.00, "caja"), "totem": (0.80, 0.80, 4.00, "caja"), "arpa": (0.45, 1.00, 1.70, "caja"), "tambor, bateria": (0.60, 0.60, 0.70, "caja"), "carroza": (1.90, 4.50, 2.60, "caja"), "jaula": (1.00, 1.00, 1.20, "caja"), "jarron, florero, anfora": (0.32, 0.32, 0.60, "caja"), "espejo": (0.60, 0.05, 1.70, "caja"), "lampara": (0.35, 0.35, 1.50, "caja"),
    "banera": (0.75, 1.70, 0.60, "caja"), "horno, lavadora": (0.60, 0.60, 0.88, "caja"), "ventilador": (0.45, 0.45, 1.20, "caja"), "llanta, neumatico": (0.65, 0.22, 0.65, "caja"), "hidrante": (0.35, 0.35, 0.75, "caja"), "silla ruedas": (0.65, 1.05, 0.95, "asiento"), "patinete": (0.45, 1.10, 1.10, "caja"), "trampolin": (0.50, 4.80, 1.20, "caja"), "porteria": (7.30, 2.00, 2.44, "caja"), "canasta": (1.80, 1.20, 3.60, "caja"),
    "libro, cuaderno, agenda, diario": (0.17, 0.24, 0.035, "caja"), "carpeta, revista, periodico": (0.24, 0.32, 0.02, "caja"), "cuadro, lienzo, pintura, retrato": (0.90, 0.04, 0.65, "caja"), "mochila, bolso, bolsa, morral": (0.34, 0.16, 0.42, "caja"), "telefono, celular, movil": (0.075, 0.009, 0.155, "caja"), "linterna, vela": (0.045, 0.045, 0.20, "caja"), "antorcha": (0.06, 0.06, 0.60, "caja"),
    "espada": (0.16, 0.03, 0.95, "caja"), "escoba, fregona, trapeador": (0.30, 0.06, 1.40, "caja"), "baston": (0.04, 0.04, 0.90, "caja"), "cana pescar": (0.03, 0.03, 2.40, "caja"), "remo": (0.16, 0.04, 2.20, "caja"), "violin": (0.21, 0.09, 0.60, "caja"), "almohada, cojin": (0.60, 0.40, 0.15, "caja"), "regalo": (0.30, 0.30, 0.25, "caja"), "mapa, carta": (0.21, 0.30, 0.004, "caja"),
    "lena, haz lena": (0.34, 0.55, 0.30, "caja"), "regadera": (0.22, 0.44, 0.34, "caja"), "manzana, pera, limon, tomate, fruta, patata, papa, cebolla": (0.08, 0.08, 0.08, "caja"), "pan, bocadillo, sandwich, empanada, arepa": (0.09, 0.22, 0.06, "caja"), "helado": (0.07, 0.07, 0.16, "caja"), "lapiz, boligrafo, pincel, pluma": (0.012, 0.012, 0.18, "caja"), "brocha, cepillo": (0.11, 0.03, 0.26, "caja"),
    "camara": (0.13, 0.08, 0.09, "caja"), "cuchillo, tijeras, cuchara, tenedor": (0.03, 0.015, 0.22, "caja"), "hacha": (0.05, 0.16, 0.72, "caja"), "sierra, serrucho": (0.03, 0.14, 0.55, "caja"), "microfono": (0.055, 0.055, 0.20, "caja"), "cometa, papalote, barrilete": (0.70, 0.04, 0.85, "caja"), "sarten": (0.26, 0.46, 0.07, "caja"),
    "trompeta, flauta, clarinete": (0.09, 0.09, 0.52, "caja"), "acordeon": (0.42, 0.22, 0.40, "caja"), "bate": (0.07, 0.07, 0.85, "caja"), "raqueta": (0.27, 0.03, 0.68, "caja"), "red, atarraya": (0.55, 0.45, 0.25, "caja"), "cuerda, soga": (0.34, 0.34, 0.12, "caja"),
    "hueso": (0.10, 0.46, 0.10, "caja"), "craneo, calavera": (0.17, 0.21, 0.20, "caja"), "esqueleto, momia": (0.50, 1.70, 0.26, "caja"), "fosil": (0.46, 0.36, 0.14, "caja"), "vasija, cantaro, olla, tinaja, urna": (0.38, 0.38, 0.44, "caja"), "capsula tiempo": (0.52, 0.30, 0.30, "caja"),
    "robot": (0.70, 0.50, 1.80, "caja"), "dinosaurio": (3.00, 12.0, 4.50, "caja"), "dragon": (6.00, 14.0, 5.00, "caja"),
}


def _llano(x):
    from variacion import limpio
    return [p for p in limpio(x).split("_") if p not in ("de", "del", "la", "el", "los", "las", "para", "con") and not p.isdigit()]


_MIDEN = {tuple(_llano(p)): m for q, m in MIDEN.items() for p in q.split(",")}
# los kilos de lo que se coge y no pesa lo que diría su tamaño: lo hueco, lo de espuma, lo de tela. De lo demás los calcula agarres.py
PESAN = {
    "tabla surf, longboard, tabla corta": 3.5, "tabla remo, paddle, paddle surf, sup": 11.0, "bodyboard, corcho, tabla bodyboard": 1.5, "monopatin, patineta, skate, skateboard": 2.5, "tabla nieve, snowboard": 3.2, "canoa, kayak, piragua": 26.0, "flotador, salvavidas": 1.2, "pelota, balon": 0.4, "sombrilla, parasol": 4.0,
    "tumbona, hamaca, reposera": 5.0, "toalla, alfombra, esterilla": 0.8, "nevera portatil, cava": 6.0, "guitarra": 1.8, "violin": 0.5, "arpa": 34.0, "tambor, bateria": 4.0, "cuadro, lienzo, pintura, retrato": 3.5, "espejo": 9.0, "mochila, bolso, bolsa, morral": 3.0, "almohada, cojin": 0.6, "silla, taburete, silla plastico": 4.5,
    "mesa, escritorio": 24.0, "sofa": 42.0, "cama": 45.0, "armario, estanteria, vitrina": 55.0, "nevera, refrigerador": 58.0, "televisor, pantalla, monitor": 14.0, "computador, ordenador": 7.0, "puerta": 18.0, "escalera": 9.0, "jarron, florero, anfora": 3.0, "lampara": 3.0, "patinete": 5.0, "llanta, neumatico": 9.0, "lena, haz lena": 8.0, "jaula": 7.0,
}
_PESAN = {tuple(_llano(p)): m for q, m in PESAN.items() for p in q.split(",")}
VIVOS = set("caballo camello vaca toro burro cebra ciervo alce perro cabra oveja cerdo lobo gato conejo gallina zorro elefante leon tigre oso delfin tiburon ballena tortuga pato ganso gaviota paloma loro robot dinosaurio dragon".split())


def en_la_mano(que):
    """Si eso lo puede llevar encima una persona («un hombre con una guitarra»): ni está vivo ni abulta más que ella."""
    m = mide(que); return bool(m) and not VIVOS & {x for p in _llano(que) for x in (p, p[:-1], p[:-2])} and max(m[:3]) < 2.5 and m[0] * m[1] * m[2] < 0.30


def kilos(que):
    """Lo que pesa una cosa, por su nombre, o None si no se sabe."""
    return _de(_PESAN, que)


def mide(que):
    """(ancho, largo, alto, forma) de una cosa por su nombre: «tablas de surf», «barco_02», «lancha rápida». None si no se sabe."""
    return _de(_MIDEN, que)


def mide_ella(que):
    """Lo mismo, si es de lo primero que se nombra: un «huevo de dinosaurio» no mide lo que un dinosaurio."""
    w = _llano(que); return _de({k: m for k, m in _MIDEN.items() if w and k[0] in (w[0], w[0][:-1], w[0][:-2])}, que)


def _de(tabla, que):
    w = _llano(que); uno = lambda p: {p, p[:-1] if p.endswith("s") else p, p[:-2] if p.endswith("es") else p}
    for n in range(min(3, len(w)), 0, -1):
        for i in range(len(w) - n + 1):
            for k, m in tabla.items():
                if len(k) == n and all(a in uno(b) for a, b in zip(k, w[i:i + n])): return m
    return None
