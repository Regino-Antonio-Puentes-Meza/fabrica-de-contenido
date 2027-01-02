// Los materiales de los muñecos cosidos (muneco3d.js): fieltro, su pelusa, lana, vidrio (los ojos) y liso. Reciben la luz del plató como
// los demás personajes (los mismos uniformes, materiales.js), pero con el paso de la luz a la sombra blando y con la pelusa que se
// enciende en los bordes. No llevan línea de tinta: van en la capa SIN_TINTA.
//
// Todo se calcula sobre la pieza en reposo (`vRep`, su posición antes de que tiren los huesos): el dibujo de la tela va con ella y no
// resbala al mover un brazo. Cada geometría trae un dato más, `oculta`: lo que la tapan las demás piezas (0, hundida; 1, al aire).
import * as THREE from './tres.js';
import { UNI } from './materiales.js';
import { azar, mezclaColor, tono } from './util.js';

const FIRMA = 'const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in LambertMaterial material, inout ReflectedLight reflectedLight';
const FIRMA_I = 'const in vec3 irradiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in LambertMaterial material, inout ReflectedLight reflectedLight';
const PARS = /* glsl */ `
varying vec3 vViewPosition; varying float vOculta; varying vec3 vRep; varying vec3 vNRep;
uniform float uTarjetaDir; uniform float uTarjetaAmb; uniform float uPelusa; uniform float uBlando;
float gPel = 0.0;
#define OCU clamp( vOculta, 0.06, 1.0 )      // en el canto de una pieza el dato se extrapola y puede salir negativo
struct LambertMaterial { vec3 diffuseColor; float specularStrength; };
void RE_Direct_Lambert( ${FIRMA} ) {
  vec3 luz = mix( vec3( dot( directLight.color, vec3( 0.3333 ) ) ), directLight.color, 0.6 ) * uTarjetaDir;
  float nl = dot( geometryNormal, directLight.direction ), k = smoothstep( -uBlando, 1.0, nl ); k = 0.12 + 1.28 * k;
  vec3 c = material.diffuseColor, hondo = c * ( 0.72 + 0.5 * c / max( max( c.r, max( c.g, c.b ) ), 0.05 ) );      // en la penumbra el color se carga, no se ensucia
  reflectedLight.directDiffuse += luz * k * mix( hondo, c, smoothstep( 0.0, 0.65, nl ) ) * ( 0.55 + 0.45 * OCU );
  float borde = pow( 1.0 - saturate( dot( geometryNormal, geometryViewDir ) ), 2.6 );
  reflectedLight.directDiffuse += luz * uPelusa * borde * ( 0.35 + 0.65 * gPel ) * smoothstep( -0.5, 0.5, nl ) * mix( c, vec3( 1.0 ), 0.32 ) * 1.5;
}
void RE_IndirectDiffuse_Lambert( ${FIRMA_I} ) {
  vec3 irr = mix( vec3( dot( irradiance, vec3( 0.3333 ) ) ), irradiance, 0.5 ) * uTarjetaAmb;
  vec3 c = material.diffuseColor; c *= 0.90 + 0.16 * c / max( max( c.r, max( c.g, c.b ) ), 0.05 );
  vec3 oc = pow( vec3( OCU ), 1.0 - 0.45 * min( c, 1.0 ) );                                       // el hueco entre dos fieltros rojos es rojo
  float borde = pow( 1.0 - saturate( dot( geometryNormal, geometryViewDir ) ), 2.6 );
  reflectedLight.indirectDiffuse += irr * 0.78 * oc * ( c + uPelusa * borde * ( 0.3 + 0.7 * gPel ) * mix( c, vec3( 1.0 ), 0.4 ) * 0.55 );
}
#define RE_Direct RE_Direct_Lambert
#define RE_IndirectDiffuse RE_IndirectDiffuse_Lambert
`;
const cambia = (t, a, b) => { if (!t.includes(a)) throw new Error('fieltro.js: el shader de three ha cambiado; falta ' + a); return t.replace(a, b); };
// una tela con mucha luz encima no se quema: el pico se dobla hacia abajo y conserva su color
const TOPE = 'vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse; float picoT = max( outgoingLight.r, max( outgoingLight.g, outgoingLight.b ) ); if ( picoT > 1.0 ) outgoingLight *= ( 1.0 + 0.2 * ( 1.0 - exp( -( picoT - 1.0 ) * 2.0 ) ) ) / picoT;';

function base(m, { pelusa = 0, blando = 0.35, pars = '', color = '', normal = '', uniformes = {}, clave }) {
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, { uTarjetaDir: UNI.uTarjetaDir, uTarjetaAmb: UNI.uTarjetaAmb, uPelusa: { value: pelusa }, uBlando: { value: blando }, ...uniformes });
    sh.vertexShader = cambia(cambia(sh.vertexShader, '#include <common>', '#include <common>\nattribute float oculta; varying float vOculta; varying vec3 vRep; varying vec3 vNRep;'), '#include <begin_vertex>', '#include <begin_vertex>\nvOculta = oculta; vRep = position; vNRep = normal;');
    let f = cambia(sh.fragmentShader, '#include <lights_lambert_pars_fragment>', PARS + pars);
    if (color) f = cambia(f, '#include <color_fragment>', '#include <color_fragment>\n' + color);
    if (normal) f = cambia(f, '#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + normal);
    sh.fragmentShader = cambia(f, 'vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + totalEmissiveRadiance;', TOPE);
  };
  m.customProgramCacheKey = () => 'fieltro-' + clave; return m;
}

// la fibra: una textura que se repite, con pelillos en todas direcciones. rg, hacia dónde se inclina cada punto; b, claro u oscuro
let _fibra = null;
export function fibra(N = 512) {
  if (_fibra) return _fibra;
  const h = new Float32Array(N * N), r = azar(4242), en = (x, y) => ((y % N + N) % N) * N + ((x % N + N) % N);
  for (let i = 0; i < 15000; i++) {                          // pelos curvos, unos encima de otros
    let x = r() * N, y = r() * N, a = r() * 6.2832; const g = (r() - 0.5) * 0.09, l = 12 + r() * 34, v = 0.35 + 0.65 * r();
    for (let k = 0; k < l; k++) { const X = Math.floor(x), Y = Math.floor(y), fx = x - X, fy = y - Y, w = v * Math.sin((k / l) * Math.PI); for (const [q, p, s] of [[0, 0, (1 - fx) * (1 - fy)], [1, 0, fx * (1 - fy)], [0, 1, (1 - fx) * fy], [1, 1, fx * fy]]) { const j = en(X + q, Y + p); h[j] = h[j] * (1 - 0.55 * s) + w * 0.55 * s; } x += Math.cos(a); y += Math.sin(a); a += g; }
  }
  let m = 0, d = 0; for (const v of h) m += v; m /= h.length; for (const v of h) d += (v - m) ** 2; d = Math.sqrt(d / h.length);
  const px = new Uint8Array(N * N * 4), b = (v) => Math.max(0, Math.min(255, Math.round(v)));
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const i = en(x, y); px[i * 4] = b(127.5 + ((h[en(x - 1, y)] - h[en(x + 1, y)]) / d) * 46); px[i * 4 + 1] = b(127.5 + ((h[en(x, y - 1)] - h[en(x, y + 1)]) / d) * 46); px[i * 4 + 2] = b(127.5 + ((h[i] - m) / d) * 48); px[i * 4 + 3] = 255; }
  _fibra = new THREE.DataTexture(px, N, N, THREE.RGBAFormat); _fibra.wrapS = _fibra.wrapT = THREE.RepeatWrapping; _fibra.minFilter = THREE.LinearMipmapLinearFilter; _fibra.magFilter = THREE.LinearFilter; _fibra.generateMipmaps = true; _fibra.anisotropy = 8; _fibra.needsUpdate = true;
  return _fibra;
}
const MUESTRA = /* glsl */ `
vec3 pesos() { vec3 w = pow( abs( normalize( vNRep ) ), vec3( 5.0 ) ); return w / ( w.x + w.y + w.z ); }
vec3 gW, gX, gY, gZ;
void lee( float e ) { gW = pesos(); gX = texture2D( tFibra, vRep.zy * e ).rgb; gY = texture2D( tFibra, vRep.xz * e + 0.37 ).rgb; gZ = texture2D( tFibra, vRep.xy * e + 0.71 ).rgb; }
vec3 inclina() { vec3 a = gX * 2.0 - 1.0, b = gY * 2.0 - 1.0, c = gZ * 2.0 - 1.0; return vec3( 0.0, a.y, a.x ) * gW.x + vec3( b.x, 0.0, b.y ) * gW.y + vec3( c.x, c.y, 0.0 ) * gW.z; }`;

const CACHE = new Map(), guarda = (k, f) => { if (!CACHE.has(k)) CACHE.set(k, f()); return CACHE.get(k); };

/** Fieltro. `fino`: el de las piezas de la cara, que son pequeñas. */
export function matFieltro(color, { fino = false } = {}) {
  return guarda(`fieltro|${color}|${fino}`, () => base(new THREE.MeshLambertMaterial({ color }), { clave: 'tela' + (fino ? '-f' : ''), pelusa: fino ? 0.55 : 0.95, blando: 0.4, uniformes: { tFibra: { value: fibra() } }, pars: 'uniform sampler2D tFibra;\n' + MUESTRA,
    color: `lee( ${fino ? '6.5' : '5.0'} ); float fi = dot( vec3( gX.b, gY.b, gZ.b ), gW ), ma = dot( vec3( texture2D( tFibra, vRep.zy * 0.9 ).b, texture2D( tFibra, vRep.xz * 0.9 ).b, texture2D( tFibra, vRep.xy * 0.9 ).b ), gW ); gPel = smoothstep( 0.3, 0.8, fi );
      diffuseColor.rgb *= 0.80 + 0.40 * fi; diffuseColor.rgb = mix( diffuseColor.rgb, diffuseColor.rgb * 1.22 + 0.022, smoothstep( 0.60, 0.92, fi ) ); diffuseColor.rgb *= 0.93 + 0.14 * ma;`,
    normal: 'normal = normalize( normal + ( viewMatrix * vec4( inclina(), 0.0 ) ).xyz * 0.34 );' }));
}

export const CAPAS = 5;
/** La pelusa: la misma pieza repetida `CAPAS` veces, cada una un poco más fuera, de la que solo quedan los pelillos, y solo en el
 *  contorno. Se pinta con una geometría repetida (InstancedBufferGeometry): así la mueven los mismos huesos que a la pieza. */
export function matPelusa(color, { largo = 0.0058 } = {}) {
  return guarda(`pelusa|${color}|${largo}`, () => {
    const m = new THREE.MeshLambertMaterial({ color }); m.alphaToCoverage = true; m.depthWrite = false;      // no escribe a qué distancia está: si lo hiciera, la oclusión del motor sacaría motas
    const b = base(m, { clave: 'pelusa', pelusa: 1.1, blando: 0.45, uniformes: { tFibra: { value: fibra() }, uLargo: { value: largo } }, pars: 'uniform sampler2D tFibra; varying float vCapa;\n' + MUESTRA,
      color: `float canto = 1.0 - abs( dot( normalize( vNormal ), normalize( vViewPosition ) ) ); if ( canto < 0.42 ) discard;
        lee( 11.0 ); float pe = dot( vec3( gX.b, gY.b, gZ.b ), gW ), um = mix( 0.40, 0.86, vCapa ), al = smoothstep( um, um + 0.10, pe ) * smoothstep( 0.42, 0.62, canto ); if ( al < 0.04 ) discard; diffuseColor.a = al; gPel = 1.0;
        diffuseColor.rgb = diffuseColor.rgb * ( 0.92 + 0.22 * vCapa ) + 0.01;` });
    const antes = b.onBeforeCompile; b.onBeforeCompile = (sh) => { antes(sh); sh.vertexShader = cambia(cambia(sh.vertexShader, '#include <common>', '#include <common>\nuniform float uLargo; varying float vCapa;'), '#include <begin_vertex>', `#include <begin_vertex>\nvCapa = ( float( gl_InstanceID ) + 1.0 ) / ${CAPAS.toFixed(1)}; transformed += normal * uLargo * vCapa;`); };
    return b;
  });
}

/** Lana: la hebra retorcida (`vueltas`, cuántos cabos; `paso`, los metros que avanza en una vuelta). */
export function matLana(color, { vueltas = 3, paso = 0.034 } = {}) {
  return guarda(`lana|${color}|${vueltas}|${paso}`, () => {
    const m = new THREE.MeshLambertMaterial({ color }); m.defines = { USE_UV: '' };
    const q = m.color, luz = 0.21 * q.r + 0.72 * q.g + 0.07 * q.b;      // un hilo negro es casi todo contorno: con la pelusa de los claros salía gris
    return base(m, { clave: `lana-${vueltas}-${paso}`, pelusa: luz < 0.03 ? 0.12 : 0.9, blando: 0.45, uniformes: { tFibra: { value: fibra() } }, pars: 'uniform sampler2D tFibra;\n' + MUESTRA,
      color: `float fa = vUv.y * 6.2831853 * ${vueltas.toFixed(1)} + vUv.x * 6.2831853 / ${paso.toFixed(5)}, ve = 1.0 - smoothstep( 0.6, 2.4, fwidth( fa ) ), ca = 0.5 + 0.5 * cos( fa ); lee( 9.0 ); float fi = dot( vec3( gX.b, gY.b, gZ.b ), gW ); gPel = smoothstep( 0.3, 0.8, fi );
        diffuseColor.rgb *= mix( 0.86, 0.60 + 0.46 * sqrt( ca ), ve ) * ( 0.88 + 0.24 * fi );`,
      normal: 'normal = normalize( normal + ( viewMatrix * vec4( inclina(), 0.0 ) ).xyz * 0.2 );' });
  });
}

/** Liso y mate, para lo que no es tela: una lágrima, una cuenta, el interior de la boca, la etiqueta (con su `mapa`). */
export function matLiso(color, { mapa = null, dosCaras = false, pelusa = 0.34 } = {}) {
  const hace = () => base(new THREE.MeshLambertMaterial({ color, map: mapa, side: dosCaras ? THREE.DoubleSide : THREE.FrontSide }), { clave: 'liso' + (mapa ? '-m' : '') + (dosCaras ? '-2' : ''), pelusa, blando: 0.5, color: 'gPel = 0.6;' });
  return mapa ? hace() : guarda(`liso|${color}|${dosCaras}|${pelusa}`, hace);
}

/** El ojo: un botón de vidrio con el iris de color, la pupila y dos brillos pintados (se leen igual de noche). Uno por personaje: su
 *  pupila (`userData.uPupila`, de 0 a 1) se abre y se cierra con la expresión. */
export function matVidrio(color) {
  const c = (h) => ({ value: new THREE.Color(h) }), m = new THREE.MeshLambertMaterial({ color: '#ffffff' }), uPupila = { value: 0.52 }; m.defines = { USE_UV: '' }; m.userData.uPupila = uPupila;
  return base(m, { clave: 'vidrio', pelusa: 0.12, blando: 0.9, uniformes: { uPupila, uIris: c(color), uIrisA: c(tono(color, 0.60)), uIrisB: c(mezclaColor(color, '#fff6d8', 0.45)), uAro: c(tono(color, 0.42)) }, pars: 'uniform float uPupila; uniform vec3 uIris, uIrisA, uIrisB, uAro;\n',
    color: /* glsl */ `vec2 oj = vUv * 2.0 - 1.0; float ro = length( oj ), ao = max( fwidth( ro ), 0.004 ), an = atan( oj.y, oj.x );
      vec3 ir = mix( mix( uIris, uIrisA, smoothstep( 0.0, 0.8, oj.y ) ), uIrisB, smoothstep( 0.0, 0.9, - oj.y ) );
      float ra = sin( an * 41.0 ) * 0.5 + sin( an * 67.0 + 1.7 ) * 0.5; ir *= 1.0 + 0.13 * ra * smoothstep( 0.40, 0.62, ro );
      ir = mix( ir, uAro, smoothstep( 0.86 - ao, 0.86 + ao, ro ) ); ir = mix( vec3( 0.0085, 0.0052, 0.0138 ), ir, smoothstep( uPupila - ao, uPupila + ao, ro ) );
      vec2 b1 = oj - vec2( -0.34, 0.40 ); b1 = vec2( b1.x * 0.8776 + b1.y * -0.4794, b1.x * 0.4794 + b1.y * 0.8776 ) / vec2( 0.21, 0.17 ); float l1 = length( b1 ), a1 = max( fwidth( l1 ), 0.01 ); ir = mix( ir, vec3( 1.0 ), 1.0 - smoothstep( 1.0 - a1, 1.0 + a1, l1 ) );
      float l2 = length( oj - vec2( 0.36, -0.40 ) ); ir = mix( ir, vec3( 1.0 ), 0.72 * ( 1.0 - smoothstep( 0.085 - ao, 0.085 + ao, l2 ) ) ); diffuseColor.rgb = ir;` });
}
