---
name: aprendizaje
description: Cómo un vídeo de la fábrica aprovecha lo aprendido en los anteriores (las lecciones activas y la biblioteca de platós, actos y repartos que pasaron la crítica) y qué deja escrito para que el siguiente salga más barato y más rápido. Úsala al empezar un vídeo, antes de construir un plató o un acto, y al escribir el INFORME.md.
---

> **Borrador** (plan de trabajo, fase F3). Se mueve a `.claude/skills/aprendizaje/` al aprobarse y se completa con las
> órdenes reales de `herramientas/biblioteca.py` cuando existan.

# Aprender de los vídeos anteriores

La fábrica no reentrena ningún modelo: aprende como un equipo. Cada vídeo deja medidas y un informe; el **analista** saca de
ahí lecciones y piezas reutilizables; el vídeo siguiente las usa. Tú, como director de un vídeo, **lees** lo aprendido y
**dejas** lo tuyo en el `INFORME.md`. No escribes en la carpeta de aprendizaje: eso lo hace la fábrica.

## Al empezar

1. El encargo trae, en «Lo aprendido», las lecciones activas que valen para este vídeo (por puerta, estilo y nicho). Léelas
   antes de la puerta 1. Son atajos, no reglas: **la biblia, `CLAUDE.md` y la verdad de los hechos mandan siempre**. Si una
   lección choca con ellas, no la sigas y apúntalo en el informe.
2. Mira lo que hay en la biblioteca para tu nicho:
   ```
   python herramientas/biblioteca.py buscar <nicho o palabra>     # platós, actos y repartos, con su foto y su ficha
   ```

## Antes de construir un plató o montar un acto

- Si la biblioteca tiene uno que sirve (o casi), **cópialo a tu carpeta** y adáptalo; no lo construyas de cero:
  ```
  python herramientas/biblioteca.py copiar <pieza> videos/<nombre>/escena/
  ```
  Copiar no es copiar la referencia: son piezas de la propia fábrica, hechas por ella. La regla de no copiar nada de la
  referencia sigue igual.
- Lo copiado se fotografía y se mira igual que lo nuevo: que sirviera en otro vídeo no quiere decir que sirva en este.

## Al acabar: lo que dejas para el siguiente

En el `INFORME.md`, una sección **«Para el siguiente»**, con una línea por lección propuesta:

```
- [puerta 5 · interior] Construir la sala con `sala()` y no pieza a pieza. Evidencia: esta vez 25 min contra 45 del vídeo X.
- [puerta 3 · es-CO] La voz de Catalina se acelera en las preguntas: dejar `atempo` en 1,0 para sus turnos.
```

Cada una: **cuándo vale** (puerta, estilo, nicho o idioma), **qué hacer**, y **la evidencia** (lo que ahorró o lo que evitó).
Nada genérico («ir con cuidado»): si no se puede comprobar en el vídeo siguiente, no es una lección.

Y marca qué platós, actos o repartos de tu vídeo merecen la biblioteca (los que pasaron la crítica sin cambios grandes).

## Lo que no hace

- No cambia el motor de `motor/`: lo que le falta al motor sigue yendo al informe, y la fábrica lo cuenta.
- No pasa por encima de un veredicto del crítico ni de la verificación de hechos.
