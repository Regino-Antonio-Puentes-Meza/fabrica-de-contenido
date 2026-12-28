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

La librería va en `~/estudio3d/libreria` (otra, con `--libreria`): `objetos/`, `personajes/`, `extras/` y `hdri/`. Si no hay objetos, los
hace. Un cuerpo nuevo tarda medio minuto, y vestirlo con algo que aún no tenía, unos diez o quince segundos; después se reutiliza. En la carpeta de salida quedan `informe.json` (qué se usó
y todos los avisos) y, si falta algo, `pendientes.log`. Un render cortado sigue por donde iba.

## Lo que entiende el JSON

| Campo | Valores |
|---|---|
| `escenario.tipo` | `tunel_construccion`, `obra`, `via`, `interior`, `bosque`, `industrial`, `vacio` (y sinónimos: calle, túnel, nave…) |
| `escenario.modulos` | Se suman a los del tipo: `tunel_base`, `tubos_industriales`, `andamios`, `terreno_obra`, `edificio_obra`, `agua_estancada`, `urbano`, `vehiculos_aparcados`, `bosque`, `interior`, `industrial` |
| `clima` | `condicion`: soleado, despejado, nublado, lluvia, tormenta, niebla. `hora_dia`: amanecer, manana, mediodia, tarde, atardecer, noche. `intensidad` 0–1. `hdri`: nombre de un fichero de `hdri/` |
| `camara.secuencia` | `orbital_360`, `contrapicado`, `dron_aereo`, `picado`, `estatica`, `primer_plano`, `travelling`, `acercamiento`, `seguimiento` |
| `personajes[]`, `reparto` | Quién es, cómo va y cómo actúa: la sección siguiente |
| `ropa.estado` | `barro`, `mojado`, `polvo`, de 0 a 1; o `[0.1, 0.9]` para que cambie durante el plano. Lo que no se diga sale del clima y del suelo |
| `animacion` | Con herramienta: `excavar_con_pala`, `picar`. De moverse: `pasear`, `caminar`, `trotar`, `correr`, `esprintar`, `saltar`, `agacharse`, `sentarse`, `esperar`, `caminar de lado izquierda` (o `derecha`), `cruza izquierda`, `retroceder`, solas o con su actuación (`correr asustada`). De gesto: `saludar`, `explicar`, `celebrar`, `pensar` |
| `ordenes` | En vez de `animacion`, varias cosas seguidas: `[["camina", {"metros": 3}], ["espera", {"seg": 1}], ["corre", {"a": [0, -8]}]]`. Todo lo de `mueve` en `OBRAS.md` vale, también `dirige` con su vector |
| `gestos`, `expresion`, `dice` | `[["saluda", 0.5, 1.6]]`; `"sorpresa"` o `[[0, "neutro"], [2, "sorpresa"]]`; `"Hola."` o `[[1.0, "Hola."]]`. Sin decir nada, la cara está neutra y parpadea |
| `objetos[]` | `posicion`, `rotacion_y` (el giro sobre la vertical, que en Blender es Z), `escala`, `estado`, `tamano` (del bulto pendiente). Sin `posicion`, se busca sitio libre |
| `objetos[].constraint` | `mano_derecha`, `mano_izquierda`, `cabeza`, `espalda`. Si anda, la mano ocupada no se mece y lo que lleva va con el cuerpo |
| `multitud` | `activa`, `cantidad`, `rango_seeds`, `zona` [x0, x1, y0, y1] |
| `superficie` | `tipo`: tierra_mojada, barro, asfalto, hormigon, hierba, arena, nieve. `charcos` y `barro_en_piso` 0–1 |

Medidas en metros. El personaje mira a -y, y el fondo queda en +y.

## Los personajes, por indicaciones

No hay un elenco. El cuerpo es genérico y todo lo demás se le pone encima al montar la escena. Se puede pedir de tres maneras, y mezclarlas:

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
| `descripcion` | Una frase en español. Cada color es de lo último que se ha nombrado. Lo que no existe (barba, chaleco…) o no se entiende se avisa |
| `sexo` | `hombre` o `mujer`. Si no se dice, sale de la frase, del nombre o de la semilla |
| `rasgos` | `tono_piel` (de `muy_claro` a `muy_oscuro`, o `#rrggbb`), `ojos`, `labios`, `cabello_estilo`, `cabello_color`, `cabello_largo` (`corto`, `hombros`, `largo`, `cintura`, o 0–1), `canas` 0–1, `gafas`, `bigote`, `edad`, `altura` (metros, o 1,05), `cuerpo_complexion` (delgado, normal, atletico, robusto, corpulento, gordo, embarazada). `cabello_estilo`: corto, degradado, rapado, calvo, melena, largo, rizado_largo, rizos, afro, coleta, trenza (una, a la espalda) o trenzas (dos, delante); `cabello_color`, natural o teñido. Sin decirlo, el pelo y los ojos salen acordes con la piel |
| `rasgos`, la cara | `rostro_variacion` 0–1 (0,55 de serie), y sueltos de -1 a 1: `ojos_grandes`, `nariz_ancha`, `menton_saliente`, `pomulos`… (todos, en `rasgos.py`) |
| `ropa.estilo` | `casual`, `formal`, `uniforme`, `trabajo`, `deportivo`, `epoca`. Qué se pone dentro del estilo lo elige la semilla |
| `ropa.prenda` | `camiseta`, `camiseta_larga`, `camisa`, `chaqueta`, `traje`, `overol_industrial`, `vestido` (`vestido_largo`, `vestido_corto`), `tunica`, `toga` |
| `ropa.abajo`, `ropa.calzado` | `vaquero`, `pantalon`, `falda`, `corto`, `mallas` · `zapatillas`, `zapatos`, `botines`, `botas`, `bailarinas`, `sandalias`, `descalzo`. Se combinan con cualquier parte de arriba: la camiseta va por dentro de la falda; las botas, por fuera del pantalón y por dentro del overol. `corto` es un vaquero cortado por encima de la rodilla |
| Colores de la ropa | `color`, `color2` (la camisa de debajo, el cinturón), `color_abajo`, `color_calzado`: por nombre, con «claro» u «oscuro», o `#rrggbb`. `patron`: `rayas`, de `color` y `color2` (blancas, si no se dice) |
| `actuacion` | `nervioso`, `confiado`, `miedo`, `enfadado`, `timido`, `relajado`, `cansado`, `triste`, `alegre`, `prisa`, `orgulloso`, `sigiloso`, `mayor` y sus sinónimos; con «muy» o «un poco»; con el verbo (`"correr asustado"`); mezclada (`{"nervioso": 0.6, "cansado": 0.4}`); o por tramos (`[[0, "caminar confiado"], [3, "correr asustado"]]`) |
| `seed` | Decide todo lo que no se diga. Sin ella, cada escena tiene la suya: el mismo nombre en otra escena es otra persona |
| `libreria_base` | Para partir de una persona hecha: `ref_hombre`, `ref_mujer` o una de `motor/taller/fichas/`. Lo que no se pida queda como en su ficha |

### Recurrentes

Con `"recurrente": true`, la primera escena guarda quién salió en `reparto.json`, junto a la carpeta de salida (otro sitio, con `--reparto`), y las
demás lo repiten exacto: cara, piel, pelo y ropa. Si una escena pide otra cosa, avisa y no hace caso. Para cambiarlo hay que decirlo, y vale
para esa escena:

```json
{"personaje_id": "ana", "recurrente": true, "cambios": "cambio de ropa: traje negro"}
{"personaje_id": "ana", "recurrente": true, "cambios": {"envejece": 30}}
```

### Cómo está hecho

| Qué | Con qué |
|---|---|
| El cuerpo: sexo, complexión, edad y cara de partida | Una malla y un rig, que se fabrican una vez y comparten todos los que coincidan |
| Piel, labios, pelo, ojos, canas y ropa | Propiedades del rig (`color_piel`, `color_arriba`…). Un driver las lleva a cada pieza y el material las lee |
| La cara | Shape Keys `rasgo_*`. La altura es la escala del rig |
| Prendas y peinados | El armario del cuerpo: se añaden la primera vez que alguien los pide y se encienden o apagan. Cada prenda esconde su piel con un Mask |
| La actuación | Una pista NLA `locomoción` y, encima, una por estilo que se suma. La influencia es cuánto pesa |

Todo sigue siendo editable en el `.blend` de la escena: están en las propiedades del rig y en su editor NLA.

Un personaje suelto, para verlo antes: `$B -b --python $E/capa.py -- "hombre calvo con bigote, traje azul" $S --foto cuerpo cara`.

## Añadir un objeto

Guardar `objetos/<nombre>.blend` con una colección `<nombre>`: suelo en z = 0, centro en el origen, frente hacia -y. Desde ahí lo
encuentran las escenas nuevas; en las ya montadas, `reemplaza.py` cambia el bulto sin tocar su sitio, su animación ni las cámaras.

## Lo que conviene saber

- **La semilla decide lo que no se dice.** La misma petición da siempre la misma persona, y pedirle otra ropa no le cambia la cara.
- **Los extras son ocho personas en tres posturas**, con altura, giro y colores propios. En una multitud grande habrá caras repetidas.
- **La lluvia no usa el sistema de partículas**, sino Geometry Nodes: cada gota depende solo del fotograma. Así se puede repartir el render
  entre máquinas sin guardar una simulación.
- **Sin HDRI, el cielo se hace con nodos** y queda dicho en el informe.
- **Con una herramienta, las manos van por IK a su mango y la herramienta va por Child Of a la mano.**
- **Las cámaras esquivan los obstáculos**: suben o se acercan. En un sitio muy lleno, la órbita sale más cerrada.
- **La fábrica aún no lo usa**: ni el panel ni los encargos lo ofrecen. Se lanza a mano.

- **Lo fabricado se guarda y no se rehace solo.** Si se cambia el código de un personaje, una acción o un objeto, hay que borrar su carpeta
  en la librería (`personajes/`, `extras/`, `objetos/`) para que salga con el cambio.
- **Pide memoria y paciencia.** Con 24 extras, el render llega a 5 GB. En una RTX 3050, la previa va a unos 7 s por fotograma.

## Los ficheros

`escena.py` lo monta todo · `variacion.py` del JSON a la ficha, y las semillas · `prendas.py` vestido y reloj · `estados.py` barro, mojado y
polvo · `libreria.py` y `objetos.py` los objetos · `formas.py` piezas y materiales · `modulos.py` escenarios · `clima.py` cielo, lluvia y suelo ·
`acciones.py` · `extras.py` · `reemplaza.py` · `comprueba_escena.py` · la prueba sin Blender, `panel/pruebas/prueba_estudio_escena.py`.
