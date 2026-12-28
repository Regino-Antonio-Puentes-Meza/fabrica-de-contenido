# El modo «3D realista»: de un JSON a una escena

Un orquestador entrega un JSON y `escena.py` devuelve un `.blend` con el escenario, el clima, los personajes, los objetos y las cámaras
ya resueltos. No está atado a ningún tema: lo que hay se usa, y lo que no hay sale marcado como pendiente en vez de fallar.

Ejemplos para copiar, en `ejemplos/`: una obra con lluvia, una calle al atardecer con gente y una nave de noche con tormenta.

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
hace. Un personaje nuevo tarda en torno a un minuto la primera vez; después se reutiliza. En la carpeta de salida quedan `informe.json` (qué se usó
y todos los avisos) y, si falta algo, `pendientes.log`. Un render cortado sigue por donde iba.

## Lo que entiende el JSON

| Campo | Valores |
|---|---|
| `escenario.tipo` | `tunel_construccion`, `obra`, `via`, `interior`, `bosque`, `industrial`, `vacio` (y sinónimos: calle, túnel, nave…) |
| `escenario.modulos` | Se suman a los del tipo: `tunel_base`, `tubos_industriales`, `andamios`, `terreno_obra`, `edificio_obra`, `agua_estancada`, `urbano`, `vehiculos_aparcados`, `bosque`, `interior`, `industrial` |
| `clima` | `condicion`: soleado, despejado, nublado, lluvia, tormenta, niebla. `hora_dia`: amanecer, manana, mediodia, tarde, atardecer, noche. `intensidad` 0–1. `hdri`: nombre de un fichero de `hdri/` |
| `camara.secuencia` | `orbital_360`, `contrapicado`, `dron_aereo`, `picado`, `estatica`, `primer_plano`, `travelling`, `acercamiento`, `seguimiento` |
| `personajes[].libreria_base` | `ref_hombre`, `ref_mujer` o cualquier persona de `motor/taller/fichas/`. `personaje_ref_h3` es `ref_hombre` |
| `rasgos` | `rostro_variacion` 0–1 (0, la cara de la base), `cabello_estilo` (peinado_color), `cuerpo_complexion`, `edad_factor`, `tono_piel` |
| `ropa.prenda` | `overol_industrial`, `camiseta`, `camiseta_larga`, `camisa`, `chaqueta`, `traje`, `vestido`; `color`, por nombre o `#rrggbb` |
| `ropa.estado` | `barro`, `mojado`, `polvo`, de 0 a 1; o `[0.1, 0.9]` para que cambie durante el plano. Lo que no se diga sale del clima y del suelo |
| `animacion` | Con herramienta: `excavar_con_pala`, `picar`. De moverse: `pasear`, `caminar`, `trotar`, `correr`, `esprintar`, `saltar`, `agacharse`, `sentarse`, `esperar`, `caminar de lado izquierda` (o `derecha`), `cruza izquierda`, `retroceder`, solas o con un ánimo (`correr asustada`). De gesto: `saludar`, `explicar`, `celebrar`, `pensar` |
| `ordenes` | En vez de `animacion`, varias cosas seguidas: `[["camina", {"metros": 3}], ["espera", {"seg": 1}], ["corre", {"a": [0, -8]}]]`. Todo lo de `mueve` en `OBRAS.md` vale, también `dirige` con su vector |
| `gestos`, `expresion`, `dice` | `[["saluda", 0.5, 1.6]]`; `"sorpresa"` o `[[0, "neutro"], [2, "sorpresa"]]`; `"Hola."` o `[[1.0, "Hola."]]`. Sin decir nada, la cara está neutra y parpadea |
| `objetos[]` | `posicion`, `rotacion_y` (el giro sobre la vertical, que en Blender es Z), `escala`, `estado`, `tamano` (del bulto pendiente). Sin `posicion`, se busca sitio libre |
| `objetos[].constraint` | `mano_derecha`, `mano_izquierda`, `cabeza`, `espalda`. Si anda, la mano ocupada no se mece y lo que lleva va con el cuerpo |
| `multitud` | `activa`, `cantidad`, `rango_seeds`, `zona` [x0, x1, y0, y1] |
| `superficie` | `tipo`: tierra_mojada, barro, asfalto, hormigon, hierba, arena, nieve. `charcos` y `barro_en_piso` 0–1 |

Medidas en metros. El personaje mira a -y, y el fondo queda en +y.

## Añadir un objeto

Guardar `objetos/<nombre>.blend` con una colección `<nombre>`: suelo en z = 0, centro en el origen, frente hacia -y. Desde ahí lo
encuentran las escenas nuevas; en las ya montadas, `reemplaza.py` cambia el bulto sin tocar su sitio, su animación ni las cámaras.

## Lo que conviene saber

- **La semilla decide la persona.** La misma petición da siempre la misma cara y el mismo cuerpo.
- **Los extras salen de ocho cuerpos en tres posturas**, con altura, giro y colores propios. En una multitud grande habrá caras repetidas.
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
