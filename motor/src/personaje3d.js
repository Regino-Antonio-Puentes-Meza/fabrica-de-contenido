// El personaje 3D (plan de trabajo, F5): dibujos animados 3D hechos por el propio motor, con los mismos datos del reparto
// que el 2D (cuerpo, ancho, talla, altura, ropa, pelo, sombrero, gafas, barba…). Lo decidido por el dueño (27-12-2026):
// muñecos de dibujos con el estilo de la casa, no realismo ni modelos de fuera.
//
// Cómo se hace, para que sea el mismo personaje y sirva todo lo que ya sabe hacer el 2D:
//   - la CABEZA y el CUERPO son piezas de revolución con la silueta del dibujo (la misma superelipse), y encima llevan,
//     proyectado de frente, lo que pinta el dibujante de siempre: la cara (22 expresiones, parpadeo, boca al hablar, gafas,
//     barba) y la ropa (los 15 patrones, cinturón, corbata, letra), por delante y por detrás;
//   - las POSES salen del esqueleto de `personaje.js` (hombro, codo y mano en el plano del dibujo) y aquí se les da
//     profundidad según su capa: delante del cuerpo, ante la cara, a la espalda, o hacia donde mira (`abs`);
//   - los OBJETOS de la mano son el dibujo de siempre, recortado, en una lámina que mira a la cámara;
//   - el pelo y los sombreros son piezas sencillas de color;
//   - la línea de TINTA es gruesa, como la del dibujo: cada pieza lleva detrás su copia engordada y vuelta del revés. Por
//     eso va en la capa SIN_TINTA: el pase de tinta del mundo no la toca.
// Mira hacia donde le diga el motor (`e.yaw`, en el mundo): de frente, de perfil, de espaldas o a otro actor.
import * as THREE from './tres.js';
import { CAPA, matPersonaje, matContorno, matContacto } from './materiales.js';
import { LIENZO, MEDIDAS as M, crearAspecto, dibujarPersonaje, dibujarRopa, dibujarObjeto, esqueleto, objetoInfo } from './personaje.js';
import { geoMano, geoCalzado, mano } from './manos3d.js';
import { labiosDe } from './reparto.js';
import { azar, limita, mezcla, semillaDe } from './util.js';

const RAD = Math.PI / 180, PI = Math.PI;
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const _a = V(), _y = V(0, 1, 0), _ejeX = V(1, 0, 0), _q = new THREE.Quaternion();
const red = (x, n = 100) => Math.round(x * n) / n;
const CARA = 0.9;            // la cara se toma del 90 % central del dibujo de la cabeza: fuera queda su línea de tinta
const HONDO = 0.92;          // fondo de la cabeza respecto a su ancho
const PLANO = 0.74;          // fondo del cuerpo respecto a su ancho
const CON_TIEMPO = new Set(['llorando', 'mareado', 'dormido', 'nervioso']);
const OBJ_CON_TIEMPO = new Set(['antorcha', 'bandera']);

// geometrías unitarias, compartidas por todos los actores
const G = {
  esfera: new THREE.SphereGeometry(1, 28, 20),
  cil: new THREE.CylinderGeometry(1, 1, 1, 24, 1),          // eje Y, de -0,5 a 0,5
  palo: new THREE.CylinderGeometry(1, 1, 1, 10, 1),
  cono: new THREE.ConeGeometry(1, 1, 18, 1),
  caja: new THREE.BoxGeometry(1, 1, 1),
  toro: new THREE.TorusGeometry(1, 0.12, 8, 28),
  casquete: new THREE.SphereGeometry(1, 28, 14, 0, PI * 2, 0, PI * 0.48),
};
/** Media pieza de revolución (delante o detrás) con la silueta de una superelipse de semiejes 1 x 1, y las uv de mirarla
 *  de frente (o por la espalda). `nS`, `nI`, `huevo`: los del dibujo (arriba, abajo y cuánto se ensancha hacia abajo). */
function media(nS, nI, huevo, atras) {
  const N = 26, pts = [];
  for (let i = 0; i <= N; i++) {
    const Y = -Math.cos((i / N) * PI), y = -Y;               // Y hacia abajo, como el dibujo; de arriba (i = 0) a abajo
    const n = Y < 0 ? nS : nI, r = Math.pow(Math.max(0, 1 - Math.pow(Math.abs(Y), n)), 1 / n) * (1 + huevo * Y);
    pts.push(new THREE.Vector2(Math.max(r, 1e-4), y));
  }
  pts.reverse();                                            // de abajo a arriba: así las caras miran hacia fuera
  const g = new THREE.LatheGeometry(pts, 22, atras ? PI / 2 : -PI / 2, PI);
  const p = g.attributes.position, uv = g.attributes.uv;
  for (let i = 0; i < p.count; i++) uv.setXY(i, 0.5 + (atras ? -0.5 : 0.5) * p.getX(i), 0.5 + 0.5 * p.getY(i));
  return g;
}
const FORMAS = {
  cabeza: [media(M.N_SUP, M.N_INF, M.HUEVO, false), media(M.N_SUP, M.N_INF, M.HUEVO, true)],
  tubo: [media(2.6, 2.9, 0.06, false), media(2.6, 2.9, 0.06, true)],
  tunica: [media(3, 6, 0.2, false), media(3, 6, 0.2, true)],
};

// la corona, de una pieza: un aro abierto con el borde en 7 picos (radio 1, 0,34 de aro y otro 0,4 de pico)
const CORONA = (() => {
  const g = new THREE.CylinderGeometry(1.08, 1, 1, 28, 1, true), p = g.attributes.position, n = g.attributes.normal;
  for (let i = 0; i < p.count; i++) {
    const arriba = p.getY(i) > 0, j = i % 29, pico = 1 - Math.abs((j % 4) - 2) / 2;      // 4 lados por pico
    p.setY(i, arriba ? 0.34 + 0.4 * pico : 0);
    const l = Math.hypot(n.getX(i), n.getZ(i), 0.9); n.setXYZ(i, n.getX(i) / l, (arriba ? 0.9 : -0.9) / l, n.getZ(i) / l);   // el canto también lleva línea
  }
  return g;
})();

function lienzo(w, h) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  // en memoria normal, y releído antes de subirlo: con el lienzo acelerado alguna subida salía con el dibujo viejo (reparto.js)
  const g = c.getContext('2d', { willReadFrequently: true }), tx = new THREE.CanvasTexture(c);
  tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 4;
  return { c, g, tx, clave: '', resube: 0 };
}

export class Actor3D {
  constructor(nombre, def = {}) {
    this.nombre = nombre;
    const { altura = 1.7, ...aspecto } = def;
    this.altura = altura;
    this.aspecto = crearAspecto(aspecto);
    this.semilla = semillaDe(nombre);
    this.k = altura / LIENZO.altura;                       // metros por unidad de diseño
    const r = azar(this.semilla + 5); this.parpadeos = []; let t = r.entre(0.3, 2);
    while (t < 600) { this.parpadeos.push(t); t += r.entre(0.6, 2.6); }

    const A = this.aspecto, tunica = A.cuerpo === 'tunica';
    this.grosor = { value: M.G * 0.62 * this.k };
    this.matTinta = matContorno(A.tinta, this.grosor);
    this.grosorFino = { value: M.G * 0.24 * this.k };       // en los dedos y el calzado, más fina: si no, se los come
    this.matTintaFina = matContorno(A.tinta, this.grosorFino);
    this.grupo = new THREE.Group(); this.grupo.name = 'actor3d:' + nombre;
    this.raiz = new THREE.Group(); this.grupo.add(this.raiz);          // gira, salta, se cae
    this.cuerpo = new THREE.Group(); this.raiz.add(this.cuerpo);       // se inclina sobre la cadera
    this.cabeza = new THREE.Group(); this.cuerpo.add(this.cabeza);
    this.piezas = {};

    // el cuerpo, con la ropa del dibujo proyectada por delante y por detrás
    const S = esqueleto(A, {});
    this.ta = S.ta * this.k; this.tb = S.tb * this.k; this.rz = this.ta * PLANO;
    const formas = FORMAS[tunica ? 'tunica' : 'tubo'];
    for (const atras of [0, 1]) {
      const L = lienzo(384, 512);
      L.g.setTransform(L.c.width / (2 * S.ta), 0, 0, L.c.height / (2 * S.tb), L.c.width / 2, L.c.height / 2);
      dibujarRopa(L.g, A, !!atras);
      L.g.getImageData(0, 0, 1, 1);
      this._malla(atras ? 'espalda' : 'torso', formas[atras], matPersonaje('#ffffff', { mapa: L.tx }), this.cuerpo, true);
    }
    // brazos y piernas: palos del color de la tinta, como en el dibujo (no llevan línea). Las manos (con dedos y un gesto por
    // pose) y el calzado, sí
    const calzado = geoCalzado(A.calzado), colorSuela = A.colorSuela || (A.calzado === 'deportiva' ? '#f4f1ea' : '#2a2230');
    for (const s of ['i', 'd']) {
      for (const n of ['brazo', 'ante']) this._malla(n + s, G.palo, matPersonaje(A.brazos), this.cuerpo);
      this._malla('codo' + s, G.esfera, matPersonaje(A.brazos), this.cuerpo);
      this._malla('mano' + s, geoMano('relajada', 1), matPersonaje(A.manos || A.piel), this.cuerpo, 'fina');
      if (!tunica) { for (const n of ['muslo', 'pierna']) this._malla(n + s, G.palo, matPersonaje(A.piernas), this.raiz); this._malla('rodilla' + s, G.esfera, matPersonaje(A.piernas), this.raiz); }
      const pie = this.piezas['pie' + s] = new THREE.Group(); this.raiz.add(pie);
      for (const [n, geo] of Object.entries(calzado)) this._malla(`pie${s}-${n}`, geo, matPersonaje({ piel: A.piel, color: A.colorCalzado, suela: colorSuela }[n]), pie, 'fina');
    }
    // la cabeza: la cara delante, la piel detrás
    this.cara = lienzo(420, 396);
    this._malla('cara', FORMAS.cabeza[0], matPersonaje('#ffffff', { mapa: this.cara.tx }), this.cabeza, true);
    this._malla('nuca', FORMAS.cabeza[1], matPersonaje(A.piel), this.cabeza, true);
    this._pelo(); this._sombrero();
    const ra = M.CA * this.k, rb = M.CB * this.k;
    for (const m of this.cabeza.children) {
      const f = m.userData.forma || [1, 1, HONDO, 0, 0, 0], inc = m.userData.inclina || [0, 0, 0];
      m.scale.set(f[0] * ra, f[1] * rb, f[2] * ra); m.position.set(f[3] * ra, f[4] * rb, f[5] * ra); m.rotation.set(...inc);
    }
    // el objeto de la mano: una lámina con el dibujo entero, con la mano en su origen
    this.objeto = null;
    // sombra de contacto, como el 2D
    this.contacto = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-PI / 2), matContacto());
    this.contacto.layers.set(CAPA.SIN_TINTA); this.contacto.renderOrder = 2;
    this.grupo.add(this.contacto);
  }

  _malla(nombre, geo, mat, padre, linea = false) {
    const m = new THREE.Mesh(geo, mat);
    m.castShadow = m.receiveShadow = true; m.layers.set(CAPA.SIN_TINTA); m.name = nombre;
    if (linea) { const l = new THREE.Mesh(geo, linea === 'fina' ? this.matTintaFina : this.matTinta); l.layers.set(CAPA.SIN_TINTA); m.add(l); }
    padre.add(m); this.piezas[nombre] = m;
    return m;
  }

  /** Una pieza de la cabeza: forma = [sx, sy, sz, x, y, z] en radios de la cabeza. */
  _enCabeza(nombre, geo, color, forma, inclina) {
    const m = this._malla(nombre, geo, matPersonaje(color), this.cabeza, true);
    m.userData.forma = forma; m.userData.inclina = inclina;
  }

  _pelo() {
    const A = this.aspecto, p = A.pelo, c = A.colorPelo, P = (n, g, f, i) => this._enCabeza(n, g, c, f, i);
    // (la barba corta y la perilla ya van en la cara; la larga cuelga)
    if (A.barba === 'larga') this._enCabeza('barba', G.esfera, A.colorBarba, [0.7, 0.95, 0.36, 0, -1.2, 0.27])   /* por detrás de la boca: sale bajo la barbilla */;
    if (!p || p === 'calvo') return;
    P('pelo', G.casquete, [1.08, 1.08, 1.04, 0, 0.0, -0.03], [-0.42, 0, 0]);       // más por detrás: la frente se ve
    if (p === 'largo') P('melena', G.esfera, [1.06, 1.25, 0.62, 0, -0.42, -0.55]);
    else P('cogote', G.esfera, [0.98, 0.8, 0.62, 0, 0.02, -0.45]);
    if (p === 'coleta') { P('lazo', G.esfera, [0.26, 0.26, 0.26, 0, 0.42, -1.08]); P('coleta', G.esfera, [0.36, 0.78, 0.38, 0, -0.12, -1.42], [0.45, 0, 0]); }
    if (p === 'mono') P('mono', G.esfera, [0.42, 0.42, 0.42, 0, 1.24, -0.3]);
    if (p === 'rizado') for (let i = 0; i < 9; i++) { const a = (i / 9) * PI * 2; P('rizo' + i, G.esfera, [0.42, 0.42, 0.42, Math.sin(a) * 0.78, 0.72 - 0.12 * Math.cos(a), Math.cos(a) * 0.62 - 0.12]); }
    if (p === 'tupe') P('tupe', G.esfera, [0.66, 0.36, 0.42, 0.1, 1.0, 0.42], [0.35, 0, -0.15]);
    if (p === 'flequillo') P('flequillo', G.esfera, [0.9, 0.34, 0.4, 0, 0.66, 0.6], [0.45, 0, 0]);
    if (p === 'pincho') for (let i = 0; i < 7; i++) { const a = (i - 3) * 0.36; P('pincho' + i, G.cono, [0.24, 0.62, 0.24, Math.sin(a) * 0.95, Math.cos(a) * 1.12, i % 2 ? 0.12 : -0.18], [0, 0, -a]); }
  }

  _sombrero() {
    const A = this.aspecto, s = A.sombrero;
    if (!s) return;
    const c = A.colorSombrero, c2 = A.colorSombrero2, P = (n, g, col, f, i) => this._enCabeza('s-' + n, g, col, f, i);
    const banda = (y, alto, r = 1.0) => P('banda', G.cil, c2, [r, alto, r, 0, y, 0]);
    switch (s) {
      case 'chistera': P('ala', G.cil, c, [1.25, 0.1, 1.2, 0, 0.58, 0]); P('copa', G.cil, c, [0.8, 1.25, 0.78, 0, 1.22, 0]); banda(0.76, 0.24, 0.83); break;
      case 'sombrero': P('ala', G.cil, c, [1.6, 0.1, 1.5, 0, 0.55, 0]); P('copa', G.esfera, c, [0.88, 0.78, 0.86, 0, 0.7, 0]); banda(0.7, 0.2, 0.92); break;
      case 'corona':
        P('aro', CORONA, c, [0.86, 1, 0.84, 0, 0.6, 0]); this.piezas['s-aro'].material = matPersonaje(c, { dosCaras: true });
        for (const a of [-1.8, -0.9, 0, 0.9, 1.8]) P('joya' + a, G.esfera, c2, [0.11, 0.11, 0.06, Math.sin(a) * 0.86, 0.8, Math.cos(a) * 0.84], [0, a, 0]);
        break;
      case 'gorra': case 'policia': case 'casco_obra':
        P('copa', G.casquete, c, [1.12, s === 'policia' ? 0.95 : 1.02, 1.1, 0, 0.26, 0]); P('visera', G.cil, c2, [0.92, 0.12, 0.8, 0, 0.36, 0.78], [0.1, 0, 0]);
        if (s === 'policia') P('placa', G.esfera, '#f2c230', [0.14, 0.16, 0.06, 0, 0.72, 0.98]); break;
      case 'visera': P('cinta', G.cil, c, [1.06, 0.24, 1.0, 0, 0.42, 0]); P('visera', G.cil, c, [0.8, 0.07, 0.74, 0, 0.36, 0.86], [0.12, 0, 0]); break;
      case 'casco': P('copa', G.casquete, c, [1.14, 1.14, 1.12, 0, 0.18, 0]); P('borde', G.cil, c2, [1.2, 0.14, 1.16, 0, 0.24, 0]); break;
      case 'yelmo': P('copa', G.casquete, c, [1.16, 1.2, 1.14, 0, 0.1, 0]); P('borde', G.cil, c, [1.2, 0.16, 1.16, 0, 0.18, 0]); P('cresta', G.esfera, c2, [0.12, 0.5, 0.95, 0, 1.22, -0.1]); break;
      case 'gorro': P('copa', G.cono, c, [1.0, 1.3, 0.96, 0, 1.08, 0]); banda(0.46, 0.3, 1.08); P('pompon', G.esfera, c2, [0.24, 0.24, 0.24, 0, 1.78, 0]); break;
      case 'cocinero': P('banda', G.cil, c, [0.9, 0.6, 0.88, 0, 0.86, 0]); P('nube', G.esfera, c, [1.15, 0.55, 1.1, 0, 1.45, 0]); break;
      case 'capucha': P('copa', G.casquete, c, [1.24, 1.28, 1.2, 0, 0.0, -0.08], [-0.55, 0, 0]); P('caida', G.esfera, c, [1.18, 1.1, 0.75, 0, -0.18, -0.55]); break;
      case 'turbante': P('copa', G.esfera, c, [1.16, 0.62, 1.12, 0, 0.72, 0]); P('joya', G.esfera, c2, [0.15, 0.18, 0.1, 0, 0.72, 1.12]); break;
      case 'cinta': P('cinta', G.cil, c, [1.04, 0.2, 0.98, 0, 0.42, 0]); break;
      case 'boina': P('copa', G.esfera, c, [1.2, 0.36, 1.12, 0.14, 0.86, 0], [0, 0, -0.16]); break;
      case 'birrete': P('copa', G.cil, c, [0.92, 0.42, 0.9, 0, 0.74, 0]); P('tabla', G.caja, c, [2.3, 0.08, 2.1, 0, 0.99, 0], [0, 0.35, 0]); P('borla', G.esfera, c2, [0.1, 0.22, 0.1, 0.98, 0.78, 0.5]); break;
      case 'bonete': P('copa', G.cil, c, [0.92, 0.7, 0.9, 0, 0.92, 0]); banda(0.62, 0.16, 0.96); break;
      case 'auriculares': P('arco', G.toro, c, [1.08, 1.08, 1.0, 0, 0.02, 0]); for (const l of [-1, 1]) P('oido' + l, G.cil, c2, [0.36, 0.26, 0.36, l * 1.08, 0, 0], [0, 0, PI / 2]); break;
      default: P('copa', G.casquete, c, [1.12, 1.02, 1.1, 0, 0.24, 0]);
    }
  }

  parpadeo(t) {
    const p = this.parpadeos; let lo = 0, hi = p.length - 1;
    while (lo < hi) { const m = (lo + hi + 1) >> 1; if (p[m] <= t) lo = m; else hi = m - 1; }
    const k = (t - p[lo]) / 0.134;
    return k >= 0 && k < 1 ? (k > 0.2 && k < 0.8 ? 1 : 0.5) : 0;
  }

  /** Pone un palo (eje Y) entre dos puntos. */
  _entre(m, A, B, radio) {
    _a.subVectors(B, A); const largo = Math.max(1e-4, _a.length());
    m.position.addVectors(A, B).multiplyScalar(0.5);
    m.quaternion.setFromUnitVectors(_y, _a.normalize());
    m.scale.set(radio, largo, radio);
  }

  /** Repinta un lienzo solo si cambia su clave (y lo vuelve a subir en el fotograma siguiente, como las tarjetas). */
  _repinta(L, clave, pinta) {
    if (L.clave !== clave) {
      L.g.setTransform(1, 0, 0, 1, 0, 0); L.g.clearRect(0, 0, L.c.width, L.c.height);
      pinta(L.g); L.g.getImageData(0, 0, 1, 1);
      L.clave = clave; L.tx.needsUpdate = true; L.resube = 1;
    } else if (L.resube) { L.resube = 0; L.tx.needsUpdate = true; }
  }

  _pintaCara(e) {
    // centrada (mira[0] = -0,44 lleva los rasgos al medio): el tres cuartos ya lo da el giro de la cabeza
    const d = { expresion: e.expresion, boca: red(e.boca, 20), ...labiosDe(e), parpadeo: e.parpadeo, mira: [-0.44, red(e.cara?.[1] ?? 0, 20)], pose: 'abajo',
      t: CON_TIEMPO.has(e.expresion) ? Math.floor(e.t * 15 + 1e-4) / 15 : 0 };
    this._repinta(this.cara, JSON.stringify(d), (g) => {
      const A = this.aspecto, S = esqueleto(A, d), W = this.cara.c.width, H = this.cara.c.height;
      const sx = W / (2 * M.CA * CARA), sy = H / (2 * M.CB * CARA);
      g.fillStyle = A.piel; g.fillRect(0, 0, W, H);
      g.setTransform(sx, 0, 0, sy, W / 2, H / 2); g.rotate(-S.cab.rot); g.translate(-S.cab.x, -S.cab.y);
      dibujarPersonaje(g, { ...A, sombrero: null, pelo: null, barba: A.barba === 'larga' ? 'corta' : A.barba }, d);
    });
  }

  _pintaObjeto(e, mano, dir, camara) {
    const info = objetoInfo(e.objeto);
    if (this.objeto) this.objeto.malla.visible = !!info;
    if (!info) return;
    const X = 450, Y = 640, E = 0.6, W = LIENZO.ancho * this.k, H = LIENZO.alto * this.k;
    if (!this.objeto) {
      const L = lienzo(LIENZO.ancho * E, LIENZO.alto * E), geo = new THREE.PlaneGeometry(W, H);
      geo.translate((LIENZO.ancho / 2 - X) * this.k, (Y - LIENZO.alto / 2) * this.k, 0);
      const malla = new THREE.Mesh(geo, matPersonaje('#ffffff', { mapa: L.tx, alfa: 0.5, dosCaras: true }));
      malla.layers.set(CAPA.SIN_TINTA); malla.castShadow = true; malla.receiveShadow = false;
      this.objeto = { L, malla }; this.raiz.add(malla);
    }
    const { L, malla } = this.objeto, t = OBJ_CON_TIEMPO.has(info.nombre) ? Math.floor(e.t * 15 + 1e-4) / 15 : 0, abierto = e.pose !== 'teclear';
    this._repinta(L, JSON.stringify([info.nombre, e.colorObjeto, t, abierto]), (g) => {
      g.setTransform(E, 0, 0, E, 0, 0);
      dibujarObjeto(g, this.aspecto, info.nombre, { x: X, y: Y, colorObjeto: e.colorObjeto, t, abierto });
    });
    // en la mano, mirando a la cámara; lo largo que no es firme (espada, martillo) sigue un poco al brazo
    malla.position.copy(this.raiz.worldToLocal(mano.clone()));
    this.raiz.getWorldQuaternion(_q).invert();
    malla.quaternion.copy(_q).multiply(camara.quaternion);
    if (info.tipo === 'largo' && !info.firme) {
      const der = V(1, 0, 0).applyQuaternion(camara.quaternion), lado = dir.dot(der), arriba = dir.y;
      malla.rotateZ(-limita(Math.atan2(lado, Math.max(0.35, arriba + 0.9)), -1.2, 1.2));
    }
    // lo que se empuña pasa por dentro del puño (los dedos lo tapan); lo que se enseña, un poco por delante
    if (info.tipo === 'plano') malla.position.add(V(0, 0, M.R_MANO * 1.3 * this.k).applyQuaternion(malla.quaternion));
  }

  /** Los dos brazos de una pose, en el marco del cuerpo: [{ H, C, N, bal }] (hombro, codo, mano). */
  _brazos(S, yCad) {
    const k = this.k, ta = this.ta, rz = this.rz, rm = M.R_MANO * k, ra = M.CA * k, rb = M.CB * k;
    const alto = (y) => (M.SUELO - y) * k - yCad;
    const yCab = alto(S.cab.y);
    return S.brazos.map((b, i) => {
      const s = i ? 1 : -1, H = V(s * ta * 0.88, alto(b.hy), 0), cx = (b.cx - b.hx) * k, nx = (b.mx - b.hx) * k;
      let C, N;
      if (b.abs) {                                           // hacia donde mira: lo que en el dibujo va a la derecha, aquí adelante
        C = V(s * ta * 1.05, alto(b.cy), rz * 0.35 + cx); N = V(s * ta * 0.6, alto(b.my), rz * 0.6 + nx);
      } else {
        C = V(H.x + cx, alto(b.cy), 0); N = V(H.x + nx, alto(b.my), 0);
        const frente = (x) => rz * Math.sqrt(Math.max(0, 1 - (x / ta) ** 2));
        if (b.capa === 2) {                                  // delante del cuerpo: el antebrazo lo rodea, no lo atraviesa
          C.x = s * Math.max(Math.abs(C.x), ta * 1.06); C.z = rz * 0.85; N.z = Math.max(rz * 0.9, frente(N.x)) + rm * (i ? 2.6 : 1.3);
        } else if (b.capa === 3) {                           // ante la cara (o al lado de la cabeza)
          const q = (N.x / ra) ** 2 + ((N.y - yCab) / rb) ** 2;
          C.x = s * Math.max(Math.abs(C.x), ta * 1.06); C.z = rz * 0.9; N.z = ra * HONDO * Math.sqrt(Math.max(0, 1 - q)) + rm * 1.4;
          if (N.y < yCab - 0.7 * rb && Math.abs(N.x) < ta) N.z = Math.max(N.z, rz + rm * 1.6);      // en la barbilla: por delante del pecho
        } else if (b.capa === 0) { C.z = -rz * 0.7; N.z = -rz - rm * 1.3; } else { C.z = 0.02 * this.altura; N.z = 0.05 * this.altura; }
      }
      return { H, C, N, bal: b.bal, capa: b.capa };
    });
  }

  /** Coloca el actor para el estado `e` (evaluarActor). `e.yaw`: hacia dónde mira en el mundo (radianes; 0 = +Z). */
  actualizar(e, camara) {
    this.grupo.visible = e.visible !== false;
    if (!this.grupo.visible) return;
    const A = this.aspecto, k = this.k, P = this.piezas, alt = this.altura, esc = e.escala ?? 1, tunica = A.cuerpo === 'tunica';
    const [x, y, z] = e.pos;
    this.grosor.value = M.G * 0.62 * k * esc; this.grosorFino.value = M.G * 0.24 * k * esc;
    this.raiz.position.set(x, y + e.salto, z);
    this.raiz.rotation.set(0, e.yaw ?? 0, 0); this.raiz.rotateZ(e.rotZ || 0);
    this.raiz.scale.set(esc * e.estiraX, esc * e.estiraY, esc * e.estiraX);

    // piernas: cadera, rodilla y tobillo; al andar, un pie delante del otro y la rodilla hacia delante
    const anda = e.anda || 0, fase = (e.paso || 0) * PI * 2, ag = e.agachado || 0;
    const Lp = 1.31 * M.CH * A.talla * k, yCad = Lp + 0.09 * M.CH * A.talla * k, baja = tunica ? 0 : ag * 0.45 * Lp;
    for (let i = 0; i < 2; i++) {
      const s = i ? 1 : -1, l = i ? 'd' : 'i', f = fase + (i ? PI : 0);
      const avance = Math.cos(f) * anda, alza = Math.max(0, -Math.sin(f)) * anda;
      const cad = V(s * 0.05 * alt * Math.min(A.ancho, 1.25), yCad - baja, 0);
      const tob = V(s * mezcla(0.075 + 0.03 * ag, 0.045, anda) * alt, 0.025 * alt + alza * 0.14 * Lp, avance * (tunica ? 0.12 : 0.36) * Lp);
      if (!tunica) {
        const L = (yCad - 0.025 * alt) * 1.01, d = Math.min(L, cad.distanceTo(tob)), h = Math.sqrt(Math.max(0, L * L / 4 - d * d / 4));
        const rod = cad.clone().add(tob).multiplyScalar(0.5).add(V(s * 0.25 * h * ag, 0, h)), g = M.G_PIERNA * 0.5 * k;
        this._entre(P['muslo' + l], cad, rod, g); this._entre(P['pierna' + l], rod, tob, g);
        P['rodilla' + l].position.copy(rod); P['rodilla' + l].scale.setScalar(g);
      }
      const pie = P['pie' + l];
      const u = 0.0265 * alt;                                // la suela (y = -1) pisa el suelo
      pie.position.copy(tob).add(V(0, u - 0.025 * alt, tunica ? 0.35 * this.rz : 0));
      pie.scale.set(s * u, u, u); pie.rotation.set(0.6 * alza, s * 0.28 * (1 - anda), 0);
    }

    // el cuerpo, inclinado sobre la cadera (la túnica, menos, y al agacharse se achata)
    this.cuerpo.position.set(0, yCad - baja, 0);
    this.cuerpo.rotation.set(((e.inclinacion || 0) + 3 * anda) * RAD * (tunica ? 0.5 : 1), 0, 0);
    this.cuerpo.scale.set(1, 1, 1);
    if (tunica && ag) { this.cuerpo.scale.set(1 + 0.08 * ag, 1 - 0.3 * ag, 1 + 0.08 * ag); this.cuerpo.position.y = yCad * (1 - 0.3 * ag); }
    const estado = { pose: e.pose, t: e.t, objeto: e.objeto, mano: e.mano, expresion: e.expresion };
    const S = esqueleto(A, estado);
    for (const n of ['torso', 'espalda']) { P[n].position.set(0, (M.SUELO - S.tcy) * k - yCad, 0); P[n].scale.set(this.ta, this.tb, this.rz); }

    // brazos; al cambiar de pose se va de los puntos de una a los de la otra
    const B = this._brazos(S, yCad), B0 = e.poseDe && e.poseK < 1 ? this._brazos(esqueleto(A, { ...estado, pose: e.poseDe }), yCad) : null;
    const g = M.G_BRAZO * 0.5 * k;
    B.forEach((b, i) => {
      const l = i ? 'd' : 'i';
      let bal = b.bal;
      if (B0) { b.C.lerpVectors(B0[i].C, b.C, e.poseK); b.N.lerpVectors(B0[i].N, b.N, e.poseK); bal = mezcla(B0[i].bal, bal, e.poseK); }
      if (anda && bal) {                                     // los que cuelgan van y vienen, al revés que la pierna de su lado
        const giro = 0.5 * Math.cos(fase + (i ? PI : 0)) * anda * bal;
        for (const p of [b.C, b.N]) p.sub(b.H).applyAxisAngle(_ejeX, giro).add(b.H);
      }
      // la mano: el punto del dibujo es su palma; la muñeca queda antes, y ahí acaba el antebrazo
      const s = i ? 1 : -1, um = M.R_MANO * 1.12 * k, dir = b.N.clone().sub(b.C).normalize(), lleva = !!e.objeto && (e.mano === 'izq') === (i === 0);
      const m = P['mano' + l], q = mano(e.pose, { s, dir, cuelga: b.bal > 0, apoya: e.pose === 'pensar' && b.capa === 2, objeto: lleva }, m.quaternion);
      if (B0) {                                              // de un gesto a otro: gira, y cambia de forma a mitad de camino
        const q0 = new THREE.Quaternion(), m0 = mano(e.poseDe, { s, dir, cuelga: B0[i].bal > 0, apoya: e.poseDe === 'pensar' && B0[i].capa === 2, objeto: lleva }, q0);
        m.quaternion.slerpQuaternions(q0, m.quaternion.clone(), e.poseK);
        if (e.poseK < 0.5) Object.assign(q, m0);
      }
      const geo = geoMano(q.gesto, q.lado);
      if (m.geometry !== geo) { m.geometry = geo; m.children[0].geometry = geo; }
      const mu = b.N.clone().sub(V(0, 0.95 * um, 0).applyQuaternion(m.quaternion));
      m.position.copy(mu); m.scale.setScalar(um);
      this._entre(P['brazo' + l], b.H, b.C, g); this._entre(P['ante' + l], b.C, mu, g);
      P['codo' + l].position.copy(b.C); P['codo' + l].scale.setScalar(g);
    });

    // la cabeza, que ladea lo que diga la expresión y compensa a medias la inclinación
    this.cabeza.position.set(0, (M.SUELO - S.cab.y) * k - yCad, 0);
    this.cabeza.rotation.set(-0.5 * this.cuerpo.rotation.x + (e.cara?.[1] ?? 0) * -0.2, 0, -(S.cab.rot || 0));
    this._pintaCara(e);

    const cs = (1 - limita(e.salto / 1.2, 0, 0.6)) * esc * (alt / 1.7);
    this.contacto.position.set(x, y + 0.025, z); this.contacto.scale.set(0.85 * cs, 1, 0.65 * cs);
    this.grupo.updateMatrixWorld(true);
    const i = e.mano === 'izq' ? 0 : 1, b = B[i];
    this._pintaObjeto(e, this.cuerpo.localToWorld(b.N.clone()), b.N.clone().sub(b.C).normalize().transformDirection(this.cuerpo.matrixWorld), camara);
    if (this.objeto) this.objeto.malla.updateMatrixWorld(true);
  }

  /** Posición en el mundo de un punto del personaje: 'cabeza', 'ojos', 'coronilla', 'tope', 'boca', 'pecho', 'manoIzq', 'manoDer', 'pies'. */
  ancla(nombre, destino = V()) {
    const ra = M.CA * this.k, rb = M.CB * this.k, alto = this.aspecto.sombrero ? 1.7 : this.aspecto.pelo ? 1.25 : 1.05;
    const enCab = { cabeza: [0, 0, 0], ojos: [0, 0, 0.92 * ra], boca: [0, -0.45 * rb, 0.85 * ra], coronilla: [0, rb, 0], tope: [0, alto * rb, 0] }[nombre];
    if (enCab) return this.cabeza.localToWorld(destino.set(...enCab));
    if (nombre === 'manoIzq') return this.piezas.manoi.getWorldPosition(destino);
    if (nombre === 'manoDer') return this.piezas.manod.getWorldPosition(destino);
    if (nombre === 'pecho') return this.cuerpo.localToWorld(destino.set(0, this.piezas.torso.position.y + 0.2 * this.tb, this.rz));
    if (nombre === 'pies') return this.raiz.getWorldPosition(destino);
    return this.cabeza.getWorldPosition(destino);
  }
}
