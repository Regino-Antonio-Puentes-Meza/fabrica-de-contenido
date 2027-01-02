// La cara: una receta para las tres direcciones. Dice qué piezas hay (párpados, iris, cejas, boca) y sus contornos, en metros sobre la
// cabeza vista de frente; muneco.js las cose, las funde o las recorta. Cada expresión son números, así que se puede ir de una a otra.
//   sup, inf   cuánto abre el párpado de arriba (1 = del todo) y cuánto sube el de abajo · giro: + cae por fuera (pena), - por dentro (enfado)
//   mira       hacia dónde va el iris [x, y], de -1 a 1 · pupila, iris: su tamaño · ojo: cuánto se agranda el ojo entero
export const CARAS = {
  neutro: { sup: 0.87, inf: 0, giro: 0, pupila: 0.52, ceja: { y: 0, giro: 0.05, arco: 0.5 }, boca: { tipo: 'linea', c: 0.42, w: 0.74 } },
  contento: { sup: 1.06, inf: 0, giro: 0, pupila: 0.56, ceja: { y: 0.012, giro: 0.08, arco: 0.85 }, boca: { tipo: 'abierta', w: 1, alto: 1 }, rubor: 1.25 },
  sorpresa: { ojo: 1.1, sup: 1.4, inf: -0.2, giro: 0, pupila: 0.4, iris: 0.84, ceja: { y: 0.030, giro: 0.05, arco: 1.25 }, boca: { tipo: 'o', w: 0.40, alto: 1.02 } },
  triste: { sup: 0.76, inf: 0.06, giro: 0.5, pupila: 0.62, mira: [0, -0.22], ceja: { y: 0.006, giro: 0.62, arco: 0.1 }, boca: { tipo: 'linea', c: -0.62, w: 0.56 }, lagrima: true, rubor: 0.8 },
  enfado: { sup: 0.70, inf: 0.1, giro: -0.62, pupila: 0.45, ceja: { y: -0.017, giro: -0.62, arco: -0.05, g: 1.25 }, boca: { tipo: 'dientes', w: 0.82, alto: 0.46, c: -0.5 } },
  miedo: { ojo: 1.08, sup: 1.35, inf: -0.2, giro: 0.1, pupila: 0.32, iris: 0.70, mira: [0.05, 0.05], ceja: { y: 0.020, giro: 0.6, arco: 0.35 }, boca: { tipo: 'onda', w: 0.88, alto: 0.2 }, rubor: 0 },
  curioso: { sup: 0.96, inf: 0.04, giro: 0, pupila: 0.58, mira: [0.22, 0.12], ceja: { y: 0.012, giro: 0.05, arco: 0.8, una: 0.014 }, boca: { tipo: 'linea', c: 0.55, w: 0.6, lado: 0.16 } },
  bonachon: { sup: 1.04, inf: 0, giro: 0, pupila: 0.54, ceja: { y: 0.008, giro: 0.2, arco: 0.7 }, boca: { tipo: 'abierta', w: 0.78, alto: 0.62 }, rubor: 1.2 },
};
const r2 = (x) => Math.sqrt(Math.max(0, x));
/** Las tres formas de ojo: hasta dónde llega por arriba y por abajo en cada `u` (de -1 a 1; 1, la comisura de fuera). */
export const OJOS = {
  canica: { top: (u) => r2(1 - u * u), bot: (u) => -r2(1 - u * u) },
  almendra: { top: (u) => 1.0 * (1 - Math.abs(u) ** 2.3) + 0.16 * u, bot: (u) => -0.92 * (1 - Math.abs(u) ** 2.6) + 0.16 * u },
  gajo: { top: (u) => 1.05 * r2(1 - Math.abs(u) ** 2.4), bot: (u) => -0.62 * r2(1 - Math.abs(u) ** 9) },
};

export function cara(A, e, op = {}) {
  const X = { ...CARAS.neutro, ...(typeof e === 'string' ? CARAS[e] : e), ...op }, L = [], O = A.ojo, k = X.ojo ?? 1, alzaO = O.alza || 0, B = A.boca, alzaB = B.alza || 0;
  if (typeof e === 'string' && !CARAS[e]) throw new Error('no hay cara «' + e + '»');
  const mira = X.mira || [0, 0], forma = OJOS[O.forma];
  const mete = L.push.bind(L); let cc = [0, 0]; L.push = (o) => mete({ c: cc, ...o });      // `cc`: en torno a qué se está dibujando
  for (const s of [-1, 1]) {
    cc = [s * O.x, O.y];
    const cx = s * O.x, w = O.w * k, h = O.h * k, u = (x) => Math.max(-1, Math.min(1, (x - cx) / w)) * s;
    const top = (x) => O.y + h * forma.top(u(x)), bot = (x) => O.y + h * forma.bot(u(x)), ojo = { x0: cx - w, x1: cx + w, top, bot };
    const domo = { x: cx, y: O.y, w: w * 1.16, h: h * 1.16, alto: O.domo ?? 0.013 }, alto = (x, y) => { const q = 1 - ((x - cx) / domo.w) ** 2 - ((y - O.y) / domo.h) ** 2; return q > 0 ? domo.alto * Math.sqrt(q) : 0; };
    const m = O.marco ?? 0.0042, wm = w + m, um = (x) => Math.max(-1, Math.min(1, (x - cx) / wm)) * s;
    L.push({ tipo: 'lente', nombre: 'marco', x0: cx - wm, x1: cx + wm, top: (x) => O.y + (h + m) * forma.top(um(x)), bot: (x) => O.y + (h + m) * forma.bot(um(x)), base: alzaO, grosor: 0.0045, domo: { ...domo, alto: domo.alto * 0.6 }, color: 'tinta', sombra: false });
    L.push({ tipo: 'lente', nombre: 'esclera', ...ojo, base: alzaO + 0.003, grosor: 0.003, domo, color: 'esclera', sombra: false });
    const r = O.iris * k * (X.iris ?? 1), ix = cx + mira[0] * (w - r * 0.8) + s * (O.bizco ?? -0.03) * w, iy = O.y + mira[1] * (h - r * 0.5) + (O.sube ?? 0) * h;
    L.push({ tipo: 'iris', nombre: 'iris', x: ix, y: iy, r, ojo, base: alzaO + 0.0062, alto: 0.0055, domo, color: 'iris', pupila: X.pupila });
    // los párpados: de la piel, por encima del vidrio, con su pestaña de hilo
    const raya = (x) => O.y + h * (2 * X.sup - 1) - X.giro * h * u(x) * 0.62 - 0.10 * h * u(x) ** 2, ancho = O.pieza ? 1.05 : 1.24, lejos = O.pieza ? 1.07 : 1.30, we = w * ancho, ue = (x) => Math.max(-1, Math.min(1, (x - cx) / we)) * s, topP = (x) => O.y + h * lejos * forma.top(ue(x)) + 0.0015, botP = (x) => O.y + h * lejos * forma.bot(ue(x)) - 0.0015, dentro = { ojo, w, cx, we, alza: alzaO };
    const sup = (x) => { const y = raya(x); return y >= top(x) + 0.0008 ? topP(x) : Math.max(botP(x), y); };      // donde el párpado no llega al ojo, no hay párpado
    const pestana = (x) => Math.min(raya(x), O.y + (h + m * 0.7) * forma.top(um(x)));
    if (X.sup < 1.2) {
      L.push({ tipo: 'lente', nombre: 'parpado', x0: cx - we, x1: cx + we, top: topP, bot: sup, base: alzaO + 0.0098, grosor: 0.0042, domo, color: 'parpado', funde: O.pieza ? 0 : 1, ...dentro });
      const pts = []; for (let i = 0; i <= 44; i++) { const x = cx - wm * Math.cos((i / 44) * Math.PI), y = Math.max(pestana(x), O.y + (h + m) * forma.bot(um(x))); pts.push([x, y, alto(x, y) + (raya(x) < top(x) ? 0.0068 : 0)]); } L.push({ tipo: 'hilo', pts, r: 0.0031, color: 'tinta', alto: alzaO + 0.0060, vueltas: 2 });
    } else { const pts = []; for (let i = 0; i <= 44; i++) { const x = cx - wm * Math.cos((i / 44) * Math.PI), y = O.y + (h + m * 0.7) * forma.top(um(x)); pts.push([x, y, alto(x, y)]); } L.push({ tipo: 'hilo', pts, r: 0.0031, color: 'tinta', alto: alzaO + 0.006, vueltas: 2 }); }
    if (O.pestanas) for (let i = 0; i < 2; i++) { const x = cx + s * wm * (0.80 + 0.16 * i), y = X.sup < 1.2 ? pestana(x) : O.y + (h + m * 0.7) * forma.top(um(x)); L.push({ tipo: 'hilo', pts: [[x, y, alto(x, y)], [x + s * 0.0105, y + 0.0075 - 0.003 * i, alto(x, y) * 0.8], [x + s * 0.018, y + 0.0165 - 0.0055 * i, 0.002]], r: 0.0027, color: 'tinta', alto: alzaO + 0.011, vueltas: 2 }); }
    if (X.inf > 0 && O.pieza) L.push({ tipo: 'lente', nombre: 'parpado_i', x0: cx - we, x1: cx + we, bot: botP, top: (x) => Math.max(botP(x), Math.min(topP(x), O.y - h + 2 * h * X.inf - 0.16 * h * u(x) ** 2)), base: alzaO + 0.0092, grosor: 0.0040, domo, color: 'parpado', funde: O.pieza ? 0 : -1, ...dentro });
    // la ceja, por encima de lo que abulta el párpado en cada punto: en el enfado baja hasta él, y se quedaba debajo
    const f01 = (v) => Math.max(0, Math.min(1, v)), lomo = (x, y) => { if (X.sup >= 1.2 || y < raya(x) - 0.006) return 0; const s = f01(Math.hypot(f01((Math.abs(x - cx) - w) / (we - w)), f01((y - top(x)) / (topP(x) - top(x) || 1)))); return (alto(x, y) + 0.0140) * (1 - s * s * (3 - 2 * s)); };
    const c = A.ceja, q = X.ceja, ys = O.y + c.y + (q.y || 0) * (q.y > 0 ? c.sube ?? 1 : 1) + (q.una && s > 0 ? q.una : 0), hebras = c.hebras || 1;
    if (c.g) for (let j = 0; j < hebras; j++) { const pts = [], d = (j - (hebras - 1) / 2) * c.g * 1.25; for (let i = 0; i <= 16; i++) { const v = i / 8 - 1, x = cx + s * (c.dx || 0) + s * v * c.w; const y = ys + d * (1 - 0.5 * Math.max(0, v)) - q.giro * c.w * v * 0.85 + (q.arco ?? 0) * c.w * 0.42 * (1 - v * v) + (hebras > 1 ? 0.003 * Math.sin(i * 1.9 + j * 2) : 0); pts.push([x, y, lomo(x, y)]); } L.push({ tipo: 'hilo', pts, r: (t) => c.g * (q.g || 1) * (0.72 + 0.4 * Math.sin(Math.PI * Math.min(1, (s > 0 ? t : 1 - t) * 0.9 + 0.1) ** 0.75)), color: 'ceja', alto: alzaO + (c.alto ?? 0.0035), vueltas: 3 }); }
    // el rubor: tres puntadas, siempre tres
    const R = A.rubor, f = X.rubor ?? 1; if (R) cc = [s * R.x, R.y];
    if (R && f && R.w) L.push({ tipo: 'lente', nombre: 'rubor', x0: s * R.x - R.w, x1: s * R.x + R.w, top: (x) => R.y + R.h * f * r2(1 - ((x - s * R.x) / R.w) ** 2), bot: (x) => R.y - R.h * f * r2(1 - ((x - s * R.x) / R.w) ** 2), base: (R.alza || 0) - 0.0012, grosor: 0.0024, color: 'rubor', sombra: false });
    else if (R && f) for (let i = -1; i <= 1; i++) { const x = s * (R.x + i * 0.0145), y = R.y + (X.boca.tipo === 'abierta' ? 0.008 : 0); L.push({ tipo: 'hilo', pts: [[x - s * 0.0035, y - 0.0115 * f], [x, y, 0.0008], [x + s * 0.0035, y + 0.0115 * f]], r: 0.0036, color: 'rubor', alto: (R.alza || 0) + 0.0016, vueltas: 2 }); }
  }
  if (X.lagrima) { cc = [O.x, O.y]; const x = O.x + O.w * 0.55, y = O.y - O.h - 0.026, a = 0.0135; L.push({ tipo: 'lente', nombre: 'lagrima', x0: x - a, x1: x + a, top: (q) => { const v = Math.abs(q - x) / a; return y + 0.026 * (1 - v ** 0.62); }, bot: (q) => y - 0.0145 * r2(1 - ((q - x) / a) ** 2), base: alzaO + 0.001, grosor: 0.009, color: 'lagrima', mate: 'liso', nx: 24 }); }
  if (A.nariz) { const n = A.nariz; cc = [0, n.y]; L.push({ tipo: 'lente', nombre: 'nariz', x0: -n.w, x1: n.w, top: (x) => n.y + n.h * r2(1 - (x / n.w) ** 2), bot: (x) => n.y - n.h * r2(1 - (x / n.w) ** 2), base: -0.002, grosor: 0, domo: { x: 0, y: n.y, w: n.w, h: n.h, alto: n.alto }, color: 'nariz' }); }
  // la boca
  cc = [0, B.y]; const b = X.boca, W = B.w * (b.w ?? 1), H = B.h * (b.alto ?? 1), y0 = B.y, x0 = B.w * (b.lado || 0), v = (x) => Math.max(-1, Math.min(1, (x - x0) / W)), tramo = (f, n = 24, a = -1, z = 1) => [...Array(n + 1)].map((_, i) => { const q = a + ((z - a) * i) / n; return [x0 + W * q, f(q)]; });
  const linea = (pts, r = B.r || 0.0036) => L.push({ tipo: 'hilo', pts, r, color: 'tinta', alto: alzaB + 0.0022, vueltas: 2, sobre: 1.6 });
  if (b.tipo === 'linea') {
    const f = (q) => y0 + b.c * W * 0.62 * (q * q - 0.45); linea(tramo(f));
    if (!B.lisa) for (const s of [-1, 1]) { const x = x0 + s * W, y = f(s), i = b.c > 0 ? 1 : -1; linea([[x - s * 0.0045, y + 0.0065 * i], [x, y], [x + s * 0.0045, y - 0.0065 * i]], 0.0028); }      // la puntada de la comisura
  } else if (b.tipo === 'onda') { const f = (q) => y0 + H * 0.9 * Math.sin(q * Math.PI * 2.5) * (1 - 0.25 * q * q); linea(tramo(f, 40), 0.0042); }
  else {
    let t, a; const redondo = (q, n) => Math.max(0, 1 - Math.abs(q) ** n);
    if (b.tipo === 'abierta') { t = (q) => y0 + H * (0.16 - 0.20 * redondo(q, 2)); a = (q) => y0 + H * (0.16 - 1.05 * redondo(q, 2.4) ** 0.62); }
    else if (b.tipo === 'o') { t = (q) => y0 + H * 0.36 * r2(1 - q * q); a = (q) => y0 - H * 0.60 * r2(1 - q * q); }
    else { const c = (q) => y0 + (b.c || 0) * W * 0.5 * (q * q - 0.4); t = (q) => c(q) + H * 0.5 * redondo(q, 8) ** 0.5; a = (q) => c(q) - H * 0.5 * redondo(q, 8) ** 0.5; }
    const T = (x) => t(v(x)), Z = (x) => a(v(x)); L.push({ tipo: 'lente', nombre: 'boca', x0: x0 - W, x1: x0 + W, top: T, bot: Z, base: alzaB + 0.0006, grosor: 0.0022, color: b.tipo === 'dientes' ? 'dientes' : 'boca', sombra: false, nx: 36, ny: 14 });
    if (b.tipo === 'abierta' || b.tipo === 'o') { const wl = W * (b.tipo === 'o' ? 0.72 : 0.60), yl = y0 - H * (b.tipo === 'o' ? 0.30 : 0.50); L.push({ tipo: 'lente', nombre: 'lengua', x0: x0 - wl, x1: x0 + wl, top: (x) => Math.max(Z(x) + 0.002, yl + H * 0.10 * Math.cos(((x - x0) / wl) * Math.PI)), bot: (x) => Z(x) + 0.0022, base: alzaB + 0.0022, grosor: 0.0050, color: 'lengua', sombra: false }); }
    if (b.tipo === 'abierta') { const wd = W * 0.74; L.push({ tipo: 'lente', nombre: 'dientes', x0: x0 - wd, x1: x0 + wd, top: (x) => T(x) - 0.0008, bot: (x) => Math.max(Z(x), T(x) - H * 0.215 * redondo((x - x0) / wd, 6) ** 0.5), base: alzaB + 0.0018, grosor: 0.0040, color: 'dientes', sombra: false }); }
    if (b.tipo === 'dientes') { for (const q of [-0.5, 0, 0.5]) linea([[x0 + W * q, t(q) - 0.002], [x0 + W * q, a(q) + 0.002]], 0.0019); }
    const borde = [...tramo(t, 26), ...tramo(a, 26).reverse().slice(1)]; linea(borde, B.r ? B.r * 0.9 : 0.0032);
  }
  return L;
}
