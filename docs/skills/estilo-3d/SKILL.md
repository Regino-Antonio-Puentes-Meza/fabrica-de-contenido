---
name: estilo-3d
description: Cómo se hace un vídeo de la fábrica en estilo 3D (personajes 3D que se giran, andan de perfil y de espaldas) en vez del 2D de siempre. Lo que cambia respecto a short-animado en el reparto, la cámara, los platós, las fotos y el render. Úsala cuando el encargo diga `"estilo": "3d"`, junto con short-animado.
---

> **Borrador** (plan de trabajo, fase F5). Se mueve a `.claude/skills/estilo-3d/` al aprobarse. Los nombres de la API son
> la propuesta; se fijan en `motor/API.md` al construirla (parte B4).

# Un vídeo en 3D

El procedimiento es el de `short-animado`, puerta a puerta. Esta skill dice **solo lo que cambia** cuando el encargo lleva
`"estilo": "3d"`.

## Lo que no cambia

El guion, la voz, el sonido, la verificación de hechos, la crítica y los topes. El `reparto` se escribe igual (cuerpo,
ancho, altura, ropa, sombrero, pelo…) y las expresiones, poses y acciones tienen los mismos nombres.

## Lo que cambia

- **El corto**: `crearCorto({ estilo: '3d', … })`. Los personajes salen en 3D con la cara pintada por el dibujante de
  siempre (las 22 expresiones y la boca al hablar).
- **Se pueden girar**: `mira` acepta grados (`mira: 90` es de perfil, `180` de espaldas), y `gira` da la vuelta de verdad.
  Úsalo: es lo que el 2D no podía. Una persona ante el ordenador se sienta de perfil, sin poner la mesa de lado.
- **La cámara**: además de los planos de siempre, `orbita` (rodea al personaje) y `contraplano` (por encima del hombro de
  quien escucha), que en un diálogo dan el ritmo de una conversación.
- **Los platós**: los mismos del kit, pero se ven desde más ángulos; mira que no haya huecos ni piezas sin cara trasera desde
  donde va a estar la cámara.
- **Las fotos** (puerta 5): fotografía cada actor de frente, de perfil y de espaldas al menos una vez; el constructor y el
  montador ya lo saben.
- **El render**: tarda más que el 2D. Con el tope de máquinas del encargo, menos personajes por plano y menos multitudes.

## Trampas

- Una cara pintada se ve mal si la cámara mira la cabeza desde muy arriba o de espaldas: en esos planos, que no hable.
- Dos personajes que hablan: alternar los dos contraplanos, no girar la cámara a cada frase.
