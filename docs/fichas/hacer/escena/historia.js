import { crearCorto } from './motor/src/motor.js';
import { PLATOS } from './platos/plaza.js';
const plaza = { ...PLATOS.plaza, marcas: { centro: [0, 0, 0] } };
crearCorto({ decorado: new URLSearchParams(location.search).get('decorado') || undefined,
  duracion: 22, palabras: './palabras.json', platos: { plaza },
  reparto: { catalejo: { muneco: 'catalejo' }, ocurrencio: { muneco: 'ocurrencio' }, yavoy: { muneco: 'yavoy' }, farandula: { muneco: 'farandula' }, edredona: { muneco: 'edredona' } },
  planos: [
    { plato: 'plaza', de: 0, camara: [{ a: ['yavoy', 'edredona', 'farandula'], plano: 'conjunto', altura: 7 }],
      actores: { catalejo: { en: [0.15, 0, 0.5], mira: 0, expresion: 'curioso' }, ocurrencio: { en: [0.95, 0, -0.35], mira: 0, expresion: 'risa', pose: 'jarras' }, yavoy: { en: [-0.75, 0, 0.35], mira: 0, expresion: 'contento', pose: 'celebrar' }, farandula: { en: [1.75, 0, 0.15], mira: 0, expresion: 'orgulloso', pose: 'abrir' }, edredona: { en: [-1.6, 0, -0.35], mira: 0, expresion: 'bonachon', pose: 'saludar' } } },
    { plato: 'plaza', de: 3, camara: [{ a: 'catalejo', plano: 'primer', lado: 12 }],
      actores: { catalejo: { en: [-0.5, 0, 0.3], miraA: 'edredona', expresion: 'curioso', pose: 'llamar' }, edredona: { en: [0.95, 0, 0.1], miraA: 'catalejo', expresion: 'pensativo' } } },
    { plato: 'plaza', de: 6, camara: [{ a: 'edredona', plano: 'medio', lado: -14 }],
      actores: { catalejo: { en: [-0.5, 0, 0.3], miraA: 'edredona', expresion: 'sospecha' }, edredona: { en: [0.75, 0, 0], miraA: 'catalejo', expresion: 'neutro', pose: 'encoger' } } },
    { plato: 'plaza', de: 9, camara: [{ a: 'yavoy', plano: 'entero', lado: 8, sigue: true }],
      actores: { yavoy: { en: [-1.4, 0, 0.4], mira: 'der', expresion: 'contento', acciones: [{ t: '+0.2', anda: [0.6, 0, 0.4] }, { t: '+2.6', coge: 'pelota', de: [0.95, 0, 0.45] }, { t: '+4', salta: 0.35, expresion: 'risa' }] }, ocurrencio: { en: [1.5, 0, -0.2], miraA: 'yavoy', expresion: 'pillo', pose: 'cruzados' } } },
    { plato: 'plaza', de: 14, camara: [{ a: 'farandula', plano: 'medio', lado: -10 }], luz: 'atardecer',
      actores: { farandula: { en: [0, 0, 0], mira: 0, expresion: 'grito', pose: 'taparse', acciones: [{ t: '+1.2', pose: 'arriba', expresion: 'llorando' }] } } },
    { plato: 'plaza', de: 17, camara: [{ a: 'ocurrencio', plano: 'primer', lado: 0 }], luz: 'noche',
      actores: { ocurrencio: { en: [0, 0, 0], mira: 0, expresion: 'pillo', pose: 'alto' } } },
    { plato: 'plaza', de: 19.5, camara: [{ a: ['yavoy', 'edredona'], plano: 'entero' }],
      actores: { yavoy: { en: [-0.6, 0, 0], miraA: 'edredona', postura: 'suelo', expresion: 'contento' }, edredona: { en: [0.7, 0, 0], mira: 0, expresion: 'dormido', postura: 'suelo' } } },
  ],
});
