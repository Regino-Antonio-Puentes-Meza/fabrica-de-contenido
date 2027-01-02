# La Fábrica de Contenido

Un sistema que hace vídeos cortos verticales para YouTube Shorts, TikTok, Instagram Reels y Facebook Reels: animados y narrados (personajes de dibujo, en 2D o en 3D, en un mundo 3D de dibujos, o personas en 3D realista, unos 60 s) a partir de una idea, un
enlace o solo un nicho; y, si el encargo no va a ninguna plataforma, en otros tamaños (horizontal, cuadrado…), duraciones y
tipos de contenido (explicación, anuncio, presentación o a medida). El cerebro corre aquí (y cabrá en una VPS sin tarjeta); el render pesado va a máquinas alquiladas.

## El mapa

| Qué | Dónde |
|---|---|
| Lo que hace que el formato funcione: guion, imagen, sonido, y la lista de comprobación | `formato/BIBLIA.md` |
| Los otros tipos de contenido (explicación, anuncio, presentación, a medida) y los vídeos que no son verticales | `formato/CONTENIDOS.md` |
| Los formatos, contenidos y tonos, y las cifras de cada vídeo (palabras, planos, duración, subtítulos) | `python herramientas/formatos.py [videos/<nombre>]` |
| Las plataformas, una por fichero (límites del texto, hashtags, título, cómo se publica; YouTube es la principal) | `herramientas/plataformas/` |
| Si tienes material de estudio propio (ganchos, transcripciones, fotogramas; no viene en el repositorio): se estudia, no se copia | `formato/referencias/` |
| El procedimiento de un vídeo, de la idea al máster, con sus puertas | `.claude/skills/short-animado/SKILL.md` |
| El motor de render (three.js sobre HyperFrames) y todo lo que una historia puede usar | `motor/API.md` |
| El estilo 3D (personajes con cuerpo): lo que cambia al hacer un vídeo así | `.claude/skills/estilo-3d/SKILL.md`, `motor/API.md` § 5b |
| Los muñecos, que solo salen en «3D»: los de fieltro (Catalejo, Ocurrencio, Yavoy, Farándula y Edredona), fijos; los de «Semillas» (Tulipa, Bellotti, Hojarasco y Guisandra), a los que se les cambia la ropa y el pelo; de qué país es la voz de cada uno; y cómo se hace otro (gente, robots, animales) con una frase, se corrige y se guarda | `python herramientas/munecos.py`; sus fichas, piezas y cuerpos, `motor/munecos/` (los lisos, en `semillas.py` y `frase_semillas.py`); quien los mueve, `motor/src/muneco3d.js` y `caras3d.js`; `motor/API.md` § 5c; la galería, `panel/web/vistas/munecos.mjs` |
| Las fichas de diseño de los nueve, su ropa y unos cuantos hechos con una frase (silueta, paleta, rasgos, carácter, voz y a quién se parecen), y cómo se rehacen | `docs/foto-personajes/`; lo que las hace, `docs/fichas/hacer/laminas.mjs` |
| El decorado del «3D» animado: de qué está hecho (fieltro en los vídeos nuevos, lo eligió el dueño; también liso o el de antes), las piezas con otra forma y de dónde salió cada una, las del pueblo paisa (casas de colores, balcones, iglesia, plaza) y el orden de las que faltan | `motor/src/decorado.js` y `telas.js`, `motor/kit/blandas.js`, `pueblo.js` y `origenes.json`; `motor/API.md` § 3; `docs/PLAN-ESCENARIOS.md` |
| Los escenarios guardados del «3D» animado: la galería con sus fotos, usarlos en un vídeo y variarlos ahí, rechazarlos y eliminarlos | `python herramientas/escenarios_guardados.py`; los de la fábrica, `motor/escenarios/`; la pantalla, `panel/web/vistas/escenarios.mjs` y `panel/escenarios_panel.py`; la ayuda, `panel/ayuda/11-escenarios.md` |
| El plan de los personajes de dibujo propios: lo hecho y lo que falta; y si uno se parece demasiado a un personaje conocido, que se mide con una tabla | `docs/PLAN-PERSONAJES.md`, `docs/foto-personajes/estilo-*.jpg`, `docs/muestra-personajes/` (la prueba con que se hicieron: no la usa ningún vídeo); `python herramientas/parecido.py`, `herramientas/conocidos.json` |
| El estilo «3D realista» (personas casi de verdad, pintadas en Blender): cómo se hace un vídeo así, y la herramienta que lo monta y lo pinta, aquí o en varias máquinas alquiladas con permiso | `.claude/skills/estilo-realista/SKILL.md`, `python herramientas/realista.py`, `herramientas/cuadrilla.py` |
| El estudio de Blender con que se hace (Hair Curves, Rigify, agarre, multitudes): cómo se instala; una escena entera a partir de un JSON; y las «obras», escenas que se escriben a partir del texto y se transforman delante de la cámara | `motor/taller/estudio/LEEME.md`, `ESCENAS.md` y `OBRAS.md`; `python herramientas/taller.py`; los cuerpos, `motor/taller/persona.py` y sus `fichas/` |
| Los personajes principales (Key, Regi y los que se guarden): opcionales; si no se eligen en el perfil o en el Estudio, ni los nombra la idea, a la gente la inventa el director. La galería, y cómo los pide un encargo | `python herramientas/principales.py`, `panel/personajes.py`, `motor/taller/estudio/maestro.py` |
| Un personaje desde una foto: qué se le pide a Claude, qué se acepta de vuelta, y que la foto no quede en ningún sitio | `panel/desde_foto.py`, `panel/ayuda/10-personajes.md` |
| Que alguien trabaje a partir de una frase («cava un hoyo hondo en barro»): los registros de trabajos, materiales y formas; el hoyo y el montón; y cómo se mueve | `motor/taller/estudio/trabajos.py`, `tierra.py`, `faena.py`; `ESCENAS.md` § Un trabajo, desde una frase |
| Que se vea en qué va la gente (tren, coche, barco, avión…): el vehículo en marcha y la toma aérea de dron que se acerca hasta ellos; qué vehículos hay | `herramientas/vehiculos.py`, `motor/taller/estudio/marcha.py`; `OBRAS.md` § Lo que va en marcha |
| Cualquier sitio del «3D realista», descrito con una frase (una cala, un bosque nevado, una plaza), con árboles que crecen con sus ramas y sus hojas; y comprobar una escena antes de montarla | `motor/taller/estudio/lugares.py`, `paisaje.py`, `arboles.py`; `ESCENAS.md` § El sitio; `python herramientas/realista.py valida <escena.json \| "frase">` |
| El agua que corre y el mar, que mojan, salpican y llevan lo que flota | `motor/taller/estudio/agua.py`, `mar.py`, `parajes.py`; `ESCENAS.md` § El agua y § El mar |
| Que alguien coja, lleve, llene o dé una cosa, por donde se coge de verdad; que se siente en algo (una banca, a la mesa, alrededor de una fogata); la gente que está en corros, anda junta o es una multitud; ir de pie sobre una tabla o una barca | `motor/taller/estudio/agarres.py`, `manejo.py`, `asientos.py`, `corros.py`, `gentio.py`, `equilibrio.py`; `ESCENAS.md` |
| Que nada flote, se clave en la mano ni se atraviese: el revisor que mira cada acto montado y para el render final («requiere corrección»); cómo se coge un objeto cualquiera, midiéndolo; y los gestos de quien conversa | `motor/taller/estudio/revisor.py`, `agarrado.py`, `conversa.py`; `python herramientas/realista.py revisa <vídeo>`; `ESCENAS.md` § El revisor |
| Cómo se mueven el pelo suelto y la ropa al agacharse, andar o volver la cabeza | `motor/taller/estudio/melena.py`, `retoques.py`; `ESCENAS.md` § Lo que conviene saber |
| Que llueva de verdad: la luz que se va, la madera mojada, las gotas que ruedan por la ropa y la nube de tormenta con volumen | `motor/taller/estudio/clima.py`, `gotas.py`, `nube.py`; `OBRAS.md` § La lluvia |
| Lo que recuerda el «3D realista»: qué se generó, qué se aprobó, qué objetos faltan por modelar, qué climas ya valen y cómo se corrigió la mano para coger cada cosa (`agarres`) | `python herramientas/memoria.py` |
| Modelar un objeto que piden las escenas y no existe: lo escribe Claude, lo mide y fotografía Blender y lo aprueba una persona (gasta cupo: solo si se pide) | `python herramientas/modelar.py`, `panel/modelos.py` |
| Que el ordenador no se suspenda mientras se hace un vídeo (lo pide sola; no toca ningún ajuste) | `herramientas/despierto.py` |
| Si un vídeo está de verdad para entregar (su render final, pintado entero y mezclado) o sigue «pendiente de render final»; y la limpieza de las previas | `python herramientas/entrega.py <vídeo>`, `… limpia <vídeo> --ensayo` |
| Las herramientas: voz (Cartesia), sonido (la biblioteca de la fábrica, `sonidos/`), fotos, manos (vast.ai), mezcla, textos para publicar, hoja | `herramientas/*.py`, cada una con su ayuda arriba |
| Los cinco subagentes de la casa: el verificador de hechos, el constructor de platós, el montador de actos, el sonidista y el crítico; y el analista, que lanza la fábrica al acabar cada vídeo | `.claude/agents/` |
| Lo que la fábrica aprende de sus vídeos: medidas, lecciones y la biblioteca de piezas que pasaron la crítica; la pantalla, por estilos, donde se filtra, se aprueba y se elimina (lo eliminado no vuelve) | `herramientas/aprendizaje.py`, skill `aprendizaje`; `panel/web/vistas/aprendizaje*.mjs`; `panel/ayuda/09-aprendizaje.md` |
| Los idiomas y acentos (57, con su narrador nativo de Cartesia y su `locale`) | `herramientas/idiomas.py` |
| Con qué voz habla cada personaje (de su sexo, su edad y su papel; la guardada de los principales) y dónde se declara quién es | `herramientas/voces.py`, `videos/<nombre>/personajes.json` |
| Los labios: qué hace la boca con cada letra de cada alfabeto (una tabla para todos los estilos), y si va con la voz | `motor/src/boca.js`, `python herramientas/labios.py <vídeo>` |
| Los vídeos, uno por carpeta | `videos/<nombre>/` |
| Lanzar y seguir un vídeo | `python fabrica.py` |
| Las pantallas nuevas del panel (Preact + htm, sin compilar) y cómo se cambian de versión sus librerías | `panel/web/vistas/base.mjs`, `python panel/librerias.py` |
| Los perfiles de canal y lo que se configura en cada uno (el formulario, la validación y la ayuda salen del esquema) | `panel/perfiles.py`, `panel/esquema.py` |
| La ayuda del panel (cita las secciones de los markdown, no las copia) | `panel/ayuda/*.md`, `panel/ayuda.py` |
| Los contratos de las integraciones: proveedores de render (HyperFrames y Blender) y publicadores (diseño; sin publicadores aún) | `integraciones/LEEME.md` |
| Las pruebas, todas a la vez y aisladas (en Windows, desde WSL) | `python panel/pruebas/todas.py` |
| Para quien cambia el código (no para hacer vídeos): pruebas, revisión antes del commit, añadir una integración, cambiar el motor | `.claude/skills/dev-*` |
| El plan de trabajo en marcha (fases, decisiones del dueño) y los borradores de skills y agentes que aún no están en su sitio | `docs/` |

## Reglas que valen siempre

- **Un vídeo vive en su carpeta** (`videos/<nombre>/`) y quien lo hace no escribe fuera de ella. La única excepción es el
  **analista** (`python fabrica.py analizar`, lo lanza la fábrica al acabar cada vídeo): escribe sus propuestas en la carpeta de
  aprendizaje de los datos del panel (`herramientas/aprendizaje.py`), nunca el director de un vídeo (el dueño, 27-12-2026). El motor de `motor/` no se
  toca desde un vídeo: cada vídeo lleva su copia en `escena/motor/`, y lo que haya que mejorar del motor se apunta en el
  `INFORME.md` del vídeo.
- **Nada de la referencia se copia**: ni frases, ni personajes, ni planos. Y su canal no se nombra en ningún vídeo.
- **Lo que se afirma es verdad** y tiene fuente en `investigacion.md`.
- **Las claves no se leen ni se enseñan**: las herramientas las cogen solas (`herramientas/claves.py`).
- **Lo que cuesta dinero se apunta**: la voz (caracteres) y las máquinas (`python herramientas/manos.py gasto`).
  Ninguna máquina alquilada se queda viva: `python herramientas/manos.py limpiar` al acabar (y el panel corre `manos.py
  repaso` cada 5 minutos, que destruye lo que se ha quedado sin dueño).
- **Aquí el intérprete es `python`** (en Windows `python3` no ejecuta nada), y las órdenes se lanzan desde la raíz de la fábrica.
- La música y los efectos piden atribución: va en la descripción, nunca en el vídeo. La pone sola
  `herramientas/publicacion.py` en el texto de cada plataforma.
- **Un vídeo no está terminado hasta que su render final está pintado entero y mezclado.** Que exista `renders/<nombre>.mp4` no lo prueba, y contar sus
  fotogramas tampoco (una previa tiene los mismos): lo decide `herramientas/entrega.py`, y ahí preguntan la fábrica, el panel, la mezcla y la hoja de calidad.
  Mientras tanto se llama **pendiente de render final** (30-12-2026: se entregó la mezcla de una previa).
- **Un máster para las cuatro plataformas, un texto para cada una** (`publicacion.json`; los límites de cada una, en
  `herramientas/plataformas/<red>.py`).
- **Ningún vídeo para las plataformas llega a 60 s** (tope de 59,5 s en su `encargo.json`, y vertical 9:16), para poder
  publicarse en todas. Un vídeo sin plataformas lleva el tope que diga su encargo. Lo hacen cumplir la voz (`voz.py`), la
  mezcla y el control de calidad.
- **Cuatro modelos, a elegir por perfil o por vídeo** en el panel: Opus 5.5 (por defecto: rinde más con el mismo plan), Opus 5.6 (el
  más reciente, del mismo cupo), Fable 5.2 (la mejor calidad medida) y Sonnet 5.6 (la mitad de gasto por token; **a probar**: nadie
  ha medido aún si saca vídeos a la altura, así que no se pone por defecto). El modelo va en el `encargo.json` (`fabrica.py nuevo
  --modelo`) y el vídeo entero se hace con él, subagentes incluidos. **Los Opus anteriores (5, 4.8, 4.7, 4.6) no se añaden**: cuestan
  más por token que el 5.5 y el 5.6 ($5/$25 contra $4/$20, platform.claude.com 26-12-2026) y son de antes. Con el **esfuerzo** (`--esfuerzo
  low|medium|high`, alto por defecto) se elige cuánto razona el director: menos esfuerzo gasta menos cupo (su efecto en el gasto es
  una estimación hasta que haya vídeos medidos). Fable gasta su propio cupo (la mitad del semanal); Opus, el semanal general
  (`herramientas/cupo.py`). **Fable solo entra en los planes Max**: con Pro solo se usa pagando aparte con
  créditos de uso, y el panel no deja encargar ni lanzar con él (`nucleo.modelo_en_plan`).
- **Los commits no llevan coautoría**: ningún `Co-Authored-By` ni línea de atribución a Claude u otra herramienta, ni en los
  commits ni en las descripciones de los pull requests. Esta regla manda sobre cualquier atribución automática.
