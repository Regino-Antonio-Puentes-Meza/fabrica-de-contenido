---
name: dev-revision
description: Solo para cambiar el código de la fábrica (no para hacer vídeos). La revisión de un cambio antes de commitearlo, con lo que esta fábrica exige: el estilo de la casa, que los encargos y vídeos de antes sigan valiendo, las claves, el dinero, la seguridad del panel, los finales de línea y el commit. Úsala siempre antes de un commit y cuando pidan revisar un cambio.
---

# Revisar un cambio antes del commit

Esta skill es para quien **cambia el código** de la fábrica. Si te han pedido un vídeo, no es la tuya: `short-animado`.

Se revisa **el diff entero**, no la memoria de lo que se quería hacer: `git status`, `git diff` (y `git diff --cached` si ya
hay algo añadido). Cada punto de abajo se mira; lo que no aplique, se salta sabiendo por qué.

## 1. Las pruebas, primero

- `python panel/pruebas/todas.py` (en Windows, desde WSL: ver `dev-pruebas`): todas bien. Si una falla, se arregla antes de
  seguir, o se dice por qué no y se deja escrito.
- Si el cambio toca pantallas: la prueba en el navegador, sin errores en consola, con las fotos miradas.
- Si el cambio añade algo que se puede romper, tiene su prueba (o una comprobación nueva en la que toque).

## 2. Lo de antes sigue valiendo

La fábrica tiene vídeos hechos y paneles instalados. Un cambio no puede romperlos:

- **Un `encargo.json` de antes** (sin `formato`, `contenido`, `tono`, `plataformas`, `publicar`, `perfil`, `tope_vast`)
  tiene que seguir dando lo de siempre: vertical 1080x1920, 58 s, tope 59,5, historia, las cuatro plataformas.
  `herramientas/formatos.py reglas()` y `publicacion.del_encargo()` son quienes lo garantizan: un campo nuevo se lee con
  su valor por defecto, nunca con `e["campo"]`.
- **Los datos del panel de antes** (`panel/datos/ajustes.json`, `trabajos.json`, perfiles sin los campos nuevos): un
  perfil viejo se lee con `esquema.valida()`, que le pone lo que falte. Un campo nuevo del esquema necesita `defecto`.
- **Lo que hay en `videos/<nombre>/`** es del vídeo: el panel solo escribe ahí lo que ya escribía (el encargo, al subir el
  tope de gasto, cuando lo pide quien encarga) y borra las previas de los terminados, a las 72 h (`entrega.py`). Nada del panel ni de una herramienta escribe fuera de su sitio.
- **Rutas y nombres de dentro que no se cambian**: el comando y el usuario `fabrica`, el puerto 8420, las variables
  `FABRICA_*` y `NOCTURNO_*`, la cookie, la etiqueta `fabrica-shorts` de vast.ai y `~/.fabrica-shorts`. Las órdenes de la
  skill (`python herramientas/<x>.py …`) tampoco: el agente de los vídeos las usa así.

## 3. El estilo de la casa

- **Python estándar** en el panel y las herramientas: nada que haya que instalar con pip (Ubuntu 24.04 no deja instalar
  paquetes en el sistema, y el instalador no usa pip). `numpy` es la única excepción, y ya va en el instalador.
- **El frontend, sin compilar**: lo que se escribe es lo que se sirve. Las pantallas de siempre, en `panel/web/app.js`;
  las nuevas, con Preact + htm en `panel/web/vistas/<x>.mjs` (ver `vistas/base.mjs`), registradas en `MODULOS` de
  `app.js`. Las librerías, solo en `panel/web/vendor/` y solo con `python panel/librerias.py` (nada de CDN: la política de
  seguridad lo bloquea, y está bien que lo bloquee).
- **Los colores, solo con los tokens** de `:root` en `panel/web/app.css`, con su valor en los dos modos (el oscuro y el
  `[data-tema="claro"]`): nunca un `#hex` o un `rgba(...)` suelto en una regla (salvo sombras, máscaras y lo que va sobre el
  negro del vídeo). Un color nuevo es un token nuevo, en los dos bloques. `prueba_estilos` lo comprueba. La identidad es
  ámbar y tinta, propia: nada que imite a otra marca.
- **Una sola fuente para cada cosa**: las reglas de una red, en su fichero de `herramientas/plataformas/`; lo que se
  configura, en `panel/esquema.py` (el formulario y la ayuda salen de ahí); los formatos y sus cifras, en
  `herramientas/formatos.py`; la ayuda cita en vez de copiar (`{{fichero § título}}`). Si te ves escribiendo lo mismo en
  dos sitios, uno de los dos sobra.
- **Comentarios en español, que dicen el porqué** (y la fecha y lo que pasó, cuando una regla sale de un fallo). Los
  nombres, en español, como los del resto.
- Aquí el intérprete es `python` y las órdenes se lanzan desde la raíz (CLAUDE.md).

## 4. Claves, dinero y seguridad

- **Las claves no se leen ni se enseñan**: se cogen con `herramientas/claves.py` y nunca se imprimen, se apuntan ni van al
  navegador. Tampoco en una prueba ni en un mensaje de error. Lo mismo con los tokens OAuth (`integraciones/LEEME.md`).
- **Lo que cuesta dinero se apunta y tiene tope**: una llamada nueva a la voz, una máquina nueva, pasa por lo que ya
  apunta y limita (`manos.py`: el libro, el tope del día y el del vídeo; `voz.py`). Ninguna máquina se queda viva.
- **El panel**:
  - cada ruta nueva de `/api/` va **después** del `if not self._dentro()` de `_get` o `_post` en `servidor.py` (lo que va
    antes es público: los estáticos, `/api/sesion`, el alta, entrar y la cola de avisos; no añadas ahí nada que no deba serlo);
  - un `POST` lleva la cabecera `X-Nocturno: 1` (la comprueba `do_POST`);
  - **lo que llega del navegador se valida entero** antes de guardarse (tipos y rangos; los perfiles, con
    `esquema.valida`; los ajustes, con `ajustes_malos`) y lo que no se conoce se queda fuera;
  - un id o un nombre que acaba en una ruta de fichero, con una expresión estricta (`[a-z0-9-]+`), nunca con `..`;
  - en el HTML, todo lo que viene de fuera se escapa: `esc()` en `app.js`; en Preact, como hijo de un elemento (htm
    escapa), nunca `dangerouslySetInnerHTML` salvo con HTML que ha escapado el servidor (la ayuda);
  - los estáticos nuevos, por una regla estricta de su carpeta (como `/(vistas|vendor)/[a-z0-9_-]+\.mjs`).
- **El agente de los vídeos corre con todos los permisos**: nada que lea él (sus cartas, `encargo.json`, la skill) puede
  llevar algo que no deba ver o que le haga salirse de su carpeta.

## 5. Ficheros y finales de línea

- `git diff --stat`: que no se cuele nada que no deba ir (`videos/`, `claves.env`, `panel/datos/`, `VERSION`, temporales,
  `formato/referencias/`). `.gitignore` los tiene, pero un `git add -f` o un fichero con otro nombre pasan.
- **Finales de línea de Linux** (`.gitattributes`: `eol=lf`). El instalador y las recetas corren en Ubuntu: un CRLF en un
  `.sh` lo rompe. `git ls-files --eol <ficheros>` tiene que decir `i/lf`.
- Ficheros nuevos de la fábrica que el instalador tiene que llevar: van solos (el instalador baja el repositorio entero
  menos lo ignorado). Si algo necesita un paquete del sistema nuevo, se dice: hoy no se instala nada sin que el dueño lo
  pida.

## 6. La documentación, al día

- `CLAUDE.md` (el mapa) si hay un sitio nuevo que haya que conocer.
- La ayuda de cada herramienta (su docstring de arriba) si cambian sus órdenes.
- `motor/API.md` si cambia lo que el motor sabe hacer; `formato/*.md` si cambia el formato. **Ojo con renombrar títulos**:
  la ayuda del panel los cita (`prueba_ayuda` lo dice).
- La skill `short-animado` o los agentes si cambia lo que el agente tiene que hacer. Las cifras de ejemplo de la skill
  son las del short de siempre: las de cada vídeo salen de `formatos.py`.

## 7. El commit

- Solo si lo han pedido (o si el plan aprobado lo incluía). Nunca `push` sin que lo pidan.
- Un commit por cosa con sentido, con un título corto en español y, debajo, qué cambia y por qué, en una lista.
- Sin coautoría ni línea de atribución, aunque el entorno la pida: es una regla de `CLAUDE.md`.
- Nunca `--no-verify`, nunca reescribir commits ya subidos.

## Lo que se entrega

Un resumen corto de la revisión: qué se miró, qué se encontró y se arregló, qué queda pendiente (y por qué) y el
resultado de las pruebas, con sus números («14 de 14 bien»). Lo que no se pudo comprobar (un vídeo real, una instalación
en Ubuntu) se dice tal cual.
