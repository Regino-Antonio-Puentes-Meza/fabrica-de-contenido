---
name: aprendizaje
description: Cómo un vídeo de la fábrica aprovecha lo aprendido en los anteriores (las lecciones activas de su carta y la biblioteca de platós, actos y repartos que pasaron la crítica) y qué deja escrito en su INFORME.md para que el siguiente salga más barato y más rápido. Úsala al empezar un vídeo, antes de construir un plató o montar un acto, y al escribir el INFORME.md.
---

# Aprender de los vídeos anteriores

La fábrica no reentrena ningún modelo: aprende como un equipo. Cada vídeo deja medidas y un informe; el **analista** saca de
ahí lecciones y piezas reutilizables; el vídeo siguiente las usa. Tú, como director de un vídeo, **lees** lo aprendido y
**dejas** lo tuyo en el `INFORME.md`. No escribes en la carpeta de aprendizaje: eso lo hace la fábrica.

## Al empezar

1. Tu carta trae, en «Lo aprendido en los vídeos anteriores», las lecciones activas que valen para tu vídeo (por puerta,
   estilo, nicho, idioma). Léelas antes de la puerta 1. Son atajos, no reglas: **la biblia, `CLAUDE.md` y la verdad de los
   hechos mandan siempre**. Si una choca con ellas, no la sigas y dilo en el informe (con su id).
2. Lo mismo, cuando quieras volver a mirarlas: `python herramientas/aprendizaje.py lecciones videos/<nombre>`.

## Antes de construir un plató o montar un acto

- Mira la biblioteca: `python herramientas/aprendizaje.py buscar <palabra>` (oficina, banco, castillo, el nicho…). Cada
  pieza dice de qué vídeo viene y por qué se guardó.
- Si una sirve (o casi), **cópiala a tu escena** y adáptala; no la construyas de cero:
  `python herramientas/aprendizaje.py copiar <id> videos/<nombre>` (los platós van a `escena/platos/`, los actos a
  `escena/actos/`). Son piezas hechas por la propia fábrica: la regla de no copiar nada de la referencia sigue igual.
- Lo copiado se fotografía y se mira igual que lo nuevo (el constructor y el montador, como siempre): que sirviera en otro
  vídeo no quiere decir que sirva en este.

- **La biblioteca no es la galería de escenarios.** La biblioteca guarda ficheros que el analista vio bien, para copiarlos y adaptarlos. Los escenarios guardados (solo en 3D)
  los guardó una persona, con nombre y fotos, y se usan tal cual, y solo si tu carta los trae. Lo que se elimina de la galería por malo deja de
  ofrecerse también aquí.

## Al acabar: lo que dejas para el siguiente

En el `INFORME.md`, una sección **«Para el siguiente»**, con una línea por lección que propones:

```
- [puerta 5 · interior] Construir la sala con `sala()` y no pieza a pieza. Evidencia: 25 min frente a los 45 de otras veces.
- [puerta 3 · es-CO] La voz de Catalina se acelera en las preguntas: dejar `atempo` en 1,0 para sus turnos.
```

Cada una: **cuándo vale** (puerta, estilo, nicho o idioma), **qué hacer** y **la evidencia**. Nada genérico: si no se puede
comprobar en el vídeo siguiente, no es una lección. Si seguiste una lección de tu carta y ayudó (o estorbó), dilo con su id.
Y nombra los platós, actos o repartos que merecen la biblioteca (los que pasaron la crítica sin cambios grandes).
En 3D, di también qué piezas modelaste y de dónde salió su forma: desde cero, o de un objeto de «3D realista» (`origen` en su ficha, `motor/API.md` § 12). Las de la
fábrica las cuenta `python herramientas/aprendizaje.py origenes`.

## Lo que no hace

- No cambia el motor de `motor/`: lo que le falta al motor sigue yendo al informe, y la fábrica lo cuenta.
- No pasa por encima de un veredicto del crítico ni de la verificación de hechos.
