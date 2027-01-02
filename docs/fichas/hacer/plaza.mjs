// La misma plaza con los tres decorados (motor/src/decorado.js): el de antes, fieltro y liso. Los muñecos, la cámara y la luz no cambian.
//   node motor/munecos/estudio/pinta.mjs docs/fichas/hacer/plaza.mjs motor/munecos/modelos <fotos>
// Deja <fotos>/13-la-plaza.jpg, que se copia a docs/foto-personajes/.
import { dirname } from 'node:path'; import { fileURLToPath } from 'node:url';
export const raiz = dirname(fileURLToPath(import.meta.url));
const uno = (d, n, pagina, ts) => ({ nombre: `${d}-${n}`, pagina: `/paginas/escena/${pagina}.html?decorado=${d}`, ancho: 900, alto: 1600, ts });
export const escenas = ['clasico', 'fieltro', 'liso'].flatMap((d) => [uno(d, 'todos', 'index', [1.2, 9.6]), uno(d, 'cerca', 'detalle', [0.5, 1.5, 2.5, 3.5, 4.5])]);
export const laminas = [{ nombre: '13-la-plaza.jpg', pagina: '/paginas/plaza.html', ancho: 2000 }];
