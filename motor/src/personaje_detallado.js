// El personaje del estilo «3D detallado» (prototipo G1): una malla con esqueleto, dedos, cara con gestos y ropa, hecha en el
// taller (motor/taller/persona.py) y guardada en motor/modelos/<modelo>.glb. Entiende las mismas fichas que los otros dos
// estilos: poses, expresiones, acciones, `habla`, `miraA` y objetos.
//
//   - Brazos y piernas: la mano y el pie van a su sitio (el de la pose del dibujo, llevado a este cuerpo) y el codo y la
//     rodilla salen solos (dos huesos). Los dedos, los gestos de manos3d.js.
//   - Cara: cada expresión es una mezcla de gestos con los nombres de ARKit; al hablar, la forma de la boca sale de las
//     letras de la palabra que suena.
//   - Se mueve con movimiento.js: pies clavados al suelo, posturas, saltos, caídas y manos que cogen cosas (objetos3d.js).
//   - Los ojos no giran: el iris se pinta en el globo hacia donde mira.
import * as THREE from './tres.js';
import { GLTFLoader } from '../vendor/GLTFLoader.js';
import { CAPA, matDetalle, matContacto } from './materiales.js';
import { MEDIDAS as M, crearAspecto, esqueleto } from './personaje.js';
import { GESTOS, mano } from './manos3d.js';
import { azar, limita, mezcla, semillaDe, CURVAS } from './util.js';
import { alcance, cadera, IMPULSO, pasos, pasos4, pata, posturaEn, saltoEn, suave, talon, TOCA } from './movimiento.js';
import { creaObjeto, objeto3d } from './objetos3d.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion();
const RAD = Math.PI / 180, PI = Math.PI;
const EJE_X = V(1, 0, 0), EJE_Y = V(0, 1, 0), EJE_Z = V(0, 0, 1);
const dos = (n, v) => ({ [n + 'Left']: v, [n + 'Right']: v });

// Cada expresión de la casa, en gestos de cara (0 a 1). `mira`: hacia dónde van los ojos [x, y].
const EXPR = {
  neutro: { ...dos('mouthSmile', 0.3), ...dos('eyeWide', 0.25) },
  contento: { ...dos('mouthSmile', 0.75), ...dos('cheekSquint', 0.3), ...dos('browOuterUp', 0.25), ...dos('eyeWide', 0.25) },
  risa: { ...dos('mouthSmile', 1), jawOpen: 0.45, ...dos('cheekSquint', 0.35), ...dos('eyeBlink', 0.16), ...dos('browOuterUp', 0.5), browInnerUp: 0.2 },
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

const datoDe = (gltf, n) => { let r; gltf.scene.traverse((o) => { r = o.userData?.[n] ?? r; }); return r; };
/** Lo que dice el modelo de sí mismo (la `pinta` de su ficha del taller): colores y altura. */
const pintaDe = (gltf) => { let r = {}; gltf.scene.traverse((o) => { if (o.userData?.pinta) r = JSON.parse(o.userData.pinta); }); return r; };

const _bajados = new Map();
async function baja(url) {
  if (!_bajados.has(url)) _bajados.set(url, fetch(url).then((r) => { if (!r.ok) throw new Error(`no está el modelo ${url}`); return r.arrayBuffer(); }));
  return _bajados.get(url);
}

/** Lo común a personas y animales: el modelo cargado, sus huesos en reposo, y cómo se llevan, se giran y se vuelven a poner. */
export class ConEsqueleto {
  constructor(nombre, def, gltf, altura) {
    this.nombre = nombre; this.altura = def.altura ?? altura; this.semilla = semillaDe(nombre); this.cuerpo = true; this.cosas = {};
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
    this.uMira = { value: new THREE.Vector2() }; this.uHunde = { value: new THREE.Vector2() }; this.caras = []; this.ojos = null;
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
    o.material = matDetalle({ tipo: 'ojo', color, mira: this.uMira, hunde: this.uHunde, brillo: 0.9, dureza: 140 });
  }

  _gestos(w) { for (const o of this.caras) for (const [n, i] of Object.entries(o.morphTargetDictionary)) o.morphTargetInfluences[i] = w[n] || 0; }

  _planta(e, k) {                                           // el cuerpo en su sitio del plató
    const [x, y, z] = e.pos; this.raiz.position.set(x, y + e.salto - this.suelo * k, z); this.raiz.rotation.set(0, e.yaw ?? 0, 0); this.raiz.rotateZ(e.rotZ || 0);
    const ex = 1 + (e.estiraX - 1) * 0.25, ey = 1 + (e.estiraY - 1) * 0.25;      // los botes del dibujo plano, aquí, a la cuarta parte: con cuerpo, parecían saltos
    this.raiz.scale.set(k * ex, k * ey, k * ex); this.raiz.updateMatrixWorld(true); this.inv = (this.inv || new THREE.Matrix4()).copy(this.raiz.matrixWorld).invert();
  }

  /** Un punto del mundo, en el marco del modelo (con la raíz ya puesta). */
  _aModelo(p, destino = V()) { return destino.copy(p).applyMatrix4(this.inv); }

  /** Lo que lleva y lo que ha dejado puesto por ahí: cada objeto en su sitio. `lleva(info, malla)` coloca el de la mano. */
  _objetos(e, lleva) {
    for (const c of Object.values(this.cosas)) c.visible = false;
    const da = (n) => { const k = n + (e.colorObjeto || ''); if (!this.cosas[k]) { this.cosas[k] = creaObjeto(n, e.colorObjeto); this.grupo.add(this.cosas[k]); } const c = this.cosas[k]; c.visible = true; c.scale.setScalar(this.tamCosa || 1); return c; };
    for (const [n, p] of Object.entries(e.puestos || {})) { const c = da(n); c.position.set(p[0], p[1] + objeto3d(n).base * (this.tamCosa || 1), p[2]); c.quaternion.identity(); }
    if (e.objeto && objeto3d(e.objeto)) lleva(objeto3d(e.objeto), da(e.objeto));
  }

  _huesos() {                                               // del marco del modelo al de cada padre
    for (const n of this.orden) {
      const X = this.h[n], P = X.padre ? this.h[X.padre] : null; if (X.mov) X.b.position.copy(X.mov).applyQuaternion(_q1.copy(P.q).invert()).add(X.l0); else if (X.movido) X.b.position.copy(X.l0); X.movido = !!X.mov;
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
    const x = this.h[n], P = x.padre ? this.h[x.padre] : null; x.mov = null;
    if (P) { x.p.copy(x.l0).applyQuaternion(P.q).add(P.p); x.q.copy(P.q).multiply(_q1.copy(P.q0).invert()).multiply(x.q0); } else { x.p.copy(x.p0).add(this.baja); x.q.copy(x.q0); }
    if (q) x.q.copy(q);
    return x;
  }
  /** Corre un hueso de su sitio (la paletilla de un perro al estirar la pata). */
  _mueve(n, v) { const x = this.h[n]; x.mov = v; x.p.add(v); }
  /** Dónde está una pisada, en el marco del modelo: `a`, la pata en su camino; (x0, z0), su sitio bajo el cuerpo en reposo. */
  _pisa(e, ande, a, y, x0, z0) {
    const m = e.marcha, yaw = e.yaw ?? 0, k = this.raiz.scale.y, gira = (q) => Math.atan2(Math.sin(q), Math.cos(q)), borde = (c) => c <= 1e-6 || c >= ande.n / 2 - 1e-6;
    const sale = borde(a.a) ? e.yaw0 : e.yawVa, llega = borde(a.b) ? e.yaw0 : e.yawVa, py = (sale ?? yaw) + (gira(llega - sale) || 0) * suave(0, 1, a.u), r = (a.P * ande.ciclo) / m.D;
    const P = V(m.A[0] + (m.B[0] - m.A[0]) * r + Math.cos(py) * x0 * k + Math.sin(py) * z0 * k, y, m.A[2] + (m.B[2] - m.A[2]) * r - Math.sin(py) * x0 * k + Math.cos(py) * z0 * k);
    return { p: this._aModelo(P), ry: gira(py - yaw) };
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
    const d = T.clone().sub(A); let L = d.length(); const m0 = (l1 + l2) * 0.95, hueco = (l1 + l2) * 0.048;
    if (L > m0) { const q = m0 + hueco * (1 - Math.exp(-(L - m0) / hueco)); d.multiplyScalar(q / L); L = q; }      // casi estirado, se frena: la rodilla no da el latigazo
    L = Math.max(L, Math.abs(l1 - l2) + 0.02);
    const u = d.clone().normalize(), p = polo.clone().sub(A); p.addScaledVector(u, -p.dot(u)).normalize();
    const cosA = limita((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), -1, 1), codo = u.clone().multiplyScalar(cosA * l1).addScaledVector(p, Math.sqrt(1 - cosA * cosA) * l1);
    this._apunta(a, b, codo.clone().normalize()); this._lleva(b);
    this._apunta(b, c, A.clone().add(u.multiplyScalar(L)).sub(this.h[b].p).normalize()); this._lleva(c);
  }
}

/** Los modelos que hay (motor/modelos, hechos en motor/taller). En el reparto: `{ modelo: 'lola' }` o `{ animal: 'perro' }`. */
export const GENTE = { lola: 'mujer joven, media melena', mateo: 'hombre joven, pelo corto', lucia: 'niña, coleta y sandalias', leo: 'niño, pelo revuelto', rosa: 'mujer mayor, gafas, blusa y falda', ramon: 'hombre mayor, bigote y camisa', bruno: 'hombre de traje y corbata', amara: 'mujer joven, pelo afro' };
export const ANIMALES = { perro: 'mediano, orejas en punta', gato: 'atigrado gris', pajaro: 'azul, vuela' };
export class ActorDetallado extends ConEsqueleto {
  static async crear(nombre, def) {
    const cual = def.modelo || def.animal, hay = def.animal ? ANIMALES : GENTE;
    if (!cual || !hay[cual]) throw new Error(`reparto, «${nombre}»: ${cual ? `no hay «${cual}»` : 'falta su modelo'}. En el estilo «3D detallado», cada uno dice quién es: modelo: ${Object.keys(GENTE).join(', ')}; o animal: ${Object.keys(ANIMALES).join(', ')}`);
    const buf = await baja(`./motor/modelos/${cual}.glb`);
    const gltf = await new GLTFLoader().parseAsync(buf.slice(0), './motor/modelos/');
    return gltf.scene.getObjectByName('ala_l') ? new ActorAve(nombre, def, gltf) : gltf.scene.getObjectByName('zarpa_l') ? new ActorAnimal(nombre, def, gltf) : new ActorDetallado(nombre, def, gltf);
  }

  /** Lo que hace falta para saber dónde está y qué hace, sin montar el modelo: su altura (la dice el propio fichero) y cómo se mueve. */
  static async medida(nombre, def) {
    const cual = def.modelo || def.animal, buf = await baja(`./motor/modelos/${cual}.glb`), v = new DataView(buf), datos = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 20, v.getUint32(12, true)))).nodes.map((n) => n.extras || {});
    const pinta = JSON.parse(datos.find((x) => x.pinta)?.pinta || '{}'), alto = datos.find((x) => x.alto)?.alto;
    return { altura: def.altura ?? (def.animal ? alto || 0.62 : pinta.altura || 1.7), cuerpo: true, animal: !!def.animal, brio: def.animal ? (cual === 'pajaro' ? 3 : 2.2) : 1 };
  }

  constructor(nombre, def, gltf) {
    const pinta = pintaDe(gltf), propio = (c) => (c && !/^#fff(fff)?$/i.test(c) ? c : null); super(nombre, def, gltf, pinta.altura || 1.7); this.aspecto = crearAspecto(def); this.pinta = pinta;
    // la mano en reposo: hacia dónde van los dedos y a dónde mira la palma
    this.manoR = {};
    for (const l of ['l', 'r']) {
      const H = this.h, s = l === 'l' ? 1 : -1, y = H['middle_01_' + l].p0.clone().sub(H['hand_' + l].p0).normalize();
      const z = V().crossVectors(H['index_01_' + l].p0.clone().sub(H['pinky_01_' + l].p0), y).normalize(); if (z.dot(V(-s, -0.6, 0)) < 0) z.negate();
      this.manoR[l] = { y, z, q: Q().setFromRotationMatrix(new THREE.Matrix4().makeBasis(V().crossVectors(y, z), y, z)) };
    }
    // materiales
    const piel = propio(def.piel) || pinta.piel || '#f2c3a4', pelo = new THREE.Color(def.colorPelo || pinta.pelo || '#6b3f26'), ropa = [[def.ropa?.color, pinta.arriba], [def.piernas, pinta.abajo]], partes = ropa.some((x) => x[0]) ? ropa : null;
    this.vaiven = { mueve: { value: V() }, cuelga: { value: new THREE.Vector2(this.ojos[0].y + 0.03, 0.2) } };
    const suya = (o) => { const c = o.geometry.attributes.color; if (c) { o.geometry.setAttribute('mascara', c); o.geometry.deleteAttribute('color'); } return !!c; };
    this._mallas((o, n) => {
      const mapa = o.material.map || null, normal = o.material.normalMap || null;
      if (/eyes/.test(n)) this._ojo(o, def.ojos || pinta.ojos || '#4f9a86');
      else if (/eyelashes/.test(n)) o.material = matDetalle({ tipo: 'pelo', color: '#1c1416' });
      else if (/eyebrows/.test(n)) o.material = matDetalle({ tipo: 'pelo', color: def.colorCejas || '#' + pelo.clone().multiplyScalar(0.55).getHexString(), mapa });
      else if (/hair/.test(n)) o.material = matDetalle({ tipo: 'pelo', color: '#' + pelo.getHexString(), mapa, normal, alfa: 0.4, brillo: 0.3, dureza: 26, vaiven: this.vaiven });
      else if (/lengua/.test(n)) o.material = matDetalle({ tipo: 'tela', color: '#c04a58', brillo: 0.12, dureza: 30, dosCaras: true });
      else if (/dientes/.test(n)) o.material = matDetalle({ tipo: 'tela', color: '#ece6da', brillo: 0.2, dureza: 60, dosCaras: true });
      else if (/gafas/.test(n)) o.material = matDetalle({ tipo: 'tela', color: pinta.gafas || '#2a2430', brillo: 0.6, dureza: 60, dosCaras: true });
      else if (/sandalias/.test(n)) o.material = matDetalle({ tipo: 'tela', color: '#ffffff', vertices: true, brillo: 0.12, dureza: 30, dosCaras: true });
      else if (/clothes/.test(n)) { const zapato = /shoes|boots|flats|booties/.test(n), tiene = suya(o); o.material = matDetalle({ tipo: 'tela', color: '#ffffff', mapa, normal, brillo: zapato ? 0.25 : 0.04, dureza: 24, dosCaras: true, partes: !zapato && tiene ? partes : null }); }
      else { suya(o); o.material = matDetalle({ tipo: 'piel', color: piel, labios: def.labios || pinta.labios || '#' + new THREE.Color(piel).lerp(new THREE.Color('#c4505a'), 0.5).getHexString(), brillo: 0.16, dureza: 18 }); }
    });
  }

  actualizar(e) {
    this.grupo.visible = e.visible !== false; if (!this.grupo.visible) return;
    const H = this.h, [x, y, z] = e.pos, k = this.esc * (e.escala ?? 1), W = this.altura * (e.escala ?? 1);
    this._planta(e, k);
    this.enMarcha = !!e.marcha; const lleva = e.objeto && objeto3d(e.objeto) ? e.objeto : null, colgado = lleva && objeto3d(lleva).tipo === 'cuelga', iMano = e.mano === 'izq' ? 'r' : 'l';
    const S = esqueleto(this.aspecto, { pose: e.pose, t: e.t, mano: e.mano, expresion: e.expresion });
    const S0 = e.poseDe && e.poseK < 1 ? esqueleto(this.aspecto, { pose: e.poseDe, t: e.t, mano: e.mano }) : null;
    const pierna = H.thigh_l.p0.distanceTo(H.calf_l.p0) + H.calf_l.p0.distanceTo(H.foot_l.p0), cad0 = H.thigh_l.p0.y - this.suelo, tob = H.foot_l.p0.y - this.suelo;
    const sv = (q) => suave(0, 1, q), ande = e.marcha ? pasos(e.marcha, W) : null, brinco = saltoEn(e.salta), kAnda = e.marcha ? sv(e.marcha.dt / 0.35) * sv((e.marcha.dur - e.marcha.dt) / 0.35) : 0, corre = ande ? ande.corre * kAnda : 0;

    // la postura; al coger algo bajo, además se agacha
    const P = posturaEn(e.postura, cad0 / pierna, (m) => (m / k + 0.075) / pierna), mete = (n, w) => { if (w <= 0) return; const q = posturaEn({ de: n, a: n, dt: 9 }, cad0 / pierna, () => 0); for (const c in P) if (c !== 'quieto') P[c] = c === 'polo' ? P.polo.map((v, i) => mezcla(v, q.polo[i], w)) : mezcla(P[c], q[c], w); };
    let coge = 0, punto = null;
    if (e.mano3) {
      coge = alcance(e.mano3.dt); const ob = e.objeto || Object.keys(e.puestos)[0], info = ob && objeto3d(ob); punto = this._aModelo(V(e.mano3.punto[0], e.mano3.punto[1] + (info ? info.base * (this.tamCosa || 1) : 0), e.mano3.punto[2]));
      const falta = limita((0.92 * cad0 + this.suelo - punto.y) / (0.75 * cad0)); if (e.postura.a === 'pie') { mete('cuclillas', coge * falta); P.incl += coge * 0.22 * (1 - falta); } else P.incl += coge * 0.2;
    }
    if (brinco) { P.y -= brinco.baja * 0.3; P.z -= brinco.baja * 0.12; P.incl += brinco.baja * 0.55; P.cue -= brinco.baja * 0.4; }

    // los pies: dónde está cada uno en el suelo. Al andar, clavados en su pisada; al girar parado, uno detrás de otro
    this.apoyado = {}; const yaw = e.yaw ?? 0, pies = {};
    for (const l of ['l', 'r']) {
      const s = l === 'l' ? 1 : -1, p0 = H['foot_' + l].p0, bola = H['ball_' + l].p0, q = { x: p0.x * P.px, y: p0.y + P.py * pierna, z: p0.z + P.pz * pierna, rx: P.pr, ry: 0, aire: 0 };
      if (ande) {
        const a = ande.pies[l === 'l' ? 0 : 1], d1 = (ande.f - a.P) * 2, u = a.u, lat = (c) => (c <= 1e-6 || c >= ande.n / 2 - 1e-6 ? 0.9 : mezcla(0.62, 0.35, ande.corre));
        const M0 = this._pisa(e, ande, a, y + tob * k, p0.x * mezcla(lat(a.a), lat(a.b), sv(u)), p0.z); q.x = M0.p.x; q.z = M0.p.z; q.ry = M0.ry;
        const orden = (c, f) => talon((f - c) * 2, ande.corre) * (c > 1e-6 && c < ande.n / 2 - 1e-6 ? 1 : c <= 1e-6 ? (f > 0.02 ? 1 : 0) : 0);
        if (u > 0) { const g0 = orden(a.a, a.i), g1 = orden(a.b, a.j); q.rx = mezcla(g0 * mezcla(1, 1.5, Math.sin(Math.min(1, u * 1.6) * PI)), g1, suave(0.25, 0.95, u)); q.aire = Math.sin(u * PI); q.y += pierna * mezcla(0.05, 0.27, ande.corre) * Math.sin(u ** 0.85 * PI) ** 1.7; }
        else q.rx = orden(a.P, ande.f);
        q.d = d1;
      } else if (e.giroDt < 0.6 && e.postura.a === 'pie') { const f0 = l === 'l' ? 0 : 0.42, u = limita((e.giroDt / 0.55 - f0) / 0.58); q.y += 0.05 * pierna * Math.sin(u * PI) * (Math.abs(e.giroVa || 1) > 0.2 ? 1 : 0); }
      if (brinco && brinco.aire >= 0) { const c = brinco.encoge; q.y += (0.24 * c - 0.03) * pierna; q.z += (-0.16 * c + (s > 0 ? 0.05 : -0.05) * c) * pierna; q.rx += 0.75 * (1 - suave(0.55, 0.95, brinco.aire)) * suave(0, 0.12, brinco.aire); }
      // de puntillas se gira sobre la bola del pie; de talón, sobre el talón
      if (Math.abs(q.rx) > 1e-3 && !(Math.abs(P.pr) > 0.2)) {
        const eje = q.rx > 0 ? [this.suelo + 0.02, bola.z - p0.z] : [this.suelo, -0.045], dy = p0.y - eje[0], dz = -eje[1], c = Math.cos(q.rx), sn = Math.sin(q.rx), ny = dy * c - dz * sn, nz = dy * sn + dz * c;
        q.y += ny - dy; q.z += (nz - dz) * Math.cos(q.ry); q.x += (nz - dz) * Math.sin(q.ry);
      }
      pies[l] = q; this.apoyado[l] = !q.aire && !(brinco && brinco.aire >= 0);
    }

    // la cadera: lo bastante baja para que las dos piernas lleguen
    const inc = (e.inclinacion || 0) * RAD + (ande ? kAnda * mezcla(0.05, 0.24, ande.corre) : 0), resp = 0.012 * Math.sin((e.t / 3.4) * 2 * PI), quieto = (1 - kAnda) * (e.postura.a === 'pie' && !brinco ? 1 : 0);
    let cad = this.suelo + P.y * pierna; const mx = 0.012 * Math.sin(e.t * 0.8 + this.semilla % 6) * quieto + (ande ? kAnda * 0.022 * Math.cos(2 * PI * ande.f) * -1 : 0);
    if (ande) {
      const m = mezcla(0.975, 0.962, ande.corre) * pierna, zc = H.thigh_l.p0.z, c0 = cad - mezcla(0.015, 0.06, ande.corre) * pierna * kAnda, dn = ande.ciclo / k, w0 = mezcla(0.2, 0.33, ande.corre);
      const tope = (f) => { let r = c0; for (const [i, f0] of [[0, 0], [1, 0.5]]) { const a = pata(f, ande.n / 2, f0, w0); if (a.u > 0) continue; const d = (f - a.P) * 2, rx = a.P > 1e-6 && a.P < ande.n / 2 - 1e-6 || (a.P <= 1e-6 && d > 0.04) ? Math.max(0, talon(d, ande.corre)) : 0, p0 = H.foot_l.p0, dz = p0.z - H.ball_l.p0.z, dy = p0.y - this.suelo - 0.02, zz = (a.P - f) * dn + p0.z + dy * Math.sin(rx) + dz * Math.cos(rx) - dz - zc, yy = this.suelo + 0.02 + dy * Math.cos(rx) - dz * Math.sin(rx); r = Math.min(r, yy + Math.sqrt(Math.max(0.05, m * m - zz * zz))); } return r; };
      cad = cadera(tope, ande.f, ande.n) + kAnda * ande.corre * 0.03 * pierna * -Math.cos(4 * PI * ande.f);      // al correr, el cuerpo bota entre apoyo y apoyo
    } else if (!brinco && P.quieto && e.postura.a === 'pie') cad -= 0.004 * pierna;
    const pv = V(0, H.pelvis.p0.y - H.thigh_l.p0.y, H.pelvis.p0.z - H.thigh_l.p0.z).applyAxisAngle(EJE_X, P.incl * 0.55), cadZ = H.thigh_l.p0.z + P.z * pierna;
    this.baja = V(mx, cad + pv.y - H.pelvis.p0.y, cadZ + pv.z - H.pelvis.p0.z);

    // tronco: la pelvis se lleva parte de la inclinación (toda, tumbado)
    const zl = (l) => (ande ? limita((pies[l].z - cadZ) / (0.5 * pierna), -1, 1) * kAnda : 0), balanceo = (zl('l') - zl('r')) / 2, tumba = suave(0.9, 1.4, Math.abs(P.incl)), dePelvis = mezcla(0.55, 1, tumba);
    this._lleva('Root'); this._lleva('pelvis'); this._gira('pelvis', EJE_Y, -0.16 * balanceo); this._gira('pelvis', EJE_X, P.incl * dePelvis + 0.35 * inc);
    if (dePelvis > 0.56) { const X = H.pelvis, c = V(0, pv.y, pv.z); const q = V(0, H.pelvis.p0.y - H.thigh_l.p0.y, H.pelvis.p0.z - H.thigh_l.p0.z).applyAxisAngle(EJE_X, P.incl * dePelvis).sub(c); X.p.add(q); }
    const res = P.incl * (1 - dePelvis) + P.col + 0.65 * inc;
    for (const [n, w] of [['spine_01', 0.3], ['spine_02', 0.35], ['spine_03', 0.35]]) { this._lleva(n); this._gira(n, EJE_X, res * w + resp * w); this._gira(n, EJE_Y, 0.42 * balanceo * w); }
    const deTodo = limita(P.incl + P.col, -0.2, 0.9) * (1 - tumba) + inc;
    this._lleva('neck_01'); this._gira('neck_01', EJE_X, -0.3 * deTodo + 0.4 * P.cue); this._gira('neck_01', EJE_Y, -0.12 * balanceo);
    this._lleva('head'); this._gira('head', EJE_X, -0.3 * deTodo + 0.6 * P.cue + coge * 0.3 - (e.cara?.[1] ?? 0) * 0.3 + 0.015 * Math.sin(e.t * 1.7)); this._gira('head', EJE_Y, -0.1 * balanceo); this._gira('head', EJE_Z, -(S.cab.rot || 0) * 1.2 + 0.02 * Math.sin(e.t * 0.9 + 1));
    if (e.labios ? e.labios.habla : e.boca) this._gira('head', EJE_X, 0.03 * Math.sin(e.t * 6.1) * (e.labios ? e.labios.habla : 1));              // al hablar, la cabeza acompaña

    // piernas
    for (const l of ['l', 'r']) {
      const s = l === 'l' ? 1 : -1, q = pies[l], h = this._lleva('thigh_' + l).p.clone(); this._lleva('calf_' + l);
      const T = V(q.x, q.y, q.z), po = P.polo, polo = h.clone().add(V(s * po[0] * pierna + 0.4 * (q.x - h.x), po[1] * pierna * 0.6, po[2] * pierna));
      this._dos('thigh_' + l, 'calf_' + l, 'foot_' + l, T, polo);
      const g = _q2.copy(H['foot_' + l].q0).premultiply(_q1.setFromAxisAngle(EJE_X, q.rx)).premultiply(_q1.setFromAxisAngle(EJE_Y, q.ry)); this._lleva('foot_' + l, g.clone());
      this._lleva('ball_' + l); const punta = q.aire ? 0 : limita(q.rx, 0, 1) * (Math.abs(P.pr) > 0.2 ? 0 : 1); if (punta) this._gira('ball_' + l, V(1, 0, 0).applyAxisAngle(EJE_Y, q.ry), -punta);      // los dedos, en el suelo
    }

    // brazos: cada pose se piensa con el tronco derecho y luego se lleva con él
    const cab = H.head, menton = H.neck_01.p0.clone().lerp(cab.p0, 0.75), ojoY = (this.ojos ? this.ojos[0].y : cab.p0.y + 0.1) - cab.p0.y, frenteZ = (this.ojos ? this.ojos[0].z : 0.15) - cab.p0.z;
    const Tq = H.spine_03.q.clone().multiply(H.spine_03.q0.clone().invert()), Tqi = Tq.clone().invert(), con = (p) => p.sub(H.spine_03.p0).applyQuaternion(Tq).add(H.spine_03.p);
    const destino = (SS, pose, i, s, l) => {                                       // la mano de una pose, en este cuerpo: { T, polo, cuelga, apoya, bal }
      const b = SS.brazos[i], hom = H['upperarm_' + l].p0, L = H.lowerarm_l.l0.length() + H.hand_l.l0.length(), U = M.L_BRAZO * (0.35 + 0.65 * this.aspecto.talla);
      const dx = (b.mx - b.hx) / U * L, dy = (b.hy - b.my) / U * L, cx = (b.cx - b.hx) / U * L, cy = (b.hy - b.cy) / U * L;
      const T = hom.clone(), polo = hom.clone().add(V(s * 0.35 + cx, cy - 0.25, -0.35)), pecho = 0.17;
      if (b.abs) T.add(V(-s * 0.04, dy, Math.max(0.14, dx * 0.95)));
      else if (pose === 'sostener' && b.capa === 2) { T.add(V(-s * 0.03, dy * 0.55 - 0.06, 0.3)); polo.set(hom.x + s * 0.18, hom.y - 0.6, -0.25); }
      else if (b.capa === 3) {
        const c = cab.p0;
        T.copy({ pensar: V(s * 0.03, menton.y - c.y - 0.055, frenteZ + 0.0), taparse: V(s * 0.06, ojoY - 0.07, frenteZ + 0.1), llamar: V(s * 0.13, ojoY - 0.09, frenteZ * 0.4), rascar: V(s * 0.12, ojoY + 0.12, 0.02) }[pose] || V(s * 0.06, ojoY, frenteZ + 0.08)).add(c);
        polo.set(hom.x + s * 0.5, hom.y - 0.5, 0.1);
      } else if (b.capa === 2) { T.add(V(dx, dy, pecho + (i ? 0.045 : 0))); polo.set(hom.x + s * 0.5, hom.y - 0.45, -0.15); }
      else if (b.capa === 0) { T.set(s * 0.05, hom.y + dy, -0.17); polo.set(hom.x + s * 0.6, hom.y - 0.3, -0.4); }
      else { T.add(V(dx * 0.92 + s * 0.02, dy, b.bal ? 0.05 : 0.09)); if (pose === 'jarras') { T.set(s * 0.15, H.pelvis.p0.y + 0.09, 0.07); polo.set(hom.x + s, T.y + 0.1, -0.4); } }
      return { T: con(T), polo: con(polo), cuelga: b.bal > 0, apoya: pose === 'pensar' && b.capa === 2, bal: b.bal > 0 ? 1 : 0 };
    };
    for (const l of ['l', 'r']) {
      const s = l === 'l' ? 1 : -1, i = s > 0 ? 1 : 0;
      this._lleva('clavicle_' + l); this._lleva('upperarm_' + l);
      const D = destino(S, e.pose, i, s, l), D0 = S0 ? destino(S0, e.poseDe, i, s, l) : null, kk = D0 ? CURVAS.suave(limita(e.poseK)) : 1;
      const libre = D0 ? mezcla(D0.bal, D.bal, kk) : D.bal, hom = H['upperarm_' + l].p, L = H.lowerarm_l.l0.length() + H.hand_l.l0.length(), con0 = colgado && l === iMano;
      if (D0) {                                                // de una pose a otra, la mano hace un arco por delante del cuerpo
        const a = D0.T.clone().sub(hom), b = D.T.clone().sub(hom), la = a.length(), lb = b.length(), opuestos = (1 - a.dot(b) / (la * lb)) / 2;
        a.divideScalar(la).lerp(b.divideScalar(lb), kk).addScaledVector(V(s * 0.35, 0, 1).applyQuaternion(Tq).normalize(), 4 * kk * (1 - kk) * 0.8 * opuestos).normalize();
        D.T.copy(hom).addScaledVector(a, mezcla(la, lb, kk)); D.polo.lerpVectors(D0.polo, D.polo, kk);
      }
      if (libre > 0) {
        if (ande) {                                              // al andar, cada brazo al contrario que su pierna; al correr, doblados
          const g = zl(l) * mezcla(0.5, 0.95, corre) * libre * (con0 ? 0.25 : 1), c = corre * libre * (con0 ? 0 : 1), Tc = hom.clone().add(V(-s * 0.03, -0.42 * L, 0.42 * L)), pc = hom.clone().add(V(s * 0.25, -0.5, -0.9));
          D.T.lerp(Tc, c); D.polo.lerp(pc, c); for (const p of [D.T, D.polo]) p.sub(hom).applyAxisAngle(EJE_X, g).add(hom);
        }
        const des = P.man * libre * (con0 ? 0 : 1);               // sentado o agachado, las manos descansan en las rodillas
        if (des > 0) { const r = H['calf_' + l].p, m = H['thigh_' + l].p.clone().lerp(r, 0.88); D.T.lerp(m.add(V(0, 0.085, 0)), des); D.polo.lerp(hom.clone().add(V(s * 0.6, -0.25, -0.2)), des); }
        const tb = suave(1, 1.45, P.incl) * libre; if (tb > 0 && !e.postura.plancha) { D.T.lerp(V(s * 0.24, this.suelo + 0.05, hom.z + 0.16), tb); D.polo.lerp(hom.clone().add(V(s * 0.8, 0.02, -0.1)), tb); }
        const ti = suave(1, 1.45, -P.incl) * libre; if (ti > 0) { D.T.lerp(V(s * 0.33, this.suelo + 0.05, hom.z + L * 0.86), ti); D.polo.lerp(hom.clone().add(V(s * 0.8, 0, 0.3)), ti); }
        if (e.postura.cae && !e.postura.plancha && !P.quieto) { const w = Math.sin(limita(e.postura.dt / 0.72) * PI) ** 2 * libre; D.T.lerp(hom.clone().add(con(H['upperarm_' + l].p0.clone().add(V(s * 0.3, 0.12, 0.3))).sub(hom)), w); }
        const zamb = e.postura.plancha && e.postura.a === 'bocabajo' ? suave(0.1, 1.45, P.incl) : 0;                 // de plancha, los brazos por delante de la cabeza
        if (brinco || zamb) { const w = brinco ? brinco.brazos : 0, g = mezcla(w < 0 ? -w * 0.75 : -w * 2.1, -2.9, zamb); D.T.sub(hom).applyAxisAngle(EJE_X, g * libre).add(hom); D.polo.sub(hom).applyAxisAngle(EJE_X, g * 0.6 * libre).add(hom); }
      }
      if (coge > 0 && l === (e.mano3.mano === 'izq' ? 'r' : 'l')) { const v = punto.clone().sub(hom), T = punto.clone().addScaledVector(v.normalize(), -0.085); D.T.lerp(T, coge); D.polo.lerp(hom.clone().add(V(s * 0.45, -0.35, -0.2)), coge); D.coge = coge; }
      this._lleva('lowerarm_' + l); this._dos('upperarm_' + l, 'lowerarm_' + l, 'hand_' + l, D.T, D.polo);
      // la mano: dedos y palma hacia donde pide el gesto; parte del giro lo pone el antebrazo
      const dir = H['hand_' + l].p.clone().sub(H['lowerarm_' + l].p).normalize(), dt = dir.clone().applyQuaternion(Tqi), R = this.manoR[l], qm = Q(), con3 = lleva && l === iMano ? '3d' : false, plana = (g) => { if (!con3 && (P.man > 0.5 && g.cuelga || Math.abs(P.incl) > 1.2)) { const y = P.man > 0.5 ? V(0, -0.25, 1).lerp(dir, 0.35).normalize() : dir.clone(), zz = V(0, -1, 0); zz.addScaledVector(y, -zz.dot(y)).normalize(); return Q().setFromRotationMatrix(new THREE.Matrix4().makeBasis(V().crossVectors(y, zz), y, zz)); } return null; };
      const g1 = mano(e.pose, { s, dir: dt, cuelga: D.cuelga, apoya: D.apoya, objeto: con3 }, qm); qm.premultiply(Tq); { const q = plana(D); if (q) qm.copy(q); }
      if (D.coge) { const q = Q(); mano('sostener', { s, dir, cuelga: false, objeto: '3d' }, q); qm.slerp(q, D.coge); if (e.mano3.coge ? e.mano3.dt < TOCA : e.mano3.dt > TOCA) g1.gesto = D.coge > 0.3 ? 'garra' : g1.gesto; }
      let g0 = null; if (D0) { const q0 = Q(); g0 = mano(e.poseDe, { s, dir: dt, cuelga: D0.cuelga, apoya: D0.apoya, objeto: con3 }, q0); q0.premultiply(Tq); qm.copy(q0.slerp(qm, kk)); }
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
    // el pelo: se queda atrás al andar, sube al caer y tarda en pararse al girar la cabeza
    const gi = e.giroDt < 1.4 ? Math.sin(e.giroDt * 10) * Math.exp(-3.2 * e.giroDt) : 0, vy = brinco && brinco.aire >= 0 ? brinco.aire - 0.35 : 0;
    this.vaiven.mueve.value.set((ande ? 0.012 * Math.sin(2 * PI * ande.f - 0.7) * kAnda : 0) + 0.02 * gi + 0.0025 * Math.sin(e.t * 1.3), 0.06 * vy, (ande ? kAnda * (mezcla(-0.012, -0.045, ande.corre) + mezcla(0.007, 0.014, ande.corre) * Math.sin(4 * PI * ande.f - 0.8)) : 0) - 0.02 * vy);
    this._huesos(); this._cara(e); this.grupo.updateMatrixWorld(true);
    this._objetos(e, (info, c) => {                            // lo que lleva: en la palma, con su manera de ir
      const h = H['hand_' + iMano], R = this.manoR[iMano], qr = this.raiz.getWorldQuaternion(Q()), g = h.q.clone().multiply(h.q0.clone().invert()), dedos = R.y.clone().applyQuaternion(g), palma = R.z.clone().applyQuaternion(g);
      const pulgar = H['index_01_' + iMano].p.clone().sub(H['pinky_01_' + iMano].p).normalize(), en = H['middle_01_' + iMano].p.clone().addScaledVector(palma, 0.032).addScaledVector(dedos, -0.002);
      c.position.copy(en).applyMatrix4(this.raiz.matrixWorld); for (const v of [dedos, palma, pulgar]) v.applyQuaternion(qr);
      const base = (yy, zz) => { zz.addScaledVector(yy, -zz.dot(yy)).normalize(); c.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(V().crossVectors(yy, zz), yy, zz)); };
      if (info.tipo === 'largo') base(pulgar, dedos); else if (info.tipo === 'cuelga') base(V(0, 1, 0), V(0, 0, 1).applyQuaternion(qr)); else if (info.tipo === 'derecho') base(V(0, 1, 0).lerp(pulgar, 0.12).normalize(), dedos.clone().setY(0).addScaledVector(palma, 0.35));
      else { const cara = cab.b.getWorldPosition(V()).sub(c.position).normalize(); base(V(0, 1, 0).lerp(cara, 0.25).normalize(), cara.negate()); }
    });
    const cs = (1 - limita(e.salto / 1.2, 0, 0.6)) * (e.escala ?? 1) * (this.altura / 1.7), tum = suave(0.8, 1.4, Math.abs(P.incl)), pm = H.spine_01.p.clone().applyMatrix4(this.raiz.matrixWorld), kc = Math.max(tum, limita(-P.z * 1.2)) ;
    this.contacto.position.set(mezcla(x, pm.x, kc), y + 0.025, mezcla(z, pm.z, kc)); this.contacto.rotation.y = yaw; this.contacto.scale.set(0.8 * cs, 1, mezcla(0.6, 1.9, tum) * cs);
    this.grupo.updateMatrixWorld(true);
  }

  _cara(e) {
    const w = {}, A = EXPR[e.expresion] || EXPR.neutro, B = e.expresionDe ? EXPR[e.expresionDe] || EXPR.neutro : A, k = e.expK ?? 1;
    for (const n of new Set([...Object.keys(A), ...Object.keys(B)])) if (n !== 'mira') w[n] = mezcla(B[n] || 0, A[n] || 0, k);
    if (e.labios) {                                          // al hablar manda la boca de las letras (boca.js); de la expresión quedan las comisuras
      const h = e.labios.habla; for (const n in w) if (/^(mouth|jaw)/.test(n)) w[n] *= 1 - h * (/jawOpen|Funnel|Pucker|Press|Upper|Lower/.test(n) ? 0.9 : 0.35);
      for (const n in e.labios.pesos) w['viseme_' + n] = e.labios.pesos[n] * 0.95;
    } else if (e.sonido) {                                   // `labios: 'antes'`
      for (const n of ['jawOpen', 'mouthFunnel', 'mouthPucker', 'mouthShrugLower']) if (w[n]) w[n] *= 0.35;
      for (const n in w) if (n.startsWith('mouth')) w[n] *= 0.65;
      const v = visemas(e.sonido.texto, e.sonido.k); for (const n in v) w[n] = v[n] * 0.95;
    }
    for (const n of ['eyeBlinkLeft', 'eyeBlinkRight']) w[n] = Math.max(w[n] || 0, e.parpadeo);
    for (const l of ['Left', 'Right']) if (w['eyeWide' + l]) w['eyeWide' + l] *= 1 - limita(w['eyeBlink' + l] * 1.4);
    // el párpado baja en línea recta y el ojo es redondo: mientras pasa por delante, el globo se mete un poco para no asomar
    const mete = (p) => 0.006 * limita((p - 0.35) / 0.35); this.uHunde.value.set(mete(w.eyeBlinkLeft), mete(w.eyeBlinkRight));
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
// ojos, boca, orejas y cola; `anda`, al trote (con `corre`, al galope); `agacha`, la postura o la pose 'sentado', se sienta;
// 'tumbado', se echa; 'rodillas', la reverencia de jugar; `coge`, con la boca; `habla`, abre la boca (ladra).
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
    super(nombre, def, gltf, datoDe(gltf, 'alto') || 0.62); this.brio = 2.2; this.animal = true; { const o = this.ojos[0].clone().add(this.ojos[1]).multiplyScalar(0.5), b = datoDe(gltf, 'presa'); this.bocaR = b ? V(b[0], b[2], -b[1]) : V(0, o.y - 0.1, o.z + 0.065); }
    this._mallas((o, n) => {
      if (/ojo/.test(n)) this._ojo(o, def.ojos || datoDe(gltf, 'iris') || '#7a4a22');
      else if (/nariz|boca|lengua|pico|pata/.test(n)) o.material = matDetalle({ tipo: 'tela', color: '#ffffff', vertices: true, brillo: /nariz/.test(n) ? 0.6 : 0.1, dureza: 40, dosCaras: true });
      else o.material = matDetalle({ tipo: 'pelo', color: '#ffffff', vertices: true, brillo: 0.06, dureza: 12, dosCaras: /parpado|raya|ala|cola|oreja|bigotes/.test(n) });
    });
    this.tamCosa = this.altura > 0.5 ? 1 : this.altura > 0.35 ? 0.8 : 0.4;      // lo que lleva, a su tamaño
  }

  _parpados(p) { const x = 3 * p, w = (i) => Math.max(0, 1 - Math.abs(x - i)); return { parpadeo1: w(1), parpadeo2: w(2), parpadeo: w(3) }; }

  actualizar(e) {
    this.grupo.visible = e.visible !== false; if (!this.grupo.visible) return;
    const H = this.h, k = this.esc * (e.escala ?? 1), W = this.altura * (e.escala ?? 1), t = e.t, X = ANIMO[e.expresion] || ANIMO.neutro, X0 = (e.expresionDe && ANIMO[e.expresionDe]) || X;
    const a = (n) => mezcla(X0[n] || 0, X[n] || 0, e.expK ?? 1), es = (p) => (p === 'sentado' ? 1 : 0), alto = H.tronco.p0.y, y = e.pos[1], g0 = alto / 0.335;
    this._planta(e, k);
    const ande = e.marcha ? pasos4(e.marcha, W) : null, kA = ande ? suave(0, 0.3, e.marcha.dt) * suave(0, 0.3, e.marcha.dur - e.marcha.dt) : 0, co = ande ? ande.corre : 0, trota = kA * (1 - co), galopa = kA * co, fase = ande ? ande.f * 2 * PI : 0;
    const brinco = saltoEn(e.salta), aire = brinco && brinco.aire >= 0 ? brinco.aire : -1; this.enMarcha = !!ande; this.apoyado = {};
    // la postura: sentado (s), echado (d) o la reverencia de jugar (r)
    const PO = { sentado: 's', cuclillas: 's', suelo: 's', tumbado: 'd', bocabajo: 'd', rodillas: 'r' }, po = e.postura, kp = suave(0, 1, po.dt / (po.dur ?? (po.cae ? 0.36 : 0.6))), peso = (c) => mezcla(PO[po.de] === c ? 1 : 0, PO[po.a] === c ? 1 : 0, kp);
    const s = Math.max(peso('s'), mezcla(es(e.poseDe ?? e.pose), es(e.pose), CURVAS.suave(limita(e.poseK ?? 1)))) * (1 - kA), d = peso('d'), hs = Math.min(1, s + d), resp = Math.sin((t / (a('boca') > 0.4 ? 0.55 : 2.6)) * 2 * PI);
    // coger con la boca: baja el pecho, y el cuello llega hasta la cosa
    let coge = 0, punto = null; if (e.mano3) { coge = alcance(e.mano3.dt); const ob = e.objeto || Object.keys(e.puestos)[0], info = ob && objeto3d(ob); punto = this._aModelo(V(e.mano3.punto[0], e.mano3.punto[1] + (info ? info.base * this.tamCosa : 0), e.mano3.punto[2])); }
    const r = Math.max(peso('r'), punto ? 0.8 * coge * limita((0.36 * g0 - punto.y) / (0.3 * g0)) * (1 - hs) : 0);
    let pj = 0; if (brinco) { const q = e.salta.dt; pj = aire >= 0 ? -0.42 * Math.cos(aire * PI) : q < IMPULSO ? -0.42 * suave(0.45, 1, q / IMPULSO) : 0.42 * (1 - suave(0, 0.55, (q - IMPULSO - e.salta.vuelo) / 0.45)); if (e.salta.plancha) pj *= 0.5; }
    const zan = brinco ? brinco.baja : 0, enc = aire >= 0 ? brinco.encoge : 0;
    this.baja.set(0, alto * (-0.62 * s - 0.6 * d - 0.05 * trota * (1 + 0.6 * Math.cos(fase * 2)) - galopa * (0.1 + 0.05 * Math.cos(fase)) - 0.26 * zan - 0.02 * (1 - kA)), -0.1 * alto * s - 0.1 * alto * r - 0.12 * alto * zan * (e.salta && e.salta.dt < IMPULSO ? 1 : 0));
    // tronco, cuello y cabeza
    const lomo = galopa * 0.22 * Math.sin(fase - 0.4), cabeceo = galopa * 0.12 * Math.sin(fase + 0.9), encara = -(0.55 * (-0.68 * s) + 0.7 * r * 0.5 + 0.6 * (pj + cabeceo));
    const tronco = () => {
      this._lleva('tronco'); this._gira('tronco', EJE_X, -0.68 * s + 0.5 * r + pj + cabeceo); this._gira('tronco', EJE_Y, 0.05 * Math.sin(fase) * trota); this._gira('tronco', EJE_Z, 0.03 * Math.sin(fase) * trota);
      this._lleva('lomo'); this._gira('lomo', EJE_X, 0.1 * s + 0.008 * resp + lomo); this._lleva('pecho'); this._gira('pecho', EJE_X, 0.12 * s - lomo * 0.6);
    };
    const ladra = e.boca || 0, baja = a('baja');
    const cuello = (q) => {
      this._lleva('cuello'); this._gira('cuello', EJE_X, 0.2 * s + 0.6 * baja - 0.12 * ladra + encara * 0.5 + 0.25 * galopa + q * 0.6);
      this._lleva('cabeza'); this._gira('cabeza', EJE_X, 0.26 * s - 0.25 * baja - 0.12 * ladra - (e.cara?.[1] ?? 0) * 0.35 + 0.02 * Math.sin(t * 1.3) - 0.04 * Math.sin(fase * 2 + 1) * trota + encara * 0.5 - 0.2 * galopa + q * 0.4);
      return _bo.copy(this.bocaR).sub(H.cabeza.p0).applyQuaternion(_q1.copy(H.cabeza.q0).invert()).applyQuaternion(H.cabeza.q).add(H.cabeza.p);
    };
    tronco(); let q = 0;
    if (coge > 0) { let lo = 0, hi = 2; for (let i = 0; i < 12; i++) { const m = (lo + hi) / 2; if (cuello(m).y > punto.y) lo = m; else hi = m; } q = lo * coge; const falta = limita(punto.z - cuello(lo).z, -0.16 * g0, 0.16 * g0); this.baja.z += falta * coge; tronco(); }
    cuello(q);
    this._gira('cabeza', EJE_Z, 0.34 * a('ladea') + 0.03 * Math.sin(t * 0.9 + 1));
    for (const [l, g] of [['l', 1], ['r', -1]]) { this._lleva('oreja_' + l); this._gira('oreja_' + l, EJE_Z, g * (0.75 * Math.min(0, a('orejas')) + 0.25 * Math.max(0, a('orejas')) + 0.05 * Math.sin(t * 2.3 + g) + 0.12 * Math.sin(fase * 2) * trota + (0.25 + 0.3 * Math.sin(fase + 0.6)) * galopa + 0.5 * enc)); }
    // la cola: alta, y de lado a lado
    const alza = a('alza'), w = Math.sin(t * 2 * PI * mezcla(1.1, 2.8, a('cola'))) * (0.12 + 0.5 * a('cola')) * (1 - 0.7 * galopa);
    this._lleva('cola'); this._gira('cola', EJE_X, 0.68 * s - 0.3 * r - 0.5 * galopa + 1.5 * Math.min(0, alza) + 0.2 * Math.max(0, alza)); this._gira('cola', EJE_Y, w * 0.7);
    this._lleva('cola2'); this._gira('cola2', EJE_X, -0.5 * Math.max(0, -alza) - 0.3 * galopa); this._gira('cola2', EJE_Y, w * 0.6);
    // patas: cada una clavada en su pisada; `rx`, lo que rueda sobre los dedos al irse
    for (const [A, B, C, l] of PATAS) {
      const del = A === 'brazo', base = H[`${del ? C : 'pie'}_${l}`].p0, F = V(base.x * (del ? 1 + 0.2 * d : 1 + 0.6 * hs), base.y, base.z + alto * (del ? -0.24 * s + 0.36 * d + 0.42 * r : 0.42 * hs)); let rx = del ? 0 : -1.2 * hs, ry = 0, alza4 = 0;
      if (ande) {
        const b = ande.pies[(del ? 'del' : 'tra') + l], M = this._pisa(e, ande, b, y + (base.y - this.suelo) * k, base.x * mezcla(1, 0.8, kA), base.z), v = ((ande.f - b.P) * 2); F.copy(M.p); ry = M.ry;
        rx = b.u > 0 ? (del ? 1.3 : 0.75) * Math.sin(Math.min(1, b.u * 1.15) * PI) ** 0.8 : 0; if (!b.u) rx = 0.7 * suave(0.12, 0.6, v) * (b.P > 1e-6 && b.P < ande.n / 2 - 1e-6 || v > 0.05 ? 1 : 0); else { rx = Math.max(rx, 0.7 * suave(0.12, 0.6, (b.i - b.a) * 2) * (1 - suave(0, 0.5, b.u))); alza4 = Math.sin(b.u * PI) ** 1.3 * mezcla(0.24, 0.42, co); }
      } else if (e.giroDt < 0.6 && !hs && !brinco) { const f0 = PATAS.findIndex((z) => z[0] === A && z[3] === l) % 2 ? 0.42 : 0; alza4 = 0.14 * Math.sin(limita((e.giroDt / 0.55 - f0) / 0.58) * PI); }
      if (brinco) { if (del) F.y += Math.max(0, -pj) * 0.34 * g0 * (1 - enc); alza4 += enc * (del ? 0.5 : 0.3); F.z += alto * enc * (del ? mezcla(0.3, 0.7, aire) : mezcla(-0.9, 0.3, aire)); rx += enc * (del ? 0.6 * (1 - aire) : 0.9 * (1 - aire)); }
      F.y += alza4 * alto; this.apoyado[`${del ? C : 'pie'}_${l}`] = !alza4 && !enc;
      // la muñeca o el corvejón, desde los dedos
      const off = del ? V(0, base.y, -0.58 * base.y) : H[`${C}_${l}`].p0.clone().sub(base), T = del ? F.clone().sub(off) : F.clone(); T.add(off.clone().applyAxisAngle(EJE_X, rx));
      this._lleva(`${A}_${l}`); const v = del ? limita((T.z - H[`${A}_${l}`].p.z) / (0.7 * alto), -1, 1) * kA : 0; if (v) this._mueve(`${A}_${l}`, V(0, -0.012 * g0 * Math.abs(v), 0.05 * g0 * v));
      this._lleva(`${B}_${l}`);
      this._dos(`${A}_${l}`, `${B}_${l}`, `${C}_${l}`, T, V(base.x * (1 + 2.5 * hs), H[`${A}_${l}`].p.y + alto * (0.1 + hs), H[`${A}_${l}`].p.z + (del ? -1 : 1)));
      this._lleva(`${C}_${l}`, H[`${C}_${l}`].q0.clone().premultiply(_q1.setFromAxisAngle(EJE_X, rx)).premultiply(_q2.setFromAxisAngle(EJE_Y, ry)));
      if (!del) this._lleva('pie_' + l, H['pie_' + l].q0.clone().premultiply(_q1.setFromAxisAngle(EJE_X, Math.max(0, rx) * (alza4 ? 0.8 : 0))).premultiply(_q2.setFromAxisAngle(EJE_Y, ry)));
    }
    this._huesos();
    const jadeo = a('boca') * (0.8 + 0.2 * resp), lleva = !!(e.objeto && objeto3d(e.objeto)), abre = punto ? Math.sin(limita((e.mano3.dt - 0.15) / 0.4) * PI) * 0.7 : 0;
    this._gestos({ boca: lleva ? 0.45 : Math.min(1, Math.max(jadeo * (1 - coge), ladra, abre)), sonrisa: a('sonrisa'), ...this._parpados(Math.max(a('parpadeo'), 0.52 * a('enfado'), e.parpadeo)) });
    const mi = X.mira || [0, 0]; this.uMira.value.set(mi[0], mi[1] + (e.cara?.[1] ?? 0) * 0.4);
    const cs = (1 - limita(e.salto / 1.2, 0, 0.6)) * (e.escala ?? 1) * this.altura; this.contacto.position.set(e.pos[0], e.pos[1] + 0.025, e.pos[2]);
    this.contacto.rotation.y = e.yaw ?? 0; this.contacto.scale.set(0.75 * cs, 1, 1.35 * cs); this.grupo.updateMatrixWorld(true);
    this._objetos(e, (info, c) => {                            // en la boca: lo largo, atravesado
      this.ancla('presa', c.position); const g = H.cabeza.b.getWorldQuaternion(Q()).multiply(_q1.copy(H.cabeza.q0).invert()); c.quaternion.copy(g); if (info.tipo === 'largo') c.quaternion.multiply(_q1.setFromAxisAngle(EJE_Z, PI / 2));
      else if (info.tipo === 'cuelga') c.quaternion.setFromAxisAngle(EJE_Y, e.yaw ?? 0);
    });
    this.grupo.updateMatrixWorld(true);
  }

  ancla(nombre, destino = V()) {
    const o = this.ojos[0].clone().add(this.ojos[1]).multiplyScalar(0.5), H = this.h, c = H.cabeza.p0;
    const local = { ojos: o, cabeza: o, boca: this.bocaR, presa: this.bocaR, coronilla: V(0, o.y + 0.18 * this.altura, c.z), tope: V(0, o.y + 0.26 * this.altura, c.z) }[nombre];
    if (local || !{ pecho: 1, pies: 1, manoIzq: 1, manoDer: 1 }[nombre] || !H.zarpa_l) return H.cabeza.b.localToWorld(destino.copy(local || o).sub(c).applyQuaternion(H.cabeza.q0.clone().invert()));
    return H[{ pecho: 'pecho', pies: 'tronco', manoIzq: 'zarpa_r', manoDer: 'zarpa_l' }[nombre]].b.getWorldPosition(destino);
  }
}

// ---- los pájaros (motor/taller/animal.py): dos patas, pico y alas. `anda`, a saltitos; si sale de lo alto, llega a lo alto o
// `corre`, volando; `salta` o la pose 'arriba', aletea; `agacha`, se acurruca; `coge`, con el pico; `habla`, abre el pico (pía).
export class ActorAve extends ActorAnimal {
  constructor(nombre, def, gltf) { 
    super(nombre, def, gltf); this.brio = 3; this.pliega = {};
    // el ala plegada: lo que apuntaba al lado, hacia atrás; lo que caía hacia atrás, hacia abajo
    for (const [l, s] of [['l', 1], ['r', -1]]) {
      const a = V(-0.3 * s, -0.3, -1).normalize(), b = V(-0.1 * s, -1, 0.2); b.addScaledVector(a, -b.dot(a)).normalize(); const de = new THREE.Matrix4().makeBasis(V(s, 0, 0), V(0, 0, -1), V(0, s, 0)), a1 = new THREE.Matrix4().makeBasis(a, b, V().crossVectors(a, b));
      this.pliega[l] = Q().setFromRotationMatrix(a1.multiply(de.transpose()));
    }
  }

  actualizar(e) {
    this.grupo.visible = e.visible !== false; if (!this.grupo.visible) return;
    const H = this.h, k = this.esc * (e.escala ?? 1), t = e.t, X = ANIMO[e.expresion] || ANIMO.neutro, X0 = (e.expresionDe && ANIMO[e.expresionDe]) || X, a = (n) => mezcla(X0[n] || 0, X[n] || 0, e.expK ?? 1);
    const m = e.marcha, brinco = saltoEn(e.salta), vuela = !!m && (m.vel > 1.6 * this.altura * this.brio || Math.abs(m.B[1] - m.A[1]) > 0.05 || m.A[1] > 0.05), alto = H.tronco.p0.y; this.enMarcha = !!m; this.apoyado = {};
    // en el aire: cuánto (0..1), y el arco del vuelo
    const kV = vuela ? suave(0, 0.22, m.dt) * suave(0, 0.26, m.dur - m.dt) : 0, arco = vuela ? 0.16 * Math.min(1.5, m.D) * Math.sin(PI * suave(0, 1, m.s / m.D)) : 0;
    const po = e.postura, kp = suave(0, 1, po.dt / (po.dur ?? (po.cae ? 0.3 : 0.45))), pos = Math.max(mezcla(po.de === 'pie' ? 0 : 1, po.a === 'pie' ? 0 : 1, kp), e.pose === 'sentado' ? limita(e.poseK ?? 1) : 0) * (1 - kV);
    // a saltitos: cada uno lleva el cuerpo de una pisada a la siguiente, y al posarse se para un momento
    let hop = 0, d = 0, enc = 0; if (m && !vuela) { const n = Math.max(1, Math.round(m.D / (0.55 * this.altura * (e.escala ?? 1)))), f = (m.s / m.D) * n, i = Math.min(n - 1, Math.floor(f)), u = limita((f - i - 0.22) / 0.78); d = ((i + suave(0, 1, u)) / n) * m.D - m.s; hop = Math.sin(u * PI) * 0.2 * this.altura; enc = f - i < 0.22 ? Math.sin(((f - i) / 0.22) * PI) : 0; }
    const ds = m && m.D > 1e-6 ? d / m.D : 0; this._planta({ ...e, pos: [e.pos[0] + (m ? (m.B[0] - m.A[0]) * ds : 0), e.pos[1] + arco + hop, e.pos[2] + (m ? (m.B[2] - m.A[2]) * ds : 0)] }, k);
    const aire = brinco && brinco.aire >= 0 ? 1 : 0, bate = Math.max(kV, aire * suave(0, 0.2, brinco?.aire ?? 0) * suave(0, 0.2, 1 - (brinco?.aire ?? 0))), arriba = (p) => (p === 'arriba' ? 1 : 0), saluda = mezcla(arriba(e.poseDe ?? e.pose), arriba(e.pose), CURVAS.suave(limita(e.poseK ?? 1))), abre = Math.max(bate, saluda, hop / (0.2 * this.altura) * 0.12), w = 2 * PI * (kV > 0 ? 5.2 : 4.2) * t, golpe = Math.sin(w) * (bate + 0.55 * saluda * (1 - bate));
    let coge = 0, punto = null; if (e.mano3) { coge = alcance(e.mano3.dt); const ob = e.objeto || Object.keys(e.puestos)[0], info = ob && objeto3d(ob); punto = this._aModelo(V(e.mano3.punto[0], e.mano3.punto[1] + (info ? info.base * this.tamCosa : 0), e.mano3.punto[2])); }
    const ladra = e.boca || 0, baja = a('baja'), zan = (brinco ? brinco.baja : 0) + 0.5 * enc, resp = Math.sin(t * 2 * PI * 0.9);
    // la cabeza, a golpecitos: mira a un lado, se queda, y mira a otro
    const paso = 0.85, j = Math.floor(t / paso), azarN = (i, q) => { const v = Math.sin((i + this.semilla % 97) * 127.1 + q * 311.7) * 43758.5453; return (v - Math.floor(v)) * 2 - 1; }, kj = suave(0, 0.09, t - j * paso), vira = (1 - kV) * (1 - coge) * mezcla(azarN(j - 1, 1), azarN(j, 1), kj) * 0.42, ladea = (1 - coge) * mezcla(azarN(j - 1, 2), azarN(j, 2), kj) * 0.22 + 0.4 * a('ladea');
    this.baja.set(0, alto * (-0.3 * pos - 0.22 * zan) - 0.012 * golpe * kV + 0.0012 * resp, 0);
    const cuerpo = (q) => {
      this._lleva('tronco'); this._gira('tronco', EJE_X, 0.32 * kV + 0.1 * zan + q * 0.75 - 0.12 * saluda);
      this._lleva('cuello'); this._gira('cuello', EJE_X, -0.2 * kV + 0.5 * baja + q * 0.5); this._lleva('cabeza'); this._gira('cabeza', EJE_X, -0.1 * kV - 0.3 * baja - 0.18 * ladra - (e.cara?.[1] ?? 0) * 0.35 + q * 0.35);
      return _bo.copy(this.bocaR).sub(H.cabeza.p0).applyQuaternion(_q1.copy(H.cabeza.q0).invert()).applyQuaternion(H.cabeza.q).add(H.cabeza.p);
    };
    let q = 0; if (coge > 0) { let lo = 0, hi = 1.5; for (let i = 0; i < 12; i++) { const c = (lo + hi) / 2; if (cuerpo(c).y > punto.y) lo = c; else hi = c; } const falta = limita(punto.z - cuerpo(lo).z, -0.09, 0.09); this.baja.z += falta * coge; q = lo * coge; }
    cuerpo(q); this._gira('cabeza', EJE_Y, vira); this._gira('cabeza', EJE_Z, ladea);
    this._lleva('cola'); this._gira('cola', EJE_X, -0.12 * kV + 0.25 * q + 0.12 * a('alza') + 0.1 * Math.sin(t * 9) * a('cola') * 0.6 + 0.35 * enc);
    // las alas: plegadas, hacia atrás y pegadas al cuerpo; abiertas, en cruz y batiendo
    for (const [l, s] of [['l', 1], ['r', -1]]) {
      const X1 = this._lleva('ala_' + l), qa = _q3.setFromEuler(_eu.set(0.1 - 0.15 * golpe, 0, s * (0.12 + 0.95 * golpe) + s * 0.35 * saluda)), qp = _q4.copy(this.pliega[l]), ab = suave(0, 1, abre); if (ab < 1) this._mueve('ala_' + l, V(s * 0.041 * (1 - ab), 0.004 * (1 - ab), 0).applyQuaternion(H.tronco.q.clone().multiply(_q1.copy(H.tronco.q0).invert())));
      const Tq = H.tronco.q.clone().multiply(_q1.copy(H.tronco.q0).invert()); X1.q.copy(H['ala_' + l].q0).premultiply(qp.slerp(qa, ab)).premultiply(Tq);
      this._lleva('ala2_' + l); const eje = V(0, 0, 1).applyQuaternion(X1.q.clone().multiply(_q1.copy(X1.q0).invert())); this._gira('ala2_' + l, eje, s * abre * (0.75 * Math.sin(w - 1.1) * bate + 0.1));
    }
    // las patas: en el suelo; en el aire, recogidas
    const rec = Math.max(kV, aire * 0.8, limita(hop / (0.12 * this.altura)) * 0.35);
    for (const l of ['l', 'r']) {
      const r = H['pie_' + l].p0; this.apoyado['pie_' + l] = !rec && !hop; this._lleva('muslo_' + l); this._lleva('pierna_' + l); const T = V(r.x, r.y, r.z).lerp(H['muslo_' + l].p.clone().add(V(0, -0.028, -0.03 * kV)), rec);
      this._dos('muslo_' + l, 'pierna_' + l, 'pie_' + l, T, V(r.x, r.y + 0.05, r.z - 1)); this._lleva('pie_' + l, H['pie_' + l].q0.clone().premultiply(_q1.setFromAxisAngle(EJE_X, 0.9 * rec)));
    }
    this._huesos(); const lleva = !!(e.objeto && objeto3d(e.objeto));
    this._gestos({ boca: lleva ? 0.3 : Math.min(1, Math.max(ladra, a('boca') * 0.35, punto ? Math.sin(limita((e.mano3.dt - 0.15) / 0.4) * PI) * 0.6 : 0)), sonrisa: a('sonrisa') * 0.5, ...this._parpados(Math.max(a('parpadeo'), 0.52 * a('enfado'), e.parpadeo)) });
    const mi = X.mira || [0, 0]; this.uMira.value.set(mi[0], mi[1] + (e.cara?.[1] ?? 0) * 0.4);
    const cs = (1 - limita((e.salto + arco + hop) / 0.6, 0, 1)) * (1 - 0.9 * kV) * (e.escala ?? 1) * this.altura; this.contacto.position.set(this.raiz.position.x, e.pos[1] + 0.012, this.raiz.position.z);
    this.contacto.rotation.y = e.yaw ?? 0; this.contacto.scale.set(Math.max(0.01, 0.7 * cs), 1, Math.max(0.01, 0.9 * cs)); this.grupo.updateMatrixWorld(true);
    this._objetos(e, (info, c) => { this.ancla('presa', c.position); c.quaternion.copy(H.cabeza.b.getWorldQuaternion(Q()).multiply(_q1.copy(H.cabeza.q0).invert())); if (info.tipo === 'largo') c.quaternion.multiply(_q1.setFromAxisAngle(EJE_Z, PI / 2)); });
    this.grupo.updateMatrixWorld(true);
  }
}
const _q3 = new THREE.Quaternion(), _q4 = new THREE.Quaternion(), _eu = new THREE.Euler();
const _bo = V(), _q1 = new THREE.Quaternion(), _q2 = new THREE.Quaternion();
