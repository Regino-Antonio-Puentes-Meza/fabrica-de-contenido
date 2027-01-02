// Dónde se fotografían los personajes de la muestra: un sitio hecho con las piezas de siempre del motor. Y cuatro de los de ahora, para
// comparar la silueta y lo que cuesta cada fotograma: el reparto de la demo, que es como salen hoy en un vídeo.
export const PLATOS = {
  plaza: {
    luz: 'dia', cielo: { nubes: 9, semilla: 3 }, suelo: 'hierba',
    fondos: [{ tipo: 'colinas', distancia: 260, alto: 52, base: -3 }],
    piezas: [
      ['camino', { en: [0.3, 0, -6], largo: 40, ancho: 3.4 }],
      ['casa', { en: [-5.4, 0, -10], gira: 24, semilla: 4 }], ['casa', { en: [5.6, 0, -12], gira: -20, pisos: 2, semilla: 7 }],
      ['valla', { en: [-3.6, 0, -4.2], largo: 3.6, gira: 8 }], ['banco_calle', { en: [2.5, 0, -3.4], gira: -24 }], ['farola', { en: [-2.1, 0, -3.0] }], ['buzon', { en: [1.9, 0, -5.4], gira: -10 }],
      ['arbol', { en: [3.9, 0, -5.6], escala: 1.15, semilla: 2 }], ['arbol', { dispersa: { n: 14, zona: [-34, -46, 34, -15], semilla: 5, separa: 5, escala: [0.9, 1.5] } }],
      ['arbusto', { dispersa: { n: 8, zona: [-8, -9, 8, -3.4], semilla: 6, libre: [[0, -4, 2.6]], separa: 1.6 } }],
      ['flores', { dispersa: { n: 16, zona: [-5, -6, 5, 1.6], semilla: 2, libre: [[0, 0, 1.7], [0, -4, 1.6]] } }], ['hierba', { dispersa: { n: 40, zona: [-6, -8, 6, 1.5], semilla: 4, libre: [[0, 0, 1.6], [0, -4, 1.7]] } }],
    ],
  },
};
export const HOY = {
  rey: { cuerpo: 'tunica', ropa: { color: '#7b2d8e', patron: 'banda', color2: '#f2c230' }, sombrero: 'corona', barba: 'larga', colorBarba: '#e6dfd2', cejas: 'gruesas' },
  guardia: { ropa: { color: '#8f9aa8', patron: 'escamas', cinturon: '#5b3a29' }, sombrero: 'casco', bigote: 'grande' },
  progra: { ropa: { color: '#2e86de', letra: 'A', color2: '#ffd23f' }, pelo: 'coleta', colorPelo: '#8a4b2a', gafas: 'redondas', pestanas: true },
  banquero: { ropa: { color: '#2f3545', patron: 'traje', color2: '#f3f0e8', corbata: '#c0392b' }, sombrero: 'chistera', bigote: 'fino', ancho: 1.15 },
};
