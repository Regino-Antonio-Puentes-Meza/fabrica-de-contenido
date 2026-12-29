---
name: estilo-detallado
description: Cómo se hace un vídeo de la fábrica en estilo «3D detallado» (personas y animales modelados, con dedos, gestos de cara, ropa y movimiento de verdad, que andan, corren, se sientan, saltan, se tiran y cogen cosas) en vez del 2D o del 3D de dibujo. Qué personajes hay, qué saben hacer y lo que cambia respecto a short-animado en el plan de planos, el reparto, la cámara y las fotos. Úsala cuando el encargo diga `"estilo": "detallado"`, junto con short-animado.
---

# Un vídeo en «3D detallado»

El procedimiento es el de `short-animado`, puerta a puerta. Aquí está **solo lo que cambia** cuando el encargo lleva
`"estilo": "detallado"`. La referencia, en `motor/API.md` § 5c. El estilo ya viene puesto en `escena/index.html`: no lo quites.

El guion, la voz, el sonido, los platós, los efectos, la verificación, la crítica y los topes son los de siempre.

## El reparto: cada uno dice quién es

Aquí los personajes son modelos hechos: no se inventan con `cuerpo`, `sombrero` o `barba` (se ignoran). Cada uno del reparto
elige el suyo, y sin él la escena no arranca (el error dice los que hay):

| `modelo` | Quién es |
|---|---|
| `lola` | Mujer joven, media melena, camiseta y vaqueros |
| `mateo` | Hombre joven, pelo corto, camiseta y vaqueros |
| `amara` | Mujer joven, pelo afro, camiseta y vaqueros |
| `bruno` | Hombre de traje y corbata |
| `rosa` | Mujer mayor, gafas, blusa y falda |
| `ramon` | Hombre mayor, bigote, camisa y pantalón |
| `lucia` | Niña, coleta, camiseta y sandalias |
| `leo` | Niño, pelo revuelto, camiseta y vaqueros |

| `animal` | Qué es |
|---|---|
| `perro` | Mediano, orejas en punta. Trota, galopa, se sienta, se echa, juega y trae cosas con la boca |
| `gato` | Atigrado gris. Lo mismo que el perro |
| `pajaro` | Azul. Va a saltitos y **vuela** |

Para que no parezcan los mismos en todos los vídeos, cambia los colores, que son los nombres de siempre: `piel`, `colorPelo`,
`ojos`, `ropa: { color }` (la prenda de arriba) y `piernas` (la de abajo). En `bruno`, la chaqueta y el pantalón:

```js
reparto: {
  ana:  { modelo: 'lola', ropa: { color: '#d9a441' }, piernas: '#3b3f52', colorPelo: '#2a1a14', piel: '#c98d66' },
  toby: { animal: 'perro' },
}
```

Un mismo modelo puede salir dos veces con otros colores, pero la cara es la misma: no los juntes en un plano. **Si la
historia pide a alguien que no está** (un rey, un vikingo), cuéntala con quien hay y ponle el contexto en el plató; si no se
sostiene, dilo en el `INFORME.md`: ese vídeo era para el 2D o el 3D.

## Lo que saben hacer, y hay que usar

La gracia de este estilo es el movimiento. Un plano con alguien parado hablando a cámara se hacía igual en 2D. En el plan de
planos, que en cada escena alguien **haga** algo con el cuerpo:

- **Andar y correr**: `{ t, anda: [x, y, z] }`, y `corre: true`. Los pies se clavan en el suelo y los pasos se cuadran solos con
  la distancia. No pongas `dur` salvo que lo necesites: sin ella, el ritmo es el natural (0,8 alturas por segundo andando).
- **Posturas**: `{ t, postura: 'sentado', asiento: 0.46 }` (`asiento`, la altura en metros: la silla del kit es 0.46), `cuclillas`
  (es lo que hace `agacha: true`), `suelo` (sentado en el suelo), `rodillas`, `tumbado`, `bocabajo` y `pie`. Pasan por las de en medio.
- **Saltar**: `{ t, salta: 0.4, hasta: [x, y, z] }` (coge impulso, vuela y amortigua: cuenta 0,34 s antes de despegar).
- **Tirarse**: `{ t, tirate: [x, y, z] }`, de plancha. **Caer**: `cae: true` (de bruces) o `'atras'`. **Levantarse**: `levanta: true`.
- **Coger y dejar**: `{ t, coge: 'taza', de: [x, y, z] }` y `{ t, deja: [x, y, z] }`. La cosa está puesta en `de` desde que empieza el
  plano, la mano llega a ella a los 0,5 s y se la lleva. `y` es lo alto de la mesa (0.76 en `mesa_simple`) o 0 en el suelo: entonces se agacha solo.

Los animales entienden lo mismo: `coge` (con la boca o el pico; que tenga la cosa delante, a unos 0,5 m el perro, 0,35 el gato y
0,15 el pájaro), `postura: 'sentado' | 'tumbado'`, `'rodillas'` (la reverencia de jugar), `corre: true` (galopa), y `habla` (ladra).
El pájaro **vuela** si `anda` sale de lo alto o llega a lo alto (`anda: [1, 0.76, 0]`) o si `corre`; con `pose: 'arriba'`, aletea.

`mira` en grados, `miraA`, los contraplanos y las cámaras que rodean son los del 3D: lee **«Lo que se puede hacer ahora»** y
**«Los diálogos»** en `.claude/skills/estilo-3d/SKILL.md` y aplícalos igual.

## La cara

Las expresiones son las mismas y se leen de lejos y de cerca; al hablar, la boca hace las letras de cada palabra. Aprovéchalo: al
menos un **primer plano** (`plano: 'cara'`) por escena, en la frase que importa. Las cabezas son de tamaño natural, más pequeñas que las
del dibujo: desde un plano `conjunto`, a quien habla ya no se le ve la boca. A los niños, la cámara a su altura.

## Las fotos (puerta 5)

Además de las de siempre, de cada acción de cuerpo: **antes, en medio y al acabar**. Mira que:

- quien se sienta caiga en el asiento, y quien coge algo lo coja (la mano en la cosa, no al lado);
- nadie atraviese un mueble ni a otro personaje al andar, saltar o tumbarse (1 m de aire alrededor para tirarse o caer);
- una acción no empiece antes de que acabe la anterior: sentarse pide 0,6 s; caer, 0,7; levantarse del suelo, 1,3.

## Trampas

- Una niña de 1,14 m y un hombre de 1,82 m no caben igual en el cuadro: con los dos, plano `entero` o cámara baja.
- `inclinacion`, `rotZ` y los botes del dibujo valen, pero casi siempre hay una postura que lo cuenta mejor.
- Las multitudes siguen siendo láminas planas: aquí desentonan. Ponlas muy al fondo, o mejor dos o tres personajes de verdad.
- Los objetos de la mano tienen cuerpo; los nombres son los de siempre (`motor/API.md` § 14), más `paraguas`, `vaso`, `manzana`, `pelota` y `hueso`.
