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
