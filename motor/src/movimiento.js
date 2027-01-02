// Cómo se mueve un cuerpo de verdad: personas y animales de cuatro patas. Todo es función pura del estado.
//
// Es para los personajes 3D nuevos (docs/PLAN-PERSONAJES.md, F5): hoy no lo lleva ninguno. Un actor lo usa si tiene `cuerpo: true`,
// y entonces reparto.js entiende también, en su estado inicial, `postura` (con `asiento`) y, en sus acciones:
//
//   postura: 'sentado' (+ asiento, dur)     pasa a esa postura por las de en medio; `asiento`, a qué altura se sienta, en metros
//   anda: [x, y, z] (+ corre, vel, dur)     arranca y frena, con los pies clavados en cada pisada
//   salta: 0.4 (+ hasta: [x, y, z], dur)    impulso (0,34 s), vuelo y amortiguación
//   tirate: [x, y, z]                       se lanza de plancha y queda bocabajo
//   cae: true | 'atras', levanta: true      de bruces o de espaldas; se levanta por pasos
//   coge: 'taza', de: [x, y, z] (+ mano)    alcanza la cosa en 0,5 s y se la lleva; hasta entonces está puesta en `de`
//   deja: [x, y, z]                         la deja ahí, y ahí se queda
//
//   - Andar y correr: cada pisada se clava en un sitio del suelo y no se mueve hasta que el pie se levanta. Los pasos se
//     cuadran con la distancia: se sale y se llega con los pies juntos, sin resbalar (27-12-2026: antes el cuerpo entero
//     subía y bajaba con los pies, y parecía que flotaba).
//   - Posturas: de pie, cuclillas, sentado (en un asiento), suelo, rodillas, tumbado y bocabajo; de una a otra se pasa por las de en medio.
//   - Saltar: se toma impulso, se vuela y se amortigua.
import { limita, mezcla } from './util.js';

export const suave = (a, b, x) => { const t = limita((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const PI = Math.PI;

/** Distancia recorrida (0..1) de un paseo que arranca y frena: `r`, la parte del tiempo de cada rampa. */
export function avance(k, r) {
  if (k <= 0) return 0; if (k >= 1) return 1;
  const v = 1 / (1 - r); return k < r ? (v * k * k) / (2 * r) : k > 1 - r ? 1 - (v * (1 - k) * (1 - k)) / (2 * r) : v * (k - r / 2);
}

/**
 * Una pata en la fase `f` (en ciclos) de un camino de `n` ciclos: { P, u, a, b }. P: dónde está el pie a lo largo del camino
 * (en ciclos); u: 0 apoyado, (0, 1) en el aire; a, b: de dónde a dónde va. `f0`: su turno en el ciclo; `w`: media zancada en el aire.
 */
export function pata(f, n, f0, w) {
  let P = 0, fin = 0; const v = [];
  for (let c = f0 - 1; c <= n + 1; c += 1) {
    const i = Math.max(0, c - w), j = Math.min(n, c + w), Q = limita(c + 0.5, 0, n);
    if (j <= i + 1e-6 || Q <= P + 1e-6) continue;
    v.push([i, j, P, Q]); P = Q; fin = j;
  }
  if (P < n - 1e-6) { const i = Math.max(fin, n - 1.3 * w); if (n - i > 0.35 * w || !v.length) v.push([i, n, P, n]); else v[v.length - 1][3] = n; }
  for (const [i, j, a, b] of v) { if (f < i) return { P: a, u: 0, a, b: a }; if (f < j) { const u = (f - i) / (j - i); return { P: mezcla(a, b, u * u * (3 - 2 * u)), u, a, b, i, j }; } }
  return { P: n, u: 0, a: n, b: n };
}

/** Los pasos de un paseo. `m`: { D, s, vel } (metros y m/s); `alto`: la persona. */
export function pasos(m, alto) {
  const corre = suave(1.35 * alto, 1.75 * alto, m.vel);
  const zancada = mezcla(0.3 * alto * Math.sqrt(limita(m.vel / (0.78 * alto), 0.5, 1.6)), limita(m.vel * 0.34, 0.5 * alto, 0.85 * alto), corre);
  const n = Math.max(1, Math.round(m.D / zancada)), f = (m.s / m.D) * n / 2, w = mezcla(0.2, 0.33, corre);      // n pasos: n / 2 ciclos
  return { corre, L: m.D / n, f, pies: [pata(f, n / 2, 0, w), pata(f, n / 2, 0.5, w)], ciclo: (2 * m.D) / n, n };
}
/** Lo mismo para cuatro patas: al trote (en diagonal) y, deprisa, al galope. `pies`, por el nombre de la pata: del(antera) o tra(sera), l o r. */
const TROTE = { dell: 0, delr: 0.5, trar: 0, tral: 0.5 }, GALOPE = { trar: 0, tral: 0.12, delr: 0.45, dell: 0.58 };
export function pasos4(m, alto) {
  const corre = suave(2.5 * alto, 3.6 * alto, m.vel), n = Math.max(1, Math.round((2 * m.D) / (mezcla(0.95, 1.8, corre) * alto)) / 2), f = (m.s / m.D) * n, w = mezcla(0.27, 0.34, corre), T = corre > 0.5 ? GALOPE : TROTE, pies = {};
  for (const q in T) pies[q] = pata(f, n, T[q], w);
  return { corre, f, n: 2 * n, pies, ciclo: m.D / n };
}
/** La altura de la cadera al andar, sin tirones: lo que dejan las piernas apoyadas (`tope(f)`), mirando un poco antes y un poco después. */
export function cadera(tope, f, n, paso = 0.045) {
  const v = []; for (let j = -4; j <= 4; j++) v.push(tope(limita(f + j * paso, 0, n / 2)));
  let r = 0; const w = [1, 2, 3, 2, 1]; for (let j = 0; j < 5; j++) r += w[j] * Math.min(v[j], v[j + 1], v[j + 2], v[j + 3], v[j + 4]); return r / 9;
}
/** El giro del pie según lo que el cuerpo le lleva de ventaja (`d`, en pasos): al apoyar, la punta arriba; al irse, el talón. */
export const talon = (d, corre) => 0.75 * suave(0.12, 0.62, d) * mezcla(1, 1.3, corre) - 0.32 * (1 - suave(-0.62, -0.36, d)) * mezcla(1, 0.4, corre);

// Posturas, en largos de pierna (de la cadera al tobillo). y, z: la cadera (altura sobre el suelo y atrás/delante) · incl: cuánto se
// inclina el tronco (radianes, + adelante) · col: se curva · cue: la cabeza · pz, py, px, pr: el pie (delante, alto, abierto, giro)
// · polo: hacia dónde va la rodilla · man: las manos descansan en las rodillas · alto: lo que ocupa (para la cámara)
export const POSTURAS = {
  pie: { y: null, z: 0, incl: 0, col: 0, cue: 0, pz: 0, py: 0, px: 0.9, pr: 0, polo: [0.12, 0.2, 1.6], man: 0, alto: 1 },
  cuclillas: { y: 0.4, z: -0.2, incl: 0.55, col: 0.4, cue: -0.65, pz: 0.02, py: 0, px: 1.3, pr: 0, polo: [0.5, 0.5, 1.6], man: 1, alto: 0.62 },
  sentado: { y: 'asiento', z: -0.5, incl: -0.04, col: 0.1, cue: -0.02, pz: 0.05, py: 0, px: 1, pr: 0, polo: [0.1, 1, 1.4], man: 1, alto: 0.78 },
  suelo: { y: 0.16, z: -0.4, incl: -0.22, col: 0.45, cue: -0.12, pz: 0.32, py: 0, px: 1.1, pr: 0, polo: [0.15, 1.8, 0.4], man: 1, alto: 0.5 },
  rodillas: { y: 0.57, z: 0.02, incl: 0.02, col: 0, cue: 0, pz: -0.46, py: 0.02, px: 1, pr: 1.25, polo: [0.1, -0.6, 1.6], man: 0, alto: 0.74 },
  tumbado: { y: 0.15, z: -0.5, incl: -1.52, col: 0, cue: 0.12, pz: 0.48, py: -0.03, px: 1.1, pr: -1.25, polo: [0.3, 1.6, 0], man: 0, alto: 0.2 },
  bocabajo: { y: 0.15, z: 0.4, incl: 1.5, col: -0.06, cue: -0.55, pz: -0.56, py: 0.045, px: 1.1, pr: 1.4, polo: [0.3, -1.6, 0], man: 0, alto: 0.2 },
  // solo de paso
  desplome: { y: 0.62, z: 0.1, incl: 0.75, col: 0.2, cue: -0.4, pz: -0.2, py: 0.02, px: 1, pr: 0.7, polo: [0.1, -0.3, 1.6], man: 0, alto: 0.7 },
  culada: { y: 0.42, z: -0.5, incl: -0.35, col: 0.3, cue: 0.2, pz: 0.15, py: 0.04, px: 1.2, pr: -0.3, polo: [0.2, 1.6, 0.8], man: 0, alto: 0.6 },
};
const VECINAS = { pie: ['cuclillas', 'sentado', 'rodillas'], cuclillas: ['pie', 'suelo', 'rodillas'], sentado: ['pie'], suelo: ['cuclillas', 'tumbado'], rodillas: ['pie', 'cuclillas', 'bocabajo'], tumbado: ['suelo'], bocabajo: ['rodillas'] };
const TRAMO = 0.5;
/** Por qué posturas se pasa de `a` a `b` (las dos incluidas). `cae`: a plomo. */
export function ruta(a, b, cae = false) {
  if (a === b) return [a];
  if (cae) return b === 'tumbado' ? [a, 'culada', b] : [a, 'desplome', b];
  const de = { [a]: null }, cola = [a];
  while (cola.length) { const x = cola.shift(); if (x === b) break; for (const v of VECINAS[x] || ['pie']) if (!(v in de)) { de[v] = x; cola.push(v); } }
  const r = []; for (let x = b; x; x = de[x]) r.unshift(x); return r[0] === a ? r : [a, b];
}
export const durPostura = (a, b, cae = false) => (cae ? 0.72 : a === b ? 0 : TRAMO * (ruta(a, b).length - 1) * (ruta(a, b).length > 2 ? 0.85 : 1.25));

/** La postura en un momento: `p`: { de, a, dt, cae, asiento }. `Y0`: la cadera de pie; `silla(m)`: la de un asiento de `m` metros. */
export function posturaEn(p, Y0, silla) {
  const R = ruta(p.de, p.a, p.cae), dur = p.dur ?? durPostura(p.de, p.a, p.cae), num = (n) => { const q = POSTURAS[n]; return { ...q, y: q.y === null ? Y0 : q.y === 'asiento' ? silla(p.asiento ?? 0.46) : q.y }; };
  let k = dur > 0 ? limita(p.dt / dur) : 1; k = p.cae ? k * k : k * k * (3 - 2 * k);
  const x = k * (R.length - 1), i = Math.min(R.length - 1, Math.floor(x)), A = num(R[i]), B = num(R[Math.min(R.length - 1, i + 1)]), q = x - i, r = {};
  for (const c in A) r[c] = c === 'polo' ? A.polo.map((v, j) => mezcla(v, B.polo[j], q)) : mezcla(A[c], B[c], q);
  // al caer, un rebote pequeño; y al levantar o bajar del todo, los pies no atraviesan el suelo
  if (p.cae && p.dt > dur && p.dt < dur + 0.3) r.y += 0.05 * Math.sin(((p.dt - dur) / 0.3) * PI);
  r.quieto = k >= 1; return r;
}

/** El salto en un momento: { baja: 0..1 (piernas dobladas), aire: 0..1 | -1, encoge, brazos: -1 atrás .. 1 arriba }. Al despegar, el
 *  cuerpo lleva la velocidad con que se estiran las piernas; al caer, las piernas la frenan: sin tirones. */
export const IMPULSO = 0.34, AMORTIGUA = 0.45;
export function saltoEn(s) {
  if (!s) return null;
  const { dt, vuelo } = s, u = (dt - IMPULSO) / vuelo, b = suave(0.17, IMPULSO + 0.45 * vuelo, dt), brazos = mezcla(-suave(0, 0.2, dt), 1, b);
  if (u < 0) { const k = dt / IMPULSO; return { baja: k < 0.55 ? suave(0, 0.55, k) : 1 - ((k - 0.55) / 0.45) ** 2, aire: -1, encoge: 0, brazos }; }
  if (s.plancha) return { baja: 0, aire: -1, encoge: 0, brazos: brazos * (1 - suave(0.7, 1.1, u)) };
  if (u < 1) return { baja: 0, aire: u, encoge: Math.sin(u * PI) ** 1.5, brazos: brazos * (1 - 0.7 * suave(0.5, 1, u)) };
  const k = (dt - IMPULSO - vuelo) / AMORTIGUA; if (k >= 1) return null;
  return { baja: k < 0.3 ? 0.95 * (1 - (1 - k / 0.3) ** 2) : 0.95 * (1 - suave(0.3, 1, k)), aire: -1, encoge: 0, brazos: 0.3 * (1 - suave(0, 1, k)) };
}
/** Cuánto tarda en el aire un salto de `h` metros (algo más lento que el de verdad: se lee mejor). */
export const vueloDe = (h) => Math.max(0.28, 2 * Math.sqrt((2 * h) / 8.2));

/** Coger o dejar algo: cuánto ha llegado la mano (0..1) a los `dt` segundos. */
export const TOCA = 0.5;
export const alcance = (dt) => (dt < 0 || dt > 2 * TOCA + 0.12 ? 0 : dt < TOCA ? suave(0, TOCA, dt) : dt < TOCA + 0.12 ? 1 : 1 - suave(TOCA + 0.12, 2 * TOCA + 0.12, dt));
