# Obras: de unas indicaciones a una escena que cambia

Es la forma de trabajar del 2D, en Blender. A partir del texto, el director escribe un guion corto en Python por escena: qué lugar es, quién
sale, qué se transforma y cuándo. No hay catálogo que rellenar: el lugar se hace con generadores, y lo que no cubran se modela en ese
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
que se transforma) o de `ejemplos/encuentro.py` (dos personas que se hablan y salen corriendo).

| De | Qué hay |
|---|---|
| `ob`: los planos | `planos((0, "conjunto"), (2.4, "primer", key), (4, "medio", regi, {"tras": key}))`: los cortes, con los encuadres de `encuadre.py`. Es lo que usan los vídeos; `camara`, un solo plano que se mueve por puntos |
| `ob`: las cosas | `pon("mesa", (1, 2), 30)`: algo de la librería de objetos, con su sitio y su giro. Lo que no está sale como un bulto rayado y queda pedido: cuando se modele, `reemplaza.py` (`ESCENAS.md`) también lo cambia aquí |
| `ob` (`obra.py`) | `persona(quien)`: un principal (`"Key"`, o `{"principal": "Regi", "ropa": "polo_rojo"}`), alguien de la librería, una frase o los campos de `ESCENAS.md` (también `recurrente` y `cambios`). A ella se le dan indicaciones (abajo); `cielo`, `luz`, `camara`, `col` |
| `ob`: la lluvia | `llueve((0, 0.7))`; o que los coja a la vista, `llueve(("p40", 0.0), ("p46", 0.8), viento=(-0.3, 0.05))`: de 0 a 1, con su viento. La gente y las cosas se van mojando desde la primera gota. `secos=(viejo,)`: quien tiene techo o paraguas. `moja=["Tablas"]`: los materiales del suelo que se oscurecen y brillan. `salpica=(x0, x1, y0, y1, z)`: dónde salpica, si no es en el suelo de alrededor. El cielo va aparte: `cielo((0, "tarde"), (("p36", "p42"), "tarde lluviosa"))` |
| `ob`: lo que va en marcha | `V = ob.marcha("tren")`, o `ob.marcha([vagon, …], por="via", pisa=-1.2)` con lo modelado para el vídeo: el vehículo y el mundo que pasa a su lado. Con `{"plano": "aerea", "a": V, "llega": [ana, luis]}`, un dron lo enseña entero y baja hasta ellos (abajo) |
| `generadores.py`: ciudad | `pasarela`, `barrio`, `farolas`, `arbol` |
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
| `mueve`: en el sitio | `espera`, `gira` (`grados` o `hacia`), `salta` (`alto`, `metros`), `agacha`, `sienta` (`asiento`) |
| `animo`, en cada orden | Cómo actúa: `nervioso`, `confiado`, `miedo`, `enfadado`, `timido`, `relajado`, `alegre`, `cansado`, `triste`, `prisa`, `orgulloso`, `sigiloso`, `mayor`. Con «muy» o «un poco», y mezclados: `{"nervioso": 0.6, "cansado": 0.4}`. Cada orden puede llevar el suyo |
| `siente` | `neutro` (la de serie), `contento`, `sonrisa`, `risa`, `sorpresa`, `miedo`, `preocupado`, `enfado`, `triste`, `serio`, `pensativo`… (`EXPRESIONES`, en `actuacion.py`) |
| `dice` | Un texto, o las palabras con su tiempo (`palabras.json` de la voz): los labios hacen cada letra, en cualquier alfabeto |
| `gesto` | `saluda`, `explica`, `celebra`, `en_jarras`, `se_frota` (las manos), `cruza_los_brazos`, `piensa`, `se_protege`, `equilibrio`, `señala` (a un punto que tenga delante o al lado) |
| `lleva` | Algo en la mano, de pie o andando: `viejo.lleva(paraguas, baja=0.25)`. Es lo que devuelve `ob.pon`, o un objeto hecho con `formas.py`, que se coge por su origen. `mano="izquierda"`; `delante` y `baja`, a cuántos metros del hombro; `grosor`, el del mango. Con `hasta="p199"` lo suelta en esa palabra, y lo que haga después (volar, caer) se le dice con sus claves (`CA.clave`), en los ejes de la mano |
| `mira` | Un punto, otra persona, unos grados o `None` (al frente). Un tercer número, de 0 a 1, es cuánto de la mirada hace la cabeza; sin él, casi toda parada y un 40 % en marcha, y los ojos ponen el resto |
| `trabaja` | `regi.trabaja("cava un hoyo hondo en tierra húmeda y deja el montón a su izquierda")`, y si quiere, con los campos de `ESCENAS.md` (§ Un trabajo, desde una frase): `material="arena"`. Lo hace donde esté y durante toda la obra. El suelo que se abre es el que se llame «Suelo», o el que se le dé en `suelo`. Sin `planos`, salen solos |
| `atiende` | La cabeza sigue en vivo a un objeto de Blender que se mueve: `ella.atiende(bola, (1, 1), (6, 0))`. Es una restricción del hueso de la cabeza y se puede tocar en el .blend |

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
más alto y lo dice. Un vehículo nuevo es una línea en `herramientas/vehiculos.py`, y su modelo, uno en `MODELOS` (`marcha.py`) o unas piezas en el guion. El agua es una lámina con su rizo: vale para ir por ella, no para ver romper una ola. `ejemplos/toma_aerea.py` es el más corto.

## Lo que conviene saber

- **Lo que se mueve cerca de la cámara la estorba**: motas, hojas, un paraguas. Si `monta` avisa de que se ha acercado para no atravesar nada, dale esos objetos en
  `ob.planos(…, quita=[paraguas, *hojas])`: se ven igual, y ella deja de esquivarlos.
- **Una transformación se entiende si algo no cambia.** En el ejemplo, ella sigue andando al mismo paso mientras cambia todo lo demás.
- **Lo nuevo asoma antes de que se vaya lo viejo**: los pasamanos de cuerda crecen un tercio de segundo antes de que se abra el suelo.
- **Lo que sale o se va no cuesta**: `arma`, `deshace` y compañía lo quitan del render cuando no está.
- **EEVEE no arranca dentro de WSL** (no hay acceso a la gráfica para OpenGL), así que aquí se renderiza con Cycles.
