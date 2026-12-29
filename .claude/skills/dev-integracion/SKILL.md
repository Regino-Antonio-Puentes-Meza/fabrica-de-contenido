---
name: dev-integracion
description: Solo para cambiar el código de la fábrica (no para hacer vídeos). Recetas para añadir a la fábrica una plataforma nueva donde publicar (sus reglas de texto), un publicador (subir a una red con su API y OAuth) o un proveedor de render (otra forma de pintar los vídeos, como Higgsfield), siguiendo los contratos de herramientas/plataformas/ e integraciones/. Úsala cuando pidan soportar una red, una API de publicación o un servicio de render nuevos.
---

# Añadir una plataforma, un publicador o un proveedor de render

Esta skill es para quien **cambia el código** de la fábrica. Si te han pedido un vídeo, no es la tuya: `short-animado`.

Antes de nada, lee `integraciones/LEEME.md` (las capas, los contratos, dónde van los tokens, la cola). Las tres recetas
tienen la misma forma: **un fichero nuevo que cumple un contrato, y el registro lo encuentra solo**. Si para añadir uno
tienes que tocar el panel, la skill de los vídeos o `fabrica.py`, para y piénsalo: casi siempre es que el contrato no
está cumpliéndose (la única excepción prevista está en la receta 3).

**Lo que diga una API de fuera se comprueba en su documentación oficial, el día que se escribe**, y se apunta con la
fecha y el enlace junto al dato (como en `herramientas/plataformas/youtube.py`). Los límites cambian: nada de memoria.

## Receta 1 · Una plataforma nueva (dónde se publica y con qué reglas)

Es lo que hace que el panel la ofrezca, que el agente escriba su texto y que `publicacion.py` lo compruebe. No publica
nada solo (eso es la receta 2).

1. Comprueba sus reglas en su documentación oficial (o, si no las publica, en dos guías que coincidan, y quédate con lo
   más prudente): caracteres del texto (¿cuenta los emojis como dos? `publicacion.py` cuenta en UTF-16), cuántos
   hashtags, si lleva título y cuánto mide, si el vídeo tiene que ser vertical 9:16 y cuánto puede durar.
2. Crea `herramientas/plataformas/<clave>.py` copiando uno parecido. `PLATAFORMA` lleva todo lo de `CAMPOS` en
   `herramientas/plataformas/__init__.py`: `clave` (igual que el nombre del fichero), `nombre`, `orden`, `principal`
   (False: ya hay una principal, YouTube), `texto`, `hashtags` (mín, máx), `titulo` (0 si no lleva), `vertical`,
   `publicar` («api», «borrador» o «manual» mientras no haya publicador), `nota` (una línea para quien configura).
3. Si `vertical` es False o su tope no es el de las demás, **mira `herramientas/formatos.py`**: hoy, con cualquier
   plataforma marcada, el vídeo es vertical y de menos de 60 s. Una red que admita otra cosa obliga a decidir (con el
   dueño) si cambia esa regla.
4. Su logotipo (opcional): `panel/web/marcas/<nombre>.svg` y su línea en `LOGOS` de `panel/web/vistas/configuracion.mjs`.
5. `python herramientas/publicacion.py limites` la enseña. `python panel/pruebas/todas.py`: el registro la valida al
   cargar (`prueba_formatos`, `prueba_publicacion`), el esquema le da sus campos (hashtags fijos y firma) y la ayuda los
   explica sola (`prueba_ayuda`).
6. Si el texto de esa red tiene costumbres propias (como los títulos de YouTube), añádelas a `formato/BIBLIA.md` § 7, que
   es lo que lee el agente para escribirlo.

## Receta 2 · Un publicador (subir de verdad a una red)

El contrato está en `integraciones/publicadores/base.py` (`Publicador`, `Tokens`, `Pieza`, `Resultado`). Todavía no hay
ninguno: el primero también tiene que construir lo que el diseño de `integraciones/LEEME.md` deja descrito (el almacén de
tokens, la vuelta de OAuth en el panel y la cola). Hazlo en este orden, con un commit por paso:

1. **Comprueba la API** en su documentación oficial: el flujo OAuth (¿PKCE? ¿URL de vuelta exacta? ¿caducan los tokens de
   refresco?), los alcances mínimos para subir (`alcances`), cómo se sube un vídeo grande (por partes, reanudable), qué
   estados devuelve mientras lo procesa, los límites (por día, por cuenta) y si hace falta una auditoría o una revisión de
   la aplicación para publicar en público. Apunta todo con fecha y enlace en el docstring del publicador.
2. **El almacén de tokens** (si aún no existe): `panel/datos/conexiones/<red>-<cuenta>.json`, escrito con
   `nucleo.escribe_json(…, privado=True)` (0600), leído solo por el panel y el publicador. **Nunca** en `claves.env`,
   **nunca** de vuelta al navegador (el panel enseña «conectada como X, caduca tal día» y un botón para desconectar), nunca
   en un registro ni en un mensaje de error.
3. **Los datos de la aplicación OAuth** (id y secreto de la app en esa red), en `herramientas/claves.py` como las demás
   claves (`TODAS`) y en `panel/cuentas.py` (`SERVICIOS`), para que se pongan en Ajustes como las de siempre.
4. **La conexión en el panel**: una ruta que da la URL de autorización (con un `state` aleatorio de un solo uso, guardado
   con la sesión y con caducidad) y una de vuelta (`/api/conexiones/<red>/vuelta`) que comprueba el `state`, canjea el
   código y guarda los tokens. Las dos, después de `if not self._dentro()` en `panel/servidor.py`. La vuelta necesita la
   dirección pública HTTPS del panel (`NOCTURNO_URL_PUBLICA`): sin ella, el botón de conectar no sale. La conexión va con
   un perfil (un canal): en `panel/esquema.py` no, porque no es un ajuste sino una cuenta; en Configuración → Plataformas,
   junto a la red, un botón «Conectar».
5. **El publicador**: `integraciones/publicadores/<clave>.py` (la misma clave que su plataforma), con `url_autorizacion`,
   `canjea`, `refresca`, `publica` y `consulta`. `publica` recibe la pieza ya preparada (`herramientas/publicacion.py
   prepara`: el texto lleva sus hashtags, la firma y los créditos) y devuelve un `Resultado`. **Si la subida se corta a
   mitad, `incierto`, nunca `fallo`**: un reintento podría publicar dos veces. Si la red solo deja borradores (TikTok sin
   auditoría), `borrador`.
6. **La cola** (`integraciones/cola.py` ya tiene las reglas; `siguiente()` dice qué toca): un registro que solo se añade
   (`panel/datos/publicaciones.jsonl`), una fila por intento, movido por el bucle del panel (`Trabajos.bucle`, fuera del
   cerrojo, como la programación). Relanzar es una fila nueva que apunta a la anterior.
7. **Antes de activarlo para nadie**: el agente de los vídeos corre con todos los permisos y el mismo usuario del sistema
   que el panel, y podría leer `panel/datos/conexiones/`. El publicador tiene que correr con otro usuario (o el agente,
   con uno sin acceso). Esto lo decide el dueño: dilo y no lo actives sin su visto bueno.
8. **Pruebas sin red**: un servidor de mentira en `127.0.0.1` que hace de la API (autoriza, canjea, sube, devuelve estados,
   corta a mitad), y comprobaciones de que los tokens no salen nunca por `/api/`, que el `state` no se reutiliza, que un
   corte da `incierto` y que la cola no vuelve a subir lo incierto. La ficha de su plataforma pasa a `publicar: "api"`.

## Receta 3 · Un proveedor de render (otra forma de pintar los vídeos)

El contrato está en `integraciones/render/base.py` (`ProveedorRender`, `Capacidades`, `Estimacion`, `Trabajo`). Hay dos de
ejemplo: `hyperframes.py` (delega en `herramientas/manos.py`) y `blender.py` (en `herramientas/realista.py`), que además pide
permiso antes de gastar y tiene su guía al lado.

1. **Comprueba su API** (oficial): cómo se pide (síncrono o por solicitudes: enviar, guardar el id, consultar el estado o
   recibir un webhook, descargar), qué tamaños y duraciones admite, cuánto cuesta y cómo se cobra, qué no deja generar
   (contenido, personas reales), si los resultados se pueden usar comercialmente, y si los webhooks pueden llegar
   repetidos (se deduplican por id).
2. `integraciones/render/<clave>.py`: `clave`, `nombre`, `estilos` (los que pinta), `claves` (las de `herramientas/claves.py` que necesita),
   `capacidades` (con `genera`: «escena» si pinta la escena del motor, «clips» si genera tomas que se montan, «video» si lo
   hace todo), y `listo`, `estima`, `render`, `estado`. `estima` sale de cifras medidas o de su tarifa publicada (con la
   fecha), nunca inventadas, y dice qué no cuenta.
3. **El dinero**, como lo demás: lo que gaste se apunta (en el libro de `manos.py` o en uno suyo que `costes.py` sepa
   leer) y respeta el tope del día y el `tope_vast` del vídeo (o uno suyo en el encargo). Nada que gaste sin tope.
4. Su guía para el agente, `integraciones/render/<clave>.GUIA.md`: qué tiene que dejar el agente en la carpeta del vídeo
   para este proveedor (en vez de los platós y actos de las puertas 4 y 5 de la skill), cómo se pide una previa y el
   render, y qué mirar en el resultado.
5. **Lo que sí toca el núcleo** (con el visto bueno del dueño): un proveedor nuevo es un estilo nuevo. Su línea en `ESTILOS`
   (`herramientas/formatos.py`, con `"disponible": False` hasta que un vídeo entero salga bien; el Estudio, el perfil y la ayuda
   lo sacan de ahí), su skill `estilo-<clave>` con lo que cambia en las puertas 4 y 5, y su párrafo en `fabrica.py _carta`.
   Mira cómo está hecho con `realista`.
6. Pruebas sin red (`prueba_integraciones` es la forma): el registro lo encuentra, `admite` dice la verdad, `estima` crece
   con la duración y los píxeles, y un servidor de mentira hace de su API (enviar, estados, webhook repetido, fallo).

## Al acabar cualquiera de las tres

- `python panel/pruebas/todas.py`, todas bien; si hay pantalla nueva, la prueba en el navegador (`dev-pruebas`).
- `integraciones/LEEME.md` al día (la tabla de «Lo que dicen hoy las APIs», con la fecha).
- `dev-revision` antes del commit.
