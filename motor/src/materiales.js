// Materiales de dibujos. Todo el mundo usa el mismo sombreado: luz directa en dos escalones (sombra / media / luz) y
// la luz ambiente de un hemisferio azulado, que es el color de las sombras. Las tarjetas (personajes) reciben las
// mismas luces sin ángulo: se tiñen con el plató y las oscurece la sombra arrojada, pero no se modelan.
import * as THREE from './tres.js';

/** Capas de cámara: lo que está en SIN_TINTA no entra en el pase de tinta (tarjetas, cielo, efectos, cristal). */
export const CAPA = { MUNDO: 0, SIN_TINTA: 1 };
/** Clases de tinta (van en `mesh.userData.tinta`). */
export const TINTA = { objeto: 1, suelo: 2, edificio: 3 };

/** Uniformes compartidos: el plató activo los pone antes de pintar. */
export const UNI = {
  uTarjetaDir: { value: 0.45 },
  uTarjetaAmb: { value: 1.5 },
  uSolDir: { value: new THREE.Vector3(0.4, 0.8, 0.4) },
  uLetrero: { value: new THREE.Color(1, 1, 1) },
  // el acabado «pulido» (plan de trabajo, F4); con el «clasico», 0 y nada cambia
  uBorde: { value: 0 },                              // luz de borde en el mundo: separa las piezas del fondo
  uVolumen: { value: 0 },                            // volumen dentro del dibujo de los personajes, según el sol
  uSuave: { value: 0 },                              // 1: el mundo se modela suave, sin escalones (estilo «3D detallado»)
  uSolPantalla: { value: new THREE.Vector2(0.5, 0.8) },   // hacia dónde está el sol en la pantalla (lo pone el motor)
};

const FIRMA = 'const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in LambertMaterial material, inout ReflectedLight reflectedLight';
const FIRMA_I = 'const in vec3 irradiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in LambertMaterial material, inout ReflectedLight reflectedLight';
const PARS_DIBUJOS = /* glsl */ `
varying vec3 vViewPosition;
varying vec3 vEmite;
uniform float uTarjetaDir;
uniform float uTarjetaAmb;
uniform float uBorde;
uniform float uSuave;
#ifdef DETALLE
uniform float uBrillo;
uniform float uDureza;
uniform float uTinte;                       // 1: el reflejo, del color de la pieza (pelo)
uniform vec3 uDentro;
#endif
#ifdef TARJETA
uniform float uVolumen;
uniform vec2 uSolPantalla;
uniform float uLado;
#endif
struct LambertMaterial { vec3 diffuseColor; float specularStrength; };
void RE_Direct_Lambert( ${FIRMA} ) {
  #ifdef TARJETA
    vec3 dl = mix( vec3( dot( directLight.color, vec3( 0.3333 ) ) ), directLight.color, 0.55 );
    reflectedLight.directDiffuse += dl * uTarjetaDir * material.diffuseColor;
  #elif defined( DETALLE )
    // estilo «3D detallado»: luz que envuelve, un tono cálido en el paso a la sombra (la luz que se cuela por la piel),
    // brillo y borde. A la misma exposición que los otros estilos: vale para cualquier plató
    vec3 dd = mix( vec3( dot( directLight.color, vec3( 0.3333 ) ) ), directLight.color, 0.7 ) * uTarjetaDir * 1.75;
    float nd = dot( geometryNormal, directLight.direction );
    float kd = saturate( ( nd + 0.25 ) / 1.25 ); kd *= kd * ( 1.6 - 0.6 * kd );
    reflectedLight.directDiffuse += dd * ( kd + uDentro * exp( -12.0 * nd * nd ) ) * material.diffuseColor;
    float nh = saturate( dot( geometryNormal, normalize( directLight.direction + geometryViewDir ) ) );
    reflectedLight.directDiffuse += dd * uBrillo * mix( vec3( 1.0 ), material.diffuseColor * 3.0, uTinte ) * pow( nh, uDureza ) * smoothstep( 0.0, 0.2, nd );
  #elif defined( PERSONAJE )
    // el personaje 3D: la luz de las tarjetas (se lee igual de bien en cualquier plató), pero con su lado de sombra
    vec3 dp = mix( vec3( dot( directLight.color, vec3( 0.3333 ) ) ), directLight.color, 0.55 );
    float np = dot( geometryNormal, directLight.direction );
    float kp = 0.2 + 0.5 * smoothstep( -0.08, 0.1, np ) + 0.5 * smoothstep( 0.3, 0.55, np );
    reflectedLight.directDiffuse += dp * uTarjetaDir * kp * 1.2 * material.diffuseColor;
  #else
    float ndl = dot( geometryNormal, directLight.direction );
    float k = 0.56 * smoothstep( 0.0, 0.07, ndl ) + 0.44 * smoothstep( 0.36, 0.52, ndl );
    k = mix( k * ( 0.82 + 0.18 * saturate( ndl ) ), saturate( ndl ), uSuave );
    reflectedLight.directDiffuse += directLight.color * k * material.diffuseColor;
    if ( uBorde > 0.0 ) {                    // luz de borde: el canto de lo que mira de lado a la cámara, del lado del sol
      float rim = pow( 1.0 - saturate( dot( geometryNormal, geometryViewDir ) ), 3.0 );
      reflectedLight.directDiffuse += directLight.color * uBorde * rim * smoothstep( -0.15, 0.35, ndl ) * material.diffuseColor;
    }
  #endif
}
void RE_IndirectDiffuse_Lambert( ${FIRMA_I} ) {
  #ifdef TARJETA
    vec3 irr = mix( vec3( dot( irradiance, vec3( 0.3333 ) ) ), irradiance, 0.45 );
    reflectedLight.indirectDiffuse += irr * uTarjetaAmb * material.diffuseColor;
  #elif defined( DETALLE )
    vec3 ird = mix( vec3( dot( irradiance, vec3( 0.3333 ) ) ), irradiance, 0.5 );
    float fr = pow( 1.0 - saturate( dot( geometryNormal, geometryViewDir ) ), 3.5 );
    reflectedLight.indirectDiffuse += ird * uTarjetaAmb * ( 0.68 * material.diffuseColor + 0.07 * fr );
  #elif defined( PERSONAJE )
    vec3 irp = mix( vec3( dot( irradiance, vec3( 0.3333 ) ) ), irradiance, 0.45 );
    reflectedLight.indirectDiffuse += irp * uTarjetaAmb * 0.8 * material.diffuseColor;
  #else
    reflectedLight.indirectDiffuse += irradiance * material.diffuseColor;
  #endif
}
#define RE_Direct RE_Direct_Lambert
#define RE_IndirectDiffuse RE_IndirectDiffuse_Lambert
`;

function sustituye(texto, de, a) {
  if (!texto.includes(de)) throw new Error('materiales.js: el shader de three ha cambiado; falta ' + de);
  return texto.replace(de, a);
}

// La sombra de una tarjeta se consulta desplazada hacia el sol: una tarjeta plana nunca se hace sombra a sí misma.
const SOMBRA_TARJETA = THREE.ShaderChunk.shadowmap_vertex.replace(
  /shadowWorldPosition\s*=\s*worldPosition\s*\+\s*vec4\(\s*shadowWorldNormal\s*\*\s*directionalLightShadows\[\s*i\s*\]\.shadowNormalBias\s*,\s*0\s*\)\s*;/,
  'shadowWorldPosition = worldPosition + vec4( uSolDir * 0.45, 0.0 );');
if (SOMBRA_TARJETA === THREE.ShaderChunk.shadowmap_vertex) throw new Error('materiales.js: no encuentro shadowNormalBias en shadowmap_vertex');

// El volumen de una tarjeta (acabado «pulido»): el dibujo es plano, pero cerca de su silueta se oscurece el lado que no
// da al sol y se aclara un poco el que sí, como un bisel. Mira la transparencia del dibujo alrededor de cada punto (8
// tomas a unas 11 unidades de diseño): dentro del todo, nada cambia. `uLado` es -1 si la tarjeta está volteada.
const VOLUMEN_TARJETA = /* glsl */ `
if ( uVolumen > 0.0 ) {
  vec2 g = vec2( 0.0 );
  for ( int i = 0; i < 8; i++ ) { float a = float( i ) * 0.7853982; vec2 o = vec2( cos( a ), sin( a ) ); g += o * texture2D( map, vMapUv + o * vec2( 0.026, 0.0213 ) ).a; }
  float l = length( g );
  if ( l > 0.02 ) {
    vec2 sol = uSolPantalla * vec2( uLado, 1.0 );
    float cara = dot( -g / l, normalize( sol + vec2( 1e-4 ) ) );
    float borde = clamp( l / 2.5, 0.0, 1.0 );
    diffuseColor.rgb *= 1.0 + uVolumen * borde * ( 0.16 * max( cara, 0.0 ) - 0.42 * max( -cara, 0.0 ) );
  }
}`;

function dibujos(m, tarjeta, personaje = false) {
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uTarjetaDir = UNI.uTarjetaDir;
    sh.uniforms.uTarjetaAmb = UNI.uTarjetaAmb;
    sh.uniforms.uSolDir = UNI.uSolDir;
    sh.uniforms.uBorde = UNI.uBorde; sh.uniforms.uSuave = UNI.uSuave;
    if (tarjeta) { sh.uniforms.uVolumen = UNI.uVolumen; sh.uniforms.uSolPantalla = UNI.uSolPantalla; sh.uniforms.uLado = m.userData.uLado || { value: 1 }; }
    let v = sh.vertexShader, f = sh.fragmentShader;
    v = sustituye(v, '#include <common>', '#include <common>\nattribute vec3 emite;\nvarying vec3 vEmite;\nuniform vec3 uSolDir;');
    v = sustituye(v, '#include <color_vertex>', '#include <color_vertex>\nvEmite = emite;');
    if (tarjeta) v = sustituye(v, '#include <shadowmap_vertex>', SOMBRA_TARJETA);
    f = sustituye(f, '#include <lights_lambert_pars_fragment>', (tarjeta ? '#define TARJETA\n' : personaje ? '#define PERSONAJE\n' : '') + PARS_DIBUJOS);
    f = sustituye(f, '#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += vEmite;');
    if (tarjeta) f = sustituye(f, '#include <map_fragment>', '#include <map_fragment>\n' + VOLUMEN_TARJETA);
    if (tarjeta || personaje) f = sustituye(f, 'vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + totalEmissiveRadiance;',
      'vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse; float picoT = max( outgoingLight.r, max( outgoingLight.g, outgoingLight.b ) ); if ( picoT > 1.0 ) outgoingLight *= ( 1.0 + 0.2 * ( 1.0 - exp( -( picoT - 1.0 ) * 2.0 ) ) ) / picoT;');   // la luz nunca quema una tarjeta
    sh.vertexShader = v; sh.fragmentShader = f;
  };
  m.customProgramCacheKey = () => (tarjeta ? 'dibujos-tarjeta-6' : personaje ? 'dibujos-personaje-1' : 'dibujos-mundo-4');
  return m;
}

const CACHE = new Map();
/**
 * Material del mundo (caché por opciones).
 *   mapa        textura pintada (o null: solo color de vértice)
 *   emiteMapa   la textura EMITE (pantallas): no recibe luz, brilla `fuerza` veces
 *   alfa        recorte por alfa de la textura (0 = sin recorte)
 *   cristal     translúcido (va sin tinta)
 */
export function matMundo({ mapa = null, emiteMapa = false, fuerza = 1.5, alfa = 0, cristal = 0 } = {}) {
  const k = [mapa ? mapa.uuid : '-', emiteMapa ? fuerza : 0, alfa, cristal].join('|');
  if (CACHE.has(k)) return CACHE.get(k);
  const m = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.FrontSide });
  if (emiteMapa) {
    m.emissiveMap = mapa; m.emissive = new THREE.Color(1, 1, 1); m.emissiveIntensity = fuerza; m.color = new THREE.Color(0, 0, 0);
    m.map = mapa; // para el recorte y para que existan las uv
  } else if (mapa) m.map = mapa;
  if (alfa) { m.alphaTest = alfa; m.alphaToCoverage = true; }
  if (cristal) { m.transparent = true; m.opacity = cristal; m.depthWrite = false; }
  dibujos(m, false);
  CACHE.set(k, m);
  return m;
}

/** Material del personaje 3D: un color, o una textura (`mapa`; con `alfa`, recortada). Con caché por color. */
export function matPersonaje(color, { mapa = null, alfa = 0, dosCaras = false } = {}) {
  const k = 'personaje|' + color + (dosCaras ? '|2' : '');
  if (!mapa && CACHE.has(k)) return CACHE.get(k);
  const m = new THREE.MeshLambertMaterial({ color: mapa ? '#ffffff' : color, map: mapa, side: dosCaras ? THREE.DoubleSide : THREE.FrontSide });
  if (alfa) { m.alphaTest = alfa; m.alphaToCoverage = true; }
  dibujos(m, false, true);
  if (!mapa) CACHE.set(k, m);
  return m;
}

/** Material del estilo «3D detallado». tipo: 'piel' (labios y rubor por la máscara del modelo), 'tela', 'pelo' u 'ojo' (el
 *  iris, pintado hacia donde mira). `partes`: [[color, el de su textura], [ídem de la prenda de abajo]]; `vaiven`: { mueve, cuelga }. `brillo` y `dureza`: el reflejo. */
export function matDetalle({ tipo, color, mapa = null, normal = null, alfa = 0, brillo = 0, dureza = 20, dosCaras = tipo === 'pelo', labios = '#c4545a', mira = null, hunde = null, vertices = false, partes = null, vaiven = null }) {
  const m = new THREE.MeshLambertMaterial({ color, vertexColors: vertices, map: mapa, normalMap: normal, normalScale: new THREE.Vector2(0.6, 0.6), side: dosCaras ? THREE.DoubleSide : THREE.FrontSide });
  if (alfa) { m.alphaTest = alfa; m.alphaToCoverage = true; }
  dibujos(m, false, true); const antes = m.onBeforeCompile;
  m.onBeforeCompile = (sh) => {
    antes(sh);
    let v = sh.vertexShader, f = sustituye(sh.fragmentShader, '#define PERSONAJE', '#define DETALLE');
    Object.assign(sh.uniforms, { uBrillo: { value: brillo }, uDureza: { value: dureza }, uTinte: { value: tipo === 'pelo' ? 1 : 0 }, uDentro: { value: new THREE.Color(...(tipo === 'piel' ? [0.3, 0.1, 0.06] : tipo === 'pelo' ? [0.08, 0.05, 0.03] : [0, 0, 0])) } });
    if (tipo === 'piel') {
      sh.uniforms.uLabios = { value: new THREE.Color(labios) };
      v = sustituye(v, '#include <common>', '#include <common>\nattribute vec4 mascara;\nvarying vec4 vMascara;'); v = sustituye(v, '#include <begin_vertex>', '#include <begin_vertex>\nvMascara = mascara;');
      f = sustituye(f, '#include <common>', '#include <common>\nvarying vec4 vMascara;\nuniform vec3 uLabios;');
      f = sustituye(f, '#include <map_fragment>', '#include <map_fragment>\ndiffuseColor.rgb = mix( diffuseColor.rgb, diffuseColor.rgb * vec3( 1.0, 0.62, 0.58 ), vMascara.g * 0.4 );\ndiffuseColor.rgb = mix( diffuseColor.rgb, uLabios, vMascara.r * 0.85 );');
    }
    if (partes) {                                      // la ropa: su prenda de arriba (máscara.r) y la de abajo (máscara.g), de otro color
      const luz = (c) => 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b, par = ([c, base]) => { const q = new THREE.Color(c || '#ffffff'); return new THREE.Vector4(q.r, q.g, q.b, c ? 1 / luz(new THREE.Color(base || '#5f7d99')) : 0); };
      sh.uniforms.uArriba = { value: par(partes[0]) }; sh.uniforms.uAbajo = { value: par(partes[1]) };
      v = sustituye(v, '#include <common>', '#include <common>\nattribute vec4 mascara;\nvarying vec4 vMascara;'); v = sustituye(v, '#include <begin_vertex>', '#include <begin_vertex>\nvMascara = mascara;');
      f = sustituye(f, '#include <common>', '#include <common>\nvarying vec4 vMascara;\nuniform vec4 uArriba, uAbajo;');
      f = sustituye(f, '#include <map_fragment>', `#include <map_fragment>
        float luzTela = dot( diffuseColor.rgb, vec3( 0.2126, 0.7152, 0.0722 ) );
        if ( uArriba.a > 0.0 ) diffuseColor.rgb = mix( diffuseColor.rgb, uArriba.rgb * luzTela * uArriba.a, step( 0.5, vMascara.r ) );
        if ( uAbajo.a > 0.0 ) diffuseColor.rgb = mix( diffuseColor.rgb, uAbajo.rgb * luzTela * uAbajo.a, step( 0.5, vMascara.g ) );`);
    }
    if (vaiven) {                                      // el pelo se mueve: más, cuanto más cuelga. uVaiven: [x, y, z] y uCuelga: [desde dónde, cuánto]
      sh.uniforms.uVaiven = vaiven.mueve; sh.uniforms.uCuelga = vaiven.cuelga;
      v = sustituye(v, '#include <common>', '#include <common>\nuniform vec3 uVaiven;\nuniform vec2 uCuelga;');
      v = sustituye(v, '#include <begin_vertex>', '#include <begin_vertex>\nfloat cuelga = clamp( ( uCuelga.x - position.y ) / uCuelga.y, 0.0, 1.6 ); transformed += uVaiven * cuelga * cuelga;');
    }
    if (tipo === 'ojo') {
      sh.uniforms.uMira = mira; sh.uniforms.uHunde = hunde || { value: new THREE.Vector2() };
      v = sustituye(v, '#include <common>', '#include <common>\nattribute vec3 haciaOjo;\nvarying vec3 vOjo;\nuniform vec2 uHunde;'); v = sustituye(v, '#include <begin_vertex>', '#include <begin_vertex>\nvOjo = haciaOjo; transformed -= normalize( haciaOjo ) * ( position.x > 0.0 ? uHunde.x : uHunde.y );');
      f = sustituye(f, '#include <common>', '#include <common>\nvarying vec3 vOjo;\nuniform vec2 uMira;');
      f = sustituye(f, '#include <map_fragment>', `#include <map_fragment>
        vec3 o = normalize( vOjo ), g = normalize( vec3( uMira.x * 0.45, uMira.y * 0.35, 1.0 ) );
        float a = acos( clamp( dot( o, g ), -1.0, 1.0 ) );
        vec3 iris = diffuseColor.rgb * ( 0.62 + 0.75 * smoothstep( 0.35, -0.45, o.y - g.y ) );      // más claro abajo: luz que lo cruza
        float rayos = 0.5 + 0.5 * sin( atan( o.y - g.y, o.x - g.x ) * 34.0 ); iris *= 0.92 + 0.12 * rayos;
        iris = mix( iris, iris * 0.28, smoothstep( 0.46, 0.6, a ) );                                 // el aro oscuro
        vec3 ojo = mix( iris, vec3( 0.93, 0.92, 0.93 ), smoothstep( 0.6, 0.635, a ) );
        ojo = mix( vec3( 0.012, 0.01, 0.016 ), ojo, smoothstep( 0.25, 0.29, a ) );
        ojo *= 1.0 - 0.42 * smoothstep( 0.2, 0.75, o.y );                                            // la sombra del párpado
        ojo = mix( ojo, vec3( 1.5 ), 1.0 - smoothstep( 0.11, 0.135, length( o.xy - g.xy - vec2( -0.2, 0.22 ) ) ) );
        ojo = mix( ojo, vec3( 1.0 ), 0.6 * ( 1.0 - smoothstep( 0.045, 0.065, length( o.xy - g.xy - vec2( 0.2, -0.2 ) ) ) ) );
        diffuseColor.rgb = ojo;`);
    }
    sh.vertexShader = v; sh.fragmentShader = f;
  };
  m.customProgramCacheKey = () => 'detalle-3-' + tipo + (partes ? '-ropa' : '') + (vaiven ? '-vaiven' : '');
  return m;
}

/** La línea de tinta del personaje 3D: la misma pieza vuelta del revés y engordada `grosor.value` metros. */
export function matContorno(color, grosor) {
  const m = new THREE.MeshBasicMaterial({ color, side: THREE.BackSide });
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uGrosor = grosor;
    sh.vertexShader = sustituye(sh.vertexShader, '#include <common>', '#include <common>\nuniform float uGrosor;');
    sh.vertexShader = sustituye(sh.vertexShader, '#include <project_vertex>',
      'vec4 mvPosition = modelViewMatrix * vec4( transformed, 1.0 );\nmvPosition.xyz += normalize( normalMatrix * normal ) * uGrosor;\ngl_Position = projectionMatrix * mvPosition;');
  };
  m.customProgramCacheKey = () => 'contorno-1';
  return m;
}

/** Material de una tarjeta de personaje (una por actor: su textura cambia). */
export function matTarjeta(mapa) {
  const m = new THREE.MeshLambertMaterial({ map: mapa, side: THREE.DoubleSide, alphaTest: 0.5, alphaToCoverage: true });
  m.userData.uLado = { value: 1 };                   // la tarjeta volteada (mira a la izquierda): el volumen se voltea con ella
  return dibujos(m, true);
}

/** Lo que arroja la sombra de una tarjeta: invisible en la imagen, visible para el mapa de sombras. */
export function matSombraTarjeta(mapa) {
  return new THREE.MeshBasicMaterial({ map: mapa, alphaTest: 0.5, side: THREE.DoubleSide, colorWrite: false, depthWrite: false });
}

/** Cara que no recibe luz (carteles, letreros). La tiñe un poco el plató para que de noche no parezca una pantalla. */
export function matLetrero(mapa, { alfa = 0 } = {}) {
  const k = 'letrero|' + mapa.uuid + '|' + alfa;
  if (CACHE.has(k)) return CACHE.get(k);
  const m = new THREE.MeshBasicMaterial({ map: mapa, side: THREE.FrontSide });
  if (alfa) { m.alphaTest = alfa; m.alphaToCoverage = true; }
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uLetrero = UNI.uLetrero;
    sh.fragmentShader = sustituye(sh.fragmentShader, '#include <common>', '#include <common>\nuniform vec3 uLetrero;');
    sh.fragmentShader = sustituye(sh.fragmentShader, '#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb *= uLetrero;');
  };
  m.customProgramCacheKey = () => 'letrero-1';
  CACHE.set(k, m);
  return m;
}

let _texContacto = null;
/** Sombra de contacto: multiplica lo que hay debajo (se pinta sobre el suelo, bajo los pies). */
export function matContacto() {
  if (!_texContacto) {
    const c = document.createElement('canvas'); c.width = c.height = 128;
    const g = c.getContext('2d');
    const gr = g.createRadialGradient(64, 64, 4, 64, 64, 62);
    gr.addColorStop(0, 'rgb(96,92,150)'); gr.addColorStop(0.45, 'rgb(150,146,196)'); gr.addColorStop(1, 'rgb(255,255,255)');
    g.fillStyle = '#ffffff'; g.fillRect(0, 0, 128, 128); g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
    _texContacto = new THREE.CanvasTexture(c); _texContacto.colorSpace = THREE.SRGBColorSpace;
  }
  return new THREE.MeshBasicMaterial({
    map: _texContacto, transparent: true, depthWrite: false, fog: false,
    blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.ZeroFactor, blendDst: THREE.SrcColorFactor,
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
  });
}

// ---------------------------------------------------------------------------------------------------------------------
// Pase de tinta: normal de vista (rg), id de pieza (b) y clase (a)
// ---------------------------------------------------------------------------------------------------------------------
export function matTinta() {
  const m = new THREE.ShaderMaterial({
    side: THREE.FrontSide,
    uniforms: { tCorte: { value: null }, uCorte: { value: 0 }, uvCorte: { value: new THREE.Matrix3() }, uBase: { value: 0 }, uClase: { value: 1 } },
    vertexShader: /* glsl */ `
      attribute float tid;
      uniform float uBase;
      uniform mat3 uvCorte;
      varying vec3 vN;
      varying vec2 vCorte;
      varying float vId;
      void main() {
        #include <beginnormal_vertex>
        #include <defaultnormal_vertex>
        vN = transformedNormal;
        vCorte = ( uvCorte * vec3( uv, 1.0 ) ).xy;
        #include <begin_vertex>
        #include <project_vertex>
        float id = tid + uBase;
        #ifdef USE_INSTANCING
          id += float( gl_InstanceID ) * 3.0;
        #endif
        vId = mod( id, 2039.0 ) + 1.0;
      }`,
    fragmentShader: /* glsl */ `
      uniform sampler2D tCorte;
      uniform float uCorte;
      uniform float uClase;
      varying vec3 vN;
      varying vec2 vCorte;
      varying float vId;
      void main() {
        if ( uCorte > 0.0 && texture2D( tCorte, vCorte ).a < uCorte ) discard;
        vec3 n = normalize( vN );
        gl_FragColor = vec4( n.xy, floor( vId + 0.5 ), uClase );
      }`,
  });
  m.onBeforeRender = (_r, _s, _c, _g, objeto, grupo) => {
    const mat = objeto.material;
    const src = Array.isArray(mat) ? mat[grupo ? grupo.materialIndex : 0] : mat;
    const u = m.uniforms;
    const mapa = src && src.alphaTest > 0 ? src.map : null;
    u.tCorte.value = mapa; u.uCorte.value = mapa ? src.alphaTest : 0;
    if (mapa) { mapa.updateMatrix(); u.uvCorte.value.copy(mapa.matrix); }
    u.uBase.value = objeto.userData.tintaBase || 0;
    u.uClase.value = objeto.userData.tinta || 1;
    m.uniformsNeedUpdate = true;
  };
  return m;
}
