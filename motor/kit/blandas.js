// Kit · las piezas rehechas para el decorado blando (src/decorado.js): árbol, arbusto, hierba, flores, casa, camino, farola y banco. Se llaman
// igual y aceptan las mismas opciones que las de siempre, así que un plató no cambia: las pide por su nombre y salen estas. Las demás piezas del
// kit salen con su forma, los cantos redondos y el material nuevo (ayudas.js). En «fieltro» llevan costuras; en «liso», no.
// De dónde viene la forma de cada una, en origenes.json.
import { BufferGeometry, Float32BufferAttribute, Quaternion, SphereGeometry, Vector3 } from '../src/tres.js';
import { Pieza } from '../src/ayudas.js';
import { rehacer } from '../src/registro.js';
import { decorado } from '../src/decorado.js';
import { bulto, hojasEn, lengua, tira, puntadas } from '../src/telas.js';
import { tex } from '../src/pintura.js';
import { tono, mezclaColor, azar } from '../src/util.js';

const G = Math.PI / 180, HILO = '#fff0cf';
const cose = () => decorado() === 'fieltro';
const puntada = (p, puntos, o = {}) => { if (cose()) p.malla(puntadas(puntos, o), { color: o.color || HILO, sombra: false, tinta: false }); };
/** Direcciones repartidas por una esfera, de arriba (`hasta` −1, toda) hacia abajo, con algo de desorden. */
function repartidas(n, hasta, r) {
  const l = []; for (let i = 0; i < n; i++) { const y = 0.97 - (i / (n - 1)) * (0.97 - hasta), a = i * 2.39996 + r.entre(-0.18, 0.18), q = Math.sqrt(1 - y * y); l.push([Math.cos(a) * q, y, Math.sin(a) * q]); }
  return l;
}
/** Un bulto con sus hojas cosidas en tres tonos. */
function follaje(p, b, color, r, { n, hasta, largo, ancho, grueso, detalle = 9 }) {
  p.malla(b.geo(detalle), { color: tono(color, 0.86) });
  const tonos = [color, tono(color, 0.90), mezclaColor(color, '#e8f58a', 0.20)], por = [[], [], []];
  repartidas(n, hasta, r).forEach((dir) => por[Math.floor(r() * 3)].push({ dir, largo: largo * r.entre(0.85, 1.15), ancho: ancho * r.entre(0.88, 1.12), giro: r.entre(-0.5, 0.5) }));
  por.forEach((h, i) => h.length && p.malla(hojasEn(b, h, grueso), { color: tonos[i] }));
}

rehacer('arbol', { op: { color: '#55a83f', tronco: '#9a5f3a' }, vale: (o) => o.tipo === 'redondo' }, (o) => {
  const p = new Pieza('arbol'), r = azar(o.semilla), H = o.alto, ht = H * r.entre(0.36, 0.44), R = H * 0.23, cae = r.entre(-0.5, 0.5) * H * 0.05;
  const tr = [[0, -0.02, 0], [cae * 0.2, ht * 0.35, 0], [cae * 0.7, ht * 0.75, 0], [cae, ht + R * 0.5, 0]];
  p.torno({ perfil: [[H * 0.088, 0], [H * 0.062, H * 0.03], [H * 0.046, H * 0.09], [H * 0.04, H * 0.15]], color: o.tronco });
  p.tubo({ puntos: tr, radio: H * 0.041, lados: 14, color: o.tronco, tapas: false });
  const s = r.signo(); p.tubo({ puntos: [[cae * 0.5, ht * 0.62, 0], [s * R * 0.45, ht * 0.92, R * 0.15], [s * R * 0.72, ht + R * 0.55, R * 0.2]], radio: H * 0.022, lados: 10, color: o.tronco, tapas: false });
  for (const k of [-1, 1]) puntada(p, tr.slice(0, 3).map(([x, y, z]) => [x + k * H * 0.012, Math.max(y, H * 0.05), z + H * 0.042]), { paso: 0.16, largo: 0.09 });
  // la copa: un bulto de una pieza, más ancho que alto y algo distinto en cada árbol
  const cy = ht + R * 1.05, n = 5 + Math.floor(r() * 2), bolas = [[cae, cy, 0, R * 1.02], [cae + r.entre(-0.25, 0.25) * R, cy + R * 0.66, 0, R * 0.74]], a0 = r() * 6.28;
  for (let i = 0; i < n; i++) { const a = a0 + (i / n) * 6.283 + r.entre(-0.25, 0.25); bolas.push([cae + Math.cos(a) * R * r.entre(0.66, 0.84), cy + R * r.entre(-0.34, 0.20), Math.sin(a) * R * r.entre(0.6, 0.76), R * r.entre(0.56, 0.72)]); }
  const b = bulto(bolas, [cae, cy, 0]);
  follaje(p, b, o.color, r, { n: 74, hasta: -0.72, largo: R * 0.66, ancho: R * 0.44, grueso: R * 0.085 });
  if (o.frutos) for (let i = 0; i < 9; i++) { const a = r() * 6.283, y = r.entre(-0.35, 0.6), q = Math.sqrt(1 - y * y), t = b.en([Math.cos(a) * q, y, Math.sin(a) * q]); p.esfera({ radio: H * 0.026, en: t.p.map((v, k) => v + t.n[k] * R * 0.1), color: o.frutos }); }
  return p.fin();
});

rehacer('arbusto', { op: { color: '#4f9f43' } }, (o) => {
  const p = new Pieza('arbusto'), r = azar(o.semilla), R = o.alto * 0.52, bolas = [[0, R * 0.78, 0, R * 0.92]];
  for (let i = 0; i < 4; i++) { const a = (i / 4) * 6.283 + r.entre(-0.4, 0.4); bolas.push([Math.cos(a) * R * 0.74, R * r.entre(0.42, 0.62), Math.sin(a) * R * 0.56, R * r.entre(0.56, 0.72)]); }
  const b = bulto(bolas, [0, R * 0.7, 0]);
  follaje(p, b, o.color, r, { n: 46, hasta: -0.35, largo: R * 0.62, ancho: R * 0.42, grueso: R * 0.09, detalle: 8 });
  if (o.flores) for (let i = 0; i < 10; i++) { const a = r() * 6.283, y = r.entre(0, 0.85), q = Math.sqrt(1 - y * y), t = b.en([Math.cos(a) * q, y, Math.sin(a) * q]); p.esfera({ radio: R * 0.11, en: t.p.map((v, k) => v + t.n[k] * R * 0.07), color: i % 4 === 0 ? '#fff6dc' : o.flores }); }
  return p.fin();
});

rehacer('hierba', { op: { color: '#62b046' } }, (o) => {
  const p = new Pieza('hierba'), r = azar(o.semilla), n = Math.max(5, Math.round(o.n * 0.45));      // menos briznas y más anchas: cada una es una tira de tela
  for (let i = 0; i < n; i++) {
    const a = (i / n) * 6.283 + r.entre(-0.4, 0.4), q = Math.sqrt(r()) * 0.26 * o.ancho, x = Math.cos(a) * q, z = Math.sin(a) * q * 0.7, h = o.alto * r.entre(0.55, 1.05), abre = h * r.entre(0.16, 0.5);
    const dx = Math.cos(a) * abre, dz = Math.sin(a) * abre;
    p.malla(tira([[x, -0.02, z], [x + dx * 0.12, h * 0.42, z + dz * 0.12], [x + dx * 0.48, h * 0.82, z + dz * 0.48], [x + dx, h * (abre > h * 0.36 ? 0.90 : 1), z + dz]], 0.075 * (0.6 + 0.4 * (h / o.alto)) * (o.alto / 0.5), 0.026, [-Math.sin(a), 0, Math.cos(a)]),
      { color: [o.color, tono(o.color, 0.86), mezclaColor(o.color, '#e8f58a', 0.25)][i % 3] });
  }
  return p.fin();
});

rehacer('flores', { op: { color: '#4f9f43', colores: ['#f2566b', '#ffc93c', '#fff4e0', '#9a6be0'] } }, (o) => {
  const p = new Pieza('flores'), r = azar(o.semilla), W = o.ancho, R = W * 0.5;
  const b = bulto([[0, R * 0.06, 0, R * 0.56], [R * 0.42, R * 0.02, R * 0.08, R * 0.42], [-R * 0.44, 0, -R * 0.04, R * 0.42], [0, 0, R * 0.26, R * 0.40]], [0, 0, 0]);
  follaje(p, b, o.color, r, { n: 24, hasta: 0.05, largo: R * 0.46, ancho: R * 0.30, grueso: R * 0.07, detalle: 7 });
  const n = Math.max(4, Math.round(o.n * 0.75));                     // menos y más grandes: se tienen que leer como flores
  repartidas(n, 0.34, r).forEach((d, i) => {
    const t = b.en(d), al = r.entre(0.05, 0.15), c = o.colores[i % o.colores.length], q = [t.p[0] * 1.06, t.p[1] + al, t.p[2] * 1.06 + 0.02], s = 0.082 * r.entre(0.9, 1.25);
    p.tubo({ puntos: [t.p.map((v) => v * 0.9), [(t.p[0] + q[0]) / 2, q[1] - al * 0.4, (t.p[2] + q[2]) / 2], q], radio: 0.012, lados: 6, color: tono(o.color, 0.8), tapas: false, sombra: false });
    // abierta hacia arriba y hacia fuera de la mata: al dispersarlas cada mata cae girada, y así se leen desde cualquier lado
    const eje = new Vector3(d[0] * 0.9, 0.62, d[2] * 0.9).normalize(), Q = new Quaternion().setFromUnitVectors(new Vector3(0, 1, 0), eje), pon = (g) => g.applyQuaternion(Q).translate(...q);
    for (let k = 0; k < 5; k++) p.malla(pon(new SphereGeometry(1, 12, 8).scale(s * 0.62, s * 0.24, s * 0.52).rotateZ(0.22).translate(s * 0.80, s * 0.12, 0).rotateY(k * 72 * G)), { color: k % 2 ? tono(c, 0.94) : c });
    p.malla(pon(new SphereGeometry(s * 0.46, 12, 8).scale(1, 0.72, 1).translate(0, s * 0.20, 0)), { color: c === '#ffc93c' ? '#c8642a' : '#ffc93c' });
  });
  return p.fin();
});

// ---------------------------------------------------------------------------------------------------------------------
// La casa: la misma distribución que la de siempre (con la misma semilla, la puerta y las ventanas en su sitio), hecha de paños acolchados
// ---------------------------------------------------------------------------------------------------------------------
rehacer('casa', { op: { color: '#f7dfb2', madera: '#8a5433', tejado: '#e0574a' } }, (o) => {
  const p = new Pieza('casa', { tinta: 'edificio' }), r = azar(o.semilla + 17);
  const W = o.ancho, D = o.fondo, h1 = o.alto, dos = o.pisos > 1, vuelo = dos ? 0.36 : 0, Wt = W + vuelo, Dt = D + vuelo, H = h1 * (dos ? 2 : 1), hr = Dt * 0.5, mad = o.madera, paja = o.cubierta === 'paja';
  p.caja({ tam: [W, h1, D], color: o.color, canto: 0.09 });
  if (dos) p.caja({ tam: [Wt, h1, Dt], en: [0, h1, 0], color: o.color, canto: 0.09 });
  p.extrusion({ forma: [[-Dt / 2, -0.06], [Dt / 2, -0.06], [0, hr]], fondo: Wt, en: [0, H, 0], gira: 90, color: o.color });
  // el tejado: dos faldones gordos y, encima, filas de tejas acolchadas que se pisan
  const alero = 0.45, fi = Math.atan2(hr, Dt / 2), media = (Dt / 2 + alero) / 2, L = (Dt / 2 + alero) / Math.cos(fi), An = Wt + alero * 2, teja = paja ? '#dcb45a' : o.tejado;
  const filas = Math.max(3, Math.round(L / 0.50)), cols = Math.max(4, Math.round(An / 0.50)), af = L / filas, ac = An / cols, grosor = 0.20;
  for (const s of [1, -1]) {
    const en = [0, H + hr - media * Math.tan(fi) + 0.1, s * media], gira = [fi * (1 / G), s > 0 ? 0 : 180, 0];
    p.caja({ tam: [An, grosor, L + 0.10], centro: true, en, gira, color: tono(teja, 0.72), canto: 0.09 });
    const por = [[], [], []];
    for (let f = filas - 1; f >= 0; f--) for (let c = 0; c < cols + (f % 2); c++) {
      const x = -An / 2 + ac * (c + (f % 2 ? 0 : 0.5)), corta = f % 2 && (c === 0 || c === cols) ? 0.5 : 1;
      // la lengüeta nace en el plano XY: se tumba sobre el faldón (su largo, hacia el alero) y se levanta un poco en la punta
      por[Math.floor(r() * 3)].push(lengua(ac * 1.02 * corta, af * 1.42, 0.085).rotateX(-Math.PI / 2 - 0.05).translate(x + (corta < 1 ? (c ? -1 : 1) * ac * 0.25 : 0), grosor / 2 + 0.012, -L / 2 + af * f - 0.02));
    }
    por.forEach((gs, i) => gs.forEach((g) => p.malla(g, { en, gira, color: [teja, tono(teja, 0.92), mezclaColor(teja, '#ffd9a0', 0.16)][i] })));
  }
  p.tubo({ puntos: [[-An / 2 - 0.02, H + hr + 0.17, 0], [0, H + hr + 0.15, 0], [An / 2 + 0.02, H + hr + 0.17, 0]], radio: 0.15, lados: 14, color: tono(teja, 0.86) });
  // el entramado: tiras de tela cosidas a la pared
  const viga = (x0, y0, x1, y1, z) => {
    const l = Math.hypot(x1 - x0, y1 - y0), a = Math.atan2(y1 - y0, x1 - x0), nx = -Math.sin(a) * 0.066, ny = Math.cos(a) * 0.066;
    p.caja({ tam: [l + 0.04, 0.20, 0.11], centro: true, en: [(x0 + x1) / 2, (y0 + y1) / 2, z], gira: [0, 0, a / G], color: mad, canto: 0.045 });
    for (const k of [-1, 1]) puntada(p, [[x0 + k * nx, y0 + k * ny, z + 0.056], [x1 + k * nx, y1 + k * ny, z + 0.056]], { paso: 0.17, largo: 0.09, grosor: 0.015 });
  };
  const ventana = (cx, cy, z, a) => {
    p.caja({ tam: [a + 0.24, a + 0.24, 0.12], centro: true, en: [cx, cy, z], color: mad, canto: 0.055 });
    p.caja({ tam: [a, a, 0.10], centro: true, en: [cx, cy, z + 0.03], canto: 0.045, ...(o.luces ? { color: '#ffd98a', emite: '#ffc45e', fuerza: 1.3 } : { color: '#5b8fd6' }) });
    for (const s of [-1, 1]) p.extrusion({ forma: [[0, 0], [s * a * 0.44, 0], [s * a * 0.44, -a * 0.90], [s * a * 0.33, -a * 0.90], [s * a * 0.26, -a * 0.55]], fondo: 0.045, en: [cx + s * a * 0.02, cy + a * 0.47, z + 0.09], color: '#fff3dc' });      // los visillos, recogidos a los lados
    p.caja({ tam: [a, 0.07, 0.07], centro: true, en: [cx, cy, z + 0.10], color: mad }); p.caja({ tam: [0.07, a, 0.07], centro: true, en: [cx, cy, z + 0.10], color: mad });
    if (r() < 0.45) {
      p.caja({ tam: [a + 0.24, 0.20, 0.26], en: [cx, cy - a / 2 - 0.34, z + 0.14], color: tono(teja, 0.96), canto: 0.06 });
      for (let i = 0; i < 4; i++) { const x = cx - a / 2 + 0.06 + (i * (a - 0.12)) / 3; p.esfera({ radio: 0.10, en: [x, cy - a / 2 - 0.13, z + 0.15], color: '#58a345' }); p.esfera({ radio: 0.075, en: [x, cy - a / 2 - 0.05, z + 0.21], color: i % 2 ? '#f2566b' : '#ffc93c' }); }
    }
  };
  const fachada = (Wp, Dp, y0, baja) => {
    const z = Dp / 2 + 0.03, x0 = -Wp / 2 + 0.085, x1 = Wp / 2 - 0.085, vanos = Math.max(2, Math.round(Wp / 1.7)), av = (x1 - x0) / vanos;
    viga(-Wp / 2, y0 + 0.10, Wp / 2, y0 + 0.10, z); viga(-Wp / 2, y0 + h1 - 0.085, Wp / 2, y0 + h1 - 0.085, z);
    for (let i = 0; i <= vanos; i++) viga(x0 + av * i, y0 + 0.17, x0 + av * i, y0 + h1 - 0.17, z);
    const iPuerta = baja ? r.entero(0, vanos - 1) : -1;
    for (let i = 0; i < vanos; i++) {
      const cx = x0 + av * (i + 0.5);
      if (i === iPuerta) {
        const ap = Math.min(1.05, av - 0.30), arco = (q, h) => { const l = [[-q, 0], [q, 0], [q, h - q]]; for (let k = 1; k < 10; k++) l.push([q * Math.cos((k / 10) * Math.PI), h - q + q * Math.sin((k / 10) * Math.PI)]); return [...l, [-q, h - q]]; };
        p.extrusion({ forma: arco(ap / 2 + 0.11, 2.22), fondo: 0.14, en: [cx, 0, z], color: mad }); p.extrusion({ forma: arco(ap / 2, 2.1), fondo: 0.14, en: [cx, 0, z + 0.04], color: '#2f9c95' });
        puntada(p, arco(ap / 2 - 0.09, 2.0).slice(1).map(([x, y]) => [cx + x, y + 0.09, z + 0.112]), { paso: 0.13, largo: 0.07, grosor: 0.014 });
        p.esfera({ radio: 0.075, en: [cx + ap * 0.30, 1.0, z + 0.13], color: '#ffc93c' });
        p.caja({ tam: [ap + 0.5, 0.14, 0.55], en: [cx, 0, z + 0.27], color: '#cfc6bd', canto: 0.06 });
      } else if (r() < 0.62) ventana(cx, y0 + h1 * 0.62, z, Math.min(0.92, av - 0.46));
      else if (r() < 0.5) viga(cx - av / 2 + 0.085, y0 + 0.17, cx + av / 2 - 0.085, y0 + h1 - 0.17, z);
      else viga(cx - av / 2 + 0.085, y0 + h1 - 0.17, cx + av / 2 - 0.085, y0 + 0.17, z);
    }
  };
  fachada(W, D, 0, true); if (dos) fachada(Wt, Dt, h1, false);
  for (const [Wp, Dp, y0] of dos ? [[W, D, 0], [Wt, Dt, h1]] : [[W, D, 0]]) for (const sx of [-1, 1]) {
    const x = sx * (Wp / 2 + 0.02); for (const y of [0.01, h1 - 0.20]) p.caja({ tam: [0.11, 0.20, Dp], en: [x, y0 + y, 0], color: mad, canto: 0.045 });
    for (const z of [-Dp / 2 + 0.085, 0, Dp / 2 - 0.085]) p.caja({ tam: [0.11, h1 - 0.3, 0.20], en: [x, y0 + 0.15, z], color: mad, canto: 0.045 });
  }
  for (const sx of [-1, 1]) { p.caja({ tam: [0.11, hr - 0.5, 0.20], en: [sx * (Wt / 2 + 0.02), H, 0], color: mad, canto: 0.045 }); p.caja({ tam: [0.11, 0.20, Dt * 0.5], en: [sx * (Wt / 2 + 0.02), H + hr * 0.42, 0], color: mad, canto: 0.045 }); }
  if (o.chimenea) {
    const sx = r.signo(), yc = H + hr * 0.25, al = hr * 0.85 + 0.6, x = sx * Wt * 0.27, z = -Dt * 0.17;
    p.caja({ tam: [0.70, al, 0.70], en: [x, yc, z], color: '#d8795c', canto: 0.09 }); p.caja({ tam: [0.88, 0.20, 0.88], en: [x, yc + al - 0.04, z], color: '#efe2cf', canto: 0.08 });
    for (const [dx, k] of [[-0.14, 0.80], [0.16, 0.66], [-0.1, 0.52]]) p.caja({ tam: [0.26, 0.13, 0.04], centro: true, en: [x + dx, yc + al * k, z + 0.35], color: '#e9967a', canto: 0.018 });
  }
  return p.fin();
});

rehacer('camino', { vale: (o) => ['tierra', undefined, null].includes(o.textura) }, (o) => {
  const p = new Pieza('camino', { tinta: 'suelo' }), L = o.largo, A = o.ancho, n = Math.max(2, Math.ceil(L / 0.5)), color = o.color || '#c4955c', borde = (s, z) => s * (A / 2 + 0.09 * Math.sin(z * 0.9 + s) + 0.06 * Math.sin(z * 2.1 + s * 2));
  const franja = (x0, x1, y) => {                                     // de un borde a otro, siguiendo el contorno ondulado
    const pos = [], uv = [], idx = []; for (let i = 0; i <= n; i++) { const z = -L / 2 + (i / n) * L; for (const f of [x0, x1]) { pos.push(f(z), y, z); uv.push(f(z) / 7, z / 7); } }
    for (let i = 0; i < n; i++) { const a = i * 2; idx.push(a, a + 2, a + 1, a + 2, a + 3, a + 1); }
    return tira3(pos, uv, idx);
  };
  p.malla(franja((z) => borde(-1, z) - 0.10, (z) => borde(1, z) + 0.10, 0.008), { color: tono(color, 0.80), sombra: false });
  p.malla(franja((z) => borde(-1, z), (z) => borde(1, z), 0.016), { textura: tex.pano({ color, metros: 7 }), sombra: false });
  for (const s of [-1, 1]) puntada(p, Array.from({ length: n + 1 }, (_, i) => { const z = -L / 2 + (i / n) * L; return [borde(s, z) - s * 0.10, 0.017, z]; }), { arriba: [0, 1, 0], paso: 0.18, largo: 0.10, grosor: 0.026, color: '#f3dfb6', redondas: true });
  const r = azar(L * 7 + A);                                         // unos cantos redondos en la orilla, que no estorban a quien anda
  for (let i = 0; i < L * 0.8; i++) { const s = r.signo(), z = r.entre(-0.49, 0.49) * L, q = r.entre(0.05, 0.11); p.esfera({ radio: q, en: [borde(s, z) + s * r.entre(-0.05, 0.14), 0.01, z], escala: [1.2, 0.62, 1], color: ['#d9cfc4', '#c7b8ab', '#e6d3b8'][i % 3] }); }
  return p.fin();
});
function tira3(pos, uv, idx) { const g = new BufferGeometry(); g.setAttribute('position', new Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals(); return g; }

// ---------------------------------------------------------------------------------------------------------------------
// Con la forma del «3D realista» (motor/taller/estudio/objetos.py, que no se toca): sus medidas y sus perfiles, más gordos y sin herrajes finos
// ---------------------------------------------------------------------------------------------------------------------
rehacer('farola', { op: { color: '#3d4a78' } }, (o) => {
  // `poste`: el torno de la base, el fuste que se curva y el cabezal. Allí mide 4,92 m con el brazo hacia −Y; aquí, `alto` y hacia +X
  const p = new Pieza('farola'), k = o.alto / 4.92, b = o.brazo / 1.08, gordo = 1.55, punto = ([y, z]) => [-y * b, z * k + 0.28 * (1 - k), 0];
  p.torno({ perfil: [[0.14, 0], [0.14, 0.05], [0.09, 0.12], [0.075, 0.5], [0.05, 0.56], [0.05, 0.62]].map(([r, y]) => [r * gordo, y]), color: o.color });
  p.cilindro({ radio: 0.05 * gordo, radio2: 0.036 * gordo, alto: punto([0, 4.3])[1] - 0.5, en: [0, 0.5, 0], lados: 16, color: o.color });
  p.tubo({ puntos: [[0, 4.3], [-0.12, 4.75], [-0.45, 4.92], [-0.85, 4.92]].map(punto), radio: 0.036 * gordo, lados: 16, color: o.color });
  const [cx, cy] = punto([-1.08, 4.86]);
  p.torno({ perfil: [[0.30, 0], [0.27, 0.10], [0.15, 0.19], [0.04, 0.23]], en: [cx, cy - 0.03, 0], color: '#ffc93c' });
  p.esfera({ radio: 0.19, en: [cx, cy - 0.02, 0], escala: [1, 0.72, 1], color: '#fff0c8', emite: o.colorLuz, fuerza: 1.5, sombra: false });
  p.torno({ perfil: [[0.10, 0], [0.12, 0.05], [0.10, 0.10]], en: [0, 0.9, 0], color: '#ffc93c' });
  if (o.luz) p.luz({ en: [cx, cy - 0.45, 0], color: o.colorLuz, fuerza: o.fuerza, alcance: o.alcance });
  return p.fin();
});

rehacer('banco_calle', { op: { color: '#d98f4e', metal: '#3d4a78' } }, (o) => {
  // `banca`: cinco listones de asiento, tres de respaldo inclinado 17°, patas de tubo y brazos. Allí el frente es −Y; aquí, +Z. Cojín en vez de listones finos
  const p = new Pieza('banco_calle'), L = o.largo, t = ([y, z]) => [-y, z];
  for (let i = 0; i < 3; i++) p.caja({ tam: [L, 0.085, 0.145], centro: true, en: [0, 0.45, 0.16 - i * 0.155], color: i % 2 ? tono(o.color, 0.93) : o.color, canto: 0.036 });
  for (let i = 0; i < 2; i++) { const q = [0, 0.64 + i * 0.19, -0.25 - i * 0.055]; p.caja({ tam: [L, 0.165, 0.075], centro: true, en: q, gira: [-17, 0, 0], color: i ? o.color : tono(o.color, 0.93), canto: 0.034 }); puntada(p, [[-L / 2 + 0.06, q[1] + 0.01, q[2] + 0.040], [L / 2 - 0.06, q[1] + 0.01, q[2] + 0.040]], { paso: 0.10, largo: 0.055, grosor: 0.012 }); }
  for (const s of [-1, 1]) {
    const x = s * L * 0.3875, tubo = (ps, radio) => p.tubo({ puntos: ps.map(t).map(([z, y]) => [x, y, z]), radio, lados: 10, color: o.metal });
    // la pata de delante sube de una pieza hasta el brazo; un tubo aparte dejaba un pellizco en la junta
    tubo([[-0.21, 0.03], [-0.21, 0.35], [-0.19, 0.60], [-0.06, 0.66], [0.26, 0.67]], 0.034); tubo([[0.29, 0.03], [0.22, 0.40], [0.33, 0.88]], 0.034); tubo([[-0.20, 0.39], [0.22, 0.39]], 0.030);
  }
  return p.fin();
});
