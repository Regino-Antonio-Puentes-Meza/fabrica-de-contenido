// Las fichas de diseño de los nueve muñecos de la fábrica: las fotos que llevan y las láminas. Para rehacerlas (si cambia uno, o sus textos):
//   python3 docs/fichas/hacer/modelos.py <modelos>      los nueve, los de «Semillas» con otra ropa y los genéricos de ejemplos.json (en Windows, desde WSL)
//   node motor/munecos/estudio/pinta.mjs docs/fichas/hacer/laminas.mjs <modelos> <fotos> "^(grande|grupo|habla|vista|cara|silueta|ropa|frase|escena)"
//   python3 docs/fichas/hacer/datos.py <fotos>          los números: colores, medidas, voz y parecido (en Windows, desde WSL)
//   node motor/munecos/estudio/pinta.mjs docs/fichas/hacer/laminas.mjs <modelos> <fotos> "^[0-9]"
// Las láminas acaban en <fotos>, con su nombre de docs/foto-personajes/: de ahí se copian. Lo que se cuenta de cada uno está en ficha.js.
import { readFileSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url';
export const raiz = dirname(fileURLToPath(import.meta.url));
const FIELTRO = ['catalejo', 'ocurrencio', 'yavoy', 'farandula', 'edredona'], SEMILLAS = ['tulipa', 'bellotti', 'hojarasco', 'guisandra'], IDS = [...FIELTRO, ...SEMILLAS];
const E = JSON.parse(readFileSync(join(raiz, 'ejemplos.json'), 'utf8'));
export const FONDO = { catalejo: '#f4e3bf', ocurrencio: '#f6e2b8', yavoy: '#d3e8e4', farandula: '#f3e4c4', edredona: '#f8dcb6', tulipa: '#f7e0c6', bellotti: '#dfe9dc', hojarasco: '#d9e8e6', guisandra: '#f8e2c4' }, CLARO = '#e3ebea';
const TOPE = { catalejo: 1.28, ocurrencio: 1.375, yavoy: 1.24, farandula: 1.326, edredona: 1.176, tulipa: 1.23, bellotti: 1.116, hojarasco: 1.373, guisandra: 1.164 };      // con las orejas, la cresta o el gorro, por cada metro de cuerpo
const POSE = { catalejo: ['pensar', 'curioso'], ocurrencio: ['encoger', 'pillo'], yavoy: ['saludar', 'contento'], farandula: ['abrir', 'contento'], edredona: ['abajo', 'bonachon'], tulipa: ['jarras', 'contento'], bellotti: ['abrir', 'contento'], hojarasco: ['pensar', 'contento'], guisandra: ['saludar', 'contento'] };
const DICE = { catalejo: ['llamar', 'sospecha'], ocurrencio: ['alto', 'pillo'], yavoy: ['celebrar', 'risa'], farandula: ['arriba', 'llorando'], edredona: ['ofrecer', 'bonachon'], tulipa: ['senalar', 'contento'], bellotti: ['senalar', 'pillo'], hojarasco: ['llamar', 'pillo'], guisandra: ['alto', 'neutro'] };
const CARAS = ['contento', 'sorpresa', 'triste', 'enfado', 'miedo'];
const uno = (id, x) => ({ id, clave: id, def: { altura: 1 }, t: 1, ...x }), grados = (alto, lejos) => 2 * Math.atan(alto / 2 / lejos) * 180 / Math.PI;
export const fotos = IDS.flatMap((id) => {
  const k = TOPE[id], cabeza = { catalejo: 0.80, ocurrencio: 0.78, yavoy: 0.755, farandula: 0.80, edredona: 0.815, tulipa: 0.80, bellotti: 0.81, hojarasco: 0.79, guisandra: 0.80 }[id];
  return [
    { nombre: `grande-${id}.jpg`, ancho: 1800, alto: 1010, fondo: FONDO[id], quien: [uno(id, { yaw: -12, mira: -12, pose: POSE[id][0], expresion: POSE[id][1] })], camara: { pos: [0.98, 0.52 * k + 0.24, 5.4], mira: [0.60, 0.50 * k, 0], fov: grados(1.26 * k, 5.4), radio: 2 }, foco: 5.4 },
    ...[0, 45, 90, 180].map((yaw, i) => ({ nombre: `vista-${id}-${i}.jpg`, ancho: 640, alto: 800, fondo: CLARO, quien: [uno(id, { yaw, expresion: 'contento' })], camara: { pos: [0, 0.60 * k, 6.5], mira: [0, 0.50 * k, 0], fov: grados(1.24 * k, 6.5), radio: 1.3 }, foco: 6.5 })),
    { nombre: `vista-${id}-4.jpg`, ancho: 640, alto: 800, fondo: CLARO, quien: [uno(id, { mira: 'der', acciones: [{ t: 0, anda: [2, 0, 0] }], t: { yavoy: 0.60 }[id] ?? 0.72, desplaza: [0, 0, 0], expresion: 'contento' })], camara: { pos: [0.6, 0.60 * k, 6.47], mira: [0, 0.50 * k, 0], fov: grados(1.24 * k, 6.5), radio: 1.3 }, foco: 6.5 },
    ...CARAS.map((e) => ({ nombre: `cara-${id}-${e}.jpg`, ancho: 480, alto: 480, fondo: CLARO, quien: [uno(id, { yaw: 10, mira: 10, expresion: e })], camara: { pos: [-0.1, cabeza + 0.05, 4.2], mira: [0, cabeza + 0.02, 0], fov: grados(0.80, 4.2), radio: 0.9 }, foco: 4.2 })),
    { nombre: `habla-${id}.jpg`, ancho: 900, alto: 900, fondo: FONDO[id], quien: [uno(id, { yaw: 16, mira: 16, pose: DICE[id][0], expresion: DICE[id][1], labios: { habla: 1, abre: 0.62, ancho: 0.9 } })], camara: { pos: [0.1, 0.72 * k, 4.6], mira: [0.02, 0.62 * k, 0], fov: grados(0.98 * k, 4.6), radio: 1.2 }, foco: 4.6 },
    { nombre: `silueta-${id}.png`, ancho: 600, alto: 600, silueta: true, quien: [uno(id, { clave: id + 's', pose: 'abajo', t: 0 })], camara: { pos: [0, 0.68, 9], mira: [0, 0.66, 0], fov: 9.6, radio: 1.2 } },
  ];
});
const FILA = {
  farandula: [-2.75, -0.75, 12, 'abrir', 'contento'], ocurrencio: [-1.38, -0.85, 6, 'encoger', 'pillo'], bellotti: [0.02, -0.95, 0, 'saludar', 'orgulloso'], tulipa: [1.22, -0.80, -5, 'jarras', 'contento'], edredona: [2.72, -0.75, -12, 'abajo', 'bonachon'],
  catalejo: [-2.02, 0.45, 8, 'pensar', 'curioso'], yavoy: [-0.68, 0.60, 3, 'saludar', 'contento'], guisandra: [0.66, 0.60, -2, 'saludar', 'contento'], hojarasco: [1.92, 0.45, -8, 'pensar', 'contento'],
};
fotos.push({ nombre: 'grupo.jpg', ancho: 1800, alto: 900, fondo: '#f3dfc0', quien: IDS.map((id) => ({ id, clave: id + 'g', def: {}, t: 1, en: [FILA[id][0], 0, FILA[id][1]], yaw: FILA[id][2], mira: FILA[id][2], pose: FILA[id][3], expresion: FILA[id][4] })), camara: { pos: [0, 1.75, 10.4], mira: [0, 0.80, 0], fov: 18.2, radio: 3.9 }, foco: 10.2 });
// la ropa y el pelo de los de «Semillas», y los que salen de una frase cualquiera
const suelto = (nombre, id, k, fondo) => ({ nombre, ancho: 600, alto: 760, fondo, quien: [{ id, clave: id, def: { altura: 1 }, t: 1, yaw: 14, mira: 6, expresion: 'contento', pose: id === 'frase-8' ? 'abajo' : 'jarras' }], camara: { pos: [0, 0.60 * k, 6.5], mira: [0, 0.50 * k, 0], fov: grados(1.22 * k, 6.5), radio: 1.3 }, foco: 6.5 });
for (const id of SEMILLAS) E.ropa[id].forEach((_, n) => fotos.push(suelto(`ropa-${id}-${n}.jpg`, `${id}-${n}`, { tulipa: 1.28, bellotti: 1.22, hojarasco: 1.40, guisandra: 1.34 }[id], FONDO[id])));
E.frases.forEach((_, n) => fotos.push(suelto(`frase-${n}.jpg`, `frase-${n}`, 1.30, Object.values(FONDO)[(n * 4) % 9])));
export const laminas = [['0-los-nueve.jpg', 'todos'], ...IDS.map((id, i) => [`${i + 1}-${id}.jpg`, id]), ['10-ropa-y-pelo.jpg', 'ropa'], ['11-con-una-frase.jpg', 'frases']].map(([nombre, q]) => ({ nombre, pagina: '/paginas/ficha.html?q=' + q, ancho: 1800 }));
// en una escena de verdad, con el motor de los vídeos y su cámara: lo que se vería en el móvil. Los cinco de fieltro, y los de «Semillas» con ellos
export const escenas = [{ nombre: 'escena', pagina: '/paginas/escena/index.html', ancho: 1080, alto: 1920, ts: [1.2, 3.9, 6.75, 11.95, 16.2, 17.5] },
  { nombre: 'escena2', pagina: '/paginas/escena/semillas.html', ancho: 1080, alto: 1920, ts: [1.2, 3.9, 7.05, 10.6, 13.6, 17] }];
