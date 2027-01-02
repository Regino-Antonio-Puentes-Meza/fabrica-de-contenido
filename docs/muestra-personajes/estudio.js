// El estudio de la muestra: pinta a los personajes con la tubería del motor (su luz, sus sombras, su oclusión y su corrección de color) y
// devuelve la foto. Lo maneja pinta.mjs desde fuera: `await foto({ ... })`. Con `plato`, en un sitio de verdad del motor (platos.js); con
// `dir: 'hoy'`, los personajes 3D de ahora, para comparar; y `mide({ ... })` cronometra lo que cuesta un fotograma.
import * as THREE from '../../motor/src/tres.js';
import '../../motor/kit/index.js';
import { Plato } from '../../motor/src/plato.js';
import { Tuberia } from '../../motor/src/post.js';
import { CAPA, UNI } from '../../motor/src/materiales.js';
import { resolverLuz } from '../../motor/src/luces.js';
import { matLiso } from './telas.js';
import { Muneco, carga } from './muneco.js';
import { REPARTO } from './reparto.js';
import { Actor3D } from '../../motor/src/personaje3d.js';
import { evaluarActor, prepararFicha } from '../../motor/src/reparto.js';
import { HOY, PLATOS } from './platos.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), lienzo = document.createElement('canvas'); document.body.append(lienzo);
const r = new THREE.WebGLRenderer({ canvas: lienzo, antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: true });
r.setPixelRatio(1); r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; r.toneMapping = THREE.NoToneMapping; UNI.uBorde.value = 0.45; UNI.uVolumen.value = 1;
const gl = r.getContext(), ext = gl.getExtension('WEBGL_debug_renderer_info'); window.gpu = ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : '?';
const LUZ = { base: 'dia', sol: { az: 27, el: 62, color: [1.0, 0.94, 0.85], fuerza: 1.32 }, ambiente: { cielo: [0.60, 0.56, 0.60], suelo: [0.50, 0.40, 0.37] }, tarjeta: { dir: 0.62, amb: 1.20 }, grado: { exposicion: 1.0, saturacion: 1.10, contraste: 1.05, vineta: 0.10, resplandor: 0.35 } };
const tubos = new Map(); let tubo = null;
function tamano(w, h) { const k = w + 'x' + h; if (!tubos.has(k)) { for (const t of tubos.values()) for (const x of Object.values(t)) if (x && x.isWebGLRenderTarget) x.dispose(); tubos.clear(); const t = new Tuberia(r, w, h, { calidad: 'alta', acabado: 'pulido' }); t.tinta.activa = false; tubos.set(k, t); } r.setSize(w, h, false); tubo = tubos.get(k); }

// el fondo: un ciclorama de un solo color
const estudio = new Plato('estudio', { luz: LUZ, suelo: false, cielo: { nubes: 0 }, piezas: [] }, { calidad: 'alta', acabado: 'pulido' }); estudio.escena.fog.near = 900; estudio.escena.fog.far = 1000;
const ciclo = (() => { const p = [], R = 1.7, zf = -1.5; p.push([7, 0]); p.push([zf + 0.001, 0]); for (let i = 1; i <= 18; i++) { const a = (i / 18) * Math.PI / 2; p.push([zf - Math.sin(a) * R, R - Math.cos(a) * R]); } p.push([zf - R, 9]);
  const g = new THREE.BufferGeometry(), v = [], ix = []; p.forEach(([z, y]) => { v.push(-12, y, z, 12, y, z); }); for (let i = 0; i < p.length - 1; i++) { const q = i * 2; ix.push(q, q + 1, q + 2, q + 1, q + 3, q + 2); } g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); g.setIndex(ix); g.computeVertexNormals(); g.setAttribute('oculta', new THREE.Float32BufferAttribute(new Float32Array(v.length / 3).fill(1), 1));
  const m = new THREE.Mesh(g, matLiso('#f3dfc0')); m.receiveShadow = true; m.layers.set(CAPA.SIN_TINTA); estudio.escena.add(m); return m; })();
const gente = {};
const sitios = {}; const sitio = (n) => (n ? (sitios[n] ??= new Plato(n, PLATOS[n], { calidad: 'alta', acabado: 'pulido' })) : estudio);
const clave = (q) => q.dir + '/' + q.nombre + (q.colores ? JSON.stringify(q.colores) : '');      // `colores`: el mismo personaje, vestido de otra manera
window.trae = async (q, base) => { const { dir, nombre } = q, k = clave(q); if (!gente[k] && dir === 'hoy') { const a = new Actor3D(nombre, HOY[nombre]); gente[k] = { grupo: a.grupo, hoy: a }; } if (!gente[k]) { const A = REPARTO[dir][nombre]; gente[k] = new Muneco(await carga(`${base}/${dir}/${nombre}`), q.colores ? { ...A, colores: { ...A.colores, ...q.colores } } : A, dir); } return true; };
const negro = new THREE.MeshBasicMaterial({ color: '#000000', side: THREE.DoubleSide });

/** op: { ancho, alto, fondo, plato, quien: [{ dir, nombre, en, yaw, cara, cabeza, pose }], camara: { pos, mira, fov, radio, sombra }, silueta, tinta, foco, desenfoque, luz } */
// los de hoy se giran con `yaw`, que en un vídeo se lo pone el motor (motor.js); sin él salen siempre de frente
const reloj = (q, t, c) => { const a = gente[clave(q)].hoy, e = evaluarActor(prepararFicha({ en: q.en || [0, 0, 0], mira: q.yaw || 0, pose: q.pose || 'abajo', expresion: q.cara || 'feliz' }, (x) => x, (x) => x, 0), t, { actor: a, t0: 0, t1: 60 }); e.yaw = ((q.yaw || 0) * Math.PI) / 180; a.actualizar(e, c); };
function monta(op) {
  tamano(op.ancho, op.alto); tubo.tinta.activa = !!op.tinta; const P = sitio(op.plato), esc = P.escena; for (const g of Object.values(gente)) g.grupo.removeFromParent();
  if (P === estudio) { P.aplicarLuz(resolverLuz(op.luz ? { ...LUZ, ...op.luz } : LUZ)); esc.fog.near = 900; esc.fog.far = 1000; ciclo.material = matLiso(op.fondo || '#f3dfc0', { pelusa: 0.02 }); ciclo.visible = !op.silueta; P.cielo.malla.visible = !op.silueta; } else P.aplicarLuz(op.luz ? resolverLuz(op.luz) : P.luz);
  const c = new THREE.PerspectiveCamera(op.camara.fov || 24, op.ancho / op.alto, 0.05, 1200); c.position.set(...op.camara.pos); c.lookAt(...op.camara.mira); c.updateMatrixWorld(true);
  for (const q of op.quien) { const m = gente[clave(q)]; if (m.hoy) reloj(q, 1, c); else { m.expresion(q.cara || 'neutro', q.op || {}); m.posaCabeza(q.cabeza); m.grupo.position.set(...(q.en || [0, 0, 0])); m.grupo.rotation.set(0, ((q.yaw || 0) * Math.PI) / 180, 0); m.cuerpo.visible = !q.soloCabeza; } esc.add(m.grupo); }
  esc.updateMatrixWorld(true); P.preparar(0, c, V(...(op.camara.sombra || op.camara.mira)), op.camara.radio || 1.9);
  return { P, esc, c, pinta: () => { tubo.pintar(0, { escena: esc, camara: c, foco: op.foco || 5, desenfoque: op.desenfoque || 0, grado: P.luzActual.grado }); tubo.presentar({ tipo: 0 }); } };
}
const acaba = () => { const px = new Uint8Array(4); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); };
window.foto = async (op) => {
  const { esc, c, pinta } = monta(op);
  if (op.silueta) { const f = esc.background, fuera = []; esc.background = new THREE.Color('#ffffff'); esc.overrideMaterial = negro; c.layers.enableAll(); esc.traverse((o) => { if (o.isMesh && (o.renderOrder === 2 || o.name === 'pelusa') && o.visible) { fuera.push(o); o.visible = false; } }); r.setRenderTarget(null); r.setClearColor(0xffffff, 1); r.clear(); r.render(esc, c); fuera.forEach((o) => { o.visible = true; }); esc.overrideMaterial = null; esc.background = f; }
  else pinta();
  acaba(); const b = await new Promise((ok) => lienzo.toBlob(ok, op.jpg ? 'image/jpeg' : 'image/png', 0.93)); await fetch('/guarda?' + new URLSearchParams({ n: op.nombre }), { method: 'POST', body: b }); return true;
};
/** Lo que cuesta un fotograma (ms), esperando a que la tarjeta lo acabe. Los de hoy se mueven, como en un vídeo; los nuevos aún no. */
window.mide = async (op) => {
  const { c, pinta } = monta(op), v = [], una = (t) => { const t0 = performance.now(); for (const q of op.quien) if (q.dir === 'hoy') reloj(q, t, c); pinta(); acaba(); return performance.now() - t0; };
  for (let i = 0; i < 4; i++) una(i * 0.1); for (let i = 0; i < (op.n || 24); i++) v.push(una(1 + i * 0.137)); v.sort((a, b) => a - b); const m = v[v.length >> 1];
  await fetch('/guarda?' + new URLSearchParams({ n: op.nombre }), { method: 'POST', body: JSON.stringify({ nombre: op.nombre, mediana: Math.round(m * 10) / 10, p90: Math.round(v[Math.floor(v.length * 0.9)] * 10) / 10, llamadas: r.info.render.calls, n: v.length }) }); return true;
};
window.listo = true;
