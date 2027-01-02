// Un personaje de la muestra, pintado por el motor: lee lo que dejó modela.py y le pone el material, la cara, las costuras y la lana.
// La cara es la misma receta en las tres direcciones (caras.js); aquí se cose sobre la cabeza, siguiendo su forma.
import * as THREE from '../../motor/src/tres.js';
import { CAPA, matContacto } from '../../motor/src/materiales.js';
import { azar, limita, mezclaColor, tono } from '../../motor/src/util.js';
import { CAPAS, matFieltro, matLana, matLiso, matPapel, matPelusa, matVidrio } from './telas.js';
import { cara } from './caras.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), RAD = Math.PI / 180;
const PASADAS = 24;

export async function carga(url) {
  const d = await (await fetch(url + '.json')).json(), b = await (await fetch(url + '.bin')).arrayBuffer();
  const f = ([i, n]) => new Float32Array(b, i, n), u = ([i, n]) => new Uint32Array(b, i, n);
  for (const p of d.piezas) Object.assign(p, { p: f(p.p), n: f(p.n), a: f(p.a), i: u(p.i) });
  for (const c of d.costuras) { c.p = f(c.p); c.n = f(c.n); } for (const h of d.hebras) h.p = f(h.p);
  if (d.mapa) d.mapa.z = f(d.mapa.z);
  for (const c of d.capas || []) for (const h of c.hojas) h.c = h.c.map(f);
  return d;
}

/** La superficie de la cabeza vista de frente: `z(x, y)` y `n(x, y)`. */
export function frente(mapa) {
  const { medio, n, z } = mapa, en = (i, j) => { const v = z[limita(j, 0, n - 1) * n + limita(i, 0, n - 1)]; return v; };
  const alt = (x, y) => {
    const u = limita((x / medio + 1) / 2 * (n - 1), 0, n - 1.001), v = limita((y / medio + 1) / 2 * (n - 1), 0, n - 1.001), i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j;
    let s = 0, w = 0; for (const [q, k] of [[en(i, j), (1 - a) * (1 - b)], [en(i + 1, j), a * (1 - b)], [en(i, j + 1), (1 - a) * b], [en(i + 1, j + 1), a * b]]) if (q > -5) { s += q * k; w += k; }
    return w > 0 ? s / w : -0.05;
  };
  const E = 0.006, nor = (x, y) => V(-(alt(x + E, y) - alt(x - E, y)) / (2 * E), -(alt(x, y + E) - alt(x, y - E)) / (2 * E), 1).normalize();
  return { z: alt, n: nor, p: (x, y, sube = 0) => V(x, y, alt(x, y)).addScaledVector(nor(x, y), sube) };
}

// ---- geometrías juntas: muchas piezas pequeñas en una sola malla
class Junta {
  constructor() { this.p = []; this.n = []; this.uv = []; this.a = []; this.i = []; }
  /** Un tubo por los puntos `pts` (Vector3) con radio `r(t)`; `sale`: cuánto se aclara de la raíz a la punta. */
  tubo(pts, r, L = 7, ao = 1, giroUV = 0) {
    const d = [0]; for (let k = 1; k < pts.length; k++) d.push(d[k - 1] + pts[k].distanceTo(pts[k - 1])); const L0 = d[d.length - 1], R0 = typeof r === 'function' ? r(0) : r, R1 = typeof r === 'function' ? r(1) : r;
    if (L0 > 2.4 * (R0 + R1)) {                              // con sitio, los cabos son redondos
      const en = (x) => { let k = 1; while (k < d.length - 1 && d[k] < x) k++; return pts[k - 1].clone().lerp(pts[k], limita((x - d[k - 1]) / (d[k] - d[k - 1] || 1))); }, c = [0.03, 0.15, 0.45, 1], D = [...c.map((q) => q * R0), ...d.filter((x) => x > R0 * 1.3 && x < L0 - R1 * 1.3), ...c.map((q) => L0 - q * R1).reverse()];
      const r0 = r; pts = D.map(en); r = (t, k) => { const x = D[k], e = Math.min(x / R0, (L0 - x) / R1), R = typeof r0 === 'function' ? r0(x / L0) : r0; return e < 1 ? R * Math.sqrt(1 - (1 - e) ** 2) : R; }; const ao0 = ao; if (typeof ao === 'function') ao = (t, k) => ao0(D[k] / L0); var redondo = true;
    }
    const b = this.p.length / 3, m = pts.length; let largo = 0, T = V(), N = V(), B = V(); const t0 = pts[1].clone().sub(pts[0]).normalize();
    N.set(0, 0, 1); if (Math.abs(t0.z) > 0.9) N.set(1, 0, 0); N.addScaledVector(t0, -N.dot(t0)).normalize();
    for (let k = 0; k < m; k++) {
      T.copy(pts[Math.min(k + 1, m - 1)]).sub(pts[Math.max(k - 1, 0)]).normalize(); N.addScaledVector(T, -N.dot(T)).normalize(); B.crossVectors(T, N);
      if (k) largo += pts[k].distanceTo(pts[k - 1]); const R = typeof r === 'function' ? r(k / (m - 1), k) : r, punta = redondo ? 1 : (k === 0 || k === m - 1) ? 0.02 : (k === 1 || k === m - 2) ? 0.82 : 1, q = typeof ao === 'function' ? ao(k / (m - 1), k) : ao;
      for (let j = 0; j <= L; j++) { const a = (j / L) * Math.PI * 2, c = Math.cos(a), s = Math.sin(a), x = N.x * c + B.x * s, y = N.y * c + B.y * s, z = N.z * c + B.z * s, h = R * punta;
        this.p.push(pts[k].x + x * h, pts[k].y + y * h, pts[k].z + z * h); const e = redondo ? [-2.4, -1.4, -0.5][k] ?? [2.4, 1.4, 0.5][m - 1 - k] ?? 0 : k === 0 ? -0.9 : k === m - 1 ? 0.9 : 0; const ln = Math.hypot(x + T.x * e, y + T.y * e, z + T.z * e); this.n.push((x + T.x * e) / ln, (y + T.y * e) / ln, (z + T.z * e) / ln); this.uv.push(largo + giroUV, j / L); this.a.push(q); }
    }
    for (let k = 0; k < m - 1; k++) for (let j = 0; j < L; j++) { const q = b + k * (L + 1) + j; this.i.push(q, q + 1, q + L + 1, q + 1, q + L + 2, q + L + 1); }
  }
  geo() {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(this.n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(this.uv, 2));
    g.setAttribute('oculta', new THREE.Float32BufferAttribute(this.a, 1)); g.setIndex(this.i); return g;
  }
}

/** Una hoja de papel: contornos (x, y) a la altura z. Los que van dentro de otro son agujeros. */
const HOJA = 0.0135;
function hoja(contornos, z, grueso = HOJA) {
  const P = contornos.map((c) => (c.length && c[0].length === 2 ? c.map(([x, y]) => new THREE.Vector2(x, y)) : [...Array(c.length / 2)].map((_, i) => new THREE.Vector2(c[i * 2], c[i * 2 + 1])))).filter((c) => c.length > 2).sort((a, b) => Math.abs(THREE.ShapeUtils.area(b)) - Math.abs(THREE.ShapeUtils.area(a)));
  const dentro = (p, c) => { let q = false; for (let i = 0, j = c.length - 1; i < c.length; j = i++) if ((c[i].y > p.y) !== (c[j].y > p.y) && p.x < ((c[j].x - c[i].x) * (p.y - c[i].y)) / (c[j].y - c[i].y) + c[i].x) q = !q; return q; };
  const S = []; for (const c of P) { const de = S.filter((s) => dentro(c[0], s.c)); if (de.length % 2) de[de.length - 1].s.holes.push(new THREE.Path(c)); else S.push({ c, s: new THREE.Shape(c) }); }
  const g = new THREE.ExtrudeGeometry(S.map((s) => s.s), { depth: grueso, bevelEnabled: false, curveSegments: 4 }); g.translate(0, 0, z - grueso / 2); g.setAttribute('oculta', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count).fill(1), 1)); return g;
}

const quita = (o) => { o.traverse((x) => { if (x.isMesh) x.geometry.dispose(); }); o.removeFromParent(); };

export class Muneco {
  /** `d`: lo de carga(); `aspecto`: { colores, ojos, boca, cejas… } (reparto.js); `dir`: 'tela' | 'semillas' | 'papel'. */
  constructor(d, aspecto, dir = 'tela') {
    this.d = d; this.A = aspecto; this.dir = dir; this.grupo = new THREE.Group(); this.grupo.name = 'muneco:' + d.nombre;
    this.cuerpo = new THREE.Group(); this.cabeza = new THREE.Group(); this.grupo.add(this.cuerpo, this.cabeza); this.posaCabeza();
    const C = (n) => { const c = aspecto.colores[n]; if (!c) throw new Error(`${d.nombre}: falta el color «${n}»`); return c; }; this.C = C;
    for (const p of d.piezas) {
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p.p, 3)); g.setAttribute('normal', new THREE.BufferAttribute(p.n, 3)); g.setAttribute('oculta', new THREE.BufferAttribute(p.a, 1)); g.setIndex(new THREE.BufferAttribute(p.i, 1));
      const r = p.op && p.op.rayas ? { color: C(p.op.rayas[0]), paso: p.op.rayas[1], borde: p.op.rayas[2] } : null;
      this._malla(g, this._tela(C(p.color), { rayas: r }), p.grupo, p.nombre);
      if (dir === 'tela') {                                  // la pelusa del contorno (sin sombra: no pesa)
        const f = new THREE.InstancedMesh(g, matPelusa(C(p.color), { rayas: r }), CAPAS), I = new THREE.Matrix4(); for (let i = 0; i < CAPAS; i++) f.setMatrixAt(i, I); f.castShadow = false; f.receiveShadow = true; f.layers.set(CAPA.SIN_TINTA); f.frustumCulled = false; f.name = 'pelusa'; f.renderOrder = 1; this[p.grupo].add(f);
      }
    }
    this.planos = [];
    for (const c of d.capas || []) c.hojas.forEach((h, i) => { const di = c.dibujo && { tipo: c.dibujo[0], color: C(c.dibujo[1]), paso: c.dibujo[2] };      // papel: cada pieza, varias hojas; la de delante, más clara
      const col = tono(C(c.color), 0.90 + 0.14 * (c.hojas.length > 1 ? i / (c.hojas.length - 1) : 0.7)); this._malla(hoja(h.c, h.z), [matPapel(col, false, di), matPapel(col, true)], c.grupo, c.nombre);
      if (c.grupo === 'cabeza') this.planos.push({ z: h.z + HOJA / 2, c: h.c });
    });
    if (dir === 'tela') { this._costuras(); this._lana(); this._etiqueta(); }
    if (d.mapa) { this.F = frente(d.mapa); this.expresion('neutro'); }
    const s = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), matContacto()); s.layers.set(CAPA.SIN_TINTA); s.renderOrder = 2; s.scale.set(aspecto.pisa?.[0] ?? 0.62, 1, aspecto.pisa?.[1] ?? 0.42); s.position.set(0, 0.004, 0.02); this.grupo.add(s);
  }
  _tela(color, op = {}) { return this.dir === 'tela' ? matFieltro(color, op) : matLiso(color, op); }
  _malla(g, mat, grupo, nombre) { const m = new THREE.Mesh(g, mat); m.castShadow = m.receiveShadow = true; m.layers.set(CAPA.SIN_TINTA); m.name = nombre; m.frustumCulled = false; (typeof grupo === 'string' ? this[grupo] : grupo).add(m); return m; }
  /** La cabeza, en su sitio (o con otro giro, en grados): la de la lámina de caras mira de frente. */
  posaCabeza(gira) { const { en, gira: g0 } = this.d.cabeza, g = gira || g0; this.cabeza.position.set(...en); this.cabeza.rotation.set(g[0] * RAD, g[1] * RAD, g[2] * RAD, 'YXZ'); }

  _costuras() {                                              // puntadas: cortas, hundidas en las puntas y con aire entre una y otra
    const J = {}, r = azar(17);
    for (const c of this.d.costuras) {
      const k = c.grupo + '|' + c.hilo, j = (J[k] ??= new Junta()), n = c.p.length / 3, P = (i) => V().fromArray(c.p, i * 3), N = (i) => V().fromArray(c.n, i * 3);
      for (let i = 0; i + 1 < n; i++) { const a = P(i), b = P(i + 1), m = N(i).add(N(i + 1)).normalize(), t = b.clone().sub(a), l = t.length(), lado = V().crossVectors(m, t).normalize().multiplyScalar((r() - 0.5) * 0.0022);
        const q = [0.17, 0.27, 0.5, 0.73, 0.83].map((u, h) => a.clone().addScaledVector(t, u).addScaledVector(m, [-0.0022, 0.0006, 0.0021, 0.0006, -0.0022][h]).add(lado)); j.tubo(q, Math.min(0.0029, l * 0.15), 6, 1, r()); }
    }
    for (const [k, j] of Object.entries(J)) { const [g, hilo] = k.split('|'); this._malla(j.geo(), matLana(this.C(hilo), { vueltas: 2, paso: 0.0065 }), g, 'costura').castShadow = false; }
  }
  _lana() {
    const J = {}, r = azar(29);
    for (const h of this.d.hebras) { const k = h.grupo + '|' + h.color, j = (J[k] ??= new Junta()), n = h.p.length / 3, pts = [...Array(n)].map((_, i) => V().fromArray(h.p, i * 3)), claro = 0.80 + 0.2 * r();
      const R = typeof h.r === 'number' ? h.r : (t) => { const l = h.r; let i = 0; while (i < l.length - 2 && t > l[i + 1][0]) i++; const u = limita((t - l[i][0]) / (l[i + 1][0] - l[i][0])), s = u * u * (3 - 2 * u); return l[i][1] + (l[i + 1][1] - l[i][1]) * s; };
      j.tubo(pts, R, 10, (t) => claro * (0.86 + 0.14 * t), r() * 0.05); }
    for (const [k, j] of Object.entries(J)) { const [g, c] = k.split('|'); this._malla(j.geo(), matLana(this.C(c)), g, 'lana'); }
  }
  _etiqueta() {                                              // la firma de la casa: una etiqueta doblada, cosida al costado
    const e = this.d.etiqueta; if (!e) return;
    const c = document.createElement('canvas'); c.width = 256; c.height = 176; const g = c.getContext('2d', { willReadFrequently: true }); g.fillStyle = this.A.etiqueta || '#f5a623'; g.fillRect(0, 0, 256, 176);
    g.strokeStyle = g.fillStyle = '#241a35'; g.lineWidth = 7; g.setLineDash([17, 11]); g.strokeRect(17, 17, 222, 142); g.setLineDash([]);
    g.beginPath(); for (let i = 0; i < 16; i++) { const a = (i / 16) * Math.PI * 2, R = i % 2 ? 40 : 52; g.lineTo(128 + Math.cos(a - 0.2) * R, 88 + Math.sin(a - 0.2) * R); g.lineTo(128 + Math.cos(a + 0.2) * R, 88 + Math.sin(a + 0.2) * R); } g.closePath(); g.fill();
    g.fillStyle = '#f5a623'; g.beginPath(); g.arc(128, 88, 19, 0, 7); g.fill(); g.getImageData(0, 0, 1, 1);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    const L = 0.064 * e.esc, H = 0.046 * e.esc, geo = new THREE.PlaneGeometry(L, H, 12, 1), p = geo.attributes.position; for (let i = 0; i < p.count; i++) { const u = p.getX(i) / L + 0.5; p.setZ(i, 0.006 * Math.sin(u * Math.PI * 1.1)); p.setX(i, p.getX(i) + L / 2); } geo.computeVertexNormals(); geo.setAttribute('oculta', new THREE.BufferAttribute(new Float32Array(p.count).fill(1), 1));
    const m = this._malla(geo, matLiso('#ffffff', { mapa: t, dosCaras: true }), 'cuerpo', 'etiqueta'); m.position.set(...e.en); m.rotation.set(0, (e.ry - 62) * RAD, -0.12);
  }

  /** Rehace la cara con una expresión (nombre de caras.js, o los números). */
  expresion(e, op = {}) {
    if (this._cara) quita(this._cara); this._cara = new THREE.Group(); this.cabeza.add(this._cara); const F = this.F, A = this.A, C = this.C, tela = this.dir === 'tela';
    if (this.dir === 'papel') return this._caraDePapel(e, op);
    const pon = (g, mat, n, sombra = true) => { const m = this._malla(g, mat, this._cara, n); m.castShadow = sombra; return m; };
    const domo = (c) => (c ? (x, y) => { const q = 1 - ((x - c.x) / c.w) ** 2 - ((y - c.y) / c.h) ** 2; return q > 0 ? c.alto * Math.sqrt(q) : 0; } : () => 0);
    // un párpado nace de la piel (sin escalón) y engorda hacia su borde libre: `funde`, 1 si el libre es el de abajo y -1 si es el de arriba
    const alzaFunde = (o, d, x, y, fuera, v) => { const w = o.funde > 0 ? 1 - v : v, borde = o.funde > 0 ? o.ojo.top(x) : o.ojo.bot(x), sy = limita((y - borde) / (fuera - borde || 1)), sx = limita((Math.abs(x - o.cx) - o.w) / (o.we - o.w)), s = limita(Math.hypot(sx, sy)), q = s * s * (3 - 2 * s), canto = Math.sqrt(Math.max(0, 1 - Math.max(0, (w - 0.86) / 0.14) ** 2)); return o.alza + d + (o.base - o.alza + o.grosor * canto) * (1 - q) - 0.0014 * q; };      // dentro del ojo tapa siempre; fuera, baja hasta la piel
    const lente = (o) => {                                   // una pieza entre dos curvas, cosida sobre la cabeza
      const nx = o.nx || 30, ny = o.ny || 12, p = [], ao = [], ix = [], D = domo(o.domo), cos = (k, n) => 0.5 - 0.5 * Math.cos((k / n) * Math.PI), P6 = (q) => Math.sqrt(Math.max(0, 1 - Math.abs(2 * q - 1) ** 5));
      for (let i = 0; i <= nx; i++) { const u = cos(i, nx), x = o.x0 + (o.x1 - o.x0) * u, a = o.top(x), b = Math.min(a, o.bot(x)); for (let j = 0; j <= ny; j++) { const v = cos(j, ny), y = b + (a - b) * v, h = o.funde ? alzaFunde(o, D(x, y), x, y, o.funde > 0 ? a : b, v) : D(x, y) + o.base + o.grosor * P6(u) * P6(v) * Math.min(1, (a - b) / 0.006), q = F.p(x, y, h); p.push(q.x, q.y, q.z); ao.push(o.funde ? 1 : 0.72 + 0.28 * P6(u) * P6(v)); } }
      for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) { const q = i * (ny + 1) + j; ix.push(q, q + ny + 1, q + 1, q + 1, q + ny + 1, q + ny + 2); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('oculta', new THREE.Float32BufferAttribute(ao, 1)); g.setIndex(ix); g.computeVertexNormals(); return g;
    };
    const disco = (o) => {                                   // el iris: un botón de vidrio, recortado por la forma del ojo
      const na = 44, nr = 9, p = [], uv = [], ao = [], ix = [], D = domo(o.domo);
      const cabe = (x, y) => x > o.ojo.x0 && x < o.ojo.x1 && y < o.ojo.top(x) && y > o.ojo.bot(x);
      for (let a = 0; a <= na; a++) { const t = (a / na) * Math.PI * 2, c = Math.cos(t), s = Math.sin(t); let R = o.r; for (let k = 0; k < 40 && !cabe(o.x + c * R, o.y + s * R); k++) R -= o.r / 40;
        for (let r = 0; r <= nr; r++) { const q = Math.sin((r / nr) * Math.PI / 2) * R, x = o.x + c * q, y = o.y + s * q, w = F.p(x, y, D(x, y) + o.base + o.alto * Math.sqrt(Math.max(0, 1 - (q / o.r) ** 2 * 0.96))); p.push(w.x, w.y, w.z); uv.push(0.5 + 0.5 * c * q / o.r, 0.5 + 0.5 * s * q / o.r); ao.push(1); } }
      for (let a = 0; a < na; a++) for (let r = 0; r < nr; r++) { const q = a * (nr + 1) + r; ix.push(q, q + 1, q + nr + 1, q + 1, q + nr + 2, q + nr + 1); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setAttribute('oculta', new THREE.Float32BufferAttribute(ao, 1)); g.setIndex(ix); g.computeVertexNormals(); return g;
    };
    const J = {}, hilo = (pts, r, color, alto = 0.0015, vueltas = 2) => { const q = pts.map(([x, y, extra = 0]) => F.p(x, y, alto + extra)), c = q.length < 8 ? new THREE.CatmullRomCurve3(q).getPoints(12) : q; (J[color + '|' + vueltas] ??= new Junta()).tubo(c, r, 8, 1, 0.01); };
    for (const o of cara(A, e, op)) {
      if (o.tipo === 'lente') pon(lente(o), o.mate === 'liso' ? matLiso(C(o.color)) : this._tela(C(o.color), { fino: !o.funde }), o.nombre, o.sombra !== false);
      else if (o.tipo === 'iris') pon(disco(o), matVidrio(C(o.color), o.pupila), o.nombre, false);
      else if (o.tipo === 'hilo') hilo(o.pts, o.r, o.color, o.alto, o.vueltas);
    }
    for (const [k, j] of Object.entries(J)) { const [c, v] = k.split('|'); pon(j.geo(), tela ? matLana(C(c), { vueltas: +v, paso: 0.011 }) : matLiso(C(c)), 'hilo', false); }
  }

  /** La cara de papel: las mismas piezas, planas, cada una en la hoja que tiene debajo. */
  _caraDePapel(e, op) {
    const A = this.A, C = this.C, en = ([x, y]) => { let z = 0; for (const p of this.planos) for (const c of p.c) { let q = false; const n = c.length / 2; for (let i = 0, j = n - 1; i < n; j = i++) { const yi = c[i * 2 + 1], yj = c[j * 2 + 1]; if ((yi > y) !== (yj > y) && x < ((c[j * 2] - c[i * 2]) * (y - yi)) / (yj - yi) + c[i * 2]) q = !q; } if (q) z = Math.max(z, p.z); } return z; };
    const pon = (c, z, g, color) => { if (c.length > 2) this._malla(hoja([c], z + g / 2, g), [matPapel(color), matPapel(color, true)], this._cara, 'cara'); }, N = 40, G = 0.0046;
    const alturas = { marco: 0, esclera: 1, parpado: 3.4, parpado_i: 3.3, boca: 0.2, lengua: 1.2, dientes: 1.3, nariz: 0, lagrima: 1, rubor: 0 };
    for (const o of cara(A, e, op)) {
      const z = en(o.c) + 0.0012;
      if (o.tipo === 'lente') { const a = [], b = []; for (let i = 0; i <= N; i++) { const x = o.x0 + (o.x1 - o.x0) * (0.5 - 0.5 * Math.cos((i / N) * Math.PI)), t = o.top(x), q = Math.min(t, o.bot(x)); if (t - q > 1e-4 || i === 0 || i === N) { a.push([x, t]); if (i && i < N) b.push([x, q]); } } pon([...a, ...b.reverse()], z + (alturas[o.nombre] ?? 0) * G, o.nombre === 'nariz' ? 0.012 : G, C(o.color)); }
      else if (o.tipo === 'iris') { const disco = (r, dx = 0, dy = 0) => { const c = []; for (let a = 0; a < 40; a++) { const t = (a / 40) * Math.PI * 2, X = o.x + dx, Y = o.y + dy; let R = r; while (R > 0.001 && !(X + Math.cos(t) * R > o.ojo.x0 && X + Math.cos(t) * R < o.ojo.x1 && Y + Math.sin(t) * R < o.ojo.top(X + Math.cos(t) * R) && Y + Math.sin(t) * R > o.ojo.bot(X + Math.cos(t) * R))) R -= r / 30; c.push([X + Math.cos(t) * R, Y + Math.sin(t) * R]); } return c; };
        pon(disco(o.r), z + 2 * G, G * 0.5, tono(C(o.color), 0.62)); pon(disco(o.r * 0.84), z + 2.5 * G, G * 0.4, C(o.color)); pon(disco(o.r * o.pupila), z + 2.9 * G, G * 0.3, '#1b1226'); pon(disco(o.r * 0.2, -o.r * 0.32, o.r * 0.38), z + 3.2 * G, G * 0.2, '#ffffff'); pon(disco(o.r * 0.09, o.r * 0.36, -o.r * 0.38), z + 3.2 * G, G * 0.2, '#ffffff'); }
      else { const p = o.pts, n = p.length, a = [], b = []; const q = n < 8 ? new THREE.CatmullRomCurve3(p.map(([x, y]) => V(x, y, 0))).getPoints(12).map((v) => [v.x, v.y]) : p; q.forEach(([x, y], i) => { const [x0, y0] = q[Math.max(0, i - 1)], [x1, y1] = q[Math.min(q.length - 1, i + 1)], l = Math.hypot(x1 - x0, y1 - y0) || 1, r = typeof o.r === 'function' ? o.r(i / (q.length - 1)) : o.r * (i === 0 || i === q.length - 1 ? 0.5 : 1); a.push([x - ((y1 - y0) / l) * r, y + ((x1 - x0) / l) * r]); b.push([x + ((y1 - y0) / l) * r, y - ((x1 - x0) / l) * r]); });
        pon([...a, ...b.reverse()], z + (o.color === 'tinta' ? (o.sobre ?? 4.4) : o.color === 'ceja' ? 4.8 : 0.4) * G, G * 0.5, C(o.color)); }
    }
  }
}
export { mezclaColor, tono, PASADAS };
