"""De una frase a los campos de una escena: quién hace qué, con qué, sobre qué, dónde, y con qué agua.

    python indicacion.py "Una niña coge un cubo con asa, lo llena en el mar y se lo da a su padre"        lo que entiende, en JSON

Cada verbo de la frase es de alguien que sabe hacerlo, y aquí solo se reparte:
    la tierra     cavar, abrir, plantar, tapar, nivelar…       trabajos.py lo lee; faena, golpes, escarba y cazo lo hacen
    las manos     coger, llenar, dar, dejar, llevar, beber…    agarres.py y manejo.py
    los pies      cruzar, entrar, caminar, correr, esperar…    movimiento.py
    encima        surfear, ir de pie en una barca…             equilibrio.py
    los gestos    saludar, charlar, celebrar, pensar…          movimiento.GESTOS
    el agua       romper, golpear, mojar, subir, inundar…      parajes.py, con agua.py y mar.py
    el sitio      un pueblo con palmeras, un desierto…         lugares.py lo lee; paisaje.py lo monta
    las cosas     una lancha que pasa, una fuente…             a los `objetos` de la escena: su modelo o, si no lo hay, su bulto (tipos.py)

La frase se parte por sus verbos (`parte`). De cada trozo salen su sujeto —si no lo dice, el de antes—, su objeto —«lo», «se la»: lo último que se nombró— y a dónde. Lo que vale para toda la frase (el tiempo que hace, la hora, el agua que hay)
se busca en ella entera. Lo que se diga del agua sale de los mismos registros que usan los campos `agua` y `mar`, así que añadir una clase de agua, una cosa o una herramienta allí es enseñar aquí su nombre.

Lo que el JSON ya trae manda sobre la frase, y lo que no se entiende se avisa y queda apuntado. Sin Blender."""
import re
from types import SimpleNamespace

import numpy as np

import agarres as AG
import agua as A
import equilibrio as EQ
import gentio as GT
import mar as M
import asientos as AS
import conversa as CV
import movimiento as MV
import tipos as TP
import trabajos as TR
from trabajos import EMPIEZA, GENTE, HASTA, LUGARES, NUMERO, RITMO, TIEMPO, UNIDAD, conjuga, llano, quienes, singular

# ---- lo que sabe hacer cada uno: el nombre de la casa, sus infinitivos y las formas que no salen de ellos
MANOS = {
    "coge": (("coger", "agarrar", "recoger", "levantar", "alzar", "atrapar", "sacar", "descargar"), "toman?|tomando|tomar|tomo"), "llena": (("llenar",), "sacan? agua|cogen? agua|sacando agua"), "vacia": (("vaciar", "derramar"), "vuelcan?|volcar|volcando|vierten?|verter|vertiendo|riegan?|regar|regando"),
    "da": (("entregar",), "dan?|dar|dando|dio|dieron|daba|daban|dara|ofrecen?|ofrecer|ofreciendo|pasan?|pasar|pasando"), "deja": (("dejar", "posar", "colocar", "apoyar"), "sueltan?|soltar|soltando|ponen?|poner|poniendo"),
    "bebe": (("beber",), ""), "lee": ((), "leen?|leer|leyendo"), "ensena": (("ensenar",), "muestran?|mostrar|mostrando"), "lanza": (("lanzar", "arrojar", "botar"), "tiran?|tirando|tirar"),
    "lleva": (("llevar", "cargar", "transportar", "acarrear", "sujetar", "empujar", "arrastrar", "jalar", "halar"), "sostienen?|sostener|sosteniendo|traen?|traer|trayendo"),
}
PIES = {
    "cruza": (("cruzar", "vadear"), "atraviesan?|atravesar|atravesando"), "entra": ((), "entran?|entrar|entrando|meten?|metiendo|meter|adentran?|adentrando"), "sale": ((), "salen?|salir|saliendo"), "acerca": (("acercar",), ""),
    "vuelve": ((), "vuelven?|volver|volviendo|regresan?|regresar|regresando"), "va": ((), "va|van|yendo|ir|llegan?|llegar|llegando|suben?|subir|subiendo|bajan?|bajar|bajando"), "camina": (("caminar", "avanzar"), "andan?|andar|andando|recorren?|recorrer|recorriendo|marchan?|marchar|marchando"),
    "corre": ((), "corren?|correr|corriendo"), "trota": ((), "trotan?|trotar|trotando"), "esprinta": ((), "huyen?|huir|huyendo|esprintan?|escapan?|escapar|escapando"), "pasea": (("pasear",), ""), "salta": ((), "saltan?|saltar|saltando|brincan?|brincar|brincando"),
    "gira": ((), "se (?:giran?|vuelven?|voltean?)(?! (?:a|al) (?!mirar|ver|saludar))|girarse|girandose|volverse|volviendose|voltearse|volteandose"), "agacha": (("agachar",), ""), "sienta": ((), "sientan?|sentar|sentando|sentad[oa]s?"), "espera": (("esperar", "descansar", "aguardar"), "detienen?|detener|quedan?|esta|estan|permanecen?|parad[oa]s?"), "mira": (("mirar", "contemplar", "observar", "vigilar", "revisar", "examinar", "inspeccionar", "consultar"), ""),
}
_DAR, _ECHAR, _HACER, _TOMAR, _SALIR, _PONER = (rf"(?:se )?(?:{x})(?:se)?" for x in ("dan?|dar|dando|dio|dieron|daba|daban", "echan?|echar|echando|echo|echaron|pegan?|pegar|pegando", "hacen?|hacer|haciendo|hizo|hicieron", "toman?|tomar|tomando|tomo|tomaron", "salen?|salir|saliendo|salio|salieron|van?|echan? a", "ponen?|poner|poniendo|puso|pusieron"))
_UNOS = r"(?:(?:un|una|uno|unos|unas|otro|otra|dos|tres|cuatro|cinco|varios|varias|algunos|su|sus|la|el|los|las|un par de|muchos|muchas) )?(?:\w+ )?"
# lo que se dice con varias palabras y es un solo verbo. Lo que ahí se da, se echa o se hace no es una cosa que se pueda coger: (de qué clase es, qué verbo, cómo se dice, lo que ya dice de él). «nose», lo que aún no se sabe hacer
HECHAS = (
    *(("gesto", n, d["otras"], {}) for n, d in CV.CONVERSA.items() if d.get("otras")),      # lo que se hace con las manos al hablar (conversa.py): «se encoge de hombros», «cuenta con los dedos»
    ("pies", "gira", rf"{_DAR} (?:la|media) vuelta(?! (?:a|al|por) )", {}),
    ("pies", "camina", rf"{_DAR} (?:un|otro) (?:\w+ )?(?:paso|zancada)", {"metros": 0.8}), ("pies", "camina", rf"{_DAR} {_UNOS}(?:pasos|pasitos|zancadas)", {"metros": 2.6}), ("pies", "pasea", rf"{_DAR} {_UNOS}(?:paseos?|paseitos?|vueltas?|vueltecitas?|caminatas?|garbeo)(?! de campana)", {}),
    ("pies", "camina", rf"{_PONER} (?:en|de) (?:camino|marcha)", {}), ("pies", "esprinta", rf"{_SALIR} (?:pitando|disparad[oa]s?|huyendo|en estampida)", {}), ("pies", "corre", rf"{_ECHAR} {_UNOS}carreras?", {}),
    ("pies", "salta", rf"{_DAR} {_UNOS}(?:saltos?|saltitos?|brincos?|brinquitos?|botes?)(?! mortal)", {}), ("pies", "agacha", rf"{_PONER} (?:en|de) cuclillas", {}), ("pies", "sienta", rf"{_TOMAR} asiento", {}),
    ("manos", "lleva", r"(?:tiran?|tirar|tirando)(?= de (?:un|una|el|la|su|los|las|unos|unas) )", {}), ("pies", "espera", r"(?:se )?quedan? quiet[oa]s?|se muev(?:e|en)|se (?:levantan?|incorporan?)(?! (?:el|la|los|las|un|una|unos|unas|su|sus) )", {}),
    ("pies", "espera", rf"{_HACER} {_UNOS}(?:pausas?|paradas?|altos?|descansos?)|{_TOMAR} {_UNOS}(?:descansos?|respiros?)|{_DAR} un respiro", {}), ("pies", "espera", r"(?:balancean?|balanceando|columpian?|columpiando|mueven?|moviendo) (?:los|las|sus) (?:pies|piernas)", {}), ("pies", "mira", rf"(?:{_ECHAR}|{_DAR}) {_UNOS}(?:vistazos?|miradas?|ojeadas?)", {}),
    ("gesto", "saluda", rf"{_DAR} (?:(?:los|las|la|muchas) )?(?:buenos |buenas )?(?:dias|tardes|noches|gracias|bienvenida)|{_HACER} (?:un gesto|senas|una sena|adios) con la mano|dicen? (?:hola|adios)|(?:se )?despiden?(?:se)?", {}),
    ("gesto", "explica", rf"(?:cuentan?|contar|contando) {_UNOS}(?:cuentos?|historias?|chistes?|anecdotas?|secretos?|leyendas?)", {}), ("gesto", "explica", rf"{_DAR} {_UNOS}(?:charlas?|discursos?|clases?|explicacion(?:es)?|conferencias?|noticias?|instrucciones|indicaciones|ordenes|sermon)", {}), ("gesto", "celebra", rf"{_DAR} (?:palmas|palmadas|vitores)", {}),
    ("manos", "cambia", r"(?:cambian?|cambiar|cambiando|pasan?|pasar|pasando|pasandose)(?:se)?(?:la|lo|las|los)?(?= (?:\w+ ){0,4}?(?:de mano|a la otra mano|de una (?:mano )?a (?:la )?otra(?: mano)?) )", {}),
    ("nose", None, rf"{_DAR} de (?:comer|beber|cenar|desayunar|almorzar|merendar|mamar)", {}), ("nose", None, rf"{_DAR} {_UNOS}(?:abrazos?|besos?|besitos?|manos?|gritos?|golpes?|patadas?|punetazos?|empujon(?:es)?|volteretas?|masajes?)|{_TOMAR} (?:el|un) (?:sol|bano|fotos?)|(?:sacan?|sacar|sacando) (?:(?:una|unas|la|las|el|los|muchas) )?(?:fotos?|fotografias?|selfis?|selfies?|lengua|pecho|cuentas?|brillo|entradas?)|{_TOMAR} {_UNOS}(?:fotos?|fotografias?|selfis?|selfies?|notas?|medidas?)|{_HACER} {_UNOS}(?:fotos?|fotografias?|selfis?|selfies?|yoga|ejercicios?|deporte|gimnasia|flexiones|abdominales|castillos? de arena|punto|cola|fila|picnic|picnics|meriendas?)|{_ECHAR} {_UNOS}(?:siestas?|cabezadas?|partidas?)", {}), ("nose", None, r"(?:suben?|subir|subiendo|bajan?|bajar|bajando)(?= (?:por |a |al |de )*(?:un |una |el |la |las |los |unas )*(?:escaleras?|arbol|tejado|poste|andamio|muro|cuerda) )", {}),
)
GESTOS = {**{n: (d["dicen"], "") for n, d in CV.CONVERSA.items() if d.get("dicen")}, "saluda": (("saludar",), ""), "explica": (("explicar", "charlar", "conversar", "platicar"), "hablan?|hablar|hablando|discuten?|discutir|discutiendo|cuentan?|contando"), "celebra": (("celebrar", "festejar"), "aplauden?|aplaudir|aplaudiendo"), "piensa": ((), "piensan?|pensar|pensando|reflexionan?|reflexionando|dudan?|dudando"), "se_protege": ((), "se protegen?|protegiendose"), "se_frota": ((), "se frotan?|frotandose")}      # con las manos libres: los de movimiento.GESTOS
CARAS = {"sonrisa": ((), "sonrien?|sonreir|sonriendo"), "risa": ((), "rien?|reir|riendo|carcajean?"), "llorando": (("llorar", "sollozar"), ""), "grito": (("gritar", "chillar"), ""), "sorpresa": ((), "se (?:sorprenden?|asombran?)"), "miedo": ((), "se asustan?"), "enfado": ((), "se (?:enfadan?|enojan?|enfurecen?)"), "guino": ((), "guinan?")}      # la cara que ponen: las de actuacion.EXPRESIONES
# lo que la gente hace y aquí no se sabe aún: sale, se dice y se apunta y, si lo que nombra cabe en una mano, lo tiene en ella («lee un libro»). Solo como se cuenta: «como», «cosa» o «barro» son otras palabras
AUN_NO = "(?:" + "|".join([f"{i[:-2]}(?:{dict(ar='ar|a|an|ando|aba|aban|aron', er='er|e|en|iendo|ia|ian|ieron', ir='ir|e|en|iendo|ia|ian|ieron')[i[-2:]]})" for i in "pintar bailar cocinar lavar limpiar cortar tocar cantar comprar pescar remar nadar trabajar arreglar reparar fotografiar grabar besar abrazar pelear disparar cabalgar escalar trepar dibujar manejar estudiar rezar ensayar practicar entrenar patinar esquiar bucear brindar cenar desayunar almorzar merendar ordenar montar martillar clavar atar planchar peinar afeitar maquillar tumbar acostar comer coser vender barrer tejer encender tender aprender abrir escribir conducir".split()]
                          + ["almuerzan?|meriendan?|juegan?|jugar|jugando|duermen?|dormir|durmiendo|construyen?|construir|construyendo|friegan?|fregar|fregando|sirven?|servir|sirviendo|encienden?|cierran?|cerrar|cerrando|tienden?|cuelgan?|colgar|colgando|cazan?|cazar|cazando|sierran?|serrar|serrando"]) + ")(?:se|lo|la|los|las|le|les)*"
NOMBRES = set("cocina lava limpia limpian corta cortan pesca cena plancha compra practica sierra monta pinta abre clava toca".split())      # que además son otra cosa: una cocina, una falda corta
MOJA = "|".join(["romp(?:e|en|er|iendo)", "golpe(?:a|an|ar|ando)", "choc(?:a|an|ar|ando)", "bat(?:e|en|ir|iendo)", "estrell(?:a|an|ar|ando)", "moj(?:a|an|ar|ando)", "salpic(?:a|an|ar|ando)", "sub(?:e|en|ir|iendo)", "baj(?:a|an|ar|ando)", "inund(?:a|an|ar|ando)", "cae", "caen", "caer", "cayendo", "corren?", "correr", "corriendo",
                 "fluyen?", "fluir", "fluyendo", "brot(?:a|an|ar|ando)", "manan?", "salen?", "salir", "saliendo", "revient(?:a|an)", "reventar", "azot(?:a|an|ar|ando)", "barren?", "llegan?", "llegar", "lamen?", "retiran?", "cubren?", "cubrir", "desbord(?:a|an|ar|ando)", "arrastr(?:a|an|ando)", "lleva", "cabece(?:a|an|ando)", "flot(?:a|an|ando)", "naveg(?:a|an|ando)", "mecen?", "meciendo", "balance(?:a|an|ando)", "se mueven?", "rode(?:a|an|ando)", "est(?:a|an)", "hay", "baten"])
AGUADO = {"ola", "olas", "oleaje", "mar", "oceano", "marea", "agua", "aguas", "corriente", "espuma", "temporal", "tempestad", "marejada", "rompiente"} | {p for d in A.AGUAS.values() for p in d["dicen"] if " " not in p}      # de quién es el verbo, si es de una de estas
DEL_CIELO = set("sol luna estrella nube niebla bruma humo polvo viento brisa aire lluvia nieve nevada aguacero llovizna granizo rayo relampago trueno tormenta ventisca hoja petalo sombra luz noche dia tarde fuego llama calor frio".split())      # ni es alguien, ni una cosa que se mueva por la escena: lo que se le vea lo trae el tiempo
MANADA = {"caravana": "cinco", "manada": "seis", "rebano": "ocho", "jauria": "cinco", "bandada": "ocho", "recua": "cinco", "piara": "seis", "hilera": "cinco", "fila": "cinco"}      # cuántos son
PUENTE = r" (?:puentes?|puentecitos?|pasarelas?)(?= (?!al fondo |a lo lejos |detras ))"; SU_AGUA = {"tipo": "rio", "puente": True}      # lo que hay debajo de un puente, si no se dice
ESTADOS_ = ("espera", "mira", "sienta")                      # quien solo está en un sitio, ya está en él al empezar
DE_COSAS = {"pasa": ((), "pasan?|pasando|circulan?|circulando|ruedan?|rodando|vuelan?|volando|galopan?|galopando|navegan?|navegando|cruzan?|cruzando|avanzan?|avanzando|corren?|corriendo|van?|vienen?|llegan?|llegando|acercan?|acercando|alejan?|alejando|nadan?|nadando"),      # lo que hace una cosa, no alguien
            "esta": ((), "flotan?|flotando|cabecean?|cabeceando|mecen?|meciendo|descansan?|esperan?|esta|estan|aparcad[oa]s?|parad[oa]s?|anclad[oa]s?|fondead[oa]s?|atracad[oa]s?")}
A_REMO = {"canoa", "kayak", "piragua", "balsa", "barca", "bote", "barquita"}      # van a lo que se rema
REMOS = {"barca", "bote", "barquita"}      # las que ya trae el agua (parajes.barcas); una lancha o un barco es una cosa más, con su modelo o su bulto
BARCAS = {"barca", "barcas", "bote", "botes", "barco", "barcos", "lancha", "lanchas", "velero", "veleros", "barquita"}
COMO = {"al hombro": "hombro", "a hombros": "hombro", "a cuestas": "hombro", "en brazos": "abrazo", "en la mano": None, "de la mano": None, "a la espalda": "hombro", "en la espalda": "hombro", "sobre la espalda": "hombro", "sobre el hombro": "hombro", "en el hombro": "hombro", "sobre los hombros": "hombro", "bajo el brazo": "costado", "debajo del brazo": "costado", "bajo los brazos": "costado"}      # cómo la lleva

# ---- cómo es el agua, dicho con adjetivos: por cuánto se multiplica (o en cuánto se pone) cada medida
ASI = {"ancho": {"ancho": 1.6}, "estrecho": {"ancho": 0.6}, "hondo": {"profundidad": 1.6}, "profundo": {"profundidad": 1.6}, "caudaloso": {"velocidad": 1.5, "profundidad": 1.4}, "crecido": {"velocidad": 1.5, "profundidad": 1.4}, "rapido": {"velocidad": 1.7, "espuma": 1.5, "turbulencia": 1.4}, "bravo": {"velocidad": 1.8, "espuma": 1.8, "turbulencia": 1.6},
       "revuelto": {"turbulencia": 1.6, "espuma": 1.5, "turbiedad": 2.0}, "manso": {"velocidad": 0.5, "espuma": 0.4, "turbulencia": 0.5}, "tranquilo": {"velocidad": 0.5, "espuma": 0.4, "turbulencia": 0.5}, "lento": {"velocidad": 0.5, "espuma": 0.4, "turbulencia": 0.5}, "pequeno": {"ancho": 0.7, "profundidad": 0.8}, "grande": {"ancho": 1.5, "profundidad": 1.3},
       "alto": {"salto": 1.6}, "enorme": {"ancho": 1.7, "salto": 1.8, "profundidad": 1.4}}
TURBIA = {"turbio": 0.75, "embarrado": 0.9, "marron": 0.85, "sucio": 0.7, "fangoso": 0.9, "cristalino": 0.03, "transparente": 0.03, "claro": 0.05, "limpio": 0.06, "verde": 0.35}
MIDE_AGUA = {"ancho": "ancho", "anchura": "ancho", "hondo": "profundidad", "profundidad": "profundidad", "profundo": "profundidad", "alto": "salto", "altura": "salto", "caida": "salto"}
SITIO_MAR = {"rocas": ("roca", "rocas", "acantilado", "acantilados", "espigon", "escollera", "rompeolas", "farallon", "arrecife", "pena", "penas", "faro"), "abierto": ("mar abierto", "alta mar", "mar adentro", "altamar", "en medio del mar", "en mitad del mar", "oceano")}
MUELLE = ("muelle", "muelles", "embarcadero", "pantalan", "malecon", "puerto"); EMBARCADERO = MUELLE[:-1]      # los que también puede haber en un lago
LO_DEL_AGUA = {*AGUADO, *BARCAS, "contra", "costa", "tablas", "piedras", "piedra", "arena", "roca", "rocas", "muelle", "paredes", "casas", "pilares", "pilar", "suelo", "fuerza", "violencia", "retira", "brillante", "mojada", "cresta", "crestas", "espuma"}      # con qué se cuenta lo que hace
COSTA = ("mar", "playa", "ola", "olas", "oleaje", "marea", "orilla del mar", "costa", "oceano", "rompiente", "marejada", "marejadilla", "cala", *SITIO_MAR["abierto"], "acantilado", "acantilados", "espigon", "rompeolas", "escollera", *MUELLE)
SE_INUNDA = {"calle": "calle", "calles": "calle", "carretera": "calle", "ciudad": "calle", "pueblo": "calle", "plaza": "calle", "avenida": "calle", "barrio": "calle", "obra": "obra", "fabrica": "fabrica", "nave": "fabrica", "campo": "campo", "huerto": "huerto", "bosque": "bosque", "tunel": "tunel"}
CALLES = ("calle", "calles", "avenida", "callejon", "calzada", "carretera")
DONDE = {**SE_INUNDA, **dict.fromkeys((*TP.INTERIORES, "casa", "habitacion", "oficina", "interior"), "interior"), "parque": "campo", "jardin": "campo", "prado": "campo", "monte": "bosque", "selva": "bosque", "patio": "campo", "acera": "calle"}      # el escenario, si lo dice

# ---- cómo es una cosa, dicho al nombrarla: por cuánto se multiplica lo que mide y lo que pesa, y cómo está
TAMANO = {"grande": 1.35, "gran": 1.35, "enorme": 1.6, "gigante": 1.8, "gigantesco": 1.8, "pequeno": 0.72, "chico": 0.72, "diminuto": 0.5, "mini": 0.5}; PESO = {"pesado": 2.2, "pesadisimo": 3.0, "ligero": 0.45, "liviano": 0.45}
ESTA = {"viejo": {"polvo": 0.35}, "antiguo": {"polvo": 0.3}, "sucio": {"barro": 0.5, "polvo": 0.4}, "embarrado": {"barro": 0.9}, "polvoriento": {"polvo": 0.9}, "mojado": {"mojado": 0.9}, "empapado": {"mojado": 1.0}}

_MONTAN = "bicicleta|bici|motocicleta|moto(?! de agua)|triciclo|caballo|yegua|burro|mula|camello"; MONTADO = rf"(?i)\s+(?:en (?:una? |su )?(?:{_MONTAN})|en (?:carro|coche|auto|camioneta|cami[oó]n|tractor|taxi)|a caballo|(?:montad|subid)[oa]s? (?:en|a|sobre) (?:una? |su |el |la )?(?:{_MONTAN}|carro|coche|auto|camioneta|cami[oó]n|tractor))\b"

# ---- a dónde se va, y dónde se deja una cosa: el nombre que entiende el sitio (parajes.sitio)
SITIOS = {"puente": ("puente", "puentecito", "pasarela"), "otra orilla": ("otra orilla", "otro lado", "otra ribera", "orilla de enfrente"), "por el muelle": ("por el muelle", "por el embarcadero", "a lo largo del muelle"), "por la orilla": ("por la orilla", "a lo largo de la orilla", "por la playa", "a lo largo de la playa", "bordeando el mar", "bordeando el rio", "por la ribera"), "punta del muelle": ("punta del muelle", "final del muelle", "extremo del muelle"), "muelle": MUELLE,
          "orilla": ("orilla", "ribera", "borde", "arena seca", "tierra firme", "playa", "arena"), "barca": tuple(BARCAS), "agua": ("agua", "mar", "ola", "olas", *(p for d in A.AGUAS.values() for p in d["dicen"]))}
CLITICOS = {"se", "lo", "la", "los", "las", "le", "les", "me", "te", "nos"}
SEPARA = {"|", "y", "e", "mientras", "cuando", "que", "luego", "despues", "entonces", "pero", "donde", "porque", "aunque", "para", "hasta", "ni", "o", "tras", "antes"}
VACIAS = TR.VACIAS | CLITICOS | SEPARA | set("alli aqui ahi tambien aun mucho mucha algo casi solo sola encima debajo dentro fuera cerca lejos junto lado lados poco poquito vez hacia lleno llena llenos llenas asa asas mano manos dos agua aguas lleva hay ya largo mitad medio enfrente escena plano video toma".split())


# ---- partir la frase
def _fichas(texto):
    """Las palabras, como se han escrito y llanas; lo que separa, «|»."""
    r = []
    for x in re.sub(r"([;:()¡!¿?«»\"“”]|[,.](?!\d))", r" \1 ", texto).split(): q = ["ello"] if x.lower() == "él" else llano(x).replace("|", " ").split(); r.append((x, q[0] if q else "|"))      # «él» no es «el»: es alguien
    return r


def _patron(tabla): return {k: conjuga(*d, otras=o) if d else f"(?:{o})(?:se|lo|la|los|las|le|les)*" for k, (d, o) in tabla.items()}


_VERBOS = {"manos": _patron(MANOS), "pies": _patron(PIES), "tierra": {k: conjuga(*d["dice"], otras=d.get("otras", "")) for k, d in TR.VERBOS.items()}, "cosa": _patron(DE_COSAS), "gesto": _patron(GESTOS), "cara": _patron(CARAS)}


def _es_como_esta(w, i):
    """Si ese «lleno» o «vacía» dice cómo está una cosa y no que alguien la llene: «un cubo azul lleno de agua»."""
    if w[i] not in ("lleno", "llenos", "llena", "llenas", "vacio", "vacios", "vacia", "vacias"): return False
    j = i - 1
    while j >= 0 and (_asi(w[j]) or w[j] in ("muy", "medio", "casi", "y")): j -= 1
    return w[i] not in ("llena", "vacia") or j >= 0 and w[j] not in SEPARA | CLITICOS and bool(AG.busca(w[j]) or _es_cosa(w[j])) and w[i + 1:i + 2] != [] and w[i + 1] not in EMPIEZA


def _verbos(t, w):
    """Dónde hay un verbo: [(desde, hasta, clase, verbo)…], en palabras. El que vale para dos (llenar, cargar, romper) lo decide después su objeto o su sujeto."""
    ini = [0]; [ini.append(ini[-1] + len(x) + 1) for x in w]; en = {p: i for i, p in enumerate(ini)}; r = []      # [desde, hasta dónde solo ayuda, hasta, clase, verbo]
    no = r"(?<! un )(?<! una )(?<! el )(?<! con )(?<! su )(?<! de )(?<! del )(?<! al )"; hechas = {}
    def apunta(m, clase, v, ayuda="", de=0):
        i, j = en[m.start() - de], en.get(m.end() - de + 1, len(w)); r.append((i, i + len((ayuda or "").split()), j, clase, v))
    for clase, v, p, mas in HECHAS:
        for m in re.finditer(rf"(?<= ){'' if v in CV.CONVERSA else no}(?:{TR.AUXILIAR} )?(?:{p})(?= )", " " + t + " "): i, j = en[m.start() - 1], en.get(m.end(), len(w)); any(a < j and i < b for a, _, b, *_ in r) or r.append((i, j, j, clase, v or " ".join(w[i:j]))); mas and hechas.setdefault(i, mas)
    for clase, T in _VERBOS.items():
        for v, p in T.items():
            for m in re.finditer(rf"(?<= ){no}(?:({TR.AUXILIAR}) )?{p}(?= )", " " + t + " "): v in ("llena", "vacia") and _es_como_esta(w, en[m.start() - 1]) or apunta(m, clase, v, m[1], 1)
    F, Mt = ("|".join(p for p, _ in TR._opciones(x)) for x in (TR.DICEN_FORMA, TR.DICEN_MATERIAL))
    for v, p, tras in (("cavar", conjuga(*TR.ABRIR, otras=TR.ABRIR_OTRAS), rf"(?:\w+ ){{0,3}}?(?:{F})"), ("palear", conjuga(*TR.QUITAR), rf"(?:(?:la|el|las|los|toda|todo) )*(?:{Mt})"), ("rastrillar", conjuga(*TR.JUNTAR, otras=TR.JUNTAR_OTRAS), rf"(?:(?:la|las|el|todas|toda|un|monton|de) )*(?:{TR.SUELTO})"), ("labrar", conjuga(*TR.REMOVER, otras=TR.REMOVER_OTRAS), rf"(?:(?:la|el|toda|todo|un|poco|de) )*(?:{Mt}|suelo|huert[oa]|parcela)"), ("picar", conjuga(*TR.ROMPER), rf"(?:(?:la|el|las|los|un trozo de|trozos de) )+(?:{TR.DURO})")):
        for m in re.finditer(rf"(?<= ){no}(?:({TR.AUXILIAR}) )?{p}(?= {tras} )", " " + t + " "): apunta(m, "tierra", v, m[1], 1)
    for m in re.finditer(rf"(?<= )(?:se )?(?:{MOJA})(?= )", " " + t + " "): i = en[m.start() - 1]; apunta(m, "agua", w[i + (w[i] == "se")], de=1)
    for m in re.finditer(rf"(?<!\S)(?:({TR.AUXILIAR}) )?", t):       # «está surfeando», «van en una lancha»
        for a, b, que in EQ.dichos(t[m.end():])[:1]:
            if a == 0: apunta(SimpleNamespace(start=lambda m=m: m.start(), end=lambda b=b + m.end(): b), "encima", que, m[1])
    for m in re.finditer(rf"(?<= ){no}(?:({TR.AUXILIAR}) )?(?:se )?{AUN_NO}(?= )", " " + t + " "):
        i, j = en[m.start() - 1], en.get(m.end(), len(w)); d = next((k + 1 for k in range(i - 1, -1, -1) if w[k] in SEPARA), 0)
        if any(a < j and i < b for a, _, b, *_ in r) or w[j - 1] in NOMBRES and (not i or w[i - 1] in EMPIEZA | TR.DELANTE or {"con", "de", "en"} & set(w[d:i])): continue
        apunta(m, "nose", " ".join(w[i:j]), m[1], 1)
    r = [q for q in r if not (w[q[2] - 1].endswith("s") and q[0] and w[q[0] - 1] in ("las", "los", "sus", "unas", "unos", "muchas"))]      # «riega las plantas»: no planta nada
    s = []; r = [q for q in r if not any(o is not q and o[0] <= q[0] and q[2] <= o[1] for o in r)]      # «va a cavar» es cavar, y en «da un paseo» nadie da nada
    for i, _, j, clase, v in sorted(r, key=lambda q: q[0]):
        if s and i < s[-1][1]: s[-1][1] = max(s[-1][1], j); s[-1][2].setdefault(clase, v)
        else: s.append([i, j, {clase: v}, hechas.get(i, {})])
    return s


def _nucleo(q):
    """La palabra que dice qué es, en un trozo que empieza por un sujeto: «una niña pequeña» → niña. None si no empieza como uno."""
    q = [x for x in q if x[1] != "|"]
    while q and q[0][1] in EMPIEZA | {"al", "del", "todo", "toda", "todos", "todas", "aquel", "aquella", "ese", "esa", "este", "esta", "otro", "otra"}: q = q[1:]
    return q[0] if q else None


def _es_gente(q): return bool(q) and (q[1] in GENTE or _persona(q[1]) or q[0][:1].isupper() and q[1] not in TR.DELANTE | EMPIEZA | AGUADO | BARCAS | TR.SIN_QUIEN and singular(q[1]) not in DEL_CIELO and not MV.estilo(q[1]) or q[1] in ("alguien", "ella", "ello", "ellos", "ellas"))


def _gente():
    """Los que sabe describir el reparto (reparto.py), que también son gente: soldados, doctoras, pescadores…"""
    if not _GENTE:
        import reparto as RP
        _GENTE.update(RP.HOMBRE | RP.MUJER | set(RP.OFICIO) | {"pescador", "pescadora", "marinero", "marinera", "bombero", "bombera", "turista", "excursionista", "pareja", "familia"} - {"el", "ella"})
    return _GENTE


_GENTE = set()


def _persona(x):
    """Si esa palabra, en singular o en plural, dice que es alguien: de las listas o, si no está, por cómo acaba («arqueólogos»)."""
    from reparto import oficio, sin_ito
    y = sin_ito(singular(x)); return y in GENTE or y in _gente() or oficio(y) is not None


def parte(texto):
    """La frase, verbo a verbo: [SimpleNamespace(clase, verbo, sujeto (como se ha escrito), w (las palabras que siguen, llanas), crudo (escritas), pro (los pronombres que lleva), gerundio, plural, todo)…], y las palabras de delante que no son de nadie."""
    F = _fichas(texto); w = [x[1] for x in F]; t = " ".join(w); V = []; suelto = []
    for i, j, c, mas in _verbos(t, w):
        if V and i < V[-1].j: continue
        if c.get("manos") == "lleva" and i and w[i - 1] == "que" and not AG.busca(" ".join(w[j:j + 4])): continue      # «una mujer que lleva un vestido rojo»: es cómo es, no lo que hace
        V.append(SimpleNamespace(i=i, j=j, c=c, mas=mas, forma=" ".join(w[i:j])))
    r = []; fin = 0
    for n, v in enumerate(V):
        a = v.i
        while a > fin and w[a - 1] in CLITICOS | {"no", "ya", "tambien", "casi"}: a -= 1
        pro = [x for x in w[a:v.i] if x in CLITICOS] + re.findall(r"(?:ar|er|ir|ndo)((?:se|lo|la|los|las|le|les)+)$", w[v.j - 1]); ini = max((k + 1 for k in range(fin, a) if w[k] in SEPARA and not (w[k] == "y" and k > fin and v.forma.split()[-1].endswith("n") and _une(F, fin, k, a))), default=fin); separa = ini > fin; trozo = F[ini:a]
        while trozo and trozo[0][1] in SEPARA: trozo = trozo[1:]; ini += 1
        if not n: antes = " ".join(x[0] for x in F[:a]); v.sujeto, v.antes = antes, F[:a]; v.ini = 0
        else:
            q = _nucleo(trozo); vale = separa and q and (trozo[0][1] in EMPIEZA or _es_gente(q)) and (_es_gente(q) or q[1] in AGUADO | BARCAS or trozo[0][1] in ("un", "una", "dos", "tres", "su", "sus") and q[1] not in ("vez", "rato", "poco"))
            v.sujeto, v.antes, v.ini = (" ".join(x[0] for x in trozo), trozo, ini) if vale else ("", [], a)
        v.de = None
        if n and not v.sujeto and re.search(r"(?:ad|id)[oa]s?$", w[v.j - 1]) and (k := next((k for k in range(a - 1, max(fin, a - 5) - 1, -1) if _es_gente(F[k])), None)) is not None and w[k].endswith("s") == w[v.j - 1].endswith("s"): k -= k > fin and (w[k - 1] in EMPIEZA or w[k - 1] in NUMERO); v.sujeto, v.antes, v.ini, v.de = " ".join(x[0] for x in F[k:a]), F[k:a], a, (k, a)
        if n and v.sujeto and re.search(r"ndo$", w[v.j - 1]) and not _es_gente(q): v.sujeto, v.antes, v.ini = "", [], a
        v.pro = pro; v.no = "no" in w[a:v.i]; v.gerundio = bool(re.search(r"ndo(?:se|lo|la|los|las|le|les)*$", w[v.j - 1])); v.plural = w[v.j - 1].endswith("n"); v.que = v.i > 0 and w[a - 1] == "que"; fin = v.j; r.append(v)
    for n, v in enumerate(r): b = r[n + 1].ini if n + 1 < len(r) else len(F); v.w, v.crudo, v.desde, v.hasta = w[v.j:b], [x[0] for x in F[v.j:b]], v.j, b
    return r, F


def _une(F, fin, k, a):
    """«una mujer y su hija corren»: si esa «y» une a dos que son gente, los dos son el sujeto."""
    ini = max((i + 1 for i in range(fin, k) if F[i][1] in SEPARA), default=fin); q, p = _nucleo(F[ini:k]), _nucleo(F[k + 1:a]); return bool(q and p and _es_gente(q) and _es_gente(p) and F[ini][1] in EMPIEZA | {_nucleo(F[ini:k])[1]})


# ---- el agua que hay en la frase
def _hay(t, *q): return next((x for x in sorted(q, key=len, reverse=True) if f" {x} " in t), None)


def _numero_de(x): return float(x) if re.fullmatch(r"\d+(?:\.\d+)?", x) else NUMERO.get(x)


def _medida(t, tras):
    """«de ocho metros de ancho», «de dos metros»: {medida: metros}, justo detrás de `tras`; en "", la que no dice de qué es."""
    n, u = "|".join(sorted(NUMERO, key=len, reverse=True)), "|".join(sorted(UNIDAD, key=len, reverse=True)); r = {}
    for m in re.finditer(rf"(?<= )(\d+(?:\.\d+)?|{n}) ({u})(?: y (medio|media))?(?: de (\w+))?(?= )", TR._cifras(tras)): r[MIDE_AGUA.get(m[4] or "", "")] = (_numero_de(m[1]) + 0.5 * bool(m[3])) * UNIDAD[m[2]]
    return r


def _de_como_es(t, nombre, D, base):
    """Los adjetivos y las medidas que siguen (o van delante) de ese nombre: «un río ancho y muy caudaloso», «un arroyo turbio de tres metros»."""
    i = t.index(f" {nombre} "); tras = t[i + len(nombre) + 1:]; tras = re.split(r" (?:\||con|cargando|llevando|hasta|por|bajo|al|a) ", tras + " ")[0] + " "; ante = t[:i].split()[-1:]; cu = 1.0; w = [*ante, *tras.split()]; usa = []
    for k, x in enumerate(w):
        q = singular(x); q = q[:-1] + "o" if q.endswith("a") else q
        if x in TR.CUANTO: cu = TR.CUANTO[x]; continue
        if q in ASI:
            for c, v in ASI[q].items():
                if c in base: D[c] = round(float(D.get(c, base[c])) * (1 + (v - 1) * abs(cu) if cu > 0 else 1 / v), 3); D[c] = min(1.0, D[c]) if c in ("espuma", "turbulencia", "turbiedad") else D[c]
            usa.append(x)
        elif q in TURBIA and "turbiedad" in base: D["turbiedad"] = TURBIA[q]; usa.append(x)
        cu = 1.0
    med = _medida(t, " " + tras); clase = base.get("clase"); med = {("salto" if clase == "corre" and "salto" in base else "ancho") if k == "" else k: v for k, v in med.items()}; D.update({k: round(v, 3) for k, v in med.items() if k in base}); return usa


def hasta_donde(t):
    """«con el agua por la rodilla», «hasta la cintura»: la parte del cuerpo, y el trozo que lo dice."""
    m = re.search(rf"(?<= )(?:(?:con|el|agua|que|le|les|se|llega|llegan|llegue|cubre|cubra|sube) )*(?:hasta|por|a la altura de|por encima de) (?:el |la |los |las |su |sus |encima de )*({'|'.join(HASTA)})s?(?= )", t); return (m[1], m[0]) if m else (None, None)


def _agua(t, J, avisos, clausulas):
    """Los campos `mar` y `agua` que dice la frase, y el escenario si es una inundación. `t`: la frase llana, sin las comas."""
    mar, agua, donde = None, None, None; ho, ho_dice = hasta_donde(t); corre = _hay(t, *(p for k, d in A.AGUAS.items() if d["clase"] in ("corre", "mar") or k == "estanque" for p in d["dicen"])); sale = re.search(r" (?:tuberia|caneria|tubo|manguera|grifo|hidrante|boca de riego) ", t); llena = _hay(t, "inundacion", "inundaciones", "riada", "se inunda", "se inundan", "inunda", "inundan", "inundada", "inundado", "inundando", "crecida", "se desborda") or (re.search(r" (?:el )?(?:nivel del )?agua sube | sube el (?:agua|nivel del agua) ", t) and not _hay(t, *COSTA))
    if sale and not corre: q = _hay(t, "chorro", "chorros", "boca de riego", "hidrante", "surtidor", "manguera"); agua = {"tipo": "chorro" if q else "tuberia"}
    elif _hay(t, "chorro", "chorros", "surtidor") and not corre and not _hay(t, *COSTA): agua = {"tipo": "chorro"}
    if llena and not (corre and "desborda" not in t and not re.search(r" inund", t)):
        d = {"tipo": "inundacion"}; ho and d.update(hasta=ho); agua = [agua, d] if agua else d; donde = next((v for k, v in SE_INUNDA.items() if f" {k} " in t), "calle"); corre = None
    if corre:                                                  # un río, un arroyo, un lago…
        k = next(k for k, d in A.AGUAS.items() if corre in d["dicen"]); agua = {"tipo": k}; _de_como_es(t, corre, agua, A.AGUAS[k]); ho and agua.update(hasta=ho); agua.pop("tipo"); agua = {"tipo": k, **agua}
        if A.AGUAS[k]["clase"] == "corre" and re.search(PUENTE, t): agua["puente"] = True
        if A.AGUAS[k]["clase"] == "mar":                       # en un lago también hay muelle, barca y, con viento, olas
            if _hay(t, *EMBARCADERO): agua["muelle"] = True
            if (ba := _hay(t, *(b for b in BARCAS if singular(b) in REMOS))): m = re.search(rf" (\w+) (?:\w+ )?{ba} ", t); agua["barcas"] = int(min(3, NUMERO.get(m[1], 1))) if m and NUMERO.get(m[1], 1) >= 1 else 1
            if es := next((e for q, e in (("en calma", "calma"), ("tranquilo", "calma"), ("tranquila", "calma"), ("picado", "marejada"), ("picada", "marejada"), ("revuelto", "marejada"), ("agitado", "marejada"), ("olas", "marejada"), ("oleaje", "marejada")) if f" {q} " in t), None): agua["estado"] = es
        if (f := _hay(t, *(x for k in _flotan() for x in (k, k + "s", k + "es")))) and re.search(rf" {f} (?:\w+ ){{0,2}}(?:flota|flotan|flotando|va|van|pasa|pasan|baja|bajan) | (?:flota|flotan|flotando|arrastra|lleva|baja|bajan|pasa|pasan) (?:un |una |unos |unas |el |la |dos |tres )*{f} ", t): agua["flota"] = singular(f)
    elif agua is None and (q := _hay(t, "charco", "charcos")): agua = {"tipo": "charco"}; _de_como_es(t, q, agua, A.AGUAS["charco"])
    if not corre and (_hay(t, *COSTA, *BARCAS) or re.search(r" orillas? ", t)):
        mar = {}; es = next((k for p, k in sorted(((p, k) for k, d in M.ESTADOS.items() for p in d["dicen"]), key=lambda q: -len(q[0])) if f" {p} " in t and p not in ("olas", "oleaje", "suave", "bravo", "picado", "movido", "tranquilo", "calmado", "plato", "brisa")), None)
        for q, k in (("bravo", "fuerte_marejada"), ("brava", "fuerte_marejada"), ("picado", "marejada"), ("movido", "marejada"), ("revuelto", "marejada"), ("tranquilo", "calma"), ("tranquila", "calma"), ("furioso", "temporal"), ("embravecido", "temporal"), ("embravecidas", "temporal"), ("agitado", "marejada")):
            if es is None and re.search(rf" (?:mar|olas?|oleaje|oceano|playa|costa) (?:esta |muy |bastante |en |\w+ y )*{q} ", t): es = k
        si = "rocas" if _hay(t, *SITIO_MAR["rocas"]) and not re.search(r" (?:coge|recoge|lanza|tira)\w* (?:un |una |la |las |unas )*rocas? ", t) else "abierto" if _hay(t, *SITIO_MAR["abierto"]) else "orilla"; ba = _hay(t, *BARCAS); mu = _hay(t, *MUELLE)
        if ba and si == "orilla" and not mu and not re.search(r" (?:playa|orilla|arena|costa|cala) ", t): si = "abierto"
        pega = any(c.clase == "agua" and re.match(r"(?:se )?(?:rompe|golpea|choca|bate|estrella|azota|barre|salpica)", c.verbo_dice) for c in clausulas)
        if es is None and re.search(r" (?:tormenta|temporal|tempestad|galerna) ", t): es = "temporal" if si == "rocas" or pega else "fuerte_marejada"
        if es is None: es = "fuerte_marejada" if pega and si == "rocas" else "marejada" if pega or _hay(t, "olas", "oleaje") else "calma" if _hay(t, "en calma") else "rizada" if si == "orilla" else "marejadilla"
        mar.update(estado=es, situacion=si)
        if mu: mar["muelle"] = True
        if (ba := _hay(t, *(b for b in BARCAS if singular(b) in REMOS))): m = re.search(rf" (\w+) (?:\w+ )?{ba} ", t); mar["barcas"] = int(min(3, NUMERO.get(m[1], 1))) if m and NUMERO.get(m[1], 1) >= 1 else 1
        if q := re.search(r" (?:marea (alta|baja|media)|(pleamar|bajamar)) ", t): mar["marea"] = M.MAREAS[q[1] or q[2]]
        elif re.search(r" (?:sube|subiendo) la marea | la marea sube ", t): mar["marea"] = 1.0
        if (q := _hay(t, "olas", "ola")) and (x := _medida(t, " " + t[t.index(f" {q} ") + len(q) + 1:].split(" | ")[0] + " ")): mar["altura"] = round(next(iter(x.values())), 2)
        if (q := _hay(t, "olas", "ola")) and "altura" not in mar and (x := re.search(rf" {q} (muy |bastante |poco )?(grandes?|enormes?|altas?|gigantes?|pequenas?) | (grandes|enormes|altas|gigantes|pequenas) {q} ", t)): z = singular(x[2] or x[3]); mar["altura"] = round(M.ESTADOS[es]["ola"] * (0.55 if z.startswith("peq") else 1.7 if z.startswith(("enorm", "gigant")) else 1.35), 2)
        if ho and agua is None: mar["hasta"] = ho
    return mar, agua, donde


def _flotan(): from parajes import FLOTAN; return FLOTAN


# ---- la gente y las cosas que nombra
class Reparto_:
    """Quién sale, según se le va nombrando: «una niña», luego «la niña»; «su padre», el suyo."""
    def __init__(s, nombres): s.p, s.nombres = [], nombres

    def _id(s, dice):
        q = re.sub(r"(?i)^(?:un|una|unos|unas|el|la|los|las|su|sus|mi|al|del)\s+", "", dice.strip()); q = re.split(r"(?i)\s+(?:con|que|de|en|y)\s+", q)[0]; b = re.sub(r"\W+", "_", " ".join(q.split()[:2])).strip("_") or "persona"; b = b if b[0].isupper() and any(llano(b) == llano(n) for n in s.nombres) else b.lower(); n = b; i = 2
        while any(p.id == n for p in s.p): n = f"{b}_{i}"; i += 1
        return n

    def de(s, dice, cuantos=1, nuevo=False):
        """Esa persona: la que ya estaba, si se la vuelve a nombrar; si no, una nueva. Siempre una lista."""
        d = dice.strip(" ,"); q = llano(d).replace("|", " ").split(); art = q[0] if q else ""; nu = _nucleo([(x, x) for x in q]); nu = "el" if d.lower() == "él" else singular(nu[1]) if nu else ""; n = next((n for n in s.nombres if llano(n) == llano(re.sub(r"(?i)^(?:el|la)\s+", "", d.split(",")[0]))), None)
        if not nuevo or n:
            ya = [p for p in s.p if n and p.dice == n or not n and p.nucleo == nu and (art in ("el", "la", "los", "las", "al", "del", "su", "sus") or q[:1] == [nu])]
            if ya: return ya
            if nu in ("ellos", "ellas") and len(s.p) > 1: return s.p[-2:]
            if nu in ("el", "ella", "ellos", "ellas") and s.p:      # «un médico habla con una mujer; ella… y él…»: a cada uno, el suyo
                import reparto as RP
                es = lambda p: "ella" if p.nucleo in RP.MUJER else "el" if p.nucleo in RP.HOMBRE else nu; return ([p for p in s.p if es(p) == nu] or s.p)[-1:]
        from reparto import mezcla
        cada = [n or x for x in mezcla(re.sub(r"(?i)^(?:su|sus|mi|al|del)\s+", "", d), cuantos)]; ids = [s._id(n or d)] if cuantos == 1 else [f"{s._id(x)}_{i + 1}" for i, x in enumerate(cada)]
        r = [SimpleNamespace(id=ids[i], dice=cada[i], nucleo=nu, de=None, hace=[], lleva=[], animo=None, trabajo=None, mira=None, mano=None, en=None, suya=None, sobre=None, gestos=[], anda=False, giro=None) for i in range(cuantos)]; s.p += r; return r


def _cosa(w, crudo):
    """La primera cosa que se nombra en ese trozo: (cómo llamarla, dónde empieza, dónde acaba). De las que sabe agarres.py o, si no, el nombre que venga detrás del artículo."""
    t = " " + " ".join(w) + " "; mejor = None
    for p, n in AG.DICEN.items():
        for s in ("", "s", "es"):
            q = f" {AG._llano(p)}{s} "; i = t.find(q)
            if i >= 0 and (mejor is None or (i, -len(q)) < mejor[0]): a = len(t[:i + 1].split()); mejor = (i, -len(q)), n, a, a + len(q.split())
    if mejor and " | " not in t[:mejor[0][0] + 1]:
        a = mejor[2]
        if a < 3 or not any(x in ("en", "a", "al", "con", "hacia", "por", "sobre", "junto") for x in w[:a]): return mejor[1:]
    if w and w[0] not in VACIAS and not _persona(w[0]) and singular(w[0]) not in AGUADO | DEL_CIELO and TP.en_la_mano(w[0]): return singular(w[0]), 0, 1      # «carga leña»
    for i, x in enumerate(w[:4]):
        if x in ("|", "a", "al", "en", "con", "por", "hacia", "hasta", "desde", "sobre", "junto", "entre", "bajo", "de", "del"): break
        if x in EMPIEZA and i + 1 < len(w) and w[i + 1] not in ("|",):
            j = i + 1
            while j < len(w) and w[j] not in SEPARA | TR.DELANTE | {"|"} and j - i <= 3 and not (j > i + 1 and _asi(w[j])): j += 1
            if not _persona(w[i + 1]) and singular(w[i + 1]) not in AGUADO and w[i + 1] not in VACIAS: return " ".join(crudo[i + 1:j]).strip(" ,.;"), i + 1, j
    return None


def _lleva(w):
    """«con una maleta», «con un saco al hombro», «con un cubo lleno»: [(cosa, cómo, lo llena que va, dónde empieza, dónde acaba)…]."""
    r = []; i = 0
    while i < len(w):
        if i + 1 < len(w) and (w[i] == "con" or w[i] == "y" and r and i == r[-1][4] and w[i + 1] in ("un", "una", "su", "otro", "otra") and not _persona(w[i + 2] if i + 2 < len(w) else "")):
            j = i + 1
            while j < len(w) and w[j] not in SEPARA | {"con", "por", "en", "a", "al", "bajo", "hacia", "cargando"} and (j - i < 6 or _asi(w[j]) or w[j][:-1] in ("clar", "oscur")): j += 1
            if n := AG.busca(" ".join(w[i + 1:j])):
                lleno = 1.0 if {"lleno", "llena", "llenos", "llenas"} & set(w[i + 1:j]) else 0.0; tt = " " + " ".join(w[j:j + 4]) + " "; m = next((k for k in COMO if tt.startswith(f" {k} ")), None); j += len(m.split()) if m else 0; r.append((n, COMO.get(m), lleno, i, j)); i = j; continue
            tt = " " + " ".join(w[j:j + 4]) + " "; m = next((k for k in COMO if tt.startswith(f" {k} ")), None); q = [x for x in w[i + 1:j] if x not in EMPIEZA]; q = [x for k, x in enumerate(q) if not (k and _asi(x))]      # lo que no está en agarres.py, si cabe en las manos: «con una guitarra». Lo que se nombra detrás de un sitio («en un cuarto con una lámpara») es de ese sitio
            if q and (m or TP.en_la_mano(" ".join(q)) and (w[i + 1] in ("su", "sus") or not {"en", "junto", "sobre", "entre", "detras", "delante", "frente", "cerca", "lado"} & set(w[:i]))): j += len(m.split()) if m else 0; r.append((" ".join([singular(q[0]), *q[1:]]), COMO.get(m), 0.0, i, j)); i = j; continue
        i += 1
    return r


def _asi(x):
    """Si esa palabra dice cómo es una cosa: su color, su tamaño, lo que pesa o cómo está. {"color" | "escala" | "peso" | "estado" | "lleno": …}, o None."""
    import variacion as V
    y = singular(x); y = y[:-1] + "o" if y.endswith("a") else y
    return {"escala": TAMANO[y]} if y in TAMANO else {"peso": PESO[y]} if y in PESO else {"estado": ESTA[y]} if y in ESTA else {"lleno": float(y == "lleno")} if y in ("lleno", "vacio") else {"color": c} if (c := V.busca(x, V.COLOR)) else None


def _como_es(w, a, b):
    """Cómo es la cosa que se nombra en `w[a:b]`: «una gran maleta de color rojo oscuro», «un cubo azul muy sucio». Lo que va tras un «de» no es un color: «una botella de vino». Devuelve lo que dice y con qué palabras."""
    import variacion as V
    r = _asi(w[a - 1]) if a else None; r = dict(r) if r and "escala" in r else {}; dice = [a - 1] if r else []; i = b
    while i < min(len(w), b + 8):
        if w[i] in ("muy", "bastante", "y", "color") or w[i] == "de" and w[i + 1:i + 2] == ["color"]: i += 1; continue
        q = _asi(w[i])
        if not q: break
        n = 1 + ("color" in q and w[i + 1:i + 2] != [] and w[i + 1].isalpha() and (w[i + 1] in ("claro", "clara", "claros", "claras", "oscuro", "oscura", "oscuros", "oscuras") or bool(V.busca(f"{q['color']}_{w[i + 1]}", V.COLOR))))
        if n > 1: q = {"color": f"{q['color']} {w[i + 1]}"}
        r = {**q, **r}; i += n; dice += range(b, i)
        if "lleno" in q and w[i:i + 1] == ["de"]: dice += range(i, i + 2); break      # «lleno de agua»
    return r, dice


def _cosas_de(p): return list(dict.fromkeys([x["que"] if isinstance(x, dict) else x for x in p.lleva] + [h[v] for h in p.hace if isinstance(h, dict) for v in MANOS if isinstance(h.get(v), str)]))


def _como_son(S, R, w, ve):
    """A los objetos de la escena, cómo es cada cosa que alguien lleva o coge, si la frase lo dice."""
    dicen = {AG._llano(p): n for p, n in AG.DICEN.items()}; hechas = set()
    for p in R.p:
        for mia in _cosas_de(p):
            base, k = re.match(r"(.*?)(?: (\d+))?$", mia).groups(); q = llano(base).split(); M_ = []
            for i in range(len(w)):
                n = next((n for n in (3, 2, 1) if i + n <= len(w) and (w[i:i + n] == q or dicen.get(" ".join(singular(x) for x in w[i:i + n])) == base or dicen.get(" ".join(w[i:i + n])) == base)), 0)
                if n and not (M_ and i < M_[-1][1]): M_.append((i, i + n))
            de = lambda i: w[i - 2] if _asi(w[i - 1]) and i > 1 else w[i - 1]; nuevas = [m for m in M_ if m[0] and de(m[0]) in {"un", "una", "otro", "otra", "su", "sus", *NUMERO}] or M_; m = nuevas[min(int(k or 1), len(nuevas)) - 1] if nuevas else None; r, dice = _como_es(w, *m) if m else ({}, ())
            [ve(i, i + 1) for i in dice]; kilos = r.pop("peso", None)
            if kilos: r["agarre"] = {"peso": round(min(30.0, kilos * float(AG.COSAS[base]["peso"] if base in AG.COSAS else TP.kilos(base) or 4.0)), 1)}
            if r and mia not in hechas: hechas.add(mia); S["objetos"].append({"objeto_id": mia, **r})


def _sitio(w, gente, cosas):
    """A dónde, dicho en ese trozo: un sitio con nombre, alguien o algo de lo que ya ha salido. None si no lo dice."""
    t = " " + " ".join(w) + " "; mejor = None
    for n, ps in SITIOS.items():
        for p in ps:
            i = t.find(f" {p} ")
            if i >= 0 and (mejor is None or (i, -len(p)) < mejor[0]): mejor = (i, -len(p)), n, p
    for p in gente:
        i = t.find(f" {p.nucleo} ")
        if p.nucleo and i >= 0 and (mejor is None or i < mejor[0][0]) and re.search(r" (?:a|al|hacia|hasta|con|de|del|junto) $", re.sub(r" (?:su|sus|la|el|una?|los|las) $", " ", t[:i + 1])): mejor = (i, 0), p.id, p.nucleo
    for c in cosas:
        for p in [c, *AG.COSAS.get(c, {}).get("dicen", ())]:
            i = t.find(f" {AG._llano(p)} ")
            if i >= 0 and (mejor is None or i < mejor[0][0]): mejor = (i, 0), c, p
    return mejor and (mejor[1], mejor[2])


def _ritmo(t):
    """Lo deprisa que va, si lo dice."""
    p = _hay(t, *RITMO); return (RITMO[p], p) if p and p != "normal" else (None, None)


# ---- la frase entera
def _es_sitio(x):
    import lugares as LU
    x = llano(x).strip(); return any((q,) in LU.TABLA for q in (x, singular(x))) or x in LUGARES or x in CALLES


def _entre_varios(t): return re.sub(r"(?i)\b(?:(?:le |les )?(?:ense[ñn]an?|est[aá]n? ense[ñn]ando)|ayudan?|est[aá]n? ayudando) a ((?:su|sus|el|la|los|las|un|una|unos|unas) (?:\w+ ){1,2}?)a (?=\w+[aei]r(?:se|lo|la|los|las)?\b)", r"y \1van a ", t)      # «ayuda a su padre a cavar»: cavan los dos


def _detras(t):
    """«Una vieja maleta» es una maleta vieja, y no una anciana: el adjetivo que también es una persona, detrás de su cosa. «Una vieja planta un árbol» se queda como está."""
    import lugares as LU
    def pasa(m):
        x = llano(m[2]).strip(); de = {q[0] for y in (x, singular(x)) if (q := LU.TABLA.get((y,)))}
        if _persona(x) or any(v[2].keys() - {"agua", "cosa"} for v in _verbos(x, [x])): return m[0]
        return m[2] if {x, singular(x)} & (BARCAS | AGUADO) or de - {"planta"} else f"{m[2]} {m[1]}" if de or _es_cosa(x) or AG.busca(x) or _es_sitio(x) else m[0]      # lo que no cambia por ser viejo, sin él
    return re.sub(r"(?i)\b(viej[oa]s?|j[oó]ven(?:es)?|ancian[oa]s?) (\w+)", pasa, t)


def lee(texto, nombres=(), avisos=None):
    """Lo que dice la frase, en campos de una escena: {"personajes", "agua", "mar", "escenario", "maquinas", "objetos", "trabajos"…} y lo que no se ha entendido. `nombres`: los de quienes ya existen (Key, Regi…). No necesita Blender ni toca nada."""
    avisos = [] if avisos is None else avisos; pend = []; crudo = re.sub(r"\s+", " ", str(texto).strip()); fuera = re.sub(r":?\s*[«\"“][^«»\"“”]*\s[^«»\"“”]*[»\"”]", " ", crudo)
    if fuera != crudo and len(fuera.split()) > 1: avisos.append("lo que va entre comillas es lo que se dice, no lo que se hace: eso va en `dice`"); crudo = fuera.strip()
    crudo = re.sub(r"(\w+) (?:vac[ií]|desiert|solitari|abandonad)[ao]s?\b(?! (?:el|la|los|las|un|una|unos|unas|su|sus)\b)", lambda m: m[1] if _es_sitio(m[1]) else m[0], crudo)      # «una plaza vacía»: es cómo está, y no que alguien vacíe algo
    crudo = re.sub(r"(?i)\b(?:una?|el|la|los|las) (\w+)( gigante| enorme| gran| larga)? de (\w+s)\b", lambda m: f"{MANADA[llano(m[1]).strip()]} {m[3]}" if llano(m[1]).strip() in MANADA else m[0], crudo); crudo = re.sub(r"(?i)\b(revisan?|miran?|estudian?|consultan?|examinan?|observan?|leen?) (?:un|el|unos|los) planos?\b", r"\1 un mapa", crudo)
    crudo = re.sub(rf"(?i)^(\W*(?:{'|'.join(TR.SIN_QUIEN)})\b[^,.;]*?)\s+(?:y|e|mientras)\s+", r"\1, ", _detras(_entre_varios(crudo)))
    if m := re.search(MONTADO, crudo): crudo = crudo[:m.start()] + crudo[m.end():]; avisos.append(f"«{m[0].strip()}»: ir montado todavía no se sabe hacer en una escena; sale a pie"); pend.append(("trabajo", f"ir {m[0].strip()}"))
    C, F = parte(crudo); w = [x[1] for x in F]; t = " " + " ".join(w) + " "; vistas = set(); R = Reparto_(nombres); cosas = []; S = {"objetos": []}; ultimos = []
    def ve(a, b): vistas.update(range(a, b))
    def ve_dice(p):                                            # esas palabras, dondequiera que estén, ya se han entendido
        q = p.split(); [vistas.update(range(i, i + len(q))) for i in range(len(w) - len(q) + 1) if w[i:i + len(q)] == q]
    # de quién es cada verbo: del agua, si es ella quien lo hace; de la tierra, si lo que mueve es tierra
    sabe = []; cielo = []
    for c in C:
        su = _nucleo([x for x in c.antes if x[1] != "|"][-6:] if c.antes else []); de_antes = next((x[1] for x in reversed(c.antes) if x[1] in AGUADO | BARCAS), None) if c.antes and not _hay(" " + " ".join(x[1] for x in c.antes) + " ", *GENTE) and not any(_es_gente(x) and x[1] not in AGUADO for x in c.antes if x[0][:1].isupper() and x is not c.antes[0]) else None; tras = [x for x in c.w[:4] if x not in EMPIEZA | CLITICOS | {"de", "del", "muy"}]; k = c.c
        previo = sabe[-1].clase if sabe else None; tierra = "tierra" in k and _de_tierra(k["tierra"], c, t)
        yo = _nucleo(c.antes[1 + next((i for i in range(len(c.antes) - 1, -1, -1) if c.antes[i][1] in SEPARA), -1):]) if c.antes else None      # lo que hay justo antes del verbo
        if yo and singular(yo[1]) in DEL_CIELO: cielo.append(c); continue        # «las nubes avanzan», «el humo sube»
        if "agua" not in k and yo and (yo[1] in AGUADO or singular(yo[1]) in REMOS): k["agua"] = c.forma; de_antes = yo[1]      # «una ola gigante se acerca», «una barca se aleja»: no son alguien
        if yo and re.match(r"(?:baja|flota|pasa|van?$)", c.forma) and singular(yo[1]) in _flotan() and _hay(t, *AGUADO): k["agua"] = c.forma; de_antes = yo[1]      # «una rama baja por el río»: tampoco
        x = _cosa_que(c.antes); x = None if x and c.plural and any(_es_gente(q) for q in c.antes[:x[2]]) else x
        if x and previo and "sentad" in c.forma and singular(x[0]) not in TP.VIVOS: x, yo, c.antes, c.sujeto = None, None, [], ""      # «lee el periódico sentado»: el sentado es él
        es = yo and not _es_gente(yo) and x and x[0] == yo[1] and x      # «un camión descarga», «un gato duerme»: sale él, y no una persona. Si va con alguien, lo hacen los dos
        if es and not tierra and not k.keys() <= {"agua", "cosa"} and "encima" not in k:
            va = k.get("pies"); c.clase, c.que = "cosa", es; c.verbo = k.get("cosa") or ("pasa" if va in MV.VELOCIDAD or va in ("cruza", "entra", "sale", "vuelve", "va", "acerca") else "esta")
            if "cosa" not in k and c.verbo == "esta" and va not in ESTADOS_: b = next((j for j in range(len(c.w)) if c.w[j] in {"|", "en", "por", "a", "al", "con", "junto", "sobre", "bajo", "hacia", "hasta", "desde", *SEPARA}), len(c.w)); [ve(j, j + 1) for j in range(c.desde, c.desde + b) if not _es_cosa(w[j])]; que = " ".join([c.forma, *c.crudo[:b]]); avisos.append(f"«{es[0]}, {que}»: todavía no sé hacer eso; sale, y no lo hace"); pend.append(("trabajo", f"{que}, {singular(es[0])}"))
        elif "nose" in k or c.no and {"manos", "pies", "gesto", "tierra"} & k.keys() and "se muev" not in c.forma: c.clase, c.verbo = "nose", k.get("nose", c.forma)
        elif "encima" in k: c.clase, c.verbo = "encima", k["encima"]
        elif "cosa" in k and x: c.clase, c.verbo, c.que = "cosa", k["cosa"], x
        elif "agua" in k and (de_antes or not c.sujeto and previo == "agua" and (not k.keys() - {"agua"} or not ({"manos", "pies"} & k.keys() and _cosa(c.w, c.crudo))) or not c.sujeto.strip(" ,:") and tras and (tras[0] in AGUADO | BARCAS or tras[0] in ("tuberia", "caneria", "tubo", "manguera")) and not (k.get("pies") and previo) and not (k.get("manos") and previo)): c.clase, c.verbo = "agua", k["agua"]
        elif tierra: c.clase, c.verbo = "tierra", k["tierra"]
        elif "manos" in k and not (k["manos"] == "da" and "pies" in k and not c.pro) : c.clase, c.verbo = "manos", k["manos"]
        elif "pies" in k: c.clase, c.verbo = "pies", k["pies"]
        elif "manos" in k: c.clase, c.verbo = "manos", k["manos"]
        elif "gesto" in k: c.clase, c.verbo = "gesto", k["gesto"]
        elif "cara" in k: c.clase, c.verbo = "cara", k["cara"]
        elif "cosa" in k and "agua" not in k and _es_gente(su): c.clase, c.verbo = "nose", c.forma      # alguien que nada, o que vuela: está, y no lo hace
        else: continue                                         # un verbo de agua sin agua: no es de nadie
        if c.clase == "manos" and c.verbo == "deja" and "se" in c.pro and re.match(r"apoy", c.forma): continue      # «apoyándose en un bastón»: no deja nada
        c.verbo_dice = c.forma; sabe.append(c)
    C = sabe; seguido = None; util = None
    for i, c in enumerate(C):
        if c.clase == "manos" and c.verbo in ("coge", "lleva") and (x := _cosa(c.w, c.crudo)) and x[0] in TR.HERRAMIENTAS and any(d.clase == "tierra" and d is not c for d in C): c.clase, util = "nada", x[0]; ve(c.i, c.hasta)      # la herramienta que coge para trabajar no es una cosa que lleve: es con lo que cava
        # «…y deja el montón a su izquierda», «…y se le llena de agua»: sigue hablando del hoyo
        if i and C[i - 1].clase == "tierra" and not c.sujeto.strip(" ,") and (c.clase == "manos" and (c.verbo in ("deja", "lanza", "vacia", "coge") and not AG.busca(" ".join(c.w)) and (not c.w or re.search(rf" (?:monton|tierra|arena|barro|nieve|grava|{'|'.join(TR.LADOS)}) ", " " + " ".join(c.w) + " ")) or c.verbo == "llena" and " de agua " in " " + " ".join(c.w) + " ")): C[i - 1].hasta = c.hasta; c.clase = "nada"; C[i] = SimpleNamespace(**{**vars(C[i - 1]), "clase": "sigue"})
    C = [c for c in C if c.clase != "sigue"]; S["mar"], S["agua"], inunda = _agua(t, None, avisos, [c for c in C if c.clase == "agua"]); ho, dice = hasta_donde(t); dice and ve_dice(dice)
    if not S["mar"] and not S["agua"] and not _hay(t, *CALLES, "ciudad") and re.search(PUENTE, t) and any(c.clase in ("pies", "manos", "gesto", "nose") for c in C) and not any(c.clase == "cosa" for c in C): S["agua"] = dict(SU_AGUA)      # «un hombre cruza un puente»
    if isinstance(S["agua"], dict) and S["agua"].get("puente"):
        ve_dice(re.search(PUENTE, t)[0].strip()); m = re.search(PUENTE + r" (?:(colgante|levadizo|romano|antiguo|viejo)|de (\w+)) ", t)
        if m: ve_dice(m[0].strip()); (m[1] in ("antiguo", "viejo") or m[2] in ("madera", "tablas", "troncos")) or avisos.append(f"el puente sale de tablas, y no «{m[0].strip().split(' ', 1)[1]}»")
    if not S["mar"] and not S["agua"] and any(c.clase == "pies" and " agua " in " " + " ".join(c.w) + " " or c.clase == "manos" and c.verbo == "llena" and " agua " in f" {c.forma} {' '.join(c.w)} " for c in C): S["mar"] = {"estado": "rizada", "situacion": "orilla"}; avisos.append("no dice qué agua es: pongo la orilla del mar")
    principal = None
    for c in C:
        ultimos, principal = principal if principal and {"y", "e", "|"} & set(w[max(0, c.ini - 1):c.i]) else ultimos, None        # «va hasta su padre, sentado en una banca, y le da una flor»: se la da quien iba
        ve(c.i, c.j); solo_quien = c.clase == "nada"; ya_dicho = getattr(c, "de", None) and set(range(*c.de)) <= vistas; getattr(c, "de", None) and ve(*c.de)
        if c.clase == "agua": _del_agua(c, S, t, ve, w); continue
        if c.clase == "cosa": ri, rd = _ritmo(" " + " ".join(c.w) + " "); rd and ve(*_donde(w, rd, c.desde, c.hasta)); como, dice = _como_es([x[1] for x in c.antes], c.que[2] + 1, c.que[2] + 1 + len(c.que[0].split())); S["objetos"].append({**_va(*c.que, c, ri or 1.0), **{k: x for k, x in como.items() if k in ("color", "escala")}, **_en_que_parte(w, c.desde, c.hasta)}); ve(max(c.ini, c.i - len(c.antes) + c.que[2]), c.j); [ve(i, i + 1) for i in range(c.desde, c.hasta) if w[i] in ("fondo", "lejos", "detras", "lado", "largo", "cerca", "delante")]; a = _entre(c, R, w, ve, [], ("con",)); a and c.verbo == "pasa" and a[0].hace.append({"verbo": "corre" if re.match("corr", c.forma) else "camina", "metros": 4.5, "sigue": True}); continue
        # quién: el que lo dice; si no, los de antes
        if c.sujeto.strip(" ,"):
            corta = _junto_a(c.antes); suyo_ = " ".join(x[0] for x in c.antes[:corta]) if corta else c.sujeto
            antes, resto = TR._sujeto(re.sub(r"(?i)(?:[\s,]+(?:que|se|a|y))+$", "", suyo_), c.plural) if c is C[0] or c.i <= C[0].i or c.ini == 0 else (suyo_, "")
            q = [x for x in quienes(antes, c.plural) if x["dice"].strip()] if antes.strip() else []; ellos = []; n0 = len(vistas)
            for x in q:
                x_d = x["dice"]; va = _lleva([(llano(y).replace("|", " ").split() or ["|"])[0] for y in x_d.split()])      # «un hombre con una caja cruza…»: la lleva
                if va: x["dice"] = " ".join(y for i, y in enumerate(x["dice"].split()) if not any(a <= i < b for *_, a, b in va)).strip(" ,") or "persona"
                nu = _nucleo([(y, llano(y).strip()) for y in x["dice"].split()]); maq = nu and next((k for p, k in TR._opciones(TR.DICEN_HERRAMIENTA) if p == nu[1]), None)
                if maq == "excavadora": S.setdefault("maquinas", []).append({"que": maq, "trabajo": {"indicacion": " ".join(x_[0] for x_ in F[c.ini:c.hasta])}}); ve(c.ini, c.hasta); c.clase = "nada"; continue
                if nu and c.clase != "tierra" and not _es_gente(nu) and _es_cosa(nu[1]): S["objetos"].append(_va(nu[1], x["cuantos"], 0, SimpleNamespace(verbo="pasa" if c.clase == "pies" and (c.verbo in MV.VELOCIDAD or c.verbo in ("cruza", "va")) else "esta", forma=c.forma), 1.0)); continue      # y su perro, con él
                ya = [y for y in R.p if nu and y.nucleo == singular(nu[1])][-x["cuantos"]:] if ya_dicho else []      # «mira a un hombre sentado»: el sentado es ese
                an = MV.entiende(" ".join(singular(y) for y in llano(x["dice"]).replace("|", " ").split()))[1]; p = ya or R.de(x["dice"], x["cuantos"]); [setattr(y, "animo", y.animo or an) for y in p]; ellos += p; [_echa(p, *v[:3], cosas, R, llano(x_d).split()) for v in va]
                if TR.ANIMALES & set(llano(x["dice"]).split()[:3]): avisos.append(f"«{x['dice']}»: un animal todavía no sabe hacer eso; lo hace una persona"); pend.append(("trabajo", f"{c.forma}, un animal")); [setattr(y, "dice", "persona") for y in p]
            if ellos: principal, ultimos = ultimos if ultimos and (ya_dicho or "sentad" in c.forma and "est" not in c.forma) else None, ellos
            [ve(i, i + 1) for i in range(c.ini, c.ini + corta if corta else c.i)] if not resto.strip(" |") else ve_dice(" ".join(llano(antes).replace("|", " ").split()))
            if c.clase == "nada" and not solo_quien: continue
        if solo_quien: continue
        if not ultimos: ultimos = R.de("persona"); avisos.append("la indicación no dice quién lo hace: sale una persona cualquiera")
        ellos = ultimos
        if c.clase == "nose" and c.no: avisos.append(f"«no {c.forma}»: lo que no se hace no se enseña; sale, y no lo hace"); [ve(i, i + 1) for i in range(c.desde, c.hasta)]; continue
        if c.clase == "nose":
            q = _cosa(c.w, c.crudo); con = [(v[0], v[3], v[4]) for v in _lleva(c.w) if not _del_lugar(c.w, v[3])]; mano = next((x for x in [*con, *([q] if q and q[1] < 3 else [])] if AG.COSAS.get(x[0], {}).get("lleva") in ("mano", "palma", "alto") or x[0] not in AG.COSAS and TP.en_la_mano(x[0]) and max(TP.mide(x[0])[:3]) < 1.6), None)
            if mano: _echa(ellos, mano[0], None, 0.0, cosas, R, c.w[:mano[2]]); ve(c.desde + mano[1], c.desde + mano[2])
            avisos.append(f"«{c.forma}{' ' + q[0] if q else ''}»: todavía no sé hacer eso; sale" + (f" con «{mano[0]}» en la mano" if mano else "") + ", y no lo hace"); pend.append(("trabajo", f"{c.forma}{' ' + q[0] if q else ''}")); continue
        if c.clase == "encima":
            for p in ellos: p.sobre = p.sobre or c.verbo
        if c.clase == "pies" and (c.gerundio or w[c.ini - 1:c.ini] == ["mientras"]):      # «saluda mientras camina»: a la vez
            for p in ellos: p.gestos = [(g, None if j == len(p.hace) else j) for g, j in p.gestos]
        if c.clase == "cara": [p.gestos.append(({"cara": c.verbo}, None if c.gerundio or w[c.ini - 1:c.ini] == ["mientras"] else len(p.hace))) for p in ellos]
        if c.clase == "gesto":                                 # «saluda a su amiga», «charlan»: si son dos, por turnos y mirándose; si son más, en corros (corros.py)
            a = _entre(SimpleNamespace(**vars(c)), R, w, ve, ellos, ("a", "al", "con")); otros = [*ellos, *([a[0]] if a and a[0] not in ellos else [])]
            if c.verbo == "explica" and len(otros) > 2 and not a: [setattr(p, "charla", True) for p in otros]
            elif c.verbo == "explica" and len(otros) > 1: S["turnos"] = [p.id for p in otros]
            else: [p.gestos.append((c.verbo, None if c.gerundio or w[c.ini - 1:c.ini] == ["mientras"] else len(p.hace))) for p in ellos]
            if a: [setattr(p, "mira", p.mira or a[0].id) for p in ellos]
            if x := next((i for i, y in enumerate(c.w) if y in ("telefono", "celular", "movil") and i and c.w[i - 1] in ("por", "el", "su", "al")), None): _echa(ellos, "telefono", None, 0.0, cosas, R, ()); ve(c.desde, c.desde + x + 1)
        tt = " " + " ".join(c.w) + " "; ri, rd = _ritmo(tt); rd and ve(*_donde(w, rd, c.desde, c.hasta))
        if c.clase in ("manos", "pies"):
            for v in _lleva(c.w):
                if v[3] and not _del_lugar(c.w, v[3]): _echa(ellos, *v[:3], cosas, R, c.w[v[3]:v[4]]); ve(c.desde + v[3], c.desde + v[4])
                elif not v[3]: _echa(ellos, *v[:3], cosas, R, c.w[:v[4]]); ve(c.desde, c.desde + v[4])
            (_de_manos if c.clase == "manos" else _de_pies)(SimpleNamespace(**vars(c), ellos=ellos, R=R, cosas=cosas, S=S, F=F, W=w, ve=ve, avisos=avisos, pend=pend, t=t, ritmo=ri, hondo=ho, C=C))
        suyas = [i for i in range(c.desde, c.hasta) if i not in vistas and (MV.estilo(singular(w[i])) or w[i] in MV.CUANTO)]      # cómo lo hace: «cansado», «muy asustada»; no lo que ya se ha dicho de otro
        if an := MV.entiende(" ".join(singular(w[i]) for i in suyas))[1] if any(MV.estilo(singular(w[i])) for i in suyas) else None: [setattr(p, "animo", an if not p.animo or p.animo == an else f"{p.animo} y {an}") for p in ellos]; [ve(i, i + 1) for i in suyas]
        if c.clase == "tierra":
            if seguido is c: continue
            b = c.hasta
            for d in C[C.index(c) + 1:]:                       # «planta un árbol y tapa las raíces»: es el mismo trabajo
                if d.clase == "tierra" and not d.sujeto.strip(" ,") and (c.verbo, d.verbo) == ("plantar", "tapar"): b, seguido = d.hasta, d
                break
            while b > c.j and w[b - 1] in SEPARA: b -= 1
            dice_ = re.sub(r"\s+([,.;:])", r"\1", " ".join([ellos[0].dice if len(ellos) == 1 else "", *[x[0] for x in F[c.i:b]]]).strip())
            if any(p.trabajo for p in ellos): avisos.append(f"«{c.forma}»: de momento, cada uno hace un trabajo; se queda con el primero")
            else:
                suyo = {"indicacion": dice_, **({"herramienta": util} if util else {})}; x = TR.entre_todos(TR.lee(suyo), len(ellos))      # si son varios y caben, la misma zanja entre todos; si no, cada uno lo suyo
                for i, p in enumerate(ellos): p.trabajo = {**suyo, **(x or {})} if i == 0 or x is None else {"_con": ellos[0].id, "indicacion": dice_}
            no = TR.raros(dice_); [ve(i, i + 1) for i in range(c.i, b) if w[i] not in no]      # lo que no es del trabajo puede ser del sitio: «en un pueblo con palmeras»
    sueltos = _gente_suelta(w, F, vistas, nombres)             # «tres mujeres con bikini en la orilla», «un río y dos pescadores»: no hacen nada que se sepa, y están
    for a, b in sueltos:
        si = _sitio(w[b:b + 5], [], []) if w[b:b + 1] == ["en"] and (S["mar"] or S["agua"]) else None
        for x in quienes(" ".join(x_[0] for x_ in F[a:b])):
            x_d = x["dice"]; va = _lleva([(llano(y).replace("|", " ").split() or ["|"])[0] for y in x_d.split()]); x["dice"] = " ".join(y for k, y in enumerate(x["dice"].split()) if not any(p <= k < q for *_, p, q in va)).strip(" ,") or "persona"; p = R.de(x["dice"], x["cuantos"]); [_echa(p, *v[:3], cosas, R, llano(x_d).split()) for v in va]
            if si and si[0] in ("orilla", "agua", "muelle", "barca"): [setattr(y, "en", y.en or si[0]) for y in p]
        ve(a, b)
    if sueltos and not C: C = [SimpleNamespace(clase="nose", i=0, hasta=0)]; S["_no_hace"] = " ".join(x_[0] for x_ in F[sueltos[0][0]:sueltos[0][1]])
    if isinstance(S["agua"], dict) and S["agua"].get("puente") and re.search(r" (?:en|sobre|desde) (?:\w+ ){0,2}?(?:puente|puentecito|pasarela) ", t): [setattr(p, "en", p.en or "puente") for p in R.p if not p.hace and not p.trabajo]      # «dos amigos charlan en un puente»
    if m := re.search(rf" (?:con )?(?:las |sus )?manos (?:bien |muy )?({'|'.join(sorted({*CV.EN_LA_MESA, *CV.SE_DICE}, key=len, reverse=True))})(?: (?:sobre|en|encima de) (?:la |una )?(?:mesa|barra|mostrador))?(?= )", t):      # «sentados a la mesa con las manos entrelazadas»: cómo las posan
        si = [h for p in R.p for h in p.hace if "sienta" in h or h.get("verbo") == "sienta"]; [h.__setitem__("manos", CV.SE_DICE.get(m[1], m[1])) for h in si]; si and ve_dice(m[0].strip())
    if m := re.search(r" con (?:la|una) mano (?:en|sobre) (?:el|su) (?:pecho|corazon)(?= )", t): [p.gestos.append(("mano_al_pecho", None)) for p in R.p[:1]]; ve_dice(m[0].strip())
    for p in R.p:
        if p.anda and not p.hace and not p.trabajo and not p.en: p.hace.append({"verbo": "camina", "metros": 4.5, "sigue": True})
    # lo que vale para toda la frase
    cl = {}; z = t
    for campo, tabla in TIEMPO.items():
        for p, k in TR._opciones(tabla):
            m = re.search(rf"(?<= )(?:a |al |de |con |en |por |el |la |las |una |plena |pleno |mitad de |medio de )*{p}(?= )", z)
            if m: cl[campo] = k; ve_dice(m[0].strip()); z = z.replace(m[0], " " * len(m[0])); break
    for c in cielo:                                            # «una ventisca azota la montaña»: si de la ventisca ya se sabe, de lo que hace también
        if (k := next((k for k in range(c.i - 1, -1, -1) if singular(w[k]) in DEL_CIELO), None)) is not None and k in vistas: ve(c.i, c.j)
    if cl.get("condicion") and (q := _hay(t, *TR.CUANTO_CAE)): cl["intensidad"] = TR.CUANTO_CAE[q]; ve_dice(q)
    import lugares as LU
    t_ = " " + " ".join("|" if _de_sitio(w, i) and LU.respecto(w, i) or _fuera(w, i) else x for i, x in enumerate(w)) + " "      # «delante de su casa» no es dentro de ella
    S["clima"] = cl; S["lugar"] = next((k for k, L in LUGARES.items() if _hay(t, *L["dicen"]) and not (L.get("agua") == "mar" and not S["mar"] and S["agua"])), None); S["escenario"] = inunda or next((v for k, v in DONDE.items() if re.search(rf" {k} (?!al fondo |a lo lejos |detras |en el horizonte )", t_) and not _se_describe(k)), None); S["sitio"] = _del_sitio(w, vistas, ve); [ve_dice(k) for k in (*DONDE, *SE_INUNDA)]; [ve_dice(p) for L in LUGARES.values() for p in L["dicen"]]
    if S["mar"] and cl.get("condicion") is None and S["mar"].get("estado") == "temporal": cl["condicion"] = "nublado"
    if isinstance(S["agua"], dict) and S["agua"].get("flota"): [ve_dice(x) for k in (S["agua"]["flota"],) for x in (k, k + "s", k + "es")]; [ve(i, i + 1) for i, x in enumerate(w) if re.fullmatch("flot(?:a|an|ando)|baj(?:a|an|ando)|pasan?|arrastra|van?", x)]
    if S["mar"]:
        if S["mar"]["situacion"] == "abierto" and not _hay(t, *SITIO_MAR["abierto"]) and not re.search(rf" en (?:un |una |su |la |el |sus |dos )?(?:{'|'.join(BARCAS)}) ", t) and any(p.hace or p.lleva or p.trabajo for p in R.p) and not any(p.sobre for p in R.p): S["mar"].update(situacion="orilla", **({"estado": "rizada"} if S["mar"]["estado"] == "marejadilla" else {}))
        if any(singular(str(x).split(" ")[0]) in REMOS for p in R.p for x in _cosas_de(p)): S["mar"].pop("barcas", None)
    S["personas"], S["cosas"], S["C"] = R.p, cosas, C; _como_son(S, R, w, ve); S["objetos"] += _sueltas(w, vistas, ve)
    if m := re.search(rf"(?<= )(?:durante |en |unos |dura )*(\d+(?:\.\d+)?|{'|'.join(NUMERO)}) segundos?(?= )", TR._cifras(t)): S["segundos"] = _numero_de(m[1]); ve_dice(m[0].strip())
    for q in (S["mar"], S["agua"]):                            # las palabras que ya cuentan en el agua
        if q: [ve_dice(p) for p in (*COSTA, *BARCAS, *AGUADO, *SITIO_MAR["rocas"], *(p for d in M.ESTADOS.values() for p in d["dicen"]), *(p for d in A.AGUAS.values() for p in d["dicen"]), *SE_INUNDA, *(p for ps in SITIOS.values() for p in ps), "alta", "baja", "marea", "suelo", "rota", "roto", "tuberia", "caneria", "tubo", "manguera", "grifo", "inundada", "inundado", "enormes", "grandes", "altas", "gigantes", "pequenas", "nivel", "agitado", "brava", "bravas", "furioso", "embravecidas", "embravecido", "revuelto")]; [vistas.add(i) for i, x in enumerate(w) if (y := singular(x)) and (y[:-1] + "o" if y.endswith("a") else y) in {*ASI, *TURBIA} or x in UNIDAD or x in MIDE_AGUA or x in NUMERO]
    if any(c.clase == "manos" for c in C): [ve_dice(f"{p} suelo") for p in ("del", "en el", "por el", "al", "sobre el")]      # de donde se coge y donde se deja, si no se dice otra cosa
    raro = [(i, F[i][0]) for i in range(len(w)) if i not in vistas and w[i] not in VACIAS and w[i] not in EMPIEZA and w[i] not in TR.CUANTO and len(w[i]) > 2 and w[i] != "|"]
    q = S.pop("_no_hace", None); q = q if any(i in {b + k for _, b in sueltos for k in (0, 1)} for i, _ in raro) else None; raro = [x for _, x in raro]      # «dos niños juegan…»: lo que sigue a la gente es lo que hacen
    if q and raro: avisos.append(f"{q}, «{' '.join(raro)}»: todavía no sé hacer eso; sale, y no lo hace"); pend.append(("trabajo", crudo)); raro = []
    if raro and (C or S["sitio"] or S["mar"] or S["agua"] or S["objetos"] or S["escenario"] or S["lugar"] or cl): avisos.append(f"de la indicación no entiendo «{'», «'.join(dict.fromkeys(raro))}»; sale sin eso")
    if isinstance(S["agua"], dict) and (f := llano(str(S["agua"].get("flota") or ""))).strip(): S["objetos"] = [o for o in S["objetos"] if llano(str(o.get("asset") or o.get("objeto_id"))).split()[:1] != f.split()[:1]]      # el barco de papel que baja por el arroyo ya lo pone el agua
    S["raro"], S["pendientes"] = raro, pend; return S


def _gente_suelta(w, F, vistas, nombres):
    """Quién hay en la frase que no es de ningún verbo: [(desde, hasta)…], con cómo es («tres mujeres con bikini»)."""
    import reparto as RP
    r = []; i = 0; para = {"|", "en", "junto", "sobre", "bajo", "al", "a", "por", "frente", "cerca", "mientras", "cuando", "que", "detras", "delante", "entre", "hacia", "se", "le", "les", "lo"}; suyos = {llano(n).strip() for n in nombres}
    while i < len(w):
        k = i + (w[i] in EMPIEZA or w[i] in NUMERO); es = k < len(w) and not {i, k} & vistas and w[k] != "|" and (_persona(w[k]) or w[k] in suyos) and not (k and k == i and singular(w[k]) in ("viejo", "vieja", "joven", "anciano", "anciana") and w[k - 1] not in para | SEPARA | EMPIEZA and (_es_cosa(w[k - 1]) or AG.busca(w[k - 1]) or _es_sitio(w[k - 1]) or w[k - 1] in BARCAS | AGUADO))      # «una maleta vieja»
        if not es: i += 1; continue
        j = k + 1
        while j < len(w) and j not in vistas and w[j] not in para and not (w[j] == "y" and w[j + 1:j + 2] and (w[j + 1] in EMPIEZA or w[j + 1] in NUMERO or w[j + 1] in suyos or _persona(w[j + 1]))): j += 1
        av = []; RP.frase(" ".join(F[x][0] for x in range(k, j)), av, ""); no = {llano(x).strip() for a in av if "no entiendo" in a for x in re.findall(r"«([^»]+)»", a)}; j = next((x for x in range(k + 1, j) if w[x] in no), j)
        while j > k + 1 and w[j - 1] in CUELGA: j -= 1      # hasta donde se sabe leer cómo es alguien: «una niña | hace un castillo»
        r.append((i, j)); i = j
    return r


CUELGA = {"de", "del", "a", "al", "en", "con", "por", "junto", "su", "sus", "el", "la", "los", "las", "un", "una", "unos", "unas"}      # lo que no dice nada sin el nombre que le seguía


def _sin(dice, no):
    """La frase sin esas palabras, y sin lo que se queda colgando: «cava un hoyo en un pueblo con palmeras» → «cava un hoyo»; «quita la nieve delante de su cabaña con una pala» → «quita la nieve con una pala»."""
    no = {llano(y).strip() for y in no}; r = []; es = lambda x: llano(x).replace("|", " ").strip()
    for x in str(dice).split():
        if es(x) not in no: r.append(x); continue
        while r and es(r[-1]) in CUELGA and not re.search(r"[,.;:]$", r[-1]): r.pop()
    while r and llano(r[-1]).replace("|", " ").strip() in VACIAS | EMPIEZA - {"tierra", "agua", "mano", "manos", "lado"}: r.pop()
    return " ".join(r)


def _es_cosa(x): return bool(TP.mide(x)) and not _es_gente((x, x))


def _cosa_que(antes):
    """La cosa de la que habla un verbo, si es de una: «una lancha roja», «dos camellos». (cómo se llama, cuántas, dónde empieza). Una barca de remos no: es del agua."""
    for k in range(len(antes) - 2, -1, -1):
        if antes[k][1] in EMPIEZA and k and antes[k - 1][1] == "con": continue      # «un hombre con un bastón cruza»: quien cruza es él
        if antes[k][1] in EMPIEZA and any(_es_gente(q) for q in antes[1 + next((i for i in range(k - 1, -1, -1) if antes[i][1] in SEPARA), -1):k]): return None      # «un hombre junto a un camión espera»: quien espera es él
        if antes[k][1] in EMPIEZA | set(NUMERO): x = antes[k + 1][1]; return (x, _numero_de(antes[k][1]) or (3 if x.endswith("s") else 1), k) if _es_cosa(x) and singular(x) not in REMOS else None
    return None


def _va(que, cuantas, _, c, ritmo):
    """Esa cosa, en los objetos de la escena; y si se mueve, a cuánto: la mitad de lo que corre de viaje, que aquí se la ve de cerca."""
    import vehiculos as VH
    v = VH.VEHICULOS.get(VH.busca(singular(que)), {}).get("vel"); m = TP.mide(que); va = 1.6 if singular(que).split(" ")[0] in A_REMO else 0.5 * v if v else 3.0 if m[3] == "casco" else {"corre": 4.5, "corren": 4.5, "corriendo": 4.5, "galopa": 9.0, "galopan": 9.0}.get(c.forma, 1.3); q = {"objeto_id": singular(que)}
    if cuantas > 1: q["cantidad"] = int(cuantas)
    if c.verbo == "pasa": q["velocidad"] = round(va * ritmo, 1)
    return q


def _en_que_parte(w, a, b):
    """{"donde": "fondo"} si entre esas palabras se dice en qué parte se le ve: «un tren pasa a lo lejos»."""
    import lugares as LU
    r = next((LU._DONDE[tuple(w[i:i + n])] for i in range(a, b) for n in (4, 3, 2, 1) if i + n <= b and tuple(w[i:i + n]) in LU._DONDE), None); return {"donde": r} if r else {}


def _sueltas(w, vistas, ve):
    """Las cosas que nombra y de las que no dice que hagan nada: «un parque con una fuente», «y dos camellos detrás». Solo las que se sabe lo que miden; lo demás que no se entienda se dice."""
    import lugares as LU
    import variacion as V
    r = []; dichos = set()                                     # las palabras que ya dicen dónde está otra cosa
    for i in range(len(w)):
        n = next((n for n in (3, 2, 1) if i + n <= len(w) and not vistas & set(range(i, i + n)) and w[i + n - 1] not in VACIAS and (n == 1 or w[i + 1] == "de" or n == 2 and not _es_cosa(w[i + 1])) and _es_cosa(" ".join(w[i:i + n])) and (n == 1 or not _es_cosa(w[i]))), 0) if i not in vistas and w[i] not in VACIAS and w[i] not in NUMERO and w[i] != "|" else 0
        if not n or singular(w[i]) in REMOS: continue
        k = _numero_de(w[i - 1]) if i else None; q = {"objeto_id": "_".join(singular(x) for x in w[i:i + n] if x != "de")}; k = int(k) if k and k >= 1 else 3 if w[i].endswith("s") and singular(w[i]) != w[i] else 1
        if k > 1: q["cantidad"] = k
        m = i + n; m += 2 if w[m:m + 1] == ["de"] and w[m + 1:m + 2] and w[m + 1] in LU.HECHA else 0; m += bool(w[m:m + 1] and V.busca(w[m], V.COLOR))      # «un puente de piedra», «un kayak rojo»: para cuando se modele
        if m > i + n: q.update({"color": c} if (c := V.busca(w[m - 1], V.COLOR)) else {}, descripcion=" ".join(w[i:m])); n = m - i
        como, dice = _como_es(w, i, m); q.update({k: x for k, x in como.items() if k in ("escala", "estado") or k == "color" and k not in q}); [ve(j, j + 1) for j in dice]      # «una gran estatua», «un camión viejo y sucio»
        a = i
        while a and w[a - 1] in EMPIEZA | set(NUMERO) | {"|", "hay", "se", "ve", "ven", "vemos", "esta", "estan"}: a -= 1
        d = next(((j, k) for j, k in ((i + n, 4), (i + n, 3), (i + n, 2), (i + n, 1), (a - 4, 4), (a - 3, 3), (a - 2, 2), (a - 1, 1)) if j >= 0 and tuple(w[j:j + k]) in LU._DONDE and not dichos & set(range(j, j + k))), None)      # «una grúa al fondo», «al fondo hay una grúa»
        if d: q["donde"] = LU._DONDE[tuple(w[d[0]:d[0] + d[1]])]; ve(d[0], d[0] + d[1]); dichos |= set(range(d[0], d[0] + d[1]))
        r.append(q); ve(i, i + n)
    return r


def _del_lugar(w, i):
    """Si ese «con…» es de cómo es el sitio y no de lo que lleva alguien: «un parque con flores», «una plaza con árboles»."""
    import lugares as LU
    j = i + 1
    while j < len(w) and w[j] in EMPIEZA | set(VACIAS): j += 1
    return LU.TABLA.get(tuple(w[j:j + 1]), ("",))[0] in ("planta", "obra", "suelo", "fondo") and (_se_describe(w[i - 1]) or w[i - 1] in DONDE or LU.TABLA.get((w[i - 1],), ("agua",))[0] != "agua")


def _se_describe(x):
    """Si esa palabra es un sitio que se hace con sus piezas (lugares.ATAJOS), y no uno de los de módulos."""
    import lugares as LU
    from tipos import SINONIMOS, TIPOS
    return x in LU.ATAJOS and x not in SINONIMOS and x not in TIPOS


def _junto_a(q):
    """Dónde acaba quien lo hace, si detrás se dice junto a qué cosa está: «un hombre junto a un camión espera». None si no lo dice."""
    for i in range(1, len(q) - 1):
        if q[i][1] not in ("junto", "cerca", "al", "delante", "detras", "frente", "sobre", "en", "bajo", "debajo", "encima"): continue
        j = i + 1
        while j < len(q) and q[j][1] in EMPIEZA | {"a", "al", "de", "del", "lado"}: j += 1
        if j < len(q) and _es_cosa(q[j][1]) and q[j][1] not in BARCAS | AGUADO and any(_es_gente(x) for x in q[:i]): return i
    return None


def _de_sitio(w, i):
    """Cuántas palabras ocupa ahí el nombre de algo construido, que crece o que se ve a lo lejos. 0 si no lo es."""
    import lugares as LU
    return next((n for n in (4, 3, 2, 1) if LU.TABLA.get(tuple(w[i:i + n]), ("",))[0] in ("obra", "planta", "fondo", "relieve")), 0)


def _del_sitio(w, vistas, ve):
    """Lo que dice de cómo es el sitio, para que lo lea `lugares.py`: «un pueblo con palmeras y montañas al fondo». Son los trozos de la frase que nombran una pieza de un sitio y que nadie ha leído ya como suyos («planta un árbol» es del trabajo); "" si no lo describe."""
    import lugares as LU
    suyo = lambda k: w[k] in DONDE and not _fuera(w, k) and not _se_describe(w[k]) and not (_de_sitio(w, k) and LU.respecto(w, k)) and not any(LU._DONDE.get(tuple(w[k + 1:k + 1 + n])) == "fondo" for n in (1, 2, 3, 4)); cosa = {j for k in range(len(w)) for j in range(k, k + LU.cosa_de(w, k))}; entero = {k for k, x in enumerate(w) if _se_describe(x) and k not in cosa}      # las calles, los bosques y las obras ya los monta su módulo, si no es que solo se ven al fondo
    pieza = lambda k: k in entero or k not in vistas | cosa and not suyo(k) and not (w[k] in LU.HECHA and k and w[k - 1] == "de") and any(LU.TABLA.get(tuple(w[k:k + n]), ("agua",))[0] != "agua" and not vistas & set(range(k, k + n)) and not (tuple(w[k:k + n]) in LU._DONDE and not (k and w[k - 1] in ("una", "la", "con", "y"))) for n in (1, 2, 3, 4)); lejos = lambda k: any(tuple(w[k - n:k]) in LU._DONDE for n in (1, 2, 3, 4) if k >= n); r = []; i = 0      # «playa», «pueblo» lo son aunque también digan por dónde va alguien; un castillo de arena no es un castillo
    while i < len(w):
        if not pieza(i): i += 1; continue
        a = i; b = i + 1
        while a > 0 and a - 1 not in vistas and w[a - 1] != "|" and (w[a - 1] in EMPIEZA | set(LU.VACIAS) | set(NUMERO) or w[a - 1].startswith("rodead") or LU._adjetivo(w[a - 1], LU.TALLA) or LU._adjetivo(w[a - 1], LU.CUANTAS)): a -= 1
        while b < len(w) and (b not in vistas or b in entero or w[b] in VACIAS) and w[b] not in ("|", "mientras", "cuando", "donde", "porque") and b not in cosa and not (b not in entero and suyo(b)): b += 1
        while b > i + 1 and w[b - 1] in VACIAS and not lejos(b): b -= 1
        n = _de_sitio(w, i); q = LU.respecto(w, i) if n else None
        if q:                                                  # «delante de su cabaña»: dónde está quien lo hace, y no algo que haya delante
            k, j, d = q; uno = LU.TABLA[tuple(w[i:i + n])][0] in ("obra", "planta"); una = uno and not w[i].endswith("s") and not {*NUMERO, "varios", "varias"} - {"un", "una"} & set(w[j:i]); a = min(a, k); r.append(" ".join([*(["una"] if una else []), *(x for x in w[j:i] if not una or x not in EMPIEZA), *w[i:i + n], *([d] if uno else []), *w[i + n:b]])); ve(a, b); i = b; continue
        r.append(" ".join(w[a:b])); ve(a, b); i = b
    return ", ".join(r)


def _donde(w, p, a, b):
    q = p.split(); i = next((i for i in range(a, b - len(q) + 1) if w[i:i + len(q)] == q), a); return i, i + len(q)


def _de_tierra(v, c, t):
    """Si ese verbo mueve tierra: cavar, siempre; llenar o cargar, si se dice de qué y es de eso, o con una pala."""
    q = " " + " ".join(c.w) + " "
    if v not in ("llenar", "tapar"): return True
    mat = _hay(q, *(p for p, _ in TR._opciones(TR.DICEN_MATERIAL))); util = _hay(q, *(p for p, _ in TR._opciones(TR.DICEN_HERRAMIENTA) if "mano" not in p))
    if v == "tapar": return bool(mat or util or _hay(q, *(p for p, _ in TR._opciones(TR.DICEN_FORMA)), "raices", "raiz") or _hay(t, "hoyo", "zanja", "arbol", "entierra", "entierran"))
    return bool(util or mat and re.search(rf" (?:de|con) (?:la |el )?{mat} | {mat} (?:en|a) ", q))


def _del_agua(c, S, t, ve, w):
    """Lo que hace el agua ya está en sus campos: aquí solo se marca como entendido."""
    ve(c.ini, c.hasta) if c.sujeto and len(c.antes) < 5 else ve(c.i, c.i + 1); [ve(i, i + 1) for i in range(c.desde, c.hasta) if w[i] in LO_DEL_AGUA]


def _la_suya(que, ellos): return "tabla de surf" if que == "tablon" and any("surf" in llano(p.dice) for p in ellos) else que      # la tabla de un surfista no es de obra


def _fuera(w, i):
    """Si de esa casa se habla desde fuera: «una casa de adobe con un perro en la puerta», «sale de su casa». En ella, dentro de ella o por ella, se está dentro."""
    return w[i] == "casa" and not {"en", "dentro", "por", "interior", "entra", "entran"} & set(w[max(0, i - 3):i])


def _cuantas(que, R, ellos, w):
    """Cuántas de esas tienen ya otros, si la que se nombra es una más: «una pelota», y no «la pelota»."""
    return len({x for p in R.p if p not in ellos for x in _cosas_de(p) if re.sub(r" \d+$", "", x) == que}) if {"un", "una", "otro", "otra", "su", "sus"} & set(w) else 0


def _echa(ellos, que, modo, lleno, cosas, R, w):
    """Esa cosa, a las manos de cada uno desde el principio. `w`: las palabras con que se nombra."""
    que = _la_suya(que, ellos); ya = _cuantas(que, R, ellos, w)
    for i, p in enumerate(ellos):
        mia = f"{que} {ya + i + 1}" if ya + i else que         # cada uno, la suya
        if any((x["que"] if isinstance(x, dict) else x) == mia for x in p.lleva): continue
        su = {**({"modo": modo} if modo else {}), **({"lleno": lleno} if lleno else {})}; p.lleva.append({"que": mia, **su} if su else mia); p.suya = mia
    if que in cosas: cosas.remove(que)
    cosas.append(que)


def _entre(c, R, w, ve, quien, pide=("a", "al", "hacia", "con")):
    """A quién: «a su padre», «al anciano», «a una mujer con sombrero». La persona, nueva o de las que ya salen; None si no lo dice."""
    for i, x in enumerate(c.w):
        if x == "|" and i > 9: break
        if x in pide:
            j = i + 1; art = c.w[j] if j < len(c.w) else ""; k = j + (art in EMPIEZA and x not in ("al",)); nu = c.w[k] if k < len(c.w) else ""
            if not nu or not (_es_gente((c.crudo[k], nu))): continue
            b = k + 1
            while b < len(c.w) and c.w[b] not in SEPARA | {"en", "a", "al", "junto", "para", "por", "bajo", "hacia", "mientras"}: b += 1
            dice = " ".join(c.crudo[j:b]); ve(c.desde + i, c.desde + b); return R.de(("el " if x == "al" else "") + dice)[0], i, b
    return None


def _de_manos(c):
    """Lo que alguien hace con las manos: la cosa, a quién y dónde, y a su orden de manejo.py."""
    ellos, cosas, S, ve = c.ellos, c.cosas, c.S, c.ve; q = _cosa(c.w, c.crudo); a = _entre(c, c.R, c.W, ve, ellos, ("a", "al")) if c.verbo in ("da", "ensena") else None; tt = " " + " ".join(c.w) + " "; cabe = lambda n: "dentro" in AG.COSAS.get(n, {})
    con = next(((v[0], v[3], v[4]) for v in _lleva(c.w)), None)
    if c.verbo == "lleva" and (not q or q[0] not in AG.COSAS) and (x := re.search(r" en (?:un |una |el |la |su )?(\w+(?: \w+)?) ", tt)) and AG.busca(x[1]): _echa(ellos, AG.busca(x[1]), None, 1.0, cosas, c.R, ()); ve(c.desde, c.hasta); [p.hace.append({"verbo": "camina", "metros": 4.5, "sigue": True}) for p in ellos if not p.hace]; return      # «lleva la tierra en una carretilla»
    if c.verbo in ("lleva", "coge") and not q and (a_ := _entre(c, c.R, c.W, ve, ellos, ("a", "al"))): c.avisos.append(f"«{c.forma} a {a_[0].dice}»: llevar a alguien en brazos todavía no se sabe hacer; van juntos, andando"); c.pend.append(("trabajo", "llevar a alguien en brazos")); [ve(i, i + 1) for i in range(c.desde, c.hasta) if c.W[i] in ("brazos", "hombros", "cuestas")]; [setattr(p, "anda", True) for p in [*ellos, a_[0]]]; return
    if c.verbo == "vacia" and c.forma.startswith(("rieg", "reg")) and not any(cabe(k) for k in ([con[0]] if con else [ellos[0].suya, *cosas]) if k):      # regar: con lo que diga; si no lo dice, con un cubo
        if con: _echa(ellos, con[0], None, 0.0, cosas, c.R, ()); ve(c.desde, c.hasta); c.avisos.append(f"«{c.forma}» con «{con[0]}»: todavía no sé hacer eso; sale con ello en la mano, y no lo hace"); c.pend.append(("trabajo", f"{c.forma} con {con[0]}")); return
        _echa(ellos, "cubo", None, 1.0, cosas, c.R, ())
    if c.verbo in ("llena", "vacia") and (not q or not cabe(q[0])):      # «saca agua del río con un cubo», «riega un árbol»: el cubo es con lo que lo hace; lo otro, dónde lo echa
        de = con or next(((k, 0, 0) for k in [ellos[0].suya, *reversed(cosas)] if k and cabe(k)), None); en = q[0] if q and c.verbo == "vacia" and (not de or q[0] != de[0]) else None
        if de: en and ve(c.desde + q[1], c.desde + q[2]); q = de
        if de and c.verbo == "vacia":                          # si nadie lo ha llenado antes, viene lleno
            for p in ellos: p.lleva = [{**(x if isinstance(x, dict) else {"que": x}), "lleno": 1.0} if (x["que"] if isinstance(x, dict) else x) == de[0] and not any("llena" in h for h in p.hace if isinstance(h, dict)) else x for x in p.lleva]
    else: en = None
    if q and a and q[1] >= a[1]: q = _cosa(c.w[:a[1]], c.crudo[:a[1]])
    que = _la_suya(q[0] if q else ellos[0].suya or (cosas[-1] if cosas else None), ellos)
    if q and q[2]: ve(c.desde + q[1], c.desde + q[2] + (2 if c.w[q[2]:q[2] + 1] == ["de"] and c.w[q[2] + 1:q[2] + 2] and c.w[q[2] + 1] not in VACIAS | EMPIEZA else 0))
    if que is None and c.verbo in ("bebe", "lee") and not re.search(r" (?:del|de la|en el|en la) ", tt): que = "vaso" if c.verbo == "bebe" else "libro"; [ve(c.desde + i, c.desde + i + 1) for i, x in enumerate(c.w) if x in BEBIDAS]      # «bebe agua», «lee en silencio»
    if que is None: c.avisos.append(f"«{c.forma}»: no dice qué; eso no se hace"); return
    if c.verbo in ("lee", "bebe") and (en_ := _asiento(c)).get("sienta", "suelo") != "suelo": [p.hace.insert(0, {**en_, "ya": True}) for p in ellos if not any("sienta" in str(h) for h in p.hace)]      # «lee un libro en un banco»
    if que not in cosas and que not in AG.COSAS: c.pend.append(("objeto", que))
    if que in cosas: cosas.remove(que)
    cosas.append(que); m = next((k for k in COMO if f" {k} " in tt), None); modo = COMO.get(m); m and ve(*_donde(c.W, m, c.desde, c.hasta))
    if c.verbo in ("deja", "vacia") and (x := re.search(r" (?:lado|junto|cerca|delante|pies|frente) ", tt)): _entre(c, c.R, c.W, ve, ellos, ("a", "al", "de", "del"))      # «al lado de Regi»: que esté
    if q and len(ellos) > 2 and c.verbo in ("coge", "lleva", "deja") and not c.w[q[1]].endswith("s") and AG.entre_dos(que):
        for p in ellos[2:]: p.mira = p.mira or ellos[0].id; p.anda = p.anda or c.verbo == "lleva"
        ellos = ellos[:2]
    si = _sitio(c.w[q[2] if q else 0:], [p for p in c.R.p if p not in ellos], [x for x in cosas if x != que]); si and ve(*_donde(c.W, si[1], c.desde, c.hasta)); dos = len(ellos) == 2 and c.verbo in ("coge", "lleva", "deja") and (AG.entre_dos(que) or bool(re.search(r" (?:entre (?:los|las|ambos|ambas) ?(?:dos)?|juntos|juntas) ", tt))); hacia = si and re.search(rf" (?:hasta|a|al|hacia) (?:el |la |su )?{si[1]} ", tt)
    if si and c.verbo in ("coge", "bebe", "ensena", "da") and si[0] in ("muelle", "agua") and re.search(rf" (?:en|sobre|desde) (?:el |la )?{si[1]} ", tt) and not any(p.hace for p in ellos): [setattr(p, "en", si[0]) for p in ellos]
    ya = _cuantas(que, c.R, ellos, c.w[max(0, q[1] - 2):q[1]]) if q and c.verbo in ("coge", "lleva", "llena") else 0
    if ya: que = f"{que} {ya + 1}"
    for i, p in enumerate(ellos):
        su = {"modo": modo} if modo else {}; mia = f"{que[:que.rindex(' ')]} {ya + i + 1}" if ya and i and not dos else que if i == 0 or dos or c.verbo not in ("coge", "llena", "lleva") and p.suya is None else p.suya if c.pro and p.suya else f"{que} {i + 1}"; p.suya = mia; tiene = any((x["que"] if isinstance(x, dict) else x) == mia for x in p.lleva) or any(mia in (h.get("coge"), h.get("llena"), h.get("da")) for h in p.hace if isinstance(h, dict))
        if c.verbo == "lleva":
            if dos and not c.gerundio:                         # si ya lo han cogido, van con ello; si no, el plano empieza con ellos llevándolo
                if i == 0: p.hace.extend([*([{"coge": que, "con": ellos[1].id, "ya": True, **({"a": si[0]} if si else {})}] if not tiene else [{"camina": si[0]}] if si else []), *([{"deja": que}] if hacia else [{"verbo": "camina", "metros": 4.5, "sigue": True}] if not si else [])])
                continue
            if not tiene: p.lleva.append({"que": mia, **su} if su else mia)
            if si and not c.gerundio and si[0] != "agua": p.hace.append({"camina": si[0]}); hacia and p.hace.append({"deja": mia})
            elif not c.gerundio: p.anda = True
        elif c.verbo == "deja" and dos:                        # la traen entre los dos, si no la habían cogido, y la dejan entre los dos
            i or p.hace.extend([*([{"coge": que, "con": ellos[1].id, "ya": True}] if not tiene else []), *([{"camina": si[0]}] if si and si[0] not in SITIOS and not tiene else []), {"deja": que, **({"en": si[0]} if si and si[0] != "agua" else {})}])
        elif c.verbo == "cambia": tiene or p.lleva.append(mia); p.hace.append({"cambia": mia}); [ve(j, j + 1) for j in range(c.desde, c.hasta) if c.W[j] in ("mano", "otra")]      # «se la cambia de mano»: si nadie ha dicho que la coja, ya la lleva
        elif c.verbo == "coge": (not dos or i == 0) and p.hace.append({"coge": mia, **su, **({"con": ellos[1].id} if dos else {})})
        elif c.verbo == "llena": p.hace.append({"llena": mia, **({"en": "agua"} if S["mar"] or S["agua"] else {})})
        elif c.verbo == "da" and not a and len(ellos) == 2 and "se" in c.pro: i or (tiene or p.lleva.append(mia), p.hace.append({"da": mia, "a": ellos[1].id}))      # «se pasan una caja»: de uno al otro
        elif c.verbo in ("da", "ensena"): p.hace.append({c.verbo: mia, **({"a": a[0].id} if a else {})})
        elif c.verbo == "lanza": i or (c.avisos.append(f"«{c.forma}»: lanzar cosas todavía no se sabe hacer; la deja" + (f" en «{si[1]}»" if si else "")), c.pend.append(("trabajo", f"lanzar {que}"))); p.hace.append({"deja": mia, **({"en": si[0]} if si and si[0] != "agua" else {})})
        else: p.hace.append({c.verbo: mia, **({"en": en or si[0]} if en or si and si[0] != "agua" else {})})
    if c.verbo == "llena" and que in AG.COSAS and not cabe(que): c.avisos.append(f"«{que}» no se puede llenar")


def _asiento(c):
    """En qué se sienta, según lo que venga detrás del verbo: los campos de una orden de asientos.py. {} si no lo dice."""
    w = c.w; q = {}; ve = lambda a, b: c.ve(c.desde + a, c.desde + b); corta = lambda i: next((j for j in range(i, len(w)) if w[j] in SEPARA | {"en", "a", "al", "con", "junto", "para", "por", "bajo", "hacia", "mientras", "frente", "cerca", "sobre", "que"}), len(w))
    if (i := next((i for i in range(len(w) - 1) if w[i] == "alrededor" or w[i:i + 2] == ["torno", "a"]), None)) is not None:
        b = corta(i + 2); que = [x for x in w[i + 1:b] if x not in VACIAS | EMPIEZA | {"de", "del", "a"}]
        if que and not _es_gente((que[0], que[0])): q["alrededor"] = " ".join(que[:1]) if TP.mide(que[0]) else " ".join(que); ve(i - (w[i] == "torno"), i + 1); TP.mide(que[0]) or ve(i + 1, b)
    for i, x in enumerate(w):
        if x not in ("en", "sobre", "a", "al", "ante", "del", "de") or x in ("del", "de") and not (i and w[i - 1] in ("borde", "filo", "encima") or i == 0 and re.match(r"(?:levant|incorpor|alz)", c.forma)): continue
        b = corta(i + 1); d = " ".join(w[i + 1:b]); k = AS.busca(d)
        if AS.a_la_mesa(d) and not k: q |= {"sienta": "silla", "mesa": next(p for p in w[i + 1:b] if AS.a_la_mesa(p))}; break
        if k:
            m = next((j for j in range(i + 1, b) if AS.busca(w[j])), i + 1); suyo = w[m] if AS.busca(w[m]) == k and not (TP.mide(w[m]) and TP.mide(w[m])[3] != "asiento" and not AS.ASIENTOS[k].get("modelo") and k != singular(w[m])) else k; q["sienta"] = singular(suyo) if suyo != k else k
            if k in EN_EL_CAMPO or not _es_cosa(w[m]) or AS.busca(w[m]) != k: ve(i, m + 1); AS.busca(w[m]) != k and ve(i, min(b, m + 3))      # una roca donde uno se sienta es suya, y no el sitio
            break
        if AS.en_el_suelo(d): q["sienta"] = "suelo"; [ve(j, j + 1) for j in range(i, b) if w[j] in ("suelo", "piso")]; break
        n = next((p for p in w[i + 1:b] if p not in VACIAS | EMPIEZA), None)
        if n and x in ("en", "sobre") and AS.ficha(singular(n)) and not _persona(n): q["sienta"] = singular(n); ve(i, b); break
    return {"sienta": "suelo", **q} if "alrededor" in q else q


BEBIDAS = set("agua cafe te chocolate leche vino cerveza jugo zumo limonada refresco gaseosa mate infusion caldo ron".split())
EN_EL_CAMPO = {"roca", "tronco", "gradas", "murete"}         # asientos que, dichos en otra frase, serían parte del sitio


def _se_sienta(c, ellos, v):
    """La orden de sentarse. «Sentado» ya lo está cuando empieza; «se sienta», no. Con «junto a una mujer en una banca», ella también."""
    q = _asiento(c); ya = bool(re.search(r"\bsentad", c.forma)) or v == "espera"; o = {"sienta": q.get("sienta", ""), **q, **({"ya": True} if ya else {})} if q or ya else "sienta"
    if v == "espera" and re.match(r"(?:se )?(?:levant|incorpor|alz)", c.forma): o["se_levanta"] = True
    if not q and (suya := next((x for x in [*(h.get("coge") for p in ellos for h in reversed(p.hace) if isinstance(h, dict)), *(x["que"] if isinstance(x, dict) else x for p in ellos for x in p.lleva)] if x and AS.busca(x)), None)): o = {"sienta": suya}      # «coge una silla y se sienta»
    if ya and re.search(r"\bsentad[oa]s", c.forma) and len(ellos) == 1 and len(c.R.p) > 1 and not c.sujeto.strip(" ,"): ellos = c.R.p      # «le cuenta un cuento a su nieta sentados en el sofá»: los dos
    a = _entre(c, c.R, c.W, c.ve, ellos, ("a", "al", "de", "del", "con")) if re.search(r" (?:junto|lado|frente|con|cerca) ", " " + " ".join(c.w) + " ") else None
    if a and a[0] not in ellos and not a[0].hace and not a[0].trabajo: a[0].hace.append({**(o if isinstance(o, dict) else {"sienta": ""}), "ya": True})
    for p in ellos:
        antes = p.hace[-1] if p.hace and isinstance(p.hace[-1], dict) else {}; va = next((x for x in antes if x in MV.VELOCIDAD), None); a_ese = va and isinstance(antes[va], str) and AS.busca(antes[va]) == AS.busca(q.get("sienta") or antes[va])
        if not ya and (a_ese or antes.get("verbo") in MV.VELOCIDAD and antes.get("sigue")): p.hace.pop(); s = dict(o) if isinstance(o, dict) else {"sienta": antes[va] if a_ese else ""}; p.hace.append({**s, "lejos": True})      # «camina hasta una banca y se sienta»: es el mismo paseo
        elif ya and any(isinstance(h, dict) and "sienta" in h for h in p.hace): continue
        else: p.hace.insert(0, dict(o)) if ya and not o.get("se_levanta") and not any("sienta" in str(h) for h in p.hace) else p.hace.append(dict(o) if isinstance(o, dict) else o)


def _de_pies(c):
    """Por dónde va alguien, y cómo de deprisa; o dónde está, si solo está."""
    ellos, S, ve, v = c.ellos, c.S, c.ve, c.verbo; tt = " " + " ".join(c.w) + " "; suyo = {x["que"] if isinstance(x, dict) else x for p in ellos for x in p.lleva}; si = _sitio(c.w, [p for p in c.R.p if p not in ellos], [x for x in c.cosas if x not in suyo and re.search(r" (?:a|al|hacia|hasta|a por|por) (?:el |la |los |las |su |una? )?" + x + " ", tt)]); si and ve(*_donde(c.W, si[1], c.desde, c.hasta)); hay = S["mar"] or S["agua"]; en = lambda q: [setattr(p, "en", p.en or q) for p in ellos if not p.hace]; pro = {"la", "lo", "los", "las"} & set(c.pro)
    como = v
    if isinstance(S["agua"], dict) and S["agua"].get("puente"):
        if (v in MV.VELOCIDAD or v == "va") and re.search(r" (?:por|sobre) (?:\w+ ){0,2}?(?:puente|puentecito|pasarela) ", tt): v = "cruza"      # «camina por un puente»
        elif v in ESTADOS_ and re.search(r" (?:en|sobre|desde) (?:\w+ ){0,2}?(?:puente|puentecito|pasarela) ", tt): en("puente")
    if v in ESTADOS_ and si and si[0] in ("muelle", "agua", "orilla", "barca", "punta del muelle") and re.search(rf" (?:en|sobre|desde|junto a|junto|al borde de) (?:el |la |del |al )*{si[1]} ", tt): en(si[0])
    if v == "mira":
        q = _cosa(c.w, c.crudo)
        if q and q[0] not in AG.COSAS and TP.en_la_mano(q[0]) and max(TP.mide(q[0])[:3]) < 0.6: _echa(ellos, q[0], None, 0.0, c.cosas, c.R, c.w[:q[2]]); ve(c.desde + q[1], c.desde + q[2]); return      # «mira un mapa»: lo tiene en la mano
        a = _entre(c, c.R, c.W, ve, ellos, ("a", "al", "hacia")); x = a[0].id if a else next((q.id for q in reversed(c.R.p) if q not in ellos), None) if pro else None; barca = S["mar"] and S["mar"].get("barcas") and pro
        for p in ellos: p.mira = x or (si[1] if si and si[1] in COSTA else si[0] if si else "barca" if barca else p.mira)      # a alguien; o al mar, a la barca, al río
        return
    if c.gerundio and v in MV.VELOCIDAD and not c.sujeto.strip(" ,") and all(p.hace and isinstance(p.hace[-1], dict) and p.hace[-1].get("sigue") for p in ellos): [p.hace.pop() for p in ellos]      # «va corriendo por la calle»: va como y por donde dice lo segundo
    elif c.gerundio and v in MV.VELOCIDAD and ellos[0].hace and isinstance(ellos[0].hace[-1], dict) and next(iter(ellos[0].hace[-1])) in ("cruza", "camina", "deprisa", "pasea"):      # «cruza el río corriendo»: es cómo lo cruza
        for p in ellos: k, x = next(iter(p.hace[-1].items())); p.hace[-1] = {v: ("otra acera" if x == "calle" else "otra orilla") if k == "cruza" else x, **{q: y for q, y in p.hace[-1].items() if q != k}}
        return
    va = como if como in ("corre", "trota", "esprinta", "pasea") else "deprisa" if c.ritmo and c.ritmo >= 1.25 else "pasea" if c.ritmo and c.ritmo <= 0.85 else "camina"; agua = S["agua"] if isinstance(S["agua"], dict) else {}; hondo = {"hasta": c.hondo} if c.hondo else {}
    if v == "gira":                                            # hacia alguien, se le mira. Si es lo primero que hace, estaba de espaldas; y si no, lo está ahora: se vuelve hacia la cámara, salvo que sea hacia el agua, que está al fondo
        a = _entre(c, c.R, c.W, ve, ellos, ("a", "hacia"))
        for p in ellos:
            if a or si and si[0] not in SITIOS: p.mira = a[0].id if a else si[0]; continue
            p.giro = p.giro if p.hace else 20.0 if si else 160.0; p.hace.append({"verbo": "gira", "grados": 180.0 if p.hace else 160.0})
        return
    if v == "sienta" or v == "espera" and any(AS.busca(" ".join(c.w[i + 1:i + 5])) for i, x in enumerate(c.w) if x in ("en", "sobre") or x in ("de", "del") and i == 0) and "parad" not in c.forma: return _se_sienta(c, ellos, v)
    if v in ("salta", "agacha", "espera"): o = v; v == "salta" and agua.get("tipo") == "charco" and en("agua")
    elif v == "cruza": o = {"cruza" if va == "camina" else va: agua["tipo"] if va == "camina" else "otra orilla"} if A.AGUAS.get(agua.get("tipo"), {}).get("clase") == "corre" else {"cruza" if va == "camina" else va: "calle" if va == "camina" else "otra acera"} if _hay(c.t, *CALLES) else {"verbo": va, "metros": 5.0}
    elif v == "entra" and hay and (si is None or si[0] in ("agua", "orilla")): o = {va: "agua", **hondo}
    elif v == "vuelve" and not si and ellos[0].hace: o = {va: "donde estaba"}
    elif v == "sale" and hay: o = {va: "orilla"}; [setattr(p, "en", "agua") for p in ellos if not p.hace]
    elif si and si[0] == "por el muelle": o = {va: "punta del muelle"}; en("principio del muelle")
    elif si: o = {va: si[0], **(hondo if si[0] == "agua" else {})}
    else: o = {"verbo": va, **(c.mas or {"metros": 4.5, "sigue": True})}
    for p in ellos:
        if o != "espera" or not p.hace: p.hace.append(dict(o) if isinstance(o, dict) else o)


def _empieza(t):
    """Si un trozo empieza por un verbo, y si es de los de ir de un sitio a otro: (hay, anda)."""
    w = [x for x in llano(t).split() if x != "|"]; w = w[1:] if w[:1] and w[0] in CLITICOS | {"que"} else w; v = next((x[2] for x in _verbos(" ".join(w[:6]), w[:6]) if x[0] == 0), None); return v is not None, bool(v) and (v.get("pies") in MV.VELOCIDAD or v.get("pies") in ("cruza", "entra", "sale", "vuelve", "va", "acerca"))


DE_CASA = {"mesa", "escritorio", "sofa", "sillon", "butaca", "poltrona", "cama", "piano"}      # en lo que solo se sienta uno bajo techo, si nadie dice otra cosa


def _en_casa(S):
    """Si no se dice dónde pasa y alguien se sienta a la mesa, en un sofá o en una cama, es en una casa."""
    dice = {x for p in S["personas"] for o in p.hace if isinstance(o, dict) and "sienta" in o for k in ("sienta", "mesa") for x in llano(str(o.get(k) or "")).split()}
    return bool(dice & DE_CASA) and not (S["agua"] or S["mar"] or {"condicion", "suelo"} & set(S["clima"]))


def escena(J, avisos, nombres=()):
    """Un JSON de `escena.py` que trae `indicacion`, con lo que falta para montarlo. Lo que el JSON ya dice se queda como está."""
    dice = J.get("indicacion")
    if not dice: return J
    dicho, dice = dice, _entre_varios(str(dice)); dice, muchos, sabe = GT.dicho(dice, _persona, _empieza); sabe and avisos.append(sabe)      # la multitud, aparte: el resto de la frase habla de los demás
    if muchos: J = {**J, "multitud": {**muchos, **(J.get("multitud") if isinstance(J.get("multitud"), dict) else {})}}
    av = []; S = lee(dice, nombres, av); solo_tierra = all(c.clase in ("tierra", "nada") for c in S["C"]) and not S.get("maquinas") and len({p.trabajo["indicacion"] for p in S["personas"] if p.trabajo}) < 2; tierra = any(c.clase == "tierra" for c in S["C"]); E = J.get("escenario") if isinstance(J.get("escenario"), dict) else {}
    if S["sitio"] and not {"tipo", "descripcion"} & E.keys(): J = {**J, "escenario": {**E, "descripcion": S["sitio"]}}; E = J["escenario"]      # el sitio que cuente la frase, si el JSON no trae el suyo
    if muchos and not S["personas"] and not J.get("personajes"): J["personajes"] = [{"personaje_id": "gente", "cantidad": GT.SUELTOS, "descripcion": muchos.get("descripcion") or ["mujer", "hombre"]}]      # si solo se habla de ella, unos cuantos que se vean de cerca y se muevan
    nada = not muchos and not any(S.get(k) for k in ("C", "personas", "mar", "agua", "sitio", "objetos", "escenario", "lugar", "clima")); no = {*S["raro"], *(TR.raros(dice) if solo_tierra and tierra else ())}
    if S["objetos"]: J = {**J, "objetos": [*(J.get("objetos") or []), *S["objetos"]]}
    if nada or solo_tierra and tierra or S.get("maquinas") and not S["personas"]:      # solo mover tierra, o nada que se reconozca: lo lleva trabajos.py, que además dice qué sabe hacer
        p = S["personas"][0] if len(S["personas"]) == 1 else None; coge = p and p.trabajo and any(c.clase == "nada" for c in S["C"]); J = TR.escena({**J, "indicacion": p.trabajo["indicacion"] + (f" con {p.trabajo['herramienta']}" if "herramienta" in p.trabajo else "") if coge else _sin(dice, no) if no else dice}, avisos, nombres); J["indicacion"] = dicho      # «coge el pico y abre una zanja»; y lo que no es del trabajo, fuera de él
        if S["raro"] and (not nada or not tierra): avisos.append(f"de la indicación no entiendo «{'», «'.join(dict.fromkeys(S['raro']))}»; sale sin eso")
        if tierra or S.get("maquinas"): _con_agua(J, S)
        return J
    avisos += av; J["escenario"] = E; J.setdefault("superficie", {}); J.setdefault("salida", {}); cl = E.setdefault("clima", {}); [cl.setdefault(k, x) for k, x in S["clima"].items()]; _con_agua(J, S)
    if S["mar"] or any(p.sobre and EQ.busca(p.sobre)[1]["sobre"] == "ola" for p in S["personas"]): "descripcion" in E or E.setdefault("tipo", "vacio")      # junto al mar no hay más que lo que se diga
    if "tipo" not in E and (e := S["escenario"] or "descripcion" not in E and LUGARES.get(S["lugar"], {}).get("escenario")): E["tipo"] = e
    suya = [q["tipo"] for q in ([S["agua"]] if isinstance(S["agua"], dict) else S["agua"] or [])]; "descripcion" in E or E.setdefault("tipo", "calle" if not S["personas"] and set(suya) & {"tuberia", "chorro", "charco"} else "interior" if _en_casa(S) else "campo"); J["salida"].setdefault("resolucion", "1080x1920")
    if S.get("segundos"): J["salida"].setdefault("duracion_segundos", S["segundos"])
    elif not S["personas"]: J["salida"].setdefault("duracion_segundos", 9)
    if S.get("maquinas"): J["maquinas"] = J.get("maquinas") or S["maquinas"]
    solo = lambda p: len(_en_orden(p)[0]) == 1 and isinstance(p.hace[0], dict) and {"verbo", "metros"} <= p.hace[0].keys() and p.hace[0]["verbo"] in MV.VELOCIDAD and p.hace[0]["metros"] > 4 and not (p.trabajo or p.lleva or p.en or p.sobre); nada = lambda p: not (p.hace or p.trabajo or p.lleva or p.en or p.sobre)
    andan = [p for p in S["personas"] if solo(p)] if all(solo(p) or nada(p) for p in S["personas"]) and not S["agua"] and not S["mar"] else []      # si en la escena solo se anda, se anda todo el plano y no cuatro pasos
    def ficha(p):                                              # alguien de quien solo habla la frase
        p.hace, p.gestos, caras = _en_orden(p)
        q = {"personaje_id": p.id, "descripcion": p.dice, **({"recurrente": False} if p.nucleo and _persona(p.nucleo) else {})}      # «un hombre» no es el «hombre» de otra escena: aquí no se le ha puesto nombre
        if p.trabajo: q["trabajo"] = {"con": p.trabajo["_con"]} if "_con" in p.trabajo else dict(p.trabajo); (p.hace or p.lleva) and avisos.append(f"{p.id}: mientras trabaja la tierra tiene las manos ocupadas; lo demás que dice de él se queda fuera")
        else:
            if any(x is p for x in andan): q["animacion"] = p.hace[0]["verbo"]
            elif p.hace: q["hace"] = p.hace
            if p.lleva: q["lleva"] = p.lleva if len(p.lleva) > 1 else p.lleva[0]
        if p.animo: q["animo" if not p.trabajo else "actuacion"] = p.animo
        if p.mira: q["mira"] = p.mira
        if p.giro: q["rotacion_z"] = p.giro
        if caras: q["expresion"] = caras
        if p.sobre: q["sobre"] = p.sobre
        if p.gestos: q["gestos"] = _a_ratos(p.gestos)
        if p.en: q["en"] = p.en
        return q
    de = {}
    if not J.get("personajes") and S["personas"]: J["personajes"] = [ficha(p) for p in S["personas"]]
    elif J.get("personajes") and S["personas"]:                # la gente la pone el JSON; lo que hace, la frase: a cada uno, lo suyo
        pares = _casa(S["personas"], [q for q in J["personajes"] if isinstance(q, dict)]); de = {p.id: q.get("personaje_id") for p, q in pares}; cambia = lambda h: {k: de.get(v, v) if isinstance(v, str) and k in ("a", "con", "camina", "corre", "pasea", "deprisa") else v for k, v in h.items()} if isinstance(h, dict) else h
        for p, q in pares:
            p.hace, p.gestos, caras = _en_orden(p); caras and q.setdefault("expresion", caras)
            if not {"hace", "lleva", "trabajo", "ordenes", "animacion"} & q.keys():
                if p.trabajo: q["trabajo"] = {"con": de.get(p.trabajo["_con"], p.trabajo["_con"])} if "_con" in p.trabajo else dict(p.trabajo)
                if p.hace and not p.trabajo: q["hace"] = [cambia(h) for h in p.hace]
                if p.lleva and not p.trabajo: q["lleva"] = p.lleva if len(p.lleva) > 1 else p.lleva[0]
            if p.animo: q.setdefault("animo", p.animo)
            if p.mira: q.setdefault("mira", de.get(p.mira, p.mira))
            if p.sobre: q.setdefault("sobre", p.sobre)
            if p.gestos: q.setdefault("gestos", _a_ratos(p.gestos))
            if p.en: q.setdefault("en", p.en)
            if getattr(p, "charla", False): q["_charla"] = True
        for p in [p for p in S["personas"] if not any(p is x for x, _ in pares) and not (p.trabajo and "_con" in p.trabajo)]:      # y a quien solo nombra la frase, se le añade: «se lo da a su padre»
            q = ficha(p); q.update({k: [cambia(h) for h in q[k]] for k in ("hace",) if k in q}); J["personajes"].append(q); avisos.append(f"«{p.dice}» no está en «personajes»; sale como lo dice la frase")
    if S.get("turnos"):                                        # hablan: uno, y luego el otro
        quien = [de.get(i, i) for i in S["turnos"]]; J.setdefault("acto", {}).setdefault("turnos", [[round(2.6 * k, 1), quien[k % len(quien)]] for k in range(int(np.ceil(float(J["salida"].get("duracion_segundos") or 8) / 2.6)))])
        for y in J["personajes"]:
            if isinstance(y, dict) and y.get("personaje_id") in quien: y.setdefault("gestos", [["explica", s + 0.3, 2.0] for s, q in J["acto"]["turnos"] if q == y["personaje_id"]])
    J["_pendientes"] = S["pendientes"]; return J


def _casa(dichos, puestos):
    """A quién de los que pone el JSON le toca lo que la frase dice de cada uno: al que se llama igual; si no, al que más se le parece (una niña, un señor mayor); y si da lo mismo, por orden. [(el de la frase, el del JSON)…]."""
    import reparto as RP
    def es(t, q={}): f = RP.frase(t, [], "x"); r = {**(f.get("rasgos") or {}), **(q.get("rasgos") if isinstance(q.get("rasgos"), dict) else {})}; return q.get("sexo") or f.get("sexo"), r.get("edad")
    def como(p, q):
        if llano(p.id) == llano(str(q.get("personaje_id") or "")): return 99
        (s, e), (z, f) = es(p.dice), es(str(q.get("descripcion") or q.get("prompt") or q.get("aspecto") or q.get("personaje_id") or ""), q); return (0 if not s or not z else 2 if s == z else -6) + (0 if not isinstance(e, (int, float)) or not isinstance(f, (int, float)) else 2 - min(8, abs(e - f) / 6))
    todos = sorted(((-como(p, q), abs(i - j), i, j) for i, p in enumerate(dichos) for j, q in enumerate(puestos))); r = {}
    for _, _, i, j in todos:
        if i not in r and j not in r.values(): r[i] = j
    return [(dichos[i], puestos[r[i]]) for i in sorted(r)]


def _a_ratos(g): return [[x, round(0.5 + 2.6 * i, 1), 2.2] for i, x in enumerate(g)]      # un gesto detrás de otro


def _en_orden(p):
    """Lo que hace, con cada gesto y cada cara en su sitio: «da unos pasos y saluda», primero lo uno y luego lo otro; «camina y saluda» o «saluda caminando», a la vez. Devuelve las órdenes, los gestos que van mientras tanto y las caras."""
    hace, a_la_vez = [], []; abierta = lambda o: isinstance(o, dict) and (o.get("sigue") or any(str(x).startswith("por ") for x in o.values()))
    for i in range(len(p.hace) + 1):
        for g, j in p.gestos:
            if i == (len(p.hace) if j is None else j): (a_la_vez if j is None or not p.hace or i and abierta(p.hace[i - 1]) or not i and g not in ("saluda", "celebra") else hace).append(g)
        hace += p.hace[i:i + 1]
    return hace, [g for g in a_la_vez if isinstance(g, str)], [[0, "neutro"], *([round(0.6 + 2.6 * i, 1), g["cara"]] for i, g in enumerate(g for g in a_la_vez if not isinstance(g, str)))][:9 if any(not isinstance(g, str) for g in a_la_vez) else 0]


def _con_agua(J, S):
    """El agua de la frase, si el JSON no trae la suya."""
    if J.get("mar") or J.get("agua"): return
    if S["mar"]: J["mar"] = S["mar"]
    if S["agua"]: J["agua"] = S["agua"]


if __name__ == "__main__":
    import json
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2: sys.exit(__doc__)
    av = []; J = escena({"indicacion": " ".join(sys.argv[1:])}, av, ("Key", "Regi")); print(json.dumps(J, ensure_ascii=False, indent=1)); [print("aviso:", x) for x in av]
