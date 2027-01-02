// La plaza de un pueblo paisa (motor/escenarios/plaza_paisa) y las piezas con que se hace (motor/kit/pueblo.js), con los nueve muñecos.
//   node motor/munecos/estudio/pinta.mjs docs/fichas/hacer/plaza-paisa.mjs motor/munecos/modelos <fotos>
// Deja <fotos>/15-plaza-paisa.jpg, que se copia a docs/foto-personajes/.
import { dirname } from 'node:path'; import { fileURLToPath } from 'node:url';
import { PIEZAS } from './escena/paisa-lista.mjs';
export const raiz = dirname(fileURLToPath(import.meta.url));
export const escenas = [{ nombre: 'plaza', pagina: '/paginas/escena/paisa.html', ancho: 720, alto: 1280, ts: [0.5, 1.5, 2.5, 3.5, 4.5, 5.5] },
  { nombre: 'pieza', pagina: '/paginas/escena/paisa.html?piezas', ancho: 480, alto: 480, ts: PIEZAS.map((_, i) => i + 0.5) }];
export const laminas = [{ nombre: '15-plaza-paisa.jpg', pagina: '/paginas/plaza-paisa.html', ancho: 2000 }];
