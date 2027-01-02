// La plaza de un pueblo paisa, a la manera de Jardín y Jericó: la iglesia al fondo, dos cuadras de casas de colores que se abren hacia la cámara, el
// parque con su fuente, sus árboles podados y sus bancas, y las montañas cafeteras detrás. En el centro (0, 0, 0) cabe un grupo de cinco.
// Todo son piezas sueltas del kit (motor/kit/pueblo.js): para otra calle se cambian los `combos`, la `semilla` o la pieza.
export default {
  luz: { base: 'dia', sol: { az: 38, el: 50, color: [1.0, 0.90, 0.72], fuerza: 1.16 }, ambiente: { cielo: [0.42, 0.45, 0.60], suelo: [0.40, 0.33, 0.30] } },
  cielo: { nubes: 8, semilla: 3 }, suelo: { textura: { tipo: 'empedrado' } },
  fondos: [{ tipo: 'cafetal', distancia: 240, alto: 165, base: -14, semilla: 4, bruma: 0.06 }],
  marcas: { centro: [0, 0, 0], fuente: [2.5, 0, -6.2], banca: [-2.5, 0, -3.6], iglesia: [0.4, 0, -19.5] },
  banco: { centro: [0.2, 0, -6], amplitud: 10.5 },
  piezas: [
    ['iglesia_paisa', { en: [0.4, 0, -22], id: 'iglesia' }],
    // las dos cuadras, y las casas que cierran la plaza a los lados de la iglesia
    ['hilera_casas', { en: [-9.3, 0, -9.5], gira: 72, n: 4, semilla: 4, combos: ['verde', 'rojo', 'amarillo', 'azul'] }],
    ['hilera_casas', { en: [9.9, 0, -9.5], gira: -72, n: 4, semilla: 9, combos: ['rojo', 'blanco', 'ocre', 'rosa'] }],
    ['hilera_casas', { en: [-15, 0, -25], n: 3, semilla: 3, combos: ['lila', 'menta', 'blanco_rojo'] }], ['hilera_casas', { en: [15.8, 0, -25], n: 3, semilla: 6, combos: ['blanco_verde', 'azul', 'ocre'] }],
    // el parque
    ['fuente', { en: [2.5, 0, -8.2], id: 'fuente' }],
    ['arbol_podado', { en: [-3.1, 0, -6.4], forma: 'bolas', alto: 3.5 }], ['arbol_podado', { en: [4.5, 0, -4.2], forma: 'cono', alto: 3.3, semilla: 2 }],
    ['arbol_podado', { en: [-3.4, 0, -12.4], forma: 'hongo', alto: 3.6, semilla: 3 }], ['arbol_podado', { en: [4.6, 0, -13], forma: 'cubo', alto: 3.4, semilla: 4 }],
    ['banco_calle', { en: [-2.5, 0, -4.2], gira: 24, color: '#d4432f', metal: '#24604c' }], ['banco_calle', { en: [3.3, 0, -4.9], gira: -26, color: '#2b78bf', metal: '#24604c' }],
    ['jardinera', { en: [-1.5, 0, -9.3], ancho: 2.6 }], ['farol', { en: [-1.9, 0, -5.6] }], ['farol', { en: [3.9, 0, -10.6] }],
    ['matera', { en: [-3.9, 0, -3.7], flor: 'buganvilia' }], ['matera', { en: [4.5, 0, -2.9], semilla: 3 }],
  ],
};
