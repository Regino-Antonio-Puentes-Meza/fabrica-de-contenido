# El estudio de Blender

Convierte a una persona (una ficha de `motor/taller/fichas/`, o una frase) en un `.blend` con todo nativo de Blender: ojos con córnea,
pestañas y pelo de verdad, piel con SSS, esqueleto de Rigify, posturas, agarre, cámaras, multitudes y escenarios.

**No es lo que usan los vídeos.** La fábrica pinta con three.js los `.glb` de `motor/modelos/`, y un `.glb` no guarda ni Hair Curves, ni
Rigify, ni restricciones, ni Geometry Nodes, ni SSS. Esto sirve para renderizar con Blender (Cycles) y como referencia de acabado.

Pide Blender 4.5 con la extensión MPFB y las piezas de MakeHuman, lo mismo que `persona.py`. Rigify y los nodos de pelo vienen con Blender.

**Para montar una escena entera a partir de un JSON** (escenario, clima, objetos, personajes y cámaras), `ESCENAS.md`.

## Las órdenes

```bash
B=~/taller-3d/blender-4.5.18-linux-x64/blender; T=motor/taller; S=~/estudio3d/lola
$B -b --python $T/estudio/capa.py -- $T/fichas/lola.json $S --foto cuerpo cara                  # el personaje: lola.blend, y dos fotos
$B -b --python $T/estudio/capa.py -- "hombre mayor, piel oscura, traje gris" $S --id jefe       # o de una frase, o de un JSON (ESCENAS.md)
$B -b --python $T/estudio/escenarios.py -- $S/lola.blend $S estudio                             # o urbano, o naturaleza; y una postura
$B -b $S/lola.blend --python $T/estudio/multitud.py -- $S/multitud.blend --variantes 8 --semilla 1
$B -b $S/lola.blend --python $T/estudio/comprueba.py                                            # vale para cualquiera de los .blend
```

El peinado sale del pelo de la ficha; para otro, `"estudio": {"peinado": "melena" | "largo" | "corto" | "rapado" | "afro" | "coleta" | "trenza" | "trenzas" | "rizado_largo"}`.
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

`reparto.py` lee lo que se pide de cada uno · `variacion.py` lo parte en cuerpo y capa · `hazlo.py` hace el cuerpo · `armario.py` le añade ropa y pelo ·
`capa.py` le pone la capa · `rasgos.py` los rasgos de la cara · `prendas.py` lo que se cose · `cara.py` ojos, pestañas y labios · `pelo.py` pelo, cejas y bigote · `materiales.py` ·
`esqueleto.py` Rigify y posturas · `agarre.py` · `camaras.py` · `escenarios.py` · `multitud.py` · `comprueba.py` lo que se mide ·
`movimiento.py` y `actuacion.py`, cómo se mueve y qué cara pone (`OBRAS.md`) · `comprueba_movimiento.py`.
