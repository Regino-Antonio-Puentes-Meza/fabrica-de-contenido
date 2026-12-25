# Formatos y tamaño libre

Un perfil elige la forma del vídeo y lo que se cuenta. Lo de siempre es un short vertical de unos 58 s con una historia;
todo lo demás se elige en [Configuración](#/configuracion) → Formato y tamaño, y Contenido y tono.

## Los formatos

{{formatos}}

**Con plataformas marcadas** (Shorts, TikTok, Reels), el vídeo es vertical 9:16 y nunca llega a 60 s (el tope es de
59,5 s): es lo que piden para salir como vídeo corto. **Sin ninguna plataforma**, el formato es libre: horizontal,
cuadrado, retrato o el ancho y el alto que digas (pares, de 320 a 1920 píxeles), y la duración que quieras, de 5 a 180 s.
Sin tope, el panel le pone uno con un 10 % de margen.

Lo que cambia por dentro: el motor encuadra por la altura (en 16:9 el mismo plano enseña más a los lados), los subtítulos
se colocan según la forma, y el control de calidad mide el tamaño pedido. Las cifras de cada vídeo (palabras, planos,
duración) salen de su duración: `python herramientas/formatos.py videos/<nombre>` las dice.

{{formato/CONTENIDOS.md § Si el vídeo no es vertical}}

## Lo que se cuenta

{{contenidos}}

Cada tipo tiene su guía, que el agente lee antes de empezar. En un anuncio o una presentación, el vídeo solo dice del
producto o de la empresa lo que tú hayas escrito (en «Cómo lo quieres» o en la idea): ningún precio ni dato inventado.

{{formato/CONTENIDOS.md § Lo que vale para todos}}

## El tono

{{tonos}}

## Lo que tapan las aplicaciones

Solo cuenta si el vídeo va a alguna plataforma:

{{formato/BIBLIA.md § 5.5}}
