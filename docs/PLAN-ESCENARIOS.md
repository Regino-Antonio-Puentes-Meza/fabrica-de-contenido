# Plan: el decorado del «3D» animado, con el material de los personajes nuevos

Estado (1-1-2027): hechas las dos plazas de prueba, la galería de escenarios y la forma de eliminarlos. **El dueño eligió el fieltro, tal
como está** (§ 1): los vídeos nuevos en 3D nacen con él, salvo que se elija para ellos un escenario de otro material. «3D realista» no se ha tocado, los vídeos ya
hechos no cambian (cada uno lleva su copia del motor) y todo está sin commit.

El «3D» animado no lo pinta Blender, sino el motor de la casa (`motor/src`, `motor/kit`). Por eso el tejido no es un mapa de normales: es la misma fibra de los
muñecos, calculada en el material (`motor/src/telas.js`).

## 1. Fieltro o liso

La comparación, con los nueve muñecos y tres luces: `docs/foto-personajes/13-la-plaza.jpg`. Las dos plazas están además en el panel, en **Escenarios**.

| | Como es hoy | A · Fieltro | B · Liso y mate |
|---|---|---|---|
| Lo que tarda la tarjeta gráfica en pintar un fotograma | 112 ms | 133 ms (+19 %) | 124 ms (+11 %) |
| Con los cinco de fieltro | Chocan: caras planas contra tela | Son de la misma tela | El muñeco tiene tejido y su mundo no |
| Con los cuatro de «Semillas» | Chocan | Destacan: ellos lisos, el fondo con fibra | Son de la misma familia |
| Suelos y paredes grandes | Dibujo pintado | Tienen fibra: no se ven vacíos | Un solo color: en un plano abierto se ven vacíos |
| Si nos distingue | Es el aspecto que se quiso dejar atrás | Un mundo cosido, como sus personajes | Se acerca al 3D infantil de siempre |

Medido en vertical (720 × 1280), con cinco muñecos en la plaza, en el ordenador del dueño (tarjeta integrada), con las versiones abiertas a la vez y pintando por
turnos los mismos doce instantes. Dos veces, con el mismo resultado. Antes ponía +13 % y +5 %: se habían medido una detrás de otra, y este ordenador va a ratos más
lento. Falta medirlo en una máquina alquilada.

**De dónde sale el 19 %**: unos 8,5 puntos son las formas redondas (un tercio más de triángulos); 2, la luz más suave; y 8,5, la fibra, que se calcula en cada punto de
la imagen. Las puntadas no se notan. El procesador tarda lo mismo: todo es trabajo de la tarjeta.

**Recomendación: fieltro.** Va bien con las dos familias de muñecos, llena los suelos y las paredes y es lo que más nos separa del 3D infantil de siempre. Cuesta un poco más de pintar.

**Elegido el 1-1-2027: fieltro.** Lo dice una palabra, `DE_SERIE` en `herramientas/escenarios_guardados.py`, y solo vale para los vídeos nuevos en 3D. El liso se queda
como opción: son las mismas formas, así que no hay que mantener dos juegos de piezas.

### La plaza de un pueblo paisa (1-1-2027)

La pidió el dueño, a la manera de Jardín y Jericó: `docs/foto-personajes/15-plaza-paisa.jpg` y, en la galería, «Plaza pueblo paisa». Las dos plazas de prueba siguen igual.

- **Son piezas, no un fondo**: quince nuevas en `motor/kit/pueblo.js`, todas desde cero, más la textura `empedrado` y el fondo `cafetal`. El director las combina con otras palabras: otra
  cuadra, otros colores, el kiosco en vez de la fuente.
- **Está en fieltro**, el material elegido. Las piezas se han mirado también en liso y valen igual.
- **Cuesta** 122 ms por fotograma contra 114 de la plaza de fieltro (+7 %), con cinco muñecos, en 720 × 1280, las dos por turnos en la misma página.
- **No copia ningún edificio de verdad**: la iglesia es inventada.

### Fieltro con un toque realista: probado y descartado (1-1-2027)

El dueño pidió ver el fieltro «con un tinte de un poco de escenas realistas»: sol más bajo, fondo desenfocado, paredes con uso, empedrado con relieve y una noche con las ventanas
encendidas. Vio la comparación de día, al atardecer y de noche, y prefirió el de ahora. El motor nunca lo llevó. No volver a proponerlo.

## 2. Qué se adapta, y en qué orden

**Cómo se ha ordenado.** Lo correcto sería por las veces que sale cada pieza, pero en este ordenador no hay ningún vídeo con que contarlo. Así que el orden de abajo
es un criterio, no una medida: lo que desentona a la vista (las 153 piezas se han mirado en fieltro), lo que ocupa en pantalla y en cuántas clases de
historia cabe. Donde estén los vídeos, `python herramientas/escenarios_guardados.py piezas` dice cuáles salen más; con eso se corrige la lista.

Las 153 piezas llevan ya el material nuevo, con los cantos redondeados, sin haber hecho nada en cada una. Lo que sigue es rehacer **la forma** de las que lo piden.

### Las seis familias que se pidieron

| Familia | Hecho | Falta |
|---|---|---|
| Árboles | El redondo, con frutos o sin ellos | El pino y la palmera |
| Arbustos | `arbusto` | `enredadera`, `planta`, `maceta` |
| Hierba | `hierba` | `juncos`, `trigal` |
| Flores | `flores` | Nada que urja |
| Casas | `casa`, de uno o dos pisos | La de paja (hoy son las mismas tejas, en amarillo) y `choza` |
| Suelo | Hierba, tierra, arena y nieve; el `camino` de tierra; las colinas del fondo | Adoquín, baldosa, hormigón y tablones, que solo llevan la fibra; `carretera`, `paso_cebra`; los otros seis fondos |

Y dos más para cerrar la plaza: `farola` y `banco_calle`.

### Tanda 1 · Completar las seis familias y lo que hay detrás

Cómo se ven hoy: `docs/foto-personajes/14-decorado-que-falta.jpg`. En este orden:

1. **Los fondos**: montañas (su borde sale en escalera), bosque, ciudad, pueblo, muralla y dunas. Y las nubes, que son planas. Salen en casi todos los exteriores,
   de lado a lado.
2. **El pino y la palmera.** El pino son tres conos; las hojas de la palmera, triángulos.
3. **`roca`, `montana` y `colina`.** Con musgo, la roca parece un bocadillo.
4. **`planta`, `maceta`, `enredadera`, `juncos` y `trigal`.** Hojas planas y de pocas caras. Las dos primeras salen en casi todos los interiores.
5. **Los suelos**: adoquín, baldosa, hormigón y tablones con relieve, `carretera` y `paso_cebra`.
6. **`choza`** y el tejado de paja.

### Tanda 2 · La calle

Caras planas y cantos duros, aunque lleven la tela: `coche`, `furgoneta`, `edificio`, `rascacielos`, `semaforo`, `senal`, `cabina`, `banco`, `estatua`, `barco`.

### Tanda 3 · Costuras y relleno

La forma ya vale; ganarían con un pespunte o un cojín más gordo:

- **Muebles**: `sofa`, `cama`, `silla`, `silla_oficina`, `taburete`, `mesa`, `mesa_simple`, `banco_madera`, `estanteria`, `estante`, `escritorio`, `trono`.
- **La casa por dentro**: `puerta`, `puerta_interior`, `puerta_oficina`, `ventana`, `cortina`, `alfombra`, `lampara`, `escalera`, `tarima`.
- **El pueblo**: `valla`, `torre`, `muralla`, `castillo`, `puente`, `pozo`, `molino`, `templo`, `columna`, `puesto`, `kiosco`, `tienda`, `carro`, `cartel`, `buzon`, `papelera`, `contenedor`.

### Se quedan como están

Las otras 86: dinero, oficina, pantallas y objetos pequeños. Con el material les basta. Si la cuenta dice que alguna sale mucho, sube de tanda.

## 3. Con la forma del «3D realista»

**De un solo sentido.** Los objetos de allí no son ficheros 3D: son recetas para Blender, con listas de puntos (un perfil que gira, un tubo que se curva). La forma
se hereda copiando esos puntos a mano en `motor/kit/blandas.js`, más gordos y sin los herrajes finos, con el material de aquí. No hace falta Blender, no se lee
nada de `motor/taller/` al pintar y no se cambia una letra allí.

**Queda apuntado** de dónde viene cada una: en `motor/kit/origenes.json`, y en las hechas para un vídeo, con `origen: 'realista:<objeto>'` en su ficha (`motor/API.md` § 12). Lo
enseñan `python herramientas/aprendizaje.py origenes` y la pantalla Aprendizaje. Hoy: 21 desde cero, 2 heredadas y 145 con su forma de siempre.

Los 48 objetos de `motor/taller/estudio/objetos.py`, mirados uno a uno (y dos formas de `paisaje.py`):

| | Cuáles | Por qué |
|---|---|---|
| **Hechos** | `poste` → `farola`; `banca` → `banco_calle` | |
| **Sí, en su tanda** | `carro` → `coche`; `camioneta` → `furgoneta` (ruedas, faros y retrovisores; la caja, desde cero); `semaforo`; `senal`; `saco` → `fardo`. De `paisaje.py`: `edifica` → `edificio` (dónde van las ventanas y sus marcos); `palma` → palmera (cómo se tuerce el tronco y caen las hojas) | La silueta de allí es mejor que la nuestra, y al engordarla se mantiene |
| **Si una historia los pide** | `moto`, `camion`, `excavadora`, `carretilla`, `andamio`, `cono`, `bidon`, `generador`, `paraguas`, `cesta`, `botella`, `vaso`, `bandeja`, `pelota`, `pala`, `pico`, `azada`, `rastrillo`, `tubo_acero`, `caja_carton` | El kit no los tiene. Se hacen para ese vídeo con esa forma y, si gustan, entran en el kit |
| **No compensa** | `mesa`, `silla`, `taburete`, `cofre`, `cubo`, `cubo_asa`, `maleta`, `tronco`, `tablon`, `caja_madera`, `valla`, `martillo`, `casco`, `carretilla_vacia` | Los nuestros ya son más gruesos y se leen mejor |
| **No sirven** | `arbol`, `pino`, `arbolito`, `roca`, `pedrusco`, `monton_tierra`, `flor` | Su gracia es el detalle: miles de hojas, relieve de piedra. Sin él no queda nada |

## 4. La galería: qué se guarda y qué se puede hacer

Un escenario guardado es una copia de un plató, con las piezas suyas que importa. El motor no se guarda con él: pone el de cada vídeo.

```
<datos del panel>/escenarios/
  la_cocina_de_la_abuela/
    ficha.json               quién es
    platos/cocina.js         el plató
    piezas/horno.js          lo suyo que importa
    general.jpg cerca.jpg tarde.jpg noche.jpg      sus fotos (un interior, solo las dos primeras)
    banco.jpg                la que le hizo el banco de pruebas, mientras no tenga las suyas
  usos.jsonl                 {escenario, video, fecha}: una fila por vídeo que lo usa
  eliminados.jsonl           qué se borró y por qué. El rastro, sin los ficheros
  estado.json                los rechazados a mano, los recuperados y los de la fábrica que se quitaron
motor/escenarios/            los que trae la fábrica: la plaza de fieltro, la lisa y la del pueblo paisa
```

| `ficha.json` | Qué es |
|---|---|
| `id`, `nombre`, `nota` | La nota la lee el director: para qué sirve ese sitio |
| `categorias` | `urbano`, `naturaleza`, `interior`, `medieval`, `fantasia`, `trabajo`, `otros`. Si no se ponen, se proponen por sus piezas |
| `decorado` | `fieltro`, `liso` o `clasico`. De aquí sale si es del estilo nuevo o del antiguo |
| `luz`, `interior`, `plato` | Su hora del día, si es una sala y cuál es su fichero |
| `piezas` | Las del kit y cuántas de cada una |
| `piezas_propias` | Las hechas para él, y si su forma es heredada o desde cero |
| `origen`, `creado` | De qué vídeo y qué plató salió, y cuándo |

Cuántas veces se ha usado, la última, en qué vídeos y si está rechazado no se escriben en la ficha: se calculan al leerla.

| Se puede | Qué pasa |
|---|---|
| **Guardar** | Desde la pantalla Escenarios, con cualquier plató de un vídeo en 3D. Si usa una imagen de ese vídeo o algo de fuera de su escena, dice por qué no puede |
| **Usar** | En el Estudio, hasta 4 por vídeo y todos del mismo material, viéndolo antes de cerca. Solo en 3D. Si no se elige ninguno, todos los sitios salen del guion: al director no se le nombra ninguno guardado |
| **Variar en un vídeo** | La base no se toca: en `escena/platos/<id>.js` se cambian la hora, la niebla y las piezas que se ponen o se quitan, solo para ese vídeo |
| **Pasar al estilo nuevo** | Las mismas piezas en el mismo sitio, con otro material. Se le rehacen las fotos |
| **Rechazar** | Lo hace el revisor en su crítica, o una persona. Queda bloqueado: no se puede usar |
| **Recuperar** | Una persona dice que sí vale |
| **Eliminar** | Con su foto y la pregunta. Se borran sus ficheros para siempre; los vídeos que lo usaban llevan su copia. El revisor nunca borra |

## 5. Lo que decide el dueño

| | Pregunta | Recomendación |
|---|---|---|
| E1 | ¿Fieltro o liso? | **Decidido (1-1-2027): fieltro, como está** |
| E2 | ¿Se hacen la tanda 1 y la 2 seguidas? | **No**: la 1, con una lámina como la de la plaza, y después la 2 |
| E3 | ¿Lluvia, nieve y viento en el mundo de dibujos? Un escenario guardado puede cambiar de hora y tener niebla, pero no llueve ni nieva: eso no existe en el «3D» animado. Es la D3 de `docs/PLAN-PERSONAJES.md` | **Sí**, después de la tanda 1 |

## 6. Cómo se comprueba

- `python panel/pruebas/prueba_escenarios.py`: guardar, usar, variar, rechazar, recuperar, eliminar, los orígenes y el panel.
- `python panel/pruebas/prueba_motor_repetible.py`: el mismo fotograma sale idéntico dos veces, también en fieltro y en liso.
- **El decorado de siempre no cambia**: 8 fotos de antes y de después, iguales byte a byte (1-1-2027). Al tocar `motor/src` se repite.
- **Cada pieza rehecha** se mira de cerca en la lámina de la plaza o en una suya, con las dos familias de muñecos, y se mide: como mucho, 1,5 veces lo que cuesta hoy.
- **«3D realista»**: la lista de `docs/PLAN-PERSONAJES.md` § 7, sin cambios.

**Lo que aún no se ha comprobado**: un vídeo entero con este decorado, renderizado en una máquina alquilada.
