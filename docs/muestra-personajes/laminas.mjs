// Todo lo que lleva cada lámina, para poder rehacerlas: el grupo, veinte caras, las cuatro vistas, las siluetas y la foto en un plató; y las láminas.
//   python3 docs/muestra-personajes/modela.py tela,semillas,papel <modelos>      (en Windows, desde WSL)
//   node docs/muestra-personajes/pinta.mjs docs/muestra-personajes/laminas.mjs <modelos> <fotos> [filtro]      (las láminas, al final: filtro '.jpg')
//   entre medias, coste.mjs y `python3 docs/muestra-personajes/datos.py <fotos>`: los números que llevan
const N = ['nina', 'abuelo', 'zorro', 'robot'], E = ['contento', 'sorpresa', 'triste', 'enfado', 'miedo'], DIR = (process.env.DIR_M || 'tela,semillas,papel').split(',');
const ALTO = { nina: [0.975, 0.62], abuelo: [1.20, 0.74], zorro: [0.75, 0.66], robot: [0.83, 0.62] }, LADEA = { nina: 3, abuelo: -3, zorro: 6, robot: -3 };
const PLAZA = { plato: 'plaza', camara: { pos: [0.10, 1.0, 4.35], mira: [0.0, 0.93, 0], fov: 36, radio: 3.4, sombra: [0, 0.6, -0.8] }, foco: 4.2, desenfoque: 0.6 }, SITIO = { nina: [[-0.40, 0, 0], 16], zorro: [[0.42, 0, 0.35], -14], abuelo: [[0.16, 0, -1.70], 0] };
export const fotos = [];
for (const T of DIR) {
  const q = (nombre, x) => ({ dir: T, nombre, ...x });
  fotos.push({ nombre: `grupo-${T}.png`, ancho: 1920, alto: 1080, fondo: '#f3dfc0', quien: [q('abuelo', { en: [-1.22, 0, -0.10], yaw: 6, cara: 'bonachon' }), q('nina', { en: [-0.36, 0, 0.12], yaw: 4, cara: 'contento' }), q('zorro', { en: [0.50, 0, 0.16], yaw: -4, cara: 'curioso' }), q('robot', { en: [1.28, 0, 0], yaw: -8, cara: 'contento' })], camara: { pos: [0.06, 1.02, 8.6], mira: [0.04, 0.80, 0], fov: 12.2, radio: 2.2 }, foco: 8.6 });
  for (const n of N) for (const e of E) fotos.push({ nombre: `cara-${T}-${n}-${e}.png`, ancho: 460, alto: 460, fondo: '#dfe9ea', quien: [q(n, { cara: e, cabeza: [0, 0, LADEA[n]] })], camara: { pos: [0.18, ALTO[n][0] + 0.03, 4.2], mira: [0.012, ALTO[n][0], 0.05], fov: 2 * Math.atan(ALTO[n][1] / 2 / 4.1) * 57.2958, radio: 0.9 } });
  for (const n of ['nina', 'zorro']) for (const [i, yaw] of [0, 45, 90, 180].entries()) fotos.push({ nombre: `vista-${T}-${n}-${i}.png`, ancho: 480, alto: 640, fondo: '#dfe9ea', quien: [q(n, { yaw, cara: 'contento' })], camara: { pos: [0, 0.80, 6.5], mira: [0, n === 'nina' ? 0.70 : 0.56, 0], fov: n === 'nina' ? 14.4 : 11.6, radio: 1.2 } });
  for (const n of N) fotos.push({ nombre: `silueta-${T}-${n}.png`, ancho: 600, alto: 600, silueta: true, quien: [q(n)], camara: { pos: [0, 0.85, 9], mira: [0, 0.82, 0], fov: 11.4, radio: 1.2 } });
  fotos.push({ nombre: `mundo-${T}.png`, ancho: 1080, alto: 1920, ...PLAZA, quien: Object.entries(SITIO).map(([n, [en, yaw]]) => q(n, { en, yaw, cara: n === 'zorro' ? 'curioso' : n === 'abuelo' ? 'bonachon' : 'contento', cabeza: n === 'nina' ? [0, 12, 4] : n === 'zorro' ? [2, -12, 9] : undefined })) });
}
const H = ['progra', 'rey', 'guardia', 'banquero'], P = Object.values(SITIO);      // y los de hoy, para comparar
for (const nombre of H.slice(0, 2)) for (const [i, yaw] of [0, 45, 90, 180].entries()) fotos.push({ nombre: `vista-hoy-${nombre}-${i}.png`, ancho: 480, alto: 640, fondo: '#dfe9ea', tinta: true, quien: [{ dir: 'hoy', nombre, yaw }], camara: { pos: [0, 0.95, 6.5], mira: [0, 0.88, 0], fov: 17.5, radio: 1.4 } });
for (const n of H) fotos.push({ nombre: `silueta-hoy-${n}.png`, ancho: 600, alto: 600, silueta: true, quien: [{ dir: 'hoy', nombre: n }], camara: { pos: [0, 0.95, 9], mira: [0, 0.92, 0], fov: 12.8, radio: 1.2 } });
fotos.push({ nombre: 'mundo-hoy.png', ancho: 1080, alto: 1920, ...PLAZA, tinta: true, quien: H.slice(0, 3).map((n, i) => ({ dir: 'hoy', nombre: n, en: P[i][0], yaw: P[i][1] })) });
export const laminas = [['estilo-0-los-tres-estilos.jpg', 'todas'], ['estilo-1-hechos-en-la-fabrica.jpg', 'tela'], ['estilo-2-semillas.jpg', 'semillas'], ['estilo-3-recortes.jpg', 'papel']].map(([nombre, d]) => ({ nombre, pagina: '/docs/muestra-personajes/lamina.html?d=' + d, ancho: 1800 }));
