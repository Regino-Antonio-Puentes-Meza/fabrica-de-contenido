# Obras: de unas indicaciones a una escena que cambia

Es la forma de trabajar del 2D, en Blender. A partir del texto, el director escribe un guion corto en Python por escena: qué lugar es, quién
sale, qué se transforma y cuándo. No hay catálogo que rellenar: el lugar se describe con palabras o se hace con generadores, y lo que no cubran se modela en ese
mismo guion con las piezas de `formas.py`.

El modo JSON (`ESCENAS.md`) sigue sirviendo para un plano hecho de objetos de la librería.

## Las órdenes

```bash
B=~/taller-3d/blender-4.5.18-linux-x64/blender; E=motor/taller/estudio; S=~/estudio3d/obras/puente; G=$E/ejemplos/puente_que_cambia.py
$B -b --python $E/obra.py -- $G $S                                                        # monta el .blend
$B -b $S/puente_que_cambia.blend --python $E/comprueba_movimiento.py                      # pies que resbalan, tirones, y si va erguida
$B -b --python $E/obra.py -- $G $S --solo-render --foto 1,90,140,270 --ancho 400 --muestras 16      # fotos, para mirar y corregir
$B -b --python $E/obra.py -- $G $S --solo-render --render --ancho 720 --muestras 24       # los fotogramas y el vídeo
```

`--desde` y `--hasta` hacen un tramo. Un render cortado sigue por donde iba; tras cambiar el guion, hay que borrar `fotogramas/`.
`--sin-memoria`, `--sin-medir` y `--sin-miniaturas`, como en `ESCENAS.md`: una obra también apunta lo que hace, y la gente que salió vuelve a salir.

## El guion

Define `SEGUNDOS`, y si quiere `TAMANO`, `SEMILLA` e `IDIOMA` (el de lo que se dice: `"es-MX"`), y una función `haz(ob)`. Se copia de `ejemplos/puente_que_cambia.py` (un lugar
que se transforma), de `ejemplos/encuentro.py` (dos personas que se hablan y salen corriendo) o de `ejemplos/cala.py` (un sitio descrito, con su mar, y gente que está en él).

| De | Qué hay |
|---|---|
| `ob`: los planos | `planos((0, "conjunto"), (2.4, "primer", key), (4, "medio", regi, {"tras": key}))`: los cortes, con los encuadres de `encuadre.py`. Es lo que usan los vídeos; `camara`, un solo plano que se mueve por puntos |
| `ob`: las cosas | `pon("mesa", (1, 2), 30)`: algo de la librería de objetos, con su sitio y su giro. Si la librería es de antes y le falta algo del catálogo (`objetos.py`), se hace con su receta. Lo que no está en ninguno de los dos sale como un bulto rayado, que no se revisa, y queda pedido: cuando se modele, `reemplaza.py` (`ESCENAS.md`) también lo cambia aquí |
| `ob` (`obra.py`) | `persona(quien)`: un principal (`"Key"`, o `{"principal": "Regi", "ropa": "polo_rojo"}`), alguien de la librería, una frase o los campos de `ESCENAS.md` (también `recurrente` y `cambios`). A ella se le dan indicaciones (abajo); `cielo`, `luz`, `camara`, `col` |
| `ob`: el sitio | `lugar("una cala con palmeras altas, tres chozas a la derecha y montañas al fondo")`, o con sus campos: `lugar(suelo="nieve", plantas=["pinos"])` (`ESCENAS.md` § El sitio). Trae su suelo, su agua, lo que crece y lo construido; una calle, con sus aceras, sus farolas y el sol a lo largo. Con `indica("Dos amigas cruzan la calle")`, van de una acera a la otra y siguen por ella. Va antes que la gente, que ya lo pisa; `libre=[(x, y, radio)]`: por donde va a pasar alguien. El cielo se pide aparte |
| `ob`: el agua | `rio("arroyo", hasta="rodilla")`, `rio("cascada", ancho=4)`, `rio("rio", puente=True)`, `mar("temporal", situacion="rocas", muelle=True)` (`ESCENAS.md` § El agua y § El mar), y `flota("lancha", velocidad=4)`, que sube y cabecea con lo que tiene debajo. También van antes que la gente |
| `ob`: la gente que está o que pasa | `corros(ana, eva, luz, leo, mira=surfista)`: charlan en corros, y alguien pasea o mira; con `charlan=True`, charlan todos. `andan(ana, luis, verbo="pasea", giro=30)`: juntos, todo el plano. `charla(ana, luis)`: en fila, hablando. `multitud(40, "turistas")`, `multitud(60, ropa="invierno")`: mucha gente detrás de todos ellos, que se mece pero no anda (`ESCENAS.md` § La gente) |
| `ob`: con una frase | `indica("Una niña coge un cubo con asa, lo llena en el mar y se lo da a su padre", padre=regi)`: pone el agua, a la gente que falte y lo que hace cada uno, y devuelve quién es quién |
| `ob`: lo que se coge, y las máquinas | `deja("cubo", (0.6, -0.4), color="rojo")`: dónde lo encuentra quien lo va a coger, y cómo es (`color`, `lleno`, `estado`). `maquina("excavadora", "abre una zanja de cuatro metros en tierra seca", (1, 3), 20)` trabaja sola |
| `ob`: la lluvia | `llueve((0, 0.7))`; o que los coja a la vista, `llueve(("p40", 0.0), ("p46", 0.8), viento=(-0.3, 0.05))`: de 0 a 1, con su viento. Trae la luz de tormenta, moja la madera y el suelo, y la ropa, gota a gota (abajo). `secos=(viejo,)`: quien tiene techo o paraguas. `salpica=(x0, x1, y0, y1, z)`: dónde salpica, si no es en el suelo de alrededor. `oscurece=0`, `moja=()` y `gotas=False` quitan cada cosa |
| `ob`: la nieve que cae | `nieva((0, 0.6))`; o que empiece a la vista, `nieva(("p40", 0.0), ("p46", 0.8), viento=(0.3, 0.1))`. Son los copos: lo blanco es del sitio (`lugar("un pueblo nevado")`) y la luz, del cielo (`cielo((0, "tarde nevada"))`) |
| `ob`: una nube | `nube((0, 330, 58), ancho=250, llueve=0.9)`: con volumen, y sus velos de lluvia hasta el suelo. `clase`: `tormenta`, `cumulo` o `techo`. `viaja=((x, y, z), 6)`: hasta dónde llega y cuándo |
| `ob`: lo que va en marcha | `V = ob.marcha("tren")`, o `ob.marcha([vagon, …], por="via", pisa=-1.2)` con lo modelado para el vídeo: el vehículo y el mundo que pasa a su lado. Con `{"plano": "aerea", "a": V, "llega": [ana, luis]}`, un dron lo enseña entero y baja hasta ellos (abajo) |
| `generadores.py`: ciudad | `pasarela`, `barrio`, `farolas` y `arbol`, con su `especie` (`arboles.py`): `GE.arbol(col, (3, 6), 6.0, especie="jacaranda")` |
| `generadores.py`: campo | `malla_terreno` (con una altura por estado), `suelo_de_montana`, `mata`, `rio`, `reparte` (miles de copias sobre una superficie) |
| `generadores.py`: otros | `puente_de_cuerda`; `junta` y `copia` para piezas propias; `fractal` para relieves |
| `cambios.py` | `deshace`, `arma`, `teje` (sogas que crecen a lo largo), `hunde`, `crece`, `transforma` (el suelo pasa a otra forma), `cielo` (hora y luz), y `ola`, que reparte los tiempos |

Los tiempos van en segundos. La cámara se da por puntos, y cada punto puede seguir a quien anda. `ob.charla(ella, el)` pone a varios a hablar: en fila, de tres
cuartos al público y mirando a quien habla. `cielo` admite un cielo de `CIELOS` o una hora con su tiempo: `(0, "tarde")`, `((3, 5.5), "noche nublada")`.

**El acto de un vídeo** es una obra más: `herramientas/realista.py` le pasa `--acto <acto.json>`. La duración, el tamaño y el idioma salen de ahí (sin `SEGUNDOS`), y
`ob.persona("key")` trae ya su ficha, sus palabras de la voz y su expresión. En cualquier tiempo vale una palabra: `"p14"`, `"p14f"`, `"p14+0.2"`; y `ob.t("p14")` da sus segundos,
para lo de `cambios.py`. Lo que comparten dos actos va en `platos/`: `from platos import calle`.

## Las indicaciones a una persona

```python
ella = ob.persona("ref_mujer")      # o ob.persona("mujer mayor, piel morena, abrigo verde", "abuela")
ella.mueve([("camina", {"a": (0, 1)}), ("espera", {"seg": 1.2}), ("corre", {"metros": 12, "animo": "alegre"})], sitio=(0, 5), en_marcha=True, sigue=True)
ella.mira((0.8, el), (4.7, None)); ella.siente((1.7, "contento"), (5.0, "risa")); ella.dice(3.1, "¡Vamos, corre!"); ella.gesto("saluda", 0.5, 1.6)
```

| Indicación | Qué admite |
|---|---|
| `mueve`: ir | `pasea`, `camina`, `deprisa`, `trota`, `corre`, `esprinta`. A un punto o por varios (`a`), unos `metros` o unos `seg`, con `giro` y `vel` si hacen falta |
| `mueve`: de lado y de espaldas | `lado` (abre un pie y junta el otro) y `cruza` (más deprisa: un pie pasa por delante y luego por detrás), con `hacia` `izquierda` o `derecha`, las suyas; `retrocede`. El cuerpo sigue mirando a donde miraba |
| `hasta`, en cualquiera | En qué segundo (o en qué palabra) acaba. Con `a`, ajusta el paso para estar allí a esa hora: `{"a": (0.5, 0), "hasta": "p7"}`. Si no llega, avisa |
| `mirando`, en cualquiera de ir | Va a un sitio con el cuerpo hacia otro: un punto, unos grados o `"frente"` |
| `dirige` | Como con una palanca: `{"vector": [(0, (0, 1)), (2, (-1, 0)), (4, (0, 0))]}`. Cada (x, y) vale hasta el siguiente: x a su derecha, y hacia delante, 1 es andar normal. La mezcla y los cambios suaves salen solos |
| `mueve`: en el sitio | `espera`, `gira` (`grados` o `hacia`), `salta` (`alto`, `metros`), `agacha`, `sienta` (`en`: lo que devuelve `ob.pon`, o su nombre; `ya`, si empieza sentado; sin `en`, `asiento`: a qué altura). También `ana.hace({"sienta": "banca"}, {"bebe": "vaso"})` (ESCENAS.md § Sentarse) |
| `animo`, en cada orden | Cómo actúa: `nervioso`, `confiado`, `miedo`, `enfadado`, `timido`, `relajado`, `alegre`, `cansado`, `triste`, `prisa`, `orgulloso`, `sigiloso`, `mayor`. Con «muy» o «un poco», y mezclados: `{"nervioso": 0.6, "cansado": 0.4}`. Cada orden puede llevar el suyo |
| `siente` | `neutro` (la de serie), `contento`, `sonrisa`, `risa`, `sorpresa`, `miedo`, `preocupado`, `enfado`, `triste`, `serio`, `pensativo`… (`EXPRESIONES`, en `actuacion.py`) |
| `dice` | Un texto, o las palabras con su tiempo (`palabras.json` de la voz): los labios hacen cada letra, en cualquier alfabeto |
| `gesto` | `saluda`, `explica`, `celebra`, `en_jarras`, `se_frota` (las manos), `cruza_los_brazos`, `piensa`, `se_protege`, `equilibrio`, `señala` (a un punto que tenga delante o al lado). Y los de una conversación (`gesticula`, `abre_las_manos`, `cuenta_con_los_dedos`…: `ESCENAS.md` § Las manos de quien conversa), con su `fuerza`, su `mano` y su `ritmo`: `el.gesto("gesticula", 1.0, 2.5, fuerza=0.6)` |
| `lleva` | Algo en la mano, de pie o andando: `viejo.lleva(paraguas, baja=0.25)`. Es lo que devuelve `ob.pon`, o un objeto hecho con `formas.py`. **Se mide, y la mano se cierra sobre él**; si gira o se `inclina` (`inclina=[(1, 0), (2, 70)]`: verter), gira la muñeca con él. `por`, por dónde: `"arriba"`, `"el lado"`, `"la esquina"` o un punto en sus ejes (sin decirlo, por su origen). `mano="izquierda"` o `"las dos"` (una hoja, un cuadro); `margen` y `pulgar`, en lo plano; `delante` y `baja`, a cuántos metros del hombro. Con `hasta="p199"` lo suelta en esa palabra, y lo que haga después (volar, caer) se le dice con sus claves (`CA.clave`), en los ejes de la mano |
| `mira` | Un punto, otra persona, unos grados o `None` (al frente). Un tercer número, de 0 a 1, es cuánto de la mirada hace la cabeza; sin él, casi toda parada y un 40 % en marcha, y los ojos ponen el resto |
| `trabaja` | `regi.trabaja("cava un hoyo hondo en tierra húmeda y deja el montón a su izquierda")`, y si quiere, con los campos de `ESCENAS.md` (§ Un trabajo, desde una frase): `material="arena"`. Lo hace donde esté y durante toda la obra. El suelo que se abre es el que se llame «Suelo», o el que se le dé en `suelo`. `con=[luis]`: abren lo mismo entre los dos, cada uno su tramo |
| `hace` | Coger, llevar, llenar, dar, cambiar de mano y dejar, solo o entre dos; y andar, saludar o sonreír entre medias, cada cosa a su hora: `nina.hace({"coge": "cubo"}, {"llena": "cubo", "en": "mar"}, {"da": "cubo", "a": padre})`. `lleva="caja"`, lo que ya trae; `mano="izquierda"`. Las órdenes, en `ESCENAS.md` § Coger, llevar y dar |
| `sube_a` | De pie sobre algo que se mueve: `ana.sube_a("tabla de surf")`, que trae su ola si hay `ob.mar`; `luis.sube_a(lancha)`; `leo.sube_a("monopatín", vel=3)` |
| `atiende` | La cabeza sigue en vivo a un objeto de Blender que se mueve: `ella.atiende(bola, (1, 1), (6, 0))`. Es una restricción del hueso de la cabeza y se puede tocar en el .blend |

En la nieve, la arena, el barro y la tierra mojada quedan sus huellas (`huellas.py`), sin pedirlo.

Sin `planos`, salen solos de lo que pasa: quien trabaja, lo que se coge, el grupo, y el sitio si no se llega a ver.

No hay una animación por acción. Un plan da la velocidad y el rumbo, de ahí salen las pisadas y de las pisadas el resto del cuerpo; por eso
arrancar, frenar, girar o pasar de andar a correr no necesita nada nuevo. Una forma de ir más es una línea en `VELOCIDAD` o en `ANIMOS`
(`movimiento.py`). Cómo pisa quien anda y quien corre está en `PISA`; de lado y de espaldas, en `LADO` y `ATRAS`.

**Las direcciones se mezclan antes de pisar, no después.** La mezcla de adelante, de lado y atrás se hace con las reglas del paso, y las pisadas salen ya
mezcladas. Mezclar poses o pistas NLA movería el pie que está apoyado. `ejemplos/en_todas_direcciones.py` lo enseña todo en un plano.

**La actuación va en capas del NLA.** La pista `locomoción` lleva las piernas y la cadera, con el paso ya cambiado por el ánimo; cada estilo suma
encima su tronco, sus brazos y su cabeza, con la influencia que le toque. Por eso los pies no resbalan al mezclar dos.

**La cara es neutra si no se dice otra cosa.** Con una actuación pone la suya, y `siente` manda sobre ella. La expresión va con lo que pasa, y vuelve a `neutro` cuando el momento acaba.

## Lo que va en marcha, y la toma aérea

```python
V = ob.marcha("autobus", paisaje="campo verde")                       # tren, autobus, barco, lancha y avion se hacen aquí; carro, camioneta, camion y moto, de la librería
ob.planos({"de": 0, "plano": "aerea", "a": V}, …)
```

El vehículo se queda en su sitio y **corre el mundo** hacia atrás: así la gente actúa dentro como en cualquier otro lugar. Todo va hacia +x. Por dónde (`por`: `via`, `carretera`, `camino`, `agua`, `aire`) y a qué
velocidad (`vel`, metros por segundo) salen del vehículo si no se dicen. `paisaje`: `campo seco`, `campo verde`, `bosque`, `desierto`.

**Con gente dentro de algo modelado para el vídeo**, el campo de cerca ya lo tiene el acto; el grande, solo en la toma aérea, que es cuando se paga:

```python
vuelo = ("p17-0.05", "p32-0.05")                                      # el plano entero: de 3,5 a 5 s
resto = MA.tren(ob, 19.3, ("cisterna", "troncos"), pisa=-1.22)         # import marcha as MA. Los demás vagones y la locomotora, enganchados en x = 19,3
MA.solo(ob, resto, *vuelo)                                            # se pintan solo en ese rato, y no estorban a las cámaras de los demás planos
V = ob.marcha([*ob.col("Vagón").objects, *resto], por="via", pisa=-1.22, paisaje="campo seco", durante=vuelo, en_vez_de=[paisaje])      # `en_vez_de`: el decorado que se quita en ese rato
ob.planos({"de": 0, …}, {"de": "p17-0.05", "plano": "aerea", "a": V, "llega": [novato, viejo, jefa]}, {"de": "p32-0.05", …})
```

La distancia de salida sale de lo que mide el vehículo. `alto` son los metros que se ven al llegar (5 con gente), `lado` y `altura`, desde dónde se les ve, y `desde=[lado, altura]`, desde dónde sale. Si algo tapa a quien va, llega
más alto y lo dice. Un vehículo nuevo es una línea en `herramientas/vehiculos.py`, y su modelo, uno en `MODELOS` (`marcha.py`) o unas piezas en el guion. El agua por la que va un vehículo es una lámina con su rizo; la que corre, rompe o moja es la de `ob.rio` y `ob.mar`. `ejemplos/toma_aerea.py` es el más corto.

## La lluvia: la luz, la madera, la ropa y la nube

Con `ob.llueve(…)` basta: `ejemplos/aguacero.py` lo tiene todo. Lo que hace, y lo que se le puede cambiar:

- **La luz se va, y un poco antes que la primera gota.** Baja el sol y se le ablandan las sombras; el cielo baja, se cubre y se pone gris azulado. Solo quita lo que le falte a cada cielo: uno que ya cambias
  tú a `"tarde lluviosa"` no se apaga dos veces. `oscurece=0.5`, la mitad. Las caras, con `"relleno"` en su plano (de 1,4 a 1,8).
- **La madera se moja como madera**: el tono más hondo y más vivo, la veta menos rugosa y, encima, una película de agua con su reflejo. Se la reconoce por el nombre del material (`Tablón`, `Madera…`, `Traviesa`,
  `Tarima`…) o por `material["superficie"] = "madera"`. La piedra, la tierra y el asfalto hacen charcos. Todo empieza a gotas, que se juntan. `moja=["Tablas"]`, solo esos; `moja=()`, ninguno.
- **En la ropa, cada gota va por su cuenta** (`gotas.py`): cae donde le da la lluvia (el cuerpo, una visera o un paraguas tapan), la tela seca se la bebe y, cuando ya está calada, rueda siguiendo la gravedad y los
  pliegues, a tirones; por donde pasa queda mojado, y en el borde de la prenda gotea. Si el plano ya empieza lloviendo, quien no esté en `secos` viene mojado de antes. En lo que no es tela (piel, pelo, calzado y gorra), por igual.
- **La nube es de aire** (`nube.py`), no una malla: una rejilla de densidad con bultos, coliflor y ruido fractal que Cycles atraviesa. `detalle`, cuántos cubitos a lo ancho (240; 360 si llena el cuadro),
  `densidad` (0,5 se transparenta) y `semilla` (otra nube). A lo lejos: con gente delante, su base a 50-60 m de alto y a 300 m de distancia llena la mitad de arriba de un vertical.

Lo que cuesta, medido en una RTX 3050: las gotas de la ropa, de 4 a 10 s más al montar por persona, y como mucho un 10 % más por fotograma en un plano de cerca; la nube, un cuarto más de tiempo en los planos en que llena medio cuadro. Nada guarda una simulación: con la misma semilla salen
las mismas gotas en cualquier máquina.

## Lo que conviene saber

- **Con algo flotando, clavado o atravesado no se pinta en final**: `--render` pasa antes el revisor (`ESCENAS.md` § El revisor). Lo que flota o atraviesa a propósito se dice con su porqué, `ob.no_revisa(fantasma, "atraviesa la pared")`; y las piezas que son una sola cosa, `ob.junta(maletin, forro, frasco)`. Con `--acepta "por qué"` lo da por bueno quien la ve.
- **Lo que se mueve cerca de la cámara la estorba**: motas, hojas, un paraguas. Si `monta` avisa de que se ha acercado para no atravesar nada, dale esos objetos en
  `ob.planos(…, quita=[paraguas, *hojas])`: se ven igual, y ella deja de esquivarlos.
- **Una transformación se entiende si algo no cambia.** En el ejemplo, ella sigue andando al mismo paso mientras cambia todo lo demás.
- **Lo nuevo asoma antes de que se vaya lo viejo**: los pasamanos de cuerda crecen un tercio de segundo antes de que se abra el suelo.
- **Lo que sale o se va no cuesta**: `arma`, `deshace` y compañía lo quitan del render cuando no está.
- **EEVEE no arranca dentro de WSL** (no hay acceso a la gráfica para OpenGL), así que aquí se renderiza con Cycles.
