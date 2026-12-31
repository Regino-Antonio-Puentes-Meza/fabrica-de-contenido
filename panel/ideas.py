"""El generador de ideas: se elige un nicho y Claude propone una idea de short ya redactada, con la receta de la historia de
`formato/BIBLIA.md` (§ 3.1, la historia que vale, y § 3.2, el gancho). Se lee de ahí en cada llamada: si cambia la biblia,
cambia el generador.

Una llamada corta al CLI (`claude -p`), sin herramientas (menos «Actualidad» y «Tendencias virales», que buscan en internet), sin MCP y sin guardar la sesión, en una carpeta vacía (que no cargue
ningún CLAUDE.md), con la cuenta y el modelo que usa el panel. Lo que cuesta se apunta en `datos/ideas.jsonl`.

**Que no se repitan** (el dueño, 21-11-2026: de unos veinte vídeos de prueba, dos contaban el mismo cohete, con el mismo
guion casi frase a frase). La receta no se toca (es el formato que funciona); lo que cambia es de dónde sale la historia:

- **Barajas, no dados.** El tema del nicho, el empujón y el nicho de «sorpresa» salen de barajas que se guardan en
  `datos/ideas-barajas.json`: pasan todas las cartas antes de que se repita ninguna. Con dados, en doce ideas de un nicho de
  ocho temas el mismo tema salía cinco veces.
- **Seis candidatas y un número.** Sin herramientas y con el mismo encargo, el modelo propone casi siempre la primera historia
  que le viene a la cabeza (medido ese día: doce ideas de «Espacio» pedidas por separado dieron ocho historias; una salió
  tres veces). Ahora apunta seis candidatas distintas y desarrolla la que le toca por número, que también sale de una baraja.
- **Memoria.** Cada idea se guarda con su ficha (protagonista, suceso y mecanismo) en `datos/ideas.jsonl`, y con los vídeos
  que hay (y los de la papelera) forma la lista de «ya hechas» que lee el modelo. Además se comprueba aquí, sin modelo: si
  la idea nueva lleva el mismo protagonista o el mismo suceso que una anterior, se pide otra (una vez).

**Si hay algo escrito en la caja, manda eso** (el dueño, 30-12-2026): la idea sale de ese texto y la categoría elegida solo dice
con qué mirada se cuenta. Entonces no se saca tema ni empujón de las barajas. Con la caja vacía, sale de la categoría.
"""
from __future__ import annotations

import json
import random
import re
import subprocess
import tempfile
import threading
import time
import unicodedata
from pathlib import Path

from nucleo import DATOS, IDIOMAS, MODELOS, RAIZ, SIN_VENTANA, VIDEOS, apunta_linea, escribe_json, lee_json, lineas_json

BIBLIA = RAIZ / "formato" / "BIBLIA.md"
REGISTRO = DATOS / "ideas.jsonl"
BARAJAS = DATOS / "ideas-barajas.json"
SEGUNDOS = 180                    # lo que se espera a una respuesta (lo normal son de 30 a 60 s; alguna se va a más de 2 min)
SEGUNDOS_RED = 270                # la misma espera cuando además busca en internet
TOPE_TOTAL = 285                  # con el segundo intento incluido: el proxy del panel corta una petición a los 300 s
CANDIDATAS = 6                    # las que apunta el modelo antes de desarrollar una
TOPE_TEXTO = 3000                 # lo que se lee de lo escrito en la caja

# clave → (nombre, emoji, de qué va, lo que se lleva quien lo ve, temas entre los que se reparte)
# El formato es siempre el mismo (una historia real con un giro: es lo que funciona), pero cada nicho es un canal distinto: la
# historia es el vehículo y lo que cuenta es lo que el espectador se lleva. Sin eso, «Dinero» daba cualquier anécdota en la
# que hubiera dinero (un concurso, un atraco) y no una que enseñe finanzas (el dueño, 20-11-2026).
# Los temas son finos a propósito: con «los cohetes» a secas, la historia era siempre la misma; con unos veinte por nicho hay
# de dónde sacar antes de volver a pasar por el mismo sitio.
NICHOS = {
    # lo de ahora: estas dos miran internet antes de proponer (CON_RED)
    "actualidad": ("Actualidad", "📰", "lo que está pasando estas semanas en el mundo, contado por el lado que casi nadie explica",
                   "por qué pasa de verdad algo de lo que todo el mundo habla estos días",
                   ["una noticia de tecnología", "una noticia de ciencia o de medicina", "una noticia de economía o de precios",
                    "un récord que se acaba de batir", "una ley nueva que sorprende", "un juicio o una sentencia curiosa",
                    "un lanzamiento que no salió como esperaban", "una empresa que ha cambiado de rumbo", "una noticia de deporte",
                    "un hallazgo arqueológico o histórico reciente", "algo que pasa en el cielo o en el espacio estos días",
                    "un fenómeno del clima y su porqué", "un invento recién presentado", "una noticia de animales o de naturaleza",
                    "un cambio en una aplicación que usa todo el mundo", "una ciudad que ha probado algo raro", "una noticia de transporte",
                    "un producto que se ha agotado o que ha subido de precio", "una noticia pequeña de un pueblo con una idea grande detrás",
                    "una fecha o un aniversario de estos días y lo que pasó entonces"]),
    "viral": ("Tendencias virales", "🔥", "lo que se está compartiendo ahora en redes: vídeos, retos, memes, debates y modas",
              "qué hay detrás de algo que ha visto pasar por su pantalla y por qué engancha",
              ["un vídeo que ha dado la vuelta al mundo", "un reto de moda y lo que le hace al cuerpo o a la cabeza", "un meme y de dónde salió",
               "una frase o un audio que repite todo el mundo", "un producto que se ha hecho viral", "una receta viral y su truco",
               "un truco de casa que circula y si funciona de verdad", "un debate que ha partido internet en dos", "un baile o una canción de moda",
               "un gesto amable que se hizo viral", "un error en directo que se hizo viral", "una moda de ropa o de belleza y su origen",
               "un bulo que se compartió muchísimo y cómo se desmontó", "un animal famoso en internet", "un lugar que se llenó de gente por un vídeo",
               "un desconocido que se hizo famoso de un día para otro", "una ilusión óptica o un acertijo que circula", "una marca que contestó con gracia",
               "un coleccionable por el que la gente hace cola", "una historia contada en un hilo que resultó ser verdad"]),
    "ia": ("Inteligencia artificial", "🤖", "inteligencia artificial, robots y lo que cambian en la vida de la gente",
           "cómo funciona o cómo falla la inteligencia artificial, para usarla sin que le engañe",
           ["cuando la IA se inventa las cosas", "los sesgos que aprende de los datos", "máquinas que ganaron a un campeón", "voces y caras clonadas",
            "robots en fábricas y almacenes", "coches que conducen solos", "la IA en la medicina", "los primeros programas que conversaban",
            "arte, música y derechos de autor", "trabajos que cambiaron por una máquina", "experimentos en los que la IA hizo trampas",
            "gente que se fio demasiado de un programa", "traducir y entender idiomas", "reconocer caras y equivocarse", "la IA en la guerra y la vigilancia",
            "descubrimientos hechos con IA", "cuánta energía y agua gasta", "timos hechos con IA", "gente que se encariñó con una máquina",
            "cómo se entrena un modelo y quién etiqueta los datos", "la IA en la escuela y en los exámenes"]),
    "redes": ("Redes e internet", "📱", "cultura de internet, creadores, algoritmos y vida en línea",
              "cómo le influye una aplicación y qué puede hacer con eso",
              ["cómo decide un algoritmo lo que ves", "el origen de un meme histórico", "un creador que lo ganó o lo perdió todo", "bulos que creyeron millones",
               "la economía de la atención", "comunidades raras de internet", "el primer vídeo, el primer correo, la primera foto", "seguidores y reseñas falsas",
               "privacidad y rastros que dejas", "un error que tumbó medio internet", "campañas virales que salieron mal", "misterios resueltos por desconocidos en línea",
               "diseños hechos para que no pares", "ciberacoso y cómo se frenó", "aplicaciones que murieron de éxito", "la vida de los moderadores",
               "subastas y ventas absurdas en línea", "enciclopedias y proyectos hechos entre todos", "nombres de dominio que valieron una fortuna",
               "bromas de internet que se fueron de las manos", "el botón, el sonido o el icono que cambió una aplicación"]),
    "famosos": ("Cine, música y famosos", "🎬", "cine, series, música y gente famosa, con lo que pasó detrás",
                "el truco del oficio o la decisión que hay detrás de algo que ya ha visto u oído",
                ["un rodaje que salió mal y acabó bien", "un efecto especial hecho con cosas de casa", "un papel que otro rechazó", "una canción escrita en minutos",
                 "un plagio que acabó en juicio", "un sonido famoso y cómo se grabó", "una escena improvisada", "un contrato que salió carísimo",
                 "una película que nadie quería hacer", "un doblador o un doble sin crédito", "un concierto que casi no se da", "un disfraz o un maquillaje imposible",
                 "un final que se cambió a última hora", "un famoso antes de serlo", "una serie salvada por sus seguidores", "una estafa en el mundo del espectáculo",
                 "un error que se quedó en la película", "una campaña de publicidad de cine genial", "un instrumento o un aparato que cambió la música",
                 "una cantante o un actor que se plantó ante su industria", "las bandas sonoras y lo que te hacen sentir"]),
    "videojuegos": ("Videojuegos", "🎮", "videojuegos, quienes los hacen y quienes los juegan",
                    "la idea de diseño o de psicología con la que un juego le engancha",
                    ["un fallo que se volvió parte del juego", "un récord que parecía imposible", "un juego hecho por una sola persona", "economías dentro de un juego",
                     "trampas y tramposos célebres", "el origen de un personaje", "música hecha con tres sonidos", "un juego que enterró a su empresa",
                     "cajas de premios y azar", "torneos y equipos", "secretos escondidos que tardaron años en salir", "consolas que fracasaron",
                     "cómo engaña un juego para que parezca justo", "epidemias y guerras virtuales estudiadas por científicos", "juegos que curan o enseñan",
                     "la dificultad y por qué no lo dejas", "jugadores que pasaron al mundo real lo aprendido", "pleitos entre compañías", "rescatar juegos perdidos",
                     "máquinas recreativas", "un truco de programación para que cupiera"]),
    "negocios": ("Negocios y marcas", "💼", "empresas, marcas, emprendedores y publicidad",
                 "una estrategia de negocio que puede reconocer la próxima vez que compre o venda",
                 ["una marca que nació de un fracaso", "un error que costó millones", "un cambio de nombre o de logo", "una guerra entre dos marcas",
                  "un precio puesto a propósito", "una oferta que arruinó a quien la hizo", "un empleado con una idea que nadie escuchó", "una empresa que rechazó comprar a su futuro rival",
                  "un anuncio que cambió un producto", "la escasez fingida", "una tienda pequeña que ganó a una grande", "regalar una cosa para vender otra",
                  "copias e imitaciones", "un producto retirado que la gente pidió de vuelta", "la distribución: llegar antes que nadie", "franquicias y contratos",
                  "una quiebra que se veía venir", "negocios raros que funcionan", "el diseño de una tienda", "un cliente enfadado que cambió una empresa",
                  "vender lo que otros tiraban"]),
    "misterios": ("Misterios", "👁️", "misterios reales y la explicación que tienen (o lo que falta por saber)",
                  "cómo se resuelve un misterio con pruebas, y a no tragarse la primera explicación",
                  ["una desaparición resuelta años después", "un sonido que nadie sabía de dónde salía", "un manuscrito o un código sin descifrar", "un barco o un avión encontrado",
                   "luces en el cielo con explicación", "un pueblo con algo raro", "una casa encantada y su causa física", "un objeto fuera de su época",
                   "una señal del espacio", "una enfermedad que nadie entendía", "un impostor", "un animal que nadie creía que existiera", "un tesoro buscado durante siglos",
                   "una estatua o un dibujo gigante", "un experimento secreto que salió a la luz", "coincidencias y probabilidad", "un cuadro con algo escondido",
                   "piedras que se mueven y otros fenómenos raros", "un mensaje en una botella", "una leyenda urbana con un origen real"]),
    "relaciones": ("Amor y relaciones", "❤️", "pareja, amistad, familia y cómo nos tratamos",
                   "algo que puede probar esta semana con la gente que quiere",
                   ["la primera cita y lo que nos atrae", "discutir bien y discutir mal", "los celos", "las rupturas y cómo se pasan", "la amistad y cuánto cuesta hacerla",
                    "la soledad", "los hermanos", "las suegras y la familia política", "mentiras piadosas", "el lenguaje del cuerpo", "pedir perdón",
                    "las aplicaciones de citas", "relaciones a distancia", "experimentos sobre el amor", "bodas y costumbres raras", "la confianza y cómo se rompe",
                    "escuchar de verdad", "poner límites", "parejas famosas de la ciencia o de la historia", "el contacto y los abrazos", "convivir y repartirse la casa"]),
    "comida": ("Comida", "🍔", "comida, cocina y lo que hay detrás de lo que comemos",
               "por qué algo que come sabe, dura o engancha como lo hace",
               ["un plato que nació por accidente", "un ingrediente que valió como el oro", "la comida rápida y sus trucos", "los envases y las fechas",
                "el picante", "el azúcar y la sal", "el café", "el chocolate", "el pan", "los quesos y los mohos", "comida para astronautas y soldados",
                "fraudes con la comida", "restaurantes raros", "una guerra o una revuelta por comida", "el olfato y el sabor", "los helados y el frío",
                "bebidas famosas y su receta secreta", "comidas prohibidas", "la comida callejera", "un cocinero que rompió las reglas", "colores y nombres que cambian el sabor"]),
    "mundo": ("Países y costumbres", "🌍", "países, ciudades, costumbres, idiomas y fronteras",
              "por qué en otro sitio se hace al revés que en el suyo, y que tiene su lógica",
              ["una frontera absurda", "una ley rara que tiene sentido", "una ciudad construida donde no se podía", "una costumbre que sorprende al de fuera",
               "un idioma con algo único", "un país que cambió de lado o de hora", "una isla con dos dueños", "fiestas que parecen peligrosas", "transportes imposibles",
               "cómo se saluda y qué significa", "supersticiones y números", "un pueblo que vive bajo tierra o sobre el agua", "la basura y cómo la resuelven",
               "colegios distintos", "el país más pequeño y otros récords", "mapas que mienten", "banderas e himnos con historia", "malentendidos entre culturas",
               "casas adaptadas a su clima", "un sitio abandonado y por qué", "colas, propinas y normas que nadie te explica"]),
    "finanzas": ("Finanzas", "💰", "finanzas personales, ahorro, inversión, bolsa y economía",
                 "una idea de finanzas que pueda aplicar a su propio dinero, entendida gracias a la historia",
                 ["el interés compuesto y empezar pronto", "la inflación y lo que le hace al dinero parado",
                  "la deuda y el interés que trabaja en tu contra", "diversificar frente a jugárselo todo a una carta",
                  "los fondos indexados frente a intentar ganar al mercado", "las comisiones pequeñas que se comen una fortuna",
                  "las burbujas y la euforia", "el pánico vendedor y aguantar las caídas", "el riesgo y la rentabilidad",
                  "el coste de oportunidad", "ahorrar una parte del sueldo antes de gastarlo", "el gasto hormiga y el nivel de vida",
                  "el apalancamiento", "las estafas piramidales y lo que suena demasiado bien", "el valor del tiempo en la inversión",
                  "los sesgos del inversor (aversión a la pérdida, exceso de confianza)", "la liquidez y el colchón de emergencia",
                  "cómo se crea el dinero y qué hace un banco con el tuyo", "el tipo de cambio y ahorrar en otra moneda",
                  "los seguros y el riesgo que no se ve", "el coste hundido y saber retirarse a tiempo",
                  "los incentivos de quien te vende un producto financiero", "la oferta, la demanda y el precio de las cosas",
                  "avalar, prestar a un amigo y firmar sin leer"]),
    "ciencia": ("Ciencia", "🔬", "física, química, biología, matemáticas y experimentos",
                "un principio científico que ahora entiende y puede explicar a otro",
                ["física del día a día", "química", "biología y evolución", "matemáticas y probabilidad", "estadística que engaña",
                 "el método científico y los experimentos", "medicina experimental", "geología y clima", "óptica y sonido",
                 "energía y termodinámica", "la presión y el vacío", "la electricidad y el magnetismo",
                 "los materiales y por qué se rompen", "el calor, el frío y los cambios de estado", "la flotación y los fluidos",
                 "las medidas, las unidades y sus errores", "la genética y la herencia", "los microbios", "la radiactividad",
                 "las ondas y la resonancia", "los controles y los sesgos de un experimento", "la geometría y medir sin tocar"]),
    "historia": ("Historia", "🏛️", "episodios reales de cualquier época y lugar",
                 "un episodio que no conocía y la razón por la que salió así",
                 ["decisiones de gobernantes", "comercio y rutas", "la vida diaria de otra época", "errores que cambiaron un país",
                  "exploradores y viajes", "leyes e instituciones", "rebeliones y revoluciones", "diplomacia y engaños",
                  "impuestos y monedas", "epidemias y cómo se frenaron", "mapas, fronteras y medidas",
                  "obras públicas (acueductos, canales, murallas)", "el correo, los mensajes y la información",
                  "hambrunas, cosechas y precios", "ciudades, incendios y reconstrucciones", "calendarios y la hora",
                  "oficios que un invento cambió", "herencias y sucesiones", "piratas, corsarios y aduanas",
                  "censos, archivos y burocracia"]),
    "salud": ("Salud", "🩺", "medicina, cuerpo humano, nutrición, sueño y hábitos",
              "cómo funciona algo de su cuerpo o de su salud, contado sin dar consejos médicos dudosos",
              ["el sueño", "la nutrición y la digestión", "el corazón y el ejercicio", "el sistema inmune y las vacunas",
               "la higiene y las infecciones", "el cerebro y el dolor", "los medicamentos y el placebo", "la cirugía y la anestesia",
               "los sentidos", "las vitaminas y las carencias", "la sangre y las transfusiones", "los huesos y los músculos",
               "las hormonas", "la piel, el sol y las quemaduras", "los ensayos clínicos y cómo se sabe que algo cura",
               "el tabaco, el azúcar y otras adicciones", "el agua, la sal y la deshidratación", "los antibióticos y las resistencias",
               "la respiración y la altura", "los dientes", "la vista y las gafas", "el estrés"]),
    "tecnologia": ("Tecnología", "💻", "ingeniería, ordenadores, internet, hackers e inteligencia artificial",
                   "cómo funciona de verdad una tecnología que usa todos los días",
                   ["el cifrado y las contraseñas", "internet y las redes", "los chips y los ordenadores", "el GPS y los satélites",
                    "la seguridad informática", "la inteligencia artificial", "el software y sus fallos", "las telecomunicaciones",
                    "la ingeniería de grandes obras", "la compresión de imágenes, música y vídeo", "los buscadores y las bases de datos",
                    "los errores de redondeo y de unidades", "las baterías y la energía", "los sensores y los radares",
                    "los códigos que corrigen errores", "el engaño a las personas (ingeniería social)",
                    "los estándares (enchufes, teclados, formatos)", "las pantallas y las cámaras", "la automatización y los robots",
                    "los centros de datos y la nube", "los pagos y el dinero digital"]),
    "espacio": ("Espacio", "🚀", "astronomía, misiones espaciales y astronautas",
                "un hecho del espacio o de cómo se viaja a él que ahora entiende",
                ["las órbitas y la gravedad", "las misiones tripuladas", "las sondas y los robots", "los telescopios",
                 "vivir en el espacio", "los cohetes", "el Sol, los planetas y las lunas", "las estrellas y los agujeros negros",
                 "la reentrada y el calor", "acoplarse y maniobrar en órbita", "el impulso que da la gravedad de un planeta",
                 "hablar con una nave que está muy lejos", "los trajes y los paseos espaciales", "comer, dormir y asearse sin gravedad",
                 "los satélites y la basura espacial", "medir distancias en el cosmos", "los cometas, los asteroides y los meteoritos",
                 "la Luna: mareas, eclipses y cráteres", "los fallos de cálculo y de software en una misión",
                 "los animales y los experimentos en órbita", "buscar planetas y vida fuera", "despegar por etapas y el combustible",
                 "aterrizar en otro mundo"]),
    "crimen": ("Crimen y estafas", "🕵️", "atracos, estafadores, fugas, detectives y juicios",
               "cómo funcionaba el engaño por dentro, para reconocerlo si se lo intentan hacer",
               ["estafas y timos", "atracos", "falsificaciones", "fugas", "la investigación y las pruebas", "juicios y vacíos legales",
                "fraudes de empresa", "suplantaciones", "las pirámides y los esquemas Ponzi", "el fraude contable y cómo se descubre",
                "huellas, ADN y ciencia forense", "fraudes de arte y antigüedades", "el contrabando y las aduanas",
                "trampas en el juego, las loterías y los casinos", "el blanqueo de dinero", "los timos por correo, teléfono e internet",
                "identidades y documentos falsos", "robos sin violencia, a base de labia", "testigos, memoria y ruedas de reconocimiento",
                "seguros y siniestros fingidos"]),
    "deportes": ("Deportes", "⚽", "jugadas, reglas, récords, estrategia y entrenamiento",
                 "la estrategia, la regla o la física que hay detrás de algo que ha visto en el deporte",
                 ["tácticas", "reglas y sus huecos", "física del deporte", "entrenamiento y cuerpo", "psicología de competir",
                  "estadística y datos", "material y tecnología", "récords", "la aerodinámica y los efectos del balón",
                  "la altitud, el calor y el clima", "el arbitraje y la tecnología que lo ayuda", "el dopaje y los controles",
                  "técnicas nuevas que parecían absurdas (un salto, un saque, un estilo)", "la estrategia de carrera y el rebufo",
                  "el descanso, la comida y el peso", "los fichajes y el dinero del deporte", "los deportes de motor y su ingeniería",
                  "las rachas, la suerte y el azar", "los formatos de competición y sus incentivos", "deportes olímpicos y minoritarios"]),
    "naturaleza": ("Animales", "🦁", "animales, plantas y naturaleza",
                   "cómo resuelve un animal o una planta un problema que parece imposible",
                   ["depredadores y presas", "insectos", "el mar", "las aves y la migración", "las plantas y los hongos",
                    "animales que cooperan", "camuflaje y engaño", "sentidos que no tenemos", "animales que usan herramientas",
                    "aguantar el frío y el calor", "venenos y defensas químicas", "parásitos", "orientarse y navegar",
                    "construir (nidos, presas, termiteros)", "el cortejo y las señales", "especies invasoras y equilibrios rotos",
                    "la vida en las profundidades y a oscuras", "la vida en el desierto", "comunicarse (cantos, bailes, olores)",
                    "regenerarse, dormir e hibernar"]),
    "inventos": ("Inventos", "💡", "inventores, patentes y objetos con una historia detrás",
                 "por qué un objeto corriente es como es y el problema que resolvía",
                 ["objetos de casa", "transporte", "materiales", "inventos por accidente", "patentes y peleas por ellas",
                  "herramientas", "comida y conservación", "medición y relojes", "la ropa y sus cierres",
                  "la escritura, el papel y la imprenta", "la luz y la electricidad en casa", "el frío y el calor (neveras, estufas)",
                  "la seguridad (cerraduras, cinturones, cascos)", "los envases y el embalaje", "la música y el sonido grabado",
                  "la fotografía y las imágenes", "inventos que su inventor no supo vender", "formatos que ganaron sin ser el mejor",
                  "la limpieza y la higiene", "juguetes y juegos", "el dinero y sus máquinas (cajeros, códigos de barras)"]),
    "mente": ("Psicología", "🧠", "psicología, sesgos, persuasión y experimentos sociales",
              "un sesgo o un efecto de la mente que ahora reconoce en sí mismo",
              ["sesgos al decidir", "la memoria", "la persuasión y la publicidad", "la presión del grupo", "los hábitos",
               "la percepción", "la motivación", "la negociación", "la atención y lo que no vemos",
               "las recompensas que salen al revés", "la obediencia y la autoridad", "el ancla y los precios",
               "la aversión a la pérdida", "el exceso de confianza y los expertos", "las expectativas y el placebo",
               "las primeras impresiones y los estereotipos", "la fuerza de voluntad y la tentación", "decidir en grupo",
               "aprender y practicar", "el miedo y el riesgo mal medido", "los patrones que vemos donde solo hay azar"]),
    "guerra": ("Guerra", "⚔️", "estrategia militar, espías, engaños y batallas",
               "la idea de estrategia que decidió el resultado, y que vale fuera de la guerra",
               ["engaños y señuelos", "espionaje y códigos", "logística", "asedios y fortificaciones", "la guerra en el mar",
                "la guerra en el aire", "estrategia contra un enemigo mayor", "inventos militares", "el clima y el terreno",
                "los mapas, la información y el reconocimiento", "la propaganda y la guerra psicológica",
                "la medicina y la higiene en campaña", "los mensajes y las comunicaciones", "el camuflaje",
                "los bloqueos y la economía de guerra", "la estadística aplicada a la guerra", "la guerra de guerrillas",
                "los errores de mando", "los animales en la guerra", "la disuasión y los faroles"]),
}
# Un empujón para que dos ideas seguidas no salgan del mismo sitio ni con la misma clase de protagonista. Todos caben en
# cualquier nicho; va detrás de «que sea una historia …» y es solo una sugerencia («si te sirve»).
ANGULOS = ["de antes de 1900", "de la primera mitad del siglo XX", "de los años 50 a 80", "de los últimos treinta años",
           "de Asia", "de América Latina", "de África o de Oriente Medio", "de Europa del Este o de Rusia", "de Oceanía",
           "de un país pequeño", "de una ciudad pequeña o de un pueblo", "protagonizada por una mujer",
           "protagonizada por alguien que no era del oficio (un aficionado, un forastero)",
           "protagonizada por alguien muy joven o de poco rango", "con un grupo de protagonista (una tripulación, un pueblo, un equipo)",
           "con una gran empresa o una institución enfrente", "en la que quien se oponía era su jefe, su socio o su familia",
           "que se decidió en un juicio, un concurso o una apuesta", "que empezó con un error o un accidente",
           "que pasó en el mar, en una mina, en una fábrica o en el campo"]
# y, en los nichos donde cabe una historia antigua, las épocas de siempre
ANGULOS_ANTIGUOS = ["de la Antigüedad", "de la Edad Media", "de los siglos XVI a XVIII", "del siglo XIX"]
# las que miran internet: lo de estas semanas no lo sabe el modelo de memoria (el dueño, 30-12-2026: «ideas actuales y virales»)
CON_RED = {"actualidad", "viral"}
DE_AHORA = CON_RED | {"ia", "redes", "videojuegos"}      # aquí no pega una historia de hace un siglo
CON_PASADO = {"misterios", "comida", "mundo", "finanzas", "ciencia", "historia", "salud", "crimen", "inventos", "guerra"}

_cerrojo = threading.Semaphore(4)          # cuatro a la vez; las demás esperan su turno (cada una es un CLI de Claude)
_cerrojo_barajas = threading.Lock()
_cerrojo_registro = threading.Lock()


def lista() -> list[dict]:
    return [{"clave": k, "nombre": x[0], "emoji": x[1]} for k, x in NICHOS.items()]


def _receta() -> str:
    """§ 3.1 y § 3.2 de la biblia, sin lo que apunta al material de estudio privado."""
    texto = BIBLIA.read_text(encoding="utf-8") if BIBLIA.is_file() else ""
    m = re.search(r"### 3\.1.*?(?=### 3\.3)", texto, re.S)
    trozo = m.group(0) if m else ""
    return "\n".join(l for l in trozo.splitlines() if "referencias/" not in l).strip()


# ------------------------------------------------------------------------------------------------ las barajas

def _saca(baraja: str, cartas: list[str]) -> str:
    """La siguiente carta de una baraja guardada en disco: salen todas, en un orden al azar propio de esta instalación, antes
    de que se repita ninguna. Al acabarse se baraja de nuevo, sin empezar por la última que salió."""
    with _cerrojo_barajas:
        todas = lee_json(BARAJAS, {})
        if not isinstance(todas, dict):
            todas = {}
        b = todas.get(baraja)
        if not isinstance(b, dict):
            b = {}
        quedan = [c for c in (b.get("quedan") or []) if c in cartas]
        if not quedan:
            quedan = random.sample(cartas, len(cartas))
            if len(quedan) > 1 and quedan[0] == b.get("ultima"):
                quedan.append(quedan.pop(0))
        carta = quedan.pop(0)
        todas[baraja] = {"quedan": quedan, "ultima": carta}
        try:
            escribe_json(BARAJAS, todas)
        except OSError:
            pass                                   # sin disco, al menos esta carta ha salido al azar
        return carta


def _angulos(nicho: str) -> list[str]:
    if nicho in DE_AHORA:                          # sin las épocas, que van las cuatro primeras
        return ANGULOS[4:]
    return ANGULOS + (ANGULOS_ANTIGUOS if nicho in CON_PASADO else [])


# ------------------------------------------------------------------------------------------------ la memoria

_VACIAS = {"el", "la", "los", "las", "un", "una", "unos", "unas", "de", "del", "al", "y", "e", "o", "en", "con", "por", "para",
           "que", "su", "sus", "se", "the", "a", "an", "of", "and", "le", "les", "der", "die", "das", "des", "du", "il", "lo",
           "como", "cuando", "donde", "desde", "hasta", "entre", "sobre", "tras", "ante", "este", "esta", "esos", "esas", "mas"}
_PARTICULAS = {"de", "del", "la", "las", "los", "von", "van", "der", "den", "da", "di", "do", "dos", "du", "le", "al", "el",
               "bin", "ibn", "ben", "y", "e", "mac", "st", "san", "santa"}


def _norma(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _palabras(texto: str) -> set[str]:
    return {p for p in _norma(texto).split() if len(p) >= 4 and p not in _VACIAS}


def _apellidos(protagonista: str) -> set[str]:
    """Los apellidos de quienes protagonizan, si son personas con nombre y apellido («el físico Robert H. Goddard» →
    goddard; «Lazzaro Spallanzani y Donald Griffin» → los dos). De un grupo o de alguien sin nombre («unos artilleros
    israelíes») no sale nada: ahí se compara el suceso."""
    salida: set[str] = set()
    racha: list[str] = []

    def cierra():
        if len(racha) >= 2:
            salida.add(_norma(racha[-1]))
        racha.clear()

    for trozo in re.split(r"([,;:()«»\"&/]|\s+)", protagonista or ""):
        p = trozo.strip()
        if not p:
            continue
        n = _norma(p)
        if p in ",;:()«»\"":                       # tras una coma o un paréntesis ya no hay nombre: es quién era
            break
        if p in "&/" or n in ("y", "e", "and"):
            cierra()
        elif p[:1].isupper() and n and n not in _VACIAS:
            racha.append(p)
        elif racha and n in _PARTICULAS:
            continue                               # «de», «von»: el nombre sigue
        else:
            cierra()
    cierra()
    return salida


def _historia(evitar: list[str]) -> list[dict]:
    """Lo ya propuesto o hecho en esta instalación, de lo más viejo a lo más nuevo: las ideas que ha dado el generador (con su
    ficha) y los textos que manda el panel (lo que cuentan los vídeos que hay y las ideas a medio escribir)."""
    hist = []
    for f in lineas_json(REGISTRO):
        ficha = f.get("ficha")
        if not isinstance(ficha, dict):
            ficha = {}
        if f.get("idea") or ficha:
            hist.append({"nicho": f.get("nicho") or "", "texto": str(f.get("idea") or ""),
                         "protagonista": str(ficha.get("protagonista") or ""), "suceso": str(ficha.get("suceso") or ""),
                         "mecanismo": str(ficha.get("mecanismo") or "")})
    vistos = {_norma(h["texto"])[:70] for h in hist if h["texto"]}
    for t in evitar or []:
        t = re.sub(r"\s+", " ", str(t or "")).strip()
        if t and _norma(t)[:70] not in vistos:
            vistos.add(_norma(t)[:70])
            hist.append({"nicho": "", "texto": t, "protagonista": "", "suceso": "", "mecanismo": ""})
    return hist


def _hechas(hist: list[dict], nicho: str, tope: int = 120) -> str:
    """La lista de «ya hechas» que lee el modelo: primero las del mismo nicho, de la más nueva a la más vieja."""
    orden = [h for h in reversed(hist) if h["nicho"] == nicho] + [h for h in reversed(hist) if h["nicho"] != nicho]
    lineas = []
    for h in orden[:tope]:
        if h["protagonista"] or h["suceso"]:
            lineas.append(f"- {h['protagonista'] or 'sin nombre'}: {h['suceso']}" + (f" ({h['mecanismo']})" if h["mecanismo"] else ""))
        else:
            lineas.append("- " + h["texto"][:240])
    return "\n".join(lineas) or "- (ninguna)"


def _repite(ficha: dict, hist: list[dict]) -> dict | None:
    """¿Cuenta lo mismo que una anterior? Sin modelo: el mismo apellido, o un suceso dicho casi con las mismas palabras."""
    apellidos = _apellidos(ficha.get("protagonista") or "")
    suceso = _palabras(ficha.get("suceso") or "")
    for h in hist:
        if h["protagonista"] or h["suceso"]:
            if apellidos & _apellidos(h["protagonista"]):
                return h
            otro = _palabras(h["suceso"])
            if suceso and otro and len(suceso & otro) / len(suceso | otro) >= 0.5:
                return h
        elif {a for a in apellidos if len(a) >= 5} & set(_norma(h["texto"]).split()):
            return h
    return None


def _lo_pide(ficha: dict, texto: str) -> bool:
    """¿Es justo la historia que nombra lo escrito en la caja? Entonces no es una repetición: se ha pedido esa."""
    if _apellidos(ficha.get("protagonista") or "") & set(_norma(texto).split()):
        return True
    suceso = _palabras(ficha.get("suceso") or "")
    return bool(suceso) and len(suceso & _palabras(texto)) / len(suceso) >= 0.5


def de_videos(carpetas: list[Path] | None = None) -> list[str]:
    """Lo que cuentan los vídeos de esta instalación, también los de la papelera (si se borró, no se quiere otra vez): la idea
    del encargo o, si se hizo con solo un nicho o un enlace, el principio de su guion."""
    if carpetas is None:
        carpetas = [d for raiz in (VIDEOS, DATOS / "papelera") if raiz.is_dir() for d in raiz.iterdir() if d.is_dir()]
    salida = []
    for v in carpetas:
        e = lee_json(v / "encargo.json", {}) or {}
        idea = str(e.get("idea") or "").strip()
        if len(idea) < 60:
            try:
                idea = (idea + " " + (v / "guion.txt").read_text(encoding="utf-8", errors="replace")[:400]).strip()
            except OSError:
                pass
        if idea:
            salida.append(re.sub(r"\s+", " ", idea)[:300])
    return salida


# ------------------------------------------------------------------------------------------------ el encargo

def _prompt(nicho: str, idioma: str, hist: list[dict], tema: str, angulo: str, numero: int, repetida: dict | None = None,
            texto: str = "") -> str:
    """Con `texto` (lo escrito en la caja), la historia sale de ahí, y `nicho` puede ir vacío («Sorpréndeme»: sin categoría)."""
    lengua = IDIOMAS.get(idioma, {}).get("guion") or "español de España"
    otra_vez = ""
    if repetida:
        otra_vez = (f"\nLa que acabas de proponer ({repetida.get('protagonista') or 'esa'}: {repetida.get('suceso') or ''}) "
                    "ya está hecha: tiene que ser otra historia, con otro protagonista"
                    + (", que siga saliendo de lo que ha escrito quien encarga" if texto else "") + ".\n")
    nombre, _, deque, se_lleva, _temas = NICHOS.get(nicho) or ("", "", "", "", [])
    canal = f" para un canal de «{nombre}» ({deque})" if nombre else ""
    if texto:
        mirada = (f"""
La categoría elegida es «{nombre}»: cuéntalo con esa mirada, para que quien lo vea se lleve {se_lleva}. Si lo escrito y la
categoría no casan, manda lo escrito.
""" if nombre else "")
        encargo = f"""Propón UNA idea para un short animado narrado de unos 55 segundos{canal}, a partir de lo que ha
escrito quien lo encarga:

<escrito>
{texto}
</escrito>

Lo que manda es lo escrito: la idea tiene que tratar de eso, y quien lo lea tiene que reconocer lo que pidió. Respeta los
datos, el enfoque y las condiciones que dé. Si es un tema o una pregunta, busca historias reales que lo enseñen; el mecanismo
que explica la historia (el punto 3 de la receta) tiene que ser precisamente eso. Si ya cuenta una historia concreta, es esa:
desarróllala, corrige lo que no sea verdad y no la cambies por otra. Si lleva un enlace, no puedes abrirlo: no supongas lo que dice.
{mirada}"""
        cuales = f"""Las {CANDIDATAS} tienen que salir de lo escrito y cumplir las
   cuatro cosas de la receta. (Si lo escrito ya es una historia concreta, apunta solo esa y desarróllala.)"""
        roza, salvo = "que se aparta de lo escrito", " (salvo que lo escrito pida justo esa)"
    else:
        encargo = f"""Propón UNA idea para un short animado narrado de unos 55 segundos{canal}.

Lo que manda es el canal: quien lo vea tiene que llevarse {se_lleva}. La historia es el vehículo, no el tema: si solo roza
el nicho (pasa por allí, pero al acabar no se ha aprendido nada de «{nombre}»), no vale; busca otra. El mecanismo que
explica la historia (el punto 3 de la receta) tiene que ser precisamente esa idea del canal.

Para repartir los temas, hoy toca «{tema}»: busca historias reales que lo enseñen. Si no encuentras buenas de ese tema,
otras del mismo canal. Si te sirve, que sea una historia {angulo}; si no, de donde encaje.
"""
        cuales = f"""Las {CANDIDATAS} tienen que cumplir las
   cuatro cosas de la receta."""
        roza, salvo = "que solo roza el canal", ""
    sabida = "poco conocida para el gran público"
    if nicho in CON_RED:
        sabida = "de lo que se está hablando ahora, contada por el lado que casi nadie sabe"
        encargo += f"""
Hoy es {time.strftime('%d-%m-%Y')}. **Busca en internet antes de proponer** (de dos a cuatro búsquedas, no más): tiene que ser algo de las últimas
semanas, visto en medios serios, y no de memoria. Si lo de ahora no da para una historia con la receta, une lo que está pasando
con un caso real de antes que lo explique. Nada de rumores, de tragedias recientes, de menores ni de acusar a nadie de algo que no esté probado.
"""
    return f"""{encargo}

La historia tiene que ser REAL y comprobable en fuentes públicas (nada inventado ni dudoso: si no estás seguro de quién lo
hizo, dónde y cuándo, descártala), {sabida}, y cumplir la receta del formato:

<receta>
{_receta()}
</receta>

Estas ya están hechas. No repitas ninguna, ni otra con el mismo protagonista, el mismo suceso o el mismo mecanismo{salvo}:
{_hechas(hist, nicho)}
{otra_vez}
Cómo se elige, para que no salga siempre la primera que viene a la cabeza:
1. Apunta {CANDIDATAS} candidatas distintas entre sí (otro protagonista y, si puede ser, otro país u otra época; no variantes de
   la misma), una por línea y en menos de 15 palabras: quién, qué hizo, dónde y cuándo. {cuales}
2. Desarrolla la número {numero}. Si al escribirla ves que le falta alguna de las cuatro cosas, {roza} o que
   no estás seguro de que sea verdad, pasa a la siguiente de la lista.

Escribe en {lengua}. Devuelve exactamente estos tres bloques, con sus tres etiquetas tal cual, sin markdown y sin explicar
lo que haces:

CANDIDATAS
(las {CANDIDATAS}, numeradas)
IDEA
(sin título y sin comillas: primero el gancho, una frase con uno de los moldes buenos; luego, en un solo párrafo de 4 a 6
frases, quién hizo qué, quién se rió o se opuso, el mecanismo real explicado con una comparación de andar por casa (ahí va lo
que se aprende) y el remate. Como mucho 130 palabras)
FICHA
protagonista: (nombre y apellido de quien lo hizo; si fue un grupo, cuál)
suceso: (qué pasó, dónde y en qué año, en menos de 14 palabras)
mecanismo: (la idea que se aprende, en menos de 7 palabras)"""


def _trocea(texto: str) -> tuple[str, dict, list[str]]:
    """La respuesta, en sus tres bloques: la idea limpia (lo único que ve quien usa el panel), la ficha y las candidatas. Si
    el modelo no pone las etiquetas, la idea es todo lo que no sea lista ni ficha."""
    idea: list[str] = []
    cand: list[str] = []
    ficha: list[str] = []
    bloque, etiquetada = idea, False
    for linea in (texto or "").replace("\r", "").split("\n"):
        m = re.match(r"^\W*(CANDIDATAS|IDEA|FICHA)\b\W*(.*)$", linea.strip())
        if m and (not m.group(2) or m.group(1) == "IDEA"):
            bloque = {"CANDIDATAS": cand, "IDEA": idea, "FICHA": ficha}[m.group(1)]
            if m.group(1) == "IDEA":
                etiquetada = True
                idea.clear()                      # lo de antes de la etiqueta no era la idea
                if m.group(2).strip():
                    idea.append(m.group(2).strip())
            continue
        bloque.append(linea.rstrip())
    if not etiquetada:                            # sin etiqueta: fuera las líneas numeradas del principio
        while idea and (not idea[0].strip() or re.match(r"^\s*\d+[.)]\s", idea[0])):
            idea.pop(0)
    datos = {}
    for linea in ficha:
        m = re.match(r"^\W*(protagonista|suceso|mecanismo)\W*[:：]\s*(.+)$", linea.strip(), re.I)
        if m:
            valor = m.group(2).strip()
            if valor.startswith("(") and valor.endswith(")"):     # si el modelo deja los paréntesis de la plantilla
                valor = valor[1:-1].strip()
            datos[m.group(1).lower()] = valor[:160]
    limpia = re.sub(r"\n{3,}", "\n\n", "\n".join(idea)).strip()
    limpia = re.sub(r"^\s*[\"“«]|[\"”»]\s*$", "", limpia).strip()
    return limpia, datos, [c.strip() for c in cand if c.strip()]


def _llama(claude: str, modelo: str, entorno: dict, prompt: str, limite: float = SEGUNDOS, red: bool = False) -> tuple[str, dict]:
    """`red`: con búsqueda en internet (y ninguna otra herramienta)."""
    with tempfile.TemporaryDirectory(prefix="fabrica-idea-") as vacia:
        cmd = [claude, "-p", "--model", modelo, *(["--tools", "WebSearch", "--allowedTools", "WebSearch"] if red else ["--tools", ""]), "--strict-mcp-config", "--no-session-persistence",
               "--output-format", "json",
               "--system-prompt", "Eres el guionista jefe de un canal de shorts animados que enseña con historias reales con "
                                  "un giro. Escribes ideas concretas, verdaderas, fáciles de dibujar y de las que se sale "
                                  "sabiendo algo del tema del canal."]
        try:
            r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8", errors="replace",
                               cwd=vacia, env=entorno, timeout=limite, **SIN_VENTANA)
        except subprocess.TimeoutExpired:
            raise RuntimeError("Claude ha tardado demasiado: prueba otra vez") from None
    try:
        d = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
    except ValueError:
        d = {}
    texto = (d.get("result") or "").strip()
    if r.returncode != 0 or d.get("is_error") or not texto:
        motivo = texto or (r.stderr or r.stdout or "").strip().splitlines()[-1:] or ["sin respuesta"]
        motivo = motivo if isinstance(motivo, str) else motivo[0]
        if re.search(r"(?i)limit|quota|usage", motivo):
            raise RuntimeError("Tu cupo de Claude está agotado ahora")
        raise RuntimeError(f"Claude no ha dado una idea: {motivo[:160]}")
    return texto, d


def genera(cuenta: Path | None, claude: str | None, entorno: dict, nicho: str, idioma: str, modelo: str,
           evitar: list[str], texto: str = "") -> dict:
    """Una idea: de `texto` (lo escrito en la caja del Estudio) si lo hay; si no, del nicho."""
    base = str(texto or "").strip()[:TOPE_TEXTO]
    if base and not re.sub(r"https?://\S+", "", base).strip():
        raise RuntimeError("Generar idea no abre enlaces: escribe de qué va, o pulsa Generar vídeo y lo leerá el director")
    if nicho not in NICHOS:                        # «sorpresa»: con algo escrito no hace falta categoría; sin nada, la que toque
        nicho = "" if base else _saca("nichos", list(NICHOS))
    if modelo not in MODELOS:
        modelo = next(iter(MODELOS))
    if not claude:
        raise RuntimeError("No encuentro el CLI de Claude en esta máquina")
    if cuenta is None:
        raise RuntimeError("Conecta Claude primero")
    if not _cerrojo.acquire(timeout=120):
        raise RuntimeError("Hay muchas ideas pensándose a la vez: prueba otra vez en un momento")
    t0 = time.time()
    try:
        tema = angulo = ""
        if not base:
            tema = _saca("temas:" + nicho, NICHOS[nicho][4])
            angulo = _saca("angulos:" + ("pasado" if nicho in CON_PASADO else "hoy"), _angulos(nicho))
        numero = int(_saca("candidata", [str(i) for i in range(1, CANDIDATAS + 1)]))
        coste, repetida, intentos = 0.0, None, 0
        while True:
            intentos += 1
            red = nicho in CON_RED
            limite = (SEGUNDOS_RED if red else SEGUNDOS) if intentos == 1 else max(60.0, TOPE_TOTAL - (time.time() - t0))
            respuesta, d = _llama(claude, modelo, entorno,
                                  _prompt(nicho, idioma, _historia(evitar), tema, angulo, numero, repetida, base), limite, **({"red": True} if red else {}))
            coste += float(d.get("total_cost_usd") or 0)
            idea, ficha, _candidatas = _trocea(respuesta)
            if not idea:
                raise RuntimeError("Claude no ha dado una idea: prueba otra vez")
            with _cerrojo_registro:               # otra idea pedida a la vez puede haber acabado mientras tanto
                repetida = _repite(ficha, _historia(evitar)) if ficha and not _lo_pide(ficha, base) else None
                if repetida is None or intentos >= 2 or TOPE_TOTAL - (time.time() - t0) < 60:      # (sin tiempo para otra)
                    apunta_linea(REGISTRO, {"ts": round(time.time()), "nicho": nicho, "modelo": modelo, "idioma": idioma,
                                            "segundos": round(time.time() - t0, 1), "coste_api_usd": round(coste, 6),
                                            "cuenta": str(cuenta), "tema": tema, "angulo": angulo, "candidata": numero,
                                            "intentos": intentos, "ficha": ficha, "idea": idea[:900],
                                            **({"escrito": base[:300]} if base else {})})
                    break
            repetida = ficha                      # se lo decimos, y que desarrolle la siguiente de su lista
            numero = numero % CANDIDATAS + 1
        return {"idea": idea, "nicho": nicho, "segundos": round(time.time() - t0, 1), "ficha": ficha}
    finally:
        _cerrojo.release()
