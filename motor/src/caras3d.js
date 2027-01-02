// La cara de los muñecos (muneco3d.js): los mismos nombres de expresión que en el dibujo (personaje.js), pero aquí cada una son números, así
// que se va de una a otra sin saltos, se parpadea encima y se habla encima. Las piezas (párpados, iris, cejas, boca) se cosen sobre la forma
// de la cabeza vista de frente, que viene medida con el modelo (`mapa`). Solo se rehace la parte que cambia: al hablar, la boca y nada más.
import * as THREE from './tres.js';
import { CAPA } from './materiales.js';
import { matFieltro, matLana, matLiso, matVidrio } from './fieltro.js';
import { suave } from './movimiento.js';
import { limita, mezcla } from './util.js';

//   ojos    sup, inf: cuánto abre el párpado de arriba (1, del todo) y cuánto sube el de abajo (con menos de 0.1 solo asoma un botón en medio: mejor nada) · giro: + cae por fuera (pena), - por dentro
//           (enfado) · cierra: 1, cerrado, con la raya en `curva` (+ de risa, - de sueño) · guino: solo el derecho · mx, my: a dónde mira · mareo: da vueltas
//           rie: sonríe con los ojos quien tiene pico (sube el párpado de abajo): sin una boca que lo diga, contento se confundía con neutro
//   cejas   cy: suben · cg: giro · ca: arco · cG: grueso · una: lo que sube de más la derecha
//   boca    w: ancho · c: + sonrisa, - puchero · at, ab: cuánto se abre hacia arriba y hacia abajo · n: 2 redonda, 8 cuadrada · onda · rejilla: dientes apretados
//   pico    cuánto lo abre quien lo tiene; si no se dice, la mitad que una boca: un pico contento no va abierto como uno que se asusta
//   cuerpo  orejas y cresta: + arriba, - caídas · cola: + arriba, - entre las piernas · menea · ladea y baja: la cabeza
const N0 = { ojo: 1, sup: 0.9, inf: 0, rie: 0, giro: 0, cierra: 0, curva: -0.1, guino: 0, pupila: 0.52, iris: 1, mx: 0, my: 0, mareo: 0, cy: 0, cg: 0.05, ca: 0.5, cG: 1, una: 0, rubor: 1, lagrima: 0,
  w: 0.74, c: 0.42, lado: 0, at: 0, ab: 0, n: 2.6, onda: 0, dientes: 1, rejilla: 0, orejas: 0, cola: 0, menea: 0.25, cresta: 0, ladea: 0, baja: 0, pico: 0 };
const X = (o) => ({ ...N0, pico: 0.5 * limita((o.at || 0) + (o.ab || 0)), ...o });
export const CARAS = {
  neutro: X({}),
  contento: X({ rie: 1, sup: 1.06, pupila: 0.56, cy: 0.012, cg: 0.08, ca: 0.85, w: 1, c: 0.36, ab: 1, rubor: 1.25, orejas: 0.3, cola: 0.5, menea: 1, cresta: 0.5 }),
  risa: X({ cierra: 1, curva: 0.55, cy: 0.016, ca: 0.9, w: 1.08, c: 0.42, ab: 1.2, rubor: 1.4, orejas: 0.1, cola: 0.6, menea: 1.3, cresta: 0.7, baja: -0.2, pico: 0.85 }),
  sorpresa: X({ ojo: 1.1, sup: 1.4, pupila: 0.4, iris: 0.84, cy: 0.03, ca: 1.25, w: 0.42, c: 0, at: 0.36, ab: 0.62, n: 2, dientes: 0, orejas: 0.9, cola: 0.6, menea: 0, cresta: 1, pico: 1.3 }),
  miedo: X({ ojo: 1.08, sup: 1.35, giro: 0.1, pupila: 0.32, iris: 0.72, cy: 0.02, cg: 0.6, ca: 0.35, w: 0.88, c: 0, onda: 1, rubor: 0, orejas: -0.9, cola: -0.9, menea: 0, cresta: -0.6, baja: 0.15, pico: 0.22 }),
  enfado: X({ sup: 0.7, giro: -0.62, pupila: 0.45, cy: -0.017, cg: -0.62, ca: -0.05, cG: 1.25, w: 0.82, c: -0.5, at: 0.23, ab: 0.23, n: 8, rejilla: 1, orejas: -0.5, cola: 0.3, menea: 0, cresta: 0.8, baja: 0.1, pico: 0 }),
  triste: X({ sup: 0.76, giro: 0.5, pupila: 0.62, my: -0.22, cy: 0.006, cg: 0.62, ca: 0.1, w: 0.56, c: -0.62, rubor: 0.8, orejas: -1, cola: -0.9, menea: 0, cresta: -1, baja: 0.35, ladea: 0.25 }),
  pensativo: X({ sup: 0.88, mx: 0.45, my: 0.5, cy: 0.004, una: 0.016, ca: 0.6, w: 0.44, c: -0.08, lado: 0.2, orejas: 0.2, ladea: 0.55 }),
  sospecha: X({ sup: 0.58, inf: 0.2, mx: 0.55, cy: -0.008, cg: -0.22, ca: 0.3, una: 0.018, w: 0.52, c: -0.06, lado: 0.12, orejas: 0.4, menea: 0, ladea: 0.3 }),
  dormido: X({ cierra: 1, curva: -0.35, cy: -0.004, cg: 0.25, ca: 0.3, w: 0.3, c: 0.1, at: 0.1, ab: 0.2, n: 2, dientes: 0, orejas: -0.6, cola: -0.6, menea: 0, cresta: -0.7, baja: 0.5, ladea: 0.3 }),
  guino: X({ sup: 0.98, guino: 1, curva: 0.5, cy: 0.008, una: -0.008, ca: 0.8, w: 0.92, c: 0.74, lado: 0.06, rubor: 1.25, orejas: 0.3, cola: 0.4, menea: 0.7, ladea: 0.35 }),
  pillo: X({ sup: 0.68, inf: 0.12, giro: -0.18, mx: 0.3, cg: -0.28, ca: 0.45, una: 0.017, w: 0.86, c: 0.6, lado: 0.14, orejas: 0.3, cola: 0.4, menea: 0.4, ladea: 0.3 }),
  llorando: X({ cierra: 1, curva: -0.25, giro: 0.4, cy: 0.012, cg: 0.7, ca: 0.1, w: 0.84, c: -0.55, at: 0.3, ab: 0.4, n: 2.6, dientes: 0, lagrima: 1, rubor: 1.3, orejas: -1, cola: -1, menea: 0, cresta: -1, baja: 0.35 }),
  mareado: X({ sup: 0.95, pupila: 0.36, iris: 0.82, mareo: 1, cy: 0.008, cg: 0.3, una: 0.01, w: 0.8, c: 0, onda: 1, orejas: -0.4, menea: 0, cresta: -0.3, ladea: 0.5 }),
  serio: X({ sup: 0.76, cy: -0.006, cg: -0.12, ca: 0.12, w: 0.62, c: -0.04, menea: 0 }),
  grito: X({ ojo: 1.04, sup: 0.86, giro: -0.42, pupila: 0.4, cy: -0.006, cg: -0.5, ca: 0.05, cG: 1.2, w: 1.02, c: -0.1, at: 0.34, ab: 0.86, n: 2.8, orejas: 0.6, cola: 0.7, menea: 0, cresta: 1, baja: -0.2, pico: 1.25 }),
  asco: X({ sup: 0.64, inf: 0.2, giro: -0.1, mx: -0.3, cy: -0.004, cg: -0.18, una: 0.014, ca: 0.25, w: 0.66, c: -0.5, onda: 0.35, lado: -0.08, rubor: 0.6, orejas: -0.5, menea: 0, ladea: -0.35, baja: -0.1 }),
  dolor: X({ cierra: 1, curva: 0.12, giro: 0.3, cy: 0.002, cg: 0.5, ca: -0.1, w: 0.86, c: -0.35, at: 0.22, ab: 0.22, n: 8, rejilla: 1, orejas: -0.9, cola: -0.5, menea: 0, cresta: -0.5, baja: 0.25 }),
  aburrido: X({ sup: 0.54, my: -0.08, cy: -0.004, cg: 0.04, ca: 0.1, w: 0.6, c: -0.12, orejas: -0.35, cola: -0.5, menea: 0, cresta: -0.5, baja: 0.12, ladea: 0.3 }),
  orgulloso: X({ cierra: 0.95, curva: -0.32, cy: 0.016, ca: 0.9, w: 0.8, c: 0.7, orejas: 0.5, cola: 0.8, menea: 0.3, cresta: 0.8, baja: -0.35 }),
  nervioso: X({ sup: 1.1, pupila: 0.38, iris: 0.86, mx: 0.12, cy: 0.012, cg: 0.45, ca: 0.3, w: 0.9, c: 0.1, at: 0.2, ab: 0.2, n: 8, rejilla: 1, orejas: -0.3, menea: 0, baja: 0.05 }),
  codicia: X({ ojo: 1.06, sup: 1.25, pupila: 0.3, iris: 1.12, cy: 0.02, ca: 1, w: 1.05, c: 0.45, ab: 0.85, rubor: 1.2, orejas: 0.5, cola: 0.6, menea: 0.8, cresta: 0.6 }),
  // y dos que pidieron los propios muñecos
  curioso: X({ sup: 1, pupila: 0.6, mx: 0.2, my: 0.12, cy: 0.012, ca: 0.8, una: 0.014, w: 0.6, c: 0.55, lado: 0.16, orejas: 0.9, cola: 0.5, menea: 0.5, cresta: 0.4, ladea: 0.55 }),
  bonachon: X({ rie: 0.7, sup: 1.04, pupila: 0.54, cy: 0.008, cg: 0.2, ca: 0.7, w: 0.78, c: 0.3, ab: 0.62, rubor: 1.2, orejas: 0.1, menea: 0.6 }),
};
export const EXPRESIONES_3D = Object.freeze(Object.keys(CARAS));

/** Los números de una cara en un momento: de una expresión a otra (`k`), con sus labios (boca.js) y su parpadeo encima. */
export function caraEn(expresion, de, k, { labios = null, parpadeo = 0, t = 0, mira = [0, 0] } = {}) {
  const A = CARAS[expresion]; if (!A) throw new Error(`expresión desconocida: «${expresion}» (${EXPRESIONES_3D.join(', ')})`);
  const B = (de && CARAS[de]) || A, r = {}; for (const n in N0) r[n] = mezcla(B[n], A[n], k);
  if (labios && labios.habla > 0.01) {                       // al hablar mandan las letras; de la expresión quedan la sonrisa o el puchero, el lado y algo del ancho
    const h = Math.min(1, labios.habla * 1.15), a = labios.abre, q = limita((labios.ancho - 0.52) / 0.63), ancho = mezcla(0.40, 0.98, q) * mezcla(0.82, 1, a) * (0.86 + 0.14 * Math.min(1.1, r.w)); r.pico = mezcla(r.pico, a, h);
    const v = { w: ancho, c: r.c * 0.62 + 0.05, at: a * mezcla(0.34, 0.16, q), ab: a * mezcla(0.62, 0.92, q), n: mezcla(2, 2.7, q), onda: 0, rejilla: 0, dientes: r.dientes * 0.3 + 0.7 * q }; for (const n in v) r[n] = mezcla(r[n], v[n], h);
  }
  r.cierra = Math.max(r.cierra, parpadeo); r.pestanea = parpadeo; r.mx += mira[0]; r.my += mira[1];
  if (r.mareo > 0.02) { r.gira = t * 5.5; }
  r.t = t; return r;
}

// ---- las piezas: mallas de forma fija (los puntos cambian; las caras, no)
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const r2 = (x) => Math.sqrt(Math.max(0, x));
/** Las tres formas de ojo: hasta dónde llega por arriba y por abajo en cada `u` (de -1 a 1; 1, la comisura de fuera), y desde dónde hasta dónde lleva pestaña. */
export const OJOS = {
  canica: { top: (u) => r2(1 - u * u), bot: (u) => -r2(1 - u * u), ala: [0.74, 0.80] },
  almendra: { top: (u) => (u < 0 ? r2(1 - u * u) : mezcla(r2(1 - u * u), 1 - 0.74 * u ** 2.6, suave(0, 0.7, u))), bot: (u) => (u < 0 ? -r2(1 - u * u) : -mezcla(r2(1 - u * u), 1 - 1.24 * u ** 3, suave(0, 0.7, u))), ala: [0.72, 1.03] },      // redonda por dentro y en punta, hacia arriba, por fuera
  gajo: { top: (u) => 1.05 * r2(1 - Math.abs(u) ** 2.4), bot: (u) => -0.62 * r2(1 - Math.abs(u) ** 9), ala: [0.86, 0.92] },
};

/** La superficie de la cabeza vista de frente: `z(x, y)`, su normal y un punto a `sube` metros de ella. */
export function frente(medio, n, z) {
  const en = (i, j) => z[limita(j, 0, n - 1) * n + limita(i, 0, n - 1)];
  const alt = (x, y) => {
    const u = limita((x / medio + 1) / 2 * (n - 1), 0, n - 1.001), v = limita((y / medio + 1) / 2 * (n - 1), 0, n - 1.001), i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j;
    let s = 0, w = 0, q = en(i, j), k = (1 - a) * (1 - b); if (q > -0.9) { s += q * k; w += k; } q = en(i + 1, j); k = a * (1 - b); if (q > -0.9) { s += q * k; w += k; } q = en(i, j + 1); k = (1 - a) * b; if (q > -0.9) { s += q * k; w += k; } q = en(i + 1, j + 1); k = a * b; if (q > -0.9) { s += q * k; w += k; }
    return w > 0 ? s / w : -0.05;
  };
  const E = 0.006;
  /** Escribe en `o` (desde `i`) el punto de la superficie en (x, y), levantado `sube`. */
  const pon = (x, y, sube, o, i) => {
    const nx = -(alt(x + E, y) - alt(x - E, y)) / (2 * E), ny = -(alt(x, y + E) - alt(x, y - E)) / (2 * E), l = Math.sqrt(nx * nx + ny * ny + 1);
    o[i] = x + (nx / l) * sube; o[i + 1] = y + (ny / l) * sube; o[i + 2] = alt(x, y) + sube / l;
  };
  return { z: alt, pon, p: (x, y, sube = 0) => { const o = [0, 0, 0]; pon(x, y, sube, o, 0); return V(...o); } };
}

const cosU = (k, n) => 0.5 - 0.5 * Math.cos((k / n) * Math.PI), P6 = (q) => r2(1 - Math.abs(2 * q - 1) ** 5);
function rejilla(nu, nv, uv = false) {                       // una malla de nu x nv casillas
  const g = new THREE.BufferGeometry(), n = (nu + 1) * (nv + 1), ix = []; g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute('oculta', new THREE.BufferAttribute(new Float32Array(n).fill(1), 1));
  if (uv) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(n * 2), 2));
  for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) { const q = i * (nv + 1) + j; ix.push(q, q + nv + 1, q + 1, q + 1, q + nv + 1, q + nv + 2); }
  g.setIndex(ix); return g;
}
const sube = (g) => { for (const a of Object.values(g.attributes)) a.needsUpdate = true; };

/** Varios hilos en una sola malla, con sitio para `ms[i]` puntos cada uno. */
class Hilos {
  constructor(ms, L = 8) {
    this.L = L; this.ms = ms.map((m) => m + 8); this.b = []; let n = 0; const ix = []; for (const m of this.ms) { this.b.push(n); for (let k = 0; k < m - 1; k++) for (let j = 0; j < L; j++) { const q = n + k * (L + 1) + j; ix.push(q, q + 1, q + L + 1, q + 1, q + L + 2, q + L + 1); } n += m * (L + 1); }
    const g = (this.g = new THREE.BufferGeometry()); for (const [k, d] of [['position', 3], ['normal', 3], ['uv', 2]]) g.setAttribute(k, new THREE.BufferAttribute(new Float32Array(n * d), d)); g.setAttribute('oculta', new THREE.BufferAttribute(new Float32Array(n).fill(1), 1)); g.setIndex(ix);
  }
  /** El hilo `i` por los puntos `P` (Vector3) con grueso `r(t)`; sin puntos, no se ve. */
  pon(i, P, r) {
    const { L } = this, m = this.ms[i], p = this.g.attributes.position.array, no = this.g.attributes.normal.array, uv = this.g.attributes.uv.array, b = this.b[i];
    if (!P || P.length < 2) { p.fill(0, b * 3, (b + m * (L + 1)) * 3); return; }
    const d = [0]; for (let k = 1; k < P.length; k++) d.push(d[k - 1] + P[k].distanceTo(P[k - 1])); const T0 = d[d.length - 1] || 1e-6, R = (x) => (typeof r === 'function' ? r(x / T0) : r), ra = R(0), rb = R(T0), M = m - 8, corto = Math.min(1, T0 / (2.6 * (ra + rb))), c = [0.03, 0.15, 0.45, 1];
    const D = [...c.map((q) => q * ra * corto)]; for (let k = 0; k < M; k++) D.push(ra * corto * 1.3 + (T0 - (ra + rb) * corto * 1.3) * (k / (M - 1))); D.push(...c.map((q) => T0 - q * rb * corto).reverse());
    const T = V(), N = V(), B = V(), Q = []; let j0 = 1; for (const x of D) { while (j0 < d.length - 1 && d[j0] < x) j0++; Q.push(P[j0 - 1].clone().lerp(P[j0], limita((x - d[j0 - 1]) / (d[j0] - d[j0 - 1] || 1)))); }
    T.copy(Q[1]).sub(Q[0]).normalize(); N.set(0, 0, 1); if (Math.abs(T.z) > 0.9) N.set(1, 0, 0); N.addScaledVector(T, -N.dot(T)).normalize();
    for (let k = 0; k < m; k++) {
      T.copy(Q[Math.min(k + 1, m - 1)]).sub(Q[Math.max(k - 1, 0)]).normalize(); N.addScaledVector(T, -N.dot(T)).normalize(); B.crossVectors(T, N); const x = D[k], e = Math.min(x / (ra * corto), (T0 - x) / (rb * corto)), h = R(x) * (e < 1 ? r2(1 - (1 - e) ** 2) : 1), q = [-2.4, -1.4, -0.5][k] ?? [2.4, 1.4, 0.5][m - 1 - k] ?? 0;
      for (let j = 0; j <= L; j++) { const a = (j / L) * Math.PI * 2, co = Math.cos(a), s = Math.sin(a), vx = N.x * co + B.x * s, vy = N.y * co + B.y * s, vz = N.z * co + B.z * s, o = (b + k * (L + 1) + j) * 3, nx = vx + T.x * q, ny = vy + T.y * q, nz = vz + T.z * q, l = Math.hypot(nx, ny, nz); p[o] = Q[k].x + vx * h; p[o + 1] = Q[k].y + vy * h; p[o + 2] = Q[k].z + vz * h; no[o] = nx / l; no[o + 1] = ny / l; no[o + 2] = nz / l; uv[(o / 3) * 2] = x + 0.01; uv[(o / 3) * 2 + 1] = j / L; }
    }
  }
  fin() { sube(this.g); }
}
/** Un hilo por unos pocos puntos, suavizado. */
const suaviza = (q, n = 12) => new THREE.CatmullRomCurve3(q).getPoints(n);

export class Cara {
  /** `d`: la `cara` del modelo (dónde va cada cosa y de qué tamaño); `mapa`: { medio, n, z }; `C(nombre)`: sus colores; `mapaOjos`: la cabeza sin el hocico, donde se cosen los ojos.
   *  `liso`: la de los de «Semillas», sin fieltro ni puntadas; el rubor es una mancha. */
  constructor(d, mapa, C, mapaOjos = null, liso = false) {
    this.d = d; this.liso = liso; this.F = frente(mapa.medio, mapa.n, mapa.z); this.FO = mapaOjos ? frente(mapaOjos.medio, mapaOjos.n, mapaOjos.z) : this.F; this.grupo = new THREE.Group(); this.grupo.name = 'cara'; this.claves = {}; this.p = {}; this.uPupila = null;
    const tela = (n) => (liso ? matLiso(C(n)) : matFieltro(C(n), { fino: true })), gorda = (n) => (liso ? matLiso(C(n)) : matFieltro(C(n))), malla = (n, g, m, sombra = false) => { const o = new THREE.Mesh(g, m); o.name = n; o.castShadow = sombra; o.receiveShadow = true; o.frustumCulled = false; o.layers.set(CAPA.SIN_TINTA); this.grupo.add(o); this.p[n] = o; return o; };
    const hilos = (n, ms, m) => { const h = new Hilos(ms); malla(n, h.g, m).userData.h = h; }, hilo2 = (c) => (liso ? matLiso(C(c), { pelusa: 0.08 }) : matLana(C(c), { vueltas: 2, paso: 0.011 })), vidrio = matVidrio(C('iris')); this.uPupila = vidrio.userData.uPupila;
    for (const l of ['i', 'd']) { for (const [n, c] of [['marco', 'tinta'], ['esclera', 'esclera']]) malla(n + l, rejilla(30, 12), tela(c)); malla('iris' + l, rejilla(44, 9, true), vidrio); for (const [n, c] of [['parpado', 'parpado'], ['parpadob', d.ojo.parpado_bajo || 'parpado']]) malla(n + l, rejilla(30, 12), gorda(c), true); malla('lagrima' + l, rejilla(20, 10), matLiso(C('lagrima'))); hilos('pestana' + l, [44, ...(d.ojo.pestanas ? [12, 12] : [])], hilo2('tinta')); }
    const he = d.ceja.hebras || 1; hilos('cejas', Array(he * 2).fill(16), liso ? matLiso(C('ceja')) : matLana(C('ceja'), { vueltas: 3, paso: 0.011 })); if (d.rubor.w) for (const l of 'id') malla('rubor' + l, rejilla(20, 8), matLiso(C('rubor'))); else hilos('rubor', Array(6).fill(12), hilo2('rubor'));
    if (d.nariz) malla('nariz', rejilla(20, 12), gorda('nariz'), true);
    if (d.boca) { malla('boca', rejilla(36, 14), matLiso(C('boca'))); malla('apretada', rejilla(36, 14), tela('dientes')); malla('lengua', rejilla(24, 8), tela('lengua')); malla('dientes', rejilla(24, 8), tela('dientes')); hilos('labios', [34, 34], hilo2('tinta')); hilos('puntadas', [10, 10, 12, 12, 12], hilo2('tinta')); }
    if (d.pico) hilos('comisuras', [14, 14], hilo2('tinta'));
  }

  _lente(n, o) {                                             // una pieza entre dos curvas, cosida sobre la cabeza
    const m = this.p[n]; m.visible = true; const g = m.geometry, p = g.attributes.position.array, ao = g.attributes.oculta.array, F = o.F || this.F, nx = o.nx || 30, ny = o.ny || 12;
    for (let i = 0; i <= nx; i++) {
      const x = o.x0 + (o.x1 - o.x0) * cosU(i, nx), a = o.top(x), b = Math.min(a, o.bot(x)), pu = P6(cosU(i, nx)), fino = Math.min(1, (a - b) / 0.006);
      for (let j = 0; j <= ny; j++) { const v = cosU(j, ny), y = b + (a - b) * v, q = i * (ny + 1) + j, h = o.alto ? o.alto(x, y, a, b, v) : (o.domo ? o.domo(x, y) : 0) + o.base + o.grosor * pu * P6(v) * fino; F.pon(x, y, h, p, q * 3); ao[q] = o.alto ? 1 : 0.72 + 0.28 * pu * P6(v); }
    }
    g.computeVertexNormals(); sube(g);
  }

  /** Pone la cara: `e`, los números de `caraEn`. Devuelve cuánto se abre el pico, por si lo hay. */
  pon(e) {
    // cada pieza se rehace solo si cambia algo suyo. Se calcula con los números ya redondeados, los mismos de la clave: si no, lo que se ve dependía del fotograma
    // de antes, y el render se reparte entre máquinas (31-12-2026)
    const { d } = this, q = (x) => Math.round(x * 1e4) / 1e4, k = (...v) => v.map(q).join(), cambia = (n, c) => { if (this.claves[n] === c) return false; this.claves[n] = c; return true; };
    e = Object.fromEntries(Object.entries(e).map(([n, v]) => [n, typeof v === 'number' ? q(v) : v])); if (d.pico) e.inf = q(Math.max(e.inf, 0.23 * e.rie));
    for (const s of [-1, 1]) {
      const [cierra, mx, my] = [Math.min(1, Math.max(e.cierra, s > 0 ? e.guino : 0) * 1.07), e.mareo > 0.02 ? mezcla(e.mx, 0.34 * Math.cos(e.gira * s), e.mareo) : e.mx, e.mareo > 0.02 ? mezcla(e.my, 0.34 * Math.sin(e.gira * s), e.mareo) : e.my].map(q);
      if (cambia('ojo' + s, k(e.ojo, e.sup, e.inf, e.giro, cierra, e.curva, e.iris, mx, my, e.pestanea))) this._ojo(s, { ...e, cierra, mx, my });
      if (cambia('lagrima' + s, e.lagrima > 0.02 ? k(e.lagrima, e.t * 2) : '')) this._lagrima(s, e);
    }
    this.uPupila.value = e.pupila;
    if (cambia('cejas', k(e.cy, e.cg, e.ca, e.cG, e.una, Math.min(1.2, e.sup), e.giro, e.cierra, e.guino))) this._cejas(e);
    if (cambia('rubor', k(e.rubor, e.ab > 0.4 ? 1 : 0))) this._rubor(e);
    if (d.nariz && cambia('nariz', '1')) { const n = d.nariz, z = (x, y) => n.alto * r2(1 - (x / n.w) ** 2 - ((y - n.y) / n.h) ** 2); this._lente('nariz', { nx: 20, x0: -n.w, x1: n.w, top: (x) => n.y + n.h * r2(1 - (x / n.w) ** 2), bot: (x) => n.y - n.h * r2(1 - (x / n.w) ** 2), base: -0.002, grosor: 0, domo: z }); }
    if (d.boca && cambia('boca', k(e.w, e.c, e.lado, e.at, e.ab, e.n / 4, e.onda, e.dientes, e.rejilla))) this._boca(e);
    if (d.pico && cambia('pico', k(e.c, e.at + e.ab))) this._comisuras(e);
    return e.pico;
  }

  _ojo(s, e) {
    const O = this.d.ojo, l = s > 0 ? 'd' : 'i', cx = s * O.x, w = O.w * e.ojo, h = O.h * e.ojo, f = OJOS[O.forma], F = this.FO, alza = O.alza || 0, U = (x, an) => limita((x - cx) / an, -1, 1) * s;
    const top = (x) => O.y + h * f.top(U(x, w)), bot = (x) => O.y + h * f.bot(U(x, w)), dw = w * 1.16, dh = h * 1.16, ce = e.cierra, D = (O.domo ?? 0.013) * (1 - 0.5 * ce), domo = (x, y) => { const v = 1 - ((x - cx) / dw) ** 2 - ((y - O.y) / dh) ** 2; return v > 0 ? D * Math.sqrt(v) : 0; };
    const m = O.marco ?? 0.0042, wm = w + m, tm = (x, g = m) => O.y + (h + g) * f.top(U(x, wm)), bm = (x) => O.y + (h + m) * f.bot(U(x, wm));
    // hasta dónde llega cada párpado: `ya` el de arriba, `yb` el de abajo; se encuentran en `y0`, donde se cierra el ojo
    const y0 = (u) => O.y - 0.20 * h - e.curva * h * (u * u - 0.35) - e.giro * h * u * 0.35 * (1 - e.pestanea * 0.6), cae = mezcla(0.07, 0.24, suave(0.6, 0.95, e.sup)), ya = (x) => { const u = U(x, w); return mezcla(O.y + h * (2 * e.sup - 1) - e.giro * h * u * 0.62 - cae * h * u * u, y0(u), ce); }, yb = (x) => { const u = U(x, w); return mezcla(O.y + h * (f.bot(0) * (1 - 2 * e.inf) - 0.16 * u * u), y0(u), ce); };
    // el cerco y el blanco solo existen en lo que está abierto: enteros, asomaban en astillas por los lados del párpado (31-12-2026: la risa y el sueño, de cerca)
    const so = (x) => (1 - ce) * (0.0006 + 0.003 * r2(1 - U(x, w) ** 2)), hastaA = (g) => (x) => Math.min(g(x), ya(x) + so(x)), hastaB = (g) => (x) => Math.max(g(x), yb(x) - so(x));
    this._lente('marco' + l, { F, x0: cx - wm, x1: cx + wm, top: hastaA((x) => tm(x)), bot: hastaB(bm), base: alza, grosor: 0.0045, domo: (x, y) => domo(x, y) * 0.6 }); this._lente('esclera' + l, { F, x0: cx - w, x1: cx + w, top: hastaA(top), bot: hastaB(bot), base: alza + 0.003 * (1 - 0.4 * ce), grosor: 0.003 * (1 - 0.4 * ce), domo });
    // el iris: un botón de vidrio, recortado por la forma del ojo. Al cerrarse, el ojo se aplana: si no, los párpados quedaban como dos bultos
    { const g = this.p['iris' + l].geometry, p = g.attributes.position.array, uv = g.attributes.uv.array, r = O.iris * e.ojo * e.iris, ix = cx + e.mx * (w - r * 0.8) + s * (O.bizco ?? -0.03) * w, iy = O.y + e.my * (h - r * 0.5) + (O.sube ?? 0) * h, cabe = (x, y) => x > cx - w && x < cx + w && y < Math.min(top(x), ya(x) + 0.006 * (1 - ce)) && y > Math.max(bot(x), yb(x) - 0.006 * (1 - ce));
      for (let a = 0; a <= 44; a++) { const t = -(a / 44) * Math.PI * 2, c = Math.cos(t), sn = Math.sin(t); let R = r; for (let i = 0; i < 40 && !cabe(ix + c * R, iy + sn * R); i++) R -= r / 40;
        for (let i = 0; i <= 9; i++) { const v = Math.sin((i / 9) * Math.PI / 2) * R, x = ix + c * v, y = iy + sn * v, n = a * 10 + i; F.pon(x, y, domo(x, y) + alza + 0.0062 * (1 - 0.4 * ce) + 0.0055 * (1 - 0.7 * ce) * r2(1 - (v / r) ** 2 * 0.96), p, n * 3); uv[n * 2] = 0.5 + 0.5 * c * v / r; uv[n * 2 + 1] = 0.5 + 0.5 * sn * v / r; } }
      g.computeVertexNormals(); sube(g); }
    // los párpados: de la piel, por encima del vidrio
    const we = w * (O.pieza ? 1.05 : 1.18), lejos = O.pieza ? 1.07 : 1.30, bA = alza + mezcla(0.0098, 0.0056, ce);
    // cada uno es una media luna que acaba en punta donde su borde cruza el del ojo (cortado a pico, le salían dos cuernos). `v`: 1 el de arriba, -1 el de abajo
    const luna = (v, libre, aro, gordo) => {
      const tapa = (x) => (aro(x) - libre(x)) * v > 0.0004, llega = (lado) => { for (let i = 0; i <= 40; i++) { const u = 1 - i / 40; if (tapa(cx + lado * u * w)) return cx + lado * (u * w + (we - w) * suave(0.86, 1, u)); } return cx; }, a = llega(-1), b = llega(1), m = (a + b) / 2, half = Math.max(1e-4, (b - a) / 2);
      const orla = (x) => { const q = suave(0, 1, (Math.abs(x - cx) - w) / (we - w)), y = mezcla(aro(x), libre(x), q); return (v > 0 ? Math.max(y, libre(x)) : Math.min(y, libre(x))) + v * gordo * r2(1 - ((x - m) / half) ** 2); };
      return { a, b, m, half, orla, hay: b - a > 0.004 };
    };
    const lA = luna(1, ya, top, h * (lejos - 1) + 0.0015), lB = luna(-1, yb, bot, h * (mezcla(1.10, lejos, ce) - 1) + 0.0015);
    // nace de la piel (sin escalón) y engorda hacia su borde libre: `ab`, 1 si el libre es el de abajo
    const funde = (ab, L) => (x, y, a, b, v) => { const fuera = ab ? a : b, borde = ab ? top(x) : bot(x), sy = limita((y - borde) / (fuera - borde || 1)), sx = limita((Math.abs(x - L.m) / L.half - 0.66) / 0.34), t = limita(Math.hypot(sx, sy)), k = t * t * (3 - 2 * t), libre = ab ? 1 - v : v, canto = r2(1 - Math.max(0, (libre - 0.86) / 0.14) ** 2); return alza + domo(x, y) + (bA - alza + 0.0042 * canto) * (1 - k) - 0.0014 * k; };
    if (lA.hay) this._lente('parpado' + l, { F, x0: lA.a, x1: lA.b, top: lA.orla, bot: ya, alto: funde(true, lA) }); else this.p['parpado' + l].visible = false;
    if (lB.hay && (e.inf > 0.005 || ce > 0.01)) this._lente('parpadob' + l, { F, x0: lB.a, x1: lB.b, bot: lB.orla, top: (x) => Math.max(yb(x) + 0.0004, lB.orla(x)), alto: funde(false, lB) }); else this.p['parpadob' + l].visible = false;
    // la pestaña: el hilo del borde
    const H = this.p['pestana' + l].userData.h, cruza = r2(1 - limita((ya(cx) - O.y) / h, -1, 1) ** 2), a0 = Math.max(cruza, f.ala[0]) * (1 - 0.15 * ce), a1 = Math.max(cruza, f.ala[1]) * (1 - 0.15 * ce), P = [], raya = (x) => mezcla(limita(ya(x), bm(x), tm(x, m * 0.7)), ya(x), suave(0.7, 1, ce)), an = wm * a1; for (let i = 0; i <= 43; i++) { const u = mezcla(-a0, a1, cosU(i, 43)), x = cx + s * u * wm, y = raya(x); P.push(F.p(x, y, alza + 0.0052 + domo(x, y) + 0.0066 * suave(0.0004, 0.006, top(x) - ya(x)))); } if (s < 0) P.reverse();
    const afila = (t) => mezcla(0.42, 1, suave(0, 0.20, Math.min(t, 1 - t))); H.pon(0, P, (t) => mezcla(0.0033, 0.0040, ce) * afila(t));
    if (O.pestanas) for (let i = 0; i < 2; i++) { const x = cx + s * an * (0.64 + 0.28 * i), y = raya(x), l = O.pestanas === true ? 1 : O.pestanas, R = F.p(x, y, alza + 0.0065 + domo(x, y)), P2 = (dx, dy, dz) => R.clone().add(V(s * dx * l, dy * l, dz * l)); H.pon(1 + i, suaviza([R, P2(0.008 + 0.006 * i, 0.013 - 0.005 * i - 0.014 * ce, 0.004), P2(0.019 + 0.010 * i, 0.025 - 0.010 * i - 0.034 * ce, 0.005)]), (t) => 0.0050 - 0.0030 * t); }
    H.fin();
  }

  _cejas(e) {
    const c = this.d.ceja, O = this.d.ojo, F = this.F, H = this.p.cejas.userData.h, he = c.hebras || 1, alza = O.alza || 0;
    for (const s of [-1, 1]) for (let j = 0; j < he; j++) {
      const P = [], de = (j - (he - 1) / 2) * c.g * 1.25, ys = O.y + c.y + e.cy * (e.cy > 0 ? c.sube ?? 1 : 1) + (s > 0 ? e.una : 0);
      for (let i = 0; i <= 15; i++) { const v = (i / 15) * 2 - 1, x = s * (O.x + (c.dx || 0) + v * c.w), y = ys + de * (1 - 0.5 * Math.max(0, v)) - e.cg * c.w * v * 0.85 + e.ca * c.w * 0.42 * (1 - v * v) + (he > 1 ? 0.003 * Math.sin(i * 1.9 + j * 2) : 0), u = (x - s * O.x) / (O.w * 1.24), bajo = limita(1 - Math.hypot(u, (y - O.y) / (O.h * 1.30)) * 0.9, 0, 1); P.push(F.p(x, y, alza + (c.alto ?? 0.0035) + 0.026 * bajo)); }      // por encima de lo que abulta el párpado
      H.pon((s > 0 ? he : 0) + j, P, (t) => c.g * e.cG * (0.72 + 0.4 * Math.sin(Math.PI * Math.min(1, t * 0.9 + 0.1) ** 0.75)));
    }
    H.fin();
  }

  _rubor(e) {                                                // tres puntadas, siempre tres; en los lisos, una mancha
    const R = this.d.rubor, F = this.F;
    if (R.w) { for (const s of [-1, 1]) { const n = 'rubor' + (s > 0 ? 'd' : 'i'), a = R.w * (0.72 + 0.28 * e.rubor), b = R.h * e.rubor, x0 = s * R.x, y0 = R.y + (e.ab > 0.4 ? 0.006 : 0), c = (x) => r2(1 - ((x - x0) / a) ** 2); this.p[n].visible = e.rubor > 0.05; if (e.rubor > 0.05) this._lente(n, { nx: 20, ny: 8, x0: x0 - a, x1: x0 + a, top: (x) => y0 + b * c(x), bot: (x) => y0 - b * c(x), base: (R.alza || 0) - 0.0012, grosor: 0.0024 }); } return; }
    const H = this.p.rubor.userData.h, f = e.rubor; this.p.rubor.visible = f > 0.05; if (f <= 0.05) return;
    let n = 0; for (const s of [-1, 1]) for (let i = -1; i <= 1; i++) { const x = s * (R.x + i * 0.0145), y = R.y + (e.ab > 0.4 ? 0.008 : 0), b = (R.alza || 0) + 0.0016; H.pon(n++, suaviza([F.p(x - s * 0.0035, y - 0.0115 * f, b), F.p(x, y, b + 0.0008), F.p(x + s * 0.0035, y + 0.0115 * f, b)]), 0.0036); } H.fin();
  }

  _lagrima(s, e) {                                           // cae despacio, y vuelve a nacer
    const l = s > 0 ? 'd' : 'i', m = this.p['lagrima' + l]; if (e.lagrima <= 0.02) { m.visible = false; return; }
    const O = this.d.ojo, u = (e.t / 1.5 + (s > 0 ? 0.45 : 0)) % 1, tam = e.lagrima * limita(u / 0.25) * limita((1 - u) / 0.15), a = 0.0135 * Math.max(0.05, tam), x0 = s * (O.x + O.w * 0.40), y0 = O.y - O.h * 0.75 - 0.10 * Math.max(0, u - 0.25) ** 1.6 * 1.6 - 0.01;
    this._lente('lagrima' + l, { nx: 20, ny: 10, x0: x0 - a, x1: x0 + a, top: (x) => y0 + 0.026 * tam * (1 - (Math.abs(x - x0) / a) ** 0.62), bot: (x) => y0 - 0.0145 * tam * r2(1 - ((x - x0) / a) ** 2), base: (O.alza || 0) + 0.001, grosor: 0.009 * tam });
  }

  /** Dónde está el labio de arriba y el de abajo en cada `u`, de -1 a 1. */
  _labios(e) {
    const B = this.d.boca, W = B.w * e.w, H = B.h, x0 = B.w * e.lado, eje = (u) => B.y + e.c * W * 0.62 * (u * u - 0.45) + e.onda * H * 0.19 * Math.sin(u * Math.PI * 2.5) * (1 - 0.25 * u * u), g = (u) => r2(1 - Math.abs(u) ** e.n);
    return { W, H, x0, t: (u) => eje(u) + e.at * H * g(u), b: (u) => eje(u) - e.ab * H * g(u) };
  }

  _boca(e) {
    const B = this.d.boca, F = this.F, alza = B.alza || 0, r = B.r || 0.0036, { W, H, x0, t, b } = this._labios(e), u = (x) => limita((x - x0) / W, -1, 1), abre = (e.at + e.ab) * H, p = this.p, abierta = abre > 0.0035, dura = e.rejilla > 0.5;
    p.boca.visible = p.apretada.visible = p.lengua.visible = p.dientes.visible = false; const T = (x) => t(u(x)), Z = (x) => b(u(x));
    if (abierta) {
      this._lente(dura ? 'apretada' : 'boca', { nx: 36, ny: 14, x0: x0 - W, x1: x0 + W, top: T, bot: Z, base: alza + 0.0006, grosor: 0.0022 });
      if (!dura) {
        const baja = e.ab * H, wl = W * 0.60, yl = b(0) + baja * 0.44; if (baja > 0.012) this._lente('lengua', { nx: 24, ny: 8, x0: x0 - wl, x1: x0 + wl, top: (x) => Math.max(Z(x) + 0.002, yl + baja * 0.10 * Math.cos(((x - x0) / wl) * Math.PI)), bot: (x) => Z(x) + 0.0022, base: alza + 0.0022, grosor: 0.0050 });
        if (e.dientes > 0.15 && abre > 0.012) { const wd = W * 0.74, al = Math.min(H * 0.215, abre * 0.34) * Math.min(1, e.dientes); this._lente('dientes', { nx: 24, ny: 8, x0: x0 - wd, x1: x0 + wd, top: (x) => T(x) - 0.0008, bot: (x) => Math.max(Z(x), T(x) - al * r2(1 - Math.abs((x - x0) / wd) ** 6)), base: alza + 0.0018, grosor: 0.0040 }); }
      }
    }
    const L = p.labios.userData.h, tramo = (f, n) => [...Array(n + 1)].map((_, i) => { const q = (i / n) * 2 - 1; return F.p(x0 + W * q, f(q), alza + 0.0022); }); L.pon(0, tramo(t, 33), abierta ? r * 0.9 : r); L.pon(1, abierta ? tramo(b, 33) : null, r * 0.9); L.fin();
    const S = p.puntadas.userData.h, i = e.c > 0 ? 1 : -1; for (const s of [-1, 1]) { const x = x0 + s * W, y = t(s); S.pon(s > 0 ? 1 : 0, this.liso || (abierta && !dura) ? null : [F.p(x - s * 0.0045, y + 0.0065 * i, alza + 0.0022), F.p(x, y, alza + 0.0024), F.p(x + s * 0.0045, y - 0.0065 * i, alza + 0.0022)], 0.0028); }      // la puntada de la comisura
    [-0.5, 0, 0.5].forEach((q, j) => S.pon(2 + j, dura && abierta ? [F.p(x0 + W * q, t(q) - 0.002, alza + 0.004), F.p(x0 + W * q, b(q) + 0.002, alza + 0.004)] : null, 0.0019)); S.fin();
  }

  _comisuras(e) {                                            // las de un pico: la sonrisa, o el puchero, se cose a cada lado
    const P = this.d.pico, F = this.F, H = this.p.comisuras.userData.h, c = limita(e.c, -0.7, 0.8), ab = 0.006 * limita(e.at + e.ab); for (const s of [-1, 1]) H.pon(s > 0 ? 1 : 0, suaviza([F.p(s * (P.x - 0.016), P.y - 0.003 - ab, 0.0026), F.p(s * (P.x + 0.003), P.y + 0.006 * c - ab, 0.0030), F.p(s * (P.x + 0.016), P.y + 0.030 * c, 0.0026)], 14), 0.0036); H.fin();
  }
}
