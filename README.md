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

En el Estudio, **Más opciones → Voz** enseña las voces del catálogo de Cartesia para el acento elegido, de cualquier género
(F, M o N), con las de la casa delante. Sin elegir ninguna, se usa la de la casa. Si el acento casi no tiene voces propias
(la República Dominicana, por ejemplo), salen las del español en general: una voz de Cartesia habla cualquier acento de su
idioma.

- **Una voz**: un solo narrador.
- **Varias** (marcándolas una tras otra): un diálogo. El número de cada voz es el orden de los personajes, por orden de
  aparición en el guion.
- Si no ves voces, debajo del selector aparece el motivo (casi siempre, la clave de Cartesia: ponla en Ajustes). Se reintenta
  a los 20 segundos; con catálogo, la lista se guarda una semana.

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
la que cambie). Se escribe `voz/turnos.json` con el `habla` de cada personaje, listo para el `actores` de los planos.
Detalle: `formato/CONTENIDOS.md` § Varios personajes.

Lo que conviene saber:

- Elegir varias voces solo tiene efecto si el guion lleva etiquetas. El agente solo lo escribe como diálogo si la idea pide que
  los personajes hablen.
- Las voces de la casa por defecto son todas masculinas: para una pareja con contraste, elige una femenina.
- Cartesia no tiene un modo de diálogo en una sola petición; por eso es una llamada por intervención.

### Modelo y esfuerzo

En Más opciones se elige el **modelo** y el **esfuerzo del director** para ese vídeo, y en Configuración, el de cada perfil.

| Modelo | Cupo que gasta |
|---|---|
| Opus 5.5 (por defecto) | el semanal general |
| Opus 5.6 | el semanal general (el mismo que el 5.5) |
| Fable 5.2 | el suyo, aparte; solo en planes Max |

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
