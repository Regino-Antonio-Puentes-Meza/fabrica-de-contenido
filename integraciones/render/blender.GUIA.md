# Pintar con Blender (`blender`)

Es el proveedor de los vídeos con `"estilo": "realista"`. Cómo se hace la escena está en la skill `estilo-realista`: cárgala antes de la
puerta 1. Aquí, lo que este proveedor recibe, lo que devuelve y qué mirar.

## Lo que recibe

En la carpeta del vídeo, con la voz ya grabada (`voz/palabras.json`, `voz/turnos.json`, `voz/voz.json`):

- `escena/historia.json`: los actos por orden y en qué palabra empieza cada uno.
- `escena/reparto.json`: quién es cada personaje en todo el vídeo.
- `escena/actos/` y `escena/platos/`: los sitios y lo que pasa, en Python (`obra.py`) o en JSON (`escena.py`).

Nada de `platos/*.js` ni `actos/*.js`: esos son del motor de dibujos.

## Cómo se le pide

| Qué | Con qué |
|---|---|
| Que cuadre con la voz, sin abrir Blender | `python herramientas/realista.py plan <vídeo>` |
| Montar y mirar | `realista.py monta <vídeo>` y `realista.py fotos <vídeo>` |
| La previa y el final | `realista.py render <vídeo> --previa` y `realista.py render <vídeo>` |
| Lo que va a tardar y a costar | `realista.py estima <vídeo>`: no alquila nada |

Un render son horas. Dentro de una sesión de la fábrica no se espera: queda pedido, el director acaba su turno y la fábrica lo llama con el vídeo hecho.

## Dónde se pinta

No lo decide el director. Lo dice quien encarga el vídeo, en su perfil o en la ficha del panel, y puede cambiarlo a mitad: lo pintado vale igual.

- **En este equipo**: gratis. Lo que se corta sigue por donde iba.
- **En máquinas alquiladas**: varias a la vez, más cuanto más dura el vídeo (unas diez para un minuto; ninguna que no adelante al menos medio minuto), que se van repartiendo lo que falta. Antes de alquilar, el vídeo se para con el precio a la vista y espera un sí.
  Lo que gasta se apunta a su nombre y no pasa de lo permitido. Las máquinas se apagan siempre, también si algo falla. Lo pintado va llegando mientras se pinta, sin perder nada
  de calidad por el camino. Con una conexión lenta se alquilan menos: `FABRICA_BAJADA_MBS` dice los megas por segundo que baja la de esta instalación (8, si no se dice).

## Lo que devuelve, y qué mirar

`renders/previa.mp4` (la mitad de tamaño, un fotograma de cada dos) y `renders/render.mp4`, con los subtítulos y **sin sonido**. Luego van `mezcla.py`, `labios.py` y
`hoja.py qa`, como siempre. Además de lo de la lista de la puerta 7:

- que no salte la luz ni la ropa entre un tramo y el siguiente (si se pintó en varias máquinas, ahí se notaría);
- que las bocas vayan con la voz y que nadie se quede con los brazos colgando;
- que ningún pie resbale ni se hunda, y que nadie atraviese a otro.
