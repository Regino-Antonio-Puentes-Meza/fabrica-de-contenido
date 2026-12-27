// El personaje del estilo «3D detallado» (prototipo G1): una malla con esqueleto, dedos, cara con gestos y ropa, hecha en el
// taller (motor/taller/persona.py) y guardada en motor/modelos/<modelo>.glb. Entiende las mismas fichas que los otros dos
// estilos: poses, expresiones, acciones, `habla`, `miraA`, objetos no todavía.
//
//   - Brazos y piernas: la mano y el pie van a su sitio (el de la pose del dibujo, llevado a este cuerpo) y el codo y la
//     rodilla salen solos (dos huesos). Los dedos, los gestos de manos3d.js.
//   - Cara: cada expresión es una mezcla de gestos con los nombres de ARKit; al hablar, la forma de la boca sale de las
//     letras de la palabra que suena.
//   - Los ojos no giran: el iris se pinta en el globo hacia donde mira.
import * as THREE from './tres.js';
import { GLTFLoader } from '../vendor/GLTFLoader.js';
import { CAPA, matDetalle, matContacto } from './materiales.js';
import { MEDIDAS as M, crearAspecto, esqueleto } from './personaje.js';
import { GESTOS, mano } from './manos3d.js';
import { azar, limita, mezcla, semillaDe, CURVAS } from './util.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion();
const RAD = Math.PI / 180, PI = Math.PI;
const EJE_X = V(1, 0, 0), EJE_Y = V(0, 1, 0), EJE_Z = V(0, 0, 1);
const dos = (n, v) => ({ [n + 'Left']: v, [n + 'Right']: v });

// Cada expresión de la casa, en gestos de cara (0 a 1). `mira`: hacia dónde van los ojos [x, y].
const EXPR = {
  neutro: { ...dos('mouthSmile', 0.3), ...dos('eyeWide', 0.25) },
  contento: { ...dos('mouthSmile', 0.75), ...dos('cheekSquint', 0.3), ...dos('browOuterUp', 0.25), ...dos('eyeWide', 0.25) },
  risa: { ...dos('mouthSmile', 1), jawOpen: 0.42, ...dos('cheekSquint', 0.6), ...dos('eyeBlink', 0.35), ...dos('browOuterUp', 0.35) },
  sorpresa: { browInnerUp: 0.9, ...dos('browOuterUp', 1), ...dos('eyeWide', 0.9), jawOpen: 0.45, mouthFunnel: 0.45 },
  miedo: { browInnerUp: 1, ...dos('browOuterUp', 0.3), ...dos('eyeWide', 1), ...dos('mouthStretch', 0.8), jawOpen: 0.2, ...dos('mouthFrown', 0.4) },
  enfado: { ...dos('browDown', 1), ...dos('noseSneer', 0.5), ...dos('mouthFrown', 0.65), ...dos('mouthPress', 0.4), ...dos('eyeSquint', 0.45) },
  triste: { browInnerUp: 1, ...dos('mouthFrown', 0.85), mouthShrugLower: 0.4, ...dos('eyeBlink', 0.22), mira: [0, -0.3] },
  pensativo: { browOuterUpLeft: 0.8, browInnerUp: 0.25, browDownRight: 0.45, mouthPucker: 0.35, mouthLeft: 0.4, mira: [0.5, 0.55] },
  sospecha: { browDownRight: 0.9, browOuterUpLeft: 0.6, ...dos('eyeSquint', 0.8), ...dos('mouthPress', 0.4), mouthRight: 0.25, mira: [0.6, 0] },
  dormido: { ...dos('eyeBlink', 1), jawOpen: 0.12 },
  guino: { eyeBlinkLeft: 1, cheekSquintLeft: 0.7, ...dos('mouthSmile', 0.6), mouthSmileLeft: 0.95, browOuterUpRight: 0.4 },
  pillo: { mouthSmileLeft: 0.9, mouthSmileRight: 0.25, browOuterUpLeft: 0.8, browDownRight: 0.4, ...dos('eyeSquint', 0.4), mira: [0.35, 0] },
  llorando: { browInnerUp: 1, ...dos('eyeBlink', 0.75), ...dos('mouthFrown', 0.9), ...dos('mouthStretch', 0.4), jawOpen: 0.38, ...dos('cheekSquint', 0.6) },
  mareado: { ...dos('eyeBlink', 0.45), browInnerUp: 0.6, jawOpen: 0.18, mouthLeft: 0.4, ...dos('mouthFrown', 0.35) },
  serio: { ...dos('browDown', 0.4), ...dos('mouthPress', 0.35), ...dos('mouthFrown', 0.15) },
  grito: { jawOpen: 1, ...dos('browDown', 0.8), ...dos('noseSneer', 0.7), ...dos('mouthUpperUp', 0.5), ...dos('mouthLowerDown', 0.6), ...dos('eyeSquint', 0.3) },
  asco: { ...dos('noseSneer', 1), ...dos('mouthUpperUp', 0.55), ...dos('browDown', 0.55), ...dos('mouthFrown', 0.45), ...dos('eyeSquint', 0.5) },
  dolor: { ...dos('eyeBlink', 0.8), ...dos('eyeSquint', 0.8), ...dos('mouthStretch', 0.9), ...dos('browDown', 0.6), jawOpen: 0.15, ...dos('mouthUpperUp', 0.4) },
  aburrido: { ...dos('eyeBlink', 0.5), ...dos('mouthFrown', 0.25), mouthLeft: 0.2 },
  orgulloso: { ...dos('mouthSmile', 0.55), ...dos('eyeBlink', 0.3), ...dos('browOuterUp', 0.45) },
  nervioso: { ...dos('mouthStretch', 0.7), browInnerUp: 0.8, ...dos('mouthSmile', 0.35), ...dos('eyeWide', 0.35), jawOpen: 0.08 },
  codicia: { ...dos('eyeWide', 0.6), ...dos('mouthSmile', 1), jawOpen: 0.22, ...dos('browOuterUp', 0.7), ...dos('cheekSquint', 0.4) },
};
// las letras de la palabra que suena, en formas de boca (español e inglés; lo que no esté, no mueve)
const VISEMA = { a: 'aa', e: 'E', i: 'I', y: 'I', o: 'O', u: 'U', w: 'U', m: 'PP', b: 'PP', p: 'PP', f: 'FF', v: 'FF', t: 'DD', d: 'DD', n: 'nn', l: 'nn', ñ: 'nn',
  s: 'SS', z: 'TH', c: 'SS', x: 'SS', j: 'CH', r: 'RR', k: 'kk', g: 'kk', q: 'kk' };
/** Formas de la boca en el punto `k` (0..1) de una palabra: { viseme_X: peso }. Cada letra se funde con sus vecinas. */
export function visemas(texto, k) {
  const l = [...String(texto).normalize('NFD').replace(/n\u0303/gi, 'ñ').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/ch/g, 'j').replace(/qu/g, 'q').replace(/h/g, '')].map((c) => VISEMA[c]).filter(Boolean);
  const r = {}; if (!l.length) return r;
  const x = k * l.length - 0.5;
  for (let i = Math.max(0, Math.floor(x) - 1); i <= Math.min(l.length - 1, Math.floor(x) + 2); i++) {
    const w = Math.max(0, 1 - Math.abs(i - x) / 1.15); if (w > 0) r['viseme_' + l[i]] = Math.min(1, (r['viseme_' + l[i]] || 0) + w);
  }
  const borde = Math.min(1, Math.min(k, 1 - k) * l.length * 1.6 + 0.35);
  for (const n in r) r[n] *= borde;
  return r;
}

const _bajados = new Map();
async function baja(url) {
  if (!_bajados.has(url)) _bajados.set(url, fetch(url).then((r) => { if (!r.ok) throw new Error(`no está el modelo ${url}`); return r.arrayBuffer(); }));
  return _bajados.get(url);
}

/** Lo común a personas y animales: el modelo cargado, sus huesos en reposo, y cómo se llevan, se giran y se vuelven a poner. */
export class ConEsqueleto {
  constructor(nombre, def, gltf, altura) {
    this.nombre = nombre; this.altura = def.altura ?? altura; this.semilla = semillaDe(nombre);
    const r = azar(this.semilla + 5); this.parpadeos = []; let t = r.entre(0.3, 2);
    while (t < 600) { this.parpadeos.push(t); t += r.entre(1.2, 3.8); }
    this.grupo = new THREE.Group(); this.grupo.name = 'actorD:' + nombre;
    this.raiz = new THREE.Group(); this.modelo = gltf.scene; this.raiz.add(this.modelo); this.grupo.add(this.raiz);
    this.modelo.updateMatrixWorld(true); this.baja = V();
    // huesos: cómo están en reposo, en el marco del modelo (mira a +Z)
    this.h = {}; this.modelo.traverse((o) => { if (o.isBone) this.h[o.name] = { b: o, q0: o.getWorldQuaternion(Q()), p0: o.getWorldPosition(V()), l0: o.position.clone(), q: Q(), p: V(), padre: o.parent?.isBone ? o.parent.name : null }; });
    this.orden = []; const pasa = (o) => { if (o.isBone) this.orden.push(o.name); o.children.forEach(pasa); }; pasa(this.modelo);
    this.qRaiz = Q(); const arm = this.h[this.orden[0]].b.parent; arm.getWorldQuaternion(this.qRaiz); this.pRaiz = arm.getWorldPosition(V());
    const caja = new THREE.Box3().setFromObject(this.modelo); this.esc = this.altura / (caja.max.y - caja.min.y); this.suelo = caja.min.y;
    this.uMira = { value: new THREE.Vector2() }; this.caras = []; this.ojos = null;
    this.modelo.traverse((o) => { if (o.userData && o.userData.ojos) this.ojos = o.userData.ojos.map(([a, b, c]) => V(a, c, -b)); });
    this.contacto = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-PI / 2), matContacto());
    this.contacto.layers.set(CAPA.SIN_TINTA); this.contacto.renderOrder = 2; this.grupo.add(this.contacto);
  }

  /** Cada malla del modelo con el nombre completo de su pieza; guarda las que tienen gestos. */
  _mallas(fn) {
    this.modelo.traverse((o) => {
      if (!o.isMesh) return;
      let n = ''; for (let q = o; q && q !== this.modelo; q = q.parent) n += ' ' + q.name;
      o.frustumCulled = false; o.castShadow = o.receiveShadow = true; o.layers.set(CAPA.SIN_TINTA); fn(o, n);
      if (o.morphTargetInfluences) this.caras.push(o);
    });
  }

  _ojo(o, color) {                                          // el globo del ojo: hacia dónde cae cada punto, desde su centro
    const p = o.geometry.attributes.position, d = new Float32Array(p.count * 3), c = V(), [A, B] = this.ojos;
    for (let i = 0; i < p.count; i++) { c.fromBufferAttribute(p, i); c.sub(c.distanceTo(A) < c.distanceTo(B) ? A : B).normalize().toArray(d, i * 3); }
    o.geometry.setAttribute('haciaOjo', new THREE.BufferAttribute(d, 3));
    o.material = matDetalle({ tipo: 'ojo', color, mira: this.uMira, brillo: 0.9, dureza: 140 });
  }

  _gestos(w) { for (const o of this.caras) for (const [n, i] of Object.entries(o.morphTargetDictionary)) o.morphTargetInfluences[i] = w[n] || 0; }

  _planta(e, k) {                                           // el cuerpo en su sitio del plató
    const [x, y, z] = e.pos; this.raiz.position.set(x, y + e.salto - this.suelo * k, z); this.raiz.rotation.set(0, e.yaw ?? 0, 0); this.raiz.rotateZ(e.rotZ || 0);
    const ex = 1 + (e.estiraX - 1) * 0.25, ey = 1 + (e.estiraY - 1) * 0.25;      // los botes del dibujo plano, aquí, a la cuarta parte: con cuerpo, parecían saltos
    this.raiz.scale.set(k * ex, k * ey, k * ex);
  }

  _huesos() {                                               // del marco del modelo al de cada padre
    for (const n of this.orden) {
      const X = this.h[n], P = X.padre ? this.h[X.padre] : null;
      X.b.quaternion.copy(P ? P.q : this.qRaiz).invert().multiply(X.q);
      if (!P) X.b.position.copy(X.p).sub(this.pRaiz).applyQuaternion(this.qRaiz.clone().invert());
    }
  }

  parpadeo(t) {
    const p = this.parpadeos; let lo = 0, hi = p.length - 1;
    while (lo < hi) { const m = (lo + hi + 1) >> 1; if (p[m] <= t) lo = m; else hi = m - 1; }
    const k = (t - p[lo]) / 0.2; return k >= 0 && k < 1 ? Math.sin(k * PI) ** 0.7 : 0;
  }

  // -- huesos: primero se decide cada uno en el marco del modelo, y al final se pasa a su padre
  _lleva(n, q = null) {                                    // su sitio y su giro, llevados por el padre (o con el giro `q`)
    const x = this.h[n], P = x.padre ? this.h[x.padre] : null;
    if (P) { x.p.copy(x.l0).applyQuaternion(P.q).add(P.p); x.q.copy(P.q).multiply(_q1.copy(P.q0).invert()).multiply(x.q0); } else { x.p.copy(x.p0).add(this.baja); x.q.copy(x.q0); }
    if (q) x.q.copy(q);
    return x;
  }
  _gira(n, eje, ang) { const x = this.h[n]; x.q.premultiply(_q1.setFromAxisAngle(eje, ang)); }
  /** Apunta un hueso (de `n` a su hijo `m`) hacia `dir`, sin torcerlo más de lo que ya iba. */
  _apunta(n, m, dir) {
    const x = this.h[n], ahora = this.h[m].l0.clone().applyQuaternion(x.q).normalize();
    x.q.premultiply(_q1.setFromUnitVectors(ahora, dir));
  }
  /** Dos huesos (a, b) hasta `T`, con el codo o la rodilla hacia `polo`. */
  _dos(a, b, c, T, polo) {
    const A = this.h[a].p, l1 = this.h[b].l0.length(), l2 = this.h[c].l0.length();
    const d = T.clone().sub(A); let L = d.length(); const max = (l1 + l2) * 0.995; if (L > max) { d.multiplyScalar(max / L); L = max; } L = Math.max(L, Math.abs(l1 - l2) + 0.02);
    const u = d.clone().normalize(), p = polo.clone().sub(A); p.addScaledVector(u, -p.dot(u)).normalize();
    const cosA = limita((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), -1, 1), codo = u.clone().multiplyScalar(cosA * l1).addScaledVector(p, Math.sqrt(1 - cosA * cosA) * l1);
    this._apunta(a, b, codo.clone().normalize()); this._lleva(b);
    this._apunta(b, c, A.clone().add(u.multiplyScalar(L)).sub(this.h[b].p).normalize()); this._lleva(c);
  }
}

export class ActorDetallado extends ConEsqueleto {
  static async crear(nombre, def) {
    const buf = await baja(`./motor/modelos/${def.modelo || def.animal || 'lola'}.glb`);
    const gltf = await new GLTFLoader().parseAsync(buf.slice(0), './motor/modelos/');
    return def.animal ? new ActorAnimal(nombre, def, gltf) : new ActorDetallado(nombre, def, gltf);
  }

  constructor(nombre, def, gltf) {
    super(nombre, def, gltf, 1.7); this.aspecto = crearAspecto(def);
    // la mano en reposo: hacia dónde van los dedos y a dónde mira la palma
    this.manoR = {};
    for (const l of ['l', 'r']) {
      const H = this.h, s = l === 'l' ? 1 : -1, y = H['middle_01_' + l].p0.clone().sub(H['hand_' + l].p0).normalize();
      const z = V().crossVectors(H['index_01_' + l].p0.clone().sub(H['pinky_01_' + l].p0), y).normalize(); if (z.dot(V(-s, -0.6, 0)) < 0) z.negate();
      this.manoR[l] = { y, z, q: Q().setFromRotationMatrix(new THREE.Matrix4().makeBasis(V().crossVectors(y, z), y, z)) };
    }
    // materiales
    const piel = def.piel && def.piel !== '#ffffff' ? def.piel : '#f2c3a4';
    this._mallas((o, n) => {
      const mapa = o.material.map || null, normal = o.material.normalMap || null;
      if (/eyes/.test(n)) this._ojo(o, def.ojos || '#4f9a86');
      else if (/eyelashes/.test(n)) o.material = matDetalle({ tipo: 'pelo', color: '#1c1416' });
      else if (/eyebrows/.test(n)) o.material = matDetalle({ tipo: 'pelo', color: def.colorCejas || '#4a3024', mapa, alfa: 0.25 });
      else if (/hair/.test(n)) o.material = matDetalle({ tipo: 'pelo', color: '#ffffff', mapa, normal, alfa: 0.4, brillo: 0.35, dureza: 26 });
      else if (/lengua/.test(n)) o.material = matDetalle({ tipo: 'tela', color: '#d9616c', brillo: 0.12, dureza: 30, dosCaras: true });
      else if (/dientes/.test(n)) o.material = matDetalle({ tipo: 'tela', color: '#f7f3ea', brillo: 0.3, dureza: 60, dosCaras: true });
      else if (/clothes/.test(n)) o.material = matDetalle({ tipo: 'tela', color: '#ffffff', mapa, normal, brillo: /shoes|boots/.test(n) ? 0.25 : 0.04, dureza: 24, dosCaras: true });
      else {
        const c = o.geometry.attributes.color; if (c) { o.geometry.setAttribute('mascara', c); o.geometry.deleteAttribute('color'); }
        o.material = matDetalle({ tipo: 'piel', color: piel, labios: def.labios || '#d9827a', brillo: 0.16, dureza: 18 });
      }
    });
  }

  actualizar(e) {
    this.grupo.visible = e.visible !== false; if (!this.grupo.visible) return;
    const H = this.h, [x, y, z] = e.pos, k = this.esc * (e.escala ?? 1), anda = e.anda || 0, fase = (e.paso || 0) * PI * 2, ag = e.agachado || 0;
    this._planta(e, k);
    const S = esqueleto(this.aspecto, { pose: e.pose, t: e.t, objeto: e.objeto, mano: e.mano, expresion: e.expresion });
    const S0 = e.poseDe && e.poseK < 1 ? esqueleto(this.aspecto, { pose: e.poseDe, t: e.t, objeto: e.objeto, mano: e.mano }) : null;
    const pierna = H.thigh_l.p0.distanceTo(H.calf_l.p0) + H.calf_l.p0.distanceTo(H.foot_l.p0);
    this.baja = V(0.012 * Math.sin(e.t * 0.8 + this.semilla % 6) * (1 - anda), -ag * 0.42 * pierna - 0.035 * anda * pierna, 0);     // el peso, de un pie a otro

    // tronco
    const inc = ((e.inclinacion || 0) + 2 * anda) * RAD, resp = 0.012 * Math.sin((e.t / 3.4) * 2 * PI);
    this._lleva('Root'); this._lleva('pelvis'); this._gira('pelvis', EJE_Y, 0.1 * Math.cos(fase) * anda); this._gira('pelvis', EJE_X, 0.25 * ag);
    for (const [n, w] of [['spine_01', 0.3], ['spine_02', 0.35], ['spine_03', 0.35]]) { this._lleva(n); this._gira(n, EJE_X, inc * w + resp * w + 0.12 * ag * w); this._gira(n, EJE_Y, -0.18 * Math.cos(fase) * anda * w); }
    this._lleva('neck_01'); this._gira('neck_01', EJE_X, -0.35 * inc);
    this._lleva('head'); this._gira('head', EJE_X, -0.35 * inc - (e.cara?.[1] ?? 0) * 0.3 + 0.015 * Math.sin(e.t * 1.7)); this._gira('head', EJE_Z, -(S.cab.rot || 0) * 1.2 + 0.02 * Math.sin(e.t * 0.9 + 1));
    if (e.boca) this._gira('head', EJE_X, 0.03 * Math.sin(e.t * 6.1));              // al hablar, la cabeza acompaña

    // piernas
    for (const l of ['l', 'r']) {
      const s = l === 'l' ? 1 : -1, f = fase + (l === 'l' ? PI : 0), alza = Math.max(0, -Math.sin(f)) * anda, pie = H['foot_' + l].p0;
      this._lleva('thigh_' + l); this._lleva('calf_' + l);
      const T = V(pie.x * mezcla(0.85 + 0.35 * ag, 0.5, anda), pie.y + alza * 0.16 * pierna, pie.z + Math.cos(f) * anda * 0.36 * pierna);
      this._dos('thigh_' + l, 'calf_' + l, 'foot_' + l, T, V(pie.x * (1 + ag), 0.5 * pierna, 2));
      const q = _q2.copy(H['foot_' + l].q0).premultiply(_q1.setFromAxisAngle(EJE_X, 0.7 * alza - 0.25 * Math.max(0, Math.cos(f)) * anda)); this._lleva('foot_' + l, q.clone()); this._lleva('ball_' + l);
    }

    // brazos
    const cab = H.head, menton = H.neck_01.p.clone().lerp(cab.p, 0.75), ojoY = (this.ojos ? this.ojos[0].y : cab.p0.y + 0.1) - cab.p0.y, frenteZ = (this.ojos ? this.ojos[0].z : 0.15) - cab.p0.z;
    const destino = (SS, pose, i, s, l) => {                                       // la mano de una pose, en este cuerpo: { T, polo, cuelga, apoya, bal }
      const b = SS.brazos[i], hom = H['upperarm_' + l].p, L = H.lowerarm_l.l0.length() + H.hand_l.l0.length(), U = M.L_BRAZO * (0.35 + 0.65 * this.aspecto.talla);
      const dx = (b.mx - b.hx) / U * L, dy = (b.hy - b.my) / U * L, cx = (b.cx - b.hx) / U * L, cy = (b.hy - b.cy) / U * L;
      const T = hom.clone(), polo = hom.clone().add(V(s * 0.35 + cx, cy - 0.25, -0.35)), pecho = 0.17;
      if (b.abs) T.add(V(-s * 0.04, dy, Math.max(0.14, dx * 0.95)));
      else if (b.capa === 3) {
        const c = cab.p;
        T.copy({ pensar: V(s * 0.03, menton.y - c.y - 0.055, frenteZ + 0.0), taparse: V(s * 0.06, ojoY - 0.07, frenteZ + 0.1), llamar: V(s * 0.13, ojoY - 0.09, frenteZ * 0.4), rascar: V(s * 0.12, ojoY + 0.12, 0.02) }[pose] || V(s * 0.06, ojoY, frenteZ + 0.08)).add(c);
        polo.set(hom.x + s * 0.5, hom.y - 0.5, 0.1);
      } else if (b.capa === 2) { T.add(V(dx, dy, pecho + (i ? 0.045 : 0))); polo.set(hom.x + s * 0.5, hom.y - 0.45, -0.15); }
      else if (b.capa === 0) { T.set(s * 0.05, hom.y + dy, -0.17); polo.set(hom.x + s * 0.6, hom.y - 0.3, -0.4); }
      else { T.add(V(dx * 0.92 + s * 0.02, dy, b.bal ? 0.05 : 0.09)); if (pose === 'jarras') { T.set(s * 0.15, H.pelvis.p.y + 0.09, 0.07); polo.set(hom.x + s, T.y + 0.1, -0.4); } }
      return { T, polo, cuelga: b.bal > 0, apoya: pose === 'pensar' && b.capa === 2, bal: b.bal };
    };
    for (const l of ['l', 'r']) {
      const s = l === 'l' ? 1 : -1, i = s > 0 ? 1 : 0, f = fase + (s > 0 ? PI : 0);
      this._lleva('clavicle_' + l); this._lleva('upperarm_' + l);
      const D = destino(S, e.pose, i, s, l), D0 = S0 ? destino(S0, e.poseDe, i, s, l) : null, kk = D0 ? CURVAS.suave(limita(e.poseK)) : 1;
      if (D0) { D.T.lerpVectors(D0.T, D.T, kk); D.polo.lerpVectors(D0.polo, D.polo, kk); }
      if (anda && D.bal) { const g = 0.55 * Math.cos(f) * anda * D.bal, h0 = H['upperarm_' + l].p; for (const p of [D.T, D.polo]) p.sub(h0).applyAxisAngle(EJE_X, g).add(h0); }
      this._lleva('lowerarm_' + l); this._dos('upperarm_' + l, 'lowerarm_' + l, 'hand_' + l, D.T, D.polo);
      // la mano: dedos y palma hacia donde pide el gesto; parte del giro lo pone el antebrazo
      const dir = H['hand_' + l].p.clone().sub(H['lowerarm_' + l].p).normalize(), R = this.manoR[l], qm = Q(), g1 = mano(e.pose, { s, dir, cuelga: D.cuelga, apoya: D.apoya, objeto: false }, qm);
      let g0 = null; if (D0) { const q0 = Q(); g0 = mano(e.poseDe, { s, dir, cuelga: D0.cuelga, apoya: D0.apoya, objeto: false }, q0); qm.copy(q0.slerp(qm, kk)); }
      const qw = qm.clone().multiply(R.q.clone().invert()).multiply(H['hand_' + l].q0), rel = qw.clone().multiply(H['hand_' + l].q.clone().invert());
      const pr = V(rel.x, rel.y, rel.z).dot(dir), tw = Q().set(dir.x * pr, dir.y * pr, dir.z * pr, rel.w).normalize();
      H['lowerarm_' + l].q.premultiply(Q().slerp(tw, 0.55)); this._lleva('hand_' + l, qw);
      const palma = R.z.clone().applyQuaternion(R.q.clone().invert()).applyQuaternion(qm), G1 = GESTOS[g1.gesto], G0 = g0 ? GESTOS[g0.gesto] : G1;
      ['index', 'middle', 'ring', 'pinky'].forEach((n, j) => {
        const a = mezcla(G0.dedos[j][0], G1.dedos[j][0], kk), b = mezcla(G0.dedos[j][1], G1.dedos[j][1], kk), abre = mezcla(G0.abre, G1.abre, kk);
        [a, b * 0.62, b * 0.5].forEach((ang, m) => {
          const N = `${n}_0${m + 1}_${l}`, X = this._lleva(N), sig = H[`${n}_0${Math.min(3, m + 2)}_${l}`], d = m < 2 ? sig.l0.clone().applyQuaternion(X.q).normalize() : H[`${n}_03_${l}`].l0.clone().applyQuaternion(H[`${n}_02_${l}`].q).normalize();
          const eje = V().crossVectors(d, palma).normalize(); X.q.premultiply(_q1.setFromAxisAngle(eje, ang * 0.95));
          if (m === 0 && abre) X.q.premultiply(_q1.setFromAxisAngle(palma, s * (j - 1.5) * abre * 0.4));
        });
      });
      const cierra = mezcla(G0.pulgar[1], G1.pulgar[1], kk);
      for (let m = 1; m <= 3; m++) {
        const X = this._lleva(`thumb_0${m}_${l}`), hacia = H['pinky_01_' + l].l0.clone().applyQuaternion(H['hand_' + l].q).normalize(), d = (H[`thumb_0${Math.min(3, m + 1)}_${l}`].l0).clone().applyQuaternion(m < 3 ? X.q : H['thumb_02_' + l].q).normalize();
        X.q.premultiply(_q1.setFromAxisAngle(V().crossVectors(d, palma.clone().multiplyScalar(0.55).add(hacia)).normalize(), cierra * [0.18, 0.4, 0.5][m - 1]));
      }
    }
    this._huesos(); this._cara(e);
    const cs = (1 - limita(e.salto / 1.2, 0, 0.6)) * (e.escala ?? 1) * (this.altura / 1.7);
    this.contacto.position.set(x, y + 0.025, z); this.contacto.scale.set(0.8 * cs, 1, 0.6 * cs);
    this.grupo.updateMatrixWorld(true);
  }

  _cara(e) {
    const w = {}, A = EXPR[e.expresion] || EXPR.neutro, B = e.expresionDe ? EXPR[e.expresionDe] || EXPR.neutro : A, k = e.expK ?? 1;
    for (const n of new Set([...Object.keys(A), ...Object.keys(B)])) if (n !== 'mira') w[n] = mezcla(B[n] || 0, A[n] || 0, k);
    if (e.sonido) {                                          // al hablar manda la boca de las letras; la expresión, a medias
      for (const n of ['jawOpen', 'mouthFunnel', 'mouthPucker', 'mouthShrugLower']) if (w[n]) w[n] *= 0.35;
      for (const n in w) if (n.startsWith('mouth')) w[n] *= 0.65;
      const v = visemas(e.sonido.texto, e.sonido.k); for (const n in v) w[n] = v[n] * 0.95;
    }
    for (const n of ['eyeBlinkLeft', 'eyeBlinkRight']) w[n] = Math.max(w[n] || 0, e.parpadeo);
    for (const l of ['Left', 'Right']) if (w['eyeBlink' + l] > 0.4) w['eyeWide' + l] = 0;
    this._gestos(w);
    const mi = A.mira || [0, 0]; this.uMira.value.set(mi[0] + 0.05 * Math.sin(Math.floor(e.t * 0.8 + this.semilla) * 12.9), mi[1] + (e.cara?.[1] ?? 0) * 0.5);
  }

  ancla(nombre, destino = V()) {
    const o = this.ojos ? this.ojos[0].clone().add(this.ojos[1]).multiplyScalar(0.5) : this.h.head.p0.clone(), H = this.h, c = H.head.p0;
    const local = { ojos: o, cabeza: V(0, o.y, c.z), boca: V(0, o.y - 0.11, o.z), coronilla: V(0, o.y + 0.17, c.z), tope: V(0, o.y + 0.22, c.z) }[nombre];
    if (local) return H.head.b.localToWorld(destino.copy(local).sub(c).applyQuaternion(H.head.q0.clone().invert()));
    const h = { manoIzq: 'hand_r', manoDer: 'hand_l', pecho: 'spine_03', pies: 'Root' }[nombre] || 'head';
    return H[h].b.getWorldPosition(destino);
  }
}

// ---- los animales de cuatro patas (motor/taller/animal.py). Entienden las mismas fichas que las personas: la expresión mueve
// ojos, boca, orejas y cola; `anda`, al trote; `agacha` o la pose 'sentado', se sienta; `habla`, abre la boca (ladra).
//   boca, sonrisa, parpadeo, enfado: gestos · orejas: + arriba, - caídas · cola: cuánto la mueve · alza: la cola, arriba o abajo
//   ladea: la cabeza de lado · baja: la cabeza gacha
const ANIMO = {
  neutro: { sonrisa: 0.25, cola: 0.25 }, contento: { sonrisa: 1, boca: 0.55, cola: 1, orejas: 0.2 }, risa: { sonrisa: 1, boca: 1, parpadeo: 0.5, cola: 1, orejas: 0.2 },
  sorpresa: { boca: 0.5, orejas: 1, alza: 0.4 }, miedo: { orejas: -0.8, alza: -1, baja: 0.35, boca: 0.15 }, enfado: { enfado: 1, orejas: -0.5, alza: 0.4, baja: 0.15 },
  triste: { orejas: -1, alza: -0.9, baja: 0.45, parpadeo: 0.3, mira: [0, 0.35] }, pensativo: { ladea: 1, orejas: 0.6, mira: [0.3, 0.3] }, sospecha: { ladea: 0.5, enfado: 0.5, orejas: 0.4, mira: [0.5, 0] },
  dormido: { parpadeo: 1, orejas: -0.5, baja: 0.6 }, llorando: { orejas: -1, alza: -0.9, baja: 0.5, parpadeo: 0.75, boca: 0.3 }, orgulloso: { sonrisa: 0.7, orejas: 0.4, alza: 0.5, parpadeo: 0.3, baja: -0.2, cola: 0.4 },
  grito: { boca: 1, enfado: 0.6, orejas: 0.5 }, nervioso: { orejas: -0.4, cola: 0.15, boca: 0.3, alza: -0.4 }, aburrido: { parpadeo: 0.5, orejas: -0.4, baja: 0.2 },
};
const PATAS = [['brazo', 'mano', 'zarpa', 'l', 0], ['brazo', 'mano', 'zarpa', 'r', 0.5], ['muslo', 'pierna', 'metatarso', 'r', 0], ['muslo', 'pierna', 'metatarso', 'l', 0.5]];
export class ActorAnimal extends ConEsqueleto {
  constructor(nombre, def, gltf) {
    super(nombre, def, gltf, 0.62);
    this._mallas((o, n) => {
      if (/ojo/.test(n)) this._ojo(o, def.ojos || '#7a4a22');
      else if (/nariz|boca|lengua/.test(n)) o.material = matDetalle({ tipo: 'tela', color: '#ffffff', vertices: true, brillo: /nariz/.test(n) ? 0.6 : 0.1, dureza: 40, dosCaras: true });
      else o.material = matDetalle({ tipo: 'pelo', color: '#ffffff', vertices: true, brillo: 0.06, dureza: 12, dosCaras: /parpado|raya/.test(n) });
    });
  }

  actualizar(e) {
    this.grupo.visible = e.visible !== false; if (!this.grupo.visible) return;
    const H = this.h, k = this.esc * (e.escala ?? 1), anda = e.anda || 0, fase = (e.paso || 0) * PI * 2, t = e.t, X = ANIMO[e.expresion] || ANIMO.neutro, X0 = (e.expresionDe && ANIMO[e.expresionDe]) || X;
    const a = (n) => mezcla(X0[n] || 0, X[n] || 0, e.expK ?? 1), es = (p) => (p === 'sentado' ? 1 : 0);
    const s = Math.max(e.agachado || 0, mezcla(es(e.poseDe ?? e.pose), es(e.pose), CURVAS.suave(limita(e.poseK ?? 1)))) * (1 - anda), resp = Math.sin((t / (a('boca') > 0.4 ? 0.55 : 2.6)) * 2 * PI);
    this._planta(e, k);
    const alto = H.tronco.p0.y; this.baja.set(0, -0.62 * alto * s - 0.03 * alto * anda * Math.abs(Math.sin(fase)), -0.1 * alto * s);
    // tronco, cuello y cabeza
    this._lleva('tronco'); this._gira('tronco', EJE_X, -0.68 * s + 0.03 * Math.sin(fase * 2) * anda); this._gira('tronco', EJE_Y, 0.05 * Math.sin(fase) * anda);
    this._lleva('lomo'); this._gira('lomo', EJE_X, 0.1 * s + 0.008 * resp); this._lleva('pecho'); this._gira('pecho', EJE_X, 0.12 * s);
    const ladra = e.boca || 0, baja = a('baja');
    this._lleva('cuello'); this._gira('cuello', EJE_X, 0.2 * s + 0.6 * baja - 0.12 * ladra);
    this._lleva('cabeza'); this._gira('cabeza', EJE_X, 0.26 * s - 0.25 * baja - 0.12 * ladra - (e.cara?.[1] ?? 0) * 0.35 + 0.02 * Math.sin(t * 1.3) - 0.05 * Math.sin(fase * 2 + 1) * anda);
    this._gira('cabeza', EJE_Z, 0.34 * a('ladea') + 0.03 * Math.sin(t * 0.9 + 1));
    for (const [l, d] of [['l', 1], ['r', -1]]) { this._lleva('oreja_' + l); this._gira('oreja_' + l, EJE_Z, d * (-0.75 * Math.min(0, a('orejas')) * -1 + 0.25 * Math.max(0, a('orejas')) + 0.05 * Math.sin(t * 2.3 + d) + 0.12 * Math.sin(fase * 2) * anda)); }
    // la cola: alta, y de lado a lado
    const alza = a('alza'), w = Math.sin(t * 2 * PI * mezcla(1.1, 2.8, a('cola'))) * (0.12 + 0.5 * a('cola'));
    this._lleva('cola'); this._gira('cola', EJE_X, 0.68 * s - 1.5 * Math.min(0, alza) * -1 + 0.2 * Math.max(0, alza)); this._gira('cola', EJE_Y, w * 0.7);
    this._lleva('cola2'); this._gira('cola2', EJE_X, -0.5 * Math.max(0, -alza)); this._gira('cola2', EJE_Y, w * 0.6);
    // patas: cada una a su sitio en el suelo, al trote en diagonal
    for (const [A, B, C, l, f0] of PATAS) {
      const del = A === 'brazo', f = fase + f0 * 2 * PI, alza = Math.max(0, -Math.sin(f)) * anda, r = H[`${C}_${l}`].p0;
      this._lleva(`${A}_${l}`); this._lleva(`${B}_${l}`);
      const T = V(r.x * (del ? 1 : 1 + 0.55 * s), r.y + alza * 0.2 * alto - (del ? 0 : 0.3 * r.y * s), r.z + Math.cos(f) * anda * 0.3 * alto + (del ? -0.24 * alto * s : 0.3 * alto * s));
      this._dos(`${A}_${l}`, `${B}_${l}`, `${C}_${l}`, T, V(r.x * (1 + 2.5 * s), r.y + alto * 0.4, del ? r.z - 1 : r.z + 1));
      const q = H[`${C}_${l}`].q0.clone().premultiply(_q1.setFromAxisAngle(EJE_X, del ? 0.9 * alza : 0.7 * alza + 0.75 * s)); this._lleva(`${C}_${l}`, q);
      if (!del) { this._lleva('pie_' + l); if (s) this._lleva('pie_' + l, H['pie_' + l].q0.clone()); }
    }
    this._huesos();
    const jadeo = a('boca') * (0.8 + 0.2 * resp);
    this._gestos({ boca: Math.min(1, Math.max(jadeo, ladra)), sonrisa: a('sonrisa'), enfado: a('enfado') * (1 - e.parpadeo), parpadeo: Math.max(a('parpadeo'), e.parpadeo) });
    const mi = X.mira || [0, 0]; this.uMira.value.set(mi[0], mi[1] + (e.cara?.[1] ?? 0) * 0.4);
    const cs = (1 - limita(e.salto / 1.2, 0, 0.6)) * (e.escala ?? 1) * this.altura; this.contacto.position.set(e.pos[0], e.pos[1] + 0.025, e.pos[2]);
    this.contacto.rotation.y = e.yaw ?? 0; this.contacto.scale.set(0.75 * cs, 1, 1.35 * cs); this.grupo.updateMatrixWorld(true);
  }

  ancla(nombre, destino = V()) {
    const o = this.ojos[0].clone().add(this.ojos[1]).multiplyScalar(0.5), H = this.h, c = H.cabeza.p0;
    const local = { ojos: o, cabeza: o, boca: V(0, o.y - 0.07, o.z + 0.1), coronilla: V(0, o.y + 0.11, c.z), tope: V(0, o.y + 0.16, c.z) }[nombre];
    if (local || !{ pecho: 1, pies: 1, manoIzq: 1, manoDer: 1 }[nombre]) return H.cabeza.b.localToWorld(destino.copy(local || o).sub(c).applyQuaternion(H.cabeza.q0.clone().invert()));
    return H[{ pecho: 'pecho', pies: 'tronco', manoIzq: 'zarpa_r', manoDer: 'zarpa_l' }[nombre]].b.getWorldPosition(destino);
  }
}
const _q1 = new THREE.Quaternion(), _q2 = new THREE.Quaternion();
