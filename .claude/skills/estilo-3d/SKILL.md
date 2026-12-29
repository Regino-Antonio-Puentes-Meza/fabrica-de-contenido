---
name: estilo-3d
description: Cómo se hace un vídeo de la fábrica en estilo 3D (los personajes de siempre con cuerpo 3D, que se giran, andan de perfil y de espaldas y se miran al hablar) en vez del 2D. Lo que cambia respecto a short-animado en el plan de planos, la cámara, los diálogos y las fotos. Úsala cuando el encargo diga `"estilo": "3d"`, junto con short-animado.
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
