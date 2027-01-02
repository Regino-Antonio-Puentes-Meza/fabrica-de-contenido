// [nombre que se lee, pieza del kit o fondo, sus opciones]. Hasta diez por grupo: el suelo de la vitrina no da para más.
const f = (dice, tipo) => [dice, 'fondo', { tipo, distancia: 160, alto: 46, base: -3 }];
export const GRUPOS = [
  [['pino', 'arbol', { tipo: 'pino' }], ['palmera', 'arbol', { tipo: 'palmera' }], ['roca', 'roca', { musgo: true }], ['planta', 'planta'], ['maceta', 'maceta'], ['enredadera', 'enredadera'], ['juncos', 'juncos'], ['trigal', 'trigal'], ['choza', 'choza']],
  [['camino de adoquín', 'camino', { textura: 'adoquin', largo: 7 }], ['camino de baldosa', 'camino', { textura: 'baldosa', largo: 7 }], ['carretera', 'carretera', { largo: 9 }], ['paso de cebra', 'paso_cebra']],
  [f('montañas', 'montanas'), f('bosque', 'bosque'), f('ciudad', 'ciudad'), f('pueblo', 'pueblo'), f('muralla', 'muralla'), f('dunas', 'dunas')],
  [['coche', 'coche'], ['furgoneta', 'furgoneta'], ['semáforo', 'semaforo'], ['señal', 'senal'], ['cabina', 'cabina'], ['estatua', 'estatua'], ['edificio', 'edificio'], ['banco', 'banco'], ['barco', 'barco']],
  [['rascacielos', 'rascacielos']],
  [['montaña', 'montana']],      // las dos muy grandes, cada una en su vitrina: saldrían detrás de las demás
];
