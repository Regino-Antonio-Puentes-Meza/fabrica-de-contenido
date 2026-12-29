# El modo «3D realista»: de un JSON a una escena

Un orquestador entrega un JSON y `escena.py` devuelve un `.blend` con el escenario, el clima, los personajes, los objetos y las cámaras
ya resueltos. No está atado a ningún tema: lo que hay se usa, y lo que no hay sale marcado como pendiente en vez de fallar.

Ejemplos para copiar, en `ejemplos/`: una obra con lluvia, una calle al atardecer con gente, una nave de noche con tormenta y un reparto
hecho solo con indicaciones (`reparto_por_indicaciones_004.json`).

## Las órdenes

```bash
B=~/taller-3d/blender-4.5.18-linux-x64/blender; E=motor/taller/estudio; S=~/estudio3d/escenas/obra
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
| `indicacion` | Una frase con quién, qué hace y dónde: `"Regi cava un hoyo en el jardín"`. De ella sale todo lo que el JSON no diga: la sección *Un trabajo, desde una frase* |
| `escenario.tipo` | `tunel_construccion`, `obra`, `via`, `interior`, `bosque`, `huerto`, `industrial`, `vacio` (y sinónimos: calle, túnel, nave…) |
| `escenario.modulos` | Se suman a los del tipo: `tunel_base`, `tubos_industriales`, `andamios`, `terreno_obra`, `edificio_obra`, `agua_estancada`, `urbano`, `vehiculos_aparcados`, `bosque`, `huerto`, `interior`, `industrial` |
| `clima` | `condicion`: soleado, despejado, nublado, lluvia, tormenta, niebla. `hora_dia`: amanecer, manana, mediodia, tarde, atardecer, noche. `intensidad` 0–1. `hdri`: nombre de un fichero de `hdri/` |
| `camara.secuencia` | `orbital_360`, `contrapicado`, `dron_aereo`, `picado`, `estatica`, `primer_plano`, `travelling`, `acercamiento`, `seguimiento` |
| `personajes[]`, `reparto` | Quién es, cómo va y cómo actúa: la sección siguiente |
| `ropa.estado` | `barro`, `mojado`, `polvo`, de 0 a 1; o `[0.1, 0.9]` para que cambie durante el plano. Lo que no se diga sale del clima y del suelo |
| `trabajo` | De una persona: lo que hace con las manos durante la escena, con una frase o con campos. El suelo se abre de verdad: *Un trabajo, desde una frase* |
| `animacion` | Con herramienta, un gesto que se repite sin que el suelo se abra: `excavar_con_pala`, `picar`. De moverse: `pasear`, `caminar`, `trotar`, `correr`, `esprintar`, `saltar`, `agacharse`, `sentarse`, `esperar`, `caminar de lado izquierda` (o `derecha`), `cruza izquierda`, `retroceder`, solas o con su actuación (`correr asustada`). De gesto: `saludar`, `explicar`, `celebrar`, `pensar` |
| `ordenes` | En vez de `animacion`, varias cosas seguidas: `[["camina", {"metros": 3}], ["espera", {"seg": 1}], ["corre", {"a": [0, -8]}]]`. Todo lo de `mueve` en `OBRAS.md` vale, también `dirige` con su vector |
| `gestos`, `expresion` | `[["saluda", 0.5, 1.6]]`; `"sorpresa"` o `[[0, "neutro"], [2, "sorpresa"]]`. Sin decir nada, la cara está neutra y parpadea |
| `dice` | `"Hola."`, `[[1.0, "Hola."]]` o las palabras de la voz grabada, tal cual las deja `voz.py`: `[{"texto", "ini", "fin"}…]`, o `[[1.0, [{…}]]]` si van desde otro segundo. Los labios hacen cada letra, en cualquier alfabeto |
| `habla` | `false`: se le oye, pero no mueve la boca. `[["p3", "p7f"]]`: imita al narrador en esas palabras (en el acto de un vídeo) |
| `mira`, `hacia` | A quién o a qué mira: `"regi"`, `[x, y, z]`, `"frente"`, o por momentos, `[[0, "regi"], [2.4, "frente"]]`. `hacia`: hacia quién tiene el cuerpo, de tres cuartos. Los que hablan entre ellos se miran sin decirlo |
| `camara.planos` | Los cortes de un vídeo, en vez de `secuencia`: `[{"de": 0, "plano": "conjunto"}, {"de": 2.4, "plano": "primer", "a": "key"}]`. Los encuadres y todo lo que admite cada uno, en la cabecera de `encuadre.py` |
| `idioma` | El de lo que se dice (`es-MX`, `ru-RU`…), de la escena o de un personaje: hay letras que no suenan igual en todos |
| `voz` | `{"audio": "voz.wav", "desde": 3.2}`: el sonido y en qué segundo de él empieza la escena, para medir los labios también contra él |
| `objetos[]` | `posicion`, `rotacion_y` (el giro sobre la vertical, que en Blender es Z), `escala`, `estado`, `tamano` (del bulto pendiente). Sin `posicion`, se busca sitio libre |
| `objetos[].constraint` | `mano_derecha`, `mano_izquierda`, `cabeza`, `espalda`. Si anda, la mano ocupada no se mece y lo que lleva va con el cuerpo |
| `multitud` | `activa`, `cantidad`, `rango_seeds`, `zona` [x0, x1, y0, y1] |
| `superficie` | `tipo`: tierra_mojada, barro, asfalto, hormigon, hierba, arena, nieve. `charcos` y `barro_en_piso` 0–1 |
| `plantilla` | El nombre de un clima validado (`python herramientas/memoria.py plantillas`). Sin decirlo, se busca uno parecido; `false`, ninguno. Solo rellena lo que el JSON no dice |
| `memoria` | `false`: como `--sin-memoria` |

Medidas en metros. El personaje mira a -y, y el fondo queda en +y.

**En el acto de un vídeo** (`escena/actos/<acto>.json`; lo monta `herramientas/realista.py`), los tiempos se dan en palabras de la voz (`"p14"`, `"p14f"`, `"p14+0.2"`), `"plato":
"calle"` le pone debajo `platos/calle.json`, y no hace falta decir quién es cada uno, ni lo que dice, ni la duración, ni el tamaño: salen de `reparto.json`, de la voz y del encargo.

## Un trabajo, desde una frase

Una escena entera puede ser esto:

```json
{"escena_id": "hoyo", "indicacion": "Regi cava un hoyo hondo en tierra húmeda, cansado, y deja el montón a su izquierda"}
```

De la frase salen quién, con qué, sobre qué, qué deja, de qué tamaño y a qué ritmo. El orden da igual: «En la playa, al atardecer, dos hombres cansados cavan…» también vale. Lo que no
dice sale del sitio, del clima y de la semilla, y de los planos se encarga la escena. Lo que no se entiende se avisa; lo que va entre comillas es algo que se dice, y no cuenta. Si en la escena hay más gente o más cosas, la frase va en la persona: `{"personaje_id": "Key", "trabajo": "abre una zanja en la arena"}`.

`python motor/taller/estudio/trabajos.py "<frase>"` dice cómo se entiende, sin abrir Blender.

| Campo de `trabajo` | Valores. Mandan sobre la frase |
|---|---|
| `indicacion` | La frase, si además hay campos |
| `verbo`, `herramienta` | Se sabe `cavar` con `pala`. Lo demás se entiende (`picar`, `tapar`, `plantar`, `nivelar`, `palear`; `azada`, `pico`, `manos`, `excavadora`…), sale como lo más parecido, se avisa y queda apuntado |
| `material` | `tierra`, `tierra_humeda`, `barro`, `arena`, `arena_humeda`, `grava`, `nieve`, `cesped`: cada uno se corta, se amontona, se pega y mancha a su manera |
| `forma` | `hoyo`, `zanja`, `cimiento`, `tumba`, `pozo`, `surco`, `charca` |
| `planta` | `elipse` o `rectangulo`, si no es la de su forma. En la frase, «redondo», «cuadrado» |
| `largo`, `ancho`, `hondo` | En metros. En la frase, «de dos metros», «de 80 cm de ancho», «hasta la cintura», «pequeño», «muy hondo». Alguien de 1,70 alcanza, sin moverse del sitio, a 1,10 x 0,95 m y 0,80 de hondo: de algo mayor se ve ese trozo, y lo dice |
| `lado` | A dónde echa la tierra, según él: `izquierda`, `derecha`, `delante`, `detras` |
| `ritmo`, `fuerza` | 1 es lo normal. En la frase, «rápido», «despacio», «con fuerza», «sin ganas» |
| `animo` | Como `actuacion`. Cansado, da menos paladas, se dobla más y se para a respirar apoyado en la pala |
| `mano` | `izquierda`, para quien es zurdo |
| `empezado` | De 0 a 1, lo que ya estaba hecho cuando empieza la escena. En la frase, «sigue cavando», «termina de cavar» |
| `elipsis` | Si no caben todas las paladas, el tiempo salta en los cortes. Cuántas veces, o `false`: una sola toma, con el final del trabajo. Si en ella sobra un rato, empieza a media palada |
| `plantilla` | El nombre de un trabajo aprobado, o `false`. Sin decirlo, uno igual que ya gustó pone las medidas y el ritmo que nadie ha dicho |

Nada está grabado: cada palada sale de dónde entra la hoja y del cuerpo de quien cava, y no hay dos iguales. Pisa la hoja si el terreno es duro, hace palanca, levanta con las piernas y gira. **La
tierra que sale es la que se amontona**, algo más por ir suelta, y los terrones que vuelan estaban en el hoyo. Las botas, la ropa y la herramienta se manchan poco a poco.

`informe.json` deja en `trabajos` las cuentas de la tierra y sus `sucesos`: qué suena, en qué segundo y con cuánta fuerza. Añadir un material o una forma es una línea en `trabajos.py`;
una herramienta que se mueva de otra manera necesita, además, su gesto en `faena.py`.

**Lo que aún no hace**: recolocarse; abre lo que alcanza desde donde está. Y dos personas no abren la misma zanja: cada una cava la suya. La escena las separa lo justo para que el suelo que abre una no pise el de la otra, y, si la frase no dice otra cosa,
cada una echa la tierra hacia fuera; los planos las sacan a las dos al empezar y al acabar. En una obra las colocas tú: si quedan demasiado cerca, lo dicen las medidas.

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
| `rasgos`, la barba | `barba`: de 0 a 1, la sombra de no haberse afeitado, sin volumen. Con volumen, su forma, `completa`, `collar`, `candado`, `perilla` o `patillas`, o `{"forma": "completa", "largo": 0.75}`; `largo`, de 0 a 1 (0,1 muy corta: 5 mm; 0,5: 18 mm; 1: 95 mm) o `corta`, `media`, `larga`. `bigote`: `true`, `corriente`, `fino`, `poblado`, `manillar`, o con su largo. La `completa` y el `candado` traen el suyo si no se dice nada. `barba_color` y `barba_canas`: si no, como el pelo. Solo desde los 16 años |
| Cambios sobre lo que tenga | Con su signo y entre comillas, suman: `"nariz_ancha": "+0.25"`, `"altura": "-0.03"`. Valen en los sueltos de la cara y en `tono_piel`, `ojos`, `labios` y `cabello_color` (más claro o más oscuro), `cabello_largo`, `canas`, `altura`, `cuerpo_complexion`, `musculo` y `edad`. En la frase es comparar: «la nariz un poco más ancha», «los ojos menos juntos», «demasiado alto» |
| `ropa.estilo` | `casual`, `formal`, `uniforme`, `trabajo`, `deportivo`, `epoca`. Qué se pone dentro del estilo lo elige la semilla |
| `ropa.prenda` | `camiseta`, `camiseta_larga`, `camisa`, `chaqueta`, `traje`, `overol_industrial`, `vestido` (`vestido_largo`, `vestido_corto`), `tunica`, `toga` |
| `ropa.abajo`, `ropa.calzado` | `vaquero`, `pantalon`, `falda`, `corto`, `mallas` · `zapatillas`, `zapatos`, `botines`, `botas`, `bailarinas`, `sandalias`, `descalzo`. Se combinan con cualquier parte de arriba: la camiseta va por dentro de la falda; las botas, por fuera del pantalón y por dentro del overol. `corto` es un vaquero cortado por encima de la rodilla |
| Colores de la ropa | `color`, `color2` (la camisa de debajo, el cinturón), `color_abajo`, `color_calzado`: por nombre, con «claro» u «oscuro», o `#rrggbb`. `patron`: `rayas`, de `color` y `color2` (blancas, si no se dice) |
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
hoyo, un antebrazo que se mete en una pierna, un hoyo que se abre antes de tiempo, tierra que no cuadra o dos personas que abren el mismo suelo). Es un registro local, `herramientas/memoria.py`; no se entrena nada. Antes de generar, la escena
lo mira:

| Si… | Entonces |
|---|---|
| El JSON es el mismo y nadie la rechazó | La escena no se vuelve a montar, ni se repiten sus fotogramas |
| Alguien se aprobó con esa misma petición | Vuelve a salir. Si se rechazó, sale otro |
| La ropa no está pedida | Se elige de la que ya está hecha para ese cuerpo |
| El clima se parece a uno de una escena aprobada | Lo que el JSON no dice de lluvia, luz, charcos y suciedad sale de ahí |
| El trabajo es uno que ya se aprobó | Las medidas y el ritmo que la frase no dice salen de ahí |
| Piden un trabajo, una herramienta o un material que aún no se sabe | Sale lo más parecido y se cuenta la petición: *Lo que aún no sabe hacer*, en *Aprendizaje* |
| Es la primera vez que se renderiza una clase de escena | Se mide con cuántas muestras basta, y las siguientes usan esa cifra |
| Un objeto no existe | Sale el bulto y se cuenta la petición. Al pasar del umbral, se puede modelar desde *Aprendizaje* |

Se opina en *Aprendizaje* del panel, o con `python herramientas/memoria.py aprueba <id>` y `rechaza <id>`. Rechazar una escena recoloca lo que el JSON deja
libre; lo que tiene `posicion` se queda donde está. A quien haya salido mal se le rechaza a él.

## Lo que conviene saber

- **La semilla decide lo que no se dice.** La misma petición da siempre la misma persona, y pedirle otra ropa no le cambia la cara.
- **Los extras son ocho personas en tres posturas**, con altura, giro y colores propios. En una multitud grande habrá caras repetidas.
- **La lluvia no usa el sistema de partículas**, sino Geometry Nodes: cada gota depende solo del fotograma. Así se puede repartir el render
  entre máquinas sin guardar una simulación.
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

`escena.py` lo monta todo · `variacion.py` del JSON a la ficha, y las semillas · `prendas.py` vestido y reloj · `estados.py` barro, mojado y
polvo · `libreria.py` y `objetos.py` los objetos · `formas.py` piezas y materiales · `modulos.py` escenarios · `clima.py` cielo, lluvia y suelo ·
`trabajos.py` de la frase al trabajo, `tierra.py` el hoyo y el montón, `faena.py` el cuerpo y la herramienta · `acciones.py` · `extras.py` · `reemplaza.py` · `maestro.py` los principales · `medidas.py` lo que se mide de cada escena · `comprueba_escena.py` · fuera de aquí,
`herramientas/principales.py` (la galería) y `herramientas/memoria.py` · las pruebas sin Blender, `prueba_estudio_escena.py`, `prueba_trabajos.py`,
`prueba_principales.py` y `prueba_memoria.py`, en `panel/pruebas/`.
