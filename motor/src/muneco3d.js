// Los muñecos cosidos: los personajes propios del estilo 3D. En el reparto, `{ muneco: 'catalejo' }`, y entienden lo mismo que cualquier otro
// actor (expresiones, poses, andar, objetos, habla) y además lo que pide un cuerpo de verdad (`cuerpo: true`; movimiento.js): posturas,
// pasos con los pies clavados, saltos con impulso y manos que cogen.
//
// El modelo lo hace la casa a partir de una ficha (motor/munecos/): piezas de fieltro, costuras, lana y un esqueleto en reposo. Aquí se cose
// la cara (caras3d.js) y se mueve. Todo es función del instante `t`: nada recuerda el fotograma anterior.
//
// En el modelo: metros, mirando a +Z; `d` es el lado derecho de quien mira (x > 0) e `i` el otro; en reposo ningún hueso está girado.
import * as THREE from './tres.js';
import { CAPA, matContacto } from './materiales.js';
import { CAPAS, matFieltro, matLana, matLiso, matPelusa } from './fieltro.js';
import { Cara, caraEn } from './caras3d.js';
import { GESTOS } from './manos3d.js';
import { creaObjeto, objeto3d } from './objetos3d.js';
import { TOCA, alcance, cadera, pasos, pata, posturaEn, saltoEn, suave, talon } from './movimiento.js';
import { azar, limita, mezcla, semillaDe } from './util.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion(), PI = Math.PI, RAD = PI / 180;
const EX = V(1, 0, 0), EY = V(0, 1, 0), EZ = V(0, 0, 1), _q1 = Q(), _m1 = new THREE.Matrix4();
const base3 = (y, z) => { const b = z.clone().addScaledVector(y, -z.dot(y)); if (b.lengthSq() < 1e-6) b.set(0, 0, 1).addScaledVector(y, -y.z); b.normalize(); return Q().setFromRotationMatrix(_m1.makeBasis(V().crossVectors(y, b), y, b)); };
const COMUNES = { tinta: '#2a1628', esclera: '#fff4e2', boca: '#5a1430', lengua: '#f2797a', dientes: '#fff6e6', lagrima: '#6cc3f0', hilo: '#ffe3ae', hilo2: '#f2a22b', etiqueta: '#f2a22b', nariz: '#4a2536', rubor: '#e0513f' };

const _bajados = new Map();
const baja = (url, como) => { if (!_bajados.has(url)) _bajados.set(url, fetch(url).then((r) => { if (!r.ok) throw new Error(`no está el muñeco ${url}: ¿se copió a la escena? (python herramientas/munecos.py trae <vídeo> <id>)`); return r[como](); })); return _bajados.get(url); };
const DONDE = './motor/munecos/';
const idDe = (nombre, def) => { if (!/^[a-z0-9_-]+$/.test(def.muneco || '')) throw new Error(`reparto, «${nombre}»: «${def.muneco}» no es el nombre de un muñeco`); return def.muneco; };

/** Cuánto tira cada hueso de un punto: los cuatro que más. Lo cerca que pasan, en gruesos del propio hueso; ya fuera de él, en gruesos de un brazo: si
 *  no, una barriga grande se quedaba con los brazos enteros (30 cm de «cerca») y al levantarlos se rompían por el hombro. */
function reparte(P, huesos, de, idx, w, i) {
  let n = 0; const id = [0, 0, 0, 0], ps = [0, 0, 0, 0];
  for (const h of huesos) {
    const b = de[h], ax = b.a[0] - b.de[0], ay = b.a[1] - b.de[1], az = b.a[2] - b.de[2], px = P[0] - b.de[0], py = P[1] - b.de[1], pz = P[2] - b.de[2], l2 = ax * ax + ay * ay + az * az || 1e-9, t = limita((px * ax + py * ay + pz * az) / l2), D = Math.hypot(px - ax * t, py - ay * t, pz - az * t), d = D < b.r ? D / b.r : 1 + (D - b.r) / Math.min(b.r, 0.045);
    let q = Math.max(d, 0.1) ** -5 * (1 - suave(1.5, 2.4, d)) + 1e-5 * Math.max(d, 0.1) ** -8; if (b.lado) q *= suave(-0.03, 0.022, P[0] * b.lado);      // una pierna no tira de la otra
    let k = 0; while (k < 4 && ps[k] >= q) k++; if (k > 3) continue; for (let j = 3; j > k; j--) { ps[j] = ps[j - 1]; id[j] = id[j - 1]; } ps[k] = q; id[k] = h; n = Math.min(4, n + 1);
  }
  const s = ps[0] + ps[1] + ps[2] + ps[3] || 1; if (!n) { id[0] = huesos[0]; ps[0] = 1; }
  for (let j = 0; j < 4; j++) { idx[i * 4 + j] = id[j]; w[i * 4 + j] = ps[j] / s; }
}

/** Los pesos de una pieza (los puntos v…v+m, con sus cuadros `q`), alisados por la propia tela: cada punto, a medias con sus vecinos. Donde cambiaban
 *  de golpe, en el hombro, al levantar el brazo el fieltro se plegaba a dientes. */
function alisa(id, w, v, m, q, veces = 14) {
  const col = new Map(), hs = []; for (let i = v * 4; i < (v + m) * 4; i++) if (w[i] > 0 && !col.has(id[i])) { col.set(id[i], hs.length); hs.push(id[i]); }
  const n = hs.length; if (n < 2) return; const D = new Float32Array(m * n), S = new Float32Array(m * n), g = new Float32Array(m), L = q.length;
  for (let i = 0; i < m; i++) for (let j = 0; j < 4; j++) { const x = w[(v + i) * 4 + j]; if (x > 0) D[i * n + col.get(id[(v + i) * 4 + j])] += x; }
  for (let a = 0; a < L; a += 4) for (let j = 0; j < 4; j++) { g[q[a + j]]++; g[q[a + ((j + 1) & 3)]]++; }
  for (let r = 0; r < veces; r++) {
    S.fill(0); for (let a = 0; a < L; a += 4) for (let j = 0; j < 4; j++) { const A = q[a + j] * n, B = q[a + ((j + 1) & 3)] * n; for (let k = 0; k < n; k++) { S[A + k] += D[B + k]; S[B + k] += D[A + k]; } }
    for (let i = 0; i < m; i++) { const f = 0.5 / (g[i] || 1); for (let k = 0; k < n; k++) D[i * n + k] = 0.5 * D[i * n + k] + f * S[i * n + k]; }
  }
  for (let i = 0; i < m; i++) {                              // y vuelven a quedar los cuatro que más
    const o = (v + i) * 4, a = [0, 0, 0, 0], p = [0, 0, 0, 0]; for (let b = 0; b < n; b++) { const x = D[i * n + b]; let k = 0; while (k < 4 && p[k] >= x) k++; if (k > 3) continue; for (let j = 3; j > k; j--) { p[j] = p[j - 1]; a[j] = a[j - 1]; } p[k] = x; a[k] = hs[b]; }
    const s = p[0] + p[1] + p[2] + p[3] || 1; for (let j = 0; j < 4; j++) { id[o + j] = a[j]; w[o + j] = p[j] / s; }
  }
}

/** Cuánto vuelve la cabeza hacia la cámara quien tiene el cuerpo a `d` radianes de ella: de perfil se le perdería la cara. De espaldas, nada. */
export const haciaCamara = (d) => Math.sign(d) * Math.min(Math.abs(d), 1.5) * 0.40 * (1 - suave(1.8, 2.5, Math.abs(d)));

/** Un modelo, ya en mallas: { d, huesos, mallas: [{ color, pelusa, geo }], hilos: [{ color, geo, lana }], mapa }. */
const _hechos = new Map();
async function modelo(id) {
  if (_hechos.has(id)) return _hechos.get(id);
  const d = await baja(DONDE + id + '.json', 'json'), b = await baja(DONDE + id + '.bin', 'arrayBuffer'), [ox, oy, oz] = d.desde, G = d.grano;
  const sitio = ([i, n]) => { const u = new Uint16Array(b, i, n), f = new Float32Array(n); for (let k = 0; k < n; k += 3) { f[k] = ox + u[k] * G; f[k + 1] = oy + u[k + 1] * G; f[k + 2] = oz + u[k + 2] * G; } return f; }, normal = ([i, n]) => { const u = new Int8Array(b, i, n), f = new Float32Array(n); for (let k = 0; k < n; k += 3) { const l = Math.hypot(u[k], u[k + 1], u[k + 2]) || 1; f[k] = u[k] / l; f[k + 1] = u[k + 1] / l; f[k + 2] = u[k + 2] / l; } return f; };
  const huesos = d.huesos.map((h) => ({ ...h, lado: /^(muslo|pierna|pie|brazo|ante)_/.test(h.n) ? (h.n.endsWith('_d') ? 1 : -1) : 0 })), por = new Map(), P = [0, 0, 0];
  for (const p of d.piezas) { const k = p.color + (p.pelusa === false ? '|liso' : ''); if (!por.has(k)) por.set(k, []); por.get(k).push(p); }
  const cerca = new Map(), casilla = (x, y, z) => ((Math.floor(x / 0.02) + 512) << 20) | ((Math.floor(y / 0.02) + 512) << 10) | (Math.floor(z / 0.02) + 512);      // los puntos de las piezas con varios huesos, por casillas de 2 cm: sus costuras tiran como ellos
  const mallas = [...por].map(([k, ps]) => {                 // las piezas de un mismo color, en una malla: menos que pintar
    const n = ps.reduce((a, p) => a + p.p[1] / 3, 0), nq = ps.reduce((a, p) => a + p.q[1] / 4, 0), pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), oc = new Float32Array(n), id4 = new Uint8Array(n * 4), w4 = new Float32Array(n * 4), ix = new Uint32Array(nq * 6); let v = 0, i = 0;
    for (const p of ps) {
      const x = sitio(p.p), a = new Uint8Array(b, p.a[0], p.a[1]), q = new Uint16Array(b, p.q[0], p.q[1]), m = x.length / 3; pos.set(x, v * 3); nor.set(normal(p.n), v * 3);
      for (let j = 0; j < m; j++) { oc[v + j] = a[j] / 255; P[0] = x[j * 3]; P[1] = x[j * 3 + 1]; P[2] = x[j * 3 + 2]; reparte(P, p.huesos, huesos, id4, w4, v + j); }
      if (p.huesos.length > 1) { alisa(id4, w4, v, m, q); const c = p.huesos.join(); if (!cerca.has(c)) cerca.set(c, new Map()); const G2 = cerca.get(c); for (let j = 0; j < m; j++) { const h = casilla(x[j * 3], x[j * 3 + 1], x[j * 3 + 2]); if (!G2.has(h)) G2.set(h, []); G2.get(h).push([x[j * 3], x[j * 3 + 1], x[j * 3 + 2], id4, w4, v + j]); } }
      const D = (s, t) => { const e = x[s * 3] - x[t * 3], f = x[s * 3 + 1] - x[t * 3 + 1], g = x[s * 3 + 2] - x[t * 3 + 2]; return e * e + f * f + g * g; };
      for (let j = 0; j < q.length; j += 4) { const [A, B, C, E] = [q[j], q[j + 1], q[j + 2], q[j + 3]], c = D(A, C) <= D(B, E) ? [A, B, C, A, C, E] : [A, B, E, B, C, E]; for (const s of c) ix[i++] = v + s; }
      v += m;
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); g.setAttribute('oculta', new THREE.BufferAttribute(oc, 1)); g.setAttribute('skinIndex', new THREE.BufferAttribute(id4, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(w4, 4)); g.setIndex(new THREE.BufferAttribute(ix, 1));
    const [color, liso] = k.split('|'); return { color, pelusa: !liso, geo: g };
  });
  const comoLaTela = (P, hs, id, w) => {                      // los pesos del punto de la tela que tiene más cerca
    const G2 = cerca.get(hs.join()); let d = 1e9, c = null; if (G2) for (let a = -1; a < 2; a++) for (let b2 = -1; b2 < 2; b2++) for (let e = -1; e < 2; e++) for (const t of G2.get(casilla(P[0] + a * 0.02, P[1] + b2 * 0.02, P[2] + e * 0.02)) || []) { const q = (t[0] - P[0]) ** 2 + (t[1] - P[1]) ** 2 + (t[2] - P[2]) ** 2; if (q < d) { d = q; c = t; } }
    if (!c) return false; for (let j = 0; j < 4; j++) { id[j] = c[3][c[5] * 4 + j]; w[j] = c[4][c[5] * 4 + j]; } return true;
  };
  const J = {}, r = azar(17), r3 = azar(29), Vs = (a) => [...Array(a.length / 3)].map((_, i) => V().fromArray(a, i * 3));
  for (const c of d.costuras) {                              // puntadas: cortas, hundidas en las puntas y con aire entre una y otra
    const j = (J['0|' + c.hilo] ??= new Junta(huesos, comoLaTela)), p = Vs(sitio(c.p)), n = Vs(normal(c.n));
    for (let i = 0; i + 1 < p.length; i++) { const a = p[i], m = n[i].clone().add(n[i + 1]).normalize(), t = p[i + 1].clone().sub(a), l = t.length(), lado = V().crossVectors(m, t).normalize().multiplyScalar((r() - 0.5) * 0.0022); if (l < 1e-5) continue;
      j.tubo([0.17, 0.27, 0.5, 0.73, 0.83].map((u, h) => a.clone().addScaledVector(t, u).addScaledVector(m, [-0.0022, 0.0006, 0.0021, 0.0006, -0.0022][h]).add(lado)), Math.min(0.0029, l * 0.15), c.huesos, 6, () => 1, r()); }
  }
  for (const h of d.hebras) {
    const j = (J['1|' + h.color] ??= new Junta(huesos)), claro = 0.80 + 0.2 * r3(), l = h.r, R = typeof l === 'number' ? () => l : (t) => { let i = 0; while (i < l.length - 2 && t > l[i + 1][0]) i++; const u = limita((t - l[i][0]) / (l[i + 1][0] - l[i][0])), s = u * u * (3 - 2 * u); return l[i][1] + (l[i + 1][1] - l[i][1]) * s; };
    j.tubo(Vs(sitio(h.p)), R, h.huesos, 10, (t) => claro * (0.86 + 0.14 * t), r3() * 0.05);
  }
  const [mapa, mapaOjos] = [d.mapa, d.mapa_ojos].map((m) => (m ? { medio: m.medio, n: m.n, z: Float32Array.from(new Int16Array(b, m.z[0], m.z[1]), (x) => x / 1e4) } : null));
  const m = { d, huesos, mallas, hilos: Object.entries(J).map(([k, j]) => ({ lana: k[0] === '1', color: k.slice(2), geo: j.geo() })), mapa, mapaOjos }; _hechos.set(id, m); return m;
}

/** Muchos tubos pequeños en una sola malla, cada punto con sus huesos. */
class Junta {
  constructor(huesos, pesos = null) { this.h = huesos; this.pesos = pesos; this.p = []; this.n = []; this.uv = []; this.a = []; this.i = []; this.b = []; this.w = []; }
  tubo(pts, r, huesos, L, ao, giroUV) {
    const d = [0]; for (let k = 1; k < pts.length; k++) d.push(d[k - 1] + pts[k].distanceTo(pts[k - 1])); const L0 = d[d.length - 1], R = typeof r === 'function' ? r : () => r, ra = R(0), rb = R(1); let redondo = false, D = d;
    if (L0 > 2.4 * (ra + rb)) {                              // con sitio, los cabos son redondos
      const en = (x) => { let k = 1; while (k < d.length - 1 && d[k] < x) k++; return pts[k - 1].clone().lerp(pts[k], limita((x - d[k - 1]) / (d[k] - d[k - 1] || 1))); }, c = [0.03, 0.15, 0.45, 1]; D = [...c.map((q) => q * ra), ...d.filter((x) => x > ra * 1.3 && x < L0 - rb * 1.3), ...c.map((q) => L0 - q * rb).reverse()]; pts = D.map(en); redondo = true;
    }
    const b = this.p.length / 3, m = pts.length, T = V(), N = V(), B = V(), id = [0, 0, 0, 0], w = [0, 0, 0, 0]; T.copy(pts[1]).sub(pts[0]).normalize(); N.set(0, 0, 1); if (Math.abs(T.z) > 0.9) N.set(1, 0, 0); N.addScaledVector(T, -N.dot(T)).normalize();
    for (let k = 0; k < m; k++) {
      T.copy(pts[Math.min(k + 1, m - 1)]).sub(pts[Math.max(k - 1, 0)]).normalize(); N.addScaledVector(T, -N.dot(T)).normalize(); B.crossVectors(T, N); const pk = [pts[k].x, pts[k].y, pts[k].z]; if (!(this.pesos && huesos.length > 1 && this.pesos(pk, huesos, id, w))) reparte(pk, huesos, this.h, id, w, 0);
      const t = D[k] / L0, e = redondo ? Math.min(D[k] / ra, (L0 - D[k]) / rb) : 1, h = R(t) * (redondo ? (e < 1 ? Math.sqrt(Math.max(0, 1 - (1 - e) ** 2)) : 1) : k === 0 || k === m - 1 ? 0.02 : k === 1 || k === m - 2 ? 0.82 : 1), q = redondo ? [-2.4, -1.4, -0.5][k] ?? [2.4, 1.4, 0.5][m - 1 - k] ?? 0 : k === 0 ? -0.9 : k === m - 1 ? 0.9 : 0, o = ao(t);
      for (let j = 0; j <= L; j++) { const a = (j / L) * PI * 2, c = Math.cos(a), s = Math.sin(a), x = N.x * c + B.x * s, y = N.y * c + B.y * s, z = N.z * c + B.z * s, nx = x + T.x * q, ny = y + T.y * q, nz = z + T.z * q, l = Math.hypot(nx, ny, nz); this.p.push(pts[k].x + x * h, pts[k].y + y * h, pts[k].z + z * h); this.n.push(nx / l, ny / l, nz / l); this.uv.push(D[k] + giroUV, j / L); this.a.push(o); this.b.push(...id); this.w.push(...w); }
    }
    for (let k = 0; k < m - 1; k++) for (let j = 0; j < L; j++) { const q = b + k * (L + 1) + j; this.i.push(q, q + 1, q + L + 1, q + 1, q + L + 2, q + L + 1); }
  }
  geo() { const g = new THREE.BufferGeometry(), f = (a, n) => new THREE.Float32BufferAttribute(a, n); g.setAttribute('position', f(this.p, 3)); g.setAttribute('normal', f(this.n, 3)); g.setAttribute('uv', f(this.uv, 2)); g.setAttribute('oculta', f(this.a, 1)); g.setAttribute('skinIndex', new THREE.Uint8BufferAttribute(this.b, 4)); g.setAttribute('skinWeight', f(this.w, 4)); g.setIndex(this.i); return g; }
}

let _etq = null;
function etiqueta(color) {                                   // la firma de la casa: un engranaje bordado en una etiqueta doblada
  const c = document.createElement('canvas'); c.width = 256; c.height = 176; const g = c.getContext('2d', { willReadFrequently: true }); g.fillStyle = color; g.fillRect(0, 0, 256, 176); g.strokeStyle = g.fillStyle = '#241a35'; g.lineWidth = 7; g.setLineDash([17, 11]); g.strokeRect(17, 17, 222, 142); g.setLineDash([]);
  g.beginPath(); for (let i = 0; i < 16; i++) { const a = (i / 16) * PI * 2, R = i % 2 ? 40 : 52; g.lineTo(128 + Math.cos(a - 0.2) * R, 88 + Math.sin(a - 0.2) * R); g.lineTo(128 + Math.cos(a + 0.2) * R, 88 + Math.sin(a + 0.2) * R); } g.closePath(); g.fill(); g.fillStyle = color; g.beginPath(); g.arc(128, 88, 19, 0, 7); g.fill(); g.getImageData(0, 0, 1, 1);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return matLiso('#ffffff', { mapa: t, dosCaras: true });
}

// Las poses, pensadas para brazos cortos y barrigas grandes. En largos de brazo desde el hombro: [hacia fuera, arriba, delante]; `panza`: sobre
// la barriga, [grados desde el centro, altura de -1 a 1, separación]; `cara`: junto a la cabeza, en medias cabezas desde su centro. `codo`: hacia
// dónde va. `g`: el gesto (manos3d.js); `p`: a dónde mira la palma; `d`: hacia dónde apuntan los dedos, si no siguen al brazo.
const CUELGA = { cuelga: true, g: 'relajada', p: 'dentro' };
const POSES = {
  abajo: { a: CUELGA, b: CUELGA },
  jarras: { a: { panza: [80, -0.30, 0.02], codo: [1, 0.1, -0.7], g: 'puno', p: 'dentro' }, b: 'a' },
  senalar: { a: { t: [0.62, 0.10, 0.74], g: 'senala', p: 'abajo' }, b: CUELGA },
  arriba: { a: { t: [0.52, 0.84, 0.12], g: 'abierta', p: 'frente' }, b: 'a' },
  sostener: { a: { panza: [24, 0.30, 0.10], codo: [0.6, -0.8, -0.1], g: 'abierta', p: 'arriba' }, b: CUELGA },
  teclear: { a: { panza: [26, 0.12, 0.13], codo: [0.7, -0.5, -0.2], g: 'garra', p: 'abajo', d: 'frente', mov: 'teclas' }, b: 'a' },
  empujar: { a: { t: [0.12, 0.10, 0.95], g: 'abierta', p: 'frente', d: 'arriba' }, b: 'a' },
  cruzados: { a: { panza: [-12, 0.38, 0.075], codo: [1, -0.5, 0.3], g: 'relajada', p: 'atras' }, b: { panza: [-12, 0.22, 0.045], codo: [1, -0.5, 0.3], g: 'relajada', p: 'atras' } },
  saludar: { a: { t: [0.66, 0.72, 0.26], g: 'abierta', p: 'frente', d: 'arriba', mov: 'saludo' }, b: CUELGA },
  pensar: { a: { cara: [0.42, -0.86, 0.92], codo: [0.7, -0.8, 0.1], g: 'puno', p: 'atras', d: 'arriba' }, b: { panza: [-2, 0.26, 0.05], codo: [1, -0.5, 0.2], g: 'relajada', p: 'atras' } },
  encoger: { a: { t: [0.76, 0.06, 0.44], codo: [0.3, -1, -0.2], g: 'abierta', p: 'arriba' }, b: 'a', hombros: 1 },
  taparse: { a: { cara: [0.42, 0.02, 1.16], codo: [0.9, -0.4, 0.3], g: 'plana', p: 'atras', d: 'arriba' }, b: 'a' },
  celebrar: { a: { t: [0.58, 0.80, 0.14], g: 'puno', p: 'frente', mov: 'festejo' }, b: 'a' },
  atras: { a: { panza: [158, -0.10, 0.03], codo: [1, 0, -0.6], g: 'relajada', p: 'frente' }, b: 'a' },
  ofrecer: { a: { t: [0.20, 0.0, 0.92], g: 'abierta', p: 'arriba', d: 'frente' }, b: 'a' },
  llamar: { a: { cara: [1.10, -0.18, 0.30], codo: [0.9, -0.7, 0.1], g: 'puno', p: 'dentro', d: 'arriba' }, b: CUELGA },
  frotar: { a: { panza: [10, 0.28, 0.085], codo: [1, -0.5, 0.1], g: 'plana', p: 'atras', mov: 'frote' }, b: 'a' },
  rascar: { a: { cara: [0.98, 0.55, 0.25], codo: [1, 0.2, 0.1], g: 'garra', p: 'dentro', d: 'arriba', mov: 'rasca' }, b: CUELGA },
  alto: { a: { t: [0.22, 0.30, 0.86], g: 'plana', p: 'frente', d: 'arriba' }, b: CUELGA },
  abrir: { a: { t: [0.90, 0.20, 0.34], g: 'abierta', p: 'frente' }, b: 'a' },
};
export const POSES_3D = Object.freeze(Object.keys(POSES));
const HACIA = (n, s) => ({ dentro: V(-s, 0, 0), frente: V(0, 0, 1), atras: V(0, 0, -1), arriba: V(0, 1, 0), abajo: V(0, -1, 0) }[n]);

export class Muneco3D {
  /** Lo carga y lo monta. `def`: { muneco: 'catalejo', altura? (m), colores?: { principal: '#…' } }. */
  static async crear(nombre, def) { return new Muneco3D(nombre, def, await modelo(idDe(nombre, def))); }
  /** Lo que hace falta para saber dónde está y qué hace, sin montarlo ni tarjeta gráfica (los labios, motor/herramientas/labios.mjs). */
  static async medida(nombre, def) { return Muneco3D._mide(def, await baja(DONDE + idDe(nombre, def) + '.json', 'json')); }
  static _mide(def, d) {
    const M = d.medidas, altura = def.altura ?? d.talla ?? M.alto, k = altura / M.alto, cab = 2.12 * M.radio[0] * k, cue = 2 * (M.hombro[0] + 0.5 * (M.brazo + M.ante) + 0.06) * k;
    return { altura, cuerpo: true, brio: 0.86 * (d.brio ?? 1), cabezaMide: M.cabeza, abre: 46, cuello: haciaCamara, cabe: { detalle: cab * 0.72, primer: cab * 1.22, medio: Math.max(cab * 1.35, cue * 1.05), americano: cue * 1.25, entero: cue * 1.4 } };      // `cabe`: lo ancho que hay que ver en cada plano
  }

  constructor(nombre, def, m) {
    this.nombre = nombre; this.id = def.muneco; Object.assign(this, Muneco3D._mide(def, m.d)); this.semilla = semillaDe(nombre); this.m = m; const d = m.d, M = (this.M = d.medidas); this.k0 = this.altura / M.alto; this.aspecto = def; this.cosas = {};
    const r = azar(this.semilla + 5); this.parpadeos = []; let t = r.entre(0.3, 2); while (t < 600) { this.parpadeos.push(t); t += r.entre(1.2, 3.8); }
    const col = { ...COMUNES, ...d.colores, ...(def.colores || {}) }, C = (this.C = (n) => { const c = col[n] ?? (n === 'parpado' ? col.piel ?? col.principal : n === 'ceja' ? col.segundo : null); if (!c) throw new Error(`${d.nombre}: falta el color «${n}»`); return c; });
    const liso = d.acabado === 'liso';                       // «Semillas»: sin fieltro, sin lana y sin costuras
    this.grupo = new THREE.Group(); this.grupo.name = 'muneco:' + nombre; this.raiz = new THREE.Group(); this.grupo.add(this.raiz);
    // los huesos: en reposo, ninguno girado
    this.H = {}; const bones = m.huesos.map((h) => { const b = new THREE.Bone(); b.name = h.n; const P = h.p >= 0 ? m.huesos[h.p] : null; b.position.set(h.de[0] - (P ? P.de[0] : 0), h.de[1] - (P ? P.de[1] : 0), h.de[2] - (P ? P.de[2] : 0)); this.H[h.n] = { b, p0: V(...h.de), a0: V(...h.a), l0: b.position.clone(), q: Q(), p: V(...h.de), padre: P ? P.n : null }; return b; });
    m.huesos.forEach((h, i) => (h.p >= 0 ? bones[h.p] : this.raiz).add(bones[i])); this.orden = m.huesos.map((h) => h.n); this.raiz.updateMatrixWorld(true); this.esqueleto = new THREE.Skeleton(bones);
    const piel = (g, mat, n) => { const o = new THREE.SkinnedMesh(g, mat); o.name = n; o.castShadow = o.receiveShadow = true; o.frustumCulled = false; o.layers.set(CAPA.SIN_TINTA); this.raiz.add(o); o.bind(this.esqueleto, new THREE.Matrix4()); return o; };
    for (const p of m.mallas) {
      piel(p.geo, p.pelusa ? matFieltro(C(p.color)) : matLiso(C(p.color)), p.color);
      if (p.pelusa) { const g = new THREE.InstancedBufferGeometry(); g.index = p.geo.index; g.attributes = p.geo.attributes; g.instanceCount = CAPAS; const o = piel(g, matPelusa(C(p.color)), 'pelusa'); o.castShadow = false; o.renderOrder = 1; }
    }
    for (const h of m.hilos) piel(h.geo, liso ? matLiso(C(h.color)) : matLana(C(h.color), h.lana ? {} : { vueltas: 2, paso: 0.0065 }), h.lana ? 'lana' : 'costura').castShadow = h.lana;
    // la cara va con la cabeza
    this.cara = new Cara({ ...d.cara }, m.mapa, C, m.mapaOjos, liso); this.cara.grupo.position.copy(V(...M.centro)).sub(this.H.cabeza.p0); this.H.cabeza.b.add(this.cara.grupo);
    if (d.etiqueta) { const e = d.etiqueta, L = 0.064 * e.esc, h = 0.046 * e.esc, g = new THREE.PlaneGeometry(L, h, 12, 1), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const u = p.getX(i) / L + 0.5; p.setZ(i, 0.006 * Math.sin(u * PI * 1.1)); p.setX(i, p.getX(i) + L / 2); } g.computeVertexNormals(); g.setAttribute('oculta', new THREE.BufferAttribute(new Float32Array(p.count).fill(1), 1));
      const o = new THREE.Mesh(g, (_etq ??= etiqueta(C('etiqueta')))); o.position.set(...e.en).sub(this.H[e.hueso].p0); o.rotation.set(0, (e.ry - 62) * RAD, -0.12); o.castShadow = o.receiveShadow = true; o.layers.set(CAPA.SIN_TINTA); o.frustumCulled = false; this.H[e.hueso].b.add(o); }
    this.contacto = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-PI / 2), matContacto()); this.contacto.layers.set(CAPA.SIN_TINTA); this.contacto.renderOrder = 2; this.grupo.add(this.contacto);
    // lo que se repite al moverlo
    this.Lp = M.muslo + M.pierna; this.Lb = M.brazo + M.ante; this.R = V(...M.torso); this.tc = V(0, M.pecho, 0); this.rest = {};
    for (const l of 'di') { const s = l === 'd' ? 1 : -1, H = this.H, y = H['mano_' + l].a0.clone().sub(H['mano_' + l].p0).normalize(), z = V(-s * Math.sin(42 * RAD), -Math.cos(42 * RAD), 0); z.addScaledVector(y, -z.dot(y)).normalize(); this.rest[l] = { y, z, q: base3(y, z).invert(), cuelga: this._cuelga(s) }; }
    { let n = 0; while (this.H['cola' + (n + 1)]) n++; this.punta = n ? m.huesos.filter((h) => h.n.startsWith('cola')).map((h) => V(...h.a)).sort((a, b) => a.y - b.y)[0].sub(this.H.cadera.p0) : null; }      // lo más bajo de la cola, desde la cadera
    this.cabezaR = V(...M.radio); this.sobra = Math.max(0, M.radio[2] - M.torso[2]) / Math.max(0.2, M.centro[1] - M.cadera);
  }

  /** El brazo que cuelga: lo más pegado al cuerpo que deja la barriga. */
  _cuelga(s) {
    const h = V(...this.M.hombro), g = this.M.brazos * 0.92; for (let a = 4; a < 74; a += 1) { const d = V(Math.sin(a * RAD), -Math.cos(a * RAD), 0.10).normalize(); if ([0.55, 0.7, 0.85, 1, 1.2].every((u) => { const p = h.clone().addScaledVector(d, this.Lb * u); return p.x > this._tronco(p.y)[0] + g; })) return V(d.x * s, d.y, d.z); } return V(s * 0.9, -0.4, 0.1).normalize();
  }
  /** El tronco a la altura `y`: [medio ancho, lo que sobresale por delante, y por detrás]. */
  _tronco(y) { const p = this.M.perfil, n = p.length, u = limita((y - p[0][0]) / (p[n - 1][0] - p[0][0])) * (n - 1), i = Math.min(n - 2, Math.floor(u)), t = u - i; return [1, 2, 3].map((k) => mezcla(p[i][k], p[i + 1][k], t)); }
  /** Un punto sobre la barriga: `az`, grados desde el centro hacia el lado `s`; `h`, altura; `sep`, a cuánto. */
  _panza(s, az, h, sep) { const y = this.tc.y + h * this.R.y, [w, d, t] = this._tronco(y), a = az * RAD, c = Math.cos(a); return V(s * Math.sin(a) * (w + sep), y, c * ((c > 0 ? d : t) + sep)); }

  parpadeo(t) { const p = this.parpadeos; let lo = 0, hi = p.length - 1; while (lo < hi) { const m = (lo + hi + 1) >> 1; if (p[m] <= t) lo = m; else hi = m - 1; } const k = (t - p[lo]) / 0.2; return k >= 0 && k < 1 ? Math.sin(k * PI) ** 0.7 : 0; }

  // ---- huesos: primero se decide cada uno en el marco del modelo, y al final se pasa a su padre
  _lleva(n) { const x = this.H[n], P = x.padre ? this.H[x.padre] : null; if (P) { x.q.copy(P.q); x.p.copy(x.l0).applyQuaternion(P.q).add(P.p); } else { x.q.identity(); x.p.copy(x.p0); } return x; }
  _gira(n, eje, ang) { this.H[n].q.premultiply(_q1.setFromAxisAngle(eje, ang)); return this.H[n]; }
  /** Dos huesos (a, b) hasta `T`, con el codo o la rodilla hacia `polo`; si no llega, da de sí hasta `tope` veces su largo: es de trapo. */
  _dos(a, b, c, T, polo, tope = 1) {
    const H = this.H, A = H[a].p; let l1 = H[b].l0.length(), l2 = H[c].l0.length(); const d = T.clone().sub(A); let L = Math.max(1e-4, d.length()); const m0 = (l1 + l2) * 0.95, hueco = (l1 + l2) * 0.048;
    if (L > m0) { const q = m0 + hueco * (1 - Math.exp(-(L - m0) / hueco)), da = Math.min(tope, Math.max(1, L / (l1 + l2))); l1 *= da; l2 *= da; const z = Math.min(L, q * da); d.multiplyScalar(z / L); L = z; }      // casi estirado, se frena: la rodilla no da el latigazo
    L = Math.max(L, Math.abs(l1 - l2) + 0.01); const u = d.clone().normalize(), p = polo.clone().sub(A); p.addScaledVector(u, -p.dot(u)); if (p.lengthSq() < 1e-8) p.set(0, 0, 1); p.normalize();
    const co = limita((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), -1, 1), codo = u.clone().multiplyScalar(co * l1).addScaledVector(p, Math.sqrt(1 - co * co) * l1), fin = A.clone().addScaledVector(u, L);
    const apunta = (n, m, hacia) => { const x = H[n], ahora = H[m].l0.clone().applyQuaternion(x.q).normalize(); x.q.premultiply(_q1.setFromUnitVectors(ahora, hacia)); };
    apunta(a, b, codo.clone().normalize()); H[b].q.copy(H[a].q); H[b].p.copy(A).add(codo); apunta(b, c, fin.clone().sub(H[b].p).normalize()); H[c].q.copy(H[b].q); H[c].p.copy(fin);
  }
  _huesos() { for (const n of this.orden) { const X = this.H[n], P = X.padre ? this.H[X.padre] : null; if (P) { const qi = _q1.copy(P.q).invert(); X.b.position.copy(X.p).sub(P.p).applyQuaternion(qi); X.b.quaternion.copy(qi).multiply(X.q); } else { X.b.position.copy(X.p); X.b.quaternion.copy(X.q); } } }
  _aModelo(p, destino = V()) { return destino.copy(p).applyMatrix4(this.inv); }
  /** Dónde está una pisada, en el marco del modelo: `a`, el pie en su camino; (x0, z0), su sitio bajo el cuerpo en reposo. */
  _pisa(e, ande, a, y, x0, z0) {
    const m = e.marcha, yaw = e.yaw ?? 0, k = this.raiz.scale.y, gira = (q) => Math.atan2(Math.sin(q), Math.cos(q)), borde = (c) => c <= 1e-6 || c >= ande.n / 2 - 1e-6, sale = borde(a.a) ? e.yaw0 : e.yawVa, llega = borde(a.b) ? e.yaw0 : e.yawVa, py = (sale ?? yaw) + (gira(llega - sale) || 0) * suave(0, 1, a.u), r = (a.P * ande.ciclo) / m.D;
    const P = V(m.A[0] + (m.B[0] - m.A[0]) * r + Math.cos(py) * x0 * k + Math.sin(py) * z0 * k, y, m.A[2] + (m.B[2] - m.A[2]) * r - Math.sin(py) * x0 * k + Math.cos(py) * z0 * k); return { p: this._aModelo(P), ry: gira(py - yaw) };
  }

  /** `e`: el estado (reparto.js, `evaluarActor`, más el giro que pone motor.js). */
  actualizar(e, camara) {
    this.grupo.visible = e.visible !== false; if (!this.grupo.visible) return;
    const H = this.H, M = this.M, [x, y, z] = e.pos, k = this.k0 * (e.escala ?? 1), Lp = this.Lp, yaw = e.yaw ?? 0, sv = (q) => suave(0, 1, q);
    // en su sitio del plató. Los botes del dibujo plano, aquí, a la mitad: con cuerpo, parecían saltos
    this.raiz.position.set(x, y + e.salto, z); this.raiz.rotation.set(0, yaw, 0); this.raiz.rotateZ(e.rotZ || 0); this.raiz.scale.set(k * (1 + (e.estiraX - 1) * 0.5), k * (1 + (e.estiraY - 1) * 0.5), k * (1 + (e.estiraX - 1) * 0.5)); this.raiz.updateMatrixWorld(true); this.inv = (this.inv || new THREE.Matrix4()).copy(this.raiz.matrixWorld).invert();
    const F = caraEn(e.expresion, e.expresionDe, e.expK ?? 1, { labios: e.labios, parpadeo: e.parpadeo, t: e.t, mira: [0.05 * Math.sin(Math.floor(e.t * 0.8 + this.semilla) * 12.9), (e.cara?.[1] ?? 0) * 0.5] }), habla = e.labios ? e.labios.habla : e.boca ? 1 : 0; if (!e.labios && e.boca) { F.ab = Math.max(F.ab, 0.7 * e.boca); F.at = Math.max(F.at, 0.12 * e.boca); F.onda = 0; F.rejilla = 0; }
    const ande = e.marcha ? pasos(e.marcha, Lp * k * 2.35) : null, brinco = saltoEn(e.salta), kA = e.marcha ? sv(e.marcha.dt / 0.35) * sv((e.marcha.dur - e.marcha.dt) / 0.35) : 0, corre = ande ? ande.corre * kA : 0, tob = M.tobillo, cad0 = M.cadera;

    // la postura; al coger algo bajo, además se agacha. En sus medidas: con la barriga y la cabeza que tiene no se hunde en el suelo
    const bajoT = 0.24 * this.R.y, silla = (m) => (m / k + bajoT) / Lp, P = posturaEn(e.postura || { de: 'pie', a: 'pie', dt: 99 }, cad0 / Lp, silla), mete = (n, w) => { if (w <= 0) return; const q = posturaEn({ de: n, a: n, dt: 9 }, cad0 / Lp, () => 0); for (const c in P) if (c !== 'quieto') P[c] = c === 'polo' ? P.polo.map((v, i) => mezcla(v, q.polo[i], w)) : mezcla(P[c], q[c], w); }, enPie = (e.postura?.a ?? 'pie') === 'pie';
    let coge = 0, punto = null;
    if (e.mano3) {
      coge = alcance(e.mano3.dt); const ob = e.objeto || Object.keys(e.puestos || {})[0], info = ob && objeto3d(ob); punto = this._aModelo(V(e.mano3.punto[0], e.mano3.punto[1] + (info ? info.base : 0), e.mano3.punto[2]));
      const falta = limita((M.hombro[1] - 0.55 * this.Lb - punto.y) / (0.8 * M.hombro[1])); if (enPie) { mete('cuclillas', coge * falta * 0.8); P.incl += coge * 0.30; } else P.incl += coge * 0.2;
    }
    if (brinco) { P.y -= brinco.baja * 0.3; P.z -= brinco.baja * 0.10; P.incl += brinco.baja * 0.45; P.cue -= brinco.baja * 0.35; }
    const tumba = suave(0.9, 1.4, Math.abs(P.incl)); if (tumba > 0) { P.incl -= Math.sign(P.incl) * tumba * this.sobra * 0.85; P.y = Math.max(P.y, tumba * (this.R.z * 0.98) / Lp); } P.y = Math.max(P.y, (bajoT + 0.004) / Lp * (1 - tumba));

    // los pies: al andar, clavados en su pisada; al girar parado, uno detrás de otro
    const pies = {};
    for (const l of 'di') {
      const s = l === 'd' ? 1 : -1, p0 = H['pie_' + l].p0, q = { x: p0.x * P.px / 0.9 * (P.px > 1 ? 1.15 : 1), y: p0.y + P.py * Lp, z: p0.z + P.pz * Lp, rx: P.pr, ry: 0, aire: 0 };
      if (ande) {
        const a = ande.pies[l === 'd' ? 0 : 1], u = a.u, lat = (c) => (c <= 1e-6 || c >= ande.n / 2 - 1e-6 ? 1 : mezcla(0.84, 0.62, ande.corre)), S = this._pisa(e, ande, a, y + tob * k, p0.x * mezcla(lat(a.a), lat(a.b), sv(u)), p0.z); q.x = S.p.x; q.z = S.p.z; q.ry = S.ry;
        const orden = (c, f) => talon((f - c) * 2, ande.corre) * 0.7 * (c > 1e-6 && c < ande.n / 2 - 1e-6 ? 1 : c <= 1e-6 ? (f > 0.02 ? 1 : 0) : 0);
        if (u > 0) { q.rx = mezcla(orden(a.a, a.i) * mezcla(1, 1.5, Math.sin(Math.min(1, u * 1.6) * PI)), orden(a.b, a.j), suave(0.25, 0.95, u)); q.aire = Math.sin(u * PI); q.y += Lp * mezcla(0.16, 0.34, ande.corre) * Math.sin(u ** 0.85 * PI) ** 1.5; } else q.rx = orden(a.P, ande.f);
      } else if (e.giroDt < 0.6 && enPie) { const f0 = l === 'd' ? 0 : 0.42, u = limita((e.giroDt / 0.55 - f0) / 0.58); q.y += 0.12 * Lp * Math.sin(u * PI); }
      if (brinco && brinco.aire >= 0) { const c = brinco.encoge; q.y += (0.26 * c - 0.03) * Lp; q.z += (-0.12 * c + s * 0.06 * c) * Lp; q.rx += 0.6 * (1 - suave(0.55, 0.95, brinco.aire)) * suave(0, 0.12, brinco.aire); }
      if (Math.abs(q.rx) > 1e-3 && !(Math.abs(P.pr) > 0.2)) { const dz0 = q.rx > 0 ? 0.075 : -0.04, dy = p0.y - 0.012, dz = -dz0, c = Math.cos(q.rx), sn = Math.sin(q.rx), ny = dy * c - dz * sn, nz = dy * sn + dz * c; q.y += ny - dy; q.z += (nz - dz) * Math.cos(q.ry); q.x += (nz - dz) * Math.sin(q.ry); }      // de puntillas gira sobre la punta; de talón, sobre el talón
      pies[l] = q;
    }

    // la cadera: lo bastante baja para que las dos piernas lleguen, y con el vaivén de quien anda con las piernas cortas
    const inc = (e.inclinacion || 0) * RAD + (ande ? kA * mezcla(0.03, 0.20, ande.corre) : 0), quieto = (1 - kA) * (enPie && !brinco ? 1 : 0), fz = ande ? 2 * PI * ande.f : 0, contonea = ande ? kA * mezcla(0.105, 0.05, ande.corre) : 0; let cad = P.y * Lp;
    if (ande) { const mm = 0.985 * Lp, c0 = cad - 0.012 * Lp * kA, dn = ande.ciclo / k, w0 = mezcla(0.2, 0.33, ande.corre), tope = (f) => { let r = c0; for (const f0 of [0, 0.5]) { const a = pata(f, ande.n / 2, f0, w0); if (a.u > 0) continue; const zz = (a.P - f) * dn; r = Math.min(r, tob + Math.sqrt(Math.max(0.0025, mm * mm - zz * zz))); } return r; }; cad = cadera(tope, ande.f, ande.n) + kA * ande.corre * 0.05 * Lp * -Math.cos(2 * fz); }
    const mx = 0.010 * Math.sin(e.t * 0.8 + this.semilla % 6) * quieto - contonea * 0.22 * Math.cos(fz) * M.pecho * 0.5, C0 = H.cadera; this._lleva('cadera'); C0.p.set(mx, cad + 0.02 * Math.cos(P.incl), P.z * Lp + 0.02 * Math.sin(P.incl));

    // el tronco, casi de una pieza: un muñeco no tiene cintura
    const zl = (l) => (ande ? limita((pies[l].z - P.z * Lp) / (0.6 * Lp), -1, 1) * kA : 0), bal = (zl('d') - zl('i')) / 2, resp = 0.012 * Math.sin((e.t / 3.4) * 2 * PI), dePelvis = mezcla(0.7, 1, tumba), res = P.incl * (1 - dePelvis) + P.col * 0.6 + 0.6 * inc, bote = habla * 0.012 * Math.sin(e.t * 7.3);
    this._gira('cadera', EY, -0.14 * bal); this._gira('cadera', EX, P.incl * dePelvis + 0.4 * inc); this._gira('cadera', EZ, contonea * Math.cos(fz)); for (const [n, w] of [['lomo', 0.5], ['pecho', 0.5]]) { this._lleva(n); this._gira(n, EX, res * w + resp * w + bote * w); this._gira(n, EY, 0.30 * bal * w); this._gira(n, EZ, -contonea * 0.55 * Math.cos(fz) * w); }
    const deTodo = limita(P.incl + P.col, -0.2, 0.9) * (1 - tumba) + inc, aCam = Math.atan2(camara.position.x - x, camara.position.z - z) - yaw, gira = (e.cara?.[0] ?? 0) * 0.16 * (enPie ? 1 : 0.5) + haciaCamara(Math.atan2(Math.sin(aCam), Math.cos(aCam))) * (1 - tumba); this._lleva('cabeza');
    this._gira('cabeza', EX, -0.55 * deTodo + 0.75 * P.cue + coge * 0.22 - (e.cara?.[1] ?? 0) * 0.28 + F.baja * 0.42 + 0.015 * Math.sin(e.t * 1.7) + habla * 0.035 * Math.sin(e.t * 6.1)); this._gira('cabeza', EY, -0.14 * bal + gira); this._gira('cabeza', EZ, -F.ladea * 0.26 + 0.020 * Math.sin(e.t * 0.9 + 1) + habla * 0.022 * Math.sin(e.t * 3.7 + 2) - contonea * 0.4 * Math.cos(fz + 0.5));

    // piernas
    for (const l of 'di') {
      const s = l === 'd' ? 1 : -1, q = pies[l], h = this._lleva('muslo_' + l).p.clone(), po = P.polo, cuelga = ande || brinco ? 0 : suave(1.04, 1.3, Math.hypot(q.y - h.y, q.z - h.z) / Lp);
      if (cuelga > 0) { q.y = mezcla(q.y, h.y - 0.30 * Lp, cuelga); q.z = mezcla(q.z, h.z + 0.90 * Lp, cuelga); q.rx = mezcla(q.rx, -0.35, cuelga); }      // en una silla no le llegan los pies al suelo: las piernas, por delante
      this._dos('muslo_' + l, 'pierna_' + l, 'pie_' + l, V(q.x, q.y, q.z), h.clone().add(V(s * (po[0] + 0.10) * Lp + 0.4 * (q.x - h.x), po[1] * Lp * 0.6, po[2] * Lp)), 1.12);
      H['pie_' + l].q.setFromAxisAngle(EY, q.ry).multiply(_q1.setFromAxisAngle(EX, q.rx));
    }

    this._brazos(e, { P, ande, zl, corre, kA, brinco, coge, punto, tumba, enPie });
    this._extras(e, F, { ande, fz, kA, brinco, habla });
    this._huesos(); this.grupo.updateMatrixWorld(true); this._objetos(e);
    const cs = (1 - limita(e.salto / 1.2, 0, 0.6)) * k, pm = H.lomo.p.clone().applyMatrix4(this.raiz.matrixWorld), kc = Math.max(tumba, limita(-P.z * 1.2)); this.contacto.position.set(mezcla(x, pm.x, kc), y + 0.012, mezcla(z, pm.z, kc)); this.contacto.rotation.y = yaw; this.contacto.scale.set(M.pisa[0] * cs, 1, mezcla(M.pisa[1], M.pisa[1] * 2.2, tumba) * cs);
  }

  _brazos(e, { P, ande, zl, corre, kA, brinco, coge, punto, tumba, enPie }) {
    const H = this.H, L = this.Lb, Tq = H.pecho.q.clone(), con = (p) => p.sub(H.pecho.p0).applyQuaternion(Tq).add(H.pecho.p), cabeza = (p) => p.multiply(this.cabezaR).add(V(...this.M.centro)).sub(H.cabeza.p0).applyQuaternion(H.cabeza.q).add(H.cabeza.p);
    const der = e.mano !== 'izq', lleva = e.objeto && objeto3d(e.objeto) ? e.objeto : null, info = lleva ? objeto3d(lleva) : null;
    const pose = (n) => { const p = POSES[n]; if (!p) throw new Error(`pose desconocida: «${n}» (${POSES_3D.join(', ')})`); return p; };
    /** La mano de una pose, en este cuerpo: { T, polo, y, z (dedos y palma), g, cuelga }. */
    const destino = (n, l, s) => {
      const p = pose(n), act = (s > 0) === der, o = act || p.b === 'a' ? p.a : p.b, h0 = H['brazo_' + l].p0, t = e.t; let T, polo = V(s * 0.55, -0.55, -0.35); if (o.codo) polo = V(s * o.codo[0], o.codo[1], o.codo[2]);
      if (o.cuelga) { T = con(h0.clone().addScaledVector(this.rest[l].cuelga, L * 0.955)); polo = V(s * 0.5, -0.1, -1); }
      else if (o.panza) T = con(this._panza(s, ...o.panza)); else if (o.cara) T = cabeza(V(s * o.cara[0], o.cara[1], o.cara[2])); else T = con(h0.clone().add(V(s * o.t[0], o.t[1], o.t[2]).multiplyScalar(L * (o.t.length > 3 ? o.t[3] : 0.96))));
      let y = o.d ? HACIA(o.d, s) : null, z = HACIA(o.p, s), ex = 0;
      if (o.mov === 'saludo') { ex = 0.42 * Math.sin(t * 9.5); T.add(V(s * 0.05 * L * Math.sin(t * 9.5), 0, 0).applyQuaternion(Tq)); }
      if (o.mov === 'teclas') T.add(V(0, 0.05 * L * Math.max(0, Math.sin(t * 17 + (s > 0 ? 0 : 2.4))), 0)); if (o.mov === 'festejo') T.add(V(0, 0.09 * L * Math.sin(t * 8.5 + (s > 0 ? 0 : 0.6)), 0)); if (o.mov === 'frote') T.add(V(0.045 * L * s * Math.sin(t * 11), 0.05 * L * s * Math.sin(t * 11), 0)); if (o.mov === 'rasca') T.add(V(0, 0.05 * L * Math.sin(t * 16), 0));
      return { T, polo, y, z: z.applyQuaternion(o.cara ? H.cabeza.q : Tq), yq: o.cara ? H.cabeza.q : Tq, ex, g: o.g, cuelga: o.cuelga ? 1 : 0 };
    };
    const ab = (pose(e.pose).hombros ? e.poseK ?? 1 : 0) * 0.10 * L;
    for (const l of 'di') {
      const s = l === 'd' ? 1 : -1, B = this._lleva('brazo_' + l); B.p.y += ab; const hom = B.p, D = destino(e.pose, l, s), D0 = e.poseDe && e.poseK < 1 ? destino(e.poseDe, l, s) : null, kk = D0 ? sv01(e.poseK) : 1, libre = D0 ? mezcla(D0.cuelga, D.cuelga, kk) : D.cuelga, mio = lleva && (s > 0) === der, cuelgaCosa = mio && info.tipo === 'cuelga';
      D.polo.applyQuaternion(Tq); if (D0) { D0.polo.applyQuaternion(Tq); const a = D0.T.clone().sub(hom), b = D.T.clone().sub(hom), la = a.length(), lb = b.length(), op = (1 - a.dot(b) / (la * lb || 1)) / 2; a.divideScalar(la).lerp(b.divideScalar(lb), kk).addScaledVector(V(s * 0.45, 0, 1).applyQuaternion(Tq).normalize(), 3.2 * kk * (1 - kk) * op).normalize(); D.T.copy(hom).addScaledVector(a, mezcla(la, lb, kk)); D.polo.lerpVectors(D0.polo, D.polo, kk); }      // de una pose a otra, la mano hace un arco por delante del cuerpo
      if (libre > 0) {
        const rueda = (g) => { for (const p of [D.T]) p.sub(hom).applyAxisAngle(EX, g).add(hom); D.polo.applyAxisAngle(EX, g * 0.7); };
        if (ande) { D.T.lerp(hom.clone().add(V(s * 0.10, -0.30, 0.42).multiplyScalar(L)), corre * libre * (cuelgaCosa ? 0 : 1)); rueda(zl(l) * mezcla(0.42, 0.78, corre) * libre * (cuelgaCosa ? 0.25 : 1)); D.T.add(V(s * 0.09 * L * kA * libre, 0.03 * L * kA * libre, 0)); }      // al andar, cada brazo al contrario que su pierna y algo abiertos
        const des = P.man * libre * (cuelgaCosa ? 0 : 1); if (des > 0) { const r = H['pierna_' + l].p, m = H['muslo_' + l].p.clone().lerp(r, 0.8).add(V(s * 0.012, 0.062, 0.01)); D.T.lerp(m, des); D.polo.lerp(V(s, -0.2, -0.3), des); }      // sentado, las manos descansan en las rodillas
        if (tumba > 0) { const boca = P.incl > 0; D.T.lerp(V(s * (this.R.x + 0.5 * L), 0.045, hom.z + (boca ? 0.45 * L : -0.1 * L)), tumba * libre); D.polo.lerp(V(s, 0.3, 0), tumba * libre); }
        if (brinco) { const w = brinco.brazos; rueda((w < 0 ? -w * 0.75 : -w * 2.2) * libre); D.T.add(V(s * 0.12 * L * Math.abs(w) * libre, 0, 0)); }
        if (e.postura?.cae && !P.quieto) D.T.lerp(hom.clone().add(V(s * 0.75, 0.55, 0.5).multiplyScalar(L)), Math.sin(limita(e.postura.dt / 0.72) * PI) ** 2 * libre);
      }
      if (mio && !cuelgaCosa && D.cuelga) D.T.lerp(con(this._panza(s, 58, -0.05, 0.12)), 0.75 * kk);
      let c = 0; if (coge > 0 && (s > 0) === (e.mano3.mano !== 'izq')) { c = coge; const v = punto.clone().sub(hom).normalize(); D.T.lerp(punto.clone().addScaledVector(v, -0.6 * this.M.mano), c); D.polo.lerp(V(s * 0.7, -0.4, -0.3), c); }
      const w = [[D.T.x, this.R.x * 1.06 + 0.045], [D.T.y - H.lomo.p.y, this.R.y + 0.03], [D.T.z - H.lomo.p.z, this.R.z * 1.06 + 0.045]], dentro = Math.sqrt(w.reduce((a, [p, r]) => a + (p / r) ** 2, 0)); if (dentro < 1 && dentro > 0.05 && tumba < 0.5) { D.T.set(w[0][0] / dentro, H.lomo.p.y + w[1][0] / dentro, H.lomo.p.z + w[2][0] / dentro); }      // la mano no se mete en la barriga
      if (tumba < 0.5) D.T.y = Math.max(D.T.y, 0.072);      // ni en el suelo
      if (this.M.melena) {                                  // ni detrás del pelo: quien tiene la cabeza más ancha que los brazos largos, los sube por fuera
        const c0 = cabeza(V(0, 0, 0)), v = (D.T.y - c0.y) / (this.cabezaR.y * 1.25), w2 = this.M.melena + 0.045, x = D.T.x - c0.x, falta2 = Math.abs(v) < 1 && D.T.z - c0.z < this.cabezaR.z ? w2 * Math.sqrt(1 - v * v) - s * x : 0;
        if (falta2 > 0) { D.T.x += s * falta2; const q = D.T.clone().sub(hom), h2 = (1.16 * L) ** 2 - q.x * q.x - q.z * q.z; if (q.y > 0 && q.lengthSq() > (1.16 * L) ** 2) D.T.y = hom.y + Math.sqrt(Math.max(0.0025, h2)); }
      }
      { const q = D.T.clone().sub(hom); hom.y += 0.11 * L * suave(-0.1, 0.85, q.y / L); }      // el hombro sube con el brazo
      this._dos('brazo_' + l, 'ante_' + l, 'mano_' + l, D.T, hom.clone().add(D.polo), 1.22 + 0.5 * c);      // a coger, el brazo da de sí: es de trapo, y hay barrigas que no dejan llegar
      // la mano: dedos y palma hacia donde pide el gesto; parte del giro lo pone el antebrazo
      const dir = H['mano_' + l].p.clone().sub(H['ante_' + l].p).normalize(), orienta = (X) => { const yy = X.y ? X.y.clone().applyQuaternion(X.yq).lerp(dir, 0.3).normalize() : dir.clone(); const q = base3(yy, X.z); if (X.ex) q.premultiply(Q().setFromAxisAngle(V(0, 0, 1).applyQuaternion(X.yq), -s * X.ex)); return q; }, qm = orienta(D); let G1 = GESTOS[D.g], G0 = D0 ? GESTOS[D0.g] : G1;
      if (D0) qm.copy(orienta(D0).slerp(qm, kk)); if (libre > 0) { const p = P.man * libre; if (p > 0.05 && !mio) qm.slerp(base3(V(0, 0.14, 1).lerp(dir, 0.2).normalize(), V(0, -1, 0)), p); }
      if (mio) { qm.copy(base3(dir, cuelgaCosa ? HACIA('dentro', s) : V(-s, 0, 0.25).applyQuaternion(Tq))); G1 = G0 = GESTOS.agarra; } else if (c) { qm.slerp(base3(dir, V(-s * 0.6, -0.6, 0.2)), c); if (e.mano3.coge ? e.mano3.dt < TOCA : e.mano3.dt > TOCA) G1 = c > 0.3 ? GESTOS.garra : G1; }
      const R = this.rest[l], qw = qm.clone().multiply(R.q), rel = qw.clone().multiply(H['mano_' + l].q.clone().invert()), pr = V(rel.x, rel.y, rel.z).dot(dir), tw = Q().set(dir.x * pr, dir.y * pr, dir.z * pr, rel.w).normalize(); H['ante_' + l].q.premultiply(Q().slerp(tw, 0.5)); H['mano_' + l].q.copy(qw);
      // los dedos: hacia la palma. Las plumas se doblan la mitad: son largas
      const palma = R.z.clone().applyQuaternion(qw), pl = this.M.pluma ? (mio ? 0.8 : 0.5) : 0.92, vuela = 0.05 * Math.sin(e.t * 2.1 + s);
      ['ind', 'med', 'men'].forEach((n, j) => { const i = this.M.manopla ? 0 : [0, 1, 3][j], a = mezcla(G0.dedos[i][0], G1.dedos[i][0], kk), b = mezcla(G0.dedos[i][1], G1.dedos[i][1], kk), ab2 = mezcla(G0.abre, G1.abre, kk) * (this.M.pluma ? 1.5 : 0.9); for (const [m, ang] of [[1, a], [2, b]]) { const N = `${n}_${l}${m}`, X = this._lleva(N), d = X.a0.clone().sub(X.p0).normalize().applyQuaternion(X.q); X.q.premultiply(_q1.setFromAxisAngle(V().crossVectors(d, palma).normalize(), ang * pl + vuela * (m === 1 ? 0.6 : 0.3))); if (m === 1 && ab2) X.q.premultiply(_q1.setFromAxisAngle(palma, s * (j - 1) * ab2)); } });
      const ci = mezcla(G0.pulgar[1], G1.pulgar[1], kk), hacia = H['men_' + l + '1'].l0.clone().sub(H['ind_' + l + '1'].l0).normalize().applyQuaternion(qw); for (const m of [1, 2]) { const X = this._lleva(`pul_${l}${m}`), d = X.a0.clone().sub(X.p0).normalize().applyQuaternion(X.q); X.q.premultiply(_q1.setFromAxisAngle(V().crossVectors(d, palma.clone().multiplyScalar(0.7).add(hacia)).normalize(), ci * (m === 1 ? 0.45 : 0.5) * pl)); }
    }
  }

  /** Orejas, copete, cola y pico: lo que en un muñeco también actúa. */
  _extras(e, F, { ande, fz, kA, brinco, habla }) {
    const H = this.H, t = e.t, se = this.semilla % 7, cq = H.cabeza.q, gi = e.giroDt < 1.4 ? Math.sin(e.giroDt * 10) * Math.exp(-3.2 * e.giroDt) : 0, vy = brinco && brinco.aire >= 0 ? brinco.aire - 0.35 : 0, paso = ande ? kA * Math.sin(2 * fz - 0.6) : 0, ej = (x, y, z) => V(x, y, z).applyQuaternion(cq);
    for (const l of 'di') if (H['oreja_' + l + '1']) {
      const s = l === 'd' ? 1 : -1, X = this._lleva('oreja_' + l + '1'), d0 = X.a0.clone().sub(X.p0), cae = d0.y < 0.01, o = F.orejas * (s > 0 ? 1 : 0.92) + 0.05 * Math.sin(t * 1.9 + se + s), sacude = 0.10 * paso + 0.16 * gi - 0.25 * vy + 0.03 * habla * Math.sin(t * 8.1 + s), k1 = cae ? 0.62 * Math.max(0, o) - 0.10 * Math.max(0, -o) + Math.abs(sacude) : -0.62 * Math.max(0, -o) + 0.10 * Math.max(0, o);
      X.q.premultiply(_q1.setFromAxisAngle(ej(0, 0, 1), s * k1 + (cae ? 0 : sacude * 0.6))); X.q.premultiply(_q1.setFromAxisAngle(ej(1, 0, 0), (cae ? 0 : -0.28 * Math.max(0, -o)) + 0.5 * sacude)); this._lleva('oreja_' + l + '2'); this._gira('oreja_' + l + '2', ej(0, 0, 1), s * (cae ? 0.35 * o : -0.45 * Math.max(0, -o)) + 0.8 * sacude * (cae ? s : 1)); this._gira('oreja_' + l + '2', ej(1, 0, 0), -0.6 * sacude);
    }
    if (H.copete) { this._lleva('copete'); this._gira('copete', ej(0, 0, 1), 0.30 * Math.max(0, F.cresta) - 0.34 * Math.max(0, -F.cresta) + 0.08 * paso + 0.12 * gi + 0.02 * Math.sin(t * 1.6 + se)); this._gira('copete', ej(1, 0, 0), -0.18 * F.cresta + 0.10 * paso - 0.22 * vy + 0.05 * habla * Math.sin(t * 6.1 + 1)); }
    const Cq = H.cadera.q; if (this.punta && !(brinco && brinco.aire >= 0)) { const d = this.punta.clone().sub(H.cola1.l0).applyQuaternion(Cq), b = H.cola1.l0.clone().applyQuaternion(Cq).add(H.cadera.p), falta = 0.035 - (b.y + d.y), l = Math.hypot(d.x, d.z); this.colaSube = falta > 0 && l > 0.05 ? Math.min(1.2, Math.atan2(falta, l) * 1.15) : 0; this.colaEje = V(d.z, 0, -d.x).normalize().negate(); } else this.colaSube = 0;
    let i = 1; for (; H['cola' + i]; i++) { const n = 'cola' + i, X = this._lleva(n), am = 0.10 + 0.34 * F.menea, w = 2.2 + 5.5 * Math.min(1, F.menea); X.q.premultiply(_q1.setFromAxisAngle(EY.clone().applyQuaternion(Cq), am * 0.55 * Math.sin(t * w - i * 0.55 + se) + 0.22 * gi)); X.q.premultiply(_q1.setFromAxisAngle(EX.clone().applyQuaternion(Cq), (i === 1 ? 0.22 * F.cola : 0.05 * F.cola) + 0.05 * paso - 0.10 * vy)); X.q.premultiply(_q1.setFromAxisAngle(EZ.clone().applyQuaternion(Cq), am * 0.20 * Math.sin(t * w - i * 0.55 + se + 0.5))); if (i === 1 && this.colaSube) X.q.premultiply(_q1.setFromAxisAngle(this.colaEje, this.colaSube)); }
    const abre = this.cara.pon(F); if (H.pico) { this._lleva('pico'); this._gira('pico', ej(1, 0, 0), 0.62 * abre + 0.02); }
  }

  /** Lo que lleva y lo que ha dejado puesto por ahí: cada objeto en su sitio. */
  _objetos(e) {
    for (const c of Object.values(this.cosas)) c.visible = false; const da = (n) => { const k = n + (e.colorObjeto || ''); if (!this.cosas[k]) { this.cosas[k] = creaObjeto(n, e.colorObjeto); this.grupo.add(this.cosas[k]); } this.cosas[k].visible = true; return this.cosas[k]; };
    for (const [n, p] of Object.entries(e.puestos || {})) { const c = da(n); c.position.set(p[0], p[1] + objeto3d(n).base, p[2]); c.quaternion.identity(); }
    const info = e.objeto && objeto3d(e.objeto); if (!info) return; const l = e.mano === 'izq' ? 'i' : 'd', H = this.H, R = this.rest[l], h = H['mano_' + l], c = da(e.objeto), qr = this.raiz.getWorldQuaternion(Q()), dedos = R.y.clone().applyQuaternion(h.q), palma = R.z.clone().applyQuaternion(h.q), pulgar = V().crossVectors(dedos, palma).multiplyScalar(l === 'd' ? -1 : 1);
    c.position.copy(h.p).addScaledVector(dedos, this.M.mano * 0.62).addScaledVector(palma, 0.030).applyMatrix4(this.raiz.matrixWorld); for (const v of [dedos, palma, pulgar]) v.applyQuaternion(qr); const pon = (yy, zz) => c.quaternion.copy(base3(yy, zz));
    if (info.tipo === 'largo') pon(pulgar, dedos); else if (info.tipo === 'cuelga') pon(V(0, 1, 0), V(0, 0, 1).applyQuaternion(qr)); else if (info.tipo === 'derecho') pon(V(0, 1, 0).lerp(pulgar, 0.12).normalize(), dedos.clone().setY(0).addScaledVector(palma, 0.35)); else { const cara = H.cabeza.b.getWorldPosition(V()).sub(c.position).normalize(); pon(V(0, 1, 0).lerp(cara, 0.25).normalize(), cara.negate()); }
  }

  /** Posición en el mundo de un punto del personaje: 'cabeza', 'ojos', 'coronilla', 'tope', 'boca', 'pecho', 'manoIzq', 'manoDer', 'pies'. */
  ancla(nombre, destino = V()) {
    const M = this.M, O = this.m.d.cara.ojo, C = V(...M.centro), en = { cabeza: V(0, 0, 0), ojos: V(0, O.y, M.radio[2]), boca: V(0, M.cabeza[1] * M.alto - C.y, M.cabeza[2] * M.alto - C.z), coronilla: V(0, M.radio[1], 0), tope: V(0, M.tope - C.y, 0) }[nombre];
    if (en) return this.H.cabeza.b.localToWorld(destino.copy(en).add(C).sub(this.H.cabeza.p0)); const h = { manoIzq: 'mano_i', manoDer: 'mano_d', pecho: 'pecho' }[nombre]; return h ? this.H[h].b.getWorldPosition(destino) : this.raiz.getWorldPosition(destino);
  }
}
const sv01 = (x) => suave(0, 1, x);
