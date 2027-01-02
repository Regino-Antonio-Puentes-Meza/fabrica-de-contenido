import { crearCorto, crearVitrina } from './motor/src/motor.js';
import { GRUPOS } from './piezas-lista.mjs';
// una pieza por segundo, con el material nuevo y su forma de siempre. Los fondos no son piezas: cada uno, en su plató
const g = GRUPOS[+new URLSearchParams(location.search).get('g')], luz = { base: 'dia', niebla: { cerca: 600, lejos: 4000 } };
document.getElementById('root').dataset.decorado = 'fieltro';
if (g[0][1] === 'fondo') crearCorto({ duracion: g.length, palabras: [], subtitulos: false, reparto: {}, platos: Object.fromEntries(g.map(([, , o], i) => ['f' + i, { luz: 'dia', cielo: { nubes: 6 }, suelo: 'hierba', fondos: [o], piezas: [] }])),
  planos: g.map((_, i) => ({ de: i, plato: 'f' + i, camara: { pos: [0, 1.5, 4.4], mira: [0, 2.6, -8], focal: 42 }, actores: {}, desenfoque: 0 })) });
else crearVitrina(g.map(([, p, o]) => [p, o || {}]), { figurante: false, lado: 32, luz });
