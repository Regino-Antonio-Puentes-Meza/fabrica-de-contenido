import { crearCorto } from './motor/src/motor.js';
import { PLATOS } from './platos/plaza.js';
const plaza = { ...PLATOS.plaza, marcas: { centro: [0, 0, 0] } };
// los de «Semillas» con los de fieltro; y dos de ellos, con otra ropa: es otro modelo, y con `quien` sigue siendo él (su voz y sus labios)
crearCorto({ decorado: new URLSearchParams(location.search).get('decorado') || undefined,
  duracion: 22, palabras: './palabras-semillas.json', platos: { plaza },
  reparto: { tulipa: { muneco: 'tulipa' }, bellotti: { muneco: 'bellotti' }, hojarasco: { muneco: 'hojarasco' }, guisandra: { muneco: 'guisandra' }, catalejo: { muneco: 'catalejo' },
    tulipa_lluvia: { muneco: 'tulipa-1', quien: 'tulipa' }, bellotti_invierno: { muneco: 'bellotti-2', quien: 'bellotti' } },
  planos: [
    { plato: 'plaza', de: 0, camara: [{ a: ['tulipa', 'bellotti', 'guisandra'], plano: 'conjunto', altura: 7 }],
      actores: { tulipa: { en: [-0.35, 0, 0.35], mira: 0, expresion: 'contento', pose: 'jarras' }, bellotti: { en: [0.55, 0, -0.35], mira: 0, expresion: 'orgulloso', pose: 'saludar' }, hojarasco: { en: [-1.35, 0, 0.1], mira: 0, expresion: 'curioso', pose: 'pensar' }, guisandra: { en: [1.45, 0, 0.3], mira: 0, expresion: 'contento', pose: 'saludar' } } },
    { plato: 'plaza', de: 3, camara: [{ a: 'tulipa', plano: 'primer', lado: 12 }],
      actores: { tulipa: { en: [-0.5, 0, 0.3], miraA: 'catalejo', expresion: 'contento', pose: 'senalar' }, catalejo: { en: [0.75, 0, 0.1], miraA: 'tulipa', expresion: 'curioso' } } },
    { plato: 'plaza', de: 6, camara: [{ a: ['bellotti_invierno', 'tulipa_lluvia'], plano: 'entero' }], luz: 'atardecer',
      actores: { bellotti_invierno: { en: [0.45, 0, 0], miraA: 'tulipa_lluvia', expresion: 'orgulloso', pose: 'abrir' }, tulipa_lluvia: { en: [-0.55, 0, 0.15], miraA: 'bellotti_invierno', expresion: 'sospecha', pose: 'cruzados' } } },
    { plato: 'plaza', de: 9.5, camara: [{ a: 'hojarasco', plano: 'entero', lado: 8, sigue: true }],
      actores: { hojarasco: { en: [-1.2, 0, 0.4], mira: 'der', expresion: 'contento', acciones: [{ t: '+0.2', anda: [0.9, 0, 0.4] }] }, guisandra: { en: [1.6, 0, -0.2], miraA: 'hojarasco', expresion: 'neutro' } } },
    { plato: 'plaza', de: 12.5, camara: [{ a: 'guisandra', plano: 'medio', lado: -10 }],
      actores: { guisandra: { en: [0, 0, 0], mira: 0, expresion: 'neutro', pose: 'alto' } } },
    { plato: 'plaza', de: 16, camara: [{ a: 'bellotti', plano: 'primer', lado: 0 }], luz: 'noche',
      actores: { bellotti: { en: [0, 0, 0], mira: 0, expresion: 'pillo', pose: 'llamar' } } },
  ],
});
