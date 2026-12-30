"""De cómo es un sitio, a las piezas con que se hace: qué se pisa, qué relieve y qué agua tiene, qué crece, qué hay construido, qué se ve a lo lejos y qué cosas hay por medio.

    python lugares.py "una cala con palmeras altas, tres chozas de paja a la derecha y montañas nevadas al fondo"        lo que entiende, en JSON

No hay un escenario por cada clase de escena. Cada pieza es una línea de datos con las palabras que la nombran, y un sitio es la suma de las que diga su descripción. Las palabras cortas —«playa», «desierto», «pueblo»— no
tienen nada propio: son otra descripción (ATAJOS), que se lee igual que la que venga en el JSON; quitar una de ahí no quita nada que no se pueda describir. El agua sale de los registros de `agua.py` y `mar.py`. Lo que no está en
ninguna tabla y parece una cosa va a los objetos: el de la librería o, si aún no está modelado, su sitio marcado (`escena.resuelve_objetos`). Lo demás que no se entienda se avisa.

Aquí solo se lee; lo monta `paisaje.py`. Añadir una pieza es añadir su línea. Sin Blender."""
import re

import indicacion as IN
import trabajos as TR
import variacion as V
from trabajos import NUMERO, llano, singular

# ---- las piezas
SUELOS = {      # los de clima.SUELOS
    "arena": dict(dicen=("arena", "arenal", "arenas", "suelo arenoso")), "hierba": dict(dicen=("hierba", "cesped", "pasto", "grama", "prado", "pradera", "potrero", "campo", "suelo verde")), "tierra": dict(dicen=("tierra", "suelo seco")), "tierra_batida": dict(dicen=("tierra batida", "tierra apisonada", "tierra pisada", "calle de tierra", "calles de tierra", "polvo")),
    "barro": dict(dicen=("barro", "lodo", "fango", "barrizal", "lodazal")), "nieve": dict(dicen=("nieve", "hielo", "suelo nevado")), "asfalto": dict(dicen=("asfalto", "pavimento", "carretera", "calle", "calzada", "aparcamiento", "parqueadero", "pista")),
    "hormigon": dict(dicen=("hormigon", "cemento", "concreto", "acera", "andador", "explanada")), "losas": dict(dicen=("losas", "losa", "baldosas", "enlosado", "plaza")), "adoquines": dict(dicen=("adoquines", "adoquinado", "empedrado", "calle empedrada", "calles empedradas")), "roca": dict(dicen=("roca viva", "suelo de roca", "suelo de piedra", "suelo rocoso", "pedregal")), "grava": dict(dicen=("grava", "gravilla", "guijarros", "cascajo", "cantos rodados")),
}
CAMINOS = {     # por donde se anda, si no es una calle: pasa bajo los pies de quien va por él (paisaje.camino). ancho: metros
    "camino": dict(dicen=("camino", "caminos", "caminito", "camino de tierra"), ancho=1.9), "sendero": dict(dicen=("sendero", "senderos", "senda", "trocha", "vereda"), ancho=1.0),
}
RELIEVES = {    # alto: metros; ancho: de una cima a otra; cresta: 1, con filo a un lado, como lo deja el viento
    "llano": dict(dicen=("llano", "llanura", "planicie", "terreno plano"), alto=0.0, ancho=30.0, cresta=0.0), "dunas": dict(dicen=("duna", "dunas", "medano", "medanos"), alto=4.2, ancho=26.0, cresta=1.0),
    "lomas": dict(dicen=("loma", "lomas", "ladera", "laderas", "cuesta", "cuestas", "ondulado", "ondulada", "monticulos", "terreno ondulado"), alto=3.0, ancho=34.0, cresta=0.0), "quebrado": dict(dicen=("quebrado", "accidentado", "barrancos", "desniveles"), alto=5.0, ancho=16.0, cresta=0.4),
}
PLANTAS = {     # especie: la que crece (arboles.ESPECIES); si son varias, se mezclan. Las que no tienen, por su forma (paisaje.FORMAS). alto: de cuánto a cuánto; cada: una cada tantos metros cuadrados; cerca: a cuánto de la acción puede estar la primera; hileras: lo que se plantan, a cuántos metros una calle de otra y un pie de otro
    "palmera": dict(dicen=("palmera", "palmeras", "palma", "palmas", "cocotero", "cocoteros"), forma="palma", alto=(5.0, 9.0), color="#5f8038", cada=70, cerca=4.5), "arbol": dict(dicen=("arbol", "arboles", "arboleda", "olmo", "olmos", "haya", "hayas", "fresno", "fresnos"), especie=("roble", "arce", "frutal"), forma="copa", alto=(5.0, 9.0), color="#5d7f34", cada=60, cerca=6.0),
    "pino": dict(dicen=("pino", "pinos"), especie=("pino", "abeto", "pino"), forma="aguja", alto=(6.0, 11.0), color="#3f5f38", cada=50, cerca=6.0), "abeto": dict(dicen=("abeto", "abetos", "picea", "piceas", "conifera", "coniferas", "pino de navidad", "pinos de navidad"), especie="abeto", forma="aguja", alto=(5.0, 11.0), color="#3f5f38", cada=45, cerca=5.5), "cipres": dict(dicen=("cipres", "cipreses"), especie="cipres", forma="aguja", alto=(5.0, 9.0), color="#35502f", cada=40, cerca=4.5),
    "roble": dict(dicen=("roble", "robles"), especie="roble", forma="copa", alto=(6.0, 10.0), color="#5d7f34", cada=75, cerca=6.5), "encina": dict(dicen=("encina", "encinas", "alcornoque", "alcornoques"), especie="encina", forma="copa", alto=(4.5, 7.5), color="#5f7440", cada=70, cerca=6.0), "alamo": dict(dicen=("alamo", "alamos", "chopo", "chopos"), especie="alamo", forma="copa", alto=(8.0, 13.0), color="#7f9c46", cada=45, cerca=5.5), "abedul": dict(dicen=("abedul", "abedules"), especie="abedul", forma="copa", alto=(7.0, 11.0), color="#9ab650", cada=45, cerca=5.0),
    "sauce": dict(dicen=("sauce", "sauces", "sauce lloron", "sauces llorones"), especie="sauce", forma="copa", alto=(6.0, 9.0), color="#a3b85c", cada=90, cerca=6.0), "olivo": dict(dicen=("olivo", "olivos", "olivar", "olivares"), especie="olivo", forma="copa", alto=(3.0, 5.0), hileras=(7.5, 6.0), color="#9aa886", cada=42, cerca=4.5), "acacia": dict(dicen=("acacia", "acacias"), especie="acacia", forma="copa", alto=(5.0, 8.0), color="#8a9a50", cada=140, cerca=7.0), "ceiba": dict(dicen=("ceiba", "ceibas", "saman", "samanes"), especie="ceiba", forma="copa", alto=(9.0, 14.0), color="#74963c", cada=170, cerca=8.0),
    "mango": dict(dicen=("arbol de mango", "arboles de mango", "palo de mango", "palos de mango", "mangos"), especie="mango", forma="copa", alto=(5.0, 8.0), hileras=(9.0, 8.0), color="#567a30", cada=80, cerca=6.0), "eucalipto": dict(dicen=("eucalipto", "eucaliptos"), especie="eucalipto", forma="copa", alto=(9.0, 15.0), color="#97a98a", cada=50, cerca=5.5), "frutal": dict(dicen=("frutal", "frutales", "arbol frutal", "arboles frutales", "peral", "perales", "ciruelo", "ciruelos"), especie=("frutal", "manzano"), forma="copa", alto=(3.0, 4.6), hileras=(5.6, 4.4), color="#64893a", cada=34, cerca=4.0), "manzano": dict(dicen=("manzano", "manzanos"), especie="manzano", forma="copa", alto=(3.0, 4.6), hileras=(5.6, 4.4), color="#7c9a44", cada=34, cerca=4.0),
    "naranjo": dict(dicen=("naranjo", "naranjos", "naranjal", "naranjales", "mandarino", "mandarinos"), especie="naranjo", forma="copa", alto=(2.6, 4.2), hileras=(5.6, 4.2), color="#527d30", cada=30, cerca=4.0), "limonero": dict(dicen=("limonero", "limoneros"), especie="limonero", forma="copa", alto=(2.4, 3.8), hileras=(5.4, 4.0), color="#6a9138", cada=30, cerca=4.0), "cerezo": dict(dicen=("cerezo", "cerezos", "almendro", "almendros"), especie="cerezo", forma="copa", alto=(3.6, 6.0), hileras=(6.4, 5.4), color="#f2c9d6", cada=48, cerca=5.0), "jacaranda": dict(dicen=("jacaranda", "jacarandas"), especie="jacaranda", forma="copa", alto=(5.0, 8.0), color="#a27fd0", cada=70, cerca=6.0),
    "guayacan": dict(dicen=("guayacan", "guayacanes", "araguaney", "araguaneyes"), especie="guayacan", forma="copa", alto=(5.0, 9.0), color="#e9b91c", cada=70, cerca=6.0), "arce": dict(dicen=("arce", "arces"), especie="arce", forma="copa", alto=(6.0, 10.0), color="#7d9d3f", cada=60, cerca=6.0), "alerce": dict(dicen=("alerce", "alerces"), especie="alerce", forma="aguja", alto=(6.0, 11.0), color="#93a850", cada=45, cerca=5.5), "rosal": dict(dicen=("rosal", "rosales"), especie="rosal", forma="bola", alto=(0.7, 1.2), color="#c22f45", cada=20, cerca=2.4), "arbusto": dict(dicen=("arbusto", "arbustos", "matorral", "matorrales", "seto", "setos", "maleza", "zarza", "zarzas"), especie="arbusto", forma="bola", alto=(0.6, 1.5), color="#55702f", cada=26, cerca=2.6), "helecho": dict(dicen=("helecho", "helechos"), forma="helecho", alto=(0.45, 0.95), color="#5d8436", cada=16, cerca=2.0),
    "hojarasca": dict(dicen=("hojarasca", "hojas secas", "hojas caidas"), forma="hojarasca", alto=(0.02, 0.05), color="#8f5a2a", cada=0.9, cerca=0.0),
    "cactus": dict(dicen=("cactus", "cactos", "saguaro", "saguaros", "nopal", "nopales"), forma="columna", alto=(1.2, 3.8), color="#58764a", cada=90, cerca=3.2), "juncos": dict(dicen=("juncos", "junco", "canas", "cañaveral", "canaveral", "hierba alta", "pajonal", "trigo", "trigal", "espigas"), forma="mata", alto=(0.6, 1.4), color="#8f8a48", cada=3.0, cerca=2.0),
    "flores": dict(dicen=("flores", "flor", "amapolas", "margaritas", "girasoles", "lavanda"), forma="flor", alto=(0.25, 0.6), color="#d8b13a", cada=2.2, cerca=1.6), "piedras": dict(dicen=("roca", "rocas", "piedra", "piedras", "penasco", "penascos", "pedruscos"), forma="piedra", alto=(0.4, 1.8), color="#8a8378", cada=38, cerca=2.8), "tronco seco": dict(dicen=("tronco seco", "troncos secos", "arbol seco", "arboles secos", "arbol muerto", "arboles muertos", "arbol pelado", "arboles pelados", "madera a la deriva"), especie="seco", forma="seco", alto=(2.4, 5.0), color="#8d7b66", cada=110, cerca=4.0),
}
CASA = dict(ancho=7.0, fondo=6.0, pisos=1, piso=2.7, tejado="aguas", tejas="barro", muro="#e4dccd", cubierta="#9a5238", hueco="ventanas", torre=0.0, sillar=0.0, cuantas=3)
OBRAS = {       # lo construido: unos muros, un tejado y sus huecos; `tonos`, de qué colores se pintan, si no se dice. tejado: plano, aguas, paja, toldo, cono, almenas, punta o escalones; tejas: de qué es el de dos aguas (paisaje.TEJAS); hueco: ventanas, cristal, abierto, ciego o columnas (y `roto`, cuántas de ellas lo están, de 0 a 1); genero: si tiene cosas a la venta; torre: metros que sube una, si la lleva; sillar: lo alto de cada hilada de piedra, si se le ven los bloques
    "casa": dict(CASA, dicen=("casa", "casas", "casita", "casitas", "vivienda", "viviendas", "chalet"), tonos=("#e4dccd", "#dcbf8c", "#cf9d7c", "#b7c4bf", "#ece6d8", "#d9ab93", "#c9c3a6")), "choza": dict(CASA, dicen=("choza", "chozas", "bohio", "bohios", "maloca", "rancho de paja", "cabana de paja", "cabanas de paja", "palapa", "palapas"), ancho=4.4, fondo=4.0, piso=2.1, tejado="paja", muro="#a98a5c", cubierta="#b39a62", hueco="ventanas"),
    "cabana": dict(CASA, dicen=("cabana", "cabanas", "casa de madera", "casas de madera", "refugio", "bungalo", "bungalos"), ancho=5.4, fondo=4.6, piso=2.4, tejas="tablillas", muro="#8a6545", cubierta="#5d4a3a"), "edificio": dict(CASA, dicen=("edificio", "edificios", "bloque", "bloques", "hotel", "hoteles", "apartamentos", "oficinas"), ancho=15.0, fondo=11.0, pisos=6, piso=3.0, tejado="plano", muro="#c9c2b4", cubierta="#8a8780", cuantas=4),
    "rascacielos": dict(CASA, dicen=("rascacielos", "torres de oficinas"), ancho=22.0, fondo=20.0, pisos=28, piso=3.2, tejado="plano", muro="#8fa0ac", cubierta="#6d7378", hueco="cristal", cuantas=5), "puesto": dict(CASA, dicen=("puesto", "puestos", "quiosco", "kiosco", "quioscos", "chiringuito", "chiringuitos", "caseta", "casetas", "tenderete", "tienda", "tiendas", "bar"), ancho=3.2, fondo=2.4, piso=2.3, tejado="toldo", muro="#c9a36a", cubierta="#c2503c", hueco="abierto", genero=True, cuantas=2),
    "techado": dict(CASA, dicen=("techado", "cubierta", "marquesina", "cobertizo", "porche", "carpa", "carpas", "gasolinera", "pergola", "kiosko"), ancho=7.0, fondo=5.0, piso=3.4, tejado="plano", muro="#d5d2ca", cubierta="#dcd8ce", hueco="sin muros", cuantas=1), "nave": dict(CASA, dicen=("nave", "naves", "almacen", "almacenes", "bodega", "galpon", "hangar", "granero", "establo"), ancho=14.0, fondo=20.0, piso=5.4, tejas="chapa", muro="#9a5a45", cubierta="#6f7478", hueco="porton", cuantas=1),
    "iglesia": dict(CASA, dicen=("iglesia", "capilla", "ermita", "catedral", "basilica"), ancho=8.0, fondo=15.0, piso=6.5, muro="#ded5c2", torre=14.0, cuantas=1), "torre": dict(CASA, dicen=("torre", "torres", "torreon", "atalaya"), ancho=4.5, fondo=4.5, pisos=4, piso=3.2, tejado="plano", muro="#a49a88", sillar=0.42, cuantas=1), "faro": dict(CASA, dicen=("faro", "faros"), ancho=4.6, fondo=4.6, pisos=5, piso=3.2, tejado="cono", redonda=True, muro="#ece7dc", cubierta="#a8362c", cuantas=1),
    "templo": dict(CASA, dicen=("templo", "templos", "partenon", "santuario"), ancho=12.0, fondo=20.0, piso=7.0, hueco="columnas", muro="#d8cdb4", cubierta="#b9a582", sillar=0.62, cuantas=1), "ruinas": dict(CASA, dicen=("ruina", "ruinas", "columnata", "columnas", "columna"), ancho=11.0, fondo=14.0, piso=5.6, tejado="nada", hueco="columnas", roto=0.6, muro="#cfc2a4", cuantas=1),
    "piramide": dict(CASA, dicen=("piramide", "piramides", "zigurat"), ancho=58.0, fondo=58.0, pisos=30, piso=1.25, tejado="escalones", sillar=1.25, donde="fondo", muro="#c7ab7c", cubierta="#c7ab7c", hueco="ciego", cuantas=2), "obelisco": dict(CASA, dicen=("obelisco", "obeliscos"), ancho=2.4, fondo=2.4, piso=19.0, tejado="punta", muro="#c9b590", cubierta="#c9b590", hueco="ciego", cuantas=1),
    "castillo": dict(CASA, dicen=("castillo", "fortaleza", "muralla", "un fuerte", "el fuerte"), ancho=26.0, fondo=18.0, pisos=2, piso=4.6, tejado="almenas", muro="#9a8f7c", torre=15.0, sillar=0.55, cuantas=1), "tapia": dict(CASA, dicen=("tapia", "tapias", "muro", "muros", "pared"), ancho=16.0, fondo=0.4, piso=2.2, tejado="plano", muro="#cfc3ab", hueco="ciego", cuantas=1), "cerca": dict(CASA, dicen=("cerca", "cercas", "valla", "vallas", "empalizada", "verja", "alambrada"), ancho=18.0, fondo=0.12, piso=1.1, tejado="nada", muro="#8a6b4a", hueco="tablas", cuantas=1),
}
FONDOS = {      # lo que asoma en el horizonte: a cuántos metros, lo alto que es y lo que tiene de pico
    "montanas": dict(dicen=("montana", "montanas", "sierra", "cordillera", "picos", "cumbres", "nevados", "volcan", "volcanes", "monte", "montes"), lejos=900.0, alto=230.0, pico=1.0, color="#6f7f78"), "colinas": dict(dicen=("colina", "colinas", "cerro", "cerros"), lejos=330.0, alto=52.0, pico=0.25, color="#74855a"),
    "ciudad": dict(dicen=("ciudad", "skyline", "horizonte de edificios"), lejos=420.0, alto=95.0, pico=0.0, color="#8d979c"), "arboles": dict(dicen=("linea de arboles", "bosque lejano", "arboles lejanos"), lejos=120.0, alto=11.0, pico=0.0, color="#4d6238"), "islas": dict(dicen=("isla", "islas", "islote", "islotes"), lejos=700.0, alto=58.0, pico=0.5, color="#5f7566"), "acantilados": dict(dicen=("acantilado lejano", "acantilados al fondo", "farallones"), lejos=380.0, alto=75.0, pico=0.1, color="#8d8273"),
}
# palabras cortas para sitios que se describen a menudo, y cómo es algo, dicho con un adjetivo: otra descripción, sin nada propio. Lo que ya diga el JSON manda sobre ella
ATAJOS = {
    "playa": "arena, palmeras", "cala": "arena, rocas, colinas al fondo", "costa": "hierba, colinas al fondo", "isla": "arena, palmeras, mar", "caserio": "hierba, casas alrededor, arboles", "desierto": "arena, dunas, cactus, montanas al fondo", "oasis": "arena, dunas, palmeras alrededor, un estanque", "sabana": "hierba, acacias, colinas al fondo", "parque": "cesped, arboles, arbustos", "jardin": "cesped, arbustos, flores, un arbol", "pueblo": "tierra batida, casas alrededor, colinas al fondo",
    "aldea": "tierra batida, chozas alrededor, arboles", "granja": "hierba, un granero, una cerca, arboles, colinas al fondo", "montana": "hierba, terreno ondulado, pinos, montanas al fondo", "valle": "hierba, flores, montanas al fondo", "nevado": "nieve, pinos, montanas nevadas al fondo", "puerto": "hormigon, mar, muelle, naves", "plaza": "losas, casas alrededor, un arbol", "mercado": "tierra batida, muchos puestos alrededor, casas al fondo", "cementerio": "hierba, cipreses, una tapia", "castillo": "hierba, castillo, colinas al fondo", "ciudad": "asfalto, edificios alrededor, ciudad al fondo", "azotea": "losas, ciudad al fondo",
    "bosque": "hierba, muchos arboles alrededor, arbustos, helechos, piedras, linea de arboles al fondo", "selva": "hierba, muchos arboles alrededor, ceibas, palmeras, helechos, arbustos, juncos a los lados, linea de arboles al fondo", "pinar": "hierba, muchos pinos alrededor, piedras, linea de arboles al fondo", "campo": "hierba, arboles, colinas al fondo", "prado": "hierba, flores, colinas al fondo",
    "naturaleza": "hierba, arboles, arbustos, piedras, colinas al fondo", "huerto": "hierba, frutales alrededor, linea de arboles al fondo", "lago": "hierba, muchos arboles alrededor, colinas al fondo", "laguna": "hierba, juncos, arboles alrededor, colinas al fondo", "patio": "losas, una tapia al fondo, un arbol",
    "calle": "asfalto, casas a lo largo, linea de arboles al fondo", "avenida": "asfalto, edificios a lo largo, arboles a los lados, ciudad al fondo", "callejon": "adoquines, casas a lo largo, linea de arboles al fondo",
    "tropical": "palmeras", "caribena": "arena blanca, palmeras", "caribeno": "arena blanca, palmeras", "paradisiaca": "arena blanca, palmeras", "desertico": "arena, dunas", "nevada": "nieve", "arbolado": "arboles", "boscoso": "arboles alrededor", "selvatico": "arboles alrededor, palmeras, arbustos", "rural": "hierba, una casa",
}
COMO_ES = ("nevado", "nevada", "tropical", "caribena", "caribeno", "paradisiaca", "desertico", "arbolado", "boscoso", "selvatico", "rural")      # los que son un adjetivo: van por delante del nombre, que «un bosque nevado» no es de hierba
CAMBIAN = {"nieve": {"arbol": "abeto", "palmera": "abeto", "ceiba": None, "acacia": "abeto", "frutal": "abeto", "helecho": None, "flores": None, "juncos": None, "cactus": None}, "desertico": {"arbol": "arbusto", "ceiba": None, "frutal": "arbusto", "helecho": None, "flores": None, "juncos": None}}      # lo que crece de lo que trae una palabra corta, donde el suelo es nieve o el sitio es seco: «un campo desértico» no tiene robles
# ---- cómo es cada una
TALLA = {"alto": 1.35, "gran": 1.35, "enorme": 1.9, "gigante": 2.2, "gigantesco": 2.4, "grande": 1.35, "mediano": 1.0, "pequeno": 0.62, "bajo": 0.70, "diminuto": 0.4, "joven": 0.6, "viejo": 1.15, "frondoso": 1.2}
CUANTAS = {"mucho": 2.2, "muchisimo": 3.0, "poco": 0.45, "alguno": 0.6, "vario": 0.8, "lleno": 2.4, "lleno de": 2.4, "abundante": 1.8, "denso": 2.4, "tupido": 2.4, "disperso": 0.5, "suelto": 0.5, "aislado": 0.3}
HECHA = {"madera": ("#8a6545", None), "piedra": ("#9c9384", None), "ladrillo": ("#9a5a45", None), "adobe": ("#b98a5e", None), "barro": ("#b98a5e", None), "paja": (None, "paja"), "teja": (None, "aguas"), "tejas": (None, "aguas"), "zinc": (None, "aguas"), "lamina": (None, "aguas"), "cristal": ("#8fa0ac", None), "vidrio": ("#8fa0ac", None), "hormigon": ("#a8a49a", None), "concreto": ("#a8a49a", None)}
DONDE = {"fondo": ("al fondo", "a lo lejos", "en el horizonte", "en la distancia", "de fondo", "detras", "lejos", "lejano", "lejanos", "lejana", "lejanas"), "lados": ("a los lados", "a ambos lados", "a cada lado", "a lado y lado"), "calle": ("a lo largo",), "alrededor": ("alrededor", "por todas partes", "rodeado de", "rodeada de", "rodeados de", "rodeadas de", "entre"), "izquierda": ("a la izquierda", "a su izquierda", "por la izquierda"), "derecha": ("a la derecha", "a su derecha", "por la derecha"), "cerca": ("cerca", "al lado", "junto a ellos", "junto a el", "junto a ella", "delante", "enfrente"), "centro": ("en medio", "en el medio", "en el centro", "en mitad"), "detras": ("justo detras", "a su espalda", "a sus espaldas", "detras de el", "detras de ella", "detras de ellos", "detras de ellas")}
RESPECTO = {"justo detras": ("delante de", "enfrente de", "en frente de", "frente a", "ante", "a la puerta de", "a las puertas de", "en la puerta de", "a la entrada de", "en la entrada de", "al pie de", "a los pies de", "bajo", "debajo de", "a la sombra de", "de espaldas a"), "al lado": ("junto a", "al lado de", "a un lado de", "al costado de", "cerca de", "detras de")}      # dónde está la gente respecto de algo construido o que crece, y dónde cae eso entonces en el cuadro: quien está «delante de su cabaña» la tiene a la espalda
NEVADA = ("nevado", "nevada", "nevados", "nevadas", "con nieve", *(f"{x}{y} de nieve" for x in ("cubiert", "llen") for y in ("o", "a", "os", "as")))
VACIAS = TR.VACIAS | set("hay se ve ven unos unas muy mas bastante tipo estilo forma color tono suelo piso terreno al del en con sobre bajo junto donde cuando mientras tiene llena parte algo orilla orillas borde banos blanca".split()) - {"blanca", "monton", "tierra"}
IGNORA = set("escena lugar sitio paisaje ambiente vista vistas panorama escenario fondo dia luz cielo sol nubes nube aire viento gente persona personas mucha horizonte bonito bonita hermoso hermosa precioso preciosa tranquilo tranquila calma sereno desierta desierto vacio vacia abandonado abandonada antiguo antigua moderno moderna concurrido concurrida animado animada tipico tipica pequeno grande natural verano invierno otono primavera calido calida frio fria seco seca humedo humeda limpio limpia sucio sucia olas ola oleaje agua aguas espuma marea brisa publico publica local costero costera bravo brava rizado rizada cristalina cristalino transparente profundo ancho estrecho caudaloso manso rapido mitad medio centro zona area rincon parte puesta borde camino entrada salida lleno vieja viejo cubierto rodeado situado mano altura".split())
ESTACION = {"otono": ("otono", "otonal", "otonales"), "invierno": ("invierno", "invernal", "invernales", "sin hojas"), "primavera": ("primavera", "primaveral", "en flor", "floridos", "floridas")}      # cómo está lo que crece
CAMPOS = {"tipo", "estacion", "camino", "descripcion", "suelo", "relieve", "plantas", "construcciones", "fondo", "cosas", "clima", "modulos", "hora_dia"}


def _tabla():
    """Todas las palabras que nombran una pieza: {(palabras): (clase, nombre)}."""
    r = {}
    for clase, t in (("fondo", FONDOS), ("obra", OBRAS), ("planta", PLANTAS), ("relieve", RELIEVES), ("suelo", SUELOS), ("camino", CAMINOS)):
        for n, d in t.items():
            for p in d["dicen"]: r[tuple(llano(p).split())] = (clase, n)
    for d in IN.A.AGUAS.values():
        for p in d["dicen"]: r.setdefault(tuple(llano(p).split()), ("agua", p))
    for p in (*IN.COSTA, *IN.MUELLE): r.setdefault(tuple(llano(p).split()), ("agua", p))
    return r


TABLA = _tabla()


def planta(que):
    """La planta que se llama justo así («pino_01», «palmera alta», «el arbusto»): su nombre en PLANTAS. None si no es una, o si es de las que van a manchas."""
    from libreria import ADORNO
    w = [x for x in llano(re.sub(r"[_\d]+", " ", str(que or ""))).split() if x not in ADORNO and _adjetivo(x, TALLA) is None]; q = TABLA.get(tuple(w)); return q[1] if q and q[0] == "planta" and PLANTAS[q[1]]["forma"] not in ("mata", "flor", "hojarasca") else None


_DONDE = {tuple(p.split()): k for k, v in DONDE.items() for p in v}


def donde(x):
    """«al fondo», «a su izquierda», «en medio» o «fondo»: en qué parte del cuadro, de las de DONDE. None si no lo dice."""
    t = " ".join(llano(str(x or "").replace("_", " ")).split()); return t if t in DONDE else _DONDE.get(tuple(t.split()))


def respecto(w, i):
    """Lo que dicen las palabras de delante de la `i`, que nombra algo construido o que crece, sobre dónde está la gente respecto de ello: (desde qué palabra lo dicen, dónde empieza su nombre con lo que lleva delante, dónde cae eso en el cuadro). None si no dicen nada."""
    j = i
    while j > 0 and (w[j - 1] in TR.EMPIEZA or j == i and w[j - 1] != "bajo" and _adjetivo(w[j - 1], TALLA) is not None): j -= 1
    return next(((j - len(q), j, d) for d, ps in RESPECTO.items() for q in (p.split() for p in ps) if len(q) <= j and all(y == x or x in ("de", "a") and y == x + "l" for x, y in zip(q, w[j - len(q):j]))), None)


def _adjetivo(w, tabla):
    """La palabra en esa tabla, sin mirar el género ni si van varias."""
    s = singular(w); return next((tabla[x] for x in (w, s, re.sub(r"a$", "o", s), re.sub(r"es?$", "", s)) if x in tabla), None)


def cosa_de(w, i) -> int:
    """Cuántas palabras ocupa ahí una cosa de nombre largo que empieza como una pieza: un castillo de arena no es un castillo, ni una tienda de campaña una tienda. 0 si no lo es."""
    import tipos as TP
    n = 3 if w[i + 1:i + 2] == ["de"] else 2; k = tuple(TP._llano(" ".join(w[i:i + n]))); return n if len(k) == 2 and k in TP._MIDEN else 0


def _es_donde_estan(w, i, n, hay) -> bool:
    """«En la ciudad», «una isla desierta»: el sitio, con lo suyo. «Con la ciudad al fondo», «un faro y una isla»: algo que se ve desde él."""
    sigue = w[i + n:i + n + 5]; sigue = sigue[:sigue.index("|")] if "|" in sigue else sigue; j = i - 1
    if any(tuple(sigue[a:a + k]) in _DONDE for a in range(min(3, len(sigue))) for k in (3, 2, 1)): return False
    while j >= 0 and w[j] in ("un", "una", "el", "la", "los", "las", "esta", "este", "gran"): j -= 1
    return not hay or j >= 0 and w[j] in ("en", "por", "desde", "sobre")


def piezas(texto, flojo=False) -> dict:
    """Lo que nombra una descripción: {"piezas": [{clase, que, …cómo es}], "cosas": […], "agua": ¿la nombra?, "no_se": […]}. `flojo`: viene de un atajo, y cede ante lo que diga el JSON."""
    w = llano(texto).split(); r, cosas, no_se = [], [], []; cur, antes, i, moja, sale = None, {}, 0, False, set()
    while i < len(w):
        if cosas and cosas[-1].get("_hasta") == i:             # «un tractor rojo al fondo»: su color y su sitio son suyos
            q = cosas[-1]; k = next((k for k in (4, 3, 2, 1) if tuple(w[i:i + k]) in _DONDE and w[i:i + k] not in (["cerca"], ["entre"])), 0)
            if k: q["donde"] = _DONDE[tuple(w[i:i + k])]; i += k; continue
            if V.busca(w[i], V.COLOR) or _adjetivo(w[i], TALLA): q["descripcion"] = f"{q.get('descripcion') or q['objeto_id'].replace('_', ' ')} {w[i]}"; i += 1; q["_hasta"] = i; continue
        if k := cosa_de(w, i): cosas.append({"objeto_id": V.limpio(" ".join(y for y in w[i:i + k] if y != "de")), **({"cantidad": int(antes["cuantas"])} if antes.get("cuantas", 1) > 1 else {})}); cosas[-1]["_hasta"] = i + k; antes, cur, i = {}, None, i + k; continue
        x = w[i]; n, q = next(((n, TABLA[tuple(w[i:i + n])]) for n in (4, 3, 2, 1) if tuple(w[i:i + n]) in TABLA), (0, None)); k, d = next(((k, _DONDE[tuple(w[i:i + k])]) for k in (4, 3, 2, 1) if tuple(w[i:i + k]) in _DONDE), (0, None))
        if cur and " ".join(w[i:i + 3]) in NEVADA or cur and x in NEVADA: cur["nevada"] = True; i += 3 if " ".join(w[i:i + 3]) in NEVADA else 1; continue
        if d and k >= n and not (x == "cerca" and i and w[i - 1] in ("una", "la", "con", "y", "|")):                                       # «al fondo» es de lo que se acaba de nombrar; «rodeado de», de lo que viene
            if w[i].startswith(("rode", "entre")) or not cur: antes["donde"] = d
            else: cur.setdefault("donde", d)
            i += k; continue
        if q and cur and cur["clase"] == "obra" and n == 1 and x in HECHA and w[i - 1] == "de": q = None      # «casas de barro» no dice qué se pisa
        if q and q[0] == "suelo" and cur and w[i - 1] == "de" and cur["clase"] in ("obra", "planta"): q = None
        if q and q[0] == "suelo" and cur and w[i - 1] == "de" and cur["clase"] == "camino": cur["de"] = q[1]; i += n; continue      # «un camino de grava»
        if q and q[0] == "suelo" and cur and w[i - 1] == "de" and cur["clase"] == "suelo": cur["que"] = q[1]; i += n; continue      # «una calle de adoquines», «una plaza de tierra»: de qué es
        if q:
            if x in ATAJOS and not flojo:
                if q[0] != "fondo": sale.add(x)
                elif _es_donde_estan(w, i, n, r or cosas): sale.add(x); antes, cur, i = {}, None, i + n; continue
            if q[0] == "planta" and i > 1 and w[i - 1] == "de" and w[i - 2] in ATAJOS: antes["de_esos"] = True      # «un bosque de pinos»
            if q[0] == "camino" and {"junto", "lado", "borde", "orilla", "cerca"} & set(w[max(0, i - 4):i]): antes["aparte"] = True      # «al borde del camino»
            if q[0] == "agua": moja = True; cur = {"clase": "agua", "que": q[1]}; r.append(cur)
            else: cur = {"clase": q[0], "que": q[1], **antes, **({"varias": True} if n == 1 and x.endswith("s") and q[0] in ("planta", "obra") else {})}; r.append(cur)
            antes = {}; i += n; continue
        c, ta, cu, he = V.busca(x, V.COLOR), _adjetivo(x, TALLA), _adjetivo(x, CUANTAS), HECHA.get(x)
        if x == "|": cur = cur if cur and w[i + 1:i + 2] and tuple(w[i + 1:i + 4]) in _DONDE else None
        elif x in NUMERO and x not in ("un", "una", "uno") or re.fullmatch(r"\d+", x): antes["cuantas"] = int(float(x)) if x[0].isdigit() else NUMERO[x]
        elif x in ("un", "una") and tuple(w[i + 1:i + 2]) in TABLA: antes["cuantas"] = 1
        elif cu is not None: (antes if not cur or w[i + 1:i + 2] and tuple(w[i + 1:i + 2]) in TABLA else cur)["mas"] = cu
        elif ta is not None and (cur or tuple(w[i + 1:i + 2]) in TABLA): (cur if cur else antes)["talla"] = ta
        elif he and cur and cur["clase"] == "obra": cur.update({k: v for k, v in zip(("muro", "tejado"), he) if v})
        elif c and cur: cur["color"] = V.COLOR[c] if cur["clase"] != "obra" else cur.get("color"); cur["clase"] == "obra" and cur.update(muro=V.COLOR[c])
        elif ta is not None and w[i + 1:i + 2] and w[i + 1] not in VACIAS and w[i + 1] not in ("|", "y"): pass      # de lo que viene
        elif x in ATAJOS or singular(x) in ATAJOS or re.sub("a$", "o", singular(x)) in ATAJOS: sale.add(next(y for y in (x, singular(x), re.sub("a$", "o", singular(x))) if y in ATAJOS))
        elif x in VACIAS or x in IGNORA or singular(x) in IGNORA or x == "y" or len(x) < 3: pass
        else:                                                  # un nombre que no está en ninguna tabla: si se presenta como una cosa, lo es
            a = i - 1; es = lambda y: y not in VACIAS and (y in IGNORA or singular(y) in IGNORA or _adjetivo(y, TALLA) is not None)
            while a >= 0 and es(w[a]): a -= 1                  # «una hermosa estatua»
            cosa = a < 0 or w[a] in {"|", "y", "con", "hay", *NUMERO, "unos", "unas", "varios", "varias", "algunos", "algunas", "el", "la", "los", "las", "sus", "su"}; j = i + 1; talla = next((_adjetivo(y, TALLA) for y in w[a + 1:i] if _adjetivo(y, TALLA)), None)
            while j + 1 < len(w) and w[j] == "de" and (w[j + 1] in HECHA or w[j + 1] not in VACIAS and tuple(w[j + 1:j + 2]) not in TABLA and not V.busca(w[j + 1], V.COLOR)): j += 2      # «tabla de surf», «moto de agua», «puente de piedra»
            if cosa and _tiempo(x) is None: cosas.append({"objeto_id": V.limpio(" ".join([singular(x), *(y for y in w[i + 1:j] if y != "de")])), **({"cantidad": int(antes["cuantas"])} if antes.get("cuantas", 1) > 1 else {"cantidad": 3} if x.endswith("s") and singular(x) != x else {})}); cosas[-1].update({"donde": antes["donde"]} if antes.get("donde") else {}, **({"escala": min(1.8, talla)} if talla else {}), _hasta=j); antes = {}; cur = None
            elif _tiempo(x) is None and not (cur and w[i - 1] == "de"): no_se.append(x)      # «un puesto de frutas»: lo de «de frutas» no cambia el puesto
            i = j; continue
        i += 1
    if flojo: [q.update(flojo=True) for q in r]
    [c.pop("_hasta", None) for c in cosas]
    return {"piezas": r, "cosas": cosas, "agua": moja, "no_se": no_se, "atajos": sorted(sale, key=lambda x: (x not in COMO_ES, x))}


A_MEDIAS = set("bajo mientras pleno pone cae sale puesta salida gris cielo luna esta empieza comienza estrellas ilumina llena nieve".split())      # de «bajo la lluvia» o «se pone el sol», lo que solo no dice nada


def _tiempo(x):
    """Si la palabra es del tiempo que hace o de la hora: («condicion» | «hora_dia», cuál)."""
    from trabajos import TIEMPO
    q = singular(x); r = next(((k, n) for k, t in TIEMPO.items() for n, d in t.items() if x == n or len(x) > 3 and x not in A_MEDIAS and any(x in p.split() for p in d)), None); return r or {"soleado": ("condicion", "soleado"), "soleada": ("condicion", "soleado"), "despejado": ("condicion", "despejado"), "nublada": ("condicion", "nublado"), "lluvioso": ("condicion", "lluvia"), "lluviosa": ("condicion", "lluvia"), "tormentoso": ("condicion", "tormenta")}.get(q)


def _del_campo(que, v, avisos):
    """Un campo del JSON («plantas»: ["palmeras", {"que": "arbusto", "cuantas": 8}]), con la misma forma que lo que sale de una frase."""
    clase = {"plantas": "planta", "construcciones": "obra", "fondo": "fondo", "suelo": "suelo", "relieve": "relieve", "camino": "camino"}[que]; v = "camino" if que == "camino" and v is True else {"que": "camino", **v} if que == "camino" and isinstance(v, dict) else v; tabla = {"camino": CAMINOS, "planta": PLANTAS, "obra": OBRAS, "fondo": FONDOS, "suelo": SUELOS, "relieve": RELIEVES}[clase]; r = []
    for x in v if isinstance(v, list) else [v]:
        d = dict(x) if isinstance(x, dict) else {}; t = str(d.pop("que", d.pop("tipo", "")) if isinstance(x, dict) else x); q = [p for p in piezas(t)["piezas"] if p["clase"] == clase or clase == "fondo" and p["clase"] in ("obra", "planta")]
        if not q: n = next((k for k, y in tabla.items() if llano(t).strip() == llano(k).strip()), None); q = [{"clase": clase, "que": n}] if n else []
        if not q and clase in ("obra", "planta") and {"ancho", "alto", "piso", "forma"} & d.keys(): q = [{"clase": clase, "que": "casa" if clase == "obra" else "arbol", "nombre": t}]      # una que no está, pero viene con sus medidas
        if not q: avisos.append(f"escenario, {que} «{t}»: no la conozco; hay: {', '.join(tabla)}"); continue
        for p in q: r.append({**p, **{k: (V.hexa(y, None, avisos, que) if k in ("color", "muro", "cubierta") else y) for k, y in d.items()}, **({"donde": "fondo"} if clase == "fondo" and p["clase"] != "fondo" else {})})
    return r


def lee(J, avisos) -> dict | None:
    """El sitio de una escena. Deja en el JSON lo que ya tiene su campo (`mar`, `agua`, `superficie`, `clima`, `objetos`) y devuelve las piezas que monta `paisaje.py`; None si es uno de los de siempre (modulos.py) sin nada que añadirle."""
    E = J.get("escenario"); E = J["escenario"] = {"tipo": E} if isinstance(E, str) else E if isinstance(E, dict) else {}; cl = E.get("clima"); E["clima"] = {"condicion": cl} if isinstance(cl, str) else cl if isinstance(cl, dict) else {}
    if isinstance(E.get("hora_dia"), str): E["clima"].setdefault("hora_dia", E.pop("hora_dia"))
    from tipos import SINONIMOS, TIPOS
    from tiempo import lee as TI_lee
    tipo = str(E.get("tipo") or ""); t = V.limpio(tipo); suyo = SINONIMOS.get(t, t) in TIPOS; su = J.get("superficie"); nieva = TI_lee(E["clima"], [])[0] == "nevada" and SINONIMOS.get(t, t) != "interior" and not (su if isinstance(su, str) else (su or {}).get("tipo")); dice = E.get("descripcion"); dice = dice if isinstance(dice, str) else ""; campos = {k: E[k] for k in ("suelo", "camino", "relieve", "plantas", "construcciones", "fondo", "cosas") if E.get(k)}; [avisos.append(f"escenario: «{k}» no sé qué es; se queda fuera") for k in E.keys() - CAMPOS]
    if not dice and not campos and not tipo: dice = next((w for a in (J.get("agua") if isinstance(J.get("agua"), list) else [J.get("agua")]) if a for w in [str(a.get("tipo") if isinstance(a, dict) else a)] if w in ATAJOS), "")      # «agua»: «lago», y nada más: lo de siempre a su alrededor
    if suyo and t in ATAJOS and (dice or campos): suyo = False      # de un huerto del que se cuenta algo, lo que se cuenta
    if not dice and not campos and (suyo or not tipo): nieva and J.update(superficie={**(su if isinstance(su, dict) else {}), "tipo": "nieve"}); return None      # si está nevando, lo que se pisa es la nieve
    # el agua que diga, si no viene ya: con las mismas palabras que en una indicación
    texto = (" " if llano(dice).split()[:1] in (["de"], ["del"]) else " , ").join(x for x in (tipo.replace("_", " ") if not suyo else "", dice) if x); t_ = f" {llano(texto)} ".replace("|", " "); es = " ".join(llano(str(E.get("estacion") or "")).split()); es = next((k for k, v in ESTACION.items() if es and es in (k, *v) or any(f" {x} " in t_ for x in v)), None); texto = re.sub(r"(?i)\b(?:sin hojas|en flor)\b", " ", texto); D = piezas(texto); P, cosas = list(D["piezas"]), list(D["cosas"]); lee_ = [texto]
    if nieva or any(p["clase"] == "suelo" and (p["que"] == "nieve" or p.get("nevada")) or p.get("nevada") and p["clase"] in ("obra", "planta") and p.get("donde") != "fondo" for p in P): P = [{"clase": "suelo", "que": "nieve"}, *(p for p in P if p["clase"] != "suelo")]      # «un campo nevado», «una calle cubierta de nieve»: lo que se pisa es la nieve
    elif any(a in COMO_ES and any(p["clase"] == "suelo" for p in piezas(ATAJOS[a], True)["piezas"]) for a in D["atajos"]): P = [p for p in P if not (p["clase"] == "suelo" and p["que"] == "hierba")]      # y «un campo desértico» no es de hierba
    for a in D["atajos"]: q = piezas(ATAJOS[a], True); P += q["piezas"]; lee_.append(ATAJOS[a])
    for k, v in campos.items():
        if k == "cosas": cosas += [c if isinstance(c, dict) else {"objeto_id": V.limpio(c)} for c in (v if isinstance(v, list) else [v])]
        else: nuevas = _del_campo(k, v, avisos); P = [p for p in P if p["clase"] != {"plantas": "planta", "construcciones": "obra"}.get(k, k)] + nuevas      # lo que el JSON dice en su campo manda sobre la frase
    for p in [p for p in P if p.pop("de_esos", None)]:         # y entonces no es de otra cosa
        if q := next((x for x in P if x.get("flojo") and x["clase"] == "planta" and PLANTAS[x["que"]]["forma"] in ("copa", "aguja", "palma")), None): P.remove(q); [p.setdefault(k, q[k]) for k in ("mas", "donde") if k in q]
    for k in CAMBIAN:
        if k in D["atajos"] or any(p["clase"] == "suelo" and p["que"] == k for p in P): P = [{**p, "que": CAMBIAN[k].get(p["que"], p["que"])} if p.get("flojo") and p["clase"] == "planta" else p for p in P]; P = [p for p in P if p["que"]]
    if not P and not campos and not suyo:
        avisos.append(f"escenario «{texto.strip()}»: no sé cómo es ese sitio. Descríbelo con lo que tiene —suelo, agua, plantas, construcciones, fondo, cosas— y sale; de momento, un descampado"); J.setdefault("_pendientes", []).append(["escenario", texto.strip()]); return None
    if es == "otono" and any(p["clase"] == "planta" and PLANTAS[p["que"]]["forma"] == "copa" for p in P): P.append({"clase": "planta", "que": "hojarasca", "flojo": True})      # y en el suelo, las que han caído
    if any(q.get("donde") == "calle" for q in P if q["clase"] == "obra"): P = [p for p in P if p["clase"] != "camino"]      # en una calle, por donde se anda es la calle
    if P and all(p["clase"] in ("suelo", "camino") for p in P) and next((p["que"] for p in P if p["clase"] == "suelo"), "hierba") in ("tierra", "barro", "hierba", "nieve") and not suyo and not (J.get("mar") or J.get("agua")): P.append({"clase": "fondo", "que": "arboles", "flojo": True})      # un suelo del campo y nada más: a lo lejos, una fila de árboles, que el horizonte no sea una raya
    _ordena(P); todo = " | ".join(lee_)
    for p in [p for p in P if p["clase"] == "agua"]:
        if J.get("mar") or J.get("agua"): break
        mar, agua, _ = IN._agua(llano(todo).replace(" | ", " | "), J, avisos, []); arena = any(x["clase"] == "suelo" and x["que"] == "arena" for x in P) or re.search(r" (?:playa|cala|orilla) ", llano(texto))
        if mar:
            if mar.get("situacion") == "rocas" and arena: mar["situacion"] = "orilla"      # «una playa con rocas» es de arena, con rocas
            c = next((x["color"] for x in P if x["clase"] == "agua" and x.get("color")), None); J["mar"] = {**mar, **({"color": c} if c else {})}
        if agua: J["agua"] = agua
        break
    s = next((p for p in P if p["clase"] == "suelo"), None); su = J.get("superficie"); su = J["superficie"] = {"tipo": su} if isinstance(su, str) else su if isinstance(su, dict) else {}
    if s: su.setdefault("tipo", s["que"])
    elif not su.get("tipo") and any(p.get("nevada") and p["clase"] != "fondo" and p.get("donde") != "fondo" for p in P): su["tipo"] = "nieve"      # una iglesia nevada no está en un prado verde
    elif not su.get("tipo") and J.get("mar"): su["tipo"] = "roca" if "rocas" in str(J["mar"]) else "arena"
    elif not su.get("tipo"): su["tipo"] = "hierba" if J.get("agua") or any(p["clase"] in ("planta", "relieve", "camino") for p in P) else "tierra"
    if J.get("mar") and "abierto" not in str(J["mar"].get("situacion") if isinstance(J["mar"], dict) else ""): P = [p for p in P if not (p["clase"] == "fondo" and p.get("flojo") and p["que"] == "montanas")]
    if not suyo: E["tipo"] = "vacio"
    elif s and s["que"] != TIPOS[SINONIMOS.get(t, t)][1] and s["que"] != "nieve" and SINONIMOS.get(t, t) in ("via", "urbano", "interior"): avisos.append(f"escenario «{tipo}»: el suelo es el suyo; «{s['que']}» se queda fuera")
    for w in re.split(r"[\s|]+", llano(texto)):                # «una tarde soleada»: del tiempo, si no viene dicho
        if q := _tiempo(w): E["clima"].setdefault(*q)
    if isinstance(J.get("mar"), dict) and J["mar"].get("barcas") and any(c["objeto_id"].split("_")[0] in IN.BARCAS - {"barca", "bote", "barquita"} for c in cosas): J["mar"].pop("barcas")      # un barco o una lancha es una cosa, con su modelo; la barca de remos ya la trae el mar
    if any(isinstance(a, dict) and a.get("puente") for a in (J["agua"] if isinstance(J.get("agua"), list) else [J.get("agua")])): cosas = [c for c in cosas if c["objeto_id"].split("_")[0] not in ("puente", "pasarela", "puentecito")]      # el del río, que ya lo trae
    cosas = [c for c in cosas if c["objeto_id"] not in ("barca", "bote", "barquita")] if isinstance(J.get("mar"), dict) and J["mar"].get("barcas") else cosas
    if cosas: J["objetos"] = [*(J.get("objetos") or []), *(c for c in cosas if V.limpio(c["objeto_id"]) not in {V.limpio(o.get("objeto_id") or "") for o in J.get("objetos") or [] if isinstance(o, dict)})]
    if D["no_se"]: avisos.append(f"escenario: de su descripción no entiendo «{'», «'.join(dict.fromkeys(D['no_se']))}»; sale sin eso")
    return {"suelo": s, "camino": next((p for p in P if p["clase"] == "camino"), None), "relieve": next((p for p in P if p["clase"] == "relieve"), None), "plantas": [p for p in P if p["clase"] == "planta"], "obras": [p for p in P if p["clase"] == "obra"], "fondos": [p for p in P if p["clase"] == "fondo"], "dice": texto.strip() or None, "estacion": es or ("invierno" if su.get("tipo") == "nieve" else None), "corta": bool(re.search(r" (?:cesped|grama|parque|jardin) ", f" {llano(todo)} ".replace("|", " ")))}


def calle(D) -> dict | None:
    """Si ese sitio es una calle, con lo construido a lo largo de ella, sus medidas: `medio`, del centro al bordillo; `acera`, lo que mide cada una, y `alta`, lo que levanta (una calle de tierra no la tiene); y `sube`, lo más alto que hay a los lados. None si no lo es."""
    van = [q for q in (D or {}).get("obras") or [] if q.get("donde") == "calle"]
    if not van: return None
    ancha = max(float(q.get("ancho") or OBRAS[q["que"]]["ancho"]) for q in van) > 10; sube = max(float(d["pisos"]) * float(d["piso"]) + 0.3 * float(d["ancho"]) * (d["tejado"] in ("aguas", "paja")) for q in van for d in [{**OBRAS[q["que"]], **{k: x for k, x in q.items() if k in ("pisos", "piso", "ancho") and x}}]); return dict(medio=5.2 if ancha else 3.1, acera=2.9 if ancha else 1.7, sube=sube, alta=0.14 if ((D.get("suelo") or {}).get("que") in PAVIMENTO) else 0.0)


PAVIMENTO = {"asfalto", "adoquines", "losas", "hormigon"}      # con aceras, y las casas pegadas unas a otras
GENERICO = {"arbol": lambda d: d["forma"] == "copa", "frutal": lambda d: "hileras" in d}      # lo que se dice sin decir cuál, y qué cuenta como uno de esos


def _ordena(P):
    """Una vez cada cosa: lo que se ha dicho gana a lo que pone un atajo, y lo repetido se junta."""
    arbol = lambda p: p["clase"] == "planta" and PLANTAS[p["que"]]["forma"] in ("copa", "aguja", "palma")
    if en_calle := [p for p in P if p["clase"] == "obra" and p.get("donde") == "calle"]:      # «la calle de un mercado», «una calle con edificios a los lados»: lo que se nombra es lo que hay a lo largo; y una iglesia sola, al final
        otras = [p for p in P if p["clase"] == "obra" and p.get("donde") in (None, "lados", "alrededor")]; [p.__setitem__("donde", "calle" if p.get("varias") or p.get("cuantas", 1) > 2 else "fondo") for p in otras]
        if any(p["donde"] == "calle" for p in otras): P[:] = [p for p in P if not (p.get("flojo") and any(p is x for x in en_calle))]
        if not any(p["clase"] == "relieve" for p in P): P.append({"clase": "relieve", "que": "llano", "flojo": True})
        if any(arbol(p) and not p.get("flojo") for p in P): P[:] = [p for p in P if not (arbol(p) and p.get("flojo"))]      # «una avenida con palmeras»: sus árboles son esos
    lejos = lambda p: p["clase"] == "fondo" and p["que"] not in ("islas", "arboles")
    for q in (arbol, lejos):                                   # «un lago rodeado de pinos» es de pinos; con montañas al fondo, son montañas y no las colinas de siempre
        dichos = {p.get("donde") for p in P if q(p) and not p.get("flojo")}; P[:] = [p for p in P if not (p.get("flojo") and q(p) and p.get("donde") in dichos)]
    for p in [p for p in P if p.get("flojo") and p["que"] in GENERICO]:      # «un huerto con limoneros», «un bosque con robles»: sus árboles son esos. «Una selva con palmeras», además de los suyos
        if q := next((x for x in P if arbol(x) and not x.get("flojo") and x.get("donde") is None and (x.get("cuantas") or 9) > 2 and GENERICO[p["que"]](PLANTAS[x["que"]])), None): P.remove(p); [q.setdefault(k, p[k]) for k in ("mas", "donde") if k in p]
    ya = {}
    for p in list(P):
        k = p["que"] if p["clase"] in ("planta", "obra", "fondo") else p["clase"]
        if k in ya and (p.get("flojo") or p["clase"] in ("suelo", "relieve") or p.get("donde") == ya[k].get("donde")): P.remove(p)
        elif k in ya and ya[k].get("flojo"): P.remove(ya[k]); ya[k] = p
        else: ya[k] = p


if __name__ == "__main__":
    import json
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2: sys.exit(__doc__)
    av = []; J = {"escenario": {"descripcion": " ".join(sys.argv[1:])}}; D = lee(J, av); print(json.dumps({**{k: v for k, v in J.items() if k != "escenario"}, "clima": J["escenario"]["clima"], "sitio": D}, ensure_ascii=False, indent=1)); [print("aviso:", x) for x in av]
