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
3. La gráfica de arriba dice si de verdad ahorra: compara los 5 primeros vídeos medidos con los 5 últimos, por modelo, en
   tiempo, en gasto de Claude y en la nota de la crítica. Pulsa una de las tres cifras para ver la suya.

## La pantalla, por estilos

Arriba eliges **3D animado** o **3D realista**, y todo lo de debajo es de ese estilo: sus medidas, sus lecciones y sus piezas o sus
escenas. El número amarillo dice cuántas cosas esperan tu decisión. Lo que vale para todos los estilos sale en los dos y lo dice. Si hay vídeos en
2D, aparece también.

- **Filtra** por estado (por decidir, activas, retiradas…), por el paso del vídeo (pulsa su barra) o con el buscador.
- Las listas van **por páginas**. Al cambiar un filtro se vuelve a la primera.
- **Elegir varias** sirve para activar, aprobar, rechazar o eliminar muchas de una vez, también de páginas distintas: la barra dice cuántas
  llevas y cuántas están en otras páginas. Cuando marcas **Toda la página**, el mismo botón ofrece marcarlas todas.
- Pulsa una escena o una pieza para verla en grande.

## Retirar, rechazar o eliminar

- **Retirar** una lección: deja de usarse, pero sigue en la lista y puedes volver a proponerla.
- **Rechazar** una escena: la fábrica recuerda que no te gustó y no la repite igual.
- **Eliminar** (la papelera) borra para siempre, y antes lo pregunta:
  - **Una lección**: el analista no vuelve a proponerla. Si vale para todos los estilos, desaparece de todos.
  - **Una pieza para reutilizar**: los vídeos nuevos dejan de encontrarla. En el vídeo del que salió no cambia nada.
  - **Una escena**: se olvida con su foto y con lo que enseñó (su clima, los trabajos, los objetos que pedía). Queda quien aprobaste por separado, y no
    se tocan ni los vídeos hechos ni los ficheros de Blender.
  - **Algo que falta** (del motor, un objeto por modelar, un trabajo): sale de la lista. Si otro vídeo lo pide, vuelve a contarse.

## Cuándo se activa una lección

- Durante los **10 primeros vídeos analizados**, solo las activas tú (botón **Activar**): así ves qué saca el analista
  antes de dejarle hacerlo solo.
- Después, se activa sola cuando la confirman **2 vídeos**.
- Se **retira sola** si sus vídeos salen peor en la crítica dos veces, y **caduca** si en 10 vídeos nadie la confirma ni se
  usa. Puedes retirar cualquiera, o volver a proponerla.
- Una lección nunca pasa por encima de las reglas de la casa ni de la verdad de los hechos: el director lo sabe.

## De dónde sale cada pieza del decorado 3D

Las casas, los árboles y los objetos del **3D** tienen apuntado su origen. Se ve en la pantalla, en **3D animado**, debajo de las piezas para reutilizar:

- **Modelada desde cero** para el estilo nuevo.
- **Con la forma de «3D realista»**: se copió la silueta de un objeto de allí y se le puso el material de aquí. Dice de cuál. Allí no cambia nada.
- **La de siempre, con el material nuevo**: la misma forma, con los cantos más redondos.

Las piezas hechas para un vídeo entran en la lista cuando guardas su [escenario](#/escenarios).

## Las escenas de 3D realista

Las escenas que se montan en Blender tienen su propia memoria. Se ve en **3D realista**, cuando hay alguna:

- **De cada escena** queda apuntado lo que pidió, cuánto tardó, qué estaba ya hecho y si salió bien: pies que no resbalan,
  nadie que atraviese a otro y piel que no asome por la ropa. Eso se mide solo; **Aprobar** y **Rechazar** mandan sobre ello.
- **Lo que apruebas se reutiliza**: quien pida a alguien muy parecido encuentra a esa misma persona, y el clima de la escena
  (la lluvia, el barro, la luz) completa las que pidan uno parecido sin decir los detalles. También se guarda cómo era su sitio, para
  volver a él.
- **Lo que rechazas no se repite**: la escena se coloca de otra manera, y si rechazas a un personaje, no vuelve a salir.
- **Lo que alguien hace con las manos** también se guarda al aprobar la escena: cómo de grande salió el hoyo y a qué ritmo cavaba. La
  próxima vez que se pida ese trabajo sin decir medidas, sale así. Está en **Climas y trabajos que ya valen**.
- **Lo que aún no sabe hacer** (un trabajo, una herramienta, un material) sale como lo más parecido y se cuenta, para saber qué hace falta.
- **Los objetos que no existen** salen como un bulto y se cuentan. Con 3 escenas que lo pidan, sale el botón **Modelar**.
- **Una escena igual** a otra que ya está montada no se vuelve a montar.

### Modelar un objeto que falta

Nada se modela solo, porque gasta cupo de Claude. Cuando pulsas **Modelar** (y dices cómo lo quieres, si importa):

1. Claude escribe el objeto con las piezas del taller. Blender lo monta, lo mide y le hace cuatro fotos, y Claude las mira y
   corrige lo que vea mal. Son de 2 a 6 consultas y unos minutos.
2. Aparecen las fotos: por delante, de lado, por detrás y junto a algo de tamaño conocido. Si se ha medido algo raro (una pieza que
   flota, un tamaño que no puede ser), lo dice.
3. **Aprobar** lo mete en la librería: desde entonces las escenas nuevas lo encuentran. **Corregir** lo cambia con una frase («el asa, de
   alambre»), y es otra consulta. **Descartar** lo borra.

Mientras no lo apruebes, las escenas siguen poniendo el bulto. Uno aprobado se puede quitar después con la × de su nombre. En los vídeos ya
montados no cambia nada, salvo que se vuelvan a montar.

## Los vídeos de antes

Los vídeos terminados antes de que existiera esto salen como **sin analizar**, cada uno en su estilo: pulsa **Analizar** en los
que quieras (uno a la vez; cada uno gasta un poco de cupo). Desde la consola: `python fabrica.py analizar <nombre>`.

{{.claude/skills/aprendizaje/SKILL.md § Al acabar: lo que dejas para el siguiente}}
