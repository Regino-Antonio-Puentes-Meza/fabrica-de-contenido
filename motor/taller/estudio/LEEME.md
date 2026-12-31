# El estudio de Blender

Convierte a una persona (una ficha de `motor/taller/fichas/`, o una frase) en un `.blend` con todo nativo de Blender: ojos con córnea,
pestañas y pelo de verdad, piel con SSS, esqueleto de Rigify, posturas, agarre, cámaras, multitudes y escenarios.

**Lo usan los vídeos en «3D realista»**: `herramientas/realista.py` monta con esto cada acto y lo pinta con Cycles (la guía del director, en la skill
`estilo-realista`). Los demás estilos pintan con three.js los `.glb` de `motor/modelos/`, y un `.glb` no guarda ni Hair Curves, ni Rigify, ni
restricciones, ni Geometry Nodes, ni SSS.

**Key, Regi y los demás principales** son fijos: su maestro lo hace `maestro.py` y quién hay lo dice `python herramientas/principales.py` (`ESCENAS.md`).

**Para montar una escena entera a partir de un JSON** (escenario, clima, objetos, personajes y cámaras), `ESCENAS.md`.

## Instalarlo

Blender 4.5, la extensión MPFB y cinco paquetes de MakeHuman (CC0): 1 GB que bajar y 3 GB de disco. Rigify y los nodos de pelo vienen con Blender.
Para pintar hace falta una tarjeta; sin ella funciona, pero tarda diez veces más. `python3 herramientas/taller.py` dice qué hay y qué falta.

```bash
mkdir -p ~/taller-3d/bajadas && cd ~/taller-3d
curl -LO https://download.blender.org/release/Blender4.5/blender-4.5.18-linux-x64.tar.xz && tar xf blender-4.5.18-linux-x64.tar.xz
for p in sistema hair01 shoes01 faceunits01 visemes02; do mkdir -p bajadas/$p/x; done
# de https://static.makehumancommunity.org/assets/assetpacks.html, el .zip CC0 de cada paquete, en su carpeta como a.zip («sistema» es «makehuman_system_assets»)
for p in sistema hair01 shoes01 faceunits01 visemes02; do unzip -q bajadas/$p/a.zip -d bajadas/$p/x; done
# de https://extensions.blender.org/add-ons/mpfb/, el .zip de la extensión
blender-4.5.18-linux-x64/blender --command extension install-file --repo user_default --enable <mpfb.zip>
```

**El panel tiene que poder verlo.** Lo busca en la carpeta personal del usuario con el que corre. Instalado como servicio, corre con el usuario `fabrica`,
que no ve la carpeta de nadie más: o se instala con ese usuario, o se ponen en el servicio `FABRICA_BLENDER` (el ejecutable), `FABRICA_PIEZAS` (la
carpeta `bajadas`) y `FABRICA_LIBRERIA` (la de lo ya hecho), en un sitio que pueda leer, y escribir en la librería. Si algo falta, el estilo
sale en el panel como «Aquí no», con el motivo.

## Las órdenes

```bash
B=~/taller-3d/blender-4.5.18-linux-x64/blender; T=motor/taller; S=~/estudio3d/lola
$B -b --python $T/estudio/capa.py -- $T/fichas/lola.json $S --foto cuerpo cara                  # el personaje: lola.blend, y dos fotos
$B -b --python $T/estudio/capa.py -- "hombre mayor, piel oscura, traje gris" $S --id jefe       # o de una frase, o de un JSON (ESCENAS.md)
$B -b --python $T/estudio/escenarios.py -- $S/lola.blend $S estudio                             # o urbano, o naturaleza; y una postura
$B -b $S/lola.blend --python $T/estudio/multitud.py -- $S/multitud.blend --variantes 8 --semilla 1
$B -b $S/lola.blend --python $T/estudio/comprueba.py                                            # vale para cualquiera de los .blend
```

El peinado sale del pelo de la ficha; para otro, `"estudio": {"peinado": "melena" | "largo" | "corto" | "rapado" | "afro" | "coleta" | "mono_alto" | "mono_bajo" | "trenza" | "trenzas" | "rizado_largo" | "ondulado_corto"}`.
Los escenarios enlazan `lola.blend` con ruta relativa: tienen que quedarse en la misma carpeta.

## Dónde está cada cosa al abrirlo

| Qué | Dónde se toca |
|---|---|
| Rasgos (`rasgo_*`, de -1 a 1), gestos (0 a 1), mirada (`mira_x`, `mira_y`) | Objeto `Cara_mandos`, *Custom Properties* |
| Piel, pelo, ojos y ropa: sus colores, `canas`, `rubor` | Rig, *Custom Properties*: `color_piel`, `color_pelo`, `color_arriba`… Con alfa 0, el de serie |
| Prendas y peinados | Colección *Malla*: cada pieza dice cuál es en `pieza`. Los que no lleva están ocultos |
| Postura | Rig, editor NLA: una pista `postura · …` abierta y las demás silenciadas. También están en la Pose Library |
| Brazos por FK (como vienen) o por IK | `IK_FK` de `upper_arm_parent.L/R` (en el derecho lo mueve `alcance`) |
| Coger algo | Rig: `alcance` (llega la mano), `agarre` (cierra los dedos y, desde 0,6, el objeto la sigue) y `radio_objeto`. Dónde, el Empty `Agarre_objeto` |
| Cámaras | `Grua_orbita` (giro Z y altura) y `Vuelo_dron` (la curva). Las dos miran a `Pivote_personaje` y enfocan la cabeza |
| Multitud | Objeto `Reparto_multitud`, modificador *Multitud*: semilla, separación, densidad, altura y giro |

## Lo que no es como se podría esperar

- **Los Shape Keys no varían dentro de «Instance on Points»**: las copias comparten la malla. Los rasgos y las posturas se hornean antes en
  unas cuantas variantes, y el nodo elige una por copia; altura, giro y colores sí son propios de cada una.
- **El giro de la multitud es en Z**, que en Blender es el eje vertical (en three.js o Unity sería Y).
- **La mano llega al objeto por el IK que ya trae Rigify**, no por uno añadido: el mando `hand_ik.R` copia sitio y giro del Empty.
- **Los controles de Rigify en el panel lateral** salen de un script que va en el `.blend`: al abrirlo, Blender pide permiso. Los drivers no lo necesitan.
- **El pelo (`Principled Hair`) y la córnea están pensados para Cycles**; en EEVEE se ven peor.

## Los ficheros

`reparto.py` lee lo que se pide de cada uno · `facciones.py` lo que se dice de su cara · `variacion.py` lo parte en cuerpo y capa · `hazlo.py` hace el cuerpo · `armario.py` le añade ropa y pelo ·
`capa.py` le pone la capa · `rasgos.py` los rasgos de la cara · `prendas.py` lo que se cose · `cara.py` ojos, pestañas y labios · `pelo.py` pelo, moños y cejas · `barba.py` barba y bigote · `materiales.py` · `arrugas.py` las de los años ·
`esqueleto.py` Rigify y posturas · `agarre.py` · `camaras.py` · `escenarios.py` · `multitud.py` · `comprueba.py` lo que se mide ·
`maestro.py` los principales, congelados · `movimiento.py` y `actuacion.py`, cómo se mueve y qué cara pone (`OBRAS.md`) · `comprueba_movimiento.py` ·
**De una frase a la escena** (`ESCENAS.md`): `escena.py` y `obra.py` son las dos puertas · `indicacion.py` lee la frase, `pedido.py` pone lo que falta, `valida.py` dice si sale antes de montarla y `tipos.py` cuánto mide y pesa lo que se nombra ·
`cortes.py` corta ropa a la medida de un cuerpo, `costura.py` hace que un vestido largo salga en cualquiera, y `retoques.py` retoca a cada uno al traerlo: el pelo justo, una prenda que se sale por encima de otra, la falda que se posa, el dibujo de una tela · `melena.py` mueve el pelo suelto ·
`lugares.py`, `paisaje.py` y `arboles.py`, el sitio · `parajes.py` reparte el agua: `agua.py` y `ribera.py` la que corre, `mar.py` las olas, `superficie.py` cómo se ve · `clima.py` y `tiempo.py`, la hora y el tiempo; `gotas.py` y `nube.py`, la lluvia ·
`trabajos.py`, `tierra.py` y `faena.py`, cavar; `golpes.py`, `escarba.py` y `cazo.py`, con el pico, con las manos y a cubos · `huellas.py` ·
`agarres.py` por dónde se coge cada cosa · `agarrado.py` cómo se coge lo que no está en esa tabla, midiéndolo a ello y a la mano · `manejo.py` cogerla, llevarla y darla · `conversa.py` las manos de quien habla o está a una mesa ·
`revisor.py` mira la escena montada fotograma a fotograma y para el render final si algo flota, se clava o se atraviesa · `solidos.py` sus cuentas de mallas, con el árbol de Blender o sin él · `asientos.py` en qué se sienta cada uno, y dónde · `corros.py` la gente que está junta · `gentio.py` la multitud · `equilibrio.py` de pie sobre algo que flota · `marcha.py` en un vehículo · `medidas.py` lo que se mide de todo ello ·
`formas.py` las piezas con que se hacen los objetos · `objetos.py` los de la casa · `libreria.py` los deja en su `.blend` · `modela.py` mide y fotografía uno nuevo ·
`encuadre.py` los planos de un vídeo, la luz de las caras y qué se ve de cada boca · `rueda.py` lo que pinta: solo pide Blender ·
`viaje.py` deja un acto en un solo `.blend`, con todo dentro y sin rutas de nadie, para pintarlo en otra máquina; y junta varios en un paquete donde la gente va una sola vez.
