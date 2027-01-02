# Créditos

## Lo que va dentro (vendorizado)

- **three.js** 0.181.2 — © 2010-2025 three.js authors, licencia MIT (`vendor/LICENSE-three.txt`). Sin modificar.
- **Nunito** (peso 900) — The Nunito Project Authors (Vernon Adams, Cyreal, Jacques Le Bailly), SIL Open Font License 1.1
  (`fuentes/LICENSE-nunito.txt`). Ficheros `woff2` del paquete `@fontsource/nunito`.
- **Noto Sans** (peso 900: griego, árabe, hebreo, devanagari, bengalí, guyaratí, gurmukhi, oriya, tamil, telugu, canarés,
  malayalam y georgiano) © The Noto Project Authors, SIL Open Font License 1.1 (`fuentes/LICENSE-noto.txt`). Ficheros `woff2`
  de los paquetes `@fontsource/noto-sans*`.

- **Los ruidos de los muñecos** (`munecos/ruidos/`), recortados y nivelados. Los bajados son todos **CC0**: no piden atribución.
  - `bip-1.mp3` y `bip-2.mp3` (Guisandra): **propios**, hechos con ondas. Tres notas de 68 ms cada uno (784, 1175 y 988 Hz; 988, 1175 y 1568), una por guisante.
  - `miau-largo.mp3` (Catalejo): «Cat Meowing», de lextrack (Freesound, 333916).
  - `ladrido-1.mp3` a `ladrido-3.mp3` (Yavoy): «Small dog.wav», de ScouseMouseJB (Freesound, 351876).
  - `rebuzno-largo.mp3` (Ocurrencio): «Donkey Braying 3», de BigSoundBank (1551).
  - `graznido-ronco.mp3` (Farándula): «Parrots - Blue-and-Gold Macaw, Squawk», de TheKingOfGeeks360 (Freesound, 879960).

## Lo que se usa sin copiar

- **HyperFrames** (HeyGen) — se llama con `npx hyperframes@0.8.61`; nada suyo vive en esta carpeta.

## Ideas portadas de «claude-animated-shorts» de Mr omi (MIT)

Skill pública (https://github.com/mromidev/claude-animated-shorts, licencia MIT), consultada en
`estudio-formato/mromi-skill/`. No se ejecuta ni se copia su proyecto (aquí no hay Remotion ni React); el código está
reescrito. Lo que sale de ahí:

- **Tinta del mundo** (`src/post.js`, de su `ink.ts` y su informe `outlines.md`): el pase aparte solo del mundo con normal
  de vista y profundidad; la silueta como segunda diferencia de 1/z pintada en el lado cercano; la arista por giro de la
  normal entre vecinos que se tocan, con las cóncavas más flojas; la cobertura continua en el ancho; el ancho que mengua con
  el logaritmo de la distancia; la mezcla de la tinta en espacio de pantalla; y el no pintar tinta donde hay una tarjeta
  delante. Propio de este motor: el id de pieza y la clase (objeto, suelo, edificio) en el mismo pase, la línea de contacto
  entre piezas, y las reglas «ni pared con suelo, ni suelo con edificio, ni horizonte».
- **Luz y tarjetas** (`src/materiales.js`, `src/luces.js`, de `shade.ts`, `cardshade.ts`, `lights.ts` y `lighting.md`):
  la idea de luz cálida en escalones sobre una sombra azulada que es la luz ambiente, las tarjetas que se tiñen con la luz
  del plató y conservan un suelo de brillo en sombra, y la sombra de contacto que multiplica el suelo.
- **Medidas del formato** (de `SKILL.md` y los informes): ancho y color de la tinta, color ciruela del contorno de los
  personajes, proporciones (unas 3,3 cabezas), parpadeos de 4 fotogramas cada 0,6-2,6 s, balanceo al andar, empuje de las
  paradas, sacudidas que cambian de signo, desenfoque por tipo de plano, resplandor solo de lo que emite y sin grano.
- **Dibujante de personajes** (`src/personaje.js`, de `toon.ts` y `characters.md`): el contorno superelíptico de la
  cabeza, el anillo de tinta de grosor variable y el trazo afilado de las cejas.

## Otras fuentes

- El hombro del mapa de tonos (`neutro` en `src/post.js`) es el del «PBR Neutral» de Khronos (Apache 2.0), sin su pie:
  lo pintado por debajo de 0,88 sale tal cual.
- La referencia de estilo (un canal del formato, estudiado en privado) solo ha servido para sacar reglas y números. No se
  ha copiado ninguno de sus personajes, planos ni guiones, y su canal no se nombra.

## Los cuerpos del «3D realista» (`taller/`)

- Lo que `taller/persona.py` toma de la comunidad MakeHuman (makehumancommunity.org) para hacer a sus personas (malla base, ropa, ojos, pelo, calzado y gestos) es todo **CC0**:
  se para si una pieza de una ficha no lo es. Las proporciones, las cejas, las pestañas, el bigote, las gafas y las sandalias son propios.
