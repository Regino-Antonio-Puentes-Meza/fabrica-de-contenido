// Kit · el pueblo paisa: las piezas con que se levanta una calle o una plaza como las de Jardín y Jericó (Antioquia). Fachadas de colores con su
// zócalo, puertas y ventanas de madera con bolillos, balcones con matas, tejados de teja de barro, la iglesia, los árboles podados, la fuente y el
// kiosco. Cada parte es una pieza suelta (una puerta, un balcón) y la casa entera las junta: se cambia de color con `combo` o pieza a pieza.
// Inspiradas en esa arquitectura; ninguna copia un edificio de verdad. Hechas desde cero (origenes.json) y pensadas para fieltro y liso.
// Las fachadas miran a +Z y se apoyan en y = 0, como todo el kit.
import { BufferGeometry, Float32BufferAttribute, IcosahedronGeometry, LatheGeometry, Vector2 } from '../src/tres.js';
import { Pieza } from '../src/ayudas.js';
import { registrar, hacer } from '../src/registro.js';
import { decorado } from '../src/decorado.js';
import { bulto, hojasEn, puntadas } from '../src/telas.js';
import { tex } from '../src/pintura.js';
import { tono, mezclaColor, azar } from '../src/util.js';

const M = 'pueblo', G = Math.PI / 180, HILO = '#fff0cf', HOJA = '#4f9f43', BARRO = '#c9603a', PIEDRA = '#cdbfae';
const puntada = (p, puntos, o = {}) => { if (decorado() === 'fieltro') p.malla(puntadas(puntos, o), { color: o.color || HILO, sombra: false, tinta: false }); };

/** Los colores de una casa: pared, zócalo, madera (puertas, ventanas y balcón) y el segundo color de la madera (marcos, bolillos y tallas). */
export const COMBOS = {
  azul: ['#3f93d8', '#1f4f9c', '#ffc53a', '#fff3dc'], amarillo: ['#ffcf4d', '#d4472f', '#2b78bf', '#fff3dc'], verde: ['#57b56a', '#1c6f4a', '#f0852e', '#fff3dc'],
  rojo: ['#e2574a', '#8f2636', '#2a9f97', '#ffe2a0'], ocre: ['#e5a24a', '#8a4526', '#2b7d5e', '#ffe9c2'], blanco: ['#fdf3df', '#2f74c0', '#2f74c0', '#ffc53a'],
  blanco_rojo: ['#fdf3df', '#d4432f', '#d4432f', '#ffc53a'], blanco_verde: ['#fdf3df', '#1f8a5b', '#1f8a5b', '#f0852e'], rosa: ['#f8bdb2', '#b93560', '#2a9f97', '#fff3dc'], menta: ['#bfe8d2', '#16837a', '#e2574a', '#fff3dc'], lila: ['#cdbbee', '#6a48a8', '#ffb43c', '#fff3dc'],
};
const ORDEN = ['azul', 'blanco_rojo', 'amarillo', 'verde', 'blanco', 'rojo', 'menta', 'ocre', 'rosa', 'blanco_verde', 'lila'];
/** Lo que diga `combo`, con lo que se pida suelto por encima. */
function colores(o) {
  const c = COMBOS[o.combo || 'azul']; if (!c) throw new Error(`combo desconocido: «${o.combo}» (${Object.keys(COMBOS).join(', ')})`);
  return { pared: o.color || c[0], zocalo: o.zocalo || c[1], madera: o.madera || c[2], marco: o.marco || c[3], luces: o.luces };
}
const OP_COLOR = { combo: 'azul', color: null, zocalo: null, madera: null, marco: null };

// ---------------------------------------------------------------------------------------------------------------------
// Formas
// ---------------------------------------------------------------------------------------------------------------------
function malla3(pos, idx) { const g = new BufferGeometry(); g.setAttribute('position', new Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new Float32BufferAttribute(new Array((pos.length / 3) * 2).fill(0), 2)); g.setIndex(idx); g.computeVertexNormals(); return g; }
/** Un bolillo: el palo torneado de rejas y barandas. */
const bolillo = (p, x, y, z, alto, radio, color) => p.malla(new LatheGeometry([[0.62, 0], [0.62, 0.07], [0.36, 0.13], [0.58, 0.24], [1, 0.38], [0.62, 0.52], [0.36, 0.64], [0.7, 0.74], [0.4, 0.84], [0.62, 0.93], [0.62, 1]].map(([r, h]) => new Vector2(r * radio, h * alto)), 9), { en: [x, y, z], color });
/** Una talla: el remate ondulado que corona puertas y ventanas. */
function talla(p, x, y, z, ancho, alto, color) {
  const n = 5, f = [[-ancho / 2, 0], [ancho / 2, 0]];
  for (let i = n - 1; i >= 0; i--) { const cx = -ancho / 2 + (ancho * (i + 0.5)) / n, q = ancho / n / 2, h = alto * [0.45, 0.72, 1, 0.72, 0.45][i] - q * 0.6; for (let k = 0; k <= 6; k++) { const a = (k / 6) * Math.PI; f.push([cx + Math.cos(a) * q * 0.999, Math.max(0.01, h + Math.sin(a) * q * 0.6)]); } }
  p.extrusion({ forma: f, fondo: 0.09, en: [x, y, z], color });
}
/** Las tejas de barro de un faldón de `An` × `L`, tumbado en XZ (baja hacia +Z), en tres tonos: medias cañas que se pisan. */
function tejas(An, L, r, paso = 0.34) {
  const cols = Math.max(3, Math.round(An / paso)), filas = Math.max(2, Math.round(L / 0.55)), ac = An / cols, af = L / filas, N = 6, por = [[], [], []].map(() => ({ pos: [], idx: [] }));
  for (let c = 0; c < cols; c++) for (let f = 0; f < filas; f++) {
    const { pos, idx } = por[Math.floor(r() * 3)], k = pos.length / 3, x = -An / 2 + ac * (c + 0.5) + r.entre(-0.012, 0.012), z0 = -L / 2 + af * f - 0.04, z1 = z0 + af * 1.16;
    for (const [z, q, y] of [[z0, 0.44, 0], [z1 - 0.03, 0.53, 0.05], [z1, 0.48, 0.045], [z1 - 0.01, 0.34, 0.03]]) for (let i = 0; i <= N; i++) { const a = (i / N) * Math.PI; pos.push(x - Math.cos(a) * ac * q, y + Math.sin(a) * ac * q * 0.86, z); }
    for (let j = 0; j < 3; j++) for (let i = 0; i < N; i++) { const a = k + j * (N + 1) + i, b = a + N + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); }
  }
  return por.filter((x) => x.idx.length).map((x) => malla3(x.pos, x.idx));
}
const tonosTeja = (t) => [t, tono(t, 0.87), mezclaColor(t, '#ffcf9a', 0.2)];
/** Un tejado a dos aguas: la cumbrera va por X y los faldones caen hacia ±Z, con el alero muy salido y sus canes de madera debajo. */
function tejado(p, r, { ancho, fondo, y, pendiente = 24, alero = 0.85, lado = 0.12, teja = BARRO, canes = '#8a5433' }) {
  const fi = pendiente * G, vuelo = fondo / 2 + alero, hr = (fondo / 2) * Math.tan(fi), L = vuelo / Math.cos(fi), An = ancho + lado * 2, ton = tonosTeja(teja);
  for (const s of [1, -1]) {
    const gira = [pendiente, s > 0 ? 0 : 180, 0], en = [0, y + hr - (vuelo / 2) * Math.tan(fi) + 0.09, (s * vuelo) / 2];
    p.caja({ tam: [An, 0.14, L], centro: true, en, gira, color: tono(teja, 0.62), canto: 0.05 });
    const enT = [en[0], en[1] + 0.07 * Math.cos(fi), en[2] + s * 0.07 * Math.sin(fi)];
    tejas(An, L, r).forEach((g, i) => p.malla(g, { en: enT, gira, color: ton[i] }));
  }
  const n = Math.max(3, Math.round(ancho / 0.62)), zc = fondo / 2 + alero * 0.46;      // los canes, solo por delante: detrás no se ven
  for (let i = 0; i < n; i++) p.caja({ tam: [0.13, 0.16, alero * 0.96], centro: true, en: [-ancho / 2 + (ancho * (i + 0.5)) / n, y + hr - zc * Math.tan(fi) - 0.075, zc], gira: [pendiente, 0, 0], color: canes, canto: 0.04 });
  p.tubo({ puntos: [[-An / 2, y + hr + 0.13, 0], [0, y + hr + 0.11, 0], [An / 2, y + hr + 0.13, 0]], radio: 0.17, lados: 12, color: tono(teja, 0.9) });
  return hr;
}
/** Una mata: follaje y flores. `cae`: cuánto cuelga (una buganvilia baja por la pared; un geranio, apenas). */
function mata(p, r, x, y, z, tam, flor, { cae = 0, hoja = HOJA } = {}) {
  const bolas = [[x, y + tam * 0.34, z, tam * 0.52], [x - tam * 0.42, y + tam * 0.24, z, tam * 0.38], [x + tam * 0.42, y + tam * 0.26, z, tam * 0.38]], pon = (bs, c, nh, nf) => {
    const b = bulto(bs, c), hs = [[], []]; p.malla(b.geo(4), { color: tono(hoja, 0.84) });
    for (let i = 0; i < nh; i++) { const a = i * 2.4 + r.entre(-0.3, 0.3), v = 0.9 - (i / nh) * 1.5, q = Math.sqrt(Math.max(0, 1 - v * v)); hs[i % 2].push({ dir: [Math.cos(a) * q, v, Math.sin(a) * q], largo: tam * r.entre(0.34, 0.46), ancho: tam * 0.26, giro: r.entre(-0.6, 0.6) }); }
    hs.forEach((h, i) => h.length && p.malla(hojasEn(b, h, tam * 0.05), { color: i ? hoja : mezclaColor(hoja, '#e8f58a', 0.2) }));
    for (let i = 0; i < nf; i++) {
      const a = i * 2.4 + 0.9 + r.entre(-0.3, 0.3), v = 0.86 - (i / nf) * 1.35, q = Math.sqrt(Math.max(0, 1 - v * v)), t = b.en([Math.cos(a) * q, v, Math.sin(a) * q]), s = tam * r.entre(0.085, 0.115), u = Math.hypot(t.n[0], t.n[2]) > 0.2 ? [-t.n[2], 0, t.n[0]] : [1, 0, 0], l = Math.hypot(...u), e1 = u.map((w) => w / l), e2 = [t.n[1] * e1[2] - t.n[2] * e1[1], t.n[2] * e1[0] - t.n[0] * e1[2], t.n[0] * e1[1] - t.n[1] * e1[0]], g0 = r() * 6.28;
      // una cabezuela: cuatro pétalos gordos alrededor y uno encima
      for (let j = 0; j < 5; j++) { const g = g0 + j * 1.571, q2 = j < 4 ? s * 0.78 : 0, sube = s * (j < 4 ? 0.35 : 0.85); p.malla(new IcosahedronGeometry(s * (j < 4 ? 0.74 : 0.62), 1), { en: t.p.map((w, k) => w + t.n[k] * sube + (e1[k] * Math.cos(g) + e2[k] * Math.sin(g)) * q2), color: j === 4 ? mezclaColor(flor, '#fff0e0', 0.4) : (i + j) % 3 ? flor : tono(flor, 0.9) }); }
    }
  };
  pon(bolas, [x, y + tam * 0.28, z], 12, cae ? 14 : 11);
  for (let k = 0, yy = y; k < Math.round(cae / (tam * 0.55)); k++) { yy -= tam * 0.5; const q = tam * (0.42 - k * 0.045), dx = x + Math.sin(k * 1.7 + x) * tam * 0.2; if (q < tam * 0.16) break; pon([[dx, yy, z + 0.02, q], [dx + q * 0.5, yy + q * 0.5, z, q * 0.7]], [dx, yy, z + 0.02], 5, 13); }
}
/** Un tiesto de barro con su labio; (x, y, z) es el centro de su base. */
const tiesto = (p, x, y, z, k, color = BARRO) => p.torno({ perfil: [[0.001, 0], [0.13, 0], [0.19, 0.24], [0.23, 0.25], [0.23, 0.32], [0.18, 0.33], [0.16, 0.28]].map(([a, b]) => [a * k, b * k]), en: [x, y, z], color });
const FLORES = ['#f0445f', '#ff7a3c', '#e8408f', '#ffc93c', '#fff4e0', '#c04fd0'];

// ---------------------------------------------------------------------------------------------------------------------
// Las partes de una fachada. Todas se ponen sobre la pared: `z` es su cara
// ---------------------------------------------------------------------------------------------------------------------
/** Puerta de dos hojas con tableros, montante calado, marco y talla. */
function puerta(p, x, y, z, a, h, c, { abierta = false, remate = true } = {}) {
  const oscuro = tono(c.madera, 0.62), hm = Math.min(0.42, h * 0.18), hh = h - hm - 0.07, claro = tono(c.madera, 1.1);
  for (const s of [-1, 1]) p.caja({ tam: [0.15, h, 0.17], en: [x + s * (a / 2 + 0.065), y, z + 0.05], color: c.marco, canto: 0.045 });
  p.caja({ tam: [a + 0.42, 0.18, 0.21], en: [x, y + h, z + 0.06], color: c.marco, canto: 0.05 }); p.caja({ tam: [a + 0.60, 0.085, 0.30], en: [x, y + h + 0.18, z + 0.09], color: c.madera, canto: 0.035 });
  if (remate) talla(p, x, y + h + 0.26, z + 0.06, a * 0.86, 0.26, c.marco);
  p.caja({ tam: [a, h, 0.05], en: [x, y, z + 0.005], color: abierta ? '#4a3348' : oscuro, canto: 0.01, ...(c.luces ? { emite: '#ffb450', fuerza: 0.5 } : {}) });
  p.caja({ tam: [a, 0.085, 0.13], en: [x, y + hh, z + 0.05], color: c.marco, canto: 0.03 });
  for (let i = 0, n = Math.max(4, Math.round(a / 0.17)); i < n; i++) bolillo(p, x - a / 2 + (a * (i + 0.5)) / n, y + hh + 0.07, z + 0.06, hm - 0.05, 0.042, c.marco);
  for (const s of [-1, 1]) {
    const w = a / 2 - 0.015, gira = abierta ? s * 62 : 0, px = (dx) => x + s * (a / 2 - 0.01) - s * (w / 2 - dx * s) * Math.cos(gira * G), zz = z + 0.06 + (abierta ? (w / 2) * Math.sin(62 * G) : 0);
    p.caja({ tam: [w, hh, 0.09], en: [px(0), y, zz], gira: [0, abierta ? s * 62 : 0, 0], color: c.madera, canto: 0.035 });
    if (abierta) continue;
    for (const [y0, t] of [[0.07, 0.25], [0.37, 0.33], [0.75, 0.20]]) { p.caja({ tam: [w - 0.17, hh * t, 0.05], en: [px(0), y + hh * y0, zz + 0.045], color: claro, canto: 0.024 }); p.caja({ tam: [w - 0.34, hh * t - 0.17, 0.05], en: [px(0), y + hh * y0 + 0.085, zz + 0.07], color: t > 0.3 ? c.marco : c.madera, canto: 0.024 }); }
    p.esfera({ radio: 0.045, en: [x + s * 0.075, y + hh * 0.5, zz + 0.09], color: '#e8b23a' });
  }
  if (y < 0.3) p.caja({ tam: [a + 0.5, 0.13, 0.42], en: [x, 0, z + 0.2], color: PIEDRA, canto: 0.05 });
}
/** Ventana con alféizar, postigos abiertos y la reja de bolillos, que sobresale de la pared. */
function ventana(p, x, y, z, a, h, c, { postigos = true, reja = true, remate = true } = {}) {
  for (const s of [-1, 1]) p.caja({ tam: [0.13, h, 0.15], en: [x + s * (a / 2 + 0.055), y, z + 0.045], color: c.marco, canto: 0.045 });
  p.caja({ tam: [a + 0.36, 0.16, 0.19], en: [x, y + h, z + 0.055], color: c.marco, canto: 0.05 }); p.caja({ tam: [a + 0.52, 0.08, 0.27], en: [x, y + h + 0.155, z + 0.08], color: c.madera, canto: 0.033 });
  p.caja({ tam: [a + 0.46, 0.13, 0.34], en: [x, y - 0.13, z + 0.13], color: c.madera, canto: 0.045 }); for (const s of [-1, 1]) p.caja({ tam: [0.13, 0.17, 0.2], en: [x + s * a * 0.36, y - 0.29, z + 0.08], color: c.marco, canto: 0.04 });
  if (remate) talla(p, x, y + h + 0.23, z + 0.055, a * 0.84, 0.22, c.marco);
  p.caja({ tam: [a, h, 0.05], en: [x, y, z + 0.005], canto: 0.01, ...(c.luces ? { color: '#ffd98a', emite: '#ffc45e', fuerza: 1.3 } : { color: '#3f6ea8' }) });
  p.caja({ tam: [0.07, h, 0.06], en: [x, y, z + 0.035], color: c.madera, canto: 0.02 }); p.caja({ tam: [a, 0.07, 0.06], en: [x, y + h * 0.64, z + 0.035], color: c.madera, canto: 0.02 });
  if (postigos) for (const s of [-1, 1]) { const w = a * 0.44, px = x + s * (a / 2 + 0.13 + w / 2); p.caja({ tam: [w, h, 0.07], en: [px, y, z + 0.035], color: c.madera, canto: 0.03 }); for (const q of [0.06, 0.53]) p.caja({ tam: [w - 0.14, h * 0.40, 0.05], en: [px, y + h * q, z + 0.065], color: tono(c.madera, 1.12), canto: 0.022 }); }
  if (reja) { const hr = h * 0.62, n = Math.max(4, Math.round(a / 0.155)); for (const q of [0, hr]) p.caja({ tam: [a + 0.14, 0.075, 0.11], en: [x, y + q, z + 0.2], color: c.madera, canto: 0.03 }); for (let i = 0; i < n; i++) bolillo(p, x - a / 2 + (a * (i + 0.5)) / n, y + 0.06, z + 0.2, hr - 0.05, 0.05, c.marco); }
}
/** Balcón volado: suelo sobre canes, baranda de bolillos y, con `postes`, pies derechos hasta el alero. */
function balcon(p, r, x, y, z, L, F, c, { postes = 0, flores = 0.75 } = {}) {
  const zf = z + F - 0.06, hb = 0.92, osc = tono(c.madera, 0.84);
  p.caja({ tam: [L, 0.13, F], en: [x, y - 0.13, z + F / 2], color: osc, canto: 0.045 }); p.caja({ tam: [L + 0.06, 0.19, 0.08], en: [x, y - 0.17, z + F], color: c.marco, canto: 0.035 });
  for (let i = 0, n = Math.max(2, Math.round(L / 0.95)); i < n; i++) { const cx = x - L / 2 + 0.14 + ((L - 0.28) * i) / (n - 1); p.caja({ tam: [0.14, 0.17, F * 0.92], en: [cx, y - 0.30, z + F * 0.46], color: c.madera, canto: 0.045 }); p.caja({ tam: [0.13, 0.20, F * 0.45], en: [cx, y - 0.47, z + F * 0.2], color: osc, canto: 0.05 }); }
  const tramo = (x0, z0, x1, z1) => {
    const l = Math.hypot(x1 - x0, z1 - z0), gira = (-Math.atan2(z1 - z0, x1 - x0) / G), cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, n = Math.max(2, Math.round(l / 0.2));
    p.caja({ tam: [l + 0.08, 0.09, 0.13], en: [cx, y + hb, cz], gira, color: c.madera, canto: 0.04 }); p.caja({ tam: [l, 0.07, 0.10], en: [cx, y + 0.10, cz], gira, color: c.madera, canto: 0.03 });
    for (let i = 0; i < n; i++) { const k = (i + 0.5) / n; bolillo(p, x0 + (x1 - x0) * k, y + 0.16, z0 + (z1 - z0) * k, hb - 0.16, 0.058, c.marco); }
  };
  const e = L / 2 - 0.06; tramo(x - e, zf, x + e, zf); tramo(x - e, z + 0.04, x - e, zf); tramo(x + e, z + 0.04, x + e, zf);
  const np = Math.max(2, Math.round(L / 1.9) + 1);
  for (let i = 0; i < np; i++) { const cx = x - e + (2 * e * i) / (np - 1); p.caja({ tam: [0.13, postes || hb + 0.16, 0.13], en: [cx, y, zf], color: c.madera, canto: 0.045 }); if (postes) { p.caja({ tam: [0.24, 0.12, 0.2], en: [cx, y + postes - 0.12, zf], color: c.marco, canto: 0.04 }); p.caja({ tam: [0.19, 0.1, 0.19], en: [cx, y + hb + 0.07, zf], color: c.marco, canto: 0.04 }); } else p.esfera({ radio: 0.085, en: [cx, y + hb + 0.22, zf], color: c.marco }); }
  if (flores) for (let i = 0, n = Math.max(1, Math.round(L / 1.05)), f = r.entero(0, 5); i < n; i++) {
    if (r() > flores) continue;
    const cx = x - L / 2 + (L * (i + 0.5)) / n, buga = r() < 0.3; tiesto(p, cx, y + 0.50, zf + 0.22, 0.95); p.caja({ tam: [0.34, 0.05, 0.28], en: [cx, y + 0.47, zf + 0.16], color: c.madera, canto: 0.02 }); mata(p, r, cx, y + 0.76, zf + 0.24, 0.5, buga ? '#d8369a' : FLORES[(f + i) % 3], { cae: buga ? 0.75 : 0 });
  }
}

/** La pared de una casa con todo lo suyo: zócalo, pilastras, huecos y balcón. Devuelve nada: lo mete en `p`, con la cara de la pared en `z`. */
function fachada(p, r, z, o, c) {
  const W = o.ancho, h1 = o.alto, pisos = o.pisos > 1 ? 2 : 1, vanos = Math.max(1, o.vanos || Math.round(W / 2.05)), av = (W - 0.3) / vanos, cx = (i) => -W / 2 + 0.15 + av * (i + 0.5), zo = 0.92;
  const iP = o.puerta ?? r.entero(0, vanos - 1), ap = Math.min(1.2, av - 0.55), an = Math.min(0.95, av - 0.85), cabe = av > an * 1.9 + 0.3, H = h1 * pisos;
  // el zócalo se parte en las puertas; con su moldura encima
  const pts = [-W / 2]; for (let i = 0; i < vanos; i++) if (i === iP) pts.push(cx(i) - ap / 2 - 0.1, cx(i) + ap / 2 + 0.1); pts.push(W / 2);
  for (let i = 0; i < pts.length; i += 2) { const l = pts[i + 1] - pts[i], m = (pts[i] + pts[i + 1]) / 2; if (l < 0.06) continue; p.caja({ tam: [l, zo, 0.10], en: [m, 0, z + 0.02], color: c.zocalo, canto: 0.035 }); p.caja({ tam: [l, 0.085, 0.14], en: [m, zo - 0.02, z + 0.03], color: c.marco, canto: 0.035 }); puntada(p, [[pts[i] + 0.06, zo - 0.14, z + 0.072], [pts[i + 1] - 0.06, zo - 0.14, z + 0.072]], { paso: 0.17, largo: 0.09 }); }
  for (const s of [-1, 1]) { p.caja({ tam: [0.24, H - zo - 0.05, 0.08], en: [s * (W / 2 - 0.12), zo + 0.05, z + 0.02], color: c.marco, canto: 0.03 }); puntada(p, [[s * (W / 2 - 0.12), zo + 0.2, z + 0.062], [s * (W / 2 - 0.12), H - 0.3, z + 0.062]], { paso: 0.17, largo: 0.09, color: c.zocalo }); }
  p.caja({ tam: [W, 0.16, 0.13], en: [0, H - 0.18, z + 0.03], color: c.marco, canto: 0.05 });
  for (let i = 0; i < vanos; i++) {
    if (i === iP) puerta(p, cx(i), 0, z, ap, Math.min(2.35, h1 - 0.72), c, { abierta: !!o.abierta });
    else { const hv = h1 - 1.95; ventana(p, cx(i), 1.14, z, an, Math.min(1.35, hv + 0.15), c, { postigos: cabe }); if (o.flores && pisos < 2 && r() < 0.6) { tiesto(p, cx(i), 1.16, z + 0.37, 0.8); mata(p, r, cx(i), 1.38, z + 0.38, 0.46, FLORES[r.entero(0, 2)], { cae: r() < 0.3 ? 0.5 : 0 }); } }
  }
  if (pisos < 2) return;
  const F = o.balcon === 'corrido' ? 0.95 : 0.72;
  if (o.balcon !== 'corrido') p.caja({ tam: [W, 0.13, 0.12], en: [0, h1 - 0.02, z + 0.03], color: c.marco, canto: 0.045 });
  for (let i = 0; i < vanos; i++) {
    const conPuerta = o.balcon && (o.balcon === 'corrido' || i % 2 === iP % 2);
    if (conPuerta) puerta(p, cx(i), h1 + 0.02, z, Math.min(1.05, ap), h1 - 0.82, c, { remate: false }); else ventana(p, cx(i), h1 + 0.95, z, an, h1 - 1.75, c, { postigos: cabe, remate: false });
    if (o.balcon === 'sueltos' && conPuerta) balcon(p, r, cx(i), h1 + 0.02, z, Math.min(av - 0.1, 1.9), F, c, { flores: o.flores ? 0.9 : 0 });
  }
  if (o.balcon === 'corrido') balcon(p, r, 0, h1 + 0.02, z, W - 0.06, F, c, { postes: h1 - 0.2, flores: o.flores ? 0.72 : 0 });
}

// ---------------------------------------------------------------------------------------------------------------------
// Las piezas
// ---------------------------------------------------------------------------------------------------------------------
registrar('casa_paisa', { mundo: M, desc: 'Casa de pueblo antioqueño (fachada a +Z, `ancho` 6 × `fondo` 5 m, pisos de `alto` 3,1): pared de color, zócalo, puerta de dos hojas, ventanas con bolillos, balcón con matas y tejado de teja con mucho alero. `combo`: "azul", "amarillo", "verde", "rojo", "ocre", "blanco", "blanco_rojo", "blanco_verde", "rosa", "menta" o "lila"; `color`, `zocalo`, `madera` y `marco` cambian uno solo. `pisos`: 1 o 2. `balcon`: "corrido", "sueltos" o false. `puerta`: en qué vano va (0, 1…). `luces: true` enciende las ventanas. Se pegan una a otra por los lados.',
  op: { ...OP_COLOR, ancho: 6, fondo: 5, alto: 3.1, pisos: 2, balcon: 'corrido', flores: true, vanos: null, puerta: null, abierta: false, teja: BARRO, luces: false, semilla: 1 } }, (o) => {
  const p = new Pieza('casa_paisa', { tinta: 'edificio' }), r = azar(o.semilla + 31), c = colores(o), H = o.alto * (o.pisos > 1 ? 2 : 1), W = o.ancho, D = o.fondo, pendiente = 24, hr = (D / 2) * Math.tan(pendiente * G);
  p.extrusion({ forma: [[-D / 2, 0], [D / 2, 0], [D / 2, H], [0, H + hr], [-D / 2, H]], fondo: W, gira: 90, color: c.pared });      // muro y hastial de una pieza: en dos, el sol marcaba la junta
  for (const s of [-1, 1]) p.caja({ tam: [0.06, 0.92, D], en: [s * (W / 2 + 0.01), 0, 0], color: c.zocalo, canto: 0.02 });
  fachada(p, r, D / 2, o, c);
  tejado(p, r, { ancho: W, fondo: D, y: H, pendiente, alero: o.pisos > 1 && o.balcon === 'corrido' ? 1.25 : 0.9, teja: o.teja, canes: c.madera });
  return p.fin();
});

registrar('hilera_casas', { mundo: M, desc: 'Una cuadra: `n` casas paisas pegadas a lo largo de X (fachadas a +Z), cada una de un color, con pisos, anchos y balcones distintos según `semilla`. `combos`: la lista de colores, en orden; `pisos`: 1, 2 o null (mezclados). `anden: true` le pone la acera delante. El centro de la cuadra queda en `en`.',
  op: { n: 4, combos: null, pisos: null, fondo: 5, flores: true, anden: true, luces: false, semilla: 1 } }, (o) => {
  const p = new Pieza('hilera_casas'), r = azar(o.semilla + 7), de = r.entero(0, ORDEN.length - 1), casas = Array.from({ length: o.n }, (_, i) => ({ ancho: r.elige([4.4, 5.2, 6.2]), pisos: o.pisos || (i % 3 === r.entero(0, 2) ? 1 : 2), combo: o.combos ? o.combos[i % o.combos.length] : ORDEN[(de + i) % ORDEN.length], balcon: r() < 0.68 ? 'corrido' : 'sueltos', alto: r.entre(2.95, 3.25) })), L = casas.reduce((s, x) => s + x.ancho, 0);
  let x = -L / 2; casas.forEach((q, i) => { p.pon(hacer('casa_paisa', { ...q, fondo: o.fondo, flores: o.flores, luces: o.luces, semilla: o.semilla * 13 + i }), { en: [x + q.ancho / 2, 0, 0] }); x += q.ancho; });
  if (o.anden) p.pon(hacer('anden', { largo: L, ancho: 1.3 }), { en: [0, 0, o.fondo / 2 + 0.65] });
  return p.fin();
});

registrar('fachada_paisa', { mundo: M, desc: 'Solo la cara de una casa paisa (a +Z), sin tejado ni fondo: para forrar un muro o un interior que da a la calle. Las opciones de `casa_paisa`.',
  op: { ...OP_COLOR, ancho: 6, alto: 3.1, pisos: 1, balcon: 'corrido', flores: true, vanos: null, puerta: null, abierta: false, luces: false, semilla: 1 } }, (o) => {
  const p = new Pieza('fachada_paisa', { tinta: 'edificio' }), c = colores(o); p.caja({ tam: [o.ancho, o.alto * (o.pisos > 1 ? 2 : 1), 0.24], en: [0, 0, -0.12], color: c.pared, canto: 0.05 });
  fachada(p, azar(o.semilla + 31), 0, o, c); return p.fin();
});
registrar('puerta_paisa', { mundo: M, desc: 'Puerta de madera de dos hojas con tableros, montante de bolillos, marco y talla (`ancho` 1,2 × `alto` 2,35 m). Se pega a una pared: su plano es z = 0. `abierta: true` abre las hojas.', op: { ...OP_COLOR, ancho: 1.2, alto: 2.35, abierta: false } },
  (o) => { const p = new Pieza('puerta_paisa'); puerta(p, 0, 0, 0, o.ancho, o.alto, colores(o), { abierta: o.abierta }); return p.fin(); });
registrar('ventana_paisa', { mundo: M, desc: 'Ventana de madera con postigos abiertos, talla y reja de bolillos (`ancho` 0,95 × `alto` 1,35 m; el origen es su alféizar). Se pega a una pared: su plano es z = 0.', op: { ...OP_COLOR, ancho: 0.95, alto: 1.35, postigos: true, reja: true, luces: false } },
  (o) => { const p = new Pieza('ventana_paisa'); ventana(p, 0, 0, 0, o.ancho, o.alto, colores(o), o); return p.fin(); });
registrar('balcon_paisa', { mundo: M, desc: 'Balcón de madera con baranda de bolillos y matas colgadas (`largo` 3 × `fondo` 0,9 m). El origen es su suelo, en la pared (z = 0). `postes`: lo que suben los pies derechos hasta el alero (0 = sin ellos). `flores`: de 0 a 1, cuántas matas.', op: { ...OP_COLOR, largo: 3, fondo: 0.9, postes: 0, flores: 0.8, semilla: 1 } },
  (o) => { const p = new Pieza('balcon_paisa'); balcon(p, azar(o.semilla), 0, 0, 0, o.largo, o.fondo, colores(o), { postes: o.postes, flores: o.flores }); return p.fin(); });
registrar('tejado_paisa', { mundo: M, desc: 'Tejado de teja de barro a dos aguas, con la cumbrera a lo largo de X y el alero salido, sobre canes de madera. El origen es lo alto del muro. Cubre `ancho` × `fondo`.', op: { ancho: 6, fondo: 5, alero: 0.9, pendiente: 24, teja: BARRO, madera: '#8a5433', semilla: 1 } },
  (o) => { const p = new Pieza('tejado_paisa', { tinta: 'edificio' }); tejado(p, azar(o.semilla), { ancho: o.ancho, fondo: o.fondo, y: 0, alero: o.alero, pendiente: o.pendiente, teja: o.teja, canes: o.madera }); return p.fin(); });

registrar('iglesia_paisa', { mundo: M, desc: 'Iglesia de pueblo, colonial: fachada clara de 12,6 m (a +Z) con dos torres de campanario y cúpula (17 m hasta la cruz), portada en arco, rosetón, reloj y gradas. `fondo`: lo que mide la nave hacia atrás. `adorno`: pilastras y cornisas; `cupula`: las cúpulas. `luces: true` enciende el rosetón y los campanarios.',
  op: { color: '#fff6e4', adorno: '#e9a93f', zocalo: '#b5523a', cupula: '#c9603a', puerta: '#2b7d5e', fondo: 12, luces: false, semilla: 1 } }, (o) => {
  const p = new Pieza('iglesia_paisa', { tinta: 'edificio' }), r = azar(o.semilla), A = o.adorno, N = 6.6, T = 3.0, xt = N / 2 + T / 2, HN = 8.2, HT = 9.4, z = 0;
  const arco = (q, h, n = 12) => { const l = [[-q, 0], [q, 0], [q, h - q]]; for (let k = 1; k < n; k++) l.push([q * Math.cos((k / n) * Math.PI), h - q + q * Math.sin((k / n) * Math.PI)]); return [...l, [-q, h - q]]; };
  const hueco = o.luces ? { color: '#ffd98a', emite: '#ffc45e', fuerza: 1.2 } : { color: '#43527e' };
  // la nave y su tejado (la cumbrera va hacia el fondo)
  p.caja({ tam: [N + 2.6, HN - 1.4, o.fondo], en: [0, 0, -o.fondo / 2 - 0.6], color: o.color, canto: 0.09 });
  { const q = new Pieza('nave', { tinta: 'edificio' }); tejado(q, r, { ancho: o.fondo, fondo: N + 2.6, y: 0, alero: 0.5, teja: BARRO, canes: '#8a5433' }); p.pon(q.fin(), { en: [0, HN - 1.4, -o.fondo / 2 - 0.5], gira: 90 }); }
  p.caja({ tam: [N + 0.2, HN, 1.2], en: [0, 0, z - 0.6], color: o.color, canto: 0.07 });
  // el frontón: hombros curvos y remate de medio punto
  const fr = [[-N / 2, 0], [N / 2, 0], [N / 2, 0.55]]; for (let i = 0; i <= 8; i++) { const a = (i / 8) * Math.PI / 2; fr.push([N / 2 - 1.75 * Math.sin(a), 0.55 + 1.35 * (1 - Math.cos(a))]); } for (let i = 1; i < 12; i++) { const a = (i / 12) * Math.PI; fr.push([1.45 * Math.cos(a), 1.95 + 1.15 * Math.sin(a)]); } for (let i = 8; i >= 0; i--) { const a = (i / 8) * Math.PI / 2; fr.push([-N / 2 + 1.75 * Math.sin(a), 0.55 + 1.35 * (1 - Math.cos(a))]); }
  p.extrusion({ forma: fr.map(([x, y]) => [x * 1.03, y * 1.06]), fondo: 0.62, en: [0, HN, z - 0.34], color: A }); p.extrusion({ forma: fr.map(([x, y]) => [x * 0.95, y * 0.93]), fondo: 0.74, en: [0, HN, z - 0.32], color: o.color });
  const cruz = (x, y, zc, k) => { p.caja({ tam: [0.13 * k, 1.15 * k, 0.13 * k], en: [x, y, zc], color: '#ffc93c', canto: 0.04 }); p.caja({ tam: [0.68 * k, 0.13 * k, 0.13 * k], en: [x, y + 0.68 * k, zc], color: '#ffc93c', canto: 0.04 }); };
  p.esfera({ radio: 0.26, en: [0, HN + 3.42, z - 0.34], color: A }); cruz(0, HN + 3.55, z - 0.34, 1);
  // el reloj, en el frontón
  p.cilindro({ radio: 0.74, alto: 0.12, centro: true, en: [0, HN + 1.55, z + 0.08], gira: [90, 0, 0], color: A, lados: 32 }); p.cilindro({ radio: 0.58, alto: 0.14, centro: true, en: [0, HN + 1.55, z + 0.1], gira: [90, 0, 0], color: '#fffaf0', lados: 32 });
  for (let i = 0; i < 12; i++) p.caja({ tam: [0.05, i % 3 ? 0.08 : 0.14, 0.04], centro: true, en: [Math.sin(i * 30 * G) * 0.47, HN + 1.55 + Math.cos(i * 30 * G) * 0.47, z + 0.18], gira: [0, 0, -i * 30], color: '#4a3348' });
  p.caja({ tam: [0.07, 0.3, 0.05], en: [0, HN + 1.55, z + 0.2], gira: [0, 0, 60], color: '#4a3348', canto: 0.02 }); p.caja({ tam: [0.055, 0.42, 0.05], en: [0, HN + 1.55, z + 0.21], gira: [0, 0, -60], color: '#4a3348', canto: 0.02 });
  // cornisas y pilastras de la nave
  for (const [y, h, v] of [[4.9, 0.24, 0.16], [HN - 0.12, 0.30, 0.24]]) { p.caja({ tam: [N, h, 0.2 + v], en: [0, y, z + v / 2], color: A, canto: 0.07 }); p.caja({ tam: [N, 0.1, 0.1 + v], en: [0, y - 0.15, z + v / 2 - 0.05], color: o.color, canto: 0.03 }); }
  const pilastra = (x, y0, y1, zz, w = 0.46) => { p.caja({ tam: [w, y1 - y0, 0.2], en: [x, y0, zz + 0.04], color: A, canto: 0.06 }); p.caja({ tam: [w * 0.42, y1 - y0 - 0.9, 0.1], en: [x, y0 + 0.4, zz + 0.12], color: mezclaColor(A, '#fff6e4', 0.45), canto: 0.04 }); for (const [y, k] of [[y0, 0.3], [y1 - 0.24, 0.24]]) p.caja({ tam: [w + 0.2, k, 0.3], en: [x, y, zz + 0.06], color: o.color, canto: 0.06 }); };
  for (const x of [-2.25, 2.25]) { pilastra(x, 0.9, 4.78, z); pilastra(x, 5.14, HN - 0.2, z, 0.38); }
  p.caja({ tam: [N, 0.9, 0.24], en: [0, 0, z + 0.03], color: o.zocalo, canto: 0.06 });
  // la portada: tres arcos metidos uno en otro, la puerta y su montante
  for (const [q, h, f, c] of [[1.62, 4.42, 0.34, A], [1.40, 4.18, 0.44, o.color], [1.20, 3.96, 0.52, A], [1.02, 3.76, 0.58, tono(o.puerta, 0.6)]]) p.extrusion({ forma: arco(q, h), fondo: f, en: [0, 0, z + 0.06], color: c });
  const zp = z + 0.36; for (const s of [-1, 1]) { p.caja({ tam: [0.98, 2.62, 0.12], en: [s * 0.505, 0, zp], color: o.puerta, canto: 0.04 }); for (let i = 0; i < 3; i++) for (const k of [-1, 1]) p.caja({ tam: [0.36, 0.64, 0.07], en: [s * 0.505 + k * 0.215, 0.18 + i * 0.80, zp + 0.06], color: tono(o.puerta, 1.2), canto: 0.03 }); p.esfera({ radio: 0.065, en: [s * 0.1, 1.32, zp + 0.12], color: '#ffc93c' }); }
  p.caja({ tam: [2.04, 0.13, 0.18], en: [0, 2.62, zp], color: A, canto: 0.04 }); for (let i = 1; i < 6; i++) { const a = i * 30 * G; p.tubo({ puntos: [[0, 2.76, zp + 0.02], [Math.cos(a) * 0.96, 2.76 + Math.sin(a) * 0.96, zp + 0.02]], radio: 0.045, lados: 8, color: A }); } p.cilindro({ radio: 0.24, alto: 0.1, centro: true, en: [0, 2.76, zp + 0.03], gira: [90, 0, 0], color: A });
  // el rosetón
  p.cilindro({ radio: 1.08, alto: 0.22, centro: true, en: [0, 6.52, z + 0.06], gira: [90, 0, 0], color: A, lados: 36 }); p.cilindro({ radio: 0.84, alto: 0.24, centro: true, en: [0, 6.52, z + 0.07], gira: [90, 0, 0], lados: 32, ...hueco });
  const V = ['#e2574a', '#ffc53a', '#3f93d8', '#57b56a']; for (let i = 0; i < 8; i++) { const a = i * 45 * G; p.cilindro({ radio: 0.19, alto: 0.06, centro: true, en: [Math.sin(a) * 0.54, 6.52 + Math.cos(a) * 0.54, z + 0.2], gira: [90, 0, 0], color: V[i % 4], ...(o.luces ? { emite: V[i % 4], fuerza: 0.8 } : {}) }); } p.cilindro({ radio: 0.22, alto: 0.1, centro: true, en: [0, 6.52, z + 0.2], gira: [90, 0, 0], color: A });
  // las torres
  for (const s of [-1, 1]) {
    const x = s * xt, zt = z + 0.22, ct = zt - T / 2; p.caja({ tam: [T, HT, T], en: [x, 0, ct], color: o.color, canto: 0.08 }); p.caja({ tam: [T + 0.14, 0.9, T + 0.14], en: [x, 0, ct], color: o.zocalo, canto: 0.06 });
    for (const q of [-1, 1]) { pilastra(x + q * (T / 2 - 0.27), 0.9, 4.78, zt, 0.4); pilastra(x + q * (T / 2 - 0.27), 5.14, HT - 0.2, zt, 0.36); }
    for (const [y, h, v] of [[4.9, 0.24, 0.3], [HT - 0.12, 0.34, 0.5]]) p.caja({ tam: [T + v, h, T + v], en: [x, y, ct], color: A, canto: 0.07 });
    for (const [y, q, h] of [[2.0, 0.38, 1.7], [6.0, 0.42, 2.0]]) { p.extrusion({ forma: arco(q + 0.16, h + 0.22), fondo: 0.18, en: [x, y - 0.1, zt + 0.02], color: A }); p.extrusion({ forma: arco(q, h), fondo: 0.2, en: [x, y, zt + 0.04], ...hueco }); p.caja({ tam: [q * 2 + 0.5, 0.14, 0.32], en: [x, y - 0.16, zt + 0.08], color: o.color, canto: 0.05 }); }
    // el campanario: cuatro machones, el hueco y su campana
    const yb = HT + 0.22, hb = 2.5, B = T - 0.35; p.caja({ tam: [B * 0.62, hb, B * 0.62], en: [x, yb, ct - 0.25], ...(o.luces ? hueco : { color: '#56618f' }), canto: 0.05 });
    for (const a of [-1, 1]) for (const b of [-1, 1]) p.caja({ tam: [0.62, hb, 0.62], en: [x + a * (B / 2 - 0.31), yb, ct + b * (B / 2 - 0.31)], color: o.color, canto: 0.07 });
    for (const [gira, dx, dz] of [[0, 0, B / 2 - 0.16], [90, -s * (B / 2 - 0.16), 0]]) { const q = (B - 1.24) / 2, f = [[-q - 0.06, 0], [-q, 0]]; for (let k = 0; k <= 10; k++) f.push([-q * Math.cos((k / 10) * Math.PI), q * Math.sin((k / 10) * Math.PI)]); f.push([q + 0.06, 0], [q + 0.06, q + 0.45], [-q - 0.06, q + 0.45]); p.extrusion({ forma: f, fondo: 0.32, en: [x + dx, yb + hb - q - 0.45, ct + dz], gira, color: o.color }); }
    for (let i = 0; i < 5; i++) bolillo(p, x - 0.5 + i * 0.25, yb, ct + B / 2 - 0.18, 0.62, 0.075, A); p.caja({ tam: [1.4, 0.1, 0.2], en: [x, yb + 0.6, ct + B / 2 - 0.18], color: A, canto: 0.035 });
    p.torno({ perfil: [[0.42, 0], [0.38, 0.1], [0.27, 0.3], [0.24, 0.52], [0.13, 0.64], [0.001, 0.66]], en: [x, yb + 0.98, ct + B / 2 - 0.42], color: '#e8b23a' }); p.esfera({ radio: 0.09, en: [x, yb + 0.96, ct + B / 2 - 0.42], color: '#a9742a' });
    p.caja({ tam: [B + 0.5, 0.3, B + 0.5], en: [x, yb + hb, ct], color: A, canto: 0.08 }); for (const a of [-1, 1]) for (const b of [-1, 1]) { p.esfera({ radio: 0.2, en: [x + a * B * 0.46, yb + hb + 0.52, ct + b * B * 0.46], color: A }); p.cilindro({ radio: 0.13, radio2: 0.08, alto: 0.18, en: [x + a * B * 0.46, yb + hb + 0.28, ct + b * B * 0.46], color: o.color }); }
    // la cúpula, con sus nervios
    const yc = yb + hb + 0.3, Rc = B * 0.46, perf = [[1, 0], [1.02, 0.1], [1, 0.3], [0.9, 0.58], [0.7, 0.86], [0.42, 1.1], [0.2, 1.26], [0.13, 1.42]]; p.cilindro({ radio: Rc * 1.04, alto: 0.3, en: [x, yc, ct], color: o.color, lados: 28 }); p.torno({ perfil: perf.map(([a, b]) => [a * Rc, b * Rc]), en: [x, yc + 0.28, ct], color: o.cupula, lados: 32 });
    for (let i = 0; i < 8; i++) { const a = (i + 0.5) * 45 * G; p.tubo({ puntos: perf.map(([q, b]) => [x + Math.cos(a) * q * Rc * 1.01, yc + 0.28 + b * Rc, ct + Math.sin(a) * q * Rc * 1.01]), radio: 0.055, lados: 7, tramos: 12, color: mezclaColor(o.cupula, '#ffe2b0', 0.5) }); }
    p.esfera({ radio: 0.17, en: [x, yc + 0.34 + Rc * 1.45, ct], color: '#ffc93c' }); cruz(x, yc + 0.42 + Rc * 1.45, ct, 0.8);
    puntada(p, [[x - T / 2 + 0.62, 1.05, zt + 0.006], [x + T / 2 - 0.62, 1.05, zt + 0.006]], { paso: 0.2, largo: 0.11, color: A });
  }
  for (let i = 0; i < 3; i++) p.caja({ tam: [7.4 - i * 1.1, 0.15 * (3 - i), 0.55 + 0.01 * i], en: [0, 0, z + 0.55 + i * 0.5], color: i % 2 ? PIEDRA : tono(PIEDRA, 1.06), canto: 0.05 });
  return p.fin();
});

// ---------------------------------------------------------------------------------------------------------------------
// La plaza
// ---------------------------------------------------------------------------------------------------------------------
/** Una forma recortada con tijera: `campo(x, y, z)` > 0 dentro. Lo mismo que devuelve `bulto`, para coserle hojas. */
function recorte(campo, centro, lejos, y0, y1) {
  const sombra = (y) => 0.70 + 0.34 * Math.min(1, Math.max(0, (y - y0) / (y1 - y0))) ** 0.8, e = 0.004;
  const en = (d) => { let lo = 0, hi = lejos; for (let i = 0; i < 16; i++) { const m = (lo + hi) / 2; if (campo(centro[0] + d[0] * m, centro[1] + d[1] * m, centro[2] + d[2] * m) > 0) lo = m; else hi = m; }
    const q = d.map((v, i) => centro[i] + v * lo), n = [0, 1, 2].map((k) => { const a = [...q], b = [...q]; a[k] -= e; b[k] += e; return campo(...a) - campo(...b); }), l = Math.hypot(...n) || 1; return { p: q, n: n.map((v) => v / l) }; };
  const geo = (det) => { const g = new IcosahedronGeometry(1, det), q = g.attributes.position, s = []; for (let i = 0; i < q.count; i++) { const t = en([q.getX(i), q.getY(i), q.getZ(i)]); q.setXYZ(i, ...t.p); g.attributes.normal.setXYZ(i, ...t.n); s.push(sombra(t.p[1])); } g.setAttribute('sombra', new Float32BufferAttribute(s, 1)); return g; };
  return { en, geo, sombra, centro };
}
const suave = (a, b, k) => -Math.log(Math.exp(-a * k) + Math.exp(-b * k)) / k;
const esferaR = (y, R) => recorte((a, b, c) => R - Math.hypot(a, b - y, c), [0, y, 0], R * 1.5, y - R, y + R);
function podada(p, r, b, n, hoja, color) {
  p.malla(b.geo(9), { color: tono(color, 0.90) }); const por = [[], [], []];
  for (let i = 0; i < n; i++) { const y = 0.98 - (i / (n - 1)) * 1.9, a = i * 2.39996 + r.entre(-0.15, 0.15), q = Math.sqrt(Math.max(0, 1 - y * y)); por[Math.floor(r() * 3)].push({ dir: [Math.cos(a) * q, y, Math.sin(a) * q], largo: hoja * r.entre(0.9, 1.15), ancho: hoja * 0.62, giro: r.entre(-0.9, 0.9) }); }
  por.forEach((h, i) => h.length && p.malla(hojasEn(b, h, hoja * 0.13), { color: [color, tono(color, 0.9), mezclaColor(color, '#e8f58a', 0.18)][i] }));
}
registrar('arbol_podado', { mundo: M, desc: 'Árbol de parque recortado con tijera (`alto` 3,2 m). `forma`: "bolas" (tres, de mayor a menor), "cono", "cubo", "hongo" o "columna". `alcorque: true` le pone alrededor su bordillo con flores (radio 0,85).', op: { alto: 3.2, forma: 'bolas', color: '#4a9c46', tronco: '#8f5a3a', alcorque: true, bordillo: '#fdf3df', flor: '#f0445f', semilla: 1 } }, (o) => {
  const p = new Pieza('arbol_podado'), r = azar(o.semilla + 3), H = o.alto, hoja = H * 0.062, F = { bolas: 1, cono: 1, cubo: 1, hongo: 1, columna: 1 };
  if (!F[o.forma]) throw new Error(`arbol_podado: forma desconocida «${o.forma}» (${Object.keys(F).join(', ')})`);
  const tronco = (h) => p.torno({ perfil: [[H * 0.045, 0], [H * 0.03, H * 0.04], [H * 0.024, h * 0.6], [H * 0.024, h]], color: o.tronco });
  if (o.forma === 'bolas') { tronco(H * 0.9); podada(p, r, esferaR(H * 0.36, H * 0.20), 84, hoja, o.color); podada(p, r, esferaR(H * 0.665, H * 0.148), 58, hoja, o.color); podada(p, r, esferaR(H * 0.89, H * 0.105), 40, hoja * 0.9, o.color); }
  else if (o.forma === 'cono') { tronco(H * 0.3); const y0 = H * 0.16, h = H * 0.84, R = H * 0.235; podada(p, r, recorte((x, y, z) => suave((R * (1.04 - (y - y0) / h)) - Math.hypot(x, z), (y - y0), 22 / H * 3), [0, y0 + h * 0.3, 0], H, y0, H), 130, hoja, o.color); }
  else if (o.forma === 'hongo') { tronco(H * 0.7); const y = H * 0.66, R = H * 0.34; podada(p, r, recorte((a, b, c) => suave(R - Math.hypot(a, (b - y) * 1.12, c), b - y + H * 0.015, 30 / H * 2), [0, y + H * 0.09, 0], H, y, H), 110, hoja, o.color); }
  else { const col = o.forma === 'columna', a = col ? H * 0.15 : H * 0.25, h = col ? H * 0.43 : H * 0.25, y = H - h; tronco(y); const E = col ? 4 : 7; podada(p, r, recorte((u, v, w) => 1 - ((Math.abs(u) / a) ** E + (Math.abs(v - y) / h) ** E + (Math.abs(w) / a) ** E) ** (1 / E), [0, y, 0], H, y - h, H), col ? 110 : 120, hoja, o.color); }
  if (o.alcorque) {
    p.torno({ perfil: [[0.85, 0], [0.85, 0.19], [0.80, 0.24], [0.70, 0.24], [0.66, 0.20], [0.66, 0.05]], color: o.bordillo, lados: 32 }); p.cilindro({ radio: 0.68, alto: 0.15, color: '#7a5038', lados: 28 });
    for (let i = 0; i < 6; i++) { const a = i * 60 * G + 0.3; mata(p, r, Math.cos(a) * 0.44, 0.13, Math.sin(a) * 0.44, 0.3, i % 2 ? o.flor : '#ffc93c'); }
  }
  return p.fin();
});

registrar('fuente', { mundo: M, desc: 'Pila de piedra de plaza con el agua corriendo: vaso de ocho lados (`radio` 1,7 m), dos tazas y remate (2,9 m). El agua se mueve sola. `agua: false` la deja seca.', op: { radio: 1.7, color: '#d9cdbd', adorno: '#2f74c0', agua: true } }, (o) => {
  const p = new Pieza('fuente'), R = o.radio, k = R / 1.7, c = o.color, agua = '#8fd6ee';
  p.cilindro({ radio: R * 1.16, alto: 0.14, lados: 8, gira: 22.5, color: tono(c, 0.9) });
  for (let i = 0; i < 8; i++) {
    const a = i * 45 * G, w = 2 * R * Math.tan(22.5 * G), gira = 90 - i * 45, ce = (q, y) => [Math.cos(a) * q, y, Math.sin(a) * q];
    p.caja({ tam: [w + 0.04, 0.62, 0.22], en: ce(R - 0.11, 0.1 + (i % 2) * 0.004), gira, color: c, canto: 0.05 }); p.caja({ tam: [w + 0.16, 0.13, 0.38], en: ce(R - 0.1, 0.70 + (i % 2) * 0.006), gira, color: tono(c, 1.07), canto: 0.055 }); p.caja({ tam: [w * 0.66, 0.34, 0.07], en: ce(R + 0.01, 0.24), gira, color: i % 2 ? o.adorno : '#ffc53a', canto: 0.03 });
  }
  const y1 = 1.36, y2 = 2.16;
  p.torno({ perfil: [[0.44, 0.1], [0.44, 0.5], [0.26, 0.64], [0.19, 0.9], [0.24, 1.12], [0.2, 1.24], [0.5, 1.34], [0.9, 1.52], [0.98, 1.60], [0.93, 1.66], [0.82, 1.58], [0.2, 1.46]].map(([r, y]) => [r * k, y]), color: c, lados: 32 });
  p.torno({ perfil: [[0.15, 1.44], [0.12, 1.8], [0.17, 1.98], [0.34, 2.06], [0.55, 2.20], [0.60, 2.26], [0.56, 2.30], [0.48, 2.24], [0.1, 2.16]].map(([r, y]) => [r * k, y]), color: c, lados: 28 });
  p.torno({ perfil: [[0.1, 2.14], [0.08, 2.4], [0.15, 2.48], [0.17, 2.6], [0.1, 2.72], [0.04, 2.84], [0.001, 2.9]].map(([r, y]) => [r * k, y]), color: '#ffc53a' });
  if (!o.agua) return p.fin();
  for (const [q, y] of [[R - 0.16, 0.58], [0.86 * k, y1 + 0.26], [0.5 * k, y2 + 0.1]]) p.cilindro({ radio: q, alto: 0.02, en: [0, y, 0], color: agua, lados: 32, sombra: false });
  // hilos que caen de taza en taza, y gotas que bajan con ellos: cada corona es una parte y solo cambian su altura y su tamaño
  const hilos = (n, r0, yA, r1, yB, g) => { for (let i = 0; i < n; i++) { const a = ((i + 0.5) / n) * 6.283, l = [0, 0.3, 0.65, 1].map((s) => { const q = r0 + (r1 - r0) * Math.sqrt(s); return [Math.cos(a) * q, yA + (yB - yA) * s, Math.sin(a) * q]; }); p.tubo({ puntos: l, radio: g, lados: 7, tramos: 8, color: '#c4ecf8', sombra: false }); } };
  hilos(10, 0.58 * k, 2.27, 0.74 * k, 1.62, 0.026); hilos(14, 0.96 * k, 1.62, 1.18 * k, 0.58, 0.032);
  const coronas = [[14, 0.96 * k, 1.62, 1.18 * k, 0.6], [10, 0.58 * k, 2.27, 0.74 * k, 1.64]].flatMap(([n, r0, yA, r1, yB], j) => [0, 1, 2].map((f) => { const h = p.parte(`gotas${j}${f}`); for (let i = 0; i < n; i++) { const a = ((i + 0.5) / n) * 6.283; h.malla(new IcosahedronGeometry(0.052, 2), { en: [Math.cos(a), 0, Math.sin(a)], escala: [1, 1.5, 1], color: '#effbff', sombra: false }); } return { n: `gotas${j}${f}`, f: f / 3 + j * 0.17, r0, yA, r1, yB }; }));
  const ondas = [0, 1].map((f) => { const h = p.parte('onda' + f); h.malla(new LatheGeometry([[0.94, 0], [0.97, 0.016], [1, 0]].map(([a, b]) => new Vector2(a, b)), 40), { color: '#d9f4fb', sombra: false }); return { n: 'onda' + f, f: f / 2 }; });
  p.anima((t, g) => { const Q = g.userData.partes;
    for (const c2 of coronas) { const s = (((t * 1.5 + c2.f) % 1) + 1) % 1, q = c2.r0 + (c2.r1 - c2.r0) * s, h = Q[c2.n]; h.position.y = c2.yA + (c2.yB - c2.yA) * s * s; h.scale.set(q, 1, q); }
    for (const w of ondas) { const s = (((t * 0.6 + w.f) % 1) + 1) % 1, q = (1.16 + 0.32 * s) * k; Q[w.n].position.y = 0.598; Q[w.n].scale.set(q, 1.2 - s, q); } });
  return p.fin();
});

registrar('kiosco_parque', { mundo: M, desc: 'Kiosco de la banda: templete de ocho lados con gradas (a +Z), baranda de bolillos, postes de madera y tejado de teja (`radio` 2,2 m, 4,9 de alto). Cabe un grupo dentro; su suelo está a 0,6 m.', op: { ...OP_COLOR, combo: 'blanco_verde', radio: 2.2, teja: BARRO, luz: true, fuerza: 1.2, alcance: 7, semilla: 1 } }, (o) => {
  const p = new Pieza('kiosco_parque', { tinta: 'edificio' }), R = o.radio, c = colores(o), y = 0.6, hp = 2.5, r = azar(o.semilla), V = Array.from({ length: 8 }, (_, i) => { const a = (i * 45 + 22.5) * G; return [Math.cos(a) * R, Math.sin(a) * R]; });
  p.cilindro({ radio: R * 1.09, alto: y - 0.08, lados: 8, gira: 22.5, color: c.zocalo }); p.cilindro({ radio: R * 1.14, alto: 0.12, en: [0, y - 0.12, 0], lados: 8, gira: 22.5, color: PIEDRA });
  V.forEach(([x, z], i) => {
    p.caja({ tam: [0.17, hp, 0.17], en: [x, y, z], gira: -(i * 45 + 22.5), color: c.madera, canto: 0.05 }); p.caja({ tam: [0.28, 0.16, 0.28], en: [x, y + hp - 0.2, z], gira: -(i * 45 + 22.5), color: c.marco, canto: 0.05 });
    const [x1, z1] = V[(i + 1) % 8], l = Math.hypot(x1 - x, z1 - z), gira = -Math.atan2(z1 - z, x1 - x) / G, m = [(x + x1) / 2, (z + z1) / 2]; p.caja({ tam: [l, 0.2, 0.13], en: [m[0], y + hp - 0.06, m[1]], gira, color: c.madera, canto: 0.05 }); { const q = new Pieza('calado'); talla(q, 0, 0, 0, l * 0.84, 0.26, c.marco); p.pon(q.fin(), { en: [m[0], y + hp - 0.05, m[1]], gira: [180, gira + 180, 0] }); }
    if (i === 1) return; p.caja({ tam: [l, 0.1, 0.13], en: [m[0], y + 0.82, m[1]], gira, color: c.madera, canto: 0.04 }); for (let k = 0, n = Math.round(l / 0.21); k < n; k++) { const s = (k + 0.5) / n; bolillo(p, x + (x1 - x) * s, y, z + (z1 - z) * s, 0.84, 0.062, c.marco); }
  });
  // ocho faldones de teja: cada uno, un triángulo de medias cañas que se acortan hacia la punta
  const Rt = R * 1.32, hr = 1.45, yt = y + hp + 0.1, ap = Rt * Math.cos(22.5 * G), L = Math.hypot(ap, hr), base = 2 * Rt * Math.sin(22.5 * G), ton = tonosTeja(o.teja); p.cilindro({ radio: Rt, radio2: 0.05, alto: hr, en: [0, yt, 0], lados: 8, gira: 22.5, color: tono(o.teja, 0.66) });
  for (let i = 0; i < 8; i++) { const a = (i * 45) * G, n = 5; for (let k = 0; k < n; k++) { const u = (k - (n - 1) / 2) / n, corta = 1 - Math.abs(u) * 2 * 0.98 - 0.06, lg = L * corta; if (lg < 0.3) continue; const x = u * base, mz = L / 2 - lg / 2; tejas(base / n, lg, r, base / n).forEach((g, j) => p.malla(g.translate(x, 0.02, mz).rotateX(Math.atan2(hr, ap)).translate(0, yt + hr / 2, ap / 2).rotateY(Math.PI / 2 - a), { color: ton[(j + k + i) % 3] })); } const e = (i * 45 + 22.5) * G; p.tubo({ puntos: [[Math.cos(e) * Rt, yt + 0.06, Math.sin(e) * Rt], [0, yt + hr + 0.05, 0]], radio: 0.09, lados: 9, color: tono(o.teja, 0.9) }); }
  p.torno({ perfil: [[0.24, 0], [0.16, 0.14], [0.2, 0.28], [0.08, 0.42], [0.001, 0.66]], en: [0, yt + hr - 0.02, 0], color: c.marco });
  for (let i = 0; i < 3; i++) p.caja({ tam: [1.5, 0.2 * (3 - i), 0.34], en: [0, 0, R * 0.924 + 0.24 + i * 0.3], color: i % 2 ? tono(PIEDRA, 1.06) : PIEDRA, canto: 0.05 });
  if (o.luz) { p.esfera({ radio: 0.15, en: [0, y + hp - 0.32, 0], color: '#fff0c8', emite: '#ffd28a', fuerza: 1.4, sombra: false }); p.luz({ en: [0, y + hp - 0.6, 0], color: '#ffd28a', fuerza: o.fuerza, alcance: o.alcance }); }
  return p.fin();
});

registrar('matera', { mundo: M, desc: 'Matera de barro con flores. `tipo`: "suelo" (0,9 m), "pared" (colgada de su aro: el origen es la pared, z = 0) o "colgante" (de tres cuerdas: el origen es el gancho, arriba). `flor`: "geranio", "buganvilia" (cuelga) o un color.', op: { tipo: 'suelo', flor: 'geranio', tiesto: BARRO, semilla: 1 } }, (o) => {
  const p = new Pieza('matera'), r = azar(o.semilla + 11), buga = o.flor === 'buganvilia', color = o.flor === 'geranio' ? FLORES[0] : buga ? '#d8369a' : o.flor;
  if (o.tipo === 'suelo') { tiesto(p, 0, 0, 0, 1.45, o.tiesto); p.torno({ perfil: [[0.225, 0.13], [0.25, 0.16], [0.245, 0.2]], color: HILO }); mata(p, r, 0, 0.42, 0, 0.62, color, { cae: buga ? 0.3 : 0 }); }
  else if (o.tipo === 'pared') { p.caja({ tam: [0.34, 0.05, 0.3], en: [0, 0, 0.15], color: '#3d4a78', canto: 0.02 }); tiesto(p, 0, 0.03, 0.2, 0.95, o.tiesto); mata(p, r, 0, 0.29, 0.22, 0.5, color, { cae: buga ? 0.9 : 0 }); }
  else { for (let i = 0; i < 3; i++) { const a = i * 120 * G + 0.5; p.tubo({ puntos: [[0, 0, 0], [Math.cos(a) * 0.2, -0.62, Math.sin(a) * 0.2]], radio: 0.012, lados: 6, color: HILO, sombra: false }); } tiesto(p, 0, -0.93, 0, 0.95, o.tiesto); mata(p, r, 0, -0.67, 0, 0.5, color, { cae: buga ? 0.9 : 0.3 }); }
  return p.fin();
});

registrar('farol', { mundo: M, desc: 'Farol de plaza antigua: columna de hierro y linterna de cuatro cristales (`alto` 3,4 m). `tipo: "pared"` es la linterna sola en su brazo (el origen es la pared, z = 0, a la altura del brazo). Da luz de noche.', op: { tipo: 'poste', alto: 3.4, color: '#24604c', luz: true, colorLuz: '#ffd28a', fuerza: 1.5, alcance: 8 } }, (o) => {
  const p = new Pieza('farol'), c = o.color, A = '#ffc53a', pared = o.tipo === 'pared', y = pared ? -0.62 : o.alto - 0.86, z = pared ? 0.5 : 0;
  if (pared) { p.caja({ tam: [0.16, 0.42, 0.07], centro: true, en: [0, 0, 0.03], color: c, canto: 0.03 }); p.tubo({ puntos: [[0, -0.1, 0.05], [0, 0.1, 0.22], [0, 0.17, 0.4], [0, 0.1, 0.5], [0, 0.02, 0.5]], radio: 0.03, lados: 9, color: c }); }
  else { p.torno({ perfil: [[0.25, 0], [0.25, 0.1], [0.19, 0.16], [0.17, 0.42], [0.1, 0.52], [0.075, 0.7], [0.06, y - 0.3], [0.11, y - 0.24], [0.06, y - 0.16], [0.06, y - 0.05], [0.16, y + 0.01], [0.16, y + 0.05]], color: c, lados: 24 }); for (const q of [0.56, y - 0.24]) p.torno({ perfil: [[0.08, 0], [0.125, 0.03], [0.08, 0.06]], en: [0, q, 0], color: A }); }
  p.cilindro({ radio: 0.17, radio2: 0.235, alto: 0.42, en: [0, y + 0.06, z], lados: 4, gira: 45, color: '#fff0c8', emite: o.colorLuz, fuerza: 1.25, sombra: false }); p.caja({ tam: [0.3, 0.06, 0.3], en: [0, y + 0.02, z], color: c, canto: 0.02 });
  for (const a of [-1, 1]) for (const b of [-1, 1]) p.tubo({ puntos: [[a * 0.125, y + 0.06, z + b * 0.125], [a * 0.172, y + 0.48, z + b * 0.172]], radio: 0.02, lados: 6, color: c });
  p.caja({ tam: [0.44, 0.06, 0.44], en: [0, y + 0.47, z], color: c, canto: 0.025 }); p.cilindro({ radio: 0.31, radio2: 0.07, alto: 0.2, en: [0, y + 0.52, z], lados: 4, gira: 45, color: c }); p.esfera({ radio: 0.055, en: [0, y + 0.77, z], color: A });
  if (o.luz) p.luz({ en: [0, y + 0.1, z + 0.35], color: o.colorLuz, fuerza: o.fuerza, alcance: o.alcance });
  return p.fin();
});

registrar('anden', { mundo: M, desc: 'Andén (acera) angosto a lo largo de X: losas con juntas y bordillo de piedra (a +Z), 0,16 m de alto. `largo` 8, `ancho` 1,3.', op: { largo: 8, ancho: 1.3, color: '#dcae86', borde: PIEDRA, semilla: 1 } }, (o) => {
  const p = new Pieza('anden', { tinta: 'suelo' }), r = azar(o.semilla), L = o.largo, A = o.ancho, n = Math.max(1, Math.round(L / 0.95)), a = L / n; p.caja({ tam: [L, 0.13, A], color: tono(o.color, 0.68), canto: 0.02 });
  for (let i = 0; i < n; i++) { p.caja({ tam: [a - 0.035, 0.15, A - 0.27], en: [-L / 2 + a * (i + 0.5), 0.005, -0.125], color: tono(o.color, r.entre(0.92, 1.06)), canto: 0.03 }); p.caja({ tam: [a - 0.03, 0.16, 0.24], en: [-L / 2 + a * (i + 0.5), 0, A / 2 - 0.12], color: tono(o.borde, r.entre(0.94, 1.06)), canto: 0.05 }); }
  return p.fin();
});

registrar('jardinera', { mundo: M, desc: 'Arriate de parque (`ancho` 2,4 × `fondo` 1,1 m): bordillo pintado, seto recortado detrás y flores delante (a +Z).', op: { ancho: 2.4, fondo: 1.1, bordillo: '#fdf3df', color: '#4a9c46', flores: ['#f0445f', '#ffc93c', '#d8369a'], semilla: 1 } }, (o) => {
  const p = new Pieza('jardinera'), r = azar(o.semilla + 5), W = o.ancho, D = o.fondo, y = 0.47, a = W / 2 - 0.14, h = 0.34, d = D * 0.2, zs = -D * 0.22; p.caja({ tam: [W - 0.2, 0.17, D - 0.2], color: '#7a5038', canto: 0.02 });
  for (const s of [-1, 1]) { p.caja({ tam: [W, 0.24, 0.15], en: [0, 0, s * (D / 2 - 0.075)], color: o.bordillo, canto: 0.05 }); p.caja({ tam: [0.15, 0.24, D - 0.2], en: [s * (W / 2 - 0.075), 0, 0], color: o.bordillo, canto: 0.05 }); }
  // el seto, a trozos: una forma muy larga no se ve entera desde su centro
  for (let i = 0, n = Math.max(1, Math.round(W / 0.8)), q = (a * 2) / n; i < n; i++) { const b = recorte((u, v, w) => 1 - ((Math.abs(u) / (q * 0.54)) ** 6 + (Math.abs(v - y) / h) ** 6 + (Math.abs(w) / d) ** 6) ** (1 / 6), [0, y, 0], 2, y - h, y + h), m = new Pieza('seto'); podada(m, r, b, 44, 0.17, o.color); p.pon(m.fin(), { en: [-a + q * (i + 0.5), 0, zs] }); }
  for (let i = 0, n = Math.round(W / 0.36); i < n; i++) mata(p, r, -W / 2 + 0.3 + ((W - 0.6) * i) / (n - 1), 0.14, D * 0.2 + r.entre(-0.05, 0.05), 0.34, o.flores[i % o.flores.length]);
  return p.fin();
});
