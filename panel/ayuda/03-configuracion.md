# Configuración

[Configuración](#/configuracion) guarda los **perfiles**: uno por canal o cuenta. Lo que elijas en un perfil es lo que
llevan sus vídeos **nuevos**; los ya encargados no cambian (cada vídeo copia lo suyo al crearse). Los cambios se guardan
con el botón **Guardar**: si algo no vale, el panel dice qué y dónde, y no guarda nada.

## Canal

{{campos canal}}

## Contenido y tono

{{campos contenido}}

## Formato y tamaño

{{campos formato}}

Más sobre los formatos y el tamaño libre: [Formatos y tamaño libre](#/ayuda/formatos).

## Plataformas

{{campos plataformas}}

## Modelo y costes

{{campos costes}}

Además, en esta pestaña está el **tope del cupo de Claude**, que vale para todos los perfiles. Más en [Costes](#/ayuda/costes).

## Programación

{{campos programacion}}

Cómo funciona por dentro: cada turno se hace **una vez**, dentro de las dos horas siguientes a su hora (a la hora del
servidor). Si el panel estaba apagado, ese turno se salta: no se acumulan vídeos atrasados. Los vídeos encargados esperan
en la cola si el cupo de Claude no deja, como los demás.
