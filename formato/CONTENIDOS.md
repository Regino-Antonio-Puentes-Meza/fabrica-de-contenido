# Lo que se cuenta: los tipos de contenido

La biblia (`BIBLIA.md`) es la de la **historia con mecanismo**, el contenido de siempre. Aquí están los otros: los elige
quien encarga el vídeo, en el perfil de su canal o en el propio vídeo, y van en el `encargo.json` como
`"contenido": {"tipo": "...", "descripcion": "..."}`. Las cifras de cada vídeo (duración, palabras, planos, tamaño,
subtítulos) **no salen de aquí**: las da `python herramientas/formatos.py videos/<nombre>`, a partir de su encargo.

## Lo que vale para todos

Sea cual sea el tipo:

- **La imagen y el sonido de la biblia** (§ 5 y § 6): personajes de dibujo plano en mundos 3D de dibujos con mucho color,
  una sola voz de narrador desde el primer fotograma, cada frase se ve, la imagen cambia casi cada segundo, subtítulos de
  una palabra. Es lo que hace reconocible a la fábrica.
- **Lo que se afirma es verdad** y tiene fuente en `investigacion.md`. En un anuncio o una presentación, lo que se dice del
  producto, de la empresa o de la persona sale **solo** de lo que ha dado quien encarga (la idea, su descripción, la fuente):
  ningún precio, cifra, premio, garantía, cliente ni testimonio inventado. Si falta un dato, no se pone.
- **Nada de la referencia se copia** (ni frases, ni personajes, ni planos), y ningún canal se nombra.
- **El tono** del encargo (`tono` en `encargo.json`) manda sobre cómo suena: juguetón, serio, épico, didáctico, cercano o
  misterio. La nota del tono, si la hay, también.
- **Un vídeo que no va a las plataformas** (sin `plataformas` en su encargo) no tiene que guardar las zonas que tapan sus
  botones (§ 5.5 de la biblia): todo el cuadro es útil. Si va a alguna, sí.

## Si el vídeo no es vertical

El motor encuadra por la **altura** que se ve: en horizontal (16:9) o cuadrado, el mismo plano enseña más a los lados.

- Ese ancho se usa: dos personajes frente a frente, el objeto y quien lo usa en el mismo cuadro, un decorado que se ve
  entero. Un plano pensado en vertical y con los lados vacíos es un plano mal hecho.
- Los subtítulos van más abajo y pueden ser más anchos (los pone el motor solo, según la forma del vídeo).
- La portada (el primer fotograma) sigue enseñando el asunto grande y en el centro.

## Explicación

Cómo funciona algo, por qué pasa algo, qué hay detrás de algo cotidiano. **No es una clase**: la biblia dice que la
explicación pura, sin nadie que la haga, es lo que peor funcionó. Aquí siempre hay un personaje que la vive.

| Tramo | De la duración | Qué pasa |
|---|---|---|
| Gancho | primer 7 % | Un hecho que choca con lo que todo el mundo cree, dicho sin preparación |
| El problema | hasta el 25 % | Un personaje se topa con eso: lo que hace, lo que le sale mal o lo que no entiende |
| El mecanismo | hasta el 80 % | La explicación de verdad, paso a paso, **con una comparación de andar por casa**; cada paso se ve |
| El cierre | el resto | Lo que cambia ahora que se sabe: el personaje lo usa, o se ve el mundo de otra manera |

- Una sola idea central; si hay tres, se elige la mejor y las otras se dejan.
- Las cifras, de una a tres, exactas y comprobadas.
- El gancho sigue las reglas de la biblia (§ 3.2): nada de preguntas, nada de «hoy te cuento».

## Anuncio

Un producto, un servicio, una oferta o un evento de quien encarga. Lo que tiene que quedar: **qué es, para quién y qué
hacer**.

| Tramo | De la duración | Qué pasa |
|---|---|---|
| Gancho | primer 10 % | El problema de quien mira, en una frase concreta y reconocible (no el producto) |
| El problema | hasta el 30 % | Un personaje lo sufre, con un detalle exagerado y gracioso si el tono lo deja |
| La solución | hasta el 75 % | Aparece lo que se anuncia y **se ve funcionando**: dos o tres cosas que hace, no una lista |
| La llamada | el resto | Qué hacer y dónde: la web, la tienda, el código, la fecha. **Una sola** llamada, la que dio quien encarga |

- Todo lo que se dice del producto sale de lo que dio quien encarga. Sin datos, se habla del problema y de lo que hace, no
  de cifras ni de comparaciones con otros.
- La marca, el nombre y la llamada se ven escritos en pantalla al final (un cartel del motor), además de decirse.
- Sin «compra ya», «el mejor», «garantizado» ni promesas de resultados: dice lo que hace, y quien mira decide.
- Un anuncio corto (15 a 30 s) tiene un tramo de problema muy breve: el gancho y la solución mandan.

## Presentación

Una empresa, un proyecto, un equipo, una persona o un sitio. Lo que tiene que quedar: **quién es, qué hace distinto y por
qué importa**.

| Tramo | De la duración | Qué pasa |
|---|---|---|
| Gancho | primer 10 % | Lo más sorprendente o lo más concreto de lo que se presenta |
| Quién | hasta el 35 % | Qué es y qué hace, con imágenes concretas (el taller, el producto, la gente trabajando) |
| Lo distinto | hasta el 85 % | Dos o tres cosas que lo hacen único, cada una con su imagen |
| El cierre | el resto | Hacia dónde va, o dónde encontrarlo; el nombre en pantalla |

- Los datos (años, clientes, cifras), solo los que dio quien encarga.
- Una idea por frase; ninguna lista de servicios leída de corrido.

## A tu manera

Lo describe quien encarga en `contenido.descripcion`: de qué va, cómo se cuenta, cómo acaba, qué no debe faltar. Esa
descripción **manda** sobre esta guía y sobre la estructura de la historia de la biblia. Lo que no diga se decide con lo
de arriba (lo que vale para todos) y con el tipo que más se le parezca. Si pide algo que rompe una regla de la casa (que
algo sea verdad, no copiar), la regla de la casa gana, y se dice en el `INFORME.md`.

## Varios personajes con voz propia

Por defecto el vídeo lleva **un solo narrador** (§ 3 de la biblia). Quién habla lo elige quien encarga, en el Estudio o en el
perfil, y va en el encargo (`"voces": {"modo", "narrador", "reparto": [{personaje, voz}]}`):

| `modo` | Quién habla | Cómo se escribe |
|---|---|---|
| `narrador` | Una voz cuenta la historia (lo de siempre) | Sin etiquetas |
| `dialogo` | Los personajes, entre ellos, sin narrador | Cada línea con su `[PERSONAJE]`; ninguna `[NARRADOR]` |
| `dialogo_narrador` | Un narrador cuenta y los personajes hablan | `[NARRADOR]` y los personajes; el narrador, no más de 6 de cada 10 palabras |

En un diálogo:

- En `guion.txt`, cada línea empieza por `[PERSONAJE]`, con el mismo nombre que el actor del plano (`[REY]` ↔ `rey`; sin tildes
  ni mayúsculas: `[LUCÍA]` es `lucia`). La línea sin etiqueta sigue con quien hablaba. Si el reparto trae nombres, se usan
  esos; los que vienen vacíos los pone el director.
- **Habla cada personaje del reparto, al menos dos veces**: el dueño eligió esas voces para oírlas. Si una no habla,
  `voz.py` no graba ni gasta nada y dice cuál falta.
- `python herramientas/voz.py V --idioma es-MX` toma las voces del reparto del encargo, pide a Cartesia una intervención por
  voz, las junta y escribe `voz/turnos.json`: de qué palabra a qué palabra habla cada personaje (`habla`), listo para el
  `actores` de los planos. `--voces rey=laura,reina=ramon` manda sobre el reparto (para un encargo sin reparto, o para dar voz
  a un personaje que nombraste tú). Las voces: las de la casa (`voz.py voces`) o cualquiera del catálogo (`voz.py catalogo
  es-MX --genero f`). Dos personajes que se hablan, con voces que **se distingan de un vistazo** (género, edad o tono
  distintos); las de la casa son todas masculinas.
- Las reglas de ritmo y de duración (59,5 s en las plataformas) valen igual: la voz junta es la que se aprieta. Las respuestas
  rápidas, de una o dos palabras, dan el ritmo; el hueco entre dos intervenciones se recorta como cualquier pausa.
- Solo habla en cada plano quien tiene la palabra: `habla: [...]` con sus tramos de `turnos.json`, y los demás, con la boca
  cerrada (`mira` al que habla).

## Expresiones

Una intervención puede llevar **una expresión**, en su etiqueta: `[LUCÍA · sorpresa] ¡¿En serio?!`. La risa va también
dentro de la frase: `Has vendido la casa [risa]`. Valen en un diálogo y con narrador (`[NARRADOR · duda]`). Las de la casa:

| Expresión | Se oye | Se ve (cara · efecto) |
|---|---|---|
| sorpresa | sorprendida | sorpresa · exclamación |
| risa | contenta, con su risa | risa |
| miedo | asustada | miedo · sudor |
| enfado | enfadada | enfado · enfado |
| grito | más fuerte | grito · exclamación |
| triste | triste | triste |
| duda | dudando | pensativo · interrogación |
| contento, orgullo, nervios, asco | lo que dicen | su cara (nervios, con sudor) |
| susurro | más baja | sospecha |
| calma | tranquila | neutra |

- **La expresión se escribe, además de marcarse.** Cartesia solo atiende la emoción pedida en inglés; en los demás idiomas
  entona según el texto. Así que la frase tiene que sonar a lo que es: «¡¿Cómo?!», «Ay, no…», «Je, je, je». La marca pone la
  cara, el efecto y el volumen (susurro, grito).
- **Pocas y donde importan**: una fuerte (sorpresa, risa, miedo, enfado, grito) cada 8 s como mucho. Si todo grita, nada
  sorprende. `voz.py` avisa si se juntan.
- Sin marca, como siempre: el montador elige la cara por lo que dice la frase.
