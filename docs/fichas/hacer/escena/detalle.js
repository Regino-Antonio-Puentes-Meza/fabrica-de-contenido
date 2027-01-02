import { crearCorto } from './motor/src/motor.js';
import { PLATOS } from './platos/plaza.js';
// la plaza para compararla: el árbol y el banco, las flores y la casa, los de «Semillas» de día, y los de las dos familias al atardecer y de noche
const plaza = { ...PLATOS.plaza, marcas: { centro: [0, 0, 0] } }, c = (pos, mira, focal) => ({ plato: 'plaza', camara: { pos, mira, focal }, actores: {}, desenfoque: 0 });
const quien = (x, z, mira, expresion, pose) => ({ en: [x, 0, z], mira, expresion, pose }), M = ['tulipa', 'bellotti', 'hojarasco', 'guisandra', 'farandula', 'ocurrencio', 'catalejo'];
crearCorto({ decorado: new URLSearchParams(location.search).get('decorado') || undefined, duracion: 5, palabras: [], subtitulos: false, platos: { plaza }, reparto: Object.fromEntries(M.map((m) => [m, { muneco: m }])),
  planos: [c([0.6, 1.6, 1.5], [3.9, 2.4, -5.6], 30), c([-1.5, 1.0, 1.6], [-3.2, 0.25, -2.2], 40),
    { plato: 'plaza', camara: { pos: [0.1, 1.35, 6.4], mira: [0.05, 1.15, 0], focal: 36 }, desenfoque: 0, actores: { tulipa: quien(-0.45, 0.5, 0, 'contento', 'jarras'), bellotti: quien(0.5, 0, 0, 'orgulloso', 'saludar'), hojarasco: quien(-1.15, -0.5, 8, 'contento', 'abajo'), guisandra: quien(1.15, 0.5, -8, 'contento', 'saludar') } },
    { plato: 'plaza', luz: 'atardecer', camara: { pos: [1.3, 1.5, 6.2], mira: [-1.1, 1.5, -2], focal: 34 }, desenfoque: 0, actores: { farandula: quien(-0.5, 0.6, 20, 'contento', 'abrir'), tulipa: quien(0.45, 0.9, -15, 'risa', 'jarras') } },
    { plato: 'plaza', luz: 'noche', camara: { pos: [-1.2, 1.5, 6.2], mira: [0.9, 1.5, -2], focal: 34 }, desenfoque: 0, actores: { ocurrencio: quien(0.35, 0.5, -10, 'pillo', 'llamar'), catalejo: quien(-0.55, 0.9, 15, 'curioso', 'pensar') } },
  ].map((p, i) => ({ de: i, ...p })) });
