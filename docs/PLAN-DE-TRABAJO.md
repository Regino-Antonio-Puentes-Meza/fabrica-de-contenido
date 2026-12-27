# Plan de trabajo: voces y diálogo, expresiones, autoaprendizaje, motor pulido y estilo 3D

Estado: **aprobado** el 27-12-2026, con las decisiones del final como quedan en «Lo decidido».

| Fase | Estado |
|---|---|
| F0 | Hecha: imágenes de referencia, prueba de fotograma repetible, skill `dev-motor` |
| F1 | Hecha en código y pruebas; **falta el vídeo de prueba real** en cada modo (lo lanza el dueño) |
| F6 | Hecha: 2D o 3D en el Estudio y en el perfil, con lo que ha tardado de media cada uno cuando haya vídeos medidos |
| F2 | Hecha en código y pruebas: marcas en el guion, volumen y emoción a Cartesia (emoción solo en inglés, como dice su documentación), cara y efecto para el montador. **Falta la prueba de oído en español** (`voz.py emocion`, la lanza el dueño: la clave es del usuario `fabrica`) |
| F3 | Hecha en código y pruebas: medidas, lecciones con su ciclo (D3), biblioteca, analista con Sonnet 5.6 bajo al acabar cada vídeo, «Lo aprendido» en la carta, pantalla Aprendizaje. Las medidas por parte son en minutos; el coste es del vídeo entero (no hay coste por puerta). **Falta verlo con vídeos reales** |
| F4 | Hecha: acabado «pulido» por defecto (oclusión ambiental, penumbra, luz de borde, volumen en los personajes), +12 % por fotograma medido; el clásico, píxel a píxel con `acabado: 'clasico'` |
| F5 | Hecha: personajes 3D del motor (`motor/src/personaje3d.js`) con la cara, la ropa, las poses y los objetos del 2D; skill `estilo-3d`. Mismo coste por fotograma que el 2D. **Falta un vídeo entero en 3D** (lo lanza el dueño) |
| G | Hecha: estilo «3D detallado» (pedido el 27-12-2026): ocho personas, perro, gato y pájaro, movimiento de verdad, en el Estudio y en el perfil; skill `estilo-detallado`. **Falta un vídeo entero de verdad** (lo lanza el dueño) |

## Lo decidido (27-12-2026)

| | Decisión |
|---|---|
| D1 | Personajes 3D **hechos por el motor**: dibujos animados 3D con el estilo de la casa (no realismo, no modelos de fuera) |
| D2 | El analista escribe en la carpeta de aprendizaje, lanzado por la fábrica; el director sigue sin escribir fuera de su vídeo |
| D3 | Lecciones: **los 10 primeros vídeos, con aprobación del dueño**; después, se activan solas al confirmarse en 2 vídeos. El dueño puede retirar cualquiera |
| D4 | «Pulido» por defecto en los vídeos nuevos tras F4 **si el render no sube más de un 30 %** y las comparaciones convencen; si no, opción del perfil |
| D5 | Analista con **Sonnet 5.6, esfuerzo bajo** (se cambia a Opus 5.5 si sus lecciones salen flojas) |
| D6 | Orden F0 → F1 (+ el selector 2D/3D de F6, con 3D en «Pronto») → F2 → F3 → F4 → F5 → resto de F6 |

## Qué hay en esta carpeta

| Fichero | Qué es |
|---|---|
| `docs/PLAN-DE-TRABAJO.md` | Este plan: fases, orden, qué se toca, cómo se comprueba y las decisiones que hay que tomar |
| `.claude/skills/aprendizaje/SKILL.md` | **Ya en su sitio (F3)**: cómo un vídeo usa lo aprendido de los anteriores y qué deja para el siguiente |
| `.claude/skills/estilo-3d/SKILL.md` | **Ya en su sitio (F5)**: cómo se hace un vídeo en estilo 3D (lo que cambia respecto al 2D) |
| `.claude/skills/dev-motor/SKILL.md` | **Ya en su sitio (F0)**: la skill para quien cambia el motor (imágenes de referencia, fotograma repetible, coste de render) |
| `.claude/agents/analista.md` | **Ya en su sitio (F3)**: el analista, que saca lecciones de cada vídeo terminado |

Los borradores vivieron aquí hasta que cada fase los completó: ya están todos en `.claude/skills/` y `.claude/agents/`, que es
donde Claude Code los carga.

## El punto de partida (lo que hay hoy)

- **Voces.** El panel guarda las voces marcadas en el campo `voz` del encargo, juntas y en orden («hernan,catalina»). La skill
  le dice al director que con varias voces «un solo narrador usa la 1.ª» y que solo escriba personajes con voz propia si el
  encargo lo pide. Resultado: con dos voces marcadas se escribe un guion de narrador y la segunda no suena. `voz.py` ya sabe
  locutar un guion con `[PERSONAJE]` y dar a cada uno su voz (`--voces`, `voz/turnos.json`).
- **Expresiones.** El motor tiene 22 expresiones de cara (sorpresa, risa, miedo…) y efectos (exclamación, interrogación…),
  pero el guion no las marca: el montador las elige a ojo. La voz es Cartesia `sonic-3.6`, que acepta `[laughter]` y una guía
  de emoción (`generation_config.emotion` o `<emotion value="…"/>`), pero su documentación dice que **las etiquetas de
  emoción solo funcionan en inglés** y que la emoción es experimental.
- **Aprendizaje.** Cada vídeo deja un `INFORME.md` muy completo (lo gastado, el tiempo de cada puerta, lo que falló y cómo se
  resolvió), y el panel mide el coste de cada sesión (`sesiones.jsonl`). Pero **nadie lo lee después**: el vídeo siguiente
  empieza de cero y vuelve a tropezar con lo mismo.
- **Imagen.** El motor (three.js, `motor/src/`) pinta un mundo 3D de dibujos con sombreado en escalones, línea de tinta,
  desenfoque, resplandor y corrección de color. Los personajes son **tarjetas planas** dibujadas en Canvas 2D
  (`personaje.js`): por eso no se ponen de perfil ni de espaldas. Cada vídeo lleva **su propia copia del motor**
  (`escena/motor/`), así que mejorar el motor no cambia los vídeos ya hechos.

## Las fases

Cada fase se cierra con sus pruebas en verde (`python panel/pruebas/todas.py`), su commit y su push, y **un vídeo de prueba
real** que el dueño mira antes de pasar a la siguiente. Los vídeos de prueba gastan cupo de Claude, caracteres de Cartesia y
máquina de vast.ai. Tamaños: S (una sesión), M (dos o tres), L (una semana de sesiones), XL (varias semanas).

```
F0 base ─► F1 voces ─► F2 expresiones
       ├─► F3 autoaprendizaje
       └─► F4 motor pulido ─► F5 estilo 3D ─► F6 elegir 2D o 3D
```

F1, F3 y F4 no dependen entre sí; el orden propuesto es el de arriba porque F1 arregla algo roto y es lo más barato.

---

### F0 · La base (S)

- Imágenes de referencia del motor: unas 12 fotos fijas del banco de pruebas (platós del kit, personajes con varias
  expresiones, luz de día y de noche) guardadas como «así se ve hoy», para comparar después de F4 y F5.
- Una prueba que compruebe que el motor da **el mismo fotograma dos veces** (el render se reparte entre máquinas: si dos
  máquinas pintan distinto, se nota el corte).
- Anotar la línea base de coste y tiempo: mediana de los vídeos terminados por modelo (el panel ya la calcula).

**Hecho cuando**: las fotos de referencia están en el repositorio y la prueba de repetición pasa.

---

### F1 · Narrador, diálogo y diálogo con narrador (M)

**En el Estudio y en el perfil**, encima de las voces, un control de tres opciones:

```
VOCES   [ Narrador ]  [ Diálogo ]  [ Diálogo con narrador ]

Narrador               → 1 voz:                    Hernan
Diálogo                → 2 o más, con su papel:    Mateo = Hernan · Lucía = Catalina
Diálogo con narrador   → 1 narrador + 1 o más:     Narrador = Diego · Mateo = Hernan · Lucía = Catalina
```

- El nombre de cada personaje es opcional (si se deja vacío, lo pone el director). El botón dice el modo:
  «DIÁLOGO · 2 voces · Hernan, Catalina».
- **El encargo** gana un campo nuevo, sin tocar el de antes:
  ```json
  "voces": {"modo": "dialogo_narrador", "narrador": "diego",
            "reparto": [{"personaje": "Mateo", "voz": "hernan"}, {"personaje": "Lucía", "voz": "catalina"}]}
  ```
  Un encargo viejo (solo `voz`) sigue funcionando igual que hoy.
- **`fabrica.py`** le dice al director, sin ambigüedad: el modo, los personajes, la voz de cada uno y que **cada voz del
  reparto habla**. En «diálogo con narrador», el narrador cuenta (`[NARRADOR]`) y los personajes hablan entre sus frases.
- **La skill y el formato** (`short-animado`, `formato/CONTENIDOS.md` § Varios personajes): las reglas del guion por modo, y
  cuánto habla cada uno (ningún personaje del reparto con menos de 2 intervenciones; el narrador, no más del 60 % de las
  palabras en «diálogo con narrador»).
- **Una puerta nueva tras la voz**: `voz.py` comprueba en `turnos.json` que cada voz del reparto suena. Si una no suena, la
  puerta 3 no pasa y el vídeo **se para antes del render** (lo caro), diciendo qué voz faltó.
- El panel enseña el reparto en la ficha del vídeo (quién habla, con qué voz y cuántas palabras dice).

**Pruebas**: el formulario por modo (cuántas voces deja elegir), el encargo que se guarda, la compatibilidad con encargos
viejos, la orden al director, y la puerta que para un guion en el que no habla una voz.
**Hecho cuando**: un vídeo real en cada modo suena con todas las voces elegidas.

---

### F2 · Expresiones: sorpresa, risa, duda… en la voz y en la cara (M)

- **En el guion**, una marca opcional por intervención: `[LUCÍA · sorpresa] ¡¿En serio?!`, y `[risa]` donde se ríe.
  Emociones de la casa (las mismas palabras que las caras del motor): sorpresa, risa, miedo, enfado, triste, duda (pensativo),
  susurro, grito, contento.
- **En la voz** (`voz.py`): cada intervención ya se pide aparte a Cartesia, así que cada una puede llevar su emoción sin
  cambiar a mitad de frase, que es lo que Cartesia recomienda. `[risa]` → `[laughter]`.
  - **Primero, una prueba corta (unos céntimos de Cartesia)**: la misma frase en español con y sin emoción, para oír si
    `sonic-3.6` la respeta fuera del inglés. Su documentación dice que solo en inglés.
  - Si en español no funciona, la expresión se consigue **con el texto**: interjecciones y puntuación que la voz sí entiende
    («¡¿Qué?!», «Ay…», «Je, je») y pausas, con una lista de la casa en la biblia por idioma. Para inglés, la etiqueta.
- **En la cara**: `turnos.json` apunta la emoción de cada tramo y el montador pone sola la expresión del personaje que habla
  y su efecto (sorpresa → cara de sorpresa + `exclamacion`; duda → `pensativo` + `interrogacion`; risa → `risa`). Sin
  emoción marcada, como hoy.
- **Medida**: no más de una expresión fuerte cada 8-10 segundos (lo dice la biblia: si todo grita, nada sorprende).

**Hecho cuando**: en un diálogo de prueba, cada sorpresa o risa se oye y se ve en la cara a la vez.

---

### F3 · Autoaprendizaje: cada vídeo, más barato y más rápido que el anterior (L)

Aclaración honesta: no se reentrena ningún modelo. La fábrica aprende como un equipo: **apunta lo que pasó, saca lecciones,
reutiliza lo que salió bien y mide si de verdad ahorra**.

**1. Las medidas** (`<datos>/aprendizaje/metricas.jsonl`, una fila por vídeo terminado, la escribe la fábrica sola):
modelo, esfuerzo, estilo, modo de voces, minutos y dólares de Claude **por puerta**, máquina (vast.ai), caracteres de voz,
vueltas de crítica, puertas repetidas, errores de herramientas y nota del crítico. Sale de lo que ya se guarda
(`sesiones.jsonl`, `ESTADO.md`, `critica-*.json`, el libro de `manos.py`).

**2. Las lecciones** (`<datos>/aprendizaje/lecciones.json`): frases cortas y comprobables, cada una con cuándo vale (puerta,
estilo, nicho), su evidencia (qué vídeos), cuántas veces se ha confirmado y su estado (propuesta, activa, retirada). Ejemplo:
«Puerta 5, platós de interior: construye la sala con `sala()` y no pieza a pieza; en 3 vídeos ahorró unos 20 minutos».

**3. La biblioteca**: los platós, actos y repartos que **pasaron la crítica**, con su ficha y su foto. Es el ahorro más grande:
la puerta 5 (la escena) es la que más tiempo y cupo se lleva, y un plató de oficina o de banco sirve para muchos vídeos. El
director **copia** a su carpeta lo que le sirva (la regla «un vídeo vive en su carpeta» se mantiene) y lo adapta.

**4. El ciclo**
- Al **terminar** un vídeo, la fábrica lanza al **analista** (subagente nuevo, `docs/agentes/analista.md`) con un modelo
  barato (Sonnet 5.6, esfuerzo bajo): lee el `INFORME.md`, las medidas y las críticas, y propone lecciones y piezas para la
  biblioteca. Escribe en la carpeta de aprendizaje la fábrica, no el director (el director sigue sin escribir fuera de su
  vídeo).
- Una lección propuesta **se activa sola si se confirma en 2 vídeos**, o antes si el dueño la aprueba en el panel.
- Al **empezar** un vídeo, `fabrica.py` le pasa al director las lecciones activas que le tocan (como mucho 15, unas 1.500
  palabras: más contexto también cuesta) y lo que hay en la biblioteca para su nicho.
- Lo que los vídeos piden al motor y no sabe hacer se **cuenta**: el panel enseña «lo que más piden los vídeos al motor», que
  es la lista de mejoras para quien lo cambia.

**5. Que no se tuerza**
- Las lecciones **nunca mandan** sobre `CLAUDE.md`, la biblia ni la verdad de los hechos; si chocan, gana la regla y la
  lección se retira.
- Se mide si ahorra: mediana de coste y minutos de los 5 últimos vídeos frente a la línea base de F0, por modelo. Una lección
  activa cuyos vídeos salen peor en la crítica se retira sola.
- Las lecciones caducan si en 10 vídeos no se usan ni se confirman.

**6. En el panel**: una pantalla «Aprendizaje» con la tendencia de coste y minutos por vídeo (la gráfica, con la paleta de la
casa), las lecciones (aprobar, retirar) y la biblioteca (con sus fotos).

**Skill nueva**: `docs/skills/aprendizaje/` (cómo usa el director lo aprendido y qué deja para el siguiente).
**Hecho cuando**: tras 3 vídeos del mismo nicho, el tercero usa la biblioteca y lecciones, y cuesta menos que la línea base,
medido y enseñado en el panel.

---

### F4 · Motor pulido (opción A): más volumen y acabado, sin dejar de ser dibujos (L)

Todo detrás de un ajuste del corto, `acabado: 'pulido'` (y `'clasico'` el de hoy). Los vídeos de antes no cambian porque
llevan su copia del motor; los nuevos usan «pulido» por defecto si el dueño lo aprueba al ver las comparaciones.

| Mejora | Qué se ve | Dónde |
|---|---|---|
| Oclusión ambiental (sombras en rincones y contactos) | Los objetos «pesan» y se asientan en el suelo | `post.js`, un pase nuevo |
| Sombras suaves con penumbra | Menos recorte duro, más luz de verdad | `luces.js` |
| Luz de borde (contraluz) | Separa personajes y objetos del fondo | `materiales.js` |
| Volumen en los personajes: sombreado y brillo dentro del dibujo, según la luz del plató | Dejan de parecer pegatinas | `personaje.js`, `materiales.js` (tarjetas) |
| Bordes biselados y más detalle en las piezas del kit | Menos «cajas», más objetos | `motor/kit/` |
| Niebla por altura y rayos de luz (opcionales) | Profundidad y ambiente | `cielo.js`, `post.js` |
| Corrección de color por tipo de luz | Cada luz con su carácter | `post.js` |

- **Límite de coste**: el render no puede tardar más de un 30 % que el clásico (se mide en vast.ai con el mismo vídeo).
- **Repetible**: todo lo que use ruido lleva semilla fija (lo exige el render repartido).
- **Hecho cuando**: las 12 fotos de F0 antes y después, lado a lado, convencen al dueño; el crítico no empeora; el coste
  cabe en el límite.

**Skill nueva**: `docs/skills/dev-motor/` (cómo se cambia el motor sin romper nada).

---

### F5 · Estilo 3D (opción B): personajes 3D de verdad (XL, en cuatro partes)

Propuesta: **personajes 3D hechos por el propio motor**, construidos con los mismos datos del reparto que usa el 2D (cuerpo,
ancho, altura, ropa, sombrero, pelo, gafas, barba…). Así la API de las historias no cambia: un vídeo dice `estilo: '3d'` y
el mismo `reparto` sale en 3D. La **cara** se pinta con el dibujante de hoy (`personaje.js`) sobre la cabeza 3D: las 22
expresiones y el movimiento de la boca sirven tal cual.

| Parte | Qué | Hecho cuando |
|---|---|---|
| B1 · Cuerpo y cara | Cuerpo, ropa, pelo y sombreros 3D a partir del reparto; cara pintada sobre la cabeza; sombra propia | Los 8 personajes de prueba se reconocen igual que en 2D |
| B2 · Moverse | Esqueleto, las 20 poses, andar, correr, saltar, caer, girar **de perfil y de espaldas** | Las acciones de `motor/API.md` § 5 funcionan en 3D |
| B3 · Hablar y sentir | Boca al ritmo de la voz, expresiones, parpadeo, mirar a otro actor | Un diálogo de prueba se ve natural |
| B4 · En la fábrica | Cámaras que rodean al personaje, la skill `estilo-3d`, el constructor, el montador y el crítico sabiendo de 3D | Un vídeo entero en 3D pasa todas las puertas |

- **Por qué no modelos de fuera** (Mixamo, librerías de personajes): sus licencias no dejan subirlos a un repositorio
  público, cada personaje habría que buscarlo y no casan con el estilo de la casa. Si se prefieren, es la decisión D1.
- **Coste**: más geometría, más render. Objetivo: no más de 1,5 veces el clásico; se mide en B2.
- **Hecho cuando**: un vídeo 3D de prueba, con diálogo, pasa la crítica y su coste se conoce.

**Skill nueva**: `docs/skills/estilo-3d/`.

---

### F6 · Elegir 2D o 3D en el Estudio y en el perfil (S-M)

- Un control «Estilo: **2D** (dibujos, el de siempre) · **3D**» en el Estudio y en el perfil del canal, igual que el modelo:
  el perfil pone el de por defecto y el Estudio puede cambiarlo para un vídeo (sale en «lo cambiado para este vídeo»).
- El encargo guarda `estilo`; `fabrica.py` se lo dice al director y la skill le manda a `estilo-3d` si es 3D.
- Mientras F5 no esté terminada, 3D sale desactivado con «Pronto».
- El panel enseña, junto al estilo, lo que cuesta y tarda un vídeo de media con cada uno (de las medidas de F3).

---

## Lo que se toca en cada sitio

| Sitio | F1 | F2 | F3 | F4 | F5 | F6 |
|---|---|---|---|---|---|---|
| `panel/web/app.js`, `vistas/configuracion.mjs`, `app.css` | ✔ | | ✔ | | | ✔ |
| `panel/esquema.py`, `perfiles.py`, `trabajos.py`, `servidor.py` | ✔ | | ✔ | | | ✔ |
| `fabrica.py` (encargo y orden al director) | ✔ | ✔ | ✔ | | ✔ | ✔ |
| `herramientas/voz.py` | ✔ | ✔ | | | | |
| `.claude/skills/short-animado`, `formato/BIBLIA.md`, `CONTENIDOS.md` | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| `.claude/agents/` (montador, constructor, crítico; nuevo analista) | | ✔ | ✔ | | ✔ | |
| `motor/src/`, `motor/kit/`, `motor/API.md` | | ✔ | | ✔ | ✔ | |
| `panel/pruebas/` (pruebas nuevas en cada fase) | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| `CLAUDE.md`, README, `panel/ayuda/` | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |

`CLAUDE.md` cambia en dos reglas: la del analista (escribe en la carpeta de aprendizaje, fuera de los vídeos) y la de los
estilos (2D y 3D).

## Decisiones que necesito del dueño

| | Decisión | Lo que propongo |
|---|---|---|
| D1 | Personajes 3D: hechos por el motor o modelos de fuera | Hechos por el motor (licencias, estilo propio, misma API) |
| D2 | El analista escribe fuera de las carpetas de vídeo (en la de aprendizaje) | Sí, solo él y lanzado por la fábrica, nunca el director |
| D3 | Lecciones: se activan solas al confirmarse en 2 vídeos, o solo con tu aprobación | Solas al confirmarse en 2; tú puedes retirar cualquiera |
| D4 | «Pulido» por defecto en los vídeos nuevos tras F4 | Sí, si las comparaciones te convencen |
| D5 | Modelo del analista | Sonnet 5.6 con esfuerzo bajo (es leer y resumir; gasta la mitad que Opus) |
| D6 | Orden de las fases | F0 → F1 → F2 → F3 → F4 → F5 → F6, con un vídeo de prueba al final de cada una |

## Riesgos

- **Emoción en español**: puede que Cartesia no la respete; el respaldo (interjecciones y puntuación) funciona, pero es menos
  expresivo. Se sabe en la prueba corta de F2, antes de construir nada encima.
- **Coste del 3D**: si el render sale muy caro, el 3D puede quedar para vídeos concretos y no por defecto.
- **Lecciones que empeoran**: por eso se miden y se retiran solas; y nunca pasan por encima de las reglas.
- **Trabajo largo**: F5 es la parte grande. Las demás fases son útiles por sí solas aunque F5 tarde.
