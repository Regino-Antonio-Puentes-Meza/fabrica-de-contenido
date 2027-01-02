// El decorado blando (decorado.js): el material del mundo en «fieltro» y en «liso», y las formas con las que se hacen sus piezas (cajas de canto
// redondo, bultos de una pieza, hojas y tejas acolchadas, puntadas). La fibra es la misma textura de los muñecos (fieltro.js), así que
// decorado y personajes son de la misma tela; la luz es la del mundo (matMundo), no la de los personajes, para que la hora del día siga igual.
import * as THREE from './tres.js';
import { UNI } from './materiales.js';
import { fibra } from './fieltro.js';
import { decorado } from './decorado.js';

const FIRMA = 'const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in LambertMaterial material, inout ReflectedLight reflectedLight';
const FIRMA_I = 'const in vec3 irradiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in LambertMaterial material, inout ReflectedLight reflectedLight';
const PARS = /* glsl */ `
varying vec3 vViewPosition; varying vec3 vEmite; varying vec3 vRep; varying vec3 vNRep;
uniform float uPelusa; uniform sampler2D tFibra; float gPel = 0.6;
struct LambertMaterial { vec3 diffuseColor; float specularStrength; };
vec3 cargado( vec3 c ) { return c * ( 0.70 + 0.42 * c / max( max( c.r, max( c.g, c.b ) ), 0.05 ) ); }      // en la penumbra el color se carga, no se ensucia
void RE_Direct_Lambert( ${FIRMA} ) {
  float nl = dot( geometryNormal, directLight.direction ), k = smoothstep( -0.38, 1.0, nl );
  vec3 c = material.diffuseColor;
  reflectedLight.directDiffuse += directLight.color * 1.12 * k * mix( cargado( c ), c, smoothstep( 0.0, 0.6, nl ) );
  float borde = pow( 1.0 - saturate( dot( geometryNormal, geometryViewDir ) ), 2.8 );
  reflectedLight.directDiffuse += directLight.color * uPelusa * borde * ( 0.35 + 0.65 * gPel ) * smoothstep( -0.4, 0.5, nl ) * mix( c, vec3( 1.0 ), 0.22 );
}
void RE_IndirectDiffuse_Lambert( ${FIRMA_I} ) {
  vec3 irr = mix( vec3( dot( irradiance, vec3( 0.3333 ) ) ), irradiance, 0.72 ), c = material.diffuseColor;
  float borde = pow( 1.0 - saturate( dot( geometryNormal, geometryViewDir ) ), 2.8 );
  reflectedLight.indirectDiffuse += irr * ( mix( c, cargado( c ), 0.5 ) * 1.04 + uPelusa * borde * 0.30 * mix( c, vec3( 1.0 ), 0.3 ) );
}
#define RE_Direct RE_Direct_Lambert
#define RE_IndirectDiffuse RE_IndirectDiffuse_Lambert
vec3 gW, gX, gY, gZ;
void lee( float e ) { vec3 w = pow( abs( normalize( vNRep ) ), vec3( 5.0 ) ); gW = w / ( w.x + w.y + w.z ); gX = texture2D( tFibra, vRep.zy * e ).rgb; gY = texture2D( tFibra, vRep.xz * e + 0.37 ).rgb; gZ = texture2D( tFibra, vRep.xy * e + 0.71 ).rgb; }
vec3 inclina() { vec3 a = gX * 2.0 - 1.0, b = gY * 2.0 - 1.0, c = gZ * 2.0 - 1.0; return vec3( 0.0, a.y, a.x ) * gW.x + vec3( b.x, 0.0, b.y ) * gW.y + vec3( c.x, c.y, 0.0 ) * gW.z; }
float clara() { return dot( vec3( gX.b, gY.b, gZ.b ), gW ); }
`;
// dos tamaños de fibra: la grande es la que se ve en una casa a diez metros; la fina, en lo que está al lado de un personaje
const TELA = /* glsl */ `
  lee( 0.62 ); float gr = clara(); vec3 inGr = inclina();
  lee( 3.1 ); float fi = clara(); vec3 inFi = inclina(); gPel = smoothstep( 0.3, 0.8, fi );
  diffuseColor.rgb *= ( 0.74 + 0.52 * fi ) * ( 0.80 + 0.40 * gr );
  diffuseColor.rgb = mix( diffuseColor.rgb, diffuseColor.rgb * 1.24 + 0.02, smoothstep( 0.58, 0.90, fi ) );`;
const TOPE = `vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse; float picoT = max( outgoingLight.r, max( outgoingLight.g, outgoingLight.b ) );
  if ( picoT > 1.0 ) outgoingLight *= ( 1.0 + 0.2 * ( 1.0 - exp( -( picoT - 1.0 ) * 2.0 ) ) ) / picoT; outgoingLight += totalEmissiveRadiance;`;
const cambia = (t, a, b) => { if (!t.includes(a)) throw new Error('telas.js: el shader de three ha cambiado; falta ' + a); return t.replace(a, b); };

const CACHE = new Map();
/** El material del mundo en el decorado de ahora. Las mismas opciones que matMundo, menos las pantallas y el cristal, que siguen siendo los suyos. */
export function matTela({ mapa = null, alfa = 0 } = {}) {
  const tela = decorado() === 'fieltro', k = [tela ? 'fieltro' : 'liso', mapa ? mapa.uuid : '-', alfa].join('|');
  if (CACHE.has(k)) return CACHE.get(k);
  const m = new THREE.MeshLambertMaterial({ vertexColors: true, map: mapa });
  if (alfa) { m.alphaTest = alfa; m.alphaToCoverage = true; }
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, { uPelusa: { value: tela ? 0.75 : 0.22 }, tFibra: { value: fibra() } });
    sh.vertexShader = cambia(cambia(sh.vertexShader, '#include <common>', '#include <common>\nattribute vec3 emite; varying vec3 vEmite; varying vec3 vRep; varying vec3 vNRep;'), '#include <begin_vertex>', '#include <begin_vertex>\nvEmite = emite; vRep = position; vNRep = normal;');
    let f = cambia(sh.fragmentShader, '#include <lights_lambert_pars_fragment>', PARS);
    f = cambia(f, '#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += vEmite;');
    if (tela) f = cambia(cambia(f, '#include <color_fragment>', '#include <color_fragment>\n' + TELA), '#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal = normalize( normal + ( viewMatrix * vec4( inFi * 0.34 + inGr * 0.26, 0.0 ) ).xyz );');
    sh.fragmentShader = cambia(f, 'vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + totalEmissiveRadiance;', TOPE);
  };
  m.customProgramCacheKey = () => 'decorado-' + (tela ? 'fieltro' : 'liso') + '-1';
  CACHE.set(k, m); return m;
}

// ---------------------------------------------------------------------------------------------------------------------
// Formas. Todas devuelven geometrías con position, normal y uv; `sombra` (opcional) multiplica el color de cada punto.
// ---------------------------------------------------------------------------------------------------------------------
function geometria(pos, nor, uv, idx, sombra) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  if (sombra) g.setAttribute('sombra', new THREE.Float32BufferAttribute(sombra, 1));
  g.setIndex(idx); return g;
}

/** Una caja de canto redondo, centrada. Las caras van en el orden y con las uv de BoxGeometry, así las texturas en metros caen igual. */
export function cajaBlanda(w, h, d, radio) {
  const H = [w / 2, h / 2, d / 2], r = Math.min(radio ?? 0.14 * Math.min(w, h, d) + 0.012, 0.09, 0.48 * Math.min(w, h, d));
  const fino = Math.min(w, h, d) > 0.3, cortes = (a) => (fino ? [-a, -a + r * 0.586, -a + r, a - r, a - r * 0.586, a] : [-a, -a + r, a - r, a]);
  const pos = [], nor = [], uv = [], idx = [];
  // u, v, w: los ejes de cada cara y hacia dónde van (como BoxGeometry)
  for (const [u, v, q, su, sv, sq] of [[2, 1, 0, -1, -1, 1], [2, 1, 0, 1, -1, -1], [0, 2, 1, 1, 1, 1], [0, 2, 1, 1, -1, -1], [0, 1, 2, 1, -1, 1], [0, 1, 2, -1, -1, -1]]) {
    const U = cortes(H[u]), V = cortes(H[v]), n0 = pos.length / 3;
    for (const b of V) for (const a of U) {
      const p = [0, 0, 0]; p[u] = a * su; p[v] = b * sv; p[q] = H[q] * sq;
      const c = p.map((x, i) => Math.max(-(H[i] - r), Math.min(H[i] - r, x))), n = p.map((x, i) => x - c[i]), l = Math.hypot(...n) || 1;
      for (let i = 0; i < 3; i++) { pos.push(c[i] + (n[i] / l) * r); nor.push(n[i] / l); }
      uv.push((a + H[u]) / (2 * H[u]), 1 - (b + H[v]) / (2 * H[v]));
    }
    for (let j = 0; j < V.length - 1; j++) for (let i = 0; i < U.length - 1; i++) { const a = n0 + j * U.length + i, b = a + U.length; idx.push(a, b, a + 1, b, b + 1, a + 1); }
  }
  return geometria(pos, nor, uv, idx);
}

/** Un bulto de una pieza: varias bolas `[x, y, z, radio]` fundidas en una sola superficie suave, vista desde `centro` (todas tienen que
 *  verse desde ahí). Devuelve { en(dir) → { p, n }, geo(detalle) }. */
export function bulto(bolas, centro = [0, 0, 0], prieto = 2.6) {
  const campo = (x, y, z) => { let s = 0; for (const [a, b, c, r] of bolas) s += Math.exp(-prieto * (((x - a) ** 2 + (y - b) ** 2 + (z - c) ** 2) / (r * r) - 1)); return s - 1; };
  const lejos = Math.max(...bolas.map(([a, b, c, r]) => Math.hypot(a - centro[0], b - centro[1], c - centro[2]) + r * 1.5));
  const en = (d) => {
    let lo = 0, hi = lejos; for (let i = 0; i < 15; i++) { const m = (lo + hi) / 2; if (campo(centro[0] + d[0] * m, centro[1] + d[1] * m, centro[2] + d[2] * m) > 0) lo = m; else hi = m; }
    const p = d.map((v, i) => centro[i] + v * lo), n = [0, 0, 0];
    for (const [a, b, c, r] of bolas) { const q = [p[0] - a, p[1] - b, p[2] - c], e = Math.exp(-prieto * ((q[0] ** 2 + q[1] ** 2 + q[2] ** 2) / (r * r) - 1)) / (r * r); for (let i = 0; i < 3; i++) n[i] += q[i] * e; }
    const l = Math.hypot(...n) || 1; return { p, n: n.map((v) => v / l) };
  };
  const ys = bolas.flatMap(([, b, , r]) => [b - r, b + r]), y0 = Math.min(...ys), alto = Math.max(...ys) - y0, sombra = (y) => 0.66 + 0.38 * Math.min(1, Math.max(0, (y - y0) / alto)) ** 0.8;
  const geo = (detalle = 9) => {
    const g = new THREE.IcosahedronGeometry(1, detalle), q = g.attributes.position, so = new Float32Array(q.count), visto = new Map();
    for (let i = 0; i < q.count; i++) {
      const d = [q.getX(i), q.getY(i), q.getZ(i)], k = d.map((v) => Math.round(v * 1e4)).join(); let s = visto.get(k); if (!s) visto.set(k, (s = en(d)));
      q.setXYZ(i, ...s.p); g.attributes.normal.setXYZ(i, ...s.n); so[i] = sombra(s.p[1]);
    }
    g.setAttribute('sombra', new THREE.BufferAttribute(so, 1)); return g;
  };
  return { en, geo, sombra, centro };
}

const cruz = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], uno = (a) => { const l = Math.hypot(...a) || 1; return a.map((v) => v / l); };
/** Hojas acolchadas, cosidas encima de un bulto: cada una sigue su superficie. `hojas`: [{ dir, largo, ancho, giro (radianes; 0 = la punta hacia abajo) }]. */
export function hojasEn(b, hojas, grueso = 0.05) {
  const pos = [], uv = [], idx = [], so = [], S = 7, U = 7;
  for (const { dir, largo, ancho, giro = 0 } of hojas) {
    const { p, n } = b.en(dir), abajo = [-n[0] * -n[1], -1 + n[1] * n[1], -n[2] * -n[1]].map((v, i) => (Math.abs(n[1]) > 0.96 ? [1, 0, 0][i] : v)), e0 = uno(abajo), l0 = cruz(n, e0), cg = Math.cos(giro), sg = Math.sin(giro);
    const e = e0.map((v, i) => v * cg + l0[i] * sg), l = cruz(n, e), n0 = pos.length / 3;
    for (let j = 0; j < S; j++) for (let i = 0; i < U; i++) {
      const s = j / (S - 1), u = (i / (U - 1)) * 2 - 1, an = (ancho / 2) * Math.sin(Math.PI * Math.min(1, 0.10 + 0.90 * s ** 0.85)) ** 0.75 * (j === S - 1 ? 0 : 1);
      const q = p.map((v, k) => v + e[k] * (s - 0.42) * largo + l[k] * u * an), d = uno(q.map((v, k) => v - b.centro[k])), t = b.en(d);
      const canto = Math.max(0, 1 - Math.abs(u) ** 3.2) ** 0.5 * Math.min(1, s * 5, (1 - s) * 5 + 0.02), nervio = 0.24 * Math.exp(-((u / 0.16) ** 2));
      const h = grueso * (canto * (1 - nervio) * (0.75 + 0.5 * s) - 0.16);
      pos.push(...t.p.map((v, k) => v + t.n[k] * h)); uv.push(u, s); so.push(b.sombra(t.p[1]) * (0.80 + 0.24 * canto - 0.10 * nervio));
    }
    for (let j = 0; j < S - 1; j++) for (let i = 0; i < U - 1; i++) { const a = n0 + j * U + i, c = a + U; idx.push(a, c, a + 1, c, c + 1, a + 1); }
  }
  const g = geometria(pos, new Array(pos.length).fill(0), uv, idx, so); g.computeVertexNormals(); return g;
}

/** Una lengüeta acolchada (una teja, un pétalo): nace en el origen, baja por −Y y mira a +Z. */
export function lengua(ancho, largo, grueso, recto = 0.55) {
  const pos = [], uv = [], idx = [], so = [], U = 7, filas = [[0, 1], [recto / 2, 1], ...[0, 18, 36, 54, 72, 90].map((g) => [recto + (1 - recto) * Math.sin(g * Math.PI / 180), Math.cos(g * Math.PI / 180)])], S = filas.length;      // la punta, repartida por ángulo: redonda con pocas filas
  for (let j = 0; j < S; j++) for (let i = 0; i < U; i++) {
    const s = filas[j][0], u = (i / (U - 1)) * 2 - 1, an = (ancho / 2) * Math.max(0, filas[j][1]);
    const canto = Math.max(0, 1 - u ** 6) ** 0.5 * (s > 0.9 ? Math.max(0, 1 - ((s - 0.9) / 0.1) ** 2) ** 0.5 : 1);
    pos.push(u * an, -s * largo, grueso * (canto * (0.55 + 0.45 * s))); uv.push(u, s); so.push(0.74 + 0.28 * Math.min(1, s * 1.5) * (0.7 + 0.3 * canto));
  }
  for (let j = 0; j < S - 1; j++) for (let i = 0; i < U - 1; i++) { const a = j * U + i, c = a + U; idx.push(a, c, a + 1, c, c + 1, a + 1); }
  const g = geometria(pos, new Array(pos.length).fill(0), uv, idx, so); g.computeVertexNormals(); return g;
}

/** Una tira que se curva (una brizna, un junco): `puntos`, su lomo; ancha en medio y de punta redonda; con cuerpo, se ve por los dos lados. */
export function tira(puntos, ancho, grueso, lado = [1, 0, 0]) {
  const c = new THREE.CatmullRomCurve3(puntos.map((p) => new THREE.Vector3(...p))), S = 9, K = 6, pos = [], nor = [], uv = [], idx = [], so = [], L = new THREE.Vector3(...lado);
  for (let j = 0; j < S; j++) {
    const s = j / (S - 1), p = c.getPoint(s), t = c.getTangent(s), x = L.clone().addScaledVector(t, -L.dot(t)).normalize(), z = x.clone().cross(t), k = s < 0.55 ? 0.72 + 0.28 * Math.sin((s / 0.55) * Math.PI * 0.5) : Math.sqrt(Math.max(0, 1 - ((s - 0.55) / 0.45) ** 2)) * 0.97 + 0.03;
    for (let i = 0; i <= K; i++) {
      const a = (i / K) * Math.PI * 2, n = x.clone().multiplyScalar(Math.cos(a) * grueso).addScaledVector(z, Math.sin(a) * ancho).normalize();
      pos.push(p.x + x.x * Math.cos(a) * ancho * k / 2 + z.x * Math.sin(a) * grueso * k / 2, p.y + x.y * Math.cos(a) * ancho * k / 2 + z.y * Math.sin(a) * grueso * k / 2, p.z + x.z * Math.cos(a) * ancho * k / 2 + z.z * Math.sin(a) * grueso * k / 2);
      nor.push(n.x, n.y, n.z); uv.push(i / K, s); so.push(0.62 + 0.42 * Math.min(1, s * 1.6));
    }
  }
  for (let j = 0; j < S - 1; j++) for (let i = 0; i < K; i++) { const a = j * (K + 1) + i, b = a + K + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); }
  return geometria(pos, nor, uv, idx, so);
}

/** Puntadas a lo largo de una línea de puntos: hilo que asoma y se esconde. `arriba`: hacia dónde mira la tela. Como mucho `tope`.
 *  `redondas`: cada una, un cordón de verdad (cuatro veces más puntos); para las que la cámara ve a un palmo, como las del suelo. */
export function puntadas(puntos, { paso = 0.15, largo = 0.085, grosor = 0.016, arriba = [0, 0, 1], tope = 900, redondas = false } = {}) {
  const pos = [], nor = [], uv = [], idx = [], N = new THREE.Vector3(...arriba), v = (p) => new THREE.Vector3(...p); let sobra = paso / 2, n = 0;
  for (let i = 1; i < puntos.length; i++) {
    const a = v(puntos[i - 1]), b = v(puntos[i]), L = a.distanceTo(b); if (L < 1e-6) continue;
    const d = b.clone().sub(a).divideScalar(L), l = N.clone().cross(d).normalize(); let s = sobra;
    for (; s < L && n < tope; s += paso, n++) {
      const c = a.clone().addScaledVector(d, s), k = pos.length / 3;
      if (redondas) {
        // a lo largo, la mitad del cordón y sus dos medias bolas; a lo ancho, media vuelta, que la otra mitad está dentro de la tela
        const R = grosor / 2, m = Math.max(0, largo / 2 - R), A = [[-m, -90], [-m, -55], [-m, -20], [m, 20], [m, 55], [m, 90]], B = 6;
        for (const [x, g] of A) for (let j = 0; j <= B; j++) {
          const f = (g * Math.PI) / 180, w = (j / B) * Math.PI, v1 = d.clone().multiplyScalar(Math.sin(f)).addScaledVector(l, -Math.cos(w) * Math.cos(f)).addScaledVector(N, Math.sin(w) * Math.cos(f));
          const q = c.clone().addScaledVector(d, x).addScaledVector(v1, R); pos.push(q.x, q.y, q.z); nor.push(v1.x, v1.y, v1.z); uv.push(0, 0);
        }
        for (let i2 = 0; i2 < A.length - 1; i2++) for (let j = 0; j < B; j++) { const e = k + i2 * (B + 1) + j, g = e + B + 1; idx.push(e, g, e + 1, g, g + 1, e + 1); }
        continue;
      }
      for (const [x, y, z] of [[-1, 0, 0], ...[-0.72, 0.72].flatMap((e) => [[e, -1, 0], [e, 0, 1], [e, 1, 0]]), [1, 0, 0]])      // un hilo gordo de puntas romas
        { const q = c.clone().addScaledVector(d, (x * largo) / 2).addScaledVector(l, (y * grosor) / 2).addScaledVector(N, z * grosor * 0.6); pos.push(q.x, q.y, q.z); uv.push(0, 0); }
      idx.push(k, k + 1, k + 2, k, k + 2, k + 3, k + 1, k + 4, k + 2, k + 2, k + 4, k + 5, k + 2, k + 5, k + 3, k + 3, k + 5, k + 6, k + 4, k + 7, k + 5, k + 5, k + 7, k + 6);
    }
    sobra = s - L;
  }
  if (redondas) return geometria(pos, nor, uv, idx);
  const g = geometria(pos, new Array(pos.length).fill(0), uv, idx); g.computeVertexNormals();
  const q = g.attributes.normal, v3 = new THREE.Vector3(); for (let i = 0; i < q.count; i++) { v3.fromBufferAttribute(q, i).addScaledVector(N, 1.1).normalize(); q.setXYZ(i, v3.x, v3.y, v3.z); }      // redondeado: con tan pocas caras se le verían las aristas
  return g;
}
