// Los objetos de la mano con cuerpo: los mismos nombres que en el dibujo (OBJETOS de personaje.js) y algunos más. Son para los
// personajes 3D nuevos (docs/PLAN-PERSONAJES.md, F5): hoy no los usa nadie. Cada uno tiene su agarre en el origen, +Y hacia arriba
// (o hacia la punta) y +Z hacia delante. `tipo` dice cómo se lleva:
//   largo    por el mango: sigue al puño (espada, antorcha…)      derecho  siempre de pie (taza, vela…)
//   cuelga   del asa, a plomo (cubo, maletín…)                    plano    de cara a quien lo mira (libro, teléfono…)
// `base`: cuánto queda por debajo del agarre, para apoyarlo en una mesa o en el suelo.
import { Pieza } from './ayudas.js';
import { tono } from './util.js';

const MADERA = '#8a5a2b', METAL = '#cfd8e2', ORO = '#f4c430';
const caja = (p, tam, en, color, mas = {}) => p.caja({ tam, en, color, centro: true, ...mas });
const cil = (p, radio, alto, en, color, mas = {}) => p.cilindro({ radio, alto, en, color, centro: true, lados: 20, ...mas });
const bola = (p, radio, en, color, mas = {}) => p.esfera({ radio, en, color, ...mas });
const aro = (p, puntos, radio, color) => p.tubo({ puntos, radio, lados: 8, color });

export const OBJ3D = {
  espada: ['largo', METAL, 0.12, (p, c) => { caja(p, [0.045, 0.74, 0.012], [0, 0.46, 0], c); caja(p, [0.028, 0.06, 0.011], [0, 0.85, 0], c, { gira: [0, 0, 45] }); caja(p, [0.2, 0.03, 0.035], [0, 0.08, 0], ORO); cil(p, 0.016, 0.17, [0, 0, 0], '#5b3420'); bola(p, 0.026, [0, -0.1, 0], ORO); }],
  lanza: ['largo', MADERA, 0.9, (p, c) => { cil(p, 0.017, 1.9, [0, 0.05, 0], c); p.cilindro({ radio: 0.045, radio2: 0.001, alto: 0.2, en: [0, 1, 0], color: METAL, lados: 8 }); }],
  escudo: ['plano', '#b5352d', 0.3, (p, c) => { cil(p, 0.32, 0.05, [0, 0, 0.05], c, { gira: [90, 0, 0], lados: 32 }); cil(p, 0.34, 0.03, [0, 0, 0.045], METAL, { gira: [90, 0, 0], lados: 32 }); bola(p, 0.08, [0, 0, 0.07], ORO); }],
  antorcha: ['largo', MADERA, 0.2, (p, c) => { cil(p, 0.02, 0.5, [0, 0.08, 0], c); cil(p, 0.04, 0.1, [0, 0.36, 0], '#4a3a30'); p.esfera({ radio: 0.055, en: [0, 0.45, 0], escala: [1, 1.5, 1], emite: '#ffb040', fuerza: 1.6 }); p.esfera({ radio: 0.03, en: [0, 0.54, 0], escala: [1, 1.8, 1], emite: '#ffe28a', fuerza: 2 }); }],
  bandera: ['largo', '#c0392b', 0.5, (p, c) => { cil(p, 0.016, 1.7, [0, 0.35, 0], MADERA); for (let i = 0; i < 6; i++) caja(p, [0.105, 0.42, 0.008], [0.06 + i * 0.1, 0.95, 0.025 * Math.sin(i * 1.3)], c, { gira: [0, -18 * Math.cos(i * 1.3), 0], funde: i > 0 }); }],
  martillo: ['largo', '#8c96a3', 0.12, (p, c) => { cil(p, 0.017, 0.36, [0, 0.07, 0], MADERA); caja(p, [0.15, 0.055, 0.055], [0, 0.26, 0], c); }],
  llave: ['largo', '#f1c232', 0.05, (p, c) => { cil(p, 0.009, 0.14, [0, 0.07, 0], c); aro(p, [...Array(9)].map((_, i) => [0.032 * Math.cos(i * Math.PI / 4), -0.02 + 0.032 * Math.sin(i * Math.PI / 4), 0]), 0.008, c); caja(p, [0.04, 0.014, 0.01], [0.022, 0.13, 0], c); caja(p, [0.03, 0.014, 0.01], [0.018, 0.105, 0], c); }],
  lupa: ['largo', '#6b4a2f', 0.08, (p, c) => { cil(p, 0.014, 0.14, [0, 0, 0], c); aro(p, [...Array(17)].map((_, i) => [0.062 * Math.cos(i * Math.PI / 8), 0.135 + 0.062 * Math.sin(i * Math.PI / 8), 0]), 0.009, METAL); p.cristal({ tam: [0.1, 0.1], en: [0, 0.135, 0], opacidad: 0.35 }); }],
  paraguas: ['largo', '#2e6fb5', 0.3, (p, c) => { cil(p, 0.011, 0.95, [0, 0.3, 0], '#3a3340'); p.cilindro({ radio: 0.55, radio2: 0.02, alto: 0.22, en: [0, 0.62, 0], color: c, lados: 10 }); }],
  taza: ['derecho', '#f4f1ea', 0.055, (p, c) => { cil(p, 0.042, 0.1, [0, 0, 0.045], c, { lados: 28 }); cil(p, 0.036, 0.004, [0, 0.0505, 0.045], '#5a3522', { lados: 28 }); aro(p, [[0, 0.03, 0.006], [0, 0.03, -0.022], [0, -0.005, -0.03], [0, -0.03, -0.018], [0, -0.032, 0.006]], 0.007, c); }],
  vaso: ['derecho', '#e2574c', 0.07, (p, c) => { p.cilindro({ radio: 0.032, radio2: 0.042, alto: 0.13, en: [0, -0.065, 0.035], color: c, lados: 24 }); cil(p, 0.044, 0.012, [0, 0.07, 0.035], '#ffffff'); cil(p, 0.004, 0.09, [0.012, 0.11, 0.035], '#ffffff'); }],
  manzana: ['derecho', '#d23b34', 0.035, (p, c) => { bola(p, 0.045, [0, 0, 0.045], c, { escala: [1, 0.92, 1] }); cil(p, 0.004, 0.03, [0, 0.05, 0.045], '#5b3a20'); }],
  pelota: ['derecho', '#e8503a', 0.045, (p, c) => { bola(p, 0.055, [0, 0, 0.05], c); cil(p, 0.0558, 0.014, [0, 0, 0.05], '#ffffff', { lados: 32 }); }],
  hueso: ['derecho', '#f6eeda', 0.02, (p, c) => { cil(p, 0.014, 0.12, [0, 0, 0.03], c, { gira: [0, 0, 90] }); for (const x of [-0.065, 0.065]) for (const y of [-0.014, 0.014]) bola(p, 0.02, [x, y, 0.03], c); }],
  moneda: ['plano', ORO, 0.04, (p, c) => { cil(p, 0.045, 0.01, [0, 0.03, 0.01], c, { gira: [90, 0, 0], lados: 28 }); cil(p, 0.034, 0.013, [0, 0.03, 0.01], tono(c, 1.12), { gira: [90, 0, 0], lados: 28 }); }],
  billete: ['plano', '#7cc47a', 0.03, (p, c) => { caja(p, [0.17, 0.08, 0.003], [0, 0.04, 0.01], c); cil(p, 0.024, 0.005, [0, 0.04, 0.01], tono(c, 0.8), { gira: [90, 0, 0] }); }],
  boleto: ['plano', '#fff1c9', 0.03, (p, c) => { caja(p, [0.17, 0.08, 0.003], [0, 0.04, 0.01], c); caja(p, [0.1, 0.012, 0.005], [0, 0.055, 0.01], '#d24a3a'); caja(p, [0.13, 0.008, 0.005], [0, 0.03, 0.01], '#8a7a5a'); }],
  telefono: ['plano', '#2b2633', 0.05, (p, c) => { caja(p, [0.078, 0.158, 0.011], [0, 0.05, 0.02], c); p.pantalla({ en: [0, 0.05, 0.0135], gira: [0, 180, 0], tam: [0.068, 0.142], fuerza: 0.9, tipo: 'app' }); }],
  portatil: ['plano', '#b9c2cc', 0.02, (p, c) => { caja(p, [0.32, 0.018, 0.22], [0, 0, 0.1], c); caja(p, [0.32, 0.21, 0.012], [0, 0.105, 0.215], c, { gira: [14, 0, 0] }); }],
  libro: ['plano', '#9b2f3a', 0.06, (p, c) => { caja(p, [0.16, 0.22, 0.008], [0, 0.07, 0.036], c); caja(p, [0.16, 0.22, 0.008], [0, 0.07, 0.004], c); caja(p, [0.012, 0.22, 0.04], [-0.078, 0.07, 0.02], tono(c, 0.85)); caja(p, [0.148, 0.205, 0.026], [0.002, 0.07, 0.02], '#f4ecd8'); }],
  pergamino: ['plano', '#f0deb0', 0.1, (p, c) => { caja(p, [0.2, 0.26, 0.004], [0, 0.05, 0.015], c); for (const y of [-0.085, 0.185]) cil(p, 0.014, 0.24, [0, y, 0.015], tono(c, 0.85), { gira: [0, 0, 90] }); }],
  megafono: ['derecho', '#e74c3c', 0.08, (p, c) => { p.cilindro({ radio: 0.09, radio2: 0.028, alto: 0.22, en: [0, 0.06, 0.18], gira: [-90, 0, 0], color: c, lados: 24 }); cil(p, 0.014, 0.1, [0, 0, 0.02], '#ffffff'); }],
  saco: ['cuelga', '#c8a165', 0.42, (p, c) => { bola(p, 0.16, [0, -0.24, 0], c, { escala: [1, 1.15, 0.95] }); cil(p, 0.045, 0.09, [0, -0.05, 0], c); cil(p, 0.05, 0.02, [0, -0.075, 0], '#7a4e2d'); }],
  maletin: ['cuelga', '#7a4e2d', 0.36, (p, c) => { caja(p, [0.09, 0.28, 0.4], [0, -0.2, 0], c); caja(p, [0.094, 0.02, 0.404], [0, -0.13, 0], tono(c, 0.7)); aro(p, [[0, -0.06, -0.07], [0, -0.005, -0.055], [0, -0.005, 0.055], [0, -0.06, 0.07]], 0.011, tono(c, 0.6)); for (const z of [-0.11, 0.11]) caja(p, [0.1, 0.04, 0.03], [0, -0.13, z], ORO); }],
  cubo: ['cuelga', '#9aa7b4', 0.44, (p, c) => { p.cilindro({ radio: 0.105, radio2: 0.14, alto: 0.25, en: [0, -0.43, 0], color: c, lados: 24 }); aro(p, [...Array(9)].map((_, i) => [0, -0.18 + 0.18 * Math.sin(i * Math.PI / 8), 0.138 * Math.cos(i * Math.PI / 8)]), 0.006, '#4a5260'); }],
  bolsa: ['cuelga', '#c9955a', 0.42, (p, c) => { caja(p, [0.14, 0.32, 0.26], [0, -0.26, 0], c); for (const x of [-0.05, 0.05]) aro(p, [[x, -0.1, -0.06], [x * 0.3, -0.005, -0.03], [x * 0.3, -0.005, 0.03], [x, -0.1, 0.06]], 0.006, tono(c, 0.7)); }],
};
/** Lo que se sabe de un objeto: { tipo, base } o null. */
export const objeto3d = (n) => (OBJ3D[n] ? { tipo: OBJ3D[n][0], base: OBJ3D[n][2] } : null);
/** El objeto, como grupo de three. */
export function creaObjeto(nombre, color = null) {
  const o = OBJ3D[nombre]; if (!o) throw new Error(`objeto desconocido: «${nombre}». Los que hay: ${Object.keys(OBJ3D).join(', ')}`);
  const p = new Pieza('objeto:' + nombre); o[3](p, color || o[1]); return p.fin();
}
