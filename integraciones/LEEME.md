# Integraciones: con qué se renderiza y dónde se publica

Esta carpeta es el sitio de lo que habla con servicios de fuera que **no son el núcleo** de la fábrica. Hoy contiene los
**contratos**: lo que tiene que saber hacer un proveedor de render o un publicador para enchufarse sin tocar
`fabrica.py`, la skill ni el panel. Ninguno habla todavía con un servicio real: el render de siempre (HyperFrames en
vast.ai) sigue entrando por `herramientas/manos.py`, y publicar sigue siendo copiar y pegar desde la ficha del vídeo.

La receta paso a paso para añadir uno está en `.claude/skills/dev-integracion/SKILL.md`.

## Las tres capas

| Capa | Qué es | Dónde |
|---|---|---|
| Núcleo | Del encargo al máster: el orquestador, la skill, el motor, las herramientas | `fabrica.py`, `.claude/skills/short-animado/`, `motor/`, `herramientas/` |
| Configuración | Qué pide cada canal y cada vídeo: perfiles, formatos, contenidos, el esquema | `panel/perfiles.py`, `panel/esquema.py`, `herramientas/formatos.py` |
| Plataformas | Las reglas de cada red: límites del texto, hashtags, título, cómo se publica | `herramientas/plataformas/<red>.py` |
| Integraciones | Los servicios de fuera: proveedores de render y publicadores | `integraciones/` |

La regla: **cada capa solo mira hacia abajo** por su contrato. El panel no sabe cómo se publica en YouTube; pide al
registro de publicadores el de `youtube` y le da el vídeo. Un publicador no sabe qué es un perfil; recibe el texto ya
preparado (`herramientas/publicacion.py prepara`).

## Proveedores de render (`integraciones/render/`)

Un fichero por proveedor con una clase que hereda de `ProveedorRender` (`render/base.py`). Declara lo que sabe hacer
(`capacidades`: tamaños, duración máxima, si pinta una escena de la fábrica o genera clips por su cuenta), cuánto
costaría un vídeo (`estima`), si tiene sus claves (`listo`) y cómo se pide un render (`render`) y se sigue (`estado`).

- `hyperframes` es el de hoy, escrito como el primero del registro: delega en `herramientas/manos.py`.
- Uno como Higgsfield (generación por solicitudes: se envía, se consulta el estado o llega un webhook, se descarga)
  encaja en la misma forma. **Lo único que obliga a tocar una vez el núcleo**: las puertas 4 y 5 de la skill hablan de
  platós y de three.js. Cuando haya un segundo proveedor que no pinte escenas, el encargo dirá cuál (`render` en
  `encargo.json`) y la carta de `fabrica.py` mandará leer la guía del proveedor (`GUIA.md` junto a su fichero) en vez de
  esas puertas. Después, añadir un tercero ya no toca nada.

## Publicadores (`integraciones/publicadores/`)

Un fichero por plataforma (`youtube.py`, `tiktok.py`…) con una clase que hereda de `Publicador` (`publicadores/base.py`).
La plataforma ya dice en su ficha cómo se le llega (`publicar`: `api`, `borrador` o `manual`).

### Las cuentas conectadas (OAuth)

- Cada canal conecta **su** cuenta de cada red con OAuth. Los tokens **no** van con las claves de la fábrica
  (`claves.env`, que lee el agente que hace los vídeos): van en `panel/datos/conexiones/<red>-<cuenta>.json`, con permisos
  0600, y el panel **nunca** los devuelve al navegador (solo «conectada como X, caduca tal día»).
- Lo que sí va con las claves de siempre (`herramientas/claves.py`) son los datos de la **aplicación** OAuth de cada red
  (su id y su secreto), porque son de la instalación, no de un canal.
- La vuelta de OAuth necesita la dirección pública del panel (`NOCTURNO_URL_PUBLICA`, HTTPS) y un `state` de un solo uso
  ligado a la sesión, que se comprueba al volver.
- **Antes de activar la publicación de verdad**: el agente de los vídeos corre con todos los permisos y con el mismo
  usuario del sistema que el panel, así que podría leer `panel/datos/`. El publicador tiene que correr con otro usuario
  (o el agente, con uno sin acceso a `conexiones/`). Sin eso, un vídeo con una fuente maliciosa podría acabar publicando.

### La cola de publicación (`integraciones/cola.py`)

Cada publicación es una fila en un registro que solo se añade (`panel/datos/publicaciones.jsonl`), con estos estados:

```
pendiente → subiendo → procesando → publicado
                ↓            ↓
              fallo        fallo          (reintentos espaciados: 1 min, 5 min, 30 min, 2 h; luego, se queda en fallo)
                ↓
            incierto                      (se cortó a mitad de la subida: NO se reintenta solo, por si ya se publicó)
```

- Qué se apunta: el vídeo, la plataforma, la cuenta, cuándo, el estado, el id y la URL en la plataforma, el error, y
  quién la pidió (el panel o la programación).
- **Relanzar** es una fila nueva que apunta a la anterior: el registro no se reescribe nunca.
- `incierto` lo resuelve una persona (mirando la plataforma) o el publicador, si sabe consultar por un id propio que
  mandó al subir.

## Lo que dicen hoy las APIs (25-12-2026)

| Red | Situación |
|---|---|
| YouTube | `videos.insert` sube y publica; desde noviembre de 2026 un proyecto sin verificar ya no queda en privado. Cuota aparte para subidas (100 al día por proyecto) |
| Instagram | API de publicación de contenido con cuenta profesional: contenedor `REELS` y `media_publish`, con subida directa del archivo |
| TikTok | Sin auditoría solo publica en privado, y sus normas no admiten herramientas para subir a cuentas propias: lo realista es subir un borrador y publicarlo desde la app |
| Facebook | Hay API de Reels para páginas; por comprobar cómo es hoy antes de escribir su publicador |
