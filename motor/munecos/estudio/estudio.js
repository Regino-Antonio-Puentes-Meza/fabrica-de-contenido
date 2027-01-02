// El estudio de fotos de los muñecos: los pinta con la tubería del motor (su luz, sus sombras, su oclusión y su corrección de color) sobre
// un fondo liso. Lo maneja pinta.mjs desde fuera: `await foto({ ... })`. `mide({ ... })` cronometra lo que cuesta un fotograma.
import * as THREE from '../../src/tres.js';
import '../../kit/index.js';
import { Plato } from '../../src/plato.js';
import { Tuberia } from '../../src/post.js';
import { CAPA, UNI } from '../../src/materiales.js';
import { resolverLuz } from '../../src/luces.js';
import { matLiso } from '../../src/fieltro.js';
import { Muneco3D } from '../../src/muneco3d.js';
import { Actor3D } from '../../src/personaje3d.js';
import { evaluarActor, prepararFicha } from '../../src/reparto.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), lienzo = document.createElement('canvas'); document.body.append(lienzo);
const r = new THREE.WebGLRenderer({ canvas: lienzo, antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: true });
r.setPixelRatio(1); r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; r.toneMapping = THREE.NoToneMapping; UNI.uBorde.value = 0.45; UNI.uVolumen.value = 1;
const gl = r.getContext(), ext = gl.getExtension('WEBGL_debug_renderer_info'); window.gpu = ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : '?';
const LUZ = { base: 'dia', sol: { az: 27, el: 62, color: [1.0, 0.94, 0.85], fuerza: 1.32 }, ambiente: { cielo: [0.60, 0.56, 0.60], suelo: [0.50, 0.40, 0.37] }, tarjeta: { dir: 0.62, amb: 1.20 }, grado: { exposicion: 1.0, saturacion: 1.10, contraste: 1.05, vineta: 0.10, resplandor: 0.35 } };
let tubo = null, medida = '';
function tamano(w, h) { const k = w + 'x' + h; if (k !== medida) { if (tubo) for (const x of Object.values(tubo)) if (x && x.isWebGLRenderTarget) x.dispose(); tubo = new Tuberia(r, w, h, { calidad: 'alta', acabado: 'pulido' }); tubo.tinta.activa = false; medida = k; } r.setSize(w, h, false); }

// el fondo: un ciclorama de un solo color
const estudio = new Plato('estudio', { luz: LUZ, suelo: false, cielo: { nubes: 0 }, piezas: [] }, { calidad: 'alta', acabado: 'pulido' });
const ciclo = (() => { const p = [], R = 1.7, zf = -1.5; p.push([7, 0]); p.push([zf + 0.001, 0]); for (let i = 1; i <= 18; i++) { const a = (i / 18) * Math.PI / 2; p.push([zf - Math.sin(a) * R, R - Math.cos(a) * R]); } p.push([zf - R, 9]);
  const g = new THREE.BufferGeometry(), v = [], ix = []; p.forEach(([z, y]) => { v.push(-12, y, z, 12, y, z); }); for (let i = 0; i < p.length - 1; i++) { const q = i * 2; ix.push(q, q + 1, q + 2, q + 1, q + 3, q + 2); } g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); g.setIndex(ix); g.computeVertexNormals(); g.setAttribute('oculta', new THREE.Float32BufferAttribute(new Float32Array(v.length / 3).fill(1), 1));
  const m = new THREE.Mesh(g, matLiso('#f3dfc0')); m.receiveShadow = true; m.layers.set(CAPA.SIN_TINTA); estudio.escena.add(m); return m; })();
const gente = new Map(), clave = (q) => q.clave || (q.id || 'hoy') + JSON.stringify(q.def || {});
async function trae(q) { const k = clave(q); if (!gente.has(k)) gente.set(k, q.id ? await Muneco3D.crear(k, { muneco: q.id, ...q.def }) : new Actor3D(k, q.def)); return gente.get(k); }
const negro = new THREE.MeshBasicMaterial({ color: '#000000', side: THREE.DoubleSide });
window.gente = gente;

/** op: { ancho, alto, fondo, quien: [{ id, def, en, yaw, t, labios, ...lo de una ficha de actor (pose, expresion, acciones, objeto…); `desplaza`, su casilla en una hoja, venga de donde venga }], camara: { pos, mira, fov, radio, sombra }, silueta, suelo (false: en el aire, para las hojas de caras y de poses), foco, desenfoque, luz } */
async function monta(op) {
  tamano(op.ancho, op.alto); const P = estudio, esc = P.escena; for (const a of gente.values()) a.grupo.removeFromParent();
  P.aplicarLuz(resolverLuz(op.luz ? { ...LUZ, ...op.luz } : LUZ)); esc.fog.near = 900; esc.fog.far = 1000; ciclo.material = matLiso(op.fondo || '#f3dfc0', { pelusa: 0.02 }); ciclo.visible = !op.silueta && op.suelo !== false; P.cielo.malla.visible = ciclo.visible; esc.background = op.suelo === false ? new THREE.Color(op.fondo || '#f3dfc0') : null;
  const c = new THREE.PerspectiveCamera(op.camara.fov || 24, op.ancho / op.alto, 0.05, 1200); c.position.set(...op.camara.pos); c.lookAt(...op.camara.mira); c.updateMatrixWorld(true);
  const anima = (t0) => { for (const q of op.quien) { const a = gente.get(clave(q)), t = t0 ?? q.t ?? 1, e = evaluarActor(prepararFicha({ en: [0, 0, 0], ...q }, (x) => x, (x) => x, 0), t, { actor: a, t0: 0, t1: 60 }); const gr = (e.giro ?? q.yaw ?? 0) * Math.PI / 180, va = e.marcha ? e.marcha.dir : null, sv = (x) => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); }; e.yaw = gr; if (va !== null) { const d = Math.atan2(Math.sin(va - gr), Math.cos(va - gr)), m = e.marcha; e.yaw0 = gr; e.yawVa = gr + d; e.yaw = gr + d * sv(m.dt / 0.4) * sv((m.dur - m.dt) / 0.4); } if (q.parpadeo !== undefined) e.parpadeo = q.parpadeo; else if (t0 === undefined) e.parpadeo = 0; if (q.labios) e.labios = q.labios; a.grupo.position.set(0, 0, 0); a.actualizar(e, c, op.alto, P.dirSol); esc.add(a.grupo); if (q.desplaza) { const x = q.sigue === false ? 0 : e.pos[0]; a.grupo.position.set(q.desplaza[0] - x, q.desplaza[1], q.desplaza[2]); } } };
  for (const q of op.quien) await trae(q); anima(op.t); esc.updateMatrixWorld(true); P.preparar(0, c, V(...(op.camara.sombra || op.camara.mira)), op.camara.radio || 1.9);
  return { P, esc, c, anima, pinta: () => { tubo.pintar(0, { escena: esc, camara: c, foco: op.foco || 5, desenfoque: op.desenfoque || 0, grado: P.luzActual.grado }); tubo.presentar({ tipo: 0 }); } };
}
const acaba = () => { const px = new Uint8Array(4); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); };
window.foto = async (op) => {
  const { esc, c, pinta } = await monta(op);
  if (op.silueta) { const f = esc.background, fuera = []; esc.background = new THREE.Color('#ffffff'); esc.overrideMaterial = negro; c.layers.enableAll(); esc.traverse((o) => { if (o.isMesh && (o.renderOrder === 2 || o.name === 'pelusa') && o.visible) { fuera.push(o); o.visible = false; } }); r.setRenderTarget(null); r.setClearColor(0xffffff, 1); r.clear(); r.render(esc, c); fuera.forEach((o) => { o.visible = true; }); esc.overrideMaterial = null; esc.background = f; }
  else pinta();
  acaba(); const b = await new Promise((ok) => lienzo.toBlob(ok, /\.jpe?g$/.test(op.nombre) ? 'image/jpeg' : 'image/png', 0.93)); await fetch('/guarda?' + new URLSearchParams({ n: op.nombre }), { method: 'POST', body: b }); return true;
};
/** Lo que cuesta un fotograma (ms) con los personajes moviéndose, esperando a que la tarjeta lo acabe; y lo que de eso es mover los cuerpos. */
window.mide = async (op) => {
  const { pinta, anima } = await monta(op), v = [], w = [], med = (x) => { x.sort((a, b) => a - b); return Math.round(x[x.length >> 1] * 10) / 10; };
  for (let i = 0; i < 4; i++) { anima(i * 0.1); pinta(); acaba(); } for (let i = 0; i < (op.n || 24); i++) { const t0 = performance.now(); anima(1 + i * 0.137); const t1 = performance.now(); pinta(); acaba(); v.push(performance.now() - t0); w.push(t1 - t0); }
  const s = { nombre: op.nombre, mediana: med(v), mover: med(w), llamadas: r.info.render.calls, triangulos: r.info.render.triangles, n: v.length }; await fetch('/guarda?' + new URLSearchParams({ n: op.nombre }), { method: 'POST', body: JSON.stringify(s) }); return true;
};
window.listo = true;
