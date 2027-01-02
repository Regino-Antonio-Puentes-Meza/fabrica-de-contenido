# Plan de trabajo: personajes propios en 3D, y fuera «3D detallado»

Estado: **aprobado** el 31-12-2026, con un cambio: solo se rehace el 3D. El 2D sigue como está y se quita al final, cuando el dueño dé por
bueno un vídeo entero en el 3D nuevo. Todo lo de abajo está sin commit.

Ese mismo día el dueño encargó cinco animales con nombre, que se hicieron en la dirección 1, «Hechos en la fábrica» (fieltro); y, al ver las láminas, pidió que los
cuatro de la dirección 2, «Semillas», fueran **también** principales, con ropa y pelo que se puedan cambiar, voces de distintos países, y que con una frase salieran
otros corrientes en ese estilo. Así que **se quedan las dos direcciones y conviven**: nueve principales, en la galería del panel y en los vídeos 3D.

| Fase | Lo que deja hecho | Tamaño |
|---|---|---|
| F0 | El punto de partida medido, para poder demostrar después qué cambió y qué no | Hecha |
| F1 | Fuera «3D detallado». Quedan 2D, 3D y «3D realista» | Hecha, sin commit |
| F2 | La guía de estilo de los personajes, con láminas en 3D que aprueba el dueño | Elegidas las dos direcciones. Falta escribir la guía |
| F3 | La estructura modular: una ficha por personaje | Hecha: animales, gente y robots, con ropa y pelo |
| F4 | Anulada: era el 2D nuevo | |
| F5 | Los personajes nuevos en 3D | Hechos los nueve, y la gente. Faltan las multitudes |
| F6 | De la frase al personaje: Estudio, galería, multitudes y lo aprendido | Hecha para uno a uno. Faltan Key y Regi, las multitudes y lo aprendido |
| F7 | Todo conectado, los personajes 3D viejos fuera y un vídeo entero de prueba | M |
| F8 | Fuera el 2D. Quedan 3D y «3D realista» | M |

S, menos de una hora de trabajo de Claude; M, de una a dos; L, de dos a cuatro. Es una estimación, hecha con lo que tardan aquí las
pruebas (unos 200 s la tanda entera, medido) y con lo que hay que escribir; no cuenta lo que tarde el dueño en mirar cada muestra. Hasta F7
no se gastan ni voz ni máquinas alquiladas; cupo de Claude, sí.

## 1. Lo que hay, comprobado en el código

1. **«3D realista» usa dos piezas que nacieron con el «3D detallado».** `motor/taller/persona.py` hace el cuerpo de toda su gente
   (lo llama `motor/taller/estudio/escena.py`), y sus ocho fichas de personas (`motor/taller/fichas/`: lola, mateo, amara, bruno, rosa,
   ramon, lucia y leo) le valen como `libreria_base`. **No se borran ni se tocan, ni en un comentario**: los bytes de `persona.py` entran
   en la huella con que «3D realista» reconoce los cuerpos que ya tiene hechos (hoy, `b93368e9ce`). Una letra distinta, y hay que rehacerlos,
   menos los de los personajes principales, que están congelados.
2. **El 3D de hoy no sale de Blender.** Lo dibuja el motor (`motor/src/personaje3d.js`): volúmenes sencillos con la cara del 2D
   proyectada encima. Por eso cuesta lo mismo que el 2D: minutos y céntimos.
3. **Por qué se parecen a los de otros.** Salen de dos sitios que no son nuestros: el aspecto del canal de referencia, que la biblia
   describe y pide (§ 2 y § 5.2: cabeza blanca y casi redonda, contorno grueso ciruela, brazos de palo), y las proporciones de una skill
   pública (`motor/CREDITOS.md`), con la que cualquiera saca los mismos muñecos. Cambiar los dibujos sin cambiar la biblia no bastaría.
4. **Al 2D y al 3D les faltan cosas que el encargo da por hechas.** El sitio a partir de una frase, el clima, coger cada cosa por donde se
   coge y el revisor que mide que nada flote son del «3D realista», en Blender. El 2D y el 3D tienen lo suyo: 153 piezas de escenario,
   7 fondos, 6 luces, 22 efectos, un agente que construye platós, multitudes, el control de labios y el crítico. **No tienen lluvia,
   nieve ni viento.**
5. **No hay revisor de políticas de contenido.** Lo que existe mira el texto, los hashtags, la duración y el formato de cada
   plataforma (`herramientas/plataformas/`, `herramientas/publicacion.py`).
6. **Las pruebas, antes de empezar**: 51 de 51 bien. 25 ejercitan «3D realista».

## 2. Lo que decide el dueño

**Decidido el 31-12-2026: solo se rehace el 3D.** Cuesta lo mismo de pintar que el 2D (173 ms por fotograma el 2D y 161 el 3D, en el ordenador
del dueño) y ahorra dibujar dos veces cada pieza, que era una fase larga. El 2D sigue funcionando, con sus personajes de hoy, hasta F8.

**Decidido también el 31-12-2026:** los personajes 3D, con la opción A (D1: Blender hace el cuerpo base y el motor pinta el vídeo), y los vídeos,
para todos los públicos (D2), con personajes que gusten a los niños.

**Y también el 31-12-2026:** los personajes van en dos direcciones a la vez, «Hechos en la fábrica» (fieltro, diseño cerrado) y «Semillas» (lisos, con ropa y pelo que
se cambian). Las láminas, en `docs/foto-personajes/`: los nueve juntos, en `0-los-nueve.jpg`; las tres direcciones que había, en `estilo-0-los-tres-estilos.jpg`.

**Por decidir:**

| | Pregunta | Recomendación |
|---|---|---|
| D3 | ¿Se añaden lluvia, nieve y viento al mundo de dibujos? | **Sí**, en F7 |
| D4 | ¿Se añade una revisión de contenido infantil antes de publicar? | **Sí**, corta: una lista para el crítico |

**D1.** Las tres formas que había:

| | Cómo es | A favor | En contra |
|---|---|---|---|
| **A** | Blender hace una vez el cuerpo base, con su esqueleto y sus gestos; el motor le pone las piezas y pinta | Rig de verdad, y cada vídeo sigue en minutos y céntimos. Un personaje nuevo no pide Blender | Un cuerpo base nuevo sí lo pide |
| B | Todo lo hace el motor, sin Blender | Tampoco un cuerpo base nuevo pide Blender | Cara y articulaciones menos modeladas |
| C | Blender pinta cada fotograma | La mejor luz y los mejores materiales | Horas por vídeo y máquinas alquiladas, como «3D realista» |

**Lo que se ha hecho, dentro de A**: el cuerpo no lo hace Blender, sino un modelador de la casa en numpy (`motor/munecos/volumen.py`). Se hace una vez, lleva
esqueleto y lo pinta el motor, que es lo que se pedía de A; y además un personaje nuevo sale de una frase en segundos, también en un servidor sin
tarjeta y sin Blender.

Medido el 31-12-2026 con la demo del motor en el ordenador del dueño (tarjeta integrada Intel UHD), por fotograma: el 3D de hoy, 154 ms; con
cuerpos de Blender (los de «3D detallado», que es la técnica de A), 160. Sin la línea de tinta en toda la imagen, 90 y 92. Y con
el material nuevo, en F2 (vertical, cuatro personajes en la plaza): los de hoy, 92 ms; fieltro, 92; semillas, 60; recortes, 61. Ya con
esqueleto, cara y ropa, en la misma escena con cinco personajes: los de hoy, de 143 a 153 ms; los muñecos, de 111 a 132. Falta medirlo en una
máquina alquilada.

**D2.** A un vídeo «creado para niños», YouTube le quita los comentarios, la campana, las tarjetas y pantallas finales y los anuncios
personalizados [1]. Que sea de dibujos no lo convierte en uno: cuenta si se dirige a ellos, y los dibujos que gustan a todos no lo son [2].
El guion de hoy (la burla, la ironía, el remate) es para todos. Un canal para niños pequeños pediría además otro guion, y eso no está en
este plan.

**Lo que se hará si no se dice otra cosa:**

- Las frases que nombran «3D detallado» dentro de los ficheros de «3D realista» se quedan como están.
- Key y Regi tendrán su versión en el estilo nuevo, y siguen siendo opcionales. La realista no cambia.
- Los personajes 3D de hoy funcionan hasta que se aprueben los nuevos (F7), y los del 2D, hasta F8; entonces se borran (quedan en el
  historial de git). Los vídeos ya hechos no cambian: cada uno lleva su copia del motor.

## 3. Qué se borró en F1, qué se quedó y qué se rescató

| | Qué |
|---|---|
| **Borrado** (30 ficheros, 35 MB) | `motor/src/personaje_detallado.js`; los 11 modelos de `motor/modelos/`; `motor/taller/animal.py` y las fichas de perro, gato y pájaro; la skill `estilo-detallado`; `motor/API.md` § 5c; y su parte de `motor.js`, `materiales.js`, `post.js` y `banco.mjs` |
| **Limpiado** | `fabrica.py`; `formatos`, `labios`, `manos`, `principales` y `referencias` en `herramientas/`; `integraciones/`; el esquema, el Estudio, Aprendizaje y la ayuda del panel; los agentes constructor, montador y crítico; la skill `dev-motor`; `CLAUDE.md`, `README.md` y `CREDITOS.md`; y cinco pruebas |
| **Rescatado para F5** | `movimiento.js` (pisadas que no resbalan, sentarse, tumbarse, coger y dejar), su parte de `reparto.js` y `objetos3d.js` (objetos de mano con volumen): ya los usan los muñecos. El cargador de modelos (`GLTFLoader.js`, `BufferGeometryUtils.js`), sin uso |
| **Lo comparten varios estilos y sigue igual** | `boca.js` (los labios de todos, también los de «3D realista»), `manos3d.js`, el kit, los efectos, la cámara y los subtítulos |
| **No se toca** | Todo lo de «3D realista»: la lista, en el § 7 |

## 4. La dirección de arte: de dónde parte la guía

**Lo que dice la investigación**, y lo que se saca de ella:

- En 19 series y películas, cuanto más pequeño es el público, más grande es la cabeza, más grandes los ojos y más redondos [3]. Pero al
  preguntar a 87 niños de 4 a 10 años, 59 eligieron la cabeza normal y 28 la agrandada: **no basta con inflar cabezas; cada proporción
  se diseña entera**.
- Los niños de 3 a 6 años miran más tiempo las caras con rasgos de bebé (cabeza grande y redonda, frente alta, ojos grandes, nariz y boca
  pequeñas), también en perros y gatos [4]. Sirve para personas y para animales.
- Es la fórmula de casi todo el dibujo infantil, así que **seguirla nos acerca a los demás**. Lo que nos distingue tiene que estar en lo
  que la fórmula deja libre: la silueta, el borde, el material y los pares de color.
- YouTube no paga lo que parece hecho con plantilla, y puede quitar los ingresos por usar de forma rara personajes que los niños ya
  conocen [5]. Parecerse a otro no es solo un problema de marca. Un caso cercano: el zorro rosa con corona es Pinkfong [6].

**De lo de hoy a lo propuesto:**

| | Hoy (medido en `personaje.js`) | Punto de partida de la guía |
|---|---|---|
| Cabeza | Una sola forma, casi un círculo (268 × 252), blanca | Tres que no son un círculo: semilla, guijarro y pera; nunca blancas de serie |
| Proporción | 3,4 cabezas de alto, todos igual | De 2,3 a 3,2, según la edad y la talla |
| Ojos | Un punto negro | Con iris de color y tres formas: canica, almendra y gajo |
| Borde | Línea de tinta gruesa y oscura en todo | Sin línea de tinta |
| Brazos y piernas | Palos negros, con un punto por mano | Con volumen; manos de tres dedos y pulgar, o patas |
| Silueta | Casi simétrica | Siempre algo torcido arriba (una oreja, un mechón, el sombrero), del mismo lado |
| Quién puede ser | Solo personas: no hay orejas, hocico ni cola | Personas, animales, criaturas y cosas con cara |

**Tres direcciones para elegir en F2**, con los mismos cuatro personajes en cada una (`docs/foto-personajes/estilo-*.jpg`):

| | Cómo son | Lo que se vio al hacerlas |
|---|---|---|
| **1. Hechos en la fábrica** (recomendada) | Muñecos de tela: fieltro, una costura donde los demás ponen la línea, y una etiqueta cosida al costado en todos. Las piezas van cosidas, que es justo cómo se montan | Tarda lo mismo que los de hoy. En pequeño el fieltro casi no se nota: mandan la forma y el color. Hay series de fieltro y de lana (*Stitches*, *Clangers*, *Tweedy & Fluff*, *Robin Robin*…) y una muñeca de trapo famosísima, Raggedy Ann: nada de rojo ni de medias a rayas en una niña |
| 2. Semillas | Volúmenes lisos y mates, con pelo de pétalos, brotes y hojas | La más rápida. La más parecida al 3D infantil de siempre: tres de los cuatro, justo en el límite |
| 3. Recortes | Papel estampado en capas, con su sombra | De frente, muy gráfica. A 45° las hojas se separan y de perfil el personaje desaparece |

**Cómo se comprueba que son distintos.** Lo mide una herramienta en cada personaje, no el ojo: `python herramientas/parecido.py`.

- **Rasgos**: 81 personajes infantiles conocidos, también de canales en español, con diez rasgos cada uno (`herramientas/conocidos.json`). Uno
  nuestro coincide como mucho en cuatro con cualquiera de ellos, y nunca a la vez en especie, color principal y emblema.
- **Color**: dos colores son el mismo si a la vista lo son (CIEDE2000, hasta 15), también si van cambiados de orden: la camisa de uno, del color
  del chaleco del otro.
- **Silueta**: en negro y a la misma altura, contra las de hoy y entre los de un mismo vídeo. No se solapan más del 80 %.

Los de hoy suspenden (7 de 10 con TheOdd1sOut), que es justo la queja de la que salió este plan. De los doce de la muestra pasan once: al crecer la
tabla de 40 a 81, el robot de «Semillas» se quedó fuera. Por el camino cambió a la niña, al abuelo y al zorro de la muestra, y a tres de los cinco: el
perro era violeta, el burro terracota y la guacamaya frambuesa. Para ser principales, los de «Semillas» cambiaron otra vez: la niña tiene la cabeza más ancha; el abuelo,
los ojos castaños y no azules; y la robot, los ojos violeta y los brazos ciruela, y no azul oscuro. **Los nueve están justo en el límite**, con 4 de 10; y las dos siluetas
que más se solapan, un 65 %. **Su límite**: las fuentes solo
confirman 230 de los 810 rasgos de la tabla; el resto, casi siempre colores, está puesto a ojo.

De los demás se guardan medidas, nunca imágenes. Es una prueba de diferencia, no un informe legal de marcas.

## 5. La estructura modular

Una ficha describe al personaje, y de ella sale su cuerpo en 3D, su cara y su voz. Un trozo de la de Yavoy (`motor/munecos/fichas/yavoy.json`):

```js
{ id: 'yavoy', especie: 'perro', signo: '!', talla: 0.92, semilla: 7,
  caracter: 'Leal y entusiasta: se apunta antes de saber a qué.',  humor: '…',  nunca: '…',  frases: ['¡Ya voy! … ¿Adónde?', …],
  cabeza: { forma: 'semilla' },  ojos: { forma: 'canica' },  hocico: { tipo: 'medio', color: 'claro' },  orejas: { tipo: 'viento', color: 'segundo' },
  cuerpo: { forma: 'compacto' },  brazos: { tipo: 'dedos', guante: 0.6 },  piernas: { pie: 'pata', calcetin: 0.45 },  cola: { tipo: 'corta' },
  marcas: [{ tipo: 'barriga' }, { tipo: 'exclamacion' }],  prendas: [],
  colores: { principal: '#ee7524', segundo: '#4b3579', claro: '#ffc9a3', iris: '#2fae93', … },
  voces: { 'es-MX': { nombre: 'esteban', velocidad: 1.22, tono: 3, espera: 0, modelo: 'sonic-3.6', … }, … } }
```

```
frase ──► frase.py ──► ficha ──► piezas.py + modela.py ──► cuerpo con esqueleto ──► motor/src/muneco3d.js ──► vídeo
                         └────► parecido.py: si se parece a alguien, cambia lo que la frase no pide
```

Los de «Semillas» son la misma ficha con `acabado: 'liso'` y dos huecos más, `pelo` y `ropa` (`semillas.py`, `frase_semillas.py`). Su `vestuario` son conjuntos con
nombre, escritos con una frase; `acentos`, de dónde es su voz. Vestir a uno hace otro modelo suyo y vuelve a compararlo con los personajes conocidos.

| Pieza | Las que hay |
|---|---|
| Cabeza | guijarro, semilla, pera y huevo |
| Ojos | canica, almendra y gajo, con iris de cualquier color |
| Hocico o pico | ninguno, corto, medio, largo, punta, gancho y ancho |
| Orejas | ninguna, punta, largas, dispares, caídas, viento y redondas |
| Copete | ninguno, tupé, abanico y penacho |
| Cuerpo | gota, barril, compacto, ese y bola |
| Brazos y piernas | dedos o plumas; pata, pezuña o garra; con guantes y calcetines |
| Cola | ninguna, larga, mechón, corta, vestido y plumitas |
| Marcas | barriga, antifaz, mejillas y remiendo; y las firmas de los cinco (catalejo, exclamación, comillas, edredón) |
| Prendas (de fieltro) | bandolera, pajarita, cuentas, pañuelo y volantes |
| Solo de «Semillas» | cabezas (tulipán, almendra, corazón y guisante), narices, orejas de persona, de hoja y cascos, brote y antena, y cuerpos (brote, bellota, cachorro y vaina) |
| Pelo | liso, corto, rizos, patillas, coletas, rodete, en punta o calvo; con barba y bigote, de cualquier color |
| Ropa | de cuerpo, de encima, de cabeza, de cuello, de espalda y de cara, y oficios enteros («de bombera») |

- **Una pieza es una función con nombre** en `motor/munecos/piezas.py`, y un animal nuevo es una línea en `frase.py`. Ningún personaje tiene código propio.
- **Las firmas de los nueve no salen de una frase**: son suyas. Y a quien sale parecido a uno de ellos se le cambia algo, como si fuera un personaje conocido.
- **El claro de cada uno es su propio color, aclarado**, no blanco ni crema: es de lo que más separa a los nuestros de los demás.
- **La cara la pone el motor en cada fotograma** (`motor/src/caras3d.js`): 24 expresiones, y los labios que ya había.
- **Los nombres de siempre se quedan** (expresiones, poses y objetos), así que las historias se escriben igual, y un reparto de antes sigue valiendo.
- **Lo blando llega tarde**: al girar la cabeza o frenar, las orejas, la cola y la cresta van un poco por detrás.
- **Lo que no hay se dice**: manchas y rayas en el pelaje, ranas, pulpos y otros animales sin su línea, sombreros en fieltro. No se inventa ni se calla.

## 6. Las fases

Cada una acaba con todas las pruebas bien, el § 7 comprobado y algo que mirar. Lo nuevo va detrás de una opción hasta que el dueño lo
apruebe. Los commits, cuando los pida.

### F1 · Fuera «3D detallado» · hecha

- Borrado, limpiado y rescatado lo del § 3.
- Lo que pide ese estilo (el Estudio, un perfil de antes, su programación, un encargo sin la escena escrita) va en 3D **y se dice**: antes de
  esto habría pasado a 2D sin avisar. Está en un solo sitio, `formatos.RETIRADOS`. Un vídeo con la escena ya escrita sigue en el suyo, que lleva
  dentro; en este repositorio no hay ninguno, y en el panel instalado no se ha mirado.
- Cinco pruebas dejan de mirar ese estilo y hay una nueva, `prueba_retirados.py`: que no quede rastro suyo y que lo de antes siga valiendo.

**Comprobado el 31-12-2026**: 52 de 52 pruebas (2.565 comprobaciones); 36 fotos del motor (clásico, pulido y 3D) idénticas byte a byte, antes y
después; «3D realista», sin un fichero cambiado y con la misma huella; y el panel recorrido en un navegador con un perfil de los de antes, sin
errores en la consola. **Sin comprobar**: un vídeo entero (gasta voz, máquina y cupo) y el panel instalado, que no se ha tocado.

### F2 · La guía de estilo (L) · *a medias: elegidas las direcciones, falta escribirla*

Hecho:

- La tabla de personajes conocidos y la herramienta que mide la diferencia, con su prueba (`prueba_parecido.py`).
- Una lámina por dirección, ya en 3D: una niña, un hombre mayor, el zorro y un robot, con cinco caras (contento, sorpresa, triste, enfado y
  miedo), las cuatro vistas y su silueta; y otra con las tres juntas y los de hoy al lado. Se rehacen con lo de `docs/muestra-personajes/`: los
  personajes son recetas en Python, sin esqueleto todavía, y los pinta el motor de verdad.
- Los nueve, con una ficha de diseño cada uno (`docs/foto-personajes/`): silueta, proporciones, paleta medida, cinco vistas, caras, carácter, voz y a quién se
  parecen; una lámina con su ropa y otra con doce hechos con una frase. Se rehacen con lo de `docs/fichas/hacer/`.

Falta:

- `formato/PERSONAJES.md`, la guía (entrega **a**): formas, proporciones, paleta, ojos, las 24 expresiones, la firma de la casa y lo que
  no se hace nunca. La biblia deja de pedir los muñecos de antes.

**Hecho cuando**: el dueño aprueba la lámina, y los personajes pasan la prueba de diferencia.

### F3 · La estructura modular (M) · hecha

- El catálogo, la ficha, lo que completa la semilla y los avisos de lo que no vale (entrega **b**): el § 5.
- La gente, los robots y los animales con ropa: pelo, ropa, sombreros y calzado, con las mismas piezas (dirección 2).

**Hecho cuando**: 200 fichas al azar son válidas y no hay dos iguales, y la misma semilla da siempre el mismo personaje.

**Comprobado el 31-12-2026**, con animales y criaturas: las 200 valen, no hay dos iguales y cada semilla repite el suyo.

### F4 · Anulada

Era el 2D nuevo. Lo que se comprobaba ahí (caras, labios y fotograma repetible) pasa a F5.

### F5 · El 3D nuevo (L) · hecho, menos las multitudes

- Hecho: el cuerpo con su esqueleto, la cara, las 20 poses, y el movimiento rescatado: andar sin resbalar, sentarse, tumbarse, coger y dejar, con los
  objetos de la mano con volumen. Las orejas, la cola, la cresta y el pico actúan con la cara.
- Hecho: los lisos, con la misma cara, los mismos labios y las mismas poses. Con cuatro en escena, 63 ms por fotograma contra 87 los de fieltro (sin decorado, 31-12-2026).
- Falta: las multitudes, que hoy son láminas planas también en 3D; y verlos en un vídeo entero y en una máquina alquilada.

**Hecho cuando**: cada expresión se reconoce en una miniatura, los labios pasan el control que ya existe en sus idiomas de prueba, el
fotograma sale igual dos veces (el render se reparte entre máquinas) y no cuesta más de 1,5 veces lo de hoy.

**Comprobado el 31-12-2026**, con los cinco: los labios siguen la voz en los seis idiomas de prueba, con boca y con pico; 17 de 17 fotogramas salen
iguales byte a byte aunque se pinten en otro orden; y cuesta algo menos que el 3D de hoy (§ 2). En una miniatura de 96 píxeles, a quien tiene boca se le
leen las caras. **A quien tiene pico, solo las claras** (contento, risa, sorpresa, enfado, pena, sueño, sospecha): curioso, nervioso y bonachón se
confunden, y ahí hace falta la pose o un plano más cerca.

### F6 · De la frase al personaje (M) · hecha para uno a uno

- Hecho: `munecos.py crea "un zorro curioso…"` da el personaje entero en segundos y dice lo que no ha entendido. La galería del panel y el Estudio los
  enseñan, el director los llama por su nombre, y los que inventa un vídeo esperan la pregunta de siempre («¿guardar como personaje principal?»).
- Hecho: **la voz fija**. Cada uno tiene la suya (actor, modelo, tono, velocidad y pausa), se usa igual en todos sus vídeos y se congela con el diseño.
- Hecho: **la ropa y el pelo** de los de «Semillas»: tres conjuntos cada uno, los que se guarden en la galería, y lo que pida cada vídeo (`munecos.py viste`).
- Hecho: **voces con energía y un mismo acento** (el dueño, 31-12-2026, después de oír las de distintos países: las quiere vivas, como la de Tulipa, y en lo posible con un
  solo acento). Siete llevan el del vídeo, con voces elegidas para español de México, de España e inglés. Tulipa sigue siendo de Puerto Rico y Bellotti, de Argentina: esas dos
  le gustaron. De qué país es cada uno se sigue eligiendo en la galería.
- Hecho: **sus frases, grabadas** (`motor/munecos/voces/`): la galería les hace decir la suya. Gastó 1.255 caracteres de Cartesia. Las de inglés y de España no están grabadas.
- Hecho: **el maullido de Catalejo, de verdad** (el dueño, 31-12-2026: leído por la voz no sonaba a gato, y de tres eligió el largo). Su «¡Miau!» es un gato grabado, en
  la galería y en los vídeos, con la boca a tiempo y sin gastar caracteres (`ruidos` en su ficha).
- Hecho: **el ruido de animal, solo cuando la escena lo pide** (el dueño, 31-12-2026). Lo dicen la carta del director y la skill, y `voz.py` avisa si uno lo hace más de dos veces.
- Hecho: **ladrido, rebuzno y graznido de verdad** (el dueño, 1-1-2027, eligió entre tres de cada uno): el perro pequeño para Yavoy, el rebuzno largo para Ocurrencio y el graznido
  ronco para Farándula. De dónde salen, en `motor/CREDITOS.md`. El de Guisandra es un bip propio, de tres notas (eligió
  «cálculo»). Edredona, Tulipa, Bellotti y Hojarasco no tienen ruido. Y Edredona se queda con la voz de Valeria.
- Falta: Key y Regi en el estilo nuevo.
- Falta: **secundarios y multitudes**, cada uno con su ficha. Hoy una multitud repite como mucho 8 variantes, que solo cambian de color, sombrero,
  pelo y un poco de tamaño.
- Falta: **lo aprendido**. Lo que se aprueba vuelve a salir igual cuando se pide lo mismo; lo rechazado no se repite. Se guarda la ficha, que no
  pesa nada; dibujarla es inmediato.

**Hecho cuando**: 60 frases de prueba (gente, animales, criaturas y cosas) dan lo que piden, y el zorro del encargo entre ellas.

**Comprobado el 31-12-2026**, solo con animales y criaturas: el zorro del encargo sale, y las 60 frases dan un personaje que no se parece demasiado a
ninguno de la tabla: 42 a la primera y 18 después de que la herramienta les cambiara algo. Nueve piden un animal que aún no sabe hacer (castor, jirafa,
hipopótamo, rana, cocodrilo, tortuga, koala, erizo y delfín): sale lo más parecido o una criatura, y se avisa. **Gente y cosas, todavía no.** Con todo esto dentro, 55 de 55 pruebas (2.685 comprobaciones); y «3D
realista», con la misma huella y sin un fichero cambiado (§ 7).

### F7 · Todo conectado (M) · *necesita D3 y D4*

- La carta del director, las skills `short-animado` y `estilo-3d`, los agentes, `motor/API.md`, la ayuda, la demo y las fotos de referencia. De las de hoy
  hay que rehacer una: la del segundo 5,5 es de antes del cambio de labios del 29-12-2026, y por eso sale distinta al comparar.
- Al crítico y al montador de actos se les vuelve a pedir lo que miraban en «3D detallado» y ahora hará falta en el 3D: que anden, se sienten y
  cojan cosas, que los pies no resbalen y que las manos lleguen (está en el commit `0762398`).
- Un control de los personajes antes del render: que se distingan entre sí y del fondo, que pisen el suelo y que la mano llegue a lo que coge.
- El clima (D3) y la revisión de contenido (D4), si se aprueban. Los personajes 3D viejos se borran.
- Un vídeo entero de prueba. **Gasta voz, máquina y cupo: antes se dice cuánto y se espera el permiso.**

**Hecho cuando**: el dueño ve el vídeo y lo da por bueno (entrega **c**, junto con F1).

### F8 · Fuera el 2D (M) · *solo después de que el dueño apruebe el vídeo de F7*

- El Estudio y el perfil dejan de ofrecerlo, y el estilo de partida pasa a ser el 3D. Lo que pida 2D, o no diga estilo, va en 3D y se dice, por
  el mismo camino que «3D detallado» (`formatos.RETIRADOS`).
- Se borra lo que solo use el 2D. Antes se mira qué comparte: hoy la cara del 3D y las multitudes salen de sus dibujos.

**Hecho cuando**: quedan 3D y «3D realista», y un encargo de antes sin estilo se hace en 3D y lo dice.

## 7. Cómo se demuestra que «3D realista» no cambia

Al cerrar cada fase:

1. **Ningún cambio** en `motor/taller/estudio/`, `motor/taller/persona.py`, las ocho fichas de personas, la skill `estilo-realista` ni en
   `realista`, `cuadrilla`, `taller`, `memoria`, `modelar`, `vehiculos` y `entrega` de `herramientas/`: `git diff` contra `0762398`, vacío.
2. **La misma huella**: `b93368e9ce`.
3. **Sus 25 pruebas, bien.** En F1 solo cambió la lista de los otros estilos en `prueba_realista.py` y, en `prueba_labios.py`, los casos de
   «3D detallado».

Hay dos sitios compartidos que sí se tocan. En `herramientas/principales.py`, la galería de Key y Regi, F1 quitó la función que les buscaba un
parecido en «3D detallado» y, en F6, su versión de dibujo saldrá de la ficha nueva; las funciones que llama «3D realista» no cambian. Y el
Estudio del panel enseñará las dos galerías, cada una con su estilo.

## 8. Riesgos

| Riesgo | Qué se hace |
|---|---|
| La fórmula infantil nos lleva a parecernos a todos | La diferencia se mide personaje a personaje, y va en silueta, borde y material |
| El 3D nuevo no convence al dueño | El 2D sigue ahí hasta que lo apruebe: F8 es lo último |
| Las proporciones nuevas descolocan los encuadres y los labios | Cada personaje da sus medidas; los controles que ya hay lo comprueban |
| El fieltro encarece el render | Medido, ya con esqueleto: tarda algo menos que los de hoy (§ 2) |
| Una persona de las de siempre no parece del mundo de los muñecos | El director monta el reparto entero con muñecos, hasta que esté la gente nueva |
| Los vídeos salen parecidos entre sí y YouTube los trata como plantilla | Variación real, y el control de que dos personajes de un vídeo se distingan |

## Fuentes

[1] [Definir la audiencia de un canal o vídeo](https://support.google.com/youtube/answer/9527654?hl=en) ·
[2] [Cómo saber si un contenido es para niños](https://support.google.com/youtube/answer/9528076?hl=en) ·
[3] [Disney Research, 2016: diseñar personajes para niños de distintas edades](https://la.disneyresearch.com/wp-content/uploads/Designing-Animated-Characters-for-Children-of-Different-Ages-Paper.pdf) ·
[4] [Borgi y otros, 2014: rasgos de bebé en caras de personas y animales](https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2014.00411/full) ·
[5] [Políticas de monetización de YouTube](https://support.google.com/youtube/answer/1311392?hl=en) ·
[6] [Pinkfong, el personaje](https://pinkfong.fandom.com/wiki/Pinkfong_(Character)) (página de aficionados)
