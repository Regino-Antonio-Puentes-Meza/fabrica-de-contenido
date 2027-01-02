// La plaza: un camino entre dos casas, con su farola, su banco, su buzón y flores. En el centro (0, 0, 0) cabe un grupo de cinco.
export default {
  luz: 'dia', cielo: { nubes: 9, semilla: 3 }, suelo: 'hierba',
  fondos: [{ tipo: 'colinas', distancia: 260, alto: 52, base: -3 }],
  marcas: { centro: [0, 0, 0], banco: [2.1, 0, -2.7], puerta: [-4.2, 0, -6.6] },
  banco: { centro: [0.2, 0, -5], amplitud: 7.2 },
  piezas: [
    ['camino', { en: [0.3, 0, -6], largo: 40, ancho: 3.4 }],
    ['casa', { en: [-5.4, 0, -10], gira: 24, semilla: 4 }], ['casa', { en: [5.6, 0, -12], gira: -20, pisos: 2, semilla: 7 }],
    ['valla', { en: [-3.6, 0, -4.2], largo: 3.6, gira: 8 }], ['banco_calle', { en: [2.5, 0, -3.4], gira: -24 }], ['farola', { en: [-2.1, 0, -3.0] }], ['buzon', { en: [1.9, 0, -5.4], gira: -10 }],
    ['arbol', { en: [3.9, 0, -5.6], escala: 1.15, semilla: 2 }], ['arbol', { dispersa: { n: 14, zona: [-34, -46, 34, -15], semilla: 5, separa: 5, escala: [0.9, 1.5] } }],
    ['arbusto', { dispersa: { n: 8, zona: [-8, -9, 8, -3.4], semilla: 6, libre: [[0, -4, 2.6], [0.3, -7.6, 2]], separa: 1.6 } }],
    ['flores', { dispersa: { n: 16, zona: [-5, -6, 5, 1.6], semilla: 2, libre: [[0, 0, 1.7], [0, -4, 1.6]] } }], ['hierba', { dispersa: { n: 40, zona: [-6, -8, 6, 1.5], semilla: 4, libre: [[0, 0, 1.6], [0, -4, 1.7]] } }],
  ],
};
