# Aprendizaje

La fábrica aprende de sus propios vídeos para que el siguiente cueste menos y tarde menos. No se reentrena ningún modelo:
se apunta lo que pasó, se sacan lecciones, se reutiliza lo que salió bien y se mide si de verdad ahorra. Todo se ve en la
pantalla [Aprendizaje](#/aprendizaje).

## Cómo funciona

1. Al terminar cada vídeo, la fábrica apunta sus **medidas** (minutos de cada parte, coste, voz, máquinas, notas de la
   crítica) y lanza al **analista**: Sonnet 5.6 con razonamiento bajo, que gasta poco cupo. Lee el informe del vídeo y
   propone **lecciones** (qué hacer, en qué paso y con qué evidencia) y **piezas** para la biblioteca (platós, actos y
   repartos que pasaron la crítica).
2. El vídeo siguiente recibe en su carta las lecciones activas que le valen (como mucho 15) y lo que hay en la biblioteca
   para su nicho: copia una pieza y la adapta en vez de construirla de cero.
3. **¿Ahorra?** compara la mediana de los 5 primeros vídeos medidos con la de los 5 últimos, por modelo.

## Cuándo se activa una lección

- Durante los **10 primeros vídeos analizados**, solo las activas tú (botón **Activar**): así ves qué saca el analista
  antes de dejarle hacerlo solo.
- Después, se activa sola cuando la confirman **2 vídeos**.
- Se **retira sola** si sus vídeos salen peor en la crítica dos veces, y **caduca** si en 10 vídeos nadie la confirma ni se
  usa. Puedes retirar cualquiera, o volver a proponerla.
- Una lección nunca pasa por encima de las reglas de la casa ni de la verdad de los hechos: el director lo sabe.

## Los vídeos de antes

Los vídeos terminados antes de que existiera esto salen en **Vídeos terminados sin analizar**: pulsa **Analizar** en los
que quieras (uno a la vez; cada uno gasta un poco de cupo). Desde la consola: `python fabrica.py analizar <nombre>`.

{{.claude/skills/aprendizaje/SKILL.md § Al acabar: lo que dejas para el siguiente}}
