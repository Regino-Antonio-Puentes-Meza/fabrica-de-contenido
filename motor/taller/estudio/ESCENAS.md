# El modo «3D realista»: de un JSON a una escena

Un orquestador entrega un JSON y `escena.py` devuelve un `.blend` con el escenario, el clima, los personajes, los objetos y las cámaras
ya resueltos. No está atado a ningún tema: el sitio, la gente, la ropa, las cosas y lo que pasa salen de describirlos. Lo que hay se usa, y lo que no hay sale marcado como pendiente en vez de fallar.

Ejemplos para copiar, en `ejemplos/`: una obra con lluvia, una calle al atardecer con gente, una nave de noche con tormenta, un reparto
hecho solo con indicaciones (`reparto_por_indicaciones_004.json`) y una playa descrita en pocas líneas (`playa_descrita_005.json`).

## Las órdenes

```bash
B=~/taller-3d/blender-4.5.18-linux-x64/blender; E=motor/taller/estudio; S=~/estudio3d/escenas/obra
python herramientas/realista.py valida <json | "frase">                                        # antes de montar: qué sale, con qué, y qué no se entiende (2 s, sin Blender)
$B -b --python $E/escena.py -- $E/ejemplos/obra_tunel_lluvia_001.json $S                       # monta: obra_tunel_lluvia_001.blend
$B -b --python $E/escena.py -- <json> $S --solo-render --previa --cada 30                      # unas fotos para mirar
$B -b --python $E/escena.py -- <json> $S --solo-render --render [--desde 1 --hasta 120]        # los fotogramas y el vídeo
$B -b $S/obra_tunel_lluvia_001.blend --python $E/comprueba_escena.py -- <json>                 # la escena, contra su JSON
$B -b $S/obra_tunel_lluvia_001.blend --python $E/reemplaza.py                                  # cambia los pendientes ya modelados
```

Al montar: `--sin-memoria` no mira lo ya hecho (lo sigue apuntando), `--sin-medir` se salta las medidas y `--sin-miniaturas`, los retratos de la gente nueva.

La librería va en `~/estudio3d/libreria` (otra, con `--libreria`): `objetos/`, `personajes/`, `principales/`, `extras/` y `hdri/`. Si no hay objetos, los
hace. Un cuerpo nuevo tarda medio minuto, y vestirlo con algo que aún no tenía, unos diez o quince segundos; después se reutiliza. En la carpeta de salida quedan `informe.json` (qué se usó
y todos los avisos) y, si falta algo, `pendientes.log`. Un render cortado sigue por donde iba.

## Lo que entiende el JSON

| Campo | Valores |
|---|---|
| `indicacion` | Una frase con quién, qué hace y dónde: `"Regi cava un hoyo en el jardín"`. De ella sale todo lo que el JSON no diga: *Una escena, desde una frase* |
| `escenario` | El sitio, con una palabra, una descripción o sus piezas: *El sitio*. Hay unos pocos ya construidos, que valen por su nombre en `escenario.tipo`: `tunel_construccion`, `obra`, `via`, `urbano` (calle), `interior`, `industrial` (nave) |
| `escenario.modulos` | Se suman a los del tipo: `tunel_base`, `tubos_industriales`, `andamios`, `terreno_obra`, `edificio_obra`, `agua_estancada`, `urbano`, `vehiculos_aparcados`, `interior`, `industrial` |
| `agua`, `mar` | El agua que corre, la quieta y el mar: *El agua* y *El mar* |
| `clima`, `hora_dia` | Dentro de `escenario` o arriba del todo; `"clima": "soleado"` también vale. `condicion`: soleado, despejado, nublado, lluvia, tormenta, niebla, nevada (caen copos: si no se dice otro suelo, el que se pisa es de nieve y la gente va de abrigo). `hora_dia`: amanecer, manana, mediodia, tarde, atardecer, noche. `intensidad` 0–1. `hdri`: nombre de un fichero de `hdri/`; con lluvia se nubla y se apaga. `gotas`: `false`, la ropa se moja por igual y no gota a gota |
| `camara.secuencia` | `orbital_360`, `contrapicado`, `dron_aereo`, `picado`, `estatica`, `primer_plano`, `travelling`, `acercamiento`, `seguimiento` |
| `personajes[]`, `reparto` | Quién es, cómo va y cómo actúa: *Los personajes dinámicos*. Cuántos son, en qué grupo y qué hacen: *La gente* |
| `hace`, `lleva`, `sobre` | Lo que coge, lleva, llena o da, y sobre qué va de pie: *Coger, llevar y dar* y *De pie en algo que se mueve* |
| `ropa.estado` | `barro`, `mojado`, `polvo`, de 0 a 1; o `[0.1, 0.9]` para que cambie durante el plano. Lo que no se diga sale del clima y del suelo |
| `trabajo` | De una persona: lo que hace con las manos durante la escena, con una frase o con campos. El suelo se abre de verdad: *Un trabajo, desde una frase* |
| `animacion` | Con herramienta, un gesto que se repite sin que el suelo se abra: `excavar_con_pala`, `picar`. De moverse: `pasear`, `caminar`, `trotar`, `correr`, `esprintar`, `saltar`, `agacharse`, `sentarse`, `esperar`, `caminar de lado izquierda` (o `derecha`), `cruza izquierda`, `retroceder`, solas o con su actuación (`correr asustada`). De gesto: `saludar`, `explicar`, `celebrar`, `pensar` |
| `ordenes` | En vez de `animacion`, varias cosas seguidas: `[["camina", {"metros": 3}], ["espera", {"seg": 1}], ["corre", {"a": [0, -8]}]]`. Todo lo de `mueve` en `OBRAS.md` vale, también `dirige` con su vector |
| `gestos`, `expresion` | `[["saluda", 0.5, 1.6]]`; `"sorpresa"` o `[[0, "neutro"], [2, "sorpresa"]]`. Sin decir nada, la cara está neutra y parpadea. Los de una conversación, y cómo tienen las manos en la mesa: *Las manos de quien conversa* |
| `dice` | `"Hola."`, `[[1.0, "Hola."]]` o las palabras de la voz grabada, tal cual las deja `voz.py`: `[{"texto", "ini", "fin"}…]`, o `[[1.0, [{…}]]]` si van desde otro segundo. Los labios hacen cada letra, en cualquier alfabeto |
| `habla` | `false`: se le oye, pero no mueve la boca. `[["p3", "p7f"]]`: imita al narrador en esas palabras (en el acto de un vídeo) |
| `mira`, `hacia` | A quién o a qué mira: `"regi"`, `[x, y, z]`, `"frente"`, o por momentos, `[[0, "regi"], [2.4, "frente"]]`. `hacia`: hacia quién tiene el cuerpo, de tres cuartos. Los que hablan entre ellos se miran sin decirlo |
| `camara.planos` | Los cortes de un vídeo, en vez de `secuencia`: `[{"de": 0, "plano": "conjunto"}, {"de": 2.4, "plano": "primer", "a": "key"}]`. Los encuadres y todo lo que admite cada uno, en la cabecera de `encuadre.py` |
| `idioma` | El de lo que se dice (`es-MX`, `ru-RU`…), de la escena o de un personaje: hay letras que no suenan igual en todos |
| `voz` | `{"audio": "voz.wav", "desde": 3.2}`: el sonido y en qué segundo de él empieza la escena, para medir los labios también contra él |
| `objetos[]` | Por su nombre (`["tabla_surf", "lancha"]`, `{"silla": 3}`) o con sus campos: `objeto_id`, `posicion`, `rotacion_y` (el giro sobre la vertical, que en Blender es Z), `escala`, `estado`, `tamano` (del bulto pendiente). Sin `posicion`, se busca sitio libre |
| `objetos[].color` | `rojo`, `azul claro` o `#rrggbb`: se repinta lo que más se ve de él, y los herrajes, las gomas y lo demás se quedan como están. También lo que alguien coge o lleva. El bulto de lo que falta por modelar no se pinta: el color queda apuntado con él |
| `objetos[].lleno`, `estado` | De 0 a 1; y `barro`, `polvo` o `mojado`, también de 0 a 1 |
| `objetos[].cantidad`, `posiciones` | Cuántos; cada uno, en la suya |
| `objetos[].donde` | `al fondo`, `a la izquierda`, `a la derecha`, `en medio`, `cerca`. Sin decirlo, a un lado de la gente, más lejos cuanto más abulta, y en lo seco si hay agua |
| `objetos[].velocidad`, `rumbo` | Pasa por delante, en m/s y en grados desde la derecha (180, hacia la izquierda) |
| `objetos[].en` | `agua`: flota, cabecea y deja estela. Una barca, una lancha o un barco lo hacen sin decirlo, si hay agua |
| `objetos[].constraint` | `mano_derecha`, `mano_izquierda`, `las_dos_manos`, `cabeza`, `espalda`. Si anda, la mano ocupada no se mece y lo que lleva va con el cuerpo |
| `objetos[].por`, `margen`, `pulgar` | Lo que va en la mano, por dónde se coge: `"arriba"`, `"abajo"`, `"el lado"`, `"la esquina"` o `[x, y, z]` en sus ejes. En lo plano, cuánto entran los dedos desde el borde (0,016 m: no tapan lo impreso) y por qué cara va el pulgar (`"delante"`, `"detrás"`). Sin decirlo, se elige lo más cómodo. También `delante`, `baja`, `inclina` y `hasta`, como `lleva` en `OBRAS.md` |
| `objetos[].interactuable`, `no_revisa` | Para el revisor: `true`, se mira de cerca aunque nadie la coja; `false`, es decorado. `no_revisa: "es un fantasma"`: flota o atraviesa a propósito, y queda escrito por qué |
| `multitud` | Mucha gente detrás de los personajes: `activa`, `cantidad` (30; hasta 400), `descripcion` («turistas», «niños», «soldados»), `ropa` (un estilo, una prenda o una frase; si no, la del sitio), `zona` [x0, x1, y0, y1] (si no, donde la ven las cámaras), `miran`: `"a ellos"`, `rango_seeds`. O en la frase: *La gente* |
| `superficie` | `tipo`: tierra, tierra_batida, tierra_mojada, barro, asfalto, hormigon, losas, adoquines, hierba, arena, grava, roca, nieve. `charcos` y `barro_en_piso` 0–1. Sin decirlo, el del sitio |
| `maquinas[]` | Las que trabajan solas: `["excavadora"]`, o con su `trabajo`, `posicion` y `rotacion_z` |
| `plantilla` | El nombre de una escena aprobada (`python herramientas/memoria.py plantillas`): pone su clima y su suelo y, si el JSON no dice dónde pasa, también su sitio. Sin decirla, se busca un clima parecido; `false`, ninguno. Solo rellena lo que el JSON no dice |
| `memoria` | `false`: como `--sin-memoria` |

Medidas en metros. El personaje mira a -y, y el fondo queda en +y.

**En el acto de un vídeo** (`escena/actos/<acto>.json`; lo monta `herramientas/realista.py`), los tiempos se dan en palabras de la voz (`"p14"`, `"p14f"`, `"p14+0.2"`), `"plato":
"calle"` le pone debajo `platos/calle.json`, y no hace falta decir quién es cada uno, ni lo que dice, ni la duración, ni el tamaño: salen de `reparto.json`, de la voz y del encargo.

## Una escena, desde una frase

Una escena entera puede ser esto:

```json
{"escena_id": "cubo", "indicacion": "Una niña coge un cubo con asa, lo llena en el mar y se lo da a su padre"}
```

`indicacion.py` parte la frase por sus verbos, y cada uno es de quien sabe hacerlo: la tierra (cavar, plantar, tapar…), las manos (coger, llenar, dar, dejar, beber…), los pies (cruzar, pasear, correr…), ir encima de algo
(surfear, remar de pie…), los gestos (saludar, charlar, celebrar…), el agua (el mar golpea, una calle se inunda…), el sitio y las cosas que pasan. De ahí salen la gente, lo que hace cada uno, el agua, los objetos, el clima y los planos. El orden
da igual, el sujeto que falta es el de antes y «se lo da» es lo último que se nombró. Lo que no dice sale del sitio, del clima y de la semilla; lo que no se entiende se avisa, y lo que va entre comillas es algo que se dice y no cuenta.

- **Lo que se dice con varias palabras es un solo verbo**: «da un paseo», «echa a correr», «se da la vuelta», «hace una pausa». Y el que solo ayuda a otro no cuenta: «intenta levantar», «se pone a cavar», «ayuda a su padre a cavar» (cavan los dos).
- **Los gestos y las caras van en su orden**: en «da unos pasos, saluda y sonríe», primero anda; en «saluda mientras camina», a la vez.
- **Cada cosa es como se diga**: «una gran maleta de color rojo oscuro», «una caja muy pesada», «un saco sucio», «un cubo lleno de agua». Si hay dos, cada uno con la suya.
- **Lo que se niega no se hace** («no puede levantarla»), y lo que aún no sabe hacer nadie (abrazarse, bailar, cortar leña, tomar el sol) se dice y se apunta, en vez de inventarse un objeto. Si lo que nombra cabe en una mano, al menos sale con ello: con su libro, con su hacha.
- **No todo sujeto es una persona**: «una ola se acerca», «el sol se pone» o «las hojas caen» no ponen a nadie; «un camión descarga arena», «un gato duerme» o «una manada de caballos corre» ponen al camión, al gato y a seis caballos, y se avisa de lo que aún no hacen. «Un hombre y un perro corren», los dos.
- **Lo grande lo llevan dos**: «una familia pone una mesa» es una mesa entre dos, y los demás los miran.
- **Ir montado** (en bicicleta, a caballo, en moto) aún no se sabe: sale a pie, y se dice.
- «Se pasan una caja» es de uno al otro, y «le pasa la pelota», a quien diga.
- Vale el español de los dos lados del Atlántico: balde y cubo, siembra y planta, jala y tira de, agarra y coge.

Un verbo que falte es una palabra más en `MANOS`, `PIES`, `GESTOS` o `CARAS`; una frase hecha, una línea en `HECHAS`.

**Lo que el JSON trae manda sobre la frase**, campo a campo. Si trae `personajes`, la frase dice lo que pasa y ellos, quién es cada uno: a cada cual le toca lo suyo por su nombre, su sexo y su edad, y a igualdad, por orden. Quien solo salga en la frase se añade, y se avisa. `python motor/taller/estudio/indicacion.py "<frase>"` enseña el JSON que sale de una, sin abrir Blender.

## El sitio

No hay un escenario por cada clase de sitio. Uno es la suma de sus piezas, y se dice con una palabra, con una descripción o con sus campos:

```json
"escenario": "playa"
"escenario": {"descripcion": "una cala con palmeras altas, tres chozas de paja a la derecha y montañas nevadas al fondo", "hora_dia": "atardecer"}
"escenario": {"suelo": "hierba", "relieve": "lomas", "plantas": ["robles", "helechos"], "construcciones": ["una ermita de piedra al fondo"], "fondo": ["colinas"], "estacion": "otoño"}
```

| Pieza | Hay | Se dice además |
|---|---|---|
| `suelo` | arena, hierba, tierra, tierra batida, barro, nieve, asfalto, hormigón, losas, adoquines, roca, grava | |
| `camino` | camino, sendero | de qué es (tierra, grava, losas…). Pasa por debajo de quien anda y en su dirección, y a lo lejos serpentea; «junto a un camino», a su lado. Con campos: `{"que": "sendero", "ancho": 1.2, "hacia": 90, "por": [0, 3], "de": "grava"}` |
| `relieve` | llano, dunas, lomas, quebrado | «altas», «suaves» |
| `plantas` | árbol, pino, abeto, ciprés, roble, encina, álamo, abedul, sauce, olivo, acacia, ceiba, mango, eucalipto, frutal, manzano, naranjo, limonero, cerezo, jacarandá, guayacán, arce, alerce, palmera, rosal, arbusto, helecho, cactus, juncos, flores, hojarasca, piedras, tronco seco | cuántas, a qué lado, lo altas que son, su color. Las que se plantan salen en hileras: «entre los naranjos de un huerto» |
| `construcciones` | casa, choza, cabaña, edificio, rascacielos, puesto, techado, nave, iglesia, torre, faro, templo, ruinas, pirámide, obelisco, castillo, tapia, cerca | cuántas, de qué (piedra, madera, adobe, paja…), de qué color, a qué lado. «Alrededor» las pone en filas, como en una calle; cada casa, con su color y su tejado de tejas. Un puesto lleva su género |
| `fondo` | montañas, colinas, ciudad, árboles, islas, acantilados | «nevadas» |
| `cosas` | cualquier objeto: el de la librería o su bulto | |
| `estacion` | `otoño`, `invierno`, `primavera` | sale también de la frase («en otoño», «en flor»). Sobre un suelo de nieve es invierno, y los árboles la llevan encima |

**Una calle** es un sitio con construcciones «a lo largo»: `"una calle de adoquines con casas de colores a lo largo"`, o `calle`, `avenida` y `callejon` a secas. Va de la cámara al fondo. Si el suelo es asfalto, adoquines, losas u hormigón lleva aceras con su bordillo y sus farolas; la de tierra, no.
«Cruza la calle» va de una acera a la otra y sigue por ella; «camina por la calle», a lo largo. («En la calle» y nada más sigue siendo el escenario `urbano` de siempre.)

**Dónde está la gente respecto de algo** también vale: «delante de su cabaña» y «a la sombra de un roble» lo ponen a su espalda; «junto a una fuente», a su lado. **«Nevado», «cubierto de nieve»** o «con nieve» nievan cualquier sitio: el suelo, los tejados y los árboles.
Un suelo sin nada más («en el campo») no se queda pelado: lleva sus árboles al fondo.

**El sol busca a la gente**: por una calle entra a lo largo, y si una ladera los deja a la sombra, da la vuelta hasta que no.

Las palabras cortas (playa, desierto, bosque, pueblo, plaza, lago, parque, montaña, puerto, selva…) no tienen nada propio: son otra descripción (`lugares.ATAJOS`), y `valida` dice cuál. Lo que diga el JSON manda sobre ella, y lo que traen cambia con el suelo: «un campo desértico» lleva arbustos, no robles. Un sitio que no se
entiende no falla: se avisa y se pide que se describa por lo que tiene.

**Los árboles crecen** (`arboles.py`): tronco, ramas que buscan la luz y hojas de verdad, cada especie con su porte, y ninguno igual a otro. Uno cerca de la cámara tiene todas sus hojas; los de lejos, menos. También se piden como objeto: `{"objeto_id": "limonero",
"posicion": [2, 1, 0]}`. Añadir una especie es una línea en `arboles.ESPECIES`; añadir una planta, una construcción o un perfil, una en `lugares.py`.

`python motor/taller/estudio/lugares.py "<descripción>"` dice cómo se entiende un sitio.

## El agua

`"agua": "arroyo"`, o con sus campos: `{"tipo": "rio", "ancho": 12, "velocidad": 1.5, "turbiedad": 0.8}`. En la frase, «cruza un río ancho y crecido con el agua por la cintura».

| `tipo` | Qué es |
|---|---|
| `arroyo`, `rio`, `canal`, `cascada` | Corre: baja por su cauce, rodea las piedras, se acelera donde se estrecha y hace espuma donde choca |
| `charco`, `estanque` | Quieta, con las ondas de quien la toca |
| `lago`, `laguna` | La misma orilla que el mar, con olas pequeñas y la otra orilla enfrente |
| `inundacion` | Va subiendo por una calle, un campo o lo que haya: `profundidad` y `segundos`. `ya`: ya ha llegado cuando empieza el plano (de 0 a 1); `hacia`: `camara`, viene de frente, calle abajo |
| `tuberia`, `chorro` | Mana: revienta o sale disparada, y corre por el suelo |

| Campo | Valores |
|---|---|
| `ancho`, `profundidad`, `velocidad`, `caudal`, `pendiente` | Metros, metros, m/s, litros por segundo y %. Van de acuerdo entre ellos: se dicen los que hagan falta y los demás se ajustan |
| `hasta` | Por dónde le llega a quien la cruza: `tobillo`, `rodilla`, `cintura`, `pecho`… |
| `turbiedad`, `color`, `espuma`, `turbulencia` | De 0 a 1, y `#rrggbb` |
| `recorrido`, `curva`, `centro` | Por dónde va: `[[x, y]…]`, o lo que serpentea; de la quieta, su centro |
| `lecho`, `orilla`, `piedras` | El fondo (`cantos`, `tierra`, `arena`, `roca`, `hormigon`), lo que se pisa al lado, y cuántas piedras asoman |
| `salto`; `alto`, `sube`, `hacia` | Lo que cae una cascada; de un chorro, a qué altura sale, con cuántos grados y hacia dónde |
| `puente` | `true`, o `{"ancho": 2.4, "x": 1}`: un puente de tablas, en arco, de orilla a orilla, para lo que corre. Quien cruza va por él y en seco (con `hasta`, por el agua). En la frase, «cruza el río por un puente», «charlan en un puente» |
| `flota` | Lo que va por ella: `["tronco", "barril"]` (también tabla, hoja, pelota, botella, caja, cubo, salvavidas, rama, barco de papel, sombrero, cesta, flor). Una piedra, un ladrillo, una moneda o una llave se hunden. Lo que flota rodea las piedras y no se queda varado; si no hay gente, la cámara lo sigue |
| `calidad` | `previa`, `normal` o `primer_plano` |

Es una corriente calculada, no una textura. **Nota a la gente**: hace ondas y estela, salpica al pisar, y la ropa y la piel se mojan hasta donde llega. Con el agua por encima de la rodilla se anda más despacio y con más esfuerzo, y más si la corriente
empuja. Añadir una clase de agua es una línea en `agua.AGUAS`.

## El mar

`"mar": "marejada"`, o con sus campos: `{"estado": "temporal", "situacion": "rocas", "muelle": true}`.

| Campo | Valores |
|---|---|
| `estado` | `calma`, `rizada`, `marejadilla`, `marejada`, `fuerte_marejada`, `temporal` |
| `situacion` | `orilla` (la ola rompe, sube por la arena y la deja mojada), `rocas` (choca, salpica y escurre) o `abierto` |
| `altura`, `periodo` o `separacion`, `direccion` | De las olas: metros, segundos o metros entre una y otra, y los grados que se desvían de venir de frente a la orilla. Sin decirlos, los de su estado |
| `viento`, `espuma`, `color`, `turbiedad` | m/s, 0–1, `#rrggbb`, 0–1 |
| `marea` | `baja`, `media`, `alta`, o de -1 a 1 |
| `orilla`, `tamano_rocas` | `playa`, `playa_tendida` o `cala`; metros |
| `muelle`, `barcas` | `true`; cuántas barcas de remos, o sus sitios |
| `flota`, `calidad` | Como en el agua |

Con `rocas` u olas grandes, el plano espera a la ola: la primera rompe cuando ya se está mirando. En un temporal el viento se lleva el rocío, la luz baja con las nubes (y la cámara abre un poco para que se vea), y lo que salpica deja mojado el muelle y a quien esté en él.

El mar queda al fondo (+y) y la tierra, delante. La cámara no se mete en el agua, y quien surfea y lo que flota van en la misma ola que se ve. Nadar aún no se sabe.

## La gente: cuánta, en qué grupo y qué hace

```json
"personajes": [
  {"personaje_id": "banista", "cantidad": 5, "sexo": "mujer", "edad": 34, "prenda": "vestido_de_baño"},
  {"personaje_id": "surfista", "cantidad": 2, "sexo": "hombre", "animacion": "surfear"},
  {"descripcion": "una pareja mayor pasea por la orilla"}
]
```

- **`cantidad`** da personas distintas, con su cara, su cuerpo y su ropa. También salen de la frase: «cinco bañistas», «una pareja», «tres arqueólogos», «dos hombres y una mujer».
- **Quien está sin que se diga qué hace, está con los demás** (`corros.py`): se juntan en corros de dos o tres, hablan por turnos y se miran; si son bastantes, alguien pasea y alguien mira lo que haya que mirar. A quien se le dice un sitio, un gesto o a quién mira, no se le toca.
- **«Charlan»**: dos, el uno frente al otro; más de dos, en corro, y ahí hablan todos.
- **Dos desconocidos no salen iguales**: si a uno le tocan por azar la piel y el pelo de otro de su edad, se le buscan otros. Lo que se pide igual para los dos se respeta.
- **Quien empieza el plano andando ya viene andando**, y de cara adonde va: ni arranca de parado ni da la vuelta delante de la cámara.
- **Los que andan juntos van juntos**: al paso del más lento, uno al lado de otro (más separados si llevan algo largo), mirándose de vez en cuando. Si la frase solo dice que andan, andan todo el plano, y nada les corta el camino. Vale con todo lo de `animacion`: «corre por un bosque», «pasean por la orilla».
- **Los planos salen de lo que pasa**: el grupo entero, quien habla, lo que se coge, los pies en el agua. A quien se aleja, la cámara lo acompaña de lado; a los que van a la par, desde delante y de tres cuartos, para que uno no tape al otro. Y si algo de lo que se ha descrito del sitio no llega a verse (en una playa se mira al mar, y las palmeras quedan a la espalda), se empieza con un plano abierto desde el lado en que sí se ve. Dos que están frente a frente se ven de perfil, y a quien se agacha se le sigue entero. Se cambian con `camara`.
- **A un menor de 18 se le saca de cuerpo entero**, o solo la cara, y nunca por detrás de cerca: aunque el JSON pida otro plano, y se avisa.

**La ropa, si nadie la dice**, es la de donde están: de abrigo en la nieve, de surf quien surfea, de baño en la orilla del mar al sol. En un grupo no se repite. Un `uniforme` sí es igual para todos. Y si se dice la prenda pero no de qué color, el color sale de su semilla.

**Mucha gente**: «una playa llena de gente», «camina entre la multitud», «cientos de soldados esperan en el desierto», «una plaza con mucha gente alrededor». Son copias ligeras de ocho cuerpos distintos, vestidos de lo que se diga o de donde están; van detrás de los protagonistas en todos los planos, en lo seco (los de baño,
también con el agua por la rodilla) y donde nadie pasa. Se mecen, pero no andan: si la frase dice que la multitud corre, corren ocho personas de verdad. Y si solo habla de ella, cuatro salen de cerca.

**Un casco no es ropa**: «un obrero con casco blanco» lo lleva en la cabeza, y es el objeto `casco` de la librería. Quien se conoce por un traje que no hay (payaso, astronauta, juez…) sale vestido de calle, y se avisa.

**La ropa se dice como se habla**: «vestido de verano amarillo», «vestido azul con flores blancas», «vestido de noche», «de novia» o «de tirantes», «falda de cuadros roja», «camisa hawaiana», «traje de rayas azul marino», «vestida de rojo», «un hombre vestido de negro», «ropa de invierno».
El dibujo (`patron`, y `patron_abajo` para la falda o el pantalón: `flores`, `lunares`, `cuadros`, `hojas`, `rayas`, `rayas_finas`) se pinta en cualquier prenda, con su segundo color; un traje de rayas lleva raya diplomática. Un vestido cosido, una túnica o una toga pueden ser de `raso`
(seda, satén) o sin brillo (`lana`: lino, algodón, punto).

Además de la del armario hay prendas que se cortan a la medida de cada cuerpo (`cortes.py`; la lista, con sus otros nombres, en `variacion.CORTES`): bañadores enteros, deportivos, con falda o de manga; tops, brasieres, bikinis de triángulo, bandeau, halter y tankini; pantis, culottes,
faldas y pareos; pantalonetas, bermudas, bóxer, slip y jammer; neoprenos, mallas y camisetas de tirantes. Se piden con `ropa.prenda` y `ropa.abajo` o en la frase («bikini azul de lunares», «top y panti de baño fucsia»), con `patron` (`rayas`,
`lunares`, `flores`, `hojas`, `cuadros`, `bloques`) y con su hechura: «de tiro alto», «holgada», «de manga larga», «hasta la rodilla». **Son para mayores de 18.** A un menor, se pida lo que se pida, le sale una camiseta y un pantalón corto de calle, sueltos, y se avisa. Y con la demás ropa, los menores van siempre con pantalón: una falda se cambia por un pantalón corto, y un vestido lleva mallas debajo.

## Coger, llevar y dar

`hace` es una lista en orden, y se mezcla con andar: `[{"coge": "cubo"}, {"llena": "cubo", "en": "mar"}, {"da": "cubo", "a": "Padre"}]`.

| Orden | Con |
|---|---|
| `coge`, `deja` | `con`: otra persona, y lo llevan entre los dos; `a`: hacia dónde, o por dónde (`"por la orilla"`, `[[x, y]…]`); `ya`: `true`, el plano empieza con ellos llevándolo. `en`: dónde se deja |
| `llena`, `vacia`, `bebe` | `en`: de dónde o dónde |
| `da` | `a`: a quién. Se acerca, se miran, y uno no suelta hasta que el otro ha cogido |
| `cambia`, `ensena` | De mano («se la cambia de mano», «la pasa a la otra mano»); a la cámara o a alguien |
| `cruza`, `entra`, `sale`, `va`, y cualquier verbo de andar | El sitio, por su nombre o en metros: `{"cruza": "arroyo"}`. `"donde estaba"`, de vuelta |
| `"saluda"`, `{"explica": 3}` y los demás gestos; `{"cara": "sonrisa"}` | Cuando le toca, y no en un segundo que haya que calcular. El gesto, con la mano que tenga libre; si lleva con las dos algo ligero que cabe contra la cadera (una pelota, un paquete), se lo pasa ahí y saluda con la otra. Si no cabe, se avisa |

`lleva`: lo que ya tiene al empezar, `"caja"` o `{"que": "saco", "modo": "hombro"}` (`delante`, `colgando`, `hombro`, `lado`, `costado` —bajo el brazo—, `mano`, `abrazo`, `palma`, `alto`). `mano`: `izquierda`, para un zurdo.

**De una cosa que nadie conoce se mide su malla, y la mano también** (`agarrado.py`): lo que se rodea, en el puño; un asa, por dentro; una hoja o una ficha, por el margen; una pieza menuda, con tres dedos y desde arriba. Se prueban varias maneras y se queda la más cómoda que de verdad vale.
Lo que se corrige una vez queda aprendido para ese objeto y, si dos coinciden, para los que se cogen igual (`python herramientas/memoria.py agarres`).

Cada cosa conocida dice **por dónde se coge** (`agarres.COSAS`: el punto, la mano, el tipo de agarre, lo que pesa y lo que mide). Los dedos se cierran uno a uno hasta tocarla, la mano va abierta antes de llegar y la cosa no se mueve hasta que está cogida. **A por algo que está bajo, el brazo va estirado**: es el cuerpo el que lo acerca, echándose hacia delante si la cosa es ligera o
doblando las piernas si pesa, y no baja más de lo que hace falta. Con falda, vestido o pareo, con las rodillas juntas. Al levantarlo y al dejarlo, lo mismo: sube y baja el cuerpo, no el codo; y lo que cuelga de la mano se lleva con el brazo casi recto. Un asa se coge desde arriba, con los cuatro dedos centrados en ella, y lo que cuelga no se da la vuelta. Lo que pesa inclina el cuerpo; lo que es demasiado para uno solo se avisa. Lo que no está en la tabla se mide de su malla y se avisa; se corrige en el JSON, con `objetos[].agarre`, o añadiendo su línea. Lo que pesan de verdad las cosas corrientes está en `tipos.PESAN`: una tabla de surf, 3,5 kg, y no lo que diría su tamaño.

**Una pala, una azada, un pico** se cogen de lado, sin dejarlos entre los pies; se pasan de una mano a la otra cruzados por delante, y se dejan por la cara que menos retuerza la muñeca.

**Entre dos** se lleva cualquier cosa, esté modelada o no («llevan un sofá por la calle»): por sus asas si las tiene, cada uno la de su lado, y si no, uno en cada punta. Van a la par, también en las curvas. Una mesa se coge por el tablero. Si además hay quien mira («los niños los miran»), sale en un último plano general.

**Empujándolo**, uno solo mueve lo que no puede levantar («empuja un sofá por la calle», «empuja un piano»): con las palmas en el canto de arriba y el cuerpo echado encima; si es muy alto, contra su cara, y si es muy bajo, doblado. Donde para, se queda. Una carretilla, por sus varas.

**Bajo el brazo** va lo largo y plano (una tabla de surf, un cuadro). En la arena, la nieve o el barro espera clavado de pie: se coge por el canto sin agacharse, y al dejarlo se vuelve a clavar. En suelo duro está de canto, y se sube con el brazo recto.

## Las manos de quien conversa

Una familia más de lo que alguien hace (`conversa.py`), como andar o trabajar. Se piden con una frase («ella gesticula mientras él cuenta con los dedos», «charlan con las manos entrelazadas sobre la mesa»), en `gestos`, con su segundo y lo que dura: `[["gesticula", 0.5, 2], ["cuenta_con_los_dedos", 3, 2]]`; o dentro de `hace`, cuando le toque: `[{"sienta": "silla"}, {"gesticula": 3}]`.
Un cuarto dato dice cómo: `["gesticula", 0.5, 2, {"fuerza": 0.6, "mano": "izquierda", "ritmo": 1.2}]`.

| Gesto | Qué hace |
|---|---|
| `gesticula` | Mueve las manos con lo que dice: caen en las palabras que pesan |
| `abre_las_manos`, `encoge_los_hombros`, `mano_al_pecho` | Explicarse, no saber, decir que es de corazón |
| `cuenta_con_los_dedos`, `niega`, `para` | Enumerar, decir que no con el dedo, pedir calma |
| `apoya` | Las manos en la mesa o en el mostrador (`en`: cuál, o a qué altura) |
| `muestra` | Lo que tiene en la mano, hacia quien le escucha |
| `señala`, `explica`, `piensa`… | Los de siempre, que admiten los mismos campos |

Quien está a una mesa tiene las manos encima, **cada uno a su manera** y siempre la misma: `juntas`, `entrelazadas`, `sueltas` o `planas`. Se elige con `{"sienta": "silla", "manos": "entrelazadas"}`. Con algo en la mano, el gesto lo hace la otra, y lo que sostiene acompaña un poco lo que dice.

## Sentarse

Nadie se sienta en el aire: `asientos.py` busca el asiento entre los objetos de la escena o lo pide, lo coloca, y pone a cada uno en el suyo. La postura sale del cuerpo y de la altura: a un niño le cuelgan los pies en la silla de un adulto, y en el suelo, quien lleva falda o vestido se sienta sobre los talones.

```json
"hace": [{"sienta": "banca"}]                                     va hasta ella, se vuelve y se sienta
"hace": [{"sienta": "banca", "ya": true}]                         ya está sentado cuando empieza el plano
"hace": [{"sienta": "silla", "mesa": "mesa", "ya": true}, {"bebe": "vaso"}]    a la mesa: lo que coge está encima, y lo coge sin levantarse
"hace": [{"sienta": "suelo", "alrededor": "fogata"}]              en corro, con la fogata en medio
"hace": [{"sienta": "silla", "ya": true, "se_levanta": true}, {"verbo": "camina", "metros": 3}]
```

- **En qué**: silla, silla de ruedas, banca, taburete, sillón, sofá, trono, cama, tumbona, roca, tronco, gradas, murete, toalla, cojín (`ASIENTOS`; añadir uno es añadir su línea) o el `objeto_id` de una cosa de `objetos`. En cualquier otra que no pase de 95 cm se sienta uno encima. Lo que no está modelado sale con su bulto, con asiento y respaldo; y si alguien lo modela, la altura se mide de su malla.
- **Sin decir dónde**: quien se sienta a la mesa, en un sofá o en una cama está en una casa; los demás, en el campo.
- **Sin decir en qué**, en lo que haya; si no hay nada, en una silla (en una casa), en una banca (en un parque o una calle) o en el suelo (en el campo), y se avisa.
- **Varios**: los que caben comparten banca o sofá (`hueco`: 0, 1, 2…); los de una mesa se ponen a su alrededor, con nadie de espaldas mientras quepan; los de una fogata, en medio corro abierto a la cámara. Lo que trae su `posicion` se queda donde está.
- **Sentado** se saluda, se habla, se mira, se bebe, se lee (`{"lee": "libro"}`, también de pie), y se da y se recibe algo: se acerca el que está de pie. Si lo siguiente es andar, se levanta.
- En una frase: «se sienta en una roca», «sentados a la mesa», «alrededor de una fogata», «junto a una mujer en una banca», «camina hasta una silla y se sienta», «coge una silla y se sienta», «se levanta del sofá y se va».

## De pie en algo que se mueve

`"sobre": "tabla de surf"`, o `"animacion": "surfear"`, o en la frase. Hay `tabla_surf`, `tabla_remo`, `monopatin`, `tabla_nieve` y `barca`; en otra cosa se va de pie según su forma. No hay una animación de surf: hay una ola que lleva la tabla y un cuerpo que no se cae
si su peso queda sobre los pies, así que se agacha, se inclina y compensa con los brazos según le pida la ola (`equilibrio.py`). Si hace falta agua y la escena no la dice, se pone, y se avisa.

## El revisor: comprobar una escena ya montada

`python herramientas/realista.py revisa <vídeo> [acto]`, o para una escena suelta, `blender -b <escena.blend> --python motor/taller/estudio/revisor.py -- --a revision.json`. Lo pasa solo quien monta, y antes de pintar en final. Mide mallas, no la historia: vale para cualquier escena y cualquier objeto.

| Fallo | Qué ha visto |
|---|---|
| `objeto_flotante` | Los dedos no llegan a tocar lo que se sostiene (más de 0,8 cm) |
| `objeto_incrustado` | La mano y la cosa se atraviesan (más de 0,7 cm), o algo fino cruza un dedo de lado a lado |
| `orientacion_incoherente` | La cosa gira o se corre sola en una mano quieta, va cruzada respecto a los nudillos o por el dorso, o la muñeca no da |
| `solapamiento` | Manos, cuerpos, cosas y muebles que se atraviesan |
| `apoyo_flotante`, `apoyo_hundido`, `apoyo_inestable` | Lo que descansa en algo está en el aire, hundido, o donde se caería |

Con un solo fallo que se vea, la escena **requiere corrección** y no se pinta en final. `revision.json` dice de cada uno el fotograma, el objeto, cuánto y cómo se arregla; lo que falla fuera de cuadro va a `avisos` y no para nada.
Si lo que falla es cómo se coge algo y se sabe corregir, el vídeo se vuelve a montar solo, una vez, y si sale bien se aprende. Los topes están en `TOPES`, en metros, y son los mismos para todas.
`--primeros-planos <carpeta>` hace fotos de cerca de cada mano por seis lados: el revisor mide, pero si una mano parece de verdad se ve mirándola.

## Comprobar una escena antes de montarla

`python herramientas/realista.py valida escena.json` (o una frase entre comillas) dice, cosa a cosa, si sale (✓), si sale lo más parecido (≈), si queda con su bulto hasta que se modele (▧) o si no se entiende (✗), y de qué registro sale. Es lo mismo que queda en `informe.json`, en
`validacion`, con `por_modelar`: los objetos que faltan. Sirve para corregir el JSON sin gastar un montaje.

## Un trabajo, desde una frase

```json
{"escena_id": "hoyo", "indicacion": "Regi cava un hoyo hondo en tierra húmeda, cansado, y deja el montón a su izquierda"}
```

De la frase salen quién, con qué, sobre qué, qué deja, de qué tamaño y a qué ritmo. Si en la escena hay más gente o más cosas, la frase va en la persona: `{"personaje_id": "Key", "trabajo": "abre una zanja en la arena"}`.

`python motor/taller/estudio/trabajos.py "<frase>"` dice cómo se entiende, sin abrir Blender.

| Campo de `trabajo` | Valores. Mandan sobre la frase |
|---|---|
| `indicacion` | La frase, si además hay campos |
| `verbo` | `cavar`, `tapar`, `plantar`, `nivelar`, `picar` y `labrar` (rompen el suelo y la tierra se queda ahí, suelta y algo más alta: «pica el suelo», «labra la huerta», «remueve la tierra»), `rastrillar`, `palear`, `llenar` (un cubo, una carretilla) y `desenterrar` (lo que se diga: «un cofre», «una vasija antigua»; si no está en la librería, sale su bulto rayado). El que no se sepa sale como el más parecido, se avisa y queda apuntado |
| `herramienta` | `pala`, `pico`, `azada`, `rastrillo`, `manos` o `excavadora`. Cada una se mueve a su manera; sin decirla, la que toca al verbo y al material |
| `material` | `tierra`, `tierra_humeda`, `barro`, `arena`, `arena_humeda`, `grava`, `nieve`, `cesped`, `roca`: cada uno se corta, se amontona, se pega y mancha a su manera. Junto al agua o con lluvia, el hoyo se llena |
| `forma` | `hoyo`, `zanja`, `cimiento`, `tumba`, `pozo`, `surco`, `charca`, `bancal`, `monton` |
| `planta` | `elipse` o `rectangulo`, si no es la de su forma. En la frase, «redondo», «cuadrado» |
| `largo`, `ancho`, `hondo` | En metros. En la frase, «de dos metros», «de 80 cm de ancho», «hasta la cintura», «pequeño», «muy hondo». Alguien de 1,70 alcanza, sin moverse del sitio, a 1,10 x 0,95 m y 0,80 de hondo; si es más larga, se va recolocando |
| `lado` | A dónde echa la tierra, según él: `izquierda`, `derecha`, `delante`, `detras` |
| `ritmo`, `fuerza` | 1 es lo normal. En la frase, «rápido», «despacio», «con fuerza», «sin ganas» |
| `animo` | Como `actuacion`. Cansado, da menos paladas, se dobla más y se para a respirar apoyado en la pala |
| `mano` | `izquierda`, para quien es zurdo |
| `empezado` | De 0 a 1, lo que ya estaba hecho cuando empieza la escena. En la frase, «sigue cavando», «termina de cavar» |
| `elipsis` | Si no caben todas las paladas, el tiempo salta en los cortes. Cuántas veces, o `false`: una sola toma, con el final del trabajo. Si en ella sobra un rato, empieza a media palada |
| `plantilla` | El nombre de un trabajo aprobado, o `false`. Sin decirlo, uno igual que ya gustó pone las medidas y el ritmo que nadie ha dicho |

Nada está grabado: cada palada sale de dónde entra la hoja y del cuerpo de quien cava, y no hay dos iguales. Pisa la hoja si el terreno es duro, hace palanca, levanta con las piernas y gira. **La
tierra que sale es la que se amontona**, algo más por ir suelta, y los terrones que vuelan estaban en el hoyo. Los que están quietos se apoyan en el suelo que haya en cada momento: al llevarse un montón, bajan con él. Las botas, la ropa y la herramienta se manchan poco a poco.

- **Lo enterrado** no asoma hasta que la herramienta llega a ello, y a su alrededor se abre lo justo para verlo.
- **La nieve** que cubre otro suelo se quita a bloques, de lo que tiene más lejos a lo que tiene más cerca, y deja a la vista lo de debajo. Igual una capa de arena.
- **El rastrillo** junta en un cordón las hojas de encima; la hierba no cambia. Donde se trabaja un césped, la hierba es más corta.
- **El hoyo sigue siendo el suelo de la escena**: la arena mojada, la oscura de la orilla o las losas llevan dentro el mismo dibujo que fuera. Con lluvia o junto al agua se llena, desde el fondo.

`informe.json` deja en `trabajos` las cuentas de la tierra y sus `sucesos`: qué suena, en qué segundo y con cuánta fuerza. Añadir un material o una forma es una línea en `trabajos.py`;
una herramienta que se mueva de otra manera necesita, además, su gesto en `faena.py`.

**Dos personas abren la misma zanja** si la frase habla de una sola («dos hombres abren una zanja»): cada una lleva su tramo y echa la tierra a su lado. Si son hoyos distintos, la escena las separa lo justo para que el suelo que abre una no pise el de la otra.
Una **excavadora** trabaja sola: «una excavadora abre una zanja de tres metros», o en `maquinas`.

## Los principales: Key, Regi y los que se guarden

Cada personaje es de una de dos clases. Lo dice `tipo_personaje`; si no está, es `fijo` quien se llame como uno de la galería. En el acto de un vídeo,
solo los que trae su encargo: con otro, llamarse igual no basta y pedirlo da error.

| `tipo_personaje` | Qué hace |
|---|---|
| `fijo` | Carga su maestro congelado. Del JSON coge la ropa, lo menor del pelo, la expresión, la actuación y el estado. Los rasgos, la piel, la complexión y el seed no se miran, y queda avisado |
| `dinamico` | Sale de sus indicaciones y su semilla: la sección siguiente |

```json
{"personaje_id": "Key", "tipo_personaje": "fijo", "ropa": "sueter_rosa", "cabello": "recogido", "expresion": "sonrisa"},
{"personaje_id": "vecino", "principal": "Regi", "ropa": {"prenda": "camisa", "color": "blanco", "estado": {"mojado": 0.6}}, "cabello": "con gorra roja"},
{"personaje_id": "tendera", "tipo_personaje": "dinamico", "descripcion": "mujer mayor, abrigo marrón", "guardar_como_principal": "Rosa"}
```

| Campo de un fijo | Valores |
|---|---|
| `principal` | Quién es, si `personaje_id` no es su nombre |
| `ropa` | El nombre de algo de su vestuario, o los campos de siempre. Con `color` a secas, cambia el color de lo suyo. Sin nada, su ropa de siempre |
| `cabello` | `suelto`, `recogido` (una coleta), `moño alto`, `moño bajo`, `con gorra` y su color, `mojado`, `seco`, `amotilado` o `peludo` (los lados). También `{"gorra": "#b3121d", "mojado": 0.6}` |
| `cambios` | Otro corte o color de pelo, solo cuando lo pide el guion: `"pelo más corto"`. Vale para esa escena; ni así cambian la cara, la piel o el cuerpo |

**La galería** dice quién hay: `python herramientas/principales.py`, o *Personajes* en el panel. La escena la consulta en `reparto.py` (`Reparto._principal`).
Cada persona dinámica nueva deja allí la pregunta «¿Guardar como personaje principal?», con su miniatura y un nombre sugerido. Quien no se guarda vale para
su escena. `guardar_como_principal` (`true`, o el nombre) la contesta desde el JSON.

**El maestro** es un `.blend` en `principales/<id>_v<versión>/` de la librería, con las Shape Keys de identidad bloqueadas. Lo hace la primera escena que lo
pide, o `maestro.py`, que también saca los retratos (`-- --todos`) y comprueba que la malla no ha cambiado (`-- --comprueba`). Cambiar el código del taller
no lo rehace: solo sube de versión si alguien edita su cuerpo en la galería.

## Los personajes dinámicos, por indicaciones

El cuerpo es genérico y todo lo demás se le pone encima al montar la escena. Se puede pedir de tres maneras, y mezclarlas:

```json
"personajes": [
  {"personaje_id": "abuela", "descripcion": "mujer mayor, piel morena, pelo rizado blanco, vestido largo verde oscuro; camina nerviosa"},
  {"personaje_id": "jefa", "rasgos": {"tono_piel": "claro", "cabello_estilo": "largo", "cabello_color": "pelirrojo"}, "ropa": {"estilo": "formal"}, "actuacion": "confiada"}
],
"reparto": {"rey": {"cuerpo": "tunica", "piel": "#f2c3a4", "pelo": "largo", "colorPelo": "#6b3a1d", "ropa": {"color": "#b3121d", "color2": "#f2c230"}}}
```

`reparto` es el del 2D (`motor/API.md` § 5), por nombre. Se une a `personajes` por `personaje_id`; quien solo esté en él, también sale. Si dos
sitios dicen cosas distintas, los campos mandan sobre el `reparto`, y el `reparto` sobre la frase.

| Campo | Valores |
|---|---|
| `descripcion` | Una frase en español. Cada color es de lo último que se ha nombrado. También las facciones: «nariz ancha», «ojos grandes y un poco separados», «cejas finas» (`facciones.py`). Lo que no existe (chaleco…) o no se entiende se avisa |
| `sexo` | `hombre` o `mujer`. Si no se dice, sale de la frase, del nombre o de la semilla |
| `rasgos` | `tono_piel` (de `muy_claro` a `muy_oscuro`, o `#rrggbb`), `ojos`, `labios`, `cabello_estilo`, `cabello_color`, `cabello_largo` (`corto`, `hombros`, `largo`, `cintura`, o 0–1), `canas` 0–1, `gafas`, `edad` (hasta los 13, cuerpo de niño y ropa de corte recto), `altura` (metros, o 1,05), `cuerpo_complexion` (delgado, normal, atletico, robusto, corpulento, gordo, embarazada). `cabello_estilo`: corto, degradado, rapado, calvo, melena, largo, rizado_largo, rizos, afro, coleta, `mono_alto`, `mono_bajo`, trenza (una, a la espalda) o trenzas (dos, delante); `cabello_color`, natural o teñido. Sin decirlo, el pelo y los ojos salen acordes con la piel |
| `rasgos`, la cara | `rostro_variacion` 0–1 (0,55 de serie), y sueltos de -1 a 1: `ojos_grandes`, `nariz_ancha`, `menton_saliente`, `nariz_saliente`, `pomulos`, `papada`… (todos, en `rasgos.py`; con `libreria_base` `base_mujer` o `base_hombre` están medidos: a 0,3 lo tiene así una persona de cada seis; a 0,6, una de cada cuarenta), y `cejas_gruesas`, `cejas_largas`, `cejas_arqueadas`. `cara`: `redonda`, `ovalada`, `cuadrada`, `rectangular`, `triangular` o `diamante`. `parpado`: `normal`, `marcado`, `caido` o `sin_pliegue`. `cejas_color`. `reloj: false` se lo quita |
| `rasgos`, la barba | `barba`: de 0 a 1, la sombra de no haberse afeitado, sin volumen. Con volumen, su forma, `completa`, `collar`, `candado`, `perilla` o `patillas`, o `{"forma": "completa", "largo": 0.75}`; `largo`, de 0 a 1 (0,1 muy corta: 5 mm; 0,5: 18 mm; 1: 95 mm) o `corta`, `media`, `larga`. `bigote`: `true`, `corriente`, `fino`, `poblado`, `manillar`, o con su largo. La `completa` y el `candado` traen el suyo si no se dice nada. `barba_color` y `barba_canas`: si no, como el pelo. Solo desde los 16 años. Sin decir nada, a un hombre de 24 años o más le asoma la que le toque por su semilla; «afeitado», ninguna |
| Cambios sobre lo que tenga | Con su signo y entre comillas, suman: `"nariz_ancha": "+0.25"`, `"altura": "-0.03"`. Valen en los sueltos de la cara y en `tono_piel`, `ojos`, `labios` y `cabello_color` (más claro o más oscuro), `cabello_largo`, `canas`, `altura`, `cuerpo_complexion`, `musculo` y `edad`. En la frase es comparar: «la nariz un poco más ancha», «los ojos menos juntos», «demasiado alto» |
| `ropa.estilo` | `casual`, `formal`, `uniforme`, `trabajo`, `campo`, `deportivo`, `epoca`, `pirata`, `verano`, `invierno`, `bano`, `bikini`, `surf`. Qué se pone dentro del estilo lo elige la semilla; con una `prenda` dicha, cómo es y con qué va («vestido de verano»: sin mangas y con sandalias). Un oficio trae el suyo: «una enfermera», «dos albañiles»; y «de la Edad Media» o «del siglo XV» es `epoca` |
| `ropa.prenda` | `camiseta`, `camiseta_larga`, `camisa`, `chaqueta`, `traje`, `overol_industrial`, `vestido` (`vestido_largo`, `vestido_corto`), `tunica`, `toga`, y las que se cortan a la medida: *La gente*. De un vestido, además, `largo` (0, medio muslo; 0,5, la rodilla; 1, el tobillo), `manga` (1, el codo), `escote`, `vuelo` y `tela` |
| `ropa.abajo`, `ropa.calzado` | `vaquero`, `pantalon`, `falda`, `corto`, `mallas` · `zapatillas`, `zapatos`, `botines`, `botas`, `bailarinas`, `sandalias`, `descalzo`. Se combinan con cualquier parte de arriba: la camiseta va por dentro de la falda; las botas, por fuera del pantalón y por dentro del overol. `corto` es un vaquero cortado por encima de la rodilla |
| Colores de la ropa | `color`, `color2` (la camisa de debajo, el cinturón), `color_abajo`, `color_calzado`: por nombre, con «claro» u «oscuro», o `#rrggbb`. `patron` y `patron_abajo`: el dibujo de la tela, con `color2` (blanco sobre una tela oscura, azul marino sobre una clara, si no se dice) |
| `actuacion` | `nervioso`, `confiado`, `miedo`, `enfadado`, `timido`, `relajado`, `cansado`, `triste`, `alegre`, `prisa`, `orgulloso`, `sigiloso`, `mayor` y sus sinónimos; con «muy» o «un poco»; con el verbo (`"correr asustado"`); mezclada (`{"nervioso": 0.6, "cansado": 0.4}`); o por tramos (`[[0, "caminar confiado"], [3, "correr asustado"]]`) |
| `seed` | Decide todo lo que no se diga. Sin ella, cada escena tiene la suya: el mismo nombre en otra escena es otra persona |
| `libreria_base` | Para partir de una persona hecha: `ref_hombre`, `ref_mujer` o una de `motor/taller/fichas/`. Lo que no se pida queda como en su ficha. `base_mujer` y `base_hombre` son caras sin nada que destaque: de ahí salen los personajes que se hacen desde una foto |

### Recurrentes

Con `"recurrente": true`, la primera escena guarda quién salió en `reparto.json`, junto a la carpeta de salida (otro sitio, con `--reparto`), y las
demás lo repiten exacto: cara, piel, pelo y ropa. Si una escena pide otra cosa, avisa y no hace caso. Para cambiarlo hay que decirlo, y vale
para esa escena:

```json
{"personaje_id": "ana", "recurrente": true, "cambios": "cambio de ropa: traje negro"}
{"personaje_id": "ana", "recurrente": true, "cambios": {"envejece": 30}}
```

Para que alguien salga en más de un vídeo, mejor guardarlo como principal.

### Cómo está hecho

| Qué | Con qué |
|---|---|
| El cuerpo: sexo, complexión, edad y cara de partida | Una malla y un rig, que se fabrican una vez y comparten todos los que coincidan |
| Piel, labios, pelo, ojos, canas y ropa | Propiedades del rig (`color_piel`, `color_arriba`…). Un driver las lleva a cada pieza y el material las lee |
| La cara | Shape Keys `rasgo_*`. La altura es la escala del rig |
| Los años | Bolsas, papada y mejillas que caen, en la malla; desde los 45, arrugas en el relieve de la piel, más hondas cada año hasta los 78 (`arrugas.py`) |
| Prendas y peinados | El armario del cuerpo: se añaden la primera vez que alguien los pide y se encienden o apagan. Cada prenda esconde su piel con un Mask |
| La actuación | Una pista NLA `locomoción` y, encima, una por estilo que se suma. La influencia es cuánto pesa |

Todo sigue siendo editable en el `.blend` de la escena: están en las propiedades del rig y en su editor NLA.

Un personaje suelto, para verlo antes: `$B -b --python $E/capa.py -- "hombre calvo con bigote, traje azul" $S --foto cuerpo cara`.

## Añadir un objeto

Los que piden las escenas los puede modelar Claude: `python herramientas/modelar.py haz <objeto>`, o el botón «Modelar» de *Aprendizaje*. Le escribe su función con
las piezas de `formas.py`, `modela.py` la monta, la mide y le hace fotos, y no entra en la librería hasta que alguien la aprueba. Gasta cupo: un vídeo no lo hace.

A mano: guardar `objetos/<nombre>.blend` con una colección `<nombre>`: suelo en z = 0, centro en el origen, frente hacia -y. Desde ahí lo
encuentran las escenas nuevas; en las ya montadas, `reemplaza.py` cambia el bulto sin tocar su sitio, su animación ni las cámaras.

## Lo que recuerda

Cada personaje, escena, objeto, animación y render se apunta con lo que se pidió, lo que tardó, qué se reutilizó y sus medidas (`medidas.py`: pies que
resbalan, gente que se atraviesa, piel que asoma por la ropa, labios que no van con lo que se dice; y de quien cava, manos fuera del mango, un mango que lo atraviesa a él o el borde del
hoyo, un antebrazo que se mete en una pierna, un hoyo que se abre antes de tiempo, tierra que no cuadra o dos personas que abren el mismo suelo; de quien coge algo, dedos que no llegan o que lo atraviesan, cosas que saltan y cosas que se le meten en la pierna; de lo enterrado, que asome antes de tiempo; del agua, que atraviese el suelo, que suba sola, que dé tirones o que corra hacia donde no es; de quien
va de pie en algo, que se le vaya el peso o se le despeguen los pies). Es un registro local, `herramientas/memoria.py`; no se entrena nada. Antes de generar, la escena
lo mira:

| Si… | Entonces |
|---|---|
| El JSON es el mismo y nadie la rechazó | La escena no se vuelve a montar, ni se repiten sus fotogramas |
| Alguien se aprobó con esa misma petición | Vuelve a salir. Si se rechazó, sale otro |
| La ropa no está pedida | Se elige de la que ya está hecha para ese cuerpo |
| El clima se parece a uno de una escena aprobada | Lo que el JSON no dice de lluvia, luz, charcos y suciedad sale de ahí |
| Piden por su nombre (`plantilla`) una escena aprobada | Además, su sitio: la descripción con que se hizo, con su agua o su mar |
| El trabajo es uno que ya se aprobó | Las medidas y el ritmo que la frase no dice salen de ahí |
| Piden un trabajo, una herramienta o un material que aún no se sabe | Sale lo más parecido y se cuenta la petición: *Lo que aún no sabe hacer*, en *Aprendizaje* |
| Es la primera vez que se renderiza una clase de escena | Se mide con cuántas muestras basta, y las siguientes usan esa cifra |
| Un objeto no existe | Sale el bulto y se cuenta la petición. Al pasar del umbral, se puede modelar desde *Aprendizaje* |

Se opina en *Aprendizaje* del panel, o con `python herramientas/memoria.py aprueba <id>` y `rechaza <id>`. Rechazar una escena recoloca lo que el JSON deja
libre; lo que tiene `posicion` se queda donde está. A quien haya salido mal se le rechaza a él.

## Lo que conviene saber

- **La semilla decide lo que no se dice.** La misma petición da siempre la misma persona, y pedirle otra ropa no le cambia la cara.
- **Los de la multitud son ocho personas en tres posturas**, con altura y giro propios. En una grande habrá caras repetidas, y ninguno anda.
- **El agua, el mar, la tierra y lo que salpica se calculan aparte**, con números, y cada fotograma sale igual en cualquier máquina. Al montar tarda unos segundos; al pintar, no se nota.
- **La lluvia no usa el sistema de partículas**, sino Geometry Nodes: cada gota depende solo del fotograma. Así se puede repartir el render
  entre máquinas sin guardar una simulación. Las que ruedan por la ropa, igual (`OBRAS.md` § La lluvia); a quien le pongas `"mojado"` en su `estado`, se le suma.
- **La camisa que va por fuera se posa en los muslos** al agacharse o sentarse, y el pantalón no asoma por encima de ella (`retoques.py`). Las dos piezas de un bañador tampoco se asoman una a través de la otra, y la piel que sobresaldría de una camisa ceñida se hunde lo justo.
- **El pelo suelto pesa** (`melena.py`): al agacharse cuelga y se reparte por los dos lados del cuello, al andar descansa en la espalda, y al volver la cabeza llega un poco después. Vale para melenas, coletas y trenzas; se calcula una vez, al montar, y queda en el `.blend`.
- **La cara de quien entra en una sombra se sigue viendo**: se mide la luz que le llega en cada tramo del plano y, si le falta, se le pone una suave que solo le da a esa persona.
- **Se dejan huellas** en la nieve, la arena, el barro y la tierra mojada (`huellas.py`): el pie se hunde, el suelo se levanta a los lados, y la ola que sube por la arena las borra. En lo duro y en la hierba, no.
- **Traer a alguien a la escena solo carga lo que lleva puesto**, aunque el armario de ese cuerpo tenga cien prendas.
- **El polvo es de las obras**: en los demás sitios, la gente y el aire salen limpios, si no se pide (`estado`).
- **Sin HDRI, el cielo se hace con nodos** y queda dicho en el informe.
- **Con una herramienta, las manos van por IK a su mango y la herramienta va por Child Of a la mano.**
- **Las cámaras esquivan los obstáculos**: suben o se acercan. En un sitio muy lleno, la órbita sale más cerrada.
- **Los principales salen con su cara solo aquí**: en los vídeos en 2D, 3D y 3D detallado van aproximados, con sus colores y su pelo.
- **Un objeto que falta no se modela solo.** La memoria dice cuál toca; lo encarga y lo aprueba una persona (`modelar.py`).
- **La barba y el bigote son pelo** (`barba.py`) y siguen a la cara al hablar. Una barba muy larga (de 0,8 en adelante) cae por encima de la ropa: se
  hace a la medida de la prenda, y con otra se hace otra.
- **El moño es una forma de llevar el pelo recogido**: sale liso o rizado según el suyo, o según se diga («pelo rizado recogido en un moño»).
- **Una acción, un extra o un objeto no se rehacen solos.** Si se cambia su código, hay que borrar su carpeta en la librería (`extras/`, `objetos/`).
- **Pide memoria y paciencia.** Con 24 extras, el render llega a 5 GB. En una RTX 3050, la previa va a unos 7 s por fotograma.

## Los ficheros

`pedido.py` lee el JSON · `indicacion.py` de la frase a los campos · `lugares.py` y `tipos.py` de la descripción a las piezas de un sitio, y lo que mide cada cosa · `valida.py` la comprobación previa · `escena.py` lo monta todo · `paisaje.py` el sitio y `arboles.py` lo que crece ·
`agua.py`, `mar.py` y `parajes.py` las cuentas del agua; `superficie.py`, el agua y sus gotas en Blender, y `ribera.py`, lo que tiene alrededor · `retoques.py` lo que se le arregla a alguien al traerlo de la librería, y `melena.py` cómo se le mueve el pelo · `corros.py` la gente que está o anda junta · `huellas.py` las pisadas · `agarres.py` y `manejo.py` coger y llevar, `agarrado.py` cómo se coge lo que nadie conoce · `conversa.py` las manos de quien habla · `revisor.py` lo que se comprueba antes del render final, y `solidos.py` sus cuentas · `equilibrio.py` ir de pie encima de algo · `cortes.py` la ropa a medida · `variacion.py` del JSON a la ficha, y las semillas · `prendas.py` vestido y reloj · `estados.py` barro, mojado y
polvo · `libreria.py` y `objetos.py` los objetos · `formas.py` piezas y materiales · `modulos.py` escenarios · `clima.py` cielo, lluvia y suelo, y `tiempo.py` sus cifras: las horas del día y el tiempo que hace · `gotas.py` la lluvia en la ropa · `nube.py` ·
`trabajos.py` de la frase al trabajo, `tierra.py` el hoyo y el montón, `faena.py` el cuerpo y la pala, `golpes.py` pico, azada y rastrillo, `escarba.py` las manos y `cazo.py` la excavadora · `acciones.py` · `extras.py` · `reemplaza.py` · `maestro.py` los principales · `medidas.py` lo que se mide de cada escena · `comprueba_escena.py` · fuera de aquí,
`herramientas/principales.py` (la galería) y `herramientas/memoria.py` · las pruebas sin Blender, en `panel/pruebas/`: `prueba_estudio_escena.py`, `prueba_descripcion.py`, `prueba_trabajos.py`, `prueba_agarres.py`, `prueba_camara.py`, `prueba_agua.py`, `prueba_arboles.py`, `prueba_huellas.py`, `prueba_suelo.py` (lo que se quita, lo enterrado y el agua del hoyo), `prueba_sitios.py` (dónde queda cada cosa y cada persona), `prueba_melena.py`, `prueba_ropa.py` (que ninguna prenda se asome por otra),
`prueba_lenguaje.py` (cómo se dicen las cosas: frases hechas, gestos en su orden, colores y tamaños), `prueba_frases.py` (de la frase a la escena, entera: las del encargo y doscientas más, combinadas), `prueba_principales.py`, `prueba_memoria.py` y `prueba_revisor.py` (los fallos que ve el revisor, cómo se coge cada forma y lo que se aprende). Las que necesitan un módulo que abre Blender usan uno de mentira, `bpy_falso.py`.
