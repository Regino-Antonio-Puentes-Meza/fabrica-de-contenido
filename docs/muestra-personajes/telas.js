// Los materiales de la muestra: fieltro, lana, vidrio (los ojos) y liso. Reciben la luz del plató como los personajes de siempre (los
// mismos uniformes), pero con el paso de la luz a la sombra blando y con la pelusa que se enciende en los bordes. Sin línea de tinta.
import * as THREE from '../../motor/src/tres.js';
import { UNI } from '../../motor/src/materiales.js';
import { aRgb, azar, mezclaColor, tono } from '../../motor/src/util.js';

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
const cambia = (t, a, b) => { if (!t.includes(a)) throw new Error('telas.js: el shader de three ha cambiado; falta ' + a); return t.replace(a, b); };
const TOPE = 'vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse; float picoT = max( outgoingLight.r, max( outgoingLight.g, outgoingLight.b ) ); if ( picoT > 1.0 ) outgoingLight *= ( 1.0 + 0.2 * ( 1.0 - exp( -( picoT - 1.0 ) * 2.0 ) ) ) / picoT;';

function base(m, { pelusa = 0, blando = 0.35, pars = '', color = '', normal = '', uniformes = {}, clave }) {
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, { uTarjetaDir: UNI.uTarjetaDir, uTarjetaAmb: UNI.uTarjetaAmb, uPelusa: { value: pelusa }, uBlando: { value: blando }, ...uniformes });
    sh.vertexShader = cambia(cambia(sh.vertexShader, '#include <common>', '#include <common>\nattribute float oculta; varying float vOculta; varying vec3 vRep; varying vec3 vNRep;'), '#include <begin_vertex>', '#include <begin_vertex>\nvOculta = oculta; vRep = position; vNRep = normal;');
    let f = cambia(sh.fragmentShader, '#include <lights_lambert_pars_fragment>', PARS + pars);
    if (color) f = cambia(f, '#include <color_fragment>', '#include <color_fragment>\n' + color);
    if (normal) f = cambia(f, '#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + normal);
    sh.fragmentShader = cambia(f, 'vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + totalEmissiveRadiance;', TOPE + '\n#ifdef BRILLO\noutgoingLight += brilloDe();\n#endif');
  };
  m.customProgramCacheKey = () => 'muestra-' + clave; return m;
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
const lin = (hex) => new THREE.Color(hex);

/** Fieltro. `rayas`: { color, paso (m), borde }, franjas horizontales de otro fieltro. `fino`: el de las piezas de la cara. */
export function matFieltro(color, { rayas = null, fino = false } = {}) {
  return guarda(`fieltro|${color}|${rayas ? rayas.color + rayas.paso : ''}|${fino}`, () => {
    const m = new THREE.MeshLambertMaterial({ color });
    return base(m, { clave: 'fieltro-' + (rayas ? 'r' : '') + (fino ? 'f' : ''), pelusa: fino ? 0.55 : 0.95, blando: 0.4,
      uniformes: { tFibra: { value: fibra() }, ...(rayas ? { uRaya: { value: lin(rayas.color) }, uPaso: { value: rayas.paso }, uDesde: { value: rayas.borde || 0 } } : {}) },
      pars: 'uniform sampler2D tFibra;\n' + (rayas ? 'uniform vec3 uRaya; uniform float uPaso; uniform float uDesde;\n' : '') + MUESTRA,
      color: `lee( ${fino ? '6.5' : '5.0'} ); float fi = dot( vec3( gX.b, gY.b, gZ.b ), gW ), ma = dot( vec3( texture2D( tFibra, vRep.zy * 0.9 ).b, texture2D( tFibra, vRep.xz * 0.9 ).b, texture2D( tFibra, vRep.xy * 0.9 ).b ), gW ); gPel = smoothstep( 0.3, 0.8, fi );
        ${rayas ? 'float ry = ( vRep.y + ( fi - 0.5 ) * 0.004 - uDesde ) / uPaso; diffuseColor.rgb = mix( diffuseColor.rgb, uRaya, smoothstep( 0.46, 0.54, abs( fract( ry ) - 0.5 ) * 2.0 ) );' : ''}
        diffuseColor.rgb *= 0.80 + 0.40 * fi; diffuseColor.rgb = mix( diffuseColor.rgb, diffuseColor.rgb * 1.22 + 0.022, smoothstep( 0.60, 0.92, fi ) ); diffuseColor.rgb *= 0.93 + 0.14 * ma;`,
      normal: 'normal = normalize( normal + ( viewMatrix * vec4( inclina(), 0.0 ) ).xyz * 0.34 );' });
  });
}
const CAPAS = 5;
/** La pelusa: la misma pieza repetida un poco más fuera cada vez, de la que solo quedan los pelillos, y solo en el contorno. */
export function matPelusa(color, { rayas = null, largo = 0.0058 } = {}) {
  return guarda(`pelusa|${color}|${rayas ? rayas.color + rayas.paso : ''}|${largo}`, () => {
    const m = new THREE.MeshLambertMaterial({ color }); m.alphaToCoverage = true; m.depthWrite = false;      // no escribe a qué distancia está: si lo hiciera, la oclusión del motor sacaría motas
    const b = base(m, { clave: 'pelusa-' + (rayas ? 'r' : ''), pelusa: 1.1, blando: 0.45, uniformes: { tFibra: { value: fibra() }, uLargo: { value: largo }, ...(rayas ? { uRaya: { value: lin(rayas.color) }, uPaso: { value: rayas.paso }, uDesde: { value: rayas.borde || 0 } } : {}) },
      pars: 'uniform sampler2D tFibra; varying float vCapa;\n' + (rayas ? 'uniform vec3 uRaya; uniform float uPaso; uniform float uDesde;\n' : '') + MUESTRA,
      color: `float canto = 1.0 - abs( dot( normalize( vNormal ), normalize( vViewPosition ) ) ); if ( canto < 0.42 ) discard;
        lee( 11.0 ); float pe = dot( vec3( gX.b, gY.b, gZ.b ), gW ), um = mix( 0.40, 0.86, vCapa ), al = smoothstep( um, um + 0.10, pe ) * smoothstep( 0.42, 0.62, canto ); if ( al < 0.04 ) discard; diffuseColor.a = al; gPel = 1.0;
        ${rayas ? 'diffuseColor.rgb = mix( diffuseColor.rgb, uRaya, smoothstep( 0.46, 0.54, abs( fract( ( vRep.y - uDesde ) / uPaso ) - 0.5 ) * 2.0 ) );' : ''} diffuseColor.rgb = diffuseColor.rgb * ( 0.92 + 0.22 * vCapa ) + 0.01;` });
    const antes = b.onBeforeCompile; b.onBeforeCompile = (sh) => { antes(sh); sh.vertexShader = cambia(cambia(sh.vertexShader, '#include <common>', '#include <common>\nuniform float uLargo; varying float vCapa;'), '#include <begin_vertex>', `#include <begin_vertex>\nvCapa = ( float( gl_InstanceID ) + 1.0 ) / ${CAPAS.toFixed(1)}; transformed += normal * uLargo * vCapa;`); };
    return b;
  });
}
export { CAPAS };
/** Lana: la hebra retorcida (`vueltas`, cuántos cabos; `paso`, lo que avanza en una vuelta). */
export function matLana(color, { vueltas = 3, paso = 0.034 } = {}) {
  return guarda(`lana|${color}|${vueltas}|${paso}`, () => {
    const m = new THREE.MeshLambertMaterial({ color }); m.defines = { USE_UV: '' };
    return base(m, { clave: `lana-${vueltas}-${paso}`, pelusa: 0.9, blando: 0.45, uniformes: { tFibra: { value: fibra() } }, pars: 'uniform sampler2D tFibra;\n' + MUESTRA,
      color: `float fa = vUv.y * 6.2831853 * ${vueltas.toFixed(1)} + vUv.x * 6.2831853 / ${paso.toFixed(5)}, ve = 1.0 - smoothstep( 0.6, 2.4, fwidth( fa ) ), ca = 0.5 + 0.5 * cos( fa ); lee( 9.0 ); float fi = dot( vec3( gX.b, gY.b, gZ.b ), gW ); gPel = smoothstep( 0.3, 0.8, fi );
        diffuseColor.rgb *= mix( 0.86, 0.60 + 0.46 * sqrt( ca ), ve ) * ( 0.88 + 0.24 * fi );`,
      normal: 'normal = normalize( normal + ( viewMatrix * vec4( inclina(), 0.0 ) ).xyz * 0.2 );' });
  });
}
/** Liso y mate, para la dirección 2 y para lo que no es tela. */
export function matLiso(color, { mapa = null, dosCaras = false, pelusa = 0.34 } = {}) {
  const hace = () => base(new THREE.MeshLambertMaterial({ color, map: mapa, side: dosCaras ? THREE.DoubleSide : THREE.FrontSide }), { clave: 'liso' + (mapa ? '-m' : '') + (dosCaras ? '-2' : ''), pelusa, blando: 0.5, color: 'gPel = 0.6;' });
  return mapa ? hace() : guarda(`liso|${color}|${dosCaras}|${pelusa}`, hace);
}

/** Papel: mate, con su grano; `canto`, el corte (se ve el blanco de dentro). */
/* `dibujo`: el estampado del papel, { tipo: 'puntos' | 'rayas' | 'ondas', color, paso } */
const ESTAMPADOS = {
  puntos: 'vec2 q = vRep.xy / uDP; q.x += 0.5 * mod( floor( q.y ), 2.0 ); float ma = 1.0 - smoothstep( 0.19, 0.23, length( fract( q ) - 0.5 ) );',
  rayas: 'float ma = smoothstep( 0.30, 0.34, abs( fract( vRep.x / uDP ) - 0.5 ) );',
  ondas: 'float ma = smoothstep( 0.37, 0.41, abs( fract( vRep.y / uDP + 0.16 * sin( vRep.x * 46.0 ) ) - 0.5 ) );',
};
export function matPapel(color, canto = false, dibujo = null) {
  return guarda(`papel|${color}|${canto}|${dibujo ? Object.values(dibujo) : ''}`, () => base(new THREE.MeshLambertMaterial({ color: canto ? mezclaColor(color, '#fffaf0', 0.52) : color }), { clave: 'papel' + (dibujo ? '-' + dibujo.tipo : ''), pelusa: 0.06, blando: 0.16, uniformes: { tFibra: { value: fibra() }, ...(dibujo ? { uDib: { value: lin(dibujo.color) }, uDP: { value: dibujo.paso } } : {}) }, pars: 'uniform sampler2D tFibra;\n' + (dibujo ? 'uniform vec3 uDib; uniform float uDP;\n' : '') + MUESTRA,
    color: (dibujo ? ESTAMPADOS[dibujo.tipo] + ' diffuseColor.rgb = mix( diffuseColor.rgb, uDib, ma );\n' : '') + 'lee( 3.0 ); gPel = 0.4; float gr = dot( vec3( gX.b, gY.b, gZ.b ), gW ); diffuseColor.rgb *= 0.955 + 0.09 * gr;', normal: 'normal = normalize( normal + ( viewMatrix * vec4( inclina(), 0.0 ) ).xyz * 0.05 );' }));
}

/** El ojo: un botón de vidrio con iris de color, pupila y dos brillos pintados (se leen igual de noche). */
export function matVidrio(color, pupila = 0.5) {
  return guarda(`vidrio|${color}|${pupila}`, () => {
    const N = 256, c = document.createElement('canvas'); c.width = c.height = N; const g = c.getContext('2d', { willReadFrequently: true }), R = N / 2, r = azar(9);
    g.fillStyle = tono(color, 0.42); g.fillRect(0, 0, N, N); let q = g.createLinearGradient(0, N * 0.1, 0, N * 0.95); q.addColorStop(0, tono(color, 0.62)); q.addColorStop(0.5, color); q.addColorStop(1, mezclaColor(color, '#fff6d8', 0.45)); g.fillStyle = q; g.beginPath(); g.arc(R, R, R * 0.87, 0, 7); g.fill();
    g.lineWidth = 2.2; for (let i = 0; i < 90; i++) { const a = (i / 90) * 6.2832 + r() * 0.05; g.strokeStyle = r() < 0.5 ? `rgba(255,244,214,${0.10 + 0.14 * r()})` : `rgba(20,8,20,${0.08 + 0.12 * r()})`; g.beginPath(); g.moveTo(R + Math.cos(a) * R * 0.45, R + Math.sin(a) * R * 0.45); g.lineTo(R + Math.cos(a) * R * 0.86, R + Math.sin(a) * R * 0.86); g.stroke(); }
    g.fillStyle = '#17101f'; g.beginPath(); g.arc(R, R, R * pupila, 0, 7); g.fill();
    g.fillStyle = '#ffffff'; g.beginPath(); g.ellipse(R * 0.66, R * 0.60, R * 0.21, R * 0.17, -0.5, 0, 7); g.fill(); g.fillStyle = 'rgba(255,255,255,.72)'; g.beginPath(); g.arc(R * 1.36, R * 1.40, R * 0.085, 0, 7); g.fill(); g.getImageData(0, 0, 1, 1);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    return base(new THREE.MeshLambertMaterial({ color: '#ffffff', map: t }), { clave: 'vidrio', pelusa: 0.12, blando: 0.9 });
  });
}
export { aRgb };
