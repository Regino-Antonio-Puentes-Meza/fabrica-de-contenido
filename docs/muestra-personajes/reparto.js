// Los cuatro de la muestra, en la dirección 1. Los fieltros salen de un cajón corto (la paleta de la casa): cada personaje lleva dos
// fuertes que contrastan, uno claro y el hilo. La niña iba de frambuesa y crudo, y el zorro llevaba el vientre casi blanco: en la prueba
// (herramientas/parecido.py) salían demasiado cerca de Masha, de Agnes y de Pinkfong; y con una manga roja, de Raggedy Ann. De ahí el lima, las mangas y el albaricoque.
export const CAJON = { ambar: '#f2a22b', tinta: '#2a1c3b', frambuesa: '#d62f5d', petroleo: '#177e86', menta: '#6fcdb4', ciruela: '#74397f', crudo: '#fbecd0', cielo: '#58a8e4', lima: '#a9c934', naranja: '#ee7524', coral: '#f0665a', noche: '#2b3566', uva: '#4b3579', albaricoque: '#ffe2b4' };
const K = CAJON, comun = { tinta: '#2a1628', esclera: '#fff4e2', boca: '#5a1430', lengua: '#f2797a', dientes: '#fff6e6', lagrima: '#6cc3f0', hilo: '#ffe3ae', hilo2: K.ambar };
export const TELA = {
  nina: { colores: { ...comun, piel: '#b8733f', parpado: '#b8733f', nariz: '#c67a48', rubor: '#e0513f', pelo: '#3d2b66', ceja: '#35245a', iris: '#7a55b8', principal: K.lima, segundo: K.petroleo, segundo2: K.ambar, acento: K.frambuesa, medias: K.uva, medias2: '#5a4290' },
    ojo: { forma: 'canica', x: 0.100, y: -0.014, w: 0.058, h: 0.066, iris: 0.0425, pestanas: true }, ceja: { y: 0.084, w: 0.036, g: 0.0058, sube: 0.7 }, boca: { y: -0.122, w: 0.060, h: 0.066 }, nariz: { y: -0.070, w: 0.0185, h: 0.015, alto: 0.014 }, rubor: { x: 0.176, y: -0.090 }, pisa: [0.56, 0.42] },
  abuelo: { colores: { ...comun, piel: '#eeb48c', parpado: '#eeb48c', nariz: '#e58a72', rubor: '#e2604f', pelo: '#e9e4f2', ceja: '#f3eefa', bigote: '#fbf6ff', iris: '#4a7fd0', principal: K.ciruela, segundo: K.ambar, acento: K.petroleo, acento2: K.crudo, tercero: K.petroleo, zapato: '#b8503c' },
    ojo: { forma: 'canica', x: 0.083, y: 0.050, w: 0.041, h: 0.046, iris: 0.0300 }, ceja: { y: 0.064, w: 0.043, g: 0.0095, hebras: 2, alto: 0.009, sube: 0.5 }, boca: { y: -0.158, w: 0.050, h: 0.056 }, rubor: { x: 0.172, y: -0.045 }, pisa: [0.72, 0.52] },
  zorro: { colores: { ...comun, principal: K.naranja, blanco: K.albaricoque, oscuro: '#4a2536', acento: K.petroleo, parpado: '#ee7524', ceja: '#4a2536', iris: '#f0a01c', rubor: '#e8503a', hilo2: '#ee7524' },
    ojo: { forma: 'almendra', x: 0.096, y: 0.040, w: 0.056, h: 0.053, iris: 0.0400, bizco: -0.06, domo: 0.012 }, ceja: { y: 0.078, w: 0.027, g: 0.0062 }, boca: { y: -0.108, w: 0.044, h: 0.050, alza: 0.0068, r: 0.0034 }, rubor: { x: 0.176, y: -0.040, alza: 0.0066 }, pisa: [0.62, 0.46] },
  robot: { colores: { ...comun, principal: K.menta, blanco: K.crudo, oscuro: K.noche, acento: K.frambuesa, acento2: K.ambar, parpado: '#8fdcc8', ceja: K.noche, iris: '#e8892b', rubor: '#f0665a', hilo2: K.petroleo, hilo: '#fff0cf' },
    ojo: { forma: 'gajo', x: 0.083, y: 0.010, w: 0.052, h: 0.056, iris: 0.0390, alza: 0.0075, domo: 0.011, sube: 0.10, pieza: true }, ceja: { y: 0.082, w: 0.027, g: 0.0052 }, boca: { y: -0.072, w: 0.050, h: 0.046, alza: 0.0075 }, rubor: { x: 0.146, y: -0.052, alza: 0.0072 }, pisa: [0.62, 0.46] },
};
// Direcciones 2 y 3: los mismos cuatro y los mismos colores. Cambia lo que pide cada una (el rubor es una mancha, la boca no lleva puntadas)
const otra = (papel) => { const r = {}, R = { w: 0.027, h: 0.0165 };
  const de = (n, cambios, colores = {}) => { const b = TELA[n]; r[n] = { ...b, ...cambios, colores: { ...b.colores, ...colores }, boca: { ...b.boca, lisa: true, ...(cambios.boca || {}) }, rubor: { ...b.rubor, ...R, ...(cambios.rubor || {}) } }; };
  de('nina', { ojo: { ...TELA.nina.ojo, y: -0.012 }, ceja: { ...TELA.nina.ceja, y: 0.083, w: 0.033, sube: 0.5 }, rubor: { y: -0.088, x: 0.172 } }, { brote: '#3f8f4a', tallo: '#357a3f', segundo: K.ciruela, acento: K.ambar, rubor: '#d0603f', pelo2: '#523b85', medias2: '#8a4c95', crudo: '#d9ec8a' });
  de('abuelo', { ceja: { y: 0.064, w: 0.040, g: 0.0105, alto: 0.006, sube: 0.5 }, rubor: { y: -0.030 } }, { tallo: '#7a4a2c', rubor: '#ec8f74', acento3: '#22939b', principal2: '#8a4c95' });
  de('zorro', { ojo: { ...TELA.zorro.ojo, alza: papel ? 0 : 0.012 }, ceja: { ...TELA.zorro.ceja, y: papel ? 0.076 : 0.080, sube: 0.6 }, boca: papel ? { alza: 0, y: -0.100, w: 0.034, h: 0.041 } : { alza: 0, y: -0.108 }, rubor: { x: 0.178, y: -0.050, alza: 0 } }, { rubor: '#f3a07c', parpado: K.naranja, principal2: '#f58d46' });
  de('robot', { ojo: { ...TELA.robot.ojo, alza: 0 }, ceja: { ...TELA.robot.ceja, y: papel ? 0.074 : 0.078 }, boca: { alza: 0 }, rubor: { alza: 0 } }, { rubor: '#f5a08c', principal2: '#86dcc6' });
  return r; };
export const REPARTO = { tela: TELA, semillas: otra(false), papel: otra(true) };
