---
name: estilo-3d
description: Cómo se hace un vídeo de la fábrica en estilo 3D (los personajes de siempre con cuerpo 3D, o los muñecos de la casa, de fieltro o lisos, que se giran, andan de perfil y de espaldas y se miran al hablar) en vez del 2D. Lo que cambia respecto a short-animado en el plan de planos, la cámara, los diálogos y las fotos. Úsala cuando el encargo diga `"estilo": "3d"`, junto con short-animado.
---

# Un vídeo en 3D

El procedimiento es el de `short-animado`, puerta a puerta. Aquí está **solo lo que cambia** cuando el encargo lleva
`"estilo": "3d"`. La referencia, en `motor/API.md` § 5b.

## Lo que no cambia

El guion, la voz, el sonido, los platós, los efectos, la verificación, la crítica y los topes. El `reparto` se escribe
igual (`cuerpo`, `ropa` con sus patrones, `sombrero`, `pelo`, `gafas`, `barba`…), y las expresiones, las poses, los objetos y
las acciones tienen los mismos nombres: son los mismos personajes, con cuerpo.

En el reparto, además: `calzado` (zapato, deportiva, bota, sandalia, descalzo) con su `colorCalzado`, y `piel` con un tono
natural distinto para cada uno (en 3D también es el color de las manos). Las manos hacen solas el gesto de cada pose.

El estilo ya viene puesto en `escena/index.html` (`data-estilo="3d"`): no lo quites, y no hace falta decirlo en `crearCorto`.
El banco de platós (`banco.mjs`) saca los figurantes en 3D solo. El render cuesta lo mismo que en 2D.

## Si salen muñecos

Tu carta dice cuáles, con su carácter, su humor y cómo se ponen en el reparto; la referencia es `motor/API.md` § 5c.

- **El guion los escribe a su manera**: cada uno tiene su humor y algo que nunca haría. No se cruzan, y nadie explica su propio chiste.
- **La cara, el cuerpo y la voz no se les cambian nunca.** A los de fieltro, tampoco los colores ni lo que llevan. A los de «Semillas» (Tulipa, Bellotti, Hojarasco,
  Guisandra y los lisos que se hagan) se les cambian **la ropa y el pelo**, si la historia lo pide: `python herramientas/munecos.py viste videos/<n> tulipa "Lluvia"`,
  o con una frase. Deja el modelo en la escena y te dice su línea del reparto. Que se cambien por algo que pasa (llueve, van a una fiesta), no en cada plano.
- **Lo que dicen se escribe animado**: frases cortas, exclamaciones, preguntas, sustos, algo repetido. En español Cartesia saca la alegría del
  texto: medido el 31-12-2026, la voz de Yavoy da 147 Hz leyendo un aviso y 248 gritando «¡Se escapó rodando!». Con todos arriba, uno tranquilo hace gracia.
- **Hablan; no se pasan la escena haciendo su ruido.** El «¡miau!», el «¡guau!» o el «¡bip!» va solo cuando la escena lo pide: un susto, una alarma, una persecución, se le escapa al reírse. Ni saludo ni
  muletilla: casi todo lo que dicen va sin él, y en muchos vídeos no sale ninguno. Con más de dos del mismo, `voz.py` avisa.
- **Cinco lo hacen de verdad**, con su sonido y no con su voz: Catalejo «¡Miau!» (1,2 s), Yavoy «¡Guau!» (0,3 s; caben dos o tres: «¡Guau, guau!»), Ocurrencio
  «¡Hiaaa!» (2 s, para una risa que se le escapa), Farándula «¡Graaa!» (medio segundo) y Guisandra «¡Bip!» (0,3 s; mejor de dos en dos: «¡Bip, bip!»). Escríbelo solo, entre sus exclamaciones («¡Miau! ¡Quietos todos!»): `voz.py`
  pone el sonido, su subtítulo y su boca, y no gasta caracteres. No añadas otro igual en `sonido.json`.
- **Todos hablan con el acento del vídeo**, menos Tulipa (Puerto Rico) y Bellotti (Argentina), que suenan siempre a su tierra; su carta lo dice. Se nota en la voz: no hace
  falta explicarlo, ni escribirles el acento, ni hacer chistes a costa de él.
- **Son bajitos** (alrededor de un metro; Bellotti, 1,42): el plató se piensa a su altura, o se juega con que no llegan.
- **Mejor todos muñecos.** Al lado de uno, una persona de las de siempre, con brazos de palo, parece de otro mundo.
- **Si hace falta alguien más** (un tendero, una vecina médica, un robot, otro animal), se hace con una frase: `python herramientas/munecos.py crea "…" --video V`.
  La gente, los robots y quien lleva ropa salen lisos; un animal sin ropa, de fieltro. Mira su foto antes de darle un papel, y lee los avisos: dicen qué no supo
  hacer y qué color se cambió para que no recordara a un personaje conocido.
- **Quien tiene pico dice menos con la cara.** De lejos se le leen la risa, la sorpresa, el enfado, la pena, el sueño y la sospecha; las suaves (curioso,
  nervioso, bonachón) se confunden. Ahí, la pose y un plano más cerca.
- **En las fotos**, además: que se les vea la cara entera cuando hablan, y las orejas o la cresta dentro del cuadro.

## El decorado

- **De qué está hecho** lo dice `escena/index.html`: un vídeo nuevo nace con `data-decorado="fieltro"`, y todos sus platós son de esa tela (`motor/API.md` § 3).
  También puede poner `"liso"` o `"clasico"`; si no lleva nada, son los de antes. No lo cambies ni mezcles dos en un vídeo: lo elige quien lo encarga.
- **Los sitios se siguen montando según la historia**, pieza a pieza, como en `short-animado`. Un escenario guardado solo se usa si tu carta lo trae: lo elige
  quien lo encarga. Si no trae ninguno, no cojas uno de la galería aunque encaje.
- **Si tu carta trae escenarios**, la historia pasa ahí. Ya están montados: no los levantes otra vez. Su base está en `escena/escenarios/<id>/` y no se toca; lo de este vídeo
  (otra hora, niebla, unos banderines de más, una valla de menos) se cambia en `escena/platos/<id>.js`, que lo explica arriba. Fotografíalos igual que los demás.
- **Lluvia, nieve y viento no hay** en este estilo: ni los prometas en el guion ni los pongas en el plan. Sí hay hora del día y niebla.

## Lo que se puede hacer ahora, y hay que usar

Si todos los planos son de frente, el 3D no se nota y habría dado igual hacerlo en 2D. En el plan de planos:

- **Girarse.** `mira` acepta grados, contados desde la cámara con la que empieza el plano: `0` de frente, `90` de perfil
  hacia la derecha, `-90` hacia la izquierda, `180` de espaldas. Con `'der'` e `'izq'` queda en tres cuartos (35°). Cambia
  dentro del plano con una acción: `{ t: 'p12', mira: 180 }`.
- **Andar de verdad.** Quien anda mira hacia donde va: alejarse hacia el fondo se ve de espaldas; venir, de frente.
- **Rodear.** Una cámara con dos claves de distinto `lado` le ve los costados: `[{ a: 'rey', plano: 'medio', lado: -30 },
  { t: 'p8', a: 'rey', plano: 'medio', lado: 50, mov: 'suave', dur: 2 }]`. Una vez o dos por vídeo, donde importe.
- **Sentarse a la mesa o al ordenador** ya no pide poner el mueble de lado: `mira: 90` y `pose: 'teclear'`.

## Los diálogos

- Los dos con `miraA` al otro: se miran, un poco abiertos hacia la cámara para que se les vea la cara.
- **Plano de los dos** para empezar y para las réplicas cortas: `camara: { a: ['ana', 'luis'], plano: 'entero' }`.
- **Contraplano**, por encima del hombro de quien escucha, para la frase que importa. Se pone a mano: `pos` detrás y a un
  lado de quien escucha, a 1,75 m de alto; `mira`, a la cara de quien habla. Con Ana en `[0.75, 0, 0.45]` escuchando a Luis en
  `[-0.6, 0, 0]`: `camara: { pos: [1.35, 1.75, 1.55], mira: [-0.45, 1.3, 0], focal: 45 }`.
- El que escucha reacciona (una cara, un gesto), y se cambia de plano cuando cambia quien habla, no a cada frase.

## Las fotos (puerta 5)

Además de las de siempre: cada actor que se gire, una foto **a mitad del giro y otra al final**; cada cámara que rodee, al
principio, en medio y al final (que no atraviese una pared ni enseñe un plató sin cerrar por ese lado).

## Trampas

- **De espaldas o de perfil no se le ve la boca**: quien habla, de frente o en tres cuartos (con `miraA` ya sale bien). En su plano, la
  cámara va hacia el lado al que mira: `lado` de 30 a 40 si mira a la derecha, y con signo menos si mira a la izquierda.
- La cara está pintada: en un picado muy fuerte (`altura` de más de 45) se deforma. Para eso, un plano general.
- `cara: [x, y]`: en 3D solo cuenta `y` (arriba o abajo); a los lados se mira girándose.
- Los objetos de la mano y las multitudes siguen siendo láminas planas que miran a la cámara: la multitud, al fondo.
- Una melena, una capucha o un sombrero de ala tapan la cara desde arriba o desde atrás: mira la foto.
