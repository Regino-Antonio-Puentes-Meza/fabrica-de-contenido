# Versiones

| Qué | Versión | De dónde | Dónde está |
|---|---|---|---|
| three.js | **0.181.2** (r181) | paquete `three` de npm (`build/three.module.min.js` + `build/three.core.min.js`) | `vendor/` |
| HyperFrames | **0.8.61** (fijada) | `npx hyperframes@0.8.61` | `plantilla/version-hyperframes.txt`, `herramientas/corto.mjs` |
| Tipografía | **Nunito Black (900)**, subconjuntos latin y latin-ext (y, desde el 20-11-2026, cirílico y vietnamita); **Noto Sans Black** para griego, árabe, hebreo, las escrituras de la India y georgiano, todo como familia `Nunito` | `@fontsource/nunito` 5.3.0 y `@fontsource/noto-sans*` de npm (SIL OFL 1.1; versiones en `fuentes/fuentes.css`) | `fuentes/` + `fuentes/fuentes.css` |

- **HyperFrames**: `npx hyperframes` sin versión resuelve aquí la **0.9.70** (19-11-2026). Se fija la **0.8.61**, la misma
  que usa la fábrica de Reels para renderizar en Linux. La demo pasa `check` con las dos (0.8.61 y 0.9.70); el render y las
  fotos están probados con la 0.8.61. Requisitos de la 0.8.61 que el motor cumple: `data-no-timeline` en la raíz (no hay
  línea de tiempo de GSAP), `data-duration` en la raíz (el adaptador de three no infiere la duración), promesa de montaje
  en `window.__hf.buildReady.corto`, pintado en `hf-seek`.
- **three**: los tres ficheros de `vendor/` no se tocan. `src/tres.js` es el único sitio que los importa. `materiales.js`
  sustituye trozos de los shaders de three por nombre (`lights_lambert_pars_fragment`, `shadowmap_vertex`...) y lanza un
  error claro si una versión nueva los cambia: al subir de versión, mirar ahí.
- **Tipografía**: cubre tildes, eñes, ü y los signos de apertura (¿ ¡). Se usa en subtítulos, carteles, pantallas y letras
  de la ropa. Si no carga, el motor avisa por consola y cae a la sans del sistema.
- Probado en: Windows 11, Node 24.18.1, ffmpeg 8.1.2, Chrome de HyperFrames con RTX 3060 Ti (ANGLE/D3D11) y con
  SwiftShader (`--no-browser-gpu`). Nada del motor depende de Windows ni de rutas absolutas.
- **27-12-2026, acabado «pulido»** (plan de trabajo, F4), el de por defecto: oclusión ambiental (`post.js`, F_AO y su media F_AO_MEDIA, con giro
  de Bayer: repetible en cualquier tarjeta), penumbra de las sombras a 3,4 (2,2 en el clásico), luz de borde del mundo y
  volumen de las tarjetas (`materiales.js`). `acabado: 'clasico'` da el de antes, píxel a píxel. +12 % por fotograma.
- **27-12-2026, estilo 3D** (plan de trabajo, F5): `personaje3d.js`, con el esqueleto, la cara, la ropa y los objetos de
  `personaje.js`. `estilo: '3d'` o `data-estilo="3d"` en `index.html`. El 2D no cambia (referencias idénticas). Mismo coste. Con
  manos de cinco dedos (un gesto por pose) y calzado (`manos3d.js`).
- **27-12-2026, prototipo del estilo «3D detallado»** (G1; no se ofrece aún en el panel ni lo copia `fabrica.py`): `estilo: 'detallado'`.
  `personaje_detallado.js` mueve modelos con esqueleto (`modelos/<x>.glb`): personas (`{ modelo: 'lola' }`: dedos, 52 gestos de
  cara y la boca según las letras de la palabra) y animales (`{ animal: 'perro' }`: trote, sentado, orejas y cola según la
  expresión). Los objetos en la mano no están. El 2D y el 3D no cambian (referencias idénticas); el fotograma es repetible y
  cuesta 0,56 veces el 2D pulido (Intel UHD, la demo; sin la pasada de la línea de tinta).
- **Los modelos se hacen en `taller/`** con Blender 4.5.18 sin ventana (`persona.py`, `animal.py`, una ficha JSON por modelo). Las
  personas necesitan la extensión MPFB 2.0.18 y sus paquetes; el perro se modela entero aquí. Nada de esto hace falta para un vídeo.
- **`vendor/GLTFLoader.js` y `vendor/BufferGeometryUtils.js`**: de three 0.181.2 (MIT), con las rutas de `import` cambiadas y nada más.
