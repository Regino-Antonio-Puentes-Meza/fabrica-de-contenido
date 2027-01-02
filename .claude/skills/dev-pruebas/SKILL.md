---
name: dev-pruebas
description: Solo para cambiar el código de la fábrica (no para hacer vídeos). Cómo correr las pruebas de la fábrica (panel/pruebas/), cómo leer lo que dicen, cómo escribir una nueva y cómo probar una pantalla del panel en un navegador sin ventana. Úsala al tocar el panel, las herramientas, el motor, la skill o los agentes, antes de dar un cambio por bueno, y cuando una prueba falle.
---

# Las pruebas de la fábrica

Esta skill es para quien **cambia el código** de la fábrica. Si te han pedido hacer, continuar o corregir un vídeo, no es
la tuya: usa `short-animado`.

## Lo que hay

- `panel/pruebas/prueba_*.py`: una prueba por cosa (el alta del panel, la espera por cupo, las fotos por partes, las ideas,
  las máquinas, la publicación, la sintaxis de las escenas, los formatos, los perfiles, la ayuda, las librerías de
  JavaScript, las integraciones…). Cada una es un script suelto, **sin framework**: Python estándar, una función
  `comprueba(que, ok, detalle)` que pinta ✓ o ✗, y al final «TODO BIEN» o «N FALLOS» y sale con 1 si algo falló.
- `panel/pruebas/todas.py`: las corre todas a la vez, cada una con su propia copia de la fábrica y su propio HOME, en una
  ruta con espacio y tilde: así salta lo que solo falla en la carpeta de quien los tiene.
- `panel/pruebas/claude-falso*` y `claude-limite*`: un CLI de Claude de mentira (contesta como el de verdad, o con un aviso
  de límite) para probar el orquestador sin gastar cupo.
- Ninguna prueba gasta dinero ni usa la red de verdad: `FABRICA_SIN_MAQUINAS=1` impide alquilar máquinas; la voz, Vast.ai y
  Cartesia se prueban con servidores de mentira en `127.0.0.1` o con sus respuestas guardadas. El de Cartesia (catálogo, muestras
  y locución) es `cartesia_falso.py`: su entorno se pone **antes** de importar nada de `herramientas/`, y `solo_yo(idiomas)` corta
  la prueba si aun así fuera a llamar al de verdad.
- Para el «3D realista» hay tres más. `vast_falso.py` hace de vast.ai y de sus máquinas (se alquilan, arrancan, se apagan a mitad);
  `blender_falso.py` hace de Blender, y cada fotograma suyo es de un color que dice de qué acto es y cuál; `director_falso.py` hace del
  agente: ejecuta las órdenes que se le dejan escritas. Lo que saben fingir (que tarde, que se caiga, que pinte mal) está arriba en cada uno.
  Y para probar solo las cuentas de un módulo de `motor/taller/estudio/` que importa `bpy`, sin pintar nada, `bpy_falso.pon()` antes de importarlo.

## Correrlas

```bash
python panel/pruebas/todas.py                       # todas (un par de minutos): «N de N bien»
python panel/pruebas/todas.py prueba_perfiles -v    # una (o varias), con su salida entera
python panel/pruebas/prueba_formatos.py             # una suelta, en primer plano (también se aísla sola)
```

- **En Windows**, `python` es el alias de la tienda y no ejecuta nada, y faltan ffmpeg y node: se corre desde WSL.
  `wsl -e python3 panel/pruebas/todas.py` desde la raíz (en Git Bash, con `MSYS_NO_PATHCONV=1` delante para que no
  cambie las rutas). WSL ve el repositorio en `/mnt/c/…`, que es lento de leer: una prueba lanzada suelta desde ahí puede tardar minutos (la de la
  ayuda, más de 100 s en vez de 4). Lánzala con `todas.py`, que la copia antes a `/tmp`.
- **Dos tandas a la vez como mucho.** Cada prueba lleva su copia de la fábrica a `/tmp`, que en WSL es memoria (3,9 GB): con doce a la vez se llenó, y tres
  fallaron con «No space left on device» sin que el código tuviera nada (1-1-2027).
- **Siempre todas antes de un commit**, no solo la de lo que has tocado: las piezas se tocan entre sí (un cambio en
  `formatos.py` rompe el control de calidad, uno en el esquema rompe la ayuda).
- Una prueba que falla **no se arregla quitando la comprobación**. Primero: ¿falla el código o la prueba? Lee el `→` del ✗
  (el detalle). Si la prueba estaba mal (una cuenta equivocada, una suposición que dejó de ser cierta), se corrige la
  prueba y se dice en el commit; si el código, el código.
- Si una prueba tarda de más o se queda colgada, `todas.py` la corta a los 300 s. Una que mide tiempos puede fallar con la
  máquina muy cargada: se repite sola antes de tocar nada.

## Qué prueba toca a qué

| Si cambias | Mira sobre todo |
|---|---|
| `panel/servidor.py`, rutas, sesión | `prueba_alta`, `prueba_perfiles`, `prueba_ayuda`, `prueba_librerias` |
| `panel/esquema.py`, `panel/perfiles.py`, `panel/trabajos.py` | `prueba_perfiles` (y `prueba_ayuda`: cada campo tiene su sitio en la ayuda) |
| `panel/ideas.py` (las categorías y lo que se le pide a Claude) | `prueba_ideas` |
| «Revisar guion» (solo el texto, o con su voz) y los tiempos de la tarjeta: `panel/trabajos.py`, `panel/videos.py` | `prueba_revisar` |
| `herramientas/formatos.py`, `fabrica.py nuevo` o la carta | `prueba_formatos` |
| Quitar un estilo (`formatos.RETIRADOS`), o lo que pasa con los encargos y perfiles que lo pedían | `prueba_retirados` |
| `herramientas/plataformas/`, `publicacion.py` | `prueba_publicacion`, `prueba_formatos` |
| `herramientas/principales.py`, `panel/personajes.py` | `prueba_principales`, `prueba_foto`, `prueba_perfiles`, `prueba_estudio_escena` |
| `herramientas/escenarios_guardados.py`, `panel/escenarios_panel.py`, `motor/escenarios/`, `motor/kit/blandas.js`, `pueblo.js` y `origenes.json` | `prueba_escenarios`; si se tocó el motor, `prueba_motor_repetible` |
| `panel/desde_foto.py` (lo que se le pide a Claude y lo que se acepta de vuelta) | `prueba_foto`: nunca con la foto de nadie, y tiene que seguir pasando que no quede en ningún fichero |
| `herramientas/voces.py`, `voz.py`, `idiomas.py` | `prueba_voces`, `prueba_dialogo`, `prueba_expresiones`, `prueba_reparto_voces` |
| `herramientas/labios.py`, `motor/src/boca.js`, quién habla en `motor.js` | `prueba_labios` (las voces, en `labios_voces.json`, sin su audio) |
| `herramientas/memoria.py` | `prueba_memoria`, `prueba_modelar` |
| `herramientas/modelar.py`, `panel/modelos.py`, `motor/taller/estudio/` (`formas.py`, `objetos.py`, `libreria.py`, `modela.py`) | `prueba_modelar` |
| `herramientas/consulta.py` (una pregunta a Claude) | `prueba_foto`, `prueba_modelar` |
| `herramientas/despierto.py` | `prueba_despierto` |
| `motor/taller/estudio/` (`trabajos.py`, `tierra.py`, `faena.py`: cavar a partir de una frase) | `prueba_trabajos`, `prueba_memoria`. En Blender, montar una frase y leer sus `MEDIDAS`: la mano en el mango, el mango por fuera del cuerpo, el hoyo a su hora y la tierra que cuadra |
| `motor/taller/estudio/` (`indicacion.py`, `pedido.py`, `valida.py`: de la frase a la escena) | `prueba_lenguaje`, `prueba_frases`, `prueba_descripcion`, `prueba_realista` |
| `motor/taller/estudio/` (`agarres.py`, `manejo.py`, `asientos.py`, `corros.py`, `encuadre.py`: las manos, sentarse, y desde dónde se miran) | `prueba_agarres`, `prueba_sentarse`, `prueba_camara`. En Blender, mirar la secuencia entera de cómo se agacha, no un fotograma suelto |
| `motor/taller/estudio/` (`revisor.py`, `solidos.py`, `agarrado.py`, `conversa.py`: qué se rechaza antes del render final, cómo se coge lo desconocido y las manos de quien habla) | `prueba_revisor` (tarda un minuto: sin Blender, las mallas se miden a mano), `prueba_realista`, `prueba_memoria`. En Blender, montar alguien que coja, se siente y lleve algo, y mirar `--primeros-planos` |
| `motor/taller/estudio/` (`agua.py`, `mar.py`, `parajes.py`, `superficie.py`) | `prueba_agua`, `prueba_suelo` |
| `motor/taller/estudio/` (`lugares.py`, `paisaje.py`, `arboles.py`) | `prueba_sitios`, `prueba_arboles`, `prueba_descripcion` |
| `motor/taller/estudio/` (`cortes.py`, `retoques.py`, `melena.py`, `huellas.py`) | `prueba_ropa`, `prueba_melena`, `prueba_huellas`. Y mirarlo en una foto de alguien agachado: la ropa se atraviesa ahí |
| `motor/taller/estudio/` (`facciones.py`, `variacion.py` y `reparto.py`, que leen cómo es alguien, también sin Blender) | `prueba_estudio_escena`, `prueba_estudio_movimiento`, `prueba_labios`, `prueba_foto` (y en Blender, `comprueba_escena.py` y `comprueba_movimiento.py`) |
| `herramientas/manos.py` | `prueba_manos`, `prueba_realista`, `prueba_formatos` (el tope por vídeo) |
| `herramientas/realista.py`, `cuadrilla.py`, `taller.py`, `recetas/blender.sh`, `estudio/rueda.py`, `estudio/viaje.py`, o dónde se pinta en el panel | `prueba_realista` (y en Blender de verdad, montar y pintar unos fotogramas) |
| `herramientas/entrega.py`, `mezcla.py`, `hoja.py`, o cuándo un vídeo cuenta como terminado | `prueba_entrega`, `prueba_realista`, `prueba_revisar`, `prueba_aprendizaje` |
| `fabrica.py producir`, las esperas | `prueba_espera`, `prueba_entrada_claude` |
| `panel/ayuda.py`, `panel/ayuda/*.md`, o **cualquier título** de `formato/*.md` o `motor/API.md` | `prueba_ayuda` (las marcas citan secciones por su título) |
| `panel/web/vendor/` o `panel/librerias.py` | `prueba_librerias` |
| `integraciones/` | `prueba_integraciones` (y `prueba_realista`, si es el proveedor de Blender) |
| `panel/web/` (pantallas) | todas, **y el navegador** (abajo) |

## Escribir una prueba nueva

Copia la forma de una que se parezca (`prueba_formatos.py` si trabaja sobre la fábrica, `prueba_perfiles.py` si habla con
el panel por HTTP). Las reglas:

1. **Aislada.** Nunca escribe en el repositorio, en `videos/`, en `panel/datos/` ni en el HOME de verdad:
   - si crea vídeos, copia la fábrica a una carpeta temporal (`shutil.copytree(…, ignore=…(".git", "videos", …))`) y
     trabaja ahí;
   - los datos del panel, en una carpeta temporal (`NOCTURNO_DATOS` o `--datos`), y `HOME`/`USERPROFILE` a otra;
   - **importar el panel escribe en sus datos** (`nucleo.py` crea `DATOS`): pon `NOCTURNO_DATOS` antes de importar, o
     importa en otro proceso (`subprocess` con su `env`).
2. **Sin dinero y sin red**: `FABRICA_SIN_MAQUINAS=1`; los servicios de fuera, con un servidor de mentira en `127.0.0.1` en
   un puerto libre (`socket.bind(("127.0.0.1", 0))`).
3. **Cada `comprueba` dice una cosa que tiene que ser verdad**, en español, como la leería quien no conoce el código
   («sin plataformas no se piden textos ni publicacion.json»), con el detalle que ayude a ver por qué falla.
4. **Prueba lo que rompería algo de verdad**, también los casos raros: un encargo de antes (sin los campos nuevos), una
   entrada mala (un id con `../`, un número fuera de rango), dos cambios seguidos, reiniciar a mitad.
5. Borra lo suyo en un `finally`. Sale con `sys.exit(1 if fallos else 0)`.
6. Docstring arriba con la orden y qué prueba, como las demás. `todas.py` la encuentra sola por su nombre.

## Probar una pantalla en el navegador

Una pantalla del panel no está probada hasta que se ha visto. Sin instalar nada, con el Edge (o Chrome) que ya haya y su
protocolo de depuración:

1. Arranca un panel de prueba sobre una **copia temporal** de la fábrica, con datos y HOME temporales, en un puerto libre
   (por ejemplo 8437), con algún vídeo de mentira (`fabrica.py nuevo …` en la copia; un mp4 de `ffmpeg -f lavfi -i
   testsrc2=…` si hace falta un máster).
2. Lanza el navegador sin ventana con `--headless=new --remote-debugging-port=<puerto> --user-data-dir=<carpeta temporal>`.
3. Desde Node (22 o más, que trae `WebSocket` y `fetch`), coge la página de `http://127.0.0.1:<puerto>/json` y háblale por
   su WebSocket: `Runtime.evaluate` para mirar y tocar el DOM, `Input.insertText` para escribir como una persona,
   `Page.captureScreenshot` para las fotos, `Emulation.setDeviceMetricsOverride` para el móvil (390x844).
4. Recoge `Runtime.exceptionThrown`, `Runtime.consoleAPICalled` (los `console.error`) y `Log.entryAdded` (las quejas de la
   política de seguridad y los 4xx/5xx): **una pantalla con un error en consola no está bien**, aunque se vea bien.
5. Crea la cuenta del panel con `POST /api/alta` (cabecera `X-Nocturno: 1`). La bienvenida, al cerrarse, lleva a `#/`:
   vuelve a la pantalla que pruebas después de cerrarla.
6. **Mira las fotos** (escritorio y móvil): que nada se salga de ancho (`scrollWidth > innerWidth`), que se lea, que el
   foco no se pierda al escribir.
7. Apaga el navegador y el panel que lanzaste (solo esos) y borra sus carpetas temporales.

## Antes de dar el cambio por bueno

- `python panel/pruebas/todas.py`: todas bien.
- Si tocaste pantallas: la prueba del navegador, sin errores en consola, y las fotos miradas.
- Si añadiste algo que se pueda romper sin que nadie lo vea, su prueba.
- Después, `dev-revision` (la revisión antes del commit).
