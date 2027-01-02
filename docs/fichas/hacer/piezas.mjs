// Lo que falta por adaptar del decorado del «3D» animado, por orden (docs/PLAN-ESCENARIOS.md): cómo se ve hoy cada pieza solo con el material nuevo.
//   node motor/munecos/estudio/pinta.mjs docs/fichas/hacer/piezas.mjs motor/munecos/modelos <fotos>
// Deja <fotos>/14-decorado-que-falta.jpg, que se copia a docs/foto-personajes/. Al rehacer una pieza, se quita de aquí y se pone en motor/kit/origenes.json.
import { dirname } from 'node:path'; import { fileURLToPath } from 'node:url';
import { GRUPOS } from './escena/piezas-lista.mjs';
export const raiz = dirname(fileURLToPath(import.meta.url));
export const escenas = GRUPOS.map((g, i) => ({ nombre: 'g' + i, pagina: `/paginas/escena/piezas.html?g=${i}`, ancho: 480, alto: 400, ts: g.map((_, k) => k + 0.5) }));
export const laminas = [{ nombre: '14-decorado-que-falta.jpg', pagina: '/paginas/piezas.html', ancho: 2000 }];
