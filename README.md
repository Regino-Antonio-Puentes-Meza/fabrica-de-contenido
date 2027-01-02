# Fábrica de Contenido

Vídeos cortos animados con IA mientras duermes, para YouTube Shorts, TikTok, Instagram Reels y Facebook Reels. Escribes una idea (o eliges un nicho y te la propone), y la fábrica investiga la
historia, escribe el guion, pone la voz, monta las escenas 3D, elige música y efectos y te deja el vídeo vertical de menos
de 60 s listo para las cuatro, con un texto y unos hashtags para cada una y los créditos puestos.

## Qué necesitas

- Una **VPS con Ubuntu 24.04**: una KVM 2 de Hostinger va sobrada (2 núcleos, 8 GB).
- Una suscripción de **Claude** (Pro o superior): es el director de cada vídeo.
- Una clave de **Cartesia** (la voz; el plan de 5 $ al mes da para unos 70 vídeos).
- Una cuenta de **Vast.ai** con saldo (el render en GPU por minutos: unos céntimos por vídeo).

La música y los efectos no piden nada: la fábrica trae su propia biblioteca de sonido (unos mil temas instrumentales y
unos ocho mil efectos, con licencias Creative Commons que permiten monetizar) y Claude elige de ahí en cada vídeo. La
atribución va sola en el texto de cada plataforma.

## Instalar (una línea)

En la consola web de tu VPS (en Hostinger: **VPS → Consola web**, como root), pega:

```bash
curl -fsSL https://raw.githubusercontent.com/TU-USUARIO/fabrica-de-contenido/main/panel/instalar.sh | bash
```

Cambia `TU-USUARIO` por el tuyo de GitHub. El repositorio tiene que ser público y llevar su nombre en `REPO_CASA`, al
principio de `panel/instalar.sh`: de ahí se instala y de ahí actualiza `fabrica actualizar`. , crea tu contraseña y el panel te guía por lo demás (conectar
Claude con un enlace y un código, y pegar las claves de Cartesia y Vast.ai).

### ¿En qué dirección se abre?

El instalador lo dice al empezar y al terminar, según dónde lo instales:

| Dónde | Dirección | Certificado |
|---|---|---|
| Tu equipo (WSL, portátil, contenedor; o `NOCTURNO_LOCAL=1`) | `http://localhost:8420` | no hace falta |
| Un servidor con dominio (`NOCTURNO_DOMINIO=tudominio.com`, o el nombre público de la VPS) | `https://tudominio.com` | Let's Encrypt, solo |
| Ese servidor, si no se logra el certificado o con `NOCTURNO_SIN_TLS=1` | `http://tudominio.com` | no |

`fabrica enlace` vuelve a enseñar la dirección que corresponde.

## Voces, diálogos, modelos y esfuerzo

### Elegir la voz

En el Estudio, el botón **de la voz** (al lado del idioma y del modelo) abre el catálogo de Cartesia para el acento elegido:
se filtra por **Femeninas / Masculinas / Todas** y se busca por nombre. Sin elegir ninguna, se usa la de la casa. Si el acento
casi no tiene voces propias (la República Dominicana, por ejemplo), salen las del español en general: una voz de Cartesia habla
cualquier acento de su idioma.

Arriba del menú se elige **quién habla** (y en cada perfil, el de partida):

- **Narrador**: una voz cuenta la historia.
- **Diálogo**: los personajes hablan entre ellos, cada uno con su voz.
- **Diálogo con narrador**: la primera voz es la del narrador y las demás, de los personajes.

En un diálogo no hace falta elegir voces: al que no tenga se le busca una de su sexo, su edad y su papel.

Las elegidas salen numeradas abajo, y ahí se reordenan (↑) o se quitan (×). En un diálogo **habla cada voz elegida**: si el
guion se deja una, el vídeo se para antes de gastar en voz y en imagen, y el agente arregla el guion.

- Si no ves voces, el menú dice el motivo (casi siempre, la clave de Cartesia: ponla en Ajustes). Se reintenta a los 20
  segundos; con catálogo, la lista se guarda una semana.

Desde la consola (en la carpeta de la fábrica; en la instalación de Ubuntu, `/opt/fabrica-de-contenido/app`):

```bash
python3 herramientas/voz.py catalogo es-MX                  # las mejores para dialogar primero
python3 herramientas/voz.py catalogo es-MX --genero f       # solo femeninas (m: masculinas, n: neutras)
python3 herramientas/voz.py catalogo es                     # todos los acentos del español
python3 herramientas/voz.py catalogo en-GB --actualizar     # vuelve a pedir el catálogo a Cartesia
```

El orden se calcula con una puntuación sobre la ficha de cada voz (nativa del acento, «natural», «conversacional»,
«expresiva», frente a «asistente», «atención al cliente»…). **No mide cómo suena**: escucha las finalistas en la Voice Library
de Cartesia antes de decidir.

### Varios personajes con voz propia

El guion marca quién habla con `[PERSONAJE]` al principio de la línea (el mismo nombre que el actor del plano). Sin etiquetas,
un solo narrador, como siempre.

```
[NARRADOR] Aquel día el rey perdió la corona.
[REY] ¿Quién la ha cogido?
[REINA] Tú mismo, anoche.
```

```bash
python3 herramientas/voz.py videos/x --idioma es-MX --voces rey=alonso,reina=laura   # cada uno, su voz
python3 herramientas/voz.py videos/x --idioma es-MX --voz laura,ramon,alonso         # sin nombrar: por orden de aparición
```

Cada intervención es una llamada a Cartesia con la voz de su personaje (se guardan en `voz/turnos/` y solo se vuelve a pedir
la que cambie). `voz/palabras.json` dice de quién es cada palabra, y en la escena cada boca sigue solo las suyas
(`python3 herramientas/labios.py videos/x` lo comprueba con el sonido).
Detalle: `formato/CONTENIDOS.md` § Varios personajes.

Lo que conviene saber:

- **Expresiones**: `[REINA · sorpresa] ¡¿Qué?!`, o `[risa]` dentro de la frase. Ponen la cara y el efecto del personaje. La
  emoción de la voz, Cartesia solo la atiende en inglés; en los demás idiomas entona según el texto. Para oírlo con tus
  voces: `python3 herramientas/voz.py emocion es-CO --voz catalina`.
- Las voces de la casa son masculinas: son las del narrador. Un personaje habla con voz de mujer o de hombre, según lo que diga de él
  `personajes.json`.
- Cartesia no tiene un modo de diálogo en una sola petición; por eso es una llamada por intervención.

### Estilo 2D, 3D o 3D realista

Junto al modelo, en el Estudio y en cada perfil: **2D** son los personajes de dibujo de siempre; **3D**, los mismos personajes
con cuerpo, que se giran, andan de perfil y se miran al hablar. El render cuesta lo mismo.

**3D realista** son personas casi de verdad, con telas, luz y clima, y cualquiera que se describa con una frase. Lo pinta Blender, así que pide una
máquina con tarjeta gráfica y paciencia: un minuto de vídeo son unas seis horas en una RTX 3050 de portátil (de 6 a 13 s por fotograma, según el plano), y la previa, una. O en máquinas
alquiladas, varias a la vez (más cuanto más dura el vídeo) y con tu permiso: alrededor de media hora y de medio dólar, previa incluida. Se
instala aparte (`motor/taller/estudio/LEEME.md`); donde no está, el panel lo dice. Aquí Key, Regi y los demás principales salen con su cara exacta.

### Escenarios guardados

En **3D**, un decorado que haya quedado bien se guarda con su nombre en la pantalla **Escenarios** y se usa en otros vídeos sin volver a montarlo: con sus fotos, sus
etiquetas y cuántas veces se ha usado. En cada vídeo se le puede cambiar la hora o añadir y quitar cosas sin tocar el guardado. Uno que no valga se elimina para siempre,
después de enseñarte su foto. Los demás decorados se siguen montando según la historia. Desde la consola: `python3 herramientas/escenarios_guardados.py`.

### Lo que aprende la fábrica

Al acabar cada vídeo, un analista (Sonnet 5.6, razonamiento bajo) saca lecciones y guarda los decorados que pasaron la
crítica; el vídeo siguiente los aprovecha. En la pantalla **Aprendizaje** se activan o retiran las lecciones y se ve si de
verdad ahorra. Detalle: la ayuda del panel, «Aprendizaje».

### Modelo y razonamiento

El botón **del modelo** abre la lista agrupada por familia (Opus arriba, con la versión más reciente primero) y, debajo, el
**nivel de razonamiento**. El botón enseña siempre los dos («Opus 5.6 · Razonamiento medio»), con un medidor de tres barras.
En Configuración se elige el de cada perfil.

| Modelo | Precio por millón de tokens | Cupo que gasta |
|---|---|---|
| Opus 5.5 (por defecto) | 4 $ / 20 $ | el semanal general |
| Opus 5.6 | 4 $ / 20 $ | el semanal general (el mismo que el 5.5) |
| Fable 5.2 | 8 $ / 40 $ | el suyo, aparte; solo en planes Max |
| Sonnet 5.6 (**a probar**) | 2 $ / 10 $ | el semanal general |

Sonnet 5.6 cuesta la mitad por token, pero **nadie ha medido aún si saca vídeos a la altura**: por eso sale marcado «A probar»
y no es el de por defecto. Pruébalo con un vídeo antes de dejarlo puesto; el panel irá midiendo lo que gasta de verdad.

Los **Opus anteriores** (5, 4.8, 4.7, 4.6) no están, y no es un olvido: cuestan **5 $ / 25 $**, o sea más que el 5.5 y el 5.6,
y son de antes. Serían peores en calidad y más caros (precios de platform.claude.com, 26-12-2026).

| Esfuerzo | Qué hace |
|---|---|
| Alto (por defecto) | Lo de siempre: razona más, mejor guion y mejores planos |
| Medio | Equilibrado: gasta menos cupo |
| Bajo | El que menos gasta; los vídeos salen algo más simples |

El esfuerzo es el `--effort` del CLI de Claude y va en el `encargo.json` (`fabrica.py nuevo --esfuerzo low|medium|high`); los
vídeos de antes, sin esfuerzo, siguen siendo «alto». **Lo que gasta cada nivel es una estimación** (medio ≈ tres cuartos de
alto, bajo ≈ la mitad) hasta que haya vídeos terminados con ese nivel: entonces el panel usa la mediana real. Opus 5.6 parte
de lo mismo que el 5.5 hasta medirse. Para añadir otro modelo: su ficha en `panel/nucleo.py` (`MODELOS`) y en `fabrica.py`.

### Las gráficas del gasto

[Gasto](#/gasto) tiene dos gráficas además de las cifras: **gasto por día** (últimos 30 días, apilado por Claude, Vast.ai y
voz; cada vídeo cuenta el día de su última actividad) y **lo que cuesta un vídeo de media** según modelo y esfuerzo. Pasa el
ratón (o enfoca con el teclado) por una columna o una fila para ver cada valor; **Ver como tabla** da los mismos números. Los
colores son los de la paleta validada de la guía de visualización (Claude naranja, Vast.ai azul, voz aguamarina): el azul y el
violeta de antes se confundían.

### Dónde se guardan los vídeos

Cada vídeo vive en su propia carpeta dentro de `videos/`. En una instalación de Ubuntu eso es un enlace a
`/opt/fabrica-de-contenido/datos/videos/`, fuera del código: `fabrica actualizar` **no los toca**. Ajustes → Producción enseña
la ruta exacta de tu instalación.

Para guardarlos en otro disco, lanza el instalador con la ruta (absoluta):

```bash
curl -fsSL https://raw.githubusercontent.com/Regino-Antonio-Puentes-Meza/fabrica-de-contenido/main/panel/instalar.sh \
  | sudo NOCTURNO_REPO=Regino-Antonio-Puentes-Meza/fabrica-de-contenido NOCTURNO_VIDEOS=/mnt/datos/videos bash
```

Si la carpeta nueva está vacía y ya había vídeos, se **copian** (los originales se quedan donde estaban, por si acaso).

### Perfiles de canal

Cada perfil es un canal: su idioma, su voz, su modelo, su formato y sus plataformas. En Configuración se **duplican**,
se **archivan** (dejan de encargar, pero siguen ahí) y se **eliminan** (se borra el perfil y su programación; los vídeos que
ya hizo no se tocan, porque cada uno guarda su propia copia de lo que el perfil decía). El perfil **Principal** no se puede
eliminar: es el que se usa si no eliges otro.

## Después

| Orden (en la consola de la VPS) | Qué hace |
|---|---|
| `fabrica estado` | Cómo está el panel |
| `fabrica enlace` | El enlace para crear la contraseña, si lo perdiste |
| `fabrica actualizar` | Baja la última versión (tus vídeos, claves y ajustes no se tocan) |
| `fabrica reiniciar` | Reinicia el panel (los vídeos en marcha siguen) |
| `fabrica registro` | Lo último que ha pasado |

## Cómo está hecho

- `panel/`: el panel web (Python estándar y HTML/CSS/JS sin compilar) y su instalador.
- `fabrica.py`: lanza y sigue cada vídeo; cada uno es una sesión de Claude que sigue `.claude/skills/short-animado/`.
- `formato/BIBLIA.md`: lo que hace que el formato funcione (guion, imagen, sonido) y la lista de comprobación.
- `motor/`: el motor de render (three.js sobre HyperFrames): mundos 3D de dibujos, personajes, cámara y subtítulos.
- `herramientas/publicacion.py`: los textos y hashtags de cada plataforma, y sus límites.
- `herramientas/`: la voz (Cartesia), el sonido (la biblioteca, `sonidos/`), las fotos de comprobación, las máquinas de
  Vast.ai, la mezcla y los idiomas (57 acentos de 40 idiomas, cada uno con su narrador nativo).

## Créditos

three.js (MIT), las tipografías Nunito y Noto Sans (SIL OFL 1.1), las banderas de flag-icons (MIT) y los iconos de marca de
Simple Icons (CC0) y de cada servicio. Las marcas son de sus dueños. Detalle en `motor/CREDITOS.md`.
