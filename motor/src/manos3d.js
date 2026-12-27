// Las manos y los pies del personaje 3D: manos de dibujos con cuatro dedos y pulgar, un gesto por pose, y el calzado.
// Todo son piezas redondas unidas en una sola malla por gesto (o por zapato), compartidas por todos los actores.
//
// La mano, en su marco: la muñeca en el origen, los dedos hacia +Y, la palma mira a +Z y el pulgar hacia +X (la derecha
// del dibujo) o -X (la izquierda). Largo total, unos 3,4 (palma de radio 1). El pie: el tobillo en el origen, la punta
// hacia +Z, la suela en y = -1; mide unos 5 de largo.
import * as THREE from './tres.js';

const M4 = () => new THREE.Matrix4();
const _q = new THREE.Quaternion(), _p = new THREE.Vector3(), _e = new THREE.Vector3(), _y = new THREE.Vector3(0, 1, 0);

/** Une geometrías ya colocadas (cada una con su matriz) en una sola, con posición y normal. */
function une(piezas) {
  const pos = [], nor = [], idx = [];
  for (const [g, m] of piezas) {
    const base = pos.length / 3, h = g.clone().applyMatrix4(m), p = h.attributes.position, n = h.attributes.normal;
    for (let i = 0; i < p.count; i++) { pos.push(p.getX(i), p.getY(i), p.getZ(i)); nor.push(n.getX(i), n.getY(i), n.getZ(i)); }
    for (let i = 0; i < h.index.count; i++) idx.push(base + h.index.getX(i));
  }
  const r = new THREE.BufferGeometry();
  r.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); r.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  r.setIndex(idx);
  return r;
}
const BOLA = new THREE.SphereGeometry(1, 16, 12);
const bola = (x, y, z, sx, sy = sx, sz = sx, giro = [0, 0, 0]) => [BOLA, M4().compose(_p.set(x, y, z), _q.setFromEuler(new THREE.Euler(...giro)), _e.set(sx, sy, sz)).clone()];
/** Un hueso redondo de A a B. */
function hueso(A, B, r) {
  const d = B.clone().sub(A), l = d.length(), g = new THREE.CapsuleGeometry(r, l, 5, 10);
  return [g, M4().compose(A.clone().add(B).multiplyScalar(0.5), new THREE.Quaternion().setFromUnitVectors(_y, d.normalize()), new THREE.Vector3(1, 1, 1))];
}

// Gestos: por dedo (índice, corazón, anular, meñique), cuánto se dobla cada falange (radianes); `abre`, la separación;
// `pulgar`: [hacia fuera, hacia la palma].
export const GESTOS = {
  relajada: { dedos: [[0.3, 0.45], [0.4, 0.5], [0.5, 0.55], [0.6, 0.6]], abre: 0.05, pulgar: [0.55, 0.45] },
  abierta: { dedos: [[0.05, 0.12], [0, 0.1], [0.05, 0.12], [0.1, 0.18]], abre: 0.2, pulgar: [1.05, 0.15] },
  plana: { dedos: [[0, 0.04], [0, 0.04], [0, 0.04], [0, 0.04]], abre: 0.03, pulgar: [0.45, 0.1] },
  puno: { dedos: [[1.6, 1.75], [1.6, 1.75], [1.6, 1.75], [1.6, 1.75]], abre: 0, pulgar: [0.1, 1.25] },
  senala: { dedos: [[0, 0.03], [1.6, 1.75], [1.6, 1.75], [1.6, 1.75]], abre: 0, pulgar: [0.15, 1.2] },
  agarra: { dedos: [[1.05, 1.5], [1.1, 1.5], [1.15, 1.5], [1.2, 1.5]], abre: 0.02, pulgar: [0.35, 1.3] },
  garra: { dedos: [[0.55, 0.95], [0.55, 0.95], [0.6, 0.95], [0.65, 1.0]], abre: 0.12, pulgar: [0.7, 0.7] },
};
const _manos = new Map();
/** La malla de una mano: `gesto` de GESTOS; `lado` 1 (pulgar hacia +X) o -1. */
export function geoMano(gesto, lado) {
  const k = gesto + lado;
  if (_manos.has(k)) return _manos.get(k);
  const G = GESTOS[gesto], P = [bola(0, 0.95, 0, 0.92, 1.05, 0.5), bola(0, 0.12, 0, 0.52, 0.5, 0.42)];
  G.dedos.forEach(([a, b], i) => {
    const x = lado * (0.66 - i * 0.44), giro = -lado * (1.5 - i) * G.abre, r = [0.25, 0.265, 0.25, 0.215][i], l = [0.66, 0.74, 0.68, 0.52][i];
    const A = new THREE.Vector3(x, 1.72 - 0.09 * Math.abs(i - 1.2), 0.04);
    const dir = (t) => new THREE.Vector3(0, Math.cos(t), Math.sin(t)).applyAxisAngle(new THREE.Vector3(0, 0, 1), giro);
    const B = A.clone().addScaledVector(dir(a), l), C = B.clone().addScaledVector(dir(a + b), l * 0.82);
    P.push(hueso(A, B, r), hueso(B, C, r * 0.95));
  });
  const [fuera, palma] = G.pulgar, dp = (f, q) => new THREE.Vector3(lado * Math.sin(f) * Math.cos(q * 0.7), Math.cos(f) * Math.cos(q * 0.5), Math.sin(q)).normalize();
  const A = new THREE.Vector3(lado * 0.62, 0.55, 0.12), B = A.clone().addScaledVector(dp(fuera + 0.25, palma * 0.6), 0.72);
  const C = B.clone().addScaledVector(dp(fuera - (palma > 1 ? 1.4 : 0.15), palma), 0.56);
  P.push(hueso(A, B, 0.29), hueso(B, C, 0.27));
  const g = une(P); _manos.set(k, g);
  return g;
}

/** Qué gesto y hacia dónde mira la palma en cada pose: [gesto, palma, dedos?]. En el marco del cuerpo, con x hacia el
 *  lado de esa mano: `dentro` (hacia el cuerpo), `frente` (hacia fuera, como «alto»), `atras`, `arriba`, `abajo`. `dedos`:
 *  hacia dónde apuntan si no siguen al antebrazo. */
const MANO_POSE = {
  jarras: ['puno', 'dentro'], senalar: ['senala', 'abajo'], arriba: ['abierta', 'frente'], sostener: ['abierta', 'arriba'], teclear: ['garra', 'abajo', 'frente'],
  empujar: ['abierta', 'frente', 'arriba'], cruzados: ['relajada', 'atras'], saludar: ['abierta', 'frente', 'arriba'], pensar: ['puno', 'atras', 'arriba'], encoger: ['abierta', 'arriba'],
  taparse: ['plana', 'atras', 'arriba'], celebrar: ['puno', 'frente'], atras: ['relajada', 'frente'], ofrecer: ['abierta', 'arriba', 'frente'], llamar: ['puno', 'dentro', 'arriba'],
  frotar: ['plana', 'atras'], rascar: ['garra', 'dentro', 'arriba'], alto: ['plana', 'frente', 'arriba'], abrir: ['abierta', 'arriba'],
};
const HACIA = (n, s) => ({ dentro: [-s, 0, 0], frente: [0, 0, 1], atras: [0, 0, -1], arriba: [0, 1, 0], abajo: [0, -1, 0] }[n]);
/** El gesto, y su orientación (cuaternión en el marco del cuerpo). `cuelga`: el brazo que no actúa; `apoya`: al pensar, el
 *  que sujeta el codo del otro. */
export function mano(pose, { s, dir, cuelga, apoya, objeto }, destino = new THREE.Quaternion()) {
  let [gesto, palma, dedos] = (!cuelga && MANO_POSE[apoya ? 'cruzados' : pose]) || ['relajada', 'dentro'];
  if (objeto) { gesto = 'agarra'; palma = cuelga || objeto === '3d' ? 'dentro' : 'atras'; dedos = undefined; }
  const y = dedos ? new THREE.Vector3(...HACIA(dedos, s)).lerp(dir, 0.3).normalize() : dir.clone();
  const z = new THREE.Vector3(...HACIA(palma, s)); z.addScaledVector(y, -z.dot(y));
  if (z.lengthSq() < 0.05) { z.set(0, 0, 1); z.addScaledVector(y, -z.dot(y)); if (z.lengthSq() < 0.05) z.set(-s, 0, 0).addScaledVector(y, s * y.x); }
  z.normalize();
  const x = new THREE.Vector3().crossVectors(y, z);
  destino.setFromRotationMatrix(M4().makeBasis(x, y, z));
  return { gesto, lado: cuelga || palma === 'dentro' ? s : palma === 'atras' ? s : -s };
}

// ---------------------------------------------------------------------------------------------------------------------
// El calzado: cada uno, sus piezas por color ('piel', 'color', 'suela')
// ---------------------------------------------------------------------------------------------------------------------
const plano = (z, l, w, y, h) => [BOLA, M4().compose(new THREE.Vector3(0, y, z), new THREE.Quaternion(), new THREE.Vector3(w, h, l)).clone()];
const suela = (h = 0.3, w = 1.2) => une([[new THREE.CapsuleGeometry(1, 2.2, 6, 18), M4().compose(new THREE.Vector3(0, -1 + h * 0.5, 1.05), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), Math.PI / 2), new THREE.Vector3(w, 1, h * 0.55))]]);
const pieDesnudo = () => une([plano(0.05, 0.92, 0.78, -0.28, 0.66), plano(1.25, 1.35, 0.92, -0.42, 0.42), ...[0.62, 0.3, 0.02, -0.25, -0.5].map((x, i) => bola(x * 0.95, -0.52, 2.5 - i * 0.13 - (i === 0 ? 0.04 : 0), i ? 0.21 : 0.3, i ? 0.21 : 0.27, i ? 0.3 : 0.4))]);
const tira = (z, y, r, giro = 0) => [new THREE.TorusGeometry(1, 0.16, 8, 22), M4().compose(new THREE.Vector3(0, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(giro, 0, 0)), new THREE.Vector3(r[0], r[1], 1.6))];
const CALZADOS = {
  zapato: () => ({ color: une([plano(0.1, 0.98, 0.92, -0.3, 0.72), plano(1.5, 1.5, 1.05, -0.42, 0.58)]), suela: suela(0.28, 1.12) }),
  deportiva: () => ({ color: une([plano(0.05, 1.05, 0.98, -0.12, 0.86), plano(1.5, 1.55, 1.12, -0.3, 0.66), bola(0, 0.3, 0.75, 0.5, 0.42, 0.6, [0.6, 0, 0])]), suela: suela(0.52, 1.24) }),
  bota: () => ({ color: une([plano(0.05, 1.02, 0.96, -0.2, 0.8), plano(1.5, 1.5, 1.1, -0.38, 0.64), [new THREE.CylinderGeometry(0.98, 0.86, 2.7, 18), M4().makeTranslation(0, 1.2, 0)], tira(0, 2.5, [1.0, 1.0], Math.PI / 2)]), suela: suela(0.36, 1.18) }),
  sandalia: () => ({ piel: pieDesnudo(), color: une([tira(1.7, -0.5, [1.0, 0.58]), tira(0.75, -0.3, [0.9, 0.72]), tira(-0.1, 0.1, [0.72, 0.72], 1.1)]), suela: suela(0.26, 1.14) }),
  descalzo: () => ({ piel: pieDesnudo() }),
};
const _calzado = new Map();
/** { piel?, color?, suela? }: las mallas de ese calzado. */
export function geoCalzado(nombre) {
  if (!_calzado.has(nombre)) _calzado.set(nombre, (CALZADOS[nombre] || CALZADOS.zapato)());
  return _calzado.get(nombre);
}
